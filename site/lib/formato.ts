/** Formatação de preços, descontos e datas (pt-BR). Valores em dinheiro chegam em centavos. */

const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

/** 2599 → "R$ 25,99" (com espaço comum, não o espaço inseparável do Intl). */
export function formatarReais(centavos: number): string {
  return brl.format(centavos / 100).replace(/ /g, " ");
}

/** 999 → "US$ 9.99" (formato americano, como na loja de origem — RN11). */
export function formatarDolares(centavos: number): string {
  return `US$ ${(centavos / 100).toFixed(2)}`;
}

export type PrecoExibido = {
  /** Texto principal: "R$ 25,99", "≈ R$ 52,30" ou "Grátis". */
  principal: string;
  /** Valor na moeda de origem quando não é real: "(US$ 9.99)". */
  origem: string | null;
};

/**
 * Preço como o usuário vê (RN11). Em dólar: "≈ R$ 52,30 (US$ 9.99)".
 * Sem valor em R$ (cotação indisponível), mostra só o valor em dólar.
 */
export function exibirPreco(moeda: string, precoAtual: number, precoBrl: number | null): PrecoExibido {
  if (precoAtual === 0) return { principal: "Grátis", origem: null };
  if (moeda.trim() === "BRL") return { principal: formatarReais(precoAtual), origem: null };
  if (precoBrl == null) return { principal: formatarDolares(precoAtual), origem: null };
  return { principal: `≈ ${formatarReais(precoBrl)}`, origem: `(${formatarDolares(precoAtual)})` };
}

/** Preço original (riscado), na moeda da oferta. */
export function formatarOriginal(moeda: string, centavos: number | null): string | null {
  if (!centavos) return null;
  return moeda.trim() === "BRL" ? formatarReais(centavos) : formatarDolares(centavos);
}

export type FaixaDesconto = "leve" | "boa" | "otima" | "imperdivel";

/** Faixas de cor do selo de desconto (design system, decisão P9). */
export function faixaDesconto(pct: number): FaixaDesconto {
  if (pct >= 80) return "imperdivel";
  if (pct >= 60) return "otima";
  if (pct >= 30) return "boa";
  return "leve";
}

export const NOMES_FAIXA: Record<FaixaDesconto, string> = {
  leve: "Leve",
  boa: "Boa",
  otima: "Ótima",
  imperdivel: "Imperdível",
};

const inteiro = new Intl.NumberFormat("pt-BR");

/** "96% positivas · 712.304 avaliações" */
export function formatarAvaliacoes(pct: number | null, qtd: number | null): string | null {
  if (pct == null || !qtd) return null;
  return `${pct}% positivas · ${inteiro.format(qtd)} ${qtd === 1 ? "avaliação" : "avaliações"}`;
}

export function formatarNumero(n: number): string {
  return inteiro.format(n);
}

const fusoBR = "America/Porto_Velho";

/** "12/03/2026" */
export function formatarData(iso: string): string {
  return new Date(iso).toLocaleDateString("pt-BR", { timeZone: fusoBR });
}

/** "31/12 às 13:00" */
export function formatarPrazo(iso: string): string {
  const d = new Date(iso);
  const dia = d.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit", timeZone: fusoBR });
  const hora = d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", timeZone: fusoBR });
  return `${dia} às ${hora}`;
}

/** Contagem regressiva "05:42:10" (menos de 24 h) ou "2 dias". null se já passou. */
export function tempoRestante(iso: string, agora: number): string | null {
  const ms = new Date(iso).getTime() - agora;
  if (ms <= 0) return null;
  const s = Math.floor(ms / 1000);
  if (s < 86400) {
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const seg = s % 60;
    return [h, m, seg].map((v) => String(v).padStart(2, "0")).join(":");
  }
  const dias = Math.floor(s / 86400);
  return `${dias} ${dias === 1 ? "dia" : "dias"}`;
}

/** Termina em menos de 24 horas? */
export function terminaEmBreve(iso: string | null, agora: number): boolean {
  if (!iso) return false;
  const ms = new Date(iso).getTime() - agora;
  return ms > 0 && ms < 86_400_000;
}

/** "The Witcher® 3: Wild Hunt" → "the-witcher-3-wild-hunt" */
export function slug(titulo: string): string {
  return (
    titulo
      .replace(/[™®©℠]/g, "") // antes do NFKD, que transformaria "™" em "TM"
      .normalize("NFKD")
      .replace(/[̀-ͯ]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 80) || "jogo"
  );
}

export function urlDoJogo(id: number, titulo: string): string {
  return `/jogo/${id}/${slug(titulo)}`;
}
