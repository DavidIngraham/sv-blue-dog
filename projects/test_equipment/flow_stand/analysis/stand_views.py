"""Render assembly examples from workshop meshes in millimetres with Blender Cycles."""

from pathlib import Path
import sys
import math
from math import pi
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[4]
CAD = ROOT / "projects/test_equipment/flow_stand/cad"
OUT = ROOT / "build/analysis/flowstand/views"
OUT.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 10
s.cycles.use_denoising = True
s.cycles.max_bounces = 4
s.render.resolution_x = 1800
s.render.resolution_y = 1060
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.world = bpy.data.worlds.new("Studio")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.68, 0.8, 1, 1)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.64
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = 0.35


def material(name, rgb, rough=0.6, grain=None, metal=0):
    """Create a matte or brushed surface with optional directional grain."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    shader = t.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    if grain:
        scale = t.nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = grain
        t.links.new(
            t.nodes.new("ShaderNodeTexCoord").outputs["Object"], scale.inputs[0]
        )
        noise = t.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1
        t.links.new(scale.outputs[0], noise.inputs[0])
        ramp = t.nodes.new("ShaderNodeValToRGB")
        for e, gain in zip(ramp.color_ramp.elements, [0.48, 1.4]):
            e.color = (*[v * gain for v in rgb], 1)
        t.links.new(noise.outputs[0], ramp.inputs[0])
        t.links.new(ramp.outputs[0], shader.inputs[0])
    return m


card = material("Kraft", (0.52, 0.286, 0.12), grain=(0.32, 0.32, 0.32))

desk = material("Workbench", (0.19, 0.235, 0.26))
tape = material("Masking tape", (0.89, 0.72, 0.42))
petg = material("Teal PETG", (0.008, 0.25, 0.255), 0.35)
black = material("Cable", (0.014, 0.023, 0.031))
silver = material("Hardware", (0.51, 0.55, 0.59), 0.28, metal=0.65)
white = material("Head", (0.86, 0.89, 0.87), 0.36)
orange = material("Clamp", (0.94, 0.126, 0.013))


def finish(o, mat, radius=0):
    """Assign the surface and optionally soften edges by radius in mm."""
    o.data.materials.append(mat)
    if radius:
        mod = o.modifiers.new("Soft edges", "BEVEL")
        mod.width = radius
        mod.segments = 3
        mod.harden_normals = True
    return o


def box(mat, pos, size, r=0.55):
    """Create a centred rectangular solid from three overall dimensions."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = bpy.context.object
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, mat, r)


def cyl(mat, pos, d, h, axis=False):
    """Create a centred cylinder along Z or the flow axis X."""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=80,
        radius=d / 2,
        depth=h,
        location=pos,
        rotation=(0, pi / 2 if axis else 0, 0),
    )
    return finish(bpy.context.object, mat, 0.15)


