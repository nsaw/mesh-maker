# MeshCraft | Voronoi Relief (native) — Wiring Guide

New GhPython component that generates a Voronoi cell relief using real Rhino
geometry (not a per-pixel distance-field sampler like the web app).

**File**: `components/voronoi_relief_native.py`

---

## Pipeline

```
[Voronoi Relief (native)]   ← new component (replaces DLL Loader for this preset)
   ├─ z_values   ─►  [MeshCraft | Shape]
   ├─ cols       ─►  [MeshCraft | Shape]
   ├─ rows       ─►  [MeshCraft | Shape]
   ├─ mesh_x     ─►  [MeshCraft | Shape]
   ├─ mesh_y     ─►  [MeshCraft | Shape]
   ├─ sites      ─►  (inspection / baking)
   └─ cells      ─►  (bake to Rhino for Brep edit / Aspire)

[MeshCraft | Shape]  →  [MeshCraft | Smooth]  →  [Point Mesh Surface]  →  STL
```

The downstream Shape component consumes the new z-values. The current builder
uses the Shape pins listed below; regenerate saved definitions after pin changes.

---

## Wire it up (matches the pattern of the other 4 components — paste, don't import)

1. Drop a fresh `GhPython` component on the canvas.
2. Rename inputs (right-click each → Rename) and set type hints:

   | Input             | Type hint | Access |
   |-------------------|-----------|--------|
   | `mesh_x`, `mesh_y` | float    | item   |
   | `resolution`, `relax_iter`, `seed` | int | item |
   | `cell_size`, `jitter`, `attractor_radius`, `density_strength`, `seam_sharpness`, `seam_depth` | float | item |
   | `base_amp`, `base_freq`, `wall_width`, `density_noise`, `density_noise_freq`, `pillow`, `pillow_coverage`, `depth_variation`, `junction_lift`, `crest_variation` | float | item |
   | `attractor_pt`    | Point3d   | item   |
   | `profile`, `polarity` | str   | item   |

3. Rename outputs to: `z_values, cols, rows, mesh_x, mesh_y, sites, cells`.
4. Paste the contents of `components/voronoi_relief_native.py` into the component.
5. Wire `z_values, cols, rows, mesh_x, mesh_y` into the matching inputs of
   `MeshCraft | Shape`. Skip the existing `Noise [DLL Loader]` for this preset
   (or branch with a Stream Filter so the same canvas serves both noise modes).

---

## Historical native study starting values

```
mesh_x = 24, mesh_y = 48          # historical native study, not current web preset dimensions
resolution = 128                   # 64×128 grid, ~8K pixels (128 along the longer axis)
cell_size = 5.0                    # historical native study scale
jitter = 0.6                       # V2: LIVE — randomizes local radius ±30% for size variety
relax_iter = 1                     # tightens cell shapes; bump to 2-4 for very regular cells
attractor_pt = (12, 0, 0)          # bottom-center of panel (dense zone at bottom)
attractor_radius = 20
density_strength = 0.5             # cells shrink ~50% near attractor
seed = 81105
profile = "cosine"                 # round-bottom bowls like the reference
polarity = "pockets"               # cells dip down (the reference look)
seam_sharpness = 0                 # 0 = pure profile; 1 = razor V-groove at ridges
seam_depth = 0.5                   # v18 wall extent — walls span half the inradius, floor the rest
base_amp = 0.7                     # v16 base wave — ridge tops undulate (0 = V1 flat look)
base_freq = 0.05                   # wave cycles per panel inch
wall_width = 0.08                  # native crest-band study setting
density_noise = 0.9                # giant-vs-small cell patches
density_noise_freq = 0.06          # patch scale (lower = larger patches)
```

On `MeshCraft | Shape`:

- `amplitude` = desired ridge-to-floor range (the Voronoi node already shaped
  the relief; Shape just rescales/positions).
- `peak_exp = valley_exp = 1.0`
- `invert = False`
- `valley_floor = 0`
- `offset` = wood-surface z (the ridge plane).

---

## Inputs reference

