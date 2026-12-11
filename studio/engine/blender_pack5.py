#!/usr/bin/env python3
"""Blender 5.3 通用全功能 3D 扩展包（5 套高通用性参数化 3D 场景，补齐全部五大叙事功能）

内置 5 套场景：
  1. scales      — 精准双盘杠杆天平 3D（对比与筛选 · 明快棚拍）
  2. funnel      — 三层悬浮光学漏斗与能量球汇聚 3D（流程与演进 · Linear 丝绸）
  3. radar_ring  — 暗夜钛金三维雷达波纹与数据晶柱 3D（数据与指标 · 苹果暗夜）
  4. orbit_globe — 悬浮磨砂玻璃地球与三轨卫星节点网 3D（架构与机理 · 明快棚拍）
  5. monolith    — 瑞士建筑感悬浮大理石与黄铜碑阵 3D（开场与观点 · 瑞士暖纸）

用法：
    blender --background --python studio/engine/blender_pack5.py -- --scene scales --out studio/assets/b3d_scales
    blender --background --python studio/engine/blender_pack5.py -- --scene scales --out studio/assets/b3d_scales --hq
    blender --background --python studio/engine/blender_pack5.py -- --scene scales --out studio/assets/b3d_scales --preview
"""
import math
import os
import sys
import bpy
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCENE_NAME = "scales"
OUT_DIR = "assets/b3d_scales"
PREVIEW = "--preview" in argv
HQ = "--hq" in argv
if "--scene" in argv:
    SCENE_NAME = argv[argv.index("--scene") + 1].lower()
if "--out" in argv:
    OUT_DIR = argv[argv.index("--out") + 1]
OUT_DIR = os.path.abspath(OUT_DIR)
os.makedirs(OUT_DIR, exist_ok=True)

N_FRAMES = 150 if HQ else 90
RES_X, RES_Y = (1920, 1080) if HQ else (1280, 720)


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


def add_box(name, size_xyz, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.025):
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


def add_cyl(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, verts=48, bevel=0.015):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel > 0:
        add_bevel(o, bevel, 3)
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_sphere(name, r, loc=(0, 0, 0), mat=None, segs=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_torus(name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, maj_seg=64, min_seg=24):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=maj_seg, minor_segments=min_seg,
        major_radius=major_r, minor_radius=minor_r, location=loc, rotation=rot
    )
    o = bpy.context.active_object
    o.name = name
    smooth_shade(o)
    if mat:
        o.data.materials.append(mat)
    return o


def add_area(name, loc, target, energy, size, hex_col="#ffffff", size_y=None):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.active_object
    l.name = name
    l.data.energy = energy
    l.data.size = size
    if size_y:
        l.data.shape = "RECTANGLE"
        l.data.size_y = size_y
    col = srgb_to_linear(hex_col)
    l.data.color = col[:3]
    direction = Vector(target) - Vector(loc)
    l.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return l


def smoother(t):
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def elastic_out(t):
    t = max(0.0, min(1.0, t))
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return math.pow(2.0, -9.0 * t) * math.sin((t * 10.0 - 0.75) * (2.0 * math.pi) / 3.0) + 1.0


def init_scene(world_hex, world_str=0.92, look="AgX - Medium High Contrast", exposure=0.55):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x = RES_X
    scn.render.resolution_y = RES_Y
    scn.render.resolution_percentage = 100
    scn.render.fps = 30
    scn.frame_start = 1
    scn.frame_end = N_FRAMES
    scn.render.image_settings.file_format = "JPEG"
    scn.render.image_settings.quality = 88
    if hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = 24 if HQ else 16
    if hasattr(scn.eevee, "use_shadows"):
        scn.eevee.use_shadows = True

    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = look
    except Exception:
        pass
    scn.view_settings.exposure = exposure

    w = bpy.data.worlds.new("StudioWorld")
    scn.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = srgb_to_linear(world_hex)
        bg.inputs["Strength"].default_value = world_str

    bpy.ops.object.camera_add(location=(0, -7, 2.5))
    cam = bpy.context.active_object
    cam.data.lens = 48
    scn.camera = cam
    return scn, cam


