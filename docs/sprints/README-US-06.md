
# US-06 — Inserción de datos de prueba

## 1. Objetivo

Cargar datos sintéticos en la base de datos transaccional
para comprobar las relaciones entre las tablas y preparar
las siguientes etapas del proyecto.

Modelo de referencia: `docs/database/`.

## 2. Carga de datos

### Requisitos previos

- PostgreSQL en funcionamiento.
- Migración US-05 ejecutada correctamente.
- Tablas vacías y secuencias SERIAL iniciadas en 1.

### Archivo SQL

`database/seeds/01_seed_test_data.sql`

Ejecutar el archivo SQL mediante pgAdmin o psql sobre una base de prueba vacía, después de ejecutar la migración US-05.

El script utiliza una transacción (BEGIN y COMMIT)
para evitar cargas parciales en caso de error.

Los datos son sintéticos.

## 3. Validaciones

### Cantidad de registros

```sql
SELECT 'tanks' AS tabla, COUNT(*) FROM public.tanks
UNION ALL SELECT 'locations', COUNT(*) FROM public.locations
UNION ALL SELECT 'sensors', COUNT(*) FROM public.sensors
UNION ALL SELECT 'measurements', COUNT(*) FROM public.measurements
UNION ALL SELECT 'refueling_events', COUNT(*) FROM public.refueling_events;
```

Resultados esperados:

| Tabla | Registros |
|---|---:|
| tanks | 3 |
| locations | 2 |
| sensors | 3 |
| measurements | 15 |
| refueling_events | 3 |

![Resultado de los conteos en pgAdmin](Capturas-evidencias-US-06/Datos_tablas.png)

### Seguimiento de mediciones por tanque

```sql
SELECT t.tank_code, s.sensor_code,
       m.measured_at, m.level_liters
FROM public.measurements m
JOIN public.sensors s ON m.sensor_id = s.sensor_id
JOIN public.tanks t ON s.tank_id = t.tank_id
ORDER BY t.tank_code, m.measured_at;
```

![Seguimiento de mediciones por tanque](Capturas-evidencias-US-06/Seguimiento_medicion.png)

## 4. Limpiar los datos de prueba

Advertencia: este procedimiento elimina todos los registros
de las cinco tablas. Utilizar únicamente en una base
de datos de prueba.

```sql
TRUNCATE public.refueling_events,
         public.measurements,
         public.sensors,
         public.tanks,
         public.locations
RESTART IDENTITY;
```

Este comando permite volver a ejecutar el script de prueba con las secuencias SERIAL reiniciadas.

## 5. Limitaciones y propuestas de mejora

Durante el desarrollo, Matías identificó que una restricción
CHECK convencional no permite comparar directamente
el nivel de combustible con la capacidad de otra tabla.

Como alternativa técnica, propuso utilizar un trigger
para validar la capacidad del tanque.

Esta propuesta no se implementa en la US-06, ya que
el control de capacidad excedida se abordará en la
US-10, correspondiente a calidad de datos.

También queda pendiente evaluar:

- Cambios en la capacidad de tanques con mediciones históricas.
- Validación de los litros agregados durante una reposición.

## 6. Autoría

Desarrollo original: Matías.

Revisión: separación del código SQL ejecutable,
organización de la documentación y verificación de
compatibilidad con la migración US-05.
