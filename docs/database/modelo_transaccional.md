# US-04 — Modelo transaccional

**Proyecto:** Smart Fuel Monitoring  
**Sprint:** 1  
**Base de datos:** `smart_fuel_db`  
**Esquema:** `public`

## 1. Objetivo

Diseñar el modelo de datos transaccional del sistema de monitoreo de tanques de combustible.

El modelo contiene cuatro tablas: `tanks`, `sensors`, `measurements` y `refueling_events`.

## 2. Diccionario de datos

### Tabla: tanks

Almacena la información de los tanques.

| Campo | Tipo de dato | Descripción |
|---|---|---|
| tank_id | INTEGER | Identificador único del tanque (PK). |
| name | VARCHAR(100) | Nombre del tanque. |
| capacity_liters | NUMERIC(10,2) | Capacidad máxima del tanque, en litros. |
| location | VARCHAR(100) | Ubicación del tanque. |

### Tabla: sensors

Almacena información de los sensores asociados a cada tanque.

| Campo | Tipo de dato | Descripción |
|---|---|---|
| sensor_id | INTEGER | Identificador único del sensor (PK). |
| tank_id | INTEGER | Identificador del tanque al que pertenece (FK). |
| sensor_type | VARCHAR(50) | Tipo de sensor. |
| status | VARCHAR(20) | Estado del sensor. |

### Tabla: measurements

Registra las mediciones obtenidas de los sensores.

| Campo | Tipo de dato | Descripción |
|---|---|---|
| measurement_id | INTEGER | Identificador único de la medición (PK). |
| sensor_id | INTEGER | Identificador del sensor que generó la medición (FK). |
| measured_at | TIMESTAMPTZ | Fecha y hora en que se realizó la medición. |
| level_liters | NUMERIC(10,2) | Nivel de combustible registrado, en litros. |

### Tabla: refueling_events

Registra las reposiciones de combustible realizadas en los tanques.

| Campo | Tipo de dato | Descripción |
|---|---|---|
| event_id | INTEGER | Identificador único del evento (PK). |
| tank_id | INTEGER | Identificador del tanque que recibió combustible (FK). |
| event_at | TIMESTAMPTZ | Fecha y hora de la reposición. |
| liters_added | NUMERIC(10,2) | Cantidad de combustible agregada, en litros. |

## 3. Relaciones entre tablas

- `tanks` (1) → (N) `sensors`: un tanque puede tener varios sensores.
- `sensors` (1) → (N) `measurements`: un sensor puede generar muchas mediciones.
- `tanks` (1) → (N) `refueling_events`: un tanque puede recibir muchas reposiciones.

## 4. Decisiones de diseño

- El sistema utilizará PostgreSQL.
- Las tablas transaccionales estarán dentro del esquema `public`.
- Se almacenará el nivel de combustible en litros (`level_liters`).
- El porcentaje de llenado se calculará posteriormente utilizando la capacidad del tanque.
- El esquema `analytics` se incorporará en una historia posterior.
- Se utilizarán datos ficticios para las pruebas del proyecto.

## 5. Diagrama entidad-relación

El modelo está representado en los siguientes archivos:

- `modelo_transaccional.drawio`: diagrama editable.
- `modelo_transaccional.png`: imagen exportada del diagrama.

## 6. Validación

- [x] Se identificaron las cuatro entidades principales.
- [x] Se definieron los campos de cada entidad.
- [x] Se identificaron las claves primarias y foráneas.
- [x] Se documentaron las tres relaciones de cardinalidad 1:N.
- [x] Se elaboró el diccionario de datos.
- [ ] El modelo fue revisado por otro integrante del equipo.
- [ ] Se verificó la coherencia entre el diagrama y el diccionario.

## 7. Próximo paso

Este diseño servirá como referencia para la US-05, donde se crearán las tablas y las restricciones mediante SQL en PostgreSQL.
