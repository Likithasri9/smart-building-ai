# Database setup (Supabase) - Windows, browser only
> The SQL files were written for Postgres 15+ but could NOT be executed in the build environment. Run them yourself and read any error message; the usual fix is running schema.sql fully before seed.sql.
1. Go to https://supabase.com, sign in, **New project** (free plan). Choose a region, set a database password and save it somewhere private.
2. Wait until the project finishes provisioning.
3. Left menu -> **SQL Editor** -> **New query**. Open `database/schema.sql` in VS Code, copy everything, paste, click **Run**. Expect "Success. No rows returned".
4. New query again -> paste `database/seed.sql` -> **Run**. Check **Table Editor**: `rooms` should have 50 rows, `appliances` 100, `system_settings` 9.
5. Keys: **Project Settings -> API**. Copy `Project URL`, the `anon/publishable` key and the `service_role` key.
6. Put them in `backend/.env` (see BACKEND_SETUP.md). The **service_role key goes ONLY in backend/.env**. Never in `frontend/`, never in Git.
7. Make yourself admin (after signing up through the app in Stage 4): Table Editor -> `profiles` -> set your row's `role` to `admin`.
## Tables
profiles, buildings, floors, rooms, appliances, sensor_readings, occupancy_predictions, appliance_logs (relay changes), energy_records, automation_settings (per-room controller state, keeps the vacancy timer across restarts), device_status, system_settings. Views: energy_totals, latest_predictions, latest_readings.
## Security model
Row Level Security is on for every table. Signed-in users can read; only admins can write `system_settings` from a browser. The FastAPI backend writes with the service-role key, which bypasses RLS, so protect that key.
## No Supabase yet?
Set `DB_BACKEND=sqlite` in backend/.env: the same code stores to `data/local.db` (a local file). Use this to test everything first.
