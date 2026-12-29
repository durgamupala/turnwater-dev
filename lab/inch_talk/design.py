"""Invents the voices of the new people from a written description (Qwen3-TTS VoiceDesign, Apache 2.0): nobody's real voice."""
import torch,soundfile as sf,time,numpy as np,os,sys
from qwen_tts import Qwen3TTSModel
V={
'theo':("Young man of twenty-two. Bright, warm tenor, fast and talkative, a smile in every word, runs his sentences together, cheeky and lovable, light everyday British accent, natural conversation, close microphone, dry recording without echo.",
 "No, listen, listen, it was the best soup anybody ever made, and I'm not saying that because it was mine, well, I am, but ask anybody, ask the goat, the goat had two bowls!"),
'adam':("Man of twenty-six. Flat, exact, dry baritone, slightly nasal, even rhythm, never raises his voice, serious and precise like somebody reading out measurements, everyday British accent, natural, close microphone, dry recording without echo.",
 "The plank is two metres and four centimetres. The gap is two metres and six. So it does not fit. It will not fit if you push it, either."),
'jonas':("Boy of nineteen. Soft, light, thin young voice, shy and hesitant, quiet, with small pauses, tired and sincere, slight country accent, natural, close microphone, dry recording without echo.",
 "I was only told to stand here. Nobody said what for. I can go, if you want. I just don't know where I would go to."),
'armband':("Man of fifty-five. Gruff, hoarse, bored bass voice, a market porter, short sentences, grumbling, everyday working accent, natural, close microphone, dry recording without echo.",
 "Next. Come on, I haven't got all day. Small ones on the left, big ones on the right. Don't ask me why. I only carry the basket."),
'woman1':("Woman of forty-five. Strong, bright, indignant alto voice, quick, quarrelling with a neighbour, everyday working accent, natural, close microphone, dry recording without echo.",
 "You always say that! Every single year you say that, and every single year I am the one who has to come and fetch it back again!"),
'woman2':("Woman of fifty. Low, dry, smoky voice, slow and sarcastic, not impressed by anybody, everyday accent, natural, close microphone, dry recording without echo.",
 "Of course you did. And who carried it home in the rain? I did. You were asleep, with your mouth open, as I remember."),
'guard':("Man of forty. Deep, calm, tired, solid voice, a town watchman, kind but firm, unhurried, everyday country accent, natural, close microphone, dry recording without echo.",
 "The road is closed tonight. I know, I know. Everybody has somebody on the other side. Come back in the morning, and we'll see."),
'brandt':("Old man of seventy. Cracked, high, wheezy, angry voice, an outraged gardener shouting over a wall, everyday accent, natural, dry recording without echo.",
 "Who was that? I can see you! I have been growing those since April! Do you know how long April was? You wait until I find my shoes!")}
torch.set_num_threads(4)
m=Qwen3TTSModel.from_pretrained('/tmp/vox/qwen',device_map='cpu',dtype=torch.bfloat16 if os.environ.get('BF') else torch.float32,attn_implementation='sdpa')
for s in (1,2):
    for n,(d,t) in V.items():
        o=f'/tmp/vox/des/{n}_{s}.wav'
        if os.path.exists(o): continue
        a=time.time();torch.manual_seed(s);np.random.seed(s)
        w,sr=m.generate_voice_design(text=t,language='English',instruct=d,max_new_tokens=260);sf.write(o,w[0].astype('float32'),sr);print(n,s,round(len(w[0])/sr,1),'s took',round(time.time()-a),flush=True)
