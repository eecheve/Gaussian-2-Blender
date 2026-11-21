import bpy
import sys
import os

dir = os.path.dirname(bpy.data.filepath)
if not dir in sys.path:
    sys.path.append(dir)
    
import Atom_Data

import importlib #<-- for end user in case they want to add functionality. 
importlib.reload(Atom_Data)

def CreateAndAssignMaterials(ref_dict):
    """
    Instantiates the materials for the elements present in the molecule.

    :param ref_dict: (dict) Dictionary of elements present in the molecule and their data.
    :return: (dict) Dictionary of created materials.
    """
    d = {}
    for key in ref_dict:
        d[key] = AssignMaterial(key, ref_dict.get(key).get_color())
    d["Xx"] = AssignMaterial("Xx", Atom_Data.Elements.get("Xx").get_color())
    d["Yy"] = AssignTransparentMaterial("Yy", (0.0, 1.0, 1.0, 0.5))  # cyan, 50% transparent
    return d
    

def AssignMaterial(material_name, material_color):
    """
    Creates a material if it does not exist and assigns its name and diffuse color.

    :param material_name: (str) Name of the material.
    :param material_color: (tuple) RGBA values for the material.
    :return: (bpy.types.Material) The created or existing material.
    """
    assignment = bpy.data.materials.get(material_name)
    if assignment is None:
        assignment = bpy.data.materials.new(name=material_name)
        assignment.diffuse_color = material_color
    return assignment

def RemoveAllMaterialsAndMeshes():
    """
    Removes all materials and meshes from the Blender scene.

    :return: None
    """
    # Remove all materials
    for mat in bpy.data.materials:
        bpy.data.materials.remove(mat)
    # Remove all meshes
    for mesh in bpy.data.meshes:
        bpy.data.meshes.remove(mesh)

# Unit cell boundary (edge) colors offered in the Unit Cells tab.
CELL_EDGE_COLORS = {
    "white": (1.0, 1.0, 1.0, 1.0),
    "black": (0.0, 0.0, 0.0, 1.0),
}

def AssignCellEdgeMaterial(color_name="white"):
    """
    Creates the material used for unit cell boundary edges (key "CellEdge"
    in the materials dictionary). Separate from "Xx" (the dummy-atom /
    dashed-bond material) so cell edges can look like the thin white or
    black lines other crystallography programs draw.

    Emission is planned per color so the edges keep their intended color
    under any lighting, in Blender and in glTF/USD viewers:
    - white: emits white, so it never shades down to gray on the side away
      from the light.
    - black: emission off, fully rough and no specular highlight, so it
      stays black instead of picking up gray reflections.

    :param color_name: (str) "white" or "black" (anything else -> white).
    :return: (bpy.types.Material) The material.
    """
    if color_name not in CELL_EDGE_COLORS:
        print(f"Unknown unit cell boundary color '{color_name}', using white")
        color_name = "white"
    material_name = f"CellEdge_{color_name}"
    material = bpy.data.materials.get(material_name)
    if material is not None:
        return material

    rgba = CELL_EDGE_COLORS[color_name]
    material = bpy.data.materials.new(name=material_name)
    material.diffuse_color = rgba  # viewport / solid-mode color
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = 1.0 if color_name == "white" else 0.0
    return material

def AssignTransparentMaterial(material_name, material_color):
    assignment = bpy.data.materials.get(material_name)
    if assignment is None:
        assignment = bpy.data.materials.new(name=material_name)
        assignment.use_nodes = True
        assignment.blend_method = 'BLEND'

        bsdf = assignment.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            r, g, b, a = material_color
            bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Alpha"].default_value = a

    return assignment
        
RemoveAllMaterialsAndMeshes()