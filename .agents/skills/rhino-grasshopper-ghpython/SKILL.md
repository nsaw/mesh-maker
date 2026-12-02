---
name: rhino-grasshopper-ghpython
description: "Use this skill when the user asks to write, debug, or optimize GhPython scripts, Grasshopper definitions, RhinoCommon code, rhinoscriptsyntax scripts, Rhino command macros, or C# scripting components in Rhino 9 (the default on the Mac) or Rhino 7 (named compatibility cases). Trigger on: Rhino 9, rhinocode, Rhino MCP, Cordyceps, GhPython, Grasshopper, Rhino Python, RhinoCommon, rhinoscriptsyntax, parametric design, data trees, surface paneling, attractor points, mesh generation, NURBS, Brep operations, computational geometry in Rhino, IronPython 2.7, .gh definitions, baking geometry, Grasshopper components from Python, node-in-code, ghpythonlib. Also trigger when the user references .gh files, .3dm files, Rhino geometry types (Point3d, Curve, Surface, Brep, Mesh), or mentions McNeel, Food4Rhino, or parametric modeling workflows. Covers Rhino 9 and Rhino 7 scripting on the Mac -- from quick rhinoscriptsyntax one-liners to complex multi-component Grasshopper definitions with custom GhPython nodes. Includes compiled C# DLL pattern for IronPython bottlenecks, GhPython silent output data loss, Rhino 9 host control and furniture rendering in Rhino."
---

# Rhino 9 and Rhino 7 / Grasshopper / GhPython Scripting Skill

> **Run the scripts from `~/.claude/skills/rhino-grasshopper-ghpython/scripts/`** wherever you read the text. The mesh-maker copy (`~/Code/mesh-maker/.claude/skills/rhino-grasshopper-ghpython/`) is unpinned, so `sync-skills` overwrites it from this one on its next run; until that run it can lag this copy. The sawyer-design copy is frozen and its `SKILL.md` and some references differ.
>
> **sawyer-design copy, read by path.** This user-level skill shadows `~/Code/sawyer-design/.claude/skills/rhino-grasshopper-ghpython/SKILL.md`, so that copy cannot be invoked by name. When working in sawyer-design, `Read` it by path and let its project specifics win where the two differ. Where this file records a newer dated execution result than an unverified claim there, the execution result wins. (Umbrella rule: "Skill precedence" in `~/Code/CLAUDE.md`.)

**Sawyer furniture route.** For a still or comparison of a piece, read the shared method
`~/.claude/skills/modeling-pipeline/references/rendering-a-piece-in-context.md` first, then
`references/rhino-render-furniture.md` for the native Rhino 9 checks (tone mapper readback, Metal device,
saved-frame checks). Host control lives in `references/rhino-9-control.md`. A Rhino 9 request is never
satisfied by Rhino 7. For a Blender handoff, pass the selected model with part names, units, grain
direction and relief source, and check door reveals and edge breaks after import.

## Where this runs, and the rule before any API call

**Rhino and Grasshopper run on the Mac, and only on the Mac.** Installed: Rhino `9.1.26315.13002`
(default for new work; .NET 10, arm64) and Rhino `7.38.24338.17002` (named compatibility cases). Rhino 8
is not installed. The Windows shop laptop runs Aspire and ShopBot control and nothing else; no Rhino
work is ever planned for it. Which host, Grasshopper generation and Python engine to use is the table
under "Hosts, engines and components" below; how to reach a running Rhino 9 is
`references/rhino-9-control.md`.

**Look it up, do not recall it.** Before the first use of any RhinoCommon or Grasshopper member in a
script, run the lookup against the shipped assembly and read what it prints:

```bash
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-api.sh 'Mesh::GetOutlines'
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-api.sh --doc 'Transform.Multiply'
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-api.sh --gh 'GH_Document::FilePath'
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-api.sh --app "/Applications/Rhino 9.app" 'Mesh::GetOutlines'
```

Rhino 7 is the default install for the lookup; pass `--app "/Applications/Rhino 9.app"` for the host
the script will run in. The Rhino 9 lookup builds `Refl.cs` once with the .NET SDK and runs it on the
.NET 10 runtime inside Rhino 9.app, because mono reports false failures on .NET 10 assemblies.
`--check scripts/verified-members.txt` passed all 68 members in both installs on 2026-12-01.

