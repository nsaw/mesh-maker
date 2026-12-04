# CLAUDE.md - mesh-maker (MESHCRAFT)

Project-local instructions for the Claude surface. Authoritative for this repo.
`~/Code/CLAUDE.md` is the workspace umbrella and routes here; it does not override this file.

## What this is

MESHCRAFT: a browser-based 3D mesh generator and ShopBot SBP toolpath compiler for CNC
machining on the ShopBot Desktop MAX ATC. Vite + TypeScript ES modules, `"type": "module"`,
package name `meshcraft`. A shared SBP pipeline under `src/sbp/` is used by both the web app
and the Node CLI and must stay free of Node-only imports.

- Live: `meshcraft.sawyerdesign.io` (Cloudflare Pages project `meshcraft`)
- Repo: `github.com/nsaw/mesh-maker`

## Architecture: read AGENTS.md, do not duplicate it

For project artwork/Blender studies and animations, also follow AGENTS.md's **Project artwork, Blender studies and handoff files** section. Do not create durable scenes, bakes, renders or animation assets under `.claude/` or `.codex/`. Use the art project's working/revision folders and mapped Dropbox/media locations; keep reusable MeshCraft code and intentional software fixtures in this repo. The full cross-project convention is `../sawyer-design/sd-studio/Reference/SD-Studio rules.md`.

The file-by-file map, the key design decisions, and the external-resource table live in
`AGENTS.md` at the repo root. That is the single copy on purpose. Read it before touching
`src/` or `cli/`.

The tree includes the reusable Grasshopper source and documentation-image roles.
`CONTEXT/`, `sourceTruth/`, `assets/` and `scripts/` also exist. `verification/` is local
and gitignored. Keep the architecture map current when a slice adds modules.

## Commands

From `package.json`. Do not invent scripts that are not in this list.

```bash
npm run dev              # Vite dev server, http://localhost:5173
npm run build            # tsc && vite build -> dist/
npm run preview          # preview the production build
npm run typecheck        # tsc --noEmit (web surface)
npm run typecheck:cli    # tsc -p tsconfig.cli.json --noEmit (CLI surface)
npm run lint             # eslint src/ cli/
npm run lint:fix
npm run test:relief      # tsx cli/voronoi-relief.spec.ts
npm run test:gh-parity   # tsx cli/grasshopper-parity.spec.ts
npm run test:presets     # geometry, then each full default SBP export in a fresh process
npm run test:presets:geometry  # preset ownership, ordering and production geometry
npm run test:presets:export -- <preset>  # one full default SBP export
npm run test:sbp-writer  # byte contract for SBP formatting and retract commands
npm run test:ui-values  # Playwright against dist: exact ranges, resets, counts and source ownership
npm run test:ui-interruptions  # Playwright against dist: sponsors, pane state and resets
npm run test:drape       # tsx cli/drape.spec.ts (Drape tab, ~20 s)
npm run test:drape-parity   # tsx cli/drape-parity.spec.ts (web drapes vs the Blender silk and gathered runs, ~2.5 min)
npm run test:depthmap       # tsx cli/depthmap.spec.ts (luma sampling, orientation, cutoff, share links)
npm run drape-run -- <figure.mcfig> --out <dir> [--preset silk|gathered] [--tilt 25] [--turn 0] [--lean 0] [--scale 100] [--param key=value]   # one web drape in Node
npm run test:cut         # tsx cli/sbp-cut.spec.ts (compensation oracles + SBP cut replay, ~7 min)
npm run test:relief-master  # tsx cli/relief-master.spec.ts (.mcrelief contract, export fidelity)
npm run relief-roundtrip -- <master.mcrelief> --out <dir> [--crop ...] [--sbp] [--replay f.sbp] [--sim-factor N] [--offset x,y] [--face ...]
npm run stl-to-sbp -- <input.stl> [--dry-run]
npm run deploy           # build, then wrangler pages deploy (needs CF env vars)
```

