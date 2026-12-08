-- Smart Building AI - Supabase/PostgreSQL schema (Stage 3). Run in Supabase SQL Editor BEFORE seed.sql.
-- NOTE: written for Postgres 15+; not executed in the build sandbox - see docs/DATABASE_SETUP.md.
create table if not exists profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text, role text not null default 'viewer' check (role in ('admin','viewer')), created_at timestamptz not null default now());
create table if not exists buildings (id bigserial primary key, name text not null, area_m2 numeric not null default 4300 check (area_m2 > 0), created_at timestamptz not null default now());
create table if not exists floors (id bigserial primary key, building_id bigint not null references buildings(id) on delete cascade, number int not null check (number >= 1), unique (building_id, number));
create table if not exists rooms (id int primary key, floor_id bigint not null references floors(id) on delete cascade, floor int not null check (floor >= 1), name text, created_at timestamptz not null default now());
create index if not exists idx_rooms_floor on rooms(floor);
create table if not exists appliances (room_id int not null references rooms(id) on delete cascade, type text not null check (type in ('light','hvac')), rated_w numeric not null check (rated_w >= 0), primary key (room_id, type));
create table if not exists sensor_readings (
  id bigserial primary key, room_id int not null references rooms(id) on delete cascade, ts timestamptz not null,
  temperature numeric, humidity numeric, light numeric, co2 numeric, ldr_raw int, gas_raw int, pir int check (pir in (0,1)),
  source text not null check (source in ('wokwi','wokwi_csv','esp32','simulation')));   -- data source is ALWAYS stored (UCI data is never stored here)
create index if not exists idx_sr on sensor_readings(room_id, ts desc);
create table if not exists occupancy_predictions (
  id bigserial primary key, room_id int not null references rooms(id) on delete cascade, ts timestamptz not null, occupied boolean, confidence numeric,
  model_name text, trained_on text, source text not null, sensor_ok boolean);
create index if not exists idx_op on occupancy_predictions(room_id, ts desc);
create table if not exists appliance_logs (   -- relay state changes + manual overrides
  id bigserial primary key, room_id int not null references rooms(id) on delete cascade, ts timestamptz not null, light_on boolean, hvac_on boolean, reason text, vacancy_minutes numeric, source text);
create index if not exists idx_al on appliance_logs(room_id, ts desc);
create table if not exists energy_records (
  id bigserial primary key, room_id int not null references rooms(id) on delete cascade, ts timestamptz not null, interval_min numeric not null check (interval_min >= 0),
  baseline_kwh numeric not null, optimized_kwh numeric not null, source text not null, light_kwh numeric default 0, hvac_kwh numeric default 0);
create index if not exists idx_er on energy_records(room_id, ts desc);
create table if not exists automation_settings (  -- per-room controller state; keeps the vacancy timer across restarts
  room_id int primary key references rooms(id) on delete cascade, vacancy_since double precision, last_on_ts double precision, light_on boolean, hvac_on boolean,
  manual_light boolean, manual_hvac boolean, updated_at timestamptz);
create table if not exists device_status (room_id int primary key references rooms(id) on delete cascade, device_id text, source text, last_seen timestamptz, status text);
create table if not exists system_settings (key text primary key, value text not null);

create or replace view energy_totals with (security_invoker = true) as
  select room_id, source, sum(baseline_kwh) baseline_kwh, sum(optimized_kwh) optimized_kwh, count(*) n, sum(light_kwh) light_kwh, sum(hvac_kwh) hvac_kwh from energy_records group by room_id, source;
create or replace view latest_predictions with (security_invoker = true) as
  select p.* from occupancy_predictions p join (select room_id, max(ts) mts from occupancy_predictions group by room_id) m on p.room_id = m.room_id and p.ts = m.mts;
create or replace view latest_readings with (security_invoker = true) as
  select r.* from sensor_readings r join (select room_id, max(ts) mts from sensor_readings group by room_id) m on r.room_id = m.room_id and r.ts = m.mts;

-- Row Level Security: signed-in users may READ; only admins may write from the browser. The backend uses the service-role key, which bypasses RLS.
do $$ declare t text; begin
  foreach t in array array['profiles','buildings','floors','rooms','appliances','sensor_readings','occupancy_predictions','appliance_logs','energy_records','automation_settings','device_status','system_settings'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists "read_authenticated" on %I', t);
    execute format('create policy "read_authenticated" on %I for select to authenticated using (true)', t);
  end loop; end $$;
drop policy if exists "profiles_self_update" on profiles;
create policy "profiles_self_update" on profiles for update to authenticated using (id = auth.uid()) with check (id = auth.uid() and role = (select role from profiles where id = auth.uid()));
drop policy if exists "admin_write_settings" on system_settings;
create policy "admin_write_settings" on system_settings for all to authenticated
  using (exists (select 1 from profiles where id = auth.uid() and role = 'admin')) with check (exists (select 1 from profiles where id = auth.uid() and role = 'admin'));
-- Auto-create a viewer profile for each new user
create or replace function handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
begin insert into profiles(id, full_name) values (new.id, new.raw_user_meta_data->>'full_name') on conflict do nothing; return new; end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute function handle_new_user();
