# Barber shears: modeled from 2D outlines (shapely), voxel-remeshed, thickness-shaped, polished steel.
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import bpy
from mathutils import Vector
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity
import rig

MM = 0.001

def blade_poly(L=98.0, W=13.6, sign=1):
    xs = np.linspace(-6, L, 160)
    ye = -6.0 + 5.2 * np.clip(xs / L, 0, 1) ** 1.5
    w = W * np.clip(1 - np.clip(xs / L, 0, 1) ** 2.0, 0, 1) ** 0.72
    ys = ye + w
    pts = list(zip(xs, ye)) + list(zip(xs[::-1], ys[::-1]))
    p = Polygon(pts).buffer(0)
    if sign < 0:
        p = affinity.scale(p, 1, -1, origin=(0, 0))
    return p

def band(centre, w0, w1):
    """Tapered band along a polyline centreline (list of xy), widths w0 -> w1."""
    c = np.array(centre, float)
    # resample smoothly
    t = np.linspace(0, 1, len(c))
    tt = np.linspace(0, 1, 80)
    cx = np.interp(tt, t, c[:, 0]); cy = np.interp(tt, t, c[:, 1])
    d = np.gradient(np.stack([cx, cy], 1), axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    w = (w0 + (w1 - w0) * tt)[:, None] / 2
    left = np.stack([cx, cy], 1) + n * w
    right = np.stack([cx, cy], 1) - n * w
    poly = Polygon(np.vstack([left, right[::-1]])).buffer(0)
    caps = unary_union([Point(cx[0], cy[0]).buffer(w0 / 2, 32), Point(cx[-1], cy[-1]).buffer(w1 / 2, 32)])
    return unary_union([poly, caps])

def ellipse(cx, cy, a, b, rot=0):
    e = affinity.scale(Point(0, 0).buffer(1, 64), a, b)
    e = affinity.rotate(e, rot, origin=(0, 0))
    return affinity.translate(e, cx, cy)

def smooth_fillet(p, r_in=1.6, r_out=0.45):
    p = p.buffer(r_in, 32).buffer(-r_in, 32)
    p = p.buffer(-r_out, 32).buffer(r_out, 32)
    return p

def half_outline(side):
    s = 1 if side == 'A' else -1
    parts = [blade_poly(sign=s), Point(0, 0).buffer(9.6, 64)]
    if side == 'A':
        ring_c, a, b, ai, bi, rot = (-63.0, -16.0), 14.2, 12.2, 9.6, 8.0, -8
        shank = band([(0, 0), (-18, -4.5), (-36, -9.5), (-50, -13.0)], 8.6, 6.6)
        tang = band([(-71, -26.5), (-79, -32.0), (-88, -34.5), (-96, -34.0)], 6.4, 3.0)
        parts += [shank, tang]
    else:
        ring_c, a, b, ai, bi, rot = (-54.0, 15.0), 12.8, 11.2, 8.6, 7.4, 10
        shank = band([(0, 0), (-16, 4.0), (-32, 8.6), (-42, 11.5)], 8.6, 6.8)
        parts += [shank]
    outer = ellipse(*ring_c, a, b, rot)
    parts.append(outer)
    shape = smooth_fillet(unary_union(parts))
    hole = ellipse(*ring_c, ai, bi, rot)
    shape = shape.difference(hole)
    return shape, ring_c

def poly_to_curve(shape, name, thick_mm, bevel_mm):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = (thick_mm / 2 - bevel_mm) * MM
    cu.bevel_depth = bevel_mm * MM
    cu.bevel_resolution = 6
    rings = [shape.exterior] + list(shape.interiors)
    for ring in rings:
        c = np.array(ring.coords)[:-1]
        sp = cu.splines.new('POLY')
        sp.points.add(len(c) - 1)
        for i, (x, y) in enumerate(c):
            sp.points[i].co = (x * MM, y * MM, 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    return o

def thickness_map(v, side, ring_c):
    """Target thickness (m) per vertex, from its xy. Inner face stays at z=0."""
    x = v[:, 0] / MM; y = v[:, 1] / MM
    s = 1 if side == 'A' else -1
    L = 98.0
    t = np.full(len(v), 3.4)
    # rings and handles a little heavier
    dr = np.hypot(x - ring_c[0], y - ring_c[1])
    t += 1.0 * np.clip(1 - (dr - 10) / 14, 0, 1)
    # blade: taper along length and across width (convex edge)
    xb = np.clip(x / L, 0, 1)
    ye = s * (-6.0 + 5.2 * xb ** 1.5)
    w = 13.6 * np.clip(1 - xb ** 2.0, 1e-3, 1) ** 0.72
    vv = np.clip((s * (y - ye)) / w, 0, 1)  # 0 at edge, 1 at spine
    cross = 0.06 + 0.94 * (1 - (1 - np.clip(vv / 0.78, 0, 1)) ** 2.3)
    along = 3.2 - 1.9 * xb ** 1.3
    blade_t = along * cross
    wgt = np.clip((x - 7) / 9, 0, 1)
    wgt = wgt * wgt * (3 - 2 * wgt)
    t = t * (1 - wgt) + blade_t * wgt
    edge = (1 - np.clip(vv / 0.16, 0, 1)) * wgt  # polished edge band mask
    return t * MM, edge

def build_half(side, steel, edge_mat_layer=True):
    shape, ring_c = half_outline(side)
    T = 4.6
    o = poly_to_curve(shape, 'half' + side, T, 1.25)
    o = rig.bake_eval(o, 'half' + side)
    rm = o.modifiers.new('rm', 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = 0.00022
    rm.adaptivity = 0.0
    o = rig.bake_eval(o, 'half' + side)
    me = o.data
    v = rig.verts_np(me)
    z0 = v[:, 2].min(); z1 = v[:, 2].max()
    zn = (v[:, 2] - z0) / (z1 - z0)  # 0 inner face .. 1 outer face
    t, edge = thickness_map(v, side, ring_c)
    import shapely
    d = shapely.distance(shapely.points(v[:, 0] / MM, v[:, 1] / MM), shape.boundary)
    xb = v[:, 0] / MM
    handle = np.clip((-xb - 6) / 10, 0, 1)  # 0 on blade/pivot, 1 on shank and rings
    dome = 0.62 + 0.38 * np.sqrt(np.clip(d / 3.2, 0, 1))
    t = t * (1 - handle + handle * dome)
    v[:, 2] = zn * t
    if side == 'B':
        v[:, 2] *= -1
    rig.set_verts(me, v)
    # light smoothing pass to remove voxel stair-steps
    sm = o.modifiers.new('sm', 'CORRECTIVE_SMOOTH')
    sm.factor = 0.5; sm.iterations = 4; sm.use_only_smooth = True; sm.smooth_type = 'LENGTH_WEIGHTED'
    o = rig.bake_eval(o, 'half' + side)
    me = o.data
    # edge mask as a colour attribute for the shader
    v = rig.verts_np(me)
    _, edge = thickness_map(v, side, ring_c)
    att = me.color_attributes.new('edge', 'FLOAT_COLOR', 'POINT')
    col = np.repeat(edge[:, None], 4, 1); col[:, 3] = 1
    att.data.foreach_set('color', col.astype(np.float32).ravel())
    me.shade_smooth()
    me.materials.append(steel)
    if side == 'B':
        me.flip_normals()
    return o, ring_c

def steel_material():
    m = bpy.data.materials.new('Steel')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.60, 0.60, 0.62, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Specular Tint'].default_value = (1, 1, 1, 1)
    # roughness: polished body with faint variation + mirror edge band
    attr = nt.nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'edge'
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 900.0
    noise.inputs['Detail'].default_value = 6.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.04, 1.0, 1.0)  # stretch along blade -> fine polish lines
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])
    rr = nt.nodes.new('ShaderNodeMapRange')
    rr.inputs['From Min'].default_value = 0.3; rr.inputs['From Max'].default_value = 0.7
    rr.inputs['To Min'].default_value = 0.07; rr.inputs['To Max'].default_value = 0.16
    nt.links.new(noise.outputs['Fac'], rr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'FLOAT'
    nt.links.new(attr.outputs['Fac'], mix.inputs['Factor'])
    nt.links.new(rr.outputs['Result'], mix.inputs['A'])
    mix.inputs['B'].default_value = 0.035
    nt.links.new(mix.outputs['Result'], b.inputs['Roughness'])
    # very fine bump from the same polish lines
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.03
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    # polish lines run along the blade: anisotropic highlight stretched on object X
    vt = nt.nodes.new('ShaderNodeVectorTransform'); vt.vector_type = 'VECTOR'
    vt.convert_from = 'OBJECT'; vt.convert_to = 'WORLD'
    vt.inputs[0].default_value = (1, 0, 0)
    nt.links.new(vt.outputs[0], b.inputs['Tangent'])
    b.inputs['Anisotropic'].default_value = 0.45
    return m

def gold_material():
    m, b = rig.mat('Gold', **{'Base Color': (1.0, 0.77, 0.44, 1), 'Metallic': 1.0, 'Roughness': 0.16})
    return m

def lathe(profile_rz, segs=96, name='lathe'):
    """Revolve a (r, z) profile (list, from axis outward) around Z."""
    prof = np.array(profile_rz, float)
    verts = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        for r, z in prof:
            verts.append((r * math.cos(a), r * math.sin(a), z))
    n = len(prof)
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = rig.mesh_from(verts, faces, name)
    o.data.shade_smooth()
    return o

def screw(top_z, gold, steel=None, ridges=True):
    R = 4.7 * MM; H = 1.8 * MM
    prof = [(0, top_z + H * 1.02)]
    for i in range(1, 10):
        a = i / 9 * (math.pi / 2)
        prof.append((R * 0.55 * math.sin(a), top_z + H * 0.80 + H * 0.22 * math.cos(a)))
    # concentric groove, then shoulder, ridged rim, base
    prof += [(R * 0.58, top_z + H * 0.74), (R * 0.62, top_z + H * 0.70), (R * 0.66, top_z + H * 0.78),
             (R * 0.85, top_z + H * 0.74), (R * 0.95, top_z + H * 0.66), (R, top_z + H * 0.56),
             (R, top_z + H * 0.12), (R * 0.97, top_z + H * 0.0), (R * 0.9, top_z - 0.2 * MM)]
    segs = 192
    s = lathe(prof, segs, 'Screw')
    if ridges:
        # knurled rim: modulate radius of the outer ring vertices with fine ridges
        v = rig.verts_np(s.data)
        r = np.hypot(v[:, 0], v[:, 1]); a = np.arctan2(v[:, 1], v[:, 0])
        rim = (r > R * 0.97) & (v[:, 2] > top_z + H * 0.1) & (v[:, 2] < top_z + H * 0.6)
        k = 1 - 0.035 * (0.5 + 0.5 * np.cos(a * 60))
        v[rim, 0] *= k[rim]; v[rim, 1] *= k[rim]
        rig.set_verts(s.data, v)
    s.data.materials.append(gold)
    sub = s.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    # thin steel washer under the dial
    w = lathe([(R * 0.9, top_z - 0.25 * MM), (R * 1.16, top_z - 0.25 * MM), (R * 1.18, top_z + 0.15 * MM), (R * 1.14, top_z + 0.35 * MM), (R * 0.9, top_z + 0.35 * MM)], 128, 'Washer')
    w.data.materials.append(steel if steel else gold)
    w.parent = s
    return s

def build(state_frames=None):
    rig.reset()
    steel = steel_material()
    gold = gold_material()
    A, ringA = build_half('A', steel)
    B, ringB = build_half('B', steel)
    vA = rig.verts_np(A.data)
    pivot_top = vA[np.hypot(vA[:, 0], vA[:, 1]) < 0.004][:, 2].max()
    sc = screw(pivot_top - 0.1 * MM, gold, steel); sc.parent = A
    nut = screw(0, steel, steel, ridges=False); nut.parent = B
    nut.scale = (0.92, 0.92, -1); nut.location.z = vA[:, 2].min() + 0.2 * MM - rig.verts_np(B.data)[:, 2].min() * 0
    # place the nut just under half B's outer face
    vB = rig.verts_np(B.data)
    nut.location.z = vB[np.hypot(vB[:, 0], vB[:, 1]) < 0.004][:, 2].min() + 0.1 * MM
    grp = bpy.data.objects.new('Shears', None)
    bpy.context.collection.objects.link(grp)
    A.parent = grp; B.parent = grp
    return grp, A, B

def ss(a, b, t):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)] if isinstance(a, (list, tuple)) else a + (b - a) * t

