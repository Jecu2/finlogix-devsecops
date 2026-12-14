"""Verifico los nodos, los targets y las rutas del despliegue en AWS.

Compruebo salud y autenticación por el ALB sin imprimir contraseñas ni tokens.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path


def aws(*args):
    result = subprocess.run(["aws", *args, "--output", "json"], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


outputs = {x["OutputKey"]: x["OutputValue"] for x in json.loads(Path("dist/deployment.json").read_text())}
for attempt in range(60):
    groups = [aws("elbv2", "describe-target-health", "--target-group-arn", outputs[name])["TargetHealthDescriptions"]
              for name in ["FrontendTargetGroup", "BackendTargetGroup"]]
    if all(len(group) == 2 and all(target["TargetHealth"]["State"] == "healthy" for target in group) for group in groups):
        break
    time.sleep(5)
else:
    raise SystemExit("No se acreditaron dos targets healthy en ambos grupos; revisar EC2/Target Groups")

instances = aws("autoscaling", "describe-auto-scaling-groups", "--auto-scaling-group-names", outputs["AutoScalingGroup"])["AutoScalingGroups"][0]["Instances"]
zones = {item["AvailabilityZone"] for item in instances if item["LifecycleState"] == "InService"}
if zones != {"us-east-1a", "us-east-1b"}:
    raise SystemExit("Falta acreditar un nodo InService en cada AZ exigida")
print("Nodos InService:", [{"id": i["InstanceId"], "az": i["AvailabilityZone"]} for i in instances])

base = outputs["ServiceUrl"]
for path in ["/", "/health"]:
    with urllib.request.urlopen(base + path, timeout=10) as response:
        if response.status != 200:
            raise SystemExit("Fallo HTTP en " + path)
print("Frontend y /health: HTTP 200")
try:
    urllib.request.urlopen(base + "/api/v1/liquidaciones", timeout=10)
    raise SystemExit("La consulta protegida admitio una peticion sin token")
except urllib.error.HTTPError as error:
    if error.code != 401:
        raise
print("Liquidaciones sin token: HTTP 401")

secret_arn = aws("cloudformation", "describe-stacks", "--stack-name", "finlogix-base", "--query", "Stacks[0].Outputs[?OutputKey=='SecretArn'].OutputValue | [0]")
credential = json.loads(aws("secretsmanager", "get-secret-value", "--secret-id", secret_arn)["SecretString"])
login = urllib.request.Request(base + "/api/v1/auth/login", data=json.dumps(credential).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(login, timeout=10) as response:
    token = json.load(response)["access_token"]
authenticated = urllib.request.Request(base + "/api/v1/liquidaciones", headers={"Authorization": "Bearer " + token})
with urllib.request.urlopen(authenticated, timeout=10) as response:
    assert response.status == 200
print("Login y liquidaciones autenticadas: HTTP 200; credenciales y token omitidos del registro")
