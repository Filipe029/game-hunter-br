import { describe, expect, it } from "vitest";

import {
  exibirPreco,
  faixaDesconto,
  formatarAvaliacoes,
  formatarOriginal,
  formatarReais,
  slug,
  tempoRestante,
  terminaEmBreve,
} from "../formato";

describe("preços (RN11)", () => {
  it("formata reais e dólares", () => {
    expect(formatarReais(2599)).toBe("R$ 25,99");
    expect(formatarReais(123456)).toBe("R$ 1.234,56");
    expect(formatarOriginal("USD", 999)).toBe("US$ 9.99");
    expect(formatarOriginal("BRL", null)).toBeNull();
  });

  it("mostra dólar convertido com o valor de origem", () => {
    expect(exibirPreco("USD", 999, 5230)).toEqual({ principal: "≈ R$ 52,30", origem: "(US$ 9.99)" });
    expect(exibirPreco("BRL", 2599, 2599)).toEqual({ principal: "R$ 25,99", origem: null });
    expect(exibirPreco("USD", 999, null)).toEqual({ principal: "US$ 9.99", origem: null });
    expect(exibirPreco("USD", 0, 0).principal).toBe("Grátis");
  });

  it("aceita moeda com espaço (char(3) do banco)", () => {
    expect(exibirPreco("BRL ", 100, 100).principal).toBe("R$ 1,00");
  });
});

describe("faixas de desconto (P9)", () => {
  it.each([
    [1, "leve"], [29, "leve"], [30, "boa"], [59, "boa"],
    [60, "otima"], [79, "otima"], [80, "imperdivel"], [100, "imperdivel"],
  ])("%i%% → %s", (pct, faixa) => {
    expect(faixaDesconto(pct)).toBe(faixa);
  });
});

describe("textos", () => {
  it("avaliações", () => {
    expect(formatarAvaliacoes(96, 712304)).toBe("96% positivas · 712.304 avaliações");
    expect(formatarAvaliacoes(100, 1)).toBe("100% positivas · 1 avaliação");
    expect(formatarAvaliacoes(null, 10)).toBeNull();
  });

  it("slug do endereço do jogo", () => {
    expect(slug("The Witcher® 3: Wild Hunt")).toBe("the-witcher-3-wild-hunt");
    expect(slug("Pokémon™ Edição Especial")).toBe("pokemon-edicao-especial");
    expect(slug("ゼルダ")).toBe("jogo");
  });
});

describe("prazos", () => {
  const agora = Date.parse("2026-12-15T12:00:00Z");
  it("contagem regressiva com menos de 24 h", () => {
    expect(tempoRestante("2026-12-15T17:42:10Z", agora)).toBe("05:42:10");
    expect(tempoRestante("2026-12-18T12:00:00Z", agora)).toBe("3 dias");
    expect(tempoRestante("2026-12-15T11:00:00Z", agora)).toBeNull();
  });
  it("termina em breve", () => {
    expect(terminaEmBreve("2026-12-16T11:59:00Z", agora)).toBe(true);
    expect(terminaEmBreve("2026-12-16T12:01:00Z", agora)).toBe(false);
    expect(terminaEmBreve(null, agora)).toBe(false);
  });
});
