-- =====================================================================
-- Game Hunter BR — Etapa 2: demais fontes (CheapShark, jogos grátis,
-- cotação do dólar e detalhes dos jogos). Só acrescenta: nada é apagado.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Ofertas: de qual coleta vieram. Ausência e encerramento (RN05) passam a
-- ser contados por fonte: uma coleta do CheapShark não encerra os jogos
-- grátis que vieram da Epic, mesmo sendo a mesma loja.
-- ---------------------------------------------------------------------
alter table ofertas add column if not exists fonte text not null default 'steam';

create index if not exists ofertas_fonte_ativas on ofertas (fonte) where ativa;
-- Tela "Grátis agora" (RF18)
create index if not exists ofertas_gratis on ofertas (expira_em) where ativa and preco_atual = 0;

-- ---------------------------------------------------------------------
-- Histórico: preço em R$ para o menor preço histórico entre lojas (RN04).
-- Em US$, é convertido pela cotação do dia em que foi registrado.
-- ---------------------------------------------------------------------
alter table historico_precos add column if not exists preco_brl integer;   -- centavos

update historico_precos h
   set preco_brl = h.preco
  from ofertas o
 where o.id = h.oferta_id and o.moeda = 'BRL' and h.preco_brl is null;

-- ---------------------------------------------------------------------
-- Cotação do dólar (RF09): uma por dia útil, do Banco Central
-- ---------------------------------------------------------------------
create table if not exists cotacoes (
  data       date primary key,
  usd_brl    numeric(8, 4) not null check (usd_brl > 0),
  obtida_em  timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- Jogos: detalhes vindos da Steam (RF08)
-- ---------------------------------------------------------------------
alter table jogos add column if not exists imagens            text[];
alter table jogos add column if not exists video              text;
alter table jogos add column if not exists requisitos_minimos text;

-- Jogos sem AppID são ligados pelo título normalizado (RN02): um por título
create unique index if not exists jogos_titulo_sem_appid
  on jogos (titulo_normalizado) where steam_app_id is null;
create index if not exists jogos_titulo_normalizado on jogos (titulo_normalizado);
-- Fila do enriquecimento: primeiro os que nunca foram detalhados
create index if not exists jogos_detalhes_pendentes
  on jogos (detalhes_atualizados_em nulls first) where steam_app_id is not null;

-- ---------------------------------------------------------------------
-- Lojas fixas. As demais lojas do CheapShark entram pela própria coleta.
-- ---------------------------------------------------------------------
insert into lojas (nome, moeda, id_cheapshark)
values ('Epic Games Store', 'USD', '25'),
       ('GamerPower', 'USD', null)
on conflict (nome) do nothing;

-- ---------------------------------------------------------------------
-- Segurança (RLS): cotações são públicas, como as ofertas
-- ---------------------------------------------------------------------
alter table cotacoes enable row level security;

do $$
begin
  if not exists (select 1 from pg_policies where policyname = 'leitura_publica_cotacoes') then
    create policy leitura_publica_cotacoes on cotacoes for select using (true);
  end if;
end $$;
