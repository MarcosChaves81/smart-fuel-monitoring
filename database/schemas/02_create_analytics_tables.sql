BEGIN;

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE analytics.dim_tank (
  tank_id integer PRIMARY KEY,
  tank_code text NOT NULL UNIQUE,
  capacity_liters numeric(12,2) NOT NULL CHECK (capacity_liters > 0),
  location_id integer NOT NULL,
  location_name text NOT NULL,
  latitude numeric(9,6) NOT NULL,
  longitude numeric(9,6) NOT NULL
);

CREATE TABLE analytics.dim_date (
  date_key date PRIMARY KEY,
  year integer NOT NULL,
  month integer NOT NULL CHECK (month BETWEEN 1 AND 12),
  day integer NOT NULL CHECK (day BETWEEN 1 AND 31),
  day_of_week integer NOT NULL CHECK (day_of_week BETWEEN 0 AND 6)
);

CREATE TABLE analytics.fact_measurements (
  measurement_id integer PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES analytics.dim_tank(tank_id),
  date_key date NOT NULL REFERENCES analytics.dim_date(date_key),
  measured_at timestamptz NOT NULL,
  level_liters numeric(12,2) NOT NULL CHECK (level_liters >= 0),
  level_pct numeric(5,2) CHECK (level_pct BETWEEN 0 AND 100),
  delta_liters numeric(12,2),
  estimated_consumption_liters numeric(12,2) CHECK (estimated_consumption_liters >= 0),
  refill_detected boolean,
  quality_flag text,
  UNIQUE (tank_id, measured_at)
);

CREATE TABLE analytics.fact_refueling (
  refueling_id integer PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES analytics.dim_tank(tank_id),
  date_key date NOT NULL REFERENCES analytics.dim_date(date_key),
  refueled_at timestamptz NOT NULL,
  liters_added numeric(12,2) NOT NULL CHECK (liters_added > 0),
  UNIQUE (tank_id, refueled_at)
);

COMMENT ON SCHEMA analytics IS 'Capa analitica (Gold) con modelo dimensional autonomo.';
COMMENT ON TABLE analytics.dim_tank IS 'Dimension de tanques y ubicacion asociada para analisis.';
COMMENT ON TABLE analytics.dim_date IS 'Dimension de calendario para agregaciones temporales (DOW: 0=domingo a 6=sabado).';
COMMENT ON TABLE analytics.fact_measurements IS 'Hechos de mediciones de nivel y consumo estimado por tanque.';
COMMENT ON TABLE analytics.fact_refueling IS 'Hechos de eventos de reposicion de combustible por tanque.';

COMMIT;
