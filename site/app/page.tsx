import { Suspense } from "react";

import { BarraResultados, PainelFiltros } from "@/components/Filtros";
import { EsqueletoCards, ListaInfinita } from "@/components/ListaInfinita";
import { buscarVitrine, opcoesFiltro } from "@/lib/dados";
import { filtrosParaUrl, lerFiltros } from "@/lib/filtros";
import { formatarNumero } from "@/lib/formato";

/**
 * Listagem de ofertas (RF12–RF17): um card por jogo (P8). Os filtros vêm do
 * endereço; o título e os espaços reservados fazem parte do "static shell".
 */
export default function Listagem(props: PageProps<"/">) {
  return (
    <div className="lg:grid lg:grid-cols-[280px_1fr] lg:gap-8">
      <aside className="hidden lg:block" aria-label="Filtros">
        <div className="sticky top-24 max-h-[calc(100dvh-7rem)] overflow-y-auto rounded-[14px] border border-borda bg-surface px-5 py-2">
          <Suspense fallback={<EsqueletoFiltros />}>
            <Lateral searchParams={props.searchParams} />
          </Suspense>
        </div>
      </aside>
      <section aria-labelledby="titulo-ofertas" className="min-w-0">
        <Suspense fallback={<CabecalhoOfertas total={null} />}>
          <Titulo />
        </Suspense>
        <Suspense fallback={<EsqueletoCards />}>
          <Resultados searchParams={props.searchParams} />
        </Suspense>
      </section>
    </div>
  );
}

function CabecalhoOfertas({ total, busca }: { total: number | null; busca?: string | null }) {
  return (
    <div className="mb-4">
      <h1 id="titulo-ofertas" className="font-display text-3xl font-bold tracking-tight md:text-4xl">
        Ofertas agora
      </h1>
      <p className="numero mt-1 text-xs text-suave">
        {total == null ? " " : `${formatarNumero(total)} jogos em promoção`}
        {busca ? ` · buscando "${busca}"` : ""}
      </p>
    </div>
  );
}

async function Titulo() {
  const opcoes = await opcoesFiltro();
  return <CabecalhoOfertas total={opcoes.total_jogos} />;
}

async function Lateral({ searchParams }: Pick<PageProps<"/">, "searchParams">) {
  const [filtros, opcoes] = await Promise.all([searchParams.then(lerFiltros), opcoesFiltro()]);
  return <PainelFiltros filtros={filtros} opcoes={opcoes} />;
}

async function Resultados({ searchParams }: Pick<PageProps<"/">, "searchParams">) {
  const filtros = lerFiltros(await searchParams);
  const [itens, opcoes] = await Promise.all([buscarVitrine(filtros), opcoesFiltro()]);
  return (
    <>
      <BarraResultados filtros={filtros} opcoes={opcoes} />
      {/* key: novos filtros recomeçam a lista do zero */}
      <ListaInfinita key={filtrosParaUrl(filtros)} inicial={itens} filtros={filtros} />
    </>
  );
}

function EsqueletoFiltros() {
  return (
    <div className="space-y-4 py-4" aria-hidden="true">
      {Array.from({ length: 6 }, (_, i) => (
        <div key={i} className="space-y-2">
          <div className="esqueleto h-3 w-20 rounded" />
          <div className="esqueleto h-8 w-full rounded" />
        </div>
      ))}
    </div>
  );
}
