import json
D=json.load(open('/tmp/snd/raw/desc.json'))
CC0='https://creativecommons.org/publicdomain/zero/1.0/'
def src(slug,files): d=D[slug]; return dict(source_url=d['url'],title=d['title'],author=d['author'],licence='CC0 1.0',licence_url=CC0,source_files=files)
M={
'amb/valley_day.wav':([src('park-ambiences',['park_ambience_birds.wav','park_ambience_river.wav']),src('amb-morning-sounds-perfect-loop',['amb_morning.wav']),src('storm-arwen-2022',['storm_arwen_2022.flac'])],'birds high-passed 280 Hz, morning birds HP 250 Hz, river low-passed 1.8 kHz (distant), storm wind LP 700 Hz quiet; mixed, -20 LUFS, 2 s fades'),
'amb/valley_night.wav':([src('crickets-ambient-noise-loopable',['crickets-oneloop.mp3']),src('storm-arwen-2022',['storm_arwen_2022.flac']),src('park-ambiences',['park_ambience_river.wav'])],'crickets looped with crossfades, soft LP wind and faint river; -20 LUFS, fades'),
'amb/river.wav':([src('park-ambiences',['park_ambience_river.wav'])],'80 s excerpt, HP 70 Hz, -20 LUFS, fades'),
'amb/highward_wind.wav':([src('storm-arwen-2022',['storm_arwen_2022.flac'])],'80 s excerpt, HP 70 Hz, -20 LUFS, fades'),
'amb/campfire.wav':([src('fireplace-sound-loop',['fire.wav']),src('fire-crackling',['fire-1.wav'])],'fireplace loop extended with crossfades, random crackle/pop layer; -20 LUFS'),
'amb/storm.wav':([src('amb-rain-loop-1',['amb_rain_loop_1.wav']),src('rain-long-thunder',['rain-thunder.ogg']),src('100-cc0-sfx-2',['sfx100v2_thunder_01.ogg']),src('storm-arwen-2022',['storm_arwen_2022.flac'])],'rain bed + low wind, two distant thunders placed at 18 s and 46 s; -20 LUFS'),
'amb/highward_city.wav':([src('100-cc0-sfx-2',['sfx100v2_loop_highway.ogg']),src('crowd-shoutingspeaking-ambience',['crowd_shouting.ogg']),src('low-rumbling',['low-rumbling-176033.mp3']),src('storm-arwen-2022',['storm_arwen_2022.flac'])],'traffic hum LP 900 Hz, crowd LP 380 Hz (no intelligible words), low rumble, thin high wind; -20 LUFS'),
'sfx/fs_stone_[1-6].wav':([src('fantozzis-footsteps-grasssand-stone',['Fantozzi-Stone*.flac'])],'trimmed at onset/decay, HP 50 Hz, peak -1 dBFS'),
'sfx/fs_dirt_[1-6].wav':([src('fantozzis-footsteps-grasssand-stone',['Fantozzi-Sand*.flac'])],'trimmed, LP 6 kHz, peak -1 dBFS'),
'sfx/fs_grass_[1-6].wav':([src('fantozzis-footsteps-grasssand-stone',['Fantozzi-Sand*.flac']),src('different-steps-on-wood-stone-leaves-gravel-and-mud',['leaves01.ogg','leaves02.ogg'])],'sand step LP 3.5 kHz + leaf rustle layer, pitch/EQ variations'),
'sfx/fs_wood_[1-6].wav':([src('different-steps-on-wood-stone-leaves-gravel-and-mud',['wood01-03.ogg'])],'3 originals + pitch/EQ variations'),
'sfx/fs_snow_[1-6].wav':([src('42-snow-and-gravel-footsteps',['Corsica_S-Walking_on_snow_covered_gravel_*.flac'])],'recorded by Corsica_S, extracted by Iwan Gabovitch (qubodup), released CC0 with permission; trimmed'),
'sfx/fs_gravel_[1-6].wav':([src('different-steps-on-wood-stone-leaves-gravel-and-mud',['gravel.ogg']),src('42-snow-and-gravel-footsteps',['Corsica_S-..._gravel_and_ice_*.flac'])],'trimmed'),
'sfx/fs_metal_[1-6].wav':([src('metal-footsteps-on-concrete',['metal_steps.ogg']),src('metal-impact-sounds',['thud2.wav','thud3.wav','bong1.wav'])],'boot steps cut from sequence + low-passed metal plate thud layer'),
'sfx/fs_glass_[1-6].wav':([src('fantozzis-footsteps-grasssand-stone',['Fantozzi-Stone*.flac'])],'stone steps HP 180 Hz, brightened above 3 kHz, slight pitch up (hard glass deck)'),
'sfx/thunder_close.wav':([src('rain-long-thunder',['rain-thunder.ogg'])],'strike at 21.5 s excerpt, 8 s, crack band emphasised'),
'sfx/thunder_far.wav':([src('100-cc0-sfx-2',['sfx100v2_thunder_01.ogg'])],'LP 700 Hz + synthetic reverb tail'),
'sfx/flint_[1-3].wav':([src('100-cc0-sfx-2',['sfx100v2_stones_01-03.ogg']),src('75-cc0-breaking-falling-hit-sfx',['bfh1_rock_hit_01.ogg'])],'first knock only, HP 400 Hz, rock-hit layer'),
'sfx/fire_ignite.wav':([src('flare-ignition',['ignition.flac']),src('catching-fire',['flame.ogg']),src('fireplace-sound-loop',['fire.wav'])],'ignition + flame whoosh + fire bed swell'),
'sfx/tram_loop.wav':([src('30-cc0-sfx-loops',['rolling.ogg','machine_03.ogg']),src('100-cc0-sfx-2',['sfx100v2_loop_machine_01.ogg'])],'wheel roll + motor hum + band-passed whine, 10 s'),
'sfx/tram_pass.wav':([src('30-cc0-sfx-loops',['rolling.ogg','machine_03.ogg']),src('100-cc0-sfx-2',['sfx100v2_loop_machine_01.ogg'])],'same layers with distance envelope, Doppler pitch shift and L->R pan (designed, not a real tram recording)'),
'sfx/splash.wav':([src('40-cc0-water-splash-slime-sfx',['splash_01.ogg'])],'trimmed, peak -1 dBFS'),
'sfx/gust.wav':([src('storm-arwen-2022',['storm_arwen_2022.flac'])],'loudest 4 s gust with sine envelope'),
}
out=[]
for f,(srcs,ed) in M.items():
    for s in srcs: out.append(dict(file=f,**s,edits=ed))
json.dump(out,open('/tmp/snd/out/LICENCES.json','w'),indent=1)
md=['# Turnwater audio: sources and licences','','All sources below are CC0 1.0 (public domain dedication) from OpenGameArt.org. Attribution is not required but is given as thanks.','']
seen={}
for o in out: seen.setdefault((o['title'],o['author'],o['source_url']),[]).append(o['file'])
for (t,a,u),fs in sorted(seen.items()):
    md.append(f'- **{t}** by {a} ({u}), CC0 1.0. Used in: '+', '.join(sorted(set(fs))))
md+=['','Snow/gravel steps: recorded by Corsica_S (freesound), extracted by Iwan Gabovitch, released CC0 with the recordist\'s permission.','','Edits for each file are listed in LICENCES.json.']
open('/tmp/snd/out/LICENCES.md','w').write('\n'.join(md)+'\n')
print(len(out),'entries')