`src/sidebar-state.ts` keeps pane scroll/focus and stable section open state outside generation
settings. Remember focus within pane content before header navigation, restore it on Back, and initialize unseen mobile sections closed without erasing other modes' choices. Numeric URL keys accept only actual finite JSON numbers, never coercible strings or other JSON types. Rebuild only the controls pane so the active Sponsors pane remains intact. Programmatic
control updates use `configureRange`/`syncRange` and input handlers read `readRangeValue` in
`src/slider-utils.ts`. That shared path owns
native precision, labels, bounds, defaults and Reset visibility. Preserve the nominal keyboard step
when native `step=any` is needed to retain exact values. The exact model value and label remain
independent of the native thumb string, which Chromium can serialize with fewer IEEE-754 digits. `controlIsReadOnly` in state.ts distinguishes locked imported DEPTH MAP sources from editable live Drape remaps. Use it in construction and guards. Read-only imported-source controls include
the actual source in their presentation bounds, remain disabled and expose no reset/edit action.
Do not add per-mode precision exceptions. SBP reset targets come from initial settings,
stock-derived clearances or the selected material profile, never from the current edited values.
Safe/Home Z ranges share continuous gap bounds with their input handlers. Only derived endpoints within IEEE slack of a short decimal lose arithmetic noise; entered values keep their digits. A constrained reset takes the nearest
legal value within that range and preserves the other clearance. Stock changes validate the model Home against the same gap before synchronizing either range; use the stock-derived Home target only when needed. Reset visibility compares exact canonical model values, not an epsilon. Drape dimension/stock aliases show exact carve request fields while completed master dimensions remain export-authoritative. Dimension labels must wrap their
value/reset targets within the sidebar; test pointer hits before actions that might auto-scroll.

`typecheck` and `typecheck:cli` are separate configs covering different surfaces. Running one
does not clear the other. Check both before claiming the repo is green.

## Gates

A husky `pre-commit` hook runs `npm run lint` then `npm run typecheck`, then scans staged
content for secrets (cloud keys, platform tokens, database URLs, private keys, JWTs, bearer
and basic auth headers). It blocks the commit on any hit. Exact review-head markers in
`.cursor-cache/summaries/prN-roundN-hash.md` are excluded only when their hash resolves
to a local Git commit; every other line remains scanned. The original files are unchanged.

Two consequences worth knowing before you commit:

- A lint or type error anywhere in `src/` or `cli/` blocks a commit that touches only docs
  or skills. Fix the real error. Do not reach for `--no-verify` to get an unrelated commit
  through.
- The scanner is regex-based and can false-positive, for example on a 37-character hex
  string or on `token:` followed by a quoted literal. If you are certain it is a false
  positive, say so explicitly and get Nick's sign-off before using `--no-verify`.

## The Grasshopper parity invariant

`grasshopper/builder/meshcraft_builder.py` embeds `NOISE_SCRIPT`, `PRESETS_SCRIPT`, `SHAPE_SCRIPT` and `SMOOTH_SCRIPT` as
triple-quoted Python literals. Those are hand-maintained mirrors of the canonical standalone
components in `grasshopper/components/`. `npm run test:gh-parity` extracts the embedded
literals and asserts they share an identical algorithmic core with the standalone files,
after right-trimming lines and dropping blank lines. Headers and comments remain part of the comparison.

Per the spec's own header comment, drift between those two paths has already caused round-2
through round-5 review findings. **Any change to a noise generator or to a preset has three
landing sites, not one:** the TypeScript in `src/noise/`, the standalone component in
`grasshopper/components/`, and the embedded literal in the builder. Adding a preset to
`src/noise/presets.ts` alone will pass typecheck, pass lint, ship to the web app, and be
silently absent from Grasshopper. Run `npm run test:gh-parity` after any such change. The suite also compares TypeScript preset values with the Python dictionary, excluding web-only stock thickness.

Native `.gh` artifacts live outside this repository at
`/Users/sawyer/Code/sawyer-design/rhino-aspire-grasshopper/rhino/grasshopper/meshcraft-repo/`.
The Python components, builder and parity test remain here. Regenerate with the current
builder into `meshcraft_builder.gh` in that folder after input changes, then open the saved
definition in Rhino 9 and confirm one preset generates.
All MeshCraft definitions in that folder were reopened and solved in Rhino 9.1 on 2026-12-01; see
`~/.claude/skills/rhino-grasshopper-ghpython/references/grasshopper-definition-compatibility.md`. Passing text/value parity does not
clear that runtime gate. The move preserves historical bytes and does not certify that the
old artifacts embed the latest source. Keep the DLL branch separate.

