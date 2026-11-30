"""
Runs SymmetryDetector.py in a separate Python process with an atom limit
and a time limit, and returns its result (or None with a console message).

The Python executable is Blender's own (sys.executable inside Blender), and
pymatgen is looked up in <T2B folder>/external_libs/py<major><minor>, where
the Symmetry tab's "install symmetry support" button puts it.
"""

import json
import os
import subprocess
import sys
import tempfile

MAX_ATOMS = 300
TIME_LIMIT_SECONDS = 120
# Windows: don't open a console window for the detector process.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

SCRIPTS_FOLDER = os.path.dirname(os.path.abspath(__file__))
T2B_FOLDER = os.path.dirname(SCRIPTS_FOLDER)
DETECTOR_SCRIPT = os.path.join(SCRIPTS_FOLDER, "SymmetryDetector.py")


def library_folder():
    """:return: external_libs/py311 (for Python 3.11), matching this Python's version."""
    version_tag = f"py{sys.version_info.major}{sys.version_info.minor}"
    return os.path.join(T2B_FOLDER, "external_libs", version_tag)


def python_executable():
    """
    :return: path of a Python interpreter with the same version as this one.
             Inside Blender sys.executable is Blender's bundled Python; if it
             ever points at the Blender program itself, look next to it.
    """
    executable = sys.executable
    name = os.path.basename(executable).lower()
    if not name.startswith("blender"):
        return executable
    blender_folder = os.path.dirname(executable)
    for root, folders, files in os.walk(blender_folder):
        for file_name in files:
            if file_name.lower() in ("python.exe", f"python{sys.version_info.major}.{sys.version_info.minor}"):
                return os.path.join(root, file_name)
    return executable


def detect_symmetry(symbols, coordinates, tolerance):
    """
    :param symbols: element symbols, in atom order.
    :param coordinates: [[x, y, z], ...] in the same order.
    :param tolerance: (float) Å, how far an atom may be from its symmetric partner.
    :return: detector result dict ({"point_group", "center", "operations"}) or None.
    """
    if len(symbols) > MAX_ATOMS:
        print(f"Symmetry: {len(symbols)} atoms is above the limit of {MAX_ATOMS} - symmetry skipped.")
        return None
    if not os.path.isdir(os.path.join(library_folder(), "pymatgen")):
        print("Symmetry: pymatgen is not installed - use 'install symmetry support' in the "
              "Symmetry tab. Symmetry skipped.")
        return None

    work_folder = tempfile.mkdtemp(prefix="t2b_symmetry_")
    request_path = os.path.join(work_folder, "request.json")
    result_path = os.path.join(work_folder, "result.json")
    request = {"symbols": symbols, "coordinates": coordinates, "tolerance": tolerance,
               "library_path": library_folder()}
    with open(request_path, "w", encoding="utf-8") as request_file:
        json.dump(request, request_file)

    command = [python_executable(), "-I", DETECTOR_SCRIPT, request_path, result_path]
    try:
        subprocess.run(command, timeout=TIME_LIMIT_SECONDS, check=False, creationflags=NO_WINDOW)
    except subprocess.TimeoutExpired:
        print(f"Symmetry: detection took longer than {TIME_LIMIT_SECONDS} s - symmetry skipped.")
        return None

    if not os.path.isfile(result_path):
        print("Symmetry: the detector stopped without a result - symmetry skipped.")
        return None
    with open(result_path, "r", encoding="utf-8") as result_file:
        result = json.load(result_file)
    if result.get("status") != "ok":
        print(f"Symmetry: detection failed ({result.get('message')}) - symmetry skipped.")
        return None
    return result