It prints every overload, the return type, and near misses when the name is wrong. It reads the DLL
and does not launch Rhino, so it is safe while Nick has Rhino open. A recalled name that was one
letter off (`GetOutline` for `GetOutlines`) cost a session four failed approaches on 2026-11-05, and
a recalled "Rhino 8 only" for `RhinoDoc.CreateHeadless` was wrong (the shipped docs say since 7.0).

For running scripts, validating meshes and exporting for the shop, read
`references/rhino-mac-execution-and-mesh.md` first.

## Critical: GhPython and RunPythonScript = IronPython 2.7

The legacy GhPython component (both hosts), `-_RunPythonScript` (both hosts) and any Rhino 9 script with
first line `#! python 2` run **IronPython 2.7.12**, which is Python 2 syntax. Every existing Sawyer and
MeshCraft definition uses that component. This is the single most common source of bugs when generating
code for them. Every script for those engines must follow Python 2 conventions (CPython 3 code for Rhino 9
`rhinocode`, MCP `run_python` or the Python 3 Script component is the exception, and says so on line 1):

```python
# CORRECT (Rhino 7 / IronPython 2.7)
print "hello"                    # print is a statement, not a function
for i in xrange(100):            # xrange for iteration (range returns a list)
    pass
d = {"a": 1}
keys = d.keys()                  # returns list, not dict_keys view
isinstance(x, basestring)        # basestring exists in Python 2
"formatted: %s and %d" % (s, n)  # use % formatting or .format()

# WRONG (Python 3 syntax -- will error in Rhino 7)
print("a", "b")                  # prints tuple ('a', 'b'), not "a b"
f"formatted: {value}"            # f-strings don't exist (Python 3.6+)
isinstance(x, str)               # use basestring to catch both str and unicode
```

**Notable IronPython 2.7 constraints:**
- No `pathlib`, no `dataclasses`, no `typing` module
- `print("hello")` works fine (parens are just grouping), but `print("a", "b")` prints the tuple `('a', 'b')` instead of `a b`
- Integer division: `5/2 = 2` (floor division by default), use `5.0/2` for float
- `dict.iteritems()`, `dict.itervalues()`, `dict.iterkeys()` exist and are preferred for large dicts
- String literals are bytes by default; use `u"unicode"` for unicode strings
- No `with` statement context manager for some types (IronPython quirk)
- `sorted()` `key` parameter works, but `cmp` parameter also still exists
- Imports from .NET assemblies work directly thanks to IronPython's CLR integration

## Architecture: Three API Tiers

When writing Rhino/Grasshopper Python code, there are three tiers of API access. Choose based on the task:

### Tier 1: ghpythonlib.components (Highest-level)
Wraps every native Grasshopper component as a Python function. Best for: quick prototyping, when a native GH component already does what you need.

```python
import ghpythonlib.components as ghcomp

# Call native GH components directly
curves = ghcomp.Voronoi(points)
area_result = ghcomp.Area(curves)
centroids = area_result.centroid
```

**Limitation:** Not compatible with `ghpythonlib.parallel` (causes memory leaks). Cannot be used in parallel workflows.

**Function names are derived, not guessed.** The name is the component's Name (not its nickname)
with every character outside `[a-zA-Z0-9]` removed, except `|` becomes `X`: "Brep | Brep" is
`ghcomp.BrepXBrep`, "Remap Numbers" is `ghcomp.RemapNumbers`, "Isotrim" is `ghcomp.Isotrim`. A
one-item result is unwrapped to the bare item and an empty one becomes `None`; use
`ghcomp.trees.<Name>` to keep trees. Full rule and its source: `references/grasshopper-sdk.md`,
"Discovering Component Names".

### Tier 2: rhinoscriptsyntax (Mid-level)
Convenience wrapper around RhinoCommon. Works through document object references (GUIDs). Best for: interactive scripts, automation, when you want simple function calls.

```python
import rhinoscriptsyntax as rs

circle_id = rs.AddCircle(rs.WorldXYPlane(), 5.0)
rs.MoveObject(circle_id, [10, 0, 0])
```

**Key:** rs functions return GUIDs, not geometry objects. They operate on the active document (ghdoc in Grasshopper, Rhino doc in scripts).

### Tier 3: RhinoCommon (Lowest-level, fastest)
Direct .NET API access. Best for: performance-critical code, complex geometry operations, anything not exposed in the higher tiers.

