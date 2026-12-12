# Espresso on a saucer in window light: a white porcelain cup and saucer on a warm plaster table, low sun through
# blinds laying soft stripes across it, crema drifting, steam rising. Frames 1..I: the camera comes down from
# straight above into a three-quarter view; I+1..I+L: cup and saucer turn once (the coffee stays put, as liquid
# does); then X extra frames that repeat the turn's first angles with the steam running on, for the page's
# cross-fade over the loop seam. The crema moves in a cycle of exactly one turn, so only the steam needs the fade.
# espresso.py -- OUTDIR RES SAMPLES [all|intro|loop|extra|1,2,3]
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
import bpy
from mathutils import Vector
import rig
from coffee import lathe, foam_mat
import coffee_steam as CS

I, L, X, FPS = 56, 192, 24, 24
G_HIT = 26                     # frame index where a drop lands in the cup during the entrance
HIT = (0.0045, 0.0025)          # where it lands (m from the cup's centre)
V1 = 2 * math.pi / L
SAUCER_TOP = 0.0030            # the cup stands in the saucer's well at this height
LEVEL = SAUCER_TOP + 0.0455    # coffee surface (world z)
RISE = 0.06                    # steam rise, m/s
EXPO = float(os.environ.get('EXPO', '0.45'))

# porcelain profiles (radius, z), outer skin from the foot up, round over the lip, inner skin back down
CUP = [(0.0, 0.0035), (0.0150, 0.0035), (0.0172, 0.0012), (0.0182, 0.0), (0.0196, 0.0), (0.0206, 0.0016),
       (0.0226, 0.0046), (0.0256, 0.0102), (0.0286, 0.0192), (0.0307, 0.0292), (0.0319, 0.0392), (0.0324, 0.0482),
       (0.0325, 0.0552), (0.0322, 0.0578), (0.0314, 0.0589), (0.0303, 0.0590), (0.0295, 0.0582),
       (0.0292, 0.0560), (0.0292, 0.0482), (0.0287, 0.0392), (0.0275, 0.0292), (0.0253, 0.0200),
       (0.0219, 0.0128), (0.0164, 0.0080), (0.0080, 0.0062), (0.0, 0.0060)]
INNER = CUP[17:]
SAUCER = [(0.0, SAUCER_TOP), (0.0255, SAUCER_TOP), (0.0290, 0.0034), (0.0325, 0.0047), (0.0400, 0.0064),
          (0.0520, 0.0092), (0.0600, 0.0119), (0.0637, 0.0133), (0.0652, 0.0131), (0.0659, 0.0121),
          (0.0651, 0.0106), (0.0590, 0.0084), (0.0480, 0.0052), (0.0380, 0.0024), (0.0336, 0.0005),
          (0.0326, 0.0), (0.0292, 0.0), (0.0281, 0.0009), (0.0, 0.0009)]


def inner_r(z):
    zs = [p[1] for p in INNER][::-1]; rs = [p[0] for p in INNER][::-1]
    return float(np.interp(z, zs, rs))


def ss(a, b, t):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


