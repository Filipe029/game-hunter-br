"""Captura respostas reais das fontes para servirem de exemplo nos testes (RNF10).

Roda no GitHub Actions (workflow "Amostras"), porque algumas redes bloqueiam as
lojas. Cada resposta é salva em amostras/<nome>.json, com os cabeçalhos em
amostras/<nome>.cabecalhos.json.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .http import Cliente, ErroColeta

log = logging.getLogger(__name__)

# AppIDs de exemplo: jogo grátis, jogos pagos populares, uma DLC e um ID inexistente
_APPS = {"cs2": 730, "witcher3": 292030, "stardew": 413150, "dlc_witcher3": 378649,
         "inexistente": 1}

URLS: dict[str, str] = {
    "cheapshark_lojas": "https://www.cheapshark.com/api/1.0/stores",
    "cheapshark_ofertas": ("https://www.cheapshark.com/api/1.0/deals"
                           "?onSale=1&pageSize=60&pageNumber=0"),
    "cheapshark_ofertas_gratis": ("https://www.cheapshark.com/api/1.0/deals"
                                  "?onSale=1&pageSize=60&upperPrice=0"),
    "cheapshark_ofertas_pagina2": ("https://www.cheapshark.com/api/1.0/deals"
                                   "?onSale=1&pageSize=60&pageNumber=1"),
    "cheapshark_ofertas_epic": ("https://www.cheapshark.com/api/1.0/deals"
                                "?onSale=1&pageSize=60&storeID=25"),
    "cheapshark_ofertas_gog": ("https://www.cheapshark.com/api/1.0/deals"
                               "?onSale=1&pageSize=60&storeID=7&pageNumber=3"),
    "epic_gratis": ("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
                    "?locale=pt-BR&country=BR&allowCountries=BR"),
    "gamerpower": "https://www.gamerpower.com/api/giveaways?platform=pc&type=game",
    "cambio_bcb": "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados/ultimos/5?formato=json",
}
for _nome, _app in _APPS.items():
    URLS[f"steam_detalhes_{_nome}"] = (
        f"https://store.steampowered.com/api/appdetails?appids={_app}&cc=br&l=brazilian")
    URLS[f"steam_deck_{_nome}"] = (
        "https://store.steampowered.com/saleaction/ajaxgetdeckappcompatibilityreport"
        f"?nAppID={_app}&l=brazilian")


def capturar(destino: Path) -> int:
    """Salva as respostas. Retorna quantas falharam."""
    destino.mkdir(parents=True, exist_ok=True)
    falhas = 0
    with Cliente(tentativas=2) as cliente:
        for nome, url in URLS.items():
            try:
                resposta = cliente.get(url)
            except ErroColeta as erro:
                log.error("%s: %s", nome, erro)
                falhas += 1
                continue
            (destino / f"{nome}.json").write_bytes(resposta.content)
            (destino / f"{nome}.cabecalhos.json").write_text(
                json.dumps({"url": url, "status": resposta.status_code,
                            "cabecalhos": dict(resposta.headers)}, indent=2),
                encoding="utf-8")
            log.info("%s: HTTP %s, %s bytes.", nome, resposta.status_code, len(resposta.content))
    return falhas
