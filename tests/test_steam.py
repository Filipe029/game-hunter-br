"""Testes do leitor da busca da Steam com uma página salva.

Se a Steam mudar o HTML, atualize tests/fixtures/steam_busca_pagina.json com
uma resposta real e ajuste as expressões em coletor/fontes/steam.py.
"""

import json
from pathlib import Path

import pytest

from coletor.fontes import steam

FIXTURE = Path(__file__).parent / "fixtures" / "steam_busca_pagina.json"


@pytest.fixture(scope="module")
def ofertas():
    dados = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return {o.app_id: o for o in steam.ler_resultados(dados["results_html"], "jogo")}


def test_ignora_pacotes_colecoes_e_itens_sem_desconto(ofertas):
    assert 817628 not in ofertas          # pacote
    assert 10 not in ofertas and 20 not in ofertas   # coleção
    assert 999001 not in ofertas          # desconto 0%
    assert set(ofertas) == {4080220, 489830, 1145360, 777777}


def test_le_precos_desconto_e_avaliacoes(ofertas):
    fc = ofertas[4080220]
    assert fc.titulo == "EA SPORTS FC™ 27"
    assert fc.desconto_pct == 60
    assert fc.preco_original == 42900
    assert fc.preco_atual == 17160
    assert (fc.avaliacoes_pct, fc.avaliacoes_qtd, fc.avaliacoes_rotulo) == (49, 6435, "Mixed")
    assert fc.tipo == "jogo"
    assert fc.url == "https://store.steampowered.com/app/4080220/"


def test_milhares_e_entidades(ofertas):
    skyrim = ofertas[489830]
    assert skyrim.avaliacoes_qtd == 1_234_567
    hades = ofertas[1145360]
    assert hades.titulo == "Hades & Friends: Edição Épica"
    assert hades.preco_original == 164608 and hades.preco_atual == 123456
    assert hades.titulo_normalizado == "hadesfriendsedicaoepica"


def test_jogo_sem_avaliacoes(ofertas):
    indie = ofertas[777777]
    assert indie.avaliacoes_qtd is None and indie.avaliacoes_pct is None


def test_url_da_busca():
    url = steam.url_busca(21, 200)
    assert "specials=1" in url and "category1=21" in url and "start=200" in url
    assert "cc=BR" in url and "count=100" in url


class ClienteFalso:
    """Simula a paginação da Steam sem acessar a internet."""

    def __init__(self, total_por_categoria):
        self.total = total_por_categoria
        self.urls = []
        self.html = json.loads(FIXTURE.read_text(encoding="utf-8"))["results_html"]

    def get_json(self, url):
        self.urls.append(url)
        categoria = int(url.split("category1=")[1])
        return {"total_count": self.total[categoria], "results_html": self.html}


def test_paginacao_e_itens_repetidos():
    cliente = ClienteFalso({998: 250, 21: 0})
    resultado = steam.coletar(cliente)
    # 250 itens → páginas com início 0, 100 e 200; DLC com total 0 → 1 página
    assert resultado.paginas == 4
    assert len(resultado.ofertas) == 4          # itens repetidos entre páginas entram uma vez
    assert resultado.total_informado == 250


def test_max_paginas():
    cliente = ClienteFalso({998: 5000, 21: 5000})
    resultado = steam.coletar(cliente, max_paginas=2)
    assert resultado.paginas == 4
