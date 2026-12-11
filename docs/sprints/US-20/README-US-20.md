# US-20 — Detección de anomalías operativas (Solo lectura)

## Objetivo y alcance
Definir reglas analíticas deterministas y de solo lectura (`SELECT`) sobre el esquema `analytics` (capa Gold) para levantar señales tempranas de atención operativa sin modificar datos históricos, sin agregar infraestructura fuera de AWS Free Tier y sin bloquear el MVP del Sprint 4.

## Reglas implementadas (`database/scripts/06_detect_anomalies.sql`)

| Tipo de alerta | Alcance temporal | Condición de disparo | Significado de `valor_pct` |
| :--- | :--- | :--- | :--- |
| `NIVEL_CRITICO` | Estado actual (última lectura válida por tanque) | `quality_flag IS DISTINCT FROM 'READING_CONFLICT'` y `level_pct < 20` | Nivel actual del tanque (`%` de capacidad) |
| `CAIDA_BRUSCA` | Histórico completo | `quality_flag = 'OK'`, `refill_detected IS FALSE` y `(-100.0 * delta_liters / capacity_liters) >= 20` | Magnitud de descenso neto (puntos porcentuales) |

### Criterios analíticos y limitaciones
* **Uso de puntos porcentuales:** Permite comparar tanques de distinta capacidad nominal bajo un mismo criterio relativo (por ejemplo, una caída de `2.000 L` en un tanque de `10.000 L` equivale a `20,00` puntos porcentuales).
* **Exclusión de reposiciones y calidad no confiable:** Las reposiciones (`refill_detected IS TRUE`) alteran el balance neto de litros y no representan descensos anómalos. Asimismo, los registros con `GAP`, `QUALITY_INCIDENT`, `NEGATIVE_BALANCE` o `READING_CONFLICT` carecen de continuidad temporal o validez métrica para sustentar una caída confiable (en US-11, `OK` garantiza continuidad de hasta 6 horas).
* **Interpretación operativa:** Una alerta funciona como luz de advertencia para revisión operativa, **no** como diagnóstico automático de robo, fuga o falla de sensor. Ambas alertas representan observaciones distintas y no deben sumarse entre sí.

## Ejecución y pruebas reproducibles

### 1. Batería de pruebas unitarias (`tests/us20_validate_anomalies.sql`)
Se validaron 11 escenarios controlados en memoria mediante CTE `VALUES` (sin `INSERT` ni `UPDATE` sobre Gold):

| Regla | Caso evaluado | Esperado | Obtenido | Coincide |
| :--- | :--- | :---: | :---: | :---: |
| `CAIDA_BRUSCA` | `caida_25pp_ok` (`-2500 L / 10000 L`, `OK`, sin reposición) | `true` | `true` | `true` |
| `CAIDA_BRUSCA` | `caida_normal_5pp` (`-500 L / 10000 L`, `OK`, sin reposición) | `false` | `false` | `true` |
| `CAIDA_BRUSCA` | `caida_con_reposicion` (`-2500 L / 10000 L`, `OK`, con reposición) | `false` | `false` | `true` |
| `CAIDA_BRUSCA` | `caida_con_gap` (`-2500 L / 10000 L`, `GAP`) | `false` | `false` | `true` |
| `CAIDA_BRUSCA` | `caida_quality_incident` (`-2500 L / 10000 L`, `QUALITY_INCIDENT`) | `false` | `false` | `true` |
| `CAIDA_BRUSCA` | `caida_negative_balance` (`-2500 L / 10000 L`, `NEGATIVE_BALANCE`) | `false` | `false` | `true` |
| `CAIDA_BRUSCA` | `caida_reading_conflict` (`-2500 L / 10000 L`, `READING_CONFLICT`) | `false` | `false` | `true` |
| `CAIDA_BRUSCA` | `umbral_exacto_20pp` (`-2000 L / 10000 L`, `OK`, sin reposición) | `true` | `true` | `true` |
| `NIVEL_CRITICO` | `limite_19_99` (`19.99%`) | `true` | `true` | `true` |
| `NIVEL_CRITICO` | `umbral_20_00` (`20.00%`) | `false` | `false` | `true` |
| `NIVEL_CRITICO` | `normal_80_00` (`80.00%`) | `false` | `false` | `true` |

### 2. Resultado sobre Gold histórico (`smart_fuel_db`)
* **Filas devueltas:** `0` alertas activas ni históricas fuera de umbral. Dado que el dataset histórico sintético fue generado con patrones operativos regulares, la ausencia de alertas confirma que las reglas no generan falsos positivos sobre operación normal.

### Comandos de ejecución

    # Ejecutar casos de prueba unitarios (VALUES)
    docker compose exec -T postgres psql -X -U "$DB_USER" -d "$DB_NAME" \
      -v ON_ERROR_STOP=1 -P pager=off -f - < tests/us20_validate_anomalies.sql

    # Ejecutar consulta de detección sobre Gold
    docker compose exec -T postgres psql -X -U "$DB_USER" -d "$DB_NAME" \
      -v ON_ERROR_STOP=1 -P pager=off -f - < database/scripts/06_detect_anomalies.sql

## Evidencias adjuntas
* `docs/sprints/US-20/01-validacion-y-ejecucion.png`: ejecución de los 11 casos de prueba `VALUES` y consulta sobre `smart_fuel_db`.

### 3. Perfil estadístico de respaldo en Gold (`smart_fuel_db`)
Para sustentar cuantitativamente la ausencia de alertas activas e históricas (`0` filas devueltas), se analizaron los márgenes operativos reales de las `221.920` mediciones de `analytics.fact_measurements`:

| Métrica evaluada en Gold | Resultado | Relación con el umbral |
| :--- | :---: | :--- |
| Stock actual mínimo (152 tanques) | `22,06 %` | Por encima del límite crítico (`< 20,00 %`) |
| Stock actual promedio / máximo | `56,11 %` / `92,49 %` | Operación estable en toda la red |
| Caída neta promedio (`218.502` intervalos `OK`) | `1,05 pp` | Consumo regular entre lecturas |
| Caída neta máxima histórica (`OK` sin reposición) | `2,51 pp` | Muy por debajo del umbral de alerta (`>= 20,00 pp`) |
| Registros excluidos por filtro (`3.266` reposiciones + `152` `FIRST_READING`) | `3.418 filas` | Correctamente aislados para evitar falsos positivos |

## Visualización independiente en Metabase (Opcional)
* Se creó la pregunta SQL independiente **`US-20 — Alertas de anomalías`** conectada a `analytics` mediante el usuario de solo lectura `metabase_reader`, reutilizando la instancia única de Metabase (`v0.65.7.4`) sin modificar el dashboard operativo aprobado en US-18 ni sumar costos en AWS Free Tier.
* **Evidencia:** `docs/sprints/US-20/02-metabase-alertas.png` (consulta `06_detect_anomalies.sql` ejecutada en `644 ms` sobre `Smart Fuel Gold`).
