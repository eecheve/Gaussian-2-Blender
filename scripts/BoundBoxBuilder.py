import re
import bpy
from bpy import context
    
import Primitives
import importlib
importlib.reload(Primitives)

from mathutils import Vector

UNIT_CELL_EDGES = [
    (0, 1), (0, 2), (0, 3),
    (1, 4), (1, 5),
    (2, 4), (2, 6),
    (3, 5), (3, 6),
    (4, 7), (5, 7), (6, 7)
]

BBOX_NAME_PATTERN = re.compile(r'^\d+-\d+$')

# Unit cell boundary edges: thin lines with their own material ("CellEdge",
# white or black - see Create_Materials.AssignCellEdgeMaterial). 8 sides is
# indistinguishable from 32 at this thickness and keeps files small.
CELL_EDGE_RADIUS = 0.012
CELL_EDGE_VERTICES = 8
CELL_EDGE_MATERIAL = "CellEdge"

def InstantiateBoundingBox(bound_box_points, mat_dict, radius=CELL_EDGE_RADIUS):
    """
    Builds a parallelepiped (unit cell) wireframe from 8 corner points.
    """
    for i, j in UNIT_CELL_EDGES:
        origin = Vector(bound_box_points[i])
        end = Vector(bound_box_points[j])
        Primitives.InstantiateBondBetweenTwoPoints(
            origin,
            end,
            radius,
            vertices=CELL_EDGE_VERTICES
        )
        Primitives.ModifyNamesAndMaterials(
            f"{i}-{j}",
            CELL_EDGE_MATERIAL,
            mat_dict
        )

def InstantiateSupercellGrid(unit_cell_points, repeats, mat_dict, radius=CELL_EDGE_RADIUS):
    """
    Draws the wireframe of every unit cell in an nx x ny x nz block (used by
    the closed/clipped unit cell modes, which build the supercell directly
    instead of duplicating a single cell). Edges shared by neighboring cells
    are drawn once. Edges use the same '{i}-{j}' naming as
    InstantiateBoundingBox so ParentBoundingBoxToEmpty still finds them.

    :param unit_cell_points: (list) 8 corner points from VaspReader.get_unit_cell_points.
    :param repeats: (tuple) (nx, ny, nz) growth counts.
    :param mat_dict: (dict) Materials; edges use the 'CellEdge' material.
    :param radius: (float) Edge cylinder radius.
    :return: (int) Number of edges drawn.
    """
    origin = Vector(unit_cell_points[0])
    a = Vector(unit_cell_points[1]) - origin
    b = Vector(unit_cell_points[2]) - origin
    c = Vector(unit_cell_points[3]) - origin
    nx, ny, nz = repeats

    drawn = set()
    count = 0
    for ix in range(nx):
        for iy in range(ny):
            for iz in range(nz):
                shift = origin + a * ix + b * iy + c * iz
                corners = [shift + (Vector(p) - origin) for p in unit_cell_points]
                for i, j in UNIT_CELL_EDGES:
                    key = frozenset((tuple(round(v, 4) for v in corners[i]),
                                     tuple(round(v, 4) for v in corners[j])))
                    if key in drawn:
                        continue
                    drawn.add(key)
                    Primitives.InstantiateBondBetweenTwoPoints(corners[i], corners[j], radius,
                                                               vertices=CELL_EDGE_VERTICES)
                    Primitives.ModifyNamesAndMaterials(f"{i}-{j}", CELL_EDGE_MATERIAL, mat_dict)
                    count += 1
    return count

def ParentBoundingBoxToEmpty():
    """
    Collects all bounding box edge objects (named '{i}-{j}' with optional
    Blender instance suffixes) and parents them to a new Empty at the origin,
    preserving their world-space transforms.

    :return: (bpy.types.Object) The created Empty, or None if no objects were found.
    """
    bbox_objects = [
        obj for obj in bpy.context.scene.objects
        if obj.type == 'MESH' and BBOX_NAME_PATTERN.match(obj.name.split('.')[0])
    ]

    if not bbox_objects:
        print("ParentBoundingBoxToEmpty: no bounding box objects found")
        return None

    empty = bpy.data.objects.new("BoundingBox_Root", None)
    empty.empty_display_type = 'PLAIN_AXES'
    empty.location = (0, 0, 0)
    bpy.context.collection.objects.link(empty)

    for obj in bbox_objects:
        obj.parent = empty
        obj.matrix_parent_inverse = empty.matrix_world.inverted()

    print(f"ParentBoundingBoxToEmpty: parented {len(bbox_objects)} objects to BoundingBox_Root")
    return empty
