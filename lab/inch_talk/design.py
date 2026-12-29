"""Invents the voices of the new people from a written description (Qwen3-TTS VoiceDesign, Apache 2.0): nobody's real voice."""
import torch,soundfile as sf,time,numpy as np,os,sys
from qwen_tts import Qwen3TTSModel
V={
'theo':("Young adult man, male voice, twenty-four. Low warm baritone, quick and talkative, friendly, a grin in his voice, light everyday British accent, relaxed, chatting to a friend beside him, not shouting, not a cartoon, close microphone, dry recording without echo.",
 "So I put the soup on, and I went out for the wood, and when I came back the goat had eaten half of it. And do you know what? She looked at me as if there wasn't enough salt in it."),
'nora':("Little girl, nine years old. Small, bright, high child's voice, curious and friendly, a bit tired and out of breath, speaks softly because it is late, a real child and not an adult pretending, natural, light everyday accent, close microphone, dry recording without echo.",
 "I'm allowed to have the window open today. There's a bird that sits on the pipe. I think it's the same one as yesterday, but I can't be sure. What can you see from yours?"),
'guard2':("Man of thirty, male voice. Plain mid-pitched baritone, tired after a long night, a little nasal, friendly but firm, everyday country accent, natural, close microphone, dry recording without echo.",
 "I'm sorry, nobody goes through here today. Not even the priest, and he asked twice. Go round by the pump, that's still open."),
'adam':("Man of twenty-six. Flat, exact, dry baritone, slightly nasal, even rhythm, never raises his voice, serious and precise like somebody reading out measurements, everyday British accent, natural, close microphone, dry recording without echo.",
 "The plank is two metres and four centimetres. The gap is two metres and six. So it does not fit. It will not fit if you push it, either."),
'jonas':("Young adult man, male voice, twenty years old. Quiet, soft, low male voice, shy, plain and sincere, tired, small pauses, slight country accent, natural, not a child, close microphone, dry recording without echo.",
 "I was only told to stand here. Nobody said what for. I can go, if you want. I just don't know where I would go to."),
'armband':("Man of fifty-five, male voice. Very deep gruff bass, hoarse, bored, a market porter, short sentences, grumbling under his breath, everyday working accent, natural, close microphone, dry recording without echo.",
 "Next. Come on, I haven't got all day. Small ones on the left, big ones on the right. Don't ask me why. I only carry the basket."),
'woman1':("Woman of fifty. Low, full, warm chest voice, firm, a little annoyed with her neighbour, quick, everyday working accent, natural, not shrill, not shouting, close microphone, dry recording without echo.",
 "Every year you say that. And every year it is me who has to go round and fetch it back again. In the rain, usually."),
'woman2':("Woman of fifty. Low, dry, smoky voice, slow and sarcastic, not impressed by anybody, everyday accent, natural, close microphone, dry recording without echo.",
 "Of course you did. And who carried it home in the rain? I did. You were asleep, with your mouth open, as I remember."),
'guard':("Man of forty. Deep, calm, tired, solid voice, a town watchman, kind but firm, unhurried, everyday country accent, natural, close microphone, dry recording without echo.",
 "The road is closed tonight. I know, I know. Everybody has somebody on the other side. Come back in the morning, and we'll see."),
'brandt':("Old man of seventy, male voice. Hoarse, gravelly, wheezy, indignant, calling out over a garden wall, low to medium pitch, everyday accent, natural, not a cartoon, dry recording without echo.",
 "Who was that? I can see you! I have been growing those since April! Do you know how long April was? You wait until I find my shoes!"),
# people of the later scenes
'general':('Man of forty-five. Deep, tired, warm bass-baritone, speaks slowly and quietly, a father who has not slept for weeks, used to being obeyed but not loud, plain words, slight foreign-sounding everyday accent, natural, close microphone, dry recording without echo.',
 'I used to mend clocks. You would not think so, would you? With one hand it takes longer. She holds the little screws for me, and she counts them when I put them back.'),
'boy':("Boy of twelve, unbroken high boy's voice. Cheeky, quick, a bit hoarse from shouting outside, proud of himself, a real child and not an adult pretending, natural, everyday working accent, close microphone, dry recording without echo.",
 "You go over the pipe and then under it. Everybody goes under it first, and that's why everybody gets wet. I've done it a hundred times. Ninety, maybe."),
'oldman':('Old man of seventy. Dry, thin, slightly cracked voice, calm, few words, kind underneath, a factory worker all his life, everyday country accent, natural, not a cartoon, close microphone, dry recording without echo.',
 'The belt slips when it rains. You put chalk on it. My father put chalk on it. It still slips, but you feel better.'),
'cook':('Woman of fifty. Broad, warm, solid voice, a canteen cook, direct, tired feet, no nonsense but kind, medium low pitch, everyday working accent, natural, close microphone, dry recording without echo.',
 "Sit down before you fall down. There's soup, there's bread, and there's more soup. If you want something else, you were born in the wrong year."),
'guard3':('Man of thirty-five. Slow, sleepy, mumbling baritone, just woken up, yawning a little, harmless, everyday accent, natural, close microphone, dry recording without echo.',
 "I wasn't asleep. I was resting my eyes. They told me to look after the gate, and it's still there, isn't it? So that's all right."),
'victor':('Man of fifty. Smooth, educated, polite tenor-baritone, soft and careful, a businessman who is ashamed of himself, small pauses before the hard words, natural, close microphone, dry recording without echo.',
 "Please, take a chair. I would offer you coffee, but there hasn't been any since March. One gets used to it. One gets used to a great many things, I'm afraid."),
'oldwoman':('Old woman of seventy-five. Thin, gentle, a little shaky and breathless voice, warm, friendly, a grandmother, everyday country accent, natural, not a cartoon, close microphone, dry recording without echo.',
 'My sister lived at number nine, and I lived at number four. We waved with the tea towels. Every morning, for thirty years. She had the blue ones.'),
'woman3':('Woman of thirty. Hoarse, breathless, cold and frightened, medium pitched voice, everyday working accent, natural, not screaming, close microphone, dry recording without echo.',
 "I only went back for the blankets. The door wouldn't open any more. I knocked and knocked, and then I thought, who am I knocking for?"),
'man3':('Man of forty. Hoarse, rough from the cold, medium low voice, worn out and grateful, a labourer, everyday working accent, natural, close microphone, dry recording without echo.',
 'We dug with the pan. There was no shovel, so we took the big pan from the kitchen. It works, you know. It takes longer, but it works.'),
'nurse':('Woman of twenty-eight. Clear, soft, frightened but brave voice, a nurse, quick and low so as not to wake anybody, everyday accent, natural, close microphone, dry recording without echo.',
 "They've only just gone to sleep. The one by the window had a bad night. Could you wait outside, please? I'll come out to you, I promise."),
'nurse2':('Woman of forty-five. Lower, calm, sad, tired voice, a senior nurse, slow and plain, everyday accent, natural, close microphone, dry recording without echo.',
 "I've been on this train since the spring. You learn the sound of every wheel. When it stops at night, everybody wakes up."),
'rosa':('Woman of forty. Strong, rough, laughing voice, an engine driver, used to shouting over a steam engine, hearty, medium low pitch, everyday working accent, natural, close microphone, dry recording without echo.',
 "She's an old lady, this engine, and she hates the cold. You have to talk nicely to her. And then you have to hit her. Here, with the big spanner!"),
'doctor':('Woman of forty. Calm, clear, precise voice, a surgeon, warm but tired, thinks before she speaks, medium low pitch, everyday accent, natural, close microphone, dry recording without echo.',
 "Hold the lamp a little higher. Good. You don't have to look. Most people don't look, and that's quite all right. Tell me about the weather instead.")}
torch.set_num_threads(4)
m=Qwen3TTSModel.from_pretrained('/tmp/vox/qwen',device_map=os.environ.get('DEV','cpu'),dtype=torch.bfloat16 if os.environ.get('BF') else torch.float32,attn_implementation='sdpa')
for s in map(int,os.environ.get('SEEDS','1').split(',')):
    for n,(d,t) in V.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        o=f'/tmp/vox/des/{n}_{s}.wav'
        if os.path.exists(o): continue
        a=time.time();torch.manual_seed(s);np.random.seed(s)
        w,sr=m.generate_voice_design(text=t,language='English',instruct=d,max_new_tokens=260);sf.write(o,w[0].astype('float32'),sr);print(n,s,round(len(w[0])/sr,1),'s took',round(time.time()-a),flush=True)
