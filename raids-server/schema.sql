-- Echo Raids between real players. Everything is anonymous: a random id, a hashed key, a camp name picked from two lists,
-- the packed camp, and trophies. No email, no IP address, nothing typed by a player.
-- The tables live in a schema the web API never exposes; only the edge function (service_role) may call the functions.
create schema if not exists tw;
create table if not exists tw.players (
  id uuid primary key default gen_random_uuid(), key_hash bytea not null, name_a smallint not null, name_b smallint not null,
  trophies int not null default 0 check (trophies >= 0), camp text, guards smallint, raids_done int not null default 0,
  made_at timestamptz not null default now(), seen_at timestamptz not null default now());
create index if not exists players_match on tw.players (trophies) where camp is not null;
create table if not exists tw.raids (
  id uuid primary key default gen_random_uuid(), raider uuid not null references tw.players on delete cascade, target uuid not null references tw.players on delete cascade,
  camp text not null, guards smallint not null, revenge boolean not null default false, started timestamptz not null default now(), ended timestamptz,
  stars smallint, broken smallint, secs smallint, raider_delta int, target_delta int, told boolean not null default false);
create index if not exists raids_target on tw.raids (target, started desc);
create index if not exists raids_raider on tw.raids (raider, started desc);
alter table tw.players enable row level security;
alter table tw.raids enable row level security;

-- every call names its player and proves it with the key only that device holds
create or replace function public.tw_who(p_id uuid, p_key text) returns tw.players language plpgsql security definer set search_path = '' as $$
declare p tw.players; begin
  update tw.players set seen_at = now() where id = p_id and key_hash = sha256(convert_to(p_key, 'UTF8')) returning * into p;
  if p.id is null then raise exception 'who' using errcode = 'P0001'; end if; return p; end $$;

create or replace function public.tw_join(p_key text, p_a int, p_b int) returns uuid language plpgsql security definer set search_path = '' as $$
declare v uuid; begin
  if length(p_key) < 32 or p_a not between 0 and 23 or p_b not between 0 and 23 then raise exception 'bad' using errcode = 'P0001'; end if;
  -- a flood of new players is a script, not a crowd
  if (select count(*) from tw.players where made_at > now() - interval '1 minute') >= 120 then raise exception 'busy' using errcode = 'P0001'; end if;
  insert into tw.players (key_hash, name_a, name_b) values (sha256(convert_to(p_key, 'UTF8')), p_a, p_b) returning id into v; return v; end $$;

-- the edge function has already unpacked the camp: p_levels = levels bought in it. Levels cost embers, embers take raids and nights
create or replace function public.tw_camp(p_id uuid, p_key text, p_camp text, p_guards int, p_levels int) returns void language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin
  if length(p_camp) > 900 or p_levels > 3 + p.raids_done + 2 * extract(day from now() - p.made_at) + 6 then raise exception 'levels' using errcode = 'P0001'; end if;
  update tw.players set camp = p_camp, guards = p_guards where id = p.id; end $$;

-- closes a raid and moves the trophies. `for update` in a fixed order, so two players raiding each other cannot lock up
create or replace function public.tw_settle(p_raid uuid, p_stars int, p_broken int, p_secs int) returns int language plpgsql security definer set search_path = '' as $$
declare r tw.raids; p tw.players; o tw.players; k double precision; d int; e int; begin
  select * into r from tw.raids x where x.id = p_raid and x.ended is null for update; if r.id is null then return 0; end if;
  perform 1 from tw.players x where x.id in (r.raider, r.target) order by x.id for update;
  select * into p from tw.players x where x.id = r.raider; select * into o from tw.players x where x.id = r.target;
  -- the game shows the same sum before a raid (raidRules.ts)
  k := least(1.6, greatest(0.4, 1 + (o.trophies - p.trophies) / 300.0));
  if p_stars > 0 then d := round(8 * p_stars * k); e := -least(o.trophies, round(4 * p_stars * k)::int); else d := -least(p.trophies, 8); e := 6; end if;
  update tw.players x set trophies = x.trophies + d, raids_done = x.raids_done + 1 where x.id = p.id;
  update tw.players x set trophies = x.trophies + e where x.id = o.id;
  update tw.raids x set ended = now(), stars = p_stars, broken = p_broken, secs = p_secs, raider_delta = d, target_delta = e where x.id = r.id;
  return d; end $$;

