import pytest

from coletor.texto import limpar_texto, normalizar_titulo, preco_para_centavos


@pytest.mark.parametrize("entrada, esperado", [
    ("Pokémon™: Edição Especial", "pokemonedicaoespecial"),
    ("EA SPORTS FC&trade; 27", "easportsfc27"),
    ("Hades &amp; Friends", "hadesfriends"),
    ("  The Witcher 3 — Wild Hunt ", "thewitcher3wildhunt"),
    ("ゼルダ", "セルタ"),           # alfabetos não latinos continuam com letras
    ("", ""),
])
def test_normalizar_titulo(entrada, esperado):
    assert normalizar_titulo(entrada) == esperado


@pytest.mark.parametrize("entrada, esperado", [
    ("R$429,00", 42900),
    ("R$ 1.234,56", 123456),
    ("R$9,90", 990),
    ("$19.99", 1999),
    ("US$ 1,299.00", 129900),
    ("Free", None),
    (None, None),
])
def test_preco_para_centavos(entrada, esperado):
    assert preco_para_centavos(entrada) == esperado


def test_limpar_texto():
    assert limpar_texto("<b>Olá</b> &amp;   mundo") == "Olá & mundo"
    assert limpar_texto("  ") is None
