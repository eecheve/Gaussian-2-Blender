"""
Builds the single T2B camera and frames the whole molecule.

Framing works without a 3D viewport (Blender runs in background mode):
1. Points to frame = world-space bounding-box corners of every mesh object
   (atoms, bonds, highlights, polyhedra, planes, cell edges). Corners lie
   outside the spheres, so fitting them never cuts an atom. For animations
   the points of every frame are collected together.
2. Orientation:
   - "best": principal axes of the points (numpy). The camera looks along
     the direction in which the molecule is thinnest, with its longest
     direction horizontal.
   - "file": Blender's top view - looking down -Z, +Y up.
3. ``camera_fit_coords`` places the camera so all points are visible,
   then FRAME_MARGIN zooms out a little.

Coordinates are the input file's own (Å, Blender Z-up): T2B places every
atom at its file coordinates.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

CAMERA_NAME = "T2B_Camera"
FRAME_MARGIN = 0.10          # 10% wider view = ~5% free space on each side
PERSPECTIVE_LENS_MM = 50.0
FIT_ASPECT_LIMITS = (0.5, 2.0)   # "fit molecule": width/height between 1:2 and 2:1


def collect_bounding_points(scene):
    """:return: list of world-space Vectors, the 8 bounding-box corners of every mesh object."""
    points = []
    for scene_object in scene.objects:
        if scene_object.type != "MESH":
            continue
        for corner in scene_object.bound_box:
            points.append(scene_object.matrix_world @ Vector(corner))
    return points


def collect_points_over_frames(scene, frame_numbers):
    """Bounding points of every given frame together (animations); restores the first frame."""
    points = []
    for frame_number in frame_numbers:
        scene.frame_set(frame_number)
        points.extend(collect_bounding_points(scene))
    scene.frame_set(frame_numbers[0])
    return points


def points_to_array(points):
    rows = []
    for point in points:
        rows.append((point.x, point.y, point.z))
    return np.array(rows, dtype=float)


def center_and_radius(points_array):
    """:return: (center of the bounding box as Vector, largest distance from it)."""
    lowest = points_array.min(axis=0)
    highest = points_array.max(axis=0)
    center = (lowest + highest) / 2.0
    radius = float(np.linalg.norm(points_array - center, axis=1).max())
    return Vector(center), radius


def best_view_rotation(points_array):
    """
    Principal axes: ``numpy.linalg.eigh`` on the covariance matrix returns
    three perpendicular directions sorted from least to most spread.
        camera X (horizontal) = most spread direction
        camera Y (up)         = middle direction
        camera Z (toward viewer) = X cross Y = least spread direction
    Each axis has two possible signs; they are fixed so results are
    repeatable: Z points to +world Z when possible, then X to +world X.

    :return: 3x3 mathutils Matrix whose columns are the camera's X, Y, Z axes.
    """
    covariance = np.cov(points_array.T)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)  # ascending order
    x_axis = Vector(eigenvectors[:, 2])
    y_axis = Vector(eigenvectors[:, 1])
    z_axis = x_axis.cross(y_axis)

    world_z = Vector((0, 0, 1))
    world_x = Vector((1, 0, 0))
    if z_axis.dot(world_z) < -1e-6:
        z_axis = -z_axis    # flipping Z and Y together keeps the axes right-handed
        y_axis = -y_axis
    if x_axis.dot(world_x) < -1e-6:
        x_axis = -x_axis    # flipping X and Y together keeps Z unchanged
        y_axis = -y_axis

    rotation = Matrix((x_axis, y_axis, z_axis)).transposed()  # axes as columns
    return rotation


def file_view_rotation():
    """Blender's top view: a camera with no rotation looks down -Z with +Y up."""
    return Matrix.Identity(3)


def view_rotation(view_mode, points_array):
    if view_mode == "file":
        return file_view_rotation()
    return best_view_rotation(points_array)


