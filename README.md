# ⛽ Smart Fuel Monitoring — Data Engineering & Cloud MVP

Sistema de monitoreo de tanques de combustible desarrollado como proyecto grupal del **Bootcamp Data & Cloud (Devlights 5.0)**.

El proyecto implementa un flujo completo de datos de punta a punta: generación de mediciones sintéticas en Python, almacenamiento transaccional en PostgreSQL (`public`), transformación analítica mediante ETL (`analytics`), resguardo de snapshots en **Amazon S3** y despliegue en **Amazon EC2** con visualización operativa en **Metabase**.

---

## 🏗️ Arquitectura del Flujo de Datos

```text
[Simulador Python] ──► [PostgreSQL: public (OLTP)] ──► [ETL Python] ──► [PostgreSQL: analytics (OLAP)]
                                                                               │
                                                                          pg_dump (.sql)
                                                                               ▼
                               [Metabase BI] ◄── [PostgreSQL en EC2] ◄── [Amazon S3]
```

* **Esquema `public` (OLTP):** Tablas normalizadas (`tanks`, `sensors`, `measurements`, `refueling_events`) optimizadas para el registro operativo e integridad de datos.
* **Esquema `analytics` (OLAP):** Modelo dimensional desnormalizado con métricas calculadas (`level_pct`, `delta_liters`, `estimated_consumption_liters`, `refill_detected`, `quality_flag`) listo para análisis y tableros.

---

## 📁 Estructura del Repositorio

```text
smart-fuel-monitoring/
├── database/
│   ├── schemas/        # Scripts DDL (creación de tablas y esquemas)
│   └── seeds/          # Scripts DML (datos iniciales de prueba)
├── simulator/          # Generador sintético de lecturas de sensores (Python)
├── etl/                # Extracción, validación de calidad y transformación OLTP -> OLAP
├── aws/                # Scripts/políticas de respaldo (pg_dump -> S3) y despliegue EC2
├── dashboards/         # Consultas y documentación del tablero de Metabase
├── tests/              # Validaciones de calidad de datos y pruebas del flujo
├── docs/               # Diagramas (DER, arquitectura) y diccionario de datos
├── docker-compose.yml  # Orquestación local de PostgreSQL 16 + pgAdmin 4
└── .env.example        # Plantilla de variables de entorno
```

---

## 🚀 Cómo levantar el entorno local (Sprint 1)

### Requisitos previos
* [Git](https://git-scm.com/)
* [Docker Desktop](https://www.docker.com/products/docker-desktop/) (corriendo)

### Paso a paso

1. **Clonar el repositorio y ubicarse en `develop`:**
   ```bash
   git clone [https://github.com/MarcosChaves81/smart-fuel-monitoring.git](https://github.com/MarcosChaves81/smart-fuel-monitoring.git)
   cd smart-fuel-monitoring
   git checkout develop
   ```

2. **Configurar las variables de entorno:**
   Copiá la plantilla `.env.example` como `.env` en la raíz del proyecto:
   * **En Windows (PowerShell):**
     ```powershell
     Copy-Item .env.example .env
     ```
   * **En Linux / Mac / Git Bash:**
     ```bash
     cp .env.example .env
     ```

3. **Levantar PostgreSQL y pgAdmin con Docker Compose:**
   ```bash
   docker compose up -d
   ```
   *(Al iniciar por primera vez, PostgreSQL crea automáticamente la base `smart_fuel_db`, las tablas del esquema `public` y carga los datos iniciales de prueba).*

4. **Verificar conexión en pgAdmin:**
   * Abrí en el navegador: `http://localhost:5050`
   * **Email:** `admin@smartfuel.local`
   * **Contraseña:** `admin_pass_2026`
   * Registrar servidor (**Servers → Register → Server**):
     * **Name:** `Smart Fuel Local`
     * **Host name/address:** `postgres`
     * **Port:** `5432`
     * **Maintenance database:** `smart_fuel_db`
     * **Username:** `smartfuel_admin`
     * **Password:** `smartfuel_pass_2026`

---

## 🌿 Flujo de trabajo en Git y Tablero Kanban

Usamos el tablero único **Smart Fuel Monitoring - MVP** y trabajamos con ramas aisladas para evitar conflictos:

* `main`: Versión estable y probada (solo recibe merges desde `develop`).
* `develop`: Rama de integración del equipo.
* `feature/us-XX-descripcion`: Ramas individuales para cada Historia de Usuario.

### Pasos para trabajar una tarea asignada

1. **Mover tu tarjeta** de `To do` a `In progress` en el tablero de GitHub Projects.
2. **Crear tu rama** desde `develop` actualizada:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/us-04-modelo-oltp
   ```
3. **Guardar y subir tus cambios** a tu rama:
   ```bash
   git add .
   git commit -m "feat(us-04): agregar diagrama y tablas iniciales"
   git push -u origin feature/us-04-modelo-oltp
   ```
4. **Abrir un Pull Request (PR)** en GitHub apuntando hacia `develop` (nunca directo a `main`) y avisar al equipo para revisarlo.

---

   
