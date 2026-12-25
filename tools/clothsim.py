"""Blender(bpy)를 천 시뮬레이션 계산기로만 쓴다."""
import bpy, numpy as np

def y2z(P): P = np.asarray(P, float); return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
def z2y(P): return np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)

def grid_faces(R, C, wrap, off=0):
    cc = C - 1 if wrap else C; r, c = np.meshgrid(np.arange(R - 1), np.arange(C - 1), indexing='ij'); c2 = (c + 1) % cc if wrap else c + 1
    return np.stack([r * cc + c, r * cc + c2, (r + 1) * cc + c2, (r + 1) * cc + c], -1).reshape(-1, 4) + off

def mesh_obj(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(y2z(V).tolist(), [], np.asarray(F).tolist()); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def simulate(P, wrap, pin, body_V, body_F, **kw):
    import hashlib, os, pickle
    k = hashlib.md5(pickle.dumps((np.round(P, 5), wrap, np.round(pin, 3), np.round(body_V, 5), sorted(kw.items())))).hexdigest(); d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.cache'); os.makedirs(d, exist_ok=True); f = f'{d}/{k}.npy'
    if os.path.exists(f): return np.load(f)
    o = _simulate(P, wrap, pin, body_V, body_F, **kw); np.save(f, o); return o

def _simulate(P, wrap, pin, body_V, body_F, frames=30, shrink=-.03, bend=6., stiff=25., gravity=1., thick=.006, quality=4, selfcol=False, mass=.35):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    R, C = P.shape[:2]; Q = P[:, :-1] if wrap else P
    o = mesh_obj('cloth', Q.reshape(-1, 3), grid_faces(R, C, wrap)); pp = (pin[:, :-1] if wrap else pin).ravel()
    vg = o.vertex_groups.new(name='pin')
    for w in np.unique(np.round(pp, 2)):
        if w > 0: vg.add(np.where(np.round(pp, 2) == w)[0].tolist(), float(w), 'REPLACE')
    if body_V is not None:
        b = mesh_obj('body', body_V, body_F); m = b.modifiers.new('c', 'COLLISION'); b.collision.thickness_outer = thick; b.collision.cloth_friction = 12; b.collision.damping = .8
    md = o.modifiers.new('cloth', 'CLOTH'); s = md.settings; s.quality = quality; s.mass = mass
    s.tension_stiffness = stiff; s.compression_stiffness = stiff * .7; s.shear_stiffness = stiff * .4; s.bending_stiffness = bend; s.bending_damping = 2
    s.tension_damping = 10; s.compression_damping = 10; s.shear_damping = 8; s.air_damping = 3; s.shrink_min = shrink
    s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    s.effector_weights.gravity = gravity
    cs = md.collision_settings; cs.collision_quality = 3; cs.distance_min = .004; cs.use_self_collision = selfcol; cs.self_distance_min = .006
    sc.frame_start = 1; sc.frame_end = frames; md.point_cache.frame_start = 1; md.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    out = z2y(co.reshape(-1, 3)).reshape(R, -1, 3)
    if wrap: out = np.concatenate([out, out[:, :1]], 1)
    return out

def preview(objs, path, cam=(0, 1.0, 3.2), look=(0, .9, 0), res=(500, 800), fov=35, samples=24):
    """objs: [(V, F, color)] Cycles로 형태 확인."""
    import mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    for V, F, col in objs:
        o = mesh_obj('o', V, F); mt = bpy.data.materials.new('m'); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = .8
        o.data.materials.append(mt); o.data.shade_smooth()
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.angle = np.radians(fov)
    p = mathutils.Vector(y2z(np.array(cam, float)).tolist()); l = mathutils.Vector(y2z(np.array(look, float)).tolist()); co.location = p; co.rotation_euler = (l - p).to_track_quat('-Z', 'Y').to_euler()
    for loc, e, sz in (((2, -2, 3), 120, 1.5), ((-3, -1, 2), 40, 2), ((0, 3, 3), 120, 1)):
        L = bpy.data.lights.new('l', 'AREA'); L.energy = e; L.size = sz; lo = bpy.data.objects.new('l', L); lo.location = loc; lo.rotation_euler = (mathutils.Vector((0, 0, 1)) - lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(lo)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.3, .33, .38, 1)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; sc.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)
