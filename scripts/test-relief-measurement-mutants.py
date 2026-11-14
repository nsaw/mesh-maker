#!/usr/bin/env python3
"""Owned controls: output-grid geometry fails at both 80 and 1280 membrane sweeps."""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix='meshcraft-relief-measurement-') as temp:
    target = Path(temp)
    shutil.copytree(ROOT / 'src', target / 'src')
    (target / 'node_modules').symlink_to(ROOT / 'node_modules', target_is_directory=True)
    shutil.copy2(ROOT / 'package.json', target / 'package.json')
    probe = '''import assert from 'node:assert/strict';
import {DEFAULTS} from './src/state';
import {presetState} from './src/noise/presets';
import {buildNoiseSurface,noiseSurfaceParams} from './src/noise/surface';
const grids=[201,401].map(resolution=>buildNoiseSurface(noiseSurfaceParams({...DEFAULTS,...presetState('relief-pockets'),meshX:24,meshY:24,resolution,seed:5})).vertices);
let sum=0,max=0;
for(let j=0;j<201;j++)for(let i=0;i<201;i++){const e=Math.abs(grids[0][j][i]-grids[1][2*j][2*i]);sum+=e;max=Math.max(max,e);}
process.stdout.write(JSON.stringify({mean:sum/40401,max})+'\\n');
assert(sum/40401<=1.2*.005&&max<=1.2*.03,'production Pockets retained coincidence bounds');
'''
    (target / 'probe.mts').write_text(probe)
    source = target / 'src/noise/voronoi-relief.ts'
    original = source.read_text()
    command = [str(ROOT / 'node_modules/.bin/tsx'), 'probe.mts']
    positive = subprocess.run(command, cwd=target, capture_output=True, text=True, timeout=120)
    if positive.returncode:
        raise AssertionError(positive.stdout + positive.stderr)
    print('Physical geometry positive:', positive.stdout.strip())
    for sweeps in [80, 1280]:
        mutated = original.replace('Math.max(2, Math.ceil(p.meshX / CELL_MEASUREMENT_PITCH_IN) + 1)', 'cols')
        mutated = mutated.replace('Math.max(4, Math.ceil(p.meshY / CELL_MEASUREMENT_PITCH_IN) + 1)', 'rows')
        mutated = mutated.replace('const MEMBRANE_SWEEPS = 80;', 'const MEMBRANE_SWEEPS = %d;' % sweeps)
        if mutated == original:
            raise AssertionError('Output-grid mutant was not installed')
        source.write_text(mutated)
        result = subprocess.run(command, cwd=target, capture_output=True, text=True, timeout=120)
        if not result.returncode or 'AssertionError' not in result.stderr or 'production Pockets retained coincidence bounds' not in result.stderr:
            raise AssertionError('Output-grid mutation did not fail its intended gate\n' + result.stdout + result.stderr)
        print('Output-grid geometry with %d sweeps rejected:' % sweeps, result.stdout.strip())
