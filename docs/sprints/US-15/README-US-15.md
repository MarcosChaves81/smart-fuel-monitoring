# US-15 — Preparar la instancia EC2

Documentación de la instancia EC2 creada para el despliegue del MVP de Smart Fuel Monitoring en AWS.

## 1. Configuración de la instancia

| Parámetro | Valor |
| :--- | :--- |
| **Nombre** | `smart-fuel-monitoring` |
| **ID de instancia** | `i-0a1346c994de0fb0d` |
| **Región** | `us-east-2` (Ohio) |
| **AMI** | Ubuntu Server 24.04 LTS (HVM), SSD Volume Type - 64-bit (x86_64) |
| **Tipo de instancia** | `t3.small` (2 vCPU, 2 GiB RAM) |
| **Almacenamiento** | EBS gp3, 20 GiB, cifrado con clave `aws/ebs` |
| **Red** | VPC default (`vpc-087f3083cdbc3a7c0`), IPv4 pública asignada |
| **IMDS** | IMDSv2 requerido (`V2 only (token required)`) |
| **Rol IAM** | `smart-fuel-ec2-s3-role` |
| **Modo de crédito** | Standard |

## 2. Reglas de seguridad (Security Group)

- **Nombre:** `smart-fuel-sg`
- **Regla de entrada:** TCP puerto 22 (SSH) desde `181.116.248.246/32` (IP pública autorizada).
- **Puertos NO abiertos:** 5432, 5434, 5051, 3000 (base de datos y Metabase permanecen privados).
- **HTTP/HTTPS:** no habilitados en esta etapa (pendiente de US-19).

## 3. Comprobación de herramientas

Resultados obtenidos tras la instalación vía SSH (usuario `ubuntu`):

### Docker

```text
Client: Docker Engine - Community
 Version:    29.10.2
 OS/Arch:    linux/amd64

Server: Docker Engine - Community
 Engine:
  Version:   29.10.2
  OS/Arch:   linux/amd64
```

### Docker Compose

```text
Docker Compose version v5.8.1
```

### AWS CLI

```text
aws-cli/2.43.7 Python/3.14.10 Linux/7.0.0-1021-aws exe/x86_64.ubuntu.24
```

### Identidad temporal (IAM Role)

```json
{
    "UserId": "AROAXXXXXXXXXXXXXXXXX:i-0a1346c994de0fb0d",
    "Account": "XXXXXXXXXXXX",
    "Arn": "arn:aws:sts::XXXXXXXXXXXX:assumed-role/smart-fuel-ec2-s3-role/i-0a1346c994de0fb0d"
}
```

La identidad confirma que la instancia está asumiendo correctamente el rol `smart-fuel-ec2-s3-role`.

### Recursos del sistema

```text
Mem:   1.9Gi total, 1.4Gi disponible
Disco: /dev/root 19G total, 16G disponibles (19% usado)
```

## 4. Entrega a US-16

- **IP pública:** `18.191.200.120`
- **Región:** `us-east-2`
- **Usuario SSH:** `ubuntu`
- **Versiones:** Docker 29.10.2, Compose v5.8.1, AWS CLI 2.43.7
- **Acceso:** se debe coordinar con Milton la entrega de la clave pública/permisos individuales. La clave privada `.pem` no se comparte.

## 5. Evidencias

- Captura de la consola EC2 mostrando la instancia `Running` con su ID, tipo y rol.
- Captura de la terminal SSH con la salida de los comandos de verificación (sin mostrar secretos).

## 6. Notas de seguridad y costos

- No se abrieron puertos de base de datos ni de Metabase.
- La instancia se detendrá cuando no se use para evitar consumo de créditos.
- Al detenerse, la IP pública puede cambiar; se debe verificar al reanudar.
- No se crearon NAT Gateway, balanceadores ni Elastic IP.