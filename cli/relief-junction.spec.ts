/** Junction-limit and rejected-generation regressions through production paths. */
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { blendReliefJunction, sampleReliefParamsFromState, VoronoiReliefGen } from '../src/noise/voronoi-relief';
import { DEFAULTS, STATE } from '../src/state';
import { getExportSurface } from '../src/export-surface';
import { encodeReliefMaster, parseReliefMaster } from '../src/relief-master';
import { generateNoiseMesh, generateMesh } from '../src/mesh';

// The limit cannot depend on which unequal multiplier becomes the owner or runner-up.
const values = [0.1, 0.35, 0.8, 0.95];
for (const owner of values) for (const second of values.filter(value => value !== owner)) {
  const others = values.filter(value => value !== owner && value !== second);
  for (const third of others) {
    const fourth = others.find(value => value !== third)!;
    const pair = (owner + second) / 2, triple = (owner + second + third) / 3;
    const quad = (owner + second + third + fourth) / 4;
    assert(Math.abs(blendReliefJunction(pair, triple, quad, 1, 0) - triple) < 1e-15);
    assert(Math.abs(blendReliefJunction(pair, triple, quad, 1, 1) - 0.55) < 1e-15);
    assert.equal(blendReliefJunction(pair, triple, quad, 0, 0), pair);
  }
}
function nearbyVariation(cols: number, quad: boolean, inverted: boolean): number {
  const rows = quad ? cols : (cols - 1) / 2 + 1;
  const p = {...sampleReliefParamsFromState(cols, rows, quad ? 6 : 12, 6, 5, DEFAULTS),
    cellSize:6, jitter:0, relaxIterations:0, densityStrength:0, densityNoise:0, radialFoci:[], depthVariation:0,
    pillow:0, baseAmplitude:0, baseMode:'flat' as const, wallWidth:quad ? 0.2 : 0, junctionLift:inverted ? 0 : 1, invertProfile:inverted ? 1 : 0,
    crestVariation:0, warpDistortion:0, attractorMode:'none' as const, anisotropy:quad ? 0 : 2/3,
    anisotropyAngle:45, cutDepthIn:2.4};
  // Six regular sites under the tilted metric have a triple junction at (119/32,63/32).
  // Its unequal wall budgets expose the former pair-dependent junction-lift limits.
  // Four square sites expose the sibling shared-edge crown field at (3,3).
  const i = quad ? (cols - 1) / 2 : (cols - 1) * 119 / 384;
  const j = quad ? i : (rows - 1) * 21 / 64;
  const grid = new VoronoiReliefGen(5).sampleGrid(p);
  let delta = 0;
  for (let y=-1;y<=1;y++) for (let x=-1;x<=1;x++) delta = Math.max(delta, Math.abs(grid[j+y][i+x]-grid[j][i]));
  return delta;
}
for (const [quad,inverted] of [[false,false],[true,false],[false,true]]) {
  const coarse = nearbyVariation(quad ? 129 : 385, quad, inverted), fine = nearbyVariation(quad ? 257 : 769, quad, inverted);
  assert(fine <= coarse * 0.6, `${quad ? 'four' : 'three'}-cell junction must converge as pitch halves: ${coarse}, ${fine}`);
  process.stdout.write(`junction ${quad ? 4 : 3} inverted ${inverted}: ${coarse} -> ${fine}\n`);
}
const source = readFileSync(new URL('../grasshopper/components/noise_gen.py',import.meta.url),'utf8');
const py = `import ast,math,json,sys
m=ast.parse(sys.stdin.read());m.body=[n for n in m.body if isinstance(n,ast.ClassDef)];scope={'math':math};exec(compile(m,'native','exec'),scope)
g=scope['VoronoiReliefNoise'](5);print(json.dumps([g._junction_blend(.2,.4,.6,a,b) for a,b in [(0,0),(.7,.2),(1,0),(1,1)]]))`;
const native = JSON.parse(execFileSync('python3',['-I','-c',py],{input:source,encoding:'utf8'}));
for (const [i,[three,four]] of [[0,0],[0.7,0.2],[1,0],[1,1]].entries()) assert.equal(native[i],blendReliefJunction(.2,.4,.6,three,four));

