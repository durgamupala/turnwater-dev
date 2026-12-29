-- A place of its own, reachable only by the function below. Nothing else in the project is touched.
create schema if not exists an_inch;
create table if not exists an_inch.feedback (id bigint generated always as identity primary key, at timestamptz not null default now(), text text not null check (char_length(text) between 2 and 2000), lang text check (char_length(lang) <= 5), part text check (char_length(part) <= 6), done int, version text check (char_length(version) <= 40), phone text check (char_length(phone) <= 12), size text check (char_length(size) <= 12));
alter table an_inch.feedback enable row level security;
revoke all on schema an_inch from public, anon, authenticated;
