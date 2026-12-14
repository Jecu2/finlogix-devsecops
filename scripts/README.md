# Scripts de seguridad y operación

En esta carpeta reúno los comandos auxiliares que utiliza el pipeline para validar, construir evidencias y desplegar la plataforma.

| Script | Para qué lo uso |
| --- | --- |
| [validate_inputs.py](validate_inputs.py) | Valido la IPv4 pública `/32`, el modo de identidad, el nombre del perfil y la combinación de certificado y dominio antes de desplegar. |
| [scan_secrets.sh](scan_secrets.sh) | Ejecuto Gitleaks sobre el historial y conservo la salida redactada y el código de salida del escáner. |
| [test_secret_gate.sh](test_secret_gate.sh) | Genero un caso sintético en un repositorio temporal y compruebo el rechazo y la ocultación de su valor en el reporte. |
| [container_smoke.sh](container_smoke.sh) | Compruebo los contenedores, sus restricciones de ejecución y el flujo de autenticación y consulta. |
| [deploy.sh](deploy.sh) | Publico en S3 el paquete aprobado, despliego la pila de aplicación y guardo sus salidas. |
| [smoke_aws.py](smoke_aws.py) | Consulto los nodos y targets del despliegue y pruebo frontend, salud, rechazo sin token y consulta autenticada. |

## Contexto de ejecución

Ejecuto estos scripts desde la raíz del repositorio, con las variables y los artefactos que prepara el workflow. `deploy.sh` utiliza el entorno de GitHub Actions y modifica recursos de AWS; no lo trato como una consulta de diagnóstico.

Mantengo el marcador de la autoprueba de secretos fuera del historial del proyecto. En la comprobación de AWS recupero la credencial solo para autenticar la petición y omito la contraseña y el token del registro.

[Vuelvo al flujo de despliegue](../README.md#despliegue).
