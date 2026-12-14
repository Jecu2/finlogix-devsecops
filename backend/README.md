# LogixPay-API

En este componente implemento la API REST de demostración para consultar liquidaciones mediante autenticación. Uso datos ficticios, sin conexión con pagos reales ni una base de datos financiera.

| Archivo | Para qué lo uso |
| --- | --- |
| [app.py](app.py) | Atiendo las rutas HTTP, valido las credenciales y compruebo los tokens. |
| [Dockerfile](Dockerfile) | Construyo la imagen Python Alpine y ejecuto la API con usuario `10001:10001` en el puerto 8000. |

## Rutas

| Método | Ruta | Comportamiento |
| --- | --- | --- |
| GET | `/health` | Devuelvo el estado de salud y el nodo que responde, sin exigir autenticación. |
| POST | `/api/v1/auth/login` | Valido el JSON de acceso y emito un token temporal si las credenciales son correctas. |
| GET | `/api/v1/liquidaciones` | Exijo un token Bearer válido; rechazo las peticiones sin token con HTTP 401. |

## Credenciales y tokens

Leo el secreto desde el archivo indicado por `APP_SECRET_FILE`, cuyo valor predeterminado es `/run/secrets/app.json`. Obtengo ese archivo desde Secrets Manager durante el arranque del host y lo monto en modo de solo lectura; no incluyo la contraseña en la imagen.

Uso un token firmado con HMAC y vigencia de 15 minutos. Compruebo su firma, el usuario y la expiración en cada consulta protegida. Al compartir la credencial de la aplicación entre ambos nodos, puedo validar el token en cualquiera de ellos.

Registro método, ruta, estado y nodo, sin imprimir cuerpos de acceso, contraseñas ni cabeceras de autorización. La API es monousuario; todavía necesito autorización por cliente para utilizar datos reales.

[Vuelvo a la arquitectura general](../README.md).
