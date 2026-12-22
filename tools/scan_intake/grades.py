# eye grades from the 19 contact sheets: W covered well, P partly, N not at all
import sys; sys.path.insert(0,'/tmp/lab/out/b_scans/code'); from items import items
W={'I':'log_stool wood_bowl wood_ladle clay_pot woven_basket quern stone_hearth raw_meat berries_nuts honey firewood flint_core shell_beads tally_stick hand_axe digging_stick scraper_awl throwing_stick dugout standing_stones jewellery driftlog boulder',
'II':'plank_chest plain_table plain_bench bread milk_cheese fruit_veg sack jar barrel trade_token sickle_hoe plough kiln cart plank_boat fence stone_wall granary','III':'coin oar smith_hammer_tongs forge_anvil ruin bronze_armour',
'IV':'book saw_chisel_plane printing_tools clockwork steam_engine coach steam_loco coat_hat','V':'dining_chair stove spanner power_drill radio generator_line bicycle helmet_goggles',
'VI':'tv sofa cooked_dishes coffee_cup crate_box bottle_cup extinguisher abandoned_factory modern_wear','VII':'','VIII':'','B':''}
N='hide_drying fire_drill drying_rack travois loom potters_wheel lighthouse oil_derrick glider prop_plane jet_airliner launch_tower orbital_station moon_lander'.split()
L=items(); ids={x['id']:x['era'] for x in L}; w=set(' '.join(W.values()).split()); print('unknown',[k for k in w|set(N) if k not in ids])
T={}
for k,e in ids.items(): T.setdefault(e,[[],[],[]])[0 if k in w else 2 if k in N else 1].append(k)
tot=[0,0,0]
for e,t in T.items(): print(e,sum(map(len,t)),*[len(x) for x in t]); tot=[a+len(b) for a,b in zip(tot,t)]
print('all',sum(tot),*tot)
import json; json.dump({e:dict(well=t[0],partly=t[1],none=t[2]) for e,t in T.items()},open('/tmp/lab/out/b_scans/coverage.json','w'),indent=1)
C=json.load(open('/tmp/lab/out/b_scans/tmp/cand2.json')); print(type(C), list(C)[:2] if isinstance(C,dict) else C[0].keys())
