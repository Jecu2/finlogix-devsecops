#!/usr/bin/env bash
set -Eeuo pipefail

repositorio_finlogix=$(realpath "${1:-.}")
reporte_finlogix=${2:-"$repositorio_finlogix/dist/gitleaks.txt"}
mkdir -p "$(dirname "$reporte_finlogix")"

# El reporte usa la salida redactada; el codigo del escaner atraviesa tee.
docker run --rm -v "$repositorio_finlogix:/repo:ro" -w /repo \
  ghcr.io/gitleaks/gitleaks:v8.30.1 git --redact --verbose \
  2>&1 | tee "$reporte_finlogix"
