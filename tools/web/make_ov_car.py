# Blender başsız: Overview için sade, üstü kapalı EV gövdesi (Z-yukarı, ön = +Y, metre). Çıktı: glb + kontrol render'ı
import bpy, bmesh, sys, math
from mathutils import Vector
out_glb, out_png = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, rgb, metal=0.0, rough=0.5, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    return m

M_BODY = mat("Mat_OV_Body", (0.06, 0.07, 0.09), metal=0.8, rough=0.28)
M_GLASS = mat("Mat_OV_Glass", (0.01, 0.012, 0.016), metal=0.1, rough=0.05)
M_TIRE = mat("Mat_OV_Tire", (0.015, 0.015, 0.017), rough=0.85)
M_RIM = mat("Mat_OV_Rim", (0.35, 0.37, 0.4), metal=1.0, rough=0.25)
M_FRONT = mat("Mat_Light_Front", (1, 1, 1), emit=(0.92, 0.96, 1.0), strength=6)
M_REAR = mat("Mat_Light_Rear", (1, 0.05, 0.08), emit=(1, 0.04, 0.06), strength=6)

def box(name, size, loc, m, bevel=0.0, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = seg; bv.limit_method = 'NONE'
    o.data.materials.append(m)
    return o

# gövde: yan profil (Y-Z) çizilir, X'te genişliğe uzatılır; üst kısım içe daralır (tumblehome), yumuşatılır.
# Cam = üstteki yüzler (panoramik tavan + yan camlar); gövde ve kabin tek akan form
PROF = [(2.28, 0.30), (2.34, 0.52), (2.22, 0.70), (1.55, 0.80), (0.85, 0.86), (0.30, 1.28), (-0.45, 1.33), (-1.15, 1.25),
        (-1.85, 0.98), (-2.24, 0.86), (-2.30, 0.62), (-2.24, 0.30), (-1.6, 0.24), (1.6, 0.24)]
bm = bmesh.new()
W = 0.97
left = [bm.verts.new((-W, y, z)) for y, z in PROF]; right = [bm.verts.new((W, y, z)) for y, z in PROF]
n = len(PROF)
bm.faces.new(left[::-1]); bm.faces.new(right)
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((left[i], left[j], right[j], right[i]))
for v in bm.verts:                       # tumblehome: yükseldikçe içe
    if v.co.z > 0.86: v.co.x *= 1 - 0.30 * min(1, (v.co.z - 0.86) / 0.45)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("OV_Body"); bm.to_mesh(me); bm.free()
body = bpy.data.objects.new("OV_Body", me); sc.collection.objects.link(body)
body.data.materials.append(M_BODY); body.data.materials.append(M_GLASS)
bpy.context.view_layer.objects.active = body; body.select_set(True)
bv = body.modifiers.new("bevel", "BEVEL"); bv.width = 0.16; bv.segments = 4; bv.limit_method = 'NONE'
bpy.ops.object.modifier_apply(modifier="bevel")
body.modifiers.new("sub", "SUBSURF").levels = 2
bpy.ops.object.modifier_apply(modifier="sub")
for f in body.data.polygons:             # cam: üst bölge (ön cam, tavan, yan camlar, arka cam)
    c = f.center
    if c.z > 0.95: f.material_index = 1          # düz kemer çizgisi
bpy.ops.object.shade_smooth()

# tekerlekler (eksen X): lastik + jant kapağı
for nm, x, y in (("FL", 0.86, 1.42), ("FR", -0.86, 1.42), ("RL", 0.86, -1.42), ("RR", -0.86, -1.42)):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.37, depth=0.27, vertices=40, location=(x, y, 0.37), rotation=(0, math.pi / 2, 0))
    t = bpy.context.object; t.name = "OV_Tire_" + nm; t.data.materials.append(M_TIRE)
    bpy.ops.object.transform_apply(rotation=True); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.02, vertices=40, location=(x + math.copysign(0.14, x), y, 0.37), rotation=(0, math.pi / 2, 0))
    r = bpy.context.object; r.name = "OV_Rim_" + nm; r.data.materials.append(M_RIM)
    bpy.ops.object.transform_apply(rotation=True)

# ışık şeritleri: önde boydan boya ince far, arkada boydan boya kırmızı stop
box("OV_Light_Front", (1.5, 0.04, 0.03), (0, 2.36, 0.62), M_FRONT)
box("OV_Light_Rear", (1.62, 0.04, 0.04), (0, -2.33, 0.74), M_REAR)

# tüm değiştiricileri uygula (glb düz mesh), kontrol render'ı
for o in list(sc.objects):
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
tris = sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH')
print("OBJECTS", len(sc.objects), "POLYS", tris)

bpy.ops.object.camera_add(location=(1.2, -8.5, 2.6)); camc = bpy.context.object; sc.camera = camc
bpy.ops.object.empty_add(location=(0, 0, 0.6)); tgt = bpy.context.object
tc = camc.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.025, 0.035, 1)
bpy.ops.object.light_add(type='AREA', location=(2.5, -3, 6)); bpy.context.object.data.energy = 900; bpy.context.object.data.size = 5
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); g = bpy.context.object; g.data.materials.append(mat("ground", (0.03, 0.03, 0.035), rough=0.6))
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.render.filepath = out_png
bpy.ops.render.render(write_still=True)
g.select_set(True)
bpy.ops.object.select_all(action='DESELECT')
for o in sc.objects:
    if o.name.startswith("OV_"): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out_glb, export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
print("EXPORTED", out_glb)
