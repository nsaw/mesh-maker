#!/usr/bin/env python3
"""Independent Decimal metric oracle plus actual Python/native ordering consumers."""
import ast
from decimal import Decimal as D, localcontext
import json
import math
from pathlib import Path
import sys
import textwrap

root = Path(__file__).resolve().parent.parent
source = (root / 'grasshopper/components/noise_gen.py').read_text()
module = ast.parse(source)
module.body = [node for node in module.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))]
scope = {'math': math, 'xrange': range}
exec(compile(module, '<canonical definitions>', 'exec'), scope)
Grid = scope['_SiteGrid']
noise = scope['VoronoiReliefNoise'](7)
native = (root / 'grasshopper/components/voronoi_relief_native.py').read_text()
start = native.index('        best1 = 1.0e30')
end = native.index('        if best2 >= 1.0e30:', start)
native_loop = compile(textwrap.dedent(native[start:end]), '<native nearest loop>', 'exec')
results = []
for case in json.load(sys.stdin):
    sites = [[p['x'], p['y'], 0.0] for p in case['sites']]
    x, y = case['q']
    c, s, scale = case['c'], case['s'], case['scale']
    with localcontext() as context:
        context.prec = 400
        def distance(p):
            dx, dy = D(p[0]) - D(x), D(p[1]) - D(y)
            if scale > 1.0001:
                dx, dy = (dx * D(c) + dy * D(s)) * D(scale), -dx * D(s) + dy * D(c)
            return dx * dx + dy * dy
        ranked = sorted(range(len(sites)), key=lambda i: (distance(sites[i]), i))
        def isotropic(p):
            dx, dy = D(p[0]) - D(x), D(p[1]) - D(y)
            return dx * dx + dy * dy
        identity_rank = sorted(range(len(sites)), key=lambda i: (isotropic(sites[i]), i))
    actual = noise._nearest_three(sites, x, y, c, s, scale)
    assert list(actual[4:]) == ranked[:4], ('canonical', case, actual[4:], ranked)
    owner = Grid.from_sites(sites).nearest(x, y)
    assert owner == identity_rank[0], ('indexed owner', case, owner, identity_rank)
    environment = dict(scope, sx=[p[0] for p in sites], sy=[p[1] for p in sites],
                       site_positions=sites, site_coordinate_scale=max([1.0] + [abs(v) for p in sites for v in p[:2]]),
                       px=x, py=y, n_sites=len(sites))
    exec(native_loop, environment)
    native_rank = [environment[name] for name in ['owner', 'owner2', 'owner3', 'owner4']]
    assert native_rank == identity_rank[:4], ('native loop', case, native_rank, identity_rank)
    results.append({'rank': ranked[:4], 'isotropic': identity_rank[:4]})
json.dump(results, sys.stdout)
