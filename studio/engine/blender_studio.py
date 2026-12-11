#!/usr/bin/env python3
"""Blender 5.3 通用明快棚拍 3D 视觉特效模板库（BUCK × Google Editorial Bright）

内置 3 套跨行业通用的参数化 Blender 3D 视觉特效（均严格遵循 docs/BLENDER_STUDIO_GUIDE.md）：
  1. chips   — 四层精密硬件/AI 模型架构芯片浮空炸开 + 垂直光柱 + 螺旋数据粒子流
  2. towers  — 五座雕塑级 Google 配色 3D 柱塔弹性冲天生长 + 立体趋势弧线 + 金色皇冠环
  3. hub     — 3D 多智能体/多模态脉冲核心 + 双倾斜轨道环 + 六路贝塞尔光纤与穿梭数据脉冲

用法：
    blender --background --python studio/engine/blender_studio.py -- --scene chips  --out studio/assets/b3d_chips  --preview
    blender --background --python studio/engine/blender_studio.py -- --scene chips  --out studio/assets/b3d_chips
    blender --background --python studio/engine/blender_studio.py -- --scene towers --out studio/assets/b3d_towers
    blender --background --python studio/engine/blender_studio.py -- --scene hub    --out studio/assets/b3d_hub
"""
import math
import os
import sys
import bpy
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCENE_NAME = "chips"
OUT_DIR = "assets/b3d_chips"
PREVIEW = "--preview" in argv
if "--scene" in argv:
    SCENE_NAME = argv[argv.index("--scene") + 1].lower()
if "--out" in argv:
    OUT_DIR = argv[argv.index("--out") + 1]
OUT_DIR = os.path.abspath(OUT_DIR)
os.makedirs(OUT_DIR, exist_ok=True)


# ================= Shared BUCK × Google Bright Studio Core =================
def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)


