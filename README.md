# ⛽ Smart Fuel Monitoring — Data Engineering & Cloud MVP

Sistema de monitoreo inteligente de tanques de combustible desarrollado como proyecto grupal del **Bootcamp Data & Cloud — Devlights 5.0**.

## 🎯 Objetivo del proyecto

Smart Fuel Monitoring es una solución educativa que busca demostrar cómo las tecnologías de ingeniería de datos y cloud pueden aplicarse al monitoreo de tanques de combustible.

El sistema permite generar mediciones sintéticas de nivel de combustible, almacenarlas en una base de datos transaccional, procesarlas para obtener información analítica y visualizar indicadores que faciliten el seguimiento de los tanques.

El proyecto contempla una arquitectura escalable que integra Python, PostgreSQL, Docker, AWS y Metabase.

**Importante:** los datos utilizados son sintéticos. Este proyecto tiene fines educativos y demostrativos. No es un sistema oficial de YPF ni está conectado a infraestructura operativa real.

---

## 🏗️ Arquitectura del sistema

La solución se desarrolla en dos entornos complementarios: un entorno local de desarrollo y procesamiento, y un entorno cloud destinado al despliegue y consulta de información.

### 1. Flujo de procesamiento local

```text
             ENTORNO LOCAL
┌─────────────────────────────────────┐
│                                     │
│       Simulador Python              │
│       (lecturas sintéticas)         │
│               │                     │
│               ▼                     │
│       PostgreSQL                    │
│       smart_fuel_db                 │
│                                     │
│       ┌─────────────────────┐       │
│       │ public              │       │
│       │ Datos transaccionales│      │
│       └─────────────────────┘       │
│               │                     │
│               ▼                     │
│           ETL Python                │
│       Extracción y transformación  │
│               │                     │
│               ▼                     │
│       ┌─────────────────────┐       │
│       │ analytics           │       │
│       │ Datos analíticos    │       │
│       └─────────────────────┘       │
│               │                     │
│               ▼                     │
│       Metabase (BI local)           │
│                                     │
│       pgAdmin (administración)      │
└─────────────────────────────────────┘
                │
                │ Exportación del
                │ esquema analytics
                ▼
          Archivo SQL
                │
                ▼
           Amazon S3
```

### 2. Flujo de despliegue en AWS

```text
             AMAZON AWS
┌─────────────────────────────────────┐
│                                     │
│             Amazon S3               │
│                                     │
│       Respaldo analítico SQL        │
│               │                     │
│               ▼                     │
│       Restauración del dump         │
│               │                     │
│               ▼                     │
│             Amazon EC2              │
│                                     │
│       ┌─────────────────────┐       │
│       │     Docker          │       │
│       │                     │       │
│       │    PostgreSQL       │       │
│       │         │           │       │
│       │         ▼           │       │
│       │     Metabase        │       │
│       │                     │       │
│       │      pgAdmin        │       │
│       └─────────────────────┘       │
│                                     │
└─────────────────────────────────────┘
```

**Nota:** la exportación a S3 representa un snapshot del esquema analítico en un momento determinado. No constituye una sincronización automática ni una transmisión de datos en tiempo real. La restauración en EC2 se realiza a partir del respaldo generado.

### Componentes principales

| Componente | Función |
|---|---|
| Python | Generación de mediciones sintéticas y procesamiento ETL |
| PostgreSQL | Almacenamiento transaccional y analítico |
| Docker | Contenerización de los servicios |
| pgAdmin | Administración de PostgreSQL |
| Metabase | Visualización y análisis de información |
| Amazon S3 | Almacenamiento de snapshots analíticos |
| Amazon EC2 | Infraestructura cloud para desplegar los servicios |
| Git y GitHub | Control de versiones y colaboración |

### Organización de la base de datos

El proyecto utiliza una única base de datos llamada `smart_fuel_db`, organizada en dos esquemas:

**Esquema `public` — OLTP**

Almacena las operaciones y mediciones del sistema.

Tablas principales:

- `tanks`: información de los tanques.
- `sensors`: sensores asociados a los tanques.
- `measurements`: mediciones de nivel de combustible.
- `refueling_events`: eventos de reposición de combustible.

**Esquema `analytics` — OLAP**

Contiene estructuras destinadas al análisis de los datos y a la construcción de indicadores.

Métricas previstas:

- `level_pct`: porcentaje de llenado del tanque.
- `delta_liters`: variación de litros entre mediciones.
- `estimated_consumption_liters`: consumo estimado.
- `refill_detected`: indicador de posible reposición.
- `quality_flag`: clasificación de calidad del dato.

