"""
Keyframes one symmetry animation (24 fps):

  frames 0-12    the element grows in (its Empty scales 0 -> 1)
  operation      the ghosts' motion Empty performs the operation
                   Cn / C_inf: turn 360/n degrees about local Z
                   sigma:      scale Z 1 -> -1 ("squash through the mirror")
                   i:          scale X, Y, Z 1 -> -1 (through the center)
                   Sn:         turn 360/n, then the sigma squash
  hold           ghosts rest on the equivalent atoms; the tracer's
                 destination atom is highlighted (yellow) from the end of
                 the operation

A scale of exactly 0 would collapse the ghosts to a flat sheet, which some
viewers can't handle, so reflections jump from +SCALE_SKIP to -SCALE_SKIP
between two consecutive frames and never pass through 0 on a frame.

"Hidden" objects (the element before it grows in, the highlight before the
operation ends) use HIDDEN_SCALE instead of 0 for the same reason: the glTF
exporter works out each child's placement from its parent's matrix, and a
parent scaled to exactly 0 has no inverse, so its children (axis, arrow,
plane) were exported with scale 0 and never appeared.
"""

import math

import bpy

GROW_START = 0
GROW_END = 12
ROTATION_FRAMES = 48
REFLECTION_FRAMES = 36
HOLD_FRAMES = 24
SCALE_SKIP = 0.02
HIDDEN_SCALE = 0.001


def set_interpolation(target, interpolation):
    """Applies an interpolation to every keyframe of target's current action."""
    if target.animation_data is None or target.animation_data.action is None:
        return
    for curve in target.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = interpolation


def key_scale(target, frame, scale):
    target.scale = scale
    target.keyframe_insert(data_path="scale", frame=frame)


def animate_grow(root):
    key_scale(root, GROW_START, (HIDDEN_SCALE, HIDDEN_SCALE, HIDDEN_SCALE))
    key_scale(root, GROW_END, (1.0, 1.0, 1.0))


def animate_rotation(motion, start, angle_degrees):
    motion.rotation_mode = "XYZ"
    motion.rotation_euler = (0.0, 0.0, 0.0)
    motion.keyframe_insert(data_path="rotation_euler", frame=start)
    motion.rotation_euler = (0.0, 0.0, math.radians(angle_degrees))
    motion.keyframe_insert(data_path="rotation_euler", frame=start + ROTATION_FRAMES)
    return start + ROTATION_FRAMES


def animate_squash(motion, start, axes):
    """
    Scale from +1 to -1 along the given local axes (indices 0, 1, 2), never 0 on a frame.
    :return: the frame where the operation ends.
    """
    middle = start + REFLECTION_FRAMES // 2
    end = start + REFLECTION_FRAMES

    def scale_vector(value):
        vector = [1.0, 1.0, 1.0]
        for axis_index in axes:
            vector[axis_index] = value
        return tuple(vector)

    key_scale(motion, start, scale_vector(1.0))
    key_scale(motion, middle, scale_vector(SCALE_SKIP))
    key_scale(motion, middle + 1, scale_vector(-SCALE_SKIP))
    key_scale(motion, end, scale_vector(-1.0))
    return end


def animate_highlight(highlight, frame):
    """The destination highlight pops in at ``frame`` and stays."""
    key_scale(highlight, frame - 1, (HIDDEN_SCALE, HIDDEN_SCALE, HIDDEN_SCALE))
    key_scale(highlight, frame, (1.0, 1.0, 1.0))
    set_interpolation(highlight, "CONSTANT")


def animate_operation(element, element_root, motion, highlight=None):
    """
    :return: (operation start frame, operation end frame, last frame)
    """
    if element_root is not None:      # None when "show planes and axes" is off
        animate_grow(element_root)
    start = GROW_END
    kind = element["type"]
    if kind == "C":
        end = animate_rotation(motion, start, element["angle_deg"])
        set_interpolation(motion, "BEZIER")
    elif kind == "sigma":
        end = animate_squash(motion, start, [2])
        set_interpolation(motion, "LINEAR")
    elif kind == "i":
        end = animate_squash(motion, start, [0, 1, 2])
        set_interpolation(motion, "LINEAR")
    else:  # "S": turn, then reflect through the perpendicular plane
        turned = animate_rotation(motion, start, element["angle_deg"])
        end = animate_squash(motion, turned, [2])
        set_interpolation(motion, "LINEAR")
    if highlight is not None:
        animate_highlight(highlight, end)
    last = end + HOLD_FRAMES
    scene = bpy.context.scene
    scene.frame_start = 0
    scene.frame_end = last
    # Exporters take each object's resting placement from the current frame:
    # use the last one, where the element and the highlight are fully shown.
    scene.frame_set(last)
    return start, end, last


def image_frames(start, end, count):
    """
    :return: ``count`` frame numbers spread evenly from start to end
             (first: ghosts on the originals; last: on the equivalent atoms).
    """
    if count <= 1:
        return [end]
    frames = []
    for index in range(count):
        frame = round(start + (end - start) * index / (count - 1))
        if frame not in frames:
            frames.append(frame)
    return frames
