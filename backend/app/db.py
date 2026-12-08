"""Persistence layer. One tiny repo interface, two backends:
  SupabaseRepo - production (Postgres via supabase-py, service-role key, backend only)
  SqliteRepo   - local testing without any account (same table/column names as database/schema.sql)"""
import os, sqlite3
from contextlib import closing

SQLITE_DDL = """
create table if not exists rooms(id integer primary key, floor integer not null, name text, created_at text default CURRENT_TIMESTAMP);
create table if not exists appliances(room_id integer, type text, rated_w real, primary key(room_id,type));
create table if not exists sensor_readings(id integer primary key autoincrement, room_id integer not null, ts text not null, temperature real, humidity real,
  light real, co2 real, ldr_raw integer, gas_raw integer, pir integer, source text not null);
create index if not exists idx_sr on sensor_readings(room_id, ts desc);
create table if not exists occupancy_predictions(id integer primary key autoincrement, room_id integer not null, ts text not null, occupied integer, confidence real,
  model_name text, trained_on text, source text not null, sensor_ok integer);
create index if not exists idx_op on occupancy_predictions(room_id, ts desc);
create table if not exists appliance_logs(id integer primary key autoincrement, room_id integer not null, ts text not null, light_on integer, hvac_on integer,
  reason text, vacancy_minutes real, source text);
create table if not exists energy_records(id integer primary key autoincrement, room_id integer not null, ts text not null, interval_min real,
  baseline_kwh real, optimized_kwh real, source text not null, light_kwh real default 0, hvac_kwh real default 0);
create table if not exists automation_settings(room_id integer primary key, vacancy_since real, last_on_ts real, light_on integer, hvac_on integer,
  manual_light integer, manual_hvac integer, updated_at text);
create table if not exists device_status(room_id integer primary key, device_id text, source text, last_seen text, status text);
create table if not exists system_settings(key text primary key, value text);
create view if not exists energy_totals as select room_id, source, sum(baseline_kwh) baseline_kwh, sum(optimized_kwh) optimized_kwh, count(*) n, sum(light_kwh) light_kwh, sum(hvac_kwh) hvac_kwh from energy_records group by room_id, source;
create view if not exists latest_predictions as select p.* from occupancy_predictions p join (select room_id, max(ts) mts from occupancy_predictions group by room_id) m on p.room_id=m.room_id and p.ts=m.mts;
create view if not exists latest_readings as select r.* from sensor_readings r join (select room_id, max(ts) mts from sensor_readings group by room_id) m on r.room_id=m.room_id and r.ts=m.mts;
"""

class SqliteRepo:
    kind = "sqlite"
    def __init__(self, path):
        self.path = path; os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with closing(sqlite3.connect(path)) as c:
            c.executescript(SQLITE_DDL)
            if c.execute("select count(*) from rooms").fetchone()[0] == 0:       # 5 floors x 10 rooms
                for f in range(1, 6):
                    for r in range(1, 11):
                        c.execute("insert into rooms(id,floor,name) values(?,?,?)", (f * 100 + r, f, f"Room {f * 100 + r}"))
                        c.execute("insert into appliances values(?,?,?)", (f * 100 + r, "light", 120)); c.execute("insert into appliances values(?,?,?)", (f * 100 + r, "hvac", 1500))
            c.commit()
    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as c:
            c.row_factory = sqlite3.Row; cur = c.execute(sql, args); rows = [dict(r) for r in cur.fetchall()]; c.commit(); return rows
    def insert(self, t, row):
        self._run(f"insert into {t}({','.join(row)}) values({','.join('?' * len(row))})", tuple(row.values()))
    def upsert(self, t, row, pk):
        upd = ",".join(f"{k}=excluded.{k}" for k in row if k != pk)
        self._run(f"insert into {t}({','.join(row)}) values({','.join('?' * len(row))}) on conflict({pk}) do update set {upd}", tuple(row.values()))
    def select(self, t, eq=None, order=None, desc=True, limit=None, gte=None):
        w, a = [], []
        for k, v in (eq or {}).items(): w.append(f"{k}=?"); a.append(v)
        if gte: w.append(f"{gte[0]}>=?"); a.append(gte[1])
        sql = f"select * from {t}" + (" where " + " and ".join(w) if w else "") + (f" order by {order} {'desc' if desc else 'asc'}" if order else "") + (f" limit {int(limit)}" if limit else "")
        return self._run(sql, tuple(a))

class SupabaseRepo:
    kind = "supabase"
    def __init__(self, url, key):
        from supabase import create_client            # pip install supabase
        self.c = create_client(url, key)
    def insert(self, t, row): self.c.table(t).insert(row).execute()
    def upsert(self, t, row, pk): self.c.table(t).upsert(row, on_conflict=pk).execute()
    def select(self, t, eq=None, order=None, desc=True, limit=None, gte=None):
        q = self.c.table(t).select("*")
        for k, v in (eq or {}).items(): q = q.eq(k, v)
        if gte: q = q.gte(gte[0], gte[1])
        if order: q = q.order(order, desc=desc)
        return (q.limit(limit) if limit else q.limit(1000)).execute().data

def make_repo():
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if url and key and os.getenv("DB_BACKEND", "supabase") != "sqlite": return SupabaseRepo(url, key)
    return SqliteRepo(os.getenv("SQLITE_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "data", "local.db")))
