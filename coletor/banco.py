"""Gravação no PostgreSQL: jogos, ofertas, histórico, cotações e registro das coletas."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Iterable, Sequence
from urllib.parse import quote, unquote

import psycopg

from .fontes.steam_detalhes import Detalhes
from .modelo import Oferta, loja_cheapshark

log = logging.getLogger(__name__)


@dataclass
class Estatisticas:
    itens: int = 0
    novas: int = 0
    alteradas: int = 0
    encerradas: int = 0
    ignoradas: int = 0      # loja desconhecida, título vazio ou prazo vencido


class ErroConexao(RuntimeError):
    """Falha ao conectar ao banco. A mensagem nunca contém a senha."""


def _separar_senha(database_url: str) -> tuple[str, str, str] | None:
    """Divide a URL em (antes da senha, senha, depois da senha).

    O separador entre credenciais e endereço é o ÚLTIMO "@", para que uma senha
    com "@" (comum ao copiar do Supabase) não seja confundida com o endereço.
    """
    esquema, sep, resto = database_url.partition("://")
    if not sep:
        return None
    credenciais, arroba, endereco = resto.rpartition("@")
    if not arroba:
        return None
    usuario, dois_pontos, senha = credenciais.partition(":")
    if not dois_pontos:
        return None
    return f"{esquema}://{usuario}:", senha, f"@{endereco}"


def preparar_url(database_url: str) -> str:
    """Codifica a senha da URL (ex.: "@" vira "%40"). Senha já codificada não muda."""
    partes = _separar_senha(database_url)
    if partes is None:
        return database_url
    antes, senha, depois = partes
    return antes + quote(unquote(senha), safe="") + depois


def ocultar_senha(texto: str, database_url: str) -> str:
    """Troca por **** qualquer forma da senha que apareça no texto."""
    partes = _separar_senha(database_url)
    if partes is None:
        return texto
    senha = partes[1]
    formas = {senha, unquote(senha), quote(unquote(senha), safe="")}
    for forma in sorted(formas, key=len, reverse=True):
        if forma:
            texto = texto.replace(forma, "****")
    return texto


def conectar(database_url: str) -> psycopg.Connection:
    if not database_url:
        raise ErroConexao("Defina a variável DATABASE_URL (veja o README).")
    try:
        # prepare_threshold=None: compatível com o pooler do Supabase
        return psycopg.connect(preparar_url(database_url), autocommit=False,
                               prepare_threshold=None)
    except Exception as erro:
        # "from None": o erro original (que pode citar a URL) não vai para o log
        raise ErroConexao("Não foi possível conectar ao banco: "
                          + ocultar_senha(str(erro), database_url)) from None


# ----------------------------------------------------------------------
# Registro das execuções (RF11)
# ----------------------------------------------------------------------

def iniciar_execucao(conn: psycopg.Connection, fonte: str) -> int:
    with conn.cursor() as cur:
        cur.execute("insert into execucoes_coleta (fonte) values (%s) returning id", (fonte,))
        execucao_id = cur.fetchone()[0]
    conn.commit()
    return execucao_id


def finalizar_execucao(conn: psycopg.Connection, execucao_id: int, status: str, *,
                       paginas: int | None = None, est: Estatisticas | None = None,
                       mensagem: str | None = None) -> None:
    est = est or Estatisticas()
    with conn.cursor() as cur:
        cur.execute(
            """update execucoes_coleta
                  set fim = now(), status = %s, paginas = %s, itens = %s, novas = %s,
                      alteradas = %s, encerradas = %s, mensagem = %s
                where id = %s""",
            (status, paginas, est.itens, est.novas, est.alteradas, est.encerradas,
             mensagem, execucao_id),
        )
    conn.commit()


def media_itens_recentes(conn: psycopg.Connection, fonte: str, quantidade: int = 5) -> float | None:
    """Média de itens das últimas coletas bem-sucedidas (para detectar coleta parcial)."""
    with conn.cursor() as cur:
        cur.execute(
            """select avg(itens) from (
                 select itens from execucoes_coleta
                  where fonte = %s and status = 'ok' and itens > 0
                  order by inicio desc limit %s) t""",
            (fonte, quantidade),
        )
        valor = cur.fetchone()[0]
    return float(valor) if valor is not None else None


# ----------------------------------------------------------------------
# Lojas e cotações
# ----------------------------------------------------------------------

def mapa_lojas(conn: psycopg.Connection) -> dict[str, int]:
    """Chaves aceitas em Oferta.loja: o nome da loja e "cheapshark:<storeID>"."""
    mapa: dict[str, int] = {}
    with conn.cursor() as cur:
        cur.execute("select id, nome, id_cheapshark from lojas")
        for loja_id, nome, id_cheapshark in cur.fetchall():
            mapa[nome] = loja_id
            if id_cheapshark:
                mapa[loja_cheapshark(id_cheapshark)] = loja_id
    return mapa


def gravar_lojas_cheapshark(conn: psycopg.Connection, lojas: Iterable[tuple[str, str]]) -> None:
    """Cadastra lojas novas do CheapShark: pares (storeID, nome). As existentes não mudam."""
    with conn.cursor() as cur:
        cur.executemany(
            """insert into lojas (nome, moeda, id_cheapshark) values (%s, 'USD', %s)
               on conflict do nothing""",
            [(nome, store_id) for store_id, nome in lojas],
        )
    conn.commit()


def gravar_cotacoes(conn: psycopg.Connection, cotacoes: Iterable[tuple[date, Decimal]]) -> int:
    linhas = list(cotacoes)
    with conn.cursor() as cur:
        cur.executemany(
            """insert into cotacoes (data, usd_brl) values (%s, %s)
               on conflict (data) do update set usd_brl = excluded.usd_brl, obtida_em = now()""",
            linhas,
        )
    conn.commit()
    return len(linhas)


# ----------------------------------------------------------------------
# Gravação das ofertas (todas as fontes)
# ----------------------------------------------------------------------

def _sql_preco_brl(preco: str, moeda: str) -> str:
    """Preço em centavos de R$ (RN04): US$ pela cotação mais recente até hoje."""
    return (f"case when {moeda} = 'BRL' then {preco} "
            f"when {moeda} = 'USD' then round({preco} * ("
            "select c.usd_brl from cotacoes c where c.data <= current_date "
            "order by c.data desc limit 1))::integer end")


_SQL_TEMP = """
create temp table tmp_ofertas (
  loja_id smallint not null, id_externo text not null, steam_app_id integer,
  titulo text not null, titulo_normalizado text not null, tipo text not null,
  moeda char(3) not null, preco_original integer, preco_atual integer not null,
  desconto_pct smallint not null, url text not null, imagem text, expira_em timestamptz,
  avaliacoes_qtd integer, avaliacoes_pct smallint, avaliacoes_rotulo text,
  jogo_id bigint,
  primary key (loja_id, id_externo)
) on commit drop
"""

_COLUNAS_TEMP = ("loja_id", "id_externo", "steam_app_id", "titulo", "titulo_normalizado",
                 "tipo", "moeda", "preco_original", "preco_atual", "desconto_pct", "url",
                 "imagem", "expira_em", "avaliacoes_qtd", "avaliacoes_pct", "avaliacoes_rotulo")

_SQL_CONTAR = """
select
  count(*) filter (where o.id is null)                                   as novas,
  count(*) filter (where o.id is not null and o.ativa and
                   (o.preco_atual  is distinct from t.preco_atual or
                    o.desconto_pct is distinct from t.desconto_pct))      as alteradas,
  count(*) filter (where o.id is not null and not o.ativa)               as reativadas
  from tmp_ofertas t
  left join ofertas o on o.loja_id = t.loja_id and o.id_externo = t.id_externo
