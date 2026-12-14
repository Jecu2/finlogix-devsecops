# Pruebas de la API

En [test_api.py](test_api.py) ejecuto ocho pruebas locales del backend con credenciales temporales de prueba y un servidor HTTP en la interfaz de loopback.

Compruebo estos casos:

1. `/health` responde sin autenticación.
2. Rechazo una consulta de liquidaciones sin token.
3. Inicio sesión y consulto liquidaciones con un token válido.
4. Rechazo una contraseña incorrecta.
5. Rechazo un cuerpo de login mal formado.
6. Rechazo un token manipulado.
7. Rechazo un token vencido.
8. Valido el mismo token en dos instancias de la aplicación que comparten el secreto.

## Cómo las ejecuto

Desde la raíz del repositorio utilizo:

```bash
python3 -m unittest discover -s tests -v
```

Uso la biblioteca estándar de Python; estas pruebas no necesitan credenciales de AWS. La continuidad que compruebo aquí corresponde al token entre dos instancias de la aplicación, no a una detención real de EC2. No utilizo este resultado para acreditar failover Multi-AZ, rendimiento con carga ni RTO/RPO.

[Vuelvo a la guía general](../README.md).
