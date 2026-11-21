from gui.DataPaths import load_external_json


class Ionic:
    """Ionic radius entry: charge, coordination (e.g. 'VI', 'IVSQ', 'VI-hs') and radius in Angstrom."""
    def __init__(self, charge=0, coordination="N/A", radius=0.0):
        self.charge = charge
        self.coordination = coordination
        self.radius = radius

    def set_radius(self, value: float):
        self.radius = value


def load_ionic_radii(json_path=None):
    """
    Loads external_data/ionic_radii.json - the single source of truth for
    ionic radii, shared with the Blender side (scripts/Atom_Data.py).

    :param json_path: (str) Optional path override.
    :return: (dict[str, list[Ionic]]) Element symbol -> its ionic radii
             (empty list = no ionic data for that element).
    """
    if json_path is None:
        data = load_external_json("ionic_radii.json")
    else:
        import json
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    return {
        symbol: [Ionic(int(row["charge"]), row["coordination"], float(row["radius"])) for row in rows]
        for symbol, rows in data["elements"].items()
    }


class IonData(object):
    """Ionic radii for all 118 elements, loaded from external_data/ionic_radii.json."""
    IonicRadii = load_ionic_radii()
