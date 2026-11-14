import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

const bits = new DataView(new ArrayBuffer(8));
function orderedBits(value: number): bigint {
  bits.setFloat64(0, value, true);
  const word = bits.getBigUint64(0, true);
  return word & (1n << 63n) ? ~word : word | (1n << 63n);
}

/** Node 22/24 Math.pow varies by one ULP before normalization and cancellation.
 * The recorded final grids differ by at most 64 ULP and 2^-50 inches. Both limits apply.
 * The separate historical sampler equality assertion admits no changed geometry. */
export function assertHistoricalCoordinates(actual: number[][], expected: number[][], label: string): void {
  assert.equal(actual.length, expected.length, `${label} row count`);
  for (let row = 0; row < expected.length; row++) {
    assert.equal(actual[row].length, expected[row].length, `${label} column count`);
    for (let col = 0; col < expected[row].length; col++) {
      const a = actual[row][col], b = expected[row][col];
      assert(Number.isFinite(a) && Number.isFinite(b), `${label} finite [${row},${col}]`);
      const difference = orderedBits(a) - orderedBits(b);
      assert((difference < 0n ? -difference : difference) <= 64n && Math.abs(a - b) <= 2 ** -50,
        `${label} historical coordinate [${row},${col}]: ${a} versus ${b}`);
    }
  }
}

export interface HistoricalFixture {
  name: string;
  settings: object;
  hash: string;
  cols: number;
  rows: number;
  truncatedFrom: number;
  crestClipStatus: string;
}
const fixture = JSON.parse(readFileSync(new URL('./fixtures/noise-surface-baseline.json', import.meta.url), 'utf8')) as {
  source: string; fixtures: HistoricalFixture[];
};
assert.equal(fixture.source, '859c97ea-inline-complete-support-exact-order');
export const historicalFixtures = fixture.fixtures;
const raw = gunzipSync(readFileSync(new URL('./fixtures/noise-surface-baseline.f64.gz', import.meta.url)));
let offset = 0;
export const historicalCoordinates = historicalFixtures.map(item => {
  const length = item.cols * item.rows * 8;
  const bytes = raw.subarray(offset, offset + length);
  assert.equal(bytes.length, length, `${item.name} complete historical bytes`);
  assert.equal(createHash('sha256').update(bytes).digest('hex').replace(/(.{8})(?=.)/g, '$1-'), item.hash,
    `${item.name} unchanged historical SHA-256`);
  offset += length;
  return Array.from({ length: item.rows }, (_, row) =>
    Array.from({ length: item.cols }, (_, col) => bytes.readDoubleLE((row * item.cols + col) * 8)));
});
assert.equal(offset, raw.length, 'historical packet has no trailing or missing coordinates');
