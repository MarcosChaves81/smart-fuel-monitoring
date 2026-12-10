# US-10 — Validacion de calidad Bronze -> Silver

Proceso reproducible de validacion, separacion de rechazos y auditoria previa a la carga en `public` (capa Silver) sobre PostgreSQL 16, sin modificar los CSV originales de `datasets/bronze/`.

## Artefactos entregados

- `database/scripts/03_validate_bronze.sql`: clasifica mediciones y reposiciones en tablas `TEMP` (`ON COMMIT DROP`) y exporta aceptados y rechazos con numero de fila y motivo.
- `database/scripts/04_audit_silver.sql`: verifica conteos y ausencia de duplicados, nulos, valores fuera de rango y referencias huerfanas en `public`.
- `tests/fixtures/`: lote sintetico (`tanks.csv`, `sensors.csv`, `measurements.csv`, `refueling_events.csv`) para probar bordes y reglas.
- `tests/expected.md`: resultados esperados para el lote de prueba.

## Reglas de calidad aplicadas

1. **`Q01_NULO`**: clave o valor obligatorio nulo.
2. **`Q05_NO_FINITO`**: timestamp no finito o valor `NaN` / `Infinity` / `-Infinity`.
3. **`Q06_SIN_REFERENCIA`**: `sensor_id` o `tank_id` inexistente en los maestros.
4. **`Q03_NEGATIVO`**: `level_liters < 0` en mediciones.
5. **`Q04_CAPACIDAD`**: `level_liters > capacity_liters` del tanque asociado.
6. **`R01_REPOSICION_INVALIDA`**: `liters_added <= 0` en reposiciones.
7. **`Q02_REPETIDO` / `Q02_CONFLICTO`**: duplicados identicos conservan la primera fila y separan repeticiones como `Q02_REPETIDO`; claves repetidas con valores distintos separan todas las filas como `Q02_CONFLICTO`.

## Evidencia 01 — Pruebas sinteticas (`tests/fixtures/`)

Ejecucion sobre base aislada `smart_fuel_us10`:

| archivo | estado | filas |
|---|---|---|
| mediciones | ACEPTADO | 3 |
| mediciones | Q01_NULO | 1 |
| mediciones | Q02_CONFLICTO | 2 |
| mediciones | Q02_REPETIDO | 1 |
| mediciones | Q03_NEGATIVO | 1 |
| mediciones | Q04_CAPACIDAD | 1 |
| mediciones | Q06_SIN_REFERENCIA | 1 |
| reposiciones | ACEPTADO | 1 |
| reposiciones | Q01_NULO | 1 |
| reposiciones | Q02_CONFLICTO | 2 |
| reposiciones | Q02_REPETIDO | 1 |
| reposiciones | Q06_SIN_REFERENCIA | 1 |
| reposiciones | R01_REPOSICION_INVALIDA | 1 |

Conciliacion: `entrada_m = 10`, `salida_m = 10` (3 aceptadas, 7 separadas) y `entrada_r = 7`, `salida_r = 7` (1 aceptada, 6 separadas).
## Evidencia 02 — Muestra de rechazos generados

`rechazos_mediciones.csv`:
```csv
fila,sensor_id,measured_at,level_liters,estado
2,1,2026-01-01 00:00:00,0,Q02_REPETIDO
4,1,2026-01-01 12:00:00,5000,Q02_CONFLICTO
5,1,2026-01-01 12:00:00,5100,Q02_CONFLICTO
7,1,2026-01-02 00:00:00,,Q01_NULO
8,1,2026-01-02 06:00:00,-1,Q03_NEGATIVO
9,1,2026-01-02 12:00:00,10001,Q04_CAPACIDAD
10,99,2026-01-02 18:00:00,5000,Q06_SIN_REFERENCIA
```

`rechazos_reposiciones.csv`:
```csv
fila,tank_id,refueled_at,liters_added,estado
2,1,2026-01-01 03:00:00,2000,Q02_REPETIDO
3,1,2026-01-01 09:00:00,1500,Q02_CONFLICTO
4,1,2026-01-01 09:00:00,1800,Q02_CONFLICTO
5,1,2026-01-01 15:00:00,,Q01_NULO
6,1,2026-01-01 21:00:00,0,R01_REPOSICION_INVALIDA
7,99,2026-01-02 03:00:00,1000,Q06_SIN_REFERENCIA
```

