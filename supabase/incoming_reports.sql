-- Bandeja compartida de reportes entrantes.
-- Las apps de Streamlit usan la service key desde Secrets.
-- El navegador público nunca recibe esa key.

create table if not exists public.incoming_reports (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  reporter text not null default '',
  area text not null default '',
  urgency text not null default 'Media',
  description text not null,
  steps text not null default '',
  expected text not null default '',
  environment text not null default '',
  status text not null default 'nuevo'
    check (status in ('nuevo', 'en_triage', 'triado', 'descartado')),
  triaged_ticket_id integer,
  source text not null default 'form'
);

alter table public.incoming_reports enable row level security;

create index if not exists incoming_reports_status_created_idx
  on public.incoming_reports (status, created_at desc);

-- La app usa la service key desde el servidor. Sin estos grants, PostgREST
-- responde 403 aunque la key sea válida.
grant usage on schema public to service_role;
grant select, insert, update, delete on table public.incoming_reports
  to service_role;

comment on table public.incoming_reports is
  'Reportes entrantes redactados desde el formulario publico.';
