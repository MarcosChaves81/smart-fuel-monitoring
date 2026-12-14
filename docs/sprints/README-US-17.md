# US-17 — Restaurar Gold desde S3 en EC2

## Snapshot
- Archivo: `smart_fuel_analytics_20261210_121655.sql` (origen: US-12)
- SHA-256: `422a5198fe231b72d74fa77517dc366cbce1e813f97275ab58856562ab747e63`
- Ubicación: `s3://<bucket>/exports/analytics/` (us-east-2)

## Acceso a S3
- Desvío acordado con el equipo por tiempos: usuario IAM `sfm-s3-user` con clave de acceso
  cargada en la EC2 (cuenta de Fran). Política de solo lectura limitada al prefijo
  `exports/analytics/`.
- La clave se elimina al cerrar US-17.

## Procedimiento
1. Descarga del SQL y del checksum con `aws s3 cp` y verificación con `sha256sum -c`.
2. Revisión del SQL (sin `CREATE DATABASE`, 4 tablas) y del estado de la base
   (esquema `analytics` inexistente, rol `metabase_reader` existente).
3. Restauración con `psql -v ON_ERROR_STOP=1 --single-transaction`.
4. `GRANT` de lectura a `metabase_reader` y validaciones.

## Resultados
| Verificación | Resultado |
|---|---|
| SHA-256 coincide | OK |
| Restore sin errores | OK |
| dim_tank / dim_date / fact_measurements / fact_refueling | 152 / 365 / 221.920 / 3.266 |
| Suma de consumo estimado (calidad OK) | 80.269.037,45 L |
| metabase_reader: lectura | OK (221.920 filas) |
| metabase_reader: escritura | `permission denied` |

## Evidencias
`US-17/01-integridad.png`, `02-verificacion.png`, `03-solo-lectura.png`