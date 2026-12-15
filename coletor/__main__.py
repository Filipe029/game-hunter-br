"""Ponto de entrada: `python -m coletor <fonte>`.

Fontes: steam, cheapshark, gratis (Epic e GamerPower), cambio, detalhes.
Cada uma roda em separado, para que a falha de uma não pare as outras (RNF09).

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
from typing import Callable

import psycopg

from . import amostras, banco
from .config import CONFIG
from .fontes import cambio, cheapshark, gratis, steam, steam_detalhes
from .http import Cliente, ErroColeta
from .modelo import Oferta, Resultado

log = logging.getLogger("coletor")


# ----------------------------------------------------------------------
# Apoio
# ----------------------------------------------------------------------

def _conectar() -> psycopg.Connection | None:
    try:
        return banco.conectar(CONFIG.database_url)
    except banco.ErroConexao as erro:
        log.error("%s", erro)
        return None


def _registrar_falha(fonte: str, mensagem: str) -> None:
    """Grava uma execução com erro (a busca falhou antes de chegar ao banco)."""
    conn = _conectar()
    if conn is None:
        return
    try:
        execucao = banco.iniciar_execucao(conn, fonte)
        banco.finalizar_execucao(conn, execucao, "erro", mensagem=mensagem[:2000])
    except Exception:
        log.exception("Não foi possível registrar a falha no banco.")
    finally:
        conn.close()


def _mostrar(ofertas: list[Oferta]) -> None:
    for o in sorted(ofertas, key=lambda x: -(x.avaliacoes_qtd or 0))[:15]:
        moeda = "R$" if o.moeda == "BRL" else "US$"
        print(f"{o.desconto_pct:>3}%  {moeda:>3} {o.preco_atual / 100:>8.2f}  "
              f"{(o.avaliacoes_qtd or 0):>9,}  {o.tipo:<4}  {o.titulo}")
    print(f"\nTotal: {len(ofertas)} ofertas (nada foi gravado: modo --simular).")


# ----------------------------------------------------------------------
# Coleta de ofertas (qualquer fonte)
# ----------------------------------------------------------------------

def gravar_coleta(fonte: str, buscar: Callable[[], Resultado], *, simular: bool,
                  parcial: bool = False, verificar_media: bool = True, minimo_itens: int = 1,
                  antes_de_gravar: Callable[[psycopg.Connection], None] | None = None) -> int:
    """Busca, confere e grava as ofertas de uma fonte, registrando a execução (RF11)."""
    inicio = time.monotonic()
    try:
        resultado = buscar()
    except Exception as erro:
        log.exception("%s: falha na busca.", fonte)
        if not simular:
            _registrar_falha(fonte, f"Falha na busca: {erro}")
        return 1
    ofertas = resultado.ofertas
    log.info("%s: %s ofertas em %s páginas (%.0fs).", fonte, len(ofertas), resultado.paginas,
             time.monotonic() - inicio)
    if simular:
        _mostrar(ofertas)
        return 0

    conn = _conectar()
    if conn is None:
        return 1
    execucao = banco.iniciar_execucao(conn, fonte)
    try:
        if len(ofertas) < minimo_itens:
            banco.finalizar_execucao(conn, execucao, "erro", paginas=resultado.paginas,
                                     mensagem="Nenhuma oferta lida: o formato da fonte mudou?")
            log.error("%s: nenhuma oferta lida.", fonte)
            return 1
        if antes_de_gravar:
            antes_de_gravar(conn)

        # Coleta parcial (--max-paginas) ou suspeita não encerra ofertas por ausência
        media = banco.media_itens_recentes(conn, fonte) if verificar_media else None
        suspeita = media is not None and len(ofertas) < media * CONFIG.fracao_minima_itens
        est = banco.gravar_ofertas(conn, fonte, ofertas, encerrar_ausentes=not (parcial or suspeita))

        avisos = list(resultado.avisos)
        if est.ignoradas:
            avisos.append(f"{est.ignoradas} ofertas ignoradas (loja desconhecida, sem título ou vencidas)")
        if suspeita:
            msg = (f"Coleta com {len(ofertas)} itens, abaixo de "
                   f"{CONFIG.fracao_minima_itens:.0%} da média ({media:.0f}). "
                   "Ofertas ausentes não foram encerradas.")
            banco.finalizar_execucao(conn, execucao, "alerta", paginas=resultado.paginas,
                                     est=est, mensagem="; ".join([msg, *avisos]))
            log.warning(msg)
            return 1
        if parcial:
            avisos.insert(0, "Coleta parcial (--max-paginas): nada foi encerrado por ausência")
        banco.finalizar_execucao(conn, execucao, "ok", paginas=resultado.paginas, est=est,
                                 mensagem="; ".join(avisos) or None)
        log.info("%s: %s novas, %s com preço alterado, %s encerradas.",
                 fonte, est.novas, est.alteradas, est.encerradas)
        for aviso in avisos:
            log.warning("%s: %s", fonte, aviso)
        return 0
    except Exception as erro:  # registra e repassa o código de erro
        log.exception("%s: falha ao gravar.", fonte)
        try:
            conn.rollback()
            banco.finalizar_execucao(conn, execucao, "erro", paginas=resultado.paginas,
                                     mensagem=str(erro)[:2000])
        except Exception:
            log.exception("Não foi possível registrar a falha no banco.")
        return 1
    finally:
        conn.close()


def coletar_steam(max_paginas: int | None, simular: bool) -> int:
    def buscar() -> Resultado:
        with Cliente() as cliente:
            r = steam.coletar(cliente, max_paginas=max_paginas)
        log.info("A Steam informou %s itens.", r.total_informado)
        return Resultado(ofertas=[o.para_oferta() for o in r.ofertas], paginas=r.paginas,
                         total_informado=r.total_informado)
    return gravar_coleta("steam", buscar, simular=simular, parcial=max_paginas is not None)


def coletar_cheapshark(max_paginas: int | None, simular: bool) -> int:
    lojas: list[cheapshark.LojaCheapShark] = []

    def buscar() -> Resultado:
        with Cliente() as cliente:
            lojas.extend(cheapshark.buscar_lojas(cliente))
            return cheapshark.coletar(cliente, lojas, max_paginas=max_paginas)

    def cadastrar_lojas(conn: psycopg.Connection) -> None:
        banco.gravar_lojas_cheapshark(conn, [(l.id, l.nome) for l in lojas])

    return gravar_coleta("cheapshark", buscar, simular=simular, parcial=max_paginas is not None,
                         antes_de_gravar=cadastrar_lojas)


def coletar_gratis(simular: bool) -> int:
    def epic() -> Resultado:
        with Cliente() as cliente:
            return gratis.coletar_epic(cliente)

    def gamerpower() -> Resultado:
        with Cliente() as cliente:
            return gratis.coletar_gamerpower(cliente)

    # Fontes pequenas: a comparação com a média não se aplica. A Epic pode,
    # entre uma promoção e outra, não ter nenhum jogo grátis.
    codigos = [
        gravar_coleta("epic", epic, simular=simular, verificar_media=False, minimo_itens=0),
        gravar_coleta("gamerpower", gamerpower, simular=simular, verificar_media=False),
    ]
    return max(codigos)


# ----------------------------------------------------------------------
# Cotação do dólar (RF09)
# ----------------------------------------------------------------------

def coletar_cambio(simular: bool) -> int:
    try:
        with Cliente() as cliente:
            cotacoes = cambio.buscar(cliente)
    except ErroColeta as erro:
        log.error("Câmbio: %s", erro)
        if not simular:
            _registrar_falha("cambio", str(erro))
        return 1
    for dia, valor in cotacoes:
        log.info("Câmbio: %s → US$ 1 = R$ %s", dia.isoformat(), valor)
    if simular:
        return 0
    if not cotacoes:
        _registrar_falha("cambio", "Nenhuma cotação lida: o formato do Banco Central mudou?")
        return 1
    conn = _conectar()
    if conn is None:
        return 1
    try:
        execucao = banco.iniciar_execucao(conn, "cambio")
        quantidade = banco.gravar_cotacoes(conn, cotacoes)
        banco.finalizar_execucao(conn, execucao, "ok", paginas=1,
                                 est=banco.Estatisticas(itens=quantidade))
        return 0
    finally:
        conn.close()


# ----------------------------------------------------------------------
# Detalhes dos jogos (RF08)
# ----------------------------------------------------------------------

def coletar_detalhes(limite: int, apps: list[int] | None, simular: bool) -> int:
    conn = None
    if not (simular and apps):
        conn = _conectar()
        if conn is None:
            return 1
    try:
        app_ids = apps or banco.jogos_para_detalhar(conn, limite)
        execucao = None if simular else banco.iniciar_execucao(conn, "detalhes")
        processados = sem_dados = falhas_seguidas = 0
        parada: str | None = None
        with Cliente() as cliente:
            for app_id in app_ids:
                try:
                    dados = cliente.get_json(steam_detalhes.URL_DETALHES.format(app_id))
                except ErroColeta as erro:
                    falhas_seguidas += 1
                    log.warning("Detalhes de %s: %s", app_id, erro)
                    if falhas_seguidas >= 3:          # provável limite da Steam: para por hoje
                        parada = f"Parou após 3 falhas seguidas (limite da Steam?): {erro}"
                        break
                    continue
                falhas_seguidas = 0
                detalhes = steam_detalhes.ler_detalhes(dados, app_id)
                deck = None
                if detalhes is not None:
                    try:
                        deck = steam_detalhes.ler_deck(
                            cliente.get_json(steam_detalhes.URL_DECK.format(app_id)))
                    except ErroColeta as erro:
                        log.warning("Steam Deck de %s: %s", app_id, erro)
                processados += 1
                sem_dados += detalhes is None
                if simular:
                    print(app_id, detalhes, deck, sep="\n  ")
                else:
                    banco.gravar_detalhes(conn, app_id, detalhes, deck)

        log.info("Detalhes: %s de %s jogos (%s sem dados na Steam).",
                 processados, len(app_ids), sem_dados)
        if execucao is not None:
            mensagem = "; ".join(m for m in (
                parada, f"{sem_dados} jogos sem dados na Steam" if sem_dados else None) if m)
            banco.finalizar_execucao(conn, execucao, "ok", est=banco.Estatisticas(itens=processados),
                                     mensagem=mensagem or None)
        if parada:
            log.warning(parada)
        return 0
    except Exception as erro:
        log.exception("Detalhes: falha.")
        if conn is not None and not simular:
            conn.rollback()
            _registrar_falha("detalhes", str(erro))
        return 1
    finally:
        if conn is not None:
            conn.close()


# ----------------------------------------------------------------------
# Linha de comando
# ----------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coletor", description="Coletor do Game Hunter BR")
    sub = parser.add_subparsers(dest="fonte", required=True)

    def comando(nome: str, ajuda: str, paginas: bool = False) -> argparse.ArgumentParser:
        p = sub.add_parser(nome, help=ajuda)
        p.add_argument("--simular", action="store_true",
                       help="Só busca e mostra; não grava no banco.")
        if paginas:
            p.add_argument("--max-paginas", type=int, default=None,
                           help="Limita as páginas (testes). Não encerra ofertas.")
        return p

    comando("steam", "Promoções da Steam (RF01)", paginas=True)
    comando("cheapshark", "Ofertas das outras lojas pelo CheapShark (RF02)", paginas=True)
    comando("gratis", "Jogos grátis da Epic e do GamerPower (RF03)")
    comando("cambio", "Cotação do dólar do Banco Central (RF09)")
    p_detalhes = comando("detalhes", "Detalhes dos jogos pela Steam (RF08)")
    p_detalhes.add_argument("--limite", type=int, default=300,
                            help="Máximo de jogos nesta rodada (padrão: 300).")
    p_detalhes.add_argument("--apps", type=lambda t: [int(x) for x in t.split(",")],
                            help="AppIDs específicos, separados por vírgula.")
    p_amostras = sub.add_parser("amostras",
                                help="Salva respostas reais das fontes (exemplos para os testes)")
    p_amostras.add_argument("--destino", type=Path, default=Path("amostras"))
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.fonte == "steam":
        return coletar_steam(args.max_paginas, args.simular)
    if args.fonte == "cheapshark":
        return coletar_cheapshark(args.max_paginas, args.simular)
    if args.fonte == "gratis":
        return coletar_gratis(args.simular)
    if args.fonte == "cambio":
        return coletar_cambio(args.simular)
    if args.fonte == "detalhes":
        return coletar_detalhes(args.limite, args.apps, args.simular)
    if args.fonte == "amostras":
        return 1 if amostras.capturar(args.destino) else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
