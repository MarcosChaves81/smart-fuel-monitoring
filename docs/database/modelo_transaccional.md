# US-04 — Diseño del modelo de datos transaccional

**Proyecto:** Smart Fuel Monitoring  
**Sprint:** 1 — Entorno y Base de Datos  
**Historia de usuario:** US-04  
**Base de datos:** `smart_fuel_db`  
**Esquema:** `public`  
**Estado:** Diseño realizado, pendiente de validación final del equipo.

---

## 1. Objetivo

Diseñar el modelo de datos transaccional del sistema Smart Fuel Monitoring, que permitirá registrar información sobre tanques de combustible, sensores, mediciones y eventos de reposición.

El objetivo de esta historia es definir la estructura de la base de datos antes de implementarla en PostgreSQL.

El modelo contiene cuatro entidades:

1. `tanks`: tanques de combustible.
2. `sensors`: sensores asociados a los tanques.
3. `measurements`: mediciones realizadas por los sensores.
4. `refueling_events`: eventos de reposición de combustible.

Las tablas se implementarán posteriormente mediante SQL en la US-05.

---

## 2. Diccionario de datos

### 2.1. Tabla `tanks`

Almacena la información principal de los tanques de combustible que serán monitoreados.

| Campo | Tipo de dato propuesto | Descripción |
|---|---|---|
| `tank_id` | INTEGER | Identificador único del tanque. Clave primaria (PK). |
| `name` | VARCHAR(100) | Nombre del tanque. |
| `capacity_liters` | NUMERIC(10,2) | Capacidad máxima del tanque, expresada en litros. |
| `location` | VARCHAR(100) | Ubicación del tanque. |

**Ejemplo:** un tanque llamado "Tanque 1", ubicado en "Estación A", con capacidad de 10.000 litros.

### 2.2. Tabla `sensors`

Registra los sensores asociados a los tanques.

| Campo | Tipo de dato propuesto | Descripción |
|---|---|---|
| `sensor_id` | INTEGER | Identificador único del sensor. Clave primaria (PK). |
| `tank_id` | INTEGER | Identificador del tanque al que pertenece. Clave foránea (FK). |
| `sensor_type` | VARCHAR(50) | Tipo de sensor utilizado. |
| `status` | VARCHAR(20) | Estado del sensor. |

**Ejemplo:** el sensor 1 pertenece al tanque 1, mide el nivel de combustible y se encuentra activo.

### 2.3. Tabla `measurements`

Almacena las mediciones registradas por los sensores.

| Campo | Tipo de dato propuesto | Descripción |
|---|---|---|
| `measurement_id` | INTEGER | Identificador único de la medición. Clave primaria (PK). |
| `sensor_id` | INTEGER | Identificador del sensor que realizó la medición. Clave foránea (FK). |
| `measured_at` | TIMESTAMPTZ | Fecha y hora en que se realizó la medición, con información de zona horaria. |
| `level_liters` | NUMERIC(10,2) | Cantidad de combustible registrada, expresada en litros. |

**Ejemplo:** el sensor 1 registra una medición de 7.500 litros el 24 de noviembre de 2026 a las 10:00.

### 2.4. Tabla `refueling_events`

Registra los eventos de reposición de combustible realizados en los tanques.

| Campo | Tipo de dato propuesto | Descripción |
|---|---|---|
| `event_id` | INTEGER | Identificador único del evento de reposición. Clave primaria (PK). |
| `tank_id` | INTEGER | Identificador del tanque que recibió combustible. Clave foránea (FK). |
| `event_at` | TIMESTAMPTZ | Fecha y hora en que ocurrió la reposición. |
| `liters_added` | NUMERIC(10,2) | Cantidad de combustible agregada, expresada en litros. |

**Ejemplo:** el tanque 1 recibe una reposición de 2.000 litros.

---

## 3. Relaciones entre las entidades

El modelo contiene tres relaciones principales.

### 3.1. Relación entre `tanks` y `sensors`

