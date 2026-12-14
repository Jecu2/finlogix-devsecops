# Evidencias de implementación y validación

En esta carpeta conservo las referencias que permiten contrastar los resultados del pipeline y del despliegue con los controles configurados.

| Documento | Para qué lo uso |
| --- | --- |
| [evidencias_devsecops.md](evidencias_devsecops.md) | Registro ejecuciones, commits, gates, imágenes, despliegue, prueba de bloqueo y limitaciones pendientes. |

Distingo una ejecución de CI aprobada de un despliegue realizado en AWS. También separo la prueba negativa esperada de Gitleaks de las ejecuciones que deben terminar correctamente.

Identifico la fecha y el alcance de cada resultado. No utilizo un estado saludable para afirmar que validé continuidad sin interrupciones, RTO, RPO o cumplimiento integral de NIST.

Mantengo visibles las brechas de mínimo privilegio, MFA, HTTPS y notificación de alarmas que todavía no he acreditado como resueltas. Registro únicamente metadatos y resultados, sin valores de secretos ni tokens.

[Vuelvo a la guía general](../README.md).
