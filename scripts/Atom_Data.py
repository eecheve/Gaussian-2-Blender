import json
import os

class Ionic:
    """
    Represents an ionic radius with charge, coordination, and radius.

    :param charge: (int) The ionic charge (default is 0).
    :param coordination: (str) The coordination environment (default is an empty string).
    :param radius: (float) The ionic radius (default is 0.0).
    """
    def __init__(self, charge=0, coordination="", radius=0.0):
        self.charge = charge
        self.coordination = coordination
        self.radius = radius
        
    def set_radius(self, value: float):
        """
        Sets the ionic radius.

        :param value: (float) The new radius value.
        """
        self.radius = value

class Atom_Data:
    """
    Stores atomic data including covalent radius, van der Waals radius, RGBA color values, and ionic data.

    :param radius: (float) The covalent radius of the atom.
    :param vanDerWaals: (float) The van der Waals radius (default is 0.00 if not reported).
    :param color: (tuple) RGBA values representing the atom color (default is gray: (0.5, 0.5, 0.5, 1)).
    :param ionicData: (list) A list of Ionic objects representing ionic data (default is a list with one default Ionic instance).
    """

    def __init__(self, radius: float, vanDerWaals=0.00, color=(0.5,0.5,0.5, 1), ionicData=[Ionic()]): # Gray is the default color if none is specified
        self.radius = radius #covalent radius
        self.vanDerWaals = vanDerWaals #default is set temprarilly as 0.00 is radius is not reported
        self.color = color #RGBA values: default is gray
        self.ionicData = ionicData

    def get_radius(self):
        """
        Gets the atom's covalent radius.

        :return: The covalent radius of the atom.
        :rtype: float
        """
        return self.radius

    def get_color(self):
        """
        Gets the RGBA color values of the atom.

        :return: A tuple of 4 float values representing the RGBA color.
        :rtype: tuple
        """
        return self.color
    
    def get_vanDerWaals(self):
        """
        Gets the van der Waals radius of the atom.

        :return: The van der Waals radius.
        :rtype: float
        """
        return self.vanDerWaals
    
    def get_ionicData(self):
        return self.ionicData
    
def load_ionic_radii(json_path=None):
    """
    Loads the ionic radii table from external_data/ionic_radii.json - the
    single source of truth shared with the GUI (gui/Ionic.py).

    :param json_path: (str) Optional path override (defaults to
                      <project>/external_data/ionic_radii.json, found relative
                      to this file, the same way BondOrderCalculator finds
                      covalent_radii.json).
    :return: (dict[str, list[Ionic]]) Element symbol -> its ionic radii. Every
             element in the file has a key; elements without ionic data map to
             an empty list.
    """
    if json_path is None:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "..", "external_data", "ionic_radii.json")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {
        symbol: [Ionic(int(row["charge"]), row["coordination"], float(row["radius"])) for row in rows]
        for symbol, rows in data["elements"].items()
    }

IonicRadii = load_ionic_radii()

def load_metal_symbols(json_path=None):
    """
    Element symbols flagged as metals in external_data/elements.json (the
    element table shared with the GUI). Used by the Unit Cells tab's
    "hide metal-metal bonds" option.

    :param json_path: (str) Optional path override.
    :return: (set[str]) Metal element symbols.
    """
    if json_path is None:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "..", "external_data", "elements.json")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {row["symbol"] for row in data["elements"] if row.get("metal")}

METALS = load_metal_symbols()

# Atom data: radii measured in Angstroms, taken from the reference below:
# "Atomic Radii of the Elements," in CRC Handbook of Chemistry and Physics, 101st Edition
# (Internet Version 2020), John R. Rumble, ed., CRC Press/Taylor & Francis, Boca Raton, FL
# Elements arranged alphabetically, except for 'Dummy' which is a placeholder for non-elements
Dummy = Atom_Data(radius=0.01, color=(1.0, 0.65, 1.0, 1))