The builder uses `smooth_radius_in` for physical smoothing and supplies
`relief_cut_depth_in` from the requested amplitude for relief slope calculations.

## Correctness rules specific to this tool

- `@huggingface/transformers` is pinned to exactly `4.2.0`. 4.3.0 ships an onnxruntime wasm of
  26,861,777 bytes, over Cloudflare Pages' 25 MiB per-file limit, so every deploy would fail.
  `npm run build` runs `scripts/check-asset-size.mjs` afterwards and fails on any file over the
  limit. Before moving the pin, build and read that check's output. The `sharp` and `adm-zip`
  overrides cover transformers' Node-only dependencies, which this browser app never bundles.

Restated from `AGENTS.md` because they are enforcement rules, not description. Output here
drives a physical machine, so these are not style preferences.

- No `console.log`. This is a production tool, not a debug environment.
- No TODO or FIXME in production paths.
- No `innerHTML` for user-influenced content. Values like `STATE.depthMapName` are rendered
  via DOM node creation, `appendChild` and `textContent`.
- Every `URL.createObjectURL()` needs a matching `URL.revokeObjectURL()` on both the success
  and the error path.
- No degenerate triangles in exports. Enforce the 0.01 inch minimum material thickness when
  watertight is on.
- ShopBot Desktop MAX ATC travel is hardcoded: 36 x 24 inch bed, 6 inch Z. Stock thickness
  and carving depth below stock top are each capped at 2.6 in. Drape remapping leaves at least
  1/16 in backing; imported relief masters retain their declared nonnegative backing. Do not
  raise machine limits without checking the machine.
- Grid row `j` is world `Y = j / (rows - 1) * meshY` in every export (STL/OBJ/3DM vertices, SBP
  toolpaths), and Y grows away from the machine front. Depth-map sampling therefore puts the
  image's bottom row at `j = 0` (`sampleLumaGrid` in `src/geometry.ts`), and the heightmap PNG
  export writes rows top-down. Before 2026-10-19 the image's top row went to `Y = 0`, which
  carved a mirror image. `npm run test:depthmap` T13b guards it.

`src/sbp/` is shared by the browser worker and the Node CLI. Keep it dependency-free of Node
built-ins or it breaks the web path at runtime rather than at build time.

## Verification

`AGENTS.md` carries the full manual checklist. The parts that are automatable and should run
before you claim a change is good:

```bash
npm run lint && npm run typecheck && npm run typecheck:cli
npm run test:relief
npm run test:gh-parity
npm run test:presets
npm run test:depthmap
npm run test:drape
npm run test:drape-parity
npm run test:sbp-writer
npm run test:cut
npm run test:relief-master
npm run stl-to-sbp -- <input.stl> --dry-run
```

`.github/workflows/ci.yml` runs the drape Python tests
(`python3 -m unittest discover -s scripts/drape -p 'test_*.py'`), the review-provenance
filter tests (`python3 scripts/test-review-provenance.py`), lint, both typechecks,
`test:relief`, `test:presets:geometry`,
`test:gh-parity`, `test:depthmap`, `test:drape`, `test:drape-parity`, `test:sbp-writer`,
`test:cut`, `test:relief-master`, the build, `test:ui-values` and `test:ui-interruptions` on every pull request. The UI
gate installs Chromium and exercises the built application, including the old sponsor timer windows.
Full default preset exports run in a separate per-preset matrix. The matrix skips
`organic-swirl`. Run its full export locally with `npm run test:presets:export -- organic-swirl`.
Both `checks` and `Preset full export gate` must pass before merge.
`test:drape-parity` runs two full cloth simulations of the bundled bust against the Blender references
(`cli/fixtures/drape-silk-tilt25`, `cli/fixtures/drape-silk-gathered`); after any change under `src/drape-sim/`, paste its numbers in the PR.
The references come from Blender (`scripts/drape/workflow.py`) and are never regenerated from the web solver.

The UI gate covers sidebar rebuilds, sponsor navigation, reset buttons, mouse/touch camera
synchronization and Fit. Other visual and interaction items, including view modes, responsive
layout, URL round-trip and depth-map upload, still require browser verification. If a change touches them, verify
in a browser and say that you did. A passing gate suite is not evidence the render is right:
the voronoi-relief work in May 2026 passed all 22 assertions while being a visible regression.

