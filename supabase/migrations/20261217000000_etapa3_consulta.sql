-- =====================================================================
-- Game Hunter BR — Etapa 3: consultas do site (listagem, busca, página do
-- jogo e "Grátis agora"). Só acrescenta: nada é apagado.
-- =====================================================================

-- unaccent fica no schema "extensions" (padrão do Supabase). pg_trgm pode estar
-- em "extensions" (Supabase) ou em "public" (testes): as funções abaixo usam
-- search_path = public, extensions para achar os dois.
create schema if not exists extensions;
create extension if not exists unaccent with schema extensions;

-- ---------------------------------------------------------------------
-- Busca por nome (RF13): título em minúsculas, sem acentos e símbolos, com os
-- espaços entre as palavras (permite comparar palavra a palavra e tolerar
-- pequenos erros de digitação com pg_trgm).
-- ---------------------------------------------------------------------
create or replace function normalizar_busca(texto text) returns text
language sql stable
set search_path = public, extensions
as $$
  select nullif(trim(regexp_replace(
           lower(unaccent(regexp_replace(coalesce(texto, ''), '[™®©℠]', '', 'g'))),
           '[^[:alnum:]]+', ' ', 'g')), '')
$$;

alter table jogos add column if not exists titulo_busca text;

create or replace function jogos_preencher_titulo_busca() returns trigger
language plpgsql
set search_path = public, extensions
as $$
begin
  new.titulo_busca := normalizar_busca(new.titulo);
  return new;
end
$$;

drop trigger if exists jogos_titulo_busca on jogos;
create trigger jogos_titulo_busca
  before insert or update of titulo on jogos
  for each row execute function jogos_preencher_titulo_busca();

update jogos set titulo_busca = normalizar_busca(titulo) where titulo_busca is null;

create index if not exists jogos_titulo_busca_trgm on jogos using gin (titulo_busca gin_trgm_ops);

-- ---------------------------------------------------------------------
-- Preço atual em R$ de cada oferta (para ordenar e filtrar por preço entre
-- lojas em moedas diferentes) e menor preço histórico de cada jogo (RN04).
-- ofertas.preco_brl = valor em R$ do último registro do histórico da oferta:
-- assim a comparação com o menor histórico não oscila com o câmbio do dia.
-- ---------------------------------------------------------------------
alter table ofertas add column if not exists preco_brl integer;          -- centavos
alter table jogos   add column if not exists menor_preco_brl integer;    -- centavos
alter table jogos   add column if not exists menor_preco_em  timestamptz;

create index if not exists ofertas_ativas_jogo on ofertas (jogo_id) where ativa;
create index if not exists ofertas_ativas_preco_brl on ofertas (preco_brl) where ativa;

-- Histórico antigo em US$ sem valor em R$: cotação mais próxima da data
update historico_precos h
   set preco_brl = round(h.preco * (
         select c.usd_brl from cotacoes c
          order by (c.data > h.registrado_em::date), abs(c.data - h.registrado_em::date)
          limit 1))::integer
  from ofertas o
 where o.id = h.oferta_id and o.moeda = 'USD' and h.preco_brl is null
   and exists (select 1 from cotacoes);

update ofertas o
   set preco_brl = (select h.preco_brl from historico_precos h
                     where h.oferta_id = o.id
                     order by h.registrado_em desc, h.id desc limit 1)
 where o.preco_brl is null;

-- Menor preço histórico por jogo, em R$, entre todas as lojas (RN04, RF22).
-- Brindes grátis por tempo limitado (preço 0) não contam: senão todo jogo que já
-- foi dado de graça teria "menor preço" R$ 0 para sempre (decisão P10).
-- A data é a da ocorrência mais recente desse preço.
create or replace function atualizar_menor_preco(p_jogos bigint[] default null) returns integer
language sql
set search_path = public, extensions
as $$
  with menor as (
    select o.jogo_id, min(h.preco_brl) as valor
      from historico_precos h
      join ofertas o on o.id = h.oferta_id
     where h.preco_brl > 0
       and (p_jogos is null or o.jogo_id = any(p_jogos))
     group by o.jogo_id
  ), quando as (
    select m.jogo_id, m.valor, max(h.registrado_em) as em
      from menor m
      join ofertas o on o.jogo_id = m.jogo_id
      join historico_precos h on h.oferta_id = o.id and h.preco_brl = m.valor
     group by m.jogo_id, m.valor
  ), alterados as (
    update jogos j
       set menor_preco_brl = q.valor, menor_preco_em = q.em
      from quando q
     where j.id = q.jogo_id
       and (j.menor_preco_brl is distinct from q.valor or j.menor_preco_em is distinct from q.em)
    returning 1
  )
  select count(*)::integer from alterados
$$;

select atualizar_menor_preco();

