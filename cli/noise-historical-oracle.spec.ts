import assert from 'node:assert/strict';
import { DEFAULTS, STATE } from '../src/state';
import { historicalNoiseSurface } from './noise-historical-sampler';
import { assertHistoricalCoordinates, historicalCoordinates, historicalFixtures } from './noise-historical-oracle';

for (const [index, item] of historicalFixtures.entries()) {
  Object.assign(STATE, DEFAULTS, item.settings);
  const surface = historicalNoiseSurface();
  assertHistoricalCoordinates(surface.vertices, historicalCoordinates[index], item.name);
  assert.deepEqual([surface.cols, surface.rows, surface.truncatedFrom, surface.crestClipStatus],
    [item.cols, item.rows, item.truncatedFrom, item.crestClipStatus]);
  const changed = surface.vertices.map(row => [...row]);
  changed[0][0] += 0.000001;
  assert.throws(() => assertHistoricalCoordinates(changed, historicalCoordinates[index], item.name), /historical coordinate/,
    `${item.name} one-millionth-inch geometry mutation must fail`);
}
const bits = new DataView(new ArrayBuffer(8));
bits.setFloat64(0, 2 ** -10, true);
const word = bits.getBigUint64(0, true);
bits.setBigUint64(0, word + 64n, true);
assertHistoricalCoordinates([[bits.getFloat64(0, true)]], [[2 ** -10]], '64 ULP within absolute limit');
bits.setBigUint64(0, word + 65n, true);
assert.throws(() => assertHistoricalCoordinates([[bits.getFloat64(0, true)]], [[2 ** -10]], '65 ULP'), /historical coordinate/);
assert.throws(() => assertHistoricalCoordinates([[NaN]], [[0.5]], 'NaN'), /finite/);
assert.throws(() => assertHistoricalCoordinates([[Infinity]], [[0.5]], 'Infinity'), /finite/);
assert.throws(() => assertHistoricalCoordinates([[-Infinity]], [[0.5]], 'negative Infinity'), /finite/);
assert.throws(() => assertHistoricalCoordinates([[-bits.getFloat64(0, true)]], [[-(2 ** -10)]], 'negative 65 ULP'), /historical coordinate/);
assert.throws(() => assertHistoricalCoordinates([], [[0.5]], 'missing row'), /row count/);
assert.throws(() => assertHistoricalCoordinates([[]], [[0.5]], 'missing column'), /column count/);
assert.throws(() => assertHistoricalCoordinates([[1e10 + 0.000001]], [[1e10]], 'absolute bound'), /historical coordinate/);
Object.assign(STATE, DEFAULTS);
process.stdout.write(`Historical sampler and packet passed for ${historicalFixtures.length} fixtures; geometry mutants rejected.\n`);
