"""
Camera section of the Image tab: which direction the camera looks from and
which projection it uses. Blender always frames the whole molecule (with a
small margin); these options only choose the viewpoint and projection.
"""

import tkinter as tk
from tkinter import ttk

from gui.CreateTooltip import CreateTooltip
from gui import Styles

# (key sent to Blender, label shown)
VIEW_OPTIONS = [
    ("best", "best view (automatic)"),
    ("file", "as in file (top view)"),
]
PROJECTION_OPTIONS = [
    ("orthographic", "orthographic"),
    ("perspective", "perspective"),
]


def labels_of(options):
    """:return: the labels of a list of (key, label) options."""
    labels = []
    for key, label in options:
        labels.append(label)
    return labels


def key_for_label(options, selected_label):
    """:return: the key paired with selected_label (first key if not found)."""
    for key, label in options:
        if label == selected_label:
            return key
    return options[0][0]


class CameraSection(object):
    """View direction and projection of the camera."""

    def __init__(self, parent):
        self.is_enabled = False
        self.var_view = tk.StringVar(value=VIEW_OPTIONS[0][1])
        self.var_projection = tk.StringVar(value=PROJECTION_OPTIONS[0][1])
        self.create_widgets(parent)
        self.setup_layout()
        self.update_widget_states()

    def create_widgets(self, parent):
        self.frame = tk.Frame(master=parent, bg=Styles.PANEL_BG)

        self.lbl_header = tk.Label(master=self.frame, text="Camera",
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                   font=Styles.SECTION_HEADER_FONT)
        CreateTooltip(self.lbl_header,
                      "The whole molecule is always framed, with a small margin")

        self.lbl_view = tk.Label(master=self.frame, text="view",
                                 bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.cmb_view = ttk.Combobox(master=self.frame, textvariable=self.var_view,
                                     values=labels_of(VIEW_OPTIONS), width=20, state="readonly")
        CreateTooltip(self.cmb_view,
                      "best view: looks at the molecule's widest face, with its longest direction "
                      "horizontal. as in file: looks straight down the file's Z axis (Y up)")

        self.lbl_projection = tk.Label(master=self.frame, text="projection",
                                       bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.cmb_projection = ttk.Combobox(master=self.frame, textvariable=self.var_projection,
                                           values=labels_of(PROJECTION_OPTIONS), width=12,
                                           state="readonly")
        CreateTooltip(self.cmb_projection,
                      "orthographic: no perspective distortion (textbook look). "
                      "perspective: closer atoms look bigger (depth cue)")

    def setup_layout(self):
        self.lbl_header.grid(row=0, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.lbl_view.grid(row=1, column=0, sticky="w")
        self.cmb_view.grid(row=1, column=1, padx=(4, 12))
        self.lbl_projection.grid(row=1, column=2, sticky="w")
        self.cmb_projection.grid(row=1, column=3, padx=(4, 0))

    def get_view(self):
        """:return: "best" or "file"."""
        return key_for_label(VIEW_OPTIONS, self.var_view.get())

    def get_projection(self):
        """:return: "orthographic" or "perspective"."""
        return key_for_label(PROJECTION_OPTIONS, self.var_projection.get())

    def set_enabled(self, enabled):
        self.is_enabled = enabled
        self.update_widget_states()

    def update_widget_states(self):
        if self.is_enabled:
            state = "readonly"
        else:
            state = tk.DISABLED
        self.cmb_view.configure(state=state)
        self.cmb_projection.configure(state=state)

    def reset(self):
        self.var_view.set(VIEW_OPTIONS[0][1])
        self.var_projection.set(PROJECTION_OPTIONS[0][1])
