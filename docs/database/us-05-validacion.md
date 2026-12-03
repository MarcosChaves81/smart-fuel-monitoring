# Validacion US-05 - Tablas y relaciones

- Rama: feature/us-05-tablas-relaciones
- Script migracion: database/migrations/001_create_public.sql
- Base de prueba: smart_fuel_us05_juan (sin modificar smart_fuel_db)

## Cambios aplicados en el script
- Tablas creadas: locations, tanks, sensors, measurements, refueling_events.
- Claves primarias ajustadas a SERIAL PRIMARY KEY en las 5 tablas.
- Columnas agregadas en public.sensors: sensor_type VARCHAR(50) NOT NULL y status VARCHAR(20).

## Pruebas realizadas
- Creacion de base limpia smart_fuel_us05_juan y ejecucion con ON_ERROR_STOP=1 y COMMIT.
- Verificacion de tablas (\dt public.*) y estructura de public.sensors (\d public.sensors).
- Pruebas de insercion y restricciones (PK, FK, UNIQUE, CHECK, NOT NULL) ejecutadas con ROLLBACK para no dejar datos de prueba.

## Observaciones para revision / PR
- Coordinar y documentar el tipo de clave primaria frente a US-04 antes del merge a develop.
- Adjuntar en el Pull Request las salidas de catalogo, pruebas negativas con SQLSTATE y capturas correspondientes.