```python
import Rhino.Geometry as rg

pt = rg.Point3d(0, 0, 0)
circle = rg.Circle(rg.Plane.WorldXY, 5.0)
crv = circle.ToNurbsCurve()
```

**Performance note:** RhinoCommon is meaningfully faster than rhinoscriptsyntax because it skips the wrapper layer. For anything processing hundreds or thousands of objects, use RhinoCommon directly.

## Standard Import Block

For GhPython components in Grasshopper, this is the typical import structure:

```python
import Rhino
import Rhino.Geometry as rg
import Grasshopper
from Grasshopper.Kernel.Data import GH_Path
from Grasshopper import DataTree
import ghpythonlib.components as ghcomp
import ghpythonlib.treehelpers as th
import scriptcontext as sc
import rhinoscriptsyntax as rs
import System
```

Only import what you need. Don't dump the full block into every script.

## GhPython Component Mechanics

### Inputs and Outputs
- Default inputs: `x`, `y` -- rename and add more by right-clicking the component
- Default output: `a` -- rename and add more the same way
- **Type hints** (right-click input > Type hint): Critical for automatic geometry conversion. Set `Point3d` hint and you get actual Point3d objects instead of GUIDs.
- **Access modes** (right-click input > access):
  - **Item access**: One value at a time (Grasshopper iterates automatically)
  - **List access**: All values in one branch as a Python list
  - **Tree access**: Full DataTree structure

### Automatic Iteration
Grasshopper automatically loops over inputs when using Item access. Write your logic for a single item; GH handles the iteration. This is the default and usually what you want.

```python
# With Item access on 'x' (a list of points), GH calls this once per point
# x arrives as a single Point3d
a = rg.Circle(rg.Plane(x, rg.Vector3d.ZAxis), radius)
```

### The ghdoc / scriptcontext Pattern
`ghdoc` is the Grasshopper document. `sc.doc` can point to either ghdoc or the Rhino document. When you need to interact with the Rhino document (e.g., baking, reading existing geometry):

```python
import scriptcontext as sc

# Switch to Rhino document
sc.doc = Rhino.RhinoDoc.ActiveDoc
# ... do Rhino document operations ...
rs.AddPoint(0, 0, 0)  # adds to Rhino, not Grasshopper

# Switch back to Grasshopper document
sc.doc = ghdoc
```

**Why this matters:** rhinoscriptsyntax functions operate on whatever `sc.doc` points to. If you forget to switch back, your GhPython component will write to the Rhino doc instead of passing data downstream in Grasshopper.

## Data Trees

Data trees are Grasshopper's hierarchical data structure. They're unavoidable in non-trivial definitions.

### Working with Trees in Python

**Preferred approach -- use treehelpers:**
```python
from ghpythonlib import treehelpers as th

# Tree input -> nested Python lists
nested = th.tree_to_list(tree_input)

# Nested Python lists -> Tree output
a = th.list_to_tree(nested_result)
```

**Manual tree construction:**
```python
from Grasshopper import DataTree
from Grasshopper.Kernel.Data import GH_Path
import Rhino.Geometry as rg

# Use typed trees when possible -- DataTree[int], DataTree[rg.Point3d], etc.
# DataTree[object] works as a fallback but typed trees integrate better with GH
tree = DataTree[rg.Point3d]()
for i, branch_data in enumerate(data):
    path = GH_Path(i)
    for item in branch_data:
        tree.Add(item, path)
a = tree
```

**Manual tree reading:**
```python
for i in xrange(tree.BranchCount):
    path = tree.Path(i)
    branch = tree.Branch(i)
    for item in branch:
        # process item
        pass
```

### Tree Gotchas
- `th.tree_to_list()` requires consistent branch depth -- overlapping or irregular paths will fail
- When outputting trees, the output variable type hint must be set to handle trees (or use no type hint)
- Grafting/flattening in Python: usually easier to restructure your nested lists and convert back with `th.list_to_tree()`

## Common Geometry Patterns

Read `references/rhinocommon-geometry.md` for the full API surface. Here are the patterns you'll use constantly:

