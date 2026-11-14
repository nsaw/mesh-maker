import { copyReliefSource } from '../noise/relief-sites';
import type { CellGraphRequest, CellGraphResult } from './graph';
import type { CellGraphWorkerRequest, CellGraphWorkerResponse } from './messages';

export interface CellGraphWorkerPort {
  onmessage: ((event: MessageEvent<CellGraphWorkerResponse>) => void) | null;
  onerror: ((event: ErrorEvent) => void) | null;
  postMessage: (message: CellGraphWorkerRequest) => void;
  terminate: () => void;
}
interface Pending {
  readonly id: number;
  readonly request: CellGraphRequest;
  readonly resolve: (result: CellGraphResult) => void;
  readonly abort: () => void;
}
const defaultWorker = (): CellGraphWorkerPort =>
  new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
/** One owned worker per request allows immediate cancellation while synchronous proof code runs.
 * Every terminal path settles its promise; stale responses cannot regain source authority. */
export class CellGraphController {
  private serial = 0;
  private pending: Pending | null = null;
  private worker: CellGraphWorkerPort | null = null;
  constructor(private readonly createWorker: () => CellGraphWorkerPort = defaultWorker) {}
  cancel(reason = 'Cell graph request cancelled'): void {
    this.finish({ ok: false, reason });
  }
  private finish(result: CellGraphResult): void {
    const pending = this.pending;
    this.pending = null;
    this.worker?.terminate();
    this.worker = null;
    if (pending) {
      pending.request.signal?.removeEventListener('abort', pending.abort);
      pending.resolve(result);
    }
  }
  request(request: CellGraphRequest): Promise<CellGraphResult> {
    this.cancel('Cell graph request superseded');
    return new Promise((resolve) => {
      const id = ++this.serial,
        abort = (): void => {
          if (this.pending?.id === id) this.cancel();
        };
      this.pending = { id, request, resolve, abort };
      try {
        if (request.signal?.aborted) {
          this.cancel();
          return;
        }
        if (request.isCurrent && !request.isCurrent(request.revision)) {
          this.cancel('Cell graph source revision became stale');
          return;
        }
        const source = copyReliefSource(request.source),
          worker = this.createWorker();
        this.worker = worker;
        request.signal?.addEventListener('abort', abort, { once: true });
        worker.onerror = (event) => {
          event.preventDefault();
          if (this.pending?.id === id) this.cancel(`Cell graph worker failed: ${event.message}`);
        };
        worker.onmessage = (event) => {
          const current = this.pending;
          if (!current || current.id !== id) return;
          if (event.data.id !== id || event.data.revision !== request.revision) {
            this.cancel('Cell graph worker response revision mismatch');
            return;
          }
          try {
            if (request.isCurrent && !request.isCurrent(request.revision)) {
              this.cancel('Cell graph source revision became stale');
              return;
            }
            const result = event.data.result;
            if (result.ok) {
              const graph = result.graph;
              if (graph.revision !== request.revision) {
                this.cancel('Cell graph worker graph revision mismatch');
                return;
              }
              for (const node of graph.nodes) {
                Object.freeze(node.incident);
                Object.freeze(node);
              }
              for (const path of [...graph.inner, graph.outer]) {
                Object.freeze(path.nodes);
                Object.freeze(path.owners);
                Object.freeze(path);
              }
              Object.freeze(graph.nodes);
              Object.freeze(graph.inner);
              Object.freeze(graph.certificate);
              Object.freeze(graph);
            }
            this.finish(result);
          } catch (error) {
            this.cancel(
              error instanceof Error ? error.message : 'Cell graph worker response failed',
            );
          }
        };
        worker.postMessage({
          id,
          revision: request.revision,
          source,
          maxSteps: request.maxSteps,
        });
      } catch (error) {
        this.cancel(error instanceof Error ? error.message : 'Cell graph worker could not start');
      }
    });
  }
}
