# Launch the own-pod hair job (pod_hair.sh) on one GPU: RUNPOD_API_KEY=... python3 pod_hair_launch.py NAME | --kill ID
import json, os, sys, urllib.request
KEY = os.environ['RUNPOD_API_KEY']; SRC = os.environ.get('SRC_BRANCH', 'claude/project-thread-hliyk4'); OUT = 'claude/project-thread-hukg42'
def gql(q, v=None):
  r = urllib.request.Request('https://api.runpod.io/graphql', json.dumps({'query': q, 'variables': v or {}}).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY})
  return json.loads(urllib.request.urlopen(r, timeout=60).read())
if sys.argv[1] == '--kill': print(gql('mutation($i:PodTerminateInput!){podTerminate(input:$i)}', {'i': {'podId': sys.argv[2]}})); sys.exit()
name = sys.argv[1]; assert name.isalnum()
boot = 'https://raw.githubusercontent.com/durgamupala/turnwater-dev/%s/tools/pipes/humans/hair/pod_hair.sh' % SRC
for g in (sys.argv[2] if len(sys.argv) > 2 else 'NVIDIA RTX A6000,NVIDIA L40S,NVIDIA RTX 6000 Ada Generation').split(','):
  inp = {'cloudType': 'SECURE', 'gpuCount': 1, 'gpuTypeId': g, 'name': 'tw-hair-' + name, 'containerDiskInGb': 60, 'volumeInGb': 0, 'minCudaVersion': '12.8',
         'imageName': 'runpod/pytorch:2.8.0-py3.11-cuda12.8.1-cudnn-devel-ubuntu22.04', 'startSsh': False,
         'dockerArgs': 'bash -c "curl -sL %s -o /boot.sh && bash /boot.sh"' % boot,
         'env': [{'key': 'GH1', 'value': '{{ RUNPOD_SECRET_veyra_github }}'}, {'key': 'GH2', 'value': '{{ RUNPOD_SECRET_veyra_epic_github }}'},
                 {'key': 'SRC_BRANCH', 'value': SRC}, {'key': 'OUT_BRANCH', 'value': OUT}, {'key': 'POD', 'value': name}, {'key': 'KILL', 'value': '7200'},
                 {'key': 'NVIDIA_DRIVER_CAPABILITIES', 'value': 'all'}]}
  r = gql('mutation($i:PodFindAndDeployOnDemandInput){podFindAndDeployOnDemand(input:$i){id costPerHr machine{gpuDisplayName}}}', {'i': inp})
  if r.get('data') and r['data'].get('podFindAndDeployOnDemand'): print(json.dumps(r['data']['podFindAndDeployOnDemand'])); break
  print(g, 'unavailable:', json.dumps(r.get('errors'))[:200])
