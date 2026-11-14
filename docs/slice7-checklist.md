# Generator cleanup checkpoints

Start: 318526e. Rollback uses a reviewed revert, preserving other work.

- [x] Isolate the worktree and read generator, preset and request boundaries.
- [x] Repair seed permutations, Wavelet mapping and OpenSimplex kernel in TS and Python.
- [x] Capture production-resolution migration fixtures after seed repair.
- [x] Remove redundant classes and shape fields, preserving fixture surfaces.
- [x] Add complete cellular distance search and serialized fields.
- [ ] Add browser controls after Slice 6 integration.
- [ ] Integrate the reviewed Slice 6 UI checkpoint.
- [ ] Run finite local gates and normal commit hook.

Kernel checkpoint: 3659938, captured before class substitution and curve folding.
The worktree initially lacked generated Husky hooks. `npm run prepare` installed them;
the followup checkpoint runs the normal hook. The seed/kernel fixture source is
`318526e` plus Fisher-Yates Simplex, Wavelet8 and the radius-squared 0.5 OpenSimplex kernel.
The gzip files contain complete row-major little-endian Float64 heights at resolution 400.
Hashes in the manifest verify decompressed bytes. Shape migration must compare those
heights, excluding the cellular fields whose site placement intentionally changes.

- [ ] Root performs native Rhino regeneration, independent review and publication.

The native Shape component retains signed amplitude: z equals shaped noise times
amplitude plus offset. The web normalizes the shaped grid into a stock-relative cut.
Removing Contrast removes its common positive raw scale in native Shape; native
signed values are not a web stock/backing certificate.

Current gate issue: the repaired seed 13 has four strict local minima in the old
starburst study, below the existing five-minimum assertion. Crossings, coverage and
slope checks passed. No threshold or seed has been substituted.
Seed-repair review finding: the starburst minimum-count gate required at least five
sharp dips, each more than 0.03 below its cardinal-neighbor mean. Seed 13 now has
276 strict cardinal basins and four sharp dips. The gate now independently requires
at least five basins and retains the exact sharp-dip ceiling of 1200. Flat and dense
checkerboard negative controls fail those respective predicates; smooth bowls pass
without requiring sharp dips. Coverage, crossing and slope gates are unchanged.
The repaired seed intentionally changes relief warp and texture. No seed was tuned.

Fixture capture at 3659938 uses `buildNoiseSurface(noiseSurfaceParams({...DEFAULTS,
...presetState(name), seed: 0, resolution: 400}))` for every scalar preset. The
manifest records all request fields, dimensions and decompressed byte hashes.
