# Smart Fuel Monitoring

**De los datos operativos a la información para la toma de decisiones.**

Proyecto integrador del Grupo 13 · Bootcamp Data & Cloud — Devlights 5.0.

Smart Fuel Monitoring es una solución educativa de ingeniería de datos, analítica y cloud para el monitoreo de tanques de combustible. Integra datos históricos e incrementales, controles de calidad, indicadores de stock y consumo, visualización geográfica y un módulo experimental de predicción.

[Explorar el portal de demostración](https://smart-fuel-demo.uztracker-herbs129.workers.dev/)

## Presentación y demostración

- [Presentación del proyecto (PowerPoint)](docs/presentacion/Smart_Fuel_Monitoring_Presentacion.pptx)
- [Video demostrativo del sistema desplegado (MP4)](docs/presentacion/Smart_Fuel_Monitoring.mp4)

> Los datos operativos son sintéticos. El proyecto no es un sistema oficial de YPF, no utiliza sensores físicos ni está conectado a infraestructura operativa real. Las ubicaciones de referencia de la red histórica corresponden a estaciones de Corrientes; los resultados no representan sus operaciones reales.
>
> **Estado de entrega:** proyecto integrado y demostracion academica preparada. Las pruebas locales aprobaron y se documentaron el despliegue, las evidencias, la presentacion y el video. Las verificaciones no confirmadas se detallan en US-19.

## 1. El problema y la propuesta

En una red de estaciones de servicio, las mediciones aisladas no bastan para comprender cuánto combustible hay, cómo evoluciona su consumo o qué estaciones requieren atención. Hay que convertirlas en información confiable y accesible.

El portal integra tres capacidades:

| Módulo | Preguntas que ayuda a responder |
| --- | --- |
| Inteligencia analítica (Metabase) | ¿Cuántos litros están disponibles? ¿Cuál es la ocupación de los tanques? ¿Cómo evolucionan el consumo estimado y las reposiciones? |
| Mapa operativo (Folium) | ¿Dónde están las estaciones? ¿Qué estaciones y tanques presentan niveles que requieren seguimiento? |
| Inteligencia predictiva (Python) | ¿Cómo se estima el consumo diario? ¿Qué desviaciones del comportamiento esperado merecen una revisión? |

El dashboard y el mapa consumen información de Gold. El portal enlaza a ellos y a la demostración predictiva ampliada, que emplea una simulación independiente.

## 2. Arquitectura de datos

El diseño adopta el patrón medallón con tres capas lógicas, procesamiento por lotes y dos entornos complementarios: desarrollo y procesamiento local, y despliegue analítico en AWS.

```mermaid
flowchart TD
    A["Bronze · CSV originales"] --> B["Validación de calidad · SQL"]
    B --> C["Silver · PostgreSQL / public"]
    B --> D["Incidencias de calidad"]
    B --> R["CSV de rechazos"]
    D --> C
    C --> E["Transformación SQL · ELT por lotes"]
    E --> F["Gold · PostgreSQL / analytics"]
    F --> G["Metabase local"]
    F --> H["Folium · mapa HTML"]
    F --> I["US-20 · regresión por tanque y alertas"]
    F --> J["pg_dump + SHA-256"]
    J --> K["Amazon S3 · snapshot privado"]
    K --> L["EC2 · restauración de Gold"]
    L --> M["Metabase en EC2"]
    N["Piloto sintético independiente · 2021–2026"] --> O["Inteligencia predictiva ampliada"]
    M --> P["Portal de demostración · Cloudflare"]
    H --> P
    O --> P
```

El diagrama distingue los flujos lógicos; no representa un sistema de streaming ni una sincronización automática con AWS. Los HTML del mapa y del piloto se generan previamente. Las rutas públicas y la configuración final de Cloudflare deben registrarse en la US-19.

- **Bronze:** conserva los CSV originales del histórico y de los lotes incrementales, sin modificar su contenido.
- **Silver:** almacena datos válidos e incidencias en el esquema `public` de PostgreSQL, con restricciones de integridad y carga incremental mediante Python.
- **Gold:** transforma los datos de Silver mediante SQL en una sola transacción y produce estructuras dimensionales e indicadores para análisis.
- **AWS:** recibe un snapshot de Gold exportado con `pg_dump` y verificado por SHA-256. PostgreSQL y Metabase se ejecutan mediante Docker en EC2. La base de aplicación de Metabase se respalda y restaura por separado.

### Modelo de datos

| Capa | Tablas |
| --- | --- |
| Silver — transaccional (OLTP) | `locations`, `tanks`, `sensors`, `measurements`, `refueling_events`, `quality_incidents` |
| Gold — analítica (OLAP) | `dim_tank`, `dim_date`, `fact_measurements`, `fact_refueling` |

[Modelo transaccional](docs/database/modelo_transaccional.md) · [Diagrama entidad-relación](docs/database/modelo_transaccional.png) · [Validación del modelo Gold](docs/database/us-09-validacion.md)

## 3. Calidad y reglas de negocio

Los controles de calidad detectan nulos, valores no finitos, referencias inexistentes, niveles negativos, niveles superiores a la capacidad, reposiciones inválidas y duplicados o conflictos. Los datos observados se separan y las incidencias relevantes se conservan para informar a Gold.

| Indicador | Criterio |
| --- | --- |
| Stock disponible | Última medición válida de cada tanque, no la suma de las lecturas históricas. |
| Ocupación general | Stock conocido dividido por la capacidad de los tanques con información válida. |
| Consumo estimado | Nivel anterior + reposiciones del intervalo − nivel actual. Solo se agrega cuando la calidad del intervalo es `OK`. |
| Reposiciones | Volumen de eventos válidos registrados en el período. |
| Estado operativo | Crítico: menos del 20%; intermedio: del 20% a menos del 80%; cargado: 80% o más. Sin datos se informa por separado. |

Los intervalos no confiables no se convierten en consumos de cero. Las alertas son indicios para investigar, no pruebas concluyentes de fugas, robos o fallas.

## 4. Datos y resultados del histórico

El snapshot histórico validado contiene datos sintéticos de 365 días, desde el 1 de diciembre de 2025 hasta el 30 de noviembre de 2026, con lecturas cada seis horas.

| Indicador | Resultado documentado |
| --- | ---: |
| Estaciones de referencia | 38 |
| Tanques | 152 |
| Mediciones | 221.920 |
| Reposiciones | 3.266 |
| Stock conocido al cierre del histórico | 3.006.534,21 L |
| Ocupación general ponderada | 56,5 % |
| Consumo estimado acumulado en intervalos OK | 80.269.037,45 L |

Fuente: [US-11](docs/sprints/US-11/README.md), [US-12](docs/sprints/US-12/README-US-12.md) y [US-18](docs/sprints/README-US-18.md). Son resultados del snapshot de referencia y no cantidades actuales de combustible real.

![Dashboard analítico en la prueba local](docs/sprints/US-18/09-dashboard-resumen-operativo-demo.png)

## 5. Inteligencia predictiva

Se implementaron dos ejercicios complementarios:

- **US-20 original:** regresión lineal simple sobre consumo diario válido de un tanque de Gold, calibración de un umbral estadístico y reglas operativas SQL. La evaluación documentó un MAE de 61,99 L frente a 62,33 L de la referencia histórica, con R² negativo (−0,0194). Su capacidad predictiva es limitada.
- **Ampliación experimental:** estación piloto ficticia en Santa Lucía, con cuatro tanques y cinco años históricos sintéticos (2021–2025). Utiliza regresión lineal múltiple con variables de calendario, tendencia y estacionalidad. El año 2026 simulado se reserva para prueba.

| Evaluación del piloto sintético (2026) | Resultado |
| --- | ---: |
| Días de entrenamiento (2021–2024) | 1.461 |
| Días de calibración (2025) | 365 |
| Días de prueba (2026) | 365 |
| MAE diario | 340,23 L |
| RMSE diario | 578,33 L |
| R² | 0,7106 |
| Consumo anual estimado | 3.283.316 L |
| Consumo anual simulado | 3.277.238 L |
| Diferencia porcentual del total anual | +0,19 % |

Los tres eventos anómalos inyectados se detectaron con el umbral P95, que también generó 18 alertas adicionales sin inyección. La diferencia anual del 0,19% no implica esa misma precisión diaria. El piloto aprende patrones de una simulación diseñada y no constituye una predicción de demanda real de YPF.

[Modelo original](docs/sprints/US-20/README.md) · [Piloto ampliado, pruebas y métricas](docs/sprints/US-20-ampliacion/README.md)

## 6. Tecnologías

| Tecnología | Aporte |
| --- | --- |
| Python, pandas, NumPy, scikit-learn y Matplotlib | Ingesta incremental, análisis, regresión y gráficos. |
| PostgreSQL 16 y SQL | Integridad transaccional, auditoría y transformación analítica. |
| Docker y Docker Compose | Entornos reproducibles y persistencia de servicios. |
| Metabase y pgAdmin | Inteligencia de negocio y administración de PostgreSQL. |
| Folium y HTML | Mapa operativo y portal de visualización. |
| AWS S3, IAM y EC2 | Snapshots, control de acceso y despliegue cloud. |
| Nginx y Cloudflare | Publicación del portal y conexión web con el entorno de demostración; configuración final en validación. |
| Git, GitHub y GitHub Projects | Versionado, revisión colaborativa y gestión de historias. |

## 7. Cómo explorar el proyecto localmente

### Opción A. Portal y dashboard de demostración (Windows)

Requisitos: Git, Python, Docker Desktop en ejecución, PowerShell y 7-Zip.

```powershell
git clone https://github.com/MarcosChaves81/smart-fuel-monitoring.git
cd smart-fuel-monitoring
```

Mientras se completa la US-19, utilizar la rama `feature/us-19-integracion-final` (`git switch feature/us-19-integracion-final` después de clonar); una vez liberada la versión estable, utilizar `main`.

El mapa y la página predictiva ampliada ya están incluidos como HTML. Para visualizarlos:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory portal
```

Abrir [http://localhost:8000](http://localhost:8000). El mapa base puede requerir conexión a Internet.

Para recuperar además el dashboard, abrir otra terminal desde la raíz:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\metabase\restore_metabase.ps1
```

El instalador está diseñado para crear un entorno aislado con PostgreSQL y Metabase, restaurar ambos respaldos y configurar la conexión a Gold. Requiere las contraseñas del respaldo cifrado y del administrador de demostración, entregadas por separado a instaladores autorizados. La prueba integral del instalador automatizado queda pendiente de confirmación en US-19.

El dashboard utiliza por defecto [http://localhost:3001/dashboard/3](http://localhost:3001/dashboard/3). Si el puerto está ocupado, consultar la opción `-Port` y ajustar el enlace del portal. El usuario de demo dispone de acceso de consulta, no de administración.

[Guía de restauración local](metabase/README.md).

### Opción B. Reproducir el pipeline de datos

Con Docker Desktop en ejecución, desde la raíz del repositorio:

```powershell
# Solo en una instalación nueva: crear .env a partir de la plantilla.
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# Completar .env localmente antes de continuar.
docker compose config --quiet
docker compose up -d postgres pgadmin
docker compose ps
```

No sobrescribir credenciales de un entorno existente. Los puertos publicados se configuran en `.env` (por defecto, PostgreSQL 5432, pgAdmin 5050 y Metabase 3000). Desde pgAdmin, el host interno de PostgreSQL es `postgres` y el puerto interno es 5432.

Usar una base local vacía y exclusiva de pruebas; no repetir migraciones o cargas históricas sobre bases con datos. Seguir las guías en este orden:

| Etapa | Procedimiento y archivos |
| --- | --- |
| 1. Preparar Silver | [Modelo y migraciones](database/README.md): aplicar `001_create_public.sql` y `002_create_quality_incidents.sql`. |
| 2. Obtener Bronze | [US-07](docs/sprints/README-US-07.md): obtener el paquete histórico de cinco CSV, distribuido por el equipo fuera de Git, y conservar los originales en `datasets/bronze/`. |
| 3. Validar entradas | [US-10](docs/sprints/README-US-10.md): ejecutar `03_validate_bronze.sql`, separar datos válidos y rechazos. Se incluyen fixtures versionados para ensayos. |
| 4. Cargar Silver | [US-08](docs/sprints/ejemplos-us-08/README-US-08.md): ejecutar `02_load_history.sql` para el histórico y `scripts/silver/load_incremental.py` para nuevos lotes. Auditar con `04_audit_silver.sql`. |
| 5. Crear y transformar Gold | [US-09](docs/database/us-09-validacion.md) y [US-11](docs/sprints/US-11/README.md): aplicar `02_create_analytics_tables.sql` y ejecutar `05_transform_gold.sql`. |
| 6. Visualizar | [US-18](docs/sprints/README-US-18.md): preparar la base de aplicación y roles de Metabase antes de iniciarlo. Conectar a Gold con `metabase_reader`. |
| 7. Exportar y desplegar | [US-12](docs/sprints/US-12/README-US-12.md), [US-13](docs/sprints/US-13/README-US-13.md), [US-14](docs/sprints/US-14/README-US-14.md), [US-15](docs/sprints/US-15/README-US-15.md), [US-16](docs/sprints/US-16/README-US-16.md) y [US-17](docs/sprints/README-US-17.md). |

El paquete histórico completo no está versionado por decisión del equipo. El pipeline puede ensayarse con los fixtures incluidos; la reproducción del histórico completo requiere obtener el paquete de origen. Alternativamente, la opción A recupera el snapshot Gold sin repetir la ingesta.

### Opción C. Reproducir el piloto predictivo

Desde la raíz del repositorio (sin PostgreSQL ni AWS):

```powershell
python -m pip install -r .\scripts\ml\requirements-us20.txt
python .\scripts\ml\us20_5anios.py
python .\tests\test_us20_5anios.py
python .\scripts\generate_predictive_5anios.py
```

Las métricas y gráficos generados se guardan localmente en `outputs/us20_5anios/`. La página HTML se vuelve a generar en `portal/`. La guía de la US-20 original explica por separado la evaluación sobre Gold.

## 8. Estructura del repositorio

```text
smart-fuel-monitoring/
├── aws/                  # Infraestructura y políticas IAM
├── database/
│   ├── migrations/       # Modelo transaccional e incidencias
│   ├── schemas/          # Modelo analítico Gold
│   ├── scripts/          # Carga, calidad, transformación y alertas
│   └── seeds/            # Datos iniciales de laboratorio
├── datasets/             # Directorios de entrada Bronze e incremental
├── docs/
│   ├── database/         # Modelo y validación de la base
│   └── sprints/          # Tareas, procedimientos y evidencias por US
├── metabase/             # Guía, respaldos e instalador local
├── portal/               # HTML del portal, mapa y predicciones
├── scripts/
│   ├── silver/           # Ingesta incremental
│   └── ml/               # Entrenamiento, pruebas y simulación
├── tests/                # Fixtures, pruebas SQL y Python
├── .env.example          # Plantilla de configuración
├── .gitignore
├── docker-compose.yml
└── README.md
```

También existen directorios reservados para futuras ampliaciones. Las dependencias se indican en los archivos de requisitos de cada módulo; el archivo `requirements.txt` principal es una plantilla.

## 9. Pruebas, documentación y reproducibilidad

| Área | Evidencia documentada |
| --- | --- |
| Modelo e integridad | [US-05](docs/database/us-05-validacion.md) y [US-09](docs/database/us-09-validacion.md). |
| Calidad, carga y repetición de lotes | [US-08](docs/sprints/ejemplos-us-08/README-US-08.md) y [US-10](docs/sprints/README-US-10.md). |
| Transformación y rollback | [US-11](docs/sprints/US-11/README.md) y pruebas en `tests/`. |
| Snapshot, checksum y restauración | [US-12](docs/sprints/US-12/README-US-12.md) y [US-17](docs/sprints/README-US-17.md). |
| Dashboard, filtros, persistencia e incremental | [US-18](docs/sprints/README-US-18.md). |
| Anomalías y predicción | [US-20](docs/sprints/US-20/README.md) y [ampliación](docs/sprints/US-20-ampliacion/README.md). |
| Integración final del MVP | US-19: cierre sujeto al registro de pruebas integrales y evidencias finales del despliegue. |

La carpeta [docs/sprints](docs/sprints/) reúne las evidencias de desarrollo. Las validaciones parciales documentadas no equivalen a una certificación integral del entorno final.

## 10. Seguridad y alcance

- Las credenciales, claves privadas y respaldos de trabajo quedan fuera del control de versiones.
- PostgreSQL y pgAdmin se configuran para acceso administrativo local o por túnel SSH. Metabase consume Gold con un usuario de lectura; su base de aplicación utiliza otro usuario.
- S3 se diseñó como almacenamiento privado con políticas de acceso acotadas. La US-17 documenta un acceso IAM alternativo mediante una clave de acceso de larga duración, usada temporalmente para restaurar el snapshot; su revocación y la configuración definitiva de acceso deben comprobarse antes del cierre.
- El respaldo de demostración de Metabase se distribuye cifrado. El respaldo de Gold contiene el esquema analítico y datos sintéticos, se distribuye comprimido sin cifrar y no debe sustituirse por información real o sensible.
- Las mediciones y alertas se actualizan mediante ejecución por lotes. No se implementó IoT, transmisión continua ni sincronización automática entre entornos.
- La predicción es exploratoria y se evalúa con datos sintéticos. No permite atribuir causas a las desviaciones ni tomar decisiones operativas reales sin validaciones adicionales.

## 11. Trabajo en equipo

El desarrollo se organizó mediante historias de usuario, sprints, ramas de trabajo, Pull Requests, revisión cruzada y documentación de decisiones técnicas.

- `main`: versión estable una vez validada.
- `develop`: integración del equipo.
- `feature/us-XX-...`: implementación y revisión de historias individuales.

**Grupo 13 — Devlights 5.0:** Marcos, Fran, Matías, Juan y Milton.

## 12. Proyección

La separación entre ingesta, validación, almacenamiento, análisis y presentación permite reutilizar la arquitectura para otros casos de monitoreo. Por ejemplo, en agricultura se podrían reemplazar los tanques y mediciones de combustible por lotes productivos, sensores ambientales y mediciones de humedad, adaptando el modelo de datos, las reglas de calidad y los indicadores.

Esta capacidad de adaptación es una posibilidad de evolución del diseño, no una funcionalidad agrícola ya implementada. Otros pasos futuros incluyen incorporar fuentes reales, automatizar las actualizaciones, mejorar la observabilidad y evaluar modelos predictivos sobre datos representativos de un escenario real.

---

**Smart Fuel Monitoring · Grupo 13 — Aprender, integrar y transformar datos en información.**
