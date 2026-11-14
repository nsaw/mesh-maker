/** Historical inline sampler from 859c97ea. Keep its arithmetic independent of surface.ts. */
import { MAX_CUT_DEPTH_IN } from '../src/sbp/types';
import { STATE } from '../src/state';
import { createNoiseGen, SimplexNoiseGen } from '../src/noise/generators';
import { sampleReliefParamsFromState } from '../src/noise/voronoi-relief';
import type { VoronoiReliefGen } from '../src/noise/voronoi-relief';
import type { FBMGenerator, NoiseConfig, NoiseGridParams, ReliefCrestClipStatus } from '../src/types';
import { MIN_WATERTIGHT_THICKNESS, gridMinMax, gaussianSmooth } from '../src/geometry';

function surfaceFloor(): number {
  return Math.max(STATE.watertight ? MIN_WATERTIGHT_THICKNESS : 0, STATE.baseThickness - MAX_CUT_DEPTH_IN);
}

/** Sample a raw noise grid with domain warping + FBM + post-processing.
 *  Returns values in noise-native range (no CNC normalization, no smoothing). */
function sampleNoiseGrid(p: NoiseGridParams, metadata: { truncatedFrom: number; crestClipStatus: ReliefCrestClipStatus }): number[][] {
  const { cols, rows, meshX, meshY, frequency, noiseExp, peakExp, valleyExp,
          valleyFloor, contrast, sharpness, octaves, persistence, lacunarity,
          distortion, warpFreq, warpCurl, gen, warpGen } = p;

  // Grid-aware generators bypass the per-pixel loop. Domain-warp + discrete cells produces
  // visible tearing, so we skip the warp here and let the relief sampler handle anisotropy.
  if (gen.kind === 'voronoi-relief') {
    const reliefParams = sampleReliefParamsFromState(cols, rows, meshX, meshY, STATE.seed, STATE);
    const result = (gen as VoronoiReliefGen).sampleGridResult(reliefParams);
    metadata.truncatedFrom = result.truncatedFrom;
    metadata.crestClipStatus = result.crestClipStatus;
    return result.grid;
  }

  const grid: number[][] = [];
  for (let j = 0; j < rows; j++) {
    grid[j] = [];
    for (let i = 0; i < cols; i++) {
      const u = i / (cols - 1), v = j / (rows - 1);
      let x = u * meshX, y = v * meshY;

      // Domain warp with convergent/curl blend.
      // Convergent warp (curl=0) displaces toward noise extrema -- organic but creates
      // donut-shaped folds at high amplitudes. Curl warp (curl=1) rotates the gradient
      // 90 degrees producing divergence-free flow -- no folds, no donuts.
      // Convergent x cascades into y lookup for asymmetric patterns.
      if (warpGen && distortion > 0) {
        const wf = warpFreq;
        const wAmp = distortion * 5; // empirically tuned for visible warp at slider range [0,1]
        const sx = x * wf, sy = y * wf;

        // Curl component: numerical gradient of noise, rotated 90 degrees
        let curlDx = 0, curlDy = 0;
        if (warpCurl > 0) {
          const eps = 0.01;
          const dndx = (warpGen.noise(sx + eps, sy) - warpGen.noise(sx - eps, sy)) / (2 * eps);
          const dndy = (warpGen.noise(sx, sy + eps) - warpGen.noise(sx, sy - eps)) / (2 * eps);
          curlDx = dndy;
          curlDy = -dndx;
        }

        // Blend convergent + curl. Skip convergent samples when full curl.
        const convW = 1 - warpCurl;
        if (convW > 0) {
          const convDx = warpGen.noise(sx, sy);
          x += (convDx * convW + curlDx * warpCurl) * wAmp;
          const convDy = warpGen.noise((x + 100) * wf, (y + 100) * wf);
          y += (convDy * convW + curlDy * warpCurl) * wAmp;
        } else {
          x += curlDx * wAmp;
          y += curlDy * wAmp;
        }
      }

      let n: number;
      if ('fbm' in gen) {
        n = (gen as FBMGenerator).fbm(x * frequency, y * frequency, octaves, persistence, lacunarity);
      } else if (octaves > 1) {
        n = 0; let a = 1, freq = 1, max = 0;
        for (let o = 0; o < octaves; o++) {
          n += gen.noise(x * frequency * freq, y * frequency * freq) * a;
          max += a; a *= persistence; freq *= lacunarity;
        }
        n /= max;
      } else {
        n = gen.noise(x * frequency, y * frequency);
      }

      n *= contrast;
      if (sharpness > 0) {
        const s = n >= 0 ? 1 : -1;
        n = s * Math.pow(Math.abs(n), 1 + sharpness);
      }
      const sgn = n >= 0 ? 1 : -1;
      n = sgn * Math.pow(Math.abs(n), noiseExp);
      if (n >= 0) n = Math.pow(n, peakExp);
      else n = -Math.pow(-n, valleyExp);
      if (valleyFloor > 0 && n < 0) n = n * (1 - valleyFloor);

      grid[j][i] = n;
    }
  }
  return grid;
}

