# T1 Blender 5.3（bpy 无头）程序化建模：8 个自制资产 → GLB + Cycles 渲染图
import bpy, bmesh, math, time, json, os, sys, hashlib
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'models', 'raw'); os.makedirs(RAW, exist_ok=True)
REN = os.path.join(ROOT, 'trials', 'renders'); os.makedirs(REN, exist_ok=True)
DO_RENDER = '--no-render' not in sys.argv
PAL = {'mat_base': ((0.86, 0.85, 0.82, 1), 0.65, 0.0, None), 'mat_dark': ((0.06, 0.06, 0.065, 1), 0.45, 0.2, None), 'mat_accent': ((0.62, 0.86, 0.12, 1), 0.35, 0.0, 0.0)}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    col, rough, metal, em = PAL[name]
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
def finish(o, name, m, bevel=0, seg=2):
    o.name = name
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    o.data.materials.append(mat(m)); 
    for p in o.data.polygons: p.use_smooth = bool(bevel)
    return o
def box(name, sx, sy, sz, loc=(0,0,0), m='mat_base', bevel=0.04, seg=3, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True); return finish(o, name, m, bevel, seg)
def cyl(name, r, d, loc=(0,0,0), rot=(0,0,0), m='mat_base', v=32, bevel=0.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); return finish(bpy.context.object, name, m, bevel, 2)
def sph(name, r, loc=(0,0,0), m='mat_accent', seg=24, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc); o = bpy.context.object
    o.name = name; o.data.materials.append(mat(m)); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
def tor(name, R, r, loc=(0,0,0), rot=(0,0,0), m='mat_dark', maj=48, mn=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=maj, minor_segments=mn, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(mat(m)); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
def poly(name, pts, depth, loc=(0,0,0), m='mat_base', bevel=0.03):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, depth)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    return finish(o, name, m, bevel, 3)
def arc(name, R, a0, a1, thick, loc=(0,0,0), m='mat_base'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = thick; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); n = 16; sp.points.add(n - 1)
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (n - 1)); sp.points[i].co = (R * math.cos(a), R * math.sin(a), 0, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); o.location = loc
    o.data.materials.append(mat(m)); return o
def star(n, ro, ri, rot=0):
    return [((ro if i % 2 == 0 else ri) * math.cos(rot + math.pi * i / n), (ro if i % 2 == 0 else ri) * math.sin(rot + math.pi * i / n)) for i in range(2 * n)]

def a_chip():
    box('chip_body', 1.6, 1.6, 0.24, m='mat_dark', bevel=0.1, seg=4)
    box('chip_core', 0.86, 0.86, 0.16, loc=(0, 0, 0.18), m='mat_accent', bevel=0.06)
    for s in range(4):
        for k in range(4):
            off = -0.54 + k * 0.36; x, y = [(off, 0.95), (off, -0.95), (0.95, off), (-0.95, off)][s]
            box(f'pin_{s}{k}', 0.12 if s < 2 else 0.3, 0.3 if s < 2 else 0.12, 0.06, loc=(x, y, -0.04), m='mat_base', bevel=0.02, seg=2)
def a_spark():
    poly('spark_big', star(4, 1.0, 0.28, math.pi / 2), 0.26, m='mat_accent', bevel=0.05)
    poly('spark_small', star(4, 0.34, 0.1, math.pi / 2), 0.18, loc=(0.85, 0.8, 0), m='mat_base', bevel=0.03)
def a_shield():
    pts = [(0, 1.05), (0.85, 0.75)] + [(0.85 * math.cos(t) * 1.0, -0.15 + 0.95 * math.sin(t) * -1) for t in [math.radians(a) for a in range(0, 91, 10)]][::1]
    pts = [(0, 1.05), (0.82, 0.78), (0.8, 0.1), (0.66, -0.42), (0.38, -0.82), (0, -1.05), (-0.38, -0.82), (-0.66, -0.42), (-0.8, 0.1), (-0.82, 0.78)]
    poly('shield_body', pts, 0.24, m='mat_base', bevel=0.06)
    poly('shield_check', [(-0.42, 0.05), (-0.25, 0.2), (-0.08, 0.02), (0.34, 0.44), (0.5, 0.28), (-0.08, -0.3)], 0.12, loc=(0, 0, 0.22), m='mat_accent', bevel=0.02)
def a_battery():
    box('bat_body', 0.9, 1.6, 0.36, m='mat_base', bevel=0.12, seg=4)
    box('bat_cap', 0.4, 0.16, 0.24, loc=(0, 0.86, 0), m='mat_dark', bevel=0.04)
    poly('bat_bolt', [(0.08, 0.55), (-0.26, -0.02), (-0.02, -0.02), (-0.1, -0.55), (0.26, 0.06), (0.02, 0.06)], 0.1, loc=(0, 0, 0.17), m='mat_accent', bevel=0.015)
def a_signal():
    for i, R in enumerate([0.45, 0.8, 1.15]): arc(f'sig_arc{i}', R, 45, 135, 0.08, loc=(0, -0.6, 0), m='mat_base' if i else 'mat_accent')
    sph('sig_dot', 0.13, loc=(0, -0.6, 0), m='mat_dark', seg=20, ring=10)
def a_stack():
    for i in range(3): box(f'slab{i}', 1.5 - i * 0.25, 1.0 - i * 0.12, 0.16, loc=(0, 0, i * 0.24), rot=(0, 0, math.radians(i * 12)), m=['mat_dark', 'mat_base', 'mat_base'][i], bevel=0.06, seg=3)
    sph('stack_ball', 0.2, loc=(0.25, 0.05, 0.86))
