/**
 * Leituras do banco feitas no servidor, com cache (`use cache`). Os dados mudam
 * duas vezes por dia (coletas), então alguns minutos de cache poupam o Supabase
 * sem atrasar nada que importe.
 */
import { cacheLife, cacheTag } from "next/cache";

import { parametrosVitrine, type Cursor, type Filtros } from "./filtros";
import { supabase, supabaseConfigurado } from "./supabase";
import type {
  ItemVitrine,
  Jogo,
  JogoGratis,
  OfertaDoJogo,
  OpcoesFiltro,
  PontoHistorico,
} from "./tipos";

export const TAMANHO_PAGINA = 24;

const OPCOES_VAZIAS: OpcoesFiltro = { lojas: [], generos: [], tags: [], total_jogos: 0, atualizado_em: null };

function semBanco(): boolean {
  if (!supabaseConfigurado) {
    console.warn("Supabase não configurado: o site vai aparecer vazio.");
    return true;
  }
  return false;
}

export async function buscarVitrine(filtros: Filtros, cursor: Cursor | null = null): Promise<ItemVitrine[]> {
  "use cache";
  cacheLife("default");
  cacheTag("ofertas");
  if (semBanco()) return [];
  const { data, error } = await supabase().rpc(
    "buscar_vitrine",
    parametrosVitrine(filtros, cursor, TAMANHO_PAGINA),
  );
  if (error) throw new Error(`buscar_vitrine: ${error.message}`);
  return data as ItemVitrine[];
}

export async function opcoesFiltro(): Promise<OpcoesFiltro> {
  "use cache";
  cacheLife("default");
  cacheTag("ofertas");
  if (semBanco()) return OPCOES_VAZIAS;
  const { data, error } = await supabase().rpc("opcoes_filtro");
  if (error) throw new Error(`opcoes_filtro: ${error.message}`);
  return data as OpcoesFiltro;
}

export async function buscarJogo(id: number): Promise<Jogo | null> {
  "use cache";
  cacheLife("default");
  cacheTag("ofertas", `jogo-${id}`);
  if (semBanco()) return null;
  const { data, error } = await supabase()
    .from("jogos")
    .select(
      "id, steam_app_id, titulo, tipo, descricao, generos, tags, plataformas, steam_deck, " +
        "imagem_capa, imagens, video, requisitos_minimos, avaliacoes_qtd, avaliacoes_pct, " +
        "avaliacoes_rotulo, menor_preco_brl, menor_preco_em",
    )
    .eq("id", id)
    .maybeSingle();
  if (error) throw new Error(`jogo ${id}: ${error.message}`);
  return data as Jogo | null;
}

export async function ofertasDoJogo(id: number): Promise<OfertaDoJogo[]> {
  "use cache";
  cacheLife("default");
  cacheTag("ofertas", `jogo-${id}`);
  if (semBanco()) return [];
  const { data, error } = await supabase().rpc("ofertas_do_jogo", { p_jogo_id: id });
  if (error) throw new Error(`ofertas_do_jogo: ${error.message}`);
  return data as OfertaDoJogo[];
}

export async function historicoDoJogo(id: number): Promise<PontoHistorico[]> {
  "use cache";
  cacheLife("default");
  cacheTag("ofertas", `jogo-${id}`);
  if (semBanco()) return [];
  const { data, error } = await supabase().rpc("historico_do_jogo", { p_jogo_id: id });
  if (error) throw new Error(`historico_do_jogo: ${error.message}`);
  return data as PontoHistorico[];
}

export async function jogosGratis(): Promise<JogoGratis[]> {
  "use cache";
  cacheLife("default");
  cacheTag("ofertas");
  if (semBanco()) return [];
  const { data, error } = await supabase()
    .from("gratis_agora")
    .select("jogo_id, titulo, imagem_capa, tipo, oferta_id, loja, url, expira_em, preco_original, moeda, fonte")
    .order("expira_em", { ascending: true, nullsFirst: false });
  if (error) throw new Error(`gratis_agora: ${error.message}`);
  return data as JogoGratis[];
}
