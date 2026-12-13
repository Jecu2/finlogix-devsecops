# FinLogix Austral

LogixPortal y LogixPay-API para gestión de liquidaciones y trazabilidad de transporte. La aplicación utiliza datos ficticios de demostración.

## Componentes

| Ruta | Contenido |
| --- | --- |
| `frontend/` | Portal web servido por Nginx sin privilegios de root; puerto 8080. |
| `backend/` | API REST con autenticación y consulta protegida; puerto 8000. |
| `infra/` | Plantillas CloudFormation para almacenamiento, identidad, auditoría, red, cómputo y alarmas. |
| `.github/workflows/` | Diagnóstico de la sesión AWS y pipeline de integración y despliegue. |
| `scripts/` | Validación de parámetros, despliegue y comprobación del servicio. |
| `tests/` | Pruebas de autenticación y protección de la API ejecutadas por el pipeline. |

## Arquitectura

VPC `10.20.0.0/16` en `us-east-1`, con nodos en `us-east-1a` y `us-east-1b`. Cada nodo ejecuta frontend y backend. Un ALB público dirige `/` al frontend y `/api/*` y `/health` al backend.

Los nodos cuentan con salida a Internet y entrada restringida al Security Group del ALB. Se utiliza aislamiento por Security Groups; las subredes de aplicación no son privadas. Los buckets S3 tienen cifrado, versionamiento y bloqueo de acceso público. Secrets Manager genera la contraseña de acceso y CloudTrail registra las operaciones.

## Despliegue

1. Proponer los cambios en una rama y abrir una pull request hacia `main`. La rama principal exige los tres gates aprobados y la rama actualizada antes de fusionar.
2. Configurar las credenciales temporales de AWS Academy en GitHub Actions Secrets: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` y `AWS_SESSION_TOKEN`.
3. Ejecutar `00 - Diagnostico AWS Academy` para revisar la sesión y los recursos visibles.
4. Ejecutar `01 - FinLogix DevSecOps` desde `Run workflow` sobre `main`, activar `deploy` e indicar la IPv4 pública del equipo seguida de `/32`. En este laboratorio usar `identity_mode=existing` y `existing_profile=LabInstanceProfile`, con la excepción de IAM documentada.
5. Comprobar las pilas `finlogix-base` y `finlogix-app` en CloudFormation. La dirección del portal aparece en la salida `ServiceUrl`.

El modo `managed` crea un perfil de ejecución con permisos específicos y requiere una cuenta que autorice crear y asignar ese rol. El modo `existing` usa un perfil autorizado del laboratorio. En AWS Academy se comprobó que `LabRole` permite `ec2:CreateVpc` mediante una prueba `--dry-run`, sin crear recursos: por tanto, el mínimo privilegio sigue pendiente. No se deben modificar los roles compartidos de Academy para resolverlo.

Los controles Gitleaks, Checkov y Trivy deben aprobarse antes del despliegue. El pipeline también valida CloudFormation, ejecuta las pruebas y comprueba los contenedores. Las imágenes desplegadas son las mismas que se examinan.

## Controles y evidencias de CI/CD

La protección de `main` exige pull requests, los tres checks de GitHub Actions, actualización respecto de la rama principal y resolución de conversaciones. También aplica a administradores e impide pushes forzados y eliminar `main`. No exige un número de aprobaciones humanas mientras no se incorpore un revisor independiente; la aprobación del propio autor no reemplaza esa revisión.

Las acciones de checkout y artefactos están fijadas a commits completos. Gitleaks comprueba el historial y ejecuta antes una autoprueba en un repositorio temporal: genera un marcador sintético, exige rechazo con código 1 y comprueba que el reporte esté redactado. Ese marcador nunca se incorpora al historial del proyecto.

| Artefacto de Actions | Contenido | Retención |
| --- | --- | --- |
| `security-gitleaks` | Salida redactada del escaneo del historial. | 30 días |
| `security-iac` | Reportes de cfn-lint y los controles Checkov seleccionados. | 30 días |
| `security-trivy` | JSON de vulnerabilidades CRITICAL de ambas imágenes. | 30 días |
| `containers` | Imágenes examinadas en un paquete y su checksum SHA-256. | 3 días |
| `deployment-evidence` | Salidas de CloudFormation y comprobación funcional sin credenciales ni tokens. Solo se genera al desplegar. | 30 días |

CI descarga de nuevo el paquete y verifica su checksum; el job de despliegue lo verifica antes de usar AWS. La descarga también rechaza una discrepancia del digest del artefacto. No se publican archivos de credenciales, `release.env` ni el contenido de Secrets Manager.

Las pull requests y los pushes ejecutan CI. El despliegue exige una ejecución manual sobre `main`, `deploy=true` y los tres gates correctos. Los secretos temporales de Academy se renuevan juntos cuando vence la sesión. El diagnóstico solo consulta recursos; sus advertencias de permisos o recursos ausentes no equivalen a una verificación aprobada.

La plantilla `infra/monitoring.yaml` corresponde a las alarmas ya desplegadas en `finlogix-monitoring`; valida ambos grupos de destino con `HealthyHostCount < 2` durante dos períodos de 60 segundos. No tiene acciones de notificación. El pipeline valida esta plantilla, pero no vuelve a desplegar esa pila automáticamente.

El despliegue completo del 13/12/2026 quedó aprobado con dos nodos saludables, uno por AZ, frontend y salud HTTP 200, consulta sin token 401 y autenticación/consulta 200. Ver enlaces, alcance y limitaciones en [las evidencias del pipeline](docs/evidencias_devsecops.md).

## Rutas de la API

| Método | Ruta | Función |
| --- | --- | --- |
| GET | `/health` | Comprobación de salud. |
| POST | `/api/v1/auth/login` | Autenticación y emisión de token. |
| GET | `/api/v1/liquidaciones` | Consulta que requiere token Bearer. |

El usuario y la contraseña se obtienen del secreto `finlogix/app-login`. Los tokens vencen a los 15 minutos y son válidos en ambos nodos.

Para HTTPS se requieren un certificado ACM validado en `us-east-1` y un dominio que apunte al ALB. Sin esos parámetros, el acceso utiliza HTTP restringido por IP y debe limitarse a la demostración con datos ficticios. Los resultados del despliegue y las evidencias deben verificarse en AWS Academy.
