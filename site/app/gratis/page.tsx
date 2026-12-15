import type { Metadata } from "next";
import Link from "next/link";

import { Capa } from "@/components/Capa";
import { IconeExterno, IconeInfo } from "@/components/Icones";
import { Radar } from "@/components/ListaInfinita";
import { Prazo, SeloTerminaEmBreve } from "@/components/Prazo";
import { SeloDesconto } from "@/components/SeloDesconto";
import { jogosGratis } from "@/lib/dados";
import { formatarOriginal, urlDoJogo } from "@/lib/formato";

export const metadata: Metadata = {
  title: "Grátis agora",
  description: "Jogos de PC grátis por tempo limitado na Epic, Steam, GOG e outras lojas, com o prazo de cada um.",
};

/**
 * Grátis agora (RF18). Não depende do endereço: a lista fica em cache e entra
 * no HTML pré-renderizado; a contagem regressiva roda no navegador.
 */
export default async function Gratis() {
  const jogos = await jogosGratis();
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-display text-3xl font-bold tracking-tight md:text-4xl">Grátis agora</h1>
            <span className="numero rounded-full border border-[var(--lime-soft-border)] bg-lima-suave px-3 py-1 text-xs font-bold text-lima-texto">
              {jogos.length} {jogos.length === 1 ? "jogo grátis" : "jogos grátis"} por tempo limitado
            </span>
          </div>
          <p className="mt-1 text-suave">Resgate antes do prazo e o jogo é seu para sempre.</p>
        </div>
        <Radar tamanho={40} />
      </div>

      {jogos.length === 0 ? (
        <p className="rounded-[14px] border border-dashed border-borda bg-surface p-10 text-center text-suave">
          Nenhum jogo grátis no radar agora. As lojas costumam liberar novos às quintas-feiras.
        </p>
      ) : (
        <ul className="grid grid-cols-1 gap-4 min-[560px]:grid-cols-2 min-[1000px]:grid-cols-3">
          {jogos.map((j, i) => {
            const valia = formatarOriginal(j.moeda, j.preco_original);
            return (
              <li key={j.jogo_id} className="flex flex-col overflow-hidden rounded-[14px] border border-borda bg-surface">
                <div className="relative">
                  <Capa src={j.imagem_capa} titulo={j.titulo} prioridade={i < 3} />
                  <div className="absolute top-3 left-3"><SeloDesconto pct={100} gratis /></div>
                  <div className="absolute top-3 right-3"><SeloTerminaEmBreve expiraEm={j.expira_em} /></div>
                  {j.fonte === "gamerpower" && (
                    <span className="absolute right-3 bottom-2 rounded bg-black/60 px-1.5 text-[10px] font-semibold tracking-wider text-white uppercase">
                      Fonte: GamerPower
                    </span>
                  )}
                </div>
                <div className="flex flex-1 flex-col gap-2 p-4">
                  <h2 className="font-display text-lg leading-snug font-semibold">
                    <Link href={urlDoJogo(j.jogo_id, j.titulo)} className="hover:underline">{j.titulo}</Link>
                  </h2>
                  {valia && <s className="numero text-xs text-suave">Valia {valia}</s>}
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-full bg-surface-2 px-2 py-0.5 text-xs font-medium text-suave">{j.loja}</span>
                    <Prazo expiraEm={j.expira_em} />
                  </div>
                  <a
                    href={j.url}
                    target="_blank"
                    rel="noopener noreferrer nofollow"
                    className="mt-auto flex h-11 items-center justify-center gap-2 rounded-[10px] bg-lima font-semibold text-sobre-lima hover:brightness-105"
                  >
                    Resgatar na loja <IconeExterno />
                    <span className="sr-only">(abre em nova aba)</span>
                  </a>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <p className="flex items-start gap-2 rounded-[14px] border border-borda bg-surface p-4 text-sm text-suave">
        <IconeInfo className="mt-0.5 shrink-0 text-lima-texto" />
        Os prazos vêm das lojas. Jogos da Steam com 100% de desconto e ofertas a US$ 0,00 também aparecem aqui.
      </p>
    </div>
  );
}
