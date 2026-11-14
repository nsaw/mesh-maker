#!/usr/bin/env python3
"""Removed shared fields and binary crown controls must fail production regressions."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix='meshcraft-junction-mutants-') as temp:
    destination = Path(temp)
    shutil.copytree(ROOT / 'src', destination / 'src')
    (destination / 'cli').mkdir()
    shutil.copy2(ROOT / 'cli/relief-junction.spec.ts', destination / 'cli/relief-junction.spec.ts')
    (destination / 'grasshopper/components').mkdir(parents=True)
    shutil.copy2(ROOT / 'grasshopper/components/noise_gen.py', destination / 'grasshopper/components/noise_gen.py')
    for name in ['package.json', 'tsconfig.json']:
        shutil.copy2(ROOT / name, destination / name)
    (destination / 'node_modules').symlink_to(ROOT / 'node_modules', target_is_directory=True)
    path = destination / 'src/noise/voronoi-relief.ts'
    original = path.read_text()
    cases = [
        ('positive', None, None),
        ('static', r'const staticMulBlended = blendReliefJunction\([\s\S]*?junctionStatic, jnS\);',
         'const staticMulBlended = ownerMix * staticMul[ownerIdx] + (1 - ownerMix) * nbMul;'),
        ('slope', r'const slopeBlended = blendReliefJunction\([\s\S]*?junctionSlope, jnS\);',
         'const slopeBlended = ownerMix * slopeMul[ownerIdx] + (1 - ownerMix) * nbSlope;'),
        ('radius', r'const inr = blendReliefJunction\([^;]*;', 'const inr = ownerInr;'),
        ('crown', r'return smoothstep\(0, minimumSpan, width\) \* \(1 - smoothstep\(0, span, distance\)\);',
         'return width > 1e-6 ? 1 - smoothstep(0, span, distance) : 0;'),
        ('shared', r'const edgeShared = blendReliefJunction\(pairShared, junctionShared, jnS\);',
         'const edgeShared = pairShared;'),
    ]
    for name, pattern, replacement in cases:
        source = original
        if pattern:
            source, count = re.subn(pattern, replacement, source)
            if count != 1:
                raise AssertionError('Mutant pattern did not identify exactly one field: ' + name)
        path.write_text(source)
        result = subprocess.run([str(ROOT / 'node_modules/.bin/tsx'), 'cli/relief-junction.spec.ts'],
                                cwd=destination, capture_output=True, text=True, timeout=120)
        if name == 'positive':
            if result.returncode != 0:
                raise AssertionError(result.stdout + result.stderr)
        elif result.returncode == 0 or 'AssertionError' not in result.stderr or 'junction' not in result.stderr:
            raise AssertionError('Mutant did not fail a junction assertion: ' + name + '\n' + result.stdout + result.stderr)
        print(name + ': ' + ('passed' if name == 'positive' else 'rejected by junction regression'))
        if name != 'positive':
            print(next(line for line in result.stderr.splitlines() if line.startswith('AssertionError')))
