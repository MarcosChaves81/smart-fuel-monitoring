# US-04 — Modelo de datos transaccional (actualización propuesta)

**Proyecto:** Smart Fuel Monitoring  
**Sprint:** 1
**Base:** `smart_fuel_db` — esquema `public`
**Estado:** propuesta de actualización del diseño por incorporación de estaciones georreferenciadas. Requiere revisión antes del merge.

## 1. Objetivo

Definir el contrato de datos que implementará US-05 y utilizará US-06. Se conservan el modelo de mediciones y las relaciones originales; se agrega una entidad para representar estaciones geográficas. Los datos operativos de combustible serán **sintéticos**.

## 2. Entidades y diccionario de datos

Las cinco tablas deben ser coherentes entre el DER, el SQL y los scripts que insertan datos. `IDENTITY` significa que PostgreSQL genera automáticamente la clave primaria.

### `locations` — Estaciones de servicio (nueva)

| Campo | Tipo | Reglas | Finalidad |
|---|---|---|---|
| `location_id` | INTEGER | PK, IDENTITY | Identificador de la estación |
| `name` | TEXT | NOT NULL, UNIQUE | Nombre de estación |
| `address` | TEXT | opcional | Dirección informativa |
| `latitude` | NUMERIC(9,6) | NOT NULL, CHECK -90 a 90 | Latitud WGS84 |
| `longitude` | NUMERIC(9,6) | NOT NULL, CHECK -180 a 180 | Longitud WGS84 |

### `tanks` — Tanques

| Campo | Tipo | Reglas | Finalidad |
|---|---|---|---|
| `tank_id` | INTEGER | PK, IDENTITY | Identificador del tanque |
| `tank_code` | TEXT | NOT NULL, UNIQUE | Código que identifica el tanque |
| `capacity_liters` | NUMERIC(12,2) | NOT NULL, CHECK > 0 | Capacidad máxima en litros |
| `location_id` | INTEGER | NOT NULL, FK → `locations.location_id` | Estación a la que pertenece |

Se sustituye el campo de texto `location` por una clave foránea. Se adopta `tank_code` del SQL de US-05 en reemplazo de `name`; es una decisión de compatibilidad que debe quedar aprobada por el equipo.

### `sensors` — Sensores

| Campo | Tipo | Reglas | Finalidad |
|---|---|---|---|
| `sensor_id` | INTEGER | PK, IDENTITY | Identificador del sensor |
| `tank_id` | INTEGER | NOT NULL, FK → `tanks.tank_id` | Tanque asociado |
| `sensor_code` | TEXT | NOT NULL, UNIQUE | Código identificador del sensor |
| `sensor_type` | VARCHAR(50) | **NOT NULL, pendiente en SQL US-05** | Tipo de sensor (por ejemplo, `level`) |
| `status` | VARCHAR(20) | opcional, **pendiente en SQL US-05** | Estado del sensor, por ejemplo `active` |

**Decisión:** se conserva `sensor_type` y `status` del diseño original US-04; el SQL recibido de US-05 deberá incorporarlos para ser coherente con este DER. No se agrega validación compleja sobre estados para el MVP.

### `measurements` — Mediciones

| Campo | Tipo | Reglas | Finalidad |
|---|---|---|---|
| `measurement_id` | BIGINT | PK, IDENTITY | Identificador de medición |
| `sensor_id` | INTEGER | NOT NULL, FK → `sensors.sensor_id` | Sensor que midió |
| `measured_at` | TIMESTAMPTZ | NOT NULL, UNIQUE compuesto con `sensor_id` | Fecha y hora |
| `level_liters` | NUMERIC(12,2) | NOT NULL, CHECK >= 0 | Nivel de combustible en litros |

Restricción adicional: `UNIQUE(sensor_id, measured_at)`. Rechaza mediciones del mismo sensor con la misma marca de tiempo; US-10 debe contemplar el rechazo en origen y no prometer conservar esos duplicados en esta tabla.

### `refueling_events` — Reposiciones

