DROP TABLE IF EXISTS public.refueling_events CASCADE;
DROP TABLE IF EXISTS public.measurements CASCADE;
DROP TABLE IF EXISTS public.sensors CASCADE;
DROP TABLE IF EXISTS public.tanks CASCADE;

BEGIN;

CREATE TABLE public.tanks (
  tank_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tank_code text NOT NULL UNIQUE,
  capacity_liters numeric(12,2) NOT NULL CHECK (capacity_liters > 0)
);

CREATE TABLE public.sensors (
  sensor_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES public.tanks(tank_id),
  sensor_code text NOT NULL UNIQUE
);

CREATE TABLE public.measurements (
  measurement_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sensor_id integer NOT NULL REFERENCES public.sensors(sensor_id),
  measured_at timestamptz NOT NULL,
  level_liters numeric(12,2) NOT NULL CHECK (level_liters >= 0),
  UNIQUE (sensor_id, measured_at)
);

CREATE TABLE public.refueling_events (
  refueling_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES public.tanks(tank_id),
  refueled_at timestamptz NOT NULL,
  liters_added numeric(12,2) NOT NULL CHECK (liters_added > 0),
  UNIQUE (tank_id, refueled_at)
);

COMMIT;

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
