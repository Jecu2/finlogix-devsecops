#!/usr/bin/env bash
# Examino el historial con Gitleaks y guardo un reporte que oculta los valores detectados.
set -Eeuo pipefail

repositorio_finlogix=$(realpath "${1:-.}")
reporte_finlogix=${2:-"$repositorio_finlogix/dist/gitleaks.txt"}
mkdir -p "$(dirname "$reporte_finlogix")"

# Guardo la salida redactada y conservo el código de salida del escáner al usar tee.
docker run --rm -v "$repositorio_finlogix:/repo:ro" -w /repo \
  ghcr.io/gitleaks/gitleaks:v8.30.1 git --redact --verbose \
  2>&1 | tee "$reporte_finlogix"
