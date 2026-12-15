"use client";

import { useRouter } from "next/navigation";
import { useMemo, useRef, useState, useTransition, type ReactNode } from "react";

import {
  contarFiltros,
  DESCONTO_PADRAO,
  filtrosPadrao,
  filtrosParaUrl,
  NOMES_ORDEM,
  NOMES_PLATAFORMA,
  ORDENS,
  PLATAFORMAS,
  type Filtros,
  type Ordem,
  type Plataforma,
} from "@/lib/filtros";
import { formatarNumero } from "@/lib/formato";
import type { OpcoesFiltro } from "@/lib/tipos";

import { IconeFechar, IconeFiltro, IconeGrade, IconeLista } from "./Icones";
import { LegendaFaixas } from "./SeloDesconto";
import { useVisao } from "./useVisao";

/** Navega para os novos filtros sem rolar a página (o endereço guarda tudo, RF17). */
function useAplicar() {
  const router = useRouter();
  const [pendente, iniciar] = useTransition();
  const aplicar = (f: Filtros) => iniciar(() => router.push(filtrosParaUrl(f), { scroll: false }));
  return { aplicar, pendente };
}

function Grupo({ titulo, children, id }: { titulo: string; children: ReactNode; id?: string }) {
  return (
    <fieldset className="border-b border-borda py-4 last:border-0" aria-labelledby={id}>
      <legend id={id} className="mb-2.5 text-[11px] font-semibold tracking-[0.08em] text-suave uppercase">
        {titulo}
      </legend>
      {children}
    </fieldset>
  );
}

function Caixa({ marcado, onChange, children }: { marcado: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <label className="flex min-h-9 cursor-pointer items-center justify-between gap-3 text-sm">
      <span>{children}</span>
      <input
        type="checkbox"
        checked={marcado}
        onChange={(e) => onChange(e.target.checked)}
        className="size-4 accent-[var(--lime)]"
      />
    </label>
  );
}

function Chave({ marcado, onChange, children }: { marcado: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <label className="flex min-h-10 cursor-pointer items-center justify-between gap-3 text-sm">
      <span>{children}</span>
      <input type="checkbox" role="switch" checked={marcado} onChange={(e) => onChange(e.target.checked)} className="peer sr-only" />
      <span
        aria-hidden="true"
        className="relative h-6 w-11 shrink-0 rounded-full bg-surface-2 ring-1 ring-borda transition peer-checked:bg-lima peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-[var(--lime-text)] after:absolute after:top-1 after:left-1 after:size-4 after:rounded-full after:bg-suave after:transition peer-checked:after:translate-x-5 peer-checked:after:bg-sobre-lima"
      />
    </label>
  );
}

/** Campo numérico que só aplica ao sair do campo ou apertar Enter. */
function CampoNumero({
  rotulo, valor, prefixo, aoAplicar, max,
}: { rotulo: string; valor: number | null; prefixo?: string; aoAplicar: (v: number | null) => void; max: number }) {
  const [texto, setTexto] = useState(valor?.toString() ?? "");
  // O valor mudou fora daqui (ex.: "Limpar filtros"): atualiza o campo
  const [anterior, setAnterior] = useState(valor);
  if (valor !== anterior) {
    setAnterior(valor);
    setTexto(valor?.toString() ?? "");
  }
  const aplicar = () => {
    const n = texto.trim() === "" ? null : Math.min(max, Math.max(0, Math.round(Number(texto))));
    if (n !== valor && !Number.isNaN(n)) aoAplicar(n);
  };
  return (
    <label className="flex items-center gap-2 rounded-[10px] border border-borda bg-surface-2 px-3 focus-within:border-lima">
      {prefixo && <span className="text-sm text-suave">{prefixo}</span>}
      <input
        type="number"
        inputMode="numeric"
        min={0}
        max={max}
        aria-label={rotulo}
        placeholder="Sem limite"
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        onBlur={aplicar}
        onKeyDown={(e) => e.key === "Enter" && aplicar()}
        className="numero h-10 w-full bg-transparent text-sm outline-none"
      />
    </label>
  );
}

/** Controle deslizante que aplica depois que o usuário para de mexer. */
function Deslizante({
  rotulo, valor, aoAplicar, sufixo = "%", min = 0, max = 95, passo = 5,
}: { rotulo: string; valor: number; aoAplicar: (v: number) => void; sufixo?: string; min?: number; max?: number; passo?: number }) {
  const [local, setLocal] = useState(valor);
  const [anterior, setAnterior] = useState(valor);
  if (valor !== anterior) {
    setAnterior(valor);
    setLocal(valor);
  }
  const espera = useRef<ReturnType<typeof setTimeout>>(undefined);
  return (
    <div>
      <div className="mb-1 flex justify-end">
        <span className="numero text-sm font-bold text-lima-texto">
          {local === 0 ? "Qualquer" : `${local}${sufixo}`}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={passo}
        value={local}
        aria-label={rotulo}
        aria-valuetext={`${local}${sufixo}`}
        onChange={(e) => {
          const v = Number(e.target.value);
          setLocal(v);
          clearTimeout(espera.current);
          espera.current = setTimeout(() => aoAplicar(v), 450);
        }}
        className="w-full accent-[var(--lime)]"
      />
    </div>
  );
}

