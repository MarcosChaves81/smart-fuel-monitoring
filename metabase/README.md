# Smart Fuel Monitoring — Tablero local

Grupo 13 · Devlights Bootcamp 5.0 · Sprint 4 / US-19

## Instalación en Windows

Requisitos: Docker Desktop en ejecución, PowerShell y 7-Zip (`winget install --id 7zip.7zip --exact`). Descargar esta carpeta desde la rama `feature/us-19-integracion-final`. Mantener juntos `restore_metabase.ps1`, `metabase_grupo13.7z` y `smart_fuel_gold_demo.7z`.

Desde la raíz del repositorio, ejecutar:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\metabase\restore_metabase.ps1
```

Introducir la contraseña del nuevo archivo 7-Zip y la de `admin@smartfuel.example` cuando se soliciten. El instalador genera automáticamente las claves de PostgreSQL, crea una red y un volumen independientes, restaura ambos respaldos, verifica la lectura de Gold y actualiza la conexión existente por la API de Metabase. No elimina ni modifica otros entornos. Si el puerto 3001 está ocupado, agregar `-Port 3002` (si está libre). Si falla, no repetir a ciegas: conservar los mensajes de error sin secretos.

Abrir <http://localhost:3001/dashboard/3> (adaptar puerto si corresponde). Iniciar sesión como `demo@smartfuel.example` con la contraseña de demostración entregada por privado. Esta cuenta permite consultar y filtrar el tablero, no administrarlo.

## Archivos y seguridad

- `metabase_grupo13.7z`: base de aplicación de Metabase, cifrada; incluye cuentas y configuraciones de demostración.
- `smart_fuel_gold_demo.7z`: snapshot SQL de analytics, datos sintéticos.
- `restore_metabase.ps1`: instalador local para Windows; usa PostgreSQL 16 y Metabase v0.65.7.4.

Las contraseñas del nuevo archivo, del administrador técnico (solo instaladores autorizados) y del usuario demo se comparten por separado, nunca por Git. No compartir la clave del respaldo anterior, que puede permanecer en el historial de Git. El nuevo respaldo también debe tratarse como sensible; no publicar sin cifrar. Los administradores locales de Docker tienen acceso a las bases y configuraciones de su propia instalación.

## Verificación

En la prueba manual independiente se recuperaron 3 dashboards, 53 preguntas, 38 estaciones, 152 tanques y 221.920 mediciones. Se validaron los filtros y los permisos de visualización del usuario demo. El instalador automatizado es una propuesta basada en ese procedimiento; queda pendiente ejecutar una instalación completa con el nuevo paquete y este script. El script no sustituye las pruebas ni el despliegue de AWS (US-17/US-19).

## Si falla la actualización automática de Gold

El script conserva el entorno restaurado y muestra el comando para restablecer la clave local de `metabase_reader`. Luego, en Metabase, entrar como administrador y editar la conexión existente `Smart Fuel Monitoring - Gold` (no crear otra). Usar el host que indique el script, puerto 5432, base `smart_fuel_us08_review`, usuario `metabase_reader`, nueva contraseña y conservar el esquema `analytics`. Guardar y abrir el tablero con el usuario demo.

Referencia API: https://www.metabase.com/docs/latest/api