| Input             | Default          | Notes |
|-------------------|------------------|-------|
| `mesh_x, mesh_y`  | 24, 36           | Panel dimensions. |
| `resolution`      | 128              | Grid res along the longer axis. Shorter axis derived to keep square pixels. |
| `cell_size`       | 2.5              | Target avg cell radius; also normalizes profile depth. |
| `jitter`          | 0.85             | LIVE in V2: randomizes local Bridson radius ±30% (cell-size variety). |
| `relax_iter`      | 2                | Lloyd relaxation passes. 0 = wild, 4 = very regular. >6 can wash out attractor density. |
| `attractor_pt`    | None             | Optional Point3d density attractor. Unconnect to disable. |
| `attractor_radius`| 8.0              | Influence radius (panel units). |
| `density_strength`| 0.4              | 0..1 — how aggressively cells shrink near attractor. |
| `seed`            | 12345            | RNG seed. |
| `profile`         | `parabolic-bowl` | `parabolic-bowl` (default), `spherical-cap` (sharpest V), `cone` (sharp at center too), `cosine` (smoothest). |
| `polarity`        | `pockets`        | `pockets` (cells dip down — reference) or `domes` (cells bulge up). |
| `seam_sharpness`  | 0.0              | 0..1 extra V-groove sharpening near ridges. |
| `seam_depth`      | 0.5              | v18 wall extent — fraction of the per-cell inradius (past the crest plateau) the wall spans before the flat floor begins. 0.5 leaves ~25-35% of each cell as floor; higher values push the floor edge toward the cell center. |
| `base_amp`        | 0.0              | v16 base wave amplitude — cells are carved INTO this undulating surface. 0 reproduces V1's flat-base look. |
| `base_freq`       | 0.05             | Base wave spatial frequency (per panel unit). |
| `wall_width`      | 0.0              | v18 nominal crest plateau on the shared boundary (`crest_w = wall_width × cell_size / 2` before modulation and local clamps). Local inradius and wall-width caps can narrow or collapse it; this input does not guarantee a minimum physical ridge width. |
| `density_noise`   | 0.0              | 0..1.5 patchy cell-size noise (giant cells next to small ones). |
| `density_noise_freq` | 0.08          | Patch spatial frequency (lower = larger patches). |
| `pillow`          | 0.0              | 0..1 pillowed floors — past saturation the pocket floor rises into a soft central mound (double-curvature pockets). The mound's membrane is solved on a fixed physical lattice (0.2 in, about 10,000 nodes), so it does not change with `resolution`. With the DLL current, a pillowed 24 in panel at `resolution` 97 takes about 0.1 s in the component script and 0.2-0.35 s for a whole Grasshopper solve in Rhino 7, against 4-6 s on the Python pass (see Performance). |
| `pillow_coverage` | 0.6              | Fraction of cells that get pillows (seeded per-cell hash) — the reference mixes pillowed and plain pockets. |
| `depth_variation` | 0.0              | 0..1 per-cell depth tiers (deep/intermediate/shallow-suppressed) + asymmetric wall saturation per cell. High values merge shallow cells into calm surface masses. |
| `junction_lift`   | 0.0              | 0..1 crest lift toward three-way junctions (tense nodes/saddles; also widens the wall band there). |
| `crest_variation` | 0.0              | 0..1 ridge-local height noise — fragments the upper envelope into mesas and saddles without a macro wave. |

## Outputs reference

| Output     | Type             | Notes |
|------------|------------------|-------|
| `z_values` | `DataTree[float]`| Normalized [0, 1]. Plugs straight into Shape. |
| `cols`     | int              | Grid cols. |
| `rows`     | int              | Grid rows. |
| `mesh_x`   | float            | Passthrough. |
| `mesh_y`   | float            | Passthrough. |
| `sites`    | `list[Point3d]`  | Post-Lloyd site centers. Bake to inspect distribution. |
| `cells`    | `list[Curve]`    | Voronoi cell boundary curves. Bake for Brep edit / fillet / Aspire. EMPTY when the ghcomp.Voronoi call fails — the height field still generates via the Halton-centroid Lloyd fallback; an empty `cells` output is the signal to inspect the Voronoi node-in-code call on this machine. |

---

## Design choices worth flagging (V2)

1. **Site distribution is Bridson rejection, not jittered grid.** Produces
   tighter, more uniform-looking organic cells like the reference. `jitter`
   randomizes the local radius ±30% for additional size variety.

2. **Profile uses `t = (d2 − d1) / local_min_dist(px, py)`** clamped to
   [0, 1] — per-cell depth normalization. Dense patches (attractor or
   density noise) read proportionally shallower, matching the reference's
   size-to-depth coupling.

