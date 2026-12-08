-- Demonstration building: 1 building, 5 floors, 50 rooms (101-110 ... 501-510). Run AFTER schema.sql. Safe to re-run.
insert into buildings(name, area_m2) select 'Demo Building', 4300 where not exists (select 1 from buildings);
insert into floors(building_id, number) select (select min(id) from buildings), g from generate_series(1,5) g on conflict do nothing;
insert into rooms(id, floor_id, floor, name)
  select f.number*100 + r, f.id, f.number, 'Room ' || (f.number*100 + r) from floors f cross join generate_series(1,10) r on conflict do nothing;
insert into appliances(room_id, type, rated_w) select id, 'light', 120 from rooms on conflict do nothing;
insert into appliances(room_id, type, rated_w) select id, 'hvac', 1500 from rooms on conflict do nothing;
insert into system_settings(key, value) values
  ('vacancy_limit_min','10'),('confidence_threshold','0.6'),('min_on_s','120'),('light_w','120'),('hvac_w','1500'),
  ('emission_factor','0.82'),('tariff','8'),('automation_enabled','true'),('stale_after_min','5')
on conflict (key) do nothing;
