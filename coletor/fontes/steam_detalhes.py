"""Steam: detalhes de cada jogo, em português (RF08).

Duas requisições por jogo: `appdetails` (descrição, gêneros, categorias,
plataformas, imagens, vídeo e requisitos) e o relatório do Steam Deck.
A Steam limita as requisições, por isso o enriquecimento é gradual.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..texto import html_para_texto, limpar_texto

URL_DETALHES = "https://store.steampowered.com/api/appdetails?appids={}&cc=br&l=brazilian"
URL_DECK = ("https://store.steampowered.com/saleaction/ajaxgetdeckappcompatibilityreport"
            "?nAppID={}&l=brazilian")

MAX_IMAGENS = 8
_TIPOS = {"game": "jogo", "dlc": "dlc"}
_DECK = {0: "desconhecido", 1: "incompativel", 2: "jogavel", 3: "verificado"}


@dataclass(frozen=True)
class Detalhes:
    tipo: str | None                 # 'jogo', 'dlc' ou None (outros tipos não mudam o jogo)
    descricao: str | None
    generos: list[str]
    tags: list[str]                  # categorias da Steam (decisão P6)
    plataformas: list[str]           # 'windows', 'mac', 'linux'
    imagem_capa: str | None
    imagens: list[str]
    video: str | None                # trailer em streaming (HLS) ou mp4, se houver
    requisitos_minimos: str | None


def _descricoes(itens: Any) -> list[str]:
    nomes = (limpar_texto(item.get("description")) for item in itens or [] if isinstance(item, dict))
    return list(dict.fromkeys(nome for nome in nomes if nome))     # sem repetir, na ordem


def _video(filmes: Any) -> str | None:
    for filme in filmes or []:
        for chave in ("hls_h264", "dash_h264"):
            if filme.get(chave):
                return filme[chave]
        for chave in ("mp4", "webm"):
            if isinstance(filme.get(chave), dict) and filme[chave].get("max"):
                return filme[chave]["max"]
    return None


def ler_detalhes(dados: Any, app_id: int) -> Detalhes | None:
    """Lê a resposta do appdetails. None quando a Steam não tem o app (success: false)."""
    item = (dados or {}).get(str(app_id)) or {}
    if not item.get("success") or not isinstance(item.get("data"), dict):
        return None
    d = item["data"]
    requisitos = d.get("pc_requirements")
    minimos = requisitos.get("minimum") if isinstance(requisitos, dict) else None
    plataformas = d.get("platforms") or {}
    return Detalhes(
        tipo=_TIPOS.get(d.get("type", "")),
        descricao=limpar_texto(d.get("short_description")),
        generos=_descricoes(d.get("genres")),
        tags=_descricoes(d.get("categories")),
        plataformas=[nome for nome in ("windows", "mac", "linux") if plataformas.get(nome)],
        imagem_capa=d.get("header_image") or None,
        imagens=[s["path_full"] for s in (d.get("screenshots") or []) if s.get("path_full")][:MAX_IMAGENS],
        video=_video(d.get("movies")),
        requisitos_minimos=html_para_texto(minimos),
    )


def ler_deck(dados: Any) -> str | None:
    """Compatibilidade com o Steam Deck: verificado, jogavel, incompativel ou desconhecido."""
    resultados = (dados or {}).get("results")
    if not isinstance(resultados, dict):
        return None
    return _DECK.get(resultados.get("resolved_category"))