"""

# RN02: um jogo que entrou só pelo título ganha o AppID quando alguma fonte o informa.
# Cada título recebe um AppID e cada AppID vai para um título (evita duplicar AppID).
_SQL_ADOTAR_APPID = """
update jogos j
   set steam_app_id = t.steam_app_id, atualizado_em = now()
  from (select distinct on (steam_app_id) titulo_normalizado, steam_app_id
          from (select distinct on (titulo_normalizado)
                       titulo_normalizado, steam_app_id, avaliacoes_qtd
                  from tmp_ofertas where steam_app_id is not null
                 order by titulo_normalizado, avaliacoes_qtd desc nulls last) por_titulo
         order by steam_app_id, avaliacoes_qtd desc nulls last) t
 where j.steam_app_id is null
   and j.titulo_normalizado = t.titulo_normalizado
   and not exists (select 1 from jogos j2 where j2.steam_app_id = t.steam_app_id)
"""

_SQL_JOGOS_COM_APPID = """
insert into jogos (steam_app_id, titulo, titulo_normalizado, tipo, imagem_capa,
                   avaliacoes_qtd, avaliacoes_pct, avaliacoes_rotulo)
select distinct on (steam_app_id)
       steam_app_id, titulo, titulo_normalizado, tipo, imagem,
       avaliacoes_qtd, avaliacoes_pct, avaliacoes_rotulo
  from tmp_ofertas
 where steam_app_id is not null
 order by steam_app_id, avaliacoes_qtd desc nulls last
