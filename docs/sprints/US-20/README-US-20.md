# US-20 — Detección de anomalías operativas (Solo lectura)

## Objetivo y alcance
Definir reglas analíticas de solo lectura (`SELECT`) sobre el esquema `analytics` (capa Gold) para levantar señales tempranas de atención operativa combinando umbrales fijos y perfilado estadístico individualizado por tanque, sin modificar datos históricos, sin agregar infraestructura fuera de AWS Free Tier y sin bloquear el MVP del Sprint 4.

## Reglas implementadas (`database/scripts/06_detect_anomalies.sql`)

| Tipo de alerta | Alcance | Condición de disparo | Significado de `valor_pct` |
| :--- | :--- | :--- | :--- |
| `NIVEL_CRITICO` | Estado actual (última lectura válida por tanque) | `quality_flag IS DISTINCT FROM 'READING_CONFLICT'` y `level_pct < 20` | Nivel actual del tanque (`%` de capacidad) |
| `CAIDA_BRUSCA` | Histórico completo | `quality_flag = 'OK'`, `refill_detected IS FALSE` y `caida_pp >= 20` | Magnitud de descenso neto (puntos porcentuales) |
| `DESVIO_ESTADISTICO` | Histórico por tanque (funciones ventana `AVG` y `STDDEV_SAMP`) | `quality_flag = 'OK'`, `refill_detected IS FALSE`, `muestras_ok >= 30`, `desvio_pp > 0` y `Z-score >= 3.0` | Magnitud de descenso neto que excede $3\sigma$ del tanque |

### Criterios analíticos y limitaciones
* **Enfoque híbrido (umbrales fijos + Z-score por tanque):** Los umbrales absolutos protegen contra niveles críticos globales (`< 20 %`) y caídas severas (`>= 20 pp`), mientras que el Z-score individualizado ($\mu + 3\sigma$ por `tank_id`) detecta comportamientos atípicos respecto del consumo habitual de cada activo, ejecutándose íntegramente mediante SQL *push-down* en PostgreSQL a costo `$0`.
* **Exclusión de reposiciones y calidad no confiable:** Las reposiciones (`refill_detected IS TRUE`) alteran el balance neto de litros, y los flags `GAP`, `QUALITY_INCIDENT`, `NEGATIVE_BALANCE` o `READING_CONFLICT` carecen de continuidad temporal (en US-11, `OK` garantiza continuidad de hasta 6 horas).
* **Interpretación operativa:** Una alerta funciona como luz de advertencia para revisión operativa, **no** como diagnóstico automático de robo, fuga o falla de sensor.

## Ejecución y pruebas reproducibles

### 1. Batería de pruebas unitarias (`tests/us20_validate_anomalies.sql`)
Se validaron **15 escenarios controlados** en memoria mediante CTE `VALUES` (`15/15` coincidentes, sin `INSERT` ni `UPDATE` sobre Gold):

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
| `DESVIO_ESTADISTICO` | `zscore_mayor_3_ok` (`caida 3.50 pp`, `media 1.05`, `desvio 0.50` $\rightarrow Z = 4.90$) | `true` | `true` | `true` |
| `DESVIO_ESTADISTICO` | `zscore_normal_1_5_ok` (`caida 1.80 pp`, `media 1.05`, `desvio 0.50` $\rightarrow Z = 1.50$) | `false` | `false` | `true` |
| `DESVIO_ESTADISTICO` | `zscore_con_reposicion` (`Z = 4.90`, `refill_detected = true`) | `false` | `false` | `true` |
| `DESVIO_ESTADISTICO` | `zscore_desvio_cero` (`desvio = 0.00`, protección división por cero) | `false` | `false` | `true` |

### 2. Perfil estadístico de respaldo en Gold (`smart_fuel_db`)
Sobre las `221.920` mediciones de `analytics.fact_measurements`, la consulta `06_detect_anomalies.sql` devuelve `0` alertas. El análisis cuantitativo de la capa Gold confirma que toda la red opera dentro de parámetros normales:

| Métrica evaluada en Gold | Resultado | Relación con los umbrales |
| :--- | :---: | :--- |
| Stock actual mínimo (152 tanques) | `22,06 %` | Por encima del límite crítico (`< 20,00 %`) |
| Stock actual promedio / máximo | `56,11 %` / `92,49 %` | Operación estable en toda la red |
| Caída neta promedio (`218.502` intervalos `OK`) | `1,05 pp` | Consumo regular entre lecturas |
| Caída neta máxima histórica (`OK` sin reposición) | `2,51 pp` | Muy por debajo de `CAIDA_BRUSCA` (`>= 20,00 pp`) |
| Z-score máximo histórico por tanque | `1,23` | Dentro de $\pm 1,23\sigma$ (sin eventos $\ge 3,0\sigma$) |
| Registros excluidos (`3.266` reposiciones + `152` `FIRST_READING`) | `3.418 filas` | Correctamente aislados para evitar falsos positivos |

### Comandos de ejecución

    # Ejecutar casos de prueba unitarios (15 escenarios VALUES)
    docker compose exec -T postgres psql -X -U "$DB_USER" -d "$DB_NAME" \
      -v ON_ERROR_STOP=1 -P pager=off < tests/us20_validate_anomalies.sql

    # Ejecutar consulta de detección sobre Gold
    docker compose exec -T postgres psql -X -U "$DB_USER" -d "$DB_NAME" \
      -v ON_ERROR_STOP=1 -P pager=off < database/scripts/06_detect_anomalies.sql

## Visualización independiente en Metabase (Opcional)
* Se creó la pregunta SQL independiente **`US-20 — Alertas de anomalías`** conectada a `analytics` mediante el usuario de solo lectura `metabase_reader`, reutilizando la instancia única de Metabase (`v0.65.7.4`) sin modificar el dashboard operativo aprobado en US-18 ni sumar costos en AWS Free Tier.

## Evidencias adjuntas
* `docs/sprints/US-20/01-validacion-y-ejecucion.png`: validación unitaria mediante `VALUES` y ejecución sobre `smart_fuel_db`.
* `docs/sprints/US-20/02-metabase-alertas.png`: consulta independiente en Metabase sobre `Smart Fuel Gold`.
