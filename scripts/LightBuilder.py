"""
Creates the lights listed in the Image tab, replacing any template lights.
With an empty list nothing is changed (the template's lighting is used).

Light coordinates come from the GUI relative to the camera, measured from
the molecule's center: x right, y up, z toward the viewer (Å). Rotations
(suns) are XYZ Euler degrees in the same camera frame. Both are turned into
world coordinates with the camera's rotation matrix.

Strength: "low"/"high" map to a sun strength. A point light's brightness
falls with distance squared, so its power is scaled with its distance to
the molecule's center: power = 4*pi * strength * distance^2 makes it as
bright at the center as a sun of that strength (4*pi measured with Cycles
test renders). Only light 1 may cast shadows.
"""

import math

import bpy
from mathutils import Euler, Vector

SUN_STRENGTH = {"high": 4.0, "low": 1.5}
POINT_POWER_FACTOR = 4.0 * math.pi
MINIMUM_POINT_DISTANCE = 1.0        # Å
OUTSIDE_MOLECULE_MARGIN = 2.0       # Å added when a point light is pushed out


def remove_lights():
    for scene_object in list(bpy.data.objects):
        if scene_object.type == "LIGHT":
            bpy.data.objects.remove(scene_object)
    for light_data in list(bpy.data.lights):
        if light_data.users == 0:
            bpy.data.lights.remove(light_data)


def point_light_offset(position, molecule_radius, light_number):
    """
    :return: the camera-relative offset to use. A point light inside the
             molecule (closer to the center than its radius) is pushed out
             along the same direction, with a console note.
    """
    offset = Vector(position)
    distance = offset.length
    if distance >= molecule_radius:
        return offset
    if distance < 1e-6:
        direction = Vector((0.0, 0.0, 1.0))   # straight toward the viewer
    else:
        direction = offset.normalized()
    new_distance = molecule_radius + OUTSIDE_MOLECULE_MARGIN
    new_offset = direction * new_distance
    print(f"Note (lights): light {light_number} was inside the molecule "
          f"({distance:.1f} Å from its center, molecule radius {molecule_radius:.1f} Å); "
          f"moved out to {new_distance:.1f} Å along the same direction.")
    return new_offset


def create_point_light(scene, name, strength, offset, camera_rotation, center):
    distance = max(offset.length, MINIMUM_POINT_DISTANCE)
    light_data = bpy.data.lights.new(name, "POINT")
    light_data.energy = POINT_POWER_FACTOR * strength * distance ** 2
    light_object = bpy.data.objects.new(name, light_data)
    light_object.location = center + camera_rotation @ offset
    scene.collection.objects.link(light_object)
    return light_object


def create_sun_light(scene, name, strength, rotation_degrees, camera_rotation, center):
    light_data = bpy.data.lights.new(name, "SUN")
    light_data.energy = strength
    light_object = bpy.data.objects.new(name, light_data)
    local_rotation = Euler((math.radians(rotation_degrees[0]),
                            math.radians(rotation_degrees[1]),
                            math.radians(rotation_degrees[2])), "XYZ").to_matrix()
    world_rotation = camera_rotation @ local_rotation   # camera frame -> world frame
    light_object.rotation_euler = world_rotation.to_euler("XYZ")
    light_object.location = center    # a sun's position has no effect
    scene.collection.objects.link(light_object)
    return light_object


def build_lights(scene, light_specs, light_1_casts_shadows, camera_rotation, center, molecule_radius):
    """
    :param light_specs: list of {"type", "strength", "position", "rotation"} from the GUI.
    :param light_1_casts_shadows: (bool) shadows for the first light; the others never cast any.
    :param camera_rotation: 3x3 Matrix, camera axes as columns.
    :param center: molecule center (Vector, world).
    :param molecule_radius: (float) Å, used to keep point lights outside the molecule.
    """
    if not light_specs:
        print("Image render: no lights listed - using the template's lighting.")
        return
    remove_lights()
    light_number = 1
    for spec in light_specs:
        name = f"T2B_Light_{light_number}"
        strength = SUN_STRENGTH.get(spec.get("strength"), SUN_STRENGTH["low"])
        if spec.get("type") == "sun":
            light_object = create_sun_light(scene, name, strength, spec.get("rotation", [0, 0, 0]),
                                            camera_rotation, center)
        else:
            offset = point_light_offset(spec.get("position", [0, 0, 10]), molecule_radius, light_number)
            light_object = create_point_light(scene, name, strength, offset, camera_rotation, center)
        light_object.data.use_shadow = (light_number == 1 and light_1_casts_shadows)
        light_number += 1
    print(f"Image render: {len(light_specs)} light(s) created.")
