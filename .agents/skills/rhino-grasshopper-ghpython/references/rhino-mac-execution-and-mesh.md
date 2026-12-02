# Running Rhino scripts on the Mac, and getting a mesh out safely

> Every claim here is tagged. **VERIFIED** means checked against the shipped RhinoCommon (reflection or
> `RhinoCommon.xml`) or a file on disk; first checked 2026-11-10 against the legacy Rhino 7.38 assemblies,
> and the members re-pass `rhino-api.sh --check` on Rhino 9.1.26315.13002 (2026-12-02). **RECORDED**
> means taken from a past session's record and not re-run. Treat RECORDED items as leads and confirm
> them the first time you use one.
>
> Rhino 9 is the host. Its control routes, engines and traps are in `rhino-9-control.md`.

## 1. Pick the cheapest route that answers the question

| You need | Route | Launches Rhino |
|---|---|---|
| Does a member exist, what does it return | `scripts/rhino-api.sh 'Type::Member'` | no |
| Read or write a `.3dm` (layers, meshes, breps as data) | CPython `rhino3dm` | no |
| Mesh math on an STL/OBJ (bounds, closedness, outline, booleans) | CPython (`trimesh`, `shapely`, `manifold3d`) | no |
| Real RhinoCommon geometry ops (NURBS, Brep booleans, meshing a Brep) | a script run inside Rhino | yes |
| Author or edit a Grasshopper definition | inside Grasshopper (Cordyceps MCP when it is up) | yes |

Fifteen of the Bed-Caddy scripts use `rhino3dm` and forty-three use `trimesh` (import scan,
2026-11-10). Reach for those before automating the Rhino GUI.

## 2. Before you touch a running Rhino

```bash
pgrep -fl 'Rhino 9.app/Contents/MacOS/Rhinoceros'   # a Rhino 9 session
```

If it prints a process, it is Nick's working session. Nick has said agents may open and run Rhino
(2026-11-10), but do not start a second instance beside an open one: a scripted second instance next to
his session opened no window and wrote nothing in 200 seconds (VERIFIED 2026-11-10, legacy Rhino 7).
`scripts/rhino-run.sh` never launches Rhino; it sends the job to the running Rhino 9 and leaves it open.
Do not drive his open session through the UI: at one point it had colour pickers and save panels open,
and a script ending in an Exit command would close his document unsaved (`rhino-run.sh` refuses such a
script). When Rhino is busy or blocked by a modal, use a route from section 1 that needs no Rhino.

`scripts/rhino-probe.py` executes the claims that reflection cannot prove. On 2026-12-02 it ran in
Rhino 9.1.26315.13002 through `scripts/rhino-run.sh` (receipt ok, exit 0); every claim held, including the
`ghcomp` function names (`BrepXBrep`, `RemapNumbers`, `Isotrim` present; `BrepBrep`, `Remap`, `IsoTrim`
absent). Output: `scripts/rhino-probe-result-261202.json`. Re-run it with
`scripts/rhino-run.sh scripts/rhino-probe.py /tmp/rhino-probe.json` after a Rhino update.

## 3. Running a script inside Rhino

**Send the job to the running Rhino 9.** Never launch or quit Rhino from a job:

```bash
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-run.sh [--pid N] [--doc PATH] script.py result.json [timeout]
```

It resolves `rhinocode` by absolute path, exports the per-user `TMPDIR`, selects exactly one instance
(by pid, by active document, or the only one) and stops if it cannot, refuses a script that would run an
Exit command, and judges success only by a receipt with this run's nonce. The job writes its own
result to `RHINO_RUN_OUT` (also `os.environ["RHINO_PROBE_OUT"]`). Exit codes and the measured
behavior are in `rhino-9-control.md` section 4.