Actinium = Atom_Data(2.01, 2.47, ionicData=IonicRadii["Ac"])
Aluminum = Atom_Data(1.24, 1.84, ionicData=IonicRadii["Al"])
Americium = Atom_Data(1.73, 2.44, ionicData=IonicRadii["Am"])
Antimony = Atom_Data(1.40, 2.06, ionicData=IonicRadii["Sb"])
Argon = Atom_Data(1.01, 1.88, ionicData=IonicRadii["Ar"])
Arsenic = Atom_Data(1.20, 1.85, ionicData=IonicRadii["As"])
Astatine = Atom_Data(1.48, 2.02, (0.99, 0.28, 0.11, 1), ionicData=IonicRadii["At"])
Barium = Atom_Data(2.06, 2.68, ionicData=IonicRadii["Ba"])
Berkelium = Atom_Data(1.68, 2.44, ionicData=IonicRadii["Bk"])
Beryllium = Atom_Data(0.99, 1.53, (0.13, 0.96, 0.55, 1), ionicData=IonicRadii["Be"])
Bismuth = Atom_Data(1.50, 2.07, (0.53, 0.84, 0.55, 1), ionicData=IonicRadii["Bi"])
Bohrium = Atom_Data(1.41, ionicData=IonicRadii["Bh"])
Boron = Atom_Data(0.84, 1.92, (1.00, 0.70, 0.70, 1), ionicData=IonicRadii["B"])
Bromine = Atom_Data(1.17, 1.85, (0.76, 0.00, 0.14, 1), ionicData=IonicRadii["Br"])
Cadmium = Atom_Data(1.40, 2.18, ionicData=IonicRadii["Cd"])
Calcium = Atom_Data(1.74, 2.31, (0.94, 0.00, 0.36, 1), ionicData=IonicRadii["Ca"])
Californium = Atom_Data(1.68, 2.45, ionicData=IonicRadii["Cf"])
Carbon = Atom_Data(0.75, 1.70, (0.10, 0.10, 0.10, 1), ionicData=IonicRadii["C"])
Cerium = Atom_Data(1.84, 2.42, ionicData=IonicRadii["Ce"])
Cesium = Atom_Data(2.38, 3.43, ionicData=IonicRadii["Cs"])
Chlorine = Atom_Data(1.00, 1.75, (0.00, 0.94, 0.26, 1), ionicData=IonicRadii["Cl"])
Chromium = Atom_Data(1.30, 2.06, ionicData=IonicRadii["Cr"])
Cobalt = Atom_Data(1.18, 2.00, (0.00, 0.39, 0.94, 1), ionicData=IonicRadii["Co"])
Copernicium = Atom_Data(1.22, ionicData=IonicRadii["Cn"])
Copper = Atom_Data(1.22, 1.96, (0.00, 0.94, 0.75, 1), ionicData=IonicRadii["Cu"])
Curium = Atom_Data(1.68, 2.45, ionicData=IonicRadii["Cm"])
Darmstadtium = Atom_Data(1.28, ionicData=IonicRadii["Ds"])
Dubnium = Atom_Data(1.49, ionicData=IonicRadii["Db"])
Dysprosium = Atom_Data(1.80, 2.31, ionicData=IonicRadii["Dy"])
Einsteinium = Atom_Data(1.65, 2.45, ionicData=IonicRadii["Es"])
Erbium = Atom_Data(1.77, 2.29, ionicData=IonicRadii["Er"])
Europium = Atom_Data(1.83, 2.35, (1.00, 0.18, 0.39, 1), ionicData=IonicRadii["Eu"])
Fermium = Atom_Data(1.67, 2.45, ionicData=IonicRadii["Fm"])
Flerovium = Atom_Data(1.43, ionicData=IonicRadii["Fl"])
Fluorine = Atom_Data(0.60, 1.47, (0.00, 0.90, 0.00, 1), ionicData=IonicRadii["F"])
Francium = Atom_Data(2.42, 3.48, ionicData=IonicRadii["Fr"])
Gadolinium = Atom_Data(1.82, 2.34, ionicData=IonicRadii["Gd"])
Gallium = Atom_Data(1.23, 1.87, ionicData=IonicRadii["Ga"])
Germanium = Atom_Data(1.20, 2.11, ionicData=IonicRadii["Ge"])
Gold = Atom_Data(1.30, 2.14, (0.99, 0.95, 0.11, 1), ionicData=IonicRadii["Au"])
Hafnium = Atom_Data(1.64, 2.23, ionicData=IonicRadii["Hf"])
Hassium = Atom_Data(1.34, ionicData=IonicRadii["Hs"])
Helium = Atom_Data(0.37, 1.40, ionicData=IonicRadii["He"])
Holmium = Atom_Data(1.79, 2.30, ionicData=IonicRadii["Ho"])
Hydrogen = Atom_Data(0.32, 1.10, (0.80, 0.80, 0.80, 1), ionicData=IonicRadii["H"])
Indium = Atom_Data(1.42, 1.93, ionicData=IonicRadii["In"])
Iodine = Atom_Data(1.36, 1.98, (0.49, 0.03, 0.73, 1), ionicData=IonicRadii["I"])
Iridium = Atom_Data(1.32, 2.13, ionicData=IonicRadii["Ir"])
Iron = Atom_Data(1.24, 2.04, (0.47, 0.05, 0.13, 1), ionicData=IonicRadii["Fe"])
Krypton = Atom_Data(1.16, 2.02, ionicData=IonicRadii["Kr"])
Lanthanum = Atom_Data(1.94, 2.43, ionicData=IonicRadii["La"])
Lawrencium = Atom_Data(1.61, 2.46, ionicData=IonicRadii["Lr"])
Lead = Atom_Data(1.45, 2.02, (0.06, 0.06, 0.06, 1), ionicData=IonicRadii["Pb"])
Lithium = Atom_Data(1.30, 1.82, (0.96, 0.13, 0.76, 1), ionicData=IonicRadii["Li"])
Livermorium = Atom_Data(1.75, ionicData=IonicRadii["Lv"])
Lutetium = Atom_Data(1.74, 2.24, ionicData=IonicRadii["Lu"])
Magnesium = Atom_Data(1.40, 1.73, (0.90, 0.90, 0.90, 1), ionicData=IonicRadii["Mg"])
Manganese = Atom_Data(1.29, 2.05, (0.94, 0.00, 0.80, 1), ionicData=IonicRadii["Mn"])
Meitnerium = Atom_Data(1.29, ionicData=IonicRadii["Mt"])
Mendelevium = Atom_Data(1.73, 2.46, ionicData=IonicRadii["Md"])
Mercury = Atom_Data(1.32, 2.23, ionicData=IonicRadii["Hg"])
Molybdenum = Atom_Data(1.46, 2.17, ionicData=IonicRadii["Mo"])
Moscovium = Atom_Data(1.62, ionicData=IonicRadii["Mc"])
Neodymium = Atom_Data(1.88, 2.39, ionicData=IonicRadii["Nd"])
Neon = Atom_Data(0.62, 1.54, ionicData=IonicRadii["Ne"])
Neptunium = Atom_Data(1.80, 2.39, ionicData=IonicRadii["Np"])
Nickel = Atom_Data(1.17, 1.97, ionicData=IonicRadii["Ni"])
Nihonium = Atom_Data(1.36, ionicData=IonicRadii["Nh"])
Niobium = Atom_Data(1.56, 2.18, ionicData=IonicRadii["Nb"])
Nitrogen = Atom_Data(0.71, 1.55, (0.00, 0.00, 0.90, 1), ionicData=IonicRadii["N"])
Nobelium = Atom_Data(1.76, 2.46, ionicData=IonicRadii["No"])
Oganesson = Atom_Data(1.57, ionicData=IonicRadii["Og"])
Osmium = Atom_Data(1.36, 2.16, ionicData=IonicRadii["Os"])
Oxygen = Atom_Data(0.64, 1.52, (0.90, 0.00, 0.00 ,1), ionicData=IonicRadii["O"])
Palladium = Atom_Data(1.30, 2.10, ionicData=IonicRadii["Pd"])
Phosphorus = Atom_Data(1.09, 1.80, (0.85, 0.00, 0.95, 1), ionicData=IonicRadii["P"])
Platinum = Atom_Data(1.30, 2.13, ionicData=IonicRadii["Pt"])
Plutonium = Atom_Data(1.80, 2.43, (1.00, 0.80, 0.00, 1), ionicData=IonicRadii["Pu"])
Polonium = Atom_Data(1.42, 1.97, (0.53, 1.00, 0.32, 1), ionicData=IonicRadii["Po"])
Potassium = Atom_Data(2.00, 2.75, (0.60, 0.00, 0.94, 1), ionicData=IonicRadii["K"])
Praseodymium = Atom_Data(1.90, 2.40, ionicData=IonicRadii["Pr"])
Promethium = Atom_Data(1.86, 2.38, ionicData=IonicRadii["Pm"])
Protactinium = Atom_Data(1.84, 2.43, ionicData=IonicRadii["Pa"])
Radium = Atom_Data(2.11, 2.83, ionicData=IonicRadii["Ra"])
Radon = Atom_Data(1.46, 2.20, (0.57, 0.99, 0.10, 1), ionicData=IonicRadii["Rn"])
Rhenium = Atom_Data(1.41, ionicData=IonicRadii["Re"])
Rhodium = Atom_Data(1.34, 2.10, ionicData=IonicRadii["Rh"])
Roentgenium = Atom_Data(1.21, ionicData=IonicRadii["Rg"])
Rubidium = Atom_Data(2.15, 3.03, ionicData=IonicRadii["Rb"])
Ruthenium = Atom_Data(1.36, 2.13, ionicData=IonicRadii["Ru"])
Rutherfordium = Atom_Data(1.57, ionicData=IonicRadii["Rf"])
Samarium = Atom_Data(1.85, 2.36, ionicData=IonicRadii["Sm"])
Scandium = Atom_Data(1.59, 2.15, (0.94, 0.70, 0.00, 1), ionicData=IonicRadii["Sc"])
Seaborgium = Atom_Data(1.43, ionicData=IonicRadii["Sg"])
Selenium = Atom_Data(1.18, 1.90, ionicData=IonicRadii["Se"])
Silicon = Atom_Data(1.14, 2.10, (0.95, 1.00, 0.48, 1), ionicData=IonicRadii["Si"])
Silver = Atom_Data(1.36, 2.11, (0.83, 0.83, 0.83, 1), ionicData=IonicRadii["Ag"])
Sodium = Atom_Data(1.60, 2.27, (0.00, 0.50, 0.76, 1), ionicData=IonicRadii["Na"])
Strontium = Atom_Data(1.90, 2.49, ionicData=IonicRadii["Sr"])
Sulfur = Atom_Data(1.04, 1.80, (0.94, 0.94, 0.00, 1), ionicData=IonicRadii["S"])
Tantalum = Atom_Data(1.58, 2.22, ionicData=IonicRadii["Ta"])
Technetium = Atom_Data(1.38, 2.16, ionicData=IonicRadii["Tc"])
Tellurium = Atom_Data(1.37, 2.06, ionicData=IonicRadii["Te"])
Tennessine = Atom_Data(1.65, ionicData=IonicRadii["Ts"])
Terbium = Atom_Data(1.81, 2.33, ionicData=IonicRadii["Tb"])
Thallium = Atom_Data(1.44, 1.96, ionicData=IonicRadii["Tl"])
Thorium = Atom_Data(1.90, 2.45, ionicData=IonicRadii["Th"])
Thulium = Atom_Data(1.77, 2.27, ionicData=IonicRadii["Tm"])
Tin = Atom_Data(1.40, 2.17, ionicData=IonicRadii["Sn"])
Titanium = Atom_Data(1.48, 2.11, ionicData=IonicRadii["Ti"])
Tungsten = Atom_Data(1.50, 2.18, ionicData=IonicRadii["W"])
Uranium = Atom_Data(1.83, 2.41, (0.53, 1.00, 0.32, 1), ionicData=IonicRadii["U"])
Vanadium = Atom_Data(1.44, 2.07, ionicData=IonicRadii["V"])
Xenon = Atom_Data(1.36, 2.16, ionicData=IonicRadii["Xe"])
Ytterbium = Atom_Data(1.78, 2.26, ionicData=IonicRadii["Yb"])
Yttrium = Atom_Data(1.76, 2.32, ionicData=IonicRadii["Y"])
Zinc = Atom_Data(1.20, 2.01, ionicData=IonicRadii["Zn"])
Zirconium = Atom_Data(1.64, 2.23, ionicData=IonicRadii["Zr"])