### Creating Geometry
```python
import Rhino.Geometry as rg

# Points and vectors
pt = rg.Point3d(x, y, z)
vec = rg.Vector3d(1, 0, 0)

# Lines and curves
line = rg.Line(pt1, pt2)
circle = rg.Circle(plane, radius)
arc = rg.Arc(pt1, pt2, pt3)
nurbs = rg.NurbsCurve.Create(False, 3, control_points)  # non-periodic, degree 3
interp = rg.Curve.CreateInterpolatedCurve(points, 3)     # interpolated, degree 3

# Surfaces and Breps
srf = rg.NurbsSurface.CreateFromCorners(pt1, pt2, pt3, pt4)
loft = rg.Brep.CreateFromLoft(curves, rg.Point3d.Unset, rg.Point3d.Unset,
                               rg.LoftType.Normal, False)
extrusion = rg.Extrusion.Create(profile_curve, height, cap)
```

### Transformations
```python
# All geometry types support .Transform(xform) method
xform = rg.Transform.Translation(rg.Vector3d(10, 0, 0))
xform_rot = rg.Transform.Rotation(angle_radians, rg.Vector3d.ZAxis, center_pt)
xform_scale = rg.Transform.Scale(center_pt, factor)

# Apply: returns True/False for success
geometry.Transform(xform)

# Chain transforms by multiplying. The RIGHT operand is applied first:
# RhinoCommon documents Transform.Multiply(a, b) as B applied first, then A.
combined = xform_rot * xform  # translation first, then rotation
combined = xform * xform_rot  # rotation first, then translation
```

### Boolean Operations

Boolean methods have multiple overloads. The most common mistake is passing wrong argument types.

```python
import Rhino
tol = Rhino.RhinoDoc.ActiveDoc.ModelAbsoluteTolerance

# --- CreateBooleanDifference overloads ---
# Overload 1: single Brep vs single Brep
diff = rg.Brep.CreateBooleanDifference(brep_a, brep_b, tol)

# Overload 2: collection vs collection (subtract all of set B from all of set A)
diff = rg.Brep.CreateBooleanDifference([base], cutters_list, tol)

# All boolean methods return Brep[] (array) or None on failure
union = rg.Brep.CreateBooleanUnion(breps, tol)
inter = rg.Brep.CreateBooleanIntersection(brep_a, brep_b, tol)

# ALWAYS check for None -- boolean ops fail silently
if diff is None or len(diff) == 0:
    print "Boolean difference failed"
```

**IronPython overload gotcha:** When passing Python lists to methods expecting `IEnumerable<Brep>`, IronPython sometimes resolves to the wrong overload. If a boolean call fails unexpectedly, try wrapping in a .NET List:
```python
from System.Collections.Generic import List as NetList
first_set = NetList[rg.Brep]()
first_set.Add(base)
diff = rg.Brep.CreateBooleanDifference(first_set, cutters, tol)
```

**Boolean operations are notoriously fragile.** Common failure causes: non-manifold geometry, tolerance mismatches, nearly-tangent surfaces, incorrect solid orientation. Always validate inputs with `brep.IsValid` and use document tolerance -- never hardcode it.

### Intersections
```python
from Rhino.Geometry.Intersect import Intersection

# Curve-Curve
events = Intersection.CurveCurve(crv1, crv2, tolerance, overlap_tol)
for e in events:
    pt = e.PointA

# Curve-Brep -- the out params are OVERLAP CURVES and POINTS, not points and UVs
success, overlap_curves, inter_points = Intersection.CurveBrep(crv, brep, tolerance)

# Brep-Brep
success, curves, pts = Intersection.BrepBrep(brep1, brep2, tolerance)

# Curve-Plane
events = Intersection.CurvePlane(crv, plane, tolerance)

# Line-Mesh: the 2-argument call returns the hit POINTS only. Face ids are an out array on a
# second overload, and IronPython will not hand it back implicitly because the 2-argument
# overload also exists. Select it with clr.Reference (executed in Rhino 7.38, 2026-11-10):
import clr, System
ids = clr.Reference[System.Array[int]]()
points = Intersection.MeshLine(mesh, line, ids); face_ids = ids.Value
```

### Mesh Operations
```python
# Create mesh from Brep
mesh_params = rg.MeshingParameters.Default  # or .Coarse, .Smooth
meshes = rg.Mesh.CreateFromBrep(brep, mesh_params)

# Build mesh manually
mesh = rg.Mesh()
mesh.Vertices.Add(0, 0, 0)
mesh.Vertices.Add(1, 0, 0)
mesh.Vertices.Add(1, 1, 0)
mesh.Faces.AddFace(0, 1, 2)  # triangle
mesh.Normals.ComputeNormals()     # vertex normals (per-vertex, interpolated)
mesh.FaceNormals.ComputeFaceNormals()  # face normals (per-face, flat)
mesh.Compact()
```