export function historicalNoiseSurface(): { vertices: number[][]; cols: number; rows: number; truncatedFrom: number; crestClipStatus: ReliefCrestClipStatus } {
    const { frequency, amplitude, noiseExp, peakExp, valleyExp, valleyFloor, offset, seed, octaves, persistence, lacunarity,
            distortion, warpFreq, warpCurl, contrast, sharpness, meshX, meshY, resolution, smoothRadiusIn, noiseType, baseThickness } = STATE;

    const cols = Math.max(2, resolution), rows = Math.max(4, Math.round(cols * (meshY / meshX)));
    const metadata: { truncatedFrom: number; crestClipStatus: ReliefCrestClipStatus } = { truncatedFrom: 0, crestClipStatus: 'none' };
    const noiseConfig: NoiseConfig = { gaborAngle: STATE.gaborAngle, gaborBandwidth: STATE.gaborBandwidth };
    const gen = createNoiseGen(noiseType, seed, noiseConfig);
    const warpGen = distortion > 0 ? (noiseType === 'simplex' ? gen : new SimplexNoiseGen(seed)) : null;

    const verts = sampleNoiseGrid({
      cols, rows, meshX, meshY, frequency, noiseExp, peakExp, valleyExp, valleyFloor,
      contrast, sharpness, octaves, persistence, lacunarity, distortion, warpFreq, warpCurl,
      gen, warpGen,
    }, metadata);

    const finalVerts = gaussianSmooth(verts, rows, cols, meshX, meshY, smoothRadiusIn);

    // CNC z-model: z=0 is machine bed, stock from 0 to baseThickness.
    // amplitude = total cut depth (peak to valley), clamped to stock thickness.
    // Peaks sit at z=baseThickness (stock top), valleys at z=baseThickness-cutDepth.
    // Floor to 0.01" when watertight to prevent degenerate enclosure triangles: both the stock
    // and every surface vertex (a vertex at z=0 coincides with the bottom face the exporter adds).
    const bt = STATE.watertight ? Math.max(MIN_WATERTIGHT_THICKNESS, baseThickness) : baseThickness;
    const cutDepth = Math.min(amplitude, bt, MAX_CUT_DEPTH_IN);
    const floorZ = surfaceFloor();
    const [nMin, nMax] = gridMinMax(finalVerts, rows, cols);
    const range = nMax - nMin || 1;
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++) {
        const t = (finalVerts[j][i] - nMin) / range;
        // Clamp to material boundaries: hard crop at stock top and machine bed
        const raw = noiseType === 'voronoi-relief'
          ? bt + (finalVerts[j][i] - nMax) * cutDepth * Math.min(1, 1 / range) + offset
          : (bt - cutDepth) + t * cutDepth + offset;
        finalVerts[j][i] = Math.max(floorZ, Math.min(bt, raw));
      }

    return { vertices: finalVerts, cols, rows, ...metadata };
}