Elements = { #element symbols, their covalent radii & their RGBA color values
    "Xx": Dummy,
    "Ac": Actinium,
    "Al": Aluminum,
    "Am": Americium,
    "Sb": Antimony,
    "Ar": Argon,
    "As": Arsenic,
    "At": Astatine,
    "Ba": Barium,
    "Bk": Berkelium,
    "Be": Beryllium,
    "Bi": Bismuth,
    "Bh": Bohrium,
    "B": Boron,
    "Br": Bromine,
    "Cd": Cadmium,
    "Ca": Calcium,
    "Cf": Californium,
    "C": Carbon,
    "Ce": Cerium,
    "Cs": Cesium,
    "Cl": Chlorine,
    "Cr": Chromium,
    "Co": Cobalt,
    "Cn": Copernicium,
    "Cu": Copper,
    "Cm": Curium,
    "Ds": Darmstadtium,
    "Db": Dubnium,
    "Dy": Dysprosium,
    "Es": Einsteinium,
    "Er": Erbium,
    "Eu": Europium,
    "Fm": Fermium,
    "Fl": Flerovium,
    "F": Fluorine,
    "Fr": Francium,
    "Gd": Gadolinium,
    "Ga": Gallium,
    "Ge": Germanium,
    "Au": Gold,
    "Hf": Hafnium,
    "Hs": Hassium,
    "He": Helium,
    "Ho": Holmium,
    "H": Hydrogen,
    "In": Indium,
    "I": Iodine,
    "Ir": Iridium,
    "Fe": Iron,
    "Kr": Krypton,
    "La": Lanthanum,
    "Lr": Lawrencium,
    "Pb": Lead,
    "Li": Lithium,
    "Lv": Livermorium,
    "Lu": Lutetium,
    "Mg": Magnesium,
    "Mn": Manganese,
    "Mt": Meitnerium,
    "Md": Mendelevium,
    "Hg": Mercury,
    "Mo": Molybdenum,
    "Mc": Moscovium,
    "Nd": Neodymium,
    "Ne": Neon,
    "Np": Neptunium,
    "Ni": Nickel,
    "Nh": Nihonium,
    "Nb": Niobium,
    "N": Nitrogen,
    "No": Nobelium,
    "Og": Oganesson,
    "Os": Osmium,
    "O": Oxygen,
    "Pd": Palladium,
    "P": Phosphorus,
    "Pt": Platinum,
    "Pu": Plutonium,
    "Po": Polonium,
    "K": Potassium,
    "Pr": Praseodymium,
    "Pm": Promethium,
    "Pa": Protactinium,
    "Ra": Radium,
    "Rn": Radon,
    "Re": Rhenium,
    "Rh": Rhodium,
    "Rg": Roentgenium,
    "Rb": Rubidium,
    "Ru": Ruthenium,
    "Rf": Rutherfordium,
    "Sm": Samarium,
    "Sc": Scandium,
    "Sg": Seaborgium,
    "Se": Selenium,
    "Si": Silicon,
    "Ag": Silver,
    "Na": Sodium,
    "Sr": Strontium,
    "S": Sulfur,
    "Ta": Tantalum,
    "Tc": Technetium,
    "Te": Tellurium,
    "Ts": Tennessine,
    "Tb": Terbium,
    "Tl": Thallium,
    "Th": Thorium,
    "Tm": Thulium,
    "Sn": Tin,
    "Ti": Titanium,
    "W": Tungsten,
    "U": Uranium,
    "V": Vanadium,
    "Xe": Xenon,
    "Yb": Ytterbium,
    "Y": Yttrium,
    "Zn": Zinc,
    "Zr": Zirconium,
    }