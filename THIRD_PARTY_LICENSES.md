# Third-party licences

TheorChem2Blender (Apache-2.0) uses the following third-party software.

## pymatgen (symmetry detection)

Used by the Symmetry tab (`scripts/SymmetryDetector.py`) to find a molecule's point group and
symmetry operations. It is **not** shipped with T2B: the "install symmetry support" button downloads
it — only after the user agrees in a consent window — with the packages it needs (numpy, scipy,
monty, ruamel.yaml, orjson, tabulate, typing_extensions, spglib — each under its own permissive
licence), into `external_libs/`. Exact versions and SHA-256 checksums:
`external_data/symmetry_requirements.txt` (regenerate with `external_data/MakeSymmetryRequirements.py`).

- Project: https://pymatgen.org — https://github.com/materialsproject/pymatgen
- Citation: S. P. Ong et al., *Comput. Mater. Sci.* 68 (2013) 314–319, doi:10.1016/j.commatsci.2012.10.028

```
The MIT License (MIT)
Copyright (c) 2011-2012 MIT & The Regents of the University of California, through Lawrence
Berkeley National Laboratory

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and
associated documentation files (the "Software"), to deal in the Software without restriction,
including without limitation the rights to use, copy, modify, merge, publish, distribute,
sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or
substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT
NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES
OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```
