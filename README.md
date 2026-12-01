# TheorChem-2-Blender

TheorChem-2-Blender is a tool that allows users to convert a various computational chemistry input filse into 3D objects for modeling, 3D printing, animations, and other 3D applications.

## PREREQUISITES:
- Install Blender on your machine. Link: https://www.blender.org/download/
- Install the latest version of Python. Link: https://www.python.org/downloads/
- No programming knowledge is required to use this tool.

## SETUP:
- If you install Blender in a non-default path on Windows, note the path as it will be needed.
- Download the entire 'TheorChem-2-Blender' package and unzip it to the desired location.
- If you have a Windows machine, the executable `TheorChem2Blender.exe` will be ready to use. Do not move, rename, or delete any files or folders included in the package.
- Click on this [Documentation link](https://gaussian-2-blender.readthedocs.io/en/latest/index.html) for more information about the tool, its functions, and how to use it.

## INSTRUCTIONS (IF WINDOWS):
1. Double-click on the `TheorChem2Blender.exe` file.
2. The executable has various tabs: `Input`, `Customization`, `Ions`, `Output`, and `Convert!` 
2. Each tab has a `Help` button on its top right part of the screen. Click on the button to know how to use the tab.
3. (NOTE) If you plan to render an animation, make sure all the `.com` or `.xyz` files have the same atoms in the same order
7. Click on `Convert!` to convert the input into the desired output type.
8. Click on `Reset` to reset everything to their default values.

## INSTRUCTIONS (IF NOT WINDOWS)
1. Open a terminal in the `Blender-Gaussian-Bridge/` folder and run:
   ```bash
   python3 TheorChem2Blender.py
    ```
2. The rest of steps are the same as if you would have a windows machine.

## EXAMPLE FILES:
- There are `.com`, `.xyz`, and `.mol2` input files availables inside the `input_examples` folder. 
- For example, the file `Ice.com` is located in the `input_examples\com_files\inorganic\` folder.
- The `output` folder starts empty and is the default location for 3D renderings from the tool.

## OPTIONAL: SYMMETRY SUPPORT
The `Symmetry` tab animates the symmetry operations of a molecule. It needs [pymatgen](https://pymatgen.org)
(free, open source, MIT licence), which is **not** included with TheorChem2Blender and is only installed if you ask for it:

- Click `install symmetry support` in the `Symmetry` tab. A window shows exactly what will be installed, from where
  (pypi.org), into which folder and how big it is (about 50 MB download, 200 MB on disk). Nothing is installed unless you click `Install`.
- Everything goes into one folder, `external_libs/py<version>` inside the TheorChem2Blender folder, using Blender's own Python.
  Nothing else on your computer or in Blender changes. `remove symmetry support` deletes that folder.
- Every downloaded file is checked against the checksum listed in `external_data/symmetry_requirements.txt`.
  If a file doesn't match, nothing is installed; please report it to emmanuel.echeverri@upr.edu.

Manual install (offline or IT-managed computers), with Blender's Python (adjust the paths and the Python version, e.g. `py311` for Python 3.11):
```bash
"<Blender folder>/<version>/python/bin/python.exe" -m pip install --require-hashes --no-deps --only-binary=:all: --target "<TheorChem2Blender folder>/external_libs/py311" -r "<TheorChem2Blender folder>/external_data/symmetry_requirements.txt"
```
The **export** row chooses what is saved: `animation files` (one animated file per class, the default),
`all elements in one file` (`<name>_elements.glb`, every plane, axis and inversion center as its own named
object) and `export motion data` (each operation's matrix and timing in `<name>_symmetry.json`, for websites
and other programs that replay the animations themselves). Names and formats: `docs/api.rst`.

Licences of third-party software: see `THIRD_PARTY_LICENSES.md`.

## FOR DEVELOPERS

### DOCUMENTATION:
- This [link](https://gaussian-2-blender.readthedocs.io/en/latest/index.html) contains a searchable directory for the must up-to-date documentation.

### GUI OVERVIEW:
The `TheorChem2Blender.py` application provides a graphical user interface (GUI) for converting Gaussian input files into 3D object files using Blender's API. The main script, utilizing `tkinter`, manages different regions and functionalities, including input, output, console, and ion management.

#### Key GUI Modules:
- `Information.py`: Manages help and about sections, providing instructions and application details.
- `BlenderPath.py`: Allows users to set the path to the Blender executable.
- `InputRegion.py`: Handles input file selection and management.
- `OutputRegion.py`: Manages output paths and file types.
- `ConsoleRegion.py`: Displays console output and error messages.
- `IonRegion.py`: Manages ion information for the molecules.
- `IonConventions.py`: Displays ion coordination codes and their meanings.
- `ActionsRegion.py`: Provides buttons for resetting values and initiating conversions.
- `Utility.py`: Contains utility functions for file management.
- `Coordinates.py`: Extracts Cartesian coordinates from molecular structure files.
- `TextRedirector.py`: Redirects print statements to the console region within the GUI.

### FILE STRUCTURE:
For users interested in extending the functionality of the program. This project is organized into several directories and files. Please follow this [link](https://gaussian-2-blender.readthedocs.io/en/latest/index.html) to read the latest documentation for the program.


## TECHNICAL REPORT PUBLICATION
Follow this [link](https://doi.org/10.1021/acs.jchemed.1c00515) from the `Journal of Chemical Education` to access the technical report for this project. 
    

### Copyright 2021 Emmanuel Echeverri

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
