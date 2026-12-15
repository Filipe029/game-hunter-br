"""Testes de gravação no PostgreSQL.

Rodam só quando TEST_DATABASE_URL aponta para um banco de TESTE vazio
(no CI, um PostgreSQL temporário). Nunca use o banco de produção aqui:
as tabelas são apagadas e recriadas.
"""

import os
from pathlib import Path

import psycopg
import pytest

from coletor import banco
from coletor.fontes.steam import OfertaSteam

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
    est = banco.gravar_ofertas_steam(conn, [oferta(1, 5000), oferta(2, 3000), oferta(3, 2000)])
    assert (est.itens, est.novas, est.alteradas, est.encerradas) == (3, 3, 0, 0)
    assert historico(conn, 1) == [(5000, 50)]

    # Coleta 2: preço do 1 cai, 2 igual, 3 some (1ª ausência: continua ativa)
    est = banco.gravar_ofertas_steam(conn, [oferta(1, 2500, 75), oferta(2, 3000)])
    assert (est.novas, est.alteradas, est.encerradas) == (0, 1, 0)
    assert historico(conn, 1) == [(5000, 50), (2500, 75)]
    assert historico(conn, 2) == [(3000, 50)]          # sem mudança, sem nova linha (RN03)
    assert ativa(conn, 3) is True

    # Coleta 3: 3 some de novo → encerrada, histórico volta ao preço original (RN05/RN14)
    est = banco.gravar_ofertas_steam(conn, [oferta(1, 2500, 75), oferta(2, 3000)])
    assert est.encerradas == 1
    assert ativa(conn, 3) is False
    assert historico(conn, 3) == [(2000, 50), (10000, 0)]

    # Coleta 4: 3 volta em promoção → conta como nova e reativa
    est = banco.gravar_ofertas_steam(conn, [oferta(1, 2500, 75), oferta(2, 3000), oferta(3, 1500, 85)])
    assert est.novas == 1
    assert ativa(conn, 3) is True
    assert historico(conn, 3) == [(2000, 50), (10000, 0), (1500, 85)]


def test_coleta_parcial_nao_encerra(conn):
    banco.gravar_ofertas_steam(conn, [oferta(1, 5000), oferta(2, 3000)])
    for _ in range(3):
        banco.gravar_ofertas_steam(conn, [oferta(1, 5000)], encerrar_ausentes=False)
    assert ativa(conn, 2) is True


def test_atualiza_jogo_sem_apagar_avaliacoes(conn):
    banco.gravar_ofertas_steam(conn, [oferta(1, 5000, qtd=1234)])
    sem_avaliacao = OfertaSteam(1, "Jogo 1 (novo nome)", "jogo", 50, 10000, 5000, None, None, None)
    banco.gravar_ofertas_steam(conn, [sem_avaliacao])
    titulo, qtd = conn.execute(
        "select titulo, avaliacoes_qtd from jogos where steam_app_id = 1").fetchone()
    assert titulo == "Jogo 1 (novo nome)" and qtd == 1234


def test_execucoes_e_media(conn):
    for itens in (1000, 1200):
        execucao = banco.iniciar_execucao(conn, "steam")
        banco.finalizar_execucao(conn, execucao, "ok", est=banco.Estatisticas(itens=itens))
    assert banco.media_itens_recentes(conn, "steam") == 1100


def test_falha_desfaz_tudo(conn):
    banco.gravar_ofertas_steam(conn, [oferta(1, 5000)])
    invalida = OfertaSteam(2, "Ruim", "tipo_invalido", 50, 10000, 5000, None, None, None)
    with pytest.raises(psycopg.Error):
        banco.gravar_ofertas_steam(conn, [oferta(1, 1000), invalida])
    assert historico(conn, 1) == [(5000, 50)]          # nada da coleta com erro entrou
