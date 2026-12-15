"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useTheme } from "next-themes";
import { Suspense, useRef, useState, useSyncExternalStore } from "react";

import { filtrosParaUrl, lerFiltros } from "@/lib/filtros";

import { IconeBusca, IconeLua, IconeMonitor, IconeSol } from "./Icones";
import { Logo } from "./Logo";

function CampoBusca({ className = "" }: { className?: string }) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const atual = params.get("q") ?? "";
  const [texto, setTexto] = useState(atual);
  const [enviado, setEnviado] = useState(atual);
  const [anterior, setAnterior] = useState(atual);
  const espera = useRef<ReturnType<typeof setTimeout>>(undefined);

  // A busca mudou por fora (voltar do navegador, "Limpar filtros"): atualiza o campo.
  // Se foi a própria digitação que mudou o endereço, não mexe no que está sendo digitado.
  if (atual !== anterior) {
    setAnterior(atual);
    if (atual !== enviado) setTexto(atual);
  }

  const buscar = (termo: string) => {
    const base = pathname === "/" ? lerFiltros(Object.fromEntries(params.entries())) : lerFiltros({});
    const busca = termo.trim() || null;
    if (busca === base.busca) return;
    setEnviado(busca ?? "");
    // A ordem por relevância só faz sentido com busca; sem busca volta para popularidade
    const ordem = busca ? "relevancia" : base.ordem === "relevancia" ? "popular" : base.ordem;
    router.push(filtrosParaUrl({ ...base, busca, ordem }), { scroll: false });
  };

  return (
    <form
      role="search"
      className={`relative ${className}`}
      onSubmit={(e) => {
        e.preventDefault();
        clearTimeout(espera.current);
        buscar(texto);
      }}
    >
      <IconeBusca className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-suave" />
      <input
        type="search"
        name="q"
        value={texto}
        onChange={(e) => {
          setTexto(e.target.value);
          clearTimeout(espera.current);
          if (pathname === "/") espera.current = setTimeout(() => buscar(e.target.value), 500);
        }}
        placeholder="Buscar jogo… (ex.: witcher, hollow knight)"
        aria-label="Buscar jogo pelo nome"
        className="h-11 w-full rounded-[12px] border border-borda bg-surface pr-4 pl-10 text-sm outline-none placeholder:text-suave focus:border-lima"
      />
    </form>
  );
}

const montadoNoCliente = () => () => {};

function AlternarTema() {
  const { theme, setTheme } = useTheme();
  // next-themes só sabe o tema no navegador: antes disso, nenhum botão aparece marcado
  const montado = useSyncExternalStore(montadoNoCliente, () => true, () => false);
  const opcoes = [
    { valor: "light", nome: "Tema claro", Icone: IconeSol },
    { valor: "dark", nome: "Tema escuro", Icone: IconeLua },
    { valor: "system", nome: "Tema do sistema", Icone: IconeMonitor },
  ];
  return (
    <div className="flex rounded-[12px] border border-borda bg-surface p-1" role="radiogroup" aria-label="Tema">
      {opcoes.map(({ valor, nome, Icone }) => {
        const ativo = montado && theme === valor;
        return (
          <button
            key={valor}
            type="button"
            role="radio"
            aria-checked={ativo}
            aria-label={nome}
            title={nome}
            onClick={() => setTheme(valor)}
            className={`flex size-8 items-center justify-center rounded-lg transition ${ativo ? "bg-surface-2 text-lima-texto" : "text-suave hover:text-texto"}`}
          >
            <Icone tamanho={16} />
          </button>
        );
      })}
    </div>
  );
}

/** Destaca a seção atual. Fica dentro de <Suspense>: o endereço só existe na hora do acesso. */
function NavegacaoAtiva({ celular = false }: { celular?: boolean }) {
  return <Navegacao celular={celular} pathname={usePathname()} />;
}

function Navegacao({ celular = false, pathname = "" }: { celular?: boolean; pathname?: string }) {
  const links = [
    { href: "/", nome: "Ofertas", ativo: pathname === "/" || pathname.startsWith("/jogo") },
    { href: "/gratis", nome: "Grátis agora", ativo: pathname.startsWith("/gratis") },
  ];
  if (celular) {
    return (
      <nav aria-label="Seções" className="grid grid-cols-2 rounded-[12px] border border-borda bg-surface p-1 md:hidden">
        {links.map((l) => (
          <Link
            key={l.href}
            href={l.href}
            aria-current={l.ativo ? "page" : undefined}
            className={`flex h-9 items-center justify-center rounded-lg text-sm font-semibold ${l.ativo ? "bg-lima text-sobre-lima" : "text-suave"}`}
          >
            {l.nome}
          </Link>
        ))}
      </nav>
    );
  }
  return (
    <nav aria-label="Seções" className="hidden items-center gap-6 md:flex">
      {links.map((l) => (
        <Link
          key={l.href}
          href={l.href}
          aria-current={l.ativo ? "page" : undefined}
          className={`border-b-2 py-1 text-sm font-bold tracking-wider uppercase transition ${l.ativo ? "border-lima text-lima-texto" : "border-transparent text-suave hover:text-texto"}`}
        >
          {l.nome}
        </Link>
      ))}
    </nav>
  );
}

export function Cabecalho() {
  return (
    <header className="sticky top-0 z-30 border-b border-borda bg-[color-mix(in_srgb,var(--bg)_88%,transparent)] backdrop-blur">
      <div className="mx-auto flex max-w-[1400px] flex-col gap-3 px-4 py-3 md:flex-row md:items-center md:gap-6 md:px-6">
        <div className="flex items-center justify-between gap-4">
          <Link href="/" aria-label="Game Hunter BR: início" className="shrink-0">
            <Logo />
          </Link>
          <div className="md:hidden">
            <AlternarTema />
          </div>
        </div>
        <Suspense fallback={<div className="h-11 flex-1 rounded-[12px] border border-borda bg-surface" />}>
          <CampoBusca className="flex-1" />
        </Suspense>
        <Suspense fallback={<Navegacao celular />}>
          <NavegacaoAtiva celular />
        </Suspense>
        <Suspense fallback={<Navegacao />}>
          <NavegacaoAtiva />
        </Suspense>
        <div className="hidden md:block">
          <AlternarTema />
        </div>
      </div>
    </header>
  );
}