-- walking out of a raid is losing it: every raid of yours still open is closed as lost. Without `p_all`, only those past their half hour
create or replace function public.tw_forfeit(p uuid, p_all boolean) returns void language plpgsql security definer set search_path = '' as $$
declare v uuid; begin
  for v in select x.id from tw.raids x where x.raider = p and x.ended is null and (p_all or x.started < now() - interval '30 minutes') loop perform public.tw_settle(v, 0, 0, 0); end loop; end $$;

create or replace function public.tw_me(p_id uuid, p_key text) returns int language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); v int; begin
  perform public.tw_forfeit(p.id, false); select x.trophies into v from tw.players x where x.id = p.id; return v; end $$;

-- up to three camps near your trophies that you have not raided in 12 hours and that have not had their share today
create or replace function public.tw_find(p_id uuid, p_key text) returns table (target uuid, name_a smallint, name_b smallint, trophies int, camp text) language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin
  return query select o.id, o.name_a, o.name_b, o.trophies, o.camp from tw.players o
    where o.id <> p.id and o.camp is not null and o.seen_at > now() - interval '30 days'
      and not exists (select 1 from tw.raids r where r.raider = p.id and r.target = o.id and r.started > now() - interval '12 hours')
      and (select count(*) from tw.raids r where r.target = o.id and r.ended > now() - interval '1 day') < 8
    order by abs(o.trophies - p.trophies) + random() * 60 limit 3; end $$;

create or replace function public.tw_start(p_id uuid, p_key text, p_target uuid, p_camp text) returns uuid language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); o tw.players; back boolean; v uuid; begin
  perform public.tw_forfeit(p.id, true);
  select * into o from tw.players x where x.id = p_target and x.camp is not null; if o.id is null or o.id = p.id then raise exception 'gone' using errcode = 'P0001'; end if;
  -- the game has loaded the camp it was shown; if its owner changed it since, that is another camp
  if o.camp <> p_camp then raise exception 'moved' using errcode = 'P0001'; end if;
  if (select count(*) from tw.raids r where r.raider = p.id and r.started > now() - interval '1 day') >= 40 then raise exception 'rest' using errcode = 'P0001'; end if;
  -- revenge: they raided you in the last two days and you have not answered yet
  back := exists (select 1 from tw.raids r where r.raider = o.id and r.target = p.id and r.ended > now() - interval '2 days'
    and not exists (select 1 from tw.raids a where a.raider = p.id and a.target = o.id and a.started > r.ended));
  if not back and ( exists (select 1 from tw.raids r where r.raider = p.id and r.target = o.id and r.started > now() - interval '12 hours')
    or (select count(*) from tw.raids r where r.target = o.id and r.ended > now() - interval '1 day') >= 8) then raise exception 'shield' using errcode = 'P0001'; end if;
  insert into tw.raids as n (raider, target, camp, guards, revenge) values (p.id, o.id, o.camp, o.guards, back) returning n.id into v; return v; end $$;

-- the result: once, by the raider, and only if the server's own clock says it could have happened. Trophies are worked out here, never sent by the game
create or replace function public.tw_end(p_id uuid, p_key text, p_raid uuid, p_stars int, p_broken int, p_falls int, p_secs int) returns table (delta int, trophies int) language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); r tw.raids; took double precision; begin
  select * into r from tw.raids x where x.id = p_raid and x.raider = p.id and x.ended is null for update; if r.id is null then raise exception 'raid' using errcode = 'P0001'; end if;
  took := extract(epoch from now() - r.started);
  if p_stars not between 0 and 3 or p_broken not between 0 and r.guards or p_falls not between 0 and 3 or p_secs not between 0 and 150 or took > 1800 or took < p_secs - 2
    or (p_stars > 0 and p_stars <> 1 + (p_broken = r.guards)::int + (p_falls = 0)::int) or (p_stars > 0 and p_secs < 6 + 3 * p_broken) then raise exception 'result' using errcode = 'P0001'; end if;
  delta := public.tw_settle(r.id, p_stars, p_broken, p_secs); select x.trophies into tw_end.trophies from tw.players x where x.id = p.id; return next; end $$;

