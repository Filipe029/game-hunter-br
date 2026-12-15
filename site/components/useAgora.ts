"use client";

import { useEffect, useState } from "react";

/**
 * Hora atual no navegador, atualizada a cada `intervalo` ms. Começa em null no
 * servidor e na primeira renderização, para não divergir do HTML pré-renderizado.
 */
export function useAgora(intervalo = 60_000): number | null {
  const [agora, setAgora] = useState<number | null>(null);
  useEffect(() => {
    const atualizar = () => setAgora(Date.now());
    const inicio = setTimeout(atualizar, 0);
    const id = setInterval(atualizar, intervalo);
    return () => {
      clearTimeout(inicio);
      clearInterval(id);
    };
  }, [intervalo]);
  return agora;
}
