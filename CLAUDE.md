# Game Hunter BR

## Constituição do projeto

[REQUISITOS.md](REQUISITOS.md) é a constituição do projeto e prevalece sobre qualquer outra fonte.

- Antes de implementar algo, localize os requisitos envolvidos (RF, RN, RNF) e siga-os. Cite os IDs em
  comentários, testes e mensagens de commit quando ajudar a entender o porquê (ex.: "RN03").
- Não implemente nada que esteja em "Fora do escopo" (seção 9) nem que fuja da etapa atual sem perguntar.
- Se um pedido contrariar o documento, aponte o conflito e pergunte antes de seguir. Mudanças de requisito,
  regra ou decisão entram primeiro no REQUISITOS.md (com versão e data atualizadas) e só depois no código.
- Respeite os limites dos planos gratuitos (RNF01 e seção 8): nada que exija serviço pago.

## Situação atual

Etapa 3 (Consulta): site Next.js em `site/` (ver `site/README.md`), lendo as funções SQL da migração 3.
O Next.js instalado (16.x) tem APIs novas: leia `site/AGENTS.md` e `site/node_modules/next/dist/docs/` antes de
mexer no site. Visual: siga `.superdesign/design-system.md`.

Já no ar (etapas 1 e 2): coletores da Steam, CheapShark, jogos grátis (Epic e GamerPower), cotação do
dólar e detalhes dos jogos, um job por fonte no GitHub Actions. Detalhes no [README.md](README.md).
A rede de trabalho bloqueia a Steam e o CheapShark: teste os leitores com as fixtures e rode as coletas
pelo GitHub Actions.

## Convenções

- Código, tabelas, colunas e mensagens em português, como no restante do projeto.
- Python 3.12 com tipagem; HTTP via `httpx` usando o `Cliente` de `coletor/http.py` (pausa e novas tentativas).
- Valores em dinheiro sempre em centavos (inteiros).
- Mudanças no banco só por nova migração em `supabase/migrations/`; nunca editar migração já aplicada.
- O repositório é público: nenhuma senha ou chave no código; use `.env` (local) e secrets do GitHub/Vercel.

## Comandos

```powershell
.venv\Scripts\activate
pytest                                            # testes (os de banco exigem TEST_DATABASE_URL)
python -m coletor steam --simular --max-paginas 1 # busca sem gravar
cd site; npm test; npm run lint; npm run typecheck; npm run build
```
