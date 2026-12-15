"use client";
/* eslint-disable @next/next/no-img-element -- imagens do CDN da loja, sem otimização da Vercel (RNF01) */

import { useEffect, useRef, useState } from "react";

import { Capa } from "./Capa";
import { IconePlay } from "./Icones";

/** Trailer em streaming (HLS). Safari toca nativo; os outros navegadores usam hls.js. */
function Trailer({ src, titulo }: { src: string; titulo: string }) {
  const video = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const el = video.current;
    if (!el) return;
    if (!src.includes(".m3u8") || el.canPlayType("application/vnd.apple.mpegurl")) {
      el.src = src;
      return;
    }
    let destruir: (() => void) | undefined;
    import("hls.js").then(({ default: Hls }) => {
      if (!Hls.isSupported()) return;
      const hls = new Hls();
      hls.loadSource(src);
      hls.attachMedia(el);
      destruir = () => hls.destroy();
    });
    return () => destruir?.();
  }, [src]);
  return (
    <video ref={video} controls autoPlay playsInline className="aspect-video w-full bg-black" aria-label={`Trailer de ${titulo}`} />
  );
}

export function Galeria({
  titulo,
  capa,
  imagens,
  video,
}: {
  titulo: string;
  capa: string | null;
  imagens: string[];
  video: string | null;
}) {
  const [selecionada, setSelecionada] = useState<number | "trailer" | null>(null);
  const principal = typeof selecionada === "number" ? imagens[selecionada] : null;

  return (
    <div className="space-y-3">
      <div className="overflow-hidden rounded-[14px] border border-borda bg-surface">
        {selecionada === "trailer" && video ? (
          <Trailer src={video} titulo={titulo} />
        ) : principal ? (
          <img src={principal} alt={`Imagem ${Number(selecionada) + 1} de ${titulo}`} className="aspect-video w-full object-cover" />
        ) : (
          <Capa src={capa} titulo={titulo} prioridade />
        )}
      </div>
      {(imagens.length > 0 || video) && (
        <ul className="flex gap-2 overflow-x-auto pb-1" aria-label="Imagens e trailer">
          {video && (
            <li className="shrink-0">
              <button
                type="button"
                onClick={() => setSelecionada("trailer")}
                aria-pressed={selecionada === "trailer"}
                className={`flex aspect-video w-28 flex-col items-center justify-center gap-1 rounded-lg border bg-surface-2 text-[10px] font-bold tracking-wider text-suave uppercase ${selecionada === "trailer" ? "border-lima" : "border-borda"}`}
              >
                <IconePlay tamanho={20} className="text-lima-texto" />
                Trailer
              </button>
            </li>
          )}
          {imagens.map((src, i) => (
            <li key={src} className="shrink-0">
              <button
                type="button"
                onClick={() => setSelecionada(i)}
                aria-pressed={selecionada === i}
                aria-label={`Ver imagem ${i + 1}`}
                className={`block overflow-hidden rounded-lg border ${selecionada === i ? "border-lima" : "border-borda"}`}
              >
                <img src={src.replace(".1920x1080", ".600x338")} alt="" loading="lazy" className="aspect-video w-28 object-cover" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
