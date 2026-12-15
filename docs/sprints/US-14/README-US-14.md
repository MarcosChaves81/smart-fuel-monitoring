# US-14 — Permisos IAM básicos para S3

## Mecanismo de acceso
Rol IAM asumible con credenciales temporales (1 h) y MFA obligatorio.
No se usó IAM Identity Center: habilitarlo con AWS Organizations convertía la cuenta
a pago por uso y vencía los créditos del nivel gratuito.

## Recursos (sin secretos)
- Bucket: `smart-fuel-monitoring-mg-2026` (us-east-2), prefijo `exports/analytics/`
- Política de permisos: `aws/infrastructure/iam/s3-analytics-policy.json`
- Política de confianza del rol: `aws/infrastructure/iam/s3-analytics-role-trust.json`
- Rol: `smart-fuel-s3-analytics-role` (solo esa política adjunta)
- Identidad de prueba: usuario IAM `smart-fuel-tester`, sin grupos ni permisos de S3,
  con una política inline que solo permite asumir ese rol. MFA activo.

## Permisos
Permitido: `s3:ListBucket` (solo prefijo `exports/analytics/*`), `s3:GetObject` y
`s3:PutObject` sobre `exports/analytics/*`.
No concedido: eliminación, administración, otros prefijos.


## Resultados
| Prueba | Resultado |
|---|---|
| Listar prefijo permitido | OK |
| PutObject y GetObject | OK, hash idéntico (True) |
| Listar prefijo fuera de alcance | AccessDenied |
| Listar bucket sin prefijo | AccessDenied |
| Transferencia de snapshot + checksum | Pendiente de US-12 |

## Incidencias
- La clave de acceso del usuario de prueba es de larga duración: solo permite asumir el
  rol y se elimina al cerrar la historia.
- El objeto de prueba `probe_*.txt` queda en el bucket; con versionado, el borrado
  completo requiere eliminar versiones.

