# Evidencias del pipeline DevSecOps

Fecha de comprobación: 13 de diciembre de 2026 (America/Santiago).
Repositorio: https://github.com/Jecu2/finlogix-devsecops

## Primera ejecución de CI aprobada

- Workflow: `01 - FinLogix DevSecOps`, ejecución manual sobre `main`.
- Commit examinado: `a905176128361f4a56e2545d4297fea09ee5b851`.
- Ejecución: https://github.com/Jecu2/finlogix-devsecops/actions/runs/49141589951
- Resultado: `success`, del 13/12/2026 a las 14:37:22–14:38:10, UTC−03:00.
- El despliegue se dejó desactivado; no se modificaron recursos AWS en esta ejecución.

| Control | Evidencia observada | Resultado |
| --- | --- | --- |
| Gitleaks v8.30.1 | Historial de 3 commits; `no leaks found` | Aprobado |
| cfn-lint 1.63.0 | Validación de las dos plantillas CloudFormation, salida correcta | Aprobado |
| Checkov 3.4.14 | 18 comprobaciones aprobadas, 0 fallidas y 0 omitidas para los controles seleccionados | Aprobado |
| Pruebas de API | 8 pruebas de autenticación, protección y tokens entre nodos | Aprobado |
| Contenedores | Frontend UID 101 y backend UID 10001, raíz de solo lectura y login/consulta operativos | Aprobado |
| Trivy 0.69.3 | Frontend y backend construidos en el runner; 0 vulnerabilidades CRITICAL reportadas | Aprobado |

Checkov se limitó a CKV_AWS_19, CKV_AWS_21, CKV_AWS_23, CKV_AWS_24, CKV_AWS_25, CKV_AWS_53, CKV_AWS_54, CKV_AWS_55 y CKV_AWS_56. No es un análisis exhaustivo de todos sus controles. Trivy usó `--severity CRITICAL --exit-code 1`; el resultado no afirma ausencia de vulnerabilidades de otras severidades.

Las imágenes examinadas se conservaron sin reconstruir en el artefacto `containers`, ID `16687673209`, con retención de 3 días:

- Frontend: `sha256:d79800d5bdbd60fe89a0dcd2bf6d112a79c5ed4255eba4a9be14a35cecbde401`.
- Backend: `sha256:f24c1c5cd445f875baf3714b2c7e49033bb5009eb8d33ed384832d6ff320b5b3`.
- Digest del artefacto ZIP de GitHub: `sha256:a7b7815d25fdcd100d9934c5f30a073ca2821d13297d14d2c46c27a86daac623`. Este digest no es el checksum del paquete `containers.tgz` interior.

## Prueba de rechazo de un commit

- Rama aislada: `prueba-bloqueo-gitleaks`.
- Commit: `cc5706685508fd6650dd9fe9c55570e6cce2e0c6`.
- Pull request cerrada sin fusionar: https://github.com/Jecu2/finlogix-devsecops/pull/1
- Ejecución: https://github.com/Jecu2/finlogix-devsecops/actions/runs/49141868795
- Se introdujo un marcador sintético con formato de token, nunca emitido por GitHub y sin permisos. No se usaron credenciales reales.
- Gitleaks examinó 4 commits, detectó 1 coincidencia de la regla `github-pat` y terminó con código 1. La ejecución concluyó en `failure`, como se esperaba.
- `main` conserva su historial limpio. La PR se cerró sin fusionar y se retiró la referencia de la rama temporal; el commit, la PR y los registros siguen disponibles como evidencia.

El job `deploy` declara `needs: [gitleaks, iac, images]`. También exige `workflow_dispatch`, `inputs.deploy` verdadero y la referencia `refs/heads/main`. Una ejecución aprobada con `deploy` falso y una PR con fallo no despliegan. En la PR la condición del evento también impide desplegar; la omisión de ese job por sí sola no aísla la causa del bloqueo.

## Alcance del historial y limpieza de la prueba

La ejecución posterior https://github.com/Jecu2/finlogix-devsecops/actions/runs/49142129295 detectó de nuevo el marcador al examinar las ramas remotas descargadas, aunque el marcador no estaba en el historial de `main`. Se retiró la referencia de `prueba-bloqueo-gitleaks` desde la PR cerrada. Se conserva la regla de detección, sin añadir excepciones ni excluir archivos. Restaurar esa rama vuelve a introducir el marcador en el alcance del escaneo.

