"""
Installs, checks and removes "symmetry support": pymatgen (point-group
detection) for Blender's own Python, in <T2B folder>/external_libs/py<XY>.

Only ever started from the consent dialog (SymmetryConsentDialog), never
automatically.

Why that folder: Blender's Python is the one that runs SymmetryDetector.py,
and a --target folder inside T2B needs no admin rights and leaves the T2B
.exe and Blender's own files untouched. Removing support = deleting it.

What gets installed: exactly the packages and versions listed in
external_data/symmetry_requirements.txt, each with its SHA-256 checksums
(pip --require-hashes): a downloaded file that doesn't match is rejected
and nothing is installed. Wheels only (--only-binary), no dependencies
pulled in beyond the list (--no-deps).

Nothing here touches tkinter: install()/remove() run in a background thread
and write their progress to the log file the Console shows.

pymatgen: MIT licence, (c) Pymatgen Development Team.
"""

import datetime
import json
import os
import shutil
import subprocess

REQUIREMENTS_RELATIVE_PATH = os.path.join("external_data", "symmetry_requirements.txt")
MANIFEST_NAME = "T2B_INSTALL.json"
PACKAGE_SOURCE = "https://pypi.org"
DOWNLOAD_SIZE_TEXT = "about 50 MB to download, about 200 MB on disk"
SELF_TEST = "from pymatgen.symmetry.analyzer import PointGroupAnalyzer"
CHECKSUM_FAILURE_TEXT = "DO NOT MATCH THE HASHES"
SEARCH_DEPTH = 5
# Windows: keep the windowed .exe from flashing a console window per command.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# install() results
RESULT_OK = "ok"
RESULT_CHECKSUM = "checksum"      # a download didn't match its checksum
RESULT_FAILED = "failed"          # anything else (network, no wheel, pip error)


def requirements_path(t2b_folder):
    return os.path.join(t2b_folder, REQUIREMENTS_RELATIVE_PATH)


def pinned_packages(t2b_folder):
    """:return: ["pymatgen-core==2026.10.31", "numpy==2.4.6", ...] from the requirements file."""
    packages = []
    with open(requirements_path(t2b_folder), "r", encoding="utf-8") as requirements_file:
        for line in requirements_file:
            line = line.strip()
            if "==" in line and not line.startswith("#") and not line.startswith("--"):
                packages.append(line.rstrip("\\").strip())
    return packages


def find_blender_python(blender_folder):
    """
    :param blender_folder: folder that holds the Blender program (as set in the Input tab).
    :return: path of Blender's bundled Python, or None.
             Windows: <folder>/<version>/python/bin/python.exe
             macOS:   Blender.app/Contents/Resources/<version>/python/bin/python3.x
    """
    if not blender_folder or not os.path.isdir(blender_folder):
        return None
    search_roots = [blender_folder, os.path.dirname(blender_folder)]
    for search_root in search_roots:
        base_depth = search_root.rstrip(os.sep).count(os.sep)
        for root, folders, files in os.walk(search_root):
            if root.count(os.sep) - base_depth > SEARCH_DEPTH:
                folders[:] = []   # don't go deeper
                continue
            if os.path.basename(root) != "bin" or os.path.basename(os.path.dirname(root)) != "python":
                continue
            for file_name in sorted(files):
                if file_name == "python.exe" or (file_name.startswith("python3.") and "-" not in file_name):
                    return os.path.join(root, file_name)
    return None


def python_version_tag(python_path):
    """:return: "py311" for Python 3.11 (asks that interpreter), or None."""
    try:
        output = subprocess.run([python_path, "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"],
                                capture_output=True, text=True, timeout=60,
                                creationflags=NO_WINDOW).stdout.split()
        return f"py{output[0]}{output[1]}"
    except Exception:
        return None


def library_folder(t2b_folder, version_tag):
    return os.path.join(t2b_folder, "external_libs", version_tag)


def installed_versions(t2b_folder):
    """:return: list of version tags (e.g. ["py311"]) that have pymatgen installed."""
    base = os.path.join(t2b_folder, "external_libs")
    found = []
    if not os.path.isdir(base):
        return found
    for name in sorted(os.listdir(base)):
        if os.path.isdir(os.path.join(base, name, "pymatgen")):
            found.append(name)
    return found


