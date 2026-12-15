import { exibirPreco, formatarOriginal } from "@/lib/formato";

/** Preço no formato do RN11: "R$ 25,99", "≈ R$ 52,30 (US$ 9.99)" ou "Grátis". */
export function Preco({
  moeda,
  precoAtual,
  precoBrl,
  precoOriginal,
  tamanho = "md",
}: {
  moeda: string;
  precoAtual: number;
  precoBrl: number | null;
  precoOriginal: number | null;
  tamanho?: "md" | "lg" | "xl";
}) {
  const { principal, origem } = exibirPreco(moeda, precoAtual, precoBrl);
  const original = formatarOriginal(moeda, precoOriginal);
  const classe = { md: "text-lg", lg: "text-2xl", xl: "text-4xl" }[tamanho];
  return (
    <span className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
      <span className={`numero font-bold text-lima-texto ${classe}`}>{principal}</span>
      {original && precoAtual !== precoOriginal && (
        <s className="numero text-xs text-suave">
          <span className="sr-only">Preço original: </span>
          {original}
        </s>
      )}
      {origem && <span className="numero w-full text-[11px] text-suave">{origem}</span>}
    </span>
  );
}
