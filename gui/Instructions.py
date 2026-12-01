# gui/Instructions.py

class Instructions:
    instructions = {
        "input": [
            ("Input \n", "bold"),
            ("1. The path to the Blender executable should be found automatically in the default installation folder.\n", "normal"),
            ("    1.1. If not found: click 'search' next to the Blender path and navigate to the folder that contains blender.exe (Windows) or Blender.app (macOS).\n", "italic"),
            ("2. Select the input file(s) that you want to convert.\n", "normal"),
            ("    2.1. The input can be '.com', '.xyz', '.mol2', or '.vasp'.\n", "italic"),
            ("    2.2. If you select '.com', make sure the file includes connectivity after the atom coordinates.\n", "italic"),
            ("    2.3. If you select '.xyz' or '.mol2', bonds will be rendered based on average covalent bond lengths.\n", "italic"),
            ("    2.4. If you select '.vasp', the 'Unit Cell' tab becomes available, where you can add unit cell growth, Miller planes, and coordination polyhedra.\n", "italic"),
            ("    2.5. You can select more than one input file at a time, but all of them must share the same extension.\n", "italic"),
            ("3. Choose a model type: 'Ball-and-Stick', 'Stick-only', or 'Van-der-Waals'.\n", "normal"),
            ("4. If you select the 'is animation' box, make sure to follow these rules:\n", "normal"),
            ("    4.1. If the input is '.com':\n", "italic"),
            ("        4.1.1. In the 'input file(s)' section, select two or more '.com' files.\n", "italic"),
            ("        4.1.2. All the input files must share the same atom identity, order and connectivity.\n", "italic"),
            ("    4.2. If the input is '.xyz':\n", "italic"),
            ("        4.2.1. All the cartesian coordinates must be located in the same '.xyz' file.\n", "italic"),
            ("        4.2.2. Make sure the file is a trajectory containing multiple frames, with the same number, identity, and order of atoms in each.\n", "italic"),
            ("    4.3. At the moment, there is no animation possible with '.mol2' or '.vasp' files.\n", "italic")
        ],
        "customization": [
            ("Customization \n", "bold"),
            ("5. Specify any bonds you would like to overwrite from the initial input file.\n", "normal"),
            ("    5.1. These are the characters that represent different bond orders:\n", "italic"),
            ("        5.1.1. Bond order 0.5: '_'\n", "italic"),
            ("        5.1.2. Bond order 1: '-'\n", "italic"),
            ("        5.1.3. Bond order 1.5: '%'\n", "italic"),
            ("        5.1.4. Bond order 2: '='\n", "italic"),
            ("        5.1.5. Bond order 3: '#'\n", "italic"),
            ("    5.2. Type the bonds separated by semicolons like the example below:\n", "normal"),
            ("         C01-C02; C03=O04; O04_H27; H27_N09\n", "code"),
            ("6. Check 'custom threshold' to bond atoms automatically whenever they fall within a set distance of each other, instead of (or in addition to) forcing individual bonds.\n", "normal"),
            ("    6.1. Click 'add' to create a new rule: choose Atom 1, Atom 2, a bond order (0-3), and a distance threshold in Angstroms.\n", "italic"),
            ("    6.2. Any pair of atoms of those two elements closer than the threshold will be bonded with that order. A bond order of 0 marks that pair as explicitly not bonded.\n", "italic"),
            ("    6.3. Click 'add' again for more rules, or 'remove' to delete the most recently added one.\n", "italic"),
            ("7. Identify any atoms and/or bonds that you would like to highlight in the final 3D model.\n", "normal"),
            ("    7.1. Type the atoms separated by commas like the example below:\n", "normal"),
            ("         O04, N09\n", "code"),
            ("    7.2. Type the bonds separated by semicolons like the example below:\n", "normal"),
            ("         O04_H27; H27_N09\n", "code")
        ],
        "ions": [
            ("Regarding Ions\n", "bold"),
            ("8. If the molecule to be rendered has ions, select the checkbox specifying that it has.\n", "normal"),
            ("9. Click on 'add'.\n", "normal"),
            ("    9.1. From the drop down menu select the element, and its charge/oxidation state.\n", "italic"),
            ("    9.2. Select the coordination number for the ion.\n", "italic"),
            ("    9.3. If there is more than one ion, click on 'add' again.\n", "italic"),
            ("    9.4. Click 'remove' to delete the most recently added ion.\n", "italic")
        ],
        "unit_cell": [
            ("Unit Cell \n", "bold"),
            ("This tab only becomes available when your input type (in the Input tab) is set to '.vasp'.\n", "italic"),
            ("10. Check 'unit cell boundaries' to draw the edges of the unit cell(s) as thin lines.\n", "normal"),
            ("    10.0. When checked, a 'boundary color' dropdown appears: choose white (default) or black lines.\n", "italic"),
            ("    10.1. By default the closed (textbook) unit cell is rendered: atoms on corners, edges, and faces are drawn on every boundary they touch, and bonds are only drawn between atoms inside the rendered cell(s).\n", "italic"),
            ("    10.2. Check 'show only minimal set' to render only the atoms listed in the file (each shared atom appears once). This makes a lighter model.\n", "italic"),
            ("    10.3. Check 'show clipped atoms' to cut the atoms at the cell faces, showing only the fraction inside the cell (1/8 at corners, 1/4 on edges, 1/2 on faces).\n", "italic"),
            ("    10.4. 'hide metal-metal bonds' (on by default) skips bonds between two metal atoms, which the distance-based bond detection often finds in crystals (e.g. Ca-Ca in fluorite). Pure metals will show no bonds. A custom threshold or forced bond for a pair (Customization tab) takes precedence.\n", "italic"),
            ("11. Check 'allow unit cell growth' to render one or more duplicated copies of the unit cell.\n", "normal"),
            ("    11.1. Click 'add cell growth', then choose how many times to repeat the cell along x, y, and z (1-3 each).\n", "italic"),
            ("    11.2. You can add more than one growth row to render several different supercell sizes in the same batch.\n", "italic"),
            ("12. Check 'allow Miller indices' to render crystallographic planes.\n", "normal"),
            ("    12.1. Click 'add plane', then choose h, k, and l (each from -9 to 9).\n", "italic"),
            ("    12.2. Every Miller plane you add is rendered on every unit cell growth size defined above.\n", "italic"),
            ("13. Check 'build polyhedra' to draw coordination polyhedra around selected center atoms.\n", "normal"),
            ("    13.1. Click 'add center', then choose the element that will act as the polyhedron center.\n", "italic"),
            ("    13.2. Any atom of that element with three or more bonded neighbors will get a convex-hull polyhedron built around it.\n", "italic"),
            ("14. Click 'Clear' to reset unit cell boundaries, growth, Miller planes, and polyhedra back to empty.\n", "normal")
        ],
        "symmetry": [
            ("Symmetry \n", "bold"),
            ("This tab is available for single molecules ('.com', '.xyz', '.mol2'), not for trajectories ('is animation') or crystals ('.vasp').\n", "italic"),
            ("15. Symmetry support: click 'install symmetry support' once. A window shows what will be installed (pymatgen, free, MIT licence, for Blender's Python), from where, into which folder and how big it is; nothing is installed unless you click 'Install'. It needs internet and takes a few minutes; progress shows in the console.\n", "normal"),
            ("    15.1. Every downloaded file is checked against its known checksum. If a file doesn't match, nothing is installed and a window explains how to report it.\n", "italic"),
            ("    15.2. 'remove symmetry support' deletes the installed folder again.\n", "italic"),
            ("16. Check 'show symmetry operations' to detect the molecule's point group and make one animation per class of symmetry operations.\n", "normal"),
            ("    16.1. Every file goes into a folder named after the input file, with a summary '<name>_symmetry.json' (point group, axes, planes, which atom goes where).\n", "italic"),
            ("    16.2. Each animation shows the element (an axis with an arrow, a mirror plane, or the inversion center), then transparent copies of the molecule performing the operation.\n", "italic"),
            ("    16.3. Choose which operations to animate: rotations (Cn), mirror planes, inversion, improper rotations (Sn).\n", "italic"),
            ("    16.4. Display: 'show planes and axes' draws each operation's axis (with an arrow), mirror plane or inversion center; 'highlight atom and trace' follows the first moved atom and highlights in yellow the atom it lands on. Both are on by default.\n", "italic"),
            ("    16.5. Tolerance: how far an atom may be from its symmetric partner. Use 'loose' for structures that are only nearly symmetric.\n", "italic"),
            ("    16.6. Limits: molecules above 300 atoms, or a detection taking longer than 120 seconds, are skipped with a message.\n", "italic"),
            ("    16.7. Export: 'animation files' (on by default) saves one animated file per class, as above. 'all elements in one file' saves '<name>_elements.glb': the molecule with every plane, axis and inversion center as its own object, named after the atoms it leaves in place and the atoms it moves (e.g. sigma_C01,H02,H03_x_H04-H05), so other programs can show or hide each one. 'export motion data' adds each operation's matrix, timing and moved atoms to '<name>_symmetry.json', so websites and other programs can replay the animations themselves.\n", "italic"),
            ("17. With 'render as image' (Image tab), each animation becomes a folder of '.png' images; 'images per animation' sets how many.\n", "normal")
        ],
        "image": [
            ("Image \n", "bold"),
            ("18. Check 'render as image' to get a picture of the molecule instead of a 3D object. The options below it become available.\n", "normal"),
            ("    18.1. The output type (Output tab) becomes '.png'.\n", "italic"),
            ("    18.2. If 'is animation' is also checked (Input tab), every frame is saved as a '.png' inside a new folder named after the input file.\n", "italic"),
            ("19. Image size: choose the size of the image's long side and its shape.\n", "normal"),
            ("    19.1. Small 512 px (thumbnails), Medium 1024 px (web, default), Large 2048 px (slides), Extra large 4096 px (print, slower to render).\n", "italic"),
            ("    19.2. Shapes: square (default), landscape 4:3 or 16:9, portrait 3:4, or 'fit molecule' (follows the molecule's outline). The resulting pixel size is shown next to them.\n", "italic"),
            ("20. Camera: the whole molecule is always framed, with a small margin.\n", "normal"),
            ("    20.1. view: 'best view' looks at the molecule's widest face with its longest direction horizontal; 'as in file' looks straight down the file's Z axis.\n", "italic"),
            ("    20.2. projection: 'orthographic' has no perspective distortion (textbook look); 'perspective' makes closer atoms look bigger.\n", "italic"),
            ("21. Background: 'transparent' (default), or 'solid color' and click 'choose...' to pick a color.\n", "normal"),
            ("22. Lights: leave the list empty to keep the default lighting, or click 'add light' to set your own (they replace the default lighting).\n", "normal"),
            ("    22.1. Choose 'point' (shines in every direction from its position) or 'sun' (parallel rays, set by its rotation). The fields a type doesn't use are greyed out.\n", "italic"),
            ("    22.2. Positions are in Angstroms from the molecule's center, relative to the camera: x right, y up, z toward you. Rotations are in degrees.\n", "italic"),
            ("    22.3. Strength: the first light starts 'high' (main light), the others 'low' (fill lights).\n", "italic"),
            ("    22.4. Only the first light can cast shadows: use 'light 1 casts shadows' to turn them on or off.\n", "italic")
        ],
        "output": [
            ("About the output\n", "bold"),
            ("23. Select the output path for the 3D object to be rendered.\n", "normal"),
            ("24. Select the file type for the 3D object: '.fbx', '.obj', '.dae', '.glb', '.stl', or '.usdz'.\n", "normal"),
            ("    24.1. If you chose 'is animation' in the input tab, you can only render as '.fbx', '.glb', or '.usdz'.\n", "italic"),
            ("    24.2. If you chose 'render as image' in the Image tab, the output type is '.png'.\n", "italic")
        ],
        "actions": [
            ("Actions you can do:\n", "bold"),
            ("25. Click on 'Reset' to reset everything to the default values.\n", "normal"),
            ("26. Click on 'Convert!' to convert your input into the 3D file according to what you selected.\n", "normal")
        ]
        # Add more instruction sets here as needed
    }

    @classmethod
    def get(self, name):
        """
        Retrieve a list of instructions by name.

        :param name: The key for the instruction set (e.g., 'input', 'customization').
        :return: A list of (text, tag) tuples or an empty list if not found.
        """
        return self.instructions.get(name, [])