def state(t):
    """t in 0..1 over the scroll show. Returns transforms for that moment."""
    # blade opening: closed -> open wide -> snip closed at the end
    ang = 38 * ss(0.12, 0.45, t) * (1 - ss(0.80, 0.95, t))
    # group spin + tilt: lies flat, lifts and turns toward camera, settles
    rz = lerp(26, 40, ss(0.0, 0.55, t)) + lerp(0, -22, ss(0.55, 1.0, t))
    rx = lerp(4, 16, ss(0.10, 0.50, t)) + lerp(0, -12, ss(0.60, 1.0, t))
    ry = lerp(-4, 10, ss(0.15, 0.55, t)) + lerp(0, -10, ss(0.6, 1.0, t))
    z = lerp(0.022, 0.034, ss(0.1, 0.5, t)) + lerp(0, -0.012, ss(0.7, 1.0, t))
    # camera: high three-quarter -> lower and closer on the pivot -> back out
    far = (0.012, -0.37, 0.40); low = (0.055, -0.50, 0.23); macro = (0.03, -0.17, 0.15); end = (0.022, -0.49, 0.396)
    cam = lerp(far, low, ss(0.10, 0.50, t))
    cam = lerp(cam, macro, ss(0.55, 0.72, t))
    cam = lerp(cam, end, ss(0.74, 0.92, t))  # back out early, so the closing text never sits beside a cropped close-up
    tgt0 = (0.016, 0.004, 0.03); tgt1 = (0.036, 0.006, 0.035); tgt2 = (-0.004, 0.0, 0.04)
    tgt = lerp(tgt0, tgt1, ss(0.1, 0.5, t)); tgt = lerp(tgt, tgt2, ss(0.55, 0.72, t)); tgt = lerp(tgt, (0.012, 0.004, 0.03), ss(0.74, 0.92, t))
    fstop = lerp(8.0, 3.2, ss(0.5, 0.72, t)); fstop = lerp(fstop, 7.0, ss(0.74, 0.92, t))
    return dict(ang=ang, rot=(rx, ry, rz), z=z, cam=cam, tgt=tgt, fstop=fstop)

