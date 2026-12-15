# US-19 — Realizar pruebas integrales y documentar

**Proyecto:** Smart Fuel Monitoring · Grupo 13 · Devlights Bootcamp 5.0  
**Sprint:** 4 — Integración cloud y validación final  
**Responsable de integración:** Marcos Chaves  
**Estado:** En curso — corte de documentación del 14/12/2026 (hora argentina)  
**Rama:** `feature/us-19-integracion-final`  
**Commit de referencia validado:** `b74fe87`  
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
    H[Portal HTML] -. enlace HTTPS pendiente de validar .-> M
    H --> F[Mapa operativo Folium]
    H --> ML[Modelo predictivo: datos sintéticos independientes]
```

La publicación del HTML mediante Cloudflare y la exposición HTTPS de Metabase se coordinan con Milton. El enlace definitivo, el tipo de publicación y el funcionamiento externo todavía deben verificarse. El módulo predictivo ampliado no consulta Gold.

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
| Persistencia tras despliegue definitivo | Pendiente de nueva comprobación |

El modelo ampliado utiliza historial sintético 2021–2025 y una evaluación independiente en 2026. Sus resultados demuestran el potencial técnico del proyecto, no capacidad predictiva sobre demanda real.

## 4. Indicadores de referencia y comparación

Los resultados de referencia provienen de US-17 y US-18. Se comprobaron visualmente los indicadores principales del dashboard local durante US-19. Los conteos y el consumo restaurados en EC2 fueron documentados por US-17. La comparación final directa entre SQL de EC2 y Metabase sigue pendiente.

| Indicador | Referencia | Verificación final en AWS |
|---|---:|---|
| Estaciones | 38 | Pendiente |
| Tanques | 152 | Pendiente de comparación final |
| Mediciones Gold | 221.920 | US-17 documentada; revalidar |
| Reposiciones | 3.266 | US-17 documentada; revalidar |
| Días de histórico | 365 | US-17 documentada; revalidar |
| Stock conocido | 3.006.534,21 L | Pendiente |
| Ocupación ponderada | 56,5 % | Pendiente |
| Tanques críticos | 0 | Pendiente |
| Tanques sin datos válidos | 0 | Pendiente |
| Consumo estimado acumulado | 80.269.037,45 L | US-17 documentada; revalidar |
| Última medición | 30/11/2026, 18:00 ART | Pendiente |

Reutilizar las consultas y las reglas de negocio de US-18. La ocupación es ponderada; el stock corresponde a la última medición válida por tanque. Las inconsistencias se excluyen de las métricas según sus reglas de calidad. Revisar la consistencia del umbral crítico entre el mapa y Metabase antes del cierre.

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

Se conservó una copia privada del `.env` anterior, se estableció `MB_DB_DBNAME=metabase_app_us19`, se validó Docker Compose y se recreó únicamente el servicio Metabase. La API `/api/health` respondió `status: ok` y se accedió al dashboard mediante un túnel SSH. La disponibilidad debe revalidarse tras los cambios posteriores del equipo.

### 5.3. Conexiones que deben mantenerse separadas

| Conexión | Base | Usuario |
|---|---|---|
| Aplicación Metabase | `metabase_app_us19` | `metabase_app_user` |
| Consultas analíticas | `smart_fuel_db`, esquema `analytics` | `metabase_reader` |

Ambas utilizan `postgres:5432` dentro de la red Docker. La conexión analítica existente (ID 2) debe actualizarse sin eliminarla ni crear una conexión nueva para preservar las preguntas del dashboard 3. No se han confirmado aún credenciales válidas en la conexión final de AWS.

## 6. Registro de incidentes y decisiones

| Incidente | Diagnóstico / acción realizada | Estado |
|---|---|---|
| Acceso SSH rechazado | Se identificó la clave correcta y se restringieron sus permisos en Windows | Resuelto |
| Dashboard ausente en EC2 | Respaldo y restauración en una base de aplicación separada | Restauración comprobada |
| Reinicios de Metabase | El kernel registró cuatro terminaciones de Java por falta de memoria (OOM) | Mitigado; estabilidad bajo carga pendiente |
| Recursos insuficientes | Se detuvo temporalmente pgAdmin y se habilitó swap de 2 GiB | Activo al comprobar; persistencia pendiente |
| Conexión analítica incorrecta | La conexión restaurada conservaba la base local y credenciales no válidas en EC2 | Pendiente de guardar y validar |
| Cambio de configuración durante trabajo paralelo | Los últimos logs mostraron autenticación fallida de un usuario de aplicación con sufijo `@example.com` | Pendiente de coordinar y revalidar con Milton |
| Acceso S3 mediante rol EC2 | STS confirmó el rol, pero `ListObjectsV2` devolvió `AccessDenied` | Pendiente; revisar permisos entre cuentas |

El servicio respondió correctamente después de activar swap, sin nuevos reinicios observados en esa comprobación. Los 895 MiB disponibles medidos inmediatamente después de detener pgAdmin fueron una lectura instantánea durante la reinicialización; no representan memoria disponible estable. La RAM física de EC2 es aproximadamente 1,9 GiB. La swap no reemplaza la RAM ni garantiza rendimiento suficiente.

No continuar realizando cambios simultáneos en EC2 sin coordinación. Ante problemas, comprobar primero la salud del servicio y su configuración efectiva. Conservar la opción de volver a `metabase_app` mediante la configuración anterior sin eliminar bases.

## 7. Seguridad y publicación

- PostgreSQL, pgAdmin y Metabase tenían puertos publicados únicamente en loopback de EC2 en la comprobación inicial.
- El acceso administrativo se realizó mediante SSH; el usuario demo se verificó como no administrador en local y se recuperó en AWS.
- US-17 documentó permisos de lectura para `metabase_reader` y rechazo de escritura. Revalidar los permisos efectivos en EC2.
- El rol de instancia respondió a STS con credenciales temporales; el acceso al bucket sigue denegado. Revisar la política del rol y, cuando corresponda, la del bucket entre cuentas. Retirar las credenciales locales innecesarias y revocar de inmediato cualquier clave expuesta.
- Antes de publicar: revisar cifrado de credenciales de Metabase, firma de sesiones, permisos de demo, conexiones externas y protección de secretos. Los logs iniciales indicaron cifrado de credenciales deshabilitado y falta de configuración de firma de sesiones en el entorno local; comprobar configuración efectiva de AWS.
- El HTML del portal en la rama de referencia tiene un enlace previsto `/metabase/dashboard/3`; acordar con Milton el enlace HTTPS real hacia `/dashboard/3` y verificarlo desde fuera del entorno local. No utilizar `localhost` como enlace público.
- Mantener datos sintéticos y acceso autenticado. No publicar credenciales de administrador, `.env`, claves PEM, tokens ni dumps sensibles en el repositorio.

## 8. Matriz de aceptación US-19

Estados: **Local** = comprobado en entorno local; **Previa** = evidencia de una US anterior; **Parcial** = evidencia insuficiente para cierre; **Pendiente** = falta prueba o documentación final.

| Criterio de aceptación (resumen) | Estado | Acción para cerrar |
|---|---|---|
| Ingesta incremental de mediciones y reposiciones, controles Silver | Parcial / Previa | Reutilizar US-08/10/18 y probar ambos tipos de registros en una base aislada |
| Transformación SQL y Gold sin duplicados | Parcial / Previa | Ejecutar y verificar idempotencia en prueba integral |
| Exportación, S3 y restauración EC2 | Parcial / Previa | Reutilizar evidencia US-12/13/17 y cerrar acceso seguro |
| Conteos y métricas coinciden origen/destino | Previa | Revalidar SQL en EC2 contra snapshot y dashboard |
| Metabase presenta datos correctos | Local / Parcial AWS | Corregir conexión Gold, comparar indicadores y filtros |
| Acceso externo | Parcial | Túnel SSH comprobado; HTTPS público pendiente de validación |
| Lectura inválida no contamina métricas | Pendiente de prueba integral | Reutilizar controles US-10 y comprobar caso controlado |
| Accesos, credenciales y persistencia | Parcial | IAM, permisos, cifrado, firma de sesión, persistencia swap y servicios |
| Errores registrados y resueltos | Parcial | Registro de incidentes realizado; cerrar bloqueos |
| README principal actualizado | Completado en local | Revisar propósito, alcance e instrucciones reales |
| Diagramas, diccionario y procedimientos consolidados | Parcial | Reutilizar documentos previos y completar arquitectura final |
| Informe final y enlace de acceso | Pendiente | Entregar según consigna y URL verificada |
| Datos sintéticos, límites y mejoras | Parcial | Incorporar al README e informe final |
| Comprensión general de los cinco integrantes | Pendiente | Revisión conjunta |
| Cada integrante explica una parte técnica | Pendiente | Ensayo de defensa |
| Demostración completa y revisión de entrega | Pendiente | Validar producto y aprobación del equipo |

No marcar criterios completos en GitHub hasta contar con evidencia suficiente. La prueba incremental de US-18 incorporó una medición en una base separada; no reemplaza por sí sola la prueba integral de mediciones, reposiciones y calidad exigida por US-19.

### Auditoría del repositorio — 15/12/2026

Se realizó una revisión preliminar de la estructura, seguridad y documentación del repositorio.

- Se verificó la exclusión de archivos .env y claves privadas.
- No se encontraron coincidencias en la búsqueda preliminar de patrones de claves y tokens en archivos de texto versionados.
- Se comprobó el cifrado AES del respaldo de Metabase.
- Se comprobó que el respaldo Gold contiene las cuatro tablas analíticas y no presentó coincidencias en la búsqueda preliminar de credenciales.
- Se corrigieron las reglas de exclusión de Git (commit a17468a).
- Se actualizó el README principal con la arquitectura, funcionalidades, procedimientos de reproducción, resultados y limitaciones del proyecto (commit e1d6bdf).

La auditoría se realizó localmente, sin modificar el entorno AWS.

## 9. Evidencias a organizar

Carpeta propuesta: `docs/sprints/US-19/`. Reutilizar las capturas existentes de US-17 y US-18 cuando corresponda. Los nombres siguientes son sugeridos; no implican que esos archivos ya se hayan agregado al repositorio.

| Archivo sugerido | Evidencia |
|---|---|
| `01-integracion-git.png` | Rama, commit y sincronización |
| `02-portal-local.png` | Tres módulos en portal |
| `03-pruebas-predictivas.png` | Resultado de pruebas US-20 ampliación |
| `04-mapa-operativo-local.png` | Mapa y detalle de una estación |
| `05-metabase-local.png` | Indicadores de referencia |
| `06-demo-filtros.png` | Usuario demo y filtros |
| `07-integridad-respaldo.png` | SHA-256 y resultado de verificación |
| `08-restauracion-ec2.png` | Código 0, dashboards y usuarios |
| `09-diagnostico-oom.png` | Registros de falta de memoria |
| `10-swap-y-salud.png` | Swap activa y API de salud |
| `11-dashboard-aws.png` | Dashboard por túnel con indicadores correctos — pendiente |
| `12-validacion-sql-aws.png` | Comparación SQL vs dashboard — pendiente |
| `13-seguridad-iam.png` | Rol y acceso seguro a S3 — pendiente |
| `14-portal-https.png` | Acceso HTTPS externo a los tres módulos — pendiente |
| `15-prueba-integral.png` | Ingesta, calidad, Gold y visualización — pendiente |

Antes de subir capturas, ocultar contraseñas, tokens, claves, identificadores innecesarios de cuenta y direcciones privadas o sensibles. Conservar resultados textuales de pruebas cuando una captura no aporte información adicional.

## 10. Próximos pasos y cierre

1. Coordinar con Milton la configuración efectiva de Metabase y el enlace del portal alojado en Cloudflare.
2. Verificar salud de Metabase, base de aplicación correcta y conexión Gold de solo lectura.
3. Contrastar indicadores con SQL y probar filtros con el usuario demo.
4. Completar prueba integral controlada de ingestión, calidad, transformación y exportación/restauración sin alterar el histórico de demostración.
5. Validar estabilidad, persistencia y seguridad IAM con el equipo; resolver bloqueos antes de exposición pública.
6. Verificar el acceso HTTPS y la navegación de los tres módulos desde una red externa.
7. Completar README, informe final, evidencias y revisión de los cinco integrantes.
8. Abrir/revisar el PR de US-19 hacia `develop`, integrar la versión aprobada en `main` y verificar el despliegue definitivo antes de entregar en Crew Control.

## Referencias internas

- [US-17 — Restauración Gold](README-US-17.md)
- [US-18 — Dashboard analítico](README-US-18.md)
- [US-16 — Infraestructura y servicios](US-16/README-US-16.md)
- [US-20 — Módulo predictivo](US-20/README.md)
- [Portal HTML](../../portal/index.html)

**Conclusión provisional:** el producto integrado funciona en local. El código está en EC2 y la base de aplicación de Metabase se restauró sin sobrescribir la anterior. La conexión analítica definitiva, estabilidad, acceso externo, seguridad y prueba integral de cierre todavía requieren verificación. US-19 permanece abierta.