**Unattended jobs.** Declare, before starting: the absolute executables (`rhinocode` above,
`/Applications/Rhino 9.app`), the working copy the job opens (never the user's file or a Dropbox master),
every output path, the timeout and what happens on timeout (report, never resend blindly), the Metal
preflight from `rhino-render-furniture.md`, and who owns the Rhino session. Modal prompts that stall a
job are listed in `rhino-9-control.md` section 6; open legacy V7 files headless or from a V9 copy. A UI or MCP
timeout during a render calls for checking the Cycles log and the expected output, not for a restart.
Release the job only after its output is saved and verified on disk.

Rules that go with any script run inside Rhino:

- There is no stdout back to you. The script writes its result to a file (JSON) at an absolute
  path, and `rhino-run.sh` waits for its receipt with a timeout.
- First line `#! python 2` for IronPython 2.7 syntax, or `#! python 3` for CPython 3.
- Wrap the body in `try/except` and write the traceback into the result file. An uncaught error
  in `-_RunPythonScript` shows a modal dialog that blocks Rhino until a human dismisses it.

**In Nick's open session (RECORDED).** At Rhino's command line:
`-_RunPythonScript "/absolute/path/to/script.py"`. Driving the command line through screen
automation works and was used on 2026-10-29, but it is the slowest and least checkable route. Use
it only when the work needs the live document.

**Grasshopper.** Upstream Cordyceps 1.5.0 is installed for Rhino 9 and answers on
`http://127.0.0.1:26929/mcp` only while Rhino 9 runs with Grasshopper open and a definition holding the
Cordyceps component on the canvas. To start it, open
`~/Code/sawyer-design/rhino-aspire-grasshopper/rhino/grasshopper/cordyceps-mcp-node_R9.gh` in Rhino 9 Grasshopper.
The sawyer-design project registers it for Claude (`~/.claude.json`, project scope) and for Codex
(`sawyer-design/.codex/config.toml`). The McNeel `rhino` server is registered for both at user scope.
If neither is in your tool list, you cannot edit a live definition; write the component source to the
owning `scripts/` tree and say that it has not been loaded into a definition.

## 4. Documents without a window

| Member | Status |
|---|---|
| `Rhino.RhinoDoc.OpenHeadless(path)` | VERIFIED present, `<since>7.0</since>`. RECORDED: returned `None` for a copied `.3dm` on 2026-11-05. Always test for `None` |
| `Rhino.RhinoDoc.CreateHeadless(template)` | VERIFIED present, `<since>7.0</since>`, and EXECUTED 2026-11-10: `CreateHeadless(None)` returned a document. A 2026-09-28 record calling it "Rhino 8 only" is wrong |
| `doc.Import(path)`, `doc.Export(path)` | VERIFIED present, return `bool`. Check the return |
| `Rhino.FileIO.File3dmLayerTable.Add(layer)` | VERIFIED returns `Void`. Do not use its result as a layer index (the 2026-09-28 "expected int, got NoneType" failure) |
| `Rhino.Display.ViewCapture.CaptureToBitmap(view)` | VERIFIED present. RECORDED: returned `None` in a `-nosplash` scripted instance. Do not plan on screenshots from a scripted launch; export the mesh and render it elsewhere |

## 5. Before any mesh leaves Rhino

Run these on the exact object you are about to export, and write the answers into the handoff
sidecar. All members are in `scripts/verified-members.txt`.

```python
#! python 2
import Rhino, Rhino.Geometry as rg
units = str(Rhino.RhinoDoc.ActiveDoc.ModelUnitSystem)   # STL carries no units; record this
closed = mesh.IsClosed
manifold, oriented, has_boundary = mesh.IsManifold(True)
naked = mesh.GetNakedEdges()                            # None on a closed mesh (executed 2026-11-10)
flipped = mesh.UnifyNormals()                           # faces rewound; 0 means winding was consistent
volume = mesh.Volume() if closed else None              # negative or tiny means inward winding
bbox = mesh.GetBoundingBox(True)
tris = mesh.Faces.TriangleCount + 2 * mesh.Faces.QuadCount
```

A mesh that is not closed is a surface, not a solid. Aspire will still import it, but say so in the
sidecar; do not call it a solid.

After export, read the STL back from disk and compare triangle count and bounds to the values
above. On 2026-11-07 an ASCII STL and its binary `.stlbak` had the same facet count and vertices
that differed by up to 13.4 inches, and one stray triangle moved the bounding box by 1.5 inches.
The file on disk is the thing the shop gets, so it is the thing to measure.

## 6. Top-view outline of a mesh

`mesh.GetOutlines(rg.Plane.WorldXY)` (VERIFIED present, returns `Polyline[]`). The name is plural.
EXECUTED in Rhino 9.1 on 2026-12-02 on a radius-2 mesh sphere: one closed polyline, 25 points, bounds -2 to 2 in
X and Y. It has not been run on a production carving mesh, so check that the result is closed and
that its bounds match the mesh before using it as a cut boundary.

What past sessions did when they did not find it, in the order they tried (RECORDED, 2026-11-05):

| Attempt | Result |
|---|---|
| `Mesh.GetOutline` | `AttributeError`; the method is `GetOutlines` |
| `_Make2D` in a scripted instance | returned `False`, no curves |
| `HiddenLineDrawing.Compute` | curves came back, but in a different coordinate space and not closed |
| raster flood fill plus boundary trace | worked; resolution-limited |
| union of projected triangles with `shapely` (2026-11-07) | worked; exact |

For a section at a height, `rg.Mesh.CreateContourCurves(mesh, plane)` or
`Intersection.MeshPlane(mesh, plane)`. A section is not a silhouette: on 2026-11-05 the section at
the deck plane was closed for the body and open for the veil, and 93,006 vertices overhung it.

## 7. DXF for the shop

Write the units into the header. `ezdxf`'s R12 writer does not emit `$INSUNITS` (RECORDED,
2026-11-07); the delivered file used a hand-written header with `$INSUNITS = 1` (inches). Open the
finished file as text and confirm the tag is there.
