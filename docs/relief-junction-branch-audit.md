# Relief junction branch audit

The a985181 cold probe found a persistent crown jump at the actual triple
(0.39537742389626745, 0.4955797323410449). The owner-specific radius clipped
one crest to zero while another retained a positive crest. The binary crown
activation then preserved unequal height limits. Blending depth multipliers alone
was insufficient.

The shared mechanism now carries static depth, slope budget, geometry radius and
seam scale through the same normalized compact support. Radius also has symmetric
pair support at ordinary shared edges. The crown's amplitude grows continuously
from zero to full strength over the physical minimum crown span. This changes the
crown amplitude of narrow bands; it does not preserve the former relief shape.

| Owner-dependent input or branch | Limit and treatment |
|---|---|
| Nearest owner, competitors and bisector denominator floor | The boundary distance tends to zero from every incident owner. Missing competitors use the panel-diagonal cap. No new nearest-rank support is used for nonvanishing junction fields. |
| Pass-1 mean radius and unsampled-cell spacing fallback | These remain per-site estimates used in static depth. The depth and slope multipliers are blended before height composition. |
| Pass-1 maximum bisector radius, minimum 0.01 | The clamped radii now share pair support and complete junction support before geometric clipping. The owner radius still determines the interior-to-boundary blend, whose owner contribution tends to one half at an edge. |
| Per-cell depth tier and slope-budget minimum/saturation | Precomputed unchanged, then shared before multiplication. The slope budget still uses the original per-cell estimate. |
| Ordered edge-side hash and per-cell seam hash | Edge-side approaches the continuous wall field; seam scale uses the same compact support. Wall width and profile-family interpolation therefore have shared junction inputs. |
| Wall noise, junction width flare, density-gradient and radial width modifiers | Spatial fields and global controls. Their clamps apply after shared inputs; all incident owners evaluate the same junction limit. |
| Crest minimum/maximum, remaining-radius clipping | Clip the shared effective radius, retaining the 0.6-radius ceiling and resolvable wall remainder. Diagnostics inspect this actual final clipped width, including true zero-width collapse. |
| Minimum wall span and remaining-radius minimum | Continuous max operations on shared junction inputs. The 0.3-inch wall floor remains. |
| Bowl zero clamp, floor saturation/fillet and profile family | Continuous functions of boundary distance and shared geometry. Every profile has bowl height zero at a noninverted junction. Seam sharpness remains a continuous mixture. |
| Dissolution | Its junction gate reaches zero before the junction limit. Shared crest strength controls the remainder. |
| Cushion activation, size/coverage thresholds, site field and membrane normalization | Cushion pixels require bowl ratio above 1.25. The junction ratio tends to zero, leaving a neighborhood without cushion contribution. Per-cell fields and normalization remain interior-only. |
| Tilt direction/radius/clamp and bowl-positive branch | The owner-dependent tilt is multiplied by the boundary-vanishing owner fade. The positive-bowl branch therefore has matching zero tilt limits. |
| Inversion, crest noise and junction lift | Inversion is a global control. Crest/lift use shared slope, shared bowl limit and continuous spatial fields. |
| Crown activation, minimum span and amplitude | Global wall enable remains. No owner-width activation predicate remains. Smooth amplitude is zero at collapsed width; crown distance falloff is zero at its support boundary. Both use shared radius-derived width. |
| Stock-plane cap, void gate, final output clamp | Continuous scalar functions after composition. The nonfinite fallback remains an exceptional numeric guard, not a continuity repair. |

The TypeScript and canonical Python implement these same stages. The builder
literal mirrors canonical Python. The native geometry alternative has a distinct
algorithm and is not claimed to share this sampler's geometry.

`cli/relief-junction.spec.ts` retains the original triple, four-cell, domed and
outer-membership thresholds. It adds the reported mixed-band triple across all
profiles, sharp seams, domes, lift, depth/crest variation, cushions and disabled
walls, plus crown-amplitude limits at collapse and the former activation threshold.
The mutation gate separately restores owner-only radius and the binary crown
amplitude. Existing static, slope and shared-field negative controls remain.

Native runtime and browser acceptance remain root-owned gates.
