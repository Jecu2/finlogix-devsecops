import ipaddress
import os
import re

network = ipaddress.ip_network(os.environ["CLIENT_CIDR"], strict=True)
if network.version != 4 or network.prefixlen != 32 or not network.network_address.is_global:
    raise SystemExit("client_cidr debe ser tu IPv4 publica real seguida de /32; no uses el valor de ejemplo")
mode = os.environ["IDENTITY_MODE"]
if mode not in {"managed", "existing"}:
    raise SystemExit("identity_mode invalido")
if not re.fullmatch(r"[A-Za-z0-9+=,.@_-]{1,128}", os.environ["EXISTING_PROFILE"]):
    raise SystemExit("Nombre de perfil IAM invalido")
certificate = os.environ.get("CERTIFICATE_ARN", "")
hostname = os.environ.get("PUBLIC_HOSTNAME", "")
if bool(certificate) != bool(hostname):
    raise SystemExit("Para HTTPS debes proporcionar certificado ACM y dominio juntos")
if certificate and not re.fullmatch(r"arn:aws:acm:us-east-1:\d{12}:certificate/[a-f0-9-]+", certificate):
    raise SystemExit("Certificado ACM invalido o de otra region")
if hostname and not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?", hostname):
    raise SystemExit("Dominio invalido")
if mode == "existing":
    print("ADVERTENCIA: reutilizar un perfil Academy NO acredita minimo privilegio. Debe registrarse la excepcion y revisar sus permisos.")
if not certificate:
    print("DEMO HTTP: acceso limitado por IP, datos ficticios y credencial generada; falta TLS para uso real.")