export function PainelFiltros({ filtros, opcoes }: { filtros: Filtros; opcoes: OpcoesFiltro }) {
  const { aplicar, pendente } = useAplicar();
  const [todasLojas, setTodasLojas] = useState(false);
  const [buscaGenero, setBuscaGenero] = useState("");
  const mudar = (parcial: Partial<Filtros>) => aplicar({ ...filtros, ...parcial });
  const alternar = <T,>(lista: T[], item: T, ligar: boolean) =>
    ligar ? [...lista, item] : lista.filter((x) => x !== item);

  const lojas = todasLojas ? opcoes.lojas : opcoes.lojas.slice(0, 6);
  const generos = useMemo(() => {
    const todos = [...opcoes.generos, ...opcoes.tags].filter(
      (g, i, arr) => arr.findIndex((x) => x.nome === g.nome) === i,
    );
    const termo = buscaGenero.trim().toLowerCase();
    const achados = termo ? todos.filter((g) => g.nome.toLowerCase().includes(termo)) : todos.slice(0, 14);
    const marcados = todos.filter((g) => filtros.generos.includes(g.nome) && !achados.includes(g));
    return [...marcados, ...achados];
  }, [opcoes, buscaGenero, filtros.generos]);

  return (
    <div className={`transition-opacity ${pendente ? "opacity-60" : ""}`} aria-busy={pendente}>
      <Grupo titulo="Lojas" id="f-lojas">
        {lojas.map((l) => (
          <Caixa key={l.id} marcado={filtros.lojas.includes(l.id)} onChange={(v) => mudar({ lojas: alternar(filtros.lojas, l.id, v) })}>
            {l.nome} <span className="numero text-xs text-suave">{formatarNumero(l.qtd)}</span>
          </Caixa>
        ))}
        {opcoes.lojas.length > 6 && (
          <button type="button" onClick={() => setTodasLojas(!todasLojas)} className="mt-1 text-xs font-bold tracking-wider text-lima-texto uppercase">
            {todasLojas ? "Mostrar menos" : `+ ${opcoes.lojas.length - 6} mais`}
          </button>
        )}
      </Grupo>

      <Grupo titulo="Desconto mínimo" id="f-desconto">
        <Deslizante rotulo="Desconto mínimo" valor={filtros.descontoMin} aoAplicar={(v) => mudar({ descontoMin: v })} />
      </Grupo>

      <Grupo titulo="Preço máximo" id="f-preco">
        <CampoNumero rotulo="Preço máximo em reais" prefixo="R$" valor={filtros.precoMax} max={100000} aoAplicar={(v) => mudar({ precoMax: v })} />
      </Grupo>

      <Grupo titulo="Tipo" id="f-tipo">
        <div className="grid grid-cols-3 gap-1 rounded-[10px] border border-borda bg-surface-2 p-1" role="radiogroup" aria-label="Tipo">
          {([null, "jogo", "dlc"] as const).map((t) => (
            <button
              key={t ?? "todos"}
              type="button"
              role="radio"
              aria-checked={filtros.tipo === t}
              onClick={() => mudar({ tipo: t })}
              className={`h-9 rounded-md text-sm font-medium transition ${filtros.tipo === t ? "bg-surface text-texto shadow-sm" : "text-suave hover:text-texto"}`}
            >
              {t === null ? "Todos" : t === "jogo" ? "Jogo" : "DLC"}
            </button>
          ))}
        </div>
      </Grupo>

      <Grupo titulo="Avaliações" id="f-aval">
        <p className="mb-1 text-xs text-suave">Mínimo de positivas</p>
        <Deslizante rotulo="Mínimo de avaliações positivas" valor={filtros.avaliacaoMin ?? 0} aoAplicar={(v) => mudar({ avaliacaoMin: v || null })} />
        <p className="mt-3 mb-1 text-xs text-suave">Mínimo de avaliações</p>
        <CampoNumero rotulo="Número mínimo de avaliações" valor={filtros.avaliacoesQtdMin} max={100_000_000} aoAplicar={(v) => mudar({ avaliacoesQtdMin: v })} />
      </Grupo>

      <Grupo titulo="Gênero ou tag" id="f-genero">
        <input
          type="search"
          placeholder="Buscar gênero ou tag…"
          aria-label="Buscar gênero ou tag"
          value={buscaGenero}
          onChange={(e) => setBuscaGenero(e.target.value)}
          className="mb-2.5 h-9 w-full rounded-[10px] border border-borda bg-surface-2 px-3 text-sm outline-none focus:border-lima"
        />
        <div className="flex flex-wrap gap-1.5">
          {generos.map((g) => {
            const ativo = filtros.generos.includes(g.nome);
            return (
              <button
                key={g.nome}
                type="button"
                aria-pressed={ativo}
                onClick={() => mudar({ generos: alternar(filtros.generos, g.nome, !ativo) })}
                className={`min-h-8 rounded-full px-3 text-xs font-medium transition ${ativo ? "bg-lima text-sobre-lima" : "bg-surface-2 text-suave hover:text-texto"}`}
              >
                {g.nome}
              </button>
            );
          })}
          {!generos.length && <p className="text-xs text-suave">Nenhum gênero encontrado.</p>}
        </div>
      </Grupo>

      <Grupo titulo="Plataforma" id="f-plat">
        {PLATAFORMAS.map((p: Plataforma) => (
          <Caixa key={p} marcado={filtros.plataformas.includes(p)} onChange={(v) => mudar({ plataformas: alternar(filtros.plataformas, p, v) })}>
            {NOMES_PLATAFORMA[p]}
            {p === "steam_deck" && <span className="text-xs text-suave"> (verificado ou jogável)</span>}
          </Caixa>
        ))}
      </Grupo>

      <div className="pt-3">
        <Chave marcado={filtros.soMenor} onChange={(v) => mudar({ soMenor: v })}>Só menor preço histórico</Chave>
        <Chave marcado={filtros.soNovas} onChange={(v) => mudar({ soNovas: v })}>Só ofertas novas (24 h)</Chave>
      </div>
    </div>
  );
}

