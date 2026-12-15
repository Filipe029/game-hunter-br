import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Plataformas, SeloMenorPreco } from "@/components/CardJogo";
import { Galeria } from "@/components/Galeria";
import { GraficoHistorico } from "@/components/GraficoHistorico";
import { IconeExterno, IconeGrafico, IconeLista } from "@/components/Icones";
import { Preco } from "@/components/Preco";
import { SeloDesconto } from "@/components/SeloDesconto";
import { buscarJogo, historicoDoJogo, ofertasDoJogo } from "@/lib/dados";
import { formatarAvaliacoes, formatarData, formatarOriginal, exibirPreco } from "@/lib/formato";
import type { Jogo, OfertaDoJogo } from "@/lib/tipos";

type Props = PageProps<"/jogo/[id]/[[...slug]]">;

function idValido(texto: string): number | null {
  return /^\d{1,12}$/.test(texto) ? Number(texto) : null;
}

export async function generateMetadata({ params }: Props) {
  const id = idValido((await params).id);
  const jogo = id ? await buscarJogo(id) : null;
  if (!jogo) return { title: "Jogo não encontrado" };
  return {
    title: jogo.titulo,
    description: jogo.descricao ?? `Preço de ${jogo.titulo} em todas as lojas e histórico de preços.`,
  };
}

/** Página do jogo (RF20–RF22). */
export default function PaginaJogo({ params }: Props) {
  return (
    <Suspense fallback={<EsqueletoJogo />}>
      <ConteudoJogo params={params} />
    </Suspense>
  );
}

async function ConteudoJogo({ params }: Pick<Props, "params">) {
  const id = idValido((await params).id);
  if (!id) notFound();
  const [jogo, ofertas, historico] = await Promise.all([buscarJogo(id), ofertasDoJogo(id), historicoDoJogo(id)]);
  if (!jogo) notFound();
  const melhor = ofertas[0] ?? null;
  const avaliacoes = formatarAvaliacoes(jogo.avaliacoes_pct, jogo.avaliacoes_qtd);
  const etiquetas = [...(jogo.generos ?? []), ...(jogo.tags ?? []).slice(0, 4)];

  return (
    <article className="space-y-10">
      <nav aria-label="Caminho" className="text-xs font-semibold tracking-wider text-suave uppercase">
        <Link href="/" className="hover:text-texto">Ofertas</Link>
        <span className="mx-2" aria-hidden="true">›</span>
        <span className="text-texto">{jogo.titulo}</span>
      </nav>

      <div className="grid gap-8 lg:grid-cols-[1fr_400px]">
        <Galeria titulo={jogo.titulo} capa={jogo.imagem_capa} imagens={jogo.imagens ?? []} video={jogo.video} />

        <div className="space-y-4">
          <h1 className="font-display text-3xl leading-tight font-bold tracking-tight md:text-4xl">{jogo.titulo}</h1>
          <ul className="flex flex-wrap gap-1.5" aria-label="Tipo e gêneros">
            <li className="rounded border border-borda px-2 py-0.5 text-[11px] font-bold tracking-wider uppercase">
              {jogo.tipo === "dlc" ? "DLC" : "Jogo"}
            </li>
            {etiquetas.map((g) => (
              <li key={g} className="rounded bg-surface-2 px-2 py-0.5 text-[11px] text-suave">{g}</li>
            ))}
          </ul>
          {avaliacoes && (
            <p className="text-sm">
              <span className="font-semibold text-lima-texto">{avaliacoes.split(" · ")[0]}</span>
              <span className="text-suave"> · {avaliacoes.split(" · ")[1]} na Steam</span>
            </p>
          )}
          <div className="flex flex-wrap items-center gap-2">
            <Plataformas plataformas={jogo.plataformas} deck={null} />
            {jogo.steam_deck && jogo.steam_deck !== "desconhecido" && (
              <span className="rounded-md border border-borda px-2 py-0.5 text-[11px] font-bold tracking-wider uppercase">
                Steam Deck: {{ verificado: "Verificado", jogavel: "Jogável", incompativel: "Incompatível" }[jogo.steam_deck] ?? jogo.steam_deck}
              </span>
            )}
          </div>
          <MelhorPreco jogo={jogo} melhor={melhor} />
        </div>
      </div>

      <section aria-labelledby="titulo-lojas">
        <h2 id="titulo-lojas" className="mb-4 flex items-center gap-2 font-display text-xl font-semibold">
          <IconeLista className="text-lima-texto" /> Preço em todas as lojas
        </h2>
        <TabelaLojas ofertas={ofertas} />
      </section>

      <section aria-labelledby="titulo-historico">
        <h2 id="titulo-historico" className="mb-4 flex items-center gap-2 font-display text-xl font-semibold">
          <IconeGrafico className="text-lima-texto" /> Histórico de preço
        </h2>
        <GraficoHistorico
          historico={historico}
          ofertas={ofertas}
          menorPreco={jogo.menor_preco_brl}
          menorPrecoEm={jogo.menor_preco_em}
        />
      </section>

      {(jogo.descricao || jogo.requisitos_minimos) && (
        <div className="grid gap-8 lg:grid-cols-[1fr_400px]">
          <section aria-labelledby="titulo-sobre">
            <h2 id="titulo-sobre" className="mb-3 font-display text-xl font-semibold">Sobre o jogo</h2>
            <p className="leading-relaxed text-suave">{jogo.descricao ?? "Sem descrição ainda."}</p>
          </section>
          {jogo.requisitos_minimos && <Requisitos texto={jogo.requisitos_minimos} />}
        </div>
      )}
    </article>
  );
}

