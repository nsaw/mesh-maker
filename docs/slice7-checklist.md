# Generator cleanup checkpoints

Start: 318526e. Rollback uses a reviewed revert, preserving other work.

- [x] Isolate the worktree and read generator, preset and request boundaries.
- [x] Repair seed permutations, Wavelet mapping and OpenSimplex kernel in TS and Python.
- [x] Capture production-resolution migration fixtures after seed repair.
- [ ] Remove redundant classes and shape fields, preserving fixture surfaces.
- [ ] Add complete cellular distance search and controls.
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
