# Adobo chicken thighs on a ridged cast-iron grill pan: flip to reveal char marks, smoke rising.
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import bpy
from mathutils import Vector, noise
import rig

RIDGE_SP = 0.024
RIDGE_TOP = 0.0145  # z of ridge tops (pan floor 0.008 + ridge 0.0065)

def fbm(x, y, z=0.0, oct=4):
    return noise.fractal(Vector((x, y, z)), 0.8, 2.0, oct)

def thigh_mesh(seed, a=0.066, b=0.044, ht=0.017, hb=0.004, nt=128, np_=64):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 100, 4)
    verts = []
    cook = []
    for i in range(nt):
        th = 2 * math.pi * i / nt
        R0 = 1 / math.sqrt((math.cos(th) / a) ** 2 + (math.sin(th) / b) ** 2)
        R = R0 * (1 + 0.24 * fbm(math.cos(th) * 1.3 + ph[0], math.sin(th) * 1.3 + ph[1], 0, 3) + 0.05 * math.sin(3 * th + ph[2]) + 0.07 * math.sin(2 * th + ph[3]))
        for j in range(1, np_):
            psi = math.pi * j / np_
            c, s = math.cos(psi), math.sin(psi)
            n = 2.6
            rr = R * abs(s) ** (2 / n)
            x, y = rr * math.cos(th), rr * math.sin(th)
            if c >= 0:
                z = ht * abs(c) ** (2 / n)
                # lumps and folds on top
                z += 0.0050 * fbm(x * 13 + ph[0], y * 13 + ph[1], 0, 2) * abs(c) ** 0.5 + 0.0009 * fbm(x * 45 + ph[2], y * 45, 2, 2) * abs(c) ** 0.5
                z += 0.0004 * fbm(x * 160 + ph[2], y * 160 + ph[3], 1, 2) * abs(c) ** 0.3
                # a crease where the thigh folds over itself
                dcr = x * math.cos(ph[2]) + y * math.sin(ph[2]) - 0.012 * math.sin(ph[3]) + 0.004 * fbm(x * 30, y * 30 + ph[0], 3, 2)
                z -= 0.0030 * math.exp(-(dcr / 0.0045) ** 2) * abs(c) ** 0.5
            else:
                z = -hb * abs(c) ** (2 / n)
            # wobble the rim outward a little so edges are not a clean bead
            w = 1 + 0.025 * fbm(x * 36 + ph[3], y * 36, z * 36, 3) * abs(s) ** 4
            verts.append((x * w, y * w, z))
            cook.append(max(0.0, min(1.0, 0.5 - c * 0.9)))
    top = len(verts); verts.append((0, 0, ht + 0.002)); cook.append(0.0)
    bot = len(verts); verts.append((0, 0, -hb)); cook.append(1.0)
    faces = []
    m = np_ - 1
    for i in range(nt):
        i2 = (i + 1) % nt
        for j in range(m - 1):
            faces.append((i * m + j, i2 * m + j, i2 * m + j + 1, i * m + j + 1))
        faces.append((top, i2 * m, i * m))
        faces.append((bot, i * m + m - 1, i2 * m + m - 1))
    o = rig.mesh_from(verts, faces, 'Thigh%d' % seed)
    me = o.data
    att = me.color_attributes.new('cook', 'FLOAT_COLOR', 'POINT')
    col = np.repeat(np.array(cook)[:, None], 4, 1); col[:, 3] = 1
    att.data.foreach_set('color', col.astype(np.float32).ravel())
    me.shade_smooth()
    # z: bottom rests on the ridge tops
    v = rig.verts_np(me); v[:, 2] -= v[:, 2].min(); rig.set_verts(me, v)
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 3
    for nm, kind, sc_, st in (('lump', 'CLOUDS', 0.022, 0.0018), ('fibre', 'STUCCI', 0.0036, 0.0007)):
        tx = bpy.data.textures.new(nm + str(seed), kind)
        tx.noise_scale = sc_
        if kind == 'STUCCI':
            tx.noise_type = 'SOFT_NOISE'; tx.turbulence = 6.0
        else:
            tx.noise_depth = 3
        d = o.modifiers.new(nm, 'DISPLACE'); d.texture = tx; d.strength = st; d.mid_level = 0.5
        d.texture_coords = 'GLOBAL' if False else 'LOCAL'
    return o

