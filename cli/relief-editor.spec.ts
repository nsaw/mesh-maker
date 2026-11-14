import assert from 'node:assert/strict';
import { DEFAULTS } from '../src/state';
import { buildNoiseSurface, noiseSurfaceParams } from '../src/noise/surface';
import { captureReliefProject, encodeReliefProject, type ReliefProject } from '../src/relief-project';
import { ReliefEditor, type EditorJobs } from '../src/relief-editor';
import { runEditorJob } from '../src/relief-editor-worker';
import { ReliefEditorJobs, type EditorWorker } from '../src/relief-editor-jobs';
import type { EditorInput, EditorOutput } from '../src/relief-editor-worker';

const params = noiseSurfaceParams({...DEFAULTS, noiseType: 'voronoi-relief', meshX: 8, meshY: 6, resolution: 48, reliefCellSize: 2, distortion: 0, reliefRadialFociCount: 0});
const surface = buildNoiseSurface(params), source = surface.reliefSource!;
const jobs: EditorJobs = {
  preflight: async project => { runEditorJob({kind: 'preflight', project}); },
  relax: async project => runEditorJob({kind: 'relax', project}),
  generate: async p => runEditorJob({kind: 'generate', params: p}),
  cancel: () => undefined,
};
const editor = new ReliefEditor(jobs);
editor.freeze(source);
const initial = editor.current!;
const heights = (p: ReliefProject): number[][] => buildNoiseSurface({...p.params, reliefSites: p.sites, reliefRevision: 1}).vertices;
assert.deepEqual(heights(initial), surface.vertices, 'freeze reads completed Float64 producer sites without placement or RNG drift');
const id = initial.sites.ids[0], x = initial.sites.xy[0], y = initial.sites.xy[1];
editor.beginGesture();
editor.move(id, Math.min(8, x + 0.1), y);
editor.move(id, Math.min(8, x + 0.2), y);
editor.commitGesture();
assert.notDeepEqual(heights(editor.current!), surface.vertices);
editor.undo(); assert.deepEqual(heights(editor.current!), surface.vertices, 'one undo restores the complete pre-gesture surface');
assert.equal(editor.canUndo, false);
editor.redo(); editor.beginGesture(); editor.move(id, x, y); editor.cancelGesture();
assert.equal(editor.current!.sites.xy[0], Math.min(8, x + 0.2));
editor.pin(id, true);
const pinned = editor.current!.sites.xy.slice(0, 2);
await editor.relax(); assert.deepEqual(editor.current!.sites.xy.slice(0, 2), pinned, 'explicit Worker relaxation respects the pin');
const saved = editor.save(); editor.markSaved(saved); assert.equal(editor.dirty, false);
editor.edit({kind: 'add', x: 0.0123456789012345, y: 0.123456789012345});
assert.equal(editor.markSaved(saved), false); assert.equal(editor.dirty, true);
const detached = editor.current!; detached.sites.xy.fill(0); assert.notDeepEqual(detached.sites.xy, editor.current!.sites.xy);
const beforePending = encodeReliefProject(editor.current!);
editor.stage({reliefCellSize: 1}); assert.equal(encodeReliefProject(editor.current!), beforePending);
assert.equal(editor.hasPending, true); editor.discardPending();
await editor.open(saved.text); assert.equal(encodeReliefProject(editor.current!), saved.text);
const beforeBad = encodeReliefProject(editor.current!);
for (const text of ['{', saved.text.replace('"version":1', '"version":2'), 'x'.repeat(1_000_001)]) {
  await assert.rejects(editor.open(text)); assert.equal(encodeReliefProject(editor.current!), beforeBad);
}
const pendingEditor = new ReliefEditor(jobs); pendingEditor.freeze(source);
const pendingSource = encodeReliefProject(pendingEditor.current!);
pendingEditor.stage({reliefCellSize: 1}); pendingEditor.undo();
assert.equal(pendingEditor.hasPending, false, 'pending layout participates in Undo');
assert.equal(pendingEditor.canUndo, false); pendingEditor.redo(); assert.equal(pendingEditor.pendingValue('reliefCellSize'), 1);
pendingEditor.discardPending(); pendingEditor.undo(); assert.equal(pendingEditor.pendingValue('reliefCellSize'), 1);
pendingEditor.discardPending();
pendingEditor.beginGesture(); pendingEditor.moveHandle({reliefAttractorX: .2}); pendingEditor.moveHandle({reliefAttractorX: .3}); pendingEditor.commitGesture();
assert.equal(encodeReliefProject(pendingEditor.current!), pendingSource, 'placement handle leaves applied source unchanged');
assert.equal(pendingEditor.pendingValue('reliefAttractorX'), .3); pendingEditor.undo(); assert.equal(pendingEditor.hasPending, false);
pendingEditor.redo(); pendingEditor.beginGesture(); pendingEditor.moveHandle({reliefAttractorX: .4}); pendingEditor.cancelGesture();
assert.equal(pendingEditor.pendingValue('reliefAttractorX'), .3, 'cancel restores the prior pending handle state');
await pendingEditor.apply(); assert.equal(pendingEditor.current!.params.reliefAttractorX, .3); assert.equal(pendingEditor.hasPending, false);
pendingEditor.undo(); assert.equal(encodeReliefProject(pendingEditor.current!), pendingSource); assert.equal(pendingEditor.pendingValue('reliefAttractorX'), .3);
const fresh = new ReliefEditor(jobs); assert.equal(await fresh.open(saved.text), true); assert.equal(fresh.dirty, false, 'fresh Open establishes its saved baseline');
let finishEarlier: (() => void) | undefined;
const latest = new ReliefEditor({...jobs, preflight: () => new Promise<void>(resolve => { finishEarlier = resolve; })});
latest.freeze(source); latest.edit({kind: 'add', x: .123, y: .456});
const retainedLatest = encodeReliefProject(latest.current!), older = latest.open(saved.text); await Promise.resolve();
await assert.rejects(latest.open('{')); finishEarlier!();
assert.equal(await older, false, 'rejected newer Open retires older valid preflight'); assert.equal(encodeReliefProject(latest.current!), retainedLatest);
let finishRead: ((text: string) => void) | undefined;
const earlierRead = latest.openFile({size: saved.text.length, text: () => new Promise<string>(resolve => { finishRead = resolve; })});
await assert.rejects(latest.open('{')); finishRead!(saved.text);
assert.equal(await earlierRead, false, 'rejected newer selection retires an older file read');
let release: (() => void) | undefined;
const delayed = new ReliefEditor({...jobs, preflight: () => new Promise<void>(resolve => { release = resolve; })});
delayed.freeze(source);
const open = delayed.open(saved.text);
await Promise.resolve();
delayed.edit({kind: 'add', x: 0, y: 0});
release!(); assert.equal(await open, false, 'late import cannot replace a newer edit');
assert.equal(delayed.current!.sites.ids.length, initial.sites.ids.length + 1);
const failing = new ReliefEditor({...jobs, preflight: async () => { throw new Error('worker failure'); }});
failing.freeze(source);
await assert.rejects(failing.open(saved.text), /worker failure/);
assert.equal(encodeReliefProject(failing.current!), encodeReliefProject(initial));