**Normals vs FaceNormals:** These are separate collections. `mesh.Normals` = per-vertex normals (for smooth shading). `mesh.FaceNormals` = per-face normals (one vector per triangle/quad). Each has its own compute method. If you need face normals, you must call `mesh.FaceNormals.ComputeFaceNormals()` -- calling `mesh.Normals.ComputeNormals()` does NOT populate FaceNormals. Alternatively, `mesh.RebuildNormals()` recomputes both.

## Parametric Design Patterns

### Attractor Point Logic
```python
import Rhino.Geometry as rg

# pts = grid of points, attractor = attractor point, max_radius = influence range
distances = []
for pt in pts:
    d = pt.DistanceTo(attractor)
    distances.append(d)

max_d = max(distances)
for i, pt in enumerate(pts):
    # Normalized influence: 1.0 at attractor, 0.0 at max_d
    influence = 1.0 - min(distances[i] / max_d, 1.0)
    # Use influence to drive scale, offset, color, etc.
    scaled = rg.Transform.Scale(pt, 0.2 + influence * 1.8)
```

### Surface Subdivision / Paneling

When placing geometry on a surface, always orient it to the surface normal at that point. Using a fixed axis like `Vector3d.ZAxis` only works for flat horizontal surfaces and will produce wrong results on any curved or tilted surface.

```python
# Divide surface into UV grid
u_count, v_count = 10, 10
u_domain = surface.Domain(0)
v_domain = surface.Domain(1)

panels = []
for i in xrange(u_count):
    for j in xrange(v_count):
        u = u_domain.ParameterAt(float(i) / u_count)
        v = v_domain.ParameterAt(float(j) / v_count)
        pt = surface.PointAt(u, v)
        normal = surface.NormalAt(u, v)  # ALWAYS use surface normal, not ZAxis

        # Create a plane oriented to the surface at this point
        plane = rg.Plane(pt, normal)

        # Now create geometry on this plane (circles, rectangles, etc.)
        circle = rg.Circle(plane, radius)
        panels.append(circle.ToNurbsCurve())
```

### Recursive Geometry
```python
def subdivide(curve, depth, results):
    if depth <= 0:
        results.append(curve)
        return
    # Split curve at midpoint
    t_mid = curve.Domain.Mid
    parts = curve.Split(t_mid)
    if parts:
        for part in parts:
            subdivide(part, depth - 1, results)

results = []
subdivide(input_curve, recursion_depth, results)
a = results
```

## Baking Geometry to Rhino Document

```python
import scriptcontext as sc
import Rhino

sc.doc = Rhino.RhinoDoc.ActiveDoc

# Add geometry with optional attributes
attr = Rhino.DocObjects.ObjectAttributes()
attr.LayerIndex = sc.doc.Layers.FindByFullPath("MyLayer", True)

obj_id = sc.doc.Objects.AddBrep(brep, attr)
# or: AddCurve, AddPoint, AddMesh, AddSurface, AddText, etc.

sc.doc.Views.Redraw()
sc.doc = ghdoc  # switch back
```

## Performance Optimization

### General Rules

1. **Use RhinoCommon over rhinoscriptsyntax** for anything touching more than ~50 objects
2. **Remove the `out` parameter only when shipping, never while developing.** `out` is the
   component's report channel -- `print` output, tracebacks, and any external error readback all
   arrive there. Removing it saves a little per-execution overhead but blinds you to errors. Keep
   it while iterating; strip it from finished definitions that run unattended (batch CNC output,
   long solves). If a definition suddenly produces no diagnostics, check whether `out` was removed.
3. **Avoid ghpythonlib.components in loops** -- each call has marshaling overhead. Use RhinoCommon equivalents for inner loops.
4. **Parallel processing** (use cautiously):
   ```python
   from ghpythonlib import parallel
   results = parallel.run(my_function, data_list)
   ```
   Do NOT combine with `ghpythonlib.components` -- causes memory leaks. Test thoroughly.
