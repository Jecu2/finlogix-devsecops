"""Collect scoped AWS evidence; IAM write authorization uses simulation/dry-run only."""
import concurrent.futures
import datetime as dt
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path('dist/paso5')
OUT.mkdir(parents=True, exist_ok=True)
REPORT = {'account': '361420041325', 'region': 'us-east-1', 'changes_resources': False}


def aws(*args):
    proc = subprocess.run(['aws', *args, '--region', 'us-east-1', '--output', 'json',
                           '--no-cli-pager', '--cli-connect-timeout', '5',
                           '--cli-read-timeout', '25'], capture_output=True, text=True, timeout=90)
    if proc.returncode:
        codes = re.findall(r'\(([^()]+)\) when calling', proc.stderr)
        raise RuntimeError(codes[0] if codes else 'AWS_CLI_ERROR')
    return json.loads(proc.stdout)


def save():
    (OUT / 'evidencia_aws.json').write_text(json.dumps(REPORT, indent=2, ensure_ascii=False))


def emit(label, data):
    print(label + ': ' + json.dumps(data, ensure_ascii=False), flush=True)


identity = aws('sts', 'get-caller-identity')
if identity['Account'] != REPORT['account']:
    raise SystemExit('Cuenta distinta del proyecto: no continuar.')
REPORT['operator_arn'] = identity['Arn']
REPORT['timestamp_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
stack = aws('cloudformation', 'describe-stacks', '--stack-name', 'finlogix-app')['Stacks'][0]
outputs = {v['OutputKey']: v['OutputValue'] for v in stack['Outputs']}
group = aws('autoscaling', 'describe-auto-scaling-groups', '--auto-scaling-group-names',
            outputs['AutoScalingGroup'])['AutoScalingGroups'][0]
ids = [i['InstanceId'] for i in group['Instances'] if i['LifecycleState'] == 'InService']
if len(ids) != 2 or not all(re.fullmatch(r'i-[0-9a-f]+', i) for i in ids):
    raise SystemExit('Se requieren dos nodos InService del ASG del proyecto.')
data = aws('ec2', 'describe-instances', '--instance-ids', *ids)
nodes = [i for reservation in data['Reservations'] for i in reservation['Instances']]
REPORT['nodes'] = [{'id': i['InstanceId'], 'az': i['Placement']['AvailabilityZone'],
                    'public_ip': i.get('PublicIpAddress'), 'state': i['State']['Name']}
                   for i in nodes]
REPORT['target_groups'] = {}
for name in ['FrontendTargetGroup', 'BackendTargetGroup']:
    descriptions = aws('elbv2', 'describe-target-health', '--target-group-arn', outputs[name])
    REPORT['target_groups'][name] = [{'id': t['Target']['Id'], 'state': t['TargetHealth']['State']}
                                    for t in descriptions['TargetHealthDescriptions']]
REPORT['node_ingress'] = aws('ec2', 'describe-security-groups', '--group-ids',
                            outputs['NodeSecurityGroup'])['SecurityGroups'][0]['IpPermissions']
emit('NODOS Y DESTINOS', {'nodes': REPORT['nodes'], 'targets': REPORT['target_groups']})


def probe(node, port):
    url = 'http://{}:{}/{}'.format(node['public_ip'], port, 'health' if port == 8000 else '')
    try:
        with urllib.request.urlopen(url, timeout=4) as response:
            code = response.status
    except urllib.error.HTTPError as error:
        code = error.code
    except (urllib.error.URLError, TimeoutError, OSError):
        code = None
    return {'node': node['id'], 'port': port, 'http_status': code}


with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    futures = [executor.submit(probe, node, port) for node in REPORT['nodes']
               for port in [8000, 8080] if node['public_ip']]
    REPORT['direct_access'] = [f.result() for f in futures]
emit('ACCESO DIRECTO', REPORT['direct_access'])

remote = r'''set -eu
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_SECURITY_TOKEN
unset AWS_PROFILE AWS_DEFAULT_PROFILE
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
export AWS_CONFIG_FILE=/dev/null AWS_SHARED_CREDENTIALS_FILE=/dev/null
export AWS_EC2_METADATA_DISABLED=false
identidad=$(aws sts get-caller-identity --query Arn --output text)
echo "IDENTIDAD=$identidad"
case "$identidad" in arn:aws:sts::361420041325:assumed-role/LabRole/*) ;; *) exit 1 ;; esac
for puerto in 8000 8080; do
  ruta=/; [ "$puerto" != 8000 ] || ruta=/health
  codigo=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://127.0.0.1:$puerto$ruta")
  echo "CONTROL_LOCAL_$puerto=$codigo"
done
if resultado=$(aws iam get-credential-report --query ReportFormat --output text 2>&1); then
  echo 'IAM_GET_CREDENTIAL_REPORT=ALLOWED'
else
  case "$resultado" in *AccessDenied*) echo 'IAM_GET_CREDENTIAL_REPORT=DENIED';;
    *) echo 'IAM_GET_CREDENTIAL_REPORT=INCONCLUSIVE';; esac
fi
if resultado=$(aws ec2 create-vpc --cidr-block 10.250.0.0/16 --dry-run 2>&1); then
  echo 'EC2_CREATE_VPC=INCONCLUSIVE'
else
  case "$resultado" in *DryRunOperation*) echo 'EC2_CREATE_VPC=ALLOWED_DRY_RUN';;
    *UnauthorizedOperation*|*AccessDenied*) echo 'EC2_CREATE_VPC=DENIED_DRY_RUN';;
    *) echo 'EC2_CREATE_VPC=INCONCLUSIVE';; esac
fi
'''
command = aws('ssm', 'send-command', '--instance-ids', *ids,
              '--document-name', 'AWS-RunShellScript',
              '--comment', 'Paso 5: controles locales y permisos efectivos sin escribir recursos',
              '--parameters', json.dumps({'commands': [remote], 'executionTimeout': ['75']}))
command_id = command['Command']['CommandId']
REPORT['ssm_command_id'] = command_id
REPORT['runtime_checks'] = []
for instance in ids:
    invocation = None
    for attempt in range(25):
        try:
            invocation = aws('ssm', 'get-command-invocation', '--command-id', command_id,
                             '--instance-id', instance)
        except RuntimeError as error:
            if str(error) != 'InvocationDoesNotExist':
                raise
        if invocation and invocation['Status'] in ['Success', 'Failed', 'TimedOut', 'Cancelled']:
            break
        time.sleep(3)
    result = {'instance': instance, 'status': invocation['Status'] if invocation else 'UNKNOWN',
              'stdout': invocation.get('StandardOutputContent', '') if invocation else ''}
    REPORT['runtime_checks'].append(result)
    emit('SSM CONTROL LOCAL Y ROL', result)

profile = aws('iam', 'get-instance-profile', '--instance-profile-name', 'LabInstanceProfile')
role = profile['InstanceProfile']['Roles'][0]['Arn']
REPORT['iam_simulation'] = []
for action, resource in [('s3:DeleteBucket', 'arn:aws:s3:::finlogix-361420041325-us-east-1-artefactos'),
                         ('iam:PutRolePolicy', role)]:
    try:
        simulation = aws('iam', 'simulate-principal-policy', '--policy-source-arn', role,
                         '--action-names', action, '--resource-arns', resource,
                         '--context-entries',
                         'ContextKeyName=aws:RequestedRegion,ContextKeyValues=us-east-1,ContextKeyType=string')
        evaluation = simulation['EvaluationResults'][0]
        result = {'action': action, 'resource': resource, 'decision': evaluation['EvalDecision'],
                  'missing_context': evaluation.get('MissingContextValues', []),
                  'live_write_performed': False}
    except RuntimeError as error:
        result = {'action': action, 'error': str(error), 'live_write_performed': False}
    REPORT['iam_simulation'].append(result)
emit('SIMULACION IAM, NO LLAMADA DE ESCRITURA', REPORT['iam_simulation'])
save()

REPORT['cloudtrail'] = []
since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).isoformat()
known_instances = set(ids) | {'i-07534e3278d789247'}
for name in ['CreateChangeSet', 'ExecuteChangeSet', 'GetSecretValue', 'StopInstances']:
    events = aws('cloudtrail', 'lookup-events', '--lookup-attributes',
                 'AttributeKey=EventName,AttributeValue=' + name, '--start-time', since,
                 '--max-results', '50', '--no-paginate')['Events']
    for record in events:
        event = json.loads(record['CloudTrailEvent'])
        params = event.get('requestParameters') or {}
        response = event.get('responseElements') or {}
        scope = json.dumps({'params': params, 'response': response, 'resources': event.get('resources')})
        relevant = ('finlogix' in scope) if name != 'StopInstances' else any(i in scope for i in known_instances)
        if not relevant:
            continue
        REPORT['cloudtrail'].append({'event_id': event.get('eventID'), 'utc': event.get('eventTime'),
            'event': event.get('eventName'), 'actor': (event.get('userIdentity') or {}).get('arn'),
            'stack': params.get('stackName') or response.get('stackId'),
            'changeset': response.get('id') or params.get('changeSetName'),
            'secret_id': params.get('secretId') if name == 'GetSecretValue' else None,
            'error_code': event.get('errorCode'), 'error_message': event.get('errorMessage')})
