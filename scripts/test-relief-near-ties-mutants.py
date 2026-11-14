#!/usr/bin/env python3
"""Rank regressions must reject rounded-distance and blanket lower-ID tie fallbacks."""
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix='meshcraft-near-tie-mutants-') as temporary:
    destination = Path(temporary)
    shutil.copytree(root / 'src', destination / 'src')
    (destination / 'cli').mkdir()
    shutil.copy2(root / 'cli/relief-near-ties.spec.ts', destination / 'cli/relief-near-ties.spec.ts')
    (destination / 'scripts').mkdir()
    shutil.copy2(root / 'scripts/test-relief-near-ties.py', destination / 'scripts/test-relief-near-ties.py')
    shutil.copytree(root / 'grasshopper/components', destination / 'grasshopper/components')
    for name in ['package.json', 'tsconfig.json']:
        shutil.copy2(root / name, destination / name)
    (destination / 'node_modules').symlink_to(root / 'node_modules')
    module = destination / 'src/noise/metric-order.ts'
    original = module.read_text()
    target = 'const order = exactMetricOrder(sites[index], sites[current], x, y, c, s, scale);'
    assert original.count(target) == 1
    for name, replacement in [('positive', target), ('rounded', 'const order = distance - currentDistance;'), ('lower-id', 'const order = 0;')]:
        module.write_text(original.replace(target, replacement))
        result = subprocess.run([str(root / 'node_modules/.bin/tsx'), 'cli/relief-near-ties.spec.ts'],
                                cwd=destination, capture_output=True, text=True, timeout=30)
        if name == 'positive':
            assert result.returncode == 0, result.stdout + result.stderr
        else:
            assert result.returncode != 0 and 'exact nearest rank fixture' in result.stderr, (name, result.stdout, result.stderr)
        print(name + ': ' + ('passed' if name == 'positive' else 'rejected by independent rank oracle'))
