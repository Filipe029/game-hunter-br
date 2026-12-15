"""Funções de texto: normalização de títulos e leitura de preços."""

from __future__ import annotations

import html
import re
import unicodedata

_NAO_ALFANUMERICO = re.compile(r"[\W_]+", re.UNICODE)


def normalizar_titulo(titulo: str) -> str:
    """Título sem acentos, símbolos e diferença de maiúsculas (RN02).

    >>> normalizar_titulo("Pokémon™: Edição Especial")
    'pokemonedicaoespecial'
    """
    # ™ ® © saem antes: a normalização NFKD transformaria "™" em "TM"
    texto = re.sub(r"[™®©℠]", "", html.unescape(titulo or ""))
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return _NAO_ALFANUMERICO.sub("", texto.casefold())


def limpar_texto(texto: str | None) -> str | None:
    """Remove tags HTML e entidades. Retorna None se ficar vazio."""
    if not texto:
        return None
    sem_tags = re.sub(r"<[^>]+>", " ", texto)
    limpo = re.sub(r"\s+", " ", html.unescape(sem_tags)).strip()
    return limpo or None


def preco_para_centavos(texto: str | None) -> int | None:
    """Converte preços como 'R$429,00', 'R$ 1.234,56' ou '$19.99' em centavos.

    >>> preco_para_centavos("R$ 1.234,56")
    123456
    >>> preco_para_centavos("$19.99")
    1999
    """
    if not texto:
        return None
    numeros = re.sub(r"[^\d,.]", "", texto)
    if not numeros:
        return None
    # Formato brasileiro (vírgula decimal) ou americano (ponto decimal)
    if "," in numeros and (numeros.rfind(",") > numeros.rfind(".")):
        numeros = numeros.replace(".", "").replace(",", ".")
    else:
        numeros = numeros.replace(",", "")
    try:
        return round(float(numeros) * 100)
    except ValueError:
        return None
