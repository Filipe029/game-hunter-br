"use client";

import { formatarPrazo, tempoRestante, terminaEmBreve } from "@/lib/formato";

import { IconeRelogio } from "./Icones";
import { useAgora } from "./useAgora";

/**
 * Prazo de um jogo grátis. No servidor mostra a data ("Até 31/12 às 13:00");
 * no navegador, com menos de 24 h, vira contagem regressiva em âmbar.
 */
export function Prazo({ expiraEm }: { expiraEm: string | null }) {
  const agora = useAgora(1000);
  if (!expiraEm) return <span className="numero text-xs text-suave">Sem prazo informado</span>;
  if (agora != null && terminaEmBreve(expiraEm, agora)) {
    return (
      <span className="numero flex items-center gap-1 text-sm font-bold text-ambar" role="timer" aria-label="Tempo restante">
        <IconeRelogio tamanho={15} /> Termina em {tempoRestante(expiraEm, agora)}
      </span>
    );
  }
  if (agora != null && !tempoRestante(expiraEm, agora)) {
    return <span className="text-xs text-suave">Encerrado</span>;
  }
  return <span className="numero text-xs text-suave">Até {formatarPrazo(expiraEm)}</span>;
}

/** Selo "Termina em breve" que só aparece no navegador (depende da hora atual). */
export function SeloTerminaEmBreve({ expiraEm }: { expiraEm: string | null }) {
  const agora = useAgora();
  if (agora == null || !terminaEmBreve(expiraEm, agora)) return null;
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-ambar/60 bg-surface/80 px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-ambar uppercase">
      <span className="pulso inline-block size-1.5 rounded-full bg-ambar-fundo" aria-hidden="true" />
      Termina em breve
    </span>
  );
}
