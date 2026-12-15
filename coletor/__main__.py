"""Ponto de entrada: `python -m coletor steam`.

Códigos de saída: 0 = ok; 1 = coleta suspeita (alerta) ou erro. Uma saída
diferente de 0 faz o GitHub Actions marcar a execução como falha e avisar
o dono do repositório (RF41).
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

from . import amostras, banco
from .config import CONFIG
from .fontes import steam
from .http import Cliente

log = logging.getLogger("coletor")


def coletar_steam(max_paginas: int | None, simular: bool) -> int:
    inicio = time.monotonic()
    with Cliente() as cliente:
        resultado = steam.coletar(cliente, max_paginas=max_paginas)
    ofertas = resultado.ofertas
    log.info("Steam: %s ofertas em %s páginas (%.0fs). A Steam informou %s itens.",
             len(ofertas), resultado.paginas, time.monotonic() - inicio,
             resultado.total_informado)

    if simular:
        for o in sorted(ofertas, key=lambda x: -(x.avaliacoes_qtd or 0))[:15]:
            print(f"{o.desconto_pct:>3}%  R$ {o.preco_atual / 100:>8.2f}  "
                  f"{(o.avaliacoes_qtd or 0):>9,}  {o.tipo:<4}  {o.titulo}")
        print(f"\nTotal: {len(ofertas)} ofertas (nada foi gravado: modo --simular).")
        return 0

    try:
        conn = banco.conectar(CONFIG.database_url)
    except banco.ErroConexao as erro:
        log.error("%s", erro)
        return 1
    execucao = banco.iniciar_execucao(conn, "steam")
    try:
        if not ofertas:
            banco.finalizar_execucao(conn, execucao, "erro", paginas=resultado.paginas,
                                     mensagem="Nenhuma oferta lida: o formato da Steam mudou?")
            log.error("Nenhuma oferta lida.")
            return 1

        # Coleta parcial (ou teste com --max-paginas) não encerra ofertas
        media = banco.media_itens_recentes(conn, "steam")
        suspeita = media is not None and len(ofertas) < media * CONFIG.fracao_minima_itens
        parcial = max_paginas is not None or suspeita

        est = banco.gravar_ofertas_steam(conn, ofertas, encerrar_ausentes=not parcial)

        if suspeita:
            msg = (f"Coleta com {len(ofertas)} itens, abaixo de "
                   f"{CONFIG.fracao_minima_itens:.0%} da média ({media:.0f}). "
                   "Ofertas ausentes não foram encerradas.")
            banco.finalizar_execucao(conn, execucao, "alerta", paginas=resultado.paginas,
                                     est=est, mensagem=msg)
            log.warning(msg)
            return 1

        msg = "Coleta parcial (--max-paginas): nada foi encerrado." if parcial else None
        banco.finalizar_execucao(conn, execucao, "ok", paginas=resultado.paginas, est=est,
                                 mensagem=msg)
        log.info("Gravado: %s novas, %s com preço alterado, %s encerradas.",
                 est.novas, est.alteradas, est.encerradas)
        return 0
    except Exception as erro:  # registra e repassa o código de erro
        log.exception("Falha na coleta.")
        try:
            banco.finalizar_execucao(conn, execucao, "erro", paginas=resultado.paginas,
                                     mensagem=str(erro)[:2000])
        except Exception:
            log.exception("Não foi possível registrar a falha no banco.")
        return 1
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coletor", description="Coletor do Game Hunter BR")
    sub = parser.add_subparsers(dest="fonte", required=True)
    p_steam = sub.add_parser("steam", help="Coleta as promoções da Steam")
    p_steam.add_argument("--max-paginas", type=int, default=None,
                         help="Limita as páginas por categoria (testes). Não encerra ofertas.")
    p_steam.add_argument("--simular", action="store_true",
                         help="Só busca e mostra; não grava no banco.")
    p_amostras = sub.add_parser("amostras",
                                help="Salva respostas reais das fontes (exemplos para os testes)")
    p_amostras.add_argument("--destino", type=Path, default=Path("amostras"))
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.fonte == "steam":
        return coletar_steam(args.max_paginas, args.simular)
    if args.fonte == "amostras":
        return 1 if amostras.capturar(args.destino) else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
