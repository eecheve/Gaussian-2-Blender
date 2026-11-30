"""
Background section of the Image tab.

Lets the user choose the background of a rendered image: transparent (the
default) or one solid color picked with the operating system's own color
dialog (tkinter's ``colorchooser``).

The section only owns the background choice. Whether it can be used at all
is decided by its parent (ImageRegion), which calls ``set_enabled``.
"""

import tkinter as tk
from tkinter import colorchooser

from gui.CreateTooltip import CreateTooltip
from gui import Styles

TRANSPARENT_MODE = "transparent"
SOLID_MODE = "solid"
DEFAULT_SOLID_COLOR = "#ffffff"


class BackgroundPicker(object):
    """Transparent / solid color background choice for image rendering."""

    def __init__(self, parent):
        # Starts disabled: the Image tab's "render as image" box is off by default.
        self.is_enabled = False
        self.initialize_variables()
        self.create_widgets(parent)
        self.setup_layout()
        self.update_widget_states()

    def initialize_variables(self):
        self.var_backgroundMode = tk.StringVar(value=TRANSPARENT_MODE)
        self.var_backgroundColor = tk.StringVar(value=DEFAULT_SOLID_COLOR)

    def create_widgets(self, parent):
        self.frame = tk.Frame(master=parent, bg=Styles.PANEL_BG)

        self.lbl_header = tk.Label(master=self.frame, text="Background",
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                   font=Styles.SECTION_HEADER_FONT)

        self.rdb_transparent = tk.Radiobutton(master=self.frame, text="transparent",
                                              variable=self.var_backgroundMode,
                                              value=TRANSPARENT_MODE,
                                              bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                              command=self.update_widget_states)
        CreateTooltip(self.rdb_transparent, "The image will have no background")

        self.rdb_solid = tk.Radiobutton(master=self.frame, text="solid color",
                                        variable=self.var_backgroundMode,
                                        value=SOLID_MODE,
                                        bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                        command=self.update_widget_states)
        CreateTooltip(self.rdb_solid, "The image will have a single-color background")

        # The swatch is a Label, not a Button: macOS ignores the background
        # color of tk.Button, so a colored button would show up blank there.
        self.lbl_swatch = tk.Label(master=self.frame, width=4, relief=tk.SUNKEN,
                                   borderwidth=2, bg=DEFAULT_SOLID_COLOR)
        self.lbl_colorCode = tk.Label(master=self.frame, textvariable=self.var_backgroundColor,
                                      bg=Styles.PANEL_BG, fg=Styles.MUTED_FG)
        self.btn_chooseColor = tk.Button(master=self.frame, text="choose...",
                                         command=self.choose_color)
        CreateTooltip(self.btn_chooseColor, "Pick the background color")

    def setup_layout(self):
        self.lbl_header.grid(row=0, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.rdb_transparent.grid(row=1, column=0, columnspan=4, sticky="w")
        self.rdb_solid.grid(row=2, column=0, sticky="w")
        self.lbl_swatch.grid(row=2, column=1, padx=(8, 4))
        self.lbl_colorCode.grid(row=2, column=2, padx=(0, 8))
        self.btn_chooseColor.grid(row=2, column=3)

    def set_enabled(self, enabled):
        """
        Turns the whole section on or off (called by ImageRegion).

        :param enabled: (bool) True when "render as image" is checked.
        """
        self.is_enabled = enabled
        self.update_widget_states()

    def update_widget_states(self):
        """
        Applies the enabled/disabled state to every widget. The color
        button is only usable while the section is enabled AND
        "solid color" is selected.
        """
        if self.is_enabled:
            radio_state = tk.NORMAL
        else:
            radio_state = tk.DISABLED
        self.rdb_transparent.configure(state=radio_state)
        self.rdb_solid.configure(state=radio_state)

        solid_selected = self.var_backgroundMode.get() == SOLID_MODE
        if self.is_enabled and solid_selected:
            self.btn_chooseColor.configure(state=tk.NORMAL)
        else:
            self.btn_chooseColor.configure(state=tk.DISABLED)

    def choose_color(self):
        """Opens the operating system's color dialog and stores the chosen color."""
        # askcolor returns ((r, g, b), "#rrggbb"), or (None, None) if cancelled.
        rgb, hex_color = colorchooser.askcolor(color=self.var_backgroundColor.get(),
                                               parent=self.frame,
                                               title="Background color")
        if hex_color is None:
            return  # cancelled: keep the previous color
        self.set_color(hex_color)

    def set_color(self, hex_color):
        """Stores a "#rrggbb" color and shows it on the swatch."""
        hex_color = hex_color.lower()
        self.var_backgroundColor.set(hex_color)
        self.lbl_swatch.configure(bg=hex_color)

    def get_background(self):
        """
        :return: "transparent", or the solid color as "#rrggbb".
        """
        if self.var_backgroundMode.get() == SOLID_MODE:
            return self.var_backgroundColor.get()
        return TRANSPARENT_MODE

    def reset(self):
        """Back to the defaults: transparent, with white ready as the solid color."""
        self.var_backgroundMode.set(TRANSPARENT_MODE)
        self.set_color(DEFAULT_SOLID_COLOR)
        self.update_widget_states()
