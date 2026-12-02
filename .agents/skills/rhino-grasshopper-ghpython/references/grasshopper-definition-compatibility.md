# Sawyer Grasshopper definitions in Rhino 9

One row per production definition, filled only from a reopen-and-measure run. Opening a file, or a solution
reaching `PostProcess`, proves nothing about the geometry; the outputs columns do.

Run: 2026-12-01, Rhino 9.1.26315.13002, GH1 1.0.0009, after the Rhino 9 plug-in install below, cold-started.
Job-owned copies in `~/Code/sawyer-design/working-cache/rhino-9-implementation-261201/b3/`, opened with
`GH_DocumentIO.Open` and solved with `NewSolution(True, Silent)` by `b3_compat.py` (same folder's
`scripts/` twin); raw results in `b3-compat.json`. The active Rhino document during the run was a
meters scratch file (tolerance 1e-05); the definitions set their own sizes. Re-run the script after any
plug-in, DLL or Rhino update and replace this table.

## Plug-ins installed for Rhino 9

Folder: `~/Library/Application Support/McNeel/Rhinoceros/9.0/Plug-ins/Grasshopper (b45a29b1-4343-4035-989e-044e8580d9cf)/Libraries/`.
Loaded paths and hashes read from the running Grasshopper (`b2_libs.json`).

| Library | Release | sha256 | Source |
|---|---|---|---|
| `Cordyceps.gha` | upstream v1.5.0, `net8.0`, built 2026-08-29 | `a9788a64…62ce7` | https://github.com/brookstalley/cordyceps release v1.5.0 (installed by the plan review). Answered `serverInfo Cordyceps 1.5.0+build20260829175633` on 26929 |
| `4d-noise-1-0-0.gha` (Noise 4D, Giulio Piacentino) | 1.0.0 | `d8ffba66…451018` | copied from the legacy yak package cache (`noise-4d/1.0.0+0/`). Registers PerlinNoise `38016f20-…` and SimplexNoise `c3d98b4a-…` |
| `MeshCraftNoise.dll` | `netstandard2.0` build of `MeshCraftNoise.cs` + `MeshCraftRelief.cs` | `111f7ed5…f9fae88451` | `sawyer-design/rhino-aspire-grasshopper/rhino/grasshopper/ghpy/scripts/MeshCraftNoise.csproj`. The same bytes are in both sawyer-design library copies |

Cordyceps edit, solve, readback and error recovery through its MCP endpoint passed on a copy of the bridge
definition (now `rhino-aspire-grasshopper/rhino/grasshopper/cordyceps-mcp-node_R9.gh`): `gh_script set` to `a = 6*7` read back `42`; a raising script set the component to ERROR with
the traceback in `out`; setting `a = 5` returned it to OK with `5` (`b2-cordyceps-loop.json`). On the
legacy GhPython component Cordyceps cannot read the running source back ("exposes no IScriptObject"),
so verify an edit by its output, not by `gh_script get`.

## Definitions

