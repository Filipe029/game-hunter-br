"""Cotação do dólar (RF09): série 1 do SGS do Banco Central (dólar comercial, venda).

É a fonte oficial, grátis e sem chave. Só há cotação em dias úteis; nos outros
dias vale a do último dia útil (o banco usa a mais recente até a data).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from ..http import Cliente

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados/ultimos/5?formato=json"


def ler_cotacoes(dados: Any) -> list[tuple[date, Decimal]]:
    """[{"data": "14/12/2026", "valor": "5.7686"}, ...] → [(date, Decimal)]."""
    cotacoes: list[tuple[date, Decimal]] = []
    for item in dados if isinstance(dados, list) else []:
        try:
            dia = datetime.strptime(item["data"], "%d/%m/%Y").date()
            valor = Decimal(str(item["valor"]))
        except (KeyError, TypeError, ValueError, InvalidOperation):
            continue
        if valor > 0:
            cotacoes.append((dia, valor))
    return cotacoes


def buscar(cliente: Cliente) -> list[tuple[date, Decimal]]:
    return ler_cotacoes(cliente.get_json(URL))