## Evidencia 03 — Integridad del lote Bronze (`datasets/bronze/`)

Ejecucion de `database/scripts/03_validate_bronze.sql` sobre el lote historico completo:
- `measurements.csv`: `221920` filas de entrada -> `221920` `ACEPTADO` (`0` rechazos).
- `refueling_events.csv`: `3266` filas de entrada -> `3266` `ACEPTADO` (`0` rechazos).

Conciliacion del lote historico:

| entrada_m | salida_m | entrada_r | salida_r |
|---|---|---|---|
| 221920 | 221920 | 3266 | 3266 |

Hashes SHA256 verificados antes y despues de la ejecucion con `Get-FileHash` y `Compare-Object` (`0` diferencias):

| Archivo | SHA256 |
|---|---|
| `locations.csv` | `7BF0FC9719B39966346D04CDDAD03DB71CC55F1239C93243A834E9BB002F53C2` |
| `measurements.csv` | `DB99C5142EB9D0BE70E0239290BC1D155978E617A75DE69C96A63BA5DD561954` |
| `refueling_events.csv` | `5FA86A6719784908E347ED80130600E6E2FADCA3ACB2E2F8C6A65E4D4E557978` |
| `sensors.csv` | `26FA8A235156EDFA7C0D96797F19BCFE5FC7AFF2C8B09B44234647887CFB5666` |
| `tanks.csv` | `728683848B858F1599A5512E86919EA7EE4BEECD014D80761BF7A28A8C59663A` |

## Evidencia 04 — Auditoria en `public` (`database/scripts/04_audit_silver.sql`)

Tras ejecutar las migraciones `001_create_public.sql` y `002_create_quality_incidents.sql` y cargar los CSV validados de `datasets/validated/historico/` sobre `smart_fuel_us10`:

Conteo de filas en `public`:

| tabla | filas |
|---|---|
| locations | 38 |
| measurements | 221920 |
| refueling_events | 3266 |
| sensors | 152 |
| tanks | 152 |

Controles de calidad sobre `public` (todos con `0` incidencias):

| control | incidencias |
|---|---|
| duplicados_measurements | 0 |
| duplicados_refueling_events | 0 |
| mediciones_huerfanas | 0 |
| mediciones_negativas_o_nulas | 0 |
| mediciones_sobre_capacidad | 0 |
| reposiciones_huerfanas | 0 |
| reposiciones_invalidas_o_nulas | 0 |

## Evidencia 05 — Prueba de datos no finitos (Q05)

Se ejecutó el validador sobre un lote ampliado de fixtures (`tests/fixtures_q05/`) que incluye valores `NaN`, `Infinity` e `-Infinity` para comprobar la regla `Q05_NO_FINITO`.

- **Mediciones:** 14 filas de entrada. 3 `ACEPTADO`, 11 rechazadas (4 de ellas por regla `Q05_NO_FINITO`).
- **Reposiciones:** 8 filas de entrada. 1 `ACEPTADO`, 7 rechazadas (1 de ellas por regla `Q05_NO_FINITO`).
- **Incidencias generadas para Gold:** 16 relevantes.

*Nota:* Los valores no finitos fueron descartados correctamente y no llegaron a las tablas de salida.

## Acuerdo de Zona Horaria (Timezone)

- **Zona horaria confirmada:** Todos los timestamps en los CSV de Bronze corresponden a la zona horaria **`America/Argentina/Cordoba` (UTC-3)**.
- **Interpretación durante la carga (US-08 / Silver):** El cargador debe aplicar explícitamente `AT TIME ZONE 'America/Argentina/Cordoba'` (o usar `SET LOCAL TIME ZONE` en la transacción) para convertir los `timestamp` sin zona del archivo original a `timestamptz` (timestamp with time zone) en la base de datos. Ejemplo verificado: `2026-01-01 06:00:00` local se convierte en `2026-01-01 09:00:00 UTC`.
- **Agrupación por día en Gold (US-11):** Para obtener la fecha de negocio correcta y agrupar por día, se debe convertir el `timestamptz` de vuelta a la zona local antes de extraer la fecha: `(measured_at AT TIME ZONE 'America/Argentina/Cordoba')::date`.