## Git

- Branch from `main`. Do not commit directly to `main`: CI deploys `dist/` to Cloudflare Pages
  on every push to `main` that touches site files, so a direct push is a production deploy.
  `deploy.yml` `paths-ignore` skips pushes that only touch `.claude/**`, `.agents/**`, `.codex/**`,
  `CONTEXT/**`, `docs/**`, `README.md` or `AGENTS.md`; no deploy run for those is expected.
- A green local build is not a deploy: check the run with
  `gh run list --workflow=deploy.yml --limit 5`.
- Preview a branch on the real CDN without touching production:
  `npm run build && npx wrangler@4 pages deploy dist --project-name=meshcraft --branch=<branch>`
  (credentials from `~/.zshenv`). Wrangler prints the preview URL.
- Review the diff on both surfaces before committing: the browser path and the SBP/CLI path.
- Never commit `.env`, screenshots, or temp files. `verification/` is gitignored and local only;
  it holds intentional screenshots on this machine.

## Skills

Seven skills are mirrored across `.claude/skills/` and `.agents/skills/`: `frontend-design`,
`plan`, `pr-review`, `rhino-grasshopper-ghpython`, `shopbot-aspire`, `triage-pr-comments`,
`voice-system`. Keep each `.agents` copy byte-identical to its `.claude` copy. `sync-skills`
keeps them in step except `frontend-design` and `triage-pr-comments`, which carry a
`.skill-sync-ignore` pin because they are customized for this repo; mirror those two by hand.
Each name also exists in `~/.claude/skills/`, and in Claude Code the personal copy shadows the
project copy, so `Skill` loads the user-level one. Reach a project copy with `Read` by its path.

- `rhino-grasshopper-ghpython` for anything under `grasshopper/`, GhPython, RhinoCommon,
  `.gh` or `.3dm`. Mandatory there. IronPython 2.7 constraints apply, not Python 3.
- `shopbot-aspire` for toolpaths, feeds and speeds, bit selection, OpenSBP, `.sbp` output,
  and anything about the physical machine.
- `frontend-design` for the browser UI. The MESHCRAFT 3000 tokens and conventions are in
  `.claude/skills/frontend-design/SKILL.md`; read that file, since the `frontend-design` skill
  name resolves to the user-level judgment layer.
- `pr-review` and `triage-pr-comments` for review work. All seven skills are tracked:
  `.gitignore`'s `!.*/skills/**` re-includes every skill file on every surface.
- `voice-system` for any user-facing copy, including sponsor-facing and README text.
- In Codex, invoke `$source-command-3-plan` for the 3-plan workflow. The alias uses the
  tracked plan skill with Codex's decision and approval controls.

## Surfaces and .gitignore

`.gitignore` excludes `.claude/`, `.codex/` and `.agents/` wholesale, then walks back down to
re-include the skill trees, this file, and `.claude/commands/3-plan.md` with its sync pin
`.claude/commands/.skill-sync-ignore-3-plan.md`. The command's body is a copy of the `plan`
skill; edit both together. A bare negation cannot re-include a path whose
parent is still excluded, because git will not descend into an excluded directory. That is
why the rules are written as a descent (`!.claude/`, `.claude/*`, `!.claude/skills/`, and so
on) rather than a single pattern. Preserve that shape when editing.

`.claude/settings.local.json`, `.claude/projects/` and `.claude/launch.json` stay local-only
and are correctly ignored.

## Secrets

Follow the user-level rule in `~/.claude/CLAUDE.md`. Project-local secrets are in
`/Users/sawyer/Code/mesh-maker/.env`, gitignored. Read them directly with

```bash
VAR=$(grep '^KEY_NAME=' /Users/sawyer/Code/mesh-maker/.env | tail -1 | cut -d= -f2-)
```

Never echo a value back. `npm run deploy` requires `CLOUDFLARE_API_TOKEN` and
`CLOUDFLARE_ACCOUNT_ID` in the environment and fails fast if either is missing.

Count semantics are explicit in `src/numeric-domain.ts`, independent of nominal range increments.
`configureRange`/`syncRange`/`readRangeValue` and URL imports share its normalization.
Integer counts floor; cloth quads use nearest-even as required by the solver. Dimensions,
angles and displayed SBP fields remain continuous even when their keyboard step is whole.