## Diagnóstico y despliegue completo aprobados

Las tres credenciales temporales se configuraron en GitHub Actions Secrets. No se incluyen sus valores en archivos ni registros. El [diagnóstico AWS](https://github.com/Jecu2/finlogix-devsecops/actions/runs/49147603014) confirmó la sesión de la cuenta del proyecto, ambas zonas disponibles y `LabInstanceProfile` con `LabRole`. Su consulta de trails visibles por sí sola no acredita `IsLogging`.

El [despliegue completo, ejecución 5](https://github.com/Jecu2/finlogix-devsecops/actions/runs/49148403401) utilizó el commit `f1e3b11702c8519a42dd6187514dbdca0ee94a14`, con ejecución manual en `main`, `deploy=true`, `identity_mode=existing` y `LabInstanceProfile`.

- Resultado: `success`, 13/12/2026, 15:41:32–15:47:38, UTC−03:00 (America/Santiago).
- Los tres gates aprobaron antes de iniciar el job de despliegue: Gitleaks sin hallazgos en 5 commits; Checkov 18 aprobados, 0 fallidos y 0 omitidos en el alcance seleccionado; 8 pruebas de API y 0 CRITICAL en ambas imágenes.
- `finlogix-base` no necesitó cambios; `finlogix-app` se actualizó correctamente.
- Nodos `InService`: `i-044c6601b6ce9a068` en `us-east-1a` e `i-0727c8d80a1f1d8ec` en `us-east-1b`. La comprobación de AWS exige además dos destinos saludables por grupo antes de probar la API.
- Frontend y `/health`: HTTP 200. Liquidaciones sin token: HTTP 401. Login y liquidaciones autenticadas: HTTP 200; contraseña y token omitidos del registro.
- Duración del pipeline: 6 minutos y 6 segundos. Este tiempo no mide el RTO del servicio.

Imágenes examinadas y utilizadas, sin reconstruirlas después del escaneo:

| Componente | ID de imagen |
| --- | --- |
| Frontend | `sha256:3b5a4e7e4437535f6a9814e0df53e87cf00831144f1bd375170ec67122111245` |
| Backend | `sha256:db861028429e24c62b1b3df98614e76fd208b30a11b972c5a4d7deb54143ae76` |

Artefacto GitHub `containers`, ID `16690821478`, 42.477.617 bytes, digest ZIP `sha256:9ac7c264e0d795bb60359b043b8263567c97d778c75536ca0d87569cb732e467`, retención de 3 días. No confundir este digest con el SHA-256 del paquete interior.

## Protección y conservación de las evidencias

El 13/12/2026 se verificó guardada la [regla de protección de `main`](https://github.com/Jecu2/finlogix-devsecops/settings/branch_protection_rules/87829135): pull request obligatoria, tres checks emitidos por GitHub Actions, rama actualizada, conversaciones resueltas y aplicación a administradores. Pushes forzados y eliminación no permitidos. No exige aprobación humana independiente; esa separación de funciones queda pendiente de contar con otro revisor autorizado.

La mejora del workflow incorpora reportes redactados de Gitleaks, cfn-lint/Checkov y Trivy con 30 días de retención, una autoprueba sintética aislada y verificación del paquete tras cargarlo y descargarlo. El paquete de imágenes conserva 3 días de retención. La evidencia funcional solo se genera al ejecutar un despliegue. Los resultados de esta mejora se vincularán desde su pull request y su ejecución de CI; no se atribuyen a la ejecución 5, que usaba la versión anterior del workflow.

## Limitaciones vigentes

El CI/CD ya cuenta con una ejecución completa y aprobada en AWS. Esto no acredita mínimo privilegio de `LabRole`, MFA administrativo, HTTPS ni cumplimiento integral de NIST. `LabRole` permite `ec2:CreateVpc` en la prueba de permisos; esa brecha requiere intervención de un administrador o una cuenta que permita el rol limitado de `managed`.

Los reportes de escaneo tienen alcance y fecha concretos: Checkov usa los nueve controles indicados y Trivy bloquea CRITICAL. El estado saludable observado no demuestra ausencia de interrupciones ni valida las metas propuestas de RTO, RPO o rendimiento. Las alarmas de capacidad existentes no tienen acciones de notificación y no se ha acreditado una transición real a ALARM.
