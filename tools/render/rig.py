# Shared studio rig for the demo product renders (Cycles, CPU).
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Euler

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def render_setup(res=600, samples=48, frames=(1, 1), transparent=True, glass_transparent=False, bounces=8):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = bounces
    sc.cycles.glossy_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.transmission_bounces = 10
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.5
    sc.cycles.seed = 7
    sc.render.use_persistent_data = True
    sc.render.resolution_x = res if isinstance(res, int) else res[0]
    sc.render.resolution_y = res if isinstance(res, int) else res[1]
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.cycles.film_transparent_glass = glass_transparent
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.frame_start, sc.frame_end = frames
    sc.render.fps = 30
    return sc

def mat(name, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m, b

def emission_plane(name, size, loc, rot, strength, color=(1, 1, 1), gradient=True, camera=False):
    """Softbox: emissive plane with soft falloff toward its edges (reads as a real strip light in reflections)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0], size[1], 1)
    m = bpy.data.materials.new(name + 'M')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    if gradient:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        # UV in 0..1 -> soft box falloff: (1-|2u-1|^4)*(1-|2v-1|^4)
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
        def fall(sock):
            a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'
            a.inputs[1].default_value = 2; a.inputs[2].default_value = -1
            nt.links.new(sock, a.inputs[0])
            b = nt.nodes.new('ShaderNodeMath'); b.operation = 'ABSOLUTE'
            nt.links.new(a.outputs[0], b.inputs[0])
            c = nt.nodes.new('ShaderNodeMath'); c.operation = 'POWER'; c.inputs[1].default_value = 3
            nt.links.new(b.outputs[0], c.inputs[0])
            d = nt.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[0].default_value = 1
            nt.links.new(c.outputs[0], d.inputs[1])
            return d.outputs[0]
        nt.links.new(tc.outputs['UV'], sep.inputs[0])
        nt.links.new(fall(sep.outputs[0]), mx.inputs[0])
        nt.links.new(fall(sep.outputs[1]), mx.inputs[1])
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; s.inputs[1].default_value = strength
        nt.links.new(mx.outputs[0], s.inputs[0])
        nt.links.new(s.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m)
    o.visible_camera = camera
    o.visible_shadow = False
    return o

def area(name, loc, target, size, power, color=(1, 1, 1), spread=180):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE' if isinstance(size, tuple) else 'SQUARE'
    if isinstance(size, tuple):
        ld.size, ld.size_y = size
    else:
        ld.size = size
    ld.energy = power
    ld.color = color
    ld.spread = math.radians(spread)
    o = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    return o

def look_at(o, target):
    d = Vector(target) - Vector(o.location)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def world_gradient(top=0.9, mid=0.25, bottom=0.03, strength=1.0, tint=(1, 1, 1)):
    w = bpy.data.worlds.new('W')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    r = ramp.color_ramp
    r.elements[0].position = 0.0; r.elements[0].color = (bottom * tint[0], bottom * tint[1], bottom * tint[2], 1)
    r.elements[1].position = 1.0; r.elements[1].color = (top * tint[0], top * tint[1], top * tint[2], 1)
    e = r.elements.new(0.5); e.color = (mid * tint[0], mid * tint[1], mid * tint[2], 1)
    mp = nt.nodes.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -1; mp.inputs['From Max'].default_value = 1
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mp.inputs['Value'])
    nt.links.new(mp.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w

def camera(loc, target, lens=85, fstop=None, focus=None, sensor=36):
    cd = bpy.data.cameras.new('Cam')
    cd.lens = lens
    cd.sensor_width = sensor
    o = bpy.data.objects.new('Cam', cd)
    bpy.context.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    bpy.context.scene.camera = o
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    return o

def shadow_catcher(z=0.0, size=4):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    o = bpy.context.object
    o.name = 'Floor'
    o.is_shadow_catcher = True
    m, b = mat('FloorM', **{'Base Color': (0.8, 0.8, 0.8, 1), 'Roughness': 0.6})
    o.data.materials.append(m)
    return o

def mesh_from(verts, faces, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o

def bake_eval(o, name=None):
    """Apply all modifiers: return a new object with the evaluated mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(oe)
    n = bpy.data.objects.new(name or (o.name + '_m'), me)
    bpy.context.collection.objects.link(n)
    n.matrix_world = o.matrix_world.copy()
    bpy.data.objects.remove(o)
    return n

def verts_np(me):
    a = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)

def set_verts(me, v):
    me.vertices.foreach_set('co', v.astype(np.float64).ravel())
    me.update()

def key(o, attr, frame, value, idx=None):
    setattr(o, attr, value)
    o.keyframe_insert(attr, frame=frame)

def render_still(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
