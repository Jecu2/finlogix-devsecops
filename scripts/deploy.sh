#!/usr/bin/env bash
set -Eeuo pipefail
output_of() {
  aws cloudformation describe-stacks --stack-name finlogix-base \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue | [0]" --output text
}
artifact_bucket=$(output_of ArtifactBucketName)
secret_arn=$(output_of SecretArn)
instance_profile=$(output_of InstanceProfileName)
release_key="releases/$GITHUB_SHA-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT/containers.tgz"
release_checksum=$(sha256sum dist/containers.tgz | cut -d ' ' -f 1)
runner_ip=$(curl --fail --silent --show-error --retry 3 https://checkip.amazonaws.com | tr -d '\r\n')
export RUNNER_IP="$runner_ip"
python3 - <<'PY'
import ipaddress, os
address = ipaddress.ip_address(os.environ['RUNNER_IP'])
if address.version != 4 or not address.is_global:
    raise SystemExit('No se pudo determinar una IPv4 publica del runner')
PY
aws s3 cp dist/containers.tgz "s3://$artifact_bucket/$release_key" --only-show-errors --sse AES256
aws cloudformation deploy \
  --stack-name finlogix-app \
  --template-file infra/template.yaml \
  --no-fail-on-empty-changeset \
  --parameter-overrides \
  "ArtifactBucketName=$artifact_bucket" \
  "ReleaseKey=$release_key" \
  "ReleaseSha256=$release_checksum" \
  "ImageTag=$GITHUB_SHA" \
  "SecretArn=$secret_arn" \
  "InstanceProfileName=$instance_profile" \
  "ClientCidr=$CLIENT_CIDR" \
  "RunnerCidr=$runner_ip/32" \
  "CertificateArn=$CERTIFICATE_ARN" \
  "PublicHostname=$PUBLIC_HOSTNAME"
aws cloudformation describe-stacks --stack-name finlogix-app --query 'Stacks[0].Outputs' --output json > dist/deployment.json
python3 - <<'PY'
import json, os
from pathlib import Path
outputs = {item['OutputKey']: item['OutputValue'] for item in json.loads(Path('dist/deployment.json').read_text())}
print('URL del servicio:', outputs['ServiceUrl'])
with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as summary:
    summary.write('### Despliegue FinLogix\n\n')
    summary.write('URL: ' + outputs['ServiceUrl'] + '\n\n')
    summary.write('Comprobar ambos Target Groups antes de registrar evidencia.\n')
PY
