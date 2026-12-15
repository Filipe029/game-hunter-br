"""Jogos grátis por tempo limitado (RF03): Epic Games Store e GamerPower.

Steam com 100% de desconto e CheapShark a US$ 0,00 já entram pelas coletas
dessas fontes, como ofertas de preço 0.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from ..http import Cliente
from ..modelo import Oferta, Resultado
from ..texto import limpar_texto, preco_para_centavos

URL_EPIC = ("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
            "?locale=pt-BR&country=BR&allowCountries=BR")
URL_EPIC_LOJA = "https://store.epicgames.com/pt-BR/p/{}"
URL_EPIC_GRATIS = "https://store.epicgames.com/pt-BR/free-games"
URL_GAMERPOWER = "https://www.gamerpower.com/api/giveaways?platform=pc&type=game"

_IMAGENS_EPIC = ("OfferImageWide", "DieselStoreFrontWide", "Thumbnail", "OfferImageTall")
# "Bunnyhop (Epic Games) Giveaway" → "Bunnyhop"
# "Dwarven Realms (Steam) Key Giveaway" → "Dwarven Realms"
_RE_SUFIXO_GAMERPOWER = re.compile(
    r"\s*(?:\([^()]*\)\s*)?(?:key\s+)?giveaway\s*$|\s*\([^()]*\)\s*key\s*$", re.IGNORECASE)


def _data(texto: str | None) -> datetime | None:
    """ISO 8601 ('2026-12-17T16:00:00.000Z') ou '2026-12-31 23:59:00' (tratado como UTC)."""
    if not texto or texto == "N/A":
        return None
    try:
        data = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    except ValueError:
        return None
    return data if data.tzinfo else data.replace(tzinfo=timezone.utc)


# ----------------------------------------------------------------------
# Epic Games Store
# ----------------------------------------------------------------------

def _promocao_vigente(item: dict, agora: datetime) -> dict | None:
    """A promoção de 100% (preço final 0) que está valendo agora, se houver."""
    grupos = ((item.get("promotions") or {}).get("promotionalOffers")) or []
    for grupo in grupos:
        for promo in grupo.get("promotionalOffers") or []:
            inicio, fim = _data(promo.get("startDate")), _data(promo.get("endDate"))
            percentual = (promo.get("discountSetting") or {}).get("discountPercentage")
            if percentual == 0 and inicio and fim and inicio <= agora < fim:
                return promo
    return None


def _slug_epic(item: dict) -> str | None:
    for mapa in ((item.get("catalogNs") or {}).get("mappings") or []) + (item.get("offerMappings") or []):
        if mapa.get("pageSlug"):
            return mapa["pageSlug"]
    slug = item.get("productSlug")
    return slug.removesuffix("/home") if slug else None


def ler_epic(dados: Any, agora: datetime | None = None) -> list[Oferta]:
    agora = agora or datetime.now(timezone.utc)
    elementos = ((((dados or {}).get("data") or {}).get("Catalog") or {})
                 .get("searchStore") or {}).get("elements") or []
    ofertas: list[Oferta] = []
    for item in elementos:
        promo = _promocao_vigente(item, agora)
        preco = ((item.get("price") or {}).get("totalPrice")) or {}
        titulo = limpar_texto(item.get("title"))
        if not promo or not titulo or preco.get("discountPrice") != 0:
            continue
        slug = _slug_epic(item)
        imagens = {img.get("type"): img.get("url") for img in item.get("keyImages") or []}
        ofertas.append(Oferta(
            fonte="epic",
            loja="Epic Games Store",
            id_externo=f"{item.get('namespace')}:{item.get('id')}",
            titulo=titulo,
            moeda=preco.get("currencyCode") or "BRL",
            preco_atual=0,
            preco_original=preco.get("originalPrice") or None,
            desconto_pct=100,
            url=URL_EPIC_LOJA.format(slug) if slug else URL_EPIC_GRATIS,
            imagem=next((imagens[t] for t in _IMAGENS_EPIC if imagens.get(t)), None),
            expira_em=_data(promo.get("endDate")),
        ))
    return ofertas


def coletar_epic(cliente: Cliente) -> Resultado:
    ofertas = ler_epic(cliente.get_json(URL_EPIC))
    return Resultado(ofertas=ofertas, paginas=1, total_informado=len(ofertas))


# ----------------------------------------------------------------------
# GamerPower
# ----------------------------------------------------------------------

def ler_gamerpower(dados: Any, agora: datetime | None = None) -> list[Oferta]:
    agora = agora or datetime.now(timezone.utc)
    if not isinstance(dados, list):           # sem sorteios, a API devolve um objeto de aviso
        return []
    ofertas: list[Oferta] = []
    for item in dados:
        if item.get("status") != "Active" or item.get("type") != "Game":
            continue
        titulo = limpar_texto(_RE_SUFIXO_GAMERPOWER.sub("", item.get("title") or ""))
        expira = _data(item.get("end_date"))
        if not titulo or (expira and expira <= agora):
            continue
        ofertas.append(Oferta(
            fonte="gamerpower",
            loja="GamerPower",
            id_externo=str(item["id"]),
            titulo=titulo,
            moeda="USD",
            preco_atual=0,
            preco_original=preco_para_centavos(item.get("worth")) or None,
            desconto_pct=100,
            url=item.get("open_giveaway_url") or item.get("gamerpower_url") or "",
            imagem=item.get("image") or item.get("thumbnail") or None,
            expira_em=expira,
        ))
    return [o for o in ofertas if o.url]


def coletar_gamerpower(cliente: Cliente) -> Resultado:
    ofertas = ler_gamerpower(cliente.get_json(URL_GAMERPOWER))
    return Resultado(ofertas=ofertas, paginas=1, total_informado=len(ofertas))
