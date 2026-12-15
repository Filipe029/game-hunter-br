/**
 * Filtros da listagem, guardados no endereço da página (RF17): uma consulta pode
 * ir para os favoritos ou ser compartilhada. Também converte para os parâmetros
 * da função buscar_vitrine do banco.
 */

export const ORDENS = ["popular", "desconto", "preco", "recentes", "termina", "relevancia"] as const;
export type Ordem = (typeof ORDENS)[number];

export const NOMES_ORDEM: Record<Ordem, string> = {
  popular: "Mais populares",
  desconto: "Maior desconto",
  preco: "Menor preço",
  recentes: "Mais recentes",
  termina: "Termina primeiro",
  relevancia: "Mais relevantes",
};

export const PLATAFORMAS = ["windows", "mac", "linux", "steam_deck"] as const;
export type Plataforma = (typeof PLATAFORMAS)[number];

export const NOMES_PLATAFORMA: Record<Plataforma, string> = {
  windows: "Windows",
  mac: "Mac",
  linux: "Linux",
  steam_deck: "Steam Deck",
};

/** RN01: na tela, o desconto mínimo começa acima de 20%. */
export const DESCONTO_PADRAO = 21;

export type Filtros = {
  busca: string | null;
  lojas: number[];
  descontoMin: number;
  precoMax: number | null; // reais inteiros (na URL e na tela)
  tipo: "jogo" | "dlc" | null;
  avaliacaoMin: number | null;
  avaliacoesQtdMin: number | null;
  generos: string[];
  plataformas: Plataforma[];
  soMenor: boolean;
  soNovas: boolean;
  ordem: Ordem;
};

export type ParametrosUrl = Record<string, string | string[] | undefined>;

function valor(p: ParametrosUrl, chave: string): string | null {
  const v = p[chave];
  const texto = Array.isArray(v) ? v[0] : v;
  return texto && texto.trim() ? texto.trim() : null;
}

function inteiro(texto: string | null, min: number, max: number): number | null {
  if (texto == null || !/^\d+$/.test(texto)) return null;
  const n = Number(texto);
  return n >= min && n <= max ? n : null;
}

function lista(texto: string | null): string[] {
  if (!texto) return [];
  return [...new Set(texto.split(",").map((s) => s.trim()).filter(Boolean))];
}

export function lerFiltros(p: ParametrosUrl): Filtros {
  const busca = valor(p, "q")?.slice(0, 100) ?? null;
  const ordemUrl = valor(p, "ordem");
  const ordem: Ordem = ORDENS.includes(ordemUrl as Ordem)
    ? (ordemUrl as Ordem)
    : busca
      ? "relevancia"
      : "popular";
  const tipo = valor(p, "tipo");
  return {
    busca,
    lojas: lista(valor(p, "lojas"))
      .map((s) => inteiro(s, 1, 32767))
      .filter((n): n is number => n != null),
    descontoMin: inteiro(valor(p, "desconto"), 0, 100) ?? DESCONTO_PADRAO,
    precoMax: inteiro(valor(p, "preco"), 0, 100000),
    tipo: tipo === "jogo" || tipo === "dlc" ? tipo : null,
    avaliacaoMin: inteiro(valor(p, "aval"), 0, 100),
    avaliacoesQtdMin: inteiro(valor(p, "avalqtd"), 0, 100_000_000),
    generos: lista(valor(p, "generos")).slice(0, 10),
    plataformas: lista(valor(p, "plat")).filter((s): s is Plataforma =>
      PLATAFORMAS.includes(s as Plataforma),
    ),
    soMenor: valor(p, "menor") === "1",
    soNovas: valor(p, "novas") === "1",
    ordem: ordem === "relevancia" && !busca ? "popular" : ordem,
  };
}

/** Endereço da listagem para estes filtros (só o que difere do padrão). */
export function filtrosParaUrl(f: Filtros): string {
  const p = new URLSearchParams();
  if (f.busca) p.set("q", f.busca);
  if (f.lojas.length) p.set("lojas", f.lojas.join(","));
  if (f.descontoMin !== DESCONTO_PADRAO) p.set("desconto", String(f.descontoMin));
  if (f.precoMax != null) p.set("preco", String(f.precoMax));
  if (f.tipo) p.set("tipo", f.tipo);
  if (f.avaliacaoMin != null) p.set("aval", String(f.avaliacaoMin));
  if (f.avaliacoesQtdMin != null) p.set("avalqtd", String(f.avaliacoesQtdMin));
  if (f.generos.length) p.set("generos", f.generos.join(","));
  if (f.plataformas.length) p.set("plat", f.plataformas.join(","));
  if (f.soMenor) p.set("menor", "1");
  if (f.soNovas) p.set("novas", "1");
  const ordemPadrao: Ordem = f.busca ? "relevancia" : "popular";
  if (f.ordem !== ordemPadrao) p.set("ordem", f.ordem);
  const texto = p.toString().replace(/%2C/gi, ",");
  return texto ? `/?${texto}` : "/";
}

export function filtrosPadrao(): Filtros {
  return lerFiltros({});
}

/** Quantos filtros estão ativos (para o botão "Filtros (3)"). Busca e ordem não contam. */
export function contarFiltros(f: Filtros): number {
  return (
    (f.lojas.length ? 1 : 0) +
    (f.descontoMin !== DESCONTO_PADRAO ? 1 : 0) +
    (f.precoMax != null ? 1 : 0) +
    (f.tipo ? 1 : 0) +
    (f.avaliacaoMin != null ? 1 : 0) +
    (f.avaliacoesQtdMin != null ? 1 : 0) +
    f.generos.length +
    f.plataformas.length +
    (f.soMenor ? 1 : 0) +
    (f.soNovas ? 1 : 0)
  );
}

export type Cursor = { chave: number; id: number };

/** Parâmetros da função buscar_vitrine (migração 3). */
export function parametrosVitrine(f: Filtros, cursor: Cursor | null, limite: number) {
  return {
    p_busca: f.busca,
    p_lojas: f.lojas.length ? f.lojas : null,
    p_desconto_min: f.descontoMin,
    p_preco_max: f.precoMax != null ? f.precoMax * 100 : null,
    p_tipo: f.tipo,
    p_avaliacao_min: f.avaliacaoMin,
    p_avaliacoes_qtd_min: f.avaliacoesQtdMin,
    p_generos: f.generos.length ? f.generos : null,
    p_plataformas: f.plataformas.length ? f.plataformas : null,
    p_so_menor: f.soMenor,
    p_so_novas: f.soNovas,
    p_ordem: f.ordem,
    p_cursor_chave: cursor?.chave ?? null,
    p_cursor_id: cursor?.id ?? null,
    p_limite: limite,
  };
}