def add_studio_floor(hex_col, roughness=0.58, metallic=0.0, coat=0.12):
    m = make_mat("StudioFloor", hex_col, roughness=roughness, metallic=metallic, coat=coat)
    bpy.ops.mesh.primitive_plane_add(size=42, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=42, location=(0, 12, 10), rotation=(math.radians(90), 0, 0))
    bk = bpy.context.active_object
    bk.data.materials.append(m)
    return fl


# ==============================================================================
# 1. scales — 精准双盘杠杆天平 3D（对比与筛选 · 明快棚拍）
# ==============================================================================
def build_scales():
    scn, cam = init_scene("#eef2f6", world_str=0.95, exposure=0.56)
    add_studio_floor("#f1f5f9", roughness=0.54)
    add_area("Key", (4.5, -5.2, 6.4), (0, 0, 1.1), 165, 4.2, "#fffdf8")
    add_area("Fill", (-5.4, -3.6, 3.8), (0, 0, 1.0), 75, 4.0, "#dbeafe")
    add_area("Rim", (0.2, 5.2, 4.6), (0, 0, 1.2), 105, 4.4, "#ffffff")

    m_white = make_mat("CeramicWhite", "#f8fafc", roughness=0.22, coat=0.45)
    m_slate = make_mat("AnodSlate", "#334155", roughness=0.26, metallic=0.72, coat=0.3)
    m_blue = make_mat("GoogleBlue", "#1a73e8", roughness=0.18, coat=0.55)
    m_red = make_mat("GoogleRed", "#ea4335", roughness=0.22, coat=0.45)
    m_gold = make_mat("WarmGold", "#f59e0b", roughness=0.22, metallic=0.82, coat=0.35)

    # Pedestal & column
    add_cyl("Base", 1.15, 0.16, (0, 0, 0.08), mat=m_white, bevel=0.03)
    add_torus("BaseRing", 0.92, 0.025, (0, 0, 0.17), mat=m_gold)
    add_cyl("Pillar", 0.14, 1.65, (0, 0, 0.96), mat=m_slate, bevel=0.02)
    add_sphere("Pivot", 0.22, (0, 0, 1.82), mat=m_gold)

    # Beam root at pivot
    beam_root = bpy.data.objects.new("BeamRoot", None)
    scn.collection.objects.link(beam_root)
    beam_root.location = (0, 0, 1.82)

    beam = add_box("Beam", (3.10, 0.16, 0.14), (0, 0, 0), mat=m_slate, bevel=0.03)
    beam.parent = beam_root
    add_sphere("CapL", 0.10, (-1.55, 0, 0), mat=m_gold).parent = beam_root
    add_sphere("CapR", 0.10, (1.55, 0, 0), mat=m_gold).parent = beam_root

    # Left pan (Old/Red cube) & Right pan (New/Blue crystal stack)
    pan_l = bpy.data.objects.new("PanL", None)
    pan_r = bpy.data.objects.new("PanR", None)
    scn.collection.objects.link(pan_l)
    scn.collection.objects.link(pan_r)

    add_cyl("DishL", 0.62, 0.07, (0, 0, -0.58), mat=m_white, bevel=0.02).parent = pan_l
    add_cyl("RodL", 0.025, 0.58, (0, 0, -0.29), mat=m_gold, bevel=0.0).parent = pan_l
    wt_l = add_box("WeightL", (0.52, 0.52, 0.42), (0, 0, -0.34), mat=m_red, bevel=0.04)
    wt_l.parent = pan_l

    add_cyl("DishR", 0.68, 0.07, (0, 0, -0.58), mat=m_white, bevel=0.02).parent = pan_r
    add_cyl("RodR", 0.025, 0.58, (0, 0, -0.29), mat=m_gold, bevel=0.0).parent = pan_r
    wt_r1 = add_box("WeightR1", (0.64, 0.64, 0.34), (0, 0, -0.38), mat=m_blue, bevel=0.04)
    wt_r2 = add_box("WeightR2", (0.48, 0.48, 0.32), (0, 0, -0.04), rot=(0, 0, math.radians(22)), mat=m_gold, bevel=0.04)
    wt_r1.parent = pan_r
    wt_r2.parent = pan_r

    target = Vector((0.35, 0.0, 1.25))
    for f in range(1, N_FRAMES + 1):
        scn.frame_set(f)
        t = (f - 1) / float(N_FRAMES - 1)
        ang = -0.24 + 0.44 * smoother(t)
        rad = 7.40 - 0.35 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.35, -math.cos(ang) * rad, 2.55 + 0.14 * math.sin(t * math.pi)))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Tilt animation: right blue+gold stack drops DOWN decisively (positive Y-rot drops +X side)
        u = max(0.0, min(1.0, (t - 0.18) / 0.58))
        tilt = -0.14 + 0.30 * elastic_out(u)
        beam_root.rotation_euler = Euler((0, tilt, 0), "XYZ")
        beam_root.keyframe_insert("rotation_euler", frame=f)

        # Keep pans hanging vertically from beam tips
        lx = -1.45 * math.cos(tilt)
        lz = 1.82 + 1.45 * math.sin(tilt)
        rx = 1.45 * math.cos(tilt)
        rz = 1.82 - 1.45 * math.sin(tilt)
        pan_l.location = (lx, 0, lz)
        pan_r.location = (rx, 0, rz)
        pan_l.keyframe_insert("location", frame=f)
        pan_r.keyframe_insert("location", frame=f)

        s_l = max(0.01, elastic_out(min(1.0, t / 0.28)))
        s_r1 = max(0.01, elastic_out(max(0.0, min(1.0, (t - 0.12) / 0.28))))
        s_r2 = max(0.01, elastic_out(max(0.0, min(1.0, (t - 0.26) / 0.28))))
        wt_l.scale = (s_l, s_l, s_l)
        wt_r1.scale = (s_r1, s_r1, s_r1)
        wt_r2.scale = (s_r2, s_r2, s_r2)
        for o in (wt_l, wt_r1, wt_r2):
            o.keyframe_insert("scale", frame=f)
    return scn


