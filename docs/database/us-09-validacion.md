# Validacion US-09 - Modelo analitico (Gold)

- Rama: feature/us-09-modelo-gold
- Base de prueba: smart_fuel_us09 (aislada y recreada limpia, sin modificar `public`)
- Scripts ejecutados: `database/migrations/001_create_public.sql`, `database/schemas/02_create_analytics_tables.sql`, `tests/us09_structure.sql`, `tests/us09_rollback.sql`
- Estado: Validado en PostgreSQL 16 (Docker) tras ajustes de contrato

## Resultados verificados
- **Esquema y tablas:** 9 tablas en total (5 en `public` y 4 en `analytics`: `dim_tank`, `dim_date`, `fact_measurements`, `fact_refueling`) con 27 columnas en `analytics` (sin `fuel_type` y con ubicacion obligatoria `NOT NULL` en `dim_tank`).
- **Contrato y convenciones:** metricas alineadas (`estimated_consumption_liters`, `refill_detected`, `quality_flag`), convencion `day_of_week` bajo `EXTRACT(DOW)` (`0` domingo a `6` sabado) y marcas de tiempo con desplazamiento explicitado (`-03:00`).
- **Autonomia e integridad:** 19 restricciones internas (`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`) y **0 claves foraneas** apuntando fuera de `analytics`.
- **Prueba transaccional (`ROLLBACK`):** insercion demo y `JOIN` exitosos; rechazo verificado de FK invalida (`OK: FK rechazada`) y `level_pct = 110` (`OK: CHECK rechazado`); 0 filas residuales en las 4 tablas tras `ROLLBACK`.

## Evidencias adjuntas
- `docs/sprints/US-09/01-estructura-analytics.png`
- `docs/sprints/US-09/02-relaciones-analytics.png`
- `docs/sprints/US-09/03-prueba-rollback.png`
