"""
Symmetry mode: detects the molecule's point group and makes one animation
per class of symmetry operations (Symmetry tab).

For the built molecule:
  1. detection in a separate, time-limited process      - SymmetryRunner
  2. classes, geometry, atom mappings                     - SymmetryElements
  3. summary <name>_symmetry.json in output/<name>/
  4. for each class the user asked for:
       element visual (axis, plane, ...)                  - SymmetryElementBuilder
       ghosts + their Empties                             - GhostBuilder
       destination highlight (yellow)                     - AtomHighlighter
       keyframes                                          - SymmetryAnimator
       export (3D) or render frames (images)              - callback from Main_Body
       remove everything added for that class
Output: output/<name>/<name>_<class>.glb (or .fbx/.usdz), or with "render
as image" output/<name>/<name>_<class>/<name>_<class>_000.png ...

Export row (each independent; defaults keep the behaviour above):
  animation_files (on)  - the per-class animations above
  elements_file  (off)  - output/<name>/<name>_elements.glb, every element as
                          its own named object (SymmetryExport)
  motion_data    (off)  - a "motion" section in <name>_symmetry.json, one
                          entry per element (SymmetryExport)
"""

import json
import os

import bpy
from mathutils import Vector

import SymmetryRunner
import SymmetryElements
import SymmetryElementBuilder
import GhostBuilder
import SymmetryAnimator
import AtomHighlighter
import SymmetryExport

DESTINATION_COLOR = "#ffd700"     # yellow highlight on the tracer's destination
TYPE_FOR_OPTION = {"C": "rotations", "sigma": "mirror_planes", "i": "inversion", "S": "improper_rotations"}


def molecule_radius(scene, center):
    """Center to the farthest bounding-box corner of any mesh (atom surfaces included)."""
    radius = 0.0
    for scene_object in scene.objects:
        if scene_object.type != "MESH":
            continue
        for corner in scene_object.bound_box:
            distance = (scene_object.matrix_world @ Vector(corner) - center).length
            radius = max(radius, distance)
    return radius


def wanted(element, settings):
    option = TYPE_FOR_OPTION.get(element["type"])
    return bool(settings.get(option, True))


def write_summary(path, result, classes, labels, settings, input_name, elements=None):
    """Point group, classes, geometry and atom mappings (by atom label) for later use."""
    entries = []
    for element in classes:
        mapping = {}
        for index in range(len(element["mapping"])):
            mapping[labels[index]] = labels[element["mapping"][index]]
        tracer = None
        if element["tracer"] is not None:
            tracer = {"atom": labels[element["tracer"]], "destination": labels[element["destination"]]}
        entries.append({
            "name": element["name"], "operation": element["label"], "type": element["type"],
            "order": element["order"], "operations_in_class": element["size"],
            "axis_or_normal": element["axis"], "all_axes_or_normals": element["axes"],
            "angle_deg": round(element["angle_deg"], 4), "matrix": element["matrix"],
            "atom_mapping": mapping, "tracer": tracer,
        })
    summary = {
        "source": input_name,
        "point_group": result["point_group"],
        "center": [float(value) for value in result["center"]],
        "tolerance_angstrom": settings.get("tolerance", 0.15),
        "coordinate_frame": "input file coordinates, Angstrom",
        "classes": entries,
        "detected_with": "pymatgen PointGroupAnalyzer (MIT), Ong et al., Comput. Mater. Sci. 68 (2013) 314",
    }
    if elements is not None and (settings.get("elements_file") or settings.get("motion_data")):
        # One entry per element; "element" is also the object name in <name>_elements.glb
        # (shortened there if longer than 63 characters - see SymmetryExport).
        summary["elements"] = [SymmetryExport.element_record(element) for element in elements]
    if elements is not None and settings.get("motion_data"):
        summary["motion"] = {
            "conventions": SymmetryExport.motion_conventions(),
            "elements": [SymmetryExport.motion_record(element, labels) for element in elements],
        }
    with open(path, "w", encoding="utf-8") as summary_file:
        json.dump(summary, summary_file, indent=2)


