# A full diner mug of black coffee, steaming, on a dark polished counter.
# The first INTRO share of the frames is the entrance (the page plays it by itself): the camera starts looking
# straight down into the cup through the steam and rises out to a three-quarter view. The rest is scroll: the mug
# turns once on the spot while the steam keeps rising.
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import bpy
from mathutils import Vector
import rig
from coffee import PROFILE, lathe, ceramic, handle, coffee_mat, foam_mat, surface_mesh, set_mesh, inner_r, ss, lerp

LEVEL = 0.0835      # coffee surface height (a full mug)
INTRO = 0.22        # share of the frames used by the entrance (48 of 216: the page plays them in about 2 s)
SECONDS = 14.0      # steam time covered by the whole sequence
RISE = 0.075        # steam rise speed, m/s
BG = (0.012, 0.010, 0.009)  # linear colour the camera sees behind everything


def node_math(N, L, op, a, b=None):
    x = N.new('ShaderNodeMath'); x.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): x.inputs[i].default_value = v
        else: L.new(v, x.inputs[i])
    return x.outputs[0]


def maprange(N, L, sock, a, b, c, d):
    x = N.new('ShaderNodeMapRange'); x.clamp = True
    x.inputs['From Min'].default_value = a; x.inputs['From Max'].default_value = b
    x.inputs['To Min'].default_value = c; x.inputs['To Max'].default_value = d
    L.new(sock, x.inputs['Value'])
    return x.outputs['Result']


def steam():
    """Thin backlit wisps: ridges of a rising, stretched 4D noise, narrow at the coffee and spreading as they climb."""
    H, Wd = 0.20, 0.13
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, LEVEL + H / 2 - 0.004))
    o = bpy.context.object; o.name = 'Steam'; o.scale = (Wd, Wd, H)
    m = bpy.data.materials.new('SteamM'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N['Principled BSDF'])
    vol = N.new('ShaderNodeVolumePrincipled')
    # mostly self-lit: emission renders smooth at low samples, where scattered light off thin wisps stays grainy
    vol.inputs['Color'].default_value = (0.25, 0.25, 0.25, 1)
    vol.inputs['Anisotropy'].default_value = 0.65
    vol.inputs['Emission Color'].default_value = (1.0, 0.97, 0.93, 1)
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.name = 'steammap'
    mp.inputs['Scale'].default_value = (1.0, 1.0, 0.55)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.name = 'steamnoise'; nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 3.0
    nz.inputs['Roughness'].default_value = 0.5; nz.inputs['Distortion'].default_value = 2.4
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    # soft wisps (thin sheets alias into grain when the renderer steps through them)
    sheet = node_math(N, L, 'POWER', maprange(N, L, nz.outputs['Fac'], 0.56, 0.76, 0.0, 1.0), 1.6)
    # shape: born at the coffee, gone by the top; a column that widens as it rises
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    z = sep.outputs['Z']
    fin = maprange(N, L, z, 0.0, 0.07, 0.0, 1.0)
    fout = maprange(N, L, z, 0.78, 0.15, 0.0, 1.0)
    dx = node_math(N, L, 'SUBTRACT', sep.outputs['X'], 0.5)
    dy = node_math(N, L, 'SUBTRACT', sep.outputs['Y'], 0.5)
    rad = node_math(N, L, 'SQRT', node_math(N, L, 'ADD', node_math(N, L, 'MULTIPLY', dx, dx), node_math(N, L, 'MULTIPLY', dy, dy)))
    lim = node_math(N, L, 'ADD', node_math(N, L, 'MULTIPLY', z, 0.20), 0.22)   # allowed radius grows with height
    rr = node_math(N, L, 'DIVIDE', rad, lim)
    fr = maprange(N, L, rr, 1.0, 0.55, 0.0, 1.0)
    d = node_math(N, L, 'MULTIPLY', node_math(N, L, 'MULTIPLY', sheet, fin), node_math(N, L, 'MULTIPLY', fout, fr))
    dens = N.new('ShaderNodeMath'); dens.operation = 'MULTIPLY'; dens.name = 'steamdens'; dens.inputs[1].default_value = float(os.environ.get('STEAM_D', 14))
    L.new(d, dens.inputs[0]); L.new(dens.outputs[0], vol.inputs['Density'])
    glow = N.new('ShaderNodeMath'); glow.operation = 'MULTIPLY'; glow.inputs[1].default_value = float(os.environ.get('STEAM_K', 6))
    L.new(d, glow.inputs[0]); L.new(glow.outputs[0], vol.inputs['Emission Strength'])
    L.new(vol.outputs[0], N['Material Output'].inputs['Volume'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o, m


def counter():
    """Dark polished counter that fades out into the page around the mug."""
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, 0))
    o = bpy.context.object; o.name = 'Counter'
    m = bpy.data.materials.new('CounterM'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.010, 0.008, 0.007, 1)
    b.inputs['Roughness'].default_value = 0.6
    b.inputs['Specular IOR Level'].default_value = 0.0   # no glossy blobs of the lights on the counter
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    rad = node_math(N, L, 'SQRT', node_math(N, L, 'ADD', node_math(N, L, 'MULTIPLY', sep.outputs['X'], sep.outputs['X']),
                                         node_math(N, L, 'MULTIPLY', sep.outputs['Y'], sep.outputs['Y'])))
    # object coords span the 1.2 m plane as -0.5..0.5
    keep = node_math(N, L, 'POWER', maprange(N, L, rad, 0.16, 0.04, 0.0, 1.0), 1.5)
    tr = N.new('ShaderNodeBsdfTransparent')
    mix = N.new('ShaderNodeMixShader')
    L.new(keep, mix.inputs['Fac']); L.new(tr.outputs[0], mix.inputs[1]); L.new(b.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N['Material Output'].inputs['Surface'])
    o.data.materials.append(m)
    return o


