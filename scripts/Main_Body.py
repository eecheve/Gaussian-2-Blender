import bpy
import sys
import os
from bpy import context, data
from math import radians, degrees
from mathutils import Vector
from typing import Callable, Dict, Optional

import importlib

blend_file_dir = os.path.dirname(bpy.data.filepath) #folder location for ReadMolecules00.blend
os.chdir(blend_file_dir) #ensuring the environment is in the correct file path
if blend_file_dir not in sys.path:
    sys.path.append(blend_file_dir)
    
import Receive_Parameters

class Main_Body(object):
    """
    Main class for managing molecule processing in Blender. Handles reading, refining, 
    and exporting molecular structures while managing parent-child relations and animations.
    """
    # Largest unit cell growth allowed along any axis (the GUI offers 1-3).
    MAX_GROWTH = 3
    UNIT_CELL_DISPLAY_MODES = ("closed", "minimal", "clipped")
    def __init__(self, i_file_type, i_folder_path, i_file_name, o_folder_path, o_file_name,
                 represent_type, o_file_type, is_ionic, unit_cell, ion_input_list, is_animation,
                 atom_hl_list, bond_hl_list, forced_bonds_list, custom_bond_thresholds, animation_frames,
                 unit_cell_repeats, miller_indices, polyhedra_centers, unit_cell_display="closed",
                 unit_cell_boundary_color="white", hide_metal_metal_bonds=True,
                 image_settings=None, symmetry_settings=None):
        """
        Initializes the Main_Body class with input and output parameters.

        :param i_file_type: Type of input file (.xyz or .com).
        :param i_folder_path: Path to input folder.
        :param i_file_name: Name of the input file.
        :param o_folder_path: Path to output folder.
        :param o_file_name: Name of the output file.
        :param represent_type: Representation type for molecules.
        :param o_file_type: Output file format.
        :param is_ionic: "1"/"0" - whether the input has ions with specified charge/coordination.
        :param unit_cell: "1"/"0" - whether the input contains a unit cell.
        :param ion_input_list: list of dicts, one per specified ion, each with
                                "element"/"charge"/"coordination" keys.
        :param is_animation: Determines if animation should be applied.
        :param atom_hl_list: List of atoms to highlight.
        :param bond_hl_list: List of bonds to highlight.
        :param forced_bonds_list: List of bonds to overwrite.
        :param animation_frames: string list of all the atoms and cartesian coordinates for every frame.
        :param unit_cell_display: (str) How .vasp unit cells are built:
                                  "closed" (default) - textbook cell, with the periodic images
                                  that sit on faces/edges/corners added;
                                  "minimal" - only the atoms listed in the file (original behavior);
                                  "clipped" - closed cell with atom spheres cut at the cell faces.
        :param unit_cell_boundary_color: (str) "white" (default) or "black" - color of the
                                         unit cell boundary edges.
        :param hide_metal_metal_bonds: (bool) Unit cell mode only: don't draw bonds between two
                                       metal atoms (e.g. Ca-Ca in CaF2, Sr-Ti in SrTiO3), which the
                                       distance-based bond detection otherwise finds because metal
                                       covalent radii are large. A custom threshold set for a pair in
                                       the Customization tab takes precedence.
        :param image_settings: (dict) Image tab settings (see ImageRenderer). When
                               "render_as_image" is true, Manage_Export renders PNG
                               image(s) instead of exporting a 3D file.
        :param symmetry_settings: (dict) Symmetry tab settings (see SymmetryShowcase). When
                                  "enabled" is true (molecules only, not animations), one
                                  animation per class of symmetry operations is made.
        """
        self._readers: Dict[str, Callable[[], None]] = {
                    ".com":  self.Read_com_File,
                    ".xyz":  self.Read_xyz_File,
                    ".mol2": self.Read_mol2_File,
                    ".vasp": self.Read_vasp_File
                }

        # Same pattern as self._readers above: a dict of bound methods, one
        # per mutually-exclusive processing mode (see Get_Processing_Mode
        # and Run_Conversion). Each one is a complete, self-contained entry
        # point that runs its whole mode's pipeline start to finish - no
        # arguments needed, since each owns whatever looping it requires
        # internally (only "unit_cell" ever loops, for growth-cell batches).
        self.pipeline_for_mode: Dict[str, Callable[[], None]] = {
                    "unit_cell": self.Run_Unit_Cell_Mode,
                    "animation": self.Run_Animation_Mode,
                    "symmetry":  self.Run_Symmetry_Mode,
                    "static":    self.Run_Static_Mode
                }

        self.i_file_type = i_file_type
        self.i_folder_path = i_folder_path
        self.i_file_name = i_file_name
        self.o_folder_path = o_folder_path
        self.o_file_name = o_file_name
        self.represent_type = represent_type
        self.o_file_type = o_file_type
        self.is_ionic = is_ionic
        self.unit_cell = unit_cell
        self.ion_input_list = ion_input_list
        self.is_animation = is_animation
        self.atom_hl_list = atom_hl_list
        self.bond_hl_list = bond_hl_list
        self.forced_bonds_list = forced_bonds_list
        self.custom_bond_thresholds = custom_bond_thresholds
        self.animation_frames = animation_frames
        self.unit_cell_repeats = unit_cell_repeats
        self.miller_indices = miller_indices
        self.polyhedra_centers = polyhedra_centers
        if unit_cell_display not in self.UNIT_CELL_DISPLAY_MODES:
            print(f"Unknown unit_cell_display '{unit_cell_display}', using 'closed'")
            unit_cell_display = "closed"
        self.unit_cell_display = unit_cell_display
        self.unit_cell_boundary_color = unit_cell_boundary_color
        self.hide_metal_metal_bonds = hide_metal_metal_bonds
        if image_settings is None:
            image_settings = {"render_as_image": False}
        self.image_settings = image_settings
        if symmetry_settings is None:
            symmetry_settings = {"enabled": False}
        self.symmetry_settings = symmetry_settings
        self.lattice_vectors = []     # a, b, c (scaled) - .vasp only
        self._periodic_bonds = None   # cached CellBuilder.find_periodic_bonds result
        
        self.coords = []
        self.number_of_elements = 0
        self.unit_cell_points = []

        # Snapshot of connect_with_symbols taken right after the input file
        # is parsed (see the __main__ block), before any growth-cell export
        # mutates or extends it. Each growth-cell export restores from this
        # snapshot so replicated/forbidden-bond edits from one export never
        # leak into the next.
        self.base_connect_with_symbols = []
        
        self.names_and_pos = {}
        self.materials_dict = {}
        self.element_data = {}
        self.ion_data = {}
        self.connect_with_symbols = []
        self.bond_list = []
        self.ion_input = {}
        self.elements_present = []
        
        self.imported_modules = {}  # Dictionary to store dynamically loaded modules
        self.load_modules()  # Load all modules dynamically


    def load_modules(self):
        """
        Dynamically imports all required modules and stores them in self.imported_modules.

        :return: None
        """
        MODULES_TO_IMPORT = [
            "Atom_Data", "Refine_Elements",
            "Create_Materials", "Primitives", "Export_Data", "Ions",
            "Instantiate_Molecules", "Animate", "Clear_Transforms",
            "XyzReader", "ComReader", "AtomHighlighter", "BondOverwriter", "VaspReader", "Mol2Reader",
            "BoundBoxBuilder", "UnitCellReplicator", "SceneCleaner"
        ]

        blend_file_dir = os.path.dirname(bpy.data.filepath)
        os.chdir(blend_file_dir)  # Set the correct file path
        if blend_file_dir not in sys.path:
            sys.path.append(blend_file_dir)

        for module in MODULES_TO_IMPORT:
            try:
                if module in self.imported_modules:
                    importlib.reload(self.imported_modules[module])  # Reload for live coding
                else:
                    self.imported_modules[module] = importlib.import_module(module)
            except ModuleNotFoundError as e:
                print(f"Module {module} not found: {e}")
            except Exception as e:
                print(f"Error while importing {module}: {e}")
    
    def get_module(self, module_name):
        """
        Retrieve and reload a module to apply the latest changes.

        :param module_name: (str) Name of the module to retrieve.
        :return: (module) The imported module.
        """
        if module_name not in self.imported_modules:
            self.imported_modules[module_name] = importlib.import_module(module_name)
        else:
            importlib.reload(self.imported_modules[module_name])  # Reload module <-- important
        return self.imported_modules[module_name]
    
    def Obtain_Coords_Connect(self, i_file_type):
        """
        Gets list of coordinates as a string with the atomic symbol and floats for each cartesian 
        coordinate, as well as the connectivity list with numerical inidices associated with each atom
        as well as the char specifying the atom type between connected pairs

        Calls:
            - `Read_com_File`, `Read_xyz_File`, `Read_mol2_File`, or `Read_vasp_File`,
              depending on `i_file_type`.

        :param i_file_type: (str) Type of input file (.com, .xyz, .mol2, or .vasp).
        :return: None
        """
        handler = self._readers.get(i_file_type)
        if handler is None:
            supported = ", ".join(sorted(self._readers.keys()))
            raise ValueError(f"Unsupported input type '{i_file_type}'. Supported: {supported}")
        handler()
    
    def Read_vasp_File(self):
        """
        Reads atomic data from a .vasp file.

        Calls:
        - `extract_coords_from_vasp_file` and `obtain_all_bond_orders` from `VaspReader` module.
        :return: None
        """
        print("1: Reading .vasp file ...")
        VaspReader = self.get_module("VaspReader")
        vaspReader = VaspReader.VaspReader()
        file_path = os.path.join(self.i_folder_path, self.i_file_name)
        self.coords = vaspReader.extract_coords_from_vasp_file(file_path)
        self.number_of_elements = len(self.coords)
        self.connect_with_symbols = vaspReader.obtain_all_bond_orders(self.coords)
        self.unit_cell_points = vaspReader.get_unit_cell_points(file_path)
        origin = self.unit_cell_points[0]
        self.lattice_vectors = [self.unit_cell_points[k] - origin for k in (1, 2, 3)]
    
    def Read_mol2_File(self):
        """
        Reads atomic data from a .mol2 file.

        Calls:
        - `extract_coords_from_mol2_file` and `obtain_all_bond_orders` from `Mol2Reader` module.
        :return: None
        """
        print("1: Reading .mol2 file ...")
        Mol2Reader = self.get_module("Mol2Reader")
        mol2Reader = Mol2Reader.Mol2Reader()
        file_path = os.path.join(self.i_folder_path, self.i_file_name)
        self.coords = mol2Reader.extract_coords_from_mol2_file(file_path)
        self.number_of_elements = len(self.coords)
        self.connect_with_symbols = mol2Reader.obtain_all_bond_orders(self.coords, file_path)
    
    def Read_xyz_File(self):
        """
        Reads atomic data from an .xyz file.

        Calls:
        - `extract_coords_from_xyz_file` and `obtain_all_bond_orders` from `XyzReader` module.
        :return: None
        """
        print("1: Reading .xyz file ...")
        XyzReader = self.get_module("XyzReader")
        xyzReader = XyzReader.XyzReader()

        try: # tries to get custom bond orders from user input
                if self.custom_bond_thresholds:
                    xyzReader.calculator.set_custom_thresholds(self.custom_bond_thresholds)
        except AttributeError:
            # If the running BondOrderCalculator doesn't yet have the setter
            print("BondOrderCalculator lacks set_custom_thresholds(); custom thresholds ignored.")


        file_path = os.path.join(self.i_folder_path, self.i_file_name)
        self.coords = xyzReader.extract_coords_from_xyz_file(file_path)
        self.number_of_elements = len(self.coords)
        self.connect_with_symbols = xyzReader.obtain_all_bond_orders(self.coords)
    
    def Read_com_File(self):
        """
        Reads atomic data from a .com file.

        Calls:
        - `extract_coords_from_com_file` and `obtain_all_bond_orders` from `ComReader` module.
        :return: None
        """
        print("1: Reading .com file ...")
        ComReader = self.get_module("ComReader")
        comReader = ComReader.ComReader()
        file_path = os.path.join(self.i_folder_path, self.i_file_name)
        self.coords = comReader.extract_coords_from_com_file(file_path)
        self.number_of_elements = len(self.coords)
        self.connect_with_symbols = comReader.obtain_all_bond_orders(self.coords, file_path)

    def Overwrite_Bonds_if_Needed(self):
        Overwriter = self.get_module("BondOverwriter")
        self.connect_with_symbols = Overwriter.overwrite_connectivity(self.forced_bonds_list, self.connect_with_symbols, self.coords)

    
    def Prepare_Atoms_and_Bonds(self):
        """
        Prepares atoms and bonds for the molecule.

        Calls:
        - `CreateDictionaryWithNamesAndPositions`, `GetElementsPresentInMolecule`, and `GetDataForExistingElements` from `Refine_Elements` module.
        - `CreateAndAssignMaterials` from `Create_Materials` module.
        :return: None
        """
        print("3: Checking present elements ...")
        Refine_Elements = self.get_module("Refine_Elements")
        Atom_Data = self.get_module("Atom_Data")
        self.names_and_pos = Refine_Elements.CreateDictionaryWithNamesAndPositions(self.coords, self.number_of_elements)
        self.elements_present = Refine_Elements.GetElementsPresentInMolecule(self.coords)
        print("3.1: elements present are", self.elements_present)
        self.element_data = Refine_Elements.GetDataForExistingElements(self.elements_present, Atom_Data.Elements)
        print("4: Creating and assigning materials ...")
        Create_Materials = self.get_module("Create_Materials")
        self.materials_dict = Create_Materials.CreateAndAssignMaterials(self.element_data)
        # Unit cell boundary edges have their own white/black material (not "Xx").
        self.materials_dict["CellEdge"] = Create_Materials.AssignCellEdgeMaterial(self.unit_cell_boundary_color)
        
    def Prepare_Ions(self):
        """
        Prepares ions for the molecule.

        Calls:
        - `resolve_ion_radii` from `Ions` module (radii from external_data/ionic_radii.json).

        self.ion_input becomes {symbol: Ionic(charge, coordination, radius)} for
        every element that resolved to an ionic radius; elements that didn't
        (missing pair, not in the structure) are rendered with their covalent
        radius and a WARNING is printed. Listing an element twice raises
        ValueError, which stops the conversion.
        :return: None
        """
        Ions = self.get_module("Ions")
        self.ion_data = {}  # no longer needed by Instantiate_Molecules; kept for compatibility
        print("4: Checking for present ion specifications ...")
        if self.is_ionic == "1" and self.ion_input_list:
            self.ion_input = Ions.resolve_ion_radii(self.ion_input_list, self.elements_present)
            if not self.ion_input:
                print("4.1: no specified ion could be resolved; rendering with covalent radii")
        else:
            print("4: There are no ions with charge and coordination specified")
            self.ion_input = {}
    
    def Build_Molecule(self): 
        """
        Builds the molecule by instantiating elements and bonds.

        Calls:
        - `Instantiate` from `Instantiate_Molecules` module.
        :return: None
        """
        Instantiate_Molecules = self.get_module("Instantiate_Molecules")
        Instantiate_Molecules.Instantiate(self.is_ionic, self.represent_type, self.names_and_pos, 
                                          self.materials_dict, self.connect_with_symbols, self.element_data, 
                                          self.ion_data, self.ion_input, self.unit_cell)
        
    def Build_Unit_Cell(self):
        if self.unit_cell == "1":
            print("User has specified the input has a unit cell")
            if self.unit_cell_points:
                print("The input is a .vasp file containing three lattice vectors")
                BoundBoxBuilder = self.get_module("BoundBoxBuilder")
                BoundBoxBuilder.InstantiateBoundingBox(self.unit_cell_points, self.materials_dict)
            else:
                print("The input is NOT a .vasp file containing three lattice vectors")
                print("No unit cell boundaries will be rendered")
                return
        else:
            return
        
    def Build_Miller_Plane(self, miller_spec, repeats):
        """
        Renders a single Miller plane, clipped to the current export's
        supercell bounding box (or the bare unit cell, for repeats (1,1,1)).

        :param miller_spec: (dict) One entry from self.miller_indices,
                             e.g. {"h": 1, "k": 0, "l": 0}.
        :param repeats: (tuple) (nx, ny, nz) repeat counts for the
                         supercell currently being built.
        :return: None
        """
        if not self.unit_cell_points:
            return

        h = miller_spec.get("h", 0)
        k = miller_spec.get("k", 0)
        l = miller_spec.get("l", 0)

        if h == k == l == 0:
            return

        # Compute supercell bounding box points
        # unit_cell_points: [origin, a1_end, a2_end, a3_end, ...]
        origin = Vector(self.unit_cell_points[0])
        a1 = Vector(self.unit_cell_points[1]) - origin
        a2 = Vector(self.unit_cell_points[2]) - origin
        a3 = Vector(self.unit_cell_points[3]) - origin

        # Scale lattice vectors by this export's repeat counts
        nx, ny, nz = repeats
        a1_super = a1 * nx
        a2_super = a2 * ny
        a3_super = a3 * nz

        # Reconstruct supercell bound_box_points in the same format BoundBoxBuilder expects
        supercell_points = [
            origin,
            origin + a1_super,
            origin + a2_super,
            origin + a3_super,
            origin + a1_super + a2_super,
            origin + a1_super + a3_super,
            origin + a2_super + a3_super,
            origin + a1_super + a2_super + a3_super,
        ]

        MillerPlaneBuilder = self.get_module("MillerPlaneBuilder")
        MillerPlaneBuilder.InstantiateMillerPlane(
            supercell_points, h, k, l, self.materials_dict
        )

    def Build_Miller_Planes(self, repeats):
        """
        Renders every Miller plane listed in self.miller_indices onto the
        current export's supercell, each as its own named object (see
        MillerPlaneBuilder for the naming pattern). Does nothing if no
        Miller planes were specified.

        :param repeats: (tuple) (nx, ny, nz) repeat counts for the
                         supercell currently being built.
        :return: None
        """
        for miller_spec in self.miller_indices:
            self.Build_Miller_Plane(miller_spec, repeats)

    def Replicate_Unit_Cell(self, repeats) -> None:
        """
        Replicates the fully built and decorated unit cell into an
        nx, ny, nz supercell by duplicating and translating the
        unit-cell root Empty.

        :param repeats: (tuple) (nx, ny, nz) repeat counts for this export.
        :return: None
        """
        nx, ny, nz = repeats

        # Guard: no replication requested
        if (nx, ny, nz) == (1, 1, 1):
            return

        print("Duplicating unit cell according to", repeats)

        UnitCellReplicator = self.get_module("UnitCellReplicator")

        # 1. Compute lattice translation vectors (Cartesian)
        x_direction = Vector(self.unit_cell_points[1])
        y_direction = Vector(self.unit_cell_points[2])
        z_direction = Vector(self.unit_cell_points[3])

        # 2. Collect all scene objects except cameras and lights
        scene_objects = [
            obj for obj in bpy.context.scene.objects
            if obj.type not in {"CAMERA", "LIGHT"}
        ]

        # 3. Parent everything to a single unit-cell root Empty
        cell_root = UnitCellReplicator.parent_atoms_and_bonds_to_empty_object(
            scene_objects
        )

        # 4. Replicate along x, then y, then z (grid expansion)
        roots = [cell_root]
        UnitCellReplicator._expand_along_axis(roots, list(roots), nx, x_direction)
        UnitCellReplicator._expand_along_axis(roots, list(roots), ny, y_direction)
        UnitCellReplicator._expand_along_axis(roots, list(roots), nz, z_direction)

        # 5. Flatten hierarchy and remove Empty roots
        UnitCellReplicator.flatten_scene_hierarchy()
        UnitCellReplicator.delete_unit_cell_roots()
        print(f"Supercell generated with {len(roots)} unit-cell instances")

    def Link_Unit_Cells(self, repeats):
        """
        :param repeats: (tuple) (nx, ny, nz) repeat counts for this export.
        """
        if tuple(repeats) == (1, 1, 1):
            return

        UnitCellLinker = self.get_module("UnitCellLinker")
        result = UnitCellLinker.replicate_primitive_bonds(
            lattice_vectors=(
                self.unit_cell_points[1],
                self.unit_cell_points[2],
                self.unit_cell_points[3]
            )
        )
        atoms_in_scene = result.get("atoms_in_scene", {})
        replicated_bonds = result.get("replicated_bonds", [])
        if not replicated_bonds:
            print("Link_Unit_Cells: No replicated bonds detected")
            return

        Primitives = self.get_module("Primitives")
        Primitives.InstantiateBondsFromConnectivity(
            atoms_in_scene,
            self.materials_dict,
            replicated_bonds,
            self.unit_cell
        )

        self.connect_with_symbols.extend(replicated_bonds)
        print(f"Link_Unit_Cells: Instantiated and linked {len(replicated_bonds)} replicated bonds")

    def Parent_Bounding_Box(self):
        """Parents all unit cell wireframe edges to a single Empty at the origin."""
        BoundBoxBuilder = self.get_module("BoundBoxBuilder")
        BoundBoxBuilder.ParentBoundingBoxToEmpty()

    # def Delete_Forbidden_Bonds(self):
    #     bo = self.get_module("BondOverwriter")
    #     bo.delete_forbidden_bonds_from_scene(self.custom_bond_thresholds)

    def Delete_Forbidden_Bonds(self):
        """
        Deletes forbidden bond objects from the scene and removes the
        corresponding entries from connect_with_symbols so downstream
        steps (e.g. Build_Polyhedra) are not affected.
        """
        if not self.custom_bond_thresholds:
            return

        bo = self.get_module("BondOverwriter")
        forbidden_pairs = bo.get_forbidden_type_pairs(self.custom_bond_thresholds)
        if not forbidden_pairs:
            return

        bo.delete_forbidden_bonds_from_scene(self.custom_bond_thresholds)
        self.connect_with_symbols = bo.remove_forbidden_bonds_from_connectivity(
            self.connect_with_symbols, forbidden_pairs
        )

    def Build_Polyhedra(self):
        """
        Builds coordination polyhedra around all instances of each specified
        center element type. Does nothing if no centers are specified.
        Called after Link_Unit_Cells and Delete_Forbidden_Bonds so that
        inter-cell bonds are included in the neighbor search.
        """
        if not self.polyhedra_centers:
            return

        PolyhedronBuilder = self.get_module("PolyhedronBuilder")
        PolyhedronBuilder.BuildPolyhedra(
            self.polyhedra_centers,
            self.connect_with_symbols,
            self.materials_dict
        )
                                             
    def Manage_Parent_Relations(self):
        """
        Manages parent-child relationships for the molecule.

        Calls:
        - `Manage_Parent_Relations` from `Parent_Relations` module.
        :return: None
        """
        Parent_Relations = self.get_module("Parent_Relations")
        Parent_Relations.Manage_Parent_Relations(self.names_and_pos, self.connect_with_symbols)
    
    def Reset_Transforms(self):
        """
        Resets transforms for bonds and elements.

        Calls:
        - `get_bond_obj_list`, `Apply_Bond_Transforms`, and `Apply_Element_Transforms` from `Clear_Transforms` module.
        :return: None
        """
        Clear_Transforms = self.get_module("Clear_Transforms")
        self.bond_list = Clear_Transforms.get_bond_obj_list()
        print("6.1: Applying bond transforms")
        Clear_Transforms.Apply_Bond_Transforms(self.bond_list)
        print("6.2: Applying element transforms")
        Clear_Transforms.Apply_Element_Transforms(self.names_and_pos)
                
    def Highlight_Atoms(self):
        """
        Highlights specified atoms in the molecule.

        Calls:
        - `highlight_atom` from `AtomHighlighter` module.
        :return: None
        """
        print("7: highlighting atoms if info is present")
        if not self.atom_hl_list.strip():
            print("7.1: No atoms to highlight, skipping function.")
            return    
        AtomHighlighter = self.get_module("AtomHighlighter")
        atom_list = self.atom_hl_list.replace(" ", "").split(",")
        for atom in atom_list:
            print(f"7.1: highlighting {atom} atom")
            AtomHighlighter.highlight_atom(atom)
            
    def Highlight_Bonds(self):
        """
        Highlights specified bonds in the molecule.

        Calls:
        - `highlight_bond` from `AtomHighlighter` module.
        :return: None
        """
        separators = ['_', '-', '=', '#', '%']
        print("7: highlighting bonds if info is present")
        if not self.bond_hl_list.strip():
            print("7.2: No bonds to highlight, skipping function.")
            return
        AtomHighlighter = self.get_module("AtomHighlighter")
        bond_list = self.bond_hl_list.replace(" ", "").split(";")
        for bond in bond_list:
            for sep in separators:
                if sep in bond:
                    print(f"7.2: Highlighteing {bond} bond")
                    atom1, atom2 = bond.split(sep)
                    AtomHighlighter.highlight_bond(atom1, atom2)
                    break  

    def Animate(self):
        """
        Animates the molecule if animation is enabled.

        Calls:
        - `animate` from `Animate` module.
        :return: None
        """
        if self.is_animation == False:
            return
        else:
            Animate = self.get_module("Animate")
            Animate.animate(anim_frames=self.animation_frames, mode=self.o_file_type)
    
    def Manage_Export(self, file_name_suffix=""):
        """
        Exports the results to the specified file format, dispatching to the
        static or animation exporter depending on whether animation is
        enabled. Both branches now go through Export_Data - ExportSceneAs for
        a single-frame export, ExportAnimationAs for a baked/keyframed
        animation - and both are called the same way, passing folder_path/
        file_name/file_type and letting Export_Data own all path-joining.
        (Previously the animation branch reached into the Animate module
        instead and had to pre-join the full path itself before calling it -
        Export_Data is now the only module responsible for writing files to
        disk, matching Animate.py's own responsibility of only building and
        baking the animation, not exporting it.)

        Calls:
        - `ExportSceneAs` or `ExportAnimationAs` from `Export_Data` module.

        :param file_name_suffix: (str) Appended to o_file_name before the
                                  extension, e.g. "_2x2x2" for a growth-cell
                                  export.
        :return: None
        """
        if self.image_settings.get("render_as_image"):
            self.Render_Image(file_name_suffix)
            return
        Export_Data = self.get_module("Export_Data")
        o_name = self.o_file_name + file_name_suffix
        if not self.is_animation:
            print("9: Exporting the results ...")
            Export_Data.ExportSceneAs(self.o_folder_path, o_name, self.o_file_type)
        else:
            Export_Data.ExportAnimationAs(self.o_folder_path, o_name, self.o_file_type)

    def Render_Image(self, file_name_suffix=""):
        """
        Renders the finished scene to PNG image(s) instead of exporting a 3D
        file (Image tab: "render as image"). Animations give one image per
        input frame, in a folder named after the input file.

        Calls:
        - `render_images` from `ImageRenderer` module.

        :param file_name_suffix: (str) Appended to o_file_name, e.g. "_2x2x2".
        :return: None
        """
        print("9: Rendering image(s) ...")
        ImageRenderer = self.get_module("ImageRenderer")
        frame_numbers = None
        if self.is_animation:
            Animate = self.get_module("Animate")
            number_of_frames = Animate.calculate_number_of_frames(self.animation_frames)
            frame_numbers = []
            for frame_index in range(number_of_frames):
                frame_numbers.append(frame_index * Animate.STEP_SIZE)
        ImageRenderer.render_images(self.image_settings, self.o_folder_path,
                                    self.o_file_name + file_name_suffix,
                                    source_name=self.i_file_name,
                                    frame_numbers=frame_numbers)

    def Get_Growth_Specs(self):
        """
        Builds the list of (nx, ny, nz, file_name_suffix) tuples to export,
        one per entry in self.unit_cell_repeats.

        If self.unit_cell_repeats is empty - growth cells not in use - this
        returns a single implicit 1x1x1 spec with no filename suffix, so a
        plain unit-cell export looks exactly as it did before growth-cell
        support existed.

        :return: (list) [(nx, ny, nz, file_name_suffix), ...]
        """
        if not self.unit_cell_repeats:
            return [(1, 1, 1, "")]

        def clamp(value):
            value = int(value)
            clamped = min(max(value, 1), self.MAX_GROWTH)
            if clamped != value:
                print(f"Unit cell growth {value} is outside 1-{self.MAX_GROWTH}; using {clamped}")
            return clamped

        specs = []
        for repeat in self.unit_cell_repeats:
            nx = clamp(repeat.get("x", 1))
            ny = clamp(repeat.get("y", 1))
            nz = clamp(repeat.get("z", 1))
            file_name_suffix = f"_{nx}x{ny}x{nz}"
            specs.append((nx, ny, nz, file_name_suffix))
        return specs

    def Get_Processing_Mode(self):
        """
        Determines which of three mutually-exclusive processing modes this
        conversion runs under:

        - "unit_cell": unit cell boundaries, growth-cell replication, Miller
          planes, and polyhedra. Only ever applies to .vasp input.
        - "animation": keyframed animation across multiple input frames.
          Only ever applies to .com/.xyz input.
        - "static": neither of the above - a plain, single-frame export.

        The GUI enforces that "unit_cell" and "animation" can never both
        apply: checking "is animation" restricts the input-type dropdown to
        .com/.xyz (excluding .vasp), and the Unit Cells tab only unlocks for
        .vasp input. If both are somehow true anyway - a hand-edited
        t2b_config.json, or a future GUI bug - that invariant was violated,
        so this fails loudly rather than silently picking one mode and
        ignoring the other flag.

        :raises ValueError: if is_animation is True and i_file_type is
                             ".vasp" at the same time.
        :return: (str) "unit_cell", "animation", or "static".
        """
        if self.is_animation and self.i_file_type == ".vasp":
            raise ValueError(
                "Invalid configuration: is_animation is True together with "
                "a .vasp input file. Unit cell mode and animation mode are "
                "mutually exclusive - check t2b_config.json."
            )

        if self.i_file_type == ".vasp":
            return "unit_cell"
        elif self.is_animation:
            return "animation"
        elif self.symmetry_settings.get("enabled"):
            return "symmetry"
        else:
            return "static"

    def Run_Conversion(self):
        """
        Single entry point for the whole build-and-export process, called
        once from __main__ after the input file has been parsed (see Phase
        1 there). Determines the processing mode and runs that mode's
        pipeline start to finish via pipeline_for_mode - mirroring how
        Export_Data.py's export_functions dispatches by file type.

        :return: None
        """
        mode = self.Get_Processing_Mode()
        self.pipeline_for_mode[mode]()

    def Run_Unit_Cell_Mode(self):
        """
        Owns the whole unit-cell/.vasp pipeline, including the growth-cell
        batch loop - "unit_cell" is the only mode that can produce more
        than one export per run (multiple growth-cell sizes in a single
        batch, one per entry in self.unit_cell_repeats). Snapshots
        connect_with_symbols once before the loop starts, since each
        export needs to start from the same freshly-parsed connectivity,
        not whatever the previous export's replication/forbidden-bond-
        deletion left behind.

        :return: None
        """
        print(f"Unit cell display mode: {self.unit_cell_display}")
        self.Add_Metal_Metal_Rules()
        self.connect_with_symbols = self.Filter_Forbidden_Connectivity(self.connect_with_symbols)
        self.base_connect_with_symbols = list(self.connect_with_symbols)
        for nx, ny, nz, file_name_suffix in self.Get_Growth_Specs():
            if self.unit_cell_display == "minimal":
                self.Build_And_Export_Growth_Cell(nx, ny, nz, file_name_suffix)
            else:
                self.Build_And_Export_Closed_Cell(nx, ny, nz, file_name_suffix)

    def Run_Animation_Mode(self):
        """
        Owns the whole animation/.com-.xyz pipeline. Always produces
        exactly one export - there's no growth-cell concept here, so
        unlike Run_Unit_Cell_Mode there's no loop, no scene to clear
        (nothing's been built yet this run), and no connect_with_symbols
        snapshot to restore (nothing's mutated it yet).

        :return: None
        """
        self.Build_Molecule()
        self.Highlight_Atoms()
        self.Highlight_Bonds()
        self.Delete_Forbidden_Bonds()
        self.Animate()
        self.Manage_Export("")

    def Run_Static_Mode(self):
        """
        Owns the whole static pipeline - a plain export that's neither
        unit cell nor animation. Always produces exactly one export.
        Forbidden/custom bond thresholds (a Customization-tab feature, not
        a unit-cell-only one) still apply here.

        :return: None
        """
        self.Build_Molecule()
        self.Highlight_Atoms()
        self.Highlight_Bonds()
        self.Delete_Forbidden_Bonds()
        self.Manage_Export("")

    def Run_Symmetry_Mode(self):
        """
        Symmetry tab: builds the molecule once, then SymmetryShowcase detects
        its point group and makes one animation per class of symmetry
        operations, all inside output/<input name>/. Each animation is
        exported in the chosen 3D format, or rendered as PNG frames when
        "render as image" is on.

        :return: None
        """
        self.Build_Molecule()
        self.Highlight_Atoms()
        self.Highlight_Bonds()
        self.Delete_Forbidden_Bonds()
        CameraFramer = self.get_module("CameraFramer")
        molecule_points = CameraFramer.collect_bounding_points(bpy.context.scene)
        SymmetryShowcase = self.get_module("SymmetryShowcase")
        SymmetryAnimator = self.get_module("SymmetryAnimator")

        def deliver_class(folder, file_name, frame_info, symmetry_metadata):
            start, end, last = frame_info
            if self.image_settings.get("render_as_image"):
                ImageRenderer = self.get_module("ImageRenderer")
                frames = SymmetryAnimator.image_frames(start, end,
                                                       int(self.symmetry_settings.get("image_frames", 12)))
                ImageRenderer.render_images(self.image_settings, folder, file_name,
                                            source_name=self.i_file_name, frame_numbers=frames,
                                            view_points=molecule_points,
                                            extra_metadata={"symmetry": symmetry_metadata})
                return
            if self.o_file_type == ".glb":
                Animate = self.get_module("Animate")
                animated = []
                for scene_object in bpy.context.scene.objects:
                    if scene_object.animation_data and scene_object.animation_data.action:
                        animated.append(scene_object)
                Animate.force_nla_tracks_for_glb(animated, track_name=symmetry_metadata["element"])
            Export_Data = self.get_module("Export_Data")
            Export_Data.ExportAnimationAs(folder, file_name, self.o_file_type)

        SymmetryShowcase.run(self.symmetry_settings, self.names_and_pos, self.o_folder_path,
                             self.o_file_name, self.i_file_name, deliver_class)

    def Add_Metal_Metal_Rules(self):
        """
        "Hide metal-metal bonds" (Unit Cells tab): adds a bond-order-0
        ("forbidden") rule for every pair of metal elements present -
        including a metal with itself - to custom_bond_thresholds, so the
        existing forbidden-bond machinery removes them in every unit cell
        mode. Pairs the user already set a custom threshold for (any bond
        order), or forced a bond between, are left alone, so an explicit
        choice always wins.

        Metals are the elements flagged "metal" in external_data/elements.json.

        :return: (list) The element pairs that were added, e.g. [("Ca", "Ca")].
        """
        if not self.hide_metal_metal_bonds:
            return []
        Atom_Data = self.get_module("Atom_Data")
        metals = sorted(symbol for symbol in self.elements_present if symbol in Atom_Data.METALS)
        explicit = {frozenset(rule.get("atom_pair", [])) for rule in (self.custom_bond_thresholds or [])}
        # Bonds forced in the Customization tab (e.g. "Fe01-Fe02") also count as explicit.
        if self.forced_bonds_list and self.forced_bonds_list.strip():
            bo = self.get_module("BondOverwriter")
            Ions = self.get_module("Ions")
            for entry in bo.parse_connection_string(self.forced_bonds_list):
                try:
                    atom1, _, atom2 = bo.parse_connection_entry(entry)
                except ValueError:
                    continue
                explicit.add(frozenset((Ions.element_of(atom1), Ions.element_of(atom2))))
        added = []
        for index, first in enumerate(metals):
            for second in metals[index:]:
                pair = frozenset((first, second))
                if pair in explicit:
                    print(f"Hide metal-metal bonds: keeping your custom rule for {first}-{second}")
                    continue
                self.custom_bond_thresholds.append(
                    {"atom_pair": [first, second], "bond_order": 0, "threshold": 999.0})
                added.append((first, second))
        if added:
            print("Hide metal-metal bonds: no bonds will be drawn for "
                  + ", ".join(f"{a}-{b}" for a, b in added))
        return added

    def Filter_Forbidden_Connectivity(self, connectivity):
        """
        Drops bonds between forbidden element pairs (bond order 0 rules) from
        a connectivity list *before* anything is built, so no objects are
        created only to be deleted again. Delete_Forbidden_Bonds still runs
        later to catch bonds added after building (e.g. by UnitCellLinker).

        :param connectivity: (list) [(label_a, label_b, bond_char), ...]
        :return: (list) Filtered connectivity.
        """
        if not self.custom_bond_thresholds:
            return connectivity
        bo = self.get_module("BondOverwriter")
        forbidden = bo.get_forbidden_type_pairs(self.custom_bond_thresholds)
        if not forbidden:
            return connectivity
        filtered = bo.remove_forbidden_bonds_from_connectivity(connectivity, forbidden)
        removed = len(connectivity) - len(filtered)
        if removed:
            print(f"Forbidden pairs: {removed} bond(s) skipped")
        return filtered

    def Get_Periodic_Bonds(self):
        """
        Bonds of the infinite periodic structure, expressed on the file's
        original atoms (see CellBuilder.find_periodic_bonds). Computed once
        per run and reused for every growth size. Custom bond thresholds from
        the Customization tab are applied here.

        :return: (tuple) (symbols, wrapped fractional coords, lattice, periodic bonds)
        """
        if self._periodic_bonds is None:
            import numpy as np
            CellBuilder = self.get_module("CellBuilder")
            BondOrderCalculator = self.get_module("BondOrderCalculator")
            calculator = BondOrderCalculator.BondOrderCalculator()
            if self.custom_bond_thresholds:
                calculator.set_custom_thresholds(self.custom_bond_thresholds)
            lattice = np.array(self.lattice_vectors, dtype=float)
            symbols = [row[0] for row in self.coords]
            cartesian = [row[1:4] for row in self.coords]
            fractional = CellBuilder.wrap_fractional(
                CellBuilder.cartesian_to_fractional(cartesian, lattice))
            bonds = CellBuilder.find_periodic_bonds(symbols, fractional, lattice, calculator)
            self._periodic_bonds = (symbols, fractional, lattice, bonds)
        return self._periodic_bonds

    def Get_Clip_Margin(self):
        """
        Largest sphere radius that can be drawn for the elements present,
        for the current representation. In clipped mode, periodic images
        whose center lies up to this far outside the cell are added too,
        because part of their sphere still reaches into the cell.

        :return: (float|None) Margin in Angstrom, or None if no spheres are drawn.
        """
        if self.represent_type == "Stick-only":
            return None
        Atom_Data = self.get_module("Atom_Data")
        margin = 0.0
        for symbol in self.elements_present:
            data = Atom_Data.Elements.get(symbol)
            if data is None:
                continue
            if self.represent_type == "Van-der-Waals":
                margin = max(margin, data.get_vanDerWaals())
            elif symbol in self.ion_input:
                margin = max(margin, self.ion_input[symbol].radius / 2)
            else:
                margin = max(margin, data.get_radius() / 2)
        return margin

    def Prepare_Closed_Cell(self, repeats):
        """
        Replaces this export's atoms and bonds with the closed (or clipped)
        cell generated by CellBuilder: the file's atoms plus every periodic
        image on the cell boundaries, for an nx x ny x nz block. Bonds are
        only kept between atoms that are present, so nothing points into a
        neighboring cell that isn't rendered. Forced bonds from the
        Customization tab are re-applied on top.

        :param repeats: (tuple) (nx, ny, nz) growth counts.
        :return: None
        """
        CellBuilder = self.get_module("CellBuilder")
        Refine_Elements = self.get_module("Refine_Elements")
        symbols, fractional, lattice, periodic_bonds = self.Get_Periodic_Bonds()

        margin = self.Get_Clip_Margin() if self.unit_cell_display == "clipped" else None
        cell = CellBuilder.build_cell(symbols, fractional, lattice, periodic_bonds,
                                      repeats=repeats, clipped_margin=margin)

        self.names_and_pos = Refine_Elements.CreateDictionaryWithNamesAndPositions(
            cell["coords"], len(cell["coords"]), labels=cell["labels"])
        connectivity = self.Filter_Forbidden_Connectivity(cell["bonds"])
        if self.forced_bonds_list and self.forced_bonds_list.strip():
            Overwriter = self.get_module("BondOverwriter")
            connectivity = Overwriter.overwrite_connectivity(
                self.forced_bonds_list, connectivity, cell["coords"])
        self.connect_with_symbols = connectivity
        print(f"Closed cell {repeats}: {len(cell['coords'])} atoms "
              f"({cell['inside'].count(False)} only for clipping), {len(connectivity)} bonds")

    def Build_Unit_Cell_Grid(self, repeats):
        """Draws every unit cell's wireframe in the block, if boundaries are enabled."""
        if self.unit_cell != "1" or not self.unit_cell_points:
            return
        BoundBoxBuilder = self.get_module("BoundBoxBuilder")
        BoundBoxBuilder.InstantiateSupercellGrid(self.unit_cell_points, repeats, self.materials_dict)

    def Clip_Atoms(self, repeats):
        """Cuts atom spheres at the block's faces (clipped mode only)."""
        if self.unit_cell_display != "clipped":
            return
        AtomClipper = self.get_module("AtomClipper")
        AtomClipper.ClipAtomsToCell(self.lattice_vectors, repeats)

    def Build_And_Export_Closed_Cell(self, nx, ny, nz, file_name_suffix):
        """
        Closed/clipped counterpart of Build_And_Export_Growth_Cell. Instead of
        building one minimal cell and duplicating Blender objects, the whole
        nx x ny x nz block (boundary images included) is generated up front
        by CellBuilder, so every atom and bond is instantiated directly with
        a unique label - no replication, linking or name-suffix bookkeeping.

        :param nx, ny, nz: (int) Growth counts along each lattice direction.
        :param file_name_suffix: (str) Appended to the output filename.
        :return: None
        """
        SceneCleaner = self.get_module("SceneCleaner")
        SceneCleaner.clear_scene()

        repeats = (nx, ny, nz)
        self.Prepare_Closed_Cell(repeats)

        self.Build_Molecule()
        self.Build_Unit_Cell_Grid(repeats)
        self.Highlight_Atoms()
        self.Highlight_Bonds()
        self.Delete_Forbidden_Bonds()
        self.Build_Polyhedra()
        self.Build_Miller_Planes(repeats)
        self.Clip_Atoms(repeats)
        self.Parent_Bounding_Box()

        self.Manage_Export(file_name_suffix)

    def Build_And_Export_Growth_Cell(self, nx, ny, nz, file_name_suffix):
        """
        Builds one full supercell (or the bare unit cell, for 1x1x1) from a
        clean scene and exports it. Called only from Run_Unit_Cell_Mode,
        once per spec returned by Get_Growth_Specs - so once total when no
        growth cells are specified, or once per growth cell otherwise.

        The scene is cleared first because several downstream steps
        (UnitCellLinker, BoundBoxBuilder, UnitCellReplicator) tell primitive
        atoms/edges apart from replicated ones by Blender's auto-generated
        name suffixes - leftover objects from a previous export would
        corrupt that bookkeeping and leak into this export's selection.

        Delete_Forbidden_Bonds runs after Link_Unit_Cells (so replicated
        bonds are filtered too) and before Build_Polyhedra (so polyhedra
        don't use bonds meant to be deleted).

        :param nx, ny, nz: (int) Repeat counts along each lattice direction.
        :param file_name_suffix: (str) Appended to the output filename so
                                  each growth-cell export gets its own file.
        :return: None
        """
        SceneCleaner = self.get_module("SceneCleaner")
        SceneCleaner.clear_scene()

        # Restore connect_with_symbols to its freshly-parsed state so bonds
        # added/removed by the previous growth-cell export don't carry over.
        self.connect_with_symbols = list(self.base_connect_with_symbols)

        self.Build_Molecule()
        self.Build_Unit_Cell()
        self.Highlight_Atoms()
        self.Highlight_Bonds()

        repeats = (nx, ny, nz)
        self.Replicate_Unit_Cell(repeats)
        self.Link_Unit_Cells(repeats)
        self.Delete_Forbidden_Bonds()
        self.Build_Polyhedra()
        self.Build_Miller_Planes(repeats)
        self.Parent_Bounding_Box()

        self.Manage_Export(file_name_suffix)

