"""
Turns the symmetry operations found by pymatgen (3x3 matrices about the
molecule's center) into what T2B animates: one entry per class, with the
element's geometry, a representative operation and the atom mapping.
No bpy - plain numpy, so it can be tested on its own.

Reading a 3x3 operation matrix M:
  det(M) = +1 -> proper rotation Cn: rotation angle from the trace,
                 axis = the direction M leaves unchanged.
  det(M) = -1 -> improper. P = -M is a proper rotation (angle phi, axis a)
                 and M = inversion x P, which is an Sn rotation of phi + 180
                 degrees about a. Special cases: phi = 0 -> inversion i,
                 phi = 180 -> reflection through the plane with normal a.

Classes: A and B are in the same class when B = g A g^-1 for some
operation g of the group. Classes that are powers of the same element
(C4 and C4^3, both turning about the same axis) are merged, so each
animated "class" is one kind of element.

Elements (export options "all elements in one file" / "export motion data"):
one entry per symmetry ELEMENT rather than per class - every mirror plane,
every rotation axis (one per axis line and type, at its highest order), every
improper axis, the inversion center - each named after the atoms it leaves in
place and the atoms it moves (see element_name).
"""

import math

import numpy as np

MATRIX_TOLERANCE = 1e-3


# ---------------------------------------------------------------- geometry

def rotation_angle_and_axis(proper_matrix):
    """
    :return: (angle in radians in [0, pi], unit axis) of a proper rotation.
             At 180 degrees the sign of the axis is arbitrary.
    """
    cosine = (np.trace(proper_matrix) - 1.0) / 2.0
    angle = math.acos(min(1.0, max(-1.0, cosine)))
    if angle < 1e-6:
        return 0.0, np.array([0.0, 0.0, 1.0])
    if abs(angle - math.pi) < 1e-4:
        # sin(angle) ~ 0: the axis is the largest column of (M + I) / 2
        symmetric = (proper_matrix + np.identity(3)) / 2.0
        column = int(np.argmax(np.linalg.norm(symmetric, axis=0)))
        axis = symmetric[:, column]
        return math.pi, axis / np.linalg.norm(axis)
    axis = np.array([proper_matrix[2, 1] - proper_matrix[1, 2],
                     proper_matrix[0, 2] - proper_matrix[2, 0],
                     proper_matrix[1, 0] - proper_matrix[0, 1]])
    return angle, axis / np.linalg.norm(axis)


MAX_ORDER = 24


def order_and_power(angle):
    """
    :return: (n, k) with angle = k * 360/n degrees, smallest n (angle in (0, pi]).
             E.g. 144 degrees -> (5, 2): the C5^2 operation of an icosahedron.
    """
    turns = angle / (2.0 * math.pi)
    for order in range(1, MAX_ORDER + 1):
        power = turns * order
        if abs(power - round(power)) < 0.01 and round(power) > 0:
            return order, int(round(power))
    return int(round(1.0 / turns)), 1


def describe_operation(matrix):
    """
    :return: dict {"type": "E"|"C"|"S"|"i"|"sigma", "order": n, "axis": unit vector
             (rotation axis, Sn axis or plane normal), "angle_deg": rotation angle}.
             The axis is flipped when needed so the turn is counterclockwise
             (right-hand rule) by at most 180 degrees.
    """
    if np.allclose(matrix, np.identity(3), atol=MATRIX_TOLERANCE):
        return {"type": "E", "order": 1, "axis": None, "angle_deg": 0.0}
    if np.linalg.det(matrix) > 0:
        angle, axis = rotation_angle_and_axis(matrix)
        order, power = order_and_power(angle)
        return {"type": "C", "order": order, "power": power, "axis": axis,
                "angle_deg": math.degrees(angle)}
    if np.allclose(matrix, -np.identity(3), atol=MATRIX_TOLERANCE):
        return {"type": "i", "order": 2, "axis": None, "angle_deg": 180.0}
    phi, axis = rotation_angle_and_axis(-matrix)
    if abs(phi - math.pi) < 1e-4:
        return {"type": "sigma", "order": 1, "axis": axis, "angle_deg": 0.0}
    # Sn: rotation by phi + 180 degrees about the axis, then reflection.
    sn_angle = (phi + math.pi) % (2.0 * math.pi)
    if sn_angle > math.pi:
        sn_angle = 2.0 * math.pi - sn_angle   # same operation, axis reversed
        axis = -axis
    order, power = order_and_power(sn_angle)
    return {"type": "S", "order": order, "power": power, "axis": axis,
            "angle_deg": math.degrees(sn_angle)}


