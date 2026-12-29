"""python3 bake.py <piece> [rays]: the light of one place by itself (WORK/<piece>.blend) -> WORK/<piece>.npz; then walkstreet/pack.py <piece> game/public/inch and squeeze.mjs"""
import sys, os; ARG = sys.argv[1:]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'walkstreet'))
import bpy, kit
from kit import *
bpy.ops.wm.open_mainfile(filepath=WORK + ARG[0] + '.blend'); kit.sc = bpy.context.scene; kit.O = bpy.data.objects; o = kit.O[ARG[0]]; so = kit.O['sun']; bg = kit.sc.world.node_tree.nodes['Background']; n = int(ARG[1]) if len(ARG) > 1 else 32
t, l, d, _ = kit.bake(o, o['pic'], so, bg, n); kit.save(ARG[0], o, t, l, d, Vector(so['to']), o['fine'])
