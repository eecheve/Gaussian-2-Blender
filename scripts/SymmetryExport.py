"""
Symmetry tab, "export" row: what other programs need to show and replay the
symmetry elements of a molecule without one animated 3D file per operation.

  all elements in one file -> <name>_elements.glb: the molecule plus every
      symmetry element (each plane, axis, improper axis and the inversion
      center) as its own named object, with the element's data attached as
      glTF "extras" (custom properties), so a viewer can show or hide them
      one at a time.
  export motion data       -> a "motion" section in <name>_symmetry.json: for
      each element, the operation's matrix and the exact timeline T2B's own
      animations use (SymmetryAnimator), so a viewer can replay the
      animation on its own copy of the molecule.

Both use SymmetryElements.elements_for_result: one entry per ELEMENT, named
after the atoms it leaves in place and the atoms it moves
(sigma_C01,H02,H03_x_H04-H05, C3_C01,H02_x_H03-H04-H05, ...).

WHY THE NAME IS ALSO IN THE EXTRAS
==================================
Blender object names stop at 63 characters, and an element of a larger
molecule (benzene's planes list 12 atoms) can be longer. The object then gets
a shortened, still unique name and the full name is always in the extras as
"element", so a program should read the extras rather than the node name.
"""

import os

import bpy

import SymmetryElementBuilder
import SymmetryAnimator
import GhostBuilder

MAX_OBJECT_NAME = 63
MOTION_KIND = {"C": "rotate", "sigma": "reflect", "i": "invert", "S": "rotate_reflect"}
PART_SUFFIXES = ("_plane_rim", "_plane", "_axis", "_arrow", "_center")


def element_record(element):
    """The geometry and naming of one element (no motion), as written to JSON and to the extras."""
    record = {
        "element": element["name"],
        "type": element["type"],
        "order": element["order"],
        "class": element["class"],
        "axis_or_normal": element["axis"],
        "angle_deg": round(element["angle_deg"], 4),
        "on": list(element["on"]),
        "moved": ["-".join(group) for group in element["moved"]],
    }
    if element["type"] == "sigma":
        record["plane_kind"] = element.get("plane_kind", "")
    return record


def timeline(element):
    """Frame plan of T2B's own animation of this element (SymmetryAnimator), at 24 fps."""
    start = SymmetryAnimator.GROW_END
    kind = element["type"]
    plan = {"fps": 24,
            "grow": [SymmetryAnimator.GROW_START, SymmetryAnimator.GROW_END],
            "grow_interpolation": "bezier"}
    if kind == "C":
        end = start + SymmetryAnimator.ROTATION_FRAMES
        plan.update({"rotate": [start, end], "interpolation": "bezier"})
    elif kind in ("sigma", "i"):
        end = start + SymmetryAnimator.REFLECTION_FRAMES
        plan.update({"squash": [start, end], "interpolation": "linear"})
    else:
        turned = start + SymmetryAnimator.ROTATION_FRAMES
        end = turned + SymmetryAnimator.REFLECTION_FRAMES
        plan.update({"rotate": [start, turned], "squash": [turned, end], "interpolation": "linear"})
    plan["operation"] = [start, end]
    plan["hold"] = [end, end + SymmetryAnimator.HOLD_FRAMES]
    plan["last_frame"] = end + SymmetryAnimator.HOLD_FRAMES
    return plan


def motion_record(element, labels):
    record = element_record(element)
    record.update({
        "motion": MOTION_KIND[element["type"]],
        "matrix": element["matrix"],
        "timeline": timeline(element),
        "tracer": None,
    })
    if element["tracer"] is not None:
        record["tracer"] = {"atom": labels[element["tracer"]],
                            "destination": labels[element["destination"]]}
    return record


