# Validacion US-09 - Modelo analitico (Gold)

- Rama: feature/us-09-modelo-gold
- Rol: Revision y pruebas estructurales (Juan)
- Estado: Auditoria previa sobre `public` y scripts de prueba preparados (pendiente ejecucion tras DDL de `analytics`)

## Hallazgos previos sobre `public` (US-05)
- **Zonas horarias:** `public.measurements.measured_at` y `public.refueling_events.refueled_at` estan definidos como `TIMESTAMPTZ` (no `TIMESTAMP` sin zona). Definir criterio de conversion a fecha local para poblar `date_key`.
- **Relacion tanque-medicion:** `public.measurements` referencia a `public.sensors(sensor_id)` y no directamente a `tank_id` (`sensors` contiene `tank_id`). El cruce se resuelve en la carga hacia `analytics.fact_measurements`.
- **Tipos y nulabilidad:** los IDs son `SERIAL` (`integer`), los litros en `public` usan `numeric(12,2)` y las coordenadas en `public.locations` (`latitude`, `longitude`, `numeric(9,6)`) son `NOT NULL`. En `public.locations` el nombre de estacion es `name` (en `dim_tank` figura como `location_name`).
- **Unicidad en reposiciones:** `public.refueling_events` tiene `UNIQUE (tank_id, refueled_at)`.

## Archivos preparados en `tests/`
- `tests/us09_structure.sql`: inspeccion de tablas en `public` y `analytics`, columnas/tipos/nulabilidad en `analytics`, restricciones internas y verificacion de 0 claves foraneas hacia fuera de `analytics`.
- `tests/us09_rollback.sql`: ensayo transaccional (`BEGIN` / `ROLLBACK`) con insercion de prueba, `JOIN` entre hechos y dimensiones, validacion negativa de FK y CHECK mediante bloques `DO`, y verificacion de 0 filas finales.

## Pendientes para cierre de US-09
- Incorporar DDL `database/schemas/02_create_analytics_tables.sql` (Milton) y contrato/diccionario `README-US-09.md` (Marcos).
- Ejecutar ambos scripts de `tests/` sobre una base de practica aislada (`smart_fuel_us09`) sin modificar `public` y adjuntar capturas de evidencia en el PR hacia `develop`.
