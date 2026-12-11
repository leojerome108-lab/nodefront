# Diner mug filling with drip coffee. Geometry for the liquid, stream and bubbles is rebuilt per frame.
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import bpy
from mathutils import Vector
import rig

OUTER = [(0.0, 0.0062), (0.024, 0.0062), (0.0295, 0.0006), (0.0315, 0.0), (0.0338, 0.0), (0.0356, 0.0022),
         (0.0369, 0.010), (0.0388, 0.026), (0.0404, 0.046), (0.0416, 0.066), (0.0424, 0.082), (0.0427, 0.091),
         (0.0425, 0.0955), (0.0414, 0.0978), (0.0398, 0.0984), (0.0381, 0.0972), (0.0371, 0.0948)]
INNER = [(0.0365, 0.091), (0.0360, 0.082), (0.0352, 0.064), (0.0340, 0.045), (0.0324, 0.029), (0.0300, 0.019),
         (0.0260, 0.0142), (0.016, 0.0124), (0.0, 0.0120)]
PROFILE = OUTER + INNER
IMPACT = (0.007, 0.006)

def inner_r(z):
    zs = [p[1] for p in INNER][::-1]; rs = [p[0] for p in INNER][::-1]
    return float(np.interp(z, zs, rs))

def lathe(prof, segs, name):
    prof = np.array(prof, float)
    a = np.linspace(0, 2 * math.pi, segs, endpoint=False)
    verts = [(r * math.cos(t), r * math.sin(t), z) for t in a for r, z in prof]
    n = len(prof); faces = []
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = rig.mesh_from(verts, faces, name)
    o.data.shade_smooth()
    return o

