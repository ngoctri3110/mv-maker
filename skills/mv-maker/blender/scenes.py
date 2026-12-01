"""Runs INSIDE Blender:  blender -b --factory-startup -noaudio -P scenes.py -- job.json

Builds one mv-maker 3D scene from the job, bakes the song's per-frame drivers (beat pulse, beat clock, energy) into
keyframes and renders PNG frames to job["out"]. Templates:
  stage   concert (platform, LED wall, moving spots in haze, crowd) / studio (cyclorama) / void (lights only),
          with a dancer: the built-in mannequin dancing on the beat, or the user's rigged model (.glb .gltf .fbx
          .blend) whose own animation loop is retimed to the song's beat clock
  text3d  extruded 3D title or the sung lyric lines, words flying in on their sung time, the sung word glowing
  vinyl   the cover on a record sleeve, the record sliding out and spinning
  city    night-city flight between buildings with lit windows, neon signs flashing on beats, haze
Only bpy / bmesh / mathutils / stdlib. Written for Blender 4.2-4.5 LTS; version-specific bits are guarded.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

JOB = json.loads(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8").read())
D = JOB["drivers"]                      # one dict per output frame: BEAT BAR BEATS DIST BASS MID HIGH LEVEL
N = len(D)
FPS = int(JOB["fps"])
OPT = JOB.get("opts") or {}
Q = JOB["quality"]
RNG = random.Random(int(OPT.get("seed", 0)))
REACT = float(OPT.get("react", 1.0))


def lin(c):
    h = c.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb)


C0, C1, C2 = (lin(c) for c in (JOB["colors"] + JOB["colors"][-1:] * 3)[:3])


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def try_set(obj, attr, val):
    try:
        setattr(obj, attr, val)
        return True
    except (AttributeError, TypeError, ValueError):
        return False


def drv(f, k):
    """Driver value at output frame f (1-based); audio drivers scaled by `react`."""
    v = D[min(max(f - 1, 0), N - 1)][k]
    return v * REACT if k in ("BEAT", "BAR", "BASS", "MID", "HIGH", "LEVEL", "VOX") else v


# ------------------------------------------------------------------------------------------------ scene setup
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = JOB["w"], JOB["h"], 100
    r.fps, sc.frame_start, sc.frame_end = FPS, 1, N
    r.film_transparent = bool(JOB.get("transparent"))
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if JOB.get("transparent") else "RGB"
    r.image_settings.color_depth = "8"
    r.filepath = os.path.join(JOB["out"], "f_")
    try_set(r, "use_persistent_data", True)
    if Q["engine"] == "cycles":
        r.engine = "CYCLES"
        sc.cycles.samples = int(Q["samples"])
        try_set(sc.cycles, "use_denoising", True)
        sc.cycles.device = "GPU" if cycles_gpu() != "CPU" else "CPU"
        try_set(sc.cycles, "max_bounces", 8)
    else:
        for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            if try_set(r, "engine", e):
                break
        ee = sc.eevee
        try_set(ee, "taa_render_samples", int(Q["samples"]))
        for a in ("use_gtao", "use_ssr", "use_soft_shadows"):        # Eevee legacy (3.x-4.1)
            try_set(ee, a, True)
        try_set(ee, "use_raytracing", bool(Q.get("raytrace")))       # Eevee Next (4.2+)
        try_set(ee, "use_shadows", True)
        try_set(ee, "volumetric_tile_size", "16" if Q["samples"] < 16 else "8")
        try_set(ee, "volumetric_end", 120.0)
        try_set(ee, "use_volumetric_shadows", bool(Q.get("raytrace")))
    r.use_motion_blur = bool(Q.get("motion_blur"))
    try_set(r, "motion_blur_shutter", 0.5)
    vs = sc.view_settings
    if not try_set(vs, "view_transform", "AgX"):
        try_set(vs, "view_transform", "Filmic")
    try_set(vs, "look", "AgX - Medium High Contrast") or try_set(vs, "look", "Medium High Contrast")
    if Q.get("glare"):
        glare(sc)
    return sc


def cycles_gpu():
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return "CPU"
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        if not try_set(prefs, "compute_device_type", t):
            continue
        try:
            prefs.get_devices()
        except Exception:  # noqa: BLE001
            continue
        devs = [d for d in prefs.devices if d.type == t]
        if devs:
            for d in prefs.devices:
                d.use = d.type == t
            print(f"[mv3d] cycles on {t}: {', '.join(d.name for d in devs)}")
            return t
    print("[mv3d] cycles on CPU")
    return "CPU"


def glare(sc):
    """Soft bloom on bright emissive parts (neon, lights) - compositor, guarded per Blender version."""
    try:
        sc.use_nodes = True
        tree = sc.node_tree
        if tree is None:
            return
        for n in list(tree.nodes):
            tree.nodes.remove(n)
        rl = tree.nodes.new("CompositorNodeRLayers")
        g = tree.nodes.new("CompositorNodeGlare")
        out = tree.nodes.new("CompositorNodeComposite")
        if not try_set(g, "glare_type", "BLOOM"):
            try_set(g, "glare_type", "FOG_GLOW")
        try_set(g, "quality", "MEDIUM")
        for name, val in (("threshold", 0.9), ("mix", -0.3), ("size", 8)):
            try_set(g, name, val)
        for name, val in (("Threshold", 0.9), ("Strength", 0.7), ("Size", 0.6)):
            s = g.inputs.get(name)
            if s is not None:
                try:
                    s.default_value = val
                except (TypeError, ValueError):
                    pass
        tree.links.new(rl.outputs["Image"], g.inputs["Image"])
        tree.links.new(g.outputs["Image"], out.inputs["Image"])
        if JOB.get("transparent") and "Alpha" in rl.outputs and "Alpha" in out.inputs:
            tree.links.new(rl.outputs["Alpha"], out.inputs["Alpha"])
    except Exception as e:  # noqa: BLE001 - compositor API differs between versions; glare is optional
        print(f"[mv3d] glare skipped: {e}")


def world(color, strength=1.0, haze=0.0, haze_color=(1, 1, 1)):
    w = bpy.data.worlds.new("mv_world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    if haze > 0 and Q.get("volumes", True):
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Density"].default_value = haze
        vol.inputs["Color"].default_value = (*haze_color, 1)
        try:
            vol.inputs["Anisotropy"].default_value = 0.45   # light beams read better forward-scattered
        except KeyError:
            pass
        out = nt.nodes.get("World Output")
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return w


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    e = link(bpy.data.objects.new(name, None))
    e.location = loc
    if parent:
        e.parent = parent
    return e


def mesh_obj(name, bm, mat=None, smooth_shade=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth_shade:
        for p in me.polygons:
            p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    if mat:
        ob.data.materials.append(mat)
    return ob


def box(name, size, loc=(0, 0, 0), mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = mesh_obj(name, bm, mat, smooth_shade=False)
    ob.location = loc
    return ob


def plane(name, w, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x + 0.5, lp.vert.co.y + 0.5)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * h, 0))
    ob = mesh_obj(name, bm, mat, smooth_shade=False)
    ob.location, ob.rotation_euler = loc, rot
    return ob


def capsule(name, r, length, mat, up=False, offset=0.0, seg=24):
    """Capsule hanging from its pivot (joint) at the origin: down -Z (limbs) or up +Z (spine, head)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    for v in bm.verts:
        if up and v.co.z > 0:
            v.co.z += length
        elif not up and v.co.z < 0:
            v.co.z -= length
        v.co.z += offset
    return mesh_obj(name, bm, mat)


# ------------------------------------------------------------------------------------------------ materials
def mat(name, color=(0.8, 0.8, 0.8), metallic=0.0, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emit is not None:
        sock = b.inputs.get("Emission Color") or b.inputs.get("Emission")
        sock.default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def bsdf(m):
    return m.node_tree.nodes.get("Principled BSDF")


def rim_glow(m, color, strength=6.0):
    """Fresnel-driven emission: a neon edge on any body."""
    nt = m.node_tree
    b = bsdf(m)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.5
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    mu.inputs[1].default_value = strength
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs[0], mu.inputs[0])
    (b.inputs.get("Emission Color") or b.inputs.get("Emission")).default_value = (*color, 1)
    nt.links.new(mu.outputs[0], b.inputs["Emission Strength"])
    return mu  # its inputs[1] can be keyframed (strength)


def image_mat(name, path, emit=0.0, rough=0.45):
    m = mat(name, rough=rough)
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    b = bsdf(m)
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    if emit:
        nt.links.new(tex.outputs["Color"], b.inputs.get("Emission Color") or b.inputs.get("Emission"))
        b.inputs["Emission Strength"].default_value = emit
    return m


# ------------------------------------------------------------------------------------------------ animation helpers
def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:   # slotted actions (Blender 5)
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out


def constant(idb):
    for fc in fcurves(idb):
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"


def bake(ob, fn, paths=("location", "rotation_euler"), step=1):
    """fn(f) sets the object's properties for frame f; keyframe them on every `step` frames."""
    for f in list(range(1, N + 1, step)) + ([N] if (N - 1) % step else []):
        fn(f)
        for p in paths:
            ob.keyframe_insert(p, frame=f)


def bake_socket(sock, fn, step=1):
    for f in list(range(1, N + 1, step)) + ([N] if (N - 1) % step else []):
        sock.default_value = fn(f)
        sock.keyframe_insert("default_value", frame=f)


def beat_phase(f):
    b = drv(f, "BEATS")
    return int(math.floor(b)), b - math.floor(b)