# ==============================================================================
# 2. funnel — 三层悬浮光学漏斗与能量球汇聚 3D（流程与演进 · Linear 丝绸）
# ==============================================================================
def build_funnel():
    scn, cam = init_scene("#eef2fa", world_str=0.96, exposure=0.58)
    add_studio_floor("#f4f6fc", roughness=0.48, coat=0.2)
    add_area("Key", (4.4, -4.8, 6.2), (0, 0, 1.3), 165, 4.4, "#ffffff")
    add_area("Fill", (-5.0, -3.2, 3.6), (0, 0, 1.2), 85, 4.2, "#c7d2fe")
    add_area("Rim", (0.0, 5.2, 4.5), (0, 0, 1.3), 115, 4.0, "#cffafe")

    m_ring1 = make_mat("SilkIndigo", "#6366f1", roughness=0.14, coat=0.75, alpha=0.82)
    m_ring2 = make_mat("SilkCyan", "#06b6d4", roughness=0.14, coat=0.75, alpha=0.82)
    m_ring3 = make_mat("SilkViolet", "#a855f7", roughness=0.14, coat=0.75, alpha=0.84)
    m_plinth = make_mat("SilkBase", "#ffffff", roughness=0.24, coat=0.4)
    m_orb = make_mat("CoreOrb", "#4f46e5", roughness=0.12, metallic=0.15, coat=0.85, emit=1.1)
    m_dot_c = make_mat("DotCyan", "#0ea5e9", roughness=0.16, coat=0.65)
    m_dot_v = make_mat("DotViolet", "#9333ea", roughness=0.16, coat=0.65)

    add_cyl("BasePlinth", 1.38, 0.12, (0, 0, 0.06), mat=m_plinth, bevel=0.03)
    r1 = add_torus("FunnelRing1", 1.18, 0.10, (0, 0, 2.15), mat=m_ring1)
    r2 = add_torus("FunnelRing2", 0.84, 0.09, (0, 0, 1.48), mat=m_ring2)
    r3 = add_torus("FunnelRing3", 0.52, 0.08, (0, 0, 0.88), mat=m_ring3)
    core = add_sphere("ResultCore", 0.30, (0, 0, 0.42), mat=m_orb)

    # 8 spheres cascading down through funnel rings
    orbs = []
    for i in range(8):
        o = add_sphere(f"DropOrb_{i}", 0.12, (0, 0, 2.8), mat=(m_dot_c if i % 2 == 0 else m_dot_v))
        orbs.append(o)

    target = Vector((0.35, 0.0, 1.32))
    for f in range(1, N_FRAMES + 1):
        scn.frame_set(f)
        t = (f - 1) / float(N_FRAMES - 1)
        ang = -0.26 + 0.50 * smoother(t)
        rad = 8.15 - 0.35 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.35, -math.cos(ang) * rad, 2.68 + 0.15 * math.sin(t * math.pi)))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        for idx, (ring, z0) in enumerate([(r1, 2.15), (r2, 1.48), (r3, 0.88)]):
            u = max(0.0, min(1.0, (t - idx * 0.08) / 0.28))
            sc = max(0.01, elastic_out(u))
            ring.scale = (sc, sc, sc)
            ring.location = (0, 0, z0 + 0.05 * math.sin(t * math.pi * 2 + idx))
            ring.rotation_euler = Euler((0.10 * math.sin(t * math.pi * 2 + idx), 0.08 * math.cos(t * math.pi * 2), t * math.pi * (1.2 if idx % 2 == 0 else -1.4)), "XYZ")
            ring.keyframe_insert("scale", frame=f)
            ring.keyframe_insert("location", frame=f)
            ring.keyframe_insert("rotation_euler", frame=f)

        for i, o in enumerate(orbs):
            phase = (t * 1.45 + i * 0.125) % 1.0
            a = phase * math.pi * 3.0 + i * (math.pi * 2.0 / 8.0)
            rad_o = 1.08 * (1.0 - smoother(phase)) + 0.10
            z_o = 2.65 - 2.20 * smoother(phase)
            sc = 1.0 - 0.65 * max(0.0, (phase - 0.78) / 0.22)
            o.location = (math.cos(a) * rad_o, math.sin(a) * rad_o, z_o)
            o.scale = (max(0.01, sc), max(0.01, sc), max(0.01, sc))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)

        cs = max(0.01, elastic_out(max(0.0, min(1.0, (t - 0.30) / 0.35)))) * (1.0 + 0.06 * math.sin(t * math.pi * 4))
        core.scale = (cs, cs, cs)
        core.keyframe_insert("scale", frame=f)
    return scn