def chicken_material():
    m = bpy.data.materials.new('Chicken')
    m.use_nodes = True
    nt = m.node_tree
    N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    geo = N.new('ShaderNodeNewGeometry')
    done = N.new('ShaderNodeValue'); done.name = 'done'; done.outputs[0].default_value = 0.0
    def noise(scale, detail=6, rough=0.6, vec=None, dims='3D'):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        L.new(vec if vec is not None else tc.outputs['Object'], n.inputs['Vector'])
        return n.outputs['Fac']
    def ramp(sock, stops):
        r = N.new('ShaderNodeValToRGB'); cr = r.color_ramp
        cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
        cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p_, c_ in stops[1:-1]:
            e = cr.elements.new(p_); e.color = (*c_, 1)
        L.new(sock, r.inputs['Fac'])
        return r.outputs['Color']
    def mix(fac, a, bb, kind='MIX'):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind
        if isinstance(fac, float): x.inputs['Factor'].default_value = fac
        else: L.new(fac, x.inputs['Factor'])
        for sock, val in (('A', a), ('B', bb)):
            if isinstance(val, tuple): x.inputs[sock].default_value = (*val, 1)
            else: L.new(val, x.inputs[sock])
        return x.outputs['Result']
    def math(op, a, bb=None, clamp=False):
        x = N.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        return x.outputs[0]
    def mr(sock, a, bb, c, d):
        x = N.new('ShaderNodeMapRange'); x.clamp = True
        x.inputs['From Min'].default_value = a; x.inputs['From Max'].default_value = bb
        x.inputs['To Min'].default_value = c; x.inputs['To Max'].default_value = d
        L.new(sock, x.inputs['Value'])
        return x.outputs['Result']
    dn = done.outputs[0]
    # marinade: dark adobo red with brighter chili patches
    patch = noise(38, 6, 0.55)
    marinade = ramp(patch, [(0.38, (0.026, 0.006, 0.003)), (0.52, (0.060, 0.014, 0.005)), (0.66, (0.10, 0.025, 0.009))])
    # browned: caramel / roasted
    roast = ramp(noise(55, 8, 0.6), [(0.35, (0.024, 0.008, 0.004)), (0.55, (0.052, 0.019, 0.008)), (0.72, (0.085, 0.032, 0.012))])
    base = mix(mr(dn, 0.0, 0.8, 0.0, 0.7), marinade, roast)
    # convex bumps and the rim char first (pointiness), more as it cooks
    pt = N.new('ShaderNodeNewGeometry')
    edgechar = math('MULTIPLY', mr(pt.outputs['Pointiness'], 0.5, 0.58, 0.0, 1.0), mr(dn, 0.15, 1.0, 0.0, 1.0))
    charcol = ramp(noise(120, 6, 0.7), [(0.3, (0.008, 0.004, 0.003)), (0.7, (0.03, 0.012, 0.006))])
    base = mix(edgechar, base, charcol)
    # uneven blackened patches, as on a real grill
    base = mix(math('MULTIPLY', mr(noise(14, 4, 0.6), 0.56, 0.7, 0.0, 1.0), mr(dn, 0.3, 1.0, 0.0, 0.9)), base, charcol)
    # grill marks across the pan ridges (world Y), wavy, only after the meat has been on a while
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = (2 * 3.14159265 / 20) / RIDGE_SP
    wv.inputs['Distortion'].default_value = 0.9; wv.inputs['Detail'].default_value = 4; wv.inputs['Detail Scale'].default_value = 3.0
    wv.inputs['Phase Offset'].default_value = 0.0
    L.new(tc.outputs['Generated'] if False else geo.outputs['Position'], wv.inputs['Vector'])
    band = math('MULTIPLY', mr(wv.outputs['Fac'], 0.66, 0.90, 0.0, 1.0), mr(noise(45, 3, 0.6), 0.35, 0.6, 0.45, 1.0))  # broken, uneven marks
    halo = mr(wv.outputs['Fac'], 0.50, 0.80, 0.0, 1.0)
    up = mr(geo.outputs['Normal'] if False else N.new('ShaderNodeNewGeometry').outputs['Normal'], 0.0, 0.0, 0.0, 1.0)
    # top-facing only
    nz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nz.inputs[0])
    topmask = mr(nz.outputs['Z'], 0.35, 0.75, 0.0, 1.0)
    markamt = math('MULTIPLY', topmask, mr(dn, 0.25, 0.85, 0.0, 1.0))
    base = mix(math('MULTIPLY', halo, math('MULTIPLY', markamt, 0.85)), base, (0.035, 0.012, 0.005))
    base = mix(math('MULTIPLY', band, markamt), base, (0.005, 0.0025, 0.0018))
    # spice specks
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 520
    L.new(tc.outputs['Object'], vor.inputs['Vector'])
    speck = mr(vor.outputs['Distance'], 0.10, 0.06, 0.0, 1.0)
    base = mix(math('MULTIPLY', speck, 0.8), base, (0.03, 0.006, 0.004))
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.004; ao.samples = 8
    base = mix(mr(ao.outputs['AO'], 0.35, 0.95, 0.55, 0.0), base, (0.035, 0.005, 0.003))
    L.new(base, b.inputs['Base Color'])
    # oil film: wet in the marinade, patchy, drier on char
    wet = mr(noise(25, 4, 0.5), 0.45, 0.62, 0.0, 1.0)
    vg = N.new('ShaderNodeTexVoronoi'); vg.inputs['Scale'].default_value = 240
    L.new(tc.outputs['Object'], vg.inputs['Vector'])
    glint = mr(vg.outputs['Distance'], 0.16, 0.05, 0.0, 1.0)
    rough = math('ADD', math('MULTIPLY', math('MAXIMUM', math('MULTIPLY', wet, 0.4), glint), -0.26), 0.6)
    rough = math('ADD', rough, math('MULTIPLY', math('MAXIMUM', edgechar, math('MULTIPLY', band, markamt)), 0.5))
    L.new(rough, b.inputs['Roughness'])
    L.new(math('MULTIPLY', wet, mr(dn, 0.0, 1.0, 0.1, 0.03)), b.inputs['Coat Weight'])
    b.inputs['Coat Roughness'].default_value = 0.22
    b.inputs['Specular IOR Level'].default_value = 0.32
    b.inputs['Subsurface Weight'].default_value = 0.12
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
    b.inputs['Subsurface Scale'].default_value = 0.003
    # bump: fibres, pores, sunken marks
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.3, 1.0, 1.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    fib = noise(260, 12, 0.65, vec=mp.outputs['Vector'])
    pores = noise(900, 4, 0.5)
    h = math('ADD', fib, math('MULTIPLY', pores, 0.35))
    h = math('SUBTRACT', h, math('MULTIPLY', math('MULTIPLY', band, markamt), 0.8))
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.0005
    L.new(h, bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def iron_material():
    m = bpy.data.materials.new('Iron')
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.010, 0.010, 0.011, 1)
    b.inputs['Metallic'].default_value = 0.0
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 140; n.inputs['Detail'].default_value = 8
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.22; rr.inputs['To Max'].default_value = 0.55
    L.new(n.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    L.new(n.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def rounded_box(name, size, loc, bevel, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = bevel; bv.segments = 5
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o

def pan(mat):
    W = 0.27
    rounded_box('Floor', (W, W, 0.008), (0, 0, 0.004), 0.002, mat)
    for sx, sy, w, l in ((1, 0, 0.012, W), (-1, 0, 0.012, W), (0, 1, W, 0.012), (0, -1, W, 0.012)):
        rounded_box('Wall', (w, l, 0.045), (sx * (W / 2 - 0.006), sy * (W / 2 - 0.006), 0.0225), 0.004, mat)
    k = 0
    for y in np.arange(-W / 2 + 0.026, W / 2 - 0.02, RIDGE_SP):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=W - 0.02, location=(0, y, 0.0103), rotation=(0, math.pi / 2, 0), vertices=24)
        o = bpy.context.object; o.name = 'Ridge%d' % k; k += 1
        o.scale = (1, 1, 1)
        o.data.materials.append(mat); o.data.shade_smooth()
    # two short helper handles, so the whole pan fits in frame
    for sx in (1, -1):
        rounded_box('Handle', (0.036, 0.07, 0.012), (sx * (W / 2 + 0.014), 0, 0.036), 0.005, mat)

def smoke(mat_strength=1.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.01, 0.12))
    o = bpy.context.object; o.name = 'Smoke'
    o.scale = (0.26, 0.24, 0.22)
    m = bpy.data.materials.new('SmokeM'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N['Principled BSDF'])
    out = N['Material Output']
    vol = N.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.9, 0.9, 0.92, 1)
    vol.inputs['Anisotropy'].default_value = 0.35
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.name = 'smokemap'
    mp.inputs['Scale'].default_value = (14, 14, 6)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 1.2
    nz.noise_dimensions = '4D'; nz.name = 'smokenoise'
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    thr = N.new('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.60; thr.inputs['From Max'].default_value = 0.78
    L.new(nz.outputs['Fac'], thr.inputs['Value'])
    # fade with height and toward the box edges
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    fz = N.new('ShaderNodeMapRange'); fz.inputs['From Min'].default_value = 1.0; fz.inputs['From Max'].default_value = 0.05
    L.new(sep.outputs['Z'], fz.inputs['Value'])
    def edge(sock):
        a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = 2; a.inputs[2].default_value = -1
        L.new(sock, a.inputs[0])
        ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(a.outputs[0], ab.inputs[0])
        s = N.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1; L.new(ab.outputs[0], s.inputs[1])
        return s.outputs[0]
    ex = edge(sep.outputs['X']); ey = edge(sep.outputs['Y'])
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(thr.outputs['Result'], m1.inputs[0]); L.new(fz.outputs['Result'], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(ex, m2.inputs[1])
    m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L.new(m2.outputs[0], m3.inputs[0]); L.new(ey, m3.inputs[1])
    dens = N.new('ShaderNodeMath'); dens.operation = 'MULTIPLY'; dens.name = 'smokedens'; dens.inputs[1].default_value = 9.0 * mat_strength
    L.new(m3.outputs[0], dens.inputs[0]); L.new(dens.outputs[0], vol.inputs['Density'])
    L.new(vol.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o, m

def ss(a, b, t):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)] if isinstance(a, (list, tuple)) else a + (b - a) * t

class Scene:
    def __init__(self, res, samples):
        rig.reset()
        self.sc = rig.render_setup(res=res, samples=samples, bounces=8)
        self.sc.cycles.volume_step_rate = 4.0
        self.sc.cycles.volume_bounces = 1
        iron = iron_material()
        pan(iron)
        self.cm = chicken_material()
        self.thighs = []
        spots = [(-0.060, 0.050, 14, 11), (0.062, 0.042, -18, 23), (0.0, -0.058, 4, 37)]
        for x, y, rot, seed in spots:
            o = thigh_mesh(seed)
            o.data.materials.append(self.cm)
            piv = bpy.data.objects.new('Piv%d' % seed, None)
            bpy.context.collection.objects.link(piv)
            piv.location = (x, y, RIDGE_TOP)
            piv.rotation_euler.z = math.radians(rot)
            o.parent = piv
            # thigh is built raw side up; start flipped so the seared side is hidden (we flip it up later)
            self.thighs.append((piv, o))
        self.smoke, self.smm = smoke()
        self.smoke.hide_render = os.environ.get('NOSMOKE') == '1'
        rig.shadow_catcher(0, size=3)
        rig.world_gradient(top=0.22, mid=0.05, bottom=0.02, strength=1.0, tint=(1.0, 0.97, 0.93))
        rig.emission_plane('Back', (0.30, 0.18), (-0.10, 0.42, 0.40), (math.radians(-50), 0, 0), 22.0, color=(1.0, 0.92, 0.82))
        rig.emission_plane('Side', (0.12, 0.6), (-0.42, -0.05, 0.25), (0, math.radians(-62), 0), 5.0)
        rig.area('Key', (0.35, -0.2, 0.6), (0, 0, 0.02), 0.35, 30, color=(1.0, 0.95, 0.9))
        self.cam = rig.camera((0.0, -0.06, 0.62), (0.0, 0.0, 0.0), lens=60, fstop=8)

    def apply(self, t):
        nodes = self.cm.node_tree.nodes
        nodes['done'].outputs[0].default_value = ss(0.02, 0.85, t)
        ms = self.smm.node_tree.nodes
        ms['smokenoise'].inputs['W'].default_value = t * 6.0
        ms['smokemap'].inputs['Location'].default_value = (0, 0, -t * 3.0)
        k = ss(0.6, 0.72, t) * (1 - ss(0.8, 0.92, t))  # 1 during the close-up, 0 elsewhere (frames outside it unchanged)
        # thinner smoke in the close-up: through the full plume the meat read hazy and grainy
        ms['smokedens'].inputs[1].default_value = (14.0 + 40.0 * ss(0.05, 0.6, t)) * (1 - float(os.environ.get('CK_SMOKE', '0.75')) * k)
        # whole pan in frame with a margin; a close-up while it chars (no text on screen then); back out to finish
        cam0 = (-0.012, -0.08, 0.80); cam1 = (0.016, -0.42, 0.616); cam2 = (0.05, -0.27, 0.21); cam3 = (0.0096, -0.432, 0.605)
        tg0 = (-0.012, 0.0, 0.0); tg2 = (0.03, 0.025, 0.02)
        c = lerp(cam0, cam1, ss(0.0, 0.55, t)); c = lerp(c, cam2, ss(0.6, 0.72, t)); c = lerp(c, cam3, ss(0.8, 0.92, t))
        g = lerp(tg0, tg2, ss(0.6, 0.72, t)); g = lerp(g, tg0, ss(0.8, 0.92, t))
        self.cam.location = c
        rig.look_at(self.cam, g)
        # close-up focus on a thigh's seared top, not the empty pan between them (that left nothing sharp)
        fp = {'near': (0.0, -0.050, 0.030), 'far': (0.052, 0.012, 0.030)}[os.environ.get('CK_FOCUS', 'near')]
        d = (Vector(g) - Vector(c)).normalized()
        self.cam.data.dof.focus_distance = lerp((Vector(g) - Vector(c)).length, (Vector(fp) - Vector(c)).dot(d), k)
        self.cam.data.dof.aperture_fstop = lerp(8, float(os.environ.get('CK_F', '6.3')), k)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = args[0], int(args[1]), int(args[2])
    N = int(args[4]) if len(args) > 4 else 90
    frames = [int(x) for x in args[3].split(',')] if len(args) > 3 and args[3] != 'all' else list(range(1, N + 1))
    S = Scene(res, samples)
    os.makedirs(outdir, exist_ok=True)
    import time
    for f in frames:
        S.apply((f - 1) / (N - 1))
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
