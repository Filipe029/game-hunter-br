# Site do Game Hunter BR

Next.js 16 (App Router, Cache Components) + TypeScript + Tailwind 4 + Recharts, lendo o Supabase com a
chave pública. Design: `.superdesign/design-system.md` na raiz do repositório.

> Esta versão do Next.js muda APIs e convenções: antes de mexer, leia o `AGENTS.md` e o guia em
> `node_modules/next/dist/docs/`.

## Rodar no computador

```powershell
cd site
npm install
copy .env.example .env.local   # e preencha a URL e a chave anon do Supabase
npm run dev                    # http://localhost:3000
```

Sem o `.env.local` o site abre vazio (sem erro).

## Comandos

```powershell
npm test            # testes de lib/ (vitest)
npm run lint
npm run typecheck
npm run build       # também valida a pré-renderização (Cache Components)
```

## Estrutura

```
app/
  page.tsx                      listagem (RF12–RF17), filtros no endereço
  jogo/[id]/[[...slug]]/page.tsx  página do jogo (RF20–RF22)
  gratis/page.tsx               grátis agora (RF18)
components/                     cards, filtros, gráfico, galeria, cabeçalho…
lib/
  dados.ts       leituras no servidor, com "use cache" (15 min)
  filtros.ts     filtros ⇄ endereço ⇄ parâmetros de buscar_vitrine
  formato.ts     preços (RN11), faixas de desconto, datas
```

As consultas ficam no banco (`supabase/migrations/20261217000000_etapa3_consulta.sql`):
`buscar_vitrine`, `opcoes_filtro`, `ofertas_do_jogo`, `historico_do_jogo` e a view `gratis_agora`.

## Publicar na Vercel (plano Hobby, grátis)

1. Em <https://vercel.com>, **Add New → Project**, importe o repositório `game-hunter-br`.
2. **Root Directory**: `site`.
3. **Environment Variables**: `NEXT_PUBLIC_SUPABASE_URL` e `NEXT_PUBLIC_SUPABASE_ANON_KEY`.
4. **Deploy**. Cada push na `main` publica; cada branch ganha uma prévia.
