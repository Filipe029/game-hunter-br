import { describe, expect, it } from "vitest";

import { contarFiltros, DESCONTO_PADRAO, filtrosParaUrl, lerFiltros, parametrosVitrine } from "../filtros";

describe("filtros no endereço (RF17)", () => {
  it("usa os padrões: desconto 21% (RN01) e mais populares", () => {
    const f = lerFiltros({});
    expect(f.descontoMin).toBe(DESCONTO_PADRAO);
    expect(f.ordem).toBe("popular");
    expect(filtrosParaUrl(f)).toBe("/");
    expect(contarFiltros(f)).toBe(0);
  });

  it("ida e volta pelo endereço", () => {
    const url =
      "/?q=witcher&lojas=1,7&desconto=50&preco=60&tipo=dlc&aval=80&avalqtd=1000&generos=RPG,Um jogador&plat=linux,steam_deck&menor=1&novas=1&ordem=preco";
    const f = lerFiltros(Object.fromEntries(new URL(url, "http://x").searchParams));
    expect(f).toMatchObject({
      busca: "witcher", lojas: [1, 7], descontoMin: 50, precoMax: 60, tipo: "dlc",
      avaliacaoMin: 80, avaliacoesQtdMin: 1000, generos: ["RPG", "Um jogador"],
      plataformas: ["linux", "steam_deck"], soMenor: true, soNovas: true, ordem: "preco",
    });
    expect(lerFiltros(Object.fromEntries(new URL(filtrosParaUrl(f), "http://x").searchParams))).toEqual(f);
    expect(contarFiltros(f)).toBe(12);
  });

  it("busca sem ordem escolhida ordena por relevância", () => {
    expect(lerFiltros({ q: "hollow" }).ordem).toBe("relevancia");
    expect(filtrosParaUrl(lerFiltros({ q: "hollow" }))).toBe("/?q=hollow");
    expect(lerFiltros({ ordem: "relevancia" }).ordem).toBe("popular");
  });

  it("ignora valores inválidos", () => {
    const f = lerFiltros({ desconto: "abc", preco: "-5", tipo: "xbox", plat: "ps5,mac", lojas: "a,3", ordem: "aleatorio" });
    expect(f).toMatchObject({ descontoMin: 21, precoMax: null, tipo: null, plataformas: ["mac"], lojas: [3], ordem: "popular" });
  });

  it("desconto zero fica no endereço", () => {
    expect(filtrosParaUrl(lerFiltros({ desconto: "0" }))).toBe("/?desconto=0");
  });
});

describe("parâmetros da função buscar_vitrine", () => {
  it("converte reais para centavos e listas vazias para null", () => {
    const p = parametrosVitrine(lerFiltros({ preco: "60" }), { chave: -10, id: 5 }, 24);
    expect(p).toMatchObject({
      p_preco_max: 6000, p_lojas: null, p_generos: null, p_plataformas: null,
      p_desconto_min: 21, p_cursor_chave: -10, p_cursor_id: 5, p_limite: 24,
    });
  });
});
