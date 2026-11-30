"""
Renders the built scene to PNG image(s) - the Image tab's "render as image".

Runs once the molecule (and its animation, if any) is fully built, in place
of the 3D export. Steps, in order:
    1. engine (EEVEE, or Cycles if EEVEE can't run)      - RenderSettings
    2. points to frame (every frame for animations)       - CameraFramer
    3. camera orientation, image size, fit + margin       - CameraFramer
    4. lights (only if the GUI listed some)               - LightBuilder
    5. render each image
    6. solid background, if chosen                        - BackgroundCompositor
    7. camera data into the PNG + sidecar .json           - PngMetadata

Output: one image  -> <output folder>/<name>.png
        animation  -> <output folder>/<name>/<name>_000.png, _001.png, ...
                      (one image per input frame; the camera stays fixed)
"""

import os

import bpy

import RenderSettings
import CameraFramer
import LightBuilder
import BackgroundCompositor
import PngMetadata

METADATA_VERSION = 1
COORDINATE_FRAME = "input file coordinates, Angstrom, Blender world (Z up)"


def image_dimensions(image_settings, points_array, rotation):
    """:return: (width, height) in pixels from the size preset and shape."""
    long_side = int(image_settings.get("size", 1024))
    shape = image_settings.get("shape", "square")
    ratios = {"square": (1, 1), "4:3": (4, 3), "16:9": (16, 9), "3:4": (3, 4)}
    if shape == "fit":
        aspect = CameraFramer.fit_molecule_aspect(points_array, rotation)
    else:
        width_ratio, height_ratio = ratios.get(shape, (1, 1))
        aspect = width_ratio / height_ratio
    if aspect >= 1.0:
        return long_side, max(1, round(long_side / aspect))
    return max(1, round(long_side * aspect)), long_side


def output_paths(output_folder, output_name, frame_numbers):
    """:return: one PNG path per image to render (creates the animation folder)."""
    if frame_numbers is None:
        return [os.path.join(output_folder, output_name + ".png")]
    frames_folder = os.path.join(output_folder, output_name)
    os.makedirs(frames_folder, exist_ok=True)
    paths = []
    for index in range(len(frame_numbers)):
        paths.append(os.path.join(frames_folder, f"{output_name}_{index:03d}.png"))
    return paths


def build_metadata(camera, center, width, height, source_name, frame_index, engine_name, background,
                   extra_metadata=None):
    metadata = {
        "version": METADATA_VERSION,
        "source": source_name,
        "frame": frame_index,
        "coordinate_frame": COORDINATE_FRAME,
        "molecule_center": CameraFramer.rounded(list(center)),
        "camera": CameraFramer.describe_camera(camera),
        "image": {"width": width, "height": height},
        "render": {"engine": engine_name, "background": background},
    }
    if extra_metadata:
        metadata.update(extra_metadata)
    return metadata


def render_images(image_settings, output_folder, output_name, source_name, frame_numbers=None,
                  view_points=None, extra_metadata=None):
    """
    :param image_settings: the GUI's Image tab settings (ImageRegion.get_image_settings).
    :param output_folder: folder for the image(s).
    :param output_name: file name without extension (animations: also the folder name).
    :param source_name: input file name, stored in the metadata.
    :param frame_numbers: Blender frame numbers of the input frames, or None for one image.
    :param view_points: optional points that decide the "best view" orientation
                        (symmetry mode passes the molecule alone, so the view
                        doesn't change with each element's axis or plane).
    :param extra_metadata: optional dict added to every image's metadata.
    """
    scene = bpy.context.scene

    engine_name = RenderSettings.choose_engine(scene)
    RenderSettings.apply_engine(scene, engine_name)

    if frame_numbers is None:
        points = CameraFramer.collect_bounding_points(scene)
    else:
        points = CameraFramer.collect_points_over_frames(scene, frame_numbers)
    if not points:
        print("Image render: nothing to render (the scene has no objects).")
        return
    points_array = CameraFramer.points_to_array(points)
    center, radius = CameraFramer.center_and_radius(points_array)

    if view_points:
        orientation_array = CameraFramer.points_to_array(view_points)
    else:
        orientation_array = points_array
    rotation = CameraFramer.view_rotation(image_settings.get("view", "best"), orientation_array)
    width, height = image_dimensions(image_settings, points_array, rotation)
    RenderSettings.apply_output_settings(scene, width, height)

    camera = CameraFramer.create_camera(scene, image_settings.get("projection", "orthographic"))
    CameraFramer.fit_camera(scene, camera, rotation, points, center, radius)

    LightBuilder.build_lights(scene, image_settings.get("lights", []),
                              image_settings.get("light_1_casts_shadows", False),
                              rotation, center, radius)

    background = image_settings.get("background", "transparent")
    paths = output_paths(output_folder, output_name, frame_numbers)
    print(f"Image render: {len(paths)} image(s) of {width} x {height} px.")

    for index in range(len(paths)):
        path = paths[index]
        if frame_numbers is None:
            frame_index = None
        else:
            frame_index = index
            scene.frame_set(frame_numbers[index])
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if background != "transparent":
            BackgroundCompositor.composite_over_color(path, background)
        metadata = build_metadata(camera, center, width, height, source_name, frame_index,
                                  engine_name, background, extra_metadata)
        PngMetadata.embed_metadata(path, metadata)
        print(f"Image render: saved {path}")