# ---------- crema: painted per frame from fixed random fields, so the pattern drifts in a closed cycle ----------
class Crema:
    N = 1024

    def __init__(self, seed=11):
        rng = np.random.default_rng(seed)
        n = self.N
        def field(sig, shape=(n, n), mode='wrap'):
            f = gaussian_filter(rng.standard_normal(shape), sig, mode=mode)
            return (f - f.mean()) / f.std()
        self.big = [field(70) for _ in range(3)]       # broad light and dark drifts
        self.mid = [field(22) for _ in range(3)]       # mottling
        self.fleck = field((1.3, 9), (512, 2048), ('nearest', 'wrap'))   # polar: thin streaks that follow the cup
        y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
        self.x, self.y = x, -y
        self.r = np.hypot(x, y)
        self.th = np.arctan2(self.y, self.x)
        # bubbles near the wall: fixed in place
        self.bub = np.zeros((n, n))
        for _ in range(70):
            rr = 0.80 + 0.17 * rng.random() ** 0.6
            a = rng.random() * 2 * math.pi
            s = (4 + 10 * rng.random() ** 2) / n * 2
            d = np.hypot(self.x - rr * math.cos(a), self.y - rr * math.sin(a)) / s
            self.bub = np.maximum(self.bub, np.clip(1 - d * d, 0, 1) ** 0.5)

    def frame(self, phase, path_c, path_h, age=None, R=0.029):
        """phase in [0,1): one closed cycle per turn. age: seconds since the drop landed (entrance only)."""
        c, s = math.cos(2 * math.pi * phase), math.sin(2 * math.pi * phase)
        k = 0.9 + 0.25 * s                                  # the swirl winds and unwinds a little
        tw = k * self.r ** 1.4 + 0.05 * c
        xs = self.x * np.cos(tw) - self.y * np.sin(tw)
        ys = self.x * np.sin(tw) + self.y * np.cos(tw)
        co = [(1 - ys) / 2 * self.N - 0.5, (xs + 1) / 2 * self.N - 0.5]
        mix = lambda F: (F[0] + 0.45 * (F[1] * c + F[2] * s)) / math.hypot(1, 0.45)
        big = map_coordinates(mix(self.big), co, order=1, mode='wrap')
        mid = map_coordinates(mix(self.mid), co, order=1, mode='wrap')
        th2 = (self.th - 1.4 * self.r - 0.04 * s) % (2 * math.pi)
        fl = map_coordinates(self.fleck, [np.clip(self.r, 0, 1) * 511, th2 / (2 * math.pi) * 2048], order=1, mode='wrap')
        T = 0.56 + 0.15 * big + 0.12 * mid
        T -= 0.40 * np.clip((fl - 0.6) / 1.1, 0, 1)        # dark tiger flecks
        T -= 0.30 * np.clip((self.r - 0.78) / 0.19, 0, 1) ** 1.6   # darker ring against the porcelain
        T += 0.18 * self.bub
        hole = ring = 0
        if age is not None and age >= 0:   # the drop parts the crema, darker coffee shows, then it closes again
            d = np.hypot(self.x - HIT[0] / R, self.y - HIT[1] / R)
            rh = 0.08 + 0.30 * ss(0, 0.4, age); k = 1 - ss(0.2, 1.1, age)
            hole = k * np.exp(-(d / rh) ** 2); ring = k * np.exp(-((d - rh * 1.15) / 0.05) ** 2)
            # the rings running out from it show in the crema as light and dark bands
            dm = d * R; front = np.clip((0.06 * age + 0.002 - dm) / 0.003, 0, 1)
            wav = np.sin(2 * math.pi / 0.0085 * (dm - 0.06 * age)) * front / (1 + dm / 0.012) * math.exp(-age / 0.45) * (1 - ss(0.9, 1.25, age))
            T = T - 0.5 * hole + 0.18 * ring + 0.20 * wav
        T = np.clip(T, 0, 1)
        dark = np.array((0.060, 0.026, 0.010)); midc = np.array((0.33, 0.165, 0.060)); light = np.array((0.66, 0.42, 0.19))
        u = T[..., None]
        col = np.where(u < 0.5, dark + (midc - dark) * (u / 0.5), midc + (light - midc) * ((u - 0.5) / 0.5))
        srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(col, 1 / 2.4) - 0.055)
        Image.fromarray((np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path_c)
        h = 0.5 + 0.10 * mid + 0.12 * np.clip(fl, -2, 2) / 2 + 0.35 * self.bub - 0.2 * hole + 0.1 * ring
        Image.fromarray((np.clip(h, 0, 1) * 65535).astype(np.uint16)).save(path_h)


# ---------- materials ----------
def node_math(N, L, op, a, b=None):
    return CS.node_math(N, L, op, a, b)


def porcelain():
    m = bpy.data.materials.new('Porcelain'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.80, 0.795, 0.78, 1)
    b.inputs['Roughness'].default_value = 0.07
    b.inputs['Coat Weight'].default_value = 0.35
    b.inputs['Coat Roughness'].default_value = 0.03
    b.inputs['Subsurface Weight'].default_value = 0.08
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.9, 0.75)
    b.inputs['Subsurface Scale'].default_value = 0.002
    return m