function MelhorPreco({ jogo, melhor }: { jogo: Jogo; melhor: OfertaDoJogo | null }) {
  if (!melhor) {
    return (
      <div className="rounded-[14px] border border-borda bg-surface p-5 text-sm text-suave">
        Nenhuma loja tem este jogo em promoção agora.
        {jogo.menor_preco_brl != null && jogo.menor_preco_em && (
          <> O menor preço registrado foi <span className="numero text-texto">{exibirPreco("BRL", jogo.menor_preco_brl, null).principal}</span> em {formatarData(jogo.menor_preco_em)}.</>
        )}
      </div>
    );
  }
  const noMenor = melhor.preco_brl != null && melhor.preco_brl > 0 && jogo.menor_preco_brl != null && melhor.preco_brl <= jogo.menor_preco_brl;
  return (
    <div className="space-y-4 rounded-[14px] border border-[var(--lime-soft-border)] bg-surface p-5">
      <div className="flex items-start justify-between gap-4">
        <SeloDesconto pct={melhor.desconto_pct} gratis={melhor.preco_atual === 0} grande />
        <div className="text-right">
          <Preco moeda={melhor.moeda} precoAtual={melhor.preco_atual} precoBrl={melhor.preco_brl} precoOriginal={melhor.preco_original} tamanho="xl" />
          <p className="mt-1 text-sm text-suave">na {melhor.loja}</p>
        </div>
      </div>
      <a
        href={melhor.url}
        target="_blank"
        rel="noopener noreferrer nofollow"
        className="flex h-12 items-center justify-center gap-2 rounded-[10px] bg-lima font-semibold text-sobre-lima hover:brightness-105"
      >
        Ir para a loja <IconeExterno />
        <span className="sr-only">(abre em nova aba)</span>
      </a>
      {noMenor && jogo.menor_preco_em && (
        <div className="rounded-[10px] border border-borda bg-surface-2 p-3">
          <SeloMenorPreco />
          <p className="mt-1 text-xs text-suave">Igual ao menor preço já registrado ({formatarData(jogo.menor_preco_em)}).</p>
        </div>
      )}
    </div>
  );
}