## 🛠️ Procedimiento de ejecución (Reproducible)

Para que cualquier integrante del equipo pueda ejecutar la validación sobre un nuevo lote de datos, se debe seguir este procedimiento en la terminal (PowerShell) desde la raíz del repositorio.

```powershell
# Elegir origen y una carpeta de salida nueva en cada ejecucion.
$in = "tests/fixtures"
$out = "datasets/validated/fran_original"
# Crear las rutas internas que utiliza el validador.
docker compose exec postgres mkdir -p /tmp/us10/in /tmp/us10/out
if ($LASTEXITCODE -ne 0) { throw "Fallo mkdir" }
# Copiar los cuatro CSV sin cambiar los originales.
foreach ($f in @('tanks.csv','sensors.csv','measurements.csv',
'refueling_events.csv')) {
docker cp "$in/$f" "postgres:/tmp/us10/in/$f"
if ($LASTEXITCODE -ne 0) { throw "Fallo copia" }
}
# Eliminar solo las salidas anteriores de este directorio de prueba.
docker compose exec postgres sh -c 'rm -f /tmp/us10/out/*.csv'
if ($LASTEXITCODE -ne 0) { throw "Fallo limpieza" }
# Ejecutar el SQL. La variable source_tz se usara en la correccion 2.
Get-Content -Raw -Encoding UTF8 database/scripts/03_validate_bronze.sql |
docker compose exec -T postgres psql -U fuel_user -d $db `
-v ON_ERROR_STOP=1 -v source_tz=America/Argentina/Cordoba -P pager=off
if ($LASTEXITCODE -ne 0) { throw "Fallo validacion; no usar salidas" }
# Guardar resultados solo si la ejecucion termino bien.
New-Item -ItemType Directory -Path datasets/validated -Force | Out-Null
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
docker cp postgres:/tmp/us10/out/. "$out/"
if ($LASTEXITCODE -ne 0) { throw "Fallo copia de salida" }
Get-ChildItem $out
```

## Entrega a US-08 / US-11 y ubicacion de salidas completas

- **Salidas completas (fuera de Git por `.gitignore`):** se generan al ejecutar `database/scripts/03_validate_bronze.sql` y se conservan localmente en `datasets/validated/prueba/` (lote sintetico), `datasets/validated/lote_real/` (salidas directas del historico) y `datasets/validated/historico/` (maestros originales de Bronze + eventos aceptados).
- **Entrega a US-08 (carga a Silver):** el directorio `datasets/validated/historico/` debe contener los 6 CSV (`locations.csv`, `tanks.csv`, `sensors.csv`, `measurements.csv`, `refueling_events.csv`, `incidencias_gold.csv`) para ejecutar la carga historica sobre una base vacia con las migraciones 001 y 002 aplicadas.
- **Comunicacion a US-11 (capa Gold):** las filas separadas en `rechazos_mediciones.csv` y `rechazos_reposiciones.csv` (incluidos eventuales conflictos `Q02_CONFLICTO`) no se imputan ni se reemplazan por cero; US-11 debe tratar las lecturas faltantes marcando los intervalos como no confiables.

## Contrato de Incidencias (Integración con US-08 y US-11)

Para que las métricas de Gold no se calculen sobre datos falsos, se implementó un quinto archivo de salida: `incidencias_gold.csv`.

- **Estructura:** contiene las columnas `event_type`, `source_row`, `source_id`, `tank_id`, `event_at` (fecha con zona horaria) y `reason` (motivo del rechazo).
- **Persistencia (US-08):** las incidencias se cargan en `public.quality_incidents`, creada mediante `002_create_quality_incidents.sql`, en la misma transaccion que los datos validos. Cada lote nuevo tiene un `batch_id` diferente, que se conserva durante los reintentos.
- **Uso en Gold (US-11):** Milton debe consultar esta tabla. Si hay una reposición rechazada en un intervalo, el consumo estimado debe ser `NULL`, no cero. Si hay una lectura contradictoria, no debe tratarse como un dato 100% confiable.
- **Prueba de integración:** Se validó que el archivo se exporta correctamente y que un intervalo afectado (ej. reposición rechazada el 01/01/2026) es detectado con un `SELECT EXISTS` como verdadero (`t`).