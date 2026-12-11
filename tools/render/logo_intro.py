# Homepage intro for the Nodefront mark: one camera push from a top view (the flat logo) down into a
# three-quarter view, then a seamless turntable. Frames 1..I are the push, I+1..I+L one full turn.
# logo_intro.py -- OUTDIR RES SAMPLES [all|intro|loop|1,2,3]
import bpy, sys, os, math, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, logo3d

I, L = 36, 192                      # push frames, turntable frames (24 fps: 1.5 s push, 8 s a turn)
V1 = 2 * math.pi / L                # turntable step per frame
T = Vector((0.0, 0.0, 0.013))       # aim point: the mark's centre
D0, D1 = 1.30, 0.36                 # camera distance: start (mark small) -> turntable framing
EL0, EL1 = math.radians(82), math.radians(36)

def angle(g):
    """Rotation of the mark at frame index g (0-based). The push eases the spin up to the turntable speed."""
    if g <= I:
        u = g / I
        return V1 * I * (u ** 3 - u ** 4 / 2)      # spin speed eases 0 -> V1 (smoothstep), so the hand-off has no jolt
    return angle(I) + V1 * (g - I)

def place(g, mark, cam):
    u = min(1.0, g / (I - 1))
    s = 1 - (1 - u) ** 2.4                          # fast start, soft landing
    d = D0 * (D1 / D0) ** s
    el = EL0 + (EL1 - EL0) * s
    cam.location = T + Vector((0, -math.cos(el), math.sin(el))) * d
    rig.look_at(cam, T)
    cam.data.dof.focus_distance = d
    mark.rotation_euler.z = angle(g)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = a[0], int(a[1]), int(a[2])
    which = a[3] if len(a) > 3 else 'all'
    frames = {'all': range(1, I + L + 1), 'intro': range(1, I + 1), 'loop': range(I + 1, I + L + 1)}.get(which)
    frames = list(frames) if frames else [int(x) for x in which.split(',')]
    sc, mark, cam = logo3d.scene(res, samples)
    cam.data.lens = 85
    cam.data.dof.aperture_fstop = 11.0
    os.makedirs(outdir, exist_ok=True)
    for f in frames:
        place(f - 1, mark, cam)
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
