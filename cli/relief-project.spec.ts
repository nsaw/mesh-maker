/** Exact producer/project/history contracts, independent owner and hash oracles. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { DEFAULTS, CURRENT_PAYLOAD_VERSION } from '../src/state';
import { presetState } from '../src/noise/presets';
import { SimplexNoiseGen } from '../src/noise/generators';
import { buildNoiseSurface, noiseSurfaceParams } from '../src/noise/surface';
import { packNoiseSurface, unpackNoiseSurface } from '../src/noise/messages';
import { copyReliefSites, editReliefSite, validateReliefSites } from '../src/noise/relief-sites';
import { sampleReliefParamsFromState, VoronoiReliefGen, reliefOwnerOracle, relaxReliefSites } from '../src/noise/voronoi-relief';
import { captureReliefProject, encodeReliefProject, parseReliefProject, projectSurfaceParams, preflightReliefProject, ReliefProjectHistory } from '../src/relief-project';
import type { ReliefSiteSet } from '../src/types';

const make = (key = 'relief-pockets', resolution = 64) => buildNoiseSurface(noiseSurfaceParams({...DEFAULTS, ...presetState(key), resolution}));
const bytes = (xy: Float64Array) => new Uint8Array(xy.buffer, xy.byteOffset, xy.byteLength);
for (const name of ['relief-vertical', 'relief-pockets', 'relief-radial', 'relief-starburst']) {
  const surface = make(name), project = captureReliefProject(surface);
  const frozen = buildNoiseSurface(projectSurfaceParams(project, 3));
  assert.deepEqual(frozen.vertices, surface.vertices, `${name}: freeze reproduces every height`);
  assert.deepEqual(buildNoiseSurface(projectSurfaceParams(parseReliefProject(encodeReliefProject(project)), 4)).vertices, surface.vertices);
  assert.deepEqual(surface.reliefSource!.sites.ids, Uint32Array.from({length: project.sites.ids.length}, (_, i) => i));
  preflightReliefProject(project);
}
const cappedSurface = buildNoiseSurface(noiseSurfaceParams({...DEFAULTS, ...presetState('relief-pockets'), meshX:36, meshY:24, resolution:32, reliefCellSize:0.2, reliefDensityStrength:2}));
const cappedProject = captureReliefProject(cappedSurface);
assert.equal(cappedProject.sites.ids.length,4096);assert(cappedProject.sites.truncatedFrom>4096);
assert.deepEqual(buildNoiseSurface(projectSurfaceParams(parseReliefProject(encodeReliefProject(cappedProject)),5)).vertices,cappedSurface.vertices,'freeze retains the exact cap selection and relaxation');
const original = make(), document = captureReliefProject(original), roundtrip = parseReliefProject(encodeReliefProject(document));
assert.deepEqual(roundtrip, document);
for(const revision of[-1,NaN,Infinity])assert.throws(()=>projectSurfaceParams(document,revision),/source revision/);
const exposedSites=original.reliefSource!.sites; exposedSites.xy[0]=999;exposedSites.ids[0]=999;
assert.deepEqual(original.reliefSource!.sites,document.sites,'producer keeps private immutable retained arrays');
const exposedParams=original.reliefSource!.params;if(exposedParams.reliefSites)exposedParams.reliefSites.xy[0]=999;
assert.deepEqual(original.reliefSource!.params.reliefSites,null);
const frozenPublished=buildNoiseSurface(projectSurfaceParams(document,2)).reliefSource!;frozenPublished.params.reliefSites!.xy[0]=999;
assert.deepEqual(frozenPublished.params.reliefSites,document.sites,'published frozen request arrays are private copies');
assert.throws(() => captureReliefProject(buildNoiseSurface(noiseSurfaceParams(DEFAULTS))), /only supports procedural/);
assert.equal(document.params.resolution, 64);
const signed = parseReliefProject(encodeReliefProject(document)); signed.sites.xy[0] = -0;
const signedSettings = {...signed, params: {...signed.params, offset: -0}};
const restoredSigned = parseReliefProject(encodeReliefProject(signedSettings));
assert.deepEqual(bytes(restoredSigned.sites.xy), bytes(signed.sites.xy));
assert(Object.is(restoredSigned.sites.xy[0], -0) && Object.is(restoredSigned.params.offset, -0));
const starburst = captureReliefProject(make('relief-starburst'));
assert(validateReliefSites(starburst.sites, starburst.params.meshX, starburst.params.meshY) > 0, 'producer coincidence is present and retained');
assert.deepEqual(parseReliefProject(encodeReliefProject(starburst)).sites, starburst.sites);
assert.throws(() => editReliefSite(document.sites, 12, 24, {kind:'add', x:document.sites.xy[0], y:document.sites.xy[1]}), /already occupies/);
const erased = editReliefSite(document.sites, 12, 24, {kind:'erase', id:document.sites.ids[1]});
assert.deepEqual(Array.from(erased.ids), Array.from(document.sites.ids).filter((_, i) => i !== 1));
const added = editReliefSite(erased, 12, 24, {kind:'add', x:0, y:0});
assert.equal(added.ids.at(-1), document.sites.ids.at(-1)! + 1); assert.equal(added.pinned.at(-1), 0);
assert.deepEqual(document.sites, roundtrip.sites, 'editing leaves its input untouched');

// Full uint32 identity hashes, checked with independent integer arithmetic on a one-site floor.
function hash(identity: number, seed: number): number {
  const mask = 0xffffffffn;
  let h = ((BigInt(identity) + 1n) * 374761393n + BigInt(seed >>> 0) * 668265263n) & mask;
  h = ((h ^ (h >> 13n)) * 1274126177n) & mask;
  return Number((h ^ (h >> 16n)) & mask) / 4294967296;
}
const p = {...sampleReliefParamsFromState(3, 3, 12, 12, 5, DEFAULTS), cellSize:1, cutDepthIn:0.05, seamDepth:0.05, depthVariation:1,
  radialFoci:[], pillow:0, wallWidth:0, crestVariation:0, junctionLift:0, baseMode:'flat' as const, polarity:'pockets' as const,
  invertProfile:0, cellSizeGradient:0, voidStrength:0, warpDistortion:0, attractorMode:'none' as const};
const sn = (new SimplexNoiseGen(125).noise(0.96,0.96) + 1) * 0.5;
const t = Math.max(0, Math.min(1, (sn - 0.62) / 0.2));
for (const id of [71, 0xffffffff]) {
  const frozen: ReliefSiteSet = {xy:new Float64Array([6,6]), ids:new Uint32Array([id]), pinned:new Uint8Array([0]), truncatedFrom:0};
  const raw = new VoronoiReliefGen(5).sampleGridResult({...p, frozenSites:frozen});
  const expected = -0.65 * (0.45 + 0.65 * hash(id,18)) * (1 - 0.5 * t * t * (3 - 2 * t));
  assert(Math.abs(raw.grid[1][1] - expected) < 1e-14, `retained owner ${id} keeps its hash identity`);
}

// Owner queries use the completed source, with an independent brute metric/warp evaluator.
const owned = make('relief-starburst').reliefSource!;
const oracle = reliefOwnerOracle(owned), flow = new SimplexNoiseGen(owned.query.warp.seed), ownedSites=owned.sites;
for (let k=0;k<400;k++) {
  const x = (k * 0.61803398875 % 1) * owned.query.meshX, y = (k * 0.41421356237 % 1) * owned.query.meshY;
  const w = owned.query.warp, m = owned.query.metric;
  const qx = x + flow.noise(x*w.frequency,y*w.frequency)*w.amplitude;
  const qy = y + flow.noise(x*w.frequency+31.7,y*w.frequency+17.3)*w.amplitude;
  let best = Infinity, identity: number | null = null;
  for (let i=0;i<ownedSites.ids.length;i++) {
    const dx=qx-ownedSites.xy[i*2],dy=qy-ownedSites.xy[i*2+1];
    const d = m.scale <= 1.0001 ? Math.hypot(dx,dy) : Math.hypot((dx*m.cosA+dy*m.sinA)*m.scale,-dx*m.sinA+dy*m.cosA);
    if(d<best){best=d;identity=ownedSites.ids[i];}
  }
  assert.equal(oracle(x,y),identity);
}
const coincident: ReliefSiteSet = {xy:new Float64Array([6,6,6,6]),ids:new Uint32Array([7,99]),pinned:new Uint8Array([0,1]),truncatedFrom:0};
const coincidentSource=new VoronoiReliefGen(5).sampleGridResult({...p,frozenSites:coincident}).source;
assert.equal(reliefOwnerOracle(coincidentSource)(6,6),7,'coincident ownership retains the lower stable identity');
const emptyProject={...document,sites:{xy:new Float64Array(),ids:new Uint32Array(),pinned:new Uint8Array(),truncatedFrom:0}};
assert.deepEqual(parseReliefProject(encodeReliefProject(emptyProject)).sites,emptyProject.sites);
const emptySurface=buildNoiseSurface(projectSurfaceParams(emptyProject,6));preflightReliefProject(emptyProject);
assert.equal(reliefOwnerOracle(emptySurface.reliefSource!)(0,0),null);
const mixed: ReliefSiteSet = {xy:new Float64Array([1,1,3,3,6,6,10,10]), ids:new Uint32Array([1,7,20,99]), pinned:new Uint8Array([0,1,1,0]), truncatedFrom:0};
const relaxed = relaxReliefSites(p,mixed);
assert.deepEqual(Array.from(relaxed.xy.slice(2,6)),Array.from(mixed.xy.slice(2,6)), 'explicit pin flags survive additions after the polar tail');
assert.notDeepEqual(Array.from(relaxed.xy.slice(6)),Array.from(mixed.xy.slice(6)), 'un-pinned addition after polar sites can relax');
assert.deepEqual(mixed.xy,new Float64Array([1,1,3,3,6,6,10,10]));

// Transport and history readers receive copies; transferring them cannot detach retained state.
const history = new ReliefProjectHistory(document,true), ticket = history.captureSave();
const packed = packNoiseSurface(original), unpacked = unpackNoiseSurface(structuredClone(packed,{transfer:[packed.heights.buffer,packed.reliefSource!.sites.xy.buffer]}));
assert.deepEqual(unpacked.vertices,original.vertices);
assert.deepEqual(original.reliefSource!.sites,document.sites);
const external = history.current;
structuredClone(external.sites,{transfer:[external.sites.xy.buffer,external.sites.ids.buffer,external.sites.pinned.buffer]});
assert.deepEqual(history.current,document);
const shifted = {...document,sites:editReliefSite(document.sites,12,24,{kind:'move',id:document.sites.ids[0],x:0,y:0})};
history.beginGesture(); history.updateGesture(shifted);
history.updateGesture({...shifted,sites:editReliefSite(shifted.sites,12,24,{kind:'move',id:shifted.sites.ids[0],x:0.5,y:0.5})});
history.commitGesture();
assert.equal(history.markSaved(ticket),false,'a save captured before edits cannot clear dirty'); assert(history.dirty);
const latestRevision = history.revision; assert(history.undo()); assert(history.revision>latestRevision);
assert.deepEqual(buildNoiseSurface(projectSurfaceParams(history.current,history.revision)).vertices,original.vertices);
assert.equal(history.dirty,false); assert.equal(history.undo(),false,'one drag is one checkpoint'); assert(history.redo());
const beforeGesture=history.current; history.beginGesture();history.updateGesture(document);const beforeCancel=history.revision;history.cancelGesture();assert(history.revision>beforeCancel);assert.deepEqual(history.current,beforeGesture);
const staleRevision=history.revision; history.replace(document); assert.equal(history.replace(shifted,staleRevision),false);
let release: (()=>void) | undefined;
const late = history.open(encodeReliefProject(shifted),()=>new Promise<void>(resolve=>{release=resolve;}));
history.replace(document);const afterNew=history.current;release!();assert.equal(await late,false);assert.deepEqual(history.current,afterNew);
assert.equal(await history.open(encodeReliefProject(shifted),async doc=>preflightReliefProject(doc)),true);assert.deepEqual(history.current,shifted);
const savedNow=history.captureSave();assert(history.markSaved(savedNow));assert(!history.dirty);
for(let i=0;i<55;i++)history.replace({...document,params:{...document.params,amplitude:0.2+i*0.001}});
let undone=0;while(history.undo())undone++;assert.equal(undone,50,'history retains exactly its bounded past');
history.replace(document);assert(!history.canRedo);

// Invalid and future documents leave the active source/history untouched.
const valid = JSON.parse(encodeReliefProject(document));
const invalids = [
  {...valid,version:2},{...valid,generation:CURRENT_PAYLOAD_VERSION+1},{...valid,kind:'drape'},{...valid,asset:{}},
  {...valid,params:{...valid.params,mode:'depthmap'}},{...valid,params:{...valid.params,noiseType:'simplex'}},
  {...valid,params:{...valid.params,resolution:2.5}},{...valid,params:{...valid.params,amplitude:false}},
  {...valid,params:{...valid.params,meshX:40}},{...valid,params:{...valid.params,meshX:1,meshY:24,resolution:1024}},{...valid,query:{...valid.query,warp:{...valid.query.warp,amplitude:999}}},
  {...valid,sites:{...valid.sites,count:4097}},{...valid,sites:{...valid.sites,truncatedFrom:valid.sites.count+1}},{...valid,sites:{...valid.sites,xyFloat64LE:valid.sites.xyFloat64LE.slice(1)}},
  {...valid,sites:{...valid.sites,ids:valid.sites.ids.map((id:number,i:number)=>i===1?valid.sites.ids[0]:id)}},
  {...valid,sites:{...valid.sites,pinned:valid.sites.pinned.map((pin:number,i:number)=>i===0?2:pin)}},
  {...valid,sites:{count:1,xyFloat64LE:'AAAAAAAAAAAAAAAAAAAAAB==',ids:[0],pinned:[0],truncatedFrom:0}},
];
for(const bad of invalids){const before=history.current,revision=history.revision;await assert.rejects(history.open(JSON.stringify(bad),async doc=>preflightReliefProject(doc)));assert.deepEqual(history.current,before);assert.equal(history.revision,revision);}
await assert.rejects(history.open(encodeReliefProject(document),async()=>{throw new Error('Preflight failed');}));
assert.throws(()=>parseReliefProject(' '.repeat(1_000_001)),/file size/);
const nanSites = copyReliefSites(document.sites); nanSites.xy[0]=NaN;assert.throws(()=>encodeReliefProject({...document,sites:nanSites}));

// Execute the native class host with high stable IDs and non-prefix pins.
const native = readFileSync(new URL('../grasshopper/components/noise_gen.py',import.meta.url),'utf8');
const aliases: Record<string,string> = {relaxIterations:'relax_iter',baseAmplitude:'base_amp',baseFrequency:'base_freq'};
const pyParams = Object.fromEntries(Object.entries(p).map(([key,value])=>[aliases[key]??key.replace(/[A-Z]/g,c=>'_'+c.toLowerCase()),key==='radialFoci'?[]:value]));
const authored: ReliefSiteSet = {...mixed,ids:new Uint32Array([1,7,0xfffffffe,0xffffffff])};
const wireSites = {xy:Array.from(authored.xy),ids:Array.from(authored.ids),pinned:Array.from(authored.pinned),truncated_from:0};
const python = `import ast,json,math,sys
payload=json.loads(sys.stdin.read());module=ast.parse(payload['source']);module.body=[n for n in module.body if isinstance(n,ast.ClassDef)];scope={'math':math};exec(compile(module,'native','exec'),scope)
gen=scope['VoronoiReliefNoise'](5);p=payload['params'];frozen=payload['sites'];p['frozen_sites']=frozen
out=gen.sample_grid(p);relaxed=gen.relax_sites(p,frozen)
print(json.dumps({'grid':out,'relaxed':relaxed,'hash':gen._edge_hash01(4294967294,4294967295,53)}))`;
const py = JSON.parse(execFileSync('python3',['-I','-c',python],{input:JSON.stringify({source:native,params:pyParams,sites:wireSites}),encoding:'utf8'}));
const web = new VoronoiReliefGen(5).sampleGridResult({...p,frozenSites:authored});
assert(py.grid.every((z:number,i:number)=>Math.abs(z-web.grid[Math.floor(i/3)][i%3])<1e-12));
const webRelaxed=relaxReliefSites(p,authored);assert(py.relaxed.xy.every((v:number,i:number)=>Math.abs(v-webRelaxed.xy[i])<1e-12));
const edgeIndex=Number(((4294967295n*7919n)+4294967295n+1n)&0xffffffffn);assert.equal(py.hash,hash(edgeIndex,53));
process.stdout.write('Relief project, frozen identity, query ownership, transport, history and native parity contracts passed.\n');
