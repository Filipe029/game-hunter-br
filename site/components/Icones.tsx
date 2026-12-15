/** Ícones simples em traço (24×24), herdam a cor do texto. */
import type { SVGProps } from "react";

type Props = SVGProps<SVGSVGElement> & { tamanho?: number };

function Icone({ tamanho = 18, children, ...resto }: Props) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={tamanho}
      height={tamanho}
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...resto}
    >
      {children}
    </svg>
  );
}

export const IconeBusca = (p: Props) => (
  <Icone {...p}><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></Icone>
);
export const IconeFiltro = (p: Props) => (
  <Icone {...p}><path d="M4 6h16M7 12h10M10 18h4" /></Icone>
);
export const IconeGrade = (p: Props) => (
  <Icone {...p}><rect x="4" y="4" width="7" height="7" rx="1.5" /><rect x="13" y="4" width="7" height="7" rx="1.5" /><rect x="4" y="13" width="7" height="7" rx="1.5" /><rect x="13" y="13" width="7" height="7" rx="1.5" /></Icone>
);
export const IconeLista = (p: Props) => (
  <Icone {...p}><path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01" /></Icone>
);
export const IconeSol = (p: Props) => (
  <Icone {...p}><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></Icone>
);
export const IconeLua = (p: Props) => (
  <Icone {...p}><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z" /></Icone>
);
export const IconeMonitor = (p: Props) => (
  <Icone {...p}><rect x="3" y="4" width="18" height="12" rx="2" /><path d="M8 20h8M12 16v4" /></Icone>
);
export const IconeRelogio = (p: Props) => (
  <Icone {...p}><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></Icone>
);
export const IconeMira = (p: Props) => (
  <Icone {...p}><circle cx="12" cy="12" r="7" /><path d="M12 2v4M12 18v4M2 12h4M18 12h4" /><circle cx="12" cy="12" r="1" fill="currentColor" /></Icone>
);
export const IconeExterno = (p: Props) => (
  <Icone {...p}><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" /></Icone>
);
export const IconePlay = (p: Props) => (
  <Icone {...p}><path d="M8 5v14l11-7Z" fill="currentColor" /></Icone>
);
export const IconeFechar = (p: Props) => (
  <Icone {...p}><path d="M6 6l12 12M18 6 6 18" /></Icone>
);
export const IconeCheck = (p: Props) => (
  <Icone {...p}><path d="m5 12 5 5 9-10" /></Icone>
);
export const IconeSeta = (p: Props) => (
  <Icone {...p}><path d="m6 9 6 6 6-6" /></Icone>
);
export const IconeGrafico = (p: Props) => (
  <Icone {...p}><path d="M4 19h16M5 15l4-5 4 3 6-7" /></Icone>
);
export const IconeInfo = (p: Props) => (
  <Icone {...p}><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></Icone>
);
