import sys; sys.path.insert(0,'/tmp/snd/scripts')
from lib import *
R='/tmp/snd/raw/oga/'; O='/tmp/snd/out/amb/'
N=int(80*SR)
birds=hp(load(R+'park-ambiences/park_ambience_birds.wav'),280)
morning=hp(load(R+'amb-morning-sounds-perfect-loop/amb_morning.wav'),250)
river=hp(load(R+'park-ambiences/park_ambience_river.wav'),70)
storm=hp(load(R+'storm-arwen-2022/storm_arwen_2022.flac'),45)
crick=hp(load(R+'crickets-ambient-noise-loopable/crickets-oneloop.mp3'),300)
def L(x,t): return lufs(x,t)
# valley day: birds bed + morning birds layer + distant river + soft wind
day=mix(N,(L(seg(birds,0,158),-24),0),(L(morning,-27),0),(L(lp(seg(river,30,140),1800),-30),0),(L(lp(seg(storm,0,171),700),-32),0))
write(O+'valley_day.wav',fade(lufs(day,-20)))
# night: crickets + soft wind + faint far river
night=mix(N,(L(crick,-24),0),(L(lp(seg(storm,60,171),500),-31),0),(L(lp(seg(river,150,260),1200),-34),0))
write(O+'valley_night.wav',fade(lufs(night,-20)))
# river close
write(O+'river.wav',fade(lufs(fit(seg(river,200,427),N),-20)))
# highward wind: full gusty storm, slight thinning of extreme lows
hw=fit(hp(seg(storm,0,171),70),N)
write(O+'highward_wind.wav',fade(lufs(hw,-20)))