on conflict (steam_app_id) do {acao}
"""

# A Steam é a fonte oficial do título, tipo e avaliações: só ela atualiza o jogo
_ATUALIZAR_PELA_STEAM = """update set
  titulo             = excluded.titulo,
  titulo_normalizado = excluded.titulo_normalizado,
  tipo               = excluded.tipo,
  imagem_capa        = coalesce(jogos.imagem_capa, excluded.imagem_capa),
  avaliacoes_qtd     = coalesce(excluded.avaliacoes_qtd, jogos.avaliacoes_qtd),
  avaliacoes_pct     = coalesce(excluded.avaliacoes_pct, jogos.avaliacoes_pct),
  avaliacoes_rotulo  = coalesce(excluded.avaliacoes_rotulo, jogos.avaliacoes_rotulo),
  atualizado_em      = now()"""

_SQL_LIGAR_POR_APPID = """
update tmp_ofertas t set jogo_id = j.id
  from jogos j
 where t.steam_app_id is not null and j.steam_app_id = t.steam_app_id
"""

# Sem AppID: mesmo título normalizado, preferindo o jogo com AppID e mais avaliações
_SQL_LIGAR_POR_TITULO = """
update tmp_ofertas t
   set jogo_id = (select j.id from jogos j
                   where j.titulo_normalizado = t.titulo_normalizado
                   order by j.steam_app_id is null, j.avaliacoes_qtd desc nulls last, j.id
                   limit 1)
 where t.jogo_id is null
"""

_SQL_JOGOS_SEM_APPID = """
insert into jogos (titulo, titulo_normalizado, tipo, imagem_capa,
                   avaliacoes_qtd, avaliacoes_pct, avaliacoes_rotulo)
select distinct on (titulo_normalizado)
       titulo, titulo_normalizado, tipo, imagem, avaliacoes_qtd, avaliacoes_pct, avaliacoes_rotulo
  from tmp_ofertas
 where jogo_id is null
 order by titulo_normalizado, avaliacoes_qtd desc nulls last
on conflict (titulo_normalizado) where steam_app_id is null do nothing
"""

_SQL_OFERTAS = """
insert into ofertas (jogo_id, loja_id, id_externo, fonte, url, moeda, preco_original,
                     preco_atual, desconto_pct, expira_em, ativa, ausencias,
                     inicio_promocao_em, ultima_vez_em)
select t.jogo_id, t.loja_id, t.id_externo, %(fonte)s, t.url, t.moeda, t.preco_original,
       t.preco_atual, t.desconto_pct, t.expira_em, true, 0, now(), now()
  from tmp_ofertas t
 where t.jogo_id is not null