function TabelaLojas({ ofertas }: { ofertas: OfertaDoJogo[] }) {
  if (!ofertas.length) {
    return <p className="rounded-[14px] border border-dashed border-borda p-6 text-sm text-suave">Nenhuma oferta ativa agora.</p>;
  }
  return (
    <div className="overflow-x-auto rounded-[14px] border border-borda bg-surface">
      <table className="w-full min-w-[560px] text-sm">
        <caption className="sr-only">Preço atual em cada loja, do mais barato ao mais caro</caption>
        <thead>
          <tr className="border-b border-borda text-left text-[11px] font-semibold tracking-wider text-suave uppercase">
            <th scope="col" className="px-5 py-3">Loja</th>
            <th scope="col" className="px-5 py-3">Desconto</th>
            <th scope="col" className="px-5 py-3">Preço atual</th>
            <th scope="col" className="px-5 py-3 text-right">Link</th>
          </tr>
        </thead>
        <tbody>
          {ofertas.map((o, i) => (
            <tr key={o.oferta_id} className={`border-b border-borda last:border-0 ${i === 0 ? "bg-surface-2/50 shadow-[inset_3px_0_0_var(--lime)]" : ""}`}>
              <th scope="row" className="px-5 py-4 text-left font-semibold">
                {o.loja}
                {i === 0 && <span className="block text-[10px] font-semibold tracking-wider text-suave uppercase">Melhor oferta</span>}
                {o.fonte === "gamerpower" && <span className="block text-[10px] text-suave">via GamerPower</span>}
              </th>
              <td className="px-5 py-4"><SeloDesconto pct={o.desconto_pct} gratis={o.preco_atual === 0} /></td>
              <td className="px-5 py-4">
                <Preco moeda={o.moeda} precoAtual={o.preco_atual} precoBrl={o.preco_brl} precoOriginal={null} />
                {formatarOriginal(o.moeda, o.preco_original) && o.preco_original !== o.preco_atual && (
                  <s className="numero text-xs text-suave">{formatarOriginal(o.moeda, o.preco_original)}</s>
                )}
              </td>
              <td className="px-5 py-4 text-right">
                <a href={o.url} target="_blank" rel="noopener noreferrer nofollow" className="inline-flex items-center gap-1 font-semibold text-lima-texto hover:underline">
                  Ver oferta <IconeExterno tamanho={14} />
                  <span className="sr-only">na {o.loja} (abre em nova aba)</span>
                </a>
                <span className="block text-[10px] text-suave">visto em {formatarData(o.atualizado_em)}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Requisitos({ texto }: { texto: string }) {
  const linhas = texto.split("\n").filter((l) => !/^m[ií]nimos?:?$/i.test(l.trim()));
  return (
    <section aria-labelledby="titulo-requisitos" className="h-fit rounded-[14px] border border-borda bg-surface p-5">
      <h2 id="titulo-requisitos" className="mb-3 text-[11px] font-semibold tracking-[0.12em] text-suave uppercase">
        Requisitos mínimos (PC)
      </h2>
      <dl className="space-y-2.5 text-sm">
        {linhas.map((linha, i) => {
          const [chave, ...resto] = linha.split(":");
          return resto.length ? (
            <div key={i}>
              <dt className="text-[10px] font-semibold tracking-wider text-suave uppercase">{chave.trim()}</dt>
              <dd>{resto.join(":").trim()}</dd>
            </div>
          ) : (
            <dd key={i} className="text-suave">{linha}</dd>
          );
        })}
      </dl>
    </section>
  );
}

function EsqueletoJogo() {
  return (
    <div className="space-y-8" aria-hidden="true">
      <div className="esqueleto h-3 w-48 rounded" />
      <div className="grid gap-8 lg:grid-cols-[1fr_400px]">
        <div className="esqueleto aspect-video rounded-[14px]" />
        <div className="space-y-3">
          <div className="esqueleto h-10 w-3/4 rounded" />
          <div className="esqueleto h-4 w-1/2 rounded" />
          <div className="esqueleto h-48 rounded-[14px]" />
        </div>
      </div>
    </div>
  );
}
