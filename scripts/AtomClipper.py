"""
Cuts atom spheres at the faces of the (super)cell, so atoms shared with
neighboring cells are shown as the fraction that belongs to this cell
(1/8 at corners, 1/4 on edges, 1/2 on faces for a cubic cell).

Used by Main_Body when the Unit Cells tab's "show clipped atoms" option is on.
Bonds, highlights, polyhedra, Miller planes and the cell wireframe are left
untouched - only atom spheres are cut.

Each cut is a bmesh bisect along one cell face followed by filling the
opening with a flat cap, so every clipped atom stays a closed solid
(important for 3D printing / .stl output).
"""
import re

import bpy
import bmesh
from mathutils import Vector

BOND_CHARS = set("_-=#%")

# Signed-distance slack (Angstrom) used to decide whether a sphere actually
# crosses a face; avoids slicing off numerically-empty slivers.
EPSILON = 1e-4


def _is_atom_object(obj):
    """Atoms are meshes named symbol+index (e.g. 'Ca01', 'Ca01.001')."""
    if obj.type != 'MESH':
        return False
    base = obj.name.split('.')[0]
    if any(c in BOND_CHARS for c in base) or '*' in base:
        return False
    return re.fullmatch(r"[A-Z][a-z]?\d+", base) is not None


def cell_planes(lattice_vectors, repeats):
    """
    Builds the 6 bounding planes of the supercell spanned by
    nx*a, ny*b, nz*c from the origin.

    :param lattice_vectors: (tuple) a, b, c lattice vectors (any 3-sequence each).
    :param repeats: (tuple) (nx, ny, nz).
    :return: (list) [(point_on_plane: Vector, outward_unit_normal: Vector), ...]
    """
    a, b, c = (Vector(v) for v in lattice_vectors)
    nx, ny, nz = repeats
    edges = (a * nx, b * ny, c * nz)
    origin = Vector((0.0, 0.0, 0.0))
    planes = []
    for k in range(3):
        u, v = edges[(k + 1) % 3], edges[(k + 2) % 3]
        normal = u.cross(v).normalized()
        # Orient the normal so it points from the origin face toward the opposite face.
        if normal.dot(edges[k]) < 0:
            normal = -normal
        planes.append((origin.copy(), -normal))          # origin face, outward = -normal
        planes.append((origin + edges[k], normal.copy()))  # opposite face, outward = +normal
    return planes


def _clip_object(obj, planes):
    """
    Clips one atom object against the given planes.

    :return: (str) 'kept' (fully inside), 'clipped', or 'removed' (fully outside).
    """
    center = obj.matrix_world.translation
    radius = max(obj.dimensions) / 2.0

    crossing = []
    for point, normal in planes:
        distance = (center - point).dot(normal)  # > 0 means outside this face
        if distance >= radius - EPSILON:
            bpy.data.objects.remove(obj, do_unlink=True)
            return 'removed'
        if distance > -radius + EPSILON:
            crossing.append((point, normal))

    if not crossing:
        return 'kept'

    world_to_local = obj.matrix_world.inverted()
    normal_to_local = obj.matrix_world.to_3x3().transposed()

    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for point, normal in crossing:
        bmesh.ops.bisect_plane(
            bm,
            geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            plane_co=world_to_local @ point,
            plane_no=(normal_to_local @ normal).normalized(),
            clear_outer=True,   # removes the part on the outward side of the face
        )
        boundary = [e for e in bm.edges if e.is_boundary]
        if boundary:
            filled = bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
            for face in filled.get("faces", []):
                face.smooth = False  # flat cap on the cut face
    if not bm.verts:
        bm.free()
        bpy.data.objects.remove(obj, do_unlink=True)
        return 'removed'
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return 'clipped'


def ClipAtomsToCell(lattice_vectors, repeats):
    """
    Clips every atom sphere in the scene to the supercell boundaries and
    deletes atoms that end up entirely outside it.

    :param lattice_vectors: (tuple) a, b, c lattice vectors.
    :param repeats: (tuple) (nx, ny, nz) growth counts of the exported cell.
    :return: (dict) counts of 'kept', 'clipped', 'removed' atoms.
    """
    planes = cell_planes(lattice_vectors, repeats)
    counts = {'kept': 0, 'clipped': 0, 'removed': 0}
    atoms = [obj for obj in bpy.context.scene.objects if _is_atom_object(obj)]
    for obj in atoms:
        counts[_clip_object(obj, planes)] += 1
    print(f"AtomClipper: {counts['clipped']} atom(s) clipped, {counts['kept']} fully inside, "
          f"{counts['removed']} outside the cell removed")
    return counts