5. **Mesh for computation, NURBS for output** -- process with meshes for speed, convert to NURBS/Brep at the end if needed for fabrication/rendering.
6. **Cache intermediate results** in sticky dict:
   ```python
   if "cached_result" not in sc.sticky or sc.sticky["version"] != version:
       sc.sticky["cached_result"] = expensive_computation()
       sc.sticky["version"] = version
   result = sc.sticky["cached_result"]
   ```

### CRITICAL: GhPython Silent Output Data Loss (10K+ items)

GhPython silently drops large collections on output. This is the single most time-consuming debugging trap in GhPython and will cost hours if you don't know about it.

When a GhPython script assigns a value to an output variable, GhPython's runtime serializes it into a GH DataTree for the wire. For certain output types this serialization **silently fails** -- downstream components receive an empty list with no error message.

> **On the mechanism:** the trigger is the output's *type*, and size correlates rather than causes.
> Inspecting `NewComponentIOMarshal` in the shipped `GhPython.gha` shows the output path is a type
> dispatch over `GH_Structure<T>` (`GH_Number`, `GH_Integer`, `GH_String`, `GH_Boolean`, ...,
> falling back to `IGH_Goo`) with **no size threshold anywhere in the marshaller**. So "10K+" below
> is an empirical rule of thumb from the field, not a constant in the code -- large collections are
> where the type-dependent path gets exercised hardest and where the failure was noticed. Treat the
> type column as the real signal. The mitigation is correct regardless of mechanism.

| Output Type | Behavior |
|---|---|
| Python `list` (small, <1K) | Usually works |
| Python `list` (large, 10K+) | **SILENTLY DROPS** -- downstream receives empty list |
| `System.Array[float]` | **SILENTLY DROPS** -- downstream receives empty list |
| `DataTree[float]` | **ALWAYS WORKS** |
| `DataTree[Point3d]` | **ALWAYS WORKS** |
| Single scalars (int, float, str) | Always works |

**The fix**: Always use `DataTree[T]` for large outputs:

```python
from Grasshopper import DataTree
from Grasshopper.Kernel.Data import GH_Path
from System.Collections.Generic import List as NetList

# For float arrays:
z_tree = DataTree[float]()
z_tree.AddRange(NetList[float](z_arr), GH_Path(0))
z_values = z_tree  # output variable

# For Point3d lists:
pt_list = NetList[rg.Point3d]()
for k in xrange(total):
    pt_list.Add(rg.Point3d(x, y, z))
pt_tree = DataTree[rg.Point3d]()
pt_tree.AddRange(pt_list, GH_Path(0))
pts = pt_tree  # output variable
```

### IronPython Loop Bottleneck -> Compiled C# DLL Pattern

IronPython 2.7 interprets every operation. For tight numeric loops over 10K+ items, it is far slower than compiled C# (no benchmark is recorded; measure the node). If a GhPython node takes seconds and the profiler shows >10% of total pipeline time on a node with a `for k in xrange(total):` loop over thousands of items, the fix is never "optimize the Python" -- it's "move the loop to compiled C#."

The recommended architecture is: **GhPython wrapper (thin I/O) + compiled C# DLL (heavy math)**. This eliminates IronPython bottlenecks while keeping GhPython's easy input/output and DataTree handling. Avoid replacing GhPython nodes with C# Script Components -- they require manual setup of every input parameter and can't have same-named inputs and outputs.

For the full compiled DLL pattern, including compilation on macOS with Mono, DLL deployment, loading patterns, IronPython tuple-return for .NET out parameters, GH_Number unwrapping, wire marshaling overhead, and a complete optimization workflow, read: `references/ghpython-dll-optimization.md`

### When to Read the DLL Optimization Reference

Read `references/ghpython-dll-optimization.md` whenever:
- A GhPython node shows >10% of pipeline time with a loop over 10K+ items
- Downstream nodes receive empty data from a GhPython node (silent output serialization failure)
- You need to compile and deploy a C# DLL for Grasshopper on macOS
- You're debugging data transfer between GhPython nodes
- You're considering replacing a GhPython node with a C# Script Component (don't -- read the reference first)
- The user mentions performance problems in a multi-node Grasshopper pipeline

## GhPython Default Parameter Pattern

Unconnected GhPython inputs arrive as `None`. Check for this to provide defaults:

```python
# Idiomatic GhPython default handling
if u_count is None:
    u_count = 20
if v_count is None:
    v_count = 20
if max_radius is None:
    max_radius = 1.0
```

