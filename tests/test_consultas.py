"""Consultas do site (etapa 3): vitrine, busca, página do jogo e grátis agora.

Como os testes de test_banco.py, só rodam com TEST_DATABASE_URL apontando para
um banco de TESTE vazio (no CI, um PostgreSQL temporário).
"""

import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

from coletor import banco
from coletor.fontes.steam_detalhes import Detalhes
from coletor.modelo import Oferta

URL = os.environ.get("TEST_DATABASE_URL")
MIGRACOES = sorted((Path(__file__).parent.parent / "supabase" / "migrations").glob("*.sql"))

pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL não definida")

_TIPOS = {"lojas": "::smallint[]", "generos": "::text[]", "plataformas": "::text[]",
          "cursor_chave": "::double precision", "cursor_id": "::bigint"}


@pytest.fixture()
def conn():
    with psycopg.connect(URL, autocommit=True) as c:
        c.execute("drop schema public cascade; create schema public;")
        for arquivo in MIGRACOES:
            c.execute(arquivo.read_text(encoding="utf-8"))
    conexao = banco.conectar(URL)
    yield conexao
    conexao.close()


def steam(app_id, titulo, preco, desconto=50, original=10000, qtd=100, tipo="jogo"):
    return Oferta(fonte="steam", loja="Steam", id_externo=str(app_id), titulo=titulo, moeda="BRL",
                  preco_atual=preco, preco_original=original, desconto_pct=desconto,
                  url=f"https://steam/{app_id}", tipo=tipo, steam_app_id=app_id,
                  avaliacoes_qtd=qtd, avaliacoes_pct=90)


def cheapshark(store, game, titulo, preco_usd, desconto=50, app_id=None):
    return Oferta(fonte="cheapshark", loja=f"cheapshark:{store}", id_externo=f"{store}:{game}",
                  titulo=titulo, moeda="USD", preco_atual=preco_usd, preco_original=preco_usd * 2,
                  desconto_pct=desconto, url=f"https://cs/{store}/{game}", steam_app_id=app_id)


def gratis(fonte, loja, id_externo, titulo, dias=3):
    return Oferta(fonte=fonte, loja=loja, id_externo=id_externo, titulo=titulo,
                  moeda="BRL" if fonte == "epic" else "USD", preco_atual=0, preco_original=4990,
                  desconto_pct=100, url=f"https://gratis/{id_externo}",
                  expira_em=datetime.now(timezone.utc) + timedelta(days=dias))


def vitrine(conn, **filtros):
    args = ", ".join(f"p_{k} => %({k})s{_TIPOS.get(k, '')}" for k in filtros)
    with conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
        cur.execute(f"select * from buscar_vitrine({args})", filtros)
        linhas = cur.fetchall()
    conn.commit()
    return linhas


def titulos(linhas):
    return [l["titulo"] for l in linhas]


def cotacao(conn, valor="5.0000"):
    banco.gravar_cotacoes(conn, [(date.today() - timedelta(days=1), Decimal(valor))])


# ----------------------------------------------------------------------
# Preço em R$ e menor preço histórico
# ----------------------------------------------------------------------

def test_preco_em_reais_e_menor_historico_entre_lojas(conn):
    cotacao(conn)
    banco.gravar_lojas_cheapshark(conn, [("7", "GOG")])
    banco.gravar_ofertas(conn, "steam", [steam(1, "Jogo Um", 5000)])
    banco.gravar_ofertas(conn, "cheapshark", [cheapshark("7", 10, "Jogo Um", 900, app_id=1)])

    precos = dict(conn.execute(
        "select id_externo, preco_brl from ofertas order by id_externo").fetchall())
    assert precos == {"1": 5000, "7:10": 4500}                  # US$ 9,00 × 5,00
    menor = lambda: conn.execute("select menor_preco_brl from jogos").fetchone()[0]
    assert menor() == 4500

    banco.gravar_ofertas(conn, "cheapshark", [cheapshark("7", 10, "Jogo Um", 800, 60, app_id=1)])
    assert menor() == 4000
    banco.gravar_ofertas(conn, "cheapshark", [cheapshark("7", 10, "Jogo Um", 1000, 40, app_id=1)])
    assert menor() == 4000                                      # o menor já registrado fica


