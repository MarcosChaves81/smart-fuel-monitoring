# database/

Esquema de base de datos de **Smart Fuel Monitoring** (PostgreSQL 16).

## Contenido

```
database/
└── migrations/
    └── 001_create_public.sql   # crea las 5 tablas del esquema public
```

## Prerrequisitos

- PostgreSQL 16 (por ejemplo, el contenedor `postgres:16` del `docker-compose.yml`).
- Una **base de datos vacía** (por ejemplo `smart_fuel_lab`).
- Un usuario con permisos DDL sobre esa base (en los ejemplos, `fuel_user`).
- No ejecutar sobre bases de producción.

## Cómo ejecutar la migración

1. Levantar PostgreSQL:

   ```bash
   docker compose up -d
   ```

2. Crear una base limpia:

   ```bash
   docker exec <contenedor_postgres> psql -U fuel_user -d postgres \
     -c "CREATE DATABASE smart_fuel_lab;"
   ```

3. Ejecutar la migración (frena en el primer error):

   ```bash
   docker exec -i <contenedor_postgres> psql -U fuel_user -d smart_fuel_lab \
     -v ON_ERROR_STOP=1 < database/migrations/001_create_public.sql
   ```

   Debe terminar en `COMMIT` sin errores.

## Verificación

Tablas creadas (deben ser 5):

```bash
docker exec <contenedor_postgres> psql -U fuel_user -d smart_fuel_lab -c \
"SELECT table_name FROM information_schema.tables
 WHERE table_schema='public' ORDER BY table_name;"
```

Resultado esperado: `locations`, `measurements`, `refueling_events`, `sensors`, `tanks`.

Claves primarias, foráneas y únicas:

```bash
docker exec <contenedor_postgres> psql -U fuel_user -d smart_fuel_lab -c \
"SELECT table_name, constraint_type, constraint_name
 FROM information_schema.table_constraints
 WHERE table_schema='public'
   AND constraint_type IN ('PRIMARY KEY','FOREIGN KEY','UNIQUE')
 ORDER BY table_name, constraint_type;"
```

## Modelo

El esquema tiene **5 tablas**. `locations` se agregó a pedido del administrador
del proyecto para asociar cada tanque a su sede (estación de servicio) con
coordenadas exactas.

| Tabla | Descripción |
|---|---|
| `locations` | Estaciones de servicio: nombre, dirección opcional, latitud y longitud (WGS84). |
| `tanks` | Tanques de combustible. Cada uno pertenece a una estación (`location_id`). |
| `sensors` | Sensores instalados en un tanque (`tank_id`). |
| `measurements` | Mediciones de nivel (litros) de un sensor en un instante. |
| `refueling_events` | Cargas de combustible (litros agregados) de un tanque en un instante. |

```mermaid
erDiagram
    locations ||--o{ tanks : "tiene"
    tanks ||--o{ sensors : "tiene"
    sensors ||--o{ measurements : "registra"
    tanks ||--o{ refueling_events : "recibe"
```

### Reglas de integridad

- **PK:** cada tabla tiene un identificador autogenerado (`GENERATED ALWAYS AS IDENTITY`).
- **FK:** `tanks.location_id`, `sensors.tank_id`, `measurements.sensor_id` y
  `refueling_events.tank_id` deben apuntar a una fila existente.
- **UNIQUE:** `locations.name`, `tanks.tank_code`, `sensors.sensor_code`,
  `(sensor_id, measured_at)` en `measurements` y `(tank_id, refueled_at)` en
  `refueling_events`.
- **CHECK:** capacidad > 0, nivel >= 0, litros cargados > 0, latitud entre -90 y 90,
  longitud entre -180 y 180.

### Orden de creación

`locations` → `tanks` → `sensors` → `measurements` / `refueling_events`.
Cada tabla se crea después de las que referencia.

## Limitaciones

- **La migración no es idempotente:** está pensada para ejecutarse una sola vez
  sobre una base vacía. Para repetirla, recrear la base:

  ```bash
  docker exec <contenedor_postgres> psql -U fuel_user -d postgres \
    -c "DROP DATABASE IF EXISTS smart_fuel_lab;"
  docker exec <contenedor_postgres> psql -U fuel_user -d postgres \
    -c "CREATE DATABASE smart_fuel_lab;"
  ```

- `measurements.level_liters` no se valida contra `tanks.capacity_liters`: la
  capacidad está en otra tabla y un `CHECK` solo ve su propia fila. Esa validación
  queda para la capa de carga de datos o un trigger.