# ==============================================================================
# 3. radar_ring — 暗夜钛金三维雷达波纹与数据晶柱 3D（数据与指标 · 苹果暗夜）
# ==============================================================================
def build_radar_ring():
    scn, cam = init_scene("#07080b", world_str=0.22, look="AgX - High Contrast", exposure=0.22)
    add_studio_floor("#0b0d12", roughness=0.34, metallic=0.22, coat=0.35)
    add_area("TopStrip", (0.0, -1.2, 5.8), (0, 0, 0.8), 240, 4.8, "#e6f0ff", size_y=0.9)
    add_area("LeftRim", (-5.2, -1.8, 2.8), (0, 0, 0.9), 300, 2.8, "#64a2ff")
    add_area("RightRim", (5.2, 2.0, 2.6), (0, 0, 0.9), 210, 2.8, "#cbd5e1")
    add_area("BackKick", (0.2, 5.5, 2.2), (0, 0, 0.9), 250, 3.8, "#93c5fd")

    m_ti = make_mat("BrushedTi", "#262c38", roughness=0.22, metallic=0.92, coat=0.35)
    m_chrome = make_mat("Chrome", "#d8e2f0", roughness=0.10, metallic=0.98)
    m_cyan = make_mat("IceCyan", "#38bdf8", roughness=0.14, metallic=0.1, coat=0.6, emit=2.6)
    m_blue = make_mat("ProBlue", "#60a5fa", roughness=0.16, metallic=0.45, coat=0.55, emit=0.9)

    add_cyl("DiskBase", 1.72, 0.14, (0, 0, 0.07), mat=m_ti, bevel=0.03)
    add_torus("RingOuter", 1.56, 0.022, (0, 0, 0.16), mat=m_chrome)
    add_torus("RingMid", 1.06, 0.018, (0, 0, 0.16), mat=m_cyan)
    add_torus("RingInner", 0.56, 0.016, (0, 0, 0.16), mat=m_chrome)

    # Rotating radar sweep arm
    arm_root = bpy.data.objects.new("SweepArm", None)
    scn.collection.objects.link(arm_root)
    arm_root.location = (0, 0, 0.22)
    add_box("ArmBar", (1.52, 0.035, 0.035), (0.76, 0, 0), mat=m_cyan, bevel=0.006).parent = arm_root
    add_sphere("CenterHub", 0.18, (0, 0, 0.04), mat=m_chrome).parent = arm_root

    # 6 rising data crystal pillars on hex ring
    heights = [0.75, 1.15, 0.92, 1.52, 1.08, 1.34]
    pillars = []
    for i, h in enumerate(heights):
        a = (i / 6.0) * math.pi * 2.0 + 0.35
        x, y = math.cos(a) * 1.06, math.sin(a) * 1.06
        p = add_cyl(f"DataPillar_{i}", 0.14, h, (x, y, 0.14 + h * 0.5), mat=(m_cyan if i == 3 else m_blue), verts=6, bevel=0.015)
        pillars.append((p, h, x, y))

    target = Vector((0.35, 0.0, 0.88))
    for f in range(1, N_FRAMES + 1):
        scn.frame_set(f)
        t = (f - 1) / float(N_FRAMES - 1)
        ang = -0.28 + 0.54 * smoother(t)
        rad = 7.10 - 0.35 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.35, -math.cos(ang) * rad, 2.75 + 0.18 * math.sin(t * math.pi)))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        arm_root.rotation_euler = Euler((0, 0, -t * math.pi * 2.6), "XYZ")
        arm_root.keyframe_insert("rotation_euler", frame=f)

        for i, (p, h, x, y) in enumerate(pillars):
            u = max(0.0, min(1.0, (t - 0.08 - i * 0.07) / 0.32))
            sz = max(0.02, elastic_out(u))
            p.scale = (1.0, 1.0, sz)
            p.location = (x, y, 0.14 + (h * sz) * 0.5)
            p.keyframe_insert("scale", frame=f)
            p.keyframe_insert("location", frame=f)
    return scn