This is cleaner and more reliable than checking `dir()` or `globals()`. It also makes the script self-documenting about what's optional.

## File-Based Workflow

When working with .py files extracted from GhPython components (editing outside Grasshopper):

### Script Structure for Standalone .py Files
```python
#! python 2
"""
Description of what this component does.

Args:
    x (Point3d): Input points
    y (float): Scale factor

Returns:
    a (Curve): Output curves
"""
import Rhino.Geometry as rg

# Your logic here
# Inputs come from GH component inputs (x, y, etc.)
# Assign outputs to GH component outputs (a, b, etc.)
a = process(x, y)
```

**Start every script with `#! python 2` on line 1.** Rhino 7's GhPython component reads it as a comment; Rhino 8's Script component uses it to select IronPython, so the header keeps the file correct if it is opened there. Put it before the docstring, before imports, before everything.

### Project Organization
When managing .py files in a repo alongside .gh definitions:

```
project/
  definition.gh           # Grasshopper definition (references the .py files)
  scripts/
    attractor_grid.py     # Extracted from GhPython component "attractor_grid"
    boolean_ops.py        # Extracted from GhPython component "boolean_ops"
    utils.py              # Shared utility functions
```

Each .py file corresponds to one GhPython component. The mapping between .gh and .py is manual -- when you edit a .py file, you paste it back into the GhPython component (or use a file-reading component to load it at runtime).

### Importing Shared Code Between Components
```python
import sys
sys.path.append("/Users/sawyer/Code/<project>/scripts")   # Rhino and Grasshopper run on the Mac
import utils  # shared across multiple components

# Or use os.path relative to the script location
import os
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)
```

### Keeping .py Files in Sync
There's no automatic sync between .py files and .gh components. Options:
- **Manual paste**: Edit .py, copy contents, paste into GhPython component
- **FileReader component**: Wire a File Path + Read File component into a GhPython evaluator that `exec()`s the loaded text (fragile but automatic)
- **ScriptParasite plugin** (Food4Rhino): Links GhPython components to external .py files with live reload

### Hosts, engines and components

Measured on this Mac on 2026-12-01 unless a row says otherwise. Receipts:
`~/Code/sawyer-design/working-cache/rhino-9-implementation-261201/`.

| Question | Rhino 9.1 (default) | Rhino 7.38 (compatibility) |
|---|---|---|
| When | All new Sawyer modeling, rendering and GH1 definitions | A request that names Rhino 7, or a definition not yet in `references/grasshopper-definition-compatibility.md` |
| Runtime | .NET 10.0.2, arm64 | Mono, .NET Framework assemblies |
| Grasshopper | GH1 1.0.0009 (`Grasshopper`) for existing definitions; GH2 (`GH2`) opt-in per tested definition | GH1 |
| Legacy GhPython component `410755b1-…` | Loads, solves, saves and reopens; obsolete and hidden from the ribbon | Current |
| New script components | Script `c9b2d725-…`, Python 3 Script `719467e6-…`, IronPython 2 Script `97aa26ef-…`, C# Script `b6ba1144-…` | none |
| `-_RunPythonScript` | IronPython 2.7.12 | IronPython 2.7.12 |
| `rhinocode script` | CPython 3.13.13; `#! python 2` gives IronPython 2.7.12 | n/a |
| MCP | McNeel `rhino` server (44 tools) plus Cordyceps 1.5.0 on 26929 | Cordyceps local fork (`Cordyceps.gha`, net48, per the plan review) |
| Launcher | `scripts/rhino-run.sh --rhino 9` sends a job to the running instance and never quits it | `scripts/rhino-run.sh` launches and the script quits it |
| API lookup | `rhino-api.sh --app "/Applications/Rhino 9.app"` | `rhino-api.sh` |
| Grasshopper plug-ins | Cordyceps 1.5.0, Noise 4D 1.0.0, `MeshCraftNoise.dll` (netstandard2.0) in the 9.0 Libraries folder | local Cordyceps fork, same `MeshCraftNoise.dll`, Noise 4D through yak |
| 3dm written by default | version 9; `File3dm.Write(path, 7)` still writes 70 | version 7 (not re-measured here) |

The legacy component's source is settable through its public `Code` property in both hosts
(`verify-rhino-claims.sh` PASS on both). Start new standalone files with `#! python 2` or `#! python 3`
on line 1 so every Rhino 9 entry point picks the intended engine. Version-specific behavior of the
canvas references is recorded in each file's "Version deltas" table.

