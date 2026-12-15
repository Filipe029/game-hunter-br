import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono, Space_Grotesk } from "next/font/google";
import { ThemeProvider } from "next-themes";

import { Cabecalho } from "@/components/Cabecalho";

import "./globals.css";

const inter = Inter({ variable: "--fonte-inter", subsets: ["latin"] });
const space = Space_Grotesk({ variable: "--fonte-space", subsets: ["latin"], weight: ["500", "600", "700"] });
const mono = JetBrains_Mono({ variable: "--fonte-mono", subsets: ["latin"], weight: ["500", "700"] });

export const metadata: Metadata = {
  title: {
    default: "Game Hunter BR — promoções de jogos de PC",
    template: "%s · Game Hunter BR",
  },
  description:
    "Todas as promoções de jogos de PC da Steam, Epic, GOG, Fanatical e outras lojas, com preço em reais, histórico de preços e jogos grátis.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#0e1110" },
    { media: "(prefers-color-scheme: light)", color: "#f4f6f2" },
  ],
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-BR" suppressHydrationWarning className={`${inter.variable} ${space.variable} ${mono.variable}`}>
      <body className="flex min-h-dvh flex-col">
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
          <a href="#conteudo" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-lima focus:px-3 focus:py-2 focus:text-sobre-lima">
            Pular para o conteúdo
          </a>
          <Cabecalho />
          <main id="conteudo" className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 md:px-6">
            {children}
          </main>
          <footer className="border-t border-borda py-6 text-center text-xs tracking-wider text-suave">
            Game Hunter BR · preços atualizados 2x por dia · valores em US$ convertidos pela cotação do
            dia (Banco Central)
          </footer>
        </ThemeProvider>
      </body>
    </html>
  );
}
