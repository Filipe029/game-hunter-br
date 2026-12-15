"""Testes de gravação no PostgreSQL.

Rodam só quando TEST_DATABASE_URL aponta para um banco de TESTE vazio
(no CI, um PostgreSQL temporário). Nunca use o banco de produção aqui:
as tabelas são apagadas e recriadas.
"""

import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

from coletor import banco
from coletor.fontes.steam import OfertaSteam
from coletor.fontes.steam_detalhes import Detalhes
from coletor.modelo import Oferta

URL = os.environ.get("TEST_DATABASE_URL")
MIGRACOES = sorted((Path(__file__).parent.parent / "supabase" / "migrations").glob("*.sql"))

pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL não definida")


@pytest.fixture()
def conn():
    with psycopg.connect(URL, autocommit=True) as c:
        c.execute("drop schema public cascade; create schema public;")
        for arquivo in MIGRACOES:
            c.execute(arquivo.read_text(encoding="utf-8"))
    conexao = banco.conectar(URL)
    yield conexao
    conexao.close()


def oferta(app_id, preco, desconto=50, original=10000, qtd=100):
    return OfertaSteam(app_id=app_id, titulo=f"Jogo {app_id}", tipo="jogo",
                       desconto_pct=desconto, preco_original=original, preco_atual=preco,
                       avaliacoes_qtd=qtd, avaliacoes_pct=90, avaliacoes_rotulo="Very Positive")


def gravar(conn, ofertas_steam, **kwargs):
    return banco.gravar_ofertas(conn, "steam", [o.para_oferta() for o in ofertas_steam], **kwargs)


def historico(conn, app_id):
    return conn.execute(
        """select h.preco, h.desconto_pct from historico_precos h
             join ofertas o on o.id = h.oferta_id
            where o.id_externo = %s order by h.registrado_em, h.id""", (str(app_id),)).fetchall()


def ativa(conn, app_id):
    return conn.execute("select ativa from ofertas where id_externo = %s",
                        (str(app_id),)).fetchone()[0]


def test_ciclo_completo_de_uma_promocao(conn):
    # Coleta 1: três ofertas novas
    est = gravar(conn, [oferta(1, 5000), oferta(2, 3000), oferta(3, 2000)])
    assert (est.itens, est.novas, est.alteradas, est.encerradas) == (3, 3, 0, 0)
    assert historico(conn, 1) == [(5000, 50)]

    # Coleta 2: preço do 1 cai, 2 igual, 3 some (1ª ausência: continua ativa)
    est = gravar(conn, [oferta(1, 2500, 75), oferta(2, 3000)])
    assert (est.novas, est.alteradas, est.encerradas) == (0, 1, 0)
    assert historico(conn, 1) == [(5000, 50), (2500, 75)]
    assert historico(conn, 2) == [(3000, 50)]          # sem mudança, sem nova linha (RN03)
    assert ativa(conn, 3) is True

    # Coleta 3: 3 some de novo → encerrada, histórico volta ao preço original (RN05/RN14)
    est = gravar(conn, [oferta(1, 2500, 75), oferta(2, 3000)])
    assert est.encerradas == 1
    assert ativa(conn, 3) is False
    assert historico(conn, 3) == [(2000, 50), (10000, 0)]

    # Coleta 4: 3 volta em promoção → conta como nova e reativa
    est = gravar(conn, [oferta(1, 2500, 75), oferta(2, 3000), oferta(3, 1500, 85)])
    assert est.novas == 1
    assert ativa(conn, 3) is True
    assert historico(conn, 3) == [(2000, 50), (10000, 0), (1500, 85)]


def test_coleta_parcial_nao_encerra(conn):
    gravar(conn, [oferta(1, 5000), oferta(2, 3000)])
    for _ in range(3):
        gravar(conn, [oferta(1, 5000)], encerrar_ausentes=False)
    assert ativa(conn, 2) is True


def test_atualiza_jogo_sem_apagar_avaliacoes(conn):
    gravar(conn, [oferta(1, 5000, qtd=1234)])
    sem_avaliacao = OfertaSteam(1, "Jogo 1 (novo nome)", "jogo", 50, 10000, 5000, None, None, None)
    gravar(conn, [sem_avaliacao])
    titulo, qtd = conn.execute(
        "select titulo, avaliacoes_qtd from jogos where steam_app_id = 1").fetchone()
    assert titulo == "Jogo 1 (novo nome)" and qtd == 1234


def test_execucoes_e_media(conn):
    for itens in (1000, 1200):
        execucao = banco.iniciar_execucao(conn, "steam")
        banco.finalizar_execucao(conn, execucao, "ok", est=banco.Estatisticas(itens=itens))
    assert banco.media_itens_recentes(conn, "steam") == 1100


def test_falha_desfaz_tudo(conn):
    gravar(conn, [oferta(1, 5000)])
    invalida = OfertaSteam(2, "Ruim", "tipo_invalido", 50, 10000, 5000, None, None, None)
    with pytest.raises(psycopg.Error):
        gravar(conn, [oferta(1, 1000), invalida])
    assert historico(conn, 1) == [(5000, 50)]          # nada da coleta com erro entrou


# ----------------------------------------------------------------------
# Etapa 2: várias fontes no mesmo banco
# ----------------------------------------------------------------------

def externa(fonte, loja, id_externo, titulo, preco, *, app_id=None, moeda="USD",
            original=2000, desconto=50, expira_em=None):
    return Oferta(fonte=fonte, loja=loja, id_externo=id_externo, titulo=titulo, moeda=moeda,
                  preco_atual=preco, preco_original=original, desconto_pct=desconto,
                  url=f"https://exemplo/{id_externo}", steam_app_id=app_id, expira_em=expira_em)


