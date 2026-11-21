"""
Resolves the ionic radii the user picked in the Ions tab into one radius per
element, and splits a structure's atoms into ions and regular atoms.

Replaces the original CreateIonDataFromInput / RemoveNonSpecifiedIons /
GetIonDataFromInput / RemoveSpecifiedIonsFromElementDict / GetIonPositions
chain. The key fix: each ion's radius is looked up only in its *own*
element's table. The old lookup searched every specified element's table and
kept the last match, so two ions sharing a charge and coordination (e.g.
Ca2+ VI and Mg2+ VI in dolomite) both got the same radius.

Rules (also enforced in the GUI before conversion):
- The same element may only be listed once -> ValueError (conversion stops).
- An element that isn't in the structure -> WARNING, ignored.
- A (charge, coordination) pair that doesn't exist for that element, or an
  element with no ionic data -> WARNING, the element is rendered with its
  covalent radius instead.

Pure Python (no bpy), so it can be unit-tested outside Blender.
"""
import re

import Atom_Data

# Coordination labels written by older versions of the program (typos for
# Shannon's VI high-spin / low-spin entries). Accepted and translated so old
# configs keep working.
LEGACY_COORDINATION = {"0-hs": "VI-hs", "0-ls": "VI-ls"}


def element_of(label):
    """
    Element symbol of an atom label, ignoring its index and any Blender
    duplicate suffix: 'Ca01' -> 'Ca', 'Ca013.002' -> 'Ca', 'Ca' -> 'Ca'.

    (Replaces the old ''.join(i for i in label if not i.isdigit()) idiom,
    which turned 'Ca01.001' into 'Ca.'.)

    :param label: (str) Atom label or bare symbol.
    :return: (str) Element symbol.
    """
    match = re.match(r"[A-Za-z]+", label.split('.')[0])
    return match.group(0) if match else label


def normalize_coordination(coordination):
    """Strips whitespace and maps legacy labels ('0-hs') to current ones ('VI-hs')."""
    coordination = str(coordination).strip()
    return LEGACY_COORDINATION.get(coordination, coordination)


def warn(message):
    """Console warning, formatted so it stands out in output.log."""
    print(f"WARNING (ions): {message}")


def resolve_ion_radii(ion_input_list, elements_present, ionic_table=None):
    """
    Turns the Ions tab rows into {symbol: Ionic(charge, coordination, radius)}.

    :param ion_input_list: (list[dict]) t2b_config.json "ions" rows, each
                           {"element": "Ca", "charge": "2", "coordination": "VI"}.
    :param elements_present: (list[str]) Element symbols in the structure.
    :param ionic_table: (dict[str, list[Ionic]]) Defaults to Atom_Data.IonicRadii
                        (loaded from external_data/ionic_radii.json).
    :raises ValueError: if the same element is listed more than once.
    :return: (dict[str, Ionic]) Only elements that resolved to a radius. Elements
             missing here are rendered with their covalent radius.
    """
    if ionic_table is None:
        ionic_table = Atom_Data.IonicRadii
    present = set(elements_present)

    symbols = [str(row.get("element", "")).strip() for row in ion_input_list]
    duplicates = sorted({s for s in symbols if symbols.count(s) > 1})
    if duplicates:
        raise ValueError(
            "The same element was specified more than once in the Ions tab: "
            f"{', '.join(duplicates)}. Specify each element only once.")

    resolved = {}
    for row, symbol in zip(ion_input_list, symbols):
        coordination = normalize_coordination(row.get("coordination", ""))
        try:
            charge = int(str(row.get("charge", "")).strip())
        except ValueError:
            warn(f"{symbol}: invalid charge {row.get('charge')!r}; using its covalent radius instead.")
            continue

        if symbol not in present:
            warn(f"{symbol}{charge:+d} ({coordination}) was specified but there is no {symbol} "
                 "in this structure; ignored.")
            continue

        candidates = ionic_table.get(symbol, [])
        match = next((ion for ion in candidates
                      if ion.charge == charge and ion.coordination == coordination), None)
        if match is None:
            available = ", ".join(f"({ion.charge},{ion.coordination})" for ion in candidates) or "none"
            warn(f"no ionic radius for {symbol}{charge:+d} with coordination {coordination} "
                 f"(available: {available}); using its covalent radius instead.")
            continue

        resolved[symbol] = Atom_Data.Ionic(charge, coordination, match.radius)
        print(f"4.1: {symbol}{charge:+d} ({coordination}) -> ionic radius {match.radius} A")
    return resolved


def split_by_ions(names_and_pos, ion_radii):
    """
    Splits labelled atom positions into ions (elements with a resolved ionic
    radius) and everything else.

    :param names_and_pos: (dict[str, Vector]) Atom label -> position.
    :param ion_radii: (dict[str, Ionic]) Output of resolve_ion_radii.
    :return: (tuple) (ion_positions, other_positions), both label -> position.
    """
    ion_positions, other_positions = {}, {}
    for label, position in names_and_pos.items():
        target = ion_positions if element_of(label) in ion_radii else other_positions
        target[label] = position
    return ion_positions, other_positions
