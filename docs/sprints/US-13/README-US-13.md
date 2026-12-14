# US-13 — Bucket S3 para exportaciones de analytics

## Recurso
- Bucket: `smart-fuel-monitoring-mg-2026`
- Región: `us-east-2` (EE.UU. Este, Ohio)
- Prefijo previsto: `exports/analytics/` (SQL del snapshot y checksum). Se crea al subir el primer objeto.

## Configuración
| Opción | Valor |
|---|---|
| Tipo | General purpose |
| Object Ownership | Bucket owner enforced (ACL deshabilitadas) |
| Block Public Access | Las 4 opciones activadas |
| Versionado | Habilitado |
| Cifrado por defecto | SSE-S3 (AES256) |

No se habilitó hosting web ni acceso público. No se guardan Bronze ni credenciales.

## Estado
- Bucket creado y configurado.
- Pendiente: subida y recuperación del snapshot y su checksum (US-12 y US-14).

## Evidencias
- `US-13/evidencias/01-bucket-configurado.png`
- `US-13/evidencias/02-propiedades.png`