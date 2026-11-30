"""
Image tab: settings for rendering the molecule as a 2D image instead of
(or, for animations, as frames of) a 3D object.

The "render as image" checkbox turns the rest of the tab on. Every group of
options below it is its own small class with the same small interface
(``frame``, ``set_enabled(bool)``, ``reset()``), kept in self.sections:
    ImageSizeSection  - size preset and shape
    CameraSection     - view direction and projection
    BackgroundPicker  - transparent or solid color
    LightsSection     - list of lights + shadows checkbox
A new group of options = a new class with that interface, added to
create_widgets.

This region does not touch other tabs. When the checkbox changes it calls
``on_render_as_image_toggle(is_image)`` and the main window decides what
else changes (e.g. the Output tab's file types).

Not yet sent to Blender: get_image_settings() is ready for the config.
"""

import tkinter as tk
from tkinter import ttk

from gui.CreateTooltip import CreateTooltip
from gui.ImageSizeSection import ImageSizeSection
from gui.CameraSection import CameraSection
from gui.BackgroundPicker import BackgroundPicker
from gui.LightsSection import LightsSection
from gui import Styles


class ImageRegion(object):
    """Section of the app that sets up image rendering."""

    def __init__(self, parent, on_render_as_image_toggle=None):
        self.on_render_as_image_toggle = on_render_as_image_toggle
        self.var_renderAsImage = tk.BooleanVar(value=False)
        self.create_widgets(parent)
        self.setup_layout()

    def create_widgets(self, parent):
        self.frame = tk.LabelFrame(master=parent,
                                   padx=5,
                                   text="Image rendering",
                                   fg=Styles.TITLE_FG,
                                   bg=Styles.PANEL_BG,
                                   relief=Styles.FRAME_RELIEF,
                                   borderwidth=Styles.FRAME_BORDERWIDTH)

        self.chk_renderAsImage = tk.Checkbutton(master=self.frame, text="render as image",
                                                variable=self.var_renderAsImage,
                                                bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                                command=self.render_as_image_toggled)
        CreateTooltip(self.chk_renderAsImage,
                      "Render a picture (.png) instead of a 3D object. With 'is animation' "
                      "checked, every frame is saved as a .png inside a folder named after the input")

        self.sep_options = ttk.Separator(master=self.frame, orient="horizontal")

        self.size_section = ImageSizeSection(self.frame)
        self.camera_section = CameraSection(self.frame)
        self.background_picker = BackgroundPicker(self.frame)
        self.lights_section = LightsSection(self.frame)
        # Top-to-bottom order on screen.
        self.sections = [
            self.size_section,
            self.camera_section,
            self.background_picker,
            self.lights_section,
        ]

    def setup_layout(self):
        self.chk_renderAsImage.grid(row=0, column=0, sticky="w", pady=3)
        self.sep_options.grid(row=1, column=0, sticky="ew", pady=2)
        row = 2
        for section in self.sections:
            section.frame.grid(row=row, column=0, sticky="w", pady=(0, 4))
            row += 1

    def render_as_image_toggled(self):
        is_image = self.var_renderAsImage.get()
        self.set_sections_enabled(is_image)
        if is_image:
            print("The output will be rendered as an image.")
        else:
            print("The output will be rendered as a 3D object.")
        if self.on_render_as_image_toggle:
            self.on_render_as_image_toggle(is_image)

    def set_sections_enabled(self, enabled):
        for section in self.sections:
            section.set_enabled(enabled)

    def is_render_as_image(self):
        """:return: (bool) whether "render as image" is checked."""
        return self.var_renderAsImage.get()

    def get_background(self):
        """:return: "transparent" or "#rrggbb" (see BackgroundPicker.get_background)."""
        return self.background_picker.get_background()

    def get_image_settings(self):
        """
        Every setting of the tab, shaped for the config sent to Blender:
        {"render_as_image": bool, "size": 1024, "shape": "square"|"4:3"|"16:9"|"3:4"|"fit",
         "view": "best"|"file", "projection": "orthographic"|"perspective",
         "background": "transparent"|"#rrggbb", "lights": [LightRow values...],
         "light_1_casts_shadows": bool}
        """
        return {
            "render_as_image": self.is_render_as_image(),
            "size": self.size_section.get_size_pixels(),
            "shape": self.size_section.get_shape(),
            "view": self.camera_section.get_view(),
            "projection": self.camera_section.get_projection(),
            "background": self.get_background(),
            "lights": self.lights_section.get_lights(),
            "light_1_casts_shadows": self.lights_section.get_light_1_casts_shadows(),
        }

    def reset(self):
        """Unchecks "render as image" and resets every section to its defaults."""
        self.var_renderAsImage.set(False)
        for section in self.sections:
            section.reset()
        self.set_sections_enabled(False)
        if self.on_render_as_image_toggle:
            self.on_render_as_image_toggle(False)
