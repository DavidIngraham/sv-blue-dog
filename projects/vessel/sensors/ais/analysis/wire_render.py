"""Render KiCad and SolidCraft exports in Blender 4.3. Coordinates below are mm."""

import bpy
import math
import numpy as np
from mathutils import Vector, Matrix
from pathlib import Path

D = Path("projects/vessel/sensors/ais/cad/wire").resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 10
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.5, 0.54, 0.62)
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def mat(name, color, metal=0.0, rough=0.32):
    """Make an opaque studio material."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.metallic = metal
    m.roughness = rough
    return m


bronze = mat("C51000", (0.83, 0.385, 0.135), 0.82, 0.23)


def wire(name, points):
    """Create one continuous 1 mm round arm through centerline samples."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = 0.5
    c.bevel_resolution = 4
    c.use_fill_caps = True
    p = c.splines.new("POLY")
    p.points.add(len(points) - 1)
    for a, v in zip(p.points, points, strict=True):
        a.co = (*v, 1)
    obj = bpy.data.objects.new(name, c)
    scene.collection.objects.link(obj)
    c.materials.append(bronze)
    return obj


def view(name, center, eye, width, w, h, roll=0):
    """Aim an orthographic camera at the assembly and save one PNG."""
    bpy.ops.object.camera_add(location=Vector(center) + Vector(eye))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width
    cam.data.clip_end = 5000
    cam.rotation_euler = (-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(roll))
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.filepath = str(D / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def studio(z):
    """Set soft lighting at the scale of a tabletop."""
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, z))
    bpy.context.object.data.materials.append(mat("Slate", (0.024, 0.04, 0.065)))
    for x, y, h, energy, size in [
        (120, 140, 210, 680000, 185),
        (-125, -170, 100, 380000, 110),
        (-50, 260, 70, 240000, 80),
    ]:
        bpy.ops.object.light_add(type="AREA", location=(x, y, h))
        a = bpy.context.object
        a.data.energy = energy
        a.data.size = size
        a.rotation_euler = (-a.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.wm.stl_import(filepath=str(D / "Former.stl"))
j = bpy.context.object
j.data.materials.append(mat("Anodized", (0.04, 0.17, 0.25), 0.54))
j.data.materials.append(mat("Tool", (0.65, 0.44, 0.21), 0.72))
for f in j.data.polygons:
    x, y, z = f.center
    f.material_index = int(
        (z > 0 and (x < -15 or x > 10 or y > -5))
        or (
            z < 0
            and z >= -8
            and (math.hypot(x + 23, y) < 4.44 or math.hypot(x - 15, y) < 5.28)
        )
    )
studio(-10.1)
view("Former", (-1, 0, 6), (64, -158, 110), 106, 1800, 1140)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=str(D / "Wire_AIS.glb"))
for a in list(scene.objects):
    if a.parent is None:
        a.matrix_world = (
            Matrix.Translation((-100, 442.9, 0))
            @ Matrix.Scale(1000, 4)
            @ a.matrix_world
        )
bpy.context.view_layer.update()


def arm(sign):
    """Place the through-pad elbow and a right handed loading section behind the PCB."""
    x = -3.46 if sign == 1 else -8.54
    pts = [(x, 0, 1.5)]
    s, c = math.sin, math.cos
    for t in np.linspace(0, math.pi / 2, 41):
        pts.append((x, sign * 6 * (1 - c(t)), -3 - 6 * s(t)))
    th = math.atan(2 * math.pi)
    h = 6 * (1 - c(th))

    def put(u, v, w):
        pts.append((x + v, w, -9 + u) if sign == 1 else (x - u, -w, -9 - v))

    for t in np.linspace(0, th, 41):
        put(0, 6 * (1 - c(t)), 110 + 6 * (s(t) - s(th)))
    for t in np.linspace(0, 10 * math.pi, 501)[1:]:
        put(5 * (c(t) - 1), h + 5 * s(t), 110 + 5 * t / (2 * math.pi))
    for t in np.linspace(th, 0, 41)[1:]:
        put(0, 2 * h - 6 * (1 - c(t)), 135 + 6 * (s(th) - s(t)))
    put(0, 2 * h, 384)
    wire("Upper" if sign == 1 else "Lower", pts)


arm(1)
arm(-1)
bpy.ops.object.select_all(action="DESELECT")
for a in scene.objects:
    if a.type == "CURVE":
        a.select_set(True)
        bpy.context.view_layer.objects.active = a
bpy.ops.object.convert(target="MESH")
for a in list(scene.objects):
    if a.parent is None:
        a.matrix_world = Matrix.Scale(0.001, 4) @ a.matrix_world
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(D / "Dipole.glb"), export_format="GLB")
for a in list(scene.objects):
    if a.parent is None:
        a.matrix_world = Matrix.Scale(1000, 4) @ a.matrix_world
studio(-23)
view("Coil", (1.59, 122.5, -14), (123, -44, 79), 64, 1650, 930, 90)
view("Assembly", (0, -61, -4), (87, -12, 155), 181, 2400, 910, 0)
view("Dipole", (0, 0, -4), (0, -9, 590), 817, 4000, 380, 90)
view("Input", (-4, -6, -1), (-82, 63, 112), 44, 1500, 1050)
