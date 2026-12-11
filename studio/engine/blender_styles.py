#!/usr/bin/env python3
"""Blender 5.3 多风格大师级 3D 场景生成器（三种迥异高级美学）

内置 3 套风格鲜明的 3D 视觉特效：
  1. swiss_geo      — 瑞士美术馆暖纸雕塑风：象牙白石膏/胡桃木/朱砂红/拉丝黄铜动态平衡杠杆
  2. titanium_chip  — 苹果暗夜钛金硬件风：石墨黑暗棚 + 锋利轮廓光 + 精密拉丝钛金硅晶圆核心 + 冷白微扫描光
  3. silk_prism     — Linear/Stripe 极光丝绸风：雾蓝浅灰棚拍 + 靛蓝流体三叶结（Torus Knot）+ 湖青玻璃棱环与柔珠

用法：
    blender --background --python studio/engine/blender_styles.py -- --scene swiss_geo     --out studio/assets/b3d_swiss_geo     --preview
    blender --background --python studio/engine/blender_styles.py -- --scene titanium_chip --out studio/assets/b3d_titanium_chip --preview
    blender --background --python studio/engine/blender_styles.py -- --scene silk_prism    --out studio/assets/b3d_silk_prism    --preview
"""
import math
import os
import sys
import bpy
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCENE_NAME = "swiss_geo"
OUT_DIR = "assets/b3d_swiss_geo"
PREVIEW = "--preview" in argv
if "--scene" in argv:
    SCENE_NAME = argv[argv.index("--scene") + 1].lower()
if "--out" in argv:
    OUT_DIR = argv[argv.index("--out") + 1]
OUT_DIR = os.path.abspath(OUT_DIR)
os.makedirs(OUT_DIR, exist_ok=True)


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)


