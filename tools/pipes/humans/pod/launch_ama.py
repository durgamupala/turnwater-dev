import json, os, sys, urllib.request
K=os.environ['RUNPOD_API_KEY']; name=sys.argv[1]
def gql(q,v=None):
  return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.runpod.io/graphql',json.dumps({'query':q,'variables':v or {}}).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K}),timeout=60).read())
boot='https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-ku2jai/tools/pipes/humans/pod/ama_boot.sh'
for g in ['NVIDIA RTX A6000','NVIDIA L40S','NVIDIA RTX 6000 Ada Generation']:
  inp={'cloudType':'SECURE','gpuCount':1,'gpuTypeId':g,'name':'tw-face-'+name,'containerDiskInGb':80,'volumeInGb':0,'minCudaVersion':'12.8',
       'imageName':'runpod/pytorch:2.8.0-py3.11-cuda12.8.1-cudnn-devel-ubuntu22.04','startSsh':False,
       'dockerArgs':'bash -c "curl -sL %s -o /ama_boot.sh && bash /ama_boot.sh"'%boot,
       'env':[{'key':'GH1','value':'{{ RUNPOD_SECRET_veyra_github }}'},{'key':'GH2','value':'{{ RUNPOD_SECRET_veyra_epic_github }}'},{'key':'POD','value':name},{'key':'KILL','value':os.environ.get('KILL','10800')}]}
  r=gql('mutation($i:PodFindAndDeployOnDemandInput){podFindAndDeployOnDemand(input:$i){id costPerHr machine{gpuDisplayName}}}',{'i':inp})
  if r.get('data') and r['data'].get('podFindAndDeployOnDemand'): print(json.dumps(r['data']['podFindAndDeployOnDemand'])); break
  print(g,'unavailable',json.dumps(r.get('errors'))[:200])
