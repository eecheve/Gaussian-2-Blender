"""
One light in the Image tab's Lights list: type, strength, position and
rotation. Built by LightsSection through RepeatableRowGroup.

Coordinates are relative to the camera, measured from the molecule's
center: x to the right, y up, z toward the viewer (Å). Rotation is XYZ
Euler in degrees, in the same camera-relative frame.

A point light shines in every direction, so its rotation is unused; a sun
is infinitely far away, so its position is unused. The unused group is
greyed out.
"""

import tkinter as tk
from tkinter import ttk

from gui.CreateTooltip import CreateTooltip
from gui.NumberEntry import NumberEntry
from gui import Styles

LIGHT_TYPES = ["point", "sun"]
STRENGTHS = ["low", "high"]

# Upper-left, toward the viewer. The default rotation points a sun along
# the same direction (from (-5, 5, 10) toward the molecule's center).
DEFAULT_POSITION = (-5.0, 5.0, 10.0)
DEFAULT_ROTATION = (-24.1, -26.6, 0.0)


class LightRow(object):
    """Widgets and values of a single light."""

    def __init__(self, parent, number, strength="low", enabled=True):
        """
        :param parent: frame the row is built in (RepeatableRowGroup's container).
        :param number: 1-based light number shown at the start of the row.
        :param strength: initial strength, "low" or "high".
        :param enabled: whether the row starts editable.
        """
        self.number = number
        self.is_enabled = enabled
        self.var_type = tk.StringVar(value=LIGHT_TYPES[0])
        self.var_strength = tk.StringVar(value=strength)
        self.create_widgets(parent)
        self.setup_layout()
        self.update_widget_states()

    def create_widgets(self, parent):
        self.frame = tk.Frame(master=parent, bg=Styles.PANEL_BG)

        self.lbl_number = tk.Label(master=self.frame, text=str(self.number), width=2,
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)

        self.cmb_type = ttk.Combobox(master=self.frame, textvariable=self.var_type,
                                     values=LIGHT_TYPES, width=6, state="readonly")
        self.cmb_type.bind("<<ComboboxSelected>>", self.update_widget_states)
        CreateTooltip(self.cmb_type,
                      "point: shines in every direction from its position. "
                      "sun: parallel rays from far away, set by its rotation")

        self.lbl_strength = tk.Label(master=self.frame, text="strength",
                                     bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.cmb_strength = ttk.Combobox(master=self.frame, textvariable=self.var_strength,
                                         values=STRENGTHS, width=5, state="readonly")
        CreateTooltip(self.cmb_strength,
                      "high: main (key) light. low: soft fill light. "
                      "Point lights are adjusted for their distance, so both types look alike")

        self.lbl_position = tk.Label(master=self.frame, text="position (Å)",
                                     bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        CreateTooltip(self.lbl_position,
                      "From the molecule's center, relative to the camera: x right, y up, "
                      "z toward the viewer. Not used by sun lights")
        self.position_entries = self.create_xyz_entries(DEFAULT_POSITION)

        self.lbl_rotation = tk.Label(master=self.frame, text="rotation (°)",
                                     bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        CreateTooltip(self.lbl_rotation,
                      "XYZ Euler angles relative to the camera. Not used by point lights")
        self.rotation_entries = self.create_xyz_entries(DEFAULT_ROTATION)

    def create_xyz_entries(self, default_values):
        """:return: list of three (axis label, NumberEntry) pairs for x, y, z."""
        entries = []
        axis_names = ["x", "y", "z"]
        for index in range(3):
            axis_label = tk.Label(master=self.frame, text=axis_names[index],
                                  bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
            entry = NumberEntry(self.frame, initial_value=default_values[index])
            entries.append((axis_label, entry))
        return entries

    def setup_layout(self):
        self.lbl_number.grid(row=0, column=0)
        self.cmb_type.grid(row=0, column=1, padx=(0, 8))
        self.lbl_strength.grid(row=0, column=2)
        self.cmb_strength.grid(row=0, column=3, padx=(2, 12))
        self.lbl_position.grid(row=0, column=4, padx=(0, 2))
        column = self.grid_xyz_entries(self.position_entries, first_column=5)
        self.lbl_rotation.grid(row=0, column=column, padx=(12, 2))
        self.grid_xyz_entries(self.rotation_entries, first_column=column + 1)

    @staticmethod
    def grid_xyz_entries(entries, first_column):
        """Grids the label/entry pairs side by side; returns the next free column."""
        column = first_column
        for axis_label, entry in entries:
            axis_label.grid(row=0, column=column, padx=(4, 1))
            entry.grid(row=0, column=column + 1)
            column += 2
        return column

    def set_enabled(self, enabled):
        self.is_enabled = enabled
        self.update_widget_states()

    def update_widget_states(self, event=None):
        """Enables the row's widgets, greying out the group the light type doesn't use."""
        is_point = self.var_type.get() == "point"

        if self.is_enabled:
            combobox_state = "readonly"
        else:
            combobox_state = tk.DISABLED
        self.cmb_type.configure(state=combobox_state)
        self.cmb_strength.configure(state=combobox_state)

        if self.is_enabled and is_point:
            position_state = tk.NORMAL
        else:
            position_state = tk.DISABLED
        if self.is_enabled and not is_point:
            rotation_state = tk.NORMAL
        else:
            rotation_state = tk.DISABLED

        for axis_label, entry in self.position_entries:
            entry.configure(state=position_state)
        for axis_label, entry in self.rotation_entries:
            entry.configure(state=rotation_state)

    @staticmethod
    def read_xyz(entries):
        values = []
        for axis_label, entry in entries:
            values.append(entry.get_value())
        return values

    def get_values(self):
        """
        :return: {"type": "point"|"sun", "strength": "low"|"high",
                  "position": [x, y, z], "rotation": [rx, ry, rz]}
        """
        return {
            "type": self.var_type.get(),
            "strength": self.var_strength.get(),
            "position": self.read_xyz(self.position_entries),
            "rotation": self.read_xyz(self.rotation_entries),
        }

    def destroy(self):
        self.frame.destroy()
