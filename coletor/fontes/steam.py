"""Steam: busca de promoções (RF01).

A busca da loja devolve um JSON com `results_html` (as linhas da lista) e
`total_count`. Cada linha traz AppID, título, desconto, preços em R$ e o resumo
das avaliações. A ordem padrão da Steam é por relevância (≈ popularidade).

Não é uma API oficial: se a Steam mudar o HTML, os testes em
tests/test_steam.py (com páginas salvas) mostram o que quebrou.
"""

from __future__ import annotations

import html as html_lib
import logging
import re
from dataclasses import dataclass
from typing import Iterable, Iterator

from ..http import Cliente
from ..modelo import Oferta
from ..texto import limpar_texto, normalizar_titulo, preco_para_centavos

log = logging.getLogger(__name__)

URL_BUSCA = "https://store.steampowered.com/search/results/"
ITENS_POR_PAGINA = 100

# Categorias da busca da Steam → tipo no nosso banco (RF10: só jogos e DLCs)
CATEGORIAS = {998: "jogo", 21: "dlc"}

_RE_LINHA = re.compile(r"<a\s", re.IGNORECASE)
_RE_APPID = re.compile(r'data-ds-appid="(\d+)"')
_RE_PACOTE = re.compile(r"data-ds-packageid=|data-ds-bundleid=")
_RE_TITULO = re.compile(r'<span class="title">(.*?)</span>', re.DOTALL)
_RE_DESCONTO = re.compile(r'data-discount="(\d+)"')
_RE_PRECO_FINAL = re.compile(r'data-price-final="(\d+)"')
_RE_ORIGINAL = re.compile(r'class="discount_original_price">([^<]+)<')
_RE_FINAL_TXT = re.compile(r'class="discount_final_price[^"]*">([^<]+)<')
_RE_TOOLTIP = re.compile(r'data-tooltip-html="([^"]*)"')
_RE_AVALIACOES = re.compile(r"(\d+)% of the ([\d,]+) user reviews")


@dataclass(frozen=True)
class OfertaSteam:
    app_id: int
    titulo: str
    tipo: str                       # 'jogo' ou 'dlc'
    desconto_pct: int
    preco_original: int | None      # centavos (R$)
    preco_atual: int                # centavos (R$)
    avaliacoes_qtd: int | None
    avaliacoes_pct: int | None
    avaliacoes_rotulo: str | None   # ex.: "Very Positive"

    @property
    def titulo_normalizado(self) -> str:
        return normalizar_titulo(self.titulo)

    @property
    def url(self) -> str:
        return f"https://store.steampowered.com/app/{self.app_id}/"

    @property
    def imagem(self) -> str:
        return f"https://cdn.cloudflare.steamstatic.com/steam/apps/{self.app_id}/header.jpg"

    def para_oferta(self) -> Oferta:
        return Oferta(
            fonte="steam", loja="Steam", id_externo=str(self.app_id), titulo=self.titulo,
            moeda="BRL", preco_atual=self.preco_atual, desconto_pct=self.desconto_pct,
            url=self.url, preco_original=self.preco_original, tipo=self.tipo,
            steam_app_id=self.app_id, imagem=self.imagem, avaliacoes_qtd=self.avaliacoes_qtd,
            avaliacoes_pct=self.avaliacoes_pct, avaliacoes_rotulo=self.avaliacoes_rotulo,
        )


def url_busca(categoria: int, inicio: int, quantidade: int = ITENS_POR_PAGINA) -> str:
    return (f"{URL_BUSCA}?specials=1&infinite=1&start={inicio}&count={quantidade}"
            f"&cc=BR&l=english&category1={categoria}")


def ler_resultados(results_html: str, tipo: str) -> list[OfertaSteam]:
    """Converte o HTML de uma página da busca em ofertas. Ignora pacotes e coleções."""
    ofertas: list[OfertaSteam] = []
    for bloco in _RE_LINHA.split(results_html)[1:]:
        tag = bloco[: bloco.find(">")]
        if _RE_PACOTE.search(tag):
            continue                                    # pacote ou coleção (RF10)
        m_app = _RE_APPID.search(tag)
        m_titulo = _RE_TITULO.search(bloco)
        m_desc = _RE_DESCONTO.search(bloco)
        if not (m_app and m_titulo and m_desc):
            continue
        desconto = int(m_desc.group(1))
        if desconto <= 0:
            continue

        m_final = _RE_PRECO_FINAL.search(bloco)
        preco_atual = int(m_final.group(1)) if m_final else None
        if preco_atual is None:
            m_final_txt = _RE_FINAL_TXT.search(bloco)
            preco_atual = preco_para_centavos(m_final_txt.group(1)) if m_final_txt else None
        if preco_atual is None:
            continue
        m_orig = _RE_ORIGINAL.search(bloco)

        qtd = pct = rotulo = None
        m_tip = _RE_TOOLTIP.search(bloco)
        if m_tip:
            tooltip = html_lib.unescape(m_tip.group(1))
            m_av = _RE_AVALIACOES.search(tooltip)
            if m_av:
                pct = int(m_av.group(1))
                qtd = int(m_av.group(2).replace(",", ""))
                rotulo = tooltip.split("<br>")[0].strip() or None

        titulo = limpar_texto(m_titulo.group(1))
        if not titulo:
            continue
        ofertas.append(OfertaSteam(
            app_id=int(m_app.group(1)),
            titulo=titulo,
            tipo=tipo,
            desconto_pct=desconto,
            preco_original=preco_para_centavos(m_orig.group(1)) if m_orig else None,
            preco_atual=preco_atual,
            avaliacoes_qtd=qtd,
            avaliacoes_pct=pct,
            avaliacoes_rotulo=rotulo,
        ))
    return ofertas


@dataclass
class ResultadoColeta:
    ofertas: list[OfertaSteam]
    paginas: int
    total_informado: int


def coletar(cliente: Cliente, categorias: Iterable[int] = CATEGORIAS,
            max_paginas: int | None = None) -> ResultadoColeta:
    """Percorre todas as páginas da busca de promoções, categoria por categoria."""
    vistas: dict[int, OfertaSteam] = {}
    paginas = 0
    total = 0
    for categoria in categorias:
        total_categoria = 0
        for total_categoria, ofertas in _paginas(cliente, categoria, max_paginas):
            paginas += 1
            for oferta in ofertas:
                vistas.setdefault(oferta.app_id, oferta)    # a busca às vezes repete itens
        total += total_categoria
        log.info("Steam (%s): %s itens acumulados.", CATEGORIAS[categoria], len(vistas))
    return ResultadoColeta(ofertas=list(vistas.values()), paginas=paginas, total_informado=total)


def _paginas(cliente: Cliente, categoria: int,
             max_paginas: int | None) -> Iterator[tuple[int, list[OfertaSteam]]]:
    inicio = 0
    lidas = 0
    tipo = CATEGORIAS[categoria]
    while True:
        dados = cliente.get_json(url_busca(categoria, inicio))
        total = int(dados.get("total_count") or 0)
        ofertas = ler_resultados(dados.get("results_html") or "", tipo)
        lidas += 1
        log.info("Steam %s: página %s (início %s de %s) → %s ofertas.",
                 tipo, lidas, inicio, total, len(ofertas))
        yield total, ofertas
        inicio += ITENS_POR_PAGINA
        if inicio >= total or not dados.get("results_html"):
            break
        if max_paginas and lidas >= max_paginas:
            break
