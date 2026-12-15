-- =====================================================================
-- Game Hunter BR — Etapa 1: estrutura da coleta (lojas, jogos, ofertas,
-- histórico de preços e registro das execuções)
-- Valores em dinheiro são guardados em CENTAVOS (inteiros), na moeda da oferta.
-- =====================================================================

create extension if not exists pg_trgm;

-- ---------------------------------------------------------------------
-- Lojas
-- ---------------------------------------------------------------------
create table if not exists lojas (
  id             smallserial primary key,
  nome           text not null unique,
  moeda          char(3) not null default 'USD',
  id_cheapshark  text unique
);

insert into lojas (nome, moeda, id_cheapshark)
values ('Steam', 'BRL', '1')
on conflict (nome) do nothing;

-- ---------------------------------------------------------------------
-- Jogos (um registro por jogo, independente da loja)
-- ---------------------------------------------------------------------
create table if not exists jogos (
  id                      bigserial primary key,
  steam_app_id            integer unique,
  titulo                  text not null,
  titulo_normalizado      text not null,
  tipo                    text not null default 'jogo' check (tipo in ('jogo', 'dlc')),
  descricao               text,
  generos                 text[],
  tags                    text[],
  plataformas             text[],
  steam_deck              text,
  imagem_capa             text,
  avaliacoes_qtd          integer,
  avaliacoes_pct          smallint,
  avaliacoes_rotulo       text,
  detalhes_atualizados_em timestamptz,
  criado_em               timestamptz not null default now(),
  atualizado_em           timestamptz not null default now()
);

-- Busca por nome tolerante a erros de digitação (RF13)
create index if not exists jogos_titulo_trgm
  on jogos using gin (titulo_normalizado gin_trgm_ops);
create index if not exists jogos_popularidade
  on jogos (avaliacoes_qtd desc nulls last);

-- ---------------------------------------------------------------------
-- Ofertas (um jogo em uma loja)
-- ---------------------------------------------------------------------
create table if not exists ofertas (
  id                   bigserial primary key,
  jogo_id              bigint not null references jogos (id) on delete cascade,
  loja_id              smallint not null references lojas (id),
  id_externo           text not null,
  url                  text not null,
  moeda                char(3) not null,
  preco_original       integer,               -- centavos
  preco_atual          integer not null,      -- centavos
  desconto_pct         smallint not null default 0,
  expira_em            timestamptz,
  ativa                boolean not null default true,
  ausencias            smallint not null default 0,   -- coletas seguidas sem aparecer (RN05)
  inicio_promocao_em   timestamptz not null default now(), -- para "ofertas novas" (RN07)
  ultima_vez_em        timestamptz not null default now(),
  atualizado_em        timestamptz not null default now(),
  unique (loja_id, id_externo)
);

create index if not exists ofertas_ativas_desconto on ofertas (desconto_pct desc) where ativa;
create index if not exists ofertas_ativas_preco    on ofertas (preco_atual)       where ativa;
create index if not exists ofertas_jogo            on ofertas (jogo_id);

-- ---------------------------------------------------------------------
-- Histórico de preços: só grava quando o preço ou o desconto mudam (RN03)
-- ---------------------------------------------------------------------
create table if not exists historico_precos (
  id              bigserial primary key,
  oferta_id       bigint not null references ofertas (id) on delete cascade,
  preco           integer not null,     -- centavos
  preco_original  integer,
  desconto_pct    smallint not null,
  registrado_em   timestamptz not null default now()
);

create index if not exists historico_oferta_data
  on historico_precos (oferta_id, registrado_em desc);

-- ---------------------------------------------------------------------
-- Registro de cada coleta (RF11 / painel de saúde)
-- ---------------------------------------------------------------------
create table if not exists execucoes_coleta (
  id          bigserial primary key,
  fonte       text not null,
  inicio      timestamptz not null default now(),
  fim         timestamptz,
  status      text not null default 'rodando'
              check (status in ('rodando', 'ok', 'alerta', 'erro')),
  paginas     integer,
  itens       integer,
  novas       integer,
  alteradas   integer,
  encerradas  integer,
  mensagem    text
);

create index if not exists execucoes_fonte_inicio on execucoes_coleta (fonte, inicio desc);

-- ---------------------------------------------------------------------
-- Segurança (RLS)
-- O coletor grava com a conexão direta do banco (usuário dono), que não
-- passa pelo RLS. O site só LÊ estas tabelas públicas.
-- execucoes_coleta não tem política pública: só o administrador vê.
-- ---------------------------------------------------------------------
alter table lojas             enable row level security;
alter table jogos             enable row level security;
alter table ofertas           enable row level security;
alter table historico_precos  enable row level security;
alter table execucoes_coleta  enable row level security;

do $$
begin
  if not exists (select 1 from pg_policies where policyname = 'leitura_publica_lojas') then
    create policy leitura_publica_lojas    on lojas            for select using (true);
    create policy leitura_publica_jogos    on jogos            for select using (true);
    create policy leitura_publica_ofertas  on ofertas          for select using (true);
    create policy leitura_publica_historico on historico_precos for select using (true);
  end if;
end $$;