# ------------------------------------------------------------------------------------------------ camera
def camera(kind, target, dist, height, lens=40.0, dof=True):
    cd = bpy.data.cameras.new("mv_cam")
    cd.lens = lens
    cd.clip_end = 600
    cam = link(bpy.data.objects.new("mv_cam", cd))
    tgt = target if isinstance(target, bpy.types.Object) else empty("mv_cam_target", target)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.scene.camera = cam
    if dof and Q.get("dof"):
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = 2.2 if Q["samples"] >= 64 else 3.5
    t0 = tgt.location.copy()
    speed = float(OPT.get("camera_speed", 1.0))
    angles = [(0, 1.0, 0.0), (32, 0.72, -0.35), (-38, 0.9, 0.9), (8, 0.5, 0.15), (-12, 1.25, 1.6)]
    every = max(1, int(OPT.get("cut_every", 1)))

    def at(f):
        u = (f - 1) / max(N - 1, 1)
        ang, d, z = 0.0, dist, height
        if kind == "orbit":
            ang = (-25 + 50 * u) * speed
        elif kind == "push":
            d = dist * (1.15 - 0.35 * u * speed)
        elif kind == "pull":
            d = dist * (0.8 + 0.35 * u * speed)
        elif kind == "crane":
            z, d = height - 0.9 + 2.4 * u * speed, dist * (1.05 - 0.15 * u)
        elif kind == "beat-cut":   # virtual multi-cam: a new angle every bar (or `cut_every` bars), slow drift inside
            bar = int(math.floor(drv(f, "BEATS") / 4)) // every
            a = angles[(bar + int(OPT.get("seed", 0))) % len(angles)]
            ang, d, z = a[0] + 6 * u, dist * a[1], height + a[2]
        if kind == "handheld" or kind == "beat-cut":
            t = f / FPS
            ang += 1.2 * math.sin(t * 0.9) + 0.6 * math.sin(t * 2.3)
            z += 0.03 * math.sin(t * 1.7) + 0.02 * math.sin(t * 3.1)
        if kind != "static":
            z += 0.025 * drv(f, "BEAT")
        a = math.radians(ang)
        cam.location = (t0.x + math.sin(a) * d, t0.y - math.cos(a) * d, z)
    bake(cam, at, ("location",))
    if kind == "beat-cut":
        constant(cam)
    return cam, tgt


# ------------------------------------------------------------------------------------------------ dancer
def mannequin(root, look):
    """Jointed figure (~1.75 m): every joint an object, so poses are plain rotations - no rig, no assets."""
    body = {
        "chrome": lambda: mat("body", mix(C1, (1, 1, 1), 0.6), metallic=1.0, rough=0.16),
        "plastic": lambda: mat("body", C1, rough=0.35),
        "clay": lambda: mat("body", (0.62, 0.6, 0.58), rough=0.8),
        "silhouette": lambda: mat("body", (0.01, 0.01, 0.012), rough=0.6),
        "neon": lambda: mat("body", (0.02, 0.02, 0.03), metallic=0.4, rough=0.3),
        "toon": lambda: toon_mat("body", C1),
    }.get(look, None) or (lambda: mat("body", mix(C1, (1, 1, 1), 0.6), metallic=1.0, rough=0.16))
    m = body()
    glow = rim_glow(m, C2, 5.0 if look == "neon" else 1.2) if look in ("neon", "chrome", "plastic") else None
    J = {}
    pel = capsule("pelvis", 0.13, 0.0, m)
    pel.scale = (1.25, 0.8, 0.85)
    pelv = empty("pelvis_j", (0, 0, 1.0), root)
    pel.parent = pelv
    J["pelvis"] = pelv
    J["spine"] = sp = empty("spine_j", (0, 0, 0.05), pelv)
    t = capsule("torso", 0.15, 0.3, m, up=True)
    t.scale = (1.3, 0.78, 1.0)
    t.parent = sp
    J["head"] = hd = empty("head_j", (0, 0, 0.47), sp)
    capsule("neck", 0.05, 0.06, m, up=True).parent = hd
    hm = capsule("head", 0.115, 0.06, m, up=True, offset=0.1)
    hm.parent = hd
    for s, side in ((1, "L"), (-1, "R")):
        ua = J[f"uarm_{side}"] = empty(f"uarm_{side}", (0.23 * s, 0, 0.36), sp)
        capsule(f"uarm_m_{side}", 0.055, 0.27, m).parent = ua
        fa = J[f"farm_{side}"] = empty(f"farm_{side}", (0, 0, -0.27), ua)
        capsule(f"farm_m_{side}", 0.047, 0.24, m).parent = fa
        capsule(f"hand_{side}", 0.055, 0.03, m, offset=-0.3).parent = fa
        th = J[f"thigh_{side}"] = empty(f"thigh_{side}", (0.1 * s, 0, -0.04), pelv)
        capsule(f"thigh_m_{side}", 0.075, 0.42, m).parent = th
        sh = J[f"shin_{side}"] = empty(f"shin_{side}", (0, 0, -0.42), th)
        capsule(f"shin_m_{side}", 0.06, 0.42, m).parent = sh
        ft = box(f"foot_{side}", (0.1, 0.24, 0.07), (0, -0.06, -0.47), m)
        ft.parent = sh
    if look == "toon" and OPT.get("outline") is not False:
        bpy.context.view_layer.update()
        outline([o for o in root.children_recursive if o.type == "MESH"], float(OPT.get("outline_width", 0.013)))
    return J, glow


JOINTS = ["pelvis", "spine", "head", "uarm_L", "farm_L", "uarm_R", "farm_R", "thigh_L", "shin_L", "thigh_R", "shin_R"]


def pose_zero():
    p = {j: [0.0, 0.0, 0.0] for j in JOINTS}
    p.update(px=0.0, rz=0.0, knee=[0.0, 0.0], lift=[0.0, 0.0])
    return p


def move(name, b, ph, e, bar_ph):
    """One dance move at beat b + phase ph, energy e (0..1). Angles in degrees; +X rotation swings a hanging limb
    back, +Y swings it towards -X; the figure faces -Y (the camera)."""
    p = pose_zero()
    down = 0.5 + 0.5 * math.cos(2 * math.pi * ph)          # 1 on the beat
    amp = 0.45 + 0.55 * e
    k = (8 + 18 * e) * down
    p["knee"] = [k, k]
    p["spine"][0] = 3 * down * amp
    p["head"][0] = (6 + 8 * e) * down
    for s, side in ((1, "L"), (-1, "R")):
        p[f"uarm_{side}"] = [0.0, -s * 9, 0.0]
        p[f"farm_{side}"] = [-14.0, 0.0, 0.0]
    sw = math.sin(math.pi * (b + ph))                         # period: 2 beats
    if name == "idle":
        p["px"] = 0.03 * math.sin(math.pi * (b + ph) / 2)
        p["spine"][1] = 3 * math.sin(math.pi * (b + ph) / 2)
        p["knee"] = [k * 0.5, k * 0.5]
    elif name == "groove":
        p["uarm_L"][0], p["uarm_R"][0] = -32 * sw * amp, 32 * sw * amp
        p["farm_L"][0] = p["farm_R"][0] = -45
        p["spine"][2], p["pelvis"][2] = 9 * sw, -6 * sw
    elif name == "step":
        p["px"] = 0.07 * sw * amp
        side = b % 2
        lift = math.sin(math.pi * ph) * (0.6 + 0.4 * e)
        p["lift"][side] = lift
        p["uarm_L"][0], p["uarm_R"][0] = 18 * sw, -18 * sw
        p["farm_L"][0] = p["farm_R"][0] = -75
        p["spine"][1] = -4 * sw
    elif name == "clap":
        for s, side in ((1, "L"), (-1, "R")):
            p[f"uarm_{side}"] = [-62.0, s * (6 + 16 * down), 0.0]
            p[f"farm_{side}"] = [-55.0, 0.0, 0.0]
        p["spine"][0] = 6 * down
    elif name == "pump":
        p["uarm_R"] = [-10.0, 150 + 18 * down, 0.0]
        p["farm_R"] = [-25 * down, 0.0, 0.0]
        p["uarm_L"] = [8.0, -38.0, 0.0]
        p["farm_L"] = [-95.0, 0.0, 30.0]
        p["head"][0] = (10 + 10 * e) * down
    elif name == "wave":
        sway = 16 * sw
        for s, side in ((1, "L"), (-1, "R")):
            p[f"uarm_{side}"] = [-8.0, -s * 138 + sway, 0.0]
            p[f"farm_{side}"] = [-12.0, 0.0, 0.0]
        p["spine"][1], p["px"] = sway * 0.4, 0.05 * sw
    elif name == "spin":
        p["uarm_L"] = [-5.0, -70.0, 0.0]
        p["uarm_R"] = [-5.0, 70.0, 0.0]
        p["rz"] = 360 * smooth(0.0, 0.75, bar_ph)
    return p


def pose_mix(a, b, w):
    out = {}
    for k, v in a.items():
        out[k] = [x + (y - x) * w for x, y in zip(v, b[k])] if isinstance(v, list) else v + (b[k] - v) * w
    return out


def bar_energy():
    e = {}
    for f in range(1, N + 1):
        e.setdefault(int(math.floor(drv(f, "BEATS") / 4)), []).append(drv(f, "LEVEL"))
    return {k: sum(v) / len(v) for k, v in e.items()}


def pick_move(bar, e):
    r = random.Random(bar * 7919 + int(OPT.get("seed", 0)) * 104729)
    if e < 0.3:
        pool = ["idle", "idle", "step"]
    elif e < 0.65:
        pool = ["step", "groove", "clap", "groove"]
    else:
        pool = ["pump", "wave", "groove", "clap", "step"] + (["spin"] if r.random() < 0.25 else [])
    return r.choice(pool)