# ==============================================================================
# 4. orbit_globe — 悬浮磨砂玻璃地球与三轨卫星节点网 3D（架构与机理 · 明快棚拍）
# ==============================================================================
def build_orbit_globe():
    scn, cam = init_scene("#eef2f6", world_str=0.95, exposure=0.56)
    add_studio_floor("#f1f5f9", roughness=0.54)
    add_area("Key", (4.5, -5.0, 6.2), (0, 0, 1.3), 165, 4.2, "#fffdf8")
    add_area("Fill", (-5.0, -3.5, 3.6), (0, 0, 1.2), 80, 4.0, "#dbeafe")
    add_area("Rim", (0.0, 5.2, 4.6), (0, 0, 1.3), 110, 4.2, "#ffffff")

    m_globe = make_mat("FrostGlobe", "#dbeafe", roughness=0.18, coat=0.7, alpha=0.86)
    m_core = make_mat("InnerCore", "#1a73e8", roughness=0.22, coat=0.45)
    m_ring = make_mat("OrbitMetal", "#475569", roughness=0.24, metallic=0.82)
    m_plinth = make_mat("WhiteBase", "#ffffff", roughness=0.25, coat=0.35)
    m_cols = [
        make_mat("NodeB", "#4285f4", roughness=0.18, coat=0.55),
        make_mat("NodeG", "#34a853", roughness=0.18, coat=0.55),
        make_mat("NodeY", "#fbbc04", roughness=0.18, coat=0.55),
        make_mat("NodeR", "#ea4335", roughness=0.18, coat=0.55),
    ]

    add_cyl("Plinth", 1.35, 0.12, (0, 0, 0.06), mat=m_plinth, bevel=0.03)
    CENTER = Vector((0.0, 0.0, 1.48))

    globe_root = bpy.data.objects.new("GlobeRoot", None)
    scn.collection.objects.link(globe_root)
    globe_root.location = CENTER
    add_sphere("InnerSphere", 0.56, (0, 0, 0), mat=m_core).parent = globe_root
    add_sphere("OuterGlobe", 0.88, (0, 0, 0), mat=m_globe).parent = globe_root
    # Latitude rings on globe
    for z_off, rad_l in [(-0.42, 0.78), (0.0, 0.90), (0.42, 0.78)]:
        add_torus(f"Lat_{z_off}", rad_l, 0.016, (0, 0, z_off), mat=m_ring).parent = globe_root

    orbits = []
    tilts = [(0.52, 0.22), (-0.48, 0.35), (0.18, -0.62)]
    radii = [1.34, 1.52, 1.68]
    for i, ((rx, ry), rd) in enumerate(zip(tilts, radii)):
        oroot = bpy.data.objects.new(f"Orbit_{i}", None)
        scn.collection.objects.link(oroot)
        oroot.location = CENTER
        add_torus(f"Track_{i}", rd, 0.022, (0, 0, 0), mat=m_ring).parent = oroot
        sat1 = add_sphere(f"SatA_{i}", 0.13, (rd, 0, 0), mat=m_cols[i % 4])
        sat2 = add_sphere(f"SatB_{i}", 0.11, (-rd, 0, 0), mat=m_cols[(i + 1) % 4])
        sat1.parent = oroot
        sat2.parent = oroot
        orbits.append((oroot, rx, ry, i))

    target = Vector((0.35, 0.0, 1.44))
    for f in range(1, N_FRAMES + 1):
        scn.frame_set(f)
        t = (f - 1) / float(N_FRAMES - 1)
        ang = -0.26 + 0.52 * smoother(t)
        rad = 8.25 - 0.38 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.35, -math.cos(ang) * rad, 2.62 + 0.16 * math.sin(t * math.pi)))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        gs = max(0.01, elastic_out(min(1.0, t / 0.32)))
        globe_root.scale = (gs, gs, gs)
        globe_root.rotation_euler = Euler((0.15, 0, t * math.pi * 1.4), "XYZ")
        globe_root.keyframe_insert("scale", frame=f)
        globe_root.keyframe_insert("rotation_euler", frame=f)

        for oroot, rx, ry, idx in orbits:
            os_sc = max(0.01, elastic_out(max(0.0, min(1.0, (t - 0.10 - idx * 0.08) / 0.30))))
            oroot.scale = (os_sc, os_sc, os_sc)
            oroot.rotation_euler = Euler((rx, ry, (1 if idx % 2 == 0 else -1) * t * math.pi * 2.0 + idx), "XYZ")
            oroot.keyframe_insert("scale", frame=f)
            oroot.keyframe_insert("rotation_euler", frame=f)
    return scn