def test_brinde_gratis_nao_vira_menor_preco(conn):
    banco.gravar_ofertas(conn, "steam", [steam(1, "Brinde", 3000)])
    banco.gravar_ofertas(conn, "epic", [gratis("epic", "Epic Games Store", "ns:1", "Brinde")])
    assert conn.execute("select menor_preco_brl from jogos").fetchone()[0] == 3000   # P10


# ----------------------------------------------------------------------
# Vitrine
# ----------------------------------------------------------------------

def test_um_card_por_jogo_com_a_loja_mais_barata(conn):
    cotacao(conn)
    banco.gravar_lojas_cheapshark(conn, [("7", "GOG"), ("15", "Fanatical")])
    banco.gravar_ofertas(conn, "steam", [steam(1, "Jogo Um", 5000, qtd=999)])
    banco.gravar_ofertas(conn, "cheapshark", [
        cheapshark("7", 10, "Jogo Um", 900, app_id=1),
        cheapshark("15", 11, "Jogo Um", 950, app_id=1),
    ])
    linhas = vitrine(conn)
    assert len(linhas) == 1
    card = linhas[0]
    assert (card["loja"], card["preco_brl"], card["lojas_qtd"]) == ("GOG", 4500, 3)
    assert card["eh_menor_historico"] is True and card["eh_nova"] is True

    so_steam = vitrine(conn, lojas=[conn.execute(
        "select id from lojas where nome = 'Steam'").fetchone()[0]])
    assert (so_steam[0]["loja"], so_steam[0]["lojas_qtd"]) == ("Steam", 1)


def test_filtros(conn):
    banco.gravar_ofertas(conn, "steam", [
        steam(1, "Barato RPG", 1000, desconto=80, qtd=5000),
        steam(2, "Caro", 9000, desconto=25, qtd=50),
        steam(3, "Uma DLC", 500, desconto=60, tipo="dlc"),
    ])
    detalhe = Detalhes(tipo=None, descricao=None, generos=["RPG"], tags=["Um jogador"],
                       plataformas=["windows", "linux"], imagem_capa=None, imagens=[],
                       video=None, requisitos_minimos=None)
    banco.gravar_detalhes(conn, 1, detalhe, "verificado")

    assert set(titulos(vitrine(conn, desconto_min=21))) == {"Barato RPG", "Caro", "Uma DLC"}
    assert set(titulos(vitrine(conn, desconto_min=50))) == {"Barato RPG", "Uma DLC"}
    assert titulos(vitrine(conn, preco_max=900)) == ["Uma DLC"]
    assert titulos(vitrine(conn, tipo="dlc")) == ["Uma DLC"]
    assert titulos(vitrine(conn, avaliacoes_qtd_min=1000)) == ["Barato RPG"]
    assert titulos(vitrine(conn, generos=["RPG", "Um jogador"])) == ["Barato RPG"]
    assert titulos(vitrine(conn, plataformas=["linux", "steam_deck"])) == ["Barato RPG"]
    assert vitrine(conn, plataformas=["mac"]) == []
    assert set(titulos(vitrine(conn, so_novas=True))) == {"Barato RPG", "Caro", "Uma DLC"}
    conn.execute("update ofertas set inicio_promocao_em = now() - interval '3 days' "
                 "where id_externo <> '2'")
    conn.commit()
    assert titulos(vitrine(conn, so_novas=True)) == ["Caro"]                    # RN07


@pytest.mark.parametrize("ordem", ["popular", "desconto", "preco", "recentes", "termina"])
def test_cursor_percorre_tudo_sem_repetir(conn, ordem):
    ofertas = [steam(i, f"Jogo {i:02d}", 1000 + (i * 37) % 500, desconto=21 + (i * 7) % 70,
                     qtd=(i * 13) % 9) for i in range(1, 31)]
    banco.gravar_ofertas(conn, "steam", ofertas)
    todos = vitrine(conn, ordem=ordem, limite=100)
    assert len(todos) == 30

    vistos, cursor = [], {}
    while True:
        pagina = vitrine(conn, ordem=ordem, limite=7, **cursor)
        if not pagina:
            break
        vistos += [l["jogo_id"] for l in pagina]
        cursor = {"cursor_chave": pagina[-1]["chave"], "cursor_id": pagina[-1]["jogo_id"]}
    assert vistos == [l["jogo_id"] for l in todos]


