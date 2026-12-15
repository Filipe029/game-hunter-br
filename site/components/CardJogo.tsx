"use client";

import Link from "next/link";

import { formatarAvaliacoes, terminaEmBreve, urlDoJogo } from "@/lib/formato";
import type { ItemVitrine } from "@/lib/tipos";

import { Capa } from "./Capa";
import { IconeMira, IconeRelogio } from "./Icones";
import { Preco } from "./Preco";
import { SeloDesconto } from "./SeloDesconto";
import { useAgora } from "./useAgora";

export function Plataformas({ plataformas, deck }: { plataformas: string[] | null; deck: string | null }) {
  const nomes = (plataformas ?? []).map((p) => ({ windows: "Win", mac: "Mac", linux: "Linux" })[p] ?? p);
  if (deck === "verificado" || deck === "jogavel") nomes.push(deck === "verificado" ? "Deck ✓" : "Deck");
  if (!nomes.length) return null;
  return (
    <span className="flex gap-1" aria-label={`Plataformas: ${nomes.join(", ")}`}>
      {nomes.map((n) => (
        <span key={n} className="rounded border border-borda px-1 text-[10px] font-semibold text-suave">
          {n}
        </span>
      ))}
    </span>
  );
}

export function Selos({ item, agora }: { item: ItemVitrine; agora: number | null }) {
  const acabando = agora != null && terminaEmBreve(item.expira_em, agora);
  return (
    <>
      {item.eh_nova && (
        <span className="inline-flex items-center gap-1 rounded-md border border-ciano/50 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-ciano uppercase">
          <span className="pulso inline-block size-1.5 rounded-full bg-ciano" aria-hidden="true" />
          Nova
        </span>
      )}
      {acabando && (
        <span className="inline-flex items-center gap-1 rounded-md border border-ambar/60 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-ambar uppercase">
          <IconeRelogio tamanho={11} />
          Termina em breve
        </span>
      )}
    </>
  );
}

export function SeloMenorPreco() {
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-[var(--lime-soft-border)] bg-surface-2 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-lima-texto uppercase">
      <IconeMira tamanho={11} />
      Menor preço histórico
    </span>
  );
}

function LojaELojas({ item }: { item: ItemVitrine }) {
  return (
    <span className="flex items-center gap-2 text-xs">
      <span className="rounded-full bg-surface-2 px-2 py-0.5 font-medium text-suave">{item.loja}</span>
      {item.lojas_qtd > 1 && (
        <span className="text-suave">
          +{item.lojas_qtd - 1} {item.lojas_qtd === 2 ? "loja" : "lojas"}
        </span>
      )}
    </span>
  );
}

export function CardJogo({ item, prioridade = false }: { item: ItemVitrine; prioridade?: boolean }) {
  const agora = useAgora();
  const avaliacoes = formatarAvaliacoes(item.avaliacoes_pct, item.avaliacoes_qtd);
  return (
    <article className="group relative flex flex-col overflow-hidden rounded-[14px] border border-borda bg-surface transition hover:-translate-y-0.5 hover:border-[var(--lime-soft-border)]">
      <div className="relative">
        <Capa src={item.imagem_capa} titulo={item.titulo} prioridade={prioridade} />
        <div className="absolute top-3 left-3">
          <SeloDesconto pct={item.desconto_pct} gratis={item.preco_atual === 0} />
        </div>
        <div className="absolute top-3 right-3 flex gap-1.5">
          <Selos item={item} agora={agora} />
        </div>
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <h3 className="font-display text-base leading-snug font-semibold">
          <Link href={urlDoJogo(item.jogo_id, item.titulo)} className="line-clamp-2 after:absolute after:inset-0">
            {item.titulo}
          </Link>
        </h3>
        {item.tipo === "dlc" && (
          <span className="w-fit rounded border border-borda px-1.5 text-[10px] font-bold tracking-wider text-suave uppercase">
            DLC
          </span>
        )}
        <Preco
          moeda={item.moeda}
          precoAtual={item.preco_atual}
          precoBrl={item.preco_brl}
          precoOriginal={item.preco_original}
        />
        <LojaELojas item={item} />
        <div className="mt-auto flex items-center justify-between gap-2 border-t border-borda pt-2.5 text-[11px] text-suave">
          <span>{avaliacoes ?? "Sem avaliações da Steam"}</span>
          <Plataformas plataformas={item.plataformas} deck={item.steam_deck} />
        </div>
        {item.eh_menor_historico && <SeloMenorPreco />}
      </div>
    </article>
  );
}

/** Linha da lista compacta (RF16). */
export function LinhaJogo({ item }: { item: ItemVitrine }) {
  const agora = useAgora();
  return (
    <article className="relative flex items-center gap-3 rounded-[10px] border border-borda bg-surface p-2 pr-4 transition hover:border-[var(--lime-soft-border)]">
      <Capa src={item.imagem_capa} titulo={item.titulo} className="w-28 shrink-0 rounded-md sm:w-36" />
      <div className="min-w-0 flex-1">
        <h3 className="truncate font-display text-sm font-semibold">
          <Link href={urlDoJogo(item.jogo_id, item.titulo)} className="after:absolute after:inset-0">
            {item.titulo}
          </Link>
        </h3>
        <div className="mt-1 flex flex-wrap items-center gap-1.5">
          <LojaELojas item={item} />
          {item.tipo === "dlc" && <span className="text-[10px] font-bold text-suave">DLC</span>}
          {item.eh_menor_historico && <SeloMenorPreco />}
          <Selos item={item} agora={agora} />
        </div>
      </div>
      <SeloDesconto pct={item.desconto_pct} gratis={item.preco_atual === 0} />
      <div className="w-32 shrink-0 text-right sm:w-40">
        <Preco moeda={item.moeda} precoAtual={item.preco_atual} precoBrl={item.preco_brl} precoOriginal={item.preco_original} />
      </div>
    </article>
  );
}
