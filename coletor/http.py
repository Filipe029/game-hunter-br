"""Cliente HTTP com pausa entre requisições e novas tentativas (RNF09, RNF14)."""

from __future__ import annotations

import logging
import time
from typing import Any, Callable

import httpx

from .config import CONFIG

log = logging.getLogger(__name__)

_STATUS_TEMPORARIOS = {429, 500, 502, 503, 504}


class ErroColeta(RuntimeError):
    """Falha definitiva ao buscar uma página."""


class Cliente:
    def __init__(self, pausa: float | None = None, tentativas: int | None = None) -> None:
        self.pausa = CONFIG.pausa_requisicoes if pausa is None else pausa
        self.tentativas = tentativas or CONFIG.tentativas
        self._ultima = 0.0
        self._http = httpx.Client(
            timeout=CONFIG.timeout,
            follow_redirects=True,
            headers={"User-Agent": CONFIG.user_agent, "Accept-Language": "pt-BR,pt;q=0.9"},
        )

    def __enter__(self) -> "Cliente":
        return self

    def __exit__(self, *_: Any) -> None:
        self._http.close()

    def _esperar_vez(self) -> None:
        espera = self.pausa - (time.monotonic() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        self._ultima = time.monotonic()

    def get_json(self, url: str, **kwargs: Any) -> Any:
        return self._buscar(url, lambda resposta: resposta.json(), **kwargs)

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        """Resposta completa (corpo e cabeçalhos), com as mesmas pausas e tentativas."""
        return self._buscar(url, lambda resposta: resposta, **kwargs)

    def _buscar(self, url: str, ler: Callable[[httpx.Response], Any], **kwargs: Any) -> Any:
        ultimo_erro: Exception | None = None
        for tentativa in range(1, self.tentativas + 1):
            self._esperar_vez()
            try:
                resposta = self._http.get(url, **kwargs)
                if resposta.status_code in _STATUS_TEMPORARIOS:
                    raise httpx.HTTPStatusError(
                        f"HTTP {resposta.status_code}", request=resposta.request, response=resposta
                    )
                resposta.raise_for_status()
                return ler(resposta)
            except (httpx.TransportError, httpx.HTTPStatusError, ValueError) as erro:
                ultimo_erro = erro
                status = getattr(getattr(erro, "response", None), "status_code", None)
                if status and status not in _STATUS_TEMPORARIOS:
                    break  # erro definitivo (ex.: 404): não adianta tentar de novo
                espera = 3 * 2 ** (tentativa - 1)
                log.warning("Tentativa %s/%s falhou (%s). Nova tentativa em %ss.",
                            tentativa, self.tentativas, erro, espera)
                time.sleep(espera)
        raise ErroColeta(f"Falha ao buscar {url}: {ultimo_erro}")