def make_mat(name, hex_col, roughness=0.30, metallic=0.0, coat=0.32, emit=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    col = srgb_to_linear(hex_col)
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emit > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
    return m


def smooth_shade(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def add_bevel(obj, width=0.02, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


def add_box(name, size_xyz, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size_xyz
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        add_bevel(o, bevel, 4)
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_cyl(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, segs=48, bevel=0.015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel > 0:
        add_bevel(o, bevel, 3)
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_sphere(name, r, loc=(0, 0, 0), mat=None, segs=36):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=20, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_torus(name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, segs=64):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=segs, minor_segments=20,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot,
    )
    o = bpy.context.active_object
    o.name = name
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def smoother(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def elastic_out(x):
    """Crisp subtle physical overshoot (back/spring feel)."""
    x = max(0.0, min(1.0, x))
    if x == 0.0 or x == 1.0:
        return x
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def init_studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scn.render.engine = eng
            break
        except Exception:
            pass
    scn.render.resolution_x = 1920
    scn.render.resolution_y = 1080
    scn.render.resolution_percentage = 100
    scn.render.fps = 30
    scn.frame_start = 1
    scn.frame_end = 150
    scn.render.image_settings.file_format = "JPEG"
    scn.render.image_settings.quality = 92

    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scn.view_settings.look = "None"
    scn.view_settings.exposure = 0.62

    if hasattr(scn, "eevee"):
        ee = scn.eevee
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = 28
        if hasattr(ee, "use_gtao"):
            ee.use_gtao = True
        if hasattr(ee, "use_raytracing"):
            ee.use_raytracing = True
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True

    world = bpy.data.worlds.new("StudioWorld")
    scn.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear("#f6f8fa")
    bg.inputs["Strength"].default_value = 0.96

    # Shared studio palette
    mats = {
        "floor":   make_mat("Floor",   "#eef1f5", roughness=0.78, coat=0.0),
        "table":   make_mat("Table",   "#dce3ec", roughness=0.42, coat=0.14),
        "white":   make_mat("White",   "#d8dee6", roughness=0.28, metallic=0.16, coat=0.35),
        "silver":  make_mat("Silver",  "#9aa4b2", roughness=0.24, metallic=0.48, coat=0.25),
        "ink":     make_mat("Ink",     "#202124", roughness=0.36, metallic=0.16, coat=0.20),
        "blue":    make_mat("GBlue",   "#1a73e8", roughness=0.26, coat=0.38),
        "blue_lt": make_mat("GBlueLt", "#4285f4", roughness=0.18, coat=0.50, emit=0.38),
        "blue_gl": make_mat("GBlueGl", "#4285f4", roughness=0.12, coat=0.60, emit=0.55, alpha=0.52),
        "blue_p":  make_mat("GBlueP",  "#aecbfa", roughness=0.32, coat=0.28),
        "red":     make_mat("GRed",    "#ea4335", roughness=0.28, coat=0.35),
        "yellow":  make_mat("GYellow", "#fbbc04", roughness=0.26, coat=0.38),
        "green":   make_mat("GGreen",  "#34a853", roughness=0.28, coat=0.35),
        "green_t": make_mat("GGreenT", "#b7e4c7", roughness=0.46, coat=0.14),
    }

    # Seamless studio floor
    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(0, 0, -0.02))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(mats["floor"])

    # Standard 3-point softbox lighting
    def add_area(name, loc, target, energy, size, size_y=None, color="#ffffff"):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE" if size_y else "SQUARE"
        ld.size = size
        if size_y:
            ld.size_y = size_y
        ld.color = srgb_to_linear(color)[:3]
        lo = bpy.data.objects.new(name, ld)
        scn.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("KeySoftbox",  (-3.2, -3.6, 4.6), (0.0, 0.0, 0.7), energy=160, size=2.3, size_y=1.9, color="#fffbf5")
    add_area("FillSoftbox", (4.0, -2.2, 2.8),  (0.0, 0.0, 0.7), energy=58,  size=3.8, size_y=2.8, color="#eef5ff")
    add_area("RimSoftbox",  (0.6, 4.2, 3.4),   (0.0, 0.0, 0.8), energy=95,  size=3.4, size_y=1.6, color="#ffffff")

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 48
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scn.collection.objects.link(cam_obj)
    scn.camera = cam_obj

    return scn, mats, cam_obj


# ================= SCENE 1: CHIPS (Four-Layer Architectural Exploded Stack) =================
def build_chips():
    scn, m, cam = init_studio()

    # Clean matte circular-corner display plinth
    add_box("BasePlinth", (3.20, 2.20, 0.10), loc=(0.0, 0.0, 0.05), mat=m["table"], bevel=0.045)
    add_cyl("BaseSocket", 0.56, 0.04, loc=(0.0, 0.0, 0.115), mat=m["silver"], bevel=0.012)

    layer_colors = [m["green"], m["yellow"], m["red"], m["blue"]]
    slabs = []
    for i in range(4):
        root = bpy.data.objects.new(f"SlabRoot_{i}", None)
        scn.collection.objects.link(root)

        # Sculpted matte white ceramic main plate
        plate = add_box(f"Plate_{i}", (1.68, 1.18, 0.105), loc=(0, 0, 0), mat=m["white"], bevel=0.042)
        plate.parent = root
        # Crisp Google-color chamfered bezel frame
        trim = add_box(f"Trim_{i}", (1.75, 1.25, 0.042), loc=(0, 0, -0.01), mat=layer_colors[i], bevel=0.018)
        trim.parent = root
        # Precision top micro-modules (left/center/right architectural dies)
        for k in (-1, 0, 1):
            w = 0.42 if k == 0 else 0.34
            d = 0.42 if k == 0 else 0.30
            mat_die = layer_colors[i] if k == 0 else m["silver"]
            die = add_box(f"Die_{i}_{k}", (w, d, 0.055), loc=(k * 0.50, 0.0, 0.068), mat=mat_die, bevel=0.016)
            die.parent = root
        # Corner anodized standoff pins
        for sx in (-0.68, 0.68):
            for sy in (-0.44, 0.44):
                pin = add_cyl(f"Pin_{i}_{sx}_{sy}", 0.036, 0.04, loc=(sx, sy, 0.062), mat=m["ink"], bevel=0.008)
                pin.parent = root

        slabs.append(root)

    # Central translucent blue vertical energy column
    beam = add_cyl("CoreBeam", 0.055, 2.0, loc=(0.0, 0.0, 1.05), mat=m["blue_gl"], bevel=0.0)
    # 8 floating helical data beads rising around the stack
    beads = []
    bead_mats = [m["blue_lt"], m["yellow"], m["red"], m["green"]]
    for i in range(8):
        sp = add_sphere(f"DataBead_{i}", 0.052, loc=(0, 0, 0.3), mat=bead_mats[i % 4])
        beads.append((sp, i))

    # Top glowing halo ring hovering above layer 4
    halo = add_torus("TopHalo", 0.42, 0.016, loc=(0, 0, 2.0), mat=m["blue_lt"])

    cam_target = Vector((0.36, 0.0, 1.18))
    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        ang = -0.34 + 0.50 * smoother(t)
        rad = 7.05 - 0.36 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.34, -math.cos(ang) * rad, 2.86 + 0.16 * math.sin(t * math.pi)))
        cam.rotation_euler = (cam_target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Explode animation (frames 18..76) with subtle elastic overshoot
        exp_raw = max(0.0, min(1.0, (f - 18) / 56.0))
        exp = elastic_out(exp_raw)
        for i, root in enumerate(slabs):
            z_closed = 0.22 + i * 0.145
            z_open   = 0.26 + i * 0.49
            z_now = z_closed + (z_open - z_closed) * exp + 0.022 * math.sin(t * math.pi * 2.5 + i * 0.9) * smoother(exp_raw)
            root.location = Vector((0.0, 0.0, z_now))
            root.rotation_euler = Euler((0.0, 0.0, 0.16 * math.sin(t * math.pi * 1.4 + i * 0.4) * smoother(exp_raw)), "XYZ")
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)

        beam_s = max(0.01, smoother(exp_raw))
        beam.scale = (1.0, 1.0, beam_s)
        beam.location.z = 0.20 + 0.96 * beam_s
        beam.keyframe_insert("scale", frame=f)
        beam.keyframe_insert("location", frame=f)

        halo.location.z = 0.26 + 3 * 0.49 * exp + 0.28
        hs = max(0.01, smoother((f - 52) / 30.0))
        halo.scale = (hs, hs, hs)
        halo.rotation_euler = Euler((0.18 * math.sin(t * math.pi * 2), 0.18 * math.cos(t * math.pi * 2), t * math.pi * 2), "XYZ")
        halo.keyframe_insert("location", frame=f)
        halo.keyframe_insert("scale", frame=f)
        halo.keyframe_insert("rotation_euler", frame=f)

        for sp, idx in beads:
            phase = (t * 1.45 + idx / 8.0) % 1.0
            a = phase * math.pi * 3.0 + idx * 0.78
            r_orb = 0.98 + 0.14 * math.sin(phase * math.pi)
            z_b = 0.25 + phase * 1.75 * smoother(exp_raw)
            sp.location = Vector((math.cos(a) * r_orb, math.sin(a) * r_orb * 0.72, z_b))
            bs = max(0.001, smoother(exp_raw) * math.sin(phase * math.pi))
            sp.scale = (bs, bs, bs)
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("scale", frame=f)

    return scn


# ================= SCENE 2: TOWERS (3D Growth Pillars + Floating Trend Arc + Crown Ring) =================
def build_towers():
    scn, m, cam = init_studio()

    Z_TOP = 0.12
    add_box("StageTable", (3.65, 1.95, Z_TOP), loc=(0.0, 0.0, Z_TOP / 2), mat=m["table"], bevel=0.048)

    # Subtle recessed reference rail lines on tabletop
    for y in (-0.52, 0.52):
        add_box(f"GridLine_{y}", (3.10, 0.018, 0.008), loc=(0.0, y, Z_TOP + 0.004), mat=m["silver"], bevel=0.0)

    specs = [
        (-1.12, 0.46, m["silver"]),
        (-0.56, 0.74, m["blue_p"]),
        (0.00,  1.04, m["blue"]),
        (0.56,  1.34, m["yellow"]),
        (1.12,  1.68, m["green"]),
    ]

    towers = []
    top_pts = []
    for i, (x, h, mat_col) in enumerate(specs):
        # Socket pad on table
        add_cyl(f"Pad_{i}", 0.24, 0.022, loc=(x, -0.04, Z_TOP + 0.011), mat=m["white"], bevel=0.008)
        # Pivot at table surface so Z-scaling grows upward cleanly!
        root = bpy.data.objects.new(f"TowerRoot_{i}", None)
        scn.collection.objects.link(root)
        root.location = Vector((x, -0.04, Z_TOP + 0.02))

        body = add_box(f"TowerBody_{i}", (0.34, 0.34, h), loc=(0, 0, h / 2.0), mat=mat_col, bevel=0.055)
        body.parent = root
        # Crisp white collar band near top of each tower
        cap = add_box(f"TowerCap_{i}", (0.36, 0.36, 0.048), loc=(0, 0, h - 0.09), mat=m["white"], bevel=0.015)
        cap.parent = root

        towers.append((root, x, h))
        top_pts.append(Vector((x, -0.04, Z_TOP + 0.02 + h + 0.16)))

    # Smooth 3D poly-bezier trend ribbon hovering above tower crests
    curve_data = bpy.data.curves.new("TrendArc", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 24
    curve_data.bevel_depth = 0.024
    curve_data.bevel_resolution = 8
    curve_data.use_fill_caps = True
    sp = curve_data.splines.new("POLY")
    sp.points.add(len(top_pts) - 1)
    for i, pt in enumerate(top_pts):
        sp.points[i].co = (pt.x, pt.y, pt.z, 1.0)
    arc_obj = bpy.data.objects.new("TrendArcObj", curve_data)
    scn.collection.objects.link(arc_obj)
    arc_obj.data.materials.append(m["ink"])

    # Waypoint spheres sitting on the trend curve
    nodes = []
    node_mats = [m["silver"], m["blue_p"], m["blue"], m["yellow"], m["green"]]
    for i, pt in enumerate(top_pts):
        s = add_sphere(f"TrendNode_{i}", 0.052 if i < 4 else 0.072, loc=pt, mat=node_mats[i])
        nodes.append(s)

    # Spinning Google Yellow Crown Halo around the winning 5th tower!
    win_pt = top_pts[-1]
    crown = add_torus("WinCrown", 0.30, 0.022, loc=(win_pt.x, win_pt.y, win_pt.z - 0.16), mat=m["yellow"])

    cam_target = Vector((0.36, -0.04, 1.06))
    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        ang = -0.24 + 0.38 * smoother(t)
        rad = 7.20 - 0.35 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.38, -math.cos(ang) * rad, 2.72 - 0.10 * smoother(t)))
        cam.rotation_euler = (cam_target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Sequential elastic tower growth
        for i, (root, x, h) in enumerate(towers):
            u = max(0.0, min(1.0, (f - (14 + i * 13)) / 36.0))
            sz = max(0.01, elastic_out(u))
            root.scale = (1.0, 1.0, sz)
            root.keyframe_insert("scale", frame=f)

            ns = max(0.001, smoother((f - (38 + i * 13)) / 18.0))
            nodes[i].scale = (ns, ns, ns)
            nodes[i].keyframe_insert("scale", frame=f)

        # Trend ribbon draws across the tops
        curve_data.bevel_factor_end = max(0.001, smoother((f - 48) / 54.0))
        curve_data.keyframe_insert("bevel_factor_end", frame=f)

        # Winner crown expands & rotates gently
        cs = max(0.001, elastic_out(max(0.0, min(1.0, (f - 90) / 28.0))))
        crown.scale = (cs, cs, cs)
        crown.rotation_euler = Euler((0.26 * math.sin(t * math.pi * 2), 0.22 * math.cos(t * math.pi * 2), t * math.pi * 2.5), "XYZ")
        crown.keyframe_insert("scale", frame=f)
        crown.keyframe_insert("rotation_euler", frame=f)

    return scn


# ================= SCENE 3: HUB (Multi-Agent / Knowledge Network Core + Fiber Pulses) =================
def build_hub():
    scn, m, cam = init_studio()

    Z_TOP = 0.10
    add_cyl("HubPlatform", 1.85, Z_TOP, loc=(0.0, 0.0, Z_TOP / 2), mat=m["table"], bevel=0.035)
    add_torus("PlatformRing", 1.42, 0.014, loc=(0.0, 0.0, Z_TOP + 0.008), mat=m["silver"])

    CENTER = Vector((0.0, 0.0, 1.12))

    # Sculpted Central Hub Sphere + Equatorial Ring + Dual Orbital Rings
    core_root = bpy.data.objects.new("CoreRoot", None)
    scn.collection.objects.link(core_root)
    core_root.location = CENTER

    core_sph = add_sphere("CoreSphere", 0.34, loc=(0, 0, 0), mat=m["blue"])
    core_sph.parent = core_root
    core_band = add_torus("CoreBand", 0.36, 0.026, loc=(0, 0, 0), mat=m["white"])
    core_band.parent = core_root

    ring1 = add_torus("OrbitRing1", 0.68, 0.018, loc=CENTER, mat=m["silver"])
    ring2 = add_torus("OrbitRing2", 0.86, 0.015, loc=CENTER, mat=m["yellow"])

    # 6 Surrounding Multi-Agent Satellite Nodes + Curved 3D Fiber Tubes + Traveling Pulses
    sat_mats = [m["red"], m["yellow"], m["green"], m["blue_lt"], m["white"], m["red"]]
    satellites = []
    curves = []
    pulses = []

    for i in range(6):
        ang = (i / 6.0) * math.pi * 2.0 + 0.35
        r_xy = 1.48
        z_off = 0.28 if i % 2 == 0 else -0.24
        pos = Vector((math.cos(ang) * r_xy, math.sin(ang) * r_xy * 0.78, CENTER.z + z_off))

        sat_root = bpy.data.objects.new(f"SatRoot_{i}", None)
        scn.collection.objects.link(sat_root)
        sat_root.location = pos

        if i % 2 == 0:
            body = add_box(f"SatBox_{i}", (0.28, 0.28, 0.28), loc=(0, 0, 0), mat=sat_mats[i], bevel=0.065)
        else:
            body = add_sphere(f"SatSph_{i}", 0.17, loc=(0, 0, 0), mat=sat_mats[i])
        body.parent = sat_root
        badge = add_torus(f"SatHalo_{i}", 0.23, 0.012, loc=(0, 0, 0), mat=m["white"])
        badge.parent = sat_root
        satellites.append((sat_root, pos, i))

        # Curved 3D Bezier fiber connecting CENTER -> satellite pos
        mid_ctrl1 = CENTER.lerp(pos, 0.35) + Vector((0, 0, 0.24 if i % 2 == 0 else -0.18))
        mid_ctrl2 = CENTER.lerp(pos, 0.70) + Vector((0, 0, 0.16 if i % 2 == 0 else -0.12))
        cd = bpy.data.curves.new(f"Fiber_{i}", type="CURVE")
        cd.dimensions = "3D"
        cd.resolution_u = 20
        cd.bevel_depth = 0.014
        cd.bevel_resolution = 6
        cd.use_fill_caps = True
        spl = cd.splines.new("BEZIER")
        spl.bezier_points.add(1)
        bp0, bp1 = spl.bezier_points[0], spl.bezier_points[1]
        bp0.co = CENTER
        bp0.handle_left = CENTER
        bp0.handle_right = mid_ctrl1
        bp1.co = pos
        bp1.handle_left = mid_ctrl2
        bp1.handle_right = pos
        f_obj = bpy.data.objects.new(f"FiberObj_{i}", cd)
        scn.collection.objects.link(f_obj)
        f_obj.data.materials.append(m["blue_gl"])
        curves.append((cd, CENTER, mid_ctrl1, mid_ctrl2, pos))

        # Traveling pulse sphere along this fiber
        p_sph = add_sphere(f"Pulse_{i}", 0.048, loc=CENTER, mat=m["yellow"] if i % 2 == 0 else m["green"])
        pulses.append(p_sph)

    def bez(p0, p1, p2, p3, u):
        v = 1.0 - u
        return (v ** 3) * p0 + 3 * (v ** 2) * u * p1 + 3 * v * (u ** 2) * p2 + (u ** 3) * p3

    cam_target = Vector((0.40, 0.0, 1.14))
    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        ang = -0.28 + 0.50 * smoother(t)
        rad = 6.85 - 0.34 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.38, -math.cos(ang) * rad, 2.58 + 0.14 * math.sin(t * math.pi)))
        cam.rotation_euler = (cam_target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Core breathes & pops in
        cs = max(0.01, elastic_out(max(0.0, min(1.0, (f - 4) / 28.0))))
        breath = 1.0 + 0.035 * math.sin(t * math.pi * 6.0)
        core_root.scale = (cs * breath, cs * breath, cs * breath)
        core_root.rotation_euler = Euler((0.22 * math.sin(t * math.pi * 2), 0.15, t * math.pi * 2.0), "XYZ")
        core_root.keyframe_insert("scale", frame=f)
        core_root.keyframe_insert("rotation_euler", frame=f)

        rs = max(0.01, smoother((f - 12) / 26.0))
        ring1.scale = (rs, rs, rs)
        ring1.rotation_euler = Euler((0.68, 0.25, t * math.pi * 2.4), "XYZ")
        ring2.scale = (rs, rs, rs)
        ring2.rotation_euler = Euler((-0.58, 0.42, -t * math.pi * 1.8), "XYZ")
        for r in (ring1, ring2):
            r.keyframe_insert("scale", frame=f)
            r.keyframe_insert("rotation_euler", frame=f)

        # Satellites pop outward from center + fibers grow + pulses zip back and forth
        for i, (sat_root, pos, idx) in enumerate(satellites):
            su = max(0.0, min(1.0, (f - (24 + i * 6)) / 30.0))
            se = elastic_out(su)
            bob = Vector((0, 0, 0.055 * math.sin(t * math.pi * 3.0 + i * 1.1)))
            sat_root.location = CENTER.lerp(pos, smoother(su)) + bob * smoother(su)
            s_sc = max(0.001, se)
            sat_root.scale = (s_sc, s_sc, s_sc)
            sat_root.rotation_euler = Euler((t * 1.6 + i, t * 2.2 + i, 0), "XYZ")
            sat_root.keyframe_insert("location", frame=f)
            sat_root.keyframe_insert("scale", frame=f)
            sat_root.keyframe_insert("rotation_euler", frame=f)

            cd, p0, p1, p2, p3 = curves[i]
            fp = smoother((f - (32 + i * 5)) / 28.0)
            cd.bevel_factor_end = max(0.001, fp)
            cd.keyframe_insert("bevel_factor_end", frame=f)

            # Bi-directional signal pulses once fiber connects
            if f >= 58:
                u_p = ((f - 58) / 34.0 + i * 0.17) % 1.0
                if i % 2 == 1:
                    u_p = 1.0 - u_p
                pulses[i].location = bez(p0, p1, p2, p3, u_p)
                ps = max(0.001, math.sin(u_p * math.pi))
            else:
                pulses[i].location = CENTER
                ps = 0.001
            pulses[i].scale = (ps, ps, ps)
            pulses[i].keyframe_insert("location", frame=f)
            pulses[i].keyframe_insert("scale", frame=f)

    return scn


BUILDERS = {
    "chips": build_chips,
    "towers": build_towers,
    "hub": build_hub,
}


def main():
    if SCENE_NAME not in BUILDERS:
        raise SystemExit(f"未知场景: {SCENE_NAME}，可选: {sorted(BUILDERS)}")
    scn = BUILDERS[SCENE_NAME]()
    if PREVIEW:
        frames = [32, 92, 138]
        print(f"BLENDER STUDIO PREVIEW [{SCENE_NAME}] {frames} -> {OUT_DIR}", flush=True)
        for f in frames:
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("PREVIEW DONE", flush=True)
    else:
        print(f"BLENDER STUDIO FULL [{SCENE_NAME}] 1..150 -> {OUT_DIR}", flush=True)
        for f in range(1, 151):
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
            if f % 30 == 0 or f == 150:
                print(f"  [{SCENE_NAME}] rendered {f}/150", flush=True)
        print(f"FULL DONE [{SCENE_NAME}]", flush=True)


if __name__ == "__main__":
    main()
