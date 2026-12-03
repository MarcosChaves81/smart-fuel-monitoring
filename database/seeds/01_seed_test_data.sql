
-- US-06: Inserción de datos de prueba
-- Proyecto: Smart Fuel Monitoring
-- Requisito: ejecutar previamente la migración US-05.
-- Ejecutar sobre una base de prueba vacía
-- con las secuencias SERIAL iniciadas en 1.
-- Los datos son sintéticos.

BEGIN;

-- 1. Estaciones de servicio
INSERT INTO public.locations
    (name, address, latitude, longitude)
VALUES
    ('Estación Centro', 'Av. Costanera 1200, Corrientes', -27.4680, -58.830),
    ('Estación Norte', 'Ruta 12 km 1030, Corrientes', -27.4200, -58.790);

-- 2. Tanques
INSERT INTO public.tanks
    (tank_code, capacity_liters, location_id)
VALUES
    ('T-001', 10000, 1),
    ('T-002', 8000, 1),
    ('T-003', 5000, 2);

-- 3. Sensores vinculados a los tanques
INSERT INTO public.sensors
    (tank_id, sensor_code, sensor_type)
VALUES
    (1, 'S-001', 'level'),
    (2, 'S-002', 'level'),
    (3, 'S-003', 'level');

-- 4. Mediciones de combustible
INSERT INTO public.measurements
    (sensor_id, measured_at, level_liters)
VALUES
    -- Sensor 1
    (1, '2026-11-27 08:00-03', 8200),
    (1, '2026-11-27 20:00-03', 6100),
    (1, '2026-11-28 08:00-03', 3900),
    (1, '2026-11-28 20:00-03', 1800),
    (1, '2026-11-29 08:00-03', 9600),

    -- Sensor 2
    (2, '2026-11-27 08:00-03', 6400),
    (2, '2026-11-27 20:00-03', 5200),
    (2, '2026-11-28 08:00-03', 3500),
    (2, '2026-11-28 20:00-03', 2100),
    (2, '2026-11-29 08:00-03', 7600),

    -- Sensor 3
    (3, '2026-11-27 08:00-03', 4800),
    (3, '2026-11-27 20:00-03', 3900),
    (3, '2026-11-28 08:00-03', 2800),
    (3, '2026-11-28 20:00-03', 1500),
    (3, '2026-11-29 08:00-03', 4700);

-- 5. Reposiciones de combustible
INSERT INTO public.refueling_events
    (tank_id, refueled_at, liters_added)
VALUES
    (1, '2026-11-29 02:00-03', 7900),
    (2, '2026-11-29 03:00-03', 5600),
    (3, '2026-11-29 05:00-03', 3300);

COMMIT;