def apply(t, grp, A, B, cam):
    st = state(t)
    a = math.radians(st['ang'])
    A.rotation_euler.z = a / 2; B.rotation_euler.z = -a / 2
    grp.rotation_euler = tuple(math.radians(x) for x in st['rot'])
    grp.location = (0.012, 0.0, st['z'])
    cam.location = st['cam']
    rig.look_at(cam, st['tgt'])
    cam.data.dof.focus_distance = (Vector(st['tgt']) - Vector(st['cam'])).length
    cam.data.dof.aperture_fstop = st['fstop']

def scene(res, samples):
    grp, A, B = build()
    sc = rig.render_setup(res=res, samples=samples)
    rig.world_gradient(top=0.10, mid=0.015, bottom=0.004, strength=1.0)
    rig.shadow_catcher(0)
    rig.emission_plane('Top', (0.7, 0.35), (0.0, 0.32, 0.42), (math.radians(-52), 0, 0), 2.5)
    rig.emission_plane('StripL', (0.04, 0.7), (-0.32, -0.08, 0.18), (0, math.radians(-62), 0), 20.0)
    rig.emission_plane('StripR', (0.04, 0.7), (0.34, 0.06, 0.16), (0, math.radians(64), 0), 14.0)
    rig.area('Key', (-0.25, -0.2, 0.6), (0, 0, 0.02), 0.35, 10)
    cam = rig.camera((0.0, -0.36, 0.40), (0.0, 0.0, 0.03), lens=100, fstop=8)
    return sc, grp, A, B, cam

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = args[0], int(args[1]), int(args[2])
    frames = [int(x) for x in args[3].split(',')] if len(args) > 3 and args[3] != 'all' else list(range(1, 121))
    N = int(args[4]) if len(args) > 4 else 120
    sc, grp, A, B, cam = scene(res, samples)
    os.makedirs(outdir, exist_ok=True)
    import time
    for f in frames:
        apply((f - 1) / (N - 1), grp, A, B, cam)
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
