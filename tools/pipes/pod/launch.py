# Rent one pipeline pod on RunPod (GraphQL; rest.runpod.io is not reachable from the cloud container).
#   RUNPOD_API_KEY=... python3 launch.py NAME [GPU ids comma list]
# The pod runs pod/boot.sh from the public branch, which follows pod/queue.txt. Terminate: python3 launch.py --kill ID
import json, os, sys, urllib.request
KEY = os.environ['RUNPOD_API_KEY']
BR = 'claude/project-thread-hukg42'
SRC = os.environ.get('SRC_BRANCH', BR)   # tribe a7y1xc: pods run this branch's boot.sh + queue; results still go to agole BR


def gql(q, v=None):
  req = urllib.request.Request('https://api.runpod.io/graphql', json.dumps({'query': q, 'variables': v or {}}).encode(),
                               {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY})
  return json.loads(urllib.request.urlopen(req, timeout=60).read())


if sys.argv[1] == '--kill':
  print(gql('mutation($i:PodTerminateInput!){podTerminate(input:$i)}', {'i': {'podId': sys.argv[2]}})); sys.exit()
name = sys.argv[1]
if not name.isalnum(): sys.exit("pod name must be letters/digits (got %r)" % name)
gpus = (sys.argv[2] if len(sys.argv) > 2 else 'NVIDIA RTX A6000,NVIDIA L40S,NVIDIA RTX 6000 Ada Generation,NVIDIA A100 80GB PCIe').split(',')
boot = 'https://raw.githubusercontent.com/durgamupala/turnwater-dev/%s/tools/pipes/pod/boot.sh' % SRC
# 20 Dec: ONLY and ONLY_ALL are one filter (boot.sh/jobfilter.sh), sent base64 only (raw '|' in pod env got mangled).
FILT = '|'.join(x for x in (os.environ.get('ONLY_ALL', ''), os.environ.get('ONLY', '')) if x)
# 20 Dec: two threads launched 'p102' at once; both wrote pipes/p102 and one was killed for the other's output.
_live = gql('query{myself{pods{name desiredStatus}}}').get('data', {}).get('myself', {}).get('pods', [])
if any(p['name'] == 'tw-pipe-' + name for p in _live) and not os.environ.get('ALLOW_SAME_NAME'):
  sys.exit("a live pod is already named tw-pipe-%s: pick a new name (and log it in agole pipes/LIVE.txt)" % name)
print('filter:', FILT or '<none: all queues>')
for g in gpus:
  inp = {'cloudType': 'SECURE', 'gpuCount': 1, 'gpuTypeId': g, 'name': 'tw-pipe-' + name, 'containerDiskInGb': int(os.environ.get('DISK', '250')), 'volumeInGb': 0,
         # 16 Dec: the image needs CUDA 12.8; hosts with older drivers never start the container (p69-p71 A4000: 0% CPU, no push)
         # allowedCudaVersions (an exact list) matched no host at all; minCudaVersion is what dstack uses for the same need
         'minCudaVersion': os.environ.get('MIN_CUDA', '12.8'),
         'imageName': 'runpod/pytorch:2.8.0-py3.11-cuda12.8.1-cudnn-devel-ubuntu22.04', 'startSsh': False,
         'dockerArgs': 'bash -c "curl -sL %s -o /boot.sh && bash /boot.sh"' % boot,
         'env': [{'key': 'GH1', 'value': '{{ RUNPOD_SECRET_veyra_github }}'}, {'key': 'GH2', 'value': '{{ RUNPOD_SECRET_veyra_epic_github }}'},
                 {'key': 'SRC_BRANCH', 'value': SRC}, {'key': 'OUT_BRANCH', 'value': BR}, {'key': 'POD', 'value': name},
                 {'key': 'KILL', 'value': os.environ.get('KILL', '14400')}, {'key': 'HF_HUB_ENABLE_HF_TRANSFER', 'value': '1'}, {'key': 'ONLY_ALL_B64', 'value': __import__('base64').b64encode(FILT.encode()).decode()}, {'key': 'FILTERED', 'value': '1' if FILT else '0'}, {'key': 'JOB_TIMEOUT', 'value': os.environ.get('JOB_TIMEOUT', '3600')}]}
  r = gql('mutation($i:PodFindAndDeployOnDemandInput){podFindAndDeployOnDemand(input:$i){id costPerHr machine{gpuDisplayName}}}', {'i': inp})
  if r.get('data') and r['data'].get('podFindAndDeployOnDemand'):
    print(json.dumps(r['data']['podFindAndDeployOnDemand'])); break
  print(g, 'unavailable:', json.dumps(r.get('errors'))[:200])
