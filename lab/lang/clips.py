"""Short listening samples of every language for the owner, from what the game loads: the same short scene in each. python3 clips.py"""
import json,base64,subprocess,os
N=dict(ar='Arabic',zh='Mandarin',es='Spanish',fr='French',pt='Portuguese',hi='Hindi',bn='Bengali',mr='Marathi',te='Telugu',ta='Tamil',gu='Gujarati')
G='/home/user/turnwater-dev/game/public/'; D='/mnt/project-files/turnwater/languages/everyday_28dec/'; os.makedirs(D, exist_ok=True)
K=['teller_you_can_stop_a_bullet_in_the_air','hero_hungry','bram_hello','hero_bread','bram_take','hero_thanks','bram_eat','hero_ghost','hero_where','pia_what','hero_stood','pia_who','tove_morning']
for l,n in list(N.items())+[('en','English')]:
    v=json.load(open(f'{G}lang/voice_{l}.json')) if l!='en' else None; a=[];f='';i=0
    for k in K:
        p=f'/tmp/c_{i}.mp3'
        if v: open(p,'wb').write(base64.b64decode(v[k]))
        else: p=f'{G}audio/voice/{k}.mp3' if os.path.exists(f'{G}audio/voice/{k}.mp3') else f'{G}audio/voice/{k.split("_",1)[1]}.mp3'
        a+=['-i',p]; f+=f'[{i}]aresample=24000,apad=pad_dur=0.5[a{i}];'; i+=1
    subprocess.run(['ffmpeg','-v','error','-y',*a,'-filter_complex',f+''.join(f'[a{j}]' for j in range(i))+f'concat=n={i}:v=0:a=1','-b:a','96k',D+n+'.mp3'],check=False); print(n,subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',D+n+'.mp3'],capture_output=True,text=True).stdout.strip())