El porcentaje de llenado se calcula utilizando el nivel medido y la capacidad del tanque, evitando almacenar información redundante en la base transaccional.

---

## 📁 Estructura del repositorio

```text
smart-fuel-monitoring/
│
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
│
├── database/
│   ├── schemas/          # Definición de esquemas y tablas
│   └── seeds/            # Datos iniciales de prueba
│
├── simulator/
│   └── src/              # Simulador de sensores en Python
│
├── etl/
│   ├── extract/          # Extracción de datos
│   ├── transform/        # Transformación y validación
│   └── load/             # Carga analítica
│
├── aws/
│   ├── s3/               # Respaldo y almacenamiento
│   └── ec2/              # Configuración de despliegue
│
├── dashboards/           # Consultas y documentación Metabase
│
├── tests/                # Pruebas y controles de calidad
│
├── docs/
│   ├── architecture/     # Diagramas de arquitectura
│   ├── database/         # DER y diccionario de datos
│   └── sprints/          # Documentación de los sprints
│
├── docker/
│
├── .env.example          # Plantilla de variables de entorno
├── .gitignore
├── docker-compose.yml    # Entorno local
├── requirements.txt
└── README.md
```

La estructura representa la organización prevista del proyecto. Los directorios y archivos se incorporarán conforme se implementen las historias de usuario correspondientes.

---

## 🚀 Cómo levantar el entorno local

### Requisitos previos

- Git instalado.
- Docker Desktop instalado y en ejecución.
- Acceso al repositorio de GitHub.

### 1. Clonar el repositorio

```bash
git clone https://github.com/MarcosChaves81/smart-fuel-monitoring.git

cd smart-fuel-monitoring
```

### 2. Ubicarse en la rama de integración

```bash
git checkout develop
git pull origin develop
```

La rama `develop` contiene la versión de integración del equipo.

### 3. Configurar las variables de entorno

Copiar la plantilla `.env.example` y crear el archivo `.env`.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / Mac / Git Bash:**

```bash
cp .env.example .env
```

Completar las variables de entorno con las credenciales locales correspondientes.

Ejemplo orientativo de `.env.example`:

```env
POSTGRES_DB=smart_fuel_db
POSTGRES_USER=smartfuel_admin
POSTGRES_PASSWORD=change_me

PGADMIN_DEFAULT_EMAIL=admin@smartfuel.local
PGADMIN_DEFAULT_PASSWORD=change_me
```

Los nombres de las variables deben coincidir con los utilizados en `docker-compose.yml`.

**Seguridad:** el archivo `.env` contiene credenciales privadas y no debe subirse a GitHub. El repositorio debe incluir únicamente `.env.example`, sin contraseñas reales.

### 4. Levantar los servicios

```bash
docker compose up -d
```

Este comando inicia los servicios definidos en el archivo `docker-compose.yml`.

El entorno inicial contempla PostgreSQL y pgAdmin. La creación de la base, las tablas y la carga de datos iniciales dependerán de los scripts y mecanismos de inicialización configurados en Docker Compose.

### 5. Verificar los contenedores

```bash
docker compose ps
```

Comprobar que los servicios estén ejecutándose correctamente.

### 6. Acceder a pgAdmin

Abrir el navegador:

```text
http://localhost:5050
```

Ingresar con el correo y la contraseña configurados en el archivo `.env`.

Registrar un servidor PostgreSQL utilizando los parámetros configurados en Docker Compose:

| Parámetro | Valor |
|---|---|
| Name | Smart Fuel Local |
| Host name/address | postgres |
| Port | 5432 |
| Maintenance database | smart_fuel_db |
| Username | Usuario configurado en `.env` |
| Password | Contraseña configurada en `.env` |

El nombre del host `postgres` corresponde al nombre del servicio PostgreSQL dentro de la red de Docker Compose. Debe coincidir con el nombre definido en el archivo.

---

## 🌿 Flujo de trabajo en Git y GitHub

El equipo utiliza un flujo de trabajo basado en ramas para organizar el desarrollo, integrar cambios y mantener una versión estable del proyecto.

### Estrategia de ramas

| Rama | Función |
|---|---|
| `main` | Versión estable y validada |
| `develop` | Rama de integración del equipo |
| `feature/us-XX-descripcion` | Desarrollo de cada historia de usuario |

### Flujo de trabajo

```text
             main
               ▲
               │
          develop
               ▲
               │
         Pull Request
               ▲
               │
       feature/us-XX
               │
          Desarrollo
```

### Pasos para trabajar en una historia de usuario

**1. Seleccionar la tarea**

Mover la tarjeta correspondiente en GitHub Projects:

