"""Gravação no PostgreSQL: jogos, ofertas, histórico e registro das coletas."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence
from urllib.parse import quote, unquote

import psycopg

from .fontes.steam import OfertaSteam


@dataclass
class Estatisticas:
    itens: int = 0
    novas: int = 0
    alteradas: int = 0
    encerradas: int = 0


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
# Gravação das ofertas da Steam
# ----------------------------------------------------------------------

_SQL_TEMP = """
create temp table tmp_steam (
  app_id integer primary key, titulo text, titulo_normalizado text, tipo text,
  desconto_pct smallint, preco_original integer, preco_atual integer,
  avaliacoes_qtd integer, avaliacoes_pct smallint, avaliacoes_rotulo text,
  url text, imagem text
) on commit drop
"""

_SQL_JOGOS = """
insert into jogos (steam_app_id, titulo, titulo_normalizado, tipo, imagem_capa,
                   avaliacoes_qtd, avaliacoes_pct, avaliacoes_rotulo)
select app_id, titulo, titulo_normalizado, tipo, imagem,
       avaliacoes_qtd, avaliacoes_pct, avaliacoes_rotulo
  from tmp_steam
on conflict (steam_app_id) do update set
  titulo             = excluded.titulo,
  titulo_normalizado = excluded.titulo_normalizado,
  tipo               = excluded.tipo,
  imagem_capa        = coalesce(jogos.imagem_capa, excluded.imagem_capa),
  avaliacoes_qtd     = coalesce(excluded.avaliacoes_qtd, jogos.avaliacoes_qtd),
  avaliacoes_pct     = coalesce(excluded.avaliacoes_pct, jogos.avaliacoes_pct),
  avaliacoes_rotulo  = coalesce(excluded.avaliacoes_rotulo, jogos.avaliacoes_rotulo),
  atualizado_em      = now()
"""

_SQL_CONTAR = """
select
  count(*) filter (where o.id is null)                                   as novas,
  count(*) filter (where o.id is not null and o.ativa and
                   (o.preco_atual  is distinct from t.preco_atual or
                    o.desconto_pct is distinct from t.desconto_pct))      as alteradas,
  count(*) filter (where o.id is not null and not o.ativa)               as reativadas
  from tmp_steam t
  left join ofertas o on o.loja_id = %(loja)s and o.id_externo = t.app_id::text
"""

_SQL_OFERTAS = """
insert into ofertas (jogo_id, loja_id, id_externo, url, moeda, preco_original, preco_atual,
                     desconto_pct, ativa, ausencias, inicio_promocao_em, ultima_vez_em)
select j.id, %(loja)s, t.app_id::text, t.url, 'BRL', t.preco_original, t.preco_atual,
       t.desconto_pct, true, 0, now(), now()
  from tmp_steam t
  join jogos j on j.steam_app_id = t.app_id
on conflict (loja_id, id_externo) do update set
  url                = excluded.url,
  preco_original     = excluded.preco_original,
  preco_atual        = excluded.preco_atual,
  desconto_pct       = excluded.desconto_pct,
  ausencias          = 0,
  -- promoção que tinha acabado e voltou conta como nova (RN07)
  inicio_promocao_em = case when ofertas.ativa then ofertas.inicio_promocao_em else now() end,
  ativa              = true,
  ultima_vez_em      = now(),
  atualizado_em      = now()
"""

# Histórico: só grava quando o preço/desconto difere do último registro (RN03)
_SQL_HISTORICO = """
insert into historico_precos (oferta_id, preco, preco_original, desconto_pct)
select o.id, o.preco_atual, o.preco_original, o.desconto_pct
  from tmp_steam t
  join ofertas o on o.loja_id = %(loja)s and o.id_externo = t.app_id::text
  left join lateral (
        select h.preco, h.desconto_pct
          from historico_precos h
         where h.oferta_id = o.id
         order by h.registrado_em desc, h.id desc
         limit 1) ultimo on true
 where ultimo.preco is distinct from o.preco_atual
    or ultimo.desconto_pct is distinct from o.desconto_pct
"""

_SQL_AUSENTES = """
update ofertas o
   set ausencias = ausencias + 1, atualizado_em = now()
 where o.loja_id = %(loja)s and o.ativa
   and not exists (select 1 from tmp_steam t where t.app_id::text = o.id_externo)
"""

# Encerra após 2 coletas seguidas sem aparecer (RN05) e registra a volta ao
# preço original no histórico, para o gráfico mostrar o fim da promoção (RN14)
_SQL_ENCERRAR = """
with encerradas as (
  update ofertas
     set ativa = false, atualizado_em = now()
   where loja_id = %(loja)s and ativa and ausencias >= 2
  returning id, coalesce(preco_original, preco_atual) as preco, preco_original
)
insert into historico_precos (oferta_id, preco, preco_original, desconto_pct)
select id, preco, preco_original, 0 from encerradas
returning oferta_id
"""


def id_loja(conn: psycopg.Connection, nome: str) -> int:
    with conn.cursor() as cur:
        cur.execute("select id from lojas where nome = %s", (nome,))
        linha = cur.fetchone()
    if not linha:
        raise RuntimeError(f"Loja '{nome}' não cadastrada. A migração foi aplicada?")
    return linha[0]


def gravar_ofertas_steam(conn: psycopg.Connection, ofertas: Sequence[OfertaSteam], *,
                         encerrar_ausentes: bool = True) -> Estatisticas:
    """Grava tudo numa única transação: ou entra a coleta inteira, ou nada."""
    loja = id_loja(conn, "Steam")
    est = Estatisticas(itens=len(ofertas))
    params = {"loja": loja}
    try:
        with conn.cursor() as cur:
            cur.execute(_SQL_TEMP)
            with cur.copy(
                "copy tmp_steam (app_id, titulo, titulo_normalizado, tipo, desconto_pct, "
                "preco_original, preco_atual, avaliacoes_qtd, avaliacoes_pct, "
                "avaliacoes_rotulo, url, imagem) from stdin"
            ) as copia:
                for o in ofertas:
                    copia.write_row((o.app_id, o.titulo, o.titulo_normalizado, o.tipo,
                                     o.desconto_pct, o.preco_original, o.preco_atual,
                                     o.avaliacoes_qtd, o.avaliacoes_pct, o.avaliacoes_rotulo,
                                     o.url, o.imagem))
            cur.execute(_SQL_CONTAR, params)
            novas, alteradas, reativadas = cur.fetchone()
            est.novas, est.alteradas = novas + reativadas, alteradas
            cur.execute(_SQL_JOGOS)
            cur.execute(_SQL_OFERTAS, params)
            cur.execute(_SQL_HISTORICO, params)
            if encerrar_ausentes:
                cur.execute(_SQL_AUSENTES, params)
                cur.execute(_SQL_ENCERRAR, params)
                est.encerradas = cur.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return est
