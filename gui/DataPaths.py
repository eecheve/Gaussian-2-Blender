"""
Locates and loads the JSON data files in external_data/ (ionic radii,
element table, ...) for the GUI, whether it runs as a script or as the
frozen TheorChem2Blender executable.
"""
import json
import os
import sys


def project_root():
    """
    Folder that contains external_data/. Mirrors
    TheorChem2Blender._initialize_g2b_path: next to the .exe when frozen
    (../Resources inside a macOS .app), otherwise the repository root.

    :return: (str) Absolute path.
    """
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        if sys.platform == "darwin":
            return os.path.abspath(os.path.join(exe_dir, "..", "Resources"))
        return exe_dir
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load_external_json(file_name):
    """
    :param file_name: (str) File inside external_data/, e.g. "elements.json".
    :return: (dict) Parsed JSON.
    """
    path = os.path.join(project_root(), "external_data", file_name)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