on conflict (loja_id, id_externo) do update set
  jogo_id            = excluded.jogo_id,
  fonte              = excluded.fonte,
  url                = excluded.url,
  moeda              = excluded.moeda,
  preco_original     = excluded.preco_original,
  preco_atual        = excluded.preco_atual,
  desconto_pct       = excluded.desconto_pct,
  expira_em          = excluded.expira_em,
  ausencias          = 0,
  -- promoção que tinha acabado e voltou conta como nova (RN07)
  inicio_promocao_em = case when ofertas.ativa then ofertas.inicio_promocao_em else now() end,
  ativa              = true,
  ultima_vez_em      = now(),
  atualizado_em      = now()
"""

# Histórico: só grava quando o preço/desconto difere do último registro (RN03)
_SQL_HISTORICO = f"""
insert into historico_precos (oferta_id, preco, preco_original, desconto_pct, preco_brl)
select o.id, o.preco_atual, o.preco_original, o.desconto_pct,
       {_sql_preco_brl("o.preco_atual", "o.moeda")}
  from tmp_ofertas t
  join ofertas o on o.loja_id = t.loja_id and o.id_externo = t.id_externo
  left join lateral (
        select h.preco, h.desconto_pct
          from historico_precos h
         where h.oferta_id = o.id
         order by h.registrado_em desc, h.id desc
         limit 1) ultimo on true
 where ultimo.preco is distinct from o.preco_atual
    or ultimo.desconto_pct is distinct from o.desconto_pct
"""

# Preço atual em R$ da oferta = valor em R$ do seu último registro no histórico.
# Fixo entre mudanças de preço, para não oscilar com o câmbio (migração 3).
_SQL_PRECO_BRL_OFERTAS = """
update ofertas o
   set preco_brl = (select h.preco_brl from historico_precos h
                     where h.oferta_id = o.id
                     order by h.registrado_em desc, h.id desc limit 1)
 where exists (select 1 from tmp_ofertas t
                where t.loja_id = o.loja_id and t.id_externo = o.id_externo)
"""

# Menor preço histórico dos jogos desta coleta (RN04, decisão P10)
_SQL_MENOR_PRECO = """
select atualizar_menor_preco(array(select distinct jogo_id from tmp_ofertas
                                    where jogo_id is not null))
"""

_SQL_AUSENTES = """
update ofertas o
   set ausencias = ausencias + 1, atualizado_em = now()
 where o.fonte = %(fonte)s and o.ativa
   and not exists (select 1 from tmp_ofertas t
                    where t.loja_id = o.loja_id and t.id_externo = o.id_externo)