3. **ghcomp.Voronoi is called with keyword args and wrapped in try/except.**
   The GH Voronoi component's inputs are (Points, Radius, Boundary, Plane);
   V1's positional `ghcomp.Voronoi(pts, bnd_crv)` bound the boundary curve
   to Radius. If the call fails at runtime, Lloyd relaxation falls back to
   a Halton-sample centroid pass and `cells` outputs [] — the height field
   never depends on ghcomp.

---

## Performance

The height pass (inradius, every output node, the lattice membrane and renormalization) runs
in `MeshCraftRelief.VoronoiReliefHeights` from `MeshCraftNoise.dll` when that DLL is
current. Its source is `grasshopper/components/MeshCraftRelief.cs`. Site generation and
Lloyd relaxation (node-in-code Voronoi) stay in Python.

`scripts/rhino-native-relief-dll-parity.py` is the parity gate. It runs the component in
Rhino 7 twice per layout, once on the Python pass and once on the DLL, and requires identical
heights bit for bit. On 2026-11-14 (Rhino 7.38, M3) it passed on all seven layouts, 106,585
nodes. `grasshopper/rhino-native-relief-dll-parity.json` is that run's raw output, for the build
with md5 `e3d25730ed5f007ba33dd6043c08c6f9`, compiled from a scratch copy and deployed unchanged. It covered both
polarities, pillow on and off, four profiles, and cells deep enough that `v > 1`. Timings below are
the component script alone, as the gate executes it, without Grasshopper's solve overhead:

| layout | Python | DLL |
|---|---|---|
| pillow, walls, depth variation, crest, domes, 24 x 24 in, res 97 | 4.1 s | 0.09 s |
| same, pockets, res 256 | 14.3 s | 0.26 s |
| defaults, 24 x 36 in, res 128 | 3.7 s | 0.11 s |

`scripts/rhino-native-relief-component.py` tests the component as Grasshopper runs it. It builds a
GhPython component with the current source in a fresh document, solves four layouts and requires
`Message` `DLL`, no runtime errors, and heights identical bit for bit to the Python pass. It loads
nothing by path, so it checks the installed copy the component finds by name, and it fails unless
exactly one `MeshCraftNoise` assembly is loaded and its `Version` matches. Its timings are whole
Grasshopper solves (0.2-0.5 s per layout after the first, which takes about 1 s), so they run above the
script-only figures in the table. On 2026-11-16
(Rhino 7.38) it passed on all four layouts against the Libraries copy, md5
`e3d25730ed5f007ba33dd6043c08c6f9`; `grasshopper/rhino-native-relief-component.json` is the raw output.

The component's `Message` shows which pass ran: `DLL`, or `Python (...)` with the reason.
The Python pass runs in each of these cases:
- no CLR is present;
- `MeshCraftNoise.dll` cannot be found or fails to load;
- the DLL has no `MeshCraftRelief`;
- the DLL's `Version` differs from `RELIEF_DLL_VERSION`;
- the seed or coordinates are outside the range where the DLL's 64-bit arithmetic equals Python's;
- the DLL call throws or returns the wrong number of heights.

A stale DLL therefore never changes the output. Both version strings end in a hash of the
ported Python source and a hash of `MeshCraftRelief.cs`. `npm run test:native-relief-dll`
fails whenever either changes without them. After such a change:
1. Port it to the C#.
2. Rebuild.
3. Run the parity gate.
4. Put the new hash (printed by the test) in both strings.
5. Deploy.
6. With Rhino 7 closed, run the component test. It starts a fresh Rhino 7, which loads the new DLL.
7. In Rhino 9, run `scripts/rhino9-native-relief-gates.py` (both gates, Rhino stays open).