# ==============================================================================
# 5. monolith — 瑞士建筑感悬浮大理石与黄铜碑阵 3D（开场与观点 · 瑞士暖纸）
# ==============================================================================
def build_monolith():
    scn, cam = init_scene("#f3eee4", world_str=0.94, exposure=0.54)
    add_studio_floor("#efe9dd", roughness=0.62)
    add_area("Key", (4.6, -5.0, 6.2), (0, 0, 1.3), 165, 4.2, "#fff9ed")
    add_area("Fill", (-5.2, -3.4, 3.6), (0, 0, 1.2), 72, 4.0, "#f5efe6")
    add_area("Rim", (0.2, 5.2, 4.4), (0, 0, 1.3), 100, 4.2, "#fff5e1")

    m_ivory = make_mat("IvoryPlaster", "#f7f3ea", roughness=0.45, coat=0.12)
    m_ink = make_mat("ObsidianStone", "#1e1e20", roughness=0.28, metallic=0.12, coat=0.35)
    m_brass = make_mat("SwissBrass", "#c89b3c", roughness=0.24, metallic=0.88, coat=0.3)
    m_verm = make_mat("SwissVermilion", "#d9381e", roughness=0.22, coat=0.45)

    # Architectural stepped plinth
    add_box("PlinthA", (3.6, 2.2, 0.14), (0, 0, 0.07), mat=m_ivory, bevel=0.025)
    add_box("PlinthB", (2.6, 1.5, 0.14), (0, 0, 0.21), mat=m_ivory, bevel=0.025)
    add_torus("BrassHalo", 0.96, 0.032, (0, 0.35, 1.42), rot=(math.radians(90), 0, 0), mat=m_brass)

    # 3 architectural monolith slabs grounded cleanly on PlinthB (top z=0.28)
    specs = [
        ("SlabL", (-0.98, 0.05, 0.28 + 0.72), (0.56, 0.24, 1.44), m_ivory, 0.05),
        ("SlabC", (0.00, -0.06, 0.28 + 0.90), (0.68, 0.28, 1.80), m_ink, 0.14),
        ("SlabR", (0.98, 0.08, 0.28 + 0.60), (0.56, 0.24, 1.20), m_brass, 0.24),
    ]
    slabs = []
    for name, loc, sz, mat, delay in specs:
        o = add_box(name, sz, (0, 0, 0), mat=mat, bevel=0.030)
        o.location = loc
        slabs.append((o, Vector(loc), delay))

    accent_orb = add_sphere("VermilionOrb", 0.25, (0.98, -0.22, 1.86), mat=m_verm)

    target = Vector((0.35, 0.0, 1.18))
    for f in range(1, N_FRAMES + 1):
        scn.frame_set(f)
        t = (f - 1) / float(N_FRAMES - 1)
        ang = -0.26 + 0.50 * smoother(t)
        rad = 8.10 - 0.36 * smoother(t)
        cam.location = Vector((math.sin(ang) * rad + 0.35, -math.cos(ang) * rad, 2.38 + 0.14 * math.sin(t * math.pi)))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        for idx, (o, loc0, delay) in enumerate(slabs):
            u = max(0.0, min(1.0, (t - delay) / 0.34))
            eu = elastic_out(u)
            o.location = Vector((loc0.x, loc0.y, loc0.z - 0.45 * (1.0 - eu) + 0.03 * math.sin(t * math.pi * 2 + idx)))
            o.rotation_euler = Euler((0, 0, (0.28 - 0.28 * smoother(u)) * (1 if idx != 1 else -1) + 0.12 * math.sin(t * math.pi)), "XYZ")
            o.scale = (1.0, 1.0, max(0.05, eu))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
            o.keyframe_insert("scale", frame=f)

        ou = max(0.0, min(1.0, (t - 0.34) / 0.32))
        os_sc = max(0.01, elastic_out(ou))
        accent_orb.scale = (os_sc, os_sc, os_sc)
        accent_orb.location = (0.98, -0.22, 1.86 + 0.06 * math.sin(t * math.pi * 2.5))
        accent_orb.keyframe_insert("scale", frame=f)
        accent_orb.keyframe_insert("location", frame=f)
    return scn