def operation_label(description):
    if description["type"] in ("C", "S"):
        return f"{description['type']}{description['order']}"
    return description["type"]


# ----------------------------------------------------------------- classes

def same_matrix(first, second):
    return np.allclose(first, second, atol=MATRIX_TOLERANCE)


def index_of_matrix(matrices, target):
    for index in range(len(matrices)):
        if same_matrix(matrices[index], target):
            return index
    return None


def conjugacy_classes(matrices):
    """
    :return: list of classes, each a list of operation indices.
             Uses B = g A g^-1; for rotation/reflection matrices g^-1 = g transposed.
    """
    unassigned = list(range(len(matrices)))
    classes = []
    while unassigned:
        first = unassigned[0]
        members = []
        for g in matrices:
            conjugate = g @ matrices[first] @ g.T
            index = index_of_matrix(matrices, conjugate)
            if index is not None and index not in members:
                members.append(index)
        members.sort()
        classes.append(members)
        for index in members:
            if index in unassigned:
                unassigned.remove(index)
    return classes


def axis_line_key(axis):
    """Key identifying an axis line regardless of direction (rounded, sign fixed)."""
    vector = np.array(axis, dtype=float)
    for component in vector:
        if abs(component) > 1e-3:
            if component < 0:
                vector = -vector
            break
    return tuple(np.round(vector, 3))


# ----------------------------------------------------------------- mapping

def atom_mapping(matrix, center, coordinates, symbols):
    """
    :return: list where entry i is the index of the atom that atom i lands on
             (the nearest atom of the same element after the operation).
    """
    relative = coordinates - center
    moved = relative @ matrix.T
    mapping = []
    for i in range(len(symbols)):
        best_index = i
        best_distance = None
        for j in range(len(symbols)):
            if symbols[j] != symbols[i]:
                continue
            distance = np.linalg.norm(moved[i] - relative[j])
            if best_distance is None or distance < best_distance:
                best_distance = distance
                best_index = j
        mapping.append(best_index)
    return mapping


def tracer_atom(mapping):
    """:return: (moved atom index, destination index) for the first atom the operation moves, or (None, None)."""
    for index in range(len(mapping)):
        if mapping[index] != index:
            return index, mapping[index]
    return None, None


# --------------------------------------------------------------- elements

def principal_axis(descriptions):
    """:return: the rotation axis with the highest order (first one found), or None."""
    best = None
    for description in descriptions:
        if description["type"] != "C":
            continue
        if best is None or description["order"] > best["order"]:
            best = description
    if best is None:
        return None
    return best["axis"]


def plane_kind(normals, axis):
    """'h' if every plane of the class is perpendicular to the principal axis,
    'v' if any contains it, otherwise ''."""
    if axis is None:
        return ""
    contains_axis = False
    all_perpendicular = True
    for normal in normals:
        alignment = abs(float(np.dot(normal, axis)))
        if alignment < 1e-2:
            contains_axis = True
        if alignment < 1.0 - 1e-2:
            all_perpendicular = False
    if all_perpendicular:
        return "h"
    if contains_axis:
        return "v"
    return ""


def choose_representative(members, descriptions):
    """
    The operation to animate: a turn of exactly 360/n degrees (not C3^2 etc.),
    preferring the axis pointing most toward +z, then +x (repeatable choice).
    """
    best_index = members[0]
    best_score = None
    for index in members:
        description = descriptions[index]
        smallest_turn = description.get("power", 1) == 1
        axis = description["axis"]
        if axis is None:
            direction_score = 0.0
        else:
            direction_score = float(axis[2]) * 10.0 + float(axis[0])
        score = (1 if smallest_turn else 0, direction_score)
        if best_score is None or score > best_score:
            best_score = score
            best_index = index
    return best_index


