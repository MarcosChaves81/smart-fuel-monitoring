# Smart Fuel Monitoring - Respaldo de Metabase

Grupo 13 - Devlights Bootcamp 5.0
Sprint 4 - US-19

## Objetivo

Permitir que los integrantes del equipo puedan recuperar
los dashboards desarrollados durante la US-18.

## Contenido

- metabase_app.7z: respaldo cifrado con AES-256.
- 3 dashboards.
- 53 preguntas guardadas.
- Configuraciones, filtros y conexiones de Metabase.

## Requisitos

- Docker y Docker Compose.
- PostgreSQL 16.
- Metabase v0.65.7.4.
- 7-Zip.
- Contraseña del archivo comprimido.
- Credenciales del entorno de destino.
- Datos analíticos Gold disponibles.

## Procedimiento de recuperación

1. Extraer el archivo .7z fuera del repositorio.
2. Preparar PostgreSQL en el entorno de destino.
3. Crear el usuario de aplicación de Metabase.
4. Crear una base de aplicación nueva y vacía.
5. Restaurar el archivo .dump mediante pg_restore.
6. Configurar Metabase para utilizar la base restaurada.
7. Configurar las credenciales del entorno de destino.
8. Iniciar Metabase.
9. Revisar y actualizar la conexión existente con Gold.
10. Verificar los dashboards, indicadores y filtros.

No restaurar sobre una base de aplicación activa.
El usuario de Metabase debe tener los permisos necesarios
sobre los objetos restaurados.

## Validaciones realizadas

- Generación del respaldo mediante pg_dump.
- Comparación de integridad SHA-256.
- Restauración en una base de datos independiente.
- Recuperación de 3 dashboards y 53 preguntas.
- Comprobación del archivo cifrado mediante 7-Zip.

Pendiente: validación funcional del tablero restaurado
en el entorno de destino.

## Seguridad

Las contraseñas y claves se comparten por un canal seguro,
independiente del repositorio.

No publicar archivos .env ni respaldos sin cifrar.

## Alcance

El respaldo contiene la aplicación Metabase.
Los datos analíticos Gold se restauran mediante la US-17.

Los datos del proyecto son sinteticos.

