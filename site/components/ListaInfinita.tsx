"use client";

import { useEffect, useRef, useState } from "react";

import { parametrosVitrine, type Cursor, type Filtros } from "@/lib/filtros";
import { supabase } from "@/lib/supabase";
import type { ItemVitrine } from "@/lib/tipos";

import { CardJogo, LinhaJogo } from "./CardJogo";
import { useVisao } from "./useVisao";

const TAMANHO_PAGINA = 24;

export function Radar({ tamanho = 28 }: { tamanho?: number }) {
  return (
    <span
      className="relative inline-block overflow-hidden rounded-full border border-[var(--lime-soft-border)]"
      style={{ width: tamanho, height: tamanho }}
      aria-hidden="true"
    >
      <span
        className="radar-varredura absolute inset-0"
        style={{ background: "conic-gradient(from 0deg, transparent 0 270deg, var(--lime) 360deg)", opacity: 0.7 }}
      />
      <span className="absolute top-1/2 left-1/2 size-1 -translate-1/2 rounded-full bg-lima" />
    </span>
  );
}

export function EsqueletoCards({ quantidade = 6 }: { quantidade?: number }) {
  return (
    <div className="grid grid-cols-1 gap-4 min-[480px]:grid-cols-2 min-[900px]:grid-cols-3 min-[1200px]:grid-cols-4">
      {Array.from({ length: quantidade }, (_, i) => (
        <div key={i} className="overflow-hidden rounded-[14px] border border-borda bg-surface">
          <div className="esqueleto aspect-[460/215]" />
          <div className="space-y-2 p-4">
            <div className="esqueleto h-4 w-3/4 rounded" />
            <div className="esqueleto h-6 w-1/2 rounded" />
            <div className="esqueleto h-3 w-1/3 rounded" />
          </div>
        </div>
      ))}
    </div>
  );
}

/**
 * Lista com rolagem infinita (RF12). A primeira página vem do servidor; as
 * seguintes são pedidas direto ao Supabase (chave pública) quando o fim da lista
 * aparece na tela. A paginação é por cursor (RNF03).
 */
export function ListaInfinita({ inicial, filtros }: { inicial: ItemVitrine[]; filtros: Filtros }) {
  const [itens, setItens] = useState(inicial);
  const [acabou, setAcabou] = useState(inicial.length < TAMANHO_PAGINA);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState(false);
  const [visao] = useVisao();
  const sentinela = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const alvo = sentinela.current;
    if (!alvo || acabou || carregando || erro) return;
    const observador = new IntersectionObserver(
      async ([entrada]) => {
        if (!entrada.isIntersecting) return;
        observador.disconnect();
        const ultimo = itens[itens.length - 1];
        const cursor: Cursor = { chave: ultimo.chave, id: ultimo.jogo_id };
        setCarregando(true);
        const { data, error } = await supabase().rpc(
          "buscar_vitrine",
          parametrosVitrine(filtros, cursor, TAMANHO_PAGINA),
        );
        setCarregando(false);
        if (error) {
          setErro(true);
          return;
        }
        const novos = data as ItemVitrine[];
        setItens((atuais) => {
          const vistos = new Set(atuais.map((i) => i.jogo_id));
          return [...atuais, ...novos.filter((i) => !vistos.has(i.jogo_id))];
        });
        if (novos.length < TAMANHO_PAGINA) setAcabou(true);
      },
      { rootMargin: "800px 0px" },
    );
    observador.observe(alvo);
    return () => observador.disconnect();
  }, [itens, acabou, carregando, erro, filtros]);

  if (!itens.length) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-[14px] border border-dashed border-borda bg-surface px-6 py-16 text-center">
        <Radar tamanho={44} />
        <p className="font-display text-lg font-semibold">Nenhuma oferta na mira</p>
        <p className="max-w-sm text-sm text-suave">
          Tente diminuir o desconto mínimo, tirar alguns filtros ou buscar por outro nome.
        </p>
      </div>
    );
  }

  return (
    <div>
      {visao === "lista" ? (
        <div className="flex flex-col gap-2">
          {itens.map((item) => (
            <LinhaJogo key={item.jogo_id} item={item} />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 min-[480px]:grid-cols-2 min-[900px]:grid-cols-3 min-[1200px]:grid-cols-4">
          {itens.map((item, i) => (
            <CardJogo key={item.jogo_id} item={item} prioridade={i < 4} />
          ))}
        </div>
      )}

      <div ref={sentinela} className="mt-8 flex flex-col items-center gap-2 text-sm text-suave" aria-live="polite">
        {carregando && (
          <>
            <Radar />
            <span>Carregando mais ofertas…</span>
          </>
        )}
        {erro && (
          <button
            type="button"
            className="rounded-[10px] border border-borda px-4 py-2 font-semibold text-texto hover:border-lima"
            onClick={() => setErro(false)}
          >
            Não deu para carregar mais. Tentar de novo
          </button>
        )}
        {acabou && itens.length > TAMANHO_PAGINA && <span>Fim da lista: {itens.length} jogos.</span>}
      </div>
    </div>
  );
}
