"""
Symmetry tab: one animation per class of symmetry operations of a molecule
(detected by pymatgen in Blender, see scripts/SymmetryShowcase.py).

Sections:
  Symmetry support - whether pymatgen is installed, an install button and a
                     remove button. Nothing is installed without the user's
                     consent: installing always goes through the consent
                     window (SymmetryConsentDialog), then runs in a
                     background thread (SymmetryInstaller); failures open
                     SymmetryErrorDialog with the developer's contact.
  options          - "show symmetry operations" turns the rest on: which
                     kinds of operations, what to display (planes and axes;
                     the traced atom's highlight), what to export (animation
                     files; all elements in one file; motion data for other
                     programs), tolerance, and how many images per animation
                     when "render as image" is on

Like ImageRegion, this region never touches other tabs; the main window
passes callbacks and tells it when image mode changes (set_image_mode).
"""

import threading
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

from gui.CreateTooltip import CreateTooltip
from gui import SymmetryInstaller
from gui.SymmetryConsentDialog import ask_install_consent
from gui.SymmetryErrorDialog import show_install_error
from gui import Styles

# (label shown, tolerance in Å)
TOLERANCE_PRESETS = [
    ("strict (0.05 Å)", 0.05),
    ("normal (0.15 Å)", 0.15),
    ("loose (0.30 Å)", 0.30),
]
DEFAULT_TOLERANCE_LABEL = "normal (0.15 Å)"
# (settings key, checkbox text)
OPERATION_OPTIONS = [
    ("rotations", "rotations (Cn)"),
    ("mirror_planes", "mirror planes (σ)"),
    ("inversion", "inversion (i)"),
    ("improper_rotations", "improper rotations (Sn)"),
]
# (settings key, checkbox text, default, tooltip) - the "export" row
EXPORT_OPTIONS = [
    ("animation_files", "animation files", True,
     "Save one animated 3D file per class of symmetry operations (the current behaviour)"),
    ("elements_file", "all elements in one file", False,
     "Save one still 3D file with the molecule and every plane, axis and inversion center as "
     "separate, named objects that other programs can show or hide one at a time"),
    ("motion_data", "export motion data", False,
     "Save each symmetry operation as numbers (its matrix, timing and the atoms it moves) in the "
     ".json summary, so websites and other programs can replay the animation on their own copy "
     "of the molecule without a separate 3D file per operation"),
]

IMAGE_FRAMES_RANGE = (2, 48)
DEFAULT_IMAGE_FRAMES = 12
INSTALL_POLL_MS = 1000


