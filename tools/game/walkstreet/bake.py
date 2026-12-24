"""python3 bake.py <piece> [rays] [without the bakery: gone] : light of one piece in the whole street (WORK/town.blend) -> WORK/<piece>.npz"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); ARG = sys.argv[1:]
import bpy, kit
from kit import *
bpy.ops.wm.open_mainfile(filepath=WORK + 'town.blend'); kit.sc = bpy.context.scene; kit.O = bpy.data.objects; o = kit.O[ARG[0]]; so = kit.O['sun']; bg = kit.sc.world.node_tree.nodes['Background']; gone = 'gone' in ARG
for k in ('bakery', 'shut') if gone else (): kit.O[k].hide_render = True
n = int(ARG[1]) if len(ARG) > 1 else 48; S = int(ARG[2]) if len(ARG) > 2 and ARG[2].isdigit() else o['pic']; t, l, d, _ = kit.bake(o, S, so, bg, n); kit.save(ARG[0] + ('_gone' if gone else ''), o, t, l, d, Vector(so['to']), o['fine'])
