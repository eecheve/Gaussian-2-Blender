import os
import tkinter as tk

from gui.CreateTooltip import CreateTooltip
from gui import Styles

# Output types the dropdown can offer. The main window picks one list with
# set_allowed_output_types depending on the other tabs:
#   STANDARD_OUTPUT_TYPES  - a normal 3D model
#   ANIMATION_OUTPUT_TYPES - 'is animation' checked (formats that keep keyframes)
#   IMAGE_OUTPUT_TYPES     - 'render as image' checked (Image tab), with or
#                            without animation. Add more image formats here.
STANDARD_OUTPUT_TYPES = [".fbx", ".obj", ".dae", ".glb", ".stl", ".usdz"]
ANIMATION_OUTPUT_TYPES = [".fbx", ".glb", ".usdz"]
IMAGE_OUTPUT_TYPES = [".png"]
DEFAULT_OUTPUT_TYPE = ".glb"

class OutputRegion(object):
    """Section of the app that selects the output path for the converted file(s)"""
    def __init__(self, parent, initial_dir):
        self.def_outputPath = os.path.join(initial_dir, "output", "")
        self.initial_dir = initial_dir

        self.frame = tk.LabelFrame(master=parent,
                                        padx=5,
                                        text="Output",
                                        fg=Styles.TITLE_FG,
                                        bg=Styles.PANEL_BG,
                                        relief=Styles.FRAME_RELIEF,
                                        width=325,
                                        height=102,
                                        borderwidth=Styles.FRAME_BORDERWIDTH)

        self.lbl_outputPath = tk.Label(text="Output path",
                                      master=self.frame,
                                      bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)

        self.ttp_outputLabel = CreateTooltip(self.lbl_outputPath,
                                      "Folder path where the output will be saved")

        self.var_outputPath = tk.StringVar()
        self.var_outputPath.set(self.def_outputPath)
        self.ent_outputPath = tk.Entry(width=35, bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                       master=self.frame,
                                       textvariable=self.var_outputPath)

        self.ttp_outputPath = CreateTooltip(self.ent_outputPath,
                                      "Paste here the folder path where you want your output to be\
                                      or click on the 'set' button to do the same")

        self.btn_setOutputPath = tk.Button(text="set", 
                                           master=self.frame, 
                                           command=self.setOutputPath)

        self.ttp_setOutputPath = CreateTooltip(self.btn_setOutputPath,
                                         "Select the folder path where you want your output to be")

        self.lbl_outputType = tk.Label(text="Output type",
                                       master=self.frame,
                                       bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)

        self.ttp_outputTypeLabel = CreateTooltip(self.lbl_outputType,
                                           "Different rendering formats supported by Gaussian2Blender")

        self.lst_outputTypes = list(STANDARD_OUTPUT_TYPES)
        self.var_outputTypes = tk.StringVar()
        self.var_outputTypes.set(DEFAULT_OUTPUT_TYPE)
        self.drp_outputTypes = tk.OptionMenu(self.frame, 
                                        self.var_outputTypes, 
                                        *self.lst_outputTypes,
                                        command=self.dropdown_callout)

        self.ttp_outputTypes = CreateTooltip(self.drp_outputTypes,
                                       "Choose one of the output types from this list")

        self.lbl_outputPath.grid(row=0, column=0)
        self.ent_outputPath.grid(row=0, column=1)
        self.btn_setOutputPath.grid(row=0, column=2)

        self.lbl_outputType.grid(row=2, column=0, sticky="e")
        self.drp_outputTypes.grid(row=2, column=1, sticky="w")

    def setOutputPath(self):
        str_path = tk.filedialog.askdirectory(initialdir = self.initial_dir)
        self.var_outputPath.set(str_path)
        print("#### OUTPUT PATH CHANGED ####")

    def dropdown_callout(self, event):
        print("#### OUTPUT TYPE UPDATED ####")

    def set_allowed_output_types(self, allowed_types):
        """
        Rebuilds the output type dropdown so it only offers ``allowed_types``
        (one of the *_OUTPUT_TYPES lists at the top of this file).

        If the current selection isn't allowed anymore, the default type is
        selected when allowed, otherwise the first allowed type.

        :param allowed_types: list of extensions, e.g. [".png"].
        """
        self.lst_outputTypes = list(allowed_types)

        menu = self.drp_outputTypes["menu"]
        menu.delete(0, "end")
        for output_type in allowed_types:
            # value=output_type freezes this entry's own type; a plain
            # lambda would make every entry set the last type in the list.
            menu.add_command(label=output_type,
                             command=lambda value=output_type: self.var_outputTypes.set(value))

        if self.var_outputTypes.get() not in allowed_types:
            if DEFAULT_OUTPUT_TYPE in allowed_types:
                self.var_outputTypes.set(DEFAULT_OUTPUT_TYPE)
            else:
                self.var_outputTypes.set(allowed_types[0])