**Cardinalidad:** uno a muchos (1:N).

Un tanque puede tener varios sensores asociados, pero cada sensor pertenece a un único tanque.

- Clave primaria: `tanks.tank_id`
- Clave foránea: `sensors.tank_id`

### 3.2. Relación entre `sensors` y `measurements`

**Cardinalidad:** uno a muchos (1:N).

Un sensor puede generar muchas mediciones a lo largo del tiempo, pero cada medición corresponde a un único sensor.

- Clave primaria: `sensors.sensor_id`
- Clave foránea: `measurements.sensor_id`

### 3.3. Relación entre `tanks` y `refueling_events`

**Cardinalidad:** uno a muchos (1:N).

Un tanque puede recibir múltiples reposiciones de combustible, pero cada evento de reposición corresponde a un único tanque.

- Clave primaria: `tanks.tank_id`
- Clave foránea: `refueling_events.tank_id`

### Resumen de relaciones

| Tabla origen | Cardinalidad | Tabla relacionada | Clave foránea |
|---|---|---|---|
| `tanks` | 1:N | `sensors` | `sensors.tank_id` |
| `sensors` | 1:N | `measurements` | `measurements.sensor_id` |
| `tanks` | 1:N | `refueling_events` | `refueling_events.tank_id` |

---

## 4. Decisiones de diseño

Se acordaron las siguientes decisiones para mantener un modelo sencillo, comprensible y adecuado al alcance del proyecto.

### 4.1. Base de datos

Se utilizará PostgreSQL como sistema gestor de bases de datos.

La base de datos tendrá el nombre `smart_fuel_db`.

### 4.2. Separación de esquemas

Las tablas transaccionales estarán almacenadas en el esquema `public`.

En una etapa posterior se incorporará el esquema `analytics`, destinado al almacenamiento de métricas y datos preparados para análisis.

Ambos esquemas pertenecerán a la misma base de datos PostgreSQL.

### 4.3. Almacenamiento del nivel de combustible

La tabla `measurements` almacenará el nivel de combustible en litros mediante el campo `level_liters`.

El porcentaje de llenado se calculará posteriormente a partir de la capacidad del tanque.

**Fórmula:**

`Porcentaje de llenado = (nivel actual en litros / capacidad del tanque) × 100`

Por ejemplo, un tanque con capacidad de 10.000 litros y una medición de 7.500 litros tiene un nivel de llenado del 75 %.

### 4.4. Datos simulados

Durante el proyecto se utilizarán datos sintéticos para representar el comportamiento de los sensores y las reposiciones de combustible.

No se utilizarán datos operativos reales de YPF.

### 4.5. Alcance del Sprint 1

En la US-04 se realiza únicamente el diseño del modelo.

La creación de tablas, claves y restricciones mediante SQL corresponde a la US-05.

El simulador Python, el proceso ETL y las tablas analíticas se desarrollarán en historias posteriores.

---

## 5. Restricciones principales del modelo

Las restricciones permiten conservar la integridad de los datos y evitar registros inconsistentes.

En esta historia se documentan las restricciones propuestas. Su implementación mediante SQL se realizará en la US-05.

### 5.1. Restricciones de `tanks`

| Campo | Restricción propuesta | Justificación |
|---|---|---|
| `tank_id` | PRIMARY KEY | Cada tanque debe tener un identificador único. |
| `name` | NOT NULL | Todo tanque debe tener un nombre. |
| `capacity_liters` | NOT NULL | La capacidad es necesaria para calcular métricas. |
| `capacity_liters` | CHECK mayor que 0 | Un tanque debe tener capacidad positiva. |

### 5.2. Restricciones de `sensors`

| Campo | Restricción propuesta | Justificación |
|---|---|---|
| `sensor_id` | PRIMARY KEY | Cada sensor debe tener un identificador único. |
| `tank_id` | NOT NULL | Todo sensor debe estar asociado a un tanque. |
| `tank_id` | FOREIGN KEY | El tanque asociado debe existir en `tanks`. |
| `sensor_type` | NOT NULL | Es necesario identificar qué tipo de sensor realiza las mediciones. |

