"""Rents the machine for sculpt_boot.sh (RUNPOD_API_KEY), or: --kill ID, --state"""
import json, os, sys, urllib.request
def gql(q, v=None): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.runpod.io/graphql', json.dumps({'query': q, 'variables': v or {}}).encode(), {'Content-Type': 'application/json', 'User-Agent': 'curl/8', 'Authorization': 'Bearer ' + os.environ['RUNPOD_API_KEY']}), timeout=60).read())
if sys.argv[1:2] == ['--kill']: print(gql('mutation($i:PodTerminateInput!){podTerminate(input:$i)}', {'i': {'podId': sys.argv[2]}})); sys.exit()
if sys.argv[1:2] == ['--state']: print(gql('{myself{clientBalance currentSpendPerHr pods{id name desiredStatus costPerHr runtime{uptimeInSeconds gpus{gpuUtilPercent}}}}}')['data']['myself']); sys.exit()
boot = 'https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-jgerbs/tools/game/sandbags/sculpt_boot.sh'
for g in ['NVIDIA RTX A6000', 'NVIDIA A40', 'NVIDIA RTX PRO 4500 Blackwell']:
    r = gql('mutation($i:PodFindAndDeployOnDemandInput){podFindAndDeployOnDemand(input:$i){id costPerHr machine{gpuDisplayName}}}', {'i': {'cloudType': 'SECURE', 'gpuCount': 1, 'gpuTypeId': g, 'name': 'tw-sandbags', 'containerDiskInGb': 120, 'volumeInGb': 0, 'minCudaVersion': '12.8', 'imageName': 'runpod/pytorch:2.8.0-py3.11-cuda12.8.1-cudnn-devel-ubuntu22.04', 'startSsh': False,
        'dockerArgs': f'bash -c "curl -sL {boot} -o /boot.sh && bash /boot.sh"', 'env': [{'key': 'GH1', 'value': '{{ RUNPOD_SECRET_veyra_github }}'}, {'key': 'GH2', 'value': '{{ RUNPOD_SECRET_veyra_epic_github }}'}, {'key': 'KILL', 'value': '4800'}]}})
    if (r.get('data') or {}).get('podFindAndDeployOnDemand'): print(r['data']['podFindAndDeployOnDemand']); break
    print(g, json.dumps(r.get('errors'))[:200])
