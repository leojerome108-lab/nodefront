# Per-frame screen box of the mug and handle only (not the steam), as [top, bottom, left, right] shares of the
# frame, for show.js layout: steam may drift behind the text, the mug may not.
# blender python: bounds_coffee.py -- OUT_JSON N
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
import coffee_steam as C

args = sys.argv[sys.argv.index('--') + 1:]
out, N = args[0], int(args[1])
S = C.Scene(200, 1)
sc = bpy.context.scene
objs = [o for o in S.spin.children if o.type == 'MESH' and o.name != 'Surface' and not o.name[1:].isdigit()]
print('objects', [o.name for o in objs])
res = []
for f in range(1, N + 1):
    S.apply((f - 1) / (N - 1))
    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in objs:
        mw = o.matrix_world
        for v in o.data.vertices:
            p = world_to_camera_view(sc, S.cam, mw @ v.co)
            if p.z > 0: xs.append(p.x); ys.append(p.y)
    c = lambda v: round(min(1.0, max(0.0, v)), 3)
    res.append([c(1 - max(ys)), c(1 - min(ys)), c(min(xs)), c(max(xs))] if xs else [0, 1, 0, 1])
json.dump(res, open(out, 'w'), separators=(',', ':'))
print('bounds', len(res), res[0], res[48], res[-1])