class FakeWorker implements EditorWorker {
  onmessage: ((event: MessageEvent<EditorOutput>) => void) | null = null;
  onerror: ((event: ErrorEvent) => void) | null = null;
  onmessageerror: ((event: MessageEvent) => void) | null = null;
  input: EditorInput | null = null;
  stopped = false;
  postMessage(input: EditorInput): void { this.input = input; }
  terminate(): void { this.stopped = true; }
}
const workers: FakeWorker[] = [];
const workerJobs = new ReliefEditorJobs(() => { const worker = new FakeWorker(); workers.push(worker); return worker; });
const first = workerJobs.relax(initial);
const firstRejected = assert.rejects(first, /Project changed/);
const second = workerJobs.preflight(initial);
await firstRejected;
assert.equal(workers[0].stopped, true);
workers[0].onmessage!({data: {ok: true, project: initial}} as MessageEvent<EditorOutput>);
workers[1].onmessage!({data: {ok: false, reason: 'injected preflight refusal'}} as MessageEvent<EditorOutput>);
await assert.rejects(second, /injected preflight refusal/);
assert.deepEqual(captureReliefProject(surface).sites.xy, initial.sites.xy);
process.stdout.write('Relief editor ownership, geometry, gesture, pin, save, import and Worker race regressions passed.\n');
