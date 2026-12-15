/**
 * Símbolo do Game Hunter BR (mira + G + direcional), o mesmo de
 * .superdesign/brand/logo-marca.svg, com as cores vindas do tema.
 */
export function SimboloLogo({ tamanho = 32, className = "" }: { tamanho?: number; className?: string }) {
  const r = (x: number, y: number) => (
    <rect key={`${x}-${y}`} x={x - 2.9} y={y - 2.9} width="5.8" height="5.8" rx="1.2" />
  );
  return (
    <svg
      viewBox="0 0 100 100"
      width={tamanho}
      height={tamanho}
      aria-hidden="true"
      className={className}
    >
      <circle
        cx="50"
        cy="50"
        r="37"
        fill="none"
        stroke="var(--logo-mira)"
        strokeWidth="5"
        strokeDasharray="49.11 9"
        strokeDashoffset="53.61"
      />
      <g stroke="var(--logo-mira)" strokeWidth="5">
        <line x1="50" y1="6" x2="50" y2="21" />
        <line x1="50" y1="79" x2="50" y2="94" />
        <line x1="6" y1="50" x2="21" y2="50" />
        <line x1="79" y1="50" x2="94" y2="50" />
      </g>
      <path
        fill="var(--logo-g)"
        d="M31 31.5 H79 L74 42 H36 L32.5 45.5 V61.5 L36 65 H59.5 V62.5 H54.5 V53.5 H69 V71 L64.5 75.5 H31 L23 67.5 V39.5 Z"
      />
      <g fill="var(--logo-mira)">{[r(43.3, 47.3), r(43.3, 59.9), r(37, 53.6), r(49.6, 53.6)]}</g>
    </svg>
  );
}

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <SimboloLogo tamanho={34} />
      <span className="font-display text-lg font-bold tracking-tight whitespace-nowrap">
        GAME HUNTER
        <span className="ml-1.5 rounded-[5px] bg-lima px-1.5 py-0.5 align-middle text-[11px] font-bold text-sobre-lima">
          BR
        </span>
      </span>
    </span>
  );
}
