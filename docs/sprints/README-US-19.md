# US-19 — Realizar pruebas integrales y documentar

**Proyecto:** Smart Fuel Monitoring · Grupo 13 · Devlights Bootcamp 5.0  
**Sprint:** 4 — Integración cloud y validación final  
**Responsable de integración:** Marcos Chaves  
**Estado:** Validación y cierre documental en curso — corte del 23/12/2026 (hora argentina)  
**Rama:** `feature/us-19-integracion-final`  
**Commit de integración local validado:** `6844516`  
**Versión de código registrada en EC2 (16/12/2026):** `b74fe87`  
**Historia:** [US-19, issue #19](https://github.com/MarcosChaves81/smart-fuel-monitoring/issues/19)

## 1. Objetivo y alcance

Validar el recorrido de los datos desde Bronze hasta Metabase en AWS, consolidar las evidencias de las historias previas y comprobar la entrega integral del producto. El portal reúne inteligencia analítica, mapa operativo y el módulo predictivo desarrollado en US-20 y su ampliación. La US-19 integra componentes existentes; no implica desarrollar un nuevo modelo predictivo.

Proyecto académico independiente, con datos operativos sintéticos. No representa información operativa real de YPF ni un sistema productivo en tiempo real.

## 2. Arquitectura de integración

```mermaid
flowchart TD
    B[Bronze: CSV] --> S[Silver: ingesta y calidad]
    S --> G[Gold: transformación SQL]
    G --> E[Exportación pg_dump]
    E --> S3[S3 privado]
    S3 --> P[PostgreSQL EC2: smart_fuel_db / analytics]
    P --> M[Metabase: dashboard 3]
    A[metabase_app_us19: configuración y usuarios] --> M
    H[Portal HTML: Workers] --> T[Quick Tunnel / Nginx en EC2]
    T --> M
    H --> F[Mapa operativo Folium]
    H --> ML[Modelo predictivo: datos sintéticos independientes]
```

El portal de demostración se publicó mediante Cloudflare Workers. El botón analítico se conecta a Metabase a través de un Quick Tunnel y Nginx en EC2, según la [configuración de Cloudflare](US-19/cloudflare-config.md), registrada en `86ab75d`. La dirección del túnel cambia si se reinicia y debe actualizarse en el portal. La disponibilidad externa y la versión publicada deben comprobarse al cierre. El módulo predictivo ampliado no consulta Gold. El mapa y el piloto se generan como HTML estático, no se sincronizan automáticamente con Gold.

## 3. Integración y validación local

Se incorporó `develop` a la rama de integración mediante el commit `dfe0b9a`. Se activó el módulo predictivo ampliado, se verificaron las pruebas y se publicaron los cambios en `b74fe87`. El `git status` posterior al push confirmó que la rama estaba sincronizada y sin cambios pendientes.

```powershell
# Activar el módulo predictivo ya implementado
python .\scripts\generate_predictive_5anios.py --activar

# Ejecutar las pruebas del módulo ampliado
python .\tests\test_us20_5anios.py

# Verificar el estado de la integración
git status
git log -1 --oneline
```

| Prueba | Resultado |
|---|---|
| Portal principal | Correcto en local |
| Mapa operativo | Visualización comprobada en local |
| Módulo predictivo ampliado | Visualización y pruebas automáticas correctas |
| Metabase: recuperación de acceso administrador | Correcto |
| Metabase: acceso usuario demo | Correcto |
| Filtros de estación y período | Funcionamiento confirmado por el responsable |
| Persistencia local de volúmenes | Comprobada en US-18; arranque automático en EC2 informado por Milton, pendiente de verificación final |

El modelo ampliado utiliza historial sintético 2021–2025 y una evaluación independiente en 2026. Sus resultados demuestran el potencial técnico del proyecto, no capacidad predictiva sobre demanda real.

### 3.1. Consistencia del mapa operativo (23/12/2026)

Se alinearon los umbrales de Folium con Metabase: crítico < 20 %, seguimiento desde 20 % hasta menos de 80 %, adecuado ≥ 80 %. El estado de una estación prioriza un tanque crítico, después los datos incompletos y luego el seguimiento. Se verificaron los límites (0, 19,99, 20, 50, 79,99, 80 y 100 %), ausencia de datos y prioridad de estados con `tests/test_map_status.py`. Las pruebas finalizaron correctamente.

Se regeneró el HTML desde la base Gold local aislada `smart_fuel_us08_review` (38 estaciones, 152 tanques, 221.920 mediciones y 3.266 reposiciones). Resultado: 0 estaciones críticas, 38 en seguimiento, 0 adecuadas y 0 con datos incompletos. No se modificaron los datos. La evidencia [18-mapa-umbrales-unificados.png](US-19/18-mapa-umbrales-unificados.png) y los cambios están en `6844516`.

```powershell
python .\tests\test_map_status.py
python .\scripts\generate_map.py --container sfm-us19-postgres --database smart_fuel_us08_review
python -m http.server 8000 --bind 127.0.0.1 --directory portal
```

Al abrir el mapa como archivo local se observó un 403 del proveedor de mapas base. El acceso mediante `http://localhost:8000/mapa_operativo.html` funcionó correctamente. Usar el servidor local y una conexión a Internet; si el proveedor vuelve a bloquear las teselas, no intentar eludir sus restricciones. La regeneración local no actualiza automáticamente el portal de Cloudflare.

## 4. Indicadores de referencia y comparación

Los valores de referencia provienen de US-17 y US-18. Las evidencias [SQL de EC2](US-19/12-validacion-sql-aws.png) y [dashboard AWS](US-19/11-dashboard-aws.png) documentan la comprobación del 16/12. Los conteos se verificaron nuevamente en la base local el 23/12.

| Indicador | Referencia y SQL en EC2 | Evidencia |
|---|---:|---|
| Estaciones | 38 | SQL y dashboard |
| Tanques | 152 | SQL y dashboard |
| Mediciones Gold | 221.920 | SQL y US-17 |
| Reposiciones | 3.266 | SQL y US-17 |
| Días de histórico | 365 | SQL y US-17 |
| Stock conocido | 3.006.534,21 L | SQL y dashboard (redondeado) |
| Ocupación ponderada | 56,5 % | SQL |
| Tanques críticos | 0 | SQL |
| Tanques sin datos válidos | 0 | SQL |
| Consumo estimado acumulado | 80.269.037,45 L | SQL y US-17 |
| Última medición | 30/11/2026, 18:00 ART | SQL y dashboard |

La ocupación es ponderada; el stock corresponde a la última medición válida por tanque. Las inconsistencias se excluyen de las métricas según sus reglas de calidad. Las consultas y reglas de negocio se documentan en [US-18](README-US-18.md). Los indicadores visibles del dashboard coinciden con las consultas de referencia; la captura de SQL acredita los demás valores, no una comparación visual de todos los KPI de AWS.

Los filtros de estación, tanque y período están documentados en [06-demo-filtros.png](US-19/06-demo-filtros.png).

## 5. Despliegue y restauración en EC2

Se verificó el acceso SSH, el repositorio actualizado en `b74fe87`, PostgreSQL 16 y Metabase v0.65.7.4. Las cuatro tablas `analytics.dim_date`, `analytics.dim_tank`, `analytics.fact_measurements` y `analytics.fact_refueling` estaban presentes en `smart_fuel_db`.

### 5.1. Preservación y transferencia

- Se respaldó el Metabase anterior de EC2 (`metabase_app`) antes de modificar la configuración.
- Se generó un respaldo actualizado de la aplicación local en formato PostgreSQL CUSTOM: 1.342.009 bytes.
- Se verificó SHA-256, se cifró con 7-Zip AES-256 y se comprobó la lectura del archivo cifrado.
- Se trasladaron ambos archivos mediante SCP. Se verificaron sus SHA-256 en destino y se restringieron los permisos de la carpeta y archivos.
- El archivo sin cifrar se utilizó para restaurar porque 7-Zip no estaba instalado en EC2. Debe retirarse de EC2 cuando ya no sea necesario, preservando una copia cifrada verificada y el respaldo de reversión según el acuerdo del equipo.

| Archivo | SHA-256 |
|---|---|
| `metabase_app_us19_final.dump` | `7de69c0a1cc2a7e6eb8e28705e1d15dc071a3af7d156bb27cc36881bee92a029` |
| `metabase_app_us19_final.7z` | `eb711654247a3b42f2838f0bf046d7c5a3c6a5c70bceed2cec7f7c1320f1ca39` |

No se incluyen los respaldos, archivos `.env` ni claves privadas en esta documentación.

### 5.2. Restauración aislada

Se detuvo únicamente Metabase y se creó la base `metabase_app_us19` con propietario `metabase_app_user`. La base anterior `metabase_app` y la capa Gold se conservaron.

```bash
# Procedimiento ejecutado: la base de destino ya existe
sudo docker exec -i postgres pg_restore \
  -U metabase_app_user -d metabase_app_us19 \
  --no-owner --no-privileges --single-transaction --exit-on-error \
  < ~/backups-us19/metabase_app_us19_final.dump
```

Resultado: código de salida 0. Se verificaron los dashboards 1 (E-commerce Insights), 2 (Smart Fuel Monitoring - Demo) y 3 (Smart Fuel Monitoring), además de los usuarios administrador y demo activos.

Se conservó una copia privada del `.env` anterior, se estableció `MB_DB_DBNAME=metabase_app_us19`, se validó Docker Compose y se recreó únicamente el servicio Metabase. La API `/api/health` respondió `status: ok` y se accedió al dashboard mediante un túnel SSH. El 16/12, Milton registró 39 horas de funcionamiento de Metabase y PostgreSQL, respuesta de salud correcta y cero reinicios del contenedor Metabase en esa comprobación: [16-version-desplegada.txt](US-19/16-version-desplegada.txt). No constituye una prueba de disponibilidad continua posterior.

### 5.3. Conexiones que deben mantenerse separadas

| Conexión | Base | Usuario |
|---|---|---|
| Aplicación Metabase | `metabase_app_us19` | `metabase_app_user` |
| Consultas analíticas | `smart_fuel_db`, esquema `analytics` | `metabase_reader` |

Ambas utilizan `postgres:5432` dentro de la red Docker. La conexión analítica existente (ID 2) debe actualizarse sin eliminarla ni crear una conexión nueva para preservar las preguntas del dashboard 3. La conexión Gold fue validada mediante los indicadores y los permisos de lectura documentados el 16/12. La prueba de permisos de `metabase_reader` se conserva en [17-permisos-gold.png](US-19/17-permisos-gold.png).

## 6. Registro de incidentes y decisiones

| Incidente | Diagnóstico / acción realizada | Estado |
|---|---|---|
| Acceso SSH rechazado | Se identificó la clave correcta y se restringieron sus permisos en Windows | Resuelto |
| Dashboard ausente en EC2 | Respaldo y restauración en una base de aplicación separada | Restauración comprobada |
| Reinicios de Metabase | El kernel registró cuatro terminaciones de Java por falta de memoria (OOM) | Mitigado; 39 h de funcionamiento comprobadas el 16/12; no se realizó prueba de carga |
| Recursos insuficientes | Se detuvo temporalmente pgAdmin y se habilitó swap de 2 GiB | Swap activa comprobada; persistencia en `/etc/fstab` y arranque automático informados por Milton el 22/12 |
| Conexión analítica incorrecta | La conexión restaurada conservaba la base local y credenciales no válidas en EC2 | Resuelta en la comprobación del dashboard del 16/12 |
| Cambio de configuración durante trabajo paralelo | Se observó un usuario de aplicación incorrecto en los logs | Configuración corregida; salud de Metabase comprobada el 16/12 |
| Acceso S3 mediante rol EC2 | Inicialmente `AccessDenied`; se comprobó listado de objetos y consulta de metadatos con el rol | Acceso comprobado; falta confirmar retirada y desactivación de la clave IAM anterior |
| Teselas del mapa local | HTTP 403 al abrir HTML como archivo local | Visualización correcta desde servidor HTTP local el 23/12 |

El servicio respondió correctamente después de activar swap, sin nuevos reinicios observados en esa comprobación. Los 895 MiB disponibles medidos inmediatamente después de detener pgAdmin fueron una lectura instantánea durante la reinicialización; no representan memoria disponible estable. La RAM física de EC2 es aproximadamente 1,9 GiB. La swap no reemplaza la RAM ni garantiza rendimiento suficiente.

No continuar realizando cambios simultáneos en EC2 sin coordinación. Ante problemas, comprobar primero la salud del servicio y su configuración efectiva. Conservar la opción de volver a `metabase_app` mediante la configuración anterior sin eliminar bases.

## 7. Seguridad y publicación

- Los servicios PostgreSQL y Metabase se comprobaron vinculados a loopback en EC2. pgAdmin permaneció detenido el 16/12 para reducir el consumo de memoria.
- La administración se realiza mediante SSH; el usuario demo no es administrador. Los permisos de solo lectura sobre Gold se comprobaron en [17-permisos-gold.png](US-19/17-permisos-gold.png).
- El rol EC2 pudo listar los objetos de S3 y consultar los metadatos de un backup cifrado (AES256), sin utilizar las credenciales locales habituales: [13-seguridad-iam.png](US-19/13-seguridad-iam.png). No se ha documentado todavía la retirada definitiva de la clave IAM anterior ni una nueva descarga completa mediante ese rol.
- Pendiente de confirmación por el responsable de IAM: comprobar que no se necesita la clave anterior, desactivarla y retirar las copias locales innecesarias. No compartir claves en capturas ni en Git.
- Pendiente de confirmar: retirada de los respaldos sin cifrar innecesarios de EC2, preservando una copia cifrada verificada y la posibilidad de reversión; revisión de la configuración efectiva de cifrado de credenciales de Metabase, sesiones y accesos.
- Milton registró la [configuración del túnel, systemd y Nginx](US-19/cloudflare-config.md). El servicio está configurado para reiniciar automáticamente, pero el hostname del Quick Tunnel no es estable. Esa configuración expone la aplicación Metabase (incluido el login) y redirige al dashboard público, sin requerir una cuenta para ver la demo. Solo se utilizan datos sintéticos; el acceso administrativo debe continuar protegido. No es una arquitectura de producción.
- [Portal de demostración](https://smart-fuel-demo.uztracker-herbs129.workers.dev/). La dirección es la publicada por el equipo; se requiere revisar desde una conexión externa los tres módulos, incluida la versión actualizada del mapa. No se garantiza la disponibilidad futura de la demostración.

No publicar `.env`, claves PEM, tokens, contraseñas ni dumps sensibles en Git. No modificar la infraestructura compartida sin coordinación.

## 8. Matriz de aceptación US-19

**Comprobado** = evidencia suficiente para la comprobación descrita; **Previa** = resultado documentado en otra US; **Parcial** = falta integrar o revalidar; **Pendiente** = falta confirmación o evidencia.

| Criterio de aceptación | Estado | Evidencia o acción restante |
|---|---|---|
| Ingesta incremental de mediciones y reposiciones, controles Silver | Previa / Parcial | US-08: +1 medición, +1 reposición, +1 incidencia; US-10: controles; US-18: actualización hasta Metabase. Integrar en caso controlado final |
| Transformación SQL y Gold sin duplicados | Previa | US-11 demuestra transformación, repetición e idempotencia; consolidar en el ensayo final |
| Exportación, S3 y restauración EC2 | Previa / Parcial | US-12/13/17: exportación, integridad y restauración histórica; validar transición definitiva a rol IAM |
| Conteos y métricas coinciden origen/destino | Comprobado para histórico | US-17, SQL de EC2 en US-19, referencia histórica y conteos locales |
| Metabase presenta datos correctos | Comprobado para indicadores visibles | Evidencias 11, 12 y 06; revisar el resto de KPI al cierre |
| Acceso externo | Parcial | Túnel SSH y publicación documentados; revalidar URL actual y los tres módulos |
| Lectura inválida no contamina métricas | Previa / Parcial | US-10 y US-11: pruebas de rechazo e incidencias; consolidar en prueba integral |
| Accesos, credenciales y persistencia | Parcial | Permisos Gold, acceso por rol y swap activa comprobados; confirmar pendientes en sección 7 |
| Errores registrados y resueltos | Parcial | Registro histórico actualizado; resolver los bloqueos de cierre |
| README principal actualizado | Comprobado / revisión final | Commit e1d6bdf; actualizar con estado y materiales de cierre |
| Diagramas, diccionario y procedimientos consolidados | Parcial | Reutilizar documentos anteriores y enlazar arquitectura final |
| Informe final y enlace de acceso | Pendiente | Incorporar presentación, video demostrativo y validar enlace |
| Datos sintéticos, límites y mejoras | Comprobado en documentación actual | README principal, US-20 y este informe |
| Comprensión general de los cinco integrantes | Pendiente de confirmación | Revisión conjunta del equipo |
| Cada integrante explica una parte técnica | Pendiente de confirmación | Registrar revisión o material explicativo |
| Demostración completa y revisión de entrega | Pendiente | Validar producto y aprobación del equipo |

La prueba incremental de US-18 incorporó una medición en una base separada y verificó la actualización de Metabase. No sustituye por sí sola la prueba integral de mediciones, reposiciones, calidad, exportación/restauración y visualización exigida por US-19. Las evidencias anteriores permiten evitar repetir el laboratorio completo, pero los criterios pendientes no se darán por acreditados sin comprobación o revisión acordada y documentada.

### Auditoría del repositorio — 15/12/2026

Se realizó una revisión preliminar de la estructura, seguridad y documentación del repositorio.

- Se verificó la exclusión de archivos .env y claves privadas.
- No se encontraron coincidencias en la búsqueda preliminar de patrones de claves y tokens en archivos de texto versionados.
- Se comprobó el cifrado AES del respaldo de Metabase.
- Se comprobó que el respaldo Gold contiene las cuatro tablas analíticas y no presentó coincidencias en la búsqueda preliminar de credenciales.
- Se corrigieron las reglas de exclusión de Git (commit a17468a).
- Se actualizó el README principal con la arquitectura, funcionalidades, procedimientos de reproducción, resultados y limitaciones del proyecto (commit e1d6bdf).

La auditoría se realizó localmente, sin modificar el entorno AWS.

## 9. Evidencias

Carpeta: `docs/sprints/US-19/`.

| Archivo | Evidencia |
|---|---|
| [01-integracion-git.png](US-19/01-integracion-git.png) | Rama, commit y sincronización |
| [02-portal-local.png](US-19/02-portal-local.png) | Tres módulos en portal local |
| [03-pruebas-predictivas.png](US-19/03-pruebas-predictivas.png) | Resultado de pruebas US-20 ampliación |
| [04-mapa-operativo-local.png](US-19/04-mapa-operativo-local.png) | Mapa inicial y detalle de una estación |
| [05-metabase-local.png](US-19/05-metabase-local.png) | Indicadores de referencia |
| [06-demo-filtros.png](US-19/06-demo-filtros.png) | Filtros de Metabase |
| [10-swap-y-salud.png](US-19/10-swap-y-salud.png) | Swap activa y API de salud |
| [11-dashboard-aws.png](US-19/11-dashboard-aws.png) | Dashboard AWS e indicadores visibles |
| [12-validacion-sql-aws.png](US-19/12-validacion-sql-aws.png) | Indicadores SQL de EC2 |
| [13-seguridad-iam.png](US-19/13-seguridad-iam.png) | Rol EC2, listado S3 y metadatos |
| [14-portal-https.png](US-19/14-portal-https.png) | URL pública de Metabase durante carga; no acredita navegación completa |
| [16-version-desplegada.txt](US-19/16-version-desplegada.txt) | Versión y estado de servicios en EC2 |
| [17-permisos-gold.png](US-19/17-permisos-gold.png) | Permisos efectivos de lectura |
| [18-mapa-umbrales-unificados.png](US-19/18-mapa-umbrales-unificados.png) | Mapa regenerado y validado localmente |
| [cloudflare-config.md](US-19/cloudflare-config.md) | Configuración de publicación y limitaciones |

Los registros históricos de integridad, restauración e incidentes OOM se describen en las secciones 5 y 6; no se incorporaron las capturas propuestas 07, 08 y 09. La evidencia 15 de una prueba integral de cierre permanece pendiente. Reutilizar las evidencias de US-08/10/11/12/13/17/18; conservar documentación textual cuando una captura no aporte información adicional.

Antes de publicar evidencias, ocultar contraseñas, tokens, claves e identificadores innecesarios.

## 10. Próximos pasos y cierre

1. Consolidar la prueba integral controlada, reutilizando las pruebas anteriores y evitando tocar el histórico de demostración.
2. Confirmar con los responsables de AWS la desactivación de la clave IAM anterior, la retirada de secretos y respaldos sin cifrar innecesarios, y los controles de seguridad pendientes.
3. Publicar la versión actualizada del mapa y validar desde fuera la navegación por los tres módulos. Documentar la versión desplegada y el carácter temporal del túnel.
4. Incorporar el material de presentación (PowerPoint/PDF y video del producto en funcionamiento), actualizar enlaces del README principal y revisar la entrega con los cinco integrantes.
5. Abrir/revisar el PR de US-19 hacia `develop`, integrar la versión aprobada en `main` y verificar el despliegue definitivo. Cerrar US-19 cuando la evidencia y los criterios de aceptación estén satisfechos o se documenten los desvíos acordados.

## Referencias internas

- [US-08 — Ingesta incremental](ejemplos-us-08/README-US-08.md)
- [US-10 — Calidad Silver](README-US-10.md)
- [US-11 — Transformación Gold](US-11/README.md)
- [US-12 — Exportación](US-12/README-US-12.md)
- [US-17 — Restauración Gold](README-US-17.md)
- [US-18 — Dashboard analítico](README-US-18.md)
- [US-16 — Infraestructura y servicios](US-16/README-US-16.md)
- [US-20 — Módulo predictivo](US-20/README.md)
- [US-20 ampliación](US-20-ampliacion/README.md)
- [Diccionario y modelo transaccional](../database/modelo_transaccional.md)
- [Portal HTML](../../portal/index.html)

**Conclusión provisional:** el producto integrado funciona en local y se dispone de evidencias del dashboard y Gold en AWS. Los criterios del mapa ya coinciden con los umbrales de Metabase en el repositorio. La publicación de esta última versión, la prueba integral de cierre, la confirmación de seguridad y la entrega final permanecen pendientes. US-19 continúa abierta.

## Actualizacion de cierre - 23/12/2026

- Presentacion PowerPoint y video demostrativo incorporados al repositorio (9305893).
- Pruebas locales de clasificacion del mapa y modelo predictivo aprobadas.
- Documentacion de Cloudflare incorporada.
- Entrega academica preparada para integracion.
- Las verificaciones integrales y de seguridad no confirmadas permanecen registradas como pendientes.
