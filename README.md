# 🎯 Game Hunter BR

Caça promoções de jogos de PC: coleta **todas** as promoções da Steam, das lojas
cobertas pelo CheapShark (Epic, GOG, Fanatical…) e os jogos grátis, guarda o
**histórico de preços** e mostra tudo num site com busca e filtros.

> **Etapas 1 a 3 (este código):** banco de dados + coletores rodando sozinhos no
> GitHub Actions duas vezes por dia + o site (pasta `site/`, publicado na Vercel). A constituição do projeto é o
> [REQUISITOS.md](REQUISITOS.md).

## Como funciona

```
GitHub Actions (14:30 e 22:00, horário de Porto Velho), um job por fonte:
   ├─ cambio      cotação do dólar do Banco Central
   │    └─ cheapshark   ofertas das outras lojas, em US$ (loja por loja)
   ├─ steam       busca de promoções da Steam (jogos e DLCs, em R$)
   │    └─ detalhes     descrição, gêneros, imagens… de até 300 jogos por rodada
   └─ gratis      jogos grátis da Epic e do GamerPower
          ↓
   PostgreSQL do Supabase
     ├─ jogos               (um por jogo, ligado entre lojas pelo AppID ou pelo título)
     ├─ lojas / ofertas     (preço atual, desconto, prazo, ativa/encerrada)
     ├─ historico_precos    (só quando o preço muda; com o valor em R$)
     ├─ cotacoes            (dólar do dia)
     └─ execucoes_coleta    (registro de cada coleta, por fonte)
```

A falha de uma fonte não para as outras: cada job falha sozinho e o GitHub
avisa por e-mail.

Regras principais:

- O histórico só ganha uma linha quando o preço ou o desconto mudam.
- Uma oferta que some em **duas coletas seguidas** é encerrada (sem ser apagada),
  e o histórico registra a volta ao preço original.
- Se uma coleta trouxer menos da metade dos itens da média recente, ela é marcada
  como **alerta**, não encerra nada e a execução falha no GitHub (que te avisa por e-mail).
- Pacotes, coleções e trilhas sonoras são ignorados.
- Valores em dinheiro ficam em **centavos**, na moeda da oferta (ex.: `17160` = R$ 171,60).
  Ofertas em dólar ganham no histórico o valor em R$ pela cotação do dia.
- Jogos grátis com prazo são encerrados quando o prazo vence.
- Os detalhes dos jogos vêm aos poucos (a Steam limita as requisições): os mais
  populares primeiro, e cada jogo é atualizado de novo a cada 30 dias.

## Passo a passo para colocar no ar

### 1. Criar o banco no Supabase

1. Crie uma conta em <https://supabase.com> e um projeto novo
   (região **South America (São Paulo)**). Guarde a senha do banco.
2. Abra **SQL Editor → New query**, cole o conteúdo de
   `supabase/migrations/20261215000000_etapa1_coleta.sql` e clique em **Run**.
   Repita com cada migração seguinte de `supabase/migrations/`, em ordem
   (ex.: `20261216000000_etapa2_fontes.sql`).
3. Vá em **Connect** (ou *Project Settings → Database*) e copie a connection
   string do **Session pooler**. Ela funciona no GitHub Actions, que não tem IPv6.
   Troque `[YOUR-PASSWORD]` pela senha do banco.

### 2. Testar no seu computador (Windows)

```powershell
cd game-hunter-br
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env        # e cole a connection string em DATABASE_URL

# Só busca e mostra os 15 mais populares (não grava nada):
python -m coletor steam --simular --max-paginas 1

# Grava uma amostra (2 páginas por categoria; não encerra nada):
python -m coletor steam --max-paginas 2

# Coleta completa (~10 a 15 minutos, por causa da pausa entre páginas):
python -m coletor steam

# As outras fontes aceitam as mesmas opções (--simular, --max-paginas):
python -m coletor cheapshark --simular --max-paginas 1
python -m coletor gratis --simular
python -m coletor cambio --simular
python -m coletor detalhes --simular --apps 292030,413150
python -m coletor detalhes --limite 20        # detalha os 20 próximos da fila
```

> Redes corporativas podem bloquear a Steam e o CheapShark. Nesse caso, rode
> pelo GitHub Actions (passo 3).