class SymmetryRegion(object):
    """Settings for symmetry-operation animations."""

    def __init__(self, parent, t2b_folder, get_blender_folder, log_path, on_symmetry_toggle=None):
        """
        :param t2b_folder: T2B's root folder (external_libs/ lives there).
        :param get_blender_folder: function returning the Blender folder from the Input tab.
        :param log_path: output.log, where the installer writes its progress.
        :param on_symmetry_toggle: called with True/False when "show symmetry operations" changes.
        """
        self.t2b_folder = t2b_folder
        self.get_blender_folder = get_blender_folder
        self.log_path = log_path
        self.on_symmetry_toggle = on_symmetry_toggle
        self.is_image_mode = False
        self.install_thread = None       # install or remove, whichever is running
        self.install_result = {}         # filled by the thread: {"result": ...}
        self.enable_after_install = False
        self.initialize_variables()
        self.create_widgets(parent)
        self.setup_layout()
        self.update_status()
        self.update_widget_states()

    def initialize_variables(self):
        self.var_enabled = tk.BooleanVar(value=False)
        self.operation_vars = {}
        for key, text in OPERATION_OPTIONS:
            self.operation_vars[key] = tk.BooleanVar(value=True)
        self.var_showElements = tk.BooleanVar(value=True)
        self.var_trace = tk.BooleanVar(value=True)
        self.export_vars = {}
        for key, text, default, tooltip in EXPORT_OPTIONS:
            self.export_vars[key] = tk.BooleanVar(value=default)
        self.var_tolerance = tk.StringVar(value=DEFAULT_TOLERANCE_LABEL)
        self.var_imageFrames = tk.IntVar(value=DEFAULT_IMAGE_FRAMES)
        self.var_status = tk.StringVar()

    def create_widgets(self, parent):
        self.frame = tk.LabelFrame(master=parent, padx=5, text="Symmetry operations",
                                   fg=Styles.TITLE_FG, bg=Styles.PANEL_BG,
                                   relief=Styles.FRAME_RELIEF, borderwidth=Styles.FRAME_BORDERWIDTH)

        # ---- symmetry support (pymatgen) ----
        self.lbl_supportHeader = tk.Label(master=self.frame, text="Symmetry support",
                                          bg=Styles.PANEL_BG, fg=Styles.TEXT_FG,
                                          font=Styles.SECTION_HEADER_FONT)
        self.lbl_status = tk.Label(master=self.frame, textvariable=self.var_status,
                                   bg=Styles.PANEL_BG, fg=Styles.MUTED_FG)
        self.btn_install = tk.Button(master=self.frame, text="install symmetry support",
                                     command=self.start_install)
        CreateTooltip(self.btn_install,
                      "Installs pymatgen (free, MIT licence) for Blender's Python, once. "
                      "Shows what will be installed and asks first")
        self.btn_remove = tk.Button(master=self.frame, text="remove symmetry support",
                                    command=self.start_remove)
        CreateTooltip(self.btn_remove, "Deletes the installed symmetry support folder (asks first)")

        self.sep_support = ttk.Separator(master=self.frame, orient="horizontal")

        # ---- options ----
        self.chk_enabled = tk.Checkbutton(master=self.frame, text="show symmetry operations",
                                          variable=self.var_enabled, bg=Styles.PANEL_BG,
                                          fg=Styles.TEXT_FG, command=self.enabled_toggled)
        CreateTooltip(self.chk_enabled,
                      "Detect the molecule's point group and make one animation per class of "
                      "symmetry operations, saved in a folder named after the input file")

        self.frm_operations = tk.Frame(master=self.frame, bg=Styles.PANEL_BG)
        self.lbl_operations = tk.Label(master=self.frm_operations, text="operations",
                                       bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.operation_checkboxes = []
        for key, text in OPERATION_OPTIONS:
            checkbox = tk.Checkbutton(master=self.frm_operations, text=text,
                                      variable=self.operation_vars[key],
                                      bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
            self.operation_checkboxes.append(checkbox)

        self.frm_display = tk.Frame(master=self.frame, bg=Styles.PANEL_BG)
        self.lbl_display = tk.Label(master=self.frm_display, text="display",
                                    bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.chk_showElements = tk.Checkbutton(master=self.frm_display, text="show planes and axes",
                                               variable=self.var_showElements,
                                               bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        CreateTooltip(self.chk_showElements,
                      "Draw the symmetry element of each animation: the rotation axis with an arrow "
                      "(Cn, Sn), the mirror plane (σ) or the inversion center (i)")
        self.chk_trace = tk.Checkbutton(master=self.frm_display, text="highlight atom and trace",
                                        variable=self.var_trace, bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        CreateTooltip(self.chk_trace,
                      "Follow the first atom the operation moves: when the operation ends, the atom "
                      "it lands on is highlighted in yellow")

        self.frm_export = tk.Frame(master=self.frame, bg=Styles.PANEL_BG)
        self.lbl_export = tk.Label(master=self.frm_export, text="export",
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.export_checkboxes = []
        for key, text, default, tooltip in EXPORT_OPTIONS:
            checkbox = tk.Checkbutton(master=self.frm_export, text=text,
                                      variable=self.export_vars[key],
                                      bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
            CreateTooltip(checkbox, tooltip)
            self.export_checkboxes.append(checkbox)

        self.frm_tolerance = tk.Frame(master=self.frame, bg=Styles.PANEL_BG)
        self.lbl_tolerance = tk.Label(master=self.frm_tolerance, text="tolerance",
                                      bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        tolerance_labels = []
        for label, value in TOLERANCE_PRESETS:
            tolerance_labels.append(label)
        self.cmb_tolerance = ttk.Combobox(master=self.frm_tolerance, textvariable=self.var_tolerance,
                                          values=tolerance_labels, width=16, state="readonly")
        CreateTooltip(self.cmb_tolerance,
                      "How far an atom may be from its symmetric partner. Use 'loose' for "
                      "structures that are only nearly symmetric")

        self.frm_frames = tk.Frame(master=self.frame, bg=Styles.PANEL_BG)
        self.lbl_frames = tk.Label(master=self.frm_frames, text="images per animation",
                                   bg=Styles.PANEL_BG, fg=Styles.TEXT_FG)
        self.scl_frames = tk.Scale(master=self.frm_frames, from_=IMAGE_FRAMES_RANGE[0],
                                   to=IMAGE_FRAMES_RANGE[1], orient="horizontal", length=200,
                                   variable=self.var_imageFrames, bg=Styles.PANEL_BG,
                                   highlightthickness=0)
        self.lbl_framesNote = tk.Label(master=self.frm_frames, text="(only with 'render as image')",
                                       bg=Styles.PANEL_BG, fg=Styles.MUTED_FG)
        CreateTooltip(self.scl_frames,
                      "Images rendered for each animation, spread evenly over the operation: "
                      "the first shows the start, the last the atoms on their equivalent positions")

    def setup_layout(self):
        self.lbl_supportHeader.grid(row=0, column=0, sticky="w", pady=(4, 0))
        self.lbl_status.grid(row=1, column=0, sticky="w")
        self.btn_install.grid(row=1, column=1, sticky="w", padx=(12, 0))
        self.btn_remove.grid(row=1, column=2, sticky="w", padx=(6, 0))
        self.sep_support.grid(row=2, column=0, columnspan=3, sticky="ew", pady=4)
        self.chk_enabled.grid(row=3, column=0, columnspan=3, sticky="w")

        self.frm_operations.grid(row=4, column=0, columnspan=2, sticky="w")
        self.lbl_operations.grid(row=0, column=0, padx=(0, 6))
        column = 1
        for checkbox in self.operation_checkboxes:
            checkbox.grid(row=0, column=column, sticky="w")
            column += 1

        self.frm_display.grid(row=5, column=0, columnspan=3, sticky="w")
        self.lbl_display.grid(row=0, column=0, padx=(0, 6))
        self.chk_showElements.grid(row=0, column=1, sticky="w")
        self.chk_trace.grid(row=0, column=2, sticky="w")
        self.frm_export.grid(row=6, column=0, columnspan=3, sticky="w")
        self.lbl_export.grid(row=0, column=0, padx=(0, 6))
        column = 1
        for checkbox in self.export_checkboxes:
            checkbox.grid(row=0, column=column, sticky="w")
            column += 1
        self.frm_tolerance.grid(row=7, column=0, columnspan=2, sticky="w", pady=2)
        self.lbl_tolerance.grid(row=0, column=0, padx=(0, 6))
        self.cmb_tolerance.grid(row=0, column=1)
        self.frm_frames.grid(row=8, column=0, columnspan=2, sticky="w", pady=(2, 4))
        self.lbl_frames.grid(row=0, column=0, padx=(0, 6), sticky="s")
        self.scl_frames.grid(row=0, column=1)
        self.lbl_framesNote.grid(row=0, column=2, padx=(6, 0), sticky="s")

    # ---------------------------------------------------------------- state

    def update_status(self):
        versions = SymmetryInstaller.installed_versions(self.t2b_folder)
        if self.is_busy():
            self.var_status.set("working on symmetry support ... (see the console)")
        elif versions:
            self.var_status.set("pymatgen installed ✓ (" + ", ".join(versions) + ")")
        else:
            self.var_status.set("pymatgen not installed - needed for symmetry")

    def update_widget_states(self):
        """Options are usable only while "show symmetry operations" is checked;
        the image slider only in image mode."""
        enabled = self.var_enabled.get()
        option_state = tk.NORMAL if enabled else tk.DISABLED
        for checkbox in self.operation_checkboxes:
            checkbox.configure(state=option_state)
        self.chk_showElements.configure(state=option_state)
        self.chk_trace.configure(state=option_state)
        for checkbox in self.export_checkboxes:
            checkbox.configure(state=option_state)
        self.cmb_tolerance.configure(state="readonly" if enabled else tk.DISABLED)
        frames_state = tk.NORMAL if (enabled and self.is_image_mode) else tk.DISABLED
        self.scl_frames.configure(state=frames_state)
        busy = self.is_busy()
        installed = len(SymmetryInstaller.installed_versions(self.t2b_folder)) > 0
        self.btn_install.configure(state=tk.DISABLED if busy else tk.NORMAL)
        self.btn_remove.configure(state=tk.NORMAL if (installed and not busy) else tk.DISABLED)

    def is_busy(self):
        return self.install_thread is not None and self.install_thread.is_alive()

    def enabled_toggled(self):
        enabled = self.var_enabled.get()
        if enabled and not SymmetryInstaller.installed_versions(self.t2b_folder) and not self.is_busy():
            # Symmetry needs pymatgen: ask (same consent window as the install button).
            if not self.start_install(enable_when_done=True):
                self.var_enabled.set(False)
                enabled = False
                print("Symmetry support was not installed - 'show symmetry operations' unchecked.")
        self.update_widget_states()
        if enabled:
            print("Symmetry operations will be animated (one file per class).")
        if self.on_symmetry_toggle:
            self.on_symmetry_toggle(enabled)

    def set_image_mode(self, is_image):
        """Called by the main window when "render as image" changes."""
        self.is_image_mode = is_image
        self.update_widget_states()

    def set_allowed(self, allowed):
        """Symmetry only applies to single molecules: unchecks itself when not allowed."""
        if not allowed and self.var_enabled.get():
            self.var_enabled.set(False)
            self.update_widget_states()
            print("Symmetry operations are only available for single molecules "
                  "(.com, .xyz, .mol2 without animation). Unchecking 'show symmetry operations'.")
            if self.on_symmetry_toggle:
                self.on_symmetry_toggle(False)

    # -------------------------------------------------------------- install

    def start_install(self, enable_when_done=False):
        """
        Finds Blender's Python, asks for consent, and starts the installer
        thread only if the user clicked Install.

        :return: True if the installation was started.
        """
        python_path = SymmetryInstaller.find_blender_python(self.get_blender_folder())
        if python_path is None:
            print("Symmetry support: Blender's Python was not found - check the Blender path in the Input tab.")
            return False
        version_tag = SymmetryInstaller.python_version_tag(python_path)
        if version_tag is None:
            print(f"Symmetry support: could not run Blender's Python ({python_path}).")
            return False
        target = SymmetryInstaller.library_folder(self.t2b_folder, version_tag)
        packages = SymmetryInstaller.pinned_packages(self.t2b_folder)
        consent = ask_install_consent(self.frame, target, packages,
                                      SymmetryInstaller.DOWNLOAD_SIZE_TEXT, self.t2b_folder)
        if not consent:
            print("Symmetry support: installation cancelled - nothing was installed.")
            return False

        print("Symmetry support: installing (progress below) ...")
        self.enable_after_install = enable_when_done
        self.install_result = {}

        def run_install():
            self.install_result["result"] = SymmetryInstaller.install(
                python_path, version_tag, self.t2b_folder, self.log_path)

        self.install_thread = threading.Thread(target=run_install, daemon=True)
        self.install_thread.start()
        self.update_status()
        self.update_widget_states()
        self.frame.after(INSTALL_POLL_MS, self.check_install)
        return True

    def check_install(self):
        """Polls the installer thread on the main thread (tkinter isn't thread-safe)."""
        if self.is_busy():
            self.frame.after(INSTALL_POLL_MS, self.check_install)
            return
        result = self.install_result.get("result")
        self.update_status()
        if result != SymmetryInstaller.RESULT_OK and self.enable_after_install:
            self.var_enabled.set(False)
            if self.on_symmetry_toggle:
                self.on_symmetry_toggle(False)
        self.enable_after_install = False
        self.update_widget_states()
        if result == SymmetryInstaller.RESULT_CHECKSUM:
            show_install_error(self.frame, "checksum", self.log_path)
        elif result == SymmetryInstaller.RESULT_FAILED:
            show_install_error(self.frame, "failed", self.log_path)

    def start_remove(self):
        versions = SymmetryInstaller.installed_versions(self.t2b_folder)
        if not versions:
            return
        folders = []
        for version_tag in versions:
            folders.append(SymmetryInstaller.library_folder(self.t2b_folder, version_tag))
        confirmed = messagebox.askyesno(
            "Remove symmetry support?",
            "This deletes:\n" + "\n".join(folders) + "\n\nThe Symmetry tab won't work until "
            "symmetry support is installed again.", default=messagebox.NO, parent=self.frame)
        if not confirmed:
            return
        if self.var_enabled.get():
            self.var_enabled.set(False)
            if self.on_symmetry_toggle:
                self.on_symmetry_toggle(False)

        def run_remove():
            for version_tag in versions:
                SymmetryInstaller.remove(self.t2b_folder, version_tag, self.log_path)

        self.install_result = {}
        self.install_thread = threading.Thread(target=run_remove, daemon=True)
        self.install_thread.start()
        self.update_status()
        self.update_widget_states()
        self.frame.after(INSTALL_POLL_MS, self.check_install)

    # --------------------------------------------------------------- values

    def is_enabled(self):
        return self.var_enabled.get()

    def get_tolerance(self):
        selected = self.var_tolerance.get()
        for label, value in TOLERANCE_PRESETS:
            if label == selected:
                return value
        return 0.15

    def get_symmetry_settings(self):
        """
        :return: {"enabled", "tolerance", "rotations", "mirror_planes", "inversion",
                  "improper_rotations", "show_elements", "trace", "image_frames",
                  "animation_files", "elements_file", "motion_data"} for the config.
        """
        settings = {
            "enabled": self.is_enabled(),
            "tolerance": self.get_tolerance(),
            "show_elements": self.var_showElements.get(),
            "trace": self.var_trace.get(),
            "image_frames": int(self.var_imageFrames.get()),
        }
        for key, text in OPERATION_OPTIONS:
            settings[key] = self.operation_vars[key].get()
        for key, text, default, tooltip in EXPORT_OPTIONS:
            settings[key] = self.export_vars[key].get()
        if settings["enabled"] and not any(settings[key] for key, *rest in EXPORT_OPTIONS):
            # Nothing to export would make a run that produces only the summary.
            self.export_vars["animation_files"].set(True)
            settings["animation_files"] = True
            print("Symmetry: no export option was checked - 'animation files' turned back on.")
        return settings

    def reset(self):
        self.var_enabled.set(False)
        for key, text in OPERATION_OPTIONS:
            self.operation_vars[key].set(True)
        self.var_showElements.set(True)
        self.var_trace.set(True)
        for key, text, default, tooltip in EXPORT_OPTIONS:
            self.export_vars[key].set(default)
        self.var_tolerance.set(DEFAULT_TOLERANCE_LABEL)
        self.var_imageFrames.set(DEFAULT_IMAGE_FRAMES)
        self.update_widget_states()
        if self.on_symmetry_toggle:
            self.on_symmetry_toggle(False)
