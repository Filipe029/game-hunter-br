"""Leitores das fontes da etapa 2, com respostas reais salvas em tests/fixtures.

As respostas foram capturadas pelo workflow "Amostras das fontes". Se uma fonte
mudar de formato, rode-o de novo, troque o arquivo e ajuste o leitor.
"""

import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from coletor.fontes import cambio, cheapshark, gratis, steam_detalhes
from coletor.texto import html_para_texto

FIXTURES = Path(__file__).parent / "fixtures"
AGORA = datetime(2026, 12, 15, 15, 0, tzinfo=timezone.utc)   # quando as amostras foram salvas


def carregar(nome: str):
    return json.loads((FIXTURES / nome).read_text(encoding="utf-8"))


# ----------------------------------------------------------------------
# CheapShark
# ----------------------------------------------------------------------

def test_cheapshark_lojas():
    lojas = {l.id: l for l in cheapshark.ler_lojas(carregar("cheapshark_lojas.json"))}
    assert lojas["25"].nome == "Epic Games Store" and lojas["25"].ativa
    assert lojas["7"].nome == "GOG" and lojas["7"].ativa
    assert not lojas["11"].ativa                          # Humble Store inativa no CheapShark


def test_cheapshark_ofertas():
    ofertas = cheapshark.ler_ofertas(carregar("cheapshark_ofertas.json"))
    assert len(ofertas) == 60
    primeira = ofertas[0]
    assert primeira.titulo == "Suicide Squad: Kill the Justice League"
    assert (primeira.loja, primeira.id_externo) == ("cheapshark:25", "25:273928")
    assert (primeira.moeda, primeira.preco_atual, primeira.preco_original) == ("USD", 349, 6999)
    assert primeira.desconto_pct == 95 and primeira.steam_app_id == 315210
    assert primeira.avaliacoes_qtd == 7859 and primeira.avaliacoes_pct == 62
    assert primeira.url.startswith("https://www.cheapshark.com/redirect?dealID=")
    assert primeira.imagem == "https://cdn.cloudflare.steamstatic.com/steam/apps/315210/header.jpg"
    sem_appid = next(o for o in ofertas if o.steam_app_id is None)
    assert sem_appid.imagem and "steamstatic.com/steam/apps" not in sem_appid.imagem
    assert any(o.steam_app_id is None for o in ofertas)  # nem toda oferta tem AppID
    assert all(o.fonte == "cheapshark" and 0 < o.desconto_pct <= 100 for o in ofertas)


def test_cheapshark_gratis():
    ofertas = cheapshark.ler_ofertas(carregar("cheapshark_ofertas_gratis.json"))
    assert ("Skull and Bones Deluxe Edition", 0, 3999, 100) in [
        (o.titulo, o.preco_atual, o.preco_original, o.desconto_pct) for o in ofertas]


@pytest.mark.parametrize("titulo, excluido", [
    ("Hades II Original Soundtrack", True),
    ("DOOM OST", True),
    ("The Art of Sable - Artbook", True),
    ("Indie Bundle", True),
    ("Cyberpunk 2077: Phantom Liberty", False),
    ("Ghost of Tsushima DIRECTOR'S CUT", False),
])
def test_cheapshark_descarta_trilhas_e_pacotes(titulo, excluido):
    item = {"title": titulo, "isOnSale": "1", "salePrice": "1.00", "normalPrice": "10.00",
            "savings": "90", "storeID": "7", "gameID": "1", "dealID": "x"}
    assert (cheapshark.ler_ofertas([item]) == []) is excluido


# ----------------------------------------------------------------------
# Jogos grátis
# ----------------------------------------------------------------------

def test_epic_so_promocao_vigente():
    ofertas = gratis.ler_epic(carregar("epic_gratis.json"), AGORA)
    assert len(ofertas) == 1                               # o "jogo misterioso" ainda não começou
    o = ofertas[0]
    assert o.titulo == "Skull and Bones Deluxe Edition"
    assert (o.loja, o.moeda, o.preco_atual, o.desconto_pct) == ("Epic Games Store", "BRL", 0, 100)
    assert o.url == "https://store.epicgames.com/pt-BR/p/skull-and-bones--deluxe-edition"
    assert o.expira_em == datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)


def test_epic_depois_do_prazo():
    depois = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)
    assert all(o.titulo != "Skull and Bones Deluxe Edition"
               for o in gratis.ler_epic(carregar("epic_gratis.json"), depois))


def test_gamerpower():
    ofertas = gratis.ler_gamerpower(carregar("gamerpower.json"), AGORA)
    assert len(ofertas) == 17
    titulos = [o.titulo for o in ofertas]
    assert "Bunnyhop" in titulos and "Dwarven Realms" in titulos
    assert not any("Giveaway" in t or t.endswith(" Key") for t in titulos)
    bunnyhop = ofertas[titulos.index("Bunnyhop")]
    assert (bunnyhop.preco_atual, bunnyhop.preco_original, bunnyhop.moeda) == (0, 499, "USD")
    assert bunnyhop.expira_em == datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)
    sem_prazo = ofertas[titulos.index("Mysterious House")]
    assert sem_prazo.expira_em is None                     # "N/A"


def test_gamerpower_sem_sorteios():
    assert gratis.ler_gamerpower({"status": 0, "status_message": "No active giveaways"}) == []


# ----------------------------------------------------------------------
# Câmbio
# ----------------------------------------------------------------------

def test_cambio():
    cotacoes = cambio.ler_cotacoes(carregar("cambio_bcb.json"))
    assert len(cotacoes) == 5
    assert cotacoes[-1] == (date(2026, 12, 14), Decimal("5.7686"))


def test_cambio_ignora_valores_invalidos():
    assert cambio.ler_cotacoes([{"data": "xx", "valor": "1"}, {"data": "01/01/2027"}]) == []


# ----------------------------------------------------------------------
# Detalhes da Steam
# ----------------------------------------------------------------------

def test_detalhes_jogo():
    d = steam_detalhes.ler_detalhes(carregar("steam_detalhes_witcher3.json"), 292030)
    assert d.tipo == "jogo"
    assert d.generos == ["RPG"]
    assert "Um jogador" in d.tags                          # categorias em português (P6)
    assert d.plataformas == ["windows"]
    assert len(d.imagens) == steam_detalhes.MAX_IMAGENS
    assert d.video and d.video.startswith("https://video.")
    assert d.descricao.startswith("The Witcher 3")
    assert d.requisitos_minimos.splitlines()[:2] == ["Mínimos:", "SO: 64-bit Windows 11"]


def test_detalhes_dlc_e_inexistente():
    assert steam_detalhes.ler_detalhes(carregar("steam_detalhes_dlc_witcher3.json"), 378649).tipo == "dlc"
    assert steam_detalhes.ler_detalhes(carregar("steam_detalhes_inexistente.json"), 1) is None


def test_steam_deck():
    assert steam_detalhes.ler_deck(carregar("steam_deck_witcher3.json")) == "verificado"
    assert steam_detalhes.ler_deck(carregar("steam_deck_dlc_witcher3.json")) == "desconhecido"
    assert steam_detalhes.ler_deck(carregar("steam_deck_inexistente.json")) is None


def test_html_para_texto():
    assert html_para_texto("<b>A:</b><br>B &amp; C<ul><li>D</li><li>E</li></ul>") == "A:\nB & C\nD\nE"
    assert html_para_texto("") is None
