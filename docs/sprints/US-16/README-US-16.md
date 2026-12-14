# US-16 · Desplegar servicios con Docker en EC2

**Proyecto:** Smart Fuel Monitoring · Sprint 4
**Responsable:** Milton N. Rodriguez
**Rama:** `feature/us-16-implementacion`
**Fecha:** 14/12/2026

## Objetivo

Levantar en una instancia EC2 los servicios del proyecto con Docker Compose, reutilizando el Compose que ya funciona en local. Quedan listos PostgreSQL y pgAdmin. Metabase queda preparado pero sin arrancar hasta la US-19.

## Entorno de despliegue

| Dato | Valor |
|---|---|
| Plataforma | AWS EC2 (Free Tier), instancia compartida del grupo |
| IP pública | `18.191.200.120` |
| Sistema operativo | Ubuntu |
| Memoria | ~2 GiB, sin swap |
| Disco | 19 GB (15 GB libres al momento del despliegue) |
| Commit desplegado (SHA) | `e21dd7b391ba698ecfa618727a31cf995113f06c` |
| Carpeta en la instancia | `~/smart-fuel-monitoring` |

## Servicios

| Servicio | Imagen | Estado | Puerto en el host |
|---|---|---|---|
| `postgres` | `postgres:16` | Activo y saludable | `127.0.0.1:5434` → 5432 |
| `pgadmin` | `dpage/pgadmin4:latest` | Activo | `127.0.0.1:5051` → 80 |
| `metabase` | `metabase/metabase:v0.65.7.4` | Imagen descargada, **sin arrancar** | `127.0.0.1:3000` → 3000 |

Los tres puertos quedan publicados solo en `127.0.0.1`, por lo que no son accesibles desde Internet. Para entrar a pgAdmin se usa un túnel SSH:

```bash
ssh -i ~/.ssh/CLAVE.pem -L 5051:127.0.0.1:5051 ubuntu@IP_EC2
# luego abrir http://localhost:5051
```

## Bases de datos y roles

| Base | Dueño | Función |
|---|---|---|
| `smart_fuel_db` | `fuel_user` | Guarda la capa Gold. Esquema `analytics` sin objetos todavía |
| `metabase_app` | `metabase_app_user` | Base de aplicación de Metabase (preguntas, usuarios, dashboard). Vacía hasta la US-19 |

Roles creados:

- `fuel_user`: usuario principal (se crea con `POSTGRES_USER`).
- `metabase_app_user`: usuario de la base de aplicación de Metabase.
- `metabase_reader`: usuario de lectura para la conexión de Metabase a Gold.

Las contraseñas no se publican. Están en el `.env` de la instancia (`chmod 600`, fuera de Git) y se comparten por privado cuando hace falta.

## Cambios respecto del Compose local

- Los puertos de PostgreSQL y pgAdmin pasaron a `127.0.0.1:` para no exponerlos públicamente (Metabase ya estaba así).
- Se conservaron servicios, redes y volúmenes (`postgres_data`, `pgadmin_data`).
- PostgreSQL y Metabase usan imágenes con versión fija. pgAdmin queda en `latest` y se puede fijar a la versión probada en local.

## Verificación

```bash
sudo docker compose config --quiet
sudo docker compose pull postgres pgadmin metabase
sudo docker compose up -d postgres pgadmin
sudo docker compose ps
sudo docker compose exec -T postgres pg_isready -U fuel_user
sudo docker stats --no-stream
free -h; df -h /
```

- [x] Compose válido (`config --quiet` sin errores).
- [x] Imágenes descargadas.
- [x] PostgreSQL saludable (`pg_isready`: accepting connections).
- [x] Roles `metabase_app_user` y `metabase_reader` creados.
- [x] Base `metabase_app` creada y vacía.
- [x] Volúmenes persistentes (`postgres_data`, `pgadmin_data`).
- [x] Memoria libre luego de levantar los servicios: ~1,1 GiB.
- [ ] pgAdmin comprobado por túnel SSH (marcar cuando se pruebe).

## Estado al cierre

- PostgreSQL y pgAdmin activos.
- Metabase **sin arrancar** a propósito: `metabase_app` debe quedar vacía hasta restaurar su base en la US-19.
- Entorno listo para la US-17 y la US-19.

## Precauciones

- No se usó `docker compose down -v`, porque elimina los volúmenes.
- No se publicaron claves, `.env`, backups ni archivos temporales.
- Con ~2 GiB de RAM la memoria es ajustada. Se puede detener pgAdmin con `sudo docker compose stop pgadmin` cuando no se use. Al arrancar Metabase conviene revisar memoria, logs y salud (`JAVA_OPTS=-Xmx1g` es una configuración inicial posible, no una garantía).

## Evidencia

- SHA desplegado: `e21dd7b391ba698ecfa618727a31cf995113f06c`
- Captura de `docker compose ps`: *(adjuntar imagen)*

## Para la defensa

Reutilicé la infraestructura local y preparé los servicios para recuperar los datos y el dashboard en AWS.
