import type { CSSProperties } from "react";

import { faixaDesconto, NOMES_FAIXA, type FaixaDesconto } from "@/lib/formato";

/** Visual de cada faixa (design system: o selo "esquenta" com o desconto). */
const ESTILO: Record<FaixaDesconto, { classe: string; colchete: string; largura: string }> = {
  leve: { classe: "bg-surface-2 text-suave border border-borda", colchete: "transparent", largura: "0px" },
  boa: {
    classe: "bg-lima-suave text-lima-texto border border-[var(--lime-soft-border)]",
    colchete: "var(--lime-soft-border)",
    largura: "1.5px",
  },
  otima: { classe: "bg-lima text-sobre-lima", colchete: "var(--lime)", largura: "2px" },
  imperdivel: {
    classe:
      "bg-lima-quente text-sobre-lima shadow-[0_0_18px_rgba(184,243,58,0.45)] dark:shadow-[0_0_18px_rgba(184,243,58,0.45)] ring-2 ring-[var(--lime-text)] dark:ring-0",
    colchete: "var(--lime)",
    largura: "3px",
  },
};

/** Selo "alvo travado". O texto sempre mostra o %, a cor nunca é o único sinal (RNF04). */
export function SeloDesconto({
  pct,
  gratis = false,
  grande = false,
}: {
  pct: number;
  gratis?: boolean;
  grande?: boolean;
}) {
  const faixa = gratis ? "imperdivel" : faixaDesconto(pct);
  const estilo = ESTILO[faixa];
  return (
    <span
      className={`alvo ${faixa === "imperdivel" ? "alvo-imperdivel" : ""} numero inline-flex items-center rounded-md font-bold ${
        grande ? "px-3 py-1.5 text-xl" : "px-2 py-0.5 text-sm"
      } ${estilo.classe}`}
      style={{ "--colchete": estilo.colchete, "--colchete-largura": estilo.largura } as CSSProperties}
      title={gratis ? "Grátis" : `Desconto ${NOMES_FAIXA[faixa].toLowerCase()}`}
    >
      <span className="cantos" aria-hidden="true" />
      {gratis ? "GRÁTIS" : `-${pct}%`}
    </span>
  );
}

export function LegendaFaixas() {
  const faixas: FaixaDesconto[] = ["leve", "boa", "otima", "imperdivel"];
  const cor: Record<FaixaDesconto, string> = {
    leve: "bg-surface-2 border border-borda",
    boa: "bg-lima-suave border border-[var(--lime-soft-border)]",
    otima: "bg-lima",
    imperdivel: "bg-lima-quente shadow-[0_0_8px_rgba(184,243,58,0.6)]",
  };
  return (
    <ul className="hidden items-center gap-3 text-[11px] font-semibold tracking-wider text-suave uppercase lg:flex" aria-label="Faixas de desconto">
      {faixas.map((f) => (
        <li key={f} className="flex items-center gap-1.5">
          <span className={`inline-block size-2.5 rounded-sm ${cor[f]}`} aria-hidden="true" />
          {NOMES_FAIXA[f]}
        </li>
      ))}
    </ul>
  );
}