/** No celular, os filtros abrem numa gaveta por baixo (<dialog> nativo: foco preso e Esc fecha). */
export function GavetaFiltros({ filtros, opcoes }: { filtros: Filtros; opcoes: OpcoesFiltro }) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const { aplicar } = useAplicar();
  const qtd = contarFiltros(filtros);
  return (
    <>
      <button
        type="button"
        onClick={() => dialogo.current?.showModal()}
        className="flex h-10 items-center gap-2 rounded-[10px] border border-borda bg-surface px-3 text-sm font-semibold lg:hidden"
      >
        <IconeFiltro />
        Filtros
        {qtd > 0 && <span className="numero rounded-full bg-lima px-1.5 text-xs text-sobre-lima">{qtd}</span>}
      </button>
      <dialog
        ref={dialogo}
        aria-labelledby="titulo-gaveta"
        onClick={(e) => e.target === dialogo.current && dialogo.current.close()}
        className="m-0 mt-auto max-h-[80vh] w-full max-w-none rounded-t-2xl border-t border-borda bg-surface p-0 text-texto backdrop:bg-black/60 lg:hidden"
      >
        <div className="flex max-h-[80vh] flex-col">
          <div className="flex items-center justify-between border-b border-borda px-5 py-3">
            <h2 id="titulo-gaveta" className="font-display text-lg font-semibold">Filtros</h2>
            <button type="button" aria-label="Fechar filtros" onClick={() => dialogo.current?.close()} className="flex size-10 items-center justify-center rounded-full hover:bg-surface-2">
              <IconeFechar />
            </button>
          </div>
          <div className="overflow-y-auto px-5">
            <PainelFiltros filtros={filtros} opcoes={opcoes} />
          </div>
          <div className="flex gap-3 border-t border-borda px-5 py-3">
            <button type="button" onClick={() => aplicar({ ...filtrosPadrao(), busca: filtros.busca, ordem: filtros.ordem })} className="h-11 flex-1 rounded-[10px] text-sm font-bold tracking-wider text-suave uppercase">
              Limpar
            </button>
            <button type="button" onClick={() => dialogo.current?.close()} className="h-11 flex-[2] rounded-[10px] bg-lima text-sm font-bold tracking-wider text-sobre-lima uppercase">
              Ver ofertas
            </button>
          </div>
        </div>
      </dialog>
    </>
  );
}

