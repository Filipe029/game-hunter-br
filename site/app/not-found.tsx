import Link from "next/link";

import { Radar } from "@/components/ListaInfinita";

export default function NaoEncontrado() {
  return (
    <div className="flex flex-col items-center gap-4 py-20 text-center">
      <Radar tamanho={56} />
      <h1 className="font-display text-3xl font-bold">Alvo fora do radar</h1>
      <p className="max-w-md text-suave">Não achamos esta página. O jogo pode ter saído das promoções ou o endereço está errado.</p>
      <Link href="/" className="rounded-[10px] bg-lima px-5 py-3 font-semibold text-sobre-lima">
        Ver ofertas
      </Link>
    </div>
  );
}
