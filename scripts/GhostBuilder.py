"""
Transparent copies ("ghosts") of the molecule that perform a symmetry
operation.

Two Empties at the molecule's center carry the ghosts:
  orientation Empty - fixed; its local +Z points along the element's axis
                      (or the plane's normal)
  motion Empty      - child of the orientation Empty; SymmetryAnimator
                      keyframes only this one (rotation about its local Z,
                      scale along Z for a reflection, scale on all axes for
                      inversion)
so every operation is a few keyframes on a single object, which exports
cleanly to glTF/FBX/USD.

Ghosts are 5% larger than the real atoms: a transparent copy exactly on top
of an opaque atom would flicker in renders (z-fighting).
"""

import bpy
from mathutils import Vector

GHOST_ALPHA = 0.35
GHOST_SCALE = 1.05


def molecule_objects(scene):
    """Atoms and bonds currently in the scene (meshes; highlights and T2B_ helper objects excluded)."""
    found = []
    for scene_object in scene.objects:
        if scene_object.type != "MESH":
            continue
        if "*highlight" in scene_object.name or scene_object.name.startswith("T2B_"):
            continue
        found.append(scene_object)
    return found


def ghost_material(original, cache):
    """Transparent version of an atom/bond material (one per original material)."""
    if original is None:
        return None
    if original.name in cache:
        return cache[original.name]
    color = original.diffuse_color
    material = bpy.data.materials.new(f"T2B_ghost_{original.name}")
    material.use_nodes = True
    principled = material.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    principled.inputs["Alpha"].default_value = GHOST_ALPHA
    material.diffuse_color = (color[0], color[1], color[2], GHOST_ALPHA)
    material.blend_method = "BLEND"
    cache[original.name] = material
    return material


def new_empty(name, location):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    empty.location = location
    bpy.context.scene.collection.objects.link(empty)
    return empty


def build_ghosts(scene, center, axis, element_name):
    """
    :param center: Vector, center of the operation.
    :param axis: the element's axis / plane normal (any vector for inversion).
    :return: (orientation Empty, motion Empty, ghost objects, ghost materials)
    """
    originals = molecule_objects(scene)

    orientation = new_empty(f"T2B_{element_name}_orientation", Vector(center))
    orientation.rotation_mode = "QUATERNION"
    orientation.rotation_quaternion = Vector(axis).to_track_quat("Z", "Y")
    # The motion Empty sits exactly on the orientation Empty (no offset, no
    # rotation of its own), so turning it about its local Z turns about the axis.
    motion = new_empty(f"T2B_{element_name}_motion", Vector((0.0, 0.0, 0.0)))
    motion.parent = orientation

    material_cache = {}
    ghosts = []
    for original in originals:
        ghost = original.copy()
        ghost.data = original.data.copy()
        ghost.name = f"T2B_ghost_{original.name}"
        ghost.animation_data_clear()
        for slot in ghost.material_slots:
            slot.material = ghost_material(slot.material, material_cache)
        ghost.scale = ghost.scale * GHOST_SCALE
        scene.collection.objects.link(ghost)
        ghosts.append(ghost)

    bpy.context.view_layer.update()
    for ghost in ghosts:
        # parent inverse = undo the parent's current placement, so the ghost
        # stays where it is until the motion Empty moves.
        ghost.parent = motion
        ghost.matrix_parent_inverse = motion.matrix_world.inverted()
    bpy.context.view_layer.update()
    materials = list(material_cache.values())
    return orientation, motion, ghosts, materials