-- ---------------------------------------------------------------------
-- Vitrine (RF12–RF17): UMA linha por jogo (decisão P8), com a oferta de menor
-- preço em R$ entre as que passam nos filtros e quantas lojas têm o jogo.
-- Paginação por cursor (RNF03): a página seguinte começa depois do par
-- (chave, jogo_id) do último item recebido.
-- ---------------------------------------------------------------------
create or replace function buscar_vitrine(
  p_busca               text     default null,
  p_lojas               smallint[] default null,
  p_desconto_min        integer  default null,
  p_preco_max           integer  default null,    -- centavos de R$
  p_tipo                text     default null,    -- 'jogo' ou 'dlc'
  p_avaliacao_min       integer  default null,    -- % de avaliações positivas
  p_avaliacoes_qtd_min  integer  default null,
  p_generos             text[]   default null,    -- gêneros ou tags (todos)
  p_plataformas         text[]   default null,    -- windows, mac, linux, steam_deck
  p_so_menor            boolean  default false,
  p_so_novas            boolean  default false,
  p_ordem               text     default 'popular',
  p_cursor_chave        double precision default null,
  p_cursor_id           bigint   default null,
  p_limite              integer  default 24
) returns table (
  jogo_id bigint, titulo text, tipo text, imagem_capa text,
  avaliacoes_qtd integer, avaliacoes_pct smallint, plataformas text[], steam_deck text,
  menor_preco_brl integer, menor_preco_em timestamptz,
  oferta_id bigint, loja text, moeda char(3), preco_atual integer, preco_original integer,
  preco_brl integer, desconto_pct smallint, url text, expira_em timestamptz,
  lojas_qtd integer, eh_menor_historico boolean, eh_nova boolean, chave double precision
)
language sql stable
set search_path = public, extensions
set pg_trgm.word_similarity_threshold = 0.4
as $$
  with params as (
    select normalizar_busca(p_busca) as busca,
           case when p_ordem in ('popular', 'desconto', 'preco', 'recentes', 'termina', 'relevancia')
                then p_ordem else 'popular' end as ordem
  ), candidatos_jogos as (
    select j.*,
           case when params.busca is null then null
                else word_similarity(params.busca, j.titulo_busca) end as relevancia
      from jogos j, params
     where (params.busca is null
            or params.busca <% j.titulo_busca
            or j.titulo_busca like '%' || params.busca || '%')
       and (p_tipo is null or j.tipo = p_tipo)
       and (p_avaliacao_min is null or j.avaliacoes_pct >= p_avaliacao_min)
       and (p_avaliacoes_qtd_min is null or j.avaliacoes_qtd >= p_avaliacoes_qtd_min)
       and (p_generos is null or cardinality(p_generos) = 0
            or (coalesce(j.generos, '{}') || coalesce(j.tags, '{}')) @> p_generos)
       and (p_plataformas is null or cardinality(p_plataformas) = 0
            or (coalesce(j.plataformas, '{}') @> array_remove(p_plataformas, 'steam_deck')
                and (not ('steam_deck' = any(p_plataformas))
                     or j.steam_deck in ('verificado', 'jogavel'))))
  ), ofertas_filtradas as (
    select o.*, l.nome as loja_nome,
           count(*) over (partition by o.jogo_id) as qtd,
           bool_or(o.inicio_promocao_em >= now() - interval '24 hours')
             over (partition by o.jogo_id) as alguma_nova
      from ofertas o
      join lojas l on l.id = o.loja_id
     where o.ativa
       and o.jogo_id in (select id from candidatos_jogos)
       and (p_lojas is null or cardinality(p_lojas) = 0 or o.loja_id = any(p_lojas))
       and o.desconto_pct >= coalesce(p_desconto_min, 0)
       and (p_preco_max is null or o.preco_brl <= p_preco_max)
  ), melhor as (
    select distinct on (f.jogo_id) f.*
      from ofertas_filtradas f
     order by f.jogo_id, f.preco_brl asc nulls last, f.desconto_pct desc, f.id
  ), linhas as (
    select j.id as jogo_id, j.titulo, j.tipo, j.imagem_capa, j.avaliacoes_qtd, j.avaliacoes_pct,
           j.plataformas, j.steam_deck, j.menor_preco_brl, j.menor_preco_em,
           m.id as oferta_id, m.loja_nome as loja, m.moeda, m.preco_atual, m.preco_original,
           m.preco_brl, m.desconto_pct, m.url, m.expira_em, m.qtd::integer as lojas_qtd,
           (m.preco_brl > 0 and j.menor_preco_brl is not null
             and m.preco_brl <= j.menor_preco_brl) as eh_menor_historico,
           m.alguma_nova as eh_nova,
           (case params.ordem
              when 'popular'    then -coalesce(j.avaliacoes_qtd, -1)::double precision
              when 'desconto'   then -m.desconto_pct::double precision
              when 'preco'      then coalesce(m.preco_brl, 1e12)::double precision
              when 'recentes'   then -extract(epoch from m.inicio_promocao_em)::double precision
              when 'termina'    then coalesce(extract(epoch from m.expira_em)::double precision, 1e12)
              when 'relevancia' then -coalesce(j.relevancia, 0)::double precision
            end) as chave
      from melhor m
      join candidatos_jogos j on j.id = m.jogo_id
      cross join params
  )
  select * from linhas
   where (not p_so_menor or eh_menor_historico)
     and (not p_so_novas or eh_nova)
     and (p_cursor_chave is null or (chave, jogo_id) > (p_cursor_chave, p_cursor_id))
   order by chave, jogo_id
   limit least(greatest(coalesce(p_limite, 24), 1), 100)
