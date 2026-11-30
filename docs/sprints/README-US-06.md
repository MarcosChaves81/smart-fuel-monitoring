# BD de gestión de combustible (PostgreSQL)

## 1. Modelo de guia
`docs\database`

## 2. Script de insert de los datos (US-06)

```sql
-- Datos lugares o estaciones de combustible donde colocar los tanques
INSERT INTO locations (name, address, latitude, longitude) VALUES
  ('Estación Centro', 'Av. Costanera 1200, Corrientes', -27.4680, -58.830),
  ('Estación Norte',  'Ruta 12 km 1030, Corrientes',    -27.4200, -58.790);
  
-- Datos tanques
  INSERT INTO tanks (tank_code, capacity_liters, location_id) VALUES
  ('T-001', 10000, 1),
  ('T-002',  8000, 1),
  ('T-003',  5000, 2);

-- Sensores vinculados a un tanque
INSERT INTO sensors (tank_id, sensor_code) VALUES
  (1, 'S-001'),
  (2, 'S-002'),
  (3, 'S-003');

-- datos de mediciones (datos sugeridos 15 en total como minimo)
INSERT INTO measurements (sensor_id, measured_at, level_liters) VALUES
  (1, '2026-11-27 08:00-03', 8200), (1, '2026-11-27 20:00-03', 6100),
  (1, '2026-11-28 08:00-03', 3900), (1, '2026-11-28 20:00-03', 1800),
  (1,'2026-11-29 08:00-03', 9600), 	(2, '2026-11-27 08:00-03', 6400), 
  (2, '2026-11-27 20:00-03', 5200), (2, '2026-11-28 08:00-03', 3500), 
  (2, '2026-11-28 20:00-03', 2100), (2, '2026-11-29 08:00-03', 7600), 
  (3, '2026-11-27 08:00-03', 4800), (3, '2026-11-27 20:00-03', 3900), 
  (3, '2026-11-28 08:00-03', 2800), (3, '2026-11-28 20:00-03', 1500),
  (3, '2026-11-29 08:00-03', 4700);

-- recargas en tanques

INSERT INTO refueling_events (tank_id, refueled_at, liters_added) VALUES
  (1, '2026-11-29 02:00-03', 7900),
  (2, '2026-11-29 03:00-03', 5600),
  (3, '2026-11-29 05:00-03', 3300);
```

> Los IDs literales (1, 2, 3) funcionan porque las tablas están vacías y los contadores arrancan en 1. Si se borra con `DELETE`, los contadores no se reinician; por eso se usa `TRUNCATE ... RESTART IDENTITY`.

## 3. Validaciones

```sql
-- Conteos (resultado esperado: 3, 2, 3, 15, 3)
SELECT 'tanks' AS tabla, COUNT(*) FROM public.tanks
UNION ALL SELECT 'locations', COUNT(*) FROM public.locations
UNION ALL SELECT 'sensors', COUNT(*) FROM public.sensors
UNION ALL SELECT 'measurements', COUNT(*) FROM public.measurements
UNION ALL SELECT 'refueling_events', COUNT(*) FROM public.refueling_events;
```
![Resultado de los conteos en pgAdmin](Capturas-evidencias-US-06/Datos_tablas.png)

```sql
-- Seguimiento de mediciones por tanque
SELECT t.tank_code, s.sensor_code, m.measured_at, m.level_liters
FROM public.measurements m
JOIN public.sensors s ON m.sensor_id = s.sensor_id
JOIN public.tanks t   ON s.tank_id = t.tank_id
ORDER BY t.tank_code, m.measured_at;
```
![Seguimiento de mediciones por tanque](Capturas-evidencias-US-06/Seguimiento_medicion.png)

## 4. Limpiar los datos de prueba

```sql
-- ¡Cuidado! Borra TODAS las filas de estas tablas. No usar con datos reales.
TRUNCATE public.refueling_events, public.measurements, public.sensors,
         public.tanks, public.locations
RESTART IDENTITY;
```

## 5. Limitación de la US-05 y su solución

`measurements.level_liters` no se puede validar contra `tanks.capacity_liters` con un `CHECK`, porque un `CHECK` solo ve su propia fila. Se resuelve con un trigger:

```sql
CREATE OR REPLACE FUNCTION public.check_level_within_capacity()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
  cap numeric;
BEGIN
  SELECT t.capacity_liters INTO cap
  FROM public.sensors s
  JOIN public.tanks t ON t.tank_id = s.tank_id
  WHERE s.sensor_id = NEW.sensor_id;

  IF NEW.level_liters > cap THEN
    RAISE EXCEPTION 'El nivel de los litros en la medicion (%) supera la capacidad del tanque (%)',
                    NEW.level_liters, cap;
  END IF;

  RETURN NEW;
END;
$$;

CREATE TRIGGER trg_measurements_within_capacity
BEFORE INSERT OR UPDATE OF level_liters, sensor_id ON public.measurements
FOR EACH ROW EXECUTE FUNCTION public.check_level_within_capacity();
```

**Cómo funciona:** `SELECT ... INTO cap` guarda en la variable `cap` la capacidad del tanque del sensor; si el nivel de la fila nueva (`NEW`) la supera, `RAISE EXCEPTION` cancela el guardado.

**Prueba** (la transacción se deshace siempre):

```sql
BEGIN;
INSERT INTO public.measurements (sensor_id, measured_at, level_liters)
SELECT sensor_id, now(), 99999 FROM public.sensors WHERE sensor_code = 'S-001';
-- debe fallar con el mensaje del trigger
ROLLBACK;
```

## 7. Pendientes / límites conocidos
- Si se reduce `tanks.capacity_liters` por debajo de mediciones ya guardadas, esas filas quedan inconsistentes (el trigger solo actúa sobre `measurements`).
- `refueling_events.liters_added` tampoco se valida contra la capacidad.
