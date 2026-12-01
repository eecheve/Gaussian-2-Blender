Blender API
============
All the scripts and modules tasked to read computational chemistry files in the formats
``.com``, ``.xyz``, ``.mol2``, or ``.vasp`` and convert them to ``.fbx``, ``.obj``, ``.dae``,
``.glb``, ``.stl``, or ``.usdz`` formats

Main Body script
-----------------
.. automodule:: Main_Body
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Animate Module
----------------
.. automodule:: Animate
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Atom Highlighter Module
------------------------
.. automodule:: AtomHighlighter
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Atom Data Module
------------------------
.. automodule:: Atom_Data
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Bond Order Calculator Module
------------------------------
.. automodule:: BondOrderCalculator
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Clear Transforms Module
------------------------
.. automodule:: Clear_Transforms
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Create Materials Module
------------------------
.. automodule:: Create_Materials
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Export Data Module
------------------------
.. automodule:: Export_Data
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Instantiate Molecules Module
-----------------------------
.. automodule:: Instantiate_Molecules
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Ions Module
-------------
.. automodule:: Ions
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Primitives Module
-------------------
.. automodule:: Primitives
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Receive Parameters Module
--------------------------
.. automodule:: Receive_Parameters
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Refine Elements Module
--------------------------
.. automodule:: Refine_Elements
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Com Reader Module
--------------------------
.. automodule:: ComReader
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

XYZ Reader Module
--------------------------
.. automodule:: XyzReader
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Mol2 Reader Module
--------------------
.. automodule:: Mol2Reader
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

VASP Reader Module
--------------------
.. automodule:: VaspReader
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Bond Overwriter Module
------------------------
.. automodule:: BondOverwriter
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Bound Box Builder Module
--------------------------
.. automodule:: BoundBoxBuilder
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Unit Cell Linker Module
--------------------------
.. automodule:: UnitCellLinker
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Unit Cell Replicator Module
------------------------------
.. automodule:: UnitCellReplicator
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Miller Plane Builder Module
------------------------------
.. automodule:: MillerPlaneBuilder
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Polyhedron Builder Module
----------------------------
.. automodule:: PolyhedronBuilder
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Scene Cleaner Module
----------------------
.. automodule:: SceneCleaner
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Image Renderer Module
---------------------
.. automodule:: ImageRenderer
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Render Settings Module
----------------------
.. automodule:: RenderSettings
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Camera Framer Module
--------------------
.. automodule:: CameraFramer
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Light Builder Module
--------------------
.. automodule:: LightBuilder
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Background Compositor Module
----------------------------
.. automodule:: BackgroundCompositor
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

PNG Metadata Module
-------------------
.. automodule:: PngMetadata
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Showcase Module
------------------------
.. automodule:: SymmetryShowcase
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Runner Module
----------------------
.. automodule:: SymmetryRunner
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Detector Module
------------------------
.. automodule:: SymmetryDetector
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Elements Module
------------------------
.. automodule:: SymmetryElements
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Element Builder Module
-------------------------------
.. automodule:: SymmetryElementBuilder
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Export Module
----------------------
.. automodule:: SymmetryExport
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry export: element names and motion data
----------------------------------------------
The Symmetry tab's **export** row has three independent options:

- ``animation files`` (on by default): one animated file per class of operations, as before.
- ``all elements in one file``: ``<name>_elements.glb``, the molecule plus every symmetry element as its
  own object. Each element object carries glTF *extras* (custom properties): ``element`` (full name),
  ``type`` (``C``, ``S``, ``sigma``, ``i``), ``order``, ``class``, ``axis_or_normal``, ``angle_deg``,
  ``on``, ``moved`` and, for planes, ``plane_kind`` (``h``, ``v`` or empty). Objects are exported visible.
- ``export motion data``: an ``elements`` list and a ``motion`` section in ``<name>_symmetry.json``.

**Element names** list the atoms the element leaves in place and the atoms it moves, with the atom labels
T2B writes (``C01``, ``H02`` ...):

- mirror plane: ``sigma_<atoms on the plane>_x_<swapped pairs>`` (methane: ``sigma_C01,H02,H03_x_H04-H05``)
- rotation axis: ``C<n>_<atoms on the axis>_x_<cycles>`` (``C3_C01,H02_x_H03-H05-H04``)
- improper axis: ``S<n>_<atoms on the axis>_x_<cycles>`` (``S4_C01_x_H02-H04-H03-H05``)
- inversion center: ``i_<atom at the center>_x_<swapped pairs>``

``-`` means "moved to", ``,`` separates groups, ``_x_`` separates fixed from moved atoms; an element with no
atom on it starts with ``_x_``. Each cycle starts at its lowest label and follows the 360/n turn
counterclockwise about the axis. One element per axis line and type, at its highest order. The names use no
``. [ ] : /`` (three.js removes those from node names). Blender object names stop at 63 characters: a longer
name is shortened on the object, and the full name is always in the ``element`` extra.

**Motion entries** (one per element) add ``motion`` (``rotate``, ``reflect``, ``invert``,
``rotate_reflect``), ``matrix`` (3x3 about ``center``), ``tracer`` (atom and destination) and ``timeline``
(24 fps; ``grow``, ``rotate`` and/or ``squash``, ``operation``, ``hold``, ``last_frame``, interpolation).
``motion.conventions`` explains how to replay them; the timings are those of ``SymmetryAnimator``.

Ghost Builder Module
--------------------
.. automodule:: GhostBuilder
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

Symmetry Animator Module
------------------------
.. automodule:: SymmetryAnimator
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:
