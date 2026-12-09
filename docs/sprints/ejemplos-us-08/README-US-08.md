# US-08 — Ingesta histórica e incremental (Silver)

## Requisitos
- Asegurarse que tiene en la base de datos o se esta usando la migración: `database/migrations/001_create_public.sql`

## Datasets
- Ruta: `datasets/bronze/` (CSV originales, sin modificar)
- Base usada: `smart_fuel_db` (vaciada con TRUNCATE antes de la carga, sin seeds de US-06)

## Carga histórica (mediante la terminal ej: powershell)

- docker compose exec -T postgres mkdir -p /tmp/us08
- docker compose cp ./datasets/bronze/. postgres:/tmp/us08/
- docker compose cp ./database/scripts/02_load_history.sql postgres:/tmp/us08/load.sql
- docker compose exec -T postgres psql -U fuel_user -d smart_fuel_db -f /tmp/us08/load.sql
- $LASTEXITCODE

### Salida esperada 
```
COPY 38
COPY 152
COPY 152
COPY 221920
COPY 3266
```

## Recuentos
| Tabla | Filas |
|---|---|
| locations | 38 |
| tanks | 152 |
| sensors | 152 |
| measurements | 221.920 |
| refueling_events | 3.266 |


 **Verificar con este script en pgAdmin usando el querytool**
```sql
SELECT 'locations' AS tabla, COUNT(*) AS filas FROM public.locations
UNION ALL SELECT 'tanks', COUNT(*) FROM public.tanks
UNION ALL SELECT 'sensors', COUNT(*) FROM public.sensors
UNION ALL SELECT 'measurements', COUNT(*) FROM public.measurements
UNION ALL SELECT 'refueling_events', COUNT(*) FROM public.refueling_events;
```
Rango de mediciones: 2025-12-01 00:00 a 2026-11-30 18:00 (UTC).

## Carga incremental (Python)

1. Requisitos: `python -m venv .venv` y
   `.\.venv\Scripts\python.exe -m pip install -r requirements-us08.txt`
2. Configuración: variables `POSTGRES_*` en `.env` (ver `.env.example`).
3. Poner `measurements.csv` y `refueling_events.csv` en `datasets/incremental/`. Los archivos los vas a encontrar en `\docs\sprints\ejemplos-us-08`
4. Ejecutar: `.\.venv\Scripts\python.exe scripts/silver/load_incremental.py`

## Pruebas (base smart_fuel_db)
| Prueba | Resultado |
|---|---|
| P01 Incremental | OK: +1 medición, +1 reposición |
| P02 Repetición | OK: +0 y +0 |
| P03 Conflicto | OK: error, valores originales conservados |
| P04 Reversión | OK: error, ni reposición ni medición guardadas |

**P01**
![Resultado de los conteos en pgAdmin](img_evidencias_incremental/Exito.png)

**P02**
![Resultado de los conteos en pgAdmin](img_evidencias_incremental/cargar2veceslomismo.png)

**P03**
![Resultado de los conteos en pgAdmin](img_evidencias_incremental/SoloCambioLitros.png)

**P04**
![Resultado de los conteos en pgAdmin](img_evidencias_incremental/Sensor_o_nivel_invalido.png)

### Cómo reproducir P03 y P04
- P03 (conflicto): partiendo del lote de P01 ya cargado, cambiar `liters_added` a `2500.00` en `refueling_events.csv` y `level_liters` a `13000.00` en `measurements.csv`, manteniendo sensor, tanque y fechas.
- P04 (reversión): usar fecha `2026-12-02` con reposición `1500.00` (tanque 1) y medición `-50.00` (sensor 1).

## Comentarios adicionales
- Las fechas de los CSV no traen zona horaria: se cargaron con la zona del servidor (Etc/UTC).
- Reintento del histórico: la guardia cancela y deja las filas sin cambios.