def symmetry_classes(operations, center, coordinates, symbols):
    """
    :param operations: list of 3x3 matrices (pymatgen, about ``center``).
    :param center: molecule center (center of mass).
    :param coordinates: (N, 3) atom positions, same frame.
    :param symbols: element symbols in atom order.
    :return: list of dicts, one per animated class, identity excluded:
             {"name", "label", "type", "order", "size" (operations in the class),
              "axis", "angle_deg", "matrix", "mapping", "tracer", "destination",
              "axes" (every axis/normal of the class)}
    """
    matrices = []
    for operation in operations:
        matrices.append(np.array(operation, dtype=float))
    center = np.array(center, dtype=float)
    coordinates = np.array(coordinates, dtype=float)

    descriptions = []
    for matrix in matrices:
        descriptions.append(describe_operation(matrix))
    main_axis = principal_axis(descriptions)

    # merge classes that are powers of the same element (same label, same axis lines)
    merged = {}
    order_of_keys = []
    for members in conjugacy_classes(matrices):
        first = descriptions[members[0]]
        if first["type"] == "E":
            continue
        label = operation_label(first)
        lines = set()
        for index in members:
            if descriptions[index]["axis"] is not None:
                lines.add(axis_line_key(descriptions[index]["axis"]))
        key = (label, frozenset(lines))
        if key not in merged:
            merged[key] = []
            order_of_keys.append(key)
        merged[key].extend(members)

    classes = []
    for key in order_of_keys:
        members = merged[key]
        representative = choose_representative(members, descriptions)
        description = descriptions[representative]
        mapping = atom_mapping(matrices[representative], center, coordinates, symbols)
        moved_atom, destination = tracer_atom(mapping)
        axes = []
        seen_lines = []
        for index in members:
            axis = descriptions[index]["axis"]
            if axis is not None and axis_line_key(axis) not in seen_lines:
                seen_lines.append(axis_line_key(axis))
                axes.append([float(value) for value in axis])
        entry = {
            "label": key[0],
            "type": description["type"],
            "order": description["order"],
            "size": len(members),
            "axis": None if description["axis"] is None else [float(v) for v in description["axis"]],
            "angle_deg": description["angle_deg"],
            "matrix": matrices[representative].tolist(),
            "mapping": mapping,
            "tracer": moved_atom,
            "destination": destination,
            "axes": axes,
            "members": list(members),
        }
        if description["type"] == "sigma":
            normals = []
            for axis in axes:
                normals.append(np.array(axis))
            entry["plane_kind"] = plane_kind(normals, main_axis)
        classes.append(entry)

    assign_names(classes)
    return classes


def assign_names(classes):
    """
    Names used for files: C3, S4, i, sigma_h, sigma_v (numbered _1, _2 when a
    point group has several classes with the same name, e.g. C2_1 and C2_2 in D4h).
    """
    base_names = []
    for entry in classes:
        if entry["type"] == "sigma":
            kind = entry.get("plane_kind", "")
            base = "sigma_" + kind if kind else "sigma"
        else:
            base = entry["label"]
        base_names.append(base)
    for index in range(len(classes)):
        base = base_names[index]
        count = base_names.count(base)
        if count == 1:
            classes[index]["name"] = base
        else:
            number = base_names[:index + 1].count(base)
            classes[index]["name"] = f"{base}_{number}"


# ------------------------------------------------------- linear molecules

def is_linear_group(point_group):
    """pymatgen writes the infinite groups as "C*v" and "D*h"."""
    return "*" in point_group