def make_mat(name, hex_col, roughness=0.30, metallic=0.0, coat=0.25, emit=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    col = srgb_to_linear(hex_col)
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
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


def add_box(name, size_xyz, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.028):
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


def add_sphere(name, r, loc=(0, 0, 0), mat=None, segs=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=22, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_torus(name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, segs=72):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=segs, minor_segments=22,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot,
    )
    o = bpy.context.active_object
    o.name = name
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_area(scn, name, loc, target, energy, size, size_y=None, color="#ffffff"):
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


def smoother(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def elastic_out(x):
    x = max(0.0, min(1.0, x))
    if x == 0.0 or x == 1.0:
        return x
    c1 = 1.70158
    return 1.0 + (c1 + 1.0) * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def init_base(world_hex, world_str, exposure, look="AgX - Medium High Contrast"):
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
        scn.view_settings.look = look
    except Exception:
        scn.view_settings.look = "None"
    scn.view_settings.exposure = exposure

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

    world = bpy.data.worlds.new("World")
    scn.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear(world_hex)
    bg.inputs["Strength"].default_value = world_str

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("Cam", cam_data)
    scn.collection.objects.link(cam)
    scn.camera = cam
    return scn, cam


# ================= STYLE 1: SWISS EDITORIAL MUSEUM SCULPTURE =================
def build_swiss_geo():
    scn, cam = init_base("#f3efe6", 0.92, exposure=0.55)

    m_floor   = make_mat("IvoryFloor", "#ede7da", roughness=0.82, coat=0.0)
    m_plaster = make_mat("Plaster",    "#e4ddd0", roughness=0.65, coat=0.05)
    m_walnut  = make_mat("Walnut",     "#3b2e26", roughness=0.44, coat=0.18)
    m_ink     = make_mat("Charcoal",   "#1c1b19", roughness=0.42, metallic=0.10, coat=0.12)
    m_red     = make_mat("Vermilion",  "#d9381e", roughness=0.28, coat=0.38)
    m_brass   = make_mat("Brass",      "#c89d4c", roughness=0.24, metallic=0.86, coat=0.25)

    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(0, 0, -0.02))
    fl = bpy.context.active_object
    fl.data.materials.append(m_floor)

    # Warm gallery softbox lighting
    add_area(scn, "WarmKey",  (-3.6, -3.2, 4.4), (0, 0, 0.7), 165, 2.2, 1.8, "#fff4e4")
    add_area(scn, "CoolFill", (3.8, -2.0, 2.6),  (0, 0, 0.6), 48,  3.6, 2.6, "#f2f4f8")
    add_area(scn, "RimWarm",  (0.4, 4.0, 3.2),   (0, 0, 0.8), 95,  3.2, 1.4, "#fffaf0")

    # Museum travertine plinth
    Z_TOP = 0.14
    add_box("MuseumPlinth", (3.60, 1.85, Z_TOP), loc=(0, 0, Z_TOP / 2), mat=m_plaster, bevel=0.03)
    # Minimalist sculptural backdrop arch ring cleanly framed inside viewport
    arch = add_torus("BrassArch", 0.80, 0.020, loc=(0, 0.45, Z_TOP + 0.78), rot=(math.pi / 2, 0, 0), mat=m_brass)

    # Brushed brass triangular fulcrum (3-sided prism cylinder)
    bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=0.26, depth=0.34,
                                        location=(0, -0.05, Z_TOP + 0.18),
                                        rotation=(math.pi / 2, 0, math.pi / 2))
    fulcrum = bpy.context.active_object
    fulcrum.name = "BrassFulcrum"
    add_bevel(fulcrum, 0.015, 3)
    smooth_shade(fulcrum)
    fulcrum.data.materials.append(m_brass)

    # Pivoting Walnut Balance Beam
    PIVOT = Vector((0.0, -0.05, Z_TOP + 0.40))
    beam_root = bpy.data.objects.new("BeamPivot", None)
    scn.collection.objects.link(beam_root)
    beam_root.location = PIVOT

    beam = add_box("WalnutBeam", (2.60, 0.30, 0.09), loc=(0, 0, 0.045), mat=m_walnut, bevel=0.018)
    beam.parent = beam_root
    inlay = add_box("BrassInlay", (2.40, 0.04, 0.096), loc=(0, 0, 0.045), mat=m_brass, bevel=0.005)
    inlay.parent = beam_root

    # Left weight: Heavy matte charcoal monolith block
    left_block = add_box("CharcoalCube", (0.42, 0.42, 0.42), loc=(-0.95, 0, 0.30), mat=m_ink, bevel=0.035)
    left_block.parent = beam_root

    # Right weight: Glossy Vermilion Red Sphere (drops smoothly onto right end!)
    red_orb = add_sphere("VermilionOrb", 0.23, loc=(0.95, 0, 0.32), mat=m_red)
    red_orb.parent = beam_root

    # Rolling Brushed Brass Counterweight Sphere gliding along the top groove
    brass_orb = add_sphere("BrassOrb", 0.13, loc=(-0.30, 0, 0.22), mat=m_brass)
    brass_orb.parent = beam_root

    # Secondary architectural plaster cylinders flanking back
    add_cyl("ColLeft",  0.18, 0.92, loc=(-1.35, 0.50, Z_TOP + 0.46), mat=m_plaster, bevel=0.02)
    add_cyl("ColRight", 0.14, 0.64, loc=(1.38,  0.48, Z_TOP + 0.32), mat=m_plaster, bevel=0.02)

    cam_target = Vector((0.32, 0.0, 0.85))
    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        ang = -0.24 + 0.40 * smoother(t)
        rad = 6.50 - 0.35 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.34, -math.cos(ang) * rad, 2.38 - 0.10 * smoother(t)))
        cam.rotation_euler = (cam_target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Phase 1 (1..36): beam starts tilted left (heavy cube); red orb descends smoothly
        # Phase 2 (36..95): beam swings right, then damped harmonic oscillation into exact 0-degree balance!
        drop = smoother((f - 8) / 30.0)
        red_orb.location = Vector((0.95, 0.0, 0.32 + 1.10 * (1.0 - drop)))
        red_orb.keyframe_insert("location", frame=f)

        if f < 34:
            tilt = 0.19 * (1.0 - 0.15 * smoother(f / 34.0))
        else:
            u = (f - 34) / 116.0
            # Underdamped spring settling to exact horizontal equilibrium
            tilt = 0.16 * math.exp(-4.2 * u) * math.cos(u * math.pi * 3.4)
        beam_root.rotation_euler = Euler((0.0, -tilt, 0.0), "XYZ")
        beam_root.keyframe_insert("rotation_euler", frame=f)

        # Brass sphere rolls into equilibrium position
        roll = smoother((f - 38) / 68.0)
        bx = -0.35 + 0.82 * roll
        brass_orb.location = Vector((bx, 0.0, 0.22))
        brass_orb.keyframe_insert("location", frame=f)

        arch.rotation_euler = Euler((math.pi / 2, 0.0, 0.18 * math.sin(t * math.pi * 2)), "XYZ")
        arch.keyframe_insert("rotation_euler", frame=f)

    return scn


# ================= STYLE 2: APPLE KEYNOTE DARK TITANIUM HARDWARE =================
def build_titanium_chip():
    scn, cam = init_base("#07080b", 0.22, exposure=0.20, look="AgX - High Contrast")

    m_floor = make_mat("ObsidianFloor", "#0b0d12", roughness=0.34, metallic=0.22, coat=0.35)
    m_ti    = make_mat("Titanium",      "#8c95a6", roughness=0.22, metallic=0.92, coat=0.25)
    m_ti_dk = make_mat("TitaniumDark",  "#232730", roughness=0.28, metallic=0.82, coat=0.30)
    m_si    = make_mat("SiliconDie",    "#141820", roughness=0.14, metallic=0.65, coat=0.60)
    m_gold  = make_mat("MicroGold",     "#d4af6a", roughness=0.22, metallic=0.94, coat=0.20)
    m_ice   = make_mat("IceCore",       "#7ab3ff", roughness=0.12, metallic=0.10, coat=0.70, emit=2.6)
    m_scan  = make_mat("ScanLine",      "#a6ccff", roughness=0.10, emit=3.2, alpha=0.35)

    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(0, 0, -0.02))
    fl = bpy.context.active_object
    fl.data.materials.append(m_floor)

    # Apple Keynote sharp grazing rim lights + controlled top studio strip
    add_area(scn, "TopStrip",  (0.0, -0.5, 4.8),  (0, 0, 0.6), 240, 3.6, 0.55, "#eef4ff")
    add_area(scn, "LeftRim",   (-4.4, 2.2, 2.2),  (0, 0, 0.7), 320, 1.4, 2.8,  "#8ab8ff")
    add_area(scn, "RightRim",  (4.4, -1.8, 1.8),  (0, 0, 0.6), 210, 1.2, 2.4,  "#ffffff")
    add_area(scn, "BackKick",  (0.2, 4.6, 1.6),   (0, 0, 0.8), 260, 3.4, 0.8,  "#c8dcff")

    # Recessed dark titanium socket pedestal
    add_box("Pedestal", (2.65, 2.65, 0.12), loc=(0, 0, 0.06), mat=m_ti_dk, bevel=0.03)
    add_torus("SocketRing", 1.15, 0.015, loc=(0, 0, 0.13), mat=m_ti)

    # Hero Floating Titanium SoC Assembly
    chip_root = bpy.data.objects.new("ChipRoot", None)
    scn.collection.objects.link(chip_root)
    chip_root.location = Vector((0.0, 0.0, 0.86))

    # Outer brushed titanium heatspreader frame
    body = add_box("TiFrame", (1.88, 1.88, 0.16), loc=(0, 0, 0), mat=m_ti, bevel=0.048)
    body.parent = chip_root
    # Inner dark anodized substrate
    sub = add_box("Substrate", (1.64, 1.64, 0.18), loc=(0, 0, 0.015), mat=m_ti_dk, bevel=0.024)
    sub.parent = chip_root
    # 4 corner micro-die silicon tiles
    for sx in (-0.44, 0.44):
        for sy in (-0.44, 0.44):
            tile = add_box(f"SiTile_{sx}_{sy}", (0.62, 0.62, 0.08), loc=(sx, sy, 0.12), mat=m_si, bevel=0.016)
            tile.parent = chip_root
            pin = add_box(f"GoldPin_{sx}_{sy}", (0.50, 0.035, 0.015), loc=(sx, sy + (0.34 if sy > 0 else -0.34), 0.115), mat=m_gold, bevel=0.004)
            pin.parent = chip_root
    # Central luminous Neural Core jewel
    core_ring = add_torus("CoreRing", 0.24, 0.024, loc=(0, 0, 0.175), mat=m_ti)
    core_ring.parent = chip_root
    core_gem = add_cyl("NeuralCore", 0.19, 0.07, loc=(0, 0, 0.17), mat=m_ice, bevel=0.02)
    core_gem.parent = chip_root

    # Floating outer precision gimbal halo
    halo = add_torus("PrecisionHalo", 1.38, 0.014, loc=(0, 0, 0.86), mat=m_ti)

    # Sleek ultra-thin luminous ice-blue scan filament flush across the silicon die
    m_scan_thin = make_mat("ScanFilament", "#8ab8ff", roughness=0.10, emit=4.2)
    scanner = add_box("ScanBar", (1.56, 0.022, 0.022), loc=(0, -0.72, 0.165), mat=m_scan_thin, bevel=0.004)
    scanner.parent = chip_root

    cam_target = Vector((0.40, 0.0, 0.86))
    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        ang = -0.42 + 0.62 * smoother(t)
        rad = 6.65 - 0.48 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.38, -math.cos(ang) * rad, 2.88 - 0.30 * smoother(t)))
        cam.rotation_euler = (cam_target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Chip rises gracefully from pedestal and tilts heroically
        rise = smoother(f / 42.0)
        z_now = 0.28 + 0.64 * rise + 0.04 * math.sin(t * math.pi * 2.5)
        chip_root.location = Vector((0.0, 0.0, z_now))
        chip_root.rotation_euler = Euler((0.24 * rise, -0.14 * math.sin(t * math.pi * 1.5), t * math.pi * 0.65), "XYZ")
        chip_root.keyframe_insert("location", frame=f)
        chip_root.keyframe_insert("rotation_euler", frame=f)

        # Gimbal halo rotates independently
        halo.location = Vector((0.0, 0.0, z_now))
        halo.rotation_euler = Euler((0.42 * math.sin(t * math.pi * 2), 0.35 * math.cos(t * math.pi * 2), -t * math.pi * 1.4), "XYZ")
        halo.scale = (max(0.01, rise), max(0.01, rise), max(0.01, rise))
        halo.keyframe_insert("location", frame=f)
        halo.keyframe_insert("rotation_euler", frame=f)
        halo.keyframe_insert("scale", frame=f)

        # Flush filament sweeps cleanly across the silicon surface
        scan_y = -0.70 + 1.40 * (0.5 - 0.5 * math.cos(t * math.pi * 2.0))
        scanner.location = Vector((0.0, scan_y, 0.165))
        scanner.keyframe_insert("location", frame=f)

    return scn


# ================= STYLE 3: LINEAR & STRIPE IRIDESCENT SILK PRISM =================
def build_silk_prism():
    scn, cam = init_base("#eef2fa", 0.96, exposure=0.58)

    m_floor   = make_mat("MistFloor",  "#e7ecf7", roughness=0.78, coat=0.0)
    m_porc    = make_mat("Porcelain",  "#ffffff", roughness=0.22, coat=0.45)
    m_indigo  = make_mat("IndigoSilk", "#4f46e5", roughness=0.16, metallic=0.22, coat=0.75)
    m_cyan    = make_mat("CyanGlass",  "#06b6d4", roughness=0.12, metallic=0.10, coat=0.80, emit=0.25, alpha=0.72)
    m_purple  = make_mat("OrchidSilk", "#9333ea", roughness=0.18, metallic=0.18, coat=0.70)
    m_pearl   = make_mat("Pearl",      "#dfe7f5", roughness=0.18, metallic=0.35, coat=0.60)

    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(0, 0, -0.02))
    fl = bpy.context.active_object
    fl.data.materials.append(m_floor)

    # Silky iridescent 3-point softbox lighting
    add_area(scn, "KeySilk",   (-3.2, -3.4, 4.4), (0, 0, 0.9), 155, 2.6, 2.2, "#ffffff")
    add_area(scn, "CyanFill",  (3.8, -2.2, 2.6),  (0, 0, 0.9), 85,  3.4, 2.6, "#dcf8ff")
    add_area(scn, "VioletRim", (0.2, 4.2, 3.2),   (0, 0, 1.0), 120, 3.4, 1.8, "#f0e6ff")

    # Minimalist porcelain stage disc
    add_cyl("StageDisc", 1.75, 0.09, loc=(0, 0, 0.045), mat=m_porc, bevel=0.028)
    add_torus("StageTrim", 1.48, 0.012, loc=(0, 0, 0.096), mat=m_pearl)

    # Sculptural Parametric (2,3) Torus Knot Ribbon in glossy Indigo Silk!
    CENTER = Vector((0.0, 0.0, 1.15))
    knot_root = bpy.data.objects.new("KnotRoot", None)
    scn.collection.objects.link(knot_root)
    knot_root.location = CENTER

    cd = bpy.data.curves.new("TorusKnotCurve", type="CURVE")
    cd.dimensions = "3D"
    cd.resolution_u = 16
    cd.bevel_depth = 0.135
    cd.bevel_resolution = 10
    spl = cd.splines.new("POLY")
    N = 128
    spl.points.add(N - 1)
    spl.use_cyclic_u = True
    for i in range(N):
        u = (i / N) * math.pi * 2.0
        r = 0.58 + 0.24 * math.cos(3.0 * u)
        x = r * math.cos(2.0 * u)
        y = r * math.sin(2.0 * u)
        z = 0.28 * math.sin(3.0 * u)
        spl.points[i].co = (x, y, z, 1.0)
    knot_obj = bpy.data.objects.new("SilkKnot", cd)
    scn.collection.objects.link(knot_obj)
    knot_obj.data.materials.append(m_indigo)
    knot_obj.parent = knot_root

    # Surrounding frosted Cyan Glass Ring + Orchid Ring
    cyan_ring = add_torus("CyanRing", 1.18, 0.042, loc=CENTER, mat=m_cyan)
    orchid_ring = add_torus("OrchidRing", 1.38, 0.020, loc=CENTER, mat=m_purple)

    # 6 Floating Iridescent Pearl & Orchid Beads orbiting cleanly
    bead_mats = [m_cyan, m_purple, m_pearl, m_indigo, m_cyan, m_purple]
    beads = [add_sphere(f"SilkBead_{i}", 0.088 if i % 2 == 0 else 0.062, loc=CENTER, mat=bead_mats[i]) for i in range(6)]

    cam_target = Vector((0.40, 0.0, 1.12))
    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        ang = -0.30 + 0.56 * smoother(t)
        rad = 6.90 - 0.38 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.38, -math.cos(ang) * rad, 2.46 + 0.18 * math.sin(t * math.pi)))
        cam.rotation_euler = (cam_target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        pop = max(0.01, elastic_out(max(0.0, min(1.0, (f - 4) / 36.0))))
        knot_root.scale = (pop, pop, pop)
        knot_root.location = CENTER + Vector((0, 0, 0.06 * math.sin(t * math.pi * 2.5)))
        knot_root.rotation_euler = Euler((0.38 * math.sin(t * math.pi * 2), 0.28 * math.cos(t * math.pi * 2), t * math.pi * 2.0), "XYZ")
        knot_root.keyframe_insert("scale", frame=f)
        knot_root.keyframe_insert("location", frame=f)
        knot_root.keyframe_insert("rotation_euler", frame=f)

        rs = max(0.01, smoother((f - 12) / 32.0))
        cyan_ring.scale = (rs, rs, rs)
        cyan_ring.rotation_euler = Euler((0.72, 0.25, -t * math.pi * 1.8), "XYZ")
        orchid_ring.scale = (rs, rs, rs)
        orchid_ring.rotation_euler = Euler((-0.55, 0.45, t * math.pi * 2.2), "XYZ")
        for r in (cyan_ring, orchid_ring):
            r.keyframe_insert("scale", frame=f)
            r.keyframe_insert("rotation_euler", frame=f)

        for i, b in enumerate(beads):
            bu = max(0.0, min(1.0, (f - (20 + i * 6)) / 28.0))
            bs = max(0.001, elastic_out(bu))
            a = t * math.pi * 2.2 + (i / 6.0) * math.pi * 2.0
            rad_b = (1.18 if i % 2 == 0 else 1.40) * smoother(bu)
            b.location = CENTER + Vector((math.cos(a) * rad_b, math.sin(a) * rad_b * 0.78, 0.34 * math.sin(a * 2.0 + i)))
            b.scale = (bs, bs, bs)
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("scale", frame=f)

    return scn


BUILDERS = {
    "swiss_geo": build_swiss_geo,
    "titanium_chip": build_titanium_chip,
    "silk_prism": build_silk_prism,
}


def main():
    if SCENE_NAME not in BUILDERS:
        raise SystemExit(f"未知风格 3D 场景: {SCENE_NAME}，可选: {sorted(BUILDERS)}")
    scn = BUILDERS[SCENE_NAME]()
    if PREVIEW:
        frames = [34, 92, 138]
        print(f"BLENDER STYLES PREVIEW [{SCENE_NAME}] {frames} -> {OUT_DIR}", flush=True)
        for f in frames:
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("PREVIEW DONE", flush=True)
    else:
        print(f"BLENDER STYLES FULL [{SCENE_NAME}] 1..150 -> {OUT_DIR}", flush=True)
        for f in range(1, 151):
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
            if f % 30 == 0 or f == 150:
                print(f"  [{SCENE_NAME}] rendered {f}/150", flush=True)
        print(f"FULL DONE [{SCENE_NAME}]", flush=True)


if __name__ == "__main__":
    main()
