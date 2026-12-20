import sys; sys.path.insert(0,'/tmp/snd/scripts')
from lib import *
R='/tmp/snd/raw/oga/'; O='/tmp/snd/out/amb/'
N=int(80*SR)
storm=hp(load(R+'storm-arwen-2022/storm_arwen_2022.flac'),45)
# campfire: fireplace loop + extra crackle/pop layer from fire-1
fire=hp(load(R+'fireplace-sound-loop/fire.wav'),60)
pop=hp(load(R+'fire-crackling/fire-1.wav'),300)
rng=np.random.default_rng(7)
pops=np.zeros((N,2))
for t in np.cumsum(rng.uniform(1.5,5.0,60)):
    i=int(t*SR)
    if i+len(pop)<N: pops[i:i+len(pop)]+=pop*db(rng.uniform(-12,-4))*np.array([rng.uniform(.6,1),rng.uniform(.6,1)])
camp=mix(N,(lufs(fire,-22),0),(lufs(pops,-30) if np.abs(pops).max()>0 else pops,0))
write(O+'campfire.wav',fade(lufs(camp,-20)))
# storm: rain bed + rain-thunder (rain part) + low wind; thunder placed twice from rain-thunder & thunder_01 (distant, LP)
rain=hp(load(R+'amb-rain-loop-1/amb_rain_loop_1.wav'),80)
rt=load(R+'rain-long-thunder/rain-thunder.ogg')
th1=lp(hp(load(R+'100-cc0-sfx-2/z/sfx100v2_thunder_01.ogg'),30),2500)
th2=lp(seg(rt,19.5,44),3000)
bed=mix(N,(lufs(rain,-22),0),(lufs(seg(rt,0,19),-25),0),(lufs(lp(seg(storm,20,171),900),-28),0))
def place(b,x,t,g):
    i=int(t*SR); n=min(len(x),len(b)-i); b[i:i+n]+=x[:n]*db(g); return b
bedl=lufs(bed,-22)
thl=lufs(th1,-22); th2l=lufs(th2,-24)
bedl=place(bedl,thl,18,-3); bedl=place(bedl,th2l,46,-4)
write(O+'storm.wav',fade(lufs(bedl,-20)))
# highward city: distant traffic-like hum (highway LP) + murmur (crowd LP, unintelligible) + low rumble + thin altitude wind
hwy=lp(hp(load(R+'100-cc0-sfx-2/z/sfx100v2_loop_highway.ogg'),40),900)
crowd=lp(hp(load(R+'crowd-shoutingspeaking-ambience/crowd_shouting.ogg'),120),380,6)
rum=lp(load(R+'low-rumbling/low-rumbling-176033.mp3'),300)
city=mix(N,(lufs(hwy,-24),0),(lufs(crowd,-31),0),(lufs(rum,-30),0),(lufs(hp(seg(storm,30,171),300),-29),0))
write(O+'highward_city.wav',fade(lufs(city,-20)))
