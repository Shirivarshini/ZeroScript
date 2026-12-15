-- ZeroScript schema. Run once in the Supabase SQL editor.
-- Row-level security is on with no policies: only the server's service-role key can read or write.

create table plans (
    id                text primary key,
    owner_id          uuid not null references auth.users (id) on delete cascade,
    reference_code    text not null,
    draft             jsonb not null,
    draft_revision    integer not null default 1,
    approved_revision integer,
    archived_at       timestamptz,
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now()
);
create index plans_owner on plans (owner_id, created_at desc);

create table assets (
    id           text primary key,
    plan_id      text not null references plans (id) on delete cascade,
    owner_id     uuid not null references auth.users (id) on delete cascade,
    kind         text not null check (kind in ('source', 'package')),
    path         text not null,
    content_type text not null,
    created_at   timestamptz not null default now()
);

create table audio_assets (
    id                text primary key,
    plan_id           text not null references plans (id) on delete cascade,
    instruction_id    text not null,
    draft_revision    integer not null,
    language          text not null,
    script_hash       text not null,
    voice_config      text not null,
    provider          text not null,
    path              text,
    status            text not null check (status in ('generated', 'approved', 'failed')),
    approved_revision integer,
    approved_by       uuid,
    created_at        timestamptz not null default now(),
    unique (plan_id, instruction_id, script_hash)
);

create table verifications (
    plan_id        text not null references plans (id) on delete cascade,
    draft_revision integer not null,
    reviewer_id    uuid not null,
    approved_at    timestamptz not null default now(),
    primary key (plan_id, draft_revision)
);

create table published_versions (
    id             text primary key,
    plan_id        text not null references plans (id) on delete cascade,
    draft_revision integer not null,
    version_number integer not null,
    payload        jsonb not null,
    published_at   timestamptz not null default now(),
    unique (plan_id, draft_revision),
    unique (plan_id, version_number)
);

create table check_sessions (
    id           text primary key,
    plan_id      text not null references plans (id) on delete cascade,
    version_id   text not null references published_versions (id) on delete cascade,
    questions    jsonb not null,
    attempts     jsonb not null default '[]'::jsonb,
    started_at   timestamptz not null default now(),
    completed_at timestamptz
);

alter table plans              enable row level security;
alter table assets             enable row level security;
alter table audio_assets       enable row level security;
alter table verifications      enable row level security;
alter table published_versions enable row level security;
alter table check_sessions     enable row level security;

insert into storage.buckets (id, name, public)
values ('private', 'private', false)
on conflict (id) do nothing;

-- Some projects do not grant new tables to the server's role automatically.
-- Only service_role gets access; the website's public key still cannot read anything.
grant usage on schema public to service_role;
grant select, insert, update, delete
    on plans, assets, audio_assets, verifications, published_versions, check_sessions
    to service_role;
