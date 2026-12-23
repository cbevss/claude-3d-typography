"""Blender bindings for dimensional type: one glyph to one clean, pivoted mesh object.

Imported by build_title.py; needs bpy. Text is built lying in XY, then turned so that the front
face looks along -Y, X runs along the line and Z is up.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix

UP = Matrix.Rotation(math.radians(90), 4, "X")


def load_font(path: str | None):
    """A VectorFont from a file, or Blender's built-in Bfont when no path is given."""
    if path:
        return bpy.data.fonts.load(path, check_existing=True)
    probe = bpy.data.curves.new("probe", "FONT")
    font = probe.font
    bpy.data.curves.remove(probe)
    return font


def text_mesh(body: str, font, size: float = 1.0, *, extrude=0.0, bevel=0.0, offset=0.0,
              bevel_resolution=3, curve_resolution=12):
    """Evaluated mesh of a text object with its origin at the start of the baseline."""
    curve = bpy.data.curves.new("glyph", "FONT")
    curve.body = body
    curve.font = curve.font_bold = curve.font_italic = curve.font_bold_italic = font
    curve.size = size
    curve.align_x = "LEFT"
    curve.align_y = "TOP_BASELINE"
    curve.extrude = extrude
    curve.bevel_depth = bevel
    curve.offset = offset
    curve.bevel_resolution = bevel_resolution
    curve.resolution_u = curve_resolution
    if hasattr(curve, "fill_solver"):  # 5.x: constrained Delaunay handles self-intersecting outlines
        curve.fill_solver = "CDT"
        curve.fill_rule = "NONZERO"
    obj = bpy.data.objects.new("glyph", curve)
    bpy.context.scene.collection.objects.link(obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    return mesh


def extent(mesh):
    """((min x, min y, min z), (max x, max y, max z)) or None for an empty mesh."""
    if not mesh.vertices:
        return None
    columns = list(zip(*(v.co for v in mesh.vertices)))
    return tuple(map(min, columns)), tuple(map(max, columns))


def measure(body: str, font):
    mesh = text_mesh(body, font)
    box = extent(mesh)
    bpy.data.meshes.remove(mesh)
    return box


def pen_positions(text: str, font) -> list[float]:
    """Blender's own pen position of every character at size 1 (no font kerning).

    A sentinel glyph is set after each prefix; where it lands is where the next glyph starts.
    """
    base = measure("I", font)[1][0]
    return [measure(text[:i] + "I", font)[1][0] - base for i in range(len(text))]


def weld(mesh, distance: float) -> int:
    """Join the separate cap, bevel and side strips; return the count of non-manifold edges left."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=distance)
    bad = sum(1 for edge in bm.edges if not edge.is_manifold)
    bm.to_mesh(mesh)
    bm.free()
    return bad


def shade(mesh, materials, smooth_angle: float = 35.0) -> None:
    """Flat front and back caps, smooth bevel and walls, material slot by face direction."""
    mesh.materials.clear()
    for material in materials:
        mesh.materials.append(material)
    mesh.set_sharp_from_angle(angle=math.radians(smooth_angle))
    for polygon in mesh.polygons:
        facing = polygon.normal.z  # still in text space here
        if abs(facing) > 0.999:
            polygon.use_smooth = False
            polygon.material_index = 0 if facing > 0 else 2
        else:
            polygon.use_smooth = True
            polygon.material_index = 1 if abs(facing) > 0.05 else 2


def remeshed(mesh, voxel: float):
    """Uniform closed topology for bending and displacement. Rounds off edges below `voxel`."""
    obj = bpy.data.objects.new("remesh", mesh)
    bpy.context.scene.collection.objects.link(obj)
    modifier = obj.modifiers.new("voxel", "REMESH")
    modifier.mode = "VOXEL"
    modifier.voxel_size = voxel
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return result


def non_manifold(mesh) -> int:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    count = sum(1 for edge in bm.edges if not edge.is_manifold)
    bm.free()
    return count


def build_letters(text: str, font, *, cap_height: float, depth: float, bevel: float, materials,
                  offset: float = 0.0, bevel_resolution: int = 3, curve_resolution: int = 12,
                  layout: dict | None = None, voxel: float | None = None, tracking: float = 0.0):
    """Create one object per visible character under an empty. Returns (root, objects, report).

    cap_height, depth (front to back), bevel and offset are in scene units. With offset 0 each
    stroke gains twice the bevel; offset=-bevel keeps the designed weight but can fold the outline
    at tight joins, which the report shows as non-manifold edges. With a layout from fontmetrics.py the font's
    kerning is used; without one, Blender's own unkerned advances are.
    """
    cap_box = measure("H", font)
    if not cap_box or cap_box[1][1] <= 0:
        raise ValueError("the font draws no H, which is used to set the cap height; use a font with capitals")
    size = cap_height / cap_box[1][1]
    extrude = depth / 2 - bevel
    if extrude < 0:
        raise ValueError("bevel is more than half the depth")

    if layout:
        if layout["text"] != text:
            raise ValueError("layout was made for different text; run fontmetrics.py layout again")
        if not layout["reference"]:
            raise ValueError("the layout has no cap height reference: its font has no H")
        unit = cap_height / layout["reference"]["y_max"]
        placed = [(g["char"], g["word"], g["x"] * unit) for g in layout["letters"]]
    else:
        pens = pen_positions(text, font)
        placed, word = [], 0
        extra = tracking / 1000.0 * cap_height * 1.4  # about 1.4 cap heights to an em
        for i, ch in enumerate(text):
            if ch.isspace():
                word += 1
            else:
                placed.append((ch, word, pens[i] * size + extra * i))

    root = bpy.data.objects.new("title", None)
    bpy.context.scene.collection.objects.link(root)
    objects, report = [], []
    for index, (char, word, pen) in enumerate(placed):
        mesh = text_mesh(char, font, size, extrude=extrude, bevel=bevel, offset=offset,
                         bevel_resolution=bevel_resolution, curve_resolution=curve_resolution)
        if not mesh.vertices:
            raise ValueError(f"the font draws nothing for {char!r}")
        open_edges = weld(mesh, size * 1e-5)
        if voxel:
            mesh = remeshed(mesh, voxel)
            open_edges = non_manifold(mesh)
        shade(mesh, materials)
        low, high = extent(mesh)
        centre = (low[0] + high[0]) / 2
        mesh.transform(UP @ Matrix.Translation((-centre, 0, 0)))  # pivot: baseline, mid-glyph, mid-depth
        obj = bpy.data.objects.new(f"glyph_{index:02d}", mesh)
        obj.parent = root
        obj.location = (pen + centre, 0, 0)
        obj["glyph_index"] = index
        obj["glyph_word"] = word
        obj["glyph_char"] = char
        obj["cap_height"] = cap_height
        bpy.context.scene.collection.objects.link(obj)
        objects.append(obj)
        report.append({"index": index, "char": char, "word": word, "x": round(pen, 5),
                       "left": round(pen + low[0], 5), "right": round(pen + high[0], 5),
                       "bottom": round(low[1], 5), "top": round(high[1], 5),
                       "depth": round(high[2] - low[2], 5), "vertices": len(mesh.vertices),
                       "non_manifold_edges": open_edges})

    if not objects:
        raise ValueError("nothing to build: the text has no visible characters")
    left = min(r["left"] for r in report)
    right = max(r["right"] for r in report)
    shift = (left + right) / 2
    for obj, record in zip(objects, report):
        obj.location.x -= shift
        for key in ("x", "left", "right"):
            record[key] = round(record[key] - shift, 5)
    return root, objects, {"cap_height": cap_height, "blender_size": round(size, 5), "width": round(right - left, 5),
                           "extrude": round(extrude, 5), "bevel_depth": bevel, "offset": offset,
                           "kerning": bool(layout and layout["kerning"]), "letters": report}