class Scene:
    def __init__(self, res, samples):
        rig.reset()
        self.sc = rig.render_setup(res=res, samples=samples, bounces=8)
        self.sc.cycles.volume_step_rate = 1.0
        self.sc.cycles.volume_bounces = 1
        self.spin = bpy.data.objects.new('Spin', None)
        bpy.context.collection.objects.link(self.spin)
        cer = ceramic()
        mug = lathe(PROFILE, 160, 'Mug')
        mug.data.materials.append(cer)
        sub = mug.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
        plain = cer.copy(); plain.name = 'CeramicPlain'
        mx = [n for n in plain.node_tree.nodes if n.type == 'MIX'][0]
        mx.inputs['B'].default_value = mx.inputs['A'].default_value
        h = handle(plain)
        surf = rig.mesh_from([(0, 0, 0)], [], 'Surface'); surf.data.materials.append(coffee_mat())
        set_mesh(surf, *surface_mesh(LEVEL, 0.0, 1.0))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0)
        bub = bpy.context.object.data; bub.materials.append(foam_mat())
        bpy.data.objects.remove(bpy.context.object)
        for p in bub.polygons: p.use_smooth = True
        rng = np.random.default_rng(3)
        R = inner_r(LEVEL)
        kids = [mug, h, surf]
        for i in range(150):   # a ring of small bubbles where fresh coffee meets the mug
            s = rng.uniform(0.00035, 0.0012)
            a = rng.random() * 2 * math.pi
            rr = R - s * 1.1 - 0.0018 * rng.random()
            o = bpy.data.objects.new('b%d' % i, bub); bpy.context.collection.objects.link(o)
            o.location = (rr * math.cos(a), rr * math.sin(a), LEVEL + 0.0008 * (rr / R) ** 18 - s * 0.35)
            o.scale = (s, s, s * 0.8)
            kids.append(o)
        for o in kids:
            o.parent = self.spin
        self.steam, self.stm = steam()
        counter()
        w = rig.world_gradient(top=0.05, mid=0.012, bottom=0.004, strength=1.0, tint=(1.0, 0.93, 0.85))
        # rendered opaque: the camera sees one flat page colour (alpha from thin steam comes out grainy), lighting keeps the gradient
        self.sc.render.film_transparent = False
        wn = w.node_tree.nodes; wl = w.node_tree.links
        out = [x for x in wn if x.type == 'OUTPUT_WORLD'][0]; lit = out.inputs[0].links[0].from_node
        flat = wn.new('ShaderNodeBackground'); flat.inputs['Color'].default_value = (*BG, 1)
        lp = wn.new('ShaderNodeLightPath'); mx = wn.new('ShaderNodeMixShader')
        wl.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); wl.new(lit.outputs[0], mx.inputs[1]); wl.new(flat.outputs[0], mx.inputs[2])
        wl.new(mx.outputs[0], out.inputs[0])
        rig.area('Key', (-0.34, -0.36, 0.40), (0, 0, 0.05), 0.32, 10, color=(1.0, 0.95, 0.88))
        rig.area('Back', (0.06, 0.42, 0.24), (0, 0, 0.14), 0.22, 30, color=(1.0, 0.96, 0.9))
        rig.emission_plane('RimL', (0.06, 0.4), (-0.32, 0.22, 0.16), (0, math.radians(-70), math.radians(-35)), 6.0)
        rig.emission_plane('RimR', (0.06, 0.4), (0.33, 0.20, 0.16), (0, math.radians(70), math.radians(35)), 5.0)
        self.cam = rig.camera((0.0, -0.52, 0.30), (0.0, 0.0, 0.095), lens=85, fstop=8)
        cb = bpy.data.materials['Coffee'].node_tree.nodes['Principled BSDF']
        cb.inputs['Specular IOR Level'].default_value = float(os.environ.get('COFFEE_SPEC', '0.15'))
        self.cam.data.clip_start = 0.01

    def apply(self, t, st=None):
        sec = (t if st is None else st) * SECONDS  # st: steam time, when it runs on past the end (loop blend frames)
        n = self.stm.node_tree.nodes
        n['steamnoise'].inputs['W'].default_value = sec * 0.22
        n['steammap'].inputs['Location'].default_value = (0, 0, -sec * RISE / 0.20 * 0.42)
        u = ss(0.0, INTRO, t)
        cam0 = (0.0, -0.035, 0.36); tg0 = (0.0, 0.0, LEVEL)
        cam1 = (0.0, -0.52, 0.30); tg1 = (0.0, 0.0, 0.095)
        # rise out of the cup first, then swing down to the three-quarter view
        c = Vector(lerp(cam0, cam1, u)); c.z += 0.10 * math.sin(math.pi * u)
        g = Vector(lerp(tg0, tg1, u))
        self.cam.location = c
        rig.look_at(self.cam, g)
        self.cam.data.dof.focus_distance = (g - c).length - lerp(0.0, 0.045, u)
        self.cam.data.dof.aperture_fstop = lerp(5.6, 8.0, u)
        spin = 0.0 if t <= INTRO else (t - INTRO) / (1 - INTRO)
        self.spin.rotation_euler.z = math.radians(-35) + 2 * math.pi * spin


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = args[0], int(args[1]), int(args[2])
    N = int(args[4]) if len(args) > 4 else 216
    extra = len(args) > 3 and args[3] == 'extra'
    frames = list(range(N + 1, N + 25)) if extra else [int(x) for x in args[3].split(',')] if len(args) > 3 and args[3] != 'all' else list(range(1, N + 1))
    S = Scene(res, samples)
    os.makedirs(outdir, exist_ok=True)
    import time
    for f in frames:
        if extra:  # loop blend frames: the turn's first 24 angles (frames 49-72) with the steam carrying on past the last frame
            e = f - N - 1
            S.apply((48 + e) / (N - 1), st=1 + (e + 1) / (N - 1))
        else:
            S.apply((f - 1) / (N - 1))
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
