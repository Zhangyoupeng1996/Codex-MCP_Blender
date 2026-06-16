import math
import os

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector


OUT_DIR = r"D:\AIResearch\blender_outputs"
BLEND_PATH = os.path.join(OUT_DIR, "mobius_cube_array_geometry_nodes_300f.blend")

N_SIDE = 5
N = N_SIDE ** 3
CUBE_SIZE = 0.16
ARRAY_GAP = CUBE_SIZE * 1.25
ARRAY_OFFSET = (N_SIDE - 1) * ARRAY_GAP * 0.5
MOBIUS_RADIUS = 4.9
MOBIUS_WIDTH = 0.72
MOBIUS_Z = 1.55
FIXED_ROTATION_STEP = math.radians(17.0)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def make_mat(name, color, roughness=0.52):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def mobius_edge(t):
    return Vector(
        (
            (MOBIUS_RADIUS + MOBIUS_WIDTH * math.cos(t / 2.0)) * math.cos(t),
            (MOBIUS_RADIUS + MOBIUS_WIDTH * math.cos(t / 2.0)) * math.sin(t),
            MOBIUS_Z + MOBIUS_WIDTH * math.sin(t / 2.0),
        )
    )


def mobius_tangent(t):
    eps = 0.004
    return (mobius_edge(t + eps) - mobius_edge(t - eps)).normalized()


def tangent_euler(t, roll):
    tangent = mobius_tangent(t)
    up_hint = Vector((0.0, 0.0, 1.0))
    if abs(tangent.dot(up_hint)) > 0.92:
        up_hint = Vector((0.0, 1.0, 0.0))
    side = up_hint.cross(tangent).normalized()
    up = tangent.cross(side).normalized()
    basis = Matrix(
        (
            (tangent.x, side.x, up.x),
            (tangent.y, side.y, up.y),
            (tangent.z, side.z, up.z),
        )
    ).to_4x4()
    return (Matrix.Rotation(roll, 4, tangent).to_quaternion() @ basis.to_quaternion()).to_euler()


def initial_position(i, j, k):
    return Vector(
        (
            i * ARRAY_GAP - ARRAY_OFFSET,
            j * ARRAY_GAP - ARRAY_OFFSET,
            CUBE_SIZE * 0.5 + k * ARRAY_GAP,
        )
    )


STARTS = []
DIAGS = []
BASE_T = []
for i in range(N_SIDE):
    for j in range(N_SIDE):
        for k in range(N_SIDE):
            idx = len(STARTS)
            STARTS.append(initial_position(i, j, k))
            DIAGS.append((i + j + k) / (3.0 * (N_SIDE - 1)))
            BASE_T.append((idx / N) * 4.0 * math.pi)


def state_for_index(frame, idx):
    frame = max(1.0, min(300.0, float(frame)))
    p0 = STARTS[idx]
    diag = DIAGS[idx]
    t0 = BASE_T[idx]

    wave_center = 18.0 + diag * 60.0
    wave = math.exp(-((frame - wave_center) / 13.0) ** 2)
    scale = 1.0 + 0.78 * wave
    loc = p0.copy()
    rot = (0.0, 0.0, 0.0)

    morph = ease((frame - 86.0) / 104.0)
    if morph > 0.0:
        t = t0 + 0.08 * math.sin(idx * 1.618)
        target = mobius_edge(t)
        lift = Vector((0.0, 0.0, 1.05 * math.sin(math.pi * morph)))
        loc = p0.lerp(target, morph) + lift
        scale = 1.0 + (scale - 1.0) * (1.0 - morph)
        rot_euler = tangent_euler(t, idx * FIXED_ROTATION_STEP + 0.45 * morph)
        rot = (rot_euler.x, rot_euler.y, rot_euler.z)

    travel = ease((frame - 190.0) / 110.0)
    if travel > 0.0:
        t = t0 + travel * (0.70 * math.pi)
        loc = mobius_edge(t)
        rot_euler = tangent_euler(t, idx * FIXED_ROTATION_STEP + travel * (2.6 * math.pi))
        rot = (rot_euler.x, rot_euler.y, rot_euler.z)
        scale = 1.0

    return loc, scale, rot


def make_geometry_nodes(point_obj):
    mod = point_obj.modifiers.new("Geometry Nodes - cube instances", "NODES")
    group = bpy.data.node_groups.new("GN_cube_array_to_mobius_instances", "GeometryNodeTree")
    mod.node_group = group

    try:
        group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    except Exception:
        pass

    nodes = group.nodes
    links = group.links
    nodes.clear()

    group_in = nodes.new("NodeGroupInput")
    group_out = nodes.new("NodeGroupOutput")
    cube = nodes.new("GeometryNodeMeshCube")
    instance = nodes.new("GeometryNodeInstanceOnPoints")
    realize = nodes.new("GeometryNodeRealizeInstances")
    scale_attr = nodes.new("GeometryNodeInputNamedAttribute")
    rot_attr = nodes.new("GeometryNodeInputNamedAttribute")

    group_in.location = (-700, 0)
    scale_attr.location = (-700, -190)
    rot_attr.location = (-700, -360)
    cube.location = (-460, 160)
    instance.location = (-160, 0)
    realize.location = (90, 0)
    group_out.location = (330, 0)

    if "Size" in cube.inputs:
        try:
            cube.inputs["Size"].default_value = CUBE_SIZE
        except TypeError:
            cube.inputs["Size"].default_value = (CUBE_SIZE, CUBE_SIZE, CUBE_SIZE)
    try:
        scale_attr.data_type = "FLOAT"
        scale_attr.inputs["Name"].default_value = "scale"
        rot_attr.data_type = "FLOAT_VECTOR"
        rot_attr.inputs["Name"].default_value = "rotation"
    except Exception:
        pass

    def out_socket(node, *names):
        for name in names:
            if name in node.outputs:
                return node.outputs[name]
        return node.outputs[0]

    def in_socket(node, *names):
        for name in names:
            if name in node.inputs:
                return node.inputs[name]
        return node.inputs[0]

    links.new(out_socket(group_in, "Geometry"), in_socket(instance, "Points"))
    links.new(out_socket(cube, "Mesh"), in_socket(instance, "Instance"))
    if "Attribute" in scale_attr.outputs and "Scale" in instance.inputs:
        links.new(scale_attr.outputs["Attribute"], instance.inputs["Scale"])
    if "Attribute" in rot_attr.outputs and "Rotation" in instance.inputs:
        links.new(rot_attr.outputs["Attribute"], instance.inputs["Rotation"])
    links.new(out_socket(instance, "Instances"), in_socket(realize, "Geometry"))
    links.new(out_socket(realize, "Geometry"), in_socket(group_out, "Geometry"))
    return mod


