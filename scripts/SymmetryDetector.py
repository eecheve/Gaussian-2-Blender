"""
Point group detection with pymatgen, run as its own process.

T2B never imports this file inside Blender: SymmetryRunner starts it with
Blender's Python executable, so that
  - a slow detection can be stopped after a time limit (a separate process
    can be killed, a function call inside Blender can't), and
  - pymatgen's own numpy/scipy (installed in external_libs/) never mix with
    the numpy Blender has already loaded.

Usage:  python SymmetryDetector.py request.json result.json

request.json: {"symbols": [...], "coordinates": [[x, y, z], ...],
               "tolerance": 0.15, "library_path": ".../external_libs/py311"}
result.json:  {"status": "ok", "point_group": "C2v", "center": [x, y, z],
               "operations": [3x3 rotation matrices about the center]}
          or  {"status": "error", "message": "..."}

Symmetry detection by pymatgen's PointGroupAnalyzer (MIT licence),
S. P. Ong et al., Comput. Mater. Sci. 68 (2013) 314-319.
"""

import json
import sys


def detect(request):
    library_path = request.get("library_path")
    if library_path:
        sys.path.insert(0, library_path)
    from pymatgen.core import Molecule
    from pymatgen.symmetry.analyzer import PointGroupAnalyzer

    molecule = Molecule(request["symbols"], request["coordinates"])
    analyzer = PointGroupAnalyzer(molecule, tolerance=request.get("tolerance", 0.3))
    operations = []
    for operation in analyzer.get_symmetry_operations():
        operations.append(operation.rotation_matrix.tolist())
    return {
        "status": "ok",
        "point_group": analyzer.sch_symbol,
        # pymatgen works on the molecule centered at its center of mass;
        # the operations are rotations/reflections about that point.
        "center": list(molecule.center_of_mass),
        "operations": operations,
    }


def main():
    request_path, result_path = sys.argv[1], sys.argv[2]
    with open(request_path, "r", encoding="utf-8") as request_file:
        request = json.load(request_file)
    try:
        result = detect(request)
    except Exception as error:
        result = {"status": "error", "message": f"{type(error).__name__}: {error}"}
    with open(result_path, "w", encoding="utf-8") as result_file:
        json.dump(result, result_file)


if __name__ == "__main__":
    main()
