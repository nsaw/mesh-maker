import assert from 'node:assert/strict';
import { CellGraphController } from '../src/cell-graph/controller';
import type { CellGraphWorkerPort } from '../src/cell-graph/controller';
import type { CellGraphWorkerRequest, CellGraphWorkerResponse } from '../src/cell-graph/messages';
import { buildCellGraph } from '../src/cell-graph/graph';
import type { ReliefSourceSnapshot } from '../src/types';

class FakeWorker implements CellGraphWorkerPort {
  onmessage: ((event: MessageEvent<CellGraphWorkerResponse>) => void) | null = null;
  onerror: ((event: ErrorEvent) => void) | null = null;
  terminated = false;
  message: CellGraphWorkerRequest | null = null;
  postMessage(message: CellGraphWorkerRequest): void {
    this.message = message;
  }
  terminate(): void {
    this.terminated = true;
  }
  reply(): void {
    const message = this.message!;
    this.onmessage?.({
      data: {
        id: message.id,
        revision: message.revision,
        result: buildCellGraph(message),
      },
    } as MessageEvent<CellGraphWorkerResponse>);
  }
}
const source: ReliefSourceSnapshot = {
  sites: {
    xy: new Float64Array([1, 2, 3, 2]),
    ids: new Uint32Array([1, 4]),
    pinned: new Uint8Array(2),
    truncatedFrom: 0,
  },
  query: {
    implementation: 'meshcraft-relief-query/1',
    meshX: 4,
    meshY: 4,
    seed: 7,
    metric: { cosA: 1, sinA: 0, scale: 1 },
    warp: { amplitude: 0, frequency: 0.1, seed: 37 },
  },
};
const workers: FakeWorker[] = [],
  controller = new CellGraphController(() => {
    const worker = new FakeWorker();
    workers.push(worker);
    return worker;
  });
let revision = 1;
const first = controller.request({
  source,
  revision,
  isCurrent: (r) => r === revision,
});
source.sites.xy[0] = 0.5;
assert.equal(
  workers[0].message!.source.sites.xy[0],
  1,
  'worker owns a copied source without detaching producer arrays',
);
revision = 2;
const second = controller.request({
  source,
  revision,
  isCurrent: (r) => r === revision,
});
assert.equal(workers[0].terminated, true);
assert.deepEqual(await first, {
  ok: false,
  reason: 'Cell graph request superseded',
});
workers[0].reply();
workers[0].onerror?.({
  message: 'old worker error',
  preventDefault(): void {},
} as ErrorEvent);
workers[1].reply();
const completed = await second;
assert.ok(completed.ok);
assert.equal(completed.graph.revision, 2);
assert.ok(Object.isFrozen(completed.graph.nodes));
assert.equal(workers[1].terminated, true);
const stale = controller.request({
  source,
  revision,
  isCurrent: (r) => r === revision,
});
revision++;
workers[2].reply();
assert.deepEqual(await stale, {
  ok: false,
  reason: 'Cell graph source revision became stale',
});
const abort = new AbortController(),
  cancelled = controller.request({ source, revision, signal: abort.signal });
abort.abort();
assert.deepEqual(await cancelled, {
  ok: false,
  reason: 'Cell graph request cancelled',
});
assert.equal(workers[3].terminated, true);
const mismatch = controller.request({ source, revision });
workers[4].onmessage?.({
  data: { id: 999, revision, result: { ok: false, reason: 'unexpected' } },
} as MessageEvent<CellGraphWorkerResponse>);
assert.deepEqual(await mismatch, {
  ok: false,
  reason: 'Cell graph worker response revision mismatch',
});
const broken = new CellGraphController(() => {
  throw new Error('unavailable');
});
assert.deepEqual(await broken.request({ source, revision }), {
  ok: false,
  reason: 'unavailable',
});
const disposed = controller.request({ source, revision });
controller.cancel('Cell graph editor closed');
assert.deepEqual(await disposed, {
  ok: false,
  reason: 'Cell graph editor closed',
});
process.stdout.write(
  'Cell graph worker copy, supersession, stale, cancellation, error and settlement checks passed\n',
);
