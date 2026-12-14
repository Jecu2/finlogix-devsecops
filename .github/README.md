# Automatización de integración y despliegue

En esta carpeta configuro GitHub Actions y la información que reviso antes de integrar cambios.

| Archivo | Para qué lo uso |
| --- | --- |
| [workflows/devsecops.yml](workflows/devsecops.yml) | Ejecuto Gitleaks, cfn-lint/Checkov, pruebas de API, comprobación de contenedores y Trivy CRITICAL antes de permitir el despliegue. |
| [workflows/diagnostico.yml](workflows/diagnostico.yml) | Consulto la sesión de AWS Academy, las zonas, el perfil IAM, las pilas y el estado de CloudTrail. |
| [pull_request_template.md](pull_request_template.md) | Registro el motivo del cambio, su validación y cómo lo revierto. |

## Cuándo ejecuto cada flujo

Ejecuto CI con los pushes a `main` y las pull requests dirigidas a `main`. Para desplegar en AWS inicio el workflow manualmente sobre `main`, activo `deploy` y exijo que aprueben los tres gates.

Gestiono las credenciales temporales en GitHub Actions Secrets. Los jobs de los gates no necesitan credenciales de AWS; las reservo para el diagnóstico y el despliegue.

Conservo reportes de seguridad y verifico el paquete de imágenes antes de utilizarlo. Mantengo el alcance de Checkov y Trivy documentado en [las evidencias](../docs/evidencias_devsecops.md).

[Vuelvo a la guía general](../README.md).