/** Ordenação, cards/lista e os filtros ativos como etiquetas removíveis. */
export function BarraResultados({ filtros, opcoes }: { filtros: Filtros; opcoes: OpcoesFiltro }) {
  const { aplicar } = useAplicar();
  const [visao, setVisao] = useVisao();
  const mudar = (parcial: Partial<Filtros>) => aplicar({ ...filtros, ...parcial });
  const nomeLoja = (id: number) => opcoes.lojas.find((l) => l.id === id)?.nome ?? `Loja ${id}`;

  const etiquetas: { rotulo: string; remover: () => void }[] = [
    ...(filtros.busca ? [{ rotulo: `Busca: ${filtros.busca}`, remover: () => mudar({ busca: null, ordem: "popular" as Ordem }) }] : []),
    ...filtros.lojas.map((id) => ({ rotulo: nomeLoja(id), remover: () => mudar({ lojas: filtros.lojas.filter((x) => x !== id) }) })),
    ...(filtros.descontoMin !== DESCONTO_PADRAO ? [{ rotulo: `Desconto ≥ ${filtros.descontoMin}%`, remover: () => mudar({ descontoMin: DESCONTO_PADRAO }) }] : []),
    ...(filtros.precoMax != null ? [{ rotulo: `Até R$ ${filtros.precoMax}`, remover: () => mudar({ precoMax: null }) }] : []),
    ...(filtros.tipo ? [{ rotulo: filtros.tipo === "dlc" ? "DLC" : "Jogo", remover: () => mudar({ tipo: null }) }] : []),
    ...(filtros.avaliacaoMin != null ? [{ rotulo: `≥ ${filtros.avaliacaoMin}% positivas`, remover: () => mudar({ avaliacaoMin: null }) }] : []),
    ...(filtros.avaliacoesQtdMin != null ? [{ rotulo: `≥ ${formatarNumero(filtros.avaliacoesQtdMin)} avaliações`, remover: () => mudar({ avaliacoesQtdMin: null }) }] : []),
    ...filtros.generos.map((g) => ({ rotulo: g, remover: () => mudar({ generos: filtros.generos.filter((x) => x !== g) }) })),
    ...filtros.plataformas.map((p) => ({ rotulo: NOMES_PLATAFORMA[p], remover: () => mudar({ plataformas: filtros.plataformas.filter((x) => x !== p) }) })),
    ...(filtros.soMenor ? [{ rotulo: "Menor preço histórico", remover: () => mudar({ soMenor: false }) }] : []),
    ...(filtros.soNovas ? [{ rotulo: "Novas (24 h)", remover: () => mudar({ soNovas: false }) }] : []),
  ];
  const ordens = ORDENS.filter((o) => o !== "relevancia" || filtros.busca);

  return (
    <div className="mb-5 space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <GavetaFiltros filtros={filtros} opcoes={opcoes} />
        <div className="ml-auto flex items-center gap-3">
          <LegendaFaixas />
          <label className="flex h-10 items-center gap-1 rounded-[10px] border border-borda bg-surface px-3 text-sm">
            <span className="hidden text-suave sm:inline">Ordenar:</span>
            <select
              value={filtros.ordem}
              onChange={(e) => mudar({ ordem: e.target.value as Ordem })}
              aria-label="Ordenar"
              className="bg-transparent font-medium outline-none"
            >
              {ordens.map((o) => (
                <option key={o} value={o} className="bg-surface">{NOMES_ORDEM[o]}</option>
              ))}
            </select>
          </label>
          <div className="flex rounded-[10px] border border-borda bg-surface p-1" role="radiogroup" aria-label="Modo de exibição">
            {(["cards", "lista"] as const).map((v) => (
              <button
                key={v}
                type="button"
                role="radio"
                aria-checked={visao === v}
                aria-label={v === "cards" ? "Cards" : "Lista compacta"}
                onClick={() => setVisao(v)}
                className={`flex size-8 items-center justify-center rounded-md ${visao === v ? "bg-surface-2 text-lima-texto" : "text-suave"}`}
              >
                {v === "cards" ? <IconeGrade /> : <IconeLista />}
              </button>
            ))}
          </div>
        </div>
      </div>
      {etiquetas.length > 0 && (
        <ul className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 sm:flex-wrap" aria-label="Filtros ativos">
          {etiquetas.map((e) => (
            <li key={e.rotulo} className="shrink-0">
              <button
                type="button"
                onClick={e.remover}
                className="flex h-8 items-center gap-1.5 rounded-full border border-borda bg-surface px-3 text-xs font-medium hover:border-lima"
                aria-label={`Remover filtro ${e.rotulo}`}
              >
                {e.rotulo} <IconeFechar tamanho={12} />
              </button>
            </li>
          ))}
          <li className="shrink-0">
            <button
              type="button"
              onClick={() => aplicar(filtrosPadrao())}
              className="h-8 px-2 text-xs font-bold tracking-wider text-lima-texto uppercase"
            >
              Limpar filtros
            </button>
          </li>
        </ul>
      )}
    </div>
  );
}
