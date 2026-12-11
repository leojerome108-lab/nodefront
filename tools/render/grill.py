# Adobo chicken thighs on a charcoal grill, shot like food photography: heavy cast-iron bars, lump charcoal glowing
# underneath, char marks, a glossy marinade, smoke lit from behind, shallow focus, dark room.
# Frames 1..I: the camera comes down from above into a low three-quarter view. I+1..I+L: a living still: the camera
# breathes on a small closed path, coals pulse, smoke rises. Everything but the smoke repeats exactly each loop;
# X extra frames carry the smoke on past the end for the page's cross-fade over the seam.
# grill.py -- OUTDIR RES SAMPLES [all|intro|loop|extra|1,2,3]
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector, Euler
import rig
import coffee_steam as CS

I, L, X, FPS = 32, 144, 24, 24
RNG = np.random.default_rng(21)
M = CS.node_math
MR = CS.maprange


def ss(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def smooth_noise(n, k, rng):
    """Periodic 1D noise around a loop of n samples."""
    f = np.fft.rfft(rng.standard_normal(n)); f[k:] = 0
    v = np.fft.irfft(f, n)
    return v / (np.abs(v).max() + 1e-9)


# ---------------- geometry ----------------
def thigh(name, seed, a, b, ht):
    """Boneless thigh: lobed, lumpy, folded; flat on the bars, rounded at the edges."""
    rng = np.random.default_rng(seed)
    nt, nr = 160, 48
    th = np.linspace(0, 2 * math.pi, nt, endpoint=False)
    edge = 1 + 0.22 * smooth_noise(nt, 5, rng) + 0.06 * smooth_noise(nt, 16, rng)
    lumps = [(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0.25, 0.5), rng.uniform(-0.35, 0.45)) for _ in range(9)]
    folds = [(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, math.pi), rng.uniform(0.05, 0.14)) for _ in range(2)]
    from scipy.ndimage import gaussian_filter, map_coordinates
    fa = gaussian_filter(rng.standard_normal((96, 96)), 2.2); fa /= fa.std()
    fb = gaussian_filter(rng.standard_normal((96, 96)), 0.9); fb /= fb.std()
    crust = lambda u, v: float(map_coordinates(fa, [[(v + 1.3) / 2.6 * 95], [(u + 1.3) / 2.6 * 95]], order=1)[0]) * 0.045 + \
                         float(map_coordinates(fb, [[(v + 1.3) / 2.6 * 95], [(u + 1.3) / 2.6 * 95]], order=1)[0]) * 0.014
    verts, faces = [], []
    def height(u, v, d):
        h = (1 - d ** 2.4) ** 0.65 + crust(u, v)
        for cx, cy, s, amp in lumps:
            h += amp * 0.18 * math.exp(-((u - cx) ** 2 + (v - cy) ** 2) / (s * s))
        for cx, cy, ang, dep in folds:      # creases where the meat folds over itself
            dist = abs((u - cx) * math.sin(ang) - (v - cy) * math.cos(ang))
            along = abs((u - cx) * math.cos(ang) + (v - cy) * math.sin(ang))
            h -= dep * math.exp(-(dist / 0.07) ** 2) * math.exp(-(along / 0.45) ** 2)
        return max(0.05, h)
    verts.append((0.0, 0.0, ht * height(0, 0, 0)))
    for k in range(1, nr + 1):
        d = (k / nr) ** 0.8
        for i in range(nt):
            u, v = d * edge[i] * math.cos(th[i]), d * edge[i] * math.sin(th[i])
            z = ht * height(u, v, d) * (1 - ss(0.86, 1.0, d) * 0.92)
            verts.append((a * u, b * v, z + 0.0006))
    for i in range(nt):
        faces.append((0, 1 + i, 1 + (i + 1) % nt))
    for k in range(nr - 1):
        b0, b1 = 1 + k * nt, 1 + (k + 1) * nt
        for i in range(nt):
            j = (i + 1) % nt
            faces.append((b0 + i, b1 + i, b1 + j, b0 + j))
    o = rig.mesh_from(verts, faces, name)
    o.data.shade_smooth()
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = 1; s.render_levels = 1
    return o


