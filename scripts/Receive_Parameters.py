import bpy
import sys
import os
import json

# Ensure the script directory is in the system path
dir = os.path.dirname(bpy.data.filepath)
if dir not in sys.path:
    sys.path.append(dir)

def load_json_config(json_path):
    """
    Loads and parses the JSON configuration file.

    :param json_path: (str) Path to the JSON config file.
    :return: (dict) Parsed configuration dictionary.
    """
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"JSON configuration file not found at: {json_path}")

    with open(json_path, 'r') as f:
        config = json.load(f)
    return config

def get_parameters_data(json_path):
    """
    Retrieves parameters from the JSON config and returns them in a flat dictionary.

    :param json_path: (str) Path to the JSON config file.
    :return: (dict) Dictionary with flattened and renamed keys for Blender use.
    """
    config = load_json_config(json_path)

    parameters_dict = {
        "i_file_type": config["input"]["type"],
        "i_folder_path": config["input"]["paths"],
        "i_file_name": config["input"]["names"],
        "o_folder_path": config["output"]["path"],
        "o_file_name": config["output"]["name"],
        "represent_type": config["model"]["type"],
        "o_file_type": config["output"]["type"],
        "is_ionic": str(config["flags"]["is_ionic"]),
        "unit_cell": str(config["flags"]["unit_cell"]),
        "ion_input_list": config["ions"],
        "is_animation": config["flags"]["is_anim"],
        "atom_hl_list": config["highlight"]["atoms"],
        "bond_hl_list": config["highlight"]["bonds"],
        "forced_bonds_list": config["forced_bonds"],
        "animation_frames": config["animation_frames"],
        "custom_bond_thresholds": config.get("custom_bond_thresholds", []),
        "unit_cell_repeats": config["unit_cell_repeats"],
        "miller_indices": config["miller_indices"],
        "polyhedra_centers": config["polyhedra_centers"],
        # "closed" (default, textbook cell), "minimal" (atoms listed in the
        # file only) or "clipped" (closed cell with atoms cut at the faces).
        # Missing in configs written by older GUI versions -> "closed".
        "unit_cell_display": config.get("unit_cell_display", "closed"),
        # "white" (default) or "black" unit cell boundary edges.
        "unit_cell_boundary_color": config.get("unit_cell_boundary_color", "white"),
        # Unit Cells tab: skip bonds between two metal atoms (on by default).
        "hide_metal_metal_bonds": bool(config.get("hide_metal_metal_bonds", True)),
        # Image tab ("render as image"); missing in older configs -> 3D export.
        "image_settings": config.get("image", {"render_as_image": False}),
        # Symmetry tab; missing in older configs -> off.
        "symmetry_settings": config.get("symmetry", {"enabled": False})
        #"polyhedra_centers": config.get("polyhedra_centers", [])
    }

    return parameters_dict