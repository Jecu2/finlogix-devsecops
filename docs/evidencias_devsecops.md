# Evidencias del pipeline DevSecOps

Fecha de comprobación: 13 de diciembre de 2026 (America/Santiago).
Repositorio: https://github.com/Jecu2/finlogix-devsecops

## Ejecución aprobada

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

## Pendiente para completar CI/CD

Configurar las tres credenciales temporales de AWS Academy como secretos de Actions del repositorio: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` y `AWS_SESSION_TOKEN`. Sus valores no se incluyen en archivos ni registros. Después se debe ejecutar el diagnóstico AWS y un despliegue manual sobre `main`, con una sesión vigente y los parámetros reales del laboratorio.

El despliegue volverá a ejecutar los tres gates y utilizará las imágenes examinadas en esa misma ejecución. Deben verificarse los estados de CloudFormation, dos targets saludables en ambos grupos, un nodo en cada AZ y las respuestas de autenticación.

El resultado de CI no acredita mínimo privilegio de `LabRole`, MFA administrativo, HTTPS ni cumplimiento integral de NIST. Esas brechas conservan su estado hasta resolverlas y comprobarlas en AWS Academy.
