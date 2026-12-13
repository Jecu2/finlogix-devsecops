# Evidencias del pipeline DevSecOps

Realicé estas comprobaciones el 13 de diciembre de 2026 (America/Santiago).
Repositorio: https://github.com/Jecu2/finlogix-devsecops

## Primera ejecución de CI aprobada

- Workflow: `01 - FinLogix DevSecOps`, ejecución manual sobre `main`.
- Commit examinado: `a905176128361f4a56e2545d4297fea09ee5b851`.
- Ejecución: https://github.com/Jecu2/finlogix-devsecops/actions/runs/49141589951
- Resultado: `success`, del 13/12/2026 a las 14:37:22–14:38:10, UTC−03:00.
- Mantuve el despliegue desactivado y no modifiqué recursos AWS en esta ejecución.

| Control | Evidencia observada | Resultado |
| --- | --- | --- |
| Gitleaks v8.30.1 | Historial de 3 commits; `no leaks found` | Aprobado |
| cfn-lint 1.63.0 | Validación de las dos plantillas CloudFormation, salida correcta | Aprobado |
| Checkov 3.4.14 | 18 comprobaciones aprobadas, 0 fallidas y 0 omitidas para los controles seleccionados | Aprobado |
| Pruebas de API | 8 pruebas de autenticación, protección y tokens entre nodos | Aprobado |
| Contenedores | Frontend UID 101 y backend UID 10001, raíz de solo lectura y login/consulta operativos | Aprobado |
| Trivy 0.69.3 | Frontend y backend construidos en el runner; 0 vulnerabilidades CRITICAL reportadas | Aprobado |

Limité Checkov a CKV_AWS_19, CKV_AWS_21, CKV_AWS_23, CKV_AWS_24, CKV_AWS_25, CKV_AWS_53, CKV_AWS_54, CKV_AWS_55 y CKV_AWS_56. No presento esta revisión como un análisis exhaustivo de todos sus controles. Ejecuté Trivy con `--severity CRITICAL --exit-code 1`; con ese resultado no afirmo ausencia de vulnerabilidades de otras severidades.

Conservé las imágenes examinadas, sin reconstruirlas, en el artefacto `containers`, ID `16687673209`, con retención de 3 días:

- Frontend: `sha256:d79800d5bdbd60fe89a0dcd2bf6d112a79c5ed4255eba4a9be14a35cecbde401`.
- Backend: `sha256:f24c1c5cd445f875baf3714b2c7e49033bb5009eb8d33ed384832d6ff320b5b3`.
- Digest del artefacto ZIP de GitHub: `sha256:a7b7815d25fdcd100d9934c5f30a073ca2821d13297d14d2c46c27a86daac623`. Este digest no es el checksum del paquete `containers.tgz` interior.

## Prueba de rechazo de un commit

- Rama aislada: `prueba-bloqueo-gitleaks`.
- Commit: `cc5706685508fd6650dd9fe9c55570e6cce2e0c6`.
- Pull request cerrada sin fusionar: https://github.com/Jecu2/finlogix-devsecops/pull/1
- Ejecución: https://github.com/Jecu2/finlogix-devsecops/actions/runs/49141868795
- Introduje un marcador sintético con formato de token, nunca emitido por GitHub y sin permisos. No usé credenciales reales.
- Comprobé que Gitleaks examinó 4 commits, detectó 1 coincidencia de la regla `github-pat` y terminó con código 1. La ejecución concluyó en `failure`, como esperaba.
- Conservé limpio el historial de `main`: cerré la PR sin fusionarla y retiré la referencia de la rama temporal. Mantengo el commit, la PR y los registros como evidencia.

Configuré el job `deploy` con `needs: [gitleaks, iac, images]` y exigí `workflow_dispatch`, `inputs.deploy` verdadero y la referencia `refs/heads/main`. Comprobé que una ejecución aprobada con `deploy` falso y una PR con fallo no despliegan. En la PR también configuré una condición de evento que impide desplegar; por eso no atribuyo la omisión del job únicamente al fallo de Gitleaks.

## Alcance del historial y limpieza de la prueba

En la ejecución posterior https://github.com/Jecu2/finlogix-devsecops/actions/runs/49142129295 observé que Gitleaks detectó de nuevo el marcador al examinar las ramas remotas descargadas, aunque no estaba en el historial de `main`. Retiré la referencia de `prueba-bloqueo-gitleaks` desde la PR cerrada. Conservé la regla de detección, sin añadir excepciones ni excluir archivos. Si restauro esa rama, vuelvo a introducir el marcador en el alcance del escaneo.

## Diagnóstico y despliegue completo aprobados