def motion_conventions():
    """How to read the motion entries; written once per file."""
    return {
        "center": "every operation is about 'center' (the center of mass), in the input file's frame (Angstrom)",
        "matrix": "3x3, applied to atom positions relative to 'center'; for C and S it is the "
                  "360/n turn counterclockwise about +axis_or_normal (right-hand rule)",
        "rotate": "turn a ghost copy of the molecule about axis_or_normal by angle_deg over the 'rotate' frames",
        "reflect": "scale the ghost along the plane normal from +1 to -1 over the 'squash' frames, "
                   f"never 0 on a frame (+{SymmetryAnimator.SCALE_SKIP} then -{SymmetryAnimator.SCALE_SKIP} "
                   "on the two middle frames)",
        "invert": "the same squash along all three axes",
        "rotate_reflect": "the turn, then the squash along the axis (reflection through the plane "
                          "perpendicular to the axis)",
        "grow": f"the element grows from scale {SymmetryAnimator.HIDDEN_SCALE} to 1 over the 'grow' frames",
        "tracer": "when the operation ends, the destination atom is highlighted (#ffd700)",
        "ghost": {"alpha": GhostBuilder.GHOST_ALPHA, "scale": GhostBuilder.GHOST_SCALE},
        "element_colors": {
            "C2": "#e61a1a", "C3": "#1abf33", "C4": "#2659f2", "C5": "#ff8000", "C6": "#9933d9",
            "C7+ and Cinf": "#1ab3b3", "S": "#f240a6", "sigma": "#8cccff (alpha 0.30)", "i": "#ffffff",
        },
    }


def short_object_name(name, index, taken):
    """Blender keeps 63 characters: shorten long names, keep them unique."""
    if len(name) <= MAX_OBJECT_NAME and name not in taken:
        return name
    suffix = f"_{index + 1}"
    short = name[:MAX_OBJECT_NAME - len(suffix)] + suffix
    print(f"Symmetry: element name longer than {MAX_OBJECT_NAME} characters - object '{short}', "
          f"full name in its extras: {name}")
    return short


def shared_material(part, cache):
    """One material per colour instead of one per element (smaller file, same look)."""
    for slot in part.material_slots:
        material = slot.material
        if material is None:
            continue
        key = tuple(round(value, 3) for value in material.diffuse_color)
        if key in cache:
            slot.material = cache[key]
            if material.users == 0:
                bpy.data.materials.remove(material)
        else:
            cache[key] = material
            material.name = "symmetry_" + "_".join(f"{int(v * 255):02x}" for v in key)


def shared_mesh(part, cache):
    """
    Every plane disk (and rim, axis rod, arrow) of one molecule has the same
    shape and differs only in its orientation, which lives on the object. So
    one mesh serves them all, and glTF stores it once.
    """
    if part.type != "MESH":
        return
    mesh = part.data
    key = (part.name.rsplit("_", 1)[-1], len(mesh.vertices),
           tuple(round(value, 4) for value in part.dimensions))
    if key in cache:
        part.data = cache[key]
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    else:
        cache[key] = mesh


def build_elements_file(elements, center, radius, folder, output_name):
    """
    Adds every element to the scene, exports molecule + elements to
    <folder>/<output_name>_elements.glb (glTF extras on), then removes them again.

    :return: the path written.
    """
    created, cache, taken, meshes = [], {}, set(), {}
    for index, element in enumerate(elements):
        root, parts = SymmetryElementBuilder.build_element(element, center, radius)
        object_name = short_object_name(element["name"], index, taken)
        taken.add(object_name)
        root.name = object_name
        part_base = f"{object_name[:40]}_{index + 1}"
        for part in parts:
            for suffix in PART_SUFFIXES:
                if part.name.endswith(suffix):
                    part.name = part_base + suffix
                    break
            shared_material(part, cache)
            shared_mesh(part, meshes)
        for key, value in element_record(element).items():
            if value is None:
                continue
            root[key] = value
        created.append(root)
        created.extend(parts)

    path = os.path.join(folder, f"{output_name}_elements.glb")
    bpy.ops.object.select_all(action='SELECT')
    if bpy.context.selected_objects:
        bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_materials='EXPORT',
                              export_animations=False, export_extras=True)
    bpy.ops.object.select_all(action='DESELECT')

    for scene_object in created:
        if scene_object.name in bpy.data.objects:
            data = scene_object.data
            bpy.data.objects.remove(scene_object)
            if data is not None and isinstance(data, bpy.types.Mesh) and data.users == 0:
                bpy.data.meshes.remove(data)
    for material in cache.values():
        if material.users == 0:
            bpy.data.materials.remove(material)
    print(f"Symmetry: {len(elements)} element(s) in one file - {path}")
    return path