### 3. Subir para o GitHub e agendar

1. Crie o repositório **público** `game-hunter-br` e envie o código:
   ```bash
   git init && git add . && git commit -m "Etapa 1: banco e coletor da Steam"
   git branch -M main
   git remote add origin https://github.com/Filipe029/game-hunter-br.git
   git push -u origin main
   ```
2. Em **Settings → Secrets and variables → Actions → New repository secret**,
   crie `DATABASE_URL` com a connection string do passo 1.
3. Em **Actions → Coleta de promoções → Run workflow**, rode a primeira coleta à mão.
   Depois disso, ela roda sozinha duas vezes por dia.

> ⚠️ O `.env` está no `.gitignore`. Nunca coloque a senha do banco no código:
> o repositório é público.

> ⚠️ Em repositórios públicos, o GitHub desativa workflows agendados depois de
> um tempo sem atividade no repositório (hoje, 60 dias). Se a coleta parar, é só
> reativar em **Actions** ou fazer qualquer commit.

## Conferindo os dados (SQL Editor do Supabase)

```sql
-- Últimas coletas
select id, fonte, status, itens, novas, alteradas, encerradas, inicio, fim, mensagem
  from execucoes_coleta order by inicio desc limit 10;

-- Ofertas ativas por fonte
select fonte, count(*) from ofertas where ativa group by fonte;

-- Grátis agora
select j.titulo, l.nome as loja, o.expira_em, o.url
  from ofertas o join jogos j on j.id = o.jogo_id join lojas l on l.id = o.loja_id
 where o.ativa and o.preco_atual = 0 order by o.expira_em nulls last;

-- 20 promoções mais populares agora
select j.titulo, o.desconto_pct, o.preco_atual / 100.0 as preco, j.avaliacoes_qtd
  from ofertas o join jogos j on j.id = o.jogo_id
 where o.ativa
 order by j.avaliacoes_qtd desc nulls last limit 20;

-- Histórico de um jogo
select h.registrado_em, h.preco / 100.0 as preco, h.desconto_pct
  from historico_precos h join ofertas o on o.id = h.oferta_id
  join jogos j on j.id = o.jogo_id
 where j.titulo ilike '%skyrim%' order by h.registrado_em;
```

## Testes

```bash
pytest                                   # testes do leitor e de texto
TEST_DATABASE_URL=postgresql://... pytest   # inclui os testes de banco
```

`TEST_DATABASE_URL` deve apontar para um banco de **teste vazio**: os testes
apagam e recriam as tabelas. No GitHub, o workflow **Testes** sobe um PostgreSQL
temporário e roda tudo a cada push.

Os testes dos leitores usam respostas reais salvas em `tests/fixtures/`. Se uma
fonte mudar de formato, o teste dela quebra: rode **Actions → Amostras das fontes
→ Run workflow**, baixe o artifact `amostras`, troque o arquivo em
`tests/fixtures/` e ajuste o leitor em `coletor/fontes/`.

## Estrutura

```
coletor/
  __main__.py        comandos "python -m coletor <fonte>"
  config.py          variáveis de ambiente
  http.py            cliente HTTP com pausa e novas tentativas
  texto.py           normalização de títulos, preços e HTML
  modelo.py          formato comum das ofertas de todas as fontes
  banco.py           gravação no PostgreSQL
  amostras.py        captura respostas reais das fontes (para os testes)
  fontes/
    steam.py           busca de promoções da Steam
    steam_detalhes.py  detalhes dos jogos e Steam Deck
    cheapshark.py      ofertas das outras lojas
    gratis.py          jogos grátis da Epic e do GamerPower
    cambio.py          cotação do dólar (Banco Central)
supabase/migrations/ estrutura do banco
tests/               testes (pytest)
.github/workflows/   coleta agendada e testes
```

## Site

O site (Next.js) fica em [`site/`](site/README.md): listagem com busca, filtros e
ordenação, página do jogo com gráfico do histórico e "Grátis agora". Para rodar,
testar e publicar na Vercel, veja o [README do site](site/README.md).

## Próximas etapas

4. Login, lista de desejos e coleções
5. Notificações no celular e no navegador
