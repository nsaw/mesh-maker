# Slice 3e: relief cell measurements

This prerequisite follows Slice 7b. It fixes output-resolution-dependent cell
measurements, rather than changing the membrane iteration count. The kernel and
cleanup checkpoints remain frozen in their original worktrees.

The failing Pockets seed-5 point is (23.52, 4.44) on a 24-inch square. Its owner
and boundary distance agree at 201 and 401 resolution. Output-grid Pass 1 changes
the measured inradius, wall width and gutter membership, enabling a cushion only
on the coarse grid. Fixed 80, 320 and 1280 sweeps retain that mismatch. Evidence
commands and logs are under `/tmp/meshcraft-pockets-*`.

Structural rule: generation and Lloyd placement retain their existing inputs.
Per-cell mean F1, maximum boundary distance and derived radius/slope/size fields
come from a physical measurement quadrature independent of output resolution.
The pitch is one quarter of the existing 0.3-inch minimum wall span, so that
feature has four measurement intervals. An explicit sample cap bounds large or
extreme-aspect panels. This is a finite geometry estimate, not an exact inradius
or an all-layout convergence guarantee.

Every retained site also has an indexed center query. This supplies an interior
inradius lower bound even for a cell missed by the panel quadrature. A missed
cell's mean-radius fallback is the analytic mean radius of its contained disk,
not the nominal cell-size slider. Coincident IDs retain their identities and
hashes while sharing their lower-ID owner's geometric measurements.

The separate native relief algorithm already derives its radii from site
neighbors independently of output resolution. Its membrane has the same fixed
sweep count, but the controls show that increasing that count does not repair
this bug. No native alternative arithmetic changes belong to this correction.

- [x] Implement physical quadrature and retained-site anchors in TS and Python.
- [x] Keep canonical and builder literals identical; advance incompatible URL state.
- [x] Verify independent all-site measurement and contained-disk oracles.
- [x] Preserve failing old-resolution and sweep-count controls.
- [ ] Run retained coincidence, depth/backing, basin, junction and slope gates.
- [ ] Freeze normal-hook source before independent extraction capture.
- [ ] Record scope, finite gates, render comparisons and pending native/review work.

`npm run test:relief-measurement` compares the complete sparse-index measurement
against independent all-site ranking, relative bisector planes and arithmetic
on square, rotated/anisometric, portrait, narrow and capped large panels. It
checks exact output-resolution independence, retained coincident IDs and the
contained-disk fallback for sub-pitch cells. Canonical Python measurements are
executed against that same independent oracle.

`npm run test:relief-measurement-mutants` restores output-grid quadrature in an
owned copy. The corrected source reports mean 0.0013829871512239366 and maximum
0.015417299434196452 inches for the reported production case. The old-grid
control fails the unchanged 3% maximum bound at 80 and 1280 sweeps, with maxima
0.042938316430797374 and 0.042938179175027735 inches. More iterations are therefore
a rejected control, not the production correction. The accepted source keeps 80.

`npm run test:gh-parity`, `npm run lint` and `npm run typecheck:cli` pass. Normal
hooks and immutable broader gates still need their receipts. Incompatible URL
payloads advance to 23 because relief geometry now follows fixed physical
measurements. The seed kernel and its descriptor do not change.

Initial source checkpoint `78548fb` was created before the new worktree's Husky
bootstrap existed. The exact committed range was subsequently scanned with the
same hook body, changing only its file enumeration from staged paths to
`git diff HEAD^ HEAD --name-only --diff-filter=ACM`; committed/index bytes were
identical. Lint, app types and the complete secret scan exited 0. Husky is now
bootstrapped; the followup commit runs its normal hook. CLI typechecking also
passed. Logs: `/tmp/meshcraft-3e-checkpoint-hook.log` and
`/tmp/meshcraft-3e-source-hook.log`.

The production Metal/4x bounded preview probe retains the initial GPU parity,
full-frame completion, sustained-preview and 400 ms preview assertions from
`scripts/test-noise-browser.mjs`, stopping before its export cases. Its receipt
is `/tmp/meshcraft-3e-preview/preview-receipt.json`. This is a bounded probe, not
a completed full browser gate. Root's retained prior observations were 62 ms
full-frame completion and approximately 180 ms previews; neither observation
changes the acceptance thresholds. The earlier 200 ms instruction was corrected
to the existing 400 ms gate.
