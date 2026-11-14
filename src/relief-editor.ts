import { captureReliefSourceProject, copyReliefProject, parseReliefProject, ReliefProjectHistory, MAX_PROJECT_BYTES, type ReliefProject, type ReliefProjectParams, type ProjectSave } from './relief-project';
import { describeReliefQuery, sampleReliefParamsFromState } from './noise/voronoi-relief';
import { editReliefSite } from './noise/relief-sites';
import type { NoiseSurface } from './noise/surface';

export const PLACEMENT_KEYS = new Set<keyof ReliefProjectParams>([
  'noiseType', 'meshX', 'meshY', 'seed', 'reliefCellSize', 'reliefJitter', 'reliefRelaxIterations',
  'reliefDepthVariation', 'reliefDensityStrength', 'reliefDensityNoise', 'reliefDensityNoiseFreq', 'reliefCellSizeGradient',
  'reliefRadialFociCount', 'reliefRadialFocus1X', 'reliefRadialFocus1Y', 'reliefRadialFocus2X', 'reliefRadialFocus2Y',
  'reliefRadialFocus3X', 'reliefRadialFocus3Y', 'reliefRadialStrength', 'reliefRadialFalloff', 'reliefRadialGrow', 'reliefRadialWarp', 'reliefRadialMode',
  'distortion', 'warpFreq', 'reliefAttractorMode', 'reliefAttractorX', 'reliefAttractorY', 'reliefAttractorRadius', 'reliefAttractorFalloff',
]);
export function projectWithParams(project: ReliefProject, patch: Partial<ReliefProjectParams>): ReliefProject {
  const params = {...project.params, ...patch};
  const rows = Math.max(4, Math.round(params.resolution * params.meshY / params.meshX));
  const query = describeReliefQuery(sampleReliefParamsFromState(params.resolution, rows, params.meshX, params.meshY, params.seed, params));
  return copyReliefProject({...project, params, query});
}
export interface EditorJobs {
  preflight(project: ReliefProject): Promise<void>;
  relax(project: ReliefProject): Promise<ReliefProject>;
  generate(params: ReliefProjectParams): Promise<ReliefProject>;
  cancel(): void;
}