def remove_objects(objects, materials):
    for scene_object in objects:
        if scene_object.name in bpy.data.objects:
            data = scene_object.data
            bpy.data.objects.remove(scene_object)
            if data is not None and isinstance(data, bpy.types.Mesh) and data.users == 0:
                bpy.data.meshes.remove(data)
    for material in materials:
        if material.name in bpy.data.materials and material.users == 0:
            bpy.data.materials.remove(material)


def run(settings, names_and_pos, output_folder, output_name, input_name, deliver_class):
    """
    :param settings: Symmetry tab settings ({"tolerance", "rotations", ..., "show_elements", "trace"}).
    :param names_and_pos: {"C01": Vector, ...} atom labels and positions, file order.
    :param output_folder: the user's output folder; a subfolder <output_name> is made.
    :param deliver_class: function(folder, file_name, frame_info) that exports the scene
                          or renders images; frame_info = (start, end, last) frames.
    """
    scene = bpy.context.scene
    labels = list(names_and_pos.keys())
    symbols = []
    coordinates = []
    for label in labels:
        symbol = ""
        for character in label:
            if character.isalpha():
                symbol += character
        symbols.append(symbol)
        position = names_and_pos[label]
        coordinates.append([position.x, position.y, position.z])

    print(f"Symmetry: detecting the point group of {len(labels)} atoms ...")
    result = SymmetryRunner.detect_symmetry(symbols, coordinates, settings.get("tolerance", 0.15))
    if result is None:
        return
    classes = SymmetryElements.classes_for_result(result, coordinates, symbols)
    print(f"Symmetry: point group {result['point_group']}, {len(classes)} class(es) of operations.")

    elements = None
    if settings.get("elements_file") or settings.get("motion_data"):
        try:
            elements = [element for element in
                        SymmetryElements.elements_for_result(result, classes, coordinates, symbols, labels)
                        if wanted(element, settings)]
            print(f"Symmetry: {len(elements)} symmetry element(s).")
        except Exception as error:          # never lose the class animations over the extras
            print(f"Symmetry: could not list the individual elements ({error}) - "
                  "no elements file or motion data.")
            elements = None

    folder = os.path.join(output_folder, output_name)
    os.makedirs(folder, exist_ok=True)
    write_summary(os.path.join(folder, f"{output_name}_symmetry.json"), result, classes,
                  labels, settings, input_name, elements)
    if not classes:
        print("Symmetry: no symmetry operations besides the identity (C1) - nothing to animate.")

    center = Vector(result["center"])
    radius = molecule_radius(scene, center)
    animation_classes = classes if settings.get("animation_files", True) else []
    for element in animation_classes:
        if not wanted(element, settings):
            continue
        print(f"Symmetry: animating {element['name']} ...")
        element_root = None
        parts = []
        if settings.get("show_elements", True):
            element_root, parts = SymmetryElementBuilder.build_element(element, center, radius)
        axis = element["axis"] if element["axis"] is not None else (0.0, 0.0, 1.0)
        orientation, motion, ghosts, ghost_materials = GhostBuilder.build_ghosts(
            scene, center, axis, element["name"])

        highlight = None
        if settings.get("trace", True) and element["destination"] is not None:
            highlight = AtomHighlighter.highlight_atom(labels[element["destination"]],
                                                       outline_color=DESTINATION_COLOR)
        frame_info = SymmetryAnimator.animate_operation(element, element_root, motion, highlight)

        deliver_class(folder, f"{output_name}_{element['name']}", frame_info,
                      {"point_group": result["point_group"], "element": element["name"],
                       "axis_or_normal": element["axis"]})

        created = [orientation, motion] + parts + ghosts
        if element_root is not None:
            created.append(element_root)
        materials = list(ghost_materials)
        for part in parts:
            for slot in part.material_slots:
                if slot.material is not None and slot.material not in materials:
                    materials.append(slot.material)
        if highlight is not None:
            created.append(highlight)
            for slot in highlight.material_slots:
                if slot.material is not None:
                    materials.append(slot.material)
        remove_objects(created, materials)
        scene.frame_set(0)
    if settings.get("elements_file") and elements is not None:
        scene.frame_set(0)
        SymmetryExport.build_elements_file(elements, center, radius, folder, output_name)
    print(f"Symmetry: done - files in {folder}")