def fit_molecule_aspect(points_array, rotation):
    """
    :return: width/height of the molecule's outline as seen by the camera,
             limited to FIT_ASPECT_LIMITS.
    """
    x_axis = np.array(rotation.col[0])
    y_axis = np.array(rotation.col[1])
    along_x = points_array @ x_axis
    along_y = points_array @ y_axis
    width = along_x.max() - along_x.min()
    height = along_y.max() - along_y.min()
    if height < 1e-6:
        return FIT_ASPECT_LIMITS[1]
    aspect = width / height
    return min(max(aspect, FIT_ASPECT_LIMITS[0]), FIT_ASPECT_LIMITS[1])


def remove_cameras():
    for scene_object in list(bpy.data.objects):
        if scene_object.type == "CAMERA":
            bpy.data.objects.remove(scene_object)
    for camera_data in list(bpy.data.cameras):
        if camera_data.users == 0:
            bpy.data.cameras.remove(camera_data)


def create_camera(scene, projection):
    """Deletes any existing camera and creates the T2B camera as the scene camera."""
    remove_cameras()
    camera_data = bpy.data.cameras.new(CAMERA_NAME)
    if projection == "perspective":
        camera_data.type = "PERSP"
        camera_data.lens = PERSPECTIVE_LENS_MM
    else:
        camera_data.type = "ORTHO"
    camera_data.sensor_fit = "AUTO"
    camera = bpy.data.objects.new(CAMERA_NAME, camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def flatten(points):
    coordinates = []
    for point in points:
        coordinates.extend((point.x, point.y, point.z))
    return coordinates


def fit_camera(scene, camera, rotation, points, center, radius):
    """
    Orients the camera, fits it to the points and adds the margin.
    The scene resolution must already be set (the fit depends on it).
    """
    camera.matrix_world = rotation.to_4x4()
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    location, scale = camera.camera_fit_coords(depsgraph, flatten(points))
    toward_viewer = rotation.col[2]

    if camera.data.type == "ORTHO":
        camera.data.ortho_scale = scale * (1.0 + FRAME_MARGIN)
        # Moving along the view axis doesn't change an orthographic picture;
        # it only puts every point in front of the camera.
        location = Vector(location)
        depth = (location - center).dot(toward_viewer)
        location = location - toward_viewer * depth          # into the plane through the center
        location = location + toward_viewer * (radius + 1.0)
        distance_to_center = radius + 1.0
    else:
        # Pull back so the framed molecule shrinks by about the margin.
        location = Vector(location)
        distance_to_center = (location - center).dot(toward_viewer)
        location = location + toward_viewer * (distance_to_center * FRAME_MARGIN)
        distance_to_center = distance_to_center * (1.0 + FRAME_MARGIN)

    camera.matrix_world = Matrix.Translation(location) @ rotation.to_4x4()
    camera.data.clip_start = 0.01
    camera.data.clip_end = distance_to_center + 2.0 * radius + 10.0
    bpy.context.view_layer.update()


def describe_camera(camera):
    """:return: dict of the camera's pose and lens, for the image metadata."""
    world_matrix = camera.matrix_world
    rotation = world_matrix.to_3x3().normalized()
    quaternion = rotation.to_quaternion()
    euler = rotation.to_euler("XYZ")
    view_direction = -rotation.col[2]
    up_direction = rotation.col[1]
    description = {
        "rotation_quaternion": rounded([quaternion.w, quaternion.x, quaternion.y, quaternion.z]),
        "rotation_euler_xyz_deg": rounded([math.degrees(euler.x), math.degrees(euler.y),
                                           math.degrees(euler.z)]),
        "view_direction": rounded(list(view_direction)),
        "up": rounded(list(up_direction)),
        "position": rounded(list(world_matrix.translation)),
    }
    if camera.data.type == "ORTHO":
        description["projection"] = "orthographic"
        description["ortho_scale"] = round(camera.data.ortho_scale, 6)
    else:
        description["projection"] = "perspective"
        description["lens_mm"] = camera.data.lens
        description["sensor_width_mm"] = camera.data.sensor_width
    return description


def rounded(values, digits=6):
    result = []
    for value in values:
        result.append(round(float(value), digits))
    return result
