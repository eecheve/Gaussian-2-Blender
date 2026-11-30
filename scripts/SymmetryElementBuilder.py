"""
Draws one symmetry element in the scene:
  rotation axis Cn   - cylinder through the center with an arrow cone at one
                       end (counterclockwise seen from the arrow tip)
  mirror plane sigma - thin semi-transparent disk
  inversion i        - small sphere at the center
  improper axis Sn   - axis with arrow plus a semi-transparent disk for the
                       plane of the reflection step
Every part is parented to one Empty at the molecule's center, so the whole
element can grow in by scaling that Empty (SymmetryAnimator).
"""

import bpy
from mathutils import Vector

AXIS_RADIUS = 0.05          # Å (bonds are 0.06)
ARROW_RADIUS = 0.16
ARROW_LENGTH = 0.45
AXIS_OVERHANG = 0.6         # Å beyond the molecule on each side
INVERSION_MARKER_RADIUS = 0.18
PLANE_ALPHA = 0.30
DISK_VERTICES = 64
RIM_RADIUS = 0.03           # opaque ring around planes: visible even edge-on

# RGBA. Yellow is kept free for the tracer's destination highlight.
AXIS_COLORS = {
    2: (0.90, 0.10, 0.10, 1.0),   # red
    3: (0.10, 0.75, 0.20, 1.0),   # green
    4: (0.15, 0.35, 0.95, 1.0),   # blue
    5: (1.00, 0.50, 0.00, 1.0),   # orange
    6: (0.60, 0.20, 0.85, 1.0),   # purple
}
OTHER_AXIS_COLOR = (0.10, 0.70, 0.70, 1.0)     # teal: C7 and higher, C_inf
IMPROPER_COLOR = (0.95, 0.25, 0.65, 1.0)       # pink: Sn
PLANE_COLOR = (0.55, 0.80, 1.00, PLANE_ALPHA)  # light blue: sigma
INVERSION_COLOR = (1.0, 1.0, 1.0, 1.0)         # white: i


def make_material(name, rgba):
    """Node-based material (exports colour and transparency to glTF/FBX/USD)."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    principled = material.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = rgba
    principled.inputs["Alpha"].default_value = rgba[3]
    principled.inputs["Roughness"].default_value = 0.5
    material.diffuse_color = rgba
    if rgba[3] < 1.0:
        material.blend_method = "BLEND"
    return material


def element_color(element):
    if element["type"] == "sigma":
        return PLANE_COLOR
    if element["type"] == "i":
        return INVERSION_COLOR
    if element["type"] == "S":
        return IMPROPER_COLOR
    return AXIS_COLORS.get(element["order"], OTHER_AXIS_COLOR)


def orient_z_to(scene_object, direction):
    """Rotates an object so its local +Z points along ``direction``."""
    scene_object.rotation_mode = "QUATERNION"
    scene_object.rotation_quaternion = Vector(direction).to_track_quat("Z", "Y")


def new_root(name, center):
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.location = center
    bpy.context.scene.collection.objects.link(root)
    return root


def attach(part, root):
    """Parents ``part`` to ``root`` keeping its current world placement."""
    bpy.context.view_layer.update()
    part.parent = root
    part.matrix_parent_inverse = root.matrix_world.inverted()


def add_cylinder(name, center, direction, length, radius, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=length, location=center)
    cylinder = bpy.context.object
    cylinder.name = name
    orient_z_to(cylinder, direction)
    cylinder.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return cylinder


def add_arrow(name, tip_base, direction, material):
    """Cone whose base sits at ``tip_base`` and points along ``direction``."""
    location = Vector(tip_base) + Vector(direction).normalized() * (ARROW_LENGTH / 2.0)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=ARROW_RADIUS, radius2=0.0,
                                    depth=ARROW_LENGTH, location=location)
    cone = bpy.context.object
    cone.name = name
    orient_z_to(cone, direction)
    cone.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return cone


def add_disk(name, center, normal, radius, material):
    """
    :return: [disk, rim]. A flat disk has no thickness, so seen edge-on it
             would vanish; the thin opaque rim still shows the plane as a line.
    """
    bpy.ops.mesh.primitive_circle_add(vertices=DISK_VERTICES, radius=radius,
                                      fill_type="NGON", location=center)
    disk = bpy.context.object
    disk.name = name
    orient_z_to(disk, normal)
    disk.data.materials.append(material)

    rim_color = material.diffuse_color
    rim_material = make_material(material.name + "_rim", (rim_color[0], rim_color[1], rim_color[2], 1.0))
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=RIM_RADIUS,
                                     major_segments=DISK_VERTICES, minor_segments=8,
                                     location=center)
    rim = bpy.context.object
    rim.name = name + "_rim"
    orient_z_to(rim, normal)
    rim.data.materials.append(rim_material)
    bpy.ops.object.shade_smooth()
    return [disk, rim]


def add_marker(name, center, material):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=INVERSION_MARKER_RADIUS, location=center)
    marker = bpy.context.object
    marker.name = name
    marker.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return marker


def build_element(element, center, molecule_radius):
    """
    :param element: one entry of SymmetryElements.classes_for_result.
    :param center: Vector, the molecule's center (operations are about it).
    :param molecule_radius: (float) Å, center to the farthest atom surface.
    :return: (root Empty, list of every object created).
    """
    name = element["name"]
    center = Vector(center)
    material = make_material(f"T2B_symmetry_{name}", element_color(element))
    root = new_root(f"T2B_{name}_element", center)
    parts = []
    half_length = molecule_radius + AXIS_OVERHANG

    if element["type"] in ("C", "S"):
        axis = Vector(element["axis"]).normalized()
        parts.append(add_cylinder(f"T2B_{name}_axis", center, axis, 2.0 * half_length,
                                  AXIS_RADIUS, material))
        parts.append(add_arrow(f"T2B_{name}_arrow", center + axis * half_length, axis, material))
        if element["type"] == "S":
            disk_material = make_material(f"T2B_symmetry_{name}_plane", PLANE_COLOR)
            parts.extend(add_disk(f"T2B_{name}_plane", center, axis, molecule_radius, disk_material))
    elif element["type"] == "sigma":
        parts.extend(add_disk(f"T2B_{name}_plane", center, Vector(element["axis"]),
                              molecule_radius + AXIS_OVERHANG / 2.0, material))
    elif element["type"] == "i":
        parts.append(add_marker(f"T2B_{name}_center", center, material))

    for part in parts:
        attach(part, root)
    return root, parts
