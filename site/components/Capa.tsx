/* eslint-disable @next/next/no-img-element --
   Capas vêm do CDN das lojas. <img> simples evita gastar a cota grátis de
   otimização de imagens da Vercel (RNF01). */

/** Capa 460×215 (proporção 2,14:1) com espaço reservado quando não há imagem. */
export function Capa({
  src,
  titulo,
  prioridade = false,
  className = "",
}: {
  src: string | null;
  titulo: string;
  prioridade?: boolean;
  className?: string;
}) {
  return (
    <div className={`relative aspect-[460/215] overflow-hidden bg-surface-2 ${className}`}>
      {src ? (
        <img
          src={src}
          alt={titulo}
          loading={prioridade ? "eager" : "lazy"}
          fetchPriority={prioridade ? "high" : "auto"}
          decoding="async"
          className="size-full object-cover"
        />
      ) : (
        <div className="flex size-full items-center justify-center p-4 text-center text-xs font-semibold tracking-widest text-suave uppercase">
          {titulo}
        </div>
      )}
    </div>
  );
}
