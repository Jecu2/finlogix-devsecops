# FinLogix Austral

Implementé LogixPortal y LogixPay-API para demostrar la gestión de liquidaciones y la trazabilidad de transporte. Uso datos ficticios, sin conexión con operaciones financieras reales.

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

Configuré la VPC `10.20.0.0/16` en `us-east-1`, con nodos en `us-east-1a` y `us-east-1b`. Ejecuto frontend y backend en cada nodo y uso un ALB público para dirigir `/` al frontend y `/api/*` y `/health` al backend.

Permití la salida a Internet de los nodos y restringí su entrada al Security Group del ALB. Apliqué aislamiento mediante Security Groups; las subredes de aplicación no son privadas. Configuré cifrado, versionamiento y bloqueo de acceso público en los buckets S3. Uso Secrets Manager para generar la contraseña de acceso y CloudTrail para registrar las operaciones de AWS.

## Despliegue

1. Propongo los cambios en una rama y abro una pull request hacia `main`. Antes de fusionar, compruebo que los tres gates aprobaron y que la rama está actualizada.
2. Configuro las credenciales temporales de AWS Academy en GitHub Actions Secrets: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` y `AWS_SESSION_TOKEN`.
3. Ejecuto `00 - Diagnostico AWS Academy` para revisar la sesión y los recursos visibles.
4. Ejecuto `01 - FinLogix DevSecOps` desde `Run workflow` sobre `main`, activo `deploy` e indico la IPv4 pública de mi equipo seguida de `/32`. En este laboratorio uso `identity_mode=existing` y `existing_profile=LabInstanceProfile`, con la excepción de IAM documentada.
5. Compruebo las pilas `finlogix-base` y `finlogix-app` en CloudFormation y obtengo la dirección del portal desde la salida `ServiceUrl`.

Preparé el modo `managed` para crear un perfil de ejecución con permisos específicos en una cuenta que autorice crear y asignar ese rol. Con el modo `existing` reutilizo un perfil autorizado del laboratorio. En AWS Academy comprobé que `LabRole` permite `ec2:CreateVpc` mediante una prueba `--dry-run`, sin crear recursos; por tanto, todavía no acredito mínimo privilegio. Mantengo esta brecha documentada y no modifico los roles compartidos de Academy para resolverla.

Exijo que Gitleaks, Checkov y Trivy aprueben antes del despliegue. También valido CloudFormation, ejecuto las pruebas y compruebo los contenedores desde el pipeline. Despliego las mismas imágenes que examino, sin reconstruirlas después del escaneo.

## Controles y evidencias de CI/CD

Configuré la protección de `main` para exigir pull requests, los tres checks de GitHub Actions, actualización respecto de la rama principal y resolución de conversaciones. Apliqué esas restricciones también a administradores y bloqueé los pushes forzados y la eliminación de `main`. Todavía no exijo un número de aprobaciones humanas porque falta incorporar un revisor independiente; mi aprobación como autor no reemplaza esa revisión.

Fijé las acciones de checkout y artefactos a commits completos. Antes de examinar el historial con Gitleaks, ejecuto una autoprueba en un repositorio temporal: genero un marcador sintético, exijo su rechazo con código 1 y compruebo que el reporte oculte su valor. Mantengo ese marcador de la autoprueba fuera del historial del proyecto.

| Artefacto de Actions | Contenido | Retención |
| --- | --- | --- |
| `security-gitleaks` | Salida redactada del escaneo del historial. | 30 días |
| `security-iac` | Reportes de cfn-lint y los controles Checkov seleccionados. | 30 días |
| `security-trivy` | JSON de vulnerabilidades CRITICAL de ambas imágenes. | 30 días |
| `containers` | Imágenes examinadas en un paquete y su checksum SHA-256. | 3 días |
| `deployment-evidence` | Salidas de CloudFormation y comprobación funcional sin credenciales ni tokens. Solo se genera al desplegar. | 30 días |

Desde CI descargo de nuevo el paquete y verifico su checksum; repito esa comprobación en el job de despliegue antes de usar AWS. También configuré la descarga para rechazar discrepancias en el digest del artefacto. No publico archivos de credenciales, `release.env` ni el contenido de Secrets Manager.

Ejecuto CI con cada pull request y push. Para desplegar, inicio una ejecución manual sobre `main` con `deploy=true` y exijo los tres gates correctos. Renuevo juntos los secretos temporales de Academy cuando vence la sesión. Uso el diagnóstico para consultar recursos; no interpreto sus advertencias de permisos o recursos ausentes como una verificación aprobada.

Con `infra/monitoring.yaml` desplegué las alarmas de `finlogix-monitoring` para detectar `HealthyHostCount < 2` en ambos grupos de destino durante dos períodos de 60 segundos. Todavía no configuré acciones de notificación. Valido esta plantilla desde el pipeline, pero no vuelvo a desplegar esa pila automáticamente.

Completé el despliegue del 13/12/2026 y comprobé dos nodos saludables, uno por AZ, frontend y salud HTTP 200, consulta sin token 401 y autenticación/consulta 200. Registré los enlaces, el alcance y las limitaciones en [las evidencias del pipeline](docs/evidencias_devsecops.md).

## Rutas de la API

| Método | Ruta | Función |
| --- | --- | --- |
| GET | `/health` | Comprobación de salud. |
| POST | `/api/v1/auth/login` | Autenticación y emisión de token. |
| GET | `/api/v1/liquidaciones` | Consulta que requiere token Bearer. |

Obtengo el usuario y la contraseña del secreto `finlogix/app-login`. Uso tokens con una vigencia de 15 minutos, válidos en ambos nodos.

Para consultar las liquidaciones, abro el portal, inicio sesión y pulso **Consultar liquidaciones**. Ese botón envía el token en la cabecera `Authorization`. Si abro `/api/v1/liquidaciones` directamente desde la barra del navegador, recibo HTTP 401 porque esa navegación no envía el token. Así compruebo el bloqueo de una petición sin autenticación; no es un fallo del login.

Para habilitar HTTPS necesito un certificado ACM validado en `us-east-1` y un dominio que apunte al ALB. Mientras no disponga de esos parámetros, limito el acceso HTTP a las IP autorizadas y uso únicamente datos ficticios de demostración. Verifico los resultados del despliegue y sus evidencias en AWS Academy.
