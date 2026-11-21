"""
Builds the atom set and bond list for a "textbook" (closed) unit cell or
supercell from a periodic structure (e.g. a .vasp file).

A .vasp file lists each atom of the repeating pattern exactly once, with
fractional coordinates in [0, 1). Rendering only those atoms (the "minimal
set") leaves out the periodic images that sit on the cell's faces, edges and
corners, so a rocksalt cell shows 1 of its 8 corner atoms. This module adds
those images:

- closed cell: every periodic image whose fractional coordinates fall inside
  [0, N] along each axis (N = growth count along that axis), boundaries
  included. Bonds are only kept between atoms that are actually present, so
  no bond ever points into a neighboring cell that isn't being rendered.
- clipped cell: same as closed, plus images whose center is just outside the
  cell but whose sphere still reaches into it (within `margin` Angstrom).
  Those extra atoms get no bonds; AtomClipper cuts every sphere at the cell
  faces in Blender afterwards.

This module is pure Python + numpy (no bpy), so it can be tested outside
Blender.

Atom labels follow the convention used everywhere else in the program:
element symbol + 1-based index, zero-padded to 2 digits (3 if the *input
file* has 100 or more atoms). The original atoms always come first, in file
order, so their labels (e.g. "Ca01") are identical to the ones the minimal
set uses - highlighting and forced bonds written for the file keep working.
Periodic images continue the numbering after them (e.g. "Ca13", "Ca14").
"""
import itertools
import re

import numpy as np

# Fractional-coordinate tolerance used to decide whether an atom sits on a
# cell boundary (e.g. 0.9999999 is treated as 1.0).
DEFAULT_TOLERANCE = 1e-3

BOND_ORDER_TO_CHAR = {1: '-', 1.5: '%', 2: '=', 3: '#'}


def label_digits(number_of_input_atoms):
    """
    :param number_of_input_atoms: (int) Atoms in the original input file.
    :return: (int) Zero-padding width used for atom labels (2, or 3 for 100+ atoms).
    """
    return 3 if number_of_input_atoms >= 100 else 2


def make_label(symbol, index, digits):
    """
    :param symbol: (str) Element symbol, e.g. "Ca".
    :param index: (int) 1-based atom index.
    :param digits: (int) Minimum zero-padding width.
    :return: (str) Label such as "Ca01" or "Ca113".
    """
    return f"{symbol}{index:0{digits}d}"


def cartesian_to_fractional(cartesian, lattice):
    """
    :param cartesian: (array Nx3) Cartesian coordinates.
    :param lattice: (array 3x3) Lattice vectors a, b, c as rows.
    :return: (array Nx3) Fractional coordinates.
    """
    return np.asarray(cartesian, dtype=float) @ np.linalg.inv(lattice)


def wrap_fractional(fractional, tolerance=DEFAULT_TOLERANCE):
    """
    Wraps fractional coordinates into [0, 1). Values within `tolerance` of 1
    become 0, so an atom written at 0.99999 is treated as sitting on the
    origin face (its image at 1.0 is then added by the closed-cell step).

    :param fractional: (array Nx3) Fractional coordinates.
    :param tolerance: (float) Boundary tolerance.
    :return: (array Nx3) Wrapped fractional coordinates.
    """
    wrapped = fractional - np.floor(fractional + tolerance)
    wrapped[np.abs(wrapped) < tolerance] = 0.0
    return wrapped


def _pair_cutoff(symbol_a, symbol_b, calculator):
    """
    Largest distance at which BondOrderCalculator could still report a bond
    between two elements - used only to skip pairs that are obviously too
    far apart before calling the (slower) calculator.
    """
    radii = calculator.covalent_radii_json
    single_a = (radii.get(symbol_a) or [None])[0]
    single_b = (radii.get(symbol_b) or [None])[0]
    cutoff = 0.0
    if single_a is not None and single_b is not None:
        cutoff = 1.15 * (single_a + single_b)
    for order, threshold in calculator.custom_thresholds.get(frozenset((symbol_a, symbol_b)), []):
        cutoff = max(cutoff, threshold)
    return cutoff + 0.05


def find_periodic_bonds(symbols, fractional, lattice, calculator):
    """
    Finds every bond of the infinite periodic structure, expressed in terms
    of the original atoms: atom i in the home cell is bonded to atom j in the
    cell shifted by `shift` (a tuple of integers -1/0/1).

    Each unordered bond is listed once: for i < j every shift is checked; for
    i == j (an atom bonded to its own image) only the "positive" half of the
    shifts is checked, since shift s and -s describe the same bond.

    :param symbols: (list[str]) Element symbol of each original atom.
    :param fractional: (array Nx3) Wrapped fractional coordinates.
    :param lattice: (array 3x3) Lattice vectors as rows.
    :param calculator: (BondOrderCalculator) Bond order heuristic (with any
                       custom thresholds already set on it).
    :return: (list) [(i, j, (sa, sb, sc), bond_char), ...]
    """
    shifts = [s for s in itertools.product((-1, 0, 1), repeat=3)]
    cartesian = fractional @ lattice
    cutoffs = {}
    bonds = []
    n = len(symbols)
    for i in range(n):
        for j in range(i, n):
            key = (symbols[i], symbols[j])
            if key not in cutoffs:
                cutoffs[key] = _pair_cutoff(symbols[i], symbols[j], calculator)
            cutoff = cutoffs[key]
            for shift in shifts:
                if i == j and shift <= (0, 0, 0):
                    continue  # skips the atom itself and the mirrored half
                pos_j = cartesian[j] + np.asarray(shift) @ lattice
                distance = np.linalg.norm(pos_j - cartesian[i])
                if distance > cutoff:
                    continue
                order = calculator.get_bond_order_from_coordinates(
                    symbols[i], symbols[j], cartesian[i], pos_j)
                char = BOND_ORDER_TO_CHAR.get(order)
                if char is not None:
                    bonds.append((i, j, shift, char))
    return bonds