// A failed source build propagates its RangeError and retires the busy overlay.
const previousState = {...STATE}, oldDocument = Object.getOwnPropertyDescriptor(globalThis,'document');
const oldRaf = Object.getOwnPropertyDescriptor(globalThis,'requestAnimationFrame');
const classes = new Set<string>(), frames: FrameRequestCallback[] = [];
const overlay = {classList:{add:(name:string)=>classes.add(name),remove:(name:string)=>classes.delete(name)}};
Object.defineProperty(globalThis,'document',{configurable:true,value:{getElementById:(id:string)=>id==='genOverlay'?overlay:null}});
Object.defineProperty(globalThis,'requestAnimationFrame',{configurable:true,value:(callback:FrameRequestCallback)=>{frames.push(callback);return frames.length;}});
try {
  Object.assign(STATE,DEFAULTS,{mode:'noise',noiseType:'voronoi-relief',reliefCellSize:0,vertices:[[123]]});
  const retained = STATE.vertices;
  generateMesh(); assert(classes.has('visible'));
  frames.shift()!(0); assert(classes.has('visible'));
  assert.throws(()=>frames.shift()!(0),{name:'RangeError',message:'Relief site enumeration exceeds supported work budget'});
  assert(!classes.has('visible')); assert.equal(STATE.vertices,retained);

  Object.assign(STATE, DEFAULTS, {mode:'noise', noiseType:'simplex', resolution:16});
  generateNoiseMesh();
  const record = {vertices:STATE.vertices,cols:STATE.cols,rows:STATE.rows,genTime:STATE.genTime,
    reliefTruncatedFrom:STATE.reliefTruncatedFrom,reliefCrestClipStatus:STATE.reliefCrestClipStatus};
  Object.assign(STATE,{resolution:32,noiseType:'voronoi-relief',reliefCellSize:0});
  generateMesh(); frames.shift()!(0);
  assert.throws(()=>frames.shift()!(0),RangeError);
  assert.deepEqual({vertices:STATE.vertices,cols:STATE.cols,rows:STATE.rows,genTime:STATE.genTime,
    reliefTruncatedFrom:STATE.reliefTruncatedFrom,reliefCrestClipStatus:STATE.reliefCrestClipStatus},record);
  assert.equal(STATE.vertices, record.vertices);
  assert(!classes.has('visible'));
  for (const toolpath of [false,true]) assert.match(String(getExportSurface(toolpath)),/Noise generation failed/);
  // The refusal belongs to noise. Valid image grids and relief masters remain independent.
  STATE.mode='depthmap'; assert.notEqual(typeof getExportSurface(),'string');
  const master = await parseReliefMaster(await encodeReliefMaster({format:'meshcraft-relief',version:1,units:'in',
    cols:2,rows:2,width:1,height:1,dtype:'float64',rowOrder:'bottom-up',heightOrigin:'panel-back',
    backing:.1,stock:.75,triangulation:'tr-bl',mask:false},new Float64Array([.5,.75,.25,.6])));
  STATE.reliefMaster=master;
  const masterSurface=getExportSurface(); assert(typeof masterSurface!=='string');
  assert.equal(masterSurface.z,master.heightsIn);
  Object.assign(STATE,{mode:'noise',noiseType:'simplex'}); generateNoiseMesh();
  assert.equal(STATE.noiseGenerationError,null);
  const recovered=getExportSurface(); assert(typeof recovered!=='string');
  assert.equal(recovered.cols,32); assert.equal(recovered.rows,21);

} finally {
  Object.assign(STATE,previousState);
  if(oldDocument)Object.defineProperty(globalThis,'document',oldDocument);else Reflect.deleteProperty(globalThis,'document');
  if(oldRaf)Object.defineProperty(globalThis,'requestAnimationFrame',oldRaf);else Reflect.deleteProperty(globalThis,'requestAnimationFrame');
}
