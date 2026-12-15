"""CheapShark: ofertas das outras lojas de PC, em dólar (RF02).

A Steam fica de fora (já é coletada direto). A API devolve no máximo 50 páginas
de 60 ofertas por consulta, por isso a busca é feita loja por loja. O cabeçalho
X-Total-Page-Count traz o total de páginas ("0" quando só há uma).
O servidor às vezes demora: o workflow usa um tempo limite maior para esta fonte.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Iterable

from ..http import Cliente
from ..modelo import Oferta, Resultado, loja_cheapshark
from ..texto import limpar_texto, preco_para_centavos

log = logging.getLogger(__name__)

URL_LOJAS = "https://www.cheapshark.com/api/1.0/stores"
URL_OFERTAS = "https://www.cheapshark.com/api/1.0/deals"
URL_REDIRECIONAR = "https://www.cheapshark.com/redirect?dealID={}"
ID_STEAM = "1"
TAMANHO_PAGINA = 60
LIMITE_PAGINAS_API = 50

# Trilhas sonoras, livros de arte e pacotes não são jogos nem DLCs (RF10)
_RE_EXCLUIR = re.compile(
    r"\b(soundtrack|ost|original score|artbook|art book|digital art|wallpapers?|bundle)\b",
    re.IGNORECASE)


@dataclass(frozen=True)
class LojaCheapShark:
    id: str
    nome: str
    ativa: bool


def ler_lojas(dados: Any) -> list[LojaCheapShark]:
    return [LojaCheapShark(id=str(item["storeID"]), nome=str(item["storeName"]).strip(),
                           ativa=bool(int(item.get("isActive") or 0)))
            for item in dados or [] if item.get("storeID") and item.get("storeName")]


def _inteiro(valor: Any) -> int | None:
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return None
    return numero or None


def _capa(item: dict) -> str | None:
    """Capa grande da Steam (460×215) quando há AppID; senão a miniatura do CheapShark (231×87)."""
    app_id = _inteiro(item.get("steamAppID"))
    if app_id:
        return f"https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/header.jpg"
    return item.get("thumb") or None


def ler_ofertas(dados: Any) -> list[Oferta]:
    ofertas: list[Oferta] = []
    for item in dados or []:
        titulo = limpar_texto(item.get("title"))
        if not titulo or _RE_EXCLUIR.search(titulo) or str(item.get("isOnSale")) != "1":
            continue
        preco_atual = preco_para_centavos(item.get("salePrice"))
        preco_original = preco_para_centavos(item.get("normalPrice"))
        if preco_atual is None:
            continue
        try:
            desconto = round(float(item.get("savings") or 0))
        except ValueError:
            continue
        if desconto <= 0:
            continue                                    # RN01: só desconto maior que 0%
        ofertas.append(Oferta(
            fonte="cheapshark",
            loja=loja_cheapshark(str(item["storeID"])),
            id_externo=f"{item['storeID']}:{item['gameID']}",
            titulo=titulo,
            moeda="USD",
            preco_atual=preco_atual,
            preco_original=preco_original,
            desconto_pct=min(desconto, 100),
            url=URL_REDIRECIONAR.format(item["dealID"]),
            steam_app_id=_inteiro(item.get("steamAppID")),
            imagem=_capa(item),
            avaliacoes_qtd=_inteiro(item.get("steamRatingCount")),
            avaliacoes_pct=_inteiro(item.get("steamRatingPercent")),
            avaliacoes_rotulo=item.get("steamRatingText") or None,
        ))
    return ofertas


def buscar_lojas(cliente: Cliente) -> list[LojaCheapShark]:
    return ler_lojas(cliente.get_json(URL_LOJAS))


def coletar(cliente: Cliente, lojas: Iterable[LojaCheapShark],
            max_paginas: int | None = None) -> Resultado:
    """Percorre as páginas de cada loja ativa (menos a Steam)."""
    resultado = Resultado()
    vistas: dict[str, Oferta] = {}
    for loja in lojas:
        if not loja.ativa or loja.id == ID_STEAM:
            continue
        pagina = 0
        while True:
            resposta = cliente.get(URL_OFERTAS, params={
                "storeID": loja.id, "onSale": 1, "pageSize": TAMANHO_PAGINA, "pageNumber": pagina})
            itens = resposta.json()
            total_paginas = int(resposta.headers.get("x-total-page-count") or 0)
            resultado.paginas += 1
            for oferta in ler_ofertas(itens):
                vistas.setdefault(oferta.id_externo, oferta)
            pagina += 1
            if not itens or pagina >= total_paginas or (max_paginas and pagina >= max_paginas):
                break
        log.info("CheapShark %s: %s páginas, %s ofertas acumuladas.", loja.nome, pagina, len(vistas))
        if total_paginas >= LIMITE_PAGINAS_API and pagina >= LIMITE_PAGINAS_API:
            resultado.avisos.append(f"{loja.nome}: limite de {LIMITE_PAGINAS_API} páginas da API")
    resultado.ofertas = list(vistas.values())
    resultado.total_informado = len(vistas)
    return resultado
