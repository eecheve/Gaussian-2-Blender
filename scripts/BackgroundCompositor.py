"""
Puts a rendered PNG (transparent background) onto a solid colour.

Done after rendering instead of with Blender's world colour, because the
world colour also lights the scene (a red background would tint the
molecule red). Done with numpy on the loaded image instead of Blender's
compositor, whose scripting interface changed in Blender 5.0.

Pixels of an 8-bit PNG loaded in Blender are the file's sRGB values
divided by 255, with straight (not premultiplied) alpha, so the usual
"colour over background" formula applies directly:
    result = colour * alpha + background * (1 - alpha), alpha = 1
"""

import bpy
import numpy as np


def hex_to_rgb(hex_color):
    """:return: (r, g, b) in 0..1 for "#rrggbb"."""
    hex_digits = hex_color.lstrip("#")
    red = int(hex_digits[0:2], 16) / 255.0
    green = int(hex_digits[2:4], 16) / 255.0
    blue = int(hex_digits[4:6], 16) / 255.0
    return red, green, blue


def composite_over_color(png_path, hex_color):
    """Rewrites png_path with the background filled with hex_color (fully opaque)."""
    image = bpy.data.images.load(png_path, check_existing=False)
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(-1, 4)

    background = np.array(hex_to_rgb(hex_color), dtype=np.float32)
    alpha = pixels[:, 3:4]     # kept as a column so it multiplies each RGB row
    pixels[:, 0:3] = pixels[:, 0:3] * alpha + background * (1.0 - alpha)
    pixels[:, 3] = 1.0

    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw = png_path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