-- who raided you, newest first; `fresh` = not shown to you before, `camp` = theirs, given only while you may still answer
create or replace function public.tw_inbox(p_id uuid, p_key text) returns table (raider uuid, name_a smallint, name_b smallint, at timestamptz, stars smallint, broken smallint, delta int, fresh boolean, trophies int, camp text) language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin
  return query with mine as (select r.* from tw.raids r where r.target = p.id and r.ended is not null order by r.ended desc limit 20),
    mark as (update tw.raids u set told = true where u.id in (select m.id from mine m where not m.told))
    select m.raider, o.name_a, o.name_b, m.ended, m.stars, m.broken, m.target_delta, not m.told, o.trophies,
      case when m.ended > now() - interval '2 days' and not exists (select 1 from tw.raids a where a.raider = p.id and a.target = m.raider and a.started > m.ended) then o.camp end
    from mine m join tw.players o on o.id = m.raider order by m.ended desc; end $$;

create or replace function public.tw_top(p_id uuid, p_key text) returns table (rank bigint, name_a smallint, name_b smallint, trophies int, me boolean) language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin
  return query (select row_number() over (order by x.trophies desc, x.made_at), x.name_a, x.name_b, x.trophies, x.id = p.id from tw.players x where x.trophies > 0 order by x.trophies desc, x.made_at limit 50)
    union all select (select count(*) + 1 from tw.players y where y.trophies > p.trophies), p.name_a, p.name_b, p.trophies, true
      where p.id not in (select z.id from tw.players z where z.trophies > 0 order by z.trophies desc, z.made_at limit 50); end $$;

-- the Daily Rift's board: a player's best score of the day. The edge function has already checked that this day's fight can give it
create table if not exists tw.scores (day int not null, player uuid not null references tw.players on delete cascade, score int not null, at timestamptz not null default now(), primary key (day, player));
create index if not exists scores_day on tw.scores (day, score desc, at);
create index if not exists scores_player on tw.scores (player);
alter table tw.scores enable row level security;
create or replace function public.tw_score(p_id uuid, p_key text, p_day int, p_score int) returns void language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin
  insert into tw.scores as s (day, player, score) values (p_day, p.id, p_score) on conflict (day, player) do update set score = excluded.score, at = now() where excluded.score > s.score;
  delete from tw.scores s where s.day < p_day - 30; end $$;
create or replace function public.tw_day(p_id uuid, p_key text, p_day int) returns table (rank bigint, of bigint, name_a smallint, name_b smallint, score int, me boolean) language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin
  return query with r as (select row_number() over (order by s.score desc, s.at, s.player) n, count(*) over () c, s.player, s.score from tw.scores s where s.day = p_day)
    select r.n, r.c, x.name_a, x.name_b, r.score, x.id = p.id from r join tw.players x on x.id = r.player where r.n <= 50 or r.player = p.id order by r.n; end $$;

create or replace function public.tw_forget(p_id uuid, p_key text) returns void language plpgsql security definer set search_path = '' as $$
declare p tw.players := public.tw_who(p_id, p_key); begin delete from tw.players where id = p.id; end $$;

do $$ declare f regprocedure; begin
  for f in select p.oid::regprocedure from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname like 'tw\_%' loop
    execute format('revoke all on function %s from public', f);
    if exists (select 1 from pg_roles where rolname = 'service_role') then
      execute format('revoke all on function %s from anon, authenticated', f); execute format('grant execute on function %s to service_role', f); end if;
  end loop; end $$;