emit('EVENTOS CLOUDTRAIL DEL PROYECTO', REPORT['cloudtrail'])
REPORT['trail_status'] = aws('cloudtrail', 'get-trail-status', '--name', 'finlogix-audit',
    '--query', '{IsLogging:IsLogging,LatestDeliveryTime:LatestDeliveryTime,LatestDeliveryError:LatestDeliveryError}')
REPORT['root_stack_events'] = aws('cloudformation', 'describe-stack-events', '--stack-name', 'finlogix-app',
    '--max-items', '400', '--query', "StackEvents[?ResourceType=='AWS::CloudFormation::Stack'].{UTC:Timestamp,Status:ResourceStatus,Stack:LogicalResourceId}")
emit('HISTORIAL DE LA PILA', REPORT['root_stack_events'])
save()

findings = []
if any('EC2_CREATE_VPC=ALLOWED_DRY_RUN' in r['stdout'] for r in REPORT['runtime_checks']):
    findings.append('LabRole conserva ec2:CreateVpc: minimo privilegio no acreditado.')
if any(r['status'] != 'Success' for r in REPORT['runtime_checks']):
    findings.append('Control SSM incompleto en al menos un nodo.')
if len(REPORT['direct_access']) != 4 or any(r['http_status'] is not None for r in REPORT['direct_access']):
    findings.append('Aislamiento directo no acreditado en cuatro intentos.')
REPORT['findings'] = findings
save()
emit('HALLAZGOS, SIN MODIFICAR EL ROL', findings)
raise SystemExit(1 if findings else 0)