def test_ordem_popular_e_preco(conn):
    banco.gravar_ofertas(conn, "steam", [
        steam(1, "Pouco Avaliado", 3000, qtd=10),
        steam(2, "Famoso", 6000, qtd=90000),
        steam(3, "Sem Avaliações", 1000, qtd=None),
    ])
    assert titulos(vitrine(conn, ordem="popular")) == ["Famoso", "Pouco Avaliado", "Sem Avaliações"]
    assert titulos(vitrine(conn, ordem="preco")) == ["Sem Avaliações", "Pouco Avaliado", "Famoso"]


def test_busca_tolerante(conn):
    banco.gravar_ofertas(conn, "steam", [
        steam(1, "The Witcher 3: Wild Hunt", 3000, qtd=900000),
        steam(2, "Hollow Knight", 2000, qtd=500000),
        steam(3, "Pokémon™ Edição Especial", 4000),
        steam(4, "Witch It", 1000),
    ])
    assert titulos(vitrine(conn, busca="wicher 3", ordem="relevancia"))[0] == "The Witcher 3: Wild Hunt"
    assert "Hollow Knight" in titulos(vitrine(conn, busca="holow knigt"))
    assert titulos(vitrine(conn, busca="pokemon edicao")) == ["Pokémon™ Edição Especial"]
    assert titulos(vitrine(conn, busca="HOLLOW")) == ["Hollow Knight"]
    assert vitrine(conn, busca="zzzz qqqq") == []


def test_so_menor_preco_historico(conn):
    banco.gravar_ofertas(conn, "steam", [steam(1, "Já Foi Mais Barato", 3000),
                                         steam(2, "No Menor", 2000)])
    banco.gravar_ofertas(conn, "steam", [steam(1, "Já Foi Mais Barato", 1000, 90),
                                         steam(2, "No Menor", 2000)])
    banco.gravar_ofertas(conn, "steam", [steam(1, "Já Foi Mais Barato", 3000),
                                         steam(2, "No Menor", 2000)])
    assert titulos(vitrine(conn, so_menor=True)) == ["No Menor"]


# ----------------------------------------------------------------------
# Página do jogo, opções dos filtros e grátis agora
# ----------------------------------------------------------------------

def test_pagina_do_jogo(conn):
    cotacao(conn)
    banco.gravar_lojas_cheapshark(conn, [("7", "GOG")])
    banco.gravar_ofertas(conn, "steam", [steam(1, "Jogo Um", 5000)])
    banco.gravar_ofertas(conn, "steam", [steam(1, "Jogo Um", 4000, 60)])
    banco.gravar_ofertas(conn, "cheapshark", [cheapshark("7", 10, "Jogo Um", 900, app_id=1)])
    jogo = conn.execute("select id from jogos").fetchone()[0]

    ofertas = conn.execute("select loja, preco_brl from ofertas_do_jogo(%s)", (jogo,)).fetchall()
    assert ofertas == [("Steam", 4000), ("GOG", 4500)]
    historico = conn.execute("select loja, preco_brl from historico_do_jogo(%s)", (jogo,)).fetchall()
    assert historico == [("Steam", 5000), ("Steam", 4000), ("GOG", 4500)]


def test_opcoes_filtro(conn):
    banco.gravar_ofertas(conn, "steam", [steam(1, "A", 1000), steam(2, "B", 1000)])
    banco.gravar_detalhes(conn, 1, Detalhes(None, None, ["Ação"], ["Um jogador"], [], None, [],
                                            None, None), None)
    opcoes = conn.execute("select opcoes_filtro()").fetchone()[0]
    assert opcoes["lojas"] == [{"id": 1, "nome": "Steam", "qtd": 2}]
    assert opcoes["generos"] == [{"nome": "Ação", "qtd": 1}]
    assert opcoes["total_jogos"] == 2


def test_gratis_agora_um_por_jogo(conn):
    banco.gravar_ofertas(conn, "epic", [gratis("epic", "Epic Games Store", "ns:1", "Brinde Bom")])
    banco.gravar_ofertas(conn, "gamerpower", [
        gratis("gamerpower", "GamerPower", "10", "Brinde Bom", dias=1),
        gratis("gamerpower", "GamerPower", "11", "Outro Brinde", dias=5),
    ])
    linhas = conn.execute(
        "select titulo, loja from gratis_agora order by expira_em").fetchall()
    assert linhas == [("Brinde Bom", "Epic Games Store"), ("Outro Brinde", "GamerPower")]
