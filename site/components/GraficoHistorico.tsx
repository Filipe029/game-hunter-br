"use client";

import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { formatarData, formatarReais } from "@/lib/formato";
import type { OfertaDoJogo, PontoHistorico } from "@/lib/tipos";

const CORES = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)"];
const PERIODOS = [
  { id: "3m", nome: "3 meses", dias: 91 },
  { id: "6m", nome: "6 meses", dias: 182 },
  { id: "1a", nome: "1 ano", dias: 365 },
  { id: "tudo", nome: "Tudo", dias: null },
] as const;

type Ponto = { t: number } & Record<string, number | null>;

/**
 * Monta uma série por loja em degraus: cada registro do histórico vale até o
 * próximo; o último vale até a coleta mais recente (preço atual da oferta).
 */
export function montarSeries(historico: PontoHistorico[], ofertas: OfertaDoJogo[]) {
  const lojas = [...new Set(historico.map((h) => h.loja))];
  const ativas = new Set(ofertas.map((o) => o.loja));
  const pontos: Ponto[] = [];
  const atual: Record<string, number | null> = {};
  for (const h of historico) {
    atual[h.loja] = h.preco_brl;
    pontos.push({ t: new Date(h.registrado_em).getTime(), ...atual } as Ponto);
  }
  const fim = Math.max(0, ...ofertas.map((o) => new Date(o.atualizado_em).getTime()));
  if (pontos.length && fim > pontos[pontos.length - 1].t) {
    const ultimo: Record<string, number | null> = {};
    for (const loja of lojas) ultimo[loja] = ativas.has(loja) ? atual[loja] : null;
    pontos.push({ t: fim, ...ultimo } as Ponto);
  }
  return { lojas, pontos };
}

export function GraficoHistorico({
  historico,
  ofertas,
  menorPreco,
  menorPrecoEm,
}: {
  historico: PontoHistorico[];
  ofertas: OfertaDoJogo[];
  menorPreco: number | null;
  menorPrecoEm: string | null;
}) {
  const [periodo, setPeriodo] = useState<(typeof PERIODOS)[number]["id"]>("1a");
  const { lojas, pontos } = useMemo(() => montarSeries(historico, ofertas), [historico, ofertas]);
  const visiveis = useMemo(() => {
    const dias = PERIODOS.find((p) => p.id === periodo)?.dias;
    if (!dias || !pontos.length) return pontos;
    const corte = pontos[pontos.length - 1].t - dias * 86_400_000;
    const antes = pontos.filter((p) => p.t < corte).at(-1);
    const depois = pontos.filter((p) => p.t >= corte);
    return antes ? [{ ...antes, t: corte }, ...depois] : depois;
  }, [pontos, periodo]);

  if (pontos.length < 2) {
    return (
      <p className="rounded-[14px] border border-dashed border-borda bg-surface p-6 text-sm text-suave">
        Ainda há poucos registros de preço deste jogo. O gráfico aparece conforme o preço for mudando.
      </p>
    );
  }

  const legenda = menorPreco && menorPrecoEm ? `Menor: ${formatarReais(menorPreco)} em ${formatarData(menorPrecoEm)}` : null;

  return (
    <div className="rounded-[14px] border border-borda bg-surface p-4 md:p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        {legenda ? <p className="numero text-xs text-lima-texto">{legenda}</p> : <span />}
        <div className="flex rounded-[10px] border border-borda bg-surface-2 p-1" role="radiogroup" aria-label="Período do gráfico">
          {PERIODOS.map((p) => (
            <button
              key={p.id}
              type="button"
              role="radio"
              aria-checked={periodo === p.id}
              onClick={() => setPeriodo(p.id)}
              className={`h-8 rounded-md px-3 text-xs font-semibold ${periodo === p.id ? "bg-surface text-texto" : "text-suave"}`}
            >
              {p.nome}
            </button>
          ))}
        </div>
      </div>
      <div className="h-72 w-full" role="img" aria-label={`Gráfico do histórico de preço por loja. ${legenda ?? ""}`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={visiveis} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="var(--border)" strokeDasharray="3 6" vertical={false} />
            <XAxis
              dataKey="t"
              type="number"
              scale="time"
              domain={["dataMin", "dataMax"]}
              tickFormatter={(t: number) => new Date(t).toLocaleDateString("pt-BR", { month: "short", year: "2-digit" })}
              stroke="var(--text-muted)"
              tick={{ fontSize: 11 }}
            />
            <YAxis
              tickFormatter={(v: number) => formatarReais(v).replace(",00", "")}
              stroke="var(--text-muted)"
              tick={{ fontSize: 11 }}
              width={72}
            />
            <Tooltip
              contentStyle={{ background: "var(--surface)", border: "1px solid var(--lime)", borderRadius: 8, fontSize: 12 }}
              labelFormatter={(t) => formatarData(new Date(Number(t)).toISOString())}
              formatter={(v, nome) => [v == null ? "—" : formatarReais(Number(v)), nome]}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            {menorPreco ? (
              <ReferenceLine y={menorPreco} stroke="var(--lime-text)" strokeDasharray="6 4" ifOverflow="extendDomain" />
            ) : null}
            {lojas.map((loja, i) => (
              <Line
                key={loja}
                type="stepAfter"
                dataKey={loja}
                name={loja}
                stroke={CORES[i % CORES.length]}
                strokeWidth={2}
                dot={false}
                connectNulls={false}
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