def run_logged(command, log_file):
    """Runs a command, copies its output to the log. :return: (exit code, output text)."""
    log_file.write("> " + " ".join(command) + "\n")
    log_file.flush()
    completed = subprocess.run(command, capture_output=True, text=True, creationflags=NO_WINDOW)
    output = (completed.stdout or "") + (completed.stderr or "")
    log_file.write(output)
    log_file.flush()
    return completed.returncode, output


def self_test(python_path, target, log_file):
    code = f"import sys; sys.path.insert(0, {target!r}); {SELF_TEST}; print('pymatgen import OK')"
    exit_code, output = run_logged([python_path, "-I", "-c", code], log_file)
    return exit_code == 0


def write_manifest(target, python_path, version_tag, packages):
    manifest = {
        "installed": datetime.datetime.now().isoformat(timespec="seconds"),
        "installed_by": "TheorChem2Blender Symmetry tab",
        "blender_python": python_path,
        "python": version_tag,
        "source": PACKAGE_SOURCE,
        "checksums_verified": True,
        "packages": packages,
    }
    with open(os.path.join(target, MANIFEST_NAME), "w", encoding="utf-8") as manifest_file:
        json.dump(manifest, manifest_file, indent=2)


def install(python_path, version_tag, t2b_folder, log_path):
    """
    Installs the pinned, checksum-verified packages for Blender's Python.
    Meant to run in a background thread; progress goes to log_path.

    :return: RESULT_OK, RESULT_CHECKSUM or RESULT_FAILED.
    """
    target = library_folder(t2b_folder, version_tag)
    folder_existed = os.path.isdir(target)
    with open(log_path, "a", encoding="utf-8", newline="") as log_file:
        log_file.write(f"Symmetry support: installing pymatgen for Blender's Python ({version_tag}) "
                       f"into {target} ({DOWNLOAD_SIZE_TEXT}).\n")
        exit_code, output = run_logged([python_path, "-m", "pip", "--version"], log_file)
        if exit_code != 0:
            log_file.write("Symmetry support: pip is missing in Blender's Python - adding it.\n")
            run_logged([python_path, "-m", "ensurepip", "--user"], log_file)

        os.makedirs(target, exist_ok=True)
        command = [python_path, "-m", "pip", "install", "--disable-pip-version-check",
                   "--upgrade", "--no-deps", "--only-binary=:all:", "--require-hashes",
                   "--target", target, "-r", requirements_path(t2b_folder)]
        exit_code, output = run_logged(command, log_file)

        if exit_code == 0 and self_test(python_path, target, log_file):
            write_manifest(target, python_path, version_tag, pinned_packages(t2b_folder))
            log_file.write("Symmetry support: installed (checksums verified).\n")
            return RESULT_OK

        if not folder_existed:
            shutil.rmtree(target, ignore_errors=True)   # leave nothing half-installed
        if CHECKSUM_FAILURE_TEXT in output:
            log_file.write("Symmetry support: STOPPED - a downloaded file did not match its "
                           "checksum. Nothing was installed.\n")
            return RESULT_CHECKSUM
        log_file.write("Symmetry support: installation failed - see the messages above. "
                       "Nothing was installed.\n")
        return RESULT_FAILED


def remove(t2b_folder, version_tag, log_path):
    """
    Deletes external_libs/<version_tag> (and external_libs/ if it ends up empty).
    Refuses any path outside <T2B folder>/external_libs.
    """
    base = os.path.realpath(os.path.join(t2b_folder, "external_libs"))
    target = os.path.realpath(library_folder(t2b_folder, version_tag))
    with open(log_path, "a", encoding="utf-8", newline="") as log_file:
        if os.path.dirname(target) != base:
            log_file.write(f"Symmetry support: refusing to delete {target} (outside external_libs).\n")
            return False
        shutil.rmtree(target, ignore_errors=True)
        if os.path.isdir(base) and not os.listdir(base):
            os.rmdir(base)
        log_file.write(f"Symmetry support: removed {target}.\n")
    return True
