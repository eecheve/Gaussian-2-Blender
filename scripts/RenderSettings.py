"""
Render settings for image output: engine choice, resolution, PNG format
and colour management.

Engine: EEVEE is fast but needs working OpenGL. In background mode Blender
does not report a broken OpenGL as an error - EEVEE "finishes" and writes an
empty image. So T2B renders a tiny probe scene (a square filling the frame)
once per run: if the probe image contains the square, EEVEE works;
otherwise T2B falls back to Cycles on the CPU. The choice and its reason are
printed to the console.
"""

import os
import tempfile

import bpy
import numpy as np

# EEVEE's identifier changed between Blender versions (4.2-4.x: "_NEXT").
EEVEE_ENGINE_NAMES = ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"]
CYCLES_ENGINE_NAME = "CYCLES"
CYCLES_SAMPLES = 64        # with denoising: clean images, reasonable CPU time
EEVEE_SAMPLES = 64
PROBE_SCENE_NAME = "T2B_engine_probe"
PROBE_SIZE = 16            # pixels

_chosen_engine = None      # cached for the rest of this Blender run


def find_eevee_name(scene):
    """:return: the EEVEE identifier this Blender accepts, or None."""
    for name in EEVEE_ENGINE_NAMES:
        try:
            scene.render.engine = name
            return name
        except TypeError:
            continue
    return None


def build_probe_scene():
    """
    A separate scene with an orthographic camera looking at a square that
    fills the frame, so the real scene isn't touched.
    """
    probe_scene = bpy.data.scenes.new(PROBE_SCENE_NAME)
    mesh = bpy.data.meshes.new(PROBE_SCENE_NAME)
    mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    square = bpy.data.objects.new(PROBE_SCENE_NAME, mesh)
    probe_scene.collection.objects.link(square)

    camera_data = bpy.data.cameras.new(PROBE_SCENE_NAME)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1.0
    camera = bpy.data.objects.new(PROBE_SCENE_NAME + "_camera", camera_data)
    camera.location = (0, 0, 5)
    probe_scene.collection.objects.link(camera)
    probe_scene.camera = camera

    probe_scene.render.resolution_x = PROBE_SIZE
    probe_scene.render.resolution_y = PROBE_SIZE
    probe_scene.render.resolution_percentage = 100
    probe_scene.render.film_transparent = True
    probe_scene.render.image_settings.file_format = "PNG"
    probe_scene.render.image_settings.color_mode = "RGBA"
    return probe_scene


def remove_probe_scene(probe_scene):
    for scene_object in list(probe_scene.objects):
        data = scene_object.data
        bpy.data.objects.remove(scene_object)
        if isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)
        elif isinstance(data, bpy.types.Camera):
            bpy.data.cameras.remove(data)
    bpy.data.scenes.remove(probe_scene)


def image_has_content(image_path):
    """:return: True if more than half of the image's pixels are not transparent."""
    image = bpy.data.images.load(image_path, check_existing=False)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    alpha = pixels.reshape(-1, 4)[:, 3]
    return np.count_nonzero(alpha > 0.5) > alpha.size / 2


def eevee_works(eevee_name):
    """Renders the probe scene with EEVEE; True if the square shows up."""
    probe_scene = build_probe_scene()
    probe_path = os.path.join(tempfile.gettempdir(), "t2b_engine_probe.png")
    works = False
    try:
        probe_scene.render.engine = eevee_name
        probe_scene.render.filepath = probe_path
        bpy.ops.render.render(write_still=True, scene=probe_scene.name)
        works = os.path.isfile(probe_path) and image_has_content(probe_path)
    except Exception as error:
        print(f"Image render: EEVEE test failed ({error}).")
    finally:
        remove_probe_scene(probe_scene)
        if os.path.isfile(probe_path):
            os.remove(probe_path)
    return works


def choose_engine(scene):
    """
    :return: the engine identifier to use (EEVEE when it works, else Cycles).
             Decided once per Blender run and printed with the reason.
    """
    global _chosen_engine
    if _chosen_engine is not None:
        return _chosen_engine

    eevee_name = find_eevee_name(scene)
    if eevee_name is None:
        print("Image render: EEVEE is not available in this Blender version - using Cycles (CPU).")
        _chosen_engine = CYCLES_ENGINE_NAME
    elif eevee_works(eevee_name):
        print("Image render: using EEVEE (fast, OpenGL graphics available).")
        _chosen_engine = eevee_name
    else:
        print("Image render: no working GPU/OpenGL graphics detected for EEVEE - "
              "falling back to Cycles on the CPU (slower, same result).")
        _chosen_engine = CYCLES_ENGINE_NAME
    return _chosen_engine


def apply_engine(scene, engine_name):
    scene.render.engine = engine_name
    if engine_name == CYCLES_ENGINE_NAME:
        scene.cycles.device = "CPU"
        scene.cycles.samples = CYCLES_SAMPLES
        scene.cycles.use_denoising = True
    else:
        scene.eevee.taa_render_samples = EEVEE_SAMPLES


def apply_output_settings(scene, width, height):
    """
    Resolution and PNG output. The film is always transparent: a solid
    background is added afterwards (BackgroundCompositor) so the background
    colour never tints the molecule. "Standard" view transform keeps the
    element colours as assigned (AgX/Filmic would wash them out).
    """
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