/** One owner for authoring revisions, pending placement, file races and immutable history. */
export class ReliefEditor {
  private history: ReliefProjectHistory | null = null;
  private pending: Partial<ReliefProjectParams> = {};
  private epoch = 0;
  private importSequence = 0;
  private gesture = false;
  private busy = false;
  onChange: () => void = () => undefined;
  constructor(private readonly jobs: EditorJobs) {}
  get current(): ReliefProject | null { return this.history?.current ?? null; }
  get revision(): number { return this.epoch; }
  get dirty(): boolean { return this.history?.dirty ?? false; }
  get canUndo(): boolean { return this.history?.canUndo ?? false; }
  get canRedo(): boolean { return this.history?.canRedo ?? false; }
  get running(): boolean { return this.busy; }
  get hasPending(): boolean { return Object.keys(this.pending).length > 0; }
  pendingValue(key: keyof ReliefProjectParams): ReliefProjectParams[typeof key] | undefined { return this.pending[key]; }
  private changed(): void { this.epoch++; this.importSequence++; this.jobs.cancel(); this.busy = false; this.onChange(); }
  navigation(): void { this.cancelGesture(); this.changed(); }
  freeze(source: NonNullable<NoiseSurface['reliefSource']>): void {
    if (this.history) return;
    this.history = new ReliefProjectHistory(captureReliefSourceProject(source));
    this.changed();
  }
  stage(patch: Partial<ReliefProjectParams>): void {
    if (!this.history) return;
    this.pending = {...this.pending, ...patch}; this.changed();
  }
  pendingParams(): ReliefProjectParams | null { return this.history ? {...this.history.current.params, ...this.pending} : null; }
  discardPending(): void { this.pending = {}; this.changed(); }
  updateParams(patch: Partial<ReliefProjectParams>): void {
    if (!this.history) return;
    this.history.replace(projectWithParams(this.history.current, patch)); this.changed();
  }
  beginGesture(): void {
    if (!this.history || this.gesture) throw new Error('Freeze cells before editing');
    this.history.beginGesture(); this.gesture = true;
  }
  move(id: number, x: number, y: number): void {
    if (!this.history || !this.gesture) throw new Error('Start a cell gesture first');
    const project = this.history.current;
    project.sites = editReliefSite(project.sites, project.params.meshX, project.params.meshY, {kind: 'move', id, x, y});
    this.history.updateGesture(project); this.changed();
  }
  moveHandle(patch: Partial<ReliefProjectParams>): void {
    if (!this.history || !this.gesture) throw new Error('Start a cell gesture first');
    this.history.updateGesture(projectWithParams(this.history.current, patch)); this.changed();
  }
  commitGesture(): void { if (this.gesture) { this.history!.commitGesture(); this.gesture = false; this.onChange(); } }
  cancelGesture(): void { if (this.gesture) { this.history!.cancelGesture(); this.gesture = false; this.changed(); } }
  edit(edit: Parameters<typeof editReliefSite>[3]): void {
    if (!this.history) return;
    const project = this.history.current;
    project.sites = editReliefSite(project.sites, project.params.meshX, project.params.meshY, edit);
    if (this.gesture) this.history.updateGesture(project); else this.history.replace(project);
    this.changed();
  }
  pin(id: number, pinned: boolean): void {
    if (!this.history) return;
    const project = this.history.current, index = project.sites.ids.indexOf(id);
    if (index < 0) throw new Error('Unknown relief site');
    project.sites.pinned[index] = Number(pinned);
    this.history.replace(project); this.changed();
  }
  undo(): void { this.cancelGesture(); if (this.history?.undo()) { this.pending = {}; this.changed(); } }
  redo(): void { this.cancelGesture(); if (this.history?.redo()) { this.pending = {}; this.changed(); } }
  save(): ProjectSave { if (!this.history) throw new Error('Freeze cells before saving'); return this.history.captureSave(); }
  markSaved(save: ProjectSave): boolean { const saved = this.history?.markSaved(save) ?? false; this.onChange(); return saved; }
  async open(text: string): Promise<boolean> {
    return this.openFile({size: new TextEncoder().encode(text).length, text: async () => text});
  }
  /** Selection owns the read and preflight phases, including when neither has committed yet. */
  async openFile(file: {size: number; text(): Promise<string>}): Promise<boolean> {
    const epoch = this.epoch, sequence = ++this.importSequence;
    this.jobs.cancel(); this.busy = true; this.onChange();
    try {
      if (file.size > MAX_PROJECT_BYTES) throw new Error('Project exceeds the supported file size');
      const text = await file.text();
      if (sequence !== this.importSequence || epoch !== this.epoch) return false;
      const candidate = parseReliefProject(text);
      await this.jobs.preflight(copyReliefProject(candidate));
      if (sequence !== this.importSequence || epoch !== this.epoch || this.gesture) return false;
      if (this.history) this.history.replace(candidate);
      else this.history = new ReliefProjectHistory(candidate);
      this.history.markSaved(this.history.captureSave());
      this.pending = {}; this.changed(); return true;
    } finally { if (sequence === this.importSequence) { this.busy = false; this.onChange(); } }
  }
  async relax(): Promise<boolean> {
    const project = this.current;
    if (!project || this.gesture || this.hasPending) throw new Error('Apply or discard pending layout changes before relaxing');
    return this.run(() => this.jobs.relax(project));
  }
  async apply(): Promise<boolean> {
    const project = this.current;
    if (!project || this.gesture) throw new Error('Finish editing before applying a layout');
    return this.run(() => this.jobs.generate({...project.params, ...this.pending}));
  }
  private async run(job: () => Promise<ReliefProject>): Promise<boolean> {
    const epoch = this.epoch;
    this.busy = true; this.onChange();
    try {
      const candidate = await job();
      if (epoch !== this.epoch) return false;
      this.history!.replace(candidate); this.pending = {}; this.changed(); return true;
    } finally { if (epoch === this.epoch) { this.busy = false; this.onChange(); } }
  }
}