# ------------------------------------------------------------------------------------------------ toon look
def mix_rgb(nt, mode="MULTIPLY"):
    """-> (node, input A, input B, output) of a colour mix node (Blender 3.4+ ShaderNodeMix)."""
    n = nt.nodes.new("ShaderNodeMix")
    try_set(n, "data_type", "RGBA")
    try_set(n, "blend_type", mode)
    n.inputs[0].default_value = 1.0
    ins = [s for s in n.inputs if s.type == "RGBA"]
    out = [s for s in n.outputs if s.type == "RGBA"][0]
    return n, ins[0], ins[1], out


def toon_network(m, color=(0.8, 0.8, 0.8), color_from=None):
    """Cel shading: a lit and a shadow tone, a thin rim light, flat colours (emission). Eevee: Shader to RGB;
    Cycles has none -> Toon BSDF + flat ambient."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    L = nt.links
    shadow = mix((0.42, 0.4, 0.58), C0, 0.25)

    def feed(sock):
        if color_from is not None:
            L.new(color_from, sock)
        else:
            sock.default_value = (*color, 1)
    if Q["engine"] == "cycles":
        toon = nt.nodes.new("ShaderNodeBsdfToon")
        toon.inputs["Size"].default_value = 0.55
        toon.inputs["Smooth"].default_value = 0.04
        emi = nt.nodes.new("ShaderNodeEmission")
        emi.inputs["Strength"].default_value = 0.35
        add = nt.nodes.new("ShaderNodeAddShader")
        feed(toon.inputs["Color"])
        feed(emi.inputs["Color"])
        L.new(toon.outputs[0], add.inputs[0])
        L.new(emi.outputs[0], add.inputs[1])
        L.new(add.outputs[0], out.inputs["Surface"])
        return
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (*shadow, 1)
    ramp.color_ramp.elements[1].position = float(OPT.get("toon_threshold", 0.45))
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    lw = nt.nodes.new("ShaderNodeLayerWeight")                 # rim light on the silhouette
    lw.inputs["Blend"].default_value = 0.25
    rim = nt.nodes.new("ShaderNodeMath")
    rim.operation = "GREATER_THAN"
    rim.inputs[1].default_value = 0.82
    _, a, b, tone = mix_rgb(nt, "MULTIPLY")
    rn, ra, rb, lit = mix_rgb(nt, "ADD")
    rb.default_value = (0.35, 0.35, 0.35, 1)
    emi = nt.nodes.new("ShaderNodeEmission")
    L.new(dif.outputs[0], s2r.inputs[0])
    L.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], a)
    feed(b)
    L.new(tone, ra)
    L.new(lw.outputs["Facing"], rim.inputs[0])
    L.new(rim.outputs[0], rn.inputs[0])
    L.new(lit, emi.inputs["Color"])
    L.new(emi.outputs[0], out.inputs["Surface"])


def toon_mat(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    for n in list(m.node_tree.nodes):
        if n.type != "OUTPUT_MATERIAL":
            m.node_tree.nodes.remove(n)
    toon_network(m, color)
    return m


def toonify(m):
    """Turn a model's Principled material into cel shading, keeping its base colour / texture. Materials without a
    Principled BSDF (e.g. VRM MToon, already toon) stay as they are."""
    if m is None or not m.use_nodes:
        return False
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        return False
    bc = b.inputs["Base Color"]
    src = bc.links[0].from_socket if bc.is_linked else None
    toon_network(m, tuple(bc.default_value[:3]), src)
    return True


_OUTLINE = []


def outline_mat():
    if _OUTLINE:
        return _OUTLINE[0]
    m = bpy.data.materials.new("mv_outline")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes[0]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    ink = nt.nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = (*mix((0.01, 0.01, 0.015), C0, 0.3), 1)
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])       # inverted hull: only the far side shows
    nt.links.new(ink.outputs[0], mx.inputs[1])
    nt.links.new(clear.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try_set(m, "use_backface_culling", True)
    try_set(m, "blend_method", "HASHED")
    try_set(m, "surface_render_method", "DITHERED")
    try_set(m, "shadow_method", "NONE")
    _OUTLINE.append(m)
    return m


def outline(objs, width=0.007):
    """Black ink line around the silhouette (inverted hull: a flipped, slightly larger shell)."""
    m = outline_mat()
    for ob in objs:
        if ob.type != "MESH" or not ob.data.polygons or any(md.name == "mv_outline" for md in ob.modifiers):
            continue
        sc = max(ob.matrix_world.to_scale())
        md = ob.modifiers.new("mv_outline", "SOLIDIFY")
        md.thickness = -width / max(sc, 1e-6)
        md.use_flip_normals = True
        md.use_rim = False
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        md.material_offset = len(ob.data.materials) or 1
        if not ob.data.materials:
            ob.data.materials.append(None)
        ob.data.materials.append(m)


# ------------------------------------------------------------------------------------------------ face: lip-sync + blinks
MOUTH = [["fcl_mth_a", "a", "aa", "vrc.v_aa", "viseme_aa", "mouth_a", "mth_a"],
         ["fcl_mth_o", "o", "oh", "vrc.v_oh", "viseme_o", "mouth_o", "mth_o"],
         ["fcl_mth_e", "e", "ee", "vrc.v_e", "viseme_e", "mouth_e", "mth_e"],
         ["fcl_mth_i", "i", "ih", "vrc.v_ih", "viseme_i", "mouth_i", "mth_i"],
         ["fcl_mth_u", "u", "ou", "vrc.v_ou", "viseme_u", "mouth_u", "mth_u"]]
OPEN = ["jawopen", "mouthopen", "mouth_open", "mouth open", "fcl_mth_open", "open"]
BLINK = ["fcl_eye_close", "blink", "eyesclosed", "eyes_closed", "vrc.blink", "eye_close", "eyeclose", "close"]
BLINK_LR = [("eyeblinkleft", "eyeblinkright"), ("blink_l", "blink_r"), ("fcl_eye_close_l", "fcl_eye_close_r"),
            ("eyeblink_l", "eyeblink_r"), ("blinkleft", "blinkright")]


def mouth_open(f):
    """How far the mouth opens: the vocal energy, gated by the sung words (lyrics timing) when there are lyrics."""
    return min(1.0, 1.6 * drv(f, "VOX")) * (0.15 + 0.85 * drv(f, "SING"))


def blink_curve():
    """Natural blinks: every 2-5 s, ~0.15 s closed-and-open; a double blink now and then."""
    r = random.Random(int(OPT.get("seed", 0)) + 77)
    times, t = [], r.uniform(0.6, 2.0)
    end = N / FPS
    while t < end:
        times.append(t)
        if r.random() < 0.15:
            times.append(t + 0.3)
        t += r.uniform(2.2, 5.0)

    def val(f):
        tt = (f - 1) / FPS
        return max([max(0.0, 1 - abs(tt - b - 0.07) / 0.08) for b in times] + [0.0])
    return val


def face_anim(meshes):
    """Lip-sync + blinks on shape keys (VRoid / VRM, ARKit, Ready Player Me, VRChat names). Returns what it drove."""
    if OPT.get("lipsync") is False:
        return []
    keys = {}
    for o in meshes:
        sk = o.data.shape_keys if o.type == "MESH" and o.data.shape_keys else None
        for kb in (sk.key_blocks[1:] if sk else []):
            keys.setdefault(kb.name.lower(), []).append(kb)
    vowels = [v for v in (next((keys[n] for n in cands if n in keys), None) for cands in MOUTH) if v]
    vowels = vowels or [keys[n] for n in OPEN if n in keys][:1]
    blink = next(([*keys[n]] for n in BLINK if n in keys), None)
    if blink is None:
        pair = next((p for p in BLINK_LR if p[0] in keys and p[1] in keys), None)
        blink = keys[pair[0]] + keys[pair[1]] if pair else []
    done = []
    if vowels:
        r = random.Random(int(OPT.get("seed", 0)))
        order = [r.randrange(len(vowels)) for _ in range(4096)]
        for f in range(1, N + 1):
            m = mouth_open(f)
            pick = order[int(drv(f, "WORD")) % 4096] if len(vowels) > 1 else 0
            for i, kbs in enumerate(vowels):
                for kb in kbs:
                    kb.value = m * (1.0 if i == pick else 0.0) * float(OPT.get("mouth", 1.0))
                    kb.keyframe_insert("value", frame=f)
        done.append(f"lip-sync on {len(vowels)} mouth shape(s)")
    if blink:
        bv = blink_curve()
        for f in range(1, N + 1):
            for kb in blink:
                kb.value = bv(f)
                kb.keyframe_insert("value", frame=f)
        done.append("blinks")
    return done


# ------------------------------------------------------------------------------------------------ dance on any humanoid rig
HUMAN = {
    "pelvis": ["hips", "pelvis", "jbipchips", "hip"],
    "spine": ["spine", "jbipcspine", "spine01", "spine1"],
    "head": ["head", "jbipchead"],
    "uarm_L": ["leftupperarm", "upperarml", "leftarm", "jbiplupperarm", "lupperarm", "upperarmleft", "larm"],
    "farm_L": ["leftlowerarm", "lowerarml", "leftforearm", "forearml", "jbipllowerarm", "lforearm", "llowerarm"],
    "thigh_L": ["leftupperleg", "upperlegl", "leftupleg", "thighl", "jbiplupperleg", "lthigh", "lupperleg"],
    "shin_L": ["leftlowerleg", "lowerlegl", "leftleg", "shinl", "calfl", "jbipllowerleg", "lcalf", "llowerleg"],
}
HUMAN.update({
    "uarm_R": ["rightupperarm", "upperarmr", "rightarm", "jbiprupperarm", "rupperarm", "upperarmright", "rarm"],
    "farm_R": ["rightlowerarm", "lowerarmr", "rightforearm", "forearmr", "jbiprlowerarm", "rforearm", "rlowerarm"],
    "thigh_R": ["rightupperleg", "upperlegr", "rightupleg", "thighr", "jbiprupperleg", "rthigh", "rupperleg"],
    "shin_R": ["rightlowerleg", "lowerlegr", "rightleg", "shinr", "calfr", "jbiprlowerleg", "rcalf", "rlowerleg"],
})
VRM_KEYS = {"pelvis": "hips", "spine": "spine", "head": "head", "uarm_L": "left_upper_arm", "farm_L": "left_lower_arm",
            "uarm_R": "right_upper_arm", "farm_R": "right_lower_arm", "thigh_L": "left_upper_leg",
            "shin_L": "left_lower_leg", "thigh_R": "right_upper_leg", "shin_R": "right_lower_leg"}
PARENT = {"spine": "pelvis", "head": "spine", "uarm_L": "spine", "farm_L": "uarm_L", "uarm_R": "spine",
          "farm_R": "uarm_R", "thigh_L": "pelvis", "shin_L": "thigh_L", "thigh_R": "pelvis", "shin_R": "thigh_R"}


def _norm(n):
    n = n.lower()
    if ":" in n:
        n = n.split(":")[-1]          # mixamorig:LeftArm, mixamorig5:LeftArm
    return "".join(ch for ch in n if ch.isalnum())


def bone_map(arm):
    """Joint -> bone name: the VRM humanoid table when the add-on knows the rig, else common naming schemes
    (VRM / VRoid J_Bip, Mixamo, Rigify / Blender metarig, Unreal / CC, Unity-style)."""
    out = {}
    try:   # VRM 1.0 / 0.x humanoid from the VRM Add-on
        ext = arm.data.vrm_addon_extension
        hb = ext.vrm1.humanoid.human_bones
        for j, k in VRM_KEYS.items():
            n = getattr(hb, k).node.bone_name
            if n:
                out[j] = n
        if len(out) < 5:
            camel = {k: "".join(w.capitalize() if i else w for i, w in enumerate(k.split("_"))) for k in VRM_KEYS.values()}
            for h in ext.vrm0.humanoid.human_bones:
                j = next((jj for jj, k in VRM_KEYS.items() if camel[k] == h.bone), None)
                if j and h.node.bone_name:
                    out[j] = h.node.bone_name
    except AttributeError:
        pass
    names = {_norm(b.name): b.name for b in arm.data.bones}
    for j, cands in HUMAN.items():
        if j in out:
            continue
        hit = next((names[c] for c in cands if c in names), None)
        if hit is None:   # suffix match: "Character1_LeftUpLeg", "CC_Base_L_Upperarm"...
            hit = next((nm for c in cands if len(c) > 4 for k, nm in names.items() if k.endswith(c)), None)
        if hit:
            out[j] = hit
    return out


def dance_pose(f, energy, legs):
    """Pose of the dance at frame f (degrees per joint, see move()) and how far the hips drop to keep feet planted."""
    beats = drv(f, "BEATS")
    b, ph = beat_phase(f)
    bar = int(math.floor(beats / 4))
    bar_ph = beats / 4 - bar
    e = min(1.0, energy.get(bar, 0.5) * 1.1)
    cur = move(OPT.get("move") or pick_move(bar, e), b, ph, e, bar_ph)
    into = beats - bar * 4
    if into < 0.5 and not OPT.get("move"):   # blend from the previous bar's move over half a beat
        pe = min(1.0, energy.get(bar - 1, e) * 1.1)
        prev = move(pick_move(bar - 1, pe), b, ph, pe, 1.0)
        cur = pose_mix(prev, cur, smooth(0, 0.5, into))
    planted = []
    for i, side in enumerate(("L", "R")):
        k = cur["knee"][i]
        lift = cur["lift"][i]
        cur[f"thigh_{side}"][0] += -(k + 55 * lift)
        cur[f"shin_{side}"][0] += 2 * k + 80 * lift
        if lift < 0.05:
            planted.append(math.radians(k))
    kp = max(planted) if planted else 0.0
    return cur, legs * (1 - math.cos(kp))


def dance(J, glow, legs=0.84):
    energy = bar_energy()
    base_z = J["pelvis"].location.z
    root = J["pelvis"].parent
    for f in range(1, N + 1):
        cur, drop = dance_pose(f, energy, legs)
        J["pelvis"].location = (cur["px"], 0.0, base_z - drop)
        root.rotation_euler = (0, 0, math.radians(cur["rz"]))
        for j in JOINTS:
            J[j].rotation_euler = tuple(math.radians(a) for a in cur[j])
        J["pelvis"].keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
        for j in JOINTS:
            J[j].keyframe_insert("rotation_euler", frame=f)
    if glow is not None:
        s0 = glow.inputs[1].default_value
        bake_socket(glow.inputs[1], lambda f: s0 * (0.6 + 0.8 * drv(f, "BEAT") + 0.4 * drv(f, "LEVEL")))


def rest_frames(arm, root, m):
    rel = root.matrix_world.inverted() @ arm.matrix_world
    R = rel.to_3x3().normalized()
    rest = {j: (R @ arm.data.bones[b].matrix_local.to_3x3()).normalized() for j, b in m.items()}
    heads = {j: rel @ arm.data.bones[b].head_local for j, b in m.items()}
    return rel, rest, heads


def dance_rig(arm, root, facing):
    """The mannequin's dance on a humanoid armature: each joint's rotation is rebuilt in the rig's own bone frames,
    T- or A-pose arms are first brought down, the hips drop so the planted foot stays on the floor."""
    m = bone_map(arm)
    if not all(j in m for j in ("pelvis", "uarm_L", "uarm_R", "thigh_L", "thigh_R")):
        return False
    bpy.context.view_layer.update()
    rel, rest, heads = rest_frames(arm, root, m)
    if OPT.get("face") is None and heads["uarm_L"].x < heads["uarm_R"].x:   # faces away from the camera: turn it
        facing.rotation_euler.z += math.pi
        bpy.context.view_layer.update()
        rel, rest, heads = rest_frames(arm, root, m)
    from mathutils import Euler, Matrix
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    fix = {"pelvis": Matrix.Identity(3)}
    for j in m:
        if j != "pelvis":
            d = (rest[j] @ Vector((0, 1, 0))).normalized()
            fix[j] = d.rotation_difference(up if j in ("spine", "head") else down).to_matrix()
    scale = rel.to_scale().x
    legs = 0.0
    for side in ("L", "R"):
        if f"shin_{side}" in m:
            legs = max(legs, (arm.data.bones[m[f"thigh_{side}"]].length + arm.data.bones[m[f"shin_{side}"]].length) * scale)
    legs = legs or 0.84
    pbs = {j: arm.pose.bones[b] for j, b in m.items()}
    for pb in pbs.values():
        pb.rotation_mode = "QUATERNION"
    hips = pbs["pelvis"]
    hips_inv = rest["pelvis"].inverted()

    def mapped_parent(j):
        p = PARENT.get(j)
        while p and p not in m:
            p = PARENT.get(p)
        return p
    energy = bar_energy()
    order = ["pelvis", "spine", "head", "uarm_L", "farm_L", "uarm_R", "farm_R", "thigh_L", "shin_L", "thigh_R", "shin_R"]
    for f in range(1, N + 1):
        cur, drop = dance_pose(f, energy, legs)
        A = {}
        for j in order:
            rot = Euler(tuple(math.radians(a) for a in cur[j]), "XYZ").to_matrix()
            p = PARENT.get(j)
            A[j] = (A[p] @ rot) if p else rot
        for j in order:
            if j not in m:
                continue
            C = A[j] @ fix[j]
            p = mapped_parent(j)
            Cp = (A[p] @ fix[p]) if p else Matrix.Identity(3)
            local = rest[j].inverted() @ (Cp.inverted() @ C) @ rest[j]
            pbs[j].rotation_quaternion = local.to_quaternion()
            pbs[j].keyframe_insert("rotation_quaternion", frame=f)
        hips.location = hips_inv @ Vector((cur["px"], 0.0, -drop)) / max(scale, 1e-6)
        hips.keyframe_insert("location", frame=f)
        root.rotation_euler = (0, 0, math.radians(cur["rz"]))
        root.keyframe_insert("rotation_euler", frame=f)
    print(f"[mv3d] procedural dance on the rig ({len(m)} humanoid bones mapped)")
    return True


# ------------------------------------------------------------------------------------------------ chibi (built-in cartoon)
SKIN = {"light": "#f6d7c3", "warm": "#eebb99", "tan": "#c98e66", "deep": "#8d5a3b"}


def hexcol(v, default):
    v = str(v or default)
    if v in SKIN:
        v = SKIN[v]
    return lin(v) if v.startswith("#") else lin(default)


def chibi(root):
    """Cartoon character (~1.25 m, big head, big eyes), cel-shaded with ink lines; same joints as the mannequin so it
    dances the same way. Colours: skin, hair, outfit (top / bottom) - default from the palette."""
    skin = toon_mat("skin", hexcol(OPT.get("skin"), "#f3c8ad"))
    hair = toon_mat("hair", hexcol(OPT.get("hair"), "#2b2233") if OPT.get("hair") else mix(C2, (0.02, 0.02, 0.03), 0.35))
    top = toon_mat("top", hexcol(OPT.get("top"), "#ffffff") if OPT.get("top") else C1)
    bottom = toon_mat("bottom", hexcol(OPT.get("bottom"), "#222233") if OPT.get("bottom") else mix(C0, (0.1, 0.1, 0.16), 0.5))
    shoe = toon_mat("shoe", (0.92, 0.92, 0.95))
    ink = mat("ink", (0, 0, 0), emit=(0.02, 0.015, 0.03), strength=1.0, rough=1)
    shine = mat("shine", (1, 1, 1), emit=(1, 1, 1), strength=3.0)
    blush = mat("blush", (0, 0, 0), emit=(1.0, 0.45, 0.5), strength=0.9)
    mouth_m = mat("mouth", (0, 0, 0), emit=(0.35, 0.05, 0.08), strength=1.0)
    J, parts, face = {}, [], {}
    pelv = J["pelvis"] = empty("pelvis_j", (0, 0, 0.56), root)
    p = capsule("hips_m", 0.12, 0.0, bottom)
    p.scale = (1.15, 0.85, 0.75)
    p.parent = pelv
    parts.append(p)
    sp = J["spine"] = empty("spine_j", (0, 0, 0.03), pelv)
    t = capsule("torso_m", 0.13, 0.17, top, up=True)
    t.scale = (1.15, 0.85, 1.0)
    t.parent = sp
    parts.append(t)
    hd = J["head"] = empty("head_j", (0, 0, 0.32), sp)
    neck = capsule("neck_m", 0.045, 0.04, skin, up=True)
    neck.parent = hd
    hr = 0.3
    head = capsule("head_m", hr, 0.0, skin, offset=0.27, seg=40)
    head.scale = (1.0, 0.95, 0.94)
    head.parent = hd
    parts += [neck, head]
    hz = 0.27                                   # head centre above the neck joint
    # hair: a cap that leaves the face open, a fringe of soft spikes, optional bun / long hair
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=hr * 1.07)
    gone = [v for v in bm.verts if v.co.y < -hr * 0.3 and v.co.z < hr * 0.38 and abs(v.co.x) < hr * 0.82]
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    capm = mesh_obj("hair_cap", bm, hair)
    capm.location = (0, 0.015, hz + 0.02)
    capm.parent = hd
    parts.append(capm)
    for i in range(9):                          # fringe: soft locks falling over the forehead, fanned round the head
        a = (i - 4) * 0.3
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.085, radius2=0.004, depth=0.26)
        sp_ = mesh_obj(f"fringe{i}", bm, hair)
        sp_.location = (math.sin(a) * hr * 0.9, -math.cos(a) * hr * 0.9 + 0.03, hz + hr * 0.5)
        sp_.rotation_euler = (math.radians(152 - 6 * abs(i - 4)), 0, a)
        sp_.parent = hd
        parts.append(sp_)
    style = OPT.get("hair_style", "short")
    if style == "bun":
        bun = capsule("bun", 0.12, 0.0, hair)
        bun.location = (0, 0.12, hz + hr * 1.05)
        bun.parent = hd
        parts.append(bun)
    elif style == "long":
        back = capsule("long_hair", 0.2, 0.32, hair)
        back.scale = (1.35, 0.6, 1.0)
        back.location = (0, 0.14, hz + 0.05)
        back.parent = hd
        parts.append(back)
    # face: big eyes with highlights, blush, a mouth that opens with the singing

    def surf(x, z):   # front of the head surface at (x, z) from its centre
        return -math.sqrt(max(hr * hr - x * x - z * z, 0.0)) * 0.95
    for s, side in ((1, "L"), (-1, "R")):
        ex = empty(f"eye_{side}", (s * 0.105, surf(0.105, 0.0) + 0.012, hz), hd)
        eye = capsule(f"eye_m_{side}", 0.052, 0.0, ink)
        eye.scale = (0.8, 0.45, 1.25)
        eye.parent = ex
        hl = capsule(f"eye_hl_{side}", 0.017, 0.0, shine)
        hl.location = (s * -0.012, -0.02, 0.03)
        hl.parent = ex
        bl = capsule(f"blush_{side}", 0.04, 0.0, blush)
        bl.scale = (1.2, 0.3, 0.55)
        bl.location = (s * 0.165, surf(0.165, -0.075) + 0.004, hz - 0.075)
        bl.parent = hd
        face[f"eye_{side}"] = ex
        parts += [eye]
    mo = empty("mouth", (0, surf(0.0, -0.115) + 0.006, hz - 0.115), hd)
    mm = capsule("mouth_m", 0.035, 0.0, mouth_m)
    mm.scale = (1.0, 0.35, 0.5)
    mm.parent = mo
    face["mouth"] = mo
    for s, side in ((1, "L"), (-1, "R")):
        ua = J[f"uarm_{side}"] = empty(f"uarm_{side}", (0.17 * s, 0, 0.19), sp)
        u = capsule(f"uarm_m_{side}", 0.045, 0.15, top)
        u.parent = ua
        fa = J[f"farm_{side}"] = empty(f"farm_{side}", (0, 0, -0.15), ua)
        fm = capsule(f"farm_m_{side}", 0.038, 0.13, skin)
        fm.parent = fa
        hand = capsule(f"hand_{side}", 0.05, 0.0, skin, offset=-0.17)
        hand.parent = fa
        th = J[f"thigh_{side}"] = empty(f"thigh_{side}", (0.075 * s, 0, -0.03), pelv)
        tm = capsule(f"thigh_m_{side}", 0.06, 0.24, bottom)
        tm.parent = th
        sh = J[f"shin_{side}"] = empty(f"shin_{side}", (0, 0, -0.24), th)
        smm = capsule(f"shin_m_{side}", 0.05, 0.23, bottom)
        smm.parent = sh
        ft = capsule(f"shoe_{side}", 0.06, 0.0, shoe, offset=-0.255)
        ft.scale = (0.95, 1.55, 0.7)
        ft.location = (0, -0.035, 0)
        ft.parent = sh
        parts += [u, fm, hand, tm, smm, ft]
    if OPT.get("outline", True) is not False:
        bpy.context.view_layer.update()
        outline(parts, float(OPT.get("outline_width", 0.011)))
    return J, face


def chibi_face(face):
    """Mouth opens with the singing (and a little on beats when nobody sings); eyes blink; eyes squint on drops."""
    bv = blink_curve()
    for f in range(1, N + 1):
        m = mouth_open(f)
        face["mouth"].scale = (1.0 + 0.25 * m, 1.0, 0.35 + 2.6 * m)
        face["mouth"].keyframe_insert("scale", frame=f)
        b = bv(f)
        for side in ("L", "R"):
            face[f"eye_{side}"].scale = (1.0, 1.0, max(0.08, 1 - b))
            face[f"eye_{side}"].keyframe_insert("scale", frame=f)


def import_model(path):
    ext = path.lower().rsplit(".", 1)[-1]
    before = set(bpy.data.objects)
    if ext in ("glb", "gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == "fbx":
        bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=True)
    elif ext == "vrm":
        if not JOB.get("addons"):
            raise SystemExit("[mv3d] a .vrm character needs the VRM Add-on (mv doctor --install vrm)")
        import addon_utils
        sys.path.insert(0, JOB["addons"])
        addon_utils.enable("io_scene_vrm", default_set=True)
        bpy.ops.import_scene.vrm(filepath=path)
    elif ext == "blend":
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            if o is not None and o.type != "CAMERA" and o.type != "LIGHT":
                link(o)
    else:
        raise SystemExit(f"[mv3d] character format .{ext} not supported (glb, gltf, fbx, blend, vrm)")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o)
    return [o for o in new if o.name in bpy.data.objects]


def user_character(path, root):
    """Import the user's model, stand it on the floor at `height`, facing the camera; dance: its own animation
    retimed to the beat clock, or (no animation / dance: procedural) the mannequin's dance on its humanoid bones;
    look: toon / anime = cel shading + ink lines; lip-sync and blinks on its face shape keys."""
    facing = empty("facing", (0, 0, 0), root)
    facing.rotation_euler.z = math.radians(float(OPT.get("face") or 0))
    objs = import_model(path)

    def shown(o):  # importer helpers (glTF bone-shape icosphere, hidden collections) must not count
        return (not o.hide_render and o.visible_get() and
                not any(c.name.startswith("glTF_not_exported") or c.hide_render for c in o.users_collection))
    meshes = [o for o in objs if o.type == "MESH" and shown(o)]
    if not meshes:
        raise SystemExit(f"[mv3d] no mesh in {path}")
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    sc = float(OPT.get("height", 1.75)) / max(hi.z - lo.z, 1e-6)
    holder = empty("model", (0, 0, 0), facing)
    for o in objs:
        if o.parent is None or o.parent not in objs:
            o.parent = holder
    holder.scale = (sc, sc, sc)
    holder.location = (-(lo.x + hi.x) / 2 * sc, -(lo.y + hi.y) / 2 * sc, -lo.z * sc)
    bpy.context.view_layer.update()
    arms = [o for o in objs if o.type == "ARMATURE"]
    anim = next((o for o in arms if o.animation_data and o.animation_data.action), None)
    mode = str(OPT.get("dance", "auto"))
    danced = False
    if anim is not None and mode not in ("procedural", "none"):
        retime(anim)
        danced = True
    elif arms and mode != "none":
        arm = max(arms, key=lambda a: len(a.data.bones))
        if arm.animation_data:
            arm.animation_data.action = None          # the procedural dance replaces the clip
        danced = dance_rig(arm, root, facing)
    if not danced:   # a static model (or no humanoid bones found): breathe and bob with the beat
        base = root.location.copy()

        def at(f):
            b, ph = beat_phase(f)
            root.location = base + Vector((0, 0, 0.025 * (0.5 + 0.5 * math.cos(2 * math.pi * ph)) * drv(f, "LEVEL")))
            root.rotation_euler = (0, 0, math.radians(6 * math.sin(math.pi * (b + ph) / 2)))
        bake(root, at)
        print("[mv3d] no animation and no humanoid rig: beat bob only")
    look = str(OPT.get("look", "original"))
    if look in ("toon", "anime"):
        n = sum(toonify(sl.material) for o in meshes for sl in o.material_slots)
        print(f"[mv3d] toon look on {n} material(s)")
    if (look in ("toon", "anime") and OPT.get("outline") is not False) or OPT.get("outline"):
        outline(meshes, float(OPT.get("outline_width", 0.01)))
    did = face_anim(meshes)
    if did:
        print("[mv3d] " + ", ".join(did))


def retime(arm):
    """Loop the model's own animation locked to the song's beat clock: n beats per loop (power of two nearest to
    the clip length at the song tempo, or opts.beats_per_loop), each loop starting on a downbeat."""
    act = arm.animation_data.action
    a0, a1 = act.frame_range
    src = [(fc.data_path, fc.array_index, fc) for fc in fcurves(arm)]
    length = (a1 - a0) / FPS
    bi = float(JOB.get("beat_interval") or 0.5)
    n = int(OPT.get("beats_per_loop") or max(1, 2 ** round(math.log2(max(length / bi, 1)))))
    b0 = 4 * math.floor(drv(1, "BEATS") / 4)
    print(f"[mv3d] animation {length:.2f}s retimed to {n} beats per loop ({n * bi:.2f}s at the song tempo)")
    vals = {}
    for f in range(1, N + 1):
        a = a0 + (((drv(f, "BEATS") - b0) % n) / n) * (a1 - a0)
        for dp, ix, fc in src:
            vals.setdefault((dp, ix), []).extend((float(f), fc.evaluate(a)))
    new = bpy.data.actions.new("mv_retimed")
    arm.animation_data.action = new
    for (dp, ix), co in vals.items():
        try:
            fc = new.fcurves.new(dp, index=ix)
        except AttributeError:   # Blender 5: slotted actions
            fc = new.fcurve_ensure_for_datablock(arm, dp, index=ix)
        fc.keyframe_points.add(len(co) // 2)
        fc.keyframe_points.foreach_set("co", co)
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.update()


# ------------------------------------------------------------------------------------------------ lights
def spot(name, loc, color, energy, size_deg=24, blend=0.35, target=None):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.color, ld.energy, ld.spot_size, ld.spot_blend = color, energy, math.radians(size_deg), blend
    try_set(ld, "shadow_soft_size", 0.05)
    try_set(ld, "volume_factor", 2.0)
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    if target is not None:
        c = ob.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    return ob


def area(name, loc, color, energy, size=3.0, target=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.color, ld.energy, ld.size = color, energy, size
    try_set(ld, "volume_factor", 0.15)   # soft fill: barely lights the haze, so the spot beams stand out
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    if target is not None:
        c = ob.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    return ob


def pulse_light(ob, base, beat=1.0, level=0.6, floor=0.3, step=1):
    ld = ob.data

    def at(f):
        ld.energy = base * (floor + level * drv(f, "LEVEL") + beat * drv(f, "BEAT"))
    for f in list(range(1, N + 1, step)) + ([N] if (N - 1) % step else []):
        at(f)
        ld.keyframe_insert("energy", frame=f)


# ------------------------------------------------------------------------------------------------ templates
def scene_stage():
    setn = OPT.get("set", "concert")
    ch = OPT.get("character", "mannequin")
    lift = 1.0 if setn == "concert" else 0.0
    root = empty("dancer", (0, 0, lift))
    if ch and ch != "none":
        if ch == "mannequin":
            J, glow = mannequin(root, OPT.get("look", "chrome"))
            dance(J, glow)
        elif ch == "chibi":
            J, face = chibi(root)
            dance(J, None, legs=0.47)
            chibi_face(face)
        else:
            user_character(ch, root)
    k = 0.64 if ch == "chibi" else float(OPT.get("height", 1.75)) / 1.75
    tgt = empty("look_at", (0, 0, lift + 1.05 * k))
    if setn == "concert":
        world(mix(C0, (0, 0, 0), 0.5), 0.6, haze=0.035 if Q["samples"] >= 32 else 0.02, haze_color=(1, 1, 1))
        floor = mat("floor", (0.01, 0.01, 0.012), rough=0.18)
        plane("floor", 80, 80, mat=floor)
        stage_m = mat("stage", (0.015, 0.015, 0.02), rough=0.12)
        box("platform", (9, 4.5, lift), (0, 0.6, lift / 2), stage_m)
        edge = mat("edge", (0, 0, 0), emit=C1, strength=6)
        box("edge", (9, 0.04, 0.05), (0, 0.6 - 2.25, lift), edge)
        bake_socket(bsdf(edge).inputs["Emission Strength"], lambda f: 2 + 9 * drv(f, "BEAT") + 3 * drv(f, "LEVEL"))
        cover = OPT.get("cover")
        if cover:
            wall = image_mat("wall", cover, emit=2.5)
            bake_socket(bsdf(wall).inputs["Emission Strength"], lambda f: 1.2 + 2.5 * drv(f, "BEAT") + 1.0 * drv(f, "LEVEL"))
        else:
            wall = led_wall()
        plane("led_wall", 8.0, 4.5, (0, 4.2, lift + 3.0), (math.pi / 2, 0, 0), wall)
        box("truss", (11, 0.25, 0.25), (0, 1.5, lift + 5.6), mat("truss", (0.05, 0.05, 0.06), metallic=1, rough=0.4))
        for i in range(6):
            x = -4.5 + i * 1.8
            aim = empty(f"aim{i}", (0, 0, 0))
            ph = i * 1.1

            def at(f, aim=aim, ph=ph, x=x):
                t = drv(f, "BEATS") * math.pi / 4 + ph
                aim.location = (x * 0.4 + 2.6 * math.sin(t), -1.5 + 2.2 * math.cos(t * 0.7), 0)
            bake(aim, at, ("location",))
            col = C1 if i % 2 == 0 else C2
            s = spot(f"spot{i}", (x, 1.5, lift + 5.5), col, 900, 18, 0.25, aim)
            pulse_light(s, 900, beat=1.6, level=0.8, floor=0.25)
        if OPT.get("crowd", True):
            crowd(lift)
        key = area("key", (0, -4.5, lift + 3.2), (1, 0.97, 0.94), 180, 3.0, tgt)
        pulse_light(key, 180, beat=0.4, level=0.3, floor=0.7)
        rim = area("rim", (0, 2.5, lift + 3.0), C2, 300, 2.0, tgt)
        pulse_light(rim, 300, beat=1.2, level=0.5, floor=0.4)
        cam_kind, dist, h = OPT.get("camera", "beat-cut" if ch != "none" else "orbit"), 7.5 * max(k, 0.85), lift + 1.9 * k
    elif setn == "studio":
        world(mix(C0, (0, 0, 0), 0.3), 0.4, haze=0.01)
        cyc = mat("cyc", mix(C0, (0.9, 0.9, 0.9), 0.35), rough=0.6)
        cyclorama(cyc)
        key = area("key", (-2.5, -3.5, 3.5), (1, 0.97, 0.94), 400, 4.0, tgt)
        pulse_light(key, 400, beat=0.3, level=0.2, floor=0.8)
        for i, (x, col) in enumerate(((-2.8, C1), (2.8, C2))):
            s = spot(f"rim{i}", (x, 2.5, 3.2), col, 1200, 40, 0.5, tgt)
            pulse_light(s, 1200, beat=1.2, level=0.6, floor=0.35)
        cam_kind, dist, h = OPT.get("camera", "beat-cut" if ch != "none" else "orbit"), 5.6 * k, 1.4 * k
    else:  # void: lights only - pair with transparent: true and `blend: alpha` over footage
        world(C0, 0.15 if not JOB.get("transparent") else 0.0)
        key = area("key", (-2.5, -3.5, 3.5), (1, 0.97, 0.94), 350, 4.0, tgt)
        for i, (x, col) in enumerate(((-2.8, C1), (2.8, C2))):
            s = spot(f"rim{i}", (x, 2.5, 3.2), col, 1000, 40, 0.5, tgt)
            pulse_light(s, 1000, beat=1.2, level=0.6, floor=0.35)
        pulse_light(key, 350, beat=0.2, level=0.2, floor=0.9)
        cam_kind, dist, h = OPT.get("camera", "orbit"), 5.2 * k, 1.3 * k
    camera(cam_kind, tgt, dist, h, lens=float(OPT.get("lens", 40)))


def led_wall():
    """Procedural LED wall: scrolling bands in the palette, flashing on beats."""
    m = mat("led", (0, 0, 0), emit=C1, strength=3)
    nt = m.node_tree
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*C1, 1)
    ramp.color_ramp.elements[1].color = (*C2, 1)
    pix = nt.nodes.new("ShaderNodeTexChecker")  # LED pixel grid
    pix.inputs["Scale"].default_value = 120
    pix.inputs["Color1"].default_value = (1, 1, 1, 1)
    pix.inputs["Color2"].default_value = (0.55, 0.55, 0.55, 1)
    mul = nt.nodes.new("ShaderNodeMix")
    try_set(mul, "data_type", "RGBA")
    try_set(mul, "blend_type", "MULTIPLY")
    nt.links.new(tc.outputs["UV"], wave.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], pix.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    ins = [s for s in mul.inputs if s.type == "RGBA"]
    mul.inputs[0].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], ins[0])
    nt.links.new(pix.outputs["Color"], ins[1])
    out = [s for s in mul.outputs if s.type == "RGBA"][0]
    nt.links.new(out, b.inputs.get("Emission Color") or b.inputs.get("Emission"))
    bake_socket(wave.inputs["Phase Offset"] if "Phase Offset" in wave.inputs else wave.inputs["Distortion"],
                lambda f: drv(f, "BEATS") * 0.8 if "Phase Offset" in wave.inputs else 4 + drv(f, "BASS") * 4)
    bake_socket(b.inputs["Emission Strength"], lambda f: 0.5 + 1.6 * drv(f, "BEAT") + 0.6 * drv(f, "LEVEL"))
    return m


def crowd(stage_h):
    """Silhouette crowd in front of the stage: bodies bob on beats, some arms up, each with its own timing."""
    m = mat("crowd", (0.008, 0.008, 0.01), rough=0.55)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.22)
    for v in bm.verts:              # capsule body: feet at 0, shoulders ~1.3
        v.co.z += 1.12 - (0.9 if v.co.z < 0 else 0)
    head = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.12)
    for v in head["verts"]:
        v.co.z += 1.52
    body = bpy.data.meshes.new("person")
    bm.to_mesh(body)
    bm.free()
    bm = bmesh.new()
    bm.from_mesh(body)
    for s in (1, -1):
        arm = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.05, radius2=0.04, depth=0.75)
        for v in arm["verts"]:
            v.co = Vector((v.co.x + 0.2 * s + (v.co.z + 0.375) * 0.3 * s, v.co.y, v.co.z + 1.62))
    arms = bpy.data.meshes.new("person_arms")
    bm.to_mesh(arms)
    bm.free()
    for me in (body, arms):
        me.materials.append(m)
        for p in me.polygons:
            p.use_smooth = True
    rows = int(OPT.get("crowd_rows", 3))
    for r in range(rows):
        for i in range(-7, 8):
            if RNG.random() < 0.18:
                continue
            ob = link(bpy.data.objects.new(f"p{r}_{i}", arms if RNG.random() < 0.3 else body))
            x = i * 0.62 + RNG.uniform(-0.18, 0.18) + (0.3 if r % 2 else 0)
            y = -2.6 - r * 0.85 + RNG.uniform(-0.15, 0.15)
            sc = RNG.uniform(0.9, 1.08)
            ob.scale = (sc, sc, sc)
            ob.rotation_euler = (0, 0, RNG.uniform(-0.3, 0.3))
            jump, lag, z0 = RNG.random() < 0.55, RNG.uniform(0, 0.25), RNG.uniform(-0.05, 0.05)

            def at(f, ob=ob, x=x, y=y, jump=jump, lag=lag, z0=z0):
                fl = max(1, f - int(lag * FPS))
                b, ph = beat_phase(fl)
                bob = 0.05 * math.sin(math.pi * (b + ph)) + (0.16 * drv(fl, "BEAT") * drv(fl, "LEVEL") if jump else 0)
                ob.location = (x, y, z0 + bob)
            bake(ob, at, ("location",), step=2)


def cyclorama(m, w=16.0, depth=10.0, height=8.0, radius=2.5, seg=16):
    bm = bmesh.new()
    prof = [(-depth, 0.0)]
    for i in range(seg + 1):
        a = math.pi / 2 * i / seg
        prof.append((radius * math.sin(a), radius - radius * math.cos(a)))
    prof.append((radius, height))
    rows = []
    for x in (-w / 2, w / 2):
        rows.append([bm.verts.new((x, y, z)) for y, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    ob = mesh_obj("cyc", bm, m)
    ob.location.y = 1.5
    return ob


def scene_text3d():
    font = JOB.get("font")
    world(mix(C0, (0, 0, 0), 0.4), 0.5, haze=0.012)
    plane("floor", 60, 60, (0, 0, 0), mat=mat("floor", (0.01, 0.01, 0.012), rough=0.08))
    fnt = bpy.data.fonts.load(font) if font else None
    dist, cz = 9.0, 2.2
    tgt = empty("look_at", (0, 0, cz))
    lens = float(OPT.get("lens", 40))
    fov = 2 * math.atan(18 / lens)
    vis_w = 2 * dist * math.tan(fov / 2) * min(1.0, JOB["w"] / JOB["h"]) * 0.82
    upper = bool(OPT.get("upper", JOB.get("upper", False)))
    lyr = bool(OPT.get("lyrics"))
    if lyr:
        lines = JOB.get("lyrics") or []
    else:   # title: every line holds, words land one after another
        txt = str(OPT.get("text") or JOB.get("title") or "").replace("\\n", "\n")
        lines = [{"start": 0.15, "end": N / FPS + 1, "text": t} for t in txt.split("\n") if t.strip()]
    size = float(OPT.get("size", 0.9))
    gap = 0.28 * size
    body = mix(C1, (1, 1, 1), 0.3)
    built, k_all = [], 0
    for li, ln in enumerate(lines):
        toks = (ln["text"].upper() if upper else ln["text"]).split()
        words = ln.get("words") or []
        if lyr and len(words) != len(toks):
            span = max(ln["end"] - ln["start"], 0.3) * 0.8
            words = [{"s": ln["start"] + span * k / max(len(toks), 1)} for k in range(len(toks))]
        objs = []
        for k, tk in enumerate(toks):
            cu = bpy.data.curves.new(f"w{li}_{k}", "FONT")
            cu.body = tk
            if fnt:
                cu.font = fnt
            cu.size = size
            cu.extrude = 0.06 * size
            cu.bevel_depth = 0.012 * size
            cu.align_x = "LEFT"
            m = mat(f"wm{li}_{k}", body, metallic=0.6, rough=0.2, emit=C2, strength=0.0)
            cu.materials.append(m)
            ob = link(bpy.data.objects.new(f"w{li}_{k}", cu))
            ob.rotation_euler = (math.pi / 2, 0, 0)
            ws = float(words[k]["s"]) if lyr else 0.15 + 0.11 * k_all
            k_all += 1
            objs.append([ob, m, ws, 0.0])
        built.append((ln, objs))
    bpy.context.view_layer.update()
    layout = []   # per line: rows of [ob, m, start, width]
    for ln, objs in built:
        rows, cur, cw = [], [], 0.0
        for it in objs:
            it[3] = it[0].dimensions.x
            if cur and cw + gap + it[3] > vis_w / 1.0:
                rows.append((cur, cw))
                cur, cw = [], 0.0
            cw += (gap if cur else 0) + it[3]
            cur.append(it)
        if cur:
            rows.append((cur, cw))
        layout.append((ln, rows))
    widest = max((w for _, rows in layout for _, w in rows), default=1.0)
    scale = min(2.2 if not lyr else 1.5, vis_w / max(widest, 1e-3))
    lh = (1.2 if lyr else 1.02) * size * scale

    def place(rows, top, end):
        for ri, (row, rw) in enumerate(rows):
            x = -rw * scale / 2
            for ob, m, ws, wd in row:
                ob.scale = (scale, scale, scale)
                rest = Vector((x, 0.0, top - ri * lh - 0.35 * size * scale))
                x += (wd + gap) * scale
                animate_word(ob, m, rest, ws, end, not lyr)
    if lyr:
        for ln, rows in layout:
            place(rows, cz + (len(rows) - 1) * lh / 2, float(ln["end"]))
    else:
        allrows = [r for _, rows in layout for r in rows]
        place(allrows, cz + (len(allrows) - 1) * lh / 2, N / FPS + 1)
    for i, (x, col) in enumerate(((-4, C1), (4, C2))):
        s = spot(f"s{i}", (x, -3, 6), col, 1500, 35, 0.4, tgt)
        pulse_light(s, 1500, beat=1.5, level=0.6, floor=0.4)
    key = area("key", (0, -6, 4), (1, 1, 1), 250, 5, tgt)
    pulse_light(key, 250, beat=0.3, level=0.2, floor=0.8)
    camera(OPT.get("camera", "push"), tgt, dist, cz + 0.4, lens=lens, dof=False)


def animate_word(ob, m, rest, start, end, hold):
    """Fly in from depth with a spin and overshoot at the sung time; glow while sung; fall away after the line."""
    em = bsdf(m).inputs["Emission Strength"]
    t_in, t_out = 0.35, 0.3

    def at(f):
        t = (f - 1) / FPS
        u = (t - start) / t_in
        if u < 0:
            ob.location, ob.rotation_euler = rest + Vector((0, 6, 1.2)), (math.pi / 2 + 1.2, 0, 0.4)
            ob.hide_render = True
            return
        ob.hide_render = False
        e = 1 + 2.70158 * (min(u, 1) - 1) ** 3 + 1.70158 * (min(u, 1) - 1) ** 2   # back-out overshoot
        pos = rest + Vector((0, 6, 1.2)) * (1 - e)
        rot = (math.pi / 2 + 1.2 * (1 - e), 0, 0.4 * (1 - e))
        if not hold and t > end:
            v = min((t - end) / t_out, 1.5)
            pos = rest + Vector((0, 3 * v * v, -2.5 * v * v))
            rot = (math.pi / 2 - 1.4 * v, 0, 0)
            ob.hide_render = v >= 1.5
        bob = 0.02 * drv(f, "BEAT")
        ob.location = pos + Vector((0, 0, bob))
        ob.rotation_euler = rot
    for f in range(1, N + 1):
        at(f)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", frame=f)
        ob.keyframe_insert("hide_render", frame=f)
    constant_path(ob, "hide_render")

    def glow(f):
        t = (f - 1) / FPS
        sung = start <= t <= start + 0.45
        return (5.0 if sung else 0.35) + 2.0 * drv(f, "BEAT") * (t >= start)
    bake_socket(em, glow)


def constant_path(idb, path):
    for fc in fcurves(idb):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


def scene_vinyl():
    cover = OPT.get("cover")
    world(mix(C0, (0, 0, 0), 0.2), 0.7, haze=0.006)
    grp = empty("vinyl_group", (0, 0, 0))
    sleeve_m = image_mat("sleeve", cover, rough=0.35) if cover else mat("sleeve", C1, rough=0.4)
    front = plane("sleeve_front", 3.2, 3.2, (0, -0.035, 0), (math.pi / 2, 0, 0), sleeve_m)
    front.parent = grp
    box("sleeve_body", (3.2, 0.06, 3.2), (0, 0, 0), mat("sleeve_back", mix(C0, (0, 0, 0), 0.5), rough=0.5)).parent = grp
    rec = empty("record", (0, 0.06, 0), grp)
    vm = vinyl_mat()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=1.48, radius2=1.48, depth=0.02)
    disc = mesh_obj("disc", bm, vm)
    disc.rotation_euler = (math.pi / 2, 0, 0)
    disc.parent = rec
    lm = image_mat("label", cover, rough=0.5) if cover else mat("label", C2, rough=0.5)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=0.5)
    uv = bm.loops.layers.uv.new()
    for fc in bm.faces:
        for lp in fc.loops:
            lp[uv].uv = (lp.vert.co.x + 0.5, lp.vert.co.y + 0.5)
    lab = mesh_obj("label", bm, lm, smooth_shade=False)
    lab.rotation_euler = (math.pi / 2, 0, 0)
    lab.location = (0, -0.012, 0)
    lab.parent = rec
    slide = bool(OPT.get("slide", True))
    tall = JOB["h"] > JOB["w"]
    plane("backdrop", 40, 40, (0, 5, 0), (math.pi / 2, 0, 0), mat("backdrop", mix(C0, C1, 0.22), rough=0.9))

    def at(f):
        t = (f - 1) / FPS
        out = smooth(0.2, 1.6, t) if slide else 1.0
        rec.location = (0, 0.06, 1.25 * out) if tall else (1.15 * out, 0.06, 0)
        rec.rotation_euler = (0, -(t * 33.3 / 60 * 2 * math.pi) - 0.08 * drv(f, "BEATS"), 0)
    bake(rec, at)

    def float_(f):
        t = (f - 1) / FPS
        s = 1 + 0.012 * drv(f, "BEAT")
        grp.location = (0, 0, -0.6 + 0.06 * math.sin(t * 0.9)) if tall else (-0.55, 0, 0.06 * math.sin(t * 0.9))
        grp.rotation_euler = (0.05 * math.sin(t * 0.6), 0, -0.25 + 0.06 * math.sin(t * 0.4))
        grp.scale = (s, s, s)
    bake(grp, float_, ("location", "rotation_euler", "scale"))
    tgt = empty("look_at", (0.0, 0, 0))
    key = area("key", (-3, -5, 3), (1, 0.97, 0.94), 500, 4, tgt)
    pulse_light(key, 500, beat=0.2, level=0.2, floor=0.9)
    for i, (x, col) in enumerate(((-4, C1), (4, C2))):
        s = spot(f"rim{i}", (x, 3, 2.5), col, 900, 50, 0.6, tgt)
        pulse_light(s, 900, beat=1.2, level=0.6, floor=0.35)
    camera(OPT.get("camera", "orbit"), tgt, 10.5 if tall else 7.5, 0.3, lens=float(OPT.get("lens", 50)))


def vinyl_mat():
    m = mat("vinyl", (0.006, 0.006, 0.007), rough=0.22)
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    mu.inputs[1].default_value = 260.0
    sn = nt.nodes.new("ShaderNodeMath")
    sn.operation = "SINE"
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], mu.inputs[0])
    nt.links.new(mu.outputs[0], sn.inputs[0])
    nt.links.new(sn.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf(m).inputs["Normal"])
    return m


def scene_city():
    world(mix(C0, (0, 0, 0), 0.3), 0.5, haze=0.02, haze_color=mix((1, 1, 1), C1, 0.3))
    travel = (drv(N, "DIST") - drv(1, "DIST")) * 9.0 + 200
    bm = bmesh.new()
    for side in (-1, 1):
        y = -40.0
        while y < travel:
            dep = RNG.uniform(5, 10)
            for k in range(3):
                w = RNG.uniform(5, 9)
                h = RNG.lognormvariate(2.6, 0.5)
                x = side * (6 + k * 11 + w / 2 + RNG.uniform(0, 2))
                r = bmesh.ops.create_cube(bm, size=1.0)
                for v in r["verts"]:
                    v.co = Vector((x + v.co.x * w, y + dep / 2 + v.co.y * dep, h / 2 + v.co.z * h))
            y += dep + RNG.uniform(1.0, 3.0)
    bld = mesh_obj("buildings", bm, window_mat(), smooth_shade=False)
    road = mat("road", (0.012, 0.012, 0.014), rough=0.12)
    plane("road", 200, travel + 100, (0, travel / 2 - 20, 0), mat=road)
    lane = mat("lane", (0, 0, 0), emit=(1, 0.85, 0.55), strength=4)
    for x in (-0.12, 0.12):
        plane(f"lane{x}", 0.12, travel + 100, (x * 30, travel / 2 - 20, 0.01), mat=lane)
    signs = []
    for i in range(int(travel / 14)):
        side = 1 if i % 2 else -1
        col = C1 if RNG.random() < 0.5 else C2
        sm = mat(f"sign{i}", (0, 0, 0), emit=col, strength=6)
        w, h = RNG.uniform(1.2, 3.5), RNG.uniform(0.5, 2.0)
        plane(f"sign{i}", w, h, (side * 5.95, i * 14 + RNG.uniform(0, 8), RNG.uniform(3, 14)),
              (math.pi / 2, 0, -side * math.pi / 2), sm)
        signs.append((sm, RNG.random() < 0.4))
    for sm, flash in signs[:80]:
        bake_socket(bsdf(sm).inputs["Emission Strength"],
                    (lambda f: 2 + 10 * drv(f, "BEAT")) if flash else (lambda f: 4 + 2 * drv(f, "LEVEL")), step=2)
    cd = bpy.data.cameras.new("mv_cam")
    cd.lens, cd.clip_end = float(OPT.get("lens", 28)), 800
    cam = link(bpy.data.objects.new("mv_cam", cd))
    bpy.context.scene.camera = cam
    d0 = drv(1, "DIST")

    def fly(f):
        t = (f - 1) / FPS
        y = (drv(f, "DIST") - d0) * 9.0
        x = 1.4 * math.sin(t * 0.17)
        z = 7 + 2.0 * math.sin(t * 0.11) + 0.08 * drv(f, "BEAT")
        cam.location = (x, y, z)
        cam.rotation_euler = (math.radians(84 - 4 * math.sin(t * 0.11)), math.radians(2.5 * math.sin(t * 0.17)), 0)
    bake(cam, fly)


def window_mat():
    m = mat("windows", (0.02, 0.02, 0.025), rough=0.35, emit=(1, 0.8, 0.55), strength=0)
    nt = m.node_tree
    b = bsdf(m)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    sn = nt.nodes.new("ShaderNodeVectorMath")
    sn.operation = "SNAP"
    sn.inputs[1].default_value = (0.9, 1.1, 1.0)
    noise = nt.nodes.new("ShaderNodeTexWhiteNoise")
    try_set(noise, "noise_dimensions", "3D")
    lit = nt.nodes.new("ShaderNodeMath")
    lit.operation = "LESS_THAN"
    lit.inputs[1].default_value = 0.35
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.18
    brick.inputs["Brick Width"].default_value = 0.9
    brick.inputs["Row Height"].default_value = 1.1
    try_set(brick, "offset", 0.0)
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    side = nt.nodes.new("ShaderNodeVectorMath")
    side.operation = "ABSOLUTE"
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
    wall = nt.nodes.new("ShaderNodeMath")
    wall.operation = "LESS_THAN"
    wall.inputs[1].default_value = 0.5
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 3.0
    L = nt.links
    L.new(geo.outputs["Position"], sep.inputs[0])
    L.new(sep.outputs["X"], add.inputs[0])
    L.new(sep.outputs["Y"], add.inputs[1])
    L.new(add.outputs[0], comb.inputs["X"])
    L.new(sep.outputs["Z"], comb.inputs["Y"])
    L.new(comb.outputs[0], sn.inputs[0])
    L.new(comb.outputs[0], brick.inputs["Vector"])
    L.new(sn.outputs[0], noise.inputs["Vector"])
    L.new(noise.outputs["Value"], lit.inputs[0])
    L.new(brick.outputs["Fac"], inv.inputs[1])
    L.new(geo.outputs["Normal"], side.inputs[0])
    L.new(side.outputs[0], sepn.inputs[0])
    L.new(sepn.outputs["Z"], wall.inputs[0])
    L.new(inv.outputs[0], m1.inputs[0])
    L.new(lit.outputs[0], m1.inputs[1])
    L.new(m1.outputs[0], m2.inputs[0])
    L.new(wall.outputs[0], m2.inputs[1])
    L.new(m2.outputs[0], m3.inputs[0])
    L.new(m3.outputs[0], b.inputs["Emission Strength"])
    bake_socket(m3.inputs[1], lambda f: 2.2 + 1.5 * drv(f, "LEVEL") + 1.2 * drv(f, "BEAT"), step=2)
    bake_socket(lit.inputs[1], lambda f: 0.3 + 0.25 * drv(f, "MID"), step=2)
    return m


# ------------------------------------------------------------------------------------------------ main
SCENES = {"stage": scene_stage, "text3d": scene_text3d, "vinyl": scene_vinyl, "city": scene_city}

if __name__ == "__main__":
    kind = JOB["scene"]
    if kind not in SCENES:
        raise SystemExit(f"[mv3d] unknown scene '{kind}' - one of {sorted(SCENES)}")
    sc = setup()
    SCENES[kind]()
    sc.frame_set(1)
    print(f"[mv3d] {kind}: {N} frames {JOB['w']}x{JOB['h']} {Q['engine']} {Q['samples']} spp")
    bpy.ops.render.render(animation=True)
