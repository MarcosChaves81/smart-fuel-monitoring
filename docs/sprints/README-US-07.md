# US-07 - Fuente Bronze

## Entrega y acceso
- **Version y fecha:** v1.0 - 2026-12-04
- **Distribucion:** Paquete bronze_dataset_corrientes_us07.zip (5 CSV) por canal privado del equipo; originales en datasets/bronze/ ignorados via datasets/bronze/*.csv.
- **Responsables:** Fran (organizacion y documentacion), Juan (exploracion y conteos), Matias (revision de contrato y PR).
- **Ubicaciones:** Reales, filtradas de Resolucion S.E. N 1102/2004 (YPF, Corrientes, 38 estaciones, numeric(9,6)).
- **Datos operativos:** Sinteticos de simulacion (no son datos reales de YPF).

## Bronze en arquitectura medallon
Conserva los CSV originales sin modificar para trazabilidad y reingesta hacia Silver/transaccional (US-08/US-10) y Gold (US-09/US-11).

## Contrato y cobertura
- **locations.csv:** location_id, name, address, latitude, longitude (38 filas).
- **tanks.csv:** tank_id, tank_code, capacity_liters, location_id (152 filas, 4 por estacion).
- **sensors.csv:** sensor_id, tank_id, sensor_code, sensor_type, status (152 filas, 1 por tanque).
- **measurements.csv:** sensor_id, measured_at, level_liters (221.920 filas: 152 sensores x 1.460 lecturas cada 6h del 2025-12-01 00:00:00 al 2026-11-30 18:00:00).
- **refueling_events.csv:** tank_id, refueled_at, liters_added (3.266 filas de reposiciones).

## Validacion y entrega
- **Cobertura:** 1.460 lecturas por sensor en intervalos de 6 horas, sin claves huerfanas.
- **Compatibilidad:** Coordenadas en rango (-90..90 y -180..180) y name unico. Nota: 38 estaciones reales en Corrientes (221.920 mediciones) vs. referencia inicial de 36 estaciones (210.240).
- **Siguiente paso:** Coordinar carga en PostgreSQL para US-08.
