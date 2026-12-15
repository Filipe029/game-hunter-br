"use client";

import { useSyncExternalStore } from "react";

/** Cards ou lista compacta, lembrado no navegador (RF16). */
export type Visao = "cards" | "lista";

const CHAVE = "ghbr:visao";
const EVENTO = "ghbr:visao";

function ler(): Visao {
  try {
    return localStorage.getItem(CHAVE) === "lista" ? "lista" : "cards";
  } catch {
    return "cards";
  }
}

function assinar(aviso: () => void) {
  window.addEventListener(EVENTO, aviso);
  window.addEventListener("storage", aviso);
  return () => {
    window.removeEventListener(EVENTO, aviso);
    window.removeEventListener("storage", aviso);
  };
}

export function useVisao(): [Visao, (v: Visao) => void] {
  const visao = useSyncExternalStore(assinar, ler, () => "cards" as Visao);
  const definir = (v: Visao) => {
    try {
      localStorage.setItem(CHAVE, v);
    } catch {
      /* navegação privada: só não lembra */
    }
    window.dispatchEvent(new Event(EVENTO));
  };
  return [visao, definir];
}
