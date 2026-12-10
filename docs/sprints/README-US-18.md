# US-18 — Construir dashboard analítico en Metabase

## Objetivo

Construir un dashboard que permita visualizar los niveles de combustible, el consumo estimado, las reposiciones y las advertencias del proyecto Smart Fuel Monitoring utilizando el esquema analytics (Gold).

## 1. Configuración del entorno

Se incorporó Metabase al archivo docker-compose.yml, conservando los servicios existentes de PostgreSQL y pgAdmin.

Tecnologías utilizadas:

- PostgreSQL 16.
- pgAdmin 4.
- Metabase v0.65.7.4.
- Docker Compose.

## 2. Preparación de PostgreSQL

Iniciar los servicios existentes:

```powershell
docker compose up -d postgres pgadmin
```

Conectarse a PostgreSQL:

```powershell
docker compose exec postgres psql -U fuel_user -d postgres
```

Crear el usuario de aplicación y asignarle una contraseña:

```sql
CREATE ROLE metabase_app_user LOGIN;
\password metabase_app_user
```

Crear la base de aplicación:

```sql
CREATE DATABASE metabase_app
    OWNER metabase_app_user;
```

Crear el usuario destinado a consultar Gold:

```sql
CREATE ROLE metabase_reader LOGIN;
\password metabase_reader
```

Salir de PostgreSQL:

```sql
\q
```

Los usuarios y las bases deben crearse únicamente si todavía no existen.

## 3. Variables de entorno

Completar las variables de Metabase en el archivo .env utilizando como referencia .env.example.

La contraseña MB_DB_PASS debe coincidir con la asignada a metabase_app_user.

Las credenciales reales no deben incorporarse al repositorio.

## 4. Inicio de Metabase

```powershell
docker compose config --quiet
docker compose up -d metabase
docker compose ps
```

Acceder desde el navegador a:

http://localhost:3000

Completar la configuración inicial de Metabase.

## 5. Verificaciones realizadas

- Funcionamiento simultáneo de PostgreSQL, pgAdmin y Metabase.
- Creación de 204 tablas internas en metabase_app.
- Protección de las credenciales mediante .gitignore.
- Verificación preliminar de los permisos de metabase_reader sobre las cinco tablas transaccionales de smart_fuel_sprint1_test.
- Persistencia de la configuración después de reiniciar Metabase.
- Fijación de la versión de Metabase para garantizar la compatibilidad entre local y AWS.

## 6. Evidencias

| Evidencia | Descripción |
|---|---|
| [01-contenedores-activos.png](US-18/01-contenedores-activos.png) | Servicios activos. |
| [02-base-aplicacion.png](US-18/02-base-aplicacion.png) | Tablas internas de Metabase. |
| [03-metabase-inicializado.png](US-18/03-metabase-inicializado.png) | Inicialización correcta. |
| [04-metabase-configurado.png](US-18/04-metabase-configurado.png) | Configuración inicial completada. |
| [05-verificacion-permisos-silver.png](US-18/05-verificacion-permisos-silver.png) | Verificación preliminar de seguridad. |
| [06-persistencia-metabase.png](US-18/06-persistencia-metabase.png) | Persistencia después del reinicio. |


## 7. Dashboard definitivo

Nombre: Smart Fuel Monitoring.

Base de datos local: smart_fuel_us08_review.
Esquema: analytics.
Usuario de consulta: metabase_reader (solo lectura).

El dashboard se organiza en tres secciones:

- Panorama general de la red.
- Analisis historico interactivo.
- Calidad y confiabilidad de los datos.

Incluye indicadores, mapa geografico, estado operativo
por estacion y tanque, consumo estimado y reposiciones.

## 8. Indicadores validados

| Indicador | Resultado |
|---|---:|
| Estaciones | 38 |
| Tanques | 152 |
| Mediciones | 221920 |
| Reposiciones | 3266 |
| Dias de historico | 365 |
| Stock conocido (L) | 3006534.21 |
| Ocupacion ponderada | 56.5% |
| Tanques criticos | 0 |
| Tanques sin datos validos | 0 |
| Consumo estimado acumulado (L) | 80269037.45 |

Ultima medicion: 30/11/2026 - 18:00 (hora argentina).

## 9. Reglas de negocio

- Stock: ultima medicion valida de cada tanque.
- Ocupacion: stock dividido por capacidad conocida.
- Critico: nivel inferior al 20%.
- Intermedio: nivel entre 20% y menos de 80%.
- Cargado: nivel igual o superior al 80%.
- Sin datos: ausencia de mediciones validas.
- READING_CONFLICT se excluye del calculo de stock.
- El consumo solamente utiliza intervalos con flag OK.

Los filtros de estacion y tanque afectan el detalle
operativo y el analisis historico.
El filtro de periodo afecta solo el analisis historico.

## 10. Pruebas realizadas

| Prueba | Resultado |
|---|---|
| Integracion con Gold | OK |
| Indicadores contrastados mediante SQL | OK |
| Permisos de solo lectura | OK |
| Filtros interactivos | OK |
| Independencia del panorama general | OK |
| Persistencia tras reiniciar Metabase | OK |
| Integracion incremental | OK |
| Generacion del respaldo | OK |

## 11. Validacion incremental

Prueba realizada sobre la base independiente
smart_fuel_us18_incremental.

Se incorporo una nueva medicion sintetica y se ejecutaron
los procesos existentes de US-10, US-08 y US-11.

| Indicador | Antes | Despues |
|---|---:|---:|
| Mediciones | 221920 | 221921 |
| Dias | 365 | 366 |
| Stock (L) | 3006534.21 | 3006234.21 |
| Consumo (L) | 80269037.45 | 80269337.45 |

Metabase reflejo correctamente el nuevo stock y la fecha
de la ultima medicion al consultar la base de prueba.

El historico original no fue modificado.

## 12. Respaldo y despliegue

Se genero un respaldo de metabase_app mediante pg_dump
en formato CUSTOM.

El archivo se conserva fuera del repositorio porque
puede contener informacion sensible.

Para el despliegue en EC2:

- Utilizar la misma version de Metabase.
- Restaurar Gold y la base de aplicacion por separado.
- Configurar los usuarios y credenciales.
- Adaptar la conexion de Metabase a Gold.
- Verificar el funcionamiento del dashboard.

La restauracion efectiva queda pendiente del Sprint 4.

## 13. Alcance y limitaciones

Proyecto exclusivamente academico con datos sinteticos.
No representa informacion operativa real de YPF.

La actualizacion se realiza por lotes, no mediante streaming.
La fecha visible corresponde a la ultima medicion registrada,
no al momento de ejecucion de la transformacion.

El dashboard muestra el volumen de las reposiciones.
La cantidad de eventos se verifico mediante SQL.

## Estado

Implementacion local y pruebas funcionales completadas
el 10/12/2026.

Pendiente de revision y merge a develop.

## Evidencias finales de integracion

| Evidencia | Descripcion |
|---|---|
| [10-validacion-indicadores-gold.png](US-18/10-validacion-indicadores-gold.png) | Indicadores contrastados con PostgreSQL. |
| [11-persistencia-dashboard.png](US-18/11-persistencia-dashboard.png) | Dashboard conservado tras el reinicio. |
| [13-actualizacion-metabase.png](US-18/13-actualizacion-metabase.png) | Actualizacion incremental reflejada en Metabase. |
