# database

Esquema de base de datos de Smart Fuel Monitoring (PostgreSQL 16).

## Estructura

database/
├── migrations/
│   └── 001_create_public.sql
└── README.md

## Prerrequisitos

- PostgreSQL 16 (contenedor postgres:16 de docker-compose.yml con .env configurado).
- Base de datos vacía para pruebas de laboratorio (por ejemplo, smart_fuel_us05_juan).
- Usuario con permisos DDL sobre la base de laboratorio.
- No ejecutar sobre bases de producción ni reutilizar smart_fuel_db para repetir migraciones.

## Ejecución en PowerShell sobre una base nueva

docker compose up -d
docker compose ps

$db = "smart_fuel_us05_juan"
docker compose exec -T postgres psql -U fuel_user -d postgres -c "CREATE DATABASE $db;"

docker cp .\database\migrations\001_create_public.sql postgres:/tmp/us05.sql
docker compose exec -T postgres psql -U fuel_user -d $db -v ON_ERROR_STOP=1 -f /tmp/us05.sql

## Verificación

$db = "smart_fuel_us05_juan"
docker compose exec -T postgres psql -U fuel_user -d $db -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;"
docker compose exec -T postgres psql -U fuel_user -d $db -c "\d public.sensors"

## Modelo y campos

- locations: estaciones georreferenciadas (location_id, name, address, latitude, longitude).
- tanks: tanques por estación (tank_id, tank_code, capacity_liters, location_id).
- sensors: sensores por tanque (sensor_id, tank_id, sensor_code, sensor_type VARCHAR(50) NOT NULL, status VARCHAR(20)).
- measurements: mediciones por sensor (measurement_id, sensor_id, measured_at, level_liters) con UNIQUE (sensor_id, measured_at).
- refueling_events: cargas de combustible por tanque (refueling_id, tank_id, refueled_at, liters_added) con UNIQUE (tank_id, refueled_at).

## Claves primarias, integridad y orden

- Las 5 tablas usan SERIAL PRIMARY KEY. En measurement_id y refueling_id esto pasa de BIGINT a INTEGER respecto al borrador previo; coordinar este cambio con US-04 antes del merge final.
- Restricciones activas: FOREIGN KEY, UNIQUE, NOT NULL y CHECK.
- Orden de creación y carga: locations -> tanks -> sensors -> measurements y refueling_events.

## Limitaciones

- La migración no es idempotente: se ejecuta una vez sobre una base vacía, sin borrar datos. Para otra prueba limpia, crear una base con otro nombre.
- CHECK (level_liters >= 0) no valida contra tanks.capacity_liters; ese control corresponde a carga/calidad o triggers posteriores.