def _margin_in_fractional(lattice, margin):
    """
    Converts a Cartesian margin (Angstrom) into a fractional margin per axis,
    using the distance between each pair of opposite cell faces.
    """
    volume = abs(np.linalg.det(lattice))
    a, b, c = lattice
    face_spacing = np.array([
        volume / np.linalg.norm(np.cross(b, c)),
        volume / np.linalg.norm(np.cross(c, a)),
        volume / np.linalg.norm(np.cross(a, b)),
    ])
    return margin / face_spacing


def build_cell(symbols, fractional, lattice, periodic_bonds, repeats=(1, 1, 1),
               clipped_margin=None, tolerance=DEFAULT_TOLERANCE):
    """
    Generates the closed (or clipped) cell for the given growth counts.

    :param symbols: (list[str]) Element symbol of each original atom.
    :param fractional: (array Nx3) Wrapped fractional coordinates in [0, 1).
    :param lattice: (array 3x3) Lattice vectors as rows.
    :param periodic_bonds: (list) Output of find_periodic_bonds().
    :param repeats: (tuple) (nx, ny, nz) growth counts.
    :param clipped_margin: (float|None) If given, also add images whose center
                           lies within this many Angstrom outside the cell
                           (for clipped rendering). They never get bonds.
    :param tolerance: (float) Boundary tolerance in fractional units.
    :return: (dict) {
                "coords": [[symbol, x, y, z], ...]  # originals first
                "labels": [label, ...]              # same order as coords
                "bonds": [(label_a, label_b, bond_char), ...],
                "inside": [bool, ...]               # False = clipped-only extra atom
             }
    """
    repeats = np.asarray(repeats, dtype=int)
    n = len(symbols)
    digits = label_digits(n)
    if clipped_margin:
        frac_margin = _margin_in_fractional(lattice, clipped_margin)
    else:
        frac_margin = np.zeros(3)

    upper = repeats + tolerance
    lower = -tolerance * np.ones(3)
    # Every integer cell translation that could place an image inside the
    # (possibly margin-padded) region.
    ranges = [range(-1 if frac_margin[k] > 0 else 0, repeats[k] + 1) for k in range(3)]

    atoms = []      # (base_index, translation tuple, fractional position, inside)
    index_of = {}   # (base_index, translation) -> position in atoms
    # Originals first, at translation (0,0,0), so their labels match the file.
    for i in range(n):
        index_of[(i, (0, 0, 0))] = len(atoms)
        atoms.append((i, (0, 0, 0), fractional[i], True))
    for translation in itertools.product(*ranges):
        t = np.asarray(translation)
        for i in range(n):
            if translation == (0, 0, 0):
                continue
            f = fractional[i] + t
            inside = bool(np.all(f >= lower) and np.all(f <= upper))
            if not inside:
                if not clipped_margin:
                    continue
                if np.any(f < -frac_margin - tolerance) or np.any(f > repeats + frac_margin + tolerance):
                    continue
            index_of[(i, translation)] = len(atoms)
            atoms.append((i, translation, f, inside))

    coords, labels, inside_flags = [], [], []
    for position, (i, translation, f, inside) in enumerate(atoms):
        cart = f @ lattice
        coords.append([symbols[i], float(cart[0]), float(cart[1]), float(cart[2])])
        labels.append(make_label(symbols[i], position + 1, digits))
        inside_flags.append(inside)

    bonds = []
    for position, (i, translation, f, inside) in enumerate(atoms):
        if not inside:
            continue
        for bi, bj, shift, char in periodic_bonds:
            # Each periodic bond is anchored on its first atom (bi); look up
            # the partner image and keep the bond only if it exists here.
            if bi != i:
                continue
            partner_key = (bj, tuple(int(x) for x in np.asarray(translation) + np.asarray(shift)))
            partner = index_of.get(partner_key)
            if partner is None or not atoms[partner][3]:
                continue
            bonds.append((labels[position], labels[partner], char))

    return {"coords": coords, "labels": labels, "bonds": bonds, "inside": inside_flags}


def element_of(label):
    """'Ca013' -> 'Ca'"""
    match = re.match(r"([A-Za-z]+)", label)
    return match.group(1) if match else label