| Campo | Tipo | Reglas | Finalidad |
|---|---|---|---|
| `refueling_id` | BIGINT | PK, IDENTITY | Identificador de la reposición |
| `tank_id` | INTEGER | NOT NULL, FK → `tanks.tank_id` | Tanque al que se carga |
| `refueled_at` | TIMESTAMPTZ | NOT NULL, UNIQUE compuesto con `tank_id` | Fecha y hora |
| `liters_added` | NUMERIC(12,2) | NOT NULL, CHECK > 0 | Volumen agregado |

Restricción adicional: `UNIQUE(tank_id, refueled_at)`. Se adoptan los nombres del SQL US-05 (`refueling_id`, `refueled_at`) en lugar de `event_id`, `event_at`, previa aceptación del equipo.

## 3. Relaciones (1:N)

| Entidad padre | Entidad hija | Clave foránea |
|---|---|---|
| `locations` | `tanks` | `tanks.location_id` |
| `tanks` | `sensors` | `sensors.tank_id` |
| `sensors` | `measurements` | `measurements.sensor_id` |
| `tanks` | `refueling_events` | `refueling_events.tank_id` |

Una estación puede albergar muchos tanques. Un tanque puede tener muchos sensores y recibir muchas reposiciones. Un sensor puede producir muchas mediciones.

## 4. Decisiones y límites del MVP

- PostgreSQL almacena la fuente transaccional en `public`; `analytics` se construye luego como datos derivados.
- `level_liters` es el dato original. `level_pct = level_liters / capacity_liters * 100` se calcula después; **no se almacena en el OLTP**.
- La temperatura puede generarse en el simulador, pero el modelo transaccional actual **no tiene campo de temperatura**.
- El `CHECK (level_liters >= 0)` no controla que el nivel no supere la capacidad de un tanque. Esa validación corresponde a la carga/US-10.
- Coordenadas de estaciones: ubicaciones reales si se dispone de fuentes confiables; niveles, consumos y reposiciones **sintéticos**, nunca datos operativos de YPF.
- El mapa de estaciones es una mejora de visualización futura y no bloquea el MVP.

## 5. Cambios respecto de la US-04 original

1. Se agrega la entidad `locations` con `location_id`, nombre, dirección y coordenadas.
2. Se reemplaza el antiguo campo `tanks.location` por la FK `tanks.location_id`.
3. Se adopta `tanks.tank_code` como identificador legible en lugar de `tanks.name`.
4. Se incorpora `sensors.sensor_code` y se **conservan** `sensors.sensor_type` (obligatorio) y `sensors.status` (opcional).
5. Se adoptan `refueling_id` y `refueled_at` de la implementación de US-05.
6. Se reflejan los tipos y restricciones de US-05, incluida la unicidad de mediciones y reposiciones por instante.

## 6. Impacto en las historias

- **US-05:** agregar `sensor_type VARCHAR(50) NOT NULL` y `status VARCHAR(20)` a `CREATE TABLE public.sensors`; asegurar que las pruebas y el README describan la versión final.
- **US-06:** insertar **primero `locations`**, luego `tanks`, `sensors`, `measurements` y `refueling_events`; proporcionar `sensor_type` en cada sensor.
- **US-07/08:** utilizar los nombres efectivos de las columnas y respetar claves foráneas, capacidad y tiempos únicos.
- **US-09/10/18:** utilizar `locations` para agrupar tanques por estación; mantener controles de calidad separados de la fuente.

## 7. Entregables y comprobación de coherencia

- `docs/database/modelo_transaccional.drawio`: diagrama editable.
- `docs/database/modelo_transaccional.png`: imagen de consulta.
- `docs/database/modelo_transaccional.md`: este diccionario y decisiones.

**Estado de US-04:** Modelo transaccional actualizado a cinco entidades. DER y diccionario alineados con las decisiones de diseño acordadas.

**Próximo paso:** Adaptar y probar la migración SQL de US-05 conforme a este modelo. La implementación y sus pruebas se revisarán en el PR correspondiente a US-05.

**Esta actualización es una propuesta preparada para revisión.** No implica que la migración US-05 ni los seeds US-06 ya estén implementados o validados.