$$;

-- Opções dos filtros: lojas, gêneros e tags com a quantidade de jogos em oferta
create or replace function opcoes_filtro() returns jsonb
language sql stable
set search_path = public, extensions
as $$
  with em_oferta as (
    select distinct jogo_id from ofertas where ativa
  )
  select jsonb_build_object(
    'lojas', (
      select coalesce(jsonb_agg(jsonb_build_object('id', l.id, 'nome', l.nome, 'qtd', c.qtd)
                                order by c.qtd desc), '[]'::jsonb)
        from lojas l
        join (select loja_id, count(*) as qtd from ofertas where ativa group by loja_id) c
          on c.loja_id = l.id),
    'generos', (
      select coalesce(jsonb_agg(jsonb_build_object('nome', nome, 'qtd', qtd)
                                order by qtd desc), '[]'::jsonb)
        from (select g as nome, count(*) as qtd
                from jogos j join em_oferta e on e.jogo_id = j.id, unnest(j.generos) g
               group by g) x),
    'tags', (
      select coalesce(jsonb_agg(jsonb_build_object('nome', nome, 'qtd', qtd)
                                order by qtd desc), '[]'::jsonb)
        from (select t as nome, count(*) as qtd
                from jogos j join em_oferta e on e.jogo_id = j.id, unnest(j.tags) t
               group by t order by count(*) desc limit 60) x),
    'total_jogos', (select count(*) from em_oferta),
    'atualizado_em', (select max(ultima_vez_em) from ofertas)
  )
$$;

-- ---------------------------------------------------------------------
-- Página do jogo (RF20–RF22)
-- ---------------------------------------------------------------------
create or replace function ofertas_do_jogo(p_jogo_id bigint) returns table (
  oferta_id bigint, loja text, moeda char(3), preco_atual integer, preco_original integer,
  preco_brl integer, desconto_pct smallint, url text, expira_em timestamptz,
  atualizado_em timestamptz, fonte text
)
language sql stable
set search_path = public, extensions
as $$
  select o.id, l.nome, o.moeda, o.preco_atual, o.preco_original, o.preco_brl,
         o.desconto_pct, o.url, o.expira_em, o.ultima_vez_em, o.fonte
    from ofertas o join lojas l on l.id = o.loja_id
   where o.jogo_id = p_jogo_id and o.ativa
   order by o.preco_brl asc nulls last, o.desconto_pct desc
$$;

create or replace function historico_do_jogo(p_jogo_id bigint) returns table (
  registrado_em timestamptz, loja text, preco_brl integer, preco integer, moeda char(3),
  desconto_pct smallint
)
language sql stable
set search_path = public, extensions
as $$
  select h.registrado_em, l.nome, h.preco_brl, h.preco, o.moeda, h.desconto_pct
    from historico_precos h
    join ofertas o on o.id = h.oferta_id
    join lojas l on l.id = o.loja_id
   where o.jogo_id = p_jogo_id
   order by h.registrado_em, h.id
$$;

-- ---------------------------------------------------------------------
-- Grátis agora (RF18): um jogo por linha. Se o mesmo brinde vier da loja e do
-- GamerPower, fica o da loja; entre lojas, o que termina primeiro.
-- ---------------------------------------------------------------------
create or replace view gratis_agora with (security_invoker = true) as
select distinct on (j.id)
       j.id as jogo_id, j.titulo, j.imagem_capa, j.tipo,
       o.id as oferta_id, l.nome as loja, o.url, o.expira_em, o.preco_original, o.moeda,
       o.fonte, o.inicio_promocao_em
  from ofertas o
  join jogos j on j.id = o.jogo_id
  join lojas l on l.id = o.loja_id
 where o.ativa and o.preco_atual = 0
   and (o.expira_em is null or o.expira_em > now())
 order by j.id, (o.fonte = 'gamerpower'), o.expira_em asc nulls last, o.id;

-- ---------------------------------------------------------------------
-- Permissões: o site lê com a chave pública (papel "anon"), sujeito ao RLS.
-- atualizar_menor_preco é só do coletor.
-- ---------------------------------------------------------------------
revoke execute on function atualizar_menor_preco(bigint[]) from public;

do $$
begin
  if exists (select 1 from pg_roles where rolname = 'anon') then
    grant select on gratis_agora to anon, authenticated;
    grant execute on function buscar_vitrine(text, smallint[], integer, integer, text, integer,
      integer, text[], text[], boolean, boolean, text, double precision, bigint, integer)
      to anon, authenticated;
    grant execute on function opcoes_filtro() to anon, authenticated;
    grant execute on function ofertas_do_jogo(bigint) to anon, authenticated;
    grant execute on function historico_do_jogo(bigint) to anon, authenticated;
    grant execute on function normalizar_busca(text) to anon, authenticated;
    revoke execute on function atualizar_menor_preco(bigint[]) from anon, authenticated;
  end if;
end $$;