def ceramic():
    m = bpy.data.materials.new('Ceramic')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.86, 0.85, 0.82, 1)
    b.inputs['Roughness'].default_value = 0.35
    b.inputs['Coat Weight'].default_value = 1.0
    b.inputs['Coat Roughness'].default_value = 0.04
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.9, 0.75)
    b.inputs['Subsurface Scale'].default_value = 0.002
    # cherry pinstripe just under the lip, outside only
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    def band(lo, hi):
        g1 = nt.nodes.new('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = lo
        g2 = nt.nodes.new('ShaderNodeMath'); g2.operation = 'LESS_THAN'; g2.inputs[1].default_value = hi
        nt.links.new(sep.outputs['Z'], g1.inputs[0]); nt.links.new(sep.outputs['Z'], g2.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        nt.links.new(g1.outputs[0], mm.inputs[0]); nt.links.new(g2.outputs[0], mm.inputs[1])
        return mm.outputs[0]
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    mk = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['X'], mk.inputs['X']); nt.links.new(sep.outputs['Y'], mk.inputs['Y'])
    nt.links.new(mk.outputs[0], ln.inputs[0])
    out = nt.nodes.new('ShaderNodeMath'); out.operation = 'GREATER_THAN'; out.inputs[1].default_value = 0.0395
    nt.links.new(ln.outputs['Value'], out.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    nt.links.new(band(0.0805, 0.0836), m1.inputs[0]); nt.links.new(out.outputs[0], m1.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (0.86, 0.85, 0.82, 1)
    mix.inputs['B'].default_value = (0.48, 0.02, 0.03, 1)
    nt.links.new(m1.outputs[0], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return m

def coffee_mat():
    m = bpy.data.materials.new('Coffee')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.014, 0.0055, 0.002, 1)
    b.inputs['Roughness'].default_value = 0.02
    b.inputs['IOR'].default_value = 1.34
    b.inputs['Subsurface Weight'].default_value = 0.35
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.14)
    b.inputs['Subsurface Scale'].default_value = 0.003
    return m

def foam_mat():
    m = bpy.data.materials.new('Foam')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.075, 0.042, 0.024, 1)
    b.inputs['Roughness'].default_value = 0.03
    b.inputs['Subsurface Weight'].default_value = 0.3
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.5, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.001
    return m

def handle(mat):
    cu = bpy.data.curves.new('HandleC', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.0062
    cu.bevel_resolution = 6
    sp = cu.splines.new('BEZIER')
    pts = [(0.0385, 0.081), (0.066, 0.077), (0.073, 0.052), (0.066, 0.029), (0.0375, 0.024)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, (x, z) in zip(sp.bezier_points, pts):
        bp.co = (x, 0, z)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('Handle', cu)
    bpy.context.collection.objects.link(o)
    o.scale = (1.0, 1.45, 1.0)
    o = rig.bake_eval(o, 'Handle')
    o.data.shade_smooth()
    o.data.materials.append(mat)
    return o

def surface_mesh(level, t, calm, name='Surface', segs=128, rings=64):
    """Liquid top: disc filling the mug at height `level`, meniscus at the wall, ripples from the pour."""
    R = inner_r(level) - 0.0002
    verts = [(0.0, 0.0, level)]
    faces = []
    ix, iy = IMPACT
    for k in range(1, rings + 1):
        rr = R * (k / rings) ** 0.8
        for i in range(segs):
            a = 2 * math.pi * i / segs
            x, y = rr * math.cos(a), rr * math.sin(a)
            d = math.hypot(x - ix, y - iy)
            z = level
            z += 0.0009 * ((rr / R) ** 18)  # meniscus climbing the glaze
            amp = (1 - calm)
            z += amp * math.exp(-d / 0.016) * (0.00018 * math.sin(d * 1100 - t * 95) + 0.00011 * math.sin(d * 610 - t * 60 + a * 2) + 0.00007 * math.sin(a * 5 + d * 300 - t * 20))
            z -= amp * 0.0013 * math.exp(-(d / 0.0028) ** 2)  # crater under the stream
            z += 0.00006 * math.sin(a * 3 + t * 7) * (rr / R) ** 2  # slow swirl
            verts.append((x, y, z))
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((0, 1 + i, 1 + j))
    for k in range(rings - 1):
        b0 = 1 + k * segs; b1 = 1 + (k + 1) * segs
        for i in range(segs):
            j = (i + 1) % segs
            faces.append((b0 + i, b1 + i, b1 + j, b0 + j))
    # close the outer edge downward so the rim never shows a gap
    return verts, faces

def stream_mesh(top, bottom, t, segs=28, rows=120):
    verts = []; faces = []
    ix, iy = IMPACT
    H = max(top - bottom, 1e-4)
    for r in range(rows + 1):
        z = bottom + H * r / rows
        fall = (0.30 - z)  # distance fallen from the spout
        rad = 0.0036 / math.sqrt(1 + 6.0 * max(fall, 0))  # stream necks as it accelerates
        wob = 0.0005 * math.sin(z * 60 + t * 11)
        for i in range(segs):
            a = 2 * math.pi * i / segs
            rip = 1 + 0.08 * math.sin(z * 420 - t * 160 + a * 2) + 0.05 * math.sin(z * 1300 - t * 300)
            verts.append((ix + wob + rad * rip * math.cos(a), iy + rad * rip * math.sin(a), z))
    for r in range(rows):
        for i in range(segs):
            j = (i + 1) % segs
            a = r * segs + i; b = r * segs + j
            faces.append((a, b, b + segs, a + segs))
    # caps
    verts.append((ix, iy, bottom)); verts.append((ix, iy, top))
    c0 = len(verts) - 2; c1 = len(verts) - 1
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((c0, j, i))
        faces.append((c1, rows * segs + i, rows * segs + j))
    return verts, faces

def set_mesh(o, verts, faces):
    me = bpy.data.meshes.new(o.name + 'M')
    me.from_pydata(verts, [], faces)
    me.shade_smooth()
    for m in o.data.materials:
        me.materials.append(m)
    old = o.data
    o.data = me
    bpy.data.meshes.remove(old)

def ss(a, b, t):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)] if isinstance(a, (list, tuple)) else a + (b - a) * t

class Scene:
    def __init__(self, res, samples):
        rig.reset()
        self.sc = rig.render_setup(res=res, samples=samples, bounces=8)
        cer = ceramic()
        mug = lathe(PROFILE, 160, 'Mug')
        mug.data.materials.append(cer)
        sub = mug.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
        plain = cer.copy(); plain.name = 'CeramicPlain'
        mx = [n for n in plain.node_tree.nodes if n.type == 'MIX'][0]
        mx.inputs['B'].default_value = mx.inputs['A'].default_value
        h = handle(plain)
        self.cof = coffee_mat()
        self.foam = foam_mat()
        self.surf = rig.mesh_from([(0, 0, 0)], [], 'Surface'); self.surf.data.materials.append(self.cof)
        self.stream = rig.mesh_from([(0, 0, 0)], [], 'Stream')
        sm = self.cof.copy(); sm.name = 'StreamM'
        sb = sm.node_tree.nodes['Principled BSDF']
        sb.inputs['Base Color'].default_value = (0.07, 0.026, 0.007, 1)
        sb.inputs['Subsurface Weight'].default_value = 1.0
        sb.inputs['Subsurface Scale'].default_value = 0.004
        self.stream.data.materials.append(sm)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0)
        self.bub = bpy.context.object.data; self.bub.materials.append(self.foam)
        bpy.data.objects.remove(bpy.context.object)
        for p in self.bub.polygons: p.use_smooth = True
        rng = np.random.default_rng(3)
        self.bubbles = []
        for i in range(170):
            o = bpy.data.objects.new('b%d' % i, self.bub)
            bpy.context.collection.objects.link(o)
            ring = rng.random() < 0.86
            self.bubbles.append(dict(o=o, ring=ring, a=rng.random() * 2 * math.pi, r=rng.random(),
                                     s=rng.uniform(0.00035, 0.0013) if ring else rng.uniform(0.0003, 0.0009),
                                     born=rng.uniform(0.25, 0.75)))
        rig.shadow_catcher(0, size=2)
        rig.world_gradient(top=0.5, mid=0.08, bottom=0.02, strength=1.0)
        rig.emission_plane('Window', (0.6, 0.42), (-0.03, 0.44, 0.40), (math.radians(-62), 0, 0), 9.0)
        rig.emission_plane('Fill', (0.4, 0.4), (-0.45, -0.25, 0.25), (0, math.radians(-60), math.radians(-30)), 2.2)
        rig.emission_plane('Rim', (0.08, 0.5), (0.35, 0.30, 0.20), (0, math.radians(70), math.radians(35)), 9.0)
        rig.area('Key', (-0.3, -0.3, 0.8), (0, 0, 0.04), 0.5, 14)
        self.cam = rig.camera((0.0, -0.36, 0.21), (0.0, 0.0, 0.052), lens=85, fstop=9)

    def apply(self, t):
        level = lerp(0.0122, 0.0835, ss(0.17, 0.74, t) ** 0.92)
        calm = ss(0.74, 0.9, t)
        # stream: head falls 0.10..0.17, tail falls 0.70..0.77
        head = lerp(0.32, level, ss(0.10, 0.17, t))
        tail = lerp(0.34, level, ss(0.70, 0.77, t))
        on = 0.10 < t < 0.77
        if on and tail - head > 0.002:
            set_mesh(self.stream, *stream_mesh(tail, head - 0.001, t * 40))
            self.stream.hide_render = False
        else:
            self.stream.hide_render = True
        if level > 0.0125:
            set_mesh(self.surf, *surface_mesh(level, t * 40, calm if not on else 0.0))
            self.surf.hide_render = False
        else:
            self.surf.hide_render = True
        R = inner_r(level)
        ix, iy = IMPACT
        for b in self.bubbles:
            o = b['o']
            vis = level > 0.03 and t > b['born'] and not (calm > 0.95 and b['s'] < 0.0005 and not b['ring'])
            o.hide_render = not vis
            if not vis:
                continue
            if b['ring']:
                rr = R - b['s'] * 1.1 - 0.0016 * b['r']
                a = b['a'] + t * 0.6
                x, y = rr * math.cos(a), rr * math.sin(a)
            else:
                rr = 0.004 + 0.016 * b['r'] * (0.5 + calm)
                a = b['a'] + t * 2.0
                x, y = ix + rr * math.cos(a), iy + rr * math.sin(a)
            s = b['s'] * (0.6 + 0.4 * ss(b['born'], b['born'] + 0.08, t))
            o.location = (x, y, level + 0.0008 * (rr / R) ** 18 - s * 0.35)
            o.scale = (s, s, s * 0.8)
        # framed so mug, handle and shadow sit centred with a margin (the page moves the image beside its text)
        cam0 = (0.0166, -0.40, 0.227); cam1 = (0.0388, -0.333, 0.283); cam2 = (0.0096, -0.216, 0.384)
        tg0 = (0.0166, 0.0, 0.052); tg2 = (0.0161, 0.004, 0.06)
        c = lerp(cam0, cam1, ss(0.0, 0.6, t)); c = lerp(c, cam2, ss(0.72, 1.0, t))
        g = lerp(tg0, tg2, ss(0.72, 1.0, t))
        self.cam.location = c
        rig.look_at(self.cam, g)
        self.cam.data.dof.focus_distance = (Vector(g) - Vector(c)).length
        self.cam.data.dof.aperture_fstop = lerp(9, 5.6, ss(0.72, 1.0, t))

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = args[0], int(args[1]), int(args[2])
    N = int(args[4]) if len(args) > 4 else 100
    frames = [int(x) for x in args[3].split(',')] if len(args) > 3 and args[3] != 'all' else list(range(1, N + 1))
    S = Scene(res, samples)
    os.makedirs(outdir, exist_ok=True)
    import time
    for f in frames:
        S.apply((f - 1) / (N - 1))
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
