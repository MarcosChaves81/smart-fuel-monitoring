# US-11 — Transformación SQL a Gold

## Objetivo
Transformar las mediciones y reposiciones válidas de Silver (`public`) en métricas
analíticas dentro de Gold (`analytics`), para consultar disponibilidad, consumo
estimado y calidad en Metabase sin depender de `public` durante la lectura.
Recálculo completo por lote, en una sola transacción y un solo script SQL.

## Archivos
- `database/scripts/05_transform_gold.sql`: transformación y recarga de Gold.
- `tests/us11_fixture.sql`: datos de ensayo (1 estación, 2 tanques, 2 sensores, 9 mediciones, 1 reposición, 2 incidencias).
- `tests/us11_verify.sql`: consultas de verificación (solo lectura).

## Cómo ejecutarlo
Usar una base de ensayo nueva (no la principal). Aplicar antes `001_create_public.sql`
(incluye `quality_incidents`) y `02_create_analytics_tables.sql`, una sola vez.

```bash
db=smart_fuel_us11_test
# Fixture: una sola vez sobre base nueva
docker compose exec -T postgres psql -U fuel_user -d "$db" -v ON_ERROR_STOP=1 < tests/us11_fixture.sql
# Transformar Gold
docker compose exec -T postgres psql -U fuel_user -d "$db" -v ON_ERROR_STOP=1 < database/scripts/05_transform_gold.sql
# Verificar
docker compose exec -T postgres psql -U fuel_user -d "$db" -v ON_ERROR_STOP=1 -P pager=off < tests/us11_verify.sql
```

## Reglas y banderas
- `level_pct` = 100 × litros actuales / capacidad.
- `estimated_consumption_liters` = lectura anterior + reposiciones del intervalo (anterior, actual] − lectura actual, solo con flag `OK`. Nunca se reemplaza NULL por cero.
- Prioridad de `quality_flag`: `READING_CONFLICT` > `FIRST_READING` > `QUALITY_INCIDENT` > `GAP` (más de 6 h) > `NEGATIVE_BALANCE` > `OK`.
- Fechas en hora local `America/Argentina/Cordoba`.

## Resultados de la demo
2 tanques, 3 días, 9 mediciones, 1 reposición. Consumo utilizable: 1700 L (1500 + 200).
Tanque 1: FIRST_READING → OK (1500) → QUALITY_INCIDENT → GAP → NEGATIVE_BALANCE → READING_CONFLICT → QUALITY_INCIDENT → OK (200).
Tanque 2: una sola lectura, FIRST_READING. Flags: OK 2, FIRST_READING 2, QUALITY_INCIDENT 2, GAP 1, NEGATIVE_BALANCE 1, READING_CONFLICT 1.
Controles `metricas_invalidas`, `fechas_incorrectas` e `incidencias_sin_atribucion`: 0.
Evidencia: `01-metricas-demo.png`.

## Repetición
Dos ejecuciones consecutivas de la transformación dan los mismos resultados (9 mediciones, 1 reposición, 2 tanques, 3 días, 1700 L), sin duplicados.

## Rollback
Prueba solo en base de ensayo, sin editar el archivo real: se reemplazó `COMMIT;` por `DELETE FROM analytics.fact_measurements; SELECT 1 / 0; COMMIT;`.
Resultado: `ERROR: division by zero` y, luego del error, `fact_measurements` conserva sus filas anteriores (10 de 10). La transacción se cancela completa y Gold no queda parcialmente cargado.

## Nuevo lote
Se insertó una lectura nueva en Silver de ensayo (tanque 1, 04/01/2026 00:00 -03, 7200 L) y se reconstruyó Gold: 10 mediciones, 4 días, 1 reposición, consumo utilizable 1900 L (la fila nueva aporta 200 L, flag OK). Evidencia: `02-repeticion-actualizacion.png`.

## Histórico
Base utilizada: `smart_fuel_us11_history`, restaurada con `pg_restore` desde el dump de Silver entregado por Marcos (generado el 09/12/2026 a las 22:36, hora argentina). Se ejecutó el mismo `05_transform_gold.sql` y `us11_verify.sql`, sin cambios de código.

Silver restaurado (225.528 registros): locations 38, tanks 152, sensors 152, measurements 221.920, refueling_events 3.266, quality_incidents 0.

Transformación: terminó en `COMMIT` con `INSERT` de 152 tanques, 365 días, 3.266 reposiciones y 221.920 mediciones.

Verificación de Gold:
- `dim_tank` 152, `dim_date` 365, `fact_measurements` 221.920, `fact_refueling` 3.266.
- Flags: `FIRST_READING` 152 (una por tanque) y `OK` 221.768. No hay GAP, conflictos ni balances negativos.
- Consumo utilizable (suma de intervalos `OK`): 80.269.037,45 L. No es el consumo total real: es solo la suma de los intervalos confiables.
- `metricas_invalidas` 0, `fechas_incorrectas` 0, `incidencias_sin_atribucion` 0.

Evidencias: `historico-01-restauracion.png`, `historico-02-transformacion.png`, `historico-03-verificacion.png`.

## Limitaciones
- La suma de consumo de intervalos `OK` no es el consumo total real: los demás intervalos quedan en NULL.
- Una caída de nivel no demuestra robo ni fuga; los datos son sintéticos y el proyecto es académico.
- El MVP asume un sensor de nivel por tanque; si hay dos lecturas del mismo tanque e instante, la carga se detiene.
- Las incidencias sin tanque o fecha se informan aparte, no se imputan.
- Sin índices, orquestación ni cargas diferenciales: recálculo completo por lote.

## Dependencias y validador
- Requiere US-08, US-09 y US-10 integradas.
- Validación e ingesta histórica de Silver: 09/12/2026. Validador US-10: commit `fee29f2`. Correcciones US-08: commit `54a84bd`.
- `quality_incidents` está dentro de `001_create_public.sql` en esta rama. La migración independiente `002_create_quality_incidents.sql` ya fue validada en US-08; su integración definitiva se resuelve con el equipo antes del merge. Esta rama no la modifica.
