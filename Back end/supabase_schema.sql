-- ============================================================================
-- Leitor ADV — esquema completo (idempotente: pode rodar de novo sem quebrar)
-- Execute no SQL Editor do Supabase. Funciona tanto em banco novo quanto
-- no banco antigo (só com documentos_juridicos).
-- ============================================================================

create extension if not exists pgcrypto;

-- ── Escritórios (tenants) ───────────────────────────────────────────────────
create table if not exists escritorios (
    id                     uuid primary key default gen_random_uuid(),
    nome                   text not null,
    plano                  text not null default 'gratuito'
                           check (plano in ('gratuito', 'profissional', 'escritorio')),
    stripe_customer_id     text,
    stripe_subscription_id text,
    criado_em              timestamptz not null default now()
);
create index if not exists idx_escritorios_sub on escritorios (stripe_subscription_id);
create index if not exists idx_escritorios_cus on escritorios (stripe_customer_id);

-- ── Membros ─────────────────────────────────────────────────────────────────
create table if not exists membros (
    id            uuid primary key default gen_random_uuid(),
    escritorio_id uuid not null references escritorios (id) on delete cascade,
    user_id       uuid references auth.users (id) on delete cascade,
    email         text not null,
    papel         text not null default 'operador' check (papel in ('dono', 'operador')),
    status        text not null default 'convidado' check (status in ('ativo', 'convidado')),
    criado_em     timestamptz not null default now(),
    unique (escritorio_id, email)
);
-- um usuário pertence a no máximo um escritório
create unique index if not exists uq_membros_user on membros (user_id) where user_id is not null;
create index if not exists idx_membros_email on membros (lower(email));

-- ── Documentos ──────────────────────────────────────────────────────────────
create table if not exists documentos_juridicos (
    id                         uuid primary key default gen_random_uuid(),
    tipo                       text not null,
    categoria_area             text not null,
    numero_processo_ou_id      text,
    data_identificada          date,
    polo_ativo_ou_contratante  text[] not null default '{}',
    polo_passivo_ou_contratado text[] not null default '{}',
    sintese                    text not null,
    status_leitura             text not null check (status_leitura in ('Sucesso', 'Falha')),
    criado_em                  timestamptz not null default now()
);

-- colunas novas (seguro em banco antigo)
alter table documentos_juridicos add column if not exists user_id          uuid references auth.users (id) on delete set null;
alter table documentos_juridicos add column if not exists escritorio_id    uuid references escritorios (id) on delete cascade;
alter table documentos_juridicos add column if not exists pedidos          text[] not null default '{}';
alter table documentos_juridicos add column if not exists motivo_falha     text;
alter table documentos_juridicos add column if not exists nome_arquivo     text;
alter table documentos_juridicos add column if not exists paginas          int;
alter table documentos_juridicos add column if not exists metodo_extracao  text;
alter table documentos_juridicos add column if not exists texto_truncado   boolean not null default false;
alter table documentos_juridicos add column if not exists arquivo_path     text;
alter table documentos_juridicos add column if not exists busca_texto      text not null default '';
alter table documentos_juridicos add column if not exists revisado         boolean not null default false;
alter table documentos_juridicos add column if not exists revisado_em      timestamptz;

-- se o banco antigo tinha user_id como text, converte
do $$
begin
  if exists (select 1 from information_schema.columns
             where table_name = 'documentos_juridicos' and column_name = 'user_id' and data_type = 'text') then
    alter table documentos_juridicos alter column user_id type uuid using nullif(user_id, '')::uuid;
  end if;
end $$;

-- índices
create index if not exists idx_doc_escritorio_data on documentos_juridicos (escritorio_id, criado_em desc);
create index if not exists idx_doc_categoria       on documentos_juridicos (escritorio_id, categoria_area);
create index if not exists idx_doc_status          on documentos_juridicos (escritorio_id, status_leitura, revisado);
create extension if not exists pg_trgm;
create index if not exists idx_doc_busca_trgm      on documentos_juridicos using gin (busca_texto gin_trgm_ops);

-- preenche busca_texto em registros antigos
update documentos_juridicos
set busca_texto = lower(concat_ws(' ', tipo, categoria_area, numero_processo_ou_id, sintese,
                    array_to_string(polo_ativo_ou_contratante, ' '),
                    array_to_string(polo_passivo_ou_contratado, ' ')))
where busca_texto = '';

-- ── RLS ─────────────────────────────────────────────────────────────────────
-- O backend usa a service_role (ignora RLS) e filtra por escritório.
-- As políticas abaixo são a SEGUNDA tranca: mesmo que alguém use a chave anon
-- direto no navegador, só enxerga o próprio escritório.

create or replace function public.meu_escritorio() returns uuid
language sql stable security definer set search_path = public as $$
  select escritorio_id from membros where user_id = auth.uid() and status = 'ativo' limit 1
$$;

alter table escritorios          enable row level security;
alter table membros              enable row level security;
alter table documentos_juridicos enable row level security;

-- remove políticas antigas/abertas que possam existir
do $$
declare p record;
begin
  for p in select policyname, tablename from pg_policies
           where schemaname = 'public' and tablename in ('documentos_juridicos', 'membros', 'escritorios')
  loop
    execute format('drop policy if exists %I on %I', p.policyname, p.tablename);
  end loop;
end $$;

create policy escritorio_leitura on escritorios
  for select to authenticated using (id = public.meu_escritorio());

create policy membros_leitura on membros
  for select to authenticated using (escritorio_id = public.meu_escritorio());

create policy documentos_leitura on documentos_juridicos
  for select to authenticated using (escritorio_id = public.meu_escritorio());
-- escrita só pelo backend (service_role): nenhuma política de insert/update/delete

-- ── Storage: bucket privado para os PDFs originais ──────────────────────────
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('pecas', 'pecas', false, 26214400, array['application/pdf'])
on conflict (id) do update set public = false;
-- sem políticas em storage.objects para 'pecas': só o backend acessa, via URL assinada.