if __name__ == "__main__":
    json_config_path = os.path.join(blend_file_dir, "t2b_config.json")
    
    if not os.path.isfile(json_config_path):
        raise FileNotFoundError(f"Error: The file 't2b_config.json' was not found at {json_config_path}")
    
    params_data = Receive_Parameters.get_parameters_data(json_config_path)
    main_body_instance = Main_Body(params_data["i_file_type"],
                                   params_data["i_folder_path"],
                                   params_data["i_file_name"],
                                   params_data["o_folder_path"],
                                   params_data["o_file_name"],
                                   params_data["represent_type"],
                                   params_data["o_file_type"],
                                   params_data["is_ionic"],
                                   params_data["unit_cell"],
                                   params_data["ion_input_list"],
                                   params_data["is_animation"],
                                   params_data["atom_hl_list"],
                                   params_data["bond_hl_list"],
                                   params_data["forced_bonds_list"],
                                   params_data["custom_bond_thresholds"],
                                   params_data["animation_frames"],
                                   params_data["unit_cell_repeats"],
                                   params_data["miller_indices"],
                                   params_data["polyhedra_centers"],
                                   params_data["unit_cell_display"],
                                   params_data["unit_cell_boundary_color"],
                                   params_data["hide_metal_metal_bonds"],
                                   params_data["image_settings"],
                                   params_data["symmetry_settings"])
    main_body_instance.Obtain_Coords_Connect(main_body_instance.i_file_type)
    main_body_instance.Overwrite_Bonds_if_Needed()
    main_body_instance.Prepare_Atoms_and_Bonds()
    main_body_instance.Prepare_Ions()
    main_body_instance.Run_Conversion() #The rest of the pipeline depends on the program's mode. See function inside