@persistent
def mobius_cube_array_frame_update(scene):
    obj = bpy.data.objects.get("GN_Mobius_Cube_Array")
    if obj is None or obj.type != "MESH":
        return
    mesh = obj.data
    scale_attr = mesh.attributes.get("scale")
    rot_attr = mesh.attributes.get("rotation")
    for idx in range(N):
        loc, scale, rot = state_for_index(scene.frame_current, idx)
        mesh.vertices[idx].co = loc
        if scale_attr:
            scale_attr.data[idx].value = scale
        if rot_attr:
            rot_attr.data[idx].vector = rot
    mesh.update()


def install_frame_handler():
    bpy.app.handlers.frame_change_pre[:] = [
        h for h in bpy.app.handlers.frame_change_pre if getattr(h, "__name__", "") != "mobius_cube_array_frame_update"
    ]
    bpy.app.handlers.frame_change_pre.append(mobius_cube_array_frame_update)


def build_scene():
    clear_scene()
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 300
    scene.frame_set(1)
    scene.render.fps = 24
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080

    floor_mat = make_mat("desktop warm grey z=0", (0.54, 0.54, 0.50, 1.0), 0.75)
    cube_mat = make_mat("instanced cube teal coral", (0.10, 0.62, 0.72, 1.0), 0.42)
    path_mat = make_mat("mobius path amber", (1.0, 0.52, 0.16, 1.0), 0.35)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.035))
    floor = bpy.context.object
    floor.name = "z=0 desktop slab"
    floor.dimensions = (12.5, 12.5, 0.07)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    floor.data.materials.append(floor_mat)

    mesh = bpy.data.meshes.new("GN_Mobius_Cube_Array_points")
    mesh.from_pydata([tuple(p) for p in STARTS], [], [])
    mesh.update()
    scale_attr = mesh.attributes.new("scale", "FLOAT", "POINT")
    rot_attr = mesh.attributes.new("rotation", "FLOAT_VECTOR", "POINT")
    for idx in range(N):
        scale_attr.data[idx].value = 1.0
        rot_attr.data[idx].vector = (0.0, 0.0, 0.0)

    point_obj = bpy.data.objects.new("GN_Mobius_Cube_Array", mesh)
    bpy.context.collection.objects.link(point_obj)
    point_obj.data.materials.append(cube_mat)
    make_geometry_nodes(point_obj)

    curve = bpy.data.curves.new("visible Mobius path curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 24
    spline = curve.splines.new("POLY")
    points = 360
    spline.points.add(points)
    for n in range(points + 1):
        p = mobius_edge(4.0 * math.pi * n / points)
        spline.points[n].co = (p.x, p.y, p.z, 1.0)
    curve.bevel_depth = 0.012
    guide = bpy.data.objects.new("visible Mobius path guide - non contact spacing", curve)
    bpy.context.collection.objects.link(guide)
    guide.data.materials.append(path_mat)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 1.35))
    target = bpy.context.object
    target.name = "camera target"

    bpy.ops.object.light_add(type="AREA", location=(-3.7, -5.0, 7.2))
    key = bpy.context.object
    key.name = "large softbox key light"
    key.data.energy = 650
    key.data.size = 5.2

    bpy.ops.object.camera_add(location=(7.8, -8.4, 5.2), rotation=(math.radians(60), 0.0, math.radians(43)))
    cam = bpy.context.object
    scene.camera = cam
    con = cam.constraints.new(type="TRACK_TO")
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    con.target = target
    cam.data.lens = 34

    controller = bpy.data.objects.new("GN_Controller_Parameters_Readme", None)
    bpy.context.collection.objects.link(controller)
    controller["frame_range"] = "1-300"
    controller["phase_1"] = "frames 1-95: cube array on z=0 desktop, diagonal scale wave"
    controller["phase_2"] = "frames 86-190: smooth motion into Mobius edge"
    controller["phase_3"] = "frames 190-300: slow Mobius travel and self rotation"
    controller["cube_count"] = N
    controller["cube_side"] = CUBE_SIZE
    controller["mobius_radius"] = MOBIUS_RADIUS
    controller["fixed_adjacent_rotation_degrees"] = math.degrees(FIXED_ROTATION_STEP)
    controller["spacing_note"] = "Mobius curve radius is sized so neighboring cubes have visible gaps."

    install_frame_handler()
    scene.frame_set(1)
    mobius_cube_array_frame_update(scene)

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    return {
        "blend_file": BLEND_PATH,
        "object": point_obj.name,
        "geometry_nodes_modifier": point_obj.modifiers[0].name,
        "cube_count": N,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "cube_side": CUBE_SIZE,
        "fixed_adjacent_rotation_degrees": math.degrees(FIXED_ROTATION_STEP),
    }


__result__ = build_scene()