def coffee_mat(img_c, img_h):
    m = bpy.data.materials.new('Crema'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.18
    b.inputs['Specular IOR Level'].default_value = 0.5
    b.inputs['Coat Weight'].default_value = 0.3
    b.inputs['Coat Roughness'].default_value = 0.05
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    R = inner_r(LEVEL - SAUCER_TOP)
    mp.inputs['Scale'].default_value = (0.5 / R, 0.5 / R, 1)
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    tcol = N.new('ShaderNodeTexImage'); tcol.image = img_c; tcol.interpolation = 'Cubic'; tcol.extension = 'EXTEND'
    th = N.new('ShaderNodeTexImage'); th.image = img_h; th.interpolation = 'Cubic'; th.extension = 'EXTEND'
    img_h.colorspace_settings.name = 'Non-Color'
    for t in (tcol, th):
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
    L.new(tcol.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25; bump.inputs['Distance'].default_value = 0.0004
    L.new(th.outputs['Color'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def plaster():
    m = bpy.data.materials.new('Plaster'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.9
    b.inputs['Specular IOR Level'].default_value = 0.25
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 6.0; n1.inputs['Detail'].default_value = 3.0
    L.new(tc.outputs['Object'], n1.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.66, 0.57, 0.46, 1)
    ramp.color_ramp.elements[1].color = (0.72, 0.63, 0.51, 1)
    L.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 260.0; n2.inputs['Detail'].default_value = 6.0
    n2.inputs['Roughness'].default_value = 0.6
    L.new(tc.outputs['Object'], n2.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.0006
    L.new(n2.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def blinds(o):
    """Window gobo: slats of a blind, soft-edged, inside the window's opening. Casts shadows only."""
    m = bpy.data.materials.new('Blinds'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N['Principled BSDF'])
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    # object coords span -0.5..0.5 over the plane; slats run along X
    per = 0.034
    v = node_math(N, L, 'FRACT', node_math(N, L, 'DIVIDE', sep.outputs['Y'], per))
    tri = node_math(N, L, 'ABSOLUTE', node_math(N, L, 'SUBTRACT', v, 0.5))          # 0 at slat centre gap .. 0.5
    gap = CS.maprange(N, L, tri, 0.30, 0.20, 0.0, 1.0)                           # open between slats
    # window opening: soft rectangle, with one mullion
    ax = node_math(N, L, 'ABSOLUTE', node_math(N, L, 'SUBTRACT', sep.outputs['X'], 0.04))
    ay = node_math(N, L, 'ABSOLUTE', sep.outputs['Y'])
    win = node_math(N, L, 'MULTIPLY', CS.maprange(N, L, ax, 0.30, 0.22, 0.0, 1.0), CS.maprange(N, L, ay, 0.30, 0.22, 0.0, 1.0))
    mul = CS.maprange(N, L, node_math(N, L, 'ABSOLUTE', node_math(N, L, 'SUBTRACT', sep.outputs['X'], -0.12)), 0.006, 0.014, 0.0, 1.0)
    op = node_math(N, L, 'MULTIPLY', node_math(N, L, 'MULTIPLY', gap, win), mul)
    tr = N.new('ShaderNodeBsdfTransparent'); dk = N.new('ShaderNodeBsdfDiffuse'); dk.inputs['Color'].default_value = (0, 0, 0, 1)
    mx = N.new('ShaderNodeMixShader')
    L.new(op, mx.inputs['Fac']); L.new(dk.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    o.data.materials.append(m)
    for k in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        setattr(o, k, False)


def handle(mat):
    cd = bpy.data.curves.new('HandleC', 'CURVE'); cd.dimensions = '3D'
    sp = cd.splines.new('NURBS')
    pts = [(0.0285, 0.0505), (0.0360, 0.0532), (0.0450, 0.0515), (0.0488, 0.0440), (0.0470, 0.0335),
           (0.0405, 0.0262), (0.0300, 0.0222), (0.0260, 0.0215)]
    sp.points.add(len(pts) - 1)
    for p, (x, z) in zip(sp.points, pts):
        p.co = (x, 0.0, z + SAUCER_TOP, 1.0)
    sp.use_endpoint_u = True; sp.order_u = 4; sp.resolution_u = 24
    cd.bevel_depth = 0.0040; cd.bevel_resolution = 6; cd.use_fill_caps = True
    o = bpy.data.objects.new('Handle', cd); bpy.context.collection.objects.link(o)
    o.scale = (1, 0.72, 1)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.object
    o.data.shade_smooth()
    o.data.materials.append(mat)
    return o


def liquid_disc(level, R, segs=200, rings=96):
    verts = [(0.0, 0.0, level)]; faces = []
    for k in range(1, rings + 1):
        rr = R * (k / rings) ** 0.7
        for i in range(segs):
            a = 2 * math.pi * i / segs
            verts.append((rr * math.cos(a), rr * math.sin(a), level + 0.0007 * (rr / R) ** 16))
    for i in range(segs):
        faces.append((0, 1 + i, 1 + (i + 1) % segs))
    for k in range(rings - 1):
        b0 = 1 + k * segs; b1 = 1 + (k + 1) * segs
        for i in range(segs):
            j = (i + 1) % segs
            faces.append((b0 + i, b1 + i, b1 + j, b0 + j))
    o = rig.mesh_from(verts, faces, 'Coffee'); o.data.shade_smooth()
    return o


class Scene:
    def __init__(self, res, samples, tmp):
        rig.reset()
        self.tmp = tmp
        sc = self.sc = rig.render_setup(res=res, samples=samples, bounces=8, transparent=False)
        sc.cycles.volume_step_rate = 1.5
        sc.cycles.volume_bounces = 1
        sc.view_settings.look = 'AgX - Base Contrast'
        sc.view_settings.exposure = EXPO
        self.spin = bpy.data.objects.new('Spin', None); bpy.context.collection.objects.link(self.spin)
        por = porcelain()
        cup = lathe([(r, z + SAUCER_TOP) for r, z in CUP], 192, 'Cup'); cup.data.materials.append(por)
        sau = lathe(SAUCER, 192, 'Saucer'); sau.data.materials.append(por)
        for o in (cup, sau):
            s = o.modifiers.new('s', 'SUBSURF'); s.levels = 1; s.render_levels = 2
        h = handle(por)
        for o in (cup, sau, h):
            o.parent = self.spin
        # coffee: stays still while the cup turns around it
        self.cr = Crema()
        self.pc, self.ph = os.path.join(tmp, 'crema_c.png'), os.path.join(tmp, 'crema_h.png')
        self.cr.frame(0.0, self.pc, self.ph)
        self.img_c = bpy.data.images.load(self.pc); self.img_h = bpy.data.images.load(self.ph)
        R = inner_r(LEVEL - SAUCER_TOP) + 0.0004
        disc = liquid_disc(LEVEL, R); disc.data.materials.append(coffee_mat(self.img_c, self.img_h))
        self.disc, self.R = disc, R
        co = np.zeros(len(disc.data.vertices) * 3); disc.data.vertices.foreach_get('co', co)
        self.base = co.reshape(-1, 3).copy()
        # the drop and the little jet that bounces back up: plain coffee, dark and glossy
        lq = bpy.data.materials.new('Liquid'); lq.use_nodes = True
        lb = lq.node_tree.nodes['Principled BSDF']
        lb.inputs['Base Color'].default_value = (0.11, 0.045, 0.014, 1); lb.inputs['Roughness'].default_value = 0.02
        lb.inputs['Transmission Weight'].default_value = 0.35
        lb.inputs['IOR'].default_value = 1.34; lb.inputs['Coat Weight'].default_value = 0.6
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
        self.drop = bpy.context.object; self.drop.data.materials.append(lq); self.drop.data.shade_smooth()
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
        self.jet = bpy.context.object; self.jet.data.materials.append(lq); self.jet.data.shade_smooth()
        # a few glossy bubbles where the crema meets the wall
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0)
        bub = bpy.context.object.data; bub.materials.append(foam_mat()); bpy.data.objects.remove(bpy.context.object)
        for p in bub.polygons: p.use_smooth = True
        rng = np.random.default_rng(5)
        for i in range(90):
            s = rng.uniform(0.0003, 0.0009); a = rng.random() * 2 * math.pi
            rr = R - 0.0004 - s - 0.0016 * rng.random() ** 2
            o = bpy.data.objects.new('b%d' % i, bub); bpy.context.collection.objects.link(o)
            o.location = (rr * math.cos(a), rr * math.sin(a), LEVEL + 0.0007 * (rr / R) ** 16 - s * 0.4)
            o.scale = (s, s, s * 0.75)
        # table
        bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, 0))
        bpy.context.object.data.materials.append(plaster())
        # steam (from the diner scene), sitting on this cup
        CS.LEVEL = LEVEL
        os.environ.setdefault('STEAM_D', '12'); os.environ.setdefault('STEAM_K', '36')
        self.steam, self.stm = CS.steam()
        vol = [x for x in self.stm.node_tree.nodes if x.type == 'PRINCIPLED_VOLUME'][0]
        vol.inputs['Color'].default_value = (0.9, 0.9, 0.9, 1)   # white wisps: scatter the sun, don't grey the table
        self.steam.hide_render = bool(os.environ.get('NOSTEAM'))
        # light: low sun through a blind (back left), soft sky fill, and the window itself for reflections
        az, el = math.radians(128), math.radians(30)
        d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))   # toward the sun
        sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = float(os.environ.get('SUN', '7.0'))
        sun.angle = math.radians(2.6); sun.color = (1.0, 0.90, 0.76)
        so = bpy.data.objects.new('Sun', sun); bpy.context.collection.objects.link(so)
        so.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=tuple(d * 0.55))
        gob = bpy.context.object; gob.scale = (1.4, 1.4, 1)
        gob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        blinds(gob)
        rig.emission_plane('Window', (0.5, 0.45), tuple(d * 0.9), d.to_track_quat('-Z', 'Y').to_euler(), 3.0,
                           color=(1.0, 0.95, 0.88))
        bpy.data.objects['Window'].visible_shadow = False   # it sits behind the blind, in the sun's path
        w = rig.world_gradient(top=0.42, mid=0.30, bottom=0.22, strength=float(os.environ.get('FILL', '0.85')), tint=(1.0, 0.95, 0.88))
        self.cam = rig.camera((0, -0.3, 0.3), (0, 0, 0.03), lens=70, fstop=9)
        self.cam.data.clip_start = 0.01

    def apply(self, g, steam_g=None):
        """g: 0-based frame index; steam_g: steam clock when it runs past the end (blend frames)."""
        u = min(1.0, g / (I - 1))
        s = 1 - (1 - u) ** 2.2
        el = math.radians(86) + (math.radians(47) - math.radians(86)) * s
        dist = 0.64 * (0.43 / 0.64) ** s
        tgt = Vector((0, 0, 0.012 + 0.020 * s))
        self.cam.location = tgt + Vector((0, -math.cos(el), math.sin(el))) * dist
        rig.look_at(self.cam, tgt)
        self.cam.data.dof.focus_distance = dist
        if g <= I:
            x = g / I; a = V1 * I * (x ** 3 - x ** 4 / 2)
        else:
            a = V1 * I / 2 + V1 * (g - I)
        self.spin.rotation_euler.z = math.radians(-30) + a
        phase = ((g - I) / L) % 1.0 if g > I else 0.0
        age = (g - G_HIT) / FPS if G_HIT <= g < I else None
        self.cr.frame(phase, self.pc, self.ph, age, self.R)
        self.liquid(g, phase)
        self.img_c.reload(); self.img_h.reload()
        sec = (g if steam_g is None else steam_g) / FPS + 6.0     # steam already well up at the first frame
        n = self.stm.node_tree.nodes
        n['steamnoise'].inputs['W'].default_value = sec * 0.22
        n['steammap'].inputs['Location'].default_value = (0, 0, -sec * RISE / 0.20 * 0.42)


def _liquid(self, g, phase):
    """The coffee surface: a drop falls in during the entrance (ripples ring out and are gone before the loop),
    then a faint slosh that repeats exactly once a turn."""
    b = self.base; x, y = b[:, 0], b[:, 1]
    r0 = np.hypot(x, y); th = np.arctan2(y, x); R = self.R
    z = b[:, 2] + 0.00010 * np.sin(2 * math.pi * 3 * phase + 2 * th) * (r0 / R) ** 2 \
        + 0.00007 * np.sin(2 * math.pi * 2 * phase - 3 * th) * (r0 / R) ** 3
    dz, dr = 0.0034, 0.0034
    g0 = G_HIT - 10
    self.drop.hide_render = not (g0 <= g < G_HIT)
    if g0 <= g < G_HIT:
        u = (g - g0) / (G_HIT - g0)
        self.drop.location = (HIT[0], HIT[1], LEVEL + dz + 0.09 * (1 - u * u))
        self.drop.scale = (dr * 0.92, dr * 0.92, dz * 1.25)
    self.jet.hide_render = not (G_HIT < g <= G_HIT + 9)
    if G_HIT < g <= G_HIT + 9:
        h = 0.017 * math.sin(math.pi * (g - G_HIT) / 10)
        w = 0.0027 * (1 - 0.35 * (g - G_HIT) / 10)
        self.jet.location = (HIT[0], HIT[1], LEVEL + h / 2 - 0.0005)
        self.jet.scale = (w, w, h / 2 + w)
    if G_HIT <= g < I:
        age = (g - G_HIT) / FPS
        r = np.hypot(x - HIT[0], y - HIT[1])
        k, c = 2 * math.pi / 0.0085, 0.06
        front = np.clip((c * age + 0.002 - r) / 0.003, 0, 1)
        A = 0.0012 * math.exp(-age / 0.45) * (1 - ss(I - 14, I - 1, g))
        z = z + A * np.sin(k * (r - c * age)) * front / (1 + r / 0.012)
        z = z - 0.0024 * np.exp(-(r / 0.0055) ** 2) * max(0.0, 1 - age / 0.15)   # the dent where it landed
    co = b.copy(); co[:, 2] = z
    self.disc.data.vertices.foreach_set('co', co.ravel()); self.disc.data.update()


Scene.liquid = _liquid


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = a[0], int(a[1]), int(a[2])
    which = a[3] if len(a) > 3 else 'all'
    N = I + L
    sets = {'all': range(1, N + X + 1), 'intro': range(1, I + 1), 'loop': range(I + 1, N + 1), 'extra': range(N + 1, N + X + 1)}
    frames = list(sets[which]) if which in sets else [int(x) for x in which.split(',')]
    os.makedirs(outdir, exist_ok=True)
    tmp = os.path.join(outdir, '_tmp'); os.makedirs(tmp, exist_ok=True)
    S = Scene(res, samples, tmp)
    for f in frames:
        if f > N:      # blend frame: same angle and crema as loop frame f-N (index I+e), steam carrying on past the end
            e = f - N - 1
            S.apply(I + e, steam_g=N + e)
        else:
            S.apply(f - 1)
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