def hole(o, cutter):
    """Subtract the cutter from the workpiece and discard the tool."""
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("Opening", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def part(name, pos, rotation=(0, 0, 0)):
    """Re-centre the print-bed XY origin and retain the flat first layer."""
    bpy.ops.wm.stl_import(filepath=str(CAD / "parts" / (name + ".stl")))
    o = bpy.context.object
    o.data.transform(
        __import__("mathutils").Matrix.Translation(
            (-o.dimensions.x / 2, -o.dimensions.y / 2, 0)
        )
    )
    o.rotation_euler = rotation
    o.location = pos
    return finish(o, petg)


def lead(points, radius=1.8):
    """Route a round sensor lead through the supplied waypoints."""
    curve = bpy.data.curves.new("Lead", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for p, co in zip(spline.bezier_points, points):
        p.co = co
        p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new("Cable", curve)
    bpy.context.collection.objects.link(o)
    finish(o, black)


def base(length, bolted=True, explode=False):
    """Set transverse trestles on the desk and pass the mount through the card."""
    for x in [28, 372, 500, 670] if length > 400 else [28, 372]:
        part("09-trestle", (x - 12, 0, 20), (pi / 2, 0, pi / 2))
    floor = box(card, (200, 0, 42), (400, 208, 4))
    if bolted:
        hole(floor, box(black, (200, 0, 42), (22, 126, 12), 0))
    else:
        hole(floor, cyl(black, (200, 0, 42), 18, 20))
    if length > 400:
        box(card, (453, 0, 42), (94, 208, 4))
        box(card, (607.2, 0, 42), (200, 208, 4))
    lift = 55 if explode else 0
    if bolted:
        part("10-station", (200, 0, 44), (pi, 0, pi / 2))
        for y in (-50, 50):
            cyl(silver, (200, y, 48.7 + lift * 1.5), 5.5, 3)
            cyl(silver, (200, y, 43.2 + lift * 1.5), 3, 8)
    else:
        for x in (136, 264):
            for y in (-16, 16):
                box(tape, (x, y, 46), (44, 14, 0.5), 0.1).rotation_euler.y = (
                    0.09 if x == 264 else -0.09
                )
    part("03-wheel", (200, 0, 44 + lift), (0, 0, pi / 2))
    for z, d, h, mat in [
        (73, 3, 42, silver),
        (81, 9, 5, black),
        (85.5, 42, 2, silver),
        (119, 43, 8.5, black),
        (134, 43, 21, white),
        (145, 42, 1, silver),
    ]:
        cyl(mat, (200, 0, 47.2 + lift + z), d, h)
    lead(
        [
            (200, 0, 75 + lift),
            (200, 0, 40),
            (200, 0, 12 if not explode else 5),
            (175, 0, 3),
            (155, -52, 3),
            (165, -131, 2),
            (141, -169, 2),
            (16, -161, 2),
            (-190, -177, 2),
        ]
    )


def walls(x, w, cut=False, roof=True):
    """Build a section of box with optional wall and roof omissions."""
    box(card, (x + w / 2, 102, 144), (w, 4, 200))
    if not cut:
        box(card, (x + w / 2, -102, 144), (w, 4, 200))
    if roof:
        box(card, (x + w / 2, 0, 246), (w, 208, 4))
    for a in (x + 9, x + w - 9):
        if roof:
            box(tape, (a, 0, 248.25), (17, 208, 0.45), 0.12)
        if not cut:
            box(tape, (a, -104.25, 144), (17, 0.45, 200), 0.12)


def duct(cut):
    """Join the sample lane, restriction plate, bypass and soft seal."""
    walls(0, 400, cut, not cut)
    part("21-frame", (406, 0, 146), (0, pi / 2, pi))
    walls(406, 94, cut, not cut)
    part("21-frame", (501.2, 0, 146), (0, pi / 2, 0))
    part("20-spreader", (501.2, 0, 144), (0, -pi / 2, 0))
    for y in (-102, 102):
        wall = box(card, (607.2, y, 144), (200, 4, 200))
        hole(wall, box(black, (607.2, y, 144), (120, 15, 140), 0))
        box(card, (568, y * 1.05, 144), (74, 2, 170))
        for z in (66, 222):
            box(tape, (567, y * 1.07, z), (96, 1, 13))
    box(card, (607.2, 0, 246), (200, 208, 4))
    for x in (390, 484, 696):
        if not cut or x > 500:
            box(tape, (x, 0, 248.4), (17, 209, 0.6))
            box(tape, (x, -104.6, 144), (17, 0.6, 202))
    mask = box(card, (709.2, 0, 144), (4, 208, 208))
    hole(mask, cyl(black, (708, 0, 144), 174, 14, True))
    seal = cyl(black, (713.6, 0, 144), 199, 4.8, True)
    hole(seal, cyl(black, (713, 0, 144), 174, 12, True))


def fan(flat=False):
    """Load both guards, sleeves and 16 square example bridge on their mating faces."""
    fan_start = set(bpy.data.objects)
    for name, x, sign in [
        ("05-grille", 710, 1),
        ("06-inlet", 714.4, 1),
        ("08-motor-16x16", 794.4, 1),
        ("07-outlet", 798.8, 1),
        ("05-grille", 839.2, -1),
    ]:
        part(name, (x, 0, 144), (0, sign * pi / 2, 0))
    cyl(black, (782, 0, 144), 29, 24, True)
    cyl(silver, (768, 0, 144), 8, 11, True)
    box(orange, (764, 0, 144), (6, 149, 13), 3).rotation_euler.x = 0.56
    for k, name in [(-1, "11-near"), (1, "11-far")]:
        part(
            name.replace("11-", "16-") if flat else name,
            (815.8, k * 118, 139.5 if flat else 119.5),
            (pi / 2, 0, pi if k < 0 else 0),
        )
        for z in (57, 231):
            cyl(silver, (792.9, k * 87, z), 5.6, 3, True)
            part("13-backing", (810.8, k * 87, z), (0, pi / 2, 0))
            cyl(silver, (806.9, k * 87, z), 3, 25, True)
            cyl(silver, (818.8, k * 87, z), 4.6, 0.3, True)
        before = set(bpy.data.objects)
        y = k * 98
        box(black, (918, y, -18), (12, 12, 118))
        box(orange, (897, y, 24), (54, 22, 14), 3)
        cyl(black, (876, y, 12.5), 22, 9)
        box(orange, (897, y, -53), (54, 20, 13), 3)
        cyl(silver, (876, y, -52), 8, 40)
        cyl(black, (876, y, -34), 21, 6)
        box(black, (876, y, -83), (19, 18, 33), 4)
        if flat:
            for o in set(bpy.data.objects) - before:
                o.location.z += 40

    for obj in set(bpy.data.objects) - fan_start:
        obj.location.x += 6


def shot(name, eye, target, lens=50):
    """Render one colour photograph-style view of the unpowered assembly."""
    bpy.ops.object.camera_add(location=eye)
    cam = bpy.context.object
    cam.rotation_euler = (
        (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.lens = lens
    cam.data.clip_end = 10000
    s.camera = cam
    for xyz, power, width in [
        ((-150, -420, 890), 10500000, 700),
        ((950, 450, 750), 8000000, 600),
    ]:
        bpy.ops.object.light_add(type="AREA", location=xyz)
        lamp = bpy.context.object
        lamp.data.energy = power
        lamp.data.shape = "DISK"
        lamp.data.size = width
        lamp.rotation_euler = (
            (Vector(target) - Vector(xyz)).to_track_quat("-Z", "Y").to_euler()
        )
    s.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def mini(view):
    """Render the tripod holder with an illustrative 24 mm base-to-gap distance."""
    exploded = view == "mini-parts"
    if not exploded:
        box(card, (200, 0, 42), (400, 208, 4))
        walls(0, 400, True, False)
        lid = box(card, (200, 0, 246), (400, 208, 4))
        hole(lid, cyl(black, (200, 0, 246), 54, 12))
        part("15-roof-beam", (200, 0, 248), (0, 0, pi / 2))
    shift = 55 if exploded else 0
    part("17-mini-wheel", (200, 0, 256 + shift), (0, 0, pi / 2))
    for sign in (-1, 1):
        if not exploded:
            cyl(silver, (200, sign * 50, 260.7), 5.5, 3)
            box(tape, (200, sign * 85, 256.4), (28, 41, 0.7))
            lead(
                [
                    (200, sign * 23.5, 260),
                    (200, sign * 23.5, 243),
                    (200, sign * 24, 140),
                    (200, sign * 21, 122),
                    (200, 0, 120),
                ],
                0.45,
            )
        cyl(silver, (200 + sign * 16, 0, 260.7 + shift * 1.32), 5.5, 3)
        cyl(silver, (200 + sign * 16, 0, 251.2 + shift * 1.32), 3, 16)
    part("19-shim-8", (200, 0, 248 + shift * 0.47), (0, 0, pi / 2))
    stem = part("18-tripod", (200, 0, 168), (0, 0, pi / 2))
    if exploded:
        hole(stem, box(black, (200, -20, 208), (60, 40, 84), 0))
    cyl(silver, (200, 0, 173.2), 14, 4)
    cyl(silver, (200, 0, 168.2), 6.35, 6)
    z = 168 - (14 if exploded else 0)
    cyl(black, (200, 0, z - 7), 43, 14)
    cyl(black, (200, 0, z - 40.5), 43, 13)
    for a in range(4):
        cyl(
            black,
            (200 + 19 * math.cos(a * pi / 2), 19 * math.sin(a * pi / 2), z - 24),
            2.7,
            20,
        )
    box(white, (178.45, 0, z - 7), (1, 3, 9), 0.1)
    if view == "mini-top":
        shot(view, (200, -90, 594), (200, 0, 256), 62)
    elif exploded:
        shot(view, (8, -518, 366), (200, 0, 220), 49)
    else:
        shot(view, (-105, -550, 310), (200, 0, 175), 52)


def overhead(view):
    """Show the alternative roof-mounted setup with a completely flat floor."""
    close = view == "roof-detail"
    cut = view != "roof"
    box(card, (200, 0, 42), (400, 208, 4))
    box(card, (453, 0, 42), (94, 208, 4))
    box(card, (607.2, 0, 42), (200, 208, 4))
    if close:
        walls(0, 400, True, False)
    else:
        duct(True)
        if not cut:
            part("21-frame", (-6, 0, 146), (0, pi / 2, 0))
            box(card, (200, -102, 144), (400, 4, 200))
            box(card, (453, -102, 144), (94, 4, 200))
            for x in (25, 380, 470):
                box(tape, (x, -104.5, 144), (17, 0.5, 200))
        box(card, (453, 0, 246), (94, 208, 4))
        fan(True)
    lid = box(card, (200, 0, 246), (400, 208, 4))
    hole(lid, cyl(black, (200, 0, 246), 54, 12))
    part("15-roof-beam", (200, 0, 248), (0, 0, pi / 2))
    part("14-roof-wheel", (200, 0, 259.2), (pi, 0, -pi / 2))
    for sign in (-1, 1):
        cyl(silver, (200, sign * 50, 260.7), 5.5, 3)
        box(tape, (200, sign * 85, 256.4), (28, 41, 0.7))
        if not cut or sign == 1:
            box(tape, (200, sign * 105, 235), (28, 1, 43))
    for z, dia, h, mat in [
        (154, 3, 42, silver),
        (164, 9, 5, black),
        (158.5, 42, 2, silver),
        (124.25, 43, 8.5, black),
        (109.5, 43, 21, white),
        (98, 42, 2, silver),
    ]:
        cyl(mat, (200, 0, z), dia, h)
    cyl(black, (200, 0, 176.5), 18, 3)
    box(black, (209, 0, 176.5), (4, 5, 4))
    for y in (-1, 1):
        lead(
            [
                (200, 21 * y, 261),
                (200, 21 * y, 246),
                (200, 24 * y, 175),
                (200, 24 * y, 118),
                (200, 20 * y, 96),
                (200, 0, 95),
            ],
            0.55,
        )
    lead(
        [
            (200, 0, 200),
            (200, 0, 260),
            (198, 5, 295),
            (163, 64, 310),
            (64, 92, 273),
            (-25, 118, 208),
        ]
    )
    if close:
        shot(view, (69, -343, 194), (200, 0, 173), 40)
    elif cut:
        shot(view, (-234, -1160, 454), (405, 0, 150), 46)
    else:
        shot(view, (-392, -1080, 660), (458, 0, 155), 46)


def render(name):
    """Position the assembly on the same 460 deep bench for each view."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    if name != "under":
        box(desk, (-94, 0, -15), (1988, 620, 30), 3)
    box(white, (200, 0, -740), (15000, 15000, 10))
    if name == "spreader":
        part("20-spreader", (0, 0, 0))
        shot(name, (124, -310, 355), (0, -14, 0), 41)
    elif name.startswith("mini-"):
        next(
            o
            for o in bpy.data.objects
            if o.type == "MESH" and o.active_material == desk
        ).location.z += 40
        mini(name)
    elif name.startswith("roof"):
        desk_top = next(
            o
            for o in bpy.data.objects
            if o.type == "MESH" and o.active_material == desk
        )
        desk_top.location.z += 40
        overhead(name)
    elif name == "starter":
        base(400, False)
        walls(0, 400, False, False)
        lid = box(card, (200, 135, 343), (400, 208, 4))
        lid.rotation_euler.x = 1.26
        box(tape, (200, 102, 244), (397, 13, 2))
        shot(name, (-530, -362, 1010), (190, 0, 205), 35)
    elif name == "closed":
        base(400, False)
        walls(0, 400)
        for x in (-2, 402):
            box(card, (x, 0, 144), (4, 208, 208))
            for y in (-94, 94):
                box(tape, (x - 2.25 if x < 0 else x + 2.25, y, 144), (0.5, 20, 208))
        shot(name, (-422, -592, 467), (180, 0, 112), 49)
    elif name == "under":
        base(400)
        shot(name, (-125, -331, -592), (200, 0, 24), 43)
    elif name == "mount":
        base(400, True, True)
        shot(name, (-90, -637, 234), (195, 0, 115), 48)
    elif name in ("honeycomb", "frame", "grid"):
        walls(0, 400)
        if name in ("frame", "grid"):
            desk_top = next(
                o
                for o in bpy.data.objects
                if o.type == "MESH" and o.active_material == desk
            )
            desk_top.location.z += 40
            box(card, (200, 0, 42), (400, 208, 4))
            part(
                "21-frame" if name == "frame" else "22-grid",
                (-85, 0, 146),
                (0, pi / 2, 0),
            )
            shot(name, (-426, -492, 382), (38, 0, 125), 38)
        else:
            base(400)
            part("21-frame", (-6, 0, 146), (0, pi / 2, 0))
            part("12-honeycomb", (1, 0, 144), (0, pi / 2, 0))
            shot(name, (-545, -256, 285), (135, 0, 131), 44)
    else:
        base(707.2)
        duct(name == "inside")
        fan()
        if name == "rear":
            shot(name, (1360, -540, 350), (805, 0, 100), 44)
        elif name == "inside":
            shot(name, (-374, -1030, 627), (416, 0, 111), 43)
        else:
            shot(name, (-392, -1080, 583), (458, 0, 104), 46)


if __name__ == "__main__":
    for view in sys.argv[1:] or [
        "spreader",
        "frame",
        "grid",
        "mini-swap",
        "mini-parts",
        "mini-top",
        "roof",
        "roof-cut",
        "roof-detail",
        "whole",
        "inside",
        "starter",
        "rear",
        "mount",
        "honeycomb",
        "under",
        "closed",
    ]:
        render(view)
