# Per-frame screen box of cup, saucer and handle (not the steam or shadow), as [top, bottom, left, right] shares
# of the frame, for show.js layout. blender python: bounds_espresso.py -- OUT_JSON
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
import espresso as E

E.Crema.frame = lambda *a, **k: None          # the crema doesn't move the box: skip painting it
out = sys.argv[sys.argv.index('--') + 1]
tmp = os.path.join(os.path.dirname(out) or '.', '_bt'); os.makedirs(tmp, exist_ok=True)
E.Crema.__init__ = lambda self, seed=0: None
open(os.path.join(tmp, 'crema_c.png'), 'wb').write(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test/es3/f185.png'), 'rb').read())
open(os.path.join(tmp, 'crema_h.png'), 'wb').write(open(os.path.join(tmp, 'crema_c.png'), 'rb').read())
S = E.Scene(200, 1, tmp)
sc = bpy.context.scene
objs = [o for o in S.spin.children if o.type == 'MESH']
print('objects', [o.name for o in objs])
N = E.I + E.L
res = []
for f in range(1, N + E.X + 1):
    if f > N:
        e = f - N - 1; S.apply(E.I + e, steam_g=N + e)
    else:
        S.apply(f - 1)
    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in objs:
        mw = o.matrix_world
        for v in o.data.vertices:
            p = world_to_camera_view(sc, S.cam, mw @ v.co)
            if p.z > 0: xs.append(p.x); ys.append(p.y)
    c = lambda v: round(min(1.0, max(0.0, v)), 3)
    res.append([c(1 - max(ys)), c(1 - min(ys)), c(min(xs)), c(max(xs))])
json.dump(res, open(out, 'w'), separators=(',', ':'))
print('bounds', len(res), res[0], res[39], res[100], res[-1])
