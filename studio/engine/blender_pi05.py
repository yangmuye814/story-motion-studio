#!/usr/bin/env python3
"""Blender 5.3 明快棚拍 3D 镜头生成器：π0.5 机械臂 + Flow Matching 三维连续轨迹

风格对齐 BUCK × Google 明快几何物理风：
- 暖云白无缝棚拍世界 (#F8F9FA) + 柔光箱三点布光 + 真实柔和接触阴影
- 哑光陶瓷白 + Google 四色阳极氧化关节的 6 轴工业设计机械臂（解析逆运动学精确跟随）
- 实时在空中生长的 Google 蓝 3D Flow Matching 贝塞尔轨迹管 + 语义锚点球 + 红杯抓取放置全流程

用法：
    blender --background --python engine/blender_pi05.py -- --out assets/pi05_3d --preview
    blender --background --python engine/blender_pi05.py -- --out assets/pi05_3d
"""
import math
import os
import sys
import bpy
from mathutils import Vector, Euler

# --- CLI args after '--' ---
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_DIR = "assets/pi05_3d"
PREVIEW = "--preview" in argv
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


def make_mat(name, hex_col, roughness=0.34, metallic=0.0, coat=0.22, emit=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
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


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smooth_shade(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def add_bevel(obj, width=0.015, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


def add_cyl(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, segs=48, bevel=0.012):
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


def add_box(name, size_xyz, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.02):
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


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def smootherstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u ** 3) * p0 + 3 * (u ** 2) * t * p1 + 3 * u * (t ** 2) * p2 + (t ** 3) * p3


def solve_2link_ik(target, base_pos, L1, L2):
    """Exact 3D cylindrical 2-link IK (elbow-up) returning yaw, shoulder_pitch, elbow_pitch."""
    d = target - base_pos
    yaw = math.atan2(d.y, d.x)
    r = math.hypot(d.x, d.y)
    z = d.z
    dist = math.hypot(r, z)
    max_d = (L1 + L2) * 0.985
    min_d = abs(L1 - L2) + 0.08
    dist = max(min_d, min(max_d, dist))
    cos_e = (dist * dist - L1 * L1 - L2 * L2) / (2.0 * L1 * L2)
    cos_e = max(-1.0, min(1.0, cos_e))
    # Elbow-up configuration (negative bend relative to upper arm)
    elbow = -math.acos(cos_e)
    phi = math.atan2(z, r)
    psi = math.atan2(L2 * math.sin(-elbow), L1 + L2 * math.cos(-elbow))
    shoulder = phi + psi  # angle above horizontal plane
    return yaw, shoulder, elbow


def build_scene():
    clear_scene()
    scn = bpy.context.scene

    # --- Render Engine: Blender 5.3 EEVEE Next with bright clean Standard studio color ---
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
    scn.render.image_settings.quality = 93

    # AgX Studio color management — rich highlights, crisp shadows, zero blown-out white
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scn.view_settings.look = "None"
    scn.view_settings.exposure = 0.62

    if hasattr(scn, "eevee"):
        ee = scn.eevee
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = 32
        if hasattr(ee, "use_gtao"):
            ee.use_gtao = True
        if hasattr(ee, "use_raytracing"):
            ee.use_raytracing = True
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True

    # --- World: soft bright studio sky (#EEF2F6) — calibrated for AgX so backdrop reads warm cloud-white ---
    world = bpy.data.worlds.new("StudioWorld")
    scn.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear("#f6f8fa")
    bg.inputs["Strength"].default_value = 0.96

    # --- Materials (Apple/Google/BUCK Industrial Design: satin anodized aluminum + matte ceramic + Google accents) ---
    m_floor   = make_mat("Floor",   "#eef1f5", roughness=0.78, coat=0.0)
    m_table   = make_mat("Table",   "#dce3ec", roughness=0.42, coat=0.14)
    m_leg     = make_mat("Leg",     "#b8c2ce", roughness=0.32, metallic=0.30)
    m_white   = make_mat("White",   "#d8dee6", roughness=0.28, metallic=0.18, coat=0.35)
    m_silver  = make_mat("Silver",  "#9aa4b2", roughness=0.24, metallic=0.48, coat=0.25)
    m_ink     = make_mat("Ink",     "#202124", roughness=0.36, metallic=0.15, coat=0.20)
    m_blue    = make_mat("GBlue",   "#1a73e8", roughness=0.26, coat=0.38)
    m_blue_lt = make_mat("GBlueLt", "#4285f4", roughness=0.18, coat=0.50, emit=0.35)
    m_red     = make_mat("GRed",    "#ea4335", roughness=0.28, coat=0.35)
    m_yellow  = make_mat("GYellow", "#fbbc04", roughness=0.28, coat=0.35)
    m_green   = make_mat("GGreen",  "#34a853", roughness=0.28, coat=0.35)
    m_green_t = make_mat("GGreenT", "#b7e4c7", roughness=0.48, coat=0.12)
    m_ring    = make_mat("GRing",   "#34a853", roughness=0.22, emit=0.30)

    # --- Bright Seamless Studio Backdrop Floor (large matte dish) ---
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 0, -0.02))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(m_floor)

    # --- Designer Home Island Tabletop (offset slightly lower-center so top-left/right HUD stays clear) ---
    table_top = add_box("TableTop", (3.35, 1.85, 0.12), loc=(0.0, 0.0, 0.06), mat=m_table, bevel=0.05)
    # Minimalist recessed accent edge trim under table
    add_box("TablePlinth", (3.05, 1.55, 0.08), loc=(0.0, 0.0, -0.01), mat=m_silver, bevel=0.025)

    # --- Pick & Place Landmarks on Tabletop (z = 0.12 is tabletop surface) ---
    Z_TOP = 0.12
    PICK_XY = Vector((-0.92, -0.26, Z_TOP))
    PLACE_XY = Vector((0.88, -0.18, Z_TOP))

    # Pick Zone subtle blue coaster
    add_cyl("PickCoaster", 0.23, 0.014, loc=(PICK_XY.x, PICK_XY.y, Z_TOP + 0.007), mat=m_silver, bevel=0.005)
    # Place Zone tactile green target mat + glowing accent ring
    add_cyl("PlaceMat", 0.30, 0.016, loc=(PLACE_XY.x, PLACE_XY.y, Z_TOP + 0.008), mat=m_green_t, bevel=0.006)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.012, location=(PLACE_XY.x, PLACE_XY.y, Z_TOP + 0.016))
    place_ring = bpy.context.active_object
    place_ring.name = "PlaceRing"
    smooth_shade(place_ring)
    place_ring.data.materials.append(m_ring)

    # Additional curated home props (non-blocking, warm designer silhouette)
    # Folded yellow linen stack on back-left
    add_box("FoldedLinen1", (0.44, 0.34, 0.065), loc=(-1.12, 0.44, Z_TOP + 0.032), rot=(0, 0, 0.14), mat=m_yellow, bevel=0.025)
    add_box("FoldedLinen2", (0.40, 0.31, 0.055), loc=(-1.10, 0.43, Z_TOP + 0.090), rot=(0, 0, 0.06), mat=m_white, bevel=0.022)
    # Minimalist blue ceramic bowl on back-right
    add_cyl("BlueBowl", 0.20, 0.14, loc=(1.15, 0.42, Z_TOP + 0.07), mat=m_blue, bevel=0.035)
    add_cyl("BowlInner", 0.16, 0.04, loc=(1.15, 0.42, Z_TOP + 0.135), mat=m_white, bevel=0.01)

    # --- Hero Object: Matte Red Ceramic Mug (will be picked up & carried along Flow Matching curve!) ---
    mug_root = bpy.data.objects.new("MugRoot", None)
    scn.collection.objects.link(mug_root)
    mug_root.location = Vector((PICK_XY.x, PICK_XY.y, Z_TOP + 0.014))

    mug_body = add_cyl("MugBody", 0.125, 0.25, loc=(0, 0, 0.125), mat=m_red, bevel=0.025)
    mug_body.parent = mug_root
    mug_rim = add_cyl("MugInner", 0.098, 0.02, loc=(0, 0, 0.245), mat=m_white, bevel=0.008)
    mug_rim.parent = mug_root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.019, location=(0.12, 0, 0.13), rotation=(math.pi / 2, 0, 0))
    mug_handle = bpy.context.active_object
    mug_handle.name = "MugHandle"
    smooth_shade(mug_handle)
    mug_handle.data.materials.append(m_red)
    mug_handle.parent = mug_root

    # --- Hero 6-DOF Articulated Robot Arm (mounted back-center on tabletop) ---
    BASE_POS = Vector((-0.02, 0.42, Z_TOP))
    L1 = 0.88   # Upper arm length
    L2 = 0.82   # Forearm length
    WRIST_DROP = 0.22  # Vertical drop from wrist pivot to gripper grasp center

    # Pedestal & Google Blue Turret Ring
    add_cyl("ArmPedestal", 0.27, 0.11, loc=(BASE_POS.x, BASE_POS.y, Z_TOP + 0.055), mat=m_silver, bevel=0.024)
    add_cyl("ArmBlueCollar", 0.22, 0.058, loc=(BASE_POS.x, BASE_POS.y, Z_TOP + 0.125), mat=m_blue, bevel=0.014)

    # Turret Pivot (rotates around Z by yaw)
    SHOULDER_Z = Z_TOP + 0.31
    turret = bpy.data.objects.new("ArmTurret", None)
    scn.collection.objects.link(turret)
    turret.location = Vector((BASE_POS.x, BASE_POS.y, SHOULDER_Z))

    turret_hub = add_cyl("TurretHub", 0.145, 0.15, loc=(0, 0, -0.10), mat=m_white, bevel=0.022)
    turret_hub.parent = turret
    # Google Red Shoulder Drum (axis along local Y)
    sh_drum = add_cyl("ShoulderDrum", 0.13, 0.27, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), mat=m_red, bevel=0.026)
    sh_drum.parent = turret
    sh_cap = add_cyl("ShoulderCap", 0.068, 0.30, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), mat=m_ink, bevel=0.012)
    sh_cap.parent = turret

    # Upper Arm Pivot (local X points along arm link! Rotates around local Y by -shoulder_pitch)
    upper = bpy.data.objects.new("ArmUpper", None)
    scn.collection.objects.link(upper)
    upper.parent = turret
    upper.location = Vector((0, 0, 0))

    u_bar = add_box("UpperBar", (L1, 0.155, 0.155), loc=(L1 / 2, 0, 0), mat=m_white, bevel=0.048)
    u_bar.parent = upper
    u_stripe = add_box("UpperStripe", (L1 * 0.56, 0.162, 0.042), loc=(L1 / 2, 0, 0), mat=m_blue, bevel=0.012)
    u_stripe.parent = upper

    # Elbow Pivot at (L1, 0, 0) in upper frame
    elbow = bpy.data.objects.new("ArmElbow", None)
    scn.collection.objects.link(elbow)
    elbow.parent = upper
    elbow.location = Vector((L1, 0, 0))

    # Google Yellow Elbow Drum
    el_drum = add_cyl("ElbowDrum", 0.115, 0.24, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), mat=m_yellow, bevel=0.024)
    el_drum.parent = elbow
    el_cap = add_cyl("ElbowCap", 0.056, 0.268, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), mat=m_ink, bevel=0.01)
    el_cap.parent = elbow

    f_bar = add_box("ForearmBar", (L2, 0.128, 0.128), loc=(L2 / 2, 0, 0), mat=m_white, bevel=0.040)
    f_bar.parent = elbow
    f_collar = add_box("ForearmAccent", (L2 * 0.42, 0.135, 0.032), loc=(L2 * 0.52, 0, 0), mat=m_ink, bevel=0.008)
    f_collar.parent = elbow

    # Wrist Assembly at (L2, 0, 0) — counter-rotated so gripper always points straight down!
    wrist = bpy.data.objects.new("ArmWrist", None)
    scn.collection.objects.link(wrist)
    wrist.parent = elbow
    wrist.location = Vector((L2, 0, 0))

    w_drum = add_cyl("WristDrum", 0.088, 0.18, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), mat=m_green, bevel=0.018)
    w_drum.parent = wrist
    w_neck = add_cyl("WristNeck", 0.068, 0.11, loc=(0, 0, -0.075), mat=m_silver, bevel=0.012)
    w_neck.parent = wrist
    palm = add_box("GripperPalm", (0.36, 0.095, 0.055), loc=(0, 0, -0.135), mat=m_ink, bevel=0.014)
    palm.parent = wrist

    # Parallel Gripper Fingers (flush-mounted onto black rail)
    finger_l = add_box("FingerL", (0.044, 0.064, 0.19), loc=(-0.11, 0, -0.21), mat=m_white, bevel=0.012)
    finger_l.parent = wrist
    pad_l = add_box("PadL", (0.016, 0.052, 0.095), loc=(0.022, 0, -0.04), mat=m_green, bevel=0.005)
    pad_l.parent = finger_l

    finger_r = add_box("FingerR", (0.044, 0.064, 0.19), loc=(0.11, 0, -0.21), mat=m_white, bevel=0.012)
    finger_r.parent = wrist
    pad_r = add_box("PadR", (0.016, 0.052, 0.095), loc=(-0.022, 0, -0.04), mat=m_green, bevel=0.005)
    pad_r.parent = finger_r

    # --- 3D Flow Matching Trajectory Spline (Arching from Pick A to Place B) ---
    P0 = Vector((PICK_XY.x, PICK_XY.y, Z_TOP + 0.18))
    P1 = Vector((PICK_XY.x + 0.15, PICK_XY.y - 0.12, Z_TOP + 1.05))
    P2 = Vector((PLACE_XY.x - 0.18, PLACE_XY.y - 0.10, Z_TOP + 1.02))
    P3 = Vector((PLACE_XY.x, PLACE_XY.y, Z_TOP + 0.18))

    curve_data = bpy.data.curves.new("FlowTrajectory", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 28
    curve_data.bevel_depth = 0.024
    curve_data.bevel_resolution = 8
    curve_data.use_fill_caps = True
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(1)
    bp0, bp1 = spline.bezier_points[0], spline.bezier_points[1]
    bp0.co = P0
    bp0.handle_left = P0 - Vector((0, 0, 0.2))
    bp0.handle_right = P1
    bp1.co = P3
    bp1.handle_left = P2
    bp1.handle_right = P3 - Vector((0, 0, 0.2))

    flow_obj = bpy.data.objects.new("FlowRibbon", curve_data)
    scn.collection.objects.link(flow_obj)
    flow_obj.data.materials.append(m_blue_lt)

    # Floating 3D Semantic Subtask Waypoint Beads along the Flow Matching curve
    beads = []
    bead_mats = [m_yellow, m_blue, m_yellow, m_green]
    for i, u in enumerate((0.18, 0.42, 0.68, 0.90)):
        pos = cubic_bezier(P0, P1, P2, P3, u) + Vector((0, 0, 0.07))
        b = add_sphere(f"Waypoint_{i}", 0.044, loc=pos, mat=bead_mats[i])
        beads.append((b, u))

    # --- Studio 3-Point Softbox Lighting (Crisp editorial look, zero dark shadows) ---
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
        direction = Vector(target) - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("KeySoftbox",  (-3.2, -3.4, 4.4), (0.0, 0.0, 0.4), energy=155, size=2.2, size_y=1.8, color="#fffbf5")
    add_area("FillSoftbox", (3.8, -2.0, 2.5),  (0.0, 0.0, 0.4), energy=55,  size=3.6, size_y=2.6, color="#eef5ff")
    add_area("RimSoftbox",  (0.6, 4.0, 3.0),   (0.0, 0.0, 0.5), energy=90,  size=3.2, size_y=1.4, color="#ffffff")

    # --- Camera (clean 3/4 designer product view; framed lower-left-center so top-left title & right callouts stay 100% clear) ---
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 48
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scn.collection.objects.link(cam_obj)
    scn.camera = cam_obj

    cam_target = Vector((0.26, 0.04, 0.68))

    # --- Keyframe Full 150-Frame Animation (5.0s @ 30fps) ---
    SHOULDER_BASE = Vector((BASE_POS.x, BASE_POS.y, SHOULDER_Z))
    HOME_TIP = Vector((-0.28, -0.05, Z_TOP + 0.96))
    PICK_TIP = Vector((PICK_XY.x, PICK_XY.y, Z_TOP + 0.18))
    PLACE_TIP = Vector((PLACE_XY.x, PLACE_XY.y, Z_TOP + 0.18))
    END_TIP = Vector((0.52, 0.05, Z_TOP + 0.92))

    for f in range(1, 151):
        scn.frame_set(f)
        t = (f - 1) / 149.0

        # Smooth subtle cinema camera push + gentle orbit
        ang = -0.18 + 0.26 * smootherstep(t)
        rad = 5.45 - 0.34 * smootherstep(t)
        cam_x = math.sin(ang) * rad + 0.28
        cam_y = -math.cos(ang) * rad
        cam_z = 2.48 - 0.14 * smootherstep(t)
        cam_obj.location = Vector((cam_x, cam_y, cam_z))
        cam_obj.rotation_euler = (cam_target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        cam_obj.keyframe_insert(data_path="location", frame=f)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)

        # Flow Matching trajectory ribbon grows smoothly across frames 8..68
        flow_prog = smootherstep((f - 8) / 60.0)
        curve_data.bevel_factor_end = max(0.001, flow_prog)
        curve_data.keyframe_insert(data_path="bevel_factor_end", frame=f)

        # Waypoint beads pop in sequentially as ribbon passes them
        for b, u in beads:
            pop = smootherstep((flow_prog - u + 0.08) / 0.12)
            pulse = 1.0 + 0.08 * math.sin(f * 0.18 + u * 10.0)
            s = max(0.001, pop * pulse)
            b.scale = (s, s, s)
            b.keyframe_insert(data_path="scale", frame=f)

        # Gripper tip trajectory + jaw opening + mug position
        if f <= 38:
            # Approach red mug
            u = smootherstep((f - 1) / 37.0)
            tip = HOME_TIP.lerp(PICK_TIP, u) + Vector((0, 0, 0.18 * math.sin(u * math.pi)))
            jaw = 0.145
            mug_pos = Vector((PICK_XY.x, PICK_XY.y, Z_TOP + 0.014))
        elif f <= 50:
            # Close gripper jaws firmly on mug
            u = smootherstep((f - 38) / 12.0)
            tip = PICK_TIP
            jaw = 0.145 - 0.022 * u
            mug_pos = Vector((PICK_XY.x, PICK_XY.y, Z_TOP + 0.014))
        elif f <= 114:
            # Carry mug smoothly along the exact 3D Flow Matching Bezier curve!
            u = smootherstep((f - 50) / 64.0)
            tip = cubic_bezier(P0, P1, P2, P3, u)
            jaw = 0.123
            mug_pos = Vector((tip.x, tip.y, tip.z - 0.166))
        elif f <= 126:
            # Release mug onto green target mat
            u = smootherstep((f - 114) / 12.0)
            tip = PLACE_TIP + Vector((0, 0, 0.05 * u))
            jaw = 0.123 + 0.028 * u
            mug_pos = Vector((PLACE_XY.x, PLACE_XY.y, Z_TOP + 0.016))
        else:
            # Retract gracefully to hero pose
            u = smootherstep((f - 126) / 24.0)
            tip = (PLACE_TIP + Vector((0, 0, 0.05))).lerp(END_TIP, u)
            jaw = 0.151
            mug_pos = Vector((PLACE_XY.x, PLACE_XY.y, Z_TOP + 0.016))

        # Solve analytical IK for wrist pivot (located WRIST_DROP above gripper tip)
        wrist_target = tip + Vector((0, 0, WRIST_DROP))
        yaw, sh_pitch, el_pitch = solve_2link_ik(wrist_target, SHOULDER_BASE, L1, L2)

        turret.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")
        upper.rotation_euler  = Euler((0.0, -sh_pitch, 0.0), "XYZ")
        elbow.rotation_euler  = Euler((0.0, -el_pitch, 0.0), "XYZ")
        # Counter-rotate wrist so palm stays strictly horizontal and jaws point straight down
        wrist.rotation_euler  = Euler((0.0, sh_pitch + el_pitch, 0.0), "XYZ")

        for obj in (turret, upper, elbow, wrist):
            obj.keyframe_insert(data_path="rotation_euler", frame=f)

        finger_l.location.x = -jaw
        finger_r.location.x = jaw
        finger_l.keyframe_insert(data_path="location", frame=f)
        finger_r.keyframe_insert(data_path="location", frame=f)

        mug_root.location = mug_pos
        mug_root.keyframe_insert(data_path="location", frame=f)

        # Target confirmation ring pulse when mug lands (frames 114..145)
        if f >= 114:
            rp = smootherstep((f - 114) / 18.0)
            rs = 1.0 + 0.14 * math.sin(rp * math.pi)
        else:
            rs = 1.0
        place_ring.scale = (rs, rs, 1.0)
        place_ring.keyframe_insert(data_path="scale", frame=f)

    return scn


def main():
    scn = build_scene()
    if PREVIEW:
        frames = [28, 82, 130]
        print(f"BLENDER PREVIEW  rendering {frames} -> {OUT_DIR}")
        for f in frames:
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("PREVIEW DONE")
    else:
        print(f"BLENDER FULL RENDER  1..150 -> {OUT_DIR}")
        for f in range(1, 151):
            scn.frame_set(f)
            scn.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
            if f % 25 == 0 or f == 150:
                print(f"  rendered {f}/150", flush=True)
        print("FULL RENDER DONE")


if __name__ == "__main__":
    main()