"""

# Encerra após 2 coletas seguidas sem aparecer (RN05) ou quando o prazo venceu, e
# registra a volta ao preço original, para o gráfico mostrar o fim da promoção (RN14)
_SQL_ENCERRAR = f"""
with encerradas as (
  update ofertas
     set ativa = false, atualizado_em = now()
   where fonte = %(fonte)s and ativa
     and ((%(ausentes)s and ausencias >= 2) or expira_em <= now())
  returning id, moeda, coalesce(preco_original, preco_atual) as preco, preco_original
)
insert into historico_precos (oferta_id, preco, preco_original, desconto_pct, preco_brl)
select id, preco, preco_original, 0, {_sql_preco_brl("preco", "moeda")} from encerradas
returning oferta_id
"""


def gravar_ofertas(conn: psycopg.Connection, fonte: str, ofertas: Sequence[Oferta], *,
                   encerrar_ausentes: bool = True) -> Estatisticas:
    """Grava a coleta de uma fonte numa única transação: ou entra inteira, ou nada.

    encerrar_ausentes=False (coleta parcial ou suspeita) não conta ausências, mas
    ofertas com prazo vencido são encerradas sempre.
    """
    lojas = mapa_lojas(conn)
    agora = datetime.now(timezone.utc)
    linhas: dict[tuple[int, str], tuple] = {}
    ignoradas = 0
    for o in ofertas:
        if o.fonte != fonte:
            raise ValueError(f"Oferta da fonte '{o.fonte}' numa coleta de '{fonte}'.")
        loja_id = lojas.get(o.loja)
        if loja_id is None or not o.titulo_normalizado or (o.expira_em and o.expira_em <= agora):
            ignoradas += 1
            continue
        linhas.setdefault((loja_id, o.id_externo), (
            loja_id, o.id_externo, o.steam_app_id, o.titulo, o.titulo_normalizado, o.tipo,
            o.moeda, o.preco_original, o.preco_atual, o.desconto_pct, o.url, o.imagem,
            o.expira_em, o.avaliacoes_qtd, o.avaliacoes_pct, o.avaliacoes_rotulo))
    if ignoradas:
        log.warning("%s: %s ofertas ignoradas (loja desconhecida, sem título ou vencidas).",
                    fonte, ignoradas)

    est = Estatisticas(itens=len(linhas), ignoradas=ignoradas)
    params = {"fonte": fonte, "ausentes": encerrar_ausentes}
    acao = _ATUALIZAR_PELA_STEAM if fonte == "steam" else "nothing"
    try:
        with conn.cursor() as cur:
            cur.execute(_SQL_TEMP)
            with cur.copy(f"copy tmp_ofertas ({', '.join(_COLUNAS_TEMP)}) from stdin") as copia:
                for linha in linhas.values():
                    copia.write_row(linha)
            cur.execute(_SQL_CONTAR)
            novas, alteradas, reativadas = cur.fetchone()
            est.novas, est.alteradas = novas + reativadas, alteradas
            cur.execute(_SQL_ADOTAR_APPID)
            cur.execute(_SQL_JOGOS_COM_APPID.format(acao=acao))
            cur.execute(_SQL_LIGAR_POR_APPID)
            cur.execute(_SQL_LIGAR_POR_TITULO)
            cur.execute(_SQL_JOGOS_SEM_APPID)
            cur.execute(_SQL_LIGAR_POR_TITULO)
            cur.execute(_SQL_OFERTAS, params)
            cur.execute(_SQL_HISTORICO)
            cur.execute(_SQL_PRECO_BRL_OFERTAS)
            cur.execute(_SQL_MENOR_PRECO)
            if encerrar_ausentes:
                cur.execute(_SQL_AUSENTES, params)
            cur.execute(_SQL_ENCERRAR, params)
            est.encerradas = cur.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return est


# ----------------------------------------------------------------------
# Detalhes dos jogos (RF08)
# ----------------------------------------------------------------------

def jogos_para_detalhar(conn: psycopg.Connection, limite: int, dias: int = 30) -> list[int]:
    """AppIDs sem detalhes (os mais populares primeiro) e depois os desatualizados."""
    with conn.cursor() as cur:
        cur.execute(
            """select steam_app_id from jogos
                where steam_app_id is not null
                  and (detalhes_atualizados_em is null
                       or detalhes_atualizados_em < now() - make_interval(days => %s))
                order by detalhes_atualizados_em is not null,
                         detalhes_atualizados_em,
                         avaliacoes_qtd desc nulls last
                limit %s""",
            (dias, limite),
        )
        return [linha[0] for linha in cur.fetchall()]


def gravar_detalhes(conn: psycopg.Connection, app_id: int, detalhes: Detalhes | None,
                    steam_deck: str | None) -> None:
    """Grava os detalhes. Sem detalhes (app removido), só marca a data da tentativa."""
    with conn.cursor() as cur:
        if detalhes is None:
            cur.execute(
                """update jogos set detalhes_atualizados_em = now()
                    where steam_app_id = %s""", (app_id,))
        else:
            d = detalhes
            cur.execute(
                """update jogos set
                     tipo               = coalesce(%s, tipo),
                     descricao          = coalesce(%s, descricao),
                     generos            = %s,
                     tags               = %s,
                     plataformas        = %s,
                     steam_deck         = coalesce(%s, steam_deck),
                     imagem_capa        = coalesce(%s, imagem_capa),
                     imagens            = %s,
                     video              = %s,
                     requisitos_minimos = %s,
                     detalhes_atualizados_em = now(),
                     atualizado_em      = now()
                   where steam_app_id = %s""",
                (d.tipo, d.descricao, d.generos, d.tags, d.plataformas, steam_deck,
                 d.imagem_capa, d.imagens, d.video, d.requisitos_minimos, app_id),
            )
    conn.commit()