def linear_classes(point_group, center, coordinates, symbols):
    """
    Linear molecules have infinitely many rotations and mirror planes, which
    pymatgen doesn't list. One representative of each is built here:
      C_inf   - the molecular axis (any angle; animated as a full turn)
      sigma_v - one plane containing the axis
      D*h only: sigma_h (perpendicular plane through the center),
                C2 (one axis perpendicular to the molecule), i.
    """
    center = np.array(center, dtype=float)
    coordinates = np.array(coordinates, dtype=float)
    relative = coordinates - center
    eigenvalues, eigenvectors = np.linalg.eigh(relative.T @ relative)
    axis = eigenvectors[:, 2]                     # direction of the atoms
    if axis[2] < 0:
        axis = -axis
    helper = np.array([1.0, 0.0, 0.0]) if abs(axis[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    perpendicular = np.cross(axis, helper)
    perpendicular = perpendicular / np.linalg.norm(perpendicular)
    identity = np.identity(3)

    entries = [
        ("C_inf", "C_inf", "C", 0, axis, 360.0, identity),
        ("sigma_v", "sigma", "sigma", 1, perpendicular, 0.0,
         identity - 2.0 * np.outer(perpendicular, perpendicular)),
    ]
    if point_group.startswith("D"):
        entries.append(("sigma_h", "sigma", "sigma", 1, axis, 0.0,
                        identity - 2.0 * np.outer(axis, axis)))
        entries.append(("C2", "C2", "C", 2, perpendicular, 180.0,
                        2.0 * np.outer(perpendicular, perpendicular) - identity))
        entries.append(("i", "i", "i", 2, None, 180.0, -identity))

    classes = []
    for name, label, kind, order, element_axis, angle, matrix in entries:
        mapping = atom_mapping(matrix, center, coordinates, symbols)
        moved_atom, destination = tracer_atom(mapping)
        classes.append({
            "name": name, "label": label, "type": kind, "order": order, "size": 1,
            "axis": None if element_axis is None else [float(v) for v in element_axis],
            "angle_deg": angle, "matrix": matrix.tolist(), "mapping": mapping,
            "tracer": moved_atom, "destination": destination,
            "axes": [] if element_axis is None else [[float(v) for v in element_axis]],
        })
    return classes


def classes_for_result(result, coordinates, symbols):
    """Entry point: the detector's result -> list of classes to animate."""
    if is_linear_group(result["point_group"]):
        return linear_classes(result["point_group"], result["center"], coordinates, symbols)
    return symmetry_classes(result["operations"], result["center"], coordinates, symbols)


# ------------------------------------------------------- elements, one by one

ELEMENT_TYPE_ORDER = {"C": 0, "S": 1, "sigma": 2, "i": 3}


def sign_fixed(axis):
    """The same axis line always written with the same sign (first non-zero component positive)."""
    vector = np.array(axis, dtype=float)
    for component in vector:
        if abs(component) > 1e-3:
            return vector if component > 0 else -vector
    return vector


def mapping_groups(mapping):
    """
    :return: (fixed atom indices, moved groups). A moved group is one cycle of
             the permutation, starting at its lowest index and following the
             operation (i -> mapping[i]); groups are in order of their first atom.
             None if the mapping is not a permutation (a failed match).
    """
    if sorted(mapping) != list(range(len(mapping))):
        return None
    fixed, groups, seen = [], [], set()
    for start in range(len(mapping)):
        if mapping[start] == start:
            fixed.append(start)
            continue
        if start in seen:
            continue
        cycle, atom = [], start
        while atom not in seen:
            seen.add(atom)
            cycle.append(atom)
            atom = mapping[atom]
        groups.append(cycle)
    return fixed, groups


def element_name(prefix, mapping, labels):
    """
    sigma_<atoms on the plane>_x_<swapped pairs>, C<n>_<atoms on the axis>_x_<cycles>,
    S<n>_..., i_<atom at the center>_x_<swapped pairs>.

    Atom labels as T2B writes them (C01, H02 ...); "-" = moved to, "," separates
    groups, "_x_" separates the atoms left in place from the atoms moved. An
    element with no atom on it starts directly with "_x_". No dots, brackets,
    colons or slashes: three.js strips those from node names.
    Methane: sigma_C01,H02,H03_x_H04-H05  C3_C01,H02_x_H03-H04-H05  S4_C01_x_H02-H03-H04-H05
    """
    parts = mapping_groups(mapping)
    if parts is None:
        return None
    fixed, groups = parts
    name = prefix
    if fixed:
        name += "_" + ",".join(labels[i] for i in fixed)
    if groups:
        name += "_x_" + ",".join("-".join(labels[i] for i in cycle) for cycle in groups)
    return name


def element_prefix(kind, order):
    if kind == "sigma":
        return "sigma"
    if kind == "i":
        return "i"
    if kind == "C" and order == 0:
        return "Cinf"
    return f"{kind}{order}"


def element_entry(kind, order, axis, angle_deg, matrix, class_name, center, coordinates,
                  symbols, labels, plane_kind_value=None):
    mapping = atom_mapping(matrix, center, coordinates, symbols)
    moved_atom, destination = tracer_atom(mapping)
    parts = mapping_groups(mapping)
    fixed, groups = parts if parts is not None else ([], [])
    entry = {
        "name": element_name(element_prefix(kind, order), mapping, labels),
        "type": kind, "order": order, "class": class_name,
        "axis": None if axis is None else [float(v) for v in axis],
        "angle_deg": float(angle_deg), "matrix": np.array(matrix).tolist(),
        "mapping": mapping, "tracer": moved_atom, "destination": destination,
        "on": [labels[i] for i in fixed],
        "moved": [[labels[i] for i in cycle] for cycle in groups],
    }
    if kind == "sigma":
        entry["plane_kind"] = plane_kind_value or ""
    return entry


def symmetry_elements(operations, center, coordinates, symbols, labels, classes):
    """
    :param classes: this molecule's symmetry_classes (for each element's class name).
    :return: one dict per element (identity excluded), in a fixed order - rotation
             axes by decreasing order, improper axes, planes, inversion center - each
             {"name", "type", "order", "class", "axis", "angle_deg", "matrix" (the
             360/n operation, counterclockwise about +axis), "mapping", "tracer",
             "destination", "on", "moved"} (+ "plane_kind" for planes).
    """
    matrices = [np.array(operation, dtype=float) for operation in operations]
    center = np.array(center, dtype=float)
    coordinates = np.array(coordinates, dtype=float)
    descriptions = [describe_operation(matrix) for matrix in matrices]
    class_of = {}
    kind_of_class = {}
    for entry in classes:
        kind_of_class[entry["name"]] = entry.get("plane_kind", "")
        for index in entry.get("members", []):
            class_of[index] = entry["name"]

    elements = []
    # Planes and the inversion center: one element per operation.
    for index, description in enumerate(descriptions):
        if description["type"] == "sigma":
            # A plane's kind (h, v or none) is its class's: judged one plane at a time
            # against an arbitrary principal axis, planes of one class would disagree.
            normal = sign_fixed(description["axis"])
            class_name = class_of.get(index, "sigma")
            elements.append(element_entry(
                "sigma", 1, normal, 0.0, matrices[index], class_name, center,
                coordinates, symbols, labels, kind_of_class.get(class_name, "")))
        elif description["type"] == "i":
            elements.append(element_entry("i", 2, None, 180.0, matrices[index],
                                          class_of.get(index, "i"), center, coordinates,
                                          symbols, labels))
    # Proper and improper axes: one element per axis line and type, at its highest order,
    # animated by the 360/n turn counterclockwise about the sign-fixed axis.
    for kind in ("C", "S"):
        lines = {}
        for index, description in enumerate(descriptions):
            if description["type"] != kind:
                continue
            key = axis_line_key(description["axis"])
            lines.setdefault(key, []).append(index)
        for key, members in lines.items():
            order = max(descriptions[i]["order"] for i in members)
            axis = sign_fixed(descriptions[members[0]]["axis"])
            angle = 360.0 / order
            representative = None
            for i in members:
                d = descriptions[i]
                if d["order"] == order and d.get("power", 1) == 1:
                    if float(np.dot(d["axis"], axis)) > 0 or order == 2:
                        representative = i
                        break
            if representative is None:          # only the inverse turn was listed: build the matrix
                representative = members[0]
            matrix = rotation_matrix(axis, math.radians(angle))
            if kind == "S":
                matrix = (np.identity(3) - 2.0 * np.outer(axis, axis)) @ matrix
            elements.append(element_entry(kind, order, axis, angle, matrix,
                                          class_of.get(representative, f"{kind}{order}"),
                                          center, coordinates, symbols, labels))
    elements.sort(key=lambda e: (ELEMENT_TYPE_ORDER[e["type"]], -e["order"], e["name"] or ""))
    make_unique(elements)
    return elements


def rotation_matrix(axis, angle):
    """Counterclockwise rotation by angle (radians) about the unit axis (right-hand rule)."""
    x, y, z = np.array(axis, dtype=float) / np.linalg.norm(axis)
    c, s, t = math.cos(angle), math.sin(angle), 1.0 - math.cos(angle)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
                     [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])


def make_unique(elements):
    """A failed atom match gives no name; two identical names get _2, _3 (both should be rare)."""
    seen = {}
    for index, element in enumerate(elements):
        name = element["name"] or f"{element_prefix(element['type'], element['order'])}_{index + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 1
        element["name"] = name


def elements_for_result(result, classes, coordinates, symbols, labels):
    """Entry point: the detector's result -> one entry per symmetry element."""
    if is_linear_group(result["point_group"]):
        center = np.array(result["center"], dtype=float)
        coords = np.array(coordinates, dtype=float)
        elements = []
        for entry in classes:
            axis = entry["axis"]
            elements.append(element_entry(entry["type"], entry["order"], axis, entry["angle_deg"],
                                          np.array(entry["matrix"]), entry["name"], center, coords,
                                          symbols, labels, entry.get("plane_kind")))
        elements.sort(key=lambda e: (ELEMENT_TYPE_ORDER[e["type"]], -e["order"], e["name"] or ""))
        make_unique(elements)
        return elements
    return symmetry_elements(result["operations"], result["center"], coordinates, symbols,
                             labels, classes)
