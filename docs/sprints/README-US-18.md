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

## 7. Actividades pendientes

- Asignar y verificar los permisos de lectura sobre analytics.
- Conectar Metabase con smart_fuel_db.
- Construir las consultas SQL y visualizaciones.
- Configurar los indicadores y filtros.
- Validar la integración con Gold.
- Completar las pruebas y la documentación.

## Estado

En desarrollo. Configuración inicial de Metabase completada.

La integración definitiva depende de las US-09 y US-11.