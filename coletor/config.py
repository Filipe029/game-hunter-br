"""Configurações lidas de variáveis de ambiente (ou do arquivo .env em desenvolvimento)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _carregar_env_local() -> None:
    """Lê um .env na raiz do projeto, se existir (só para desenvolvimento local)."""
    arquivo = Path(__file__).resolve().parent.parent / ".env"
    if not arquivo.exists():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


_carregar_env_local()


@dataclass(frozen=True)
class Config:
    database_url: str = os.environ.get("DATABASE_URL", "")
    # Pausa entre requisições à Steam, em segundos (boa convivência, RNF14)
    pausa_requisicoes: float = float(os.environ.get("PAUSA_REQUISICOES", "1.5"))
    tentativas: int = int(os.environ.get("TENTATIVAS", "4"))
    timeout: float = float(os.environ.get("TIMEOUT", "30"))
    user_agent: str = os.environ.get(
        "USER_AGENT",
        "GameHunterBR/0.1 (+https://github.com/Filipe029/game-hunter-br)",
    )
    # Abaixo desta fração da média recente, a coleta é tratada como suspeita
    # e NÃO encerra ofertas (evita "apagar" promoções por uma falha parcial).
    fracao_minima_itens: float = float(os.environ.get("FRACAO_MINIMA_ITENS", "0.5"))


CONFIG = Config()
