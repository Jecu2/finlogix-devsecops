# Infraestructura de FinLogix en AWS

En esta carpeta defino los recursos de AWS mediante CloudFormation para reproducir su creación y actualización.

| Plantilla | Pila | Para qué la uso |
| --- | --- | --- |
| [bootstrap.yaml](bootstrap.yaml) | `finlogix-base` | Configuro buckets S3 privados, cifrados y versionados, el secreto de la aplicación, CloudTrail y el perfil de ejecución según el modo de identidad. |
| [template.yaml](template.yaml) | `finlogix-app` | Configuro la VPC, subredes, ALB, Target Groups, Security Groups y dos nodos que ejecutan los contenedores. |
| [monitoring.yaml](monitoring.yaml) | `finlogix-monitoring` | Defino alarmas de capacidad saludable para frontend y backend. |

## Red y cómputo

Uso la VPC `10.20.0.0/16` en `us-east-1`, con nodos en `us-east-1a` y `us-east-1b`. Ejecuto frontend y backend en cada nodo. Dirijo el tráfico mediante el ALB y permito la entrada a los puertos 8000 y 8080 de los nodos únicamente desde su Security Group.

Las subredes de aplicación tienen ruta pública; aplico el aislamiento con Security Groups encadenados. No las describo como privadas. Configuro discos cifrados, IMDSv2 obligatorio y contenedores no-root con raíz de solo lectura y capacidades eliminadas.

## Identidad, secretos y operación

En Academy reutilizo `LabInstanceProfile` mediante el modo `existing`. No considero ese perfil una prueba de mínimo privilegio: mantengo documentados los permisos amplios de `LabRole`. Reservo el modo `managed` para una cuenta que autorice crear y asignar el perfil propio.

Obtengo los recursos desplegados desde las salidas de las pilas, incluida `ServiceUrl`. Para HTTPS necesito un certificado válido y un dominio; la demostración actual utiliza HTTP restringido por IP.

Valido las tres plantillas desde CI. El workflow despliega las pilas base y aplicación; la pila de monitoreo tiene su gestión separada y todavía no incluye acciones de notificación.

[Vuelvo a la guía de despliegue](../README.md#despliegue).