Build with the .NET SDK, `netstandard2.0`, from the project file beside the sources
(`sawyer-design/rhino-aspire-grasshopper/rhino/grasshopper/ghpy/scripts/MeshCraftNoise.csproj`, which
compiles `../MeshCraftNoise.cs` and this repo's `grasshopper/components/MeshCraftRelief.cs`):

```bash
cd /Users/sawyer/Code/sawyer-design/rhino-aspire-grasshopper/rhino/grasshopper/ghpy/scripts
~/.dotnet/dotnet build MeshCraftNoise.csproj -c Release
# -> /Users/sawyer/Code/sawyer-design/working-cache/meshcraft-dll-build/out/MeshCraftNoise.dll
```

Do not build it with Mono's `mcs`. On 2026-12-01 every `mcs` 6.14.1 build that included
`MeshCraftNoise.cs` failed to load in Rhino 9 with `0x8007000C`; the `netstandard2.0` build of the
same sources (sha256 `111f7ed5…`, deterministic) loads in Rhino 7.38 and Rhino 9.1. Keep the
assembly name `MeshCraftNoise`; the component loads it by that name.

Then run the gate on that build. Rhino 7 (no Rhino 7 open; a running Rhino 9 does not block it):

```bash
MESHCRAFT_DLL=/Users/sawyer/Code/sawyer-design/working-cache/meshcraft-dll-build/out/MeshCraftNoise.dll \
  ~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-run.sh \
  /Users/sawyer/Code/mesh-maker/scripts/rhino-native-relief-dll-parity.py /tmp/parity.json 900
```

Copy the result over all four installed copies: `rhino/grasshopper/`, `rhino/grasshopper/ghpy/`,
and the Grasshopper `Libraries` folder of Rhino 7 and of Rhino 9
(`~/Library/Application Support/McNeel/Rhinoceros/{7.0,9.0}/Plug-ins/Grasshopper (b45a29b1-…)/Libraries/`).
Move the replaced DLLs to the Trash, never delete them. A running Rhino keeps the DLL it loaded, so restart any open session. Run the component test
with Rhino 7 closed:

```bash
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-run.sh \
  /Users/sawyer/Code/mesh-maker/scripts/rhino-native-relief-component.py /tmp/component.json 500
```

**Rhino 9.** Run both gates inside the open Rhino 9, after deploying, with
`scripts/rhino9-native-relief-gates.py`; it never quits Rhino 9:

```bash
~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-run.sh --rhino 9 \
  /Users/sawyer/Code/mesh-maker/scripts/rhino9-native-relief-gates.py /tmp/rhino9-gates.json 900
```

On 2026-12-01 (Rhino 9.1.26315.13002, build `111f7ed5…`) the parity gate passed on all seven layouts,
106,585 nodes, and the component test passed on all four layouts against the 9.0 Libraries copy.
Rhino 7.38 passed both on the same bytes. The heights are bit-identical to the Python pass within each
host but not across hosts: on the defaults preset 10,567 of 10,880 nodes differ between Rhino 7 and
Rhino 9 by at most 1.67e-14 of the normalized depth, with identical bounds, grid and node count.
Receipts: `/Users/sawyer/Code/sawyer-design/working-cache/rhino-9-implementation-261201/`
(`r7-parity.json`, `r9-parity.json`, `b1-r7-component.json`, `b1-r9-component.json`,
`b1-z-rhino7.json`, `b1-z-rhino9.json`).

---

## Test plan once wired

- [ ] Unconnect `attractor_pt` → uniform cells of size ≈ `cell_size`.
- [ ] `base_amp = 0.7` → ridge tops visibly undulate; `base_amp = 0` → V1 flat-base look.
- [ ] `wall_width = 0.08` → inspect crest plateaus and local narrowing/collapse at shared boundaries; the nominal input alone does not certify their physical width.
- [ ] `seam_depth = 0.5` → connected tessellation: walls span boundary→floor with flat inset-polygon floors (~25-35% of each cell); `seam_depth = 1.0` → floors shrink to points (pure bowls).
- [ ] `density_noise = 0.9` → giant cells next to small-cell patches.
- [ ] `pillow = 0.55` → some pocket floors rise into central mounds (double curvature); `pillow_coverage` varies how many (web presets ship `pillow = 0` — the reference reads flat-floored).
- [ ] `cells` output NON-EMPTY → keyword Voronoi call works on this machine (empty ⇒ fallback ran; height field still valid — inspect the ghcomp call).
- [ ] Connect attractor near top of panel → cells visibly smaller/denser near
      attractor, larger toward bottom.
- [ ] Toggle `polarity`: `pockets` carves down, `domes` bulges up.
- [ ] Bake `cells` output → confirm you get real curves editable in Rhino.
- [ ] Confirm `Point Mesh Surface` exports a watertight mesh.
- [ ] Run the STL through Aspire and confirm toolpath generation succeeds.

---

## Reference

Built to match the carved-wood panel reference (Voronoi tessellation with
domed/bowl cell floors and sharp V-grooves between cells). The artist
confirmed his pieces are built in Rhino + Grasshopper with attractor-driven
density and per-cell depth control — which is exactly the architecture this
component implements.
