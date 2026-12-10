# Resultados esperados — Pruebas US-10 (Calidad Bronze -> Silver)

Resultados de referencia al ejecutar `database/scripts/03_validate_bronze.sql` sobre los lotes de prueba ubicados en `tests/fixtures/`.

## Resumen esperado por archivo y estado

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

## Conciliacion esperada

| entrada_m | salida_m | entrada_r | salida_r |
|---|---|---|---|
| 10 | 10 | 7 | 7 |

## Detalle de filas esperadas en `measurements.csv` (10 filas)

- **Aceptadas (3):**
  - Fila 1 (`2026-01-01 00:00:00`, `0` L): borde inferior permitido (`0 >= 0`), primera aparicion.
  - Fila 3 (`2026-01-01 06:00:00`, `10000` L): borde superior permitido (`10000 <= capacity_liters`).
  - Fila 6 (`2026-01-01 18:00:00`, `6000` L): lectura valida unica.
- **Separadas (7):**
  - Fila 2 (`Q02_REPETIDO`): duplicado exacto de la fila 1 (`0` L).
  - Filas 4 y 5 (`Q02_CONFLICTO`): misma clave `(1, 2026-01-01 12:00:00)` con valores distintos (`5000` vs `5100`), se separan ambas.
  - Fila 7 (`Q01_NULO`): `level_liters` nulo.
  - Fila 8 (`Q03_NEGATIVO`): `level_liters = -1` (`< 0`).
  - Fila 9 (`Q04_CAPACIDAD`): `level_liters = 10001` (`> capacity_liters = 10000`).
  - Fila 10 (`Q06_SIN_REFERENCIA`): `sensor_id = 99` inexistente en `sensors.csv`.

## Detalle de filas esperadas en `refueling_events.csv` (7 filas)

- **Aceptadas (1):**
  - Fila 1 (`2026-01-01 03:00:00`, `2000` L): reposicion valida (`> 0`), primera aparicion.
- **Separadas (6):**
  - Fila 2 (`Q02_REPETIDO`): duplicado exacto de la fila 1 (`2000` L).
  - Filas 3 y 4 (`Q02_CONFLICTO`): misma clave `(1, 2026-01-01 09:00:00)` con valores distintos (`1500` vs `1800`), se separan ambas.
  - Fila 5 (`Q01_NULO`): `liters_added` nulo.
  - Fila 6 (`R01_REPOSICION_INVALIDA`): `liters_added = 0` (`<= 0`).
  - Fila 7 (`Q06_SIN_REFERENCIA`): `tank_id = 99` inexistente en `tanks.csv`.