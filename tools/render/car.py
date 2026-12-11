# Showroom turntable: CC-BY concept car (Khronos glTF sample, logos removed) on a pedestal, Cycles.
import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import bpy
from mathutils import Vector
import rig

GLB = os.path.join(os.path.dirname(__file__), '..', 'dl', 'CarConcept.glb')

def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n

def paint_material(color, metallic=0.75, rough=0.32, flake=True):
    m = bpy.data.materials.new('CarPaint')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = 1.0
    b.inputs['Coat Roughness'].default_value = 0.025
    b.inputs['Coat IOR'].default_value = 1.5
    if flake:
        # metallic flakes: tiny voronoi cells perturb the base layer normal only (coat stays smooth)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.inputs['Scale'].default_value = 2600.0
        nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
        bump = node(nt, 'ShaderNodeBump', Strength=0.18, Distance=0.0005)
        nt.links.new(vor.outputs['Distance'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def glass_material(tint=(0.06, 0.07, 0.075), dark=True):
    m = bpy.data.materials.new('CarGlass')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1) if dark else (0.9, 0.92, 0.93, 1)
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.0
    b.inputs['IOR'].default_value = 1.52
    return m

def build(paint=(0.035, 0.037, 0.04), paint2=None, interior='Graphite'):
    rig.reset()
    bpy.ops.import_scene.gltf(filepath=GLB)
    # logos / plate out
    for name in ('License Plate',):
        o = bpy.data.objects.get(name)
        if o: bpy.data.objects.remove(o)
    # The CC BY licence excludes the Khronos / 3D Commerce marks: the logo atlas feeds emission on trim, rims and
    # brakes, and the tyre sidewalls print and emboss the logo. Unplug all of it (plain rubber sidewalls).
    for m in bpy.data.materials:
        if not m.use_nodes or m.name == 'Dashboard':
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bsdf:
            continue
        for l in list(nt.links):
            if l.to_node == bsdf and l.to_socket.name.startswith('Emission'):
                nt.links.remove(l)
                bsdf.inputs['Emission Strength'].default_value = 0.0
        if m.name == 'Tireside':
            for l in list(nt.links):
                if l.to_node == bsdf and l.to_socket.name in ('Base Color', 'Normal'):
                    nt.links.remove(l)
            bsdf.inputs['Base Color'].default_value = (0.028, 0.028, 0.03, 1)
            bsdf.inputs['Roughness'].default_value = 0.82
    p1 = paint_material(paint)
    p2 = paint_material(paint2, metallic=0.2, rough=0.2, flake=False) if paint2 else p1
    glass = glass_material()
    swap_int = bpy.data.materials.get('Interior 3 ' + interior)
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        for i, slot in enumerate(o.material_slots):
            n = slot.material.name if slot.material else ''
            if n.startswith('Paint 1'):
                slot.material = p1
            elif n.startswith('Paint 2'):
                slot.material = p2
            elif n == 'Glass':
                slot.material = glass
            elif n.startswith('Interior 3') and swap_int:
                slot.material = swap_int
    # root everything under one turntable empty
    root = bpy.data.objects.new('Turntable', None)
    bpy.context.collection.objects.link(root)
    for o in list(bpy.data.objects):
        if o is not root and o.parent is None and o.type in ('MESH', 'EMPTY'):
            o.parent = root
    # car sits on z=0 (bbox min was -0.159)
    bpy.context.view_layer.update()
    zmin = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Mesh_') for v in o.data.vertices)
    for o in root.children:
        o.location.z -= zmin
    return root

def pedestal(root, radius=2.75, h=0.11, dark=False):
    prof = [(0, h), (radius - 0.03, h), (radius, h - 0.03), (radius, 0.0), (0, 0.0)]
    segs = 256
    verts = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        for r, z in prof:
            verts.append((r * math.cos(a), r * math.sin(a), z))
    n = len(prof); faces = []
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = rig.mesh_from(verts, faces, 'Pedestal')
    o.data.shade_smooth()
    if dark:
        m, b = rig.mat('PedM', **{'Base Color': (0.02, 0.02, 0.022, 1), 'Roughness': 0.12, 'Coat Weight': 0.6, 'Coat Roughness': 0.05})
    else:
        m, b = rig.mat('PedM', **{'Base Color': (0.78, 0.78, 0.79, 1), 'Roughness': 0.22, 'Coat Weight': 0.5, 'Coat Roughness': 0.08})
    o.data.materials.append(m)
    # thin brushed ring on the rim
    o.parent = root
    for c in root.children:
        if c is not o and c.type in ('MESH', 'EMPTY'):
            c.location.z += h
    return o

def studio(bright=1.0):
    # dark-ish studio walls so the paint gets contrast; big overhead box + long horizontal strips
    rig.world_gradient(top=0.55, mid=0.10, bottom=0.03, strength=bright)
    rig.emission_plane('Overhead', (7.0, 3.2), (0, 0, 5.0), (0, 0, 0), 7.0 * bright)
    rig.emission_plane('StripL', (8.0, 0.35), (-6.0, 0, 1.5), (0, math.radians(-90), 0), 9.0 * bright)
    rig.emission_plane('StripR', (8.0, 0.35), (6.0, 0, 1.3), (0, math.radians(90), 0), 7.0 * bright)
    rig.emission_plane('StripF', (0.35, 8.0), (0, -7.0, 1.4), (math.radians(90), 0, 0), 6.0 * bright)
    rig.emission_plane('StripB', (8.0, 1.0), (0, 7.0, 2.6), (math.radians(-70), 0, 0), 5.0 * bright)
    rig.area('Key', (-4, -6, 6), (0, 0, 0.6), 4.0, 1800 * bright)

def scene(res, samples, dark_ped=False, paint=(0.035, 0.037, 0.04), paint2=None):
    root = build(paint=paint, paint2=paint2)
    ped = pedestal(root, dark=dark_ped)
    sc = rig.render_setup(res=res, samples=samples, bounces=10)
    sc.cycles.transmission_bounces = 8
    rig.shadow_catcher(0, size=40)
    studio()
    cam = rig.camera((6.5, -10.0, 1.8), (0, 0, 0.5), lens=60, fstop=11)
    return sc, root, cam

ANCHORS = {  # car-local points for page callouts (filled from the model's parts)
    'wheel': 'WheelFrontLRim', 'brake': 'WheelRearLBrakeDisc', 'light': 'BodyHeadlights', 'hood': 'BodyHood'}

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    outdir, res, samples = args[0], args[1], int(args[2])
    res = tuple(int(x) for x in res.split('x')) if 'x' in res else int(res)
    N = int(args[4]) if len(args) > 4 else 120
    frames = [int(x) for x in args[3].split(',')] if len(args) > 3 and args[3] != 'all' else list(range(1, N + 1))
    variant = os.environ.get('CARV', '')
    kw = {}
    if variant == 'red':
        kw = dict(paint=(0.30, 0.008, 0.014), paint2=(0.008, 0.008, 0.009))
    elif variant == 'graphite':
        kw = dict(paint=(0.05, 0.052, 0.056), paint2=(0.008, 0.008, 0.009))
    elif variant == 'silver':
        kw = dict(paint=(0.42, 0.43, 0.45))
    sc, root, cam = scene(res, samples, dark_ped=os.environ.get('PED') == 'dark', **kw)
    os.makedirs(outdir, exist_ok=True)
    import time
    from bpy_extras.object_utils import world_to_camera_view
    track = {}
    for f in frames:
        t = (f - 1) / N
        root.rotation_euler.z = math.radians(-30) + 2 * math.pi * t
        bpy.context.view_layer.update()
        pts = {}
        for k, nm in ANCHORS.items():
            o = bpy.data.objects.get(nm)
            if not o: continue
            c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
            p = world_to_camera_view(sc, cam, c)
            pts[k] = [round(p.x, 4), round(1 - p.y, 4), round(p.z, 3)]
        track[f] = pts
        t0 = time.time()
        rig.render_still(os.path.join(outdir, 'f%03d.png' % f))
        print('FRAME', f, round(time.time() - t0, 1), flush=True)
    json.dump(track, open(os.path.join(outdir, 'track.json'), 'w'))