def a_phone():
    box('phone_body', 0.82, 1.64, 0.1, m='mat_dark', bevel=0.09, seg=5)
    box('phone_screen', 0.72, 1.5, 0.02, loc=(0, 0, 0.05), m='mat_base', bevel=0.05, seg=3)
    for i, h in enumerate([0.3, 0.18, 0.18]): box(f'ui_card{i}', 0.6, h, 0.015, loc=(0, 0.45 - i * 0.28, 0.068), m='mat_accent' if i == 0 else 'mat_dark', bevel=0.02, seg=2)
def a_cockpit():
    box('floor', 3.2, 1.9, 0.06, loc=(0, -0.3, -0.9), m='mat_base', bevel=0.02)
    box('dash', 4.0, 0.9, 0.5, loc=(0, 0.55, 0), m='mat_base', bevel=0.18, seg=4)
    box('cluster', 1.1, 0.06, 0.38, loc=(-0.95, 0.12, 0.38), rot=(math.radians(-12), 0, 0), m='mat_dark', bevel=0.03)
    box('center_screen', 1.3, 0.06, 0.78, loc=(0.35, 0.08, 0.55), rot=(math.radians(-10), 0, 0), m='mat_dark', bevel=0.04)
    for i, (x, z, w, h) in enumerate([(0.08, 0.72, 0.62, 0.3), (0.62, 0.72, 0.38, 0.3), (0.35, 0.36, 1.1, 0.2)]):
        box(f'screen_tile{i}', w, 0.02, h, loc=(x, 0.03, z), rot=(math.radians(-10), 0, 0), m='mat_accent' if i == 0 else 'mat_base', bevel=0.01, seg=1)
    tor('wheel_rim', 0.42, 0.045, loc=(-0.95, -0.28, 0.05), rot=(math.radians(75), 0, 0))
    cyl('wheel_hub', 0.12, 0.08, loc=(-0.95, -0.27, 0.05), rot=(math.radians(75), 0, 0), m='mat_dark')
    for i, a in enumerate([90, 210, 330]):
        r = math.radians(a); box(f'spoke{i}', 0.36, 0.05, 0.05, loc=(-0.95 + 0.2 * math.cos(r), -0.27 - 0.05 * math.sin(r) * 0.27, 0.05 + 0.2 * math.sin(r) * 0.96), rot=(math.radians(75), r, 0), m='mat_dark', bevel=0.015, seg=1)
    cyl('column', 0.05, 0.5, loc=(-0.95, 0.0, -0.02), rot=(math.radians(75), 0, 0), m='mat_dark', v=16)
    for i in range(5): box(f'switch{i}', 0.14, 0.08, 0.06, loc=(0.0 + i * 0.18, -0.02, 0.06), m='mat_dark', bevel=0.015, seg=1)
    cyl('knob', 0.1, 0.08, loc=(0.35, -0.1, -0.12), rot=(math.radians(90), 0, 0), m='mat_accent', v=32)
    box('console', 0.7, 1.5, 0.45, loc=(0.35, -0.6, -0.62), m='mat_base', bevel=0.1, seg=3)
ASSETS = [('icon-chip', 'AI 芯片图标', a_chip), ('icon-spark', 'AI 星芒图标', a_spark), ('icon-shield', '安全盾牌图标', a_shield), ('icon-battery', '电池充电图标', a_battery),
          ('icon-signal', '连接信号图标', a_signal), ('geo-stack', '抽象叠片几何', a_stack), ('device-phone', '手机设备模型', a_phone), ('scene-cockpit', 'HMI 座舱小样（无品牌）', a_cockpit)]
out = {'blender': bpy.app.version_string, 'assets': []}
for key, zh, fn in ASSETS:
    t = time.time(); reset(); fn()
    bpy.ops.object.select_all(action='SELECT')
    for o in list(bpy.context.selected_objects):
        if o.type == 'CURVE':
            bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
    dg = bpy.context.evaluated_depsgraph_get(); tris = 0
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles); o.evaluated_get(dg).to_mesh_clear()
    path = os.path.join(RAW, key + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True)
    gen = round(time.time() - t, 2); rsec = None
    if DO_RENDER:
        t2 = time.time(); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
        sc.render.resolution_x = sc.render.resolution_y = 360; sc.render.film_transparent = False; sc.view_settings.exposure = 0.45
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.93, 0.925, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
        bpy.ops.object.light_add(type='AREA', location=(2.5, -3, 4)); L = bpy.context.object; L.data.energy = 600; L.data.size = 3
        L.rotation_euler = (Vector((0, 0, 0)) - L.location).to_track_quat('-Z', 'Y').to_euler()
        mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
        for o in sc.objects:
            if o.type == 'MESH':
                for c in o.bound_box:
                    v = o.matrix_world @ Vector(c); mins = Vector(map(min, mins, v)); maxs = Vector(map(max, maxs, v))
        ctr = (mins + maxs) / 2; size = max(maxs - mins)
        bpy.ops.object.camera_add(location=ctr + Vector((size * 1.1, -size * 1.5, size * 1.15))); cam = bpy.context.object; sc.camera = cam
        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 50 if key != 'scene-cockpit' else 62
        sc.render.filepath = os.path.join(REN, key + '.png'); bpy.ops.render.render(write_still=True); rsec = round(time.time() - t2, 1)
    b = open(path, 'rb').read()
    out['assets'].append(dict(key=key, zh=zh, tris=tris, bytes=len(b), sha256=hashlib.sha256(b).hexdigest()[:16], genSec=gen, renderSec=rsec))
    print(key, tris, len(b), gen, rsec, flush=True)
json.dump(out, open(os.path.join(ROOT, 'trials', 't1_out.json'), 'w'), ensure_ascii=False, indent=1)
