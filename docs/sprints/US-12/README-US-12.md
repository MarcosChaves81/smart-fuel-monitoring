# US-12 — Exportar información analítica mediante `pg_dump`

- **Sprint:** 3 — Integración cloud y procesamiento analítico
- **Responsable:** Juan Esteban Martinez
- **Revisor:** Milton
- **Estado:** Procedimiento y restauración validados en ensayo (pendiente cierre de US-11 para snapshot definitivo)
- **Motor:** PostgreSQL 16 (Docker)
- **Zona horaria de referencia:** `America/Argentina/Cordoba` (`UTC-3`)

---

## 1. Alcance y criterios garantizados

- Exportación exclusiva del esquema `analytics` (`dim_tank`, `dim_date`, `fact_measurements`, `fact_refueling`), excluyendo `public`, metadatos de Metabase y credenciales.
- Formato SQL plano (`-Fp`) sin propietarios (`--no-owner`) ni permisos locales (`--no-acl`), generado dentro del contenedor para evitar recodificaciones de terminal.
- Verificación de integridad mediante huella SHA-256 compatible con `sha256sum` en Linux/EC2.
- Restauración atómica (`--single-transaction` + `-v ON_ERROR_STOP=1`) sobre una base limpia sin esquema `public`, comprobando autonomía de Gold.

---

## 2. Procedimiento reproducible (Git Bash)

### A. Exportar esquema `analytics` y calcular SHA-256

```bash
set -e
export MSYS_NO_PATHCONV=1
DB_USER=$(grep -E '^POSTGRES_USER=' .env | cut -d '=' -f2 | tr -d '[:space:]')

TS=$(date +%Y%m%d_%H%M%S)
NAME="smart_fuel_analytics_${TS}.sql"
FILE="exports/${NAME}"

docker compose exec -T postgres pg_dump -U "$DB_USER" -d smart_fuel_db -n analytics -Fp --no-owner --no-acl -f "/tmp/${NAME}"
docker compose cp "postgres:/tmp/${NAME}" "${FILE}"
(cd exports && sha256sum "${NAME}" > "${NAME}.sha256")
```

### B. Verificar integridad y restaurar en base aislada

```bash
REVIEW_DB="smart_fuel_us12_${TS}"
(cd exports && sha256sum -c "${NAME}.sha256")

docker compose exec -T postgres createdb -U "$DB_USER" "$REVIEW_DB"
docker compose cp "${FILE}" "postgres:/tmp/review_${NAME}"
docker compose exec -T postgres psql -X -U "$DB_USER" -d "$REVIEW_DB" -v ON_ERROR_STOP=1 --single-transaction -f "/tmp/review_${NAME}"
```

### C. Auditar autonomía y paridad origen vs. destino

```sql
SELECT 'dim_tank' AS tabla, COUNT(*) AS filas, NULL::numeric AS suma_metrica FROM analytics.dim_tank
UNION ALL
SELECT 'dim_date', COUNT(*), NULL FROM analytics.dim_date
UNION ALL
SELECT 'fact_measurements', COUNT(*), COALESCE(SUM(estimated_consumption_liters), 0) FROM analytics.fact_measurements
UNION ALL
SELECT 'fact_refueling', COUNT(*), COALESCE(SUM(liters_added), 0) FROM analytics.fact_refueling
ORDER BY tabla;
```

---

## 3. Registro del ensayo técnico (estructura US-09)

- **Snapshot de prueba:** `smart_fuel_analytics_20261206_114938.sql` (`7606` bytes, descartado tras validar)
- **SHA-256:** `b5862b61622edfe6bad7e5341acb607e6bbc7305a449fb72111d3c0b32db2bfd`
- **Aislamiento:** `0` objetos de `public`, `0` sentencias `OWNER TO` / `GRANT` / `REVOKE`; `\dt public.*` sin relaciones en destino.
- **Paridad origen / destino:** `dim_tank` (`1`), `dim_date` (`1`), `fact_measurements` (`2` filas, `150.00` L consumo estimado), `fact_refueling` (`1` fila, `1500.00` L añadidos).

---

## 4. Snapshot definitivo (completar al mergear US-11)

- **Archivo:** `exports/smart_fuel_analytics_YYYYMMDD_HHMMSS.sql` (fuera de Git por `.gitignore`)
- **Checksum:** `exports/smart_fuel_analytics_YYYYMMDD_HHMMSS.sql.sha256` (fuera de Git por `.gitignore`)
- **Tamaño (bytes):** _Pendiente ejecución tras US-11_
- **SHA-256:** _Pendiente ejecución tras US-11_
- **Evidencias gráficas en `docs/sprints/US-12/`:** `01-snapshot-checksum.png`, `02-restauracion.png`, `03-comparacion.png`
- **Entrega a US-13 / US-14:** ambos archivos en `exports/` se entregan por canal autorizado para su carga al bucket S3 bajo el prefijo `exports/analytics/` y validación de políticas IAM.