def jogo_da_oferta(conn, loja_nome, id_externo):
    return conn.execute(
        """select o.jogo_id from ofertas o join lojas l on l.id = o.loja_id
            where l.nome = %s and o.id_externo = %s""", (loja_nome, id_externo)).fetchone()[0]


def test_liga_lojas_pelo_appid_e_pelo_titulo(conn):
    banco.gravar_lojas_cheapshark(conn, [("7", "GOG")])
    gravar(conn, [oferta(10, 5000, qtd=999)])
    est = banco.gravar_ofertas(conn, "cheapshark", [
        externa("cheapshark", "cheapshark:7", "7:1", "Outro nome no GOG", 900, app_id=10),
        externa("cheapshark", "cheapshark:25", "25:2", "JOGO 10!", 800),      # sem AppID (RN02)
    ])
    assert est.novas == 2
    steam_id = jogo_da_oferta(conn, "Steam", "10")
    assert jogo_da_oferta(conn, "GOG", "7:1") == steam_id
    assert jogo_da_oferta(conn, "Epic Games Store", "25:2") == steam_id
    # Título e avaliações continuam os da Steam
    assert conn.execute("select titulo, avaliacoes_qtd from jogos where id = %s",
                        (steam_id,)).fetchone() == ("Jogo 10", 999)


def test_jogo_sem_appid_ganha_appid_depois(conn):
    banco.gravar_ofertas(conn, "gamerpower", [
        externa("gamerpower", "GamerPower", "1", "Novo Jogo", 0, original=999, desconto=100)])
    jogo = jogo_da_oferta(conn, "GamerPower", "1")
    assert conn.execute("select steam_app_id from jogos where id = %s", (jogo,)).fetchone()[0] is None

    banco.gravar_ofertas(conn, "cheapshark", [
        externa("cheapshark", "cheapshark:25", "25:9", "Novo Jogo", 500, app_id=77)])
    assert jogo_da_oferta(conn, "Epic Games Store", "25:9") == jogo
    assert conn.execute("select steam_app_id from jogos where id = %s", (jogo,)).fetchone()[0] == 77
    assert conn.execute("select count(*) from jogos").fetchone()[0] == 1


def test_fontes_nao_encerram_ofertas_umas_das_outras(conn):
    banco.gravar_ofertas(conn, "epic", [
        externa("epic", "Epic Games Store", "ns:1", "Grátis da Semana", 0, moeda="BRL",
                desconto=100)])
    for _ in range(3):        # o CheapShark, na mesma loja, não traz essa oferta
        banco.gravar_ofertas(conn, "cheapshark", [
            externa("cheapshark", "cheapshark:25", "25:5", "Outro", 500)])
    assert conn.execute("select ativa from ofertas where id_externo = 'ns:1'").fetchone()[0] is True


def test_preco_em_reais_pela_cotacao(conn):
    banco.gravar_cotacoes(conn, [(date.today() - timedelta(days=3), Decimal("4.0000")),
                                 (date.today() - timedelta(days=1), Decimal("5.0000"))])
    banco.gravar_ofertas(conn, "cheapshark", [
        externa("cheapshark", "cheapshark:25", "25:1", "Jogo em Dólar", 1000)])
    gravar(conn, [oferta(1, 4990)])
    brl = dict(conn.execute(
        """select o.id_externo, h.preco_brl from historico_precos h
             join ofertas o on o.id = h.oferta_id""").fetchall())
    assert brl == {"25:1": 5000, "1": 4990}              # US$ 10,00 × 5,00; R$ fica igual (RN04)


def test_encerra_gratis_com_prazo_vencido(conn):
    futuro = datetime.now(timezone.utc) + timedelta(days=2)
    passado = datetime.now(timezone.utc) - timedelta(hours=1)
    est = banco.gravar_ofertas(conn, "gamerpower", [
        externa("gamerpower", "GamerPower", "1", "Vale", 0, original=499, desconto=100,
                expira_em=futuro),
        externa("gamerpower", "GamerPower", "2", "Já venceu", 0, desconto=100, expira_em=passado),
        externa("gamerpower", "Loja Que Não Existe", "3", "Sem loja", 0, desconto=100),
    ])
    assert (est.itens, est.ignoradas) == (1, 2)

    conn.execute("update ofertas set expira_em = now() - interval '1 minute'")
    conn.commit()
    est = banco.gravar_ofertas(conn, "gamerpower", [], encerrar_ausentes=False)
    assert est.encerradas == 1
    assert conn.execute("select ativa from ofertas where id_externo = '1'").fetchone()[0] is False


def test_detalhes(conn):
    gravar(conn, [oferta(5, 1000, qtd=50), oferta(6, 1000, qtd=500)])
    assert banco.jogos_para_detalhar(conn, 10) == [6, 5]          # mais populares primeiro
    detalhes = Detalhes(tipo="dlc", descricao="Uma DLC", generos=["RPG"], tags=["Um jogador"],
                        plataformas=["windows"], imagem_capa="https://capa", imagens=["https://1"],
                        video=None, requisitos_minimos="SO: Windows")
    banco.gravar_detalhes(conn, 5, detalhes, "verificado")
    banco.gravar_detalhes(conn, 6, None, None)                    # sem dados na Steam
    assert banco.jogos_para_detalhar(conn, 10) == []
    assert conn.execute(
        "select tipo, generos, tags, steam_deck, imagem_capa from jogos where steam_app_id = 5"
    ).fetchone() == ("dlc", ["RPG"], ["Um jogador"], "verificado", "https://capa")