### 5.3. Restricciones de `measurements`

| Campo | Restricción propuesta | Justificación |
|---|---|---|
| `measurement_id` | PRIMARY KEY | Cada medición debe tener un identificador único. |
| `sensor_id` | NOT NULL | Toda medición debe identificar el sensor de origen. |
| `sensor_id` | FOREIGN KEY | El sensor debe existir en `sensors`. |
| `measured_at` | NOT NULL | Toda medición necesita una fecha y hora. |
| `level_liters` | NOT NULL | El nivel de combustible es el dato principal de la medición. |
| `level_liters` | CHECK mayor o igual que 0 | No se admiten niveles negativos. |

### 5.4. Restricciones de `refueling_events`

| Campo | Restricción propuesta | Justificación |
|---|---|---|
| `event_id` | PRIMARY KEY | Cada reposición debe tener un identificador único. |
| `tank_id` | NOT NULL | Toda reposición debe corresponder a un tanque. |
| `tank_id` | FOREIGN KEY | El tanque debe existir en `tanks`. |
| `event_at` | NOT NULL | Es necesario conocer cuándo ocurrió la reposición. |
| `liters_added` | NOT NULL | Toda reposición debe registrar la cantidad agregada. |
| `liters_added` | CHECK mayor que 0 | Una reposición debe incorporar una cantidad positiva de combustible. |

### 5.5. Validaciones futuras

En etapas posteriores se podrán incorporar controles adicionales, como detectar mediciones superiores a la capacidad del tanque, registros duplicados o variaciones inusuales del nivel de combustible.

Estos controles pertenecen a las historias de calidad de datos y procesamiento, por lo que no se implementarán en la US-04.

---

## 6. Diagrama entidad-relación

El modelo transaccional se encuentra representado mediante un diagrama entidad-relación elaborado en diagrams.net.

Los archivos se almacenan en `docs/database/`:

- `modelo_transaccional.drawio`: diagrama editable.
- `modelo_transaccional.png`: imagen exportada del diagrama.
- `modelo_transaccional.md`: diccionario de datos y documentación del diseño.

El diagrama muestra las cuatro entidades, sus campos, claves primarias, claves foráneas y las relaciones de cardinalidad 1:N.

---

## 7. Criterios de aceptación de la US-04

Los siguientes criterios corresponden a la historia de usuario definida para el Sprint 1.

- [x] Quedan definidos los campos iniciales de las cuatro entidades.
- [x] Se identifican las claves primarias.
- [x] Se identifican las claves foráneas.
- [x] Se documentan las relaciones y cardinalidades.
- [x] Se registran las restricciones principales del modelo.
- [ ] El modelo es revisado y validado por el equipo.
- [x] El diagrama y el diccionario de datos quedan guardados en `docs/database/`.

**Nota:** los criterios marcados representan el trabajo realizado y documentado. La revisión final debe confirmar que los archivos del repositorio coinciden con este documento.

---

## 8. Validación del equipo

Antes de cerrar la US-04, otro integrante del equipo deberá revisar:

- Que las cuatro tablas estén correctamente representadas.
- Que los campos del diagrama coincidan con el diccionario de datos.
- Que las claves primarias y foráneas sean correctas.
- Que las tres relaciones 1:N estén correctamente dibujadas.
- Que las restricciones principales sean coherentes con los datos que almacenará cada tabla.
- Que los archivos estén disponibles en el repositorio.

Las observaciones o correcciones deberán registrarse antes de aprobar el Pull Request.

---

## 9. Resultado de la historia

La US-04 entrega el diseño documentado de la base de datos transaccional de Smart Fuel Monitoring.

Este diseño servirá como referencia para la **US-05 — Implementar el modelo de datos en PostgreSQL**, donde se crearán las tablas y sus restricciones mediante SQL.

**Estado final:** pendiente de revisión cruzada, aprobación e integración a `develop`.