## Reference Files

For deeper API details, read:
- `references/rhinocommon-geometry.md` -- Full RhinoCommon geometry class reference (Point3d, Curve, Surface, Brep, Mesh, Transform, Intersection)
- `references/rhinoscriptsyntax-api.md` -- Key rhinoscriptsyntax functions organized by category
- `references/grasshopper-sdk.md` -- Grasshopper SDK details, component creation, data trees, type hints
- `references/ironpython-27-guide.md` -- IronPython 2.7 survival guide (.NET interop, missing modules, Python 2 vs 3 pitfalls)
- `references/rhino-commands-macros.md` -- Rhino command macros and RhinoScript (VBScript) reference
- `references/ghpython-dll-optimization.md` -- Compiled C# DLL pattern for eliminating IronPython bottlenecks, silent output data loss fixes, DLL compilation/deployment, optimization workflow (read this FIRST for any performance work)
- `references/rhino-mac-execution-and-mesh.md` -- How a script actually gets run on the Mac, headless documents, mesh validation and outline calls, STL/DXF handoff checks, and the recorded failures each rule comes from (read this FIRST for any export or automation work)
- `references/rhino-9-control.md` -- Rhino 9 host control: engines, finding the running instance (rhinocode, MCP listeners, router slots), registered MCP servers, destructive tools, rhinocode exit codes, the ghpythonlib workaround, modal prompts, file versions and STL units
- `references/rhino-render-furniture.md` -- Rhino 9 furniture stills: Metal device readback, the two tone-mapper readbacks and the qualified Clamp scene, render submission and monitoring
- `references/grasshopper-definition-compatibility.md` -- Measured Rhino 9 result for each production Sawyer definition, the installed Rhino 9 plug-ins with hashes, and the MeshCraft native relief cross-host comparison
- `scripts/rhino-api.sh` -- member lookup against the shipped assemblies; `scripts/verified-members.txt` is the list of members the references are checked against

Canvas-side references (how Grasshopper itself behaves, as opposed to what you write inside a node):
- `references/grasshopper-geometry-orientation.md` -- Plane-driven orientation, Plane Normal vs Construct Plane, the perpendicular-cylinder trap, and the cone whose base (not tip) lands on your plane
- `references/grasshopper-data-matching.md` -- How GH pairs data between inputs: longest-list vs cross product, the N x M problem (pairs with the Python-side Data Trees section above)
- `references/grasshopper-type-system.md` -- Goo containers and the verified conversion matrix; conversions are directional, and Number->Integer rounds rather than truncating
- `references/grasshopper-canvas-patterns.md` -- Goal-to-component-chain lookup, conditionals, arrays, cluster gotchas

The four `grasshopper-*.md` files are adapted from the Cordyceps project
(https://github.com/brookstalley/cordyceps, MIT, Copyright (c) 2026 Brooks Talley), rewritten for
Rhino 7, re-verified against the shipped assemblies, and re-checked against Rhino 9.1 on 2026-12-01. Several upstream claims were found
incorrect and corrected -- see each file's header. Re-verify all machine-checkable claims after any
Rhino upgrade with `scripts/verify-rhino-claims.sh "/Applications/Rhino N.app"`.

## Tolerances

Always read tolerances from the document. Never hardcode them. Requires `import Rhino` at top of script. (A tolerance the task itself specifies, such as a fit deviation, is a design value: take it as a parameter with that default.)

```python
import Rhino

tol = Rhino.RhinoDoc.ActiveDoc.ModelAbsoluteTolerance  # typically 0.01 or 0.001
angle_tol = Rhino.RhinoDoc.ActiveDoc.ModelAngleToleranceRadians
```

Many operations (booleans, intersections, joining) require tolerance parameters. Using incorrect tolerances is the #1 cause of "it works sometimes" bugs.

## Debugging Tips

- `print` statements show in the GhPython component's output panel (the `out` output)
- Use `Rhino.RhinoApp.WriteLine()` for messages in Rhino's command line
- Check `brep.IsValid` before operations -- invalid geometry causes silent failures
- If a boolean or intersection returns None, the geometry is probably invalid or the tolerance is wrong
- Use `rs.coerce*` functions when you need to convert between GUIDs and geometry objects
