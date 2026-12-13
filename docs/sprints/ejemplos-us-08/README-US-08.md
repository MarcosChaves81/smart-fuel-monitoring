# US-08 — Ingesta histórica e incremental (Silver)

## Objetivo

Cargar los datos históricos y los nuevos lotes validados
por US-10 en PostgreSQL, evitando duplicados, conservando
las incidencias de calidad y garantizando la atomicidad.

## Requisitos

- PostgreSQL activo mediante Docker Compose.
- Migración `001_create_public.sql`.
- Migración `002_create_quality_incidents.sql`.
- Dataset Bronze de US-07.
- Archivos procesados por el validador de US-10.

## Flujo de datos

Bronze (US-07)
    -> Validación de calidad (US-10)
    -> Ingesta Silver (US-08)
    -> Transformación Gold (US-11)

Los CSV originales permanecen intactos.

## Carga histórica

La carga histórica debe ejecutarse sobre una base vacía.

Preparar la carpeta `/tmp/us08/` dentro del contenedor
con los siguientes archivos:

| Archivo | Origen |
|---|---|
| locations.csv | Bronze |
| tanks.csv | Bronze |
| sensors.csv | Bronze |
| measurements.csv | US-10 |
| refueling_events.csv | US-10 |
| incidencias_gold.csv | US-10 |

Ejecutar desde PowerShell:

```powershell
Get-Content -Raw -Encoding UTF8 database/scripts/02_load_history.sql |
docker compose exec -T postgres psql -U fuel_user -d smart_fuel_db -v ON_ERROR_STOP=1 -v batch_id=historico_20251201_20261130
```

La base indicada debe tener las dos migraciones aplicadas.
Para realizar pruebas, utilizar una base independiente.

## Recuentos del histórico

| Tabla | Registros |
|---|---:|
| locations | 38 |
| tanks | 152 |
| sensors | 152 |
| measurements | 221920 |
| refueling_events | 3266 |
| quality_incidents | 0 |
| Total | 225528 |

## Verificación

```sql
SELECT 'locations' AS tabla, COUNT(*) AS registros
FROM public.locations
UNION ALL
SELECT 'tanks', COUNT(*) FROM public.tanks
UNION ALL
SELECT 'sensors', COUNT(*) FROM public.sensors
UNION ALL
SELECT 'measurements', COUNT(*) FROM public.measurements
UNION ALL
SELECT 'refueling_events', COUNT(*) FROM public.refueling_events
UNION ALL
SELECT 'quality_incidents', COUNT(*) FROM public.quality_incidents;
```

## Zona horaria

Las fechas de origen corresponden a la hora local argentina.

Zona IANA: `America/Argentina/Cordoba`.

PostgreSQL utiliza `timestamptz` para representar los instantes.

Rango histórico en horario argentino:

- Inicio: 2025-12-01 00:00:00.
- Fin: 2026-11-30 18:00:00.

## Carga incremental

Instalar las dependencias:

```powershell
python -m pip install "psycopg[binary]" python-dotenv
```

Configurar las credenciales mediante `.env`.

La carpeta de entrada debe contener los tres archivos
generados por US-10:

- measurements.csv
- refueling_events.csv
- incidencias_gold.csv

Configurar y ejecutar desde PowerShell:

```powershell
$env:US08_DB = "smart_fuel_db"
$env:US08_INPUT_DIR = "datasets/validated"
$env:US08_BATCH_ID = "incremental_001"
$env:POSTGRES_HOST = "localhost"
$env:POSTGRES_PORT = "5434"

python scripts/silver/load_incremental.py
```

Adaptar el puerto y la carpeta al entorno utilizado.

Cada lote nuevo debe tener un identificador diferente.
Para repetir un lote, conservar su identificador y sus
archivos validados originales.

## Reglas de carga

- Los eventos idénticos no se duplican.
- Los conflictos cancelan la transacción.
- Los litros no deben requerir redondeo a dos decimales.
- Las incidencias se identifican mediante batch_id,
  event_type y source_row.
- Los eventos y las incidencias se guardan juntos.
- Ante un error, se revierten las inserciones del lote.

## Pruebas de integración

Fecha: 09/12/2026.

Validador utilizado: commit `fee29f2` de US-10.

| Prueba | Resultado |
|---|---|
| Validación histórica | OK: 225186 eventos aceptados |
| Carga histórica | OK: 225528 registros |
| Segunda carga histórica | OK: operación rechazada |
| Conservación de registros | OK: conteos sin cambios |
| Validación con errores | OK: 4 eventos aceptados y 12 incidencias |
| Persistencia de incidencias | OK: 12 registros |
| Rollback histórico | OK: seis tablas vacías |
| Carga incremental | OK: +1 medición, +1 reposición, +1 incidencia |
| Repetición incremental | OK: 0 registros nuevos |
| Conflicto incremental | OK: operación cancelada |
| Rollback incremental | OK: conteos sin cambios |

Bases utilizadas:

- smart_fuel_us08_review
- smart_fuel_us08_incidents
- smart_fuel_us08_rollback

## Evidencias originales de US-08

### P01 - Carga incremental

![Carga incremental](img_evidencias_incremental/Exito.png)

### P02 - Repetición

![Repetición](img_evidencias_incremental/cargar2veceslomismo.png)

### P03 - Conflicto

![Conflicto](img_evidencias_incremental/SoloCambioLitros.png)

### P04 - Reversión

![Reversión](img_evidencias_incremental/Sensor_o_nivel_invalido.png)

## Consideraciones

Los datos son sintéticos y se utilizan exclusivamente
con fines académicos.

Los archivos Bronze y los resultados de validación
no se versionan en Git.

La integración definitiva de las ramas de US-08 y US-10
debe conservar la migración independiente de incidencias.