`To do` → `In progress`

**2. Actualizar develop**

```bash
git checkout develop
git pull origin develop
```

**3. Crear una rama de trabajo**

Ejemplo:

```bash
git checkout -b feature/us-04-modelo-oltp
```

**4. Realizar los cambios y guardarlos**

```bash
git add .
git commit -m "feat(us-04): documentar modelo transaccional"
```

**5. Subir la rama a GitHub**

```bash
git push -u origin feature/us-04-modelo-oltp
```

**6. Abrir un Pull Request**

Crear un Pull Request desde la rama individual hacia `develop`.

Cada Pull Request debe ser revisado por al menos otro integrante antes de integrarse.

La rama `main` recibe únicamente versiones estables provenientes de `develop`, luego de su validación.

### Acuerdos de trabajo del equipo

- Trabajar con ramas individuales.
- Evitar modificaciones directas sobre `main` y `develop`.
- Realizar revisión cruzada de código y documentación.
- Compartir conocimientos y decisiones técnicas.
- Comunicar bloqueos con anticipación.
- Mantener actualizadas las tarjetas de GitHub Projects.
- Documentar las decisiones importantes para que todos los integrantes puedan comprender y explicar el sistema.

---

## 📊 Plan de desarrollo

El proyecto se organiza en tres niveles de implementación.

### Nivel 1 — MVP educativo

Objetivo: construir un sistema local funcional de principio a fin.

Incluye:

- Configuración de PostgreSQL y pgAdmin mediante Docker.
- Diseño e implementación del modelo transaccional.
- Carga de datos iniciales.
- Simulador de sensores en Python.
- Registro automático de mediciones y eventos.
- Consultas SQL para analizar consumos.
- Dashboard inicial en Metabase.

### Nivel 2 — Integración cloud y procesamiento analítico

Objetivo: ampliar el MVP incorporando procesamiento y servicios de AWS.

Incluye:

- Creación del esquema `analytics`.
- Controles de calidad de datos.
- Desarrollo del proceso ETL.
- Generación de snapshots mediante `pg_dump`.
- Almacenamiento de respaldos en Amazon S3.
- Despliegue de servicios mediante Amazon EC2.
- Restauración y validación de los datos analíticos.

### Nivel 3 — Evolución y funcionalidades avanzadas

Objetivo: incorporar capacidades adicionales una vez consolidado el sistema principal.

Posibles ampliaciones:

- Detección avanzada de anomalías.
- Modelos predictivos de consumo.
- Automatización de procesos.
- Pruebas automatizadas ampliadas.
- Integración y despliegue continuo (CI/CD).
- Evolución hacia sensores físicos y comunicación IoT.

Las funcionalidades de este nivel no forman parte de los requisitos obligatorios del MVP.

---

## 🧪 Calidad y validación

La confiabilidad de los datos es fundamental para obtener indicadores correctos.

El sistema contempla controles destinados a identificar:

- Valores nulos en campos obligatorios.
- Mediciones duplicadas.
- Niveles negativos.
- Mediciones superiores a la capacidad del tanque.
- Inconsistencias entre mediciones y eventos de reposición.

Los registros observados no deben eliminarse silenciosamente. Se debe conservar la evidencia y evitar que los datos inválidos contaminen las métricas analíticas.

---

## 📌 Alcance y consideraciones técnicas

- El proyecto utiliza mediciones sintéticas, no sensores físicos reales.
- PostgreSQL constituye la fuente de información transaccional.
- El esquema `analytics` se utiliza para las estructuras destinadas al análisis.
- Python realiza la generación de datos y los procesos ETL.
- Los snapshots almacenados en S3 representan respaldos de información analítica.
- La infraestructura EC2 se utiliza para desplegar los servicios mediante Docker.
- La arquitectura cloud no reemplaza el entorno local de desarrollo.
- Las funcionalidades avanzadas se incorporarán únicamente después de completar y validar el MVP.

---

## 🛠️ Tecnologías utilizadas

- Python
- PostgreSQL 16
- Docker y Docker Compose
- pgAdmin 4
- Metabase
- Git y GitHub
- Amazon Web Services (S3 y EC2)

---

## 👥 Proyecto grupal

**Bootcamp:** Data & Cloud — Devlights 5.0

**Tipo de proyecto:** académico y colaborativo.

**Objetivo:** aplicar conocimientos de programación, bases de datos, ingeniería de datos, contenedores, control de versiones y servicios cloud mediante el desarrollo de una solución integrada.

---

**Smart Fuel Monitoring — De los datos operativos a la información para la toma de decisiones.**

---

   
