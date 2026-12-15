"""Formato comum das ofertas de todas as fontes, pronto para gravar no banco."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .texto import normalizar_titulo


@dataclass(frozen=True)
class Oferta:
    fonte: str                      # 'steam', 'cheapshark', 'epic', 'gamerpower'
    loja: str                       # nome da loja, ou "cheapshark:<storeID>"
    id_externo: str                 # único dentro da loja
    titulo: str
    moeda: str                      # 'BRL' ou 'USD'
    preco_atual: int                # centavos
    desconto_pct: int
    url: str
    preco_original: int | None = None
    tipo: str = "jogo"              # 'jogo' ou 'dlc' (RF10)
    steam_app_id: int | None = None  # liga a mesma obra entre lojas (RN02)
    imagem: str | None = None
    expira_em: datetime | None = None
    avaliacoes_qtd: int | None = None
    avaliacoes_pct: int | None = None
    avaliacoes_rotulo: str | None = None

    @property
    def titulo_normalizado(self) -> str:
        return normalizar_titulo(self.titulo)


def loja_cheapshark(store_id: str) -> str:
    """Chave de uma loja pelo ID do CheapShark (o banco troca pelo ID da loja)."""
    return f"cheapshark:{store_id}"


@dataclass
class Resultado:
    """O que uma coleta trouxe, antes de gravar."""
    ofertas: list[Oferta] = field(default_factory=list)
    paginas: int = 0
    total_informado: int | None = None
    avisos: list[str] = field(default_factory=list)
