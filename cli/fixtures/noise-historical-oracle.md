# Historical noise coordinates

`noise-surface-baseline.f64.gz` contains the original inline sampler's row-major
Float64 heights, little endian, in `noise-surface-baseline.json` order. Every
segment must match the existing fixture SHA-256. The JSON hashes are unchanged.
The reader also checks every dimension and rejects missing or trailing bytes.

The source is commit `859c97ea`, before extraction to `src/noise/surface.ts`.
`noise-historical-sampler.ts` preserves that commit's `surfaceFloor`,
`sampleNoiseGrid`, and `generateNoiseMesh` arithmetic. Imports point to their
original dependencies. Its only behavioral adaptation returns the grid and
metadata instead of publishing STATE or recording elapsed time and failure text.
It does not import the extracted sampler. It reads the same STATE request as the
original. This reference tests extraction, not the shared generator algorithms.

The raw capture uses macOS arm64 Node 24.22.1. Its SHA-256, grouped for readability,
is `642d4a9c-5d4f1ce7-c4c5cccf-971a135f-c74492a1-1262414f-6baf5d6b-84608f94`.
`node .../tsx/dist/cli.mjs cli/noise-historical-oracle.spec.ts` on Node 22.23.4
and Node 24.22.1 checks all 35 original fixtures against this packet. Independent
archives of commit 859c97ea and signed PR66 a7842f84 gave identical coordinate
arrays within each runtime. All Node 24 capture hashes match the original JSON.

Node 22 and Node 24 differ in Math.pow. For example,
`Math.pow(0.2350491669929512, 0.7)` returns `0.3629201665252073` on Node 22.23.4
and `0.36292016652520737` on Node 24.22.1. This changes the organic-terrain hash
without changing the extraction. Tracing its pow/sin/cos/exp/sqrt/hypot calls
finds the first difference at that pow invocation. Replaying the Node 24
transcendental results on Node 22 reproduces the original fixture hash exactly.

The recorded-coordinate assertion requires both at most 64 ULP and at most
2^-50 inches at every coordinate. Those are the maximum observed final-grid
ULP distance and absolute difference between these two runtimes. This bound
alone does not prove extraction fidelity. The worker test additionally compares
the extracted result with the historical inline sampler by exact array equality
on the executing runtime. Its existing direct-adapter equality and worker
lifetime checks remain separate. Unsupported runtime variation fails explicitly.

The standalone suite checks a one-millionth-inch mutation in each fixture,
65 ULP, the absolute bound, missing dimensions and nonfinite values. The worker
test's exact historical equality also rejects changes inside the ULP allowance.
Do not regenerate this packet from the extracted sampler to update a failed test.