Configuré las tres credenciales temporales en GitHub Actions Secrets y omití sus valores de los archivos y registros del proyecto. Con el [diagnóstico AWS](https://github.com/Jecu2/finlogix-devsecops/actions/runs/49147603014) confirmé la sesión de la cuenta del proyecto, ambas zonas disponibles y `LabInstanceProfile` con `LabRole`. No uso su consulta de trails visibles como evidencia suficiente de `IsLogging`.

Ejecuté el [despliegue completo, ejecución 5](https://github.com/Jecu2/finlogix-devsecops/actions/runs/49148403401) con el commit `f1e3b11702c8519a42dd6187514dbdca0ee94a14`, de forma manual en `main`, con `deploy=true`, `identity_mode=existing` y `LabInstanceProfile`.

- Resultado: `success`, 13/12/2026, 15:41:32–15:47:38, UTC−03:00 (America/Santiago).
- Verifiqué que los tres gates aprobaron antes de iniciar el job de despliegue: Gitleaks sin hallazgos en 5 commits; Checkov 18 aprobados, 0 fallidos y 0 omitidos en el alcance seleccionado; 8 pruebas de API y 0 CRITICAL en ambas imágenes.
- Comprobé que `finlogix-base` no necesitó cambios y que la actualización de `finlogix-app` terminó correctamente.
- Confirmé dos nodos `InService`: `i-044c6601b6ce9a068` en `us-east-1a` e `i-0727c8d80a1f1d8ec` en `us-east-1b`. Antes de probar la API, exigí además dos destinos saludables por grupo.
- Obtuve HTTP 200 en el frontend y `/health`, HTTP 401 en liquidaciones sin token y HTTP 200 en login y liquidaciones autenticadas. Omití la contraseña y el token del registro.
- Registré una duración del pipeline de 6 minutos y 6 segundos; no la presento como una medición del RTO del servicio.

Examiné y utilicé estas imágenes, sin reconstruirlas después del escaneo:

| Componente | ID de imagen |
| --- | --- |
| Frontend | `sha256:3b5a4e7e4437535f6a9814e0df53e87cf00831144f1bd375170ec67122111245` |
| Backend | `sha256:db861028429e24c62b1b3df98614e76fd208b30a11b972c5a4d7deb54143ae76` |

Conservé el artefacto GitHub `containers`, ID `16690821478`, de 42.477.617 bytes, con digest ZIP `sha256:9ac7c264e0d795bb60359b043b8263567c97d778c75536ca0d87569cb732e467` y retención de 3 días. Distingo ese digest del SHA-256 del paquete interior.

## Protección y conservación de las evidencias

El 13/12/2026 verifiqué la [regla de protección de `main`](https://github.com/Jecu2/finlogix-devsecops/settings/branch_protection_rules/87829135): pull request obligatoria, tres checks emitidos por GitHub Actions, rama actualizada, conversaciones resueltas y aplicación a administradores. Bloqueé los pushes forzados y la eliminación de la rama. Todavía no exijo aprobación humana independiente; mantengo esa separación de funciones pendiente hasta contar con otro revisor autorizado.

Incorporé reportes redactados de Gitleaks, cfn-lint/Checkov y Trivy con 30 días de retención, una autoprueba sintética aislada y verificación del paquete tras cargarlo y descargarlo. Mantuve 3 días de retención para el paquete de imágenes y generé evidencia funcional únicamente al ejecutar un despliegue.

Integré estas mejoras mediante la [PR 2](https://github.com/Jecu2/finlogix-devsecops/pull/2). Verifiqué que el [CI del commit integrado](https://github.com/Jecu2/finlogix-devsecops/actions/runs/49157282933), `106823fbbc0bf8ea1a071dd9895761fbf10227b3`, concluyó en `success`. No atribuyo esos resultados a la ejecución 5, que usaba la versión anterior del workflow.

## Limitaciones vigentes

Completé una ejecución de CI/CD aprobada en AWS. Con ese resultado no acredito mínimo privilegio de `LabRole`, MFA administrativo, HTTPS ni cumplimiento integral de NIST. Comprobé que `LabRole` permite `ec2:CreateVpc` en la prueba de permisos; necesito intervención de un administrador o una cuenta que permita aplicar el rol limitado de `managed` para cerrar esa brecha.

Limité Checkov a los nueve controles indicados y configuré Trivy para bloquear CRITICAL. Registro el alcance y la fecha de esos resultados, sin extenderlos a otros controles o severidades. No uso el estado saludable observado para afirmar ausencia de interrupciones ni para validar las metas propuestas de RTO, RPO o rendimiento. Todavía no configuré notificaciones en las alarmas de capacidad ni acredité una transición real a ALARM.
