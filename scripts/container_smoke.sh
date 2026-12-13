#!/usr/bin/env bash
set -Eeuo pipefail
test_dir=$(mktemp -d)
cleanup() {
  docker rm -f finlogix-test-frontend finlogix-test-backend >/dev/null 2>&1 || true
  rm -rf -- "$test_dir"
}
trap cleanup EXIT
export TEST_SECRET_PATH="$test_dir/app.json"
python3 - <<'PY'
import json, os, secrets
from pathlib import Path
path=Path(os.environ['TEST_SECRET_PATH'])
path.write_text(json.dumps({'username': 'ci-user', 'password': secrets.token_urlsafe(32)}))
path.chmod(0o444)
PY
docker run -d --name finlogix-test-backend --user 10001:10001 \
  --read-only --cap-drop ALL --security-opt no-new-privileges:true \
  --pids-limit 128 --memory 192m --tmpfs /tmp:rw,noexec,nosuid,size=16m \
  --mount "type=bind,source=$test_dir/app.json,target=/run/secrets/app.json,readonly" \
  -p 127.0.0.1:18000:8000 "finlogix-backend:$IMAGE_TAG"
docker run -d --name finlogix-test-frontend --user 101:101 \
  --read-only --cap-drop ALL --security-opt no-new-privileges:true \
  --pids-limit 128 --memory 128m --tmpfs /tmp:rw,noexec,nosuid,size=32m,mode=1777 \
  -p 127.0.0.1:18080:8080 "finlogix-frontend:$IMAGE_TAG"
python3 - <<'PY'
import json, os, time, urllib.request
from pathlib import Path
for attempt in range(30):
    try:
        for url in ['http://127.0.0.1:18080/', 'http://127.0.0.1:18000/health']:
            with urllib.request.urlopen(url, timeout=2) as response:
                assert response.status == 200
        break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit('Los contenedores no iniciaron con la configuracion endurecida')
credential=json.loads(Path(os.environ['TEST_SECRET_PATH']).read_text())
req=urllib.request.Request('http://127.0.0.1:18000/api/v1/auth/login', data=json.dumps(credential).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=3) as response:
    token=json.load(response)['access_token']
req=urllib.request.Request('http://127.0.0.1:18000/api/v1/liquidaciones',headers={'Authorization': 'Bearer '+token})
with urllib.request.urlopen(req,timeout=3) as response:
    assert response.status == 200
print('Contenedores endurecidos operativos; login y consulta protegida correctos')
PY
test "$(docker exec finlogix-test-frontend id -u)" = 101
test "$(docker exec finlogix-test-backend id -u)" = 10001