| Definition (copy) and sha256 prefix | Components that matter | Rhino 9 result | Verdict |
|---|---|---|---|
| `cordyceps-mcp-node_R9.gh` (`rhino/grasshopper/`; moved from `rhino/templates/template_cordyceps-mcp-bridge.gh` on 2026-12-02, sha256-verified), `729ded2f` | 1 Cordyceps `c0d1c3e5-…` | Loads; LISTENING on 26929 when it is the only Cordyceps document. Opened beside another Cordyceps definition it reports "Port 26929 is already in use" (expected) | Works |
| `squircle-mcp.gh` (`rhino/templates/`), `55b7d4c0` | 2 GhPython `410755b1`, 1 Cordyceps | Squircle `a`: one valid Brep, 8.0 x 8.0 x 16.0. Baked to a V9 3dm in inches and reread: same size. The second GhPython node warns "No script to execute" | Works |
| `squircle-post-8x8x16.gh` (`furniture/`, retired root), `3ad1a374` | same as above | Same Brep, 8.0 x 8.0 x 16.0 | Works |
| `warren-coffee-table.gh` (Nov 30 acceptance copy; original not found by sha under sawyer-design), `752d234b` | 2 GhPython, 1 Construct Point | Legs 4 Breps 8.004 x 8.0 x 16.5; top 64.036 x 33.0 x 3.0; shelf 64.036 x 33.0 x 1.5; band 5 Breps; nails 62 Breps; Data Dam board-foot text present; no errors | Works |
| `coffee-table-v2.gh` (Warren v2, acceptance copy), `3ac0a1ec` | 4 GhPython | Data Dam node: "index out of range: 0"; Python node 1 outputs empty, so every Brep parameter is empty. Same failure the Nov 30 run recorded | Fails, definition-side logic (the Data Dam index), not a broken reference. Left as is for the owner |
| `superellipse-icon.gh` (acceptance copy), `8e96eff3`; repointed copy `working-cache/gh-ref-fix-261202/superellipse-icon_svg-repointed_261202.gh`, `7e67c888` | 1 GhPython | Before: the SVG path pointed at a retired folder; all outputs empty. 2026-12-02: `svg_file` repointed to `rhino-aspire-grasshopper/rhino/grasshopper/SVG/Asset 1-outlines.svg`, saved, reopened and solved with no errors: puck `a` 8.002 x 8.0 x 2.75, 2 logo Breps, embossed puck, three molds 10.002 x 10.0 x 4.0, fixture 10 x 10 x 1 (`fix.json`). The library source `ghpy/superellipse-app-icon.py` carries the same path | Works when repointed. The Dropbox master (`02' RHINO/2026 RHINO/warren-coffee-table/superellipse-icon(1).gh`, `9d35afab`, a different version) is owner-controlled and not edited |
| `Simplex01.gh` (`rhino/grasshopper/ghmodules-grocket/`), was `0469e784`, now `b78c38bc` | 1 GhPython | Before: "No module named opensimplex_fixed" (path `/Volumes/G-ROCKET/06-RHINO/GHModules`, which holds no module at its root) and a `Mesh.Smooth` call with no matching overload. 2026-12-02: module (`e045bad4`, from `ghmodules-grocket/Broken/`) placed in `ghmodules-grocket/scripts/opensimplex_fixed.py`, path and `Smooth(factor, steps, x, y, z, fixBoundaries, World, WorldXY)` fixed, saved, reopened and solved: valid mesh, 961 vertices, 900 faces, no errors. Original in `~/.Trash/gh-ref-fix-261202/` | Works |
| `meshcraft_builder.gh` (`meshcraft-repo/`), `7d1362fa` | 4 GhPython, 1 Cordyceps | Noise `z_values` 6144 items, 96 x 64, mesh 36 x 24; Shape and Smooth `pts` 6144 each. Default preset outputs remain unwired, as its README says | Works |
| `mesh-maker.gh` (`meshcraft-repo/`), `d2cd4777` | 7 GhPython, 2 obsolete C# Script `a9a8ebd2` | Two chains: `Noise [DLL Loader]` 128 x 85 and 370 x 247; Point Mesh Surface meshes 36 x 24 x 0.660 and 36 x 24 x 0.794 | Works |
| `mesh-maker-dllwip.gh` (`rhino/grasshopper/`), `edce15c6` | 7 GhPython, 2 obsolete C# Script | `Noise [DLL Loader]` 655 x 437 (286,235 nodes) and 370 x 247; meshes 36 x 24 x 0.958 and 36 x 24 x 0.794; no runtime errors | Works with the rebuilt DLL |

## MeshCraft native relief

`grasshopper/components/voronoi_relief_native.py` in mesh-maker, run as a real GhPython component in Rhino 9.1:

- Parity gate `scripts/rhino-native-relief-dll-parity.py` on the deployed DLL: passed, 7 layouts, 106,585 nodes,
  every layout bit-identical to the Python pass (`r9-parity.json`).
- Component test `scripts/rhino-native-relief-component.py` against the Libraries copy: passed, 4 layouts,
  `Message` `DLL`, loaded version `v24-lattice-membrane-07d522836b69-50f49e16b04a`.
- Defaults preset 24 x 36 in built, solved, saved to a new `.gh`, reopened and solved again: 10,880 nodes,
  85 x 128, z from 0.0 to 1.0, identical z bits before and after the reopen (`b1-r9-saved-2.json`).
- Legacy definitions: a relief solved on the legacy host differs from Rhino 9 by at most 1.67e-14 of the normalized depth (`b1-z-rhino9.json` and its legacy twin); bounds, counts and grid match.

## Not yet covered

GH2 conversion of any definition; the bake of every definition other than the squircle; the cause of the
`coffee-table-v2.gh` Data Dam failure.
