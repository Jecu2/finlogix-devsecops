#!/usr/bin/env bash
# Compruebo el rechazo de un secreto sintético y la ocultación de su valor en el reporte.
set -Eeuo pipefail

scripts_finlogix=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
prueba_finlogix=$(mktemp -d)
trap 'rm -rf -- "$prueba_finlogix"' EXIT

# Genero el marcador en un repositorio Git temporal, fuera del proyecto.
python3 - "$prueba_finlogix" <<'PY'
import random
import string
import sys
from pathlib import Path

value = "gh" + "p_" + "".join(random.SystemRandom().sample(string.ascii_letters + string.digits, 36))
Path(sys.argv[1], "fixture.txt").write_text('marcador_ci = "' + value + '"\n')
PY
git -C "$prueba_finlogix" init -q
git -C "$prueba_finlogix" -c user.name=FinLogix-CI -c user.email=ci@example.invalid \
  add fixture.txt
git -C "$prueba_finlogix" -c user.name=FinLogix-CI -c user.email=ci@example.invalid \
  commit -q -m 'Caso sintetico aislado para probar el gate'

if bash "$scripts_finlogix/scan_secrets.sh" "$prueba_finlogix" "$prueba_finlogix/gitleaks.txt" >/dev/null 2>&1; then
  echo 'ERROR: el gate acepto el caso sintetico.'
  exit 1
else
  salida_finlogix=$?
fi
[ "$salida_finlogix" -eq 1 ] || {
  echo 'ERROR: fallo de ejecucion distinto del rechazo esperado.'
  exit 1
}

python3 - "$prueba_finlogix" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
value = (root / "fixture.txt").read_text().split('"')[1]
report = (root / "gitleaks.txt").read_text()
if value in report or "REDACTED" not in report or "github-pat" not in report:
    raise SystemExit("ERROR: no se acredito deteccion con reporte redactado.")
print("Autoprueba aprobada: coincidencia sintetica rechazada con salida 1 y reporte redactado.")
PY
