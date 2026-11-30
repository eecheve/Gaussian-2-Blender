"""
Image size section of the Image tab: a size preset (length of the image's
long side) and a shape (aspect ratio), with a line showing the resulting
pixel size. Only dropdowns, so no typed values need checking.
"""

import tkinter as tk
from tkinter import ttk

from gui.CreateTooltip import CreateTooltip
from gui import Styles

# (label, pixels on the long side), in the order shown in the dropdown.
SIZE_PRESETS = [
    ("Small", 512),
    ("Medium", 1024),
    ("Large", 2048),
    ("Extra large", 4096),
]
DEFAULT_SIZE_LABEL = "Medium"

# (key sent to Blender, label shown, width ratio, height ratio).
# "fit" has no fixed ratio: Blender follows the molecule's outline
# (limited to between 1:2 and 2:1).
SHAPE_PRESETS = [
    ("square", "square", 1, 1),
    ("4:3", "landscape 4:3", 4, 3),
    ("16:9", "landscape 16:9", 16, 9),
    ("3:4", "portrait 3:4", 3, 4),
    ("fit", "fit molecule", None, None),
]
DEFAULT_SHAPE_LABEL = "square"


class ImageSizeSection(object):
    """Size and shape presets for the rendered image."""

    def __init__(self, parent):
        self.is_enabled = False
        self.var_size = tk.StringVar(value=DEFAULT_SIZE_LABEL)
        self.var_shape = tk.StringVar(value=DEFAULT_SHAPE_LABEL)
        self.var_pixelText = tk.StringVar()
        self.create_widgets(parent)
        self.setup_layout()
        self.update_pixel_text()
        self.update_widget_states()

    def create_widgets(self, parent):
        self.frame = tk.Frame(master=parent, bg=Styles.PANEL_BG)

        self.lbl_header = tk.Label(master=self.frame, text="Image size",
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                   font=Styles.SECTION_HEADER_FONT)

        size_labels = []
        for label, pixels in SIZE_PRESETS:
            size_labels.append(label)
        self.lbl_size = tk.Label(master=self.frame, text="size",
                                 bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.cmb_size = ttk.Combobox(master=self.frame, textvariable=self.var_size,
                                     values=size_labels, width=11, state="readonly")
        self.cmb_size.bind("<<ComboboxSelected>>", self.update_pixel_text)
        CreateTooltip(self.cmb_size,
                      "Length of the image's long side: Small 512 px (thumbnails), "
                      "Medium 1024 px (web), Large 2048 px (slides), Extra large 4096 px (print, slower)")

        shape_labels = []
        for key, label, width_ratio, height_ratio in SHAPE_PRESETS:
            shape_labels.append(label)
        self.lbl_shape = tk.Label(master=self.frame, text="shape",
                                  bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.cmb_shape = ttk.Combobox(master=self.frame, textvariable=self.var_shape,
                                      values=shape_labels, width=14, state="readonly")
        self.cmb_shape.bind("<<ComboboxSelected>>", self.update_pixel_text)
        CreateTooltip(self.cmb_shape,
                      "Aspect ratio of the image. 'fit molecule' follows the molecule's outline "
                      "(between 1:2 and 2:1)")

        self.lbl_pixels = tk.Label(master=self.frame, textvariable=self.var_pixelText,
                                   bg=Styles.PANEL_BG, fg=Styles.MUTED_FG)

    def setup_layout(self):
        self.lbl_header.grid(row=0, column=0, columnspan=5, sticky="w", pady=(4, 0))
        self.lbl_size.grid(row=1, column=0, sticky="w")
        self.cmb_size.grid(row=1, column=1, padx=(4, 12))
        self.lbl_shape.grid(row=1, column=2, sticky="w")
        self.cmb_shape.grid(row=1, column=3, padx=(4, 12))
        self.lbl_pixels.grid(row=1, column=4, sticky="w")

    def find_shape(self):
        """:return: the SHAPE_PRESETS entry matching the selected label."""
        selected_label = self.var_shape.get()
        for shape in SHAPE_PRESETS:
            if shape[1] == selected_label:
                return shape
        return SHAPE_PRESETS[0]

    def get_size_pixels(self):
        """:return: (int) pixels on the image's long side."""
        selected_label = self.var_size.get()
        for label, pixels in SIZE_PRESETS:
            if label == selected_label:
                return pixels
        return 1024

    def get_shape(self):
        """:return: shape key: "square", "4:3", "16:9", "3:4" or "fit"."""
        return self.find_shape()[0]

    def get_pixel_dimensions(self):
        """
        :return: (width, height) in pixels, or None for "fit molecule"
                 (Blender decides the short side from the molecule).
        """
        key, label, width_ratio, height_ratio = self.find_shape()
        if width_ratio is None:
            return None
        long_side = self.get_size_pixels()
        if width_ratio >= height_ratio:
            return long_side, round(long_side * height_ratio / width_ratio)
        return round(long_side * width_ratio / height_ratio), long_side

    def update_pixel_text(self, event=None):
        dimensions = self.get_pixel_dimensions()
        if dimensions is None:
            self.var_pixelText.set(f"→ {self.get_size_pixels()} px on the long side")
        else:
            width, height = dimensions
            self.var_pixelText.set(f"→ {width} × {height} px")

    def set_enabled(self, enabled):
        self.is_enabled = enabled
        self.update_widget_states()

    def update_widget_states(self):
        if self.is_enabled:
            state = "readonly"
        else:
            state = tk.DISABLED
        self.cmb_size.configure(state=state)
        self.cmb_shape.configure(state=state)

    def reset(self):
        self.var_size.set(DEFAULT_SIZE_LABEL)
        self.var_shape.set(DEFAULT_SHAPE_LABEL)
        self.update_pixel_text()
