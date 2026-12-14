# LogixPortal

En este componente presento el acceso y las consultas del portal web. Sirvo HTML, JavaScript y CSS con Nginx en el puerto 8080, con usuario `101:101`.

| Archivo | Para qué lo uso |
| --- | --- |
| [index.html](index.html) | Organizo el formulario de acceso, los botones y el resultado de las consultas. |
| [app.js](app.js) | Envío el login, mantengo el token en memoria y realizo las peticiones a la API. |
| [style.css](style.css) | Defino la presentación del portal. |
| [nginx.conf](nginx.conf) | Configuro Nginx y las cabeceras de seguridad. |
| [Dockerfile](Dockerfile) | Construyo el contenedor y defino su usuario, puerto y comprobación de salud. |

## Cómo consulto las liquidaciones

Abro el portal por el DNS del ALB, inicio sesión y pulso **Consultar liquidaciones**. Desde JavaScript envío el token en la cabecera `Authorization`.

Si abro `/api/v1/liquidaciones` directamente en la barra del navegador, no envío esa cabecera y recibo HTTP 401. Uso el botón del portal para realizar la consulta autenticada.

Mantengo el token únicamente en memoria. Al recargar la página vuelvo a iniciar sesión; tampoco puedo consultar con un token que haya vencido a los 15 minutos. Borro el campo de contraseña después de cada intento de login.

El ALB dirige `/` al frontend y `/api/*` y `/health` al backend. En la configuración actual uso HTTP restringido por IP para datos ficticios; HTTPS sigue pendiente.

[Vuelvo a la arquitectura general](../README.md).
