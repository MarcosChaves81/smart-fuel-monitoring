# US-12 — Exportar información analítica mediante pg_dump

## Objetivo y alcance
Generar un snapshot SQL plano y autónomo del esquema `analytics` (capa Gold cargada y validada en US-11) sin depender de `public`, roles locales ni permisos, listo para trasladar a S3 (US-13/US-14) y restaurar en EC2 (US-17).

## Metadatos del snapshot definitivo
* **Fecha y hora de exportación:** 2026-12-10 12:16:55 (ART / UTC-3)
* **Versión de origen:** Capa Gold validada de US-11 (histórico Silver 09/12/2026 22:36 ART)
* **Motor:** PostgreSQL 16 (Docker Compose)
* **Archivo SQL:** `smart_fuel_analytics_20261210_121655.sql`
* **Tamaño:** `17.641.356` bytes (`17 MB`)
* **Checksum SHA-256:** `422a5198fe231b72d74fa77517dc366cbce1e813f97275ab58856562ab747e63`
* **Ubicación de entrega local (excluida de Git):** `exports/smart_fuel_analytics_20261210_121655.sql` y `exports/smart_fuel_analytics_20261210_121655.sql.sha256`

## Procedimiento reproducible

### 1. Exportación exclusiva de analytics y cálculo de SHA-256

    TS=$(date +%Y%m%d_%H%M%S)
    NAME="smart_fuel_analytics_${TS}.sql"
    FILE="exports/${NAME}"

    docker compose exec -T postgres pg_dump -U "$DB_USER" -d smart_fuel_db \
      -n analytics -Fp --no-owner --no-acl -f "/tmp/${NAME}"

    docker compose cp "postgres:/tmp/${NAME}" "${FILE}"
    HASH=$(sha256sum "${FILE}" | awk '{print $1}')
    printf "%s  %s\n" "$HASH" "$NAME" > "${FILE}.sha256"
    (cd exports && sha256sum -c "${NAME}.sha256")

### 2. Restauración atómica en base limpia aislada

    REVIEW_DB="smart_fuel_us12_${TS}"
    docker compose exec -T postgres createdb -U "$DB_USER" "$REVIEW_DB"
    docker compose cp "${FILE}" "postgres:/tmp/review_${NAME}"

    docker compose exec -T postgres psql -X -U "$DB_USER" -d "$REVIEW_DB" \
      -v ON_ERROR_STOP=1 --single-transaction -q -f "/tmp/review_${NAME}"

## Validación y paridad (origen vs. destino)

| Tabla (`analytics`) | Filas origen (`smart_fuel_db`) | Filas destino (`smart_fuel_us12_20261210_121655`) | Métrica auditada | Suma origen | Suma destino |
| :--- | :---: | :---: | :--- | :---: | :---: |
| `dim_tank` | 152 | 152 | — | — | — |
| `dim_date` | 365 | 365 | — | — | — |
| `fact_measurements` | 221.920 | 221.920 | `SUM(estimated_consumption_liters)` | 80.269.037,45 L | 80.269.037,45 L |
| `fact_refueling` | 3.266 | 3.266 | `SUM(liters_added)` | 79.178.606,62 L | 79.178.606,62 L |

* **Aislamiento y portabilidad:** `0` sentencias `OWNER` / `GRANT` / `REVOKE`, `0` objetos fuera de `analytics` y `\dt public.*` vacío en la base restaurada.

## Evidencias adjuntas
* `docs/sprints/US-12/01-snapshot-checksum.png`: generación del snapshot, tamaño en bytes, verificación SHA-256 y control de aislamiento.
* `docs/sprints/US-12/02-restauracion.png`: restauración sin errores (`exit code 0`) dentro de una transacción única en base nueva.
* `docs/sprints/US-12/03-comparacion.png`: paridad de conteos y sumas entre origen y destino, más verificación de `public` vacío.