BUILDERS = {
    "scales": build_scales,
    "funnel": build_funnel,
    "radar_ring": build_radar_ring,
    "orbit_globe": build_orbit_globe,
    "monolith": build_monolith,
}


def main():
    if SCENE_NAME not in BUILDERS:
        raise SystemExit(f"未知 3D 场景: {SCENE_NAME}，可选: {sorted(BUILDERS)}")
    scn = BUILDERS[SCENE_NAME]()
    if PREVIEW:
        frames = [max(1, int(N_FRAMES * 0.25)), max(1, int(N_FRAMES * 0.60)), max(1, int(N_FRAMES * 0.90))]
        print(f"BLENDER PACK5 PREVIEW [{SCENE_NAME}] {frames} ({RES_X}x{RES_Y}) -> {OUT_DIR}", flush=True)
        for f in frames:
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("PREVIEW DONE", flush=True)
    else:
        print(f"BLENDER PACK5 FULL [{SCENE_NAME}] 1..{N_FRAMES} ({RES_X}x{RES_Y}) -> {OUT_DIR}", flush=True)
        for f in range(1, N_FRAMES + 1):
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
            if f % 30 == 0 or f == N_FRAMES:
                print(f"  [{SCENE_NAME}] rendered {f}/{N_FRAMES}", flush=True)
        print(f"FULL DONE [{SCENE_NAME}]", flush=True)


if __name__ == "__main__":
    main()
