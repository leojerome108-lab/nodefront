# Nodefront mark as a real object: one piece of satin green anodised aluminium. Same shape as the site's mark: nodes at
# (6,6) (6,18) (18,12) on a 24-unit grid, links between all three, the right node a little bigger.
# logo3d.py -- OUTDIR RES SAMPLES [frames|all] [N]
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig
from skimage.measure import marching_cubes

U = 0.005                       # metres per grid unit: the mark is about 96 mm across
RAD = [3 * U, 3 * U, 3.4 * U]
XY = [((6 - 12) * U, (12 - 6) * U), ((6 - 12) * U, (12 - 18) * U), ((18 - 12) * U, 0.0)]
NODES = [np.array((x, y, r)) for (x, y), r in zip(XY, RAD)]   # resting on the table: centre height = radius
LINK = 0.95 * U
K = 0.0028                      # fillet where a link meets a node

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)

def capsule(P, a, b, r):
    pa, ba = P - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r

def sdf(P):
    d = np.min([np.linalg.norm(P - c, axis=-1) - r for c, r in zip(NODES, RAD)], axis=0)
    for i, j in ((0, 2), (1, 2), (0, 1)):
        d = smin(d, capsule(P, NODES[i], NODES[j], LINK), K)
    return d

def build_mesh(h=0.00022):
    lo = np.array((-0.05, -0.05, -0.001)); hi = np.array((0.052, 0.05, 0.036))
    xs, ys, zs = [np.arange(lo[i], hi[i], h) for i in range(3)]
    vol = np.empty((len(xs), len(ys), len(zs)), np.float32)
    Y, Z = np.meshgrid(ys, zs, indexing='ij')
    for i, x in enumerate(xs):          # slab by slab: keeps memory small
        P = np.stack([np.full_like(Y, x), Y, Z], -1)
        vol[i] = sdf(P)
    v, f, n, _ = marching_cubes(vol, 0.0, spacing=(h, h, h))
    v += lo
    me = bpy.data.meshes.new('Mark')
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    me.shade_smooth()
    o = bpy.data.objects.new('Mark', me)
    bpy.context.collection.objects.link(o)
    print('mesh', len(v), 'verts', len(f), 'tris', flush=True)
    return o

def material():
    """Satin green anodised aluminium: bead-blasted grain under a thin clear anodic layer."""
    m = bpy.data.materials.new('Anodised')
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.014, 0.085, 0.042, 1)   # deep dyed green, a shade brighter than brand #17402c
    b.inputs['Metallic'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9000.0; nz.inputs['Detail'].default_value = 1.0
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ra = N.new('ShaderNodeMapRange')
    ra.inputs['To Min'].default_value = 0.31; ra.inputs['To Max'].default_value = 0.37
    L.new(nz.outputs['Fac'], ra.inputs['Value'])
    L.new(ra.outputs['Result'], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.06
    bump.inputs['Distance'].default_value = 0.00002
    L.new(nz.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def ss(a, b, t):
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)

def lerp(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(len(a))]

# camera path: hero three-quarter view -> close on the top node -> across to the right node -> straight down.
# Targets can follow a node ('node', i, lift) and cameras can sit relative to their target ('rel', offset),
# so close-ups stay on the part even while the mark turns.
SHOTS = [  # (t, cam, target, fstop)
    (0.00, (0.1045, -0.274, 0.2437), (-0.009, -0.005, 0.012), 8.0),
    (0.22, (0.1045, -0.274, 0.2437), (-0.009, -0.005, 0.012), 8.0),
    (0.44, ('rel', (-0.070, -0.080, 0.095)), ('node', 0, 0.004), 11.0),
    (0.60, ('rel', (0.090, -0.090, 0.085)), ('node', 2, 0.004), 11.0),
    (0.76, (0.0, -0.0001, 0.40), (0.0, 0.0, 0.0), 11.0),
    (1.00, (0.0, -0.0001, 0.40), (0.0, 0.0, 0.0), 11.0)]

def rz(t):
    return math.radians(-32) * (1 - ss(0.14, 0.92, t))

def where(cam, tgt, t):
    a = rz(t)
    if tgt[0] == 'node':
        x, y, z = NODES[tgt[1]]
        g = Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z + tgt[2]))
    else:
        g = Vector(tgt)
    c = g + Vector(cam[1]) if cam[0] == 'rel' else Vector(cam)
    return c, g

def apply(t, mark, cam):
    for k in range(len(SHOTS) - 1):
        if t <= SHOTS[k + 1][0] or k == len(SHOTS) - 2:
            break
    t0, c0, g0, f0 = SHOTS[k]; t1, c1, g1, f1 = SHOTS[k + 1]
    u = ss(t0, t1, t)
    ca, ga = where(c0, g0, t); cb, gb = where(c1, g1, t)
    c = ca.lerp(cb, u); g = ga.lerp(gb, u)
    cam.location = c
    rig.look_at(cam, g)
    # close-ups focus on the near surface of the node, not its centre
    ra = RAD[g0[1]] if g0[0] == 'node' else 0.0
    rb = RAD[g1[1]] if g1[0] == 'node' else 0.0
    cam.data.dof.focus_distance = (g - c).length - (ra + (rb - ra) * u)
    cam.data.dof.aperture_fstop = f0 + (f1 - f0) * u
    mark.rotation_euler.z = rz(t)

def scene(res, samples):
    rig.reset()
    mark = build_mesh()
    mark.data.materials.append(material())
    sc = rig.render_setup(res=res, samples=samples)
    rig.world_gradient(top=0.55, mid=0.16, bottom=0.30, strength=1.0)  # bright floor bounce, like a white table
    rig.shadow_catcher(0)
    rig.emission_plane('Top', (0.5, 0.3), (0.0, 0.18, 0.36), (math.radians(-28), 0, 0), 5.0)
    rig.emission_plane('StripL', (0.03, 0.5), (-0.26, -0.05, 0.14), (0, math.radians(-60), 0), 26.0)
    rig.emission_plane('StripR', (0.03, 0.5), (0.27, 0.08, 0.12), (0, math.radians(62), 0), 18.0)
    rig.area('Key', (-0.18, -0.2, 0.45), (0, 0, 0.01), 0.3, 6)
    cam = rig.camera(SHOTS[0][1], SHOTS[0][2], lens=100, fstop=8.0)
    cam.data.clip_start = 0.002   # close-ups come within 10 cm (the default near clip)
    return sc, mark, cam

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = args[0], int(args[1]), int(args[2])
    N = int(args[4]) if len(args) > 4 else 120
    frames = [int(x) for x in args[3].split(',')] if len(args) > 3 and args[3] != 'all' else list(range(1, N + 1))
    sc, mark, cam = scene(res, samples)
    os.makedirs(outdir, exist_ok=True)
    for f in frames:
        apply((f - 1) / (N - 1), mark, cam)
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
