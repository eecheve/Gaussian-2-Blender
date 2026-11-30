"""
Lights section of the Image tab: a repeatable list of LightRow (add /
remove last / remove all) and one "light 1 casts shadows" checkbox.

An empty list means Blender keeps the template's lighting. Listed lights
replace any lights in the template.

New lights follow a key/fill rule: light 1 starts at "high" strength, every
later light at "low". Only light 1 can cast shadows (several shadow-casting
lights give crossing shadows), so the checkbox is only usable when at least
one light exists.
"""

import tkinter as tk

from gui.CreateTooltip import CreateTooltip
from gui.LightRow import LightRow
from gui.RepeatableRowGroup import RepeatableRowGroup
from gui import Styles


class LightsSection(object):
    """List of lights plus the shadows checkbox."""

    def __init__(self, parent):
        self.is_enabled = False
        self.int_castShadows = tk.IntVar(value=1)
        self.create_widgets(parent)
        self.setup_layout()
        self.update_widget_states()

    def create_widgets(self, parent):
        self.frame = tk.Frame(master=parent, bg=Styles.PANEL_BG)

        self.lbl_header = tk.Label(master=self.frame, text="Lights",
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                   font=Styles.SECTION_HEADER_FONT)
        CreateTooltip(self.lbl_header,
                      "Leave empty to keep the template's lighting. "
                      "Lights listed here replace the template's lights")

        self.light_group = RepeatableRowGroup(
            parent=self.frame,
            row_factory=self.create_light_row,
            add_button_text="add light",
            add_tooltip="Add a light (the first one is the main, brighter light)",
            remove_last_tooltip="Remove the most recently added light",
            remove_all_tooltip="Remove every light (the template's lighting is used)",
            bg=Styles.PANEL_BG,
            start_enabled=False,
            row_spacing=2,
            enable_scrolling=True,
            on_rows_changed=self.update_widget_states,
        )

        self.chk_castShadows = tk.Checkbutton(master=self.frame, text="light 1 casts shadows",
                                              variable=self.int_castShadows,
                                              bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        CreateTooltip(self.chk_castShadows,
                      "Only the first light can cast shadows; the others never do")

    def setup_layout(self):
        self.lbl_header.grid(row=0, column=0, sticky="w", pady=(4, 0))
        self.light_group.frame.grid(row=1, column=0, sticky="w")
        self.chk_castShadows.grid(row=2, column=0, sticky="w")

    def create_light_row(self, rows_container):
        """
        Row factory for RepeatableRowGroup, called before the new row is
        added to light_group.rows, so the new light's number is count + 1.
        """
        number = len(self.light_group.rows) + 1
        if number == 1:
            strength = "high"
        else:
            strength = "low"
        return LightRow(rows_container, number=number, strength=strength,
                        enabled=self.is_enabled)

    def set_enabled(self, enabled):
        self.is_enabled = enabled
        self.update_widget_states()

    def update_widget_states(self):
        """Applies the enabled state to the buttons, every row and the shadows checkbox."""
        self.light_group.set_enabled(self.is_enabled)
        for light_row in self.light_group.rows:
            light_row.set_enabled(self.is_enabled)

        has_lights = len(self.light_group.rows) > 0
        if self.is_enabled and has_lights:
            self.chk_castShadows.configure(state=tk.NORMAL)
        else:
            self.chk_castShadows.configure(state=tk.DISABLED)

    def get_lights(self):
        """:return: list of LightRow.get_values() dicts (empty = template lighting)."""
        return self.light_group.get_row_values()

    def get_light_1_casts_shadows(self):
        """:return: (bool) True only if there is a light and the box is checked."""
        has_lights = len(self.light_group.rows) > 0
        return has_lights and self.int_castShadows.get() == 1

    def reset(self):
        self.light_group.remove_all()
        self.int_castShadows.set(1)
        self.update_widget_states()