def chunk(name, rng, size):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
    o = bpy.context.object; o.name = name
    v = rig.verts_np(o.data)
    n = v / np.linalg.norm(v, axis=1, keepdims=True)
    k = rng.standard_normal((6, 3))
    disp = sum(0.12 * np.sin(n @ k[i] * (2 + i) + rng.uniform(0, 6)) for i in range(6))
    facets = np.max(n @ (rng.standard_normal((5, 3)) / 1.0).T, axis=1)   # flat breaks like split charcoal
    v = n * (1 + disp - 0.25 * np.clip(facets - 0.7, 0, 1))[:, None]
    v *= np.array([size * rng.uniform(0.8, 1.3), size * rng.uniform(0.6, 1.0), size * rng.uniform(0.45, 0.75)])
    rig.set_verts(o.data, v)
    o.data.shade_flat()
    return o


# ---------------- materials ----------------
def chicken_mat():
    m = bpy.data.materials.new('Adobo'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    geo = N.new('ShaderNodeNewGeometry')
    # grill marks from the first side: dark bands across the meat, broken where it didn't touch
    mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(38))
    Lk.new(tc.outputs['Object'], mp.inputs['Vector'])
    sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(mp.outputs['Vector'], sep.inputs[0])
    band = M(N, Lk, 'ABSOLUTE', M(N, Lk, 'SUBTRACT', M(N, Lk, 'FRACT', M(N, Lk, 'DIVIDE', sep.outputs['Y'], 0.022)), 0.5))   # 0.5 on a mark
    halo = MR(N, Lk, band, 0.30, 0.42, 0.0, 1.0)
    mark = MR(N, Lk, band, 0.37, 0.45, 0.0, 1.0)
    brk = N.new('ShaderNodeTexNoise'); brk.inputs['Scale'].default_value = 60; brk.inputs['Detail'].default_value = 4
    Lk.new(tc.outputs['Object'], brk.inputs['Vector'])
    brkm = MR(N, Lk, brk.outputs['Fac'], 0.30, 0.58, 0.0, 1.0)
    mark = M(N, Lk, 'MULTIPLY', mark, brkm)
    halo = M(N, Lk, 'MULTIPLY', halo, brkm)
    # only on the top
    up = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], up.inputs[0])
    mark = M(N, Lk, 'MULTIPLY', mark, MR(N, Lk, up.outputs['Z'], 0.55, 0.85, 0.0, 1.0))
    # marinade: brick red-brown with darker cooked patches and golden fat; chili flecks
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 90; n1.inputs['Detail'].default_value = 6; n1.inputs['Roughness'].default_value = 0.6
    Lk.new(tc.outputs['Object'], n1.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.30; cr.elements[0].color = (0.030, 0.008, 0.003, 1)
    cr.elements[1].position = 0.70; cr.elements[1].color = (0.15, 0.042, 0.014, 1)
    e = cr.elements.new(0.50); e.color = (0.085, 0.020, 0.006, 1)
    e = cr.elements.new(0.88); e.color = (0.24, 0.072, 0.022, 1)
    Lk.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 420
    Lk.new(tc.outputs['Object'], vor.inputs['Vector'])
    fleck = MR(N, Lk, vor.outputs['Distance'], 0.10, 0.04, 0.0, 1.0)
    mixf = N.new('ShaderNodeMix'); mixf.data_type = 'RGBA'
    Lk.new(fleck, mixf.inputs['Factor']); Lk.new(ramp.outputs['Color'], mixf.inputs['A'])
    mixf.inputs['B'].default_value = (0.10, 0.008, 0.003, 1)
    mixm = N.new('ShaderNodeMix'); mixm.data_type = 'RGBA'
    Lk.new(mark, mixm.inputs['Factor']); Lk.new(mixf.outputs['Result'], mixm.inputs['A'])
    mixm.inputs['B'].default_value = (0.006, 0.0035, 0.0025, 1)
    mixh = N.new('ShaderNodeMix'); mixh.data_type = 'RGBA'
    Lk.new(M(N, Lk, 'MULTIPLY', halo, MR(N, Lk, up.outputs['Z'], 0.55, 0.85, 0.0, 1.0)), mixh.inputs['Factor'])
    Lk.new(mixf.outputs['Result'], mixh.inputs['A']); mixh.inputs['B'].default_value = (0.040, 0.012, 0.004, 1)
    Lk.new(mixh.outputs['Result'], mixm.inputs['A'])
    side = MR(N, Lk, up.outputs['Z'], 0.75, 0.25, 0.0, 1.0)
    pt = MR(N, Lk, geo.outputs['Pointiness'], 0.50, 0.44, 0.0, 0.6)
    burn = M(N, Lk, 'MAXIMUM', side, pt)
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    Lk.new(burn, mixc.inputs['Factor']); Lk.new(mixm.outputs['Result'], mixc.inputs['A'])
    mixc.inputs['B'].default_value = (0.018, 0.006, 0.003, 1)
    Lk.new(mixc.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Specular IOR Level'].default_value = 0.32
    jn = N.new('ShaderNodeTexNoise'); jn.inputs['Scale'].default_value = 45; jn.inputs['Detail'].default_value = 3
    Lk.new(tc.outputs['Object'], jn.inputs['Vector'])
    juice = MR(N, Lk, jn.outputs['Fac'], 0.55, 0.68, 0.0, 1.0)
    rough = M(N, Lk, 'SUBTRACT', MR(N, Lk, mark, 0.0, 1.0, 0.58, 0.85), M(N, Lk, 'MULTIPLY', juice, 0.36))
    Lk.new(rough, b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value = 0.0
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.18)
    b.inputs['Subsurface Scale'].default_value = 0.003
    b.inputs['Coat Weight'].default_value = 0.45          # oil and juices
    b.inputs['Coat Roughness'].default_value = 0.18
    Lk.new(MR(N, Lk, mark, 0.0, 1.0, 0.07, 0.0), b.inputs['Coat Weight'])
    # surface: fibres, pores, seared ridges along the marks
    fib = N.new('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 300; fib.inputs['Detail'].default_value = 8
    mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (1.0, 4.0, 1.0)
    Lk.new(tc.outputs['Object'], mp2.inputs['Vector']); Lk.new(mp2.outputs['Vector'], fib.inputs['Vector'])
    h = M(N, Lk, 'ADD', M(N, Lk, 'MULTIPLY', fib.outputs['Fac'], 0.6), M(N, Lk, 'MULTIPLY', mark, -0.35))
    h = M(N, Lk, 'ADD', h, M(N, Lk, 'MULTIPLY', n1.outputs['Fac'], 0.5))
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.3; bump.inputs['Distance'].default_value = 0.0010
    Lk.new(h, bump.inputs['Height']); Lk.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def iron_mat():
    m = bpy.data.materials.new('Iron'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    b.inputs['Metallic'].default_value = 0.3
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 140; nz.inputs['Detail'].default_value = 6
    Lk.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.4; cr.elements[0].color = (0.012, 0.011, 0.010, 1)
    cr.elements[1].position = 0.75; cr.elements[1].color = (0.05, 0.03, 0.02, 1)   # burnt grease, a little rust
    Lk.new(nz.outputs['Fac'], ramp.inputs['Fac']); Lk.new(ramp.outputs['Color'], b.inputs['Base Color'])
    Lk.new(MR(N, Lk, nz.outputs['Fac'], 0.3, 0.8, 0.42, 0.7), b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.3; bump.inputs['Distance'].default_value = 0.0005
    Lk.new(nz.outputs['Fac'], bump.inputs['Height']); Lk.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def coal_mat():
    """Lump charcoal: black, ash on the tops, embers glowing in the cracks. Glow pulses on a closed cycle."""
    m = bpy.data.materials.new('Coal'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); geo = N.new('ShaderNodeNewGeometry')
    vor = N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 70
    Lk.new(tc.outputs['Object'], vor.inputs['Vector'])
    crack = MR(N, Lk, vor.outputs['Distance'], 0.025, 0.0, 0.0, 1.0)
    na = N.new('ShaderNodeTexNoise'); na.name = 'glowA'; na.noise_dimensions = '4D'; na.inputs['Scale'].default_value = 25
    nb = N.new('ShaderNodeTexNoise'); nb.name = 'glowB'; nb.noise_dimensions = '4D'; nb.inputs['Scale'].default_value = 25
    nb.inputs['W'].default_value = 7.3
    for n_ in (na, nb):
        Lk.new(tc.outputs['Object'], n_.inputs['Vector'])
    # periodic flicker: a*cos(phase) + b*sin(phase), set per frame through the two weight nodes
    wa = N.new('ShaderNodeMath'); wa.operation = 'MULTIPLY'; wa.name = 'wa'
    wb = N.new('ShaderNodeMath'); wb.operation = 'MULTIPLY'; wb.name = 'wb'
    Lk.new(M(N, Lk, 'SUBTRACT', na.outputs['Fac'], 0.5), wa.inputs[0])
    Lk.new(M(N, Lk, 'SUBTRACT', nb.outputs['Fac'], 0.5), wb.inputs[0])
    fl = M(N, Lk, 'ADD', M(N, Lk, 'ADD', wa.outputs[0], wb.outputs[0]), 0.5)
    hot = MR(N, Lk, fl, 0.45, 0.80, 0.0, 1.0)
    side = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], side.inputs[0])
    ash = M(N, Lk, 'MULTIPLY', MR(N, Lk, side.outputs['Z'], 0.30, 0.75, 0.0, 1.0), MR(N, Lk, na.outputs['Fac'], 0.38, 0.58, 0.0, 1.0))
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'
    Lk.new(ash, col.inputs['Factor']); col.inputs['A'].default_value = (0.008, 0.0075, 0.007, 1); col.inputs['B'].default_value = (0.36, 0.355, 0.35, 1)
    Lk.new(col.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    glow = M(N, Lk, 'MULTIPLY', M(N, Lk, 'MAXIMUM', crack, M(N, Lk, 'MULTIPLY', hot, 0.2)), hot)
    glow = M(N, Lk, 'MULTIPLY', glow, M(N, Lk, 'SUBTRACT', 1.0, ash))
    b.inputs['Emission Color'].default_value = (1.0, 0.19, 0.025, 1)
    Lk.new(M(N, Lk, 'MULTIPLY', glow, float(os.environ.get('GLOW', '4'))), b.inputs['Emission Strength'])
    m.cycles.emission_sampling = 'NONE'   # seen glowing, not used as lights: the under-light does that job, far cheaper
    return m


def smoke(loc, size, w0):
    """Smoke from the meat: the steam volume, greyer and denser, as one plume."""
    CS.LEVEL = loc[2]
    o, m = CS.steam()
    o.location = (loc[0], loc[1], loc[2] + size[2] / 2 - 0.004)
    o.scale = size
    vol = [x for x in m.node_tree.nodes if x.type == 'PRINCIPLED_VOLUME'][0]
    vol.inputs['Color'].default_value = (0.62, 0.62, 0.64, 1)
    vol.inputs['Emission Color'].default_value = (0.9, 0.88, 0.86, 1)
    m.node_tree.nodes['steamdens'].inputs[1].default_value = float(os.environ.get('SMOKE_D', '22'))
    return o, m, w0


class Scene:
    def __init__(self, res, samples):
        rig.reset()
        sc = self.sc = rig.render_setup(res=res, samples=samples, bounces=8, transparent=False)
        sc.cycles.volume_step_rate = 1.5
        sc.cycles.volume_bounces = 1
        sc.view_settings.look = 'AgX - Medium High Contrast'
        sc.view_settings.exposure = float(os.environ.get('EXPO', '0.0'))
        iron = iron_mat()
        # grate: heavy cast-iron bars along X, rounded tops, on two cross bars
        for k in range(-9, 10):
            y = k * 0.022
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, -0.006))
            o = bpy.context.object; o.scale = (0.56, 0.010, 0.012)
            bpy.ops.object.transform_apply(scale=True)
            bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.0032; bv.segments = 4
            o.data.materials.append(iron)
        for x in (-0.19, 0.19):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, -0.016)); o = bpy.context.object
            o.scale = (0.012, 0.44, 0.012); o.data.materials.append(iron)
        # firebox: dark steel tub
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.075)); box = bpy.context.object
        box.scale = (0.62, 0.48, 0.14)
        bpy.ops.object.transform_apply(scale=True)
        sol = box.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.004
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
        top = [p for p in box.data.polygons if p.normal.z > 0.9][0]; top.select = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
        steel, _ = rig.mat('Steel', **{'Base Color': (0.008, 0.008, 0.008, 1), 'Roughness': 0.55, 'Metallic': 0.8})
        box.data.materials.append(steel)
        # coals
        cm = coal_mat()
        rng = np.random.default_rng(4)
        for i in range(320):
            x, y = rng.uniform(-0.29, 0.29), rng.uniform(-0.225, 0.225)
            s = rng.uniform(0.012, 0.024)
            o = chunk('c%d' % i, rng, s)
            o.location = (x, y, -0.105 + 0.02 * rng.random() + 0.012 * math.exp(-(x * x + y * y) / 0.02))
            o.rotation_euler = Euler(rng.uniform(0, 6.3, 3))
            o.data.materials.append(cm)
        self.coal = cm
        # chicken
        ch = chicken_mat()
        spots = [(-0.062, 0.034, 0.5, 0.066, 0.039), (0.060, 0.040, -0.35, 0.060, 0.037), (-0.045, -0.050, 0.15, 0.068, 0.040), (0.070, -0.046, 0.75, 0.058, 0.036)]
        self.meat = []
        for i, (x, y, r, a, b) in enumerate(spots):
            o = thigh('Thigh%d' % i, 30 + i, a, b, 0.013)
            o.location = (x, y, 0.0); o.rotation_euler.z = r
            o.data.materials.append(ch)
            self.meat.append(o)
        # smoke: two plumes off the meat
        self.plumes = [smoke((-0.05, 0.03, 0.016), (0.16, 0.16, 0.26), 0.0), smoke((0.06, -0.04, 0.016), (0.15, 0.15, 0.24), 5.0)]
        # light: soft key from behind and left (sheen on the marinade, light through the smoke), a dim front fill,
        # the coals' glow from below, nearly black room
        rig.area('Key', (-0.46, 0.22, 0.36), (0, 0, 0.02), 0.35, float(os.environ.get('KEY', '24')), color=(1.0, 0.92, 0.82))
        rig.area('Fill', (0.35, -0.40, 0.25), (0, 0, 0.02), 0.5, float(os.environ.get('FILL', '2.5')), color=(1.0, 0.95, 0.9))
        lt = bpy.data.lights.new('Under', 'AREA'); lt.shape = 'RECTANGLE'; lt.size = 0.55; lt.size_y = 0.42
        lt.energy = float(os.environ.get('UNDER', '2.5')); lt.color = (1.0, 0.33, 0.07)
        lo = bpy.data.objects.new('Under', lt); bpy.context.collection.objects.link(lo); lo.location = (0, 0, -0.07); lo.rotation_euler = (math.pi, 0, 0)   # facing up at the bars
        lo.visible_camera = False
        rig.world_gradient(top=0.004, mid=0.002, bottom=0.001, strength=1.0)
        self.cam = rig.camera((0, -0.4, 0.3), (0, 0, 0.0), lens=70, fstop=4.0)
        self.cam.data.clip_start = 0.01
        self.ph_x = smooth_noise(L, 3, np.random.default_rng(8))
        self.ph_y = smooth_noise(L, 3, np.random.default_rng(9))

    def apply(self, g, smoke_g=None):
        u = min(1.0, g / (I - 1))
        s = 1 - (1 - u) ** 2.2
        el = math.radians(80) + (math.radians(37) - math.radians(80)) * s
        az = math.radians(-8) * s
        dist = 0.95 * (0.53 / 0.95) ** s
        tgt = Vector((0.0, -0.01 * s, 0.012))
        ph = ((g - I) % L) if g >= I else 0
        k = ss(0, 1, (g - I + 1) / 24) if g >= I else 0.0        # the drift eases in after the push
        drift = Vector((0.006 * self.ph_x[ph], 0.0, 0.004 * self.ph_y[ph])) * k
        off = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
        self.cam.location = tgt + off + drift
        rig.look_at(self.cam, tgt)
        self.cam.data.dof.focus_distance = (self.cam.location - Vector((0.0, -0.035, 0.015))).length
        self.cam.data.dof.aperture_fstop = 8.0 + (4.0 - 8.0) * s
        a = 2 * math.pi * (ph / L)
        n = self.coal.node_tree.nodes
        n['wa'].inputs[1].default_value = math.cos(a)
        n['wb'].inputs[1].default_value = math.sin(a)
        sec = (g if smoke_g is None else smoke_g) / FPS + 5.0
        for o, m, w0 in self.plumes:
            nn = m.node_tree.nodes
            nn['steamnoise'].inputs['W'].default_value = w0 + sec * 0.25
            nn['steammap'].inputs['Location'].default_value = (0, 0, -sec * 0.05 / 0.20 * 0.42)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = a[0], int(a[1]), int(a[2])
    which = a[3] if len(a) > 3 else 'all'
    N = I + L
    sets = {'all': range(1, N + X + 1), 'intro': range(1, I + 1), 'loop': range(I + 1, N + 1), 'extra': range(N + 1, N + X + 1)}
    frames = list(sets[which]) if which in sets else [int(x) for x in which.split(',')]
    os.makedirs(outdir, exist_ok=True)
    S = Scene(res, samples)
    for f in frames:
        if f > N:
            e = f - N - 1
            S.apply(I + e, smoke_g=N + e)
        else:
            S.apply(f - 1)
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
