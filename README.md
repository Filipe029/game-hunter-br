# 🎯 Game Hunter BR

Caça promoções de jogos de PC: coleta **todas** as promoções da Steam (e, nas
próximas etapas, Epic, GOG, Humble, Fanatical e jogos grátis), guarda o
**histórico de preços** e mostra tudo num site com busca e filtros.

> **Etapa 1 (este código):** banco de dados + coletor da Steam rodando sozinho
> no GitHub Actions duas vezes por dia.

## Como funciona

```
GitHub Actions (14:30 e 22:00, horário de Porto Velho)
   └─ python -m coletor steam
        ├─ percorre a busca de promoções da Steam (jogos e DLCs, preços em R$)
        └─ grava no PostgreSQL do Supabase
             ├─ jogos               (um por jogo)
             ├─ ofertas             (preço atual, desconto, ativa/encerrada)
             ├─ historico_precos    (só quando o preço muda)
             └─ execucoes_coleta    (registro de cada coleta)
```

Regras principais:

- O histórico só ganha uma linha quando o preço ou o desconto mudam.
- Uma oferta que some em **duas coletas seguidas** é encerrada (sem ser apagada),
  e o histórico registra a volta ao preço original.
- Se uma coleta trouxer menos da metade dos itens da média recente, ela é marcada
  como **alerta**, não encerra nada e a execução falha no GitHub (que te avisa por e-mail).
- Pacotes, coleções e trilhas sonoras são ignorados.
- Valores em dinheiro ficam em **centavos** (ex.: `17160` = R$ 171,60).

## Passo a passo para colocar no ar

### 1. Criar o banco no Supabase

1. Crie uma conta em <https://supabase.com> e um projeto novo
   (região **South America (São Paulo)**). Guarde a senha do banco.
2. Abra **SQL Editor → New query**, cole o conteúdo de
   `supabase/migrations/20261215000000_etapa1_coleta.sql` e clique em **Run**.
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
```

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
select id, status, itens, novas, alteradas, encerradas, inicio, fim, mensagem
  from execucoes_coleta order by inicio desc limit 10;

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

Se a Steam mudar o formato da página de busca, o teste `tests/test_steam.py`
quebra. Salve uma resposta nova em `tests/fixtures/steam_busca_pagina.json`
e ajuste `coletor/fontes/steam.py`.

## Estrutura

```
coletor/
  __main__.py        comando "python -m coletor steam"
  config.py          variáveis de ambiente
  http.py            cliente HTTP com pausa e novas tentativas
  texto.py           normalização de títulos e leitura de preços
  banco.py           gravação no PostgreSQL
  fontes/steam.py    leitor da busca de promoções da Steam
supabase/migrations/ estrutura do banco
tests/               testes (pytest)
.github/workflows/   coleta agendada e testes
```

## Próximas etapas

2. CheapShark (Epic, GOG, Humble, Fanatical…), jogos grátis, cotação do dólar
   e detalhes dos jogos (descrição, gêneros, imagens)
3. Site (Next.js) com busca, filtros e gráfico de preços
4. Login, lista de desejos e coleções
5. Notificações no celular e no navegador
