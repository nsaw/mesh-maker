#! python 2
# -*- coding: utf-8 -*-
# GHPython builder — MESHCRAFT Grasshopper Node
# Runtime: IronPython 2.7 (legacy GhPython component, Rhino 9)
#
# HOW TO USE:
#   1. Open Rhino 9, run the Grasshopper command to open GH editor
#   2. Drop a GHPython component on the blank canvas
#   3. Double-click it, paste this entire script
#   4. Add two inputs to the component:
#        - run       (type: bool)
#        - save_path (type: str, optional)
#   5. Connect a Boolean Toggle to "run"
#   6. Optionally connect a Panel with a file path to "save_path"
#      (defaults to ~/Desktop/meshcraft.gh if left unconnected)
#   7. Flip the toggle to True — the .gh file is created and saved
#   8. Open the saved .gh file: File > Open in Grasshopper
#
# Inputs:  run (bool), save_path (str, optional)
# Outputs: a (str) — debug log and save status
#
# IMPORTANT: The output variable is named 'a' to match GHPython's default
# output pin. Connect a Panel to the 'a' output to see the debug log.

# TOP-LEVEL SAFETY NET: a is always set, no matter what
a = "script loaded but not yet executed"

import os
import sys
import traceback

_log = []
def _dbg(msg):
    _log.append(str(msg))

try:
    a = "checkpoint: try block entered"
    _run_val = bool(run) if run is not None else False
    if not _run_val:
        a = "run is falsy. Wire a Boolean Toggle set to True."
        raise Exception("EARLY_EXIT")

    a = "checkpoint: step 1 - importing clr"
    import clr
    import System
    import System.Drawing

    a = "checkpoint: step 1 - loading Grasshopper assembly"
    clr.AddReference("Grasshopper")
    clr.AddReference("GhPython")

    a = "checkpoint: step 1 - importing GH modules"
    import Grasshopper.Kernel as ghk
    import Grasshopper.Kernel.Special as ghs
    from GhPython.Component import ZuiPythonComponent
    from Grasshopper.Kernel import GH_ParameterSide
    from Grasshopper.Kernel.Parameters.Hints import GH_Point3dHint

    a = "checkpoint: step 2 - resolving save path"
    _sp = str(save_path).strip() if save_path is not None else ""
    if not _sp:
        _sp = os.path.join(os.path.expanduser("~"), "Desktop", "meshcraft.gh")
    if os.path.isdir(_sp) or _sp.endswith(os.sep):
        _sp = os.path.join(_sp, "meshcraft.gh")
    if not _sp.endswith(".gh"):
        _sp += ".gh"
    a = "checkpoint: save path = " + _sp

    # ── Embedded component scripts ─────────────────────────────────────────
    NOISE_SCRIPT = """#! python 2
# -*- coding: utf-8 -*-
# GHPython component script — MeshCraft | Noise
# Runtime: IronPython 2.7 (legacy GhPython component, Rhino 9)
#
# Inputs:  noise_type, seed, frequency, octaves, persistence, lacunarity,
#          distortion, gabor_angle, gabor_bw, mesh_x, mesh_y, resolution
# Outputs: z_values (list of float), cols (int), rows (int),
#          mesh_x (float passthrough), mesh_y (float passthrough)
import math

# ── Defaults ──────────────────────────────────────────────────────────────────
if noise_type  is None: noise_type  = "simplex"
if seed        is None: seed        = 0
if frequency   is None: frequency   = 0.1
if octaves     is None: octaves     = 2
if persistence is None: persistence = 0.5
if lacunarity  is None: lacunarity  = 2.0
if distortion  is None: distortion  = 0.0
if gabor_angle is None: gabor_angle = 45.0
if gabor_bw    is None: gabor_bw    = 1.5
if mesh_x      is None: mesh_x      = 36.0
if mesh_y      is None: mesh_y      = 24.0
if resolution  is None: resolution  = 96
# Voronoi-relief inputs. Two failure modes for a missing value:
#   1) the pin doesn't exist on the component → globals()[name] raises KeyError
#      (component was compiled before relief mode was added)
#   2) the pin exists but is unwired → GhPython binds the name to None (component
#      was rebuilt with relief pins but user hasn't wired them yet)
# Both must fall through to the documented default so `noise_type=='voronoi-relief'`
# never hits float(None) / int(None) downstream.
def _relief_default(name, default):
    try:
        v = globals()[name]
    except KeyError:
        return default
    return default if v is None else v

relief_cut_depth_in        = _relief_default('relief_cut_depth_in',        0.65)
relief_cell_size           = _relief_default('relief_cell_size',           1.5)
relief_jitter              = _relief_default('relief_jitter',              0.7)
relief_relax_iter          = _relief_default('relief_relax_iter',          1)
relief_polarity            = _relief_default('relief_polarity',            'domes')        # 'domes' | 'pockets'
relief_profile             = _relief_default('relief_profile',             'hemisphere')   # 'hemisphere' | 'cosine' | 'parabolic'
relief_seam_depth          = _relief_default('relief_seam_depth',          0.6)
relief_anisotropy          = _relief_default('relief_anisotropy',          0.0)
relief_anisotropy_angle    = _relief_default('relief_anisotropy_angle',    0.0)
relief_attractor_mode      = _relief_default('relief_attractor_mode',      'none')         # 'none'|'vertical'|'horizontal'|'radial'|'point'
relief_attractor_x         = _relief_default('relief_attractor_x',         0.5)
relief_attractor_y         = _relief_default('relief_attractor_y',         0.5)
relief_attractor_radius    = _relief_default('relief_attractor_radius',    0.5)
relief_attractor_falloff   = _relief_default('relief_attractor_falloff',   1.0)
relief_density_strength    = _relief_default('relief_density_strength',    0.0)
relief_intensity_strength  = _relief_default('relief_intensity_strength',  1.0)
relief_transition_softness = _relief_default('relief_transition_softness', 0.3)
relief_base_mode           = _relief_default('relief_base_mode',           'flat')         # 'flat'|'wave'
relief_cell_size_gradient  = _relief_default('relief_cell_size_gradient',  0.0)
relief_void_strength       = _relief_default('relief_void_strength',       0.0)
relief_attractor_noise     = _relief_default('relief_attractor_noise',     0.0)
relief_attractor_noise_freq= _relief_default('relief_attractor_noise_freq',0.15)
# v16: per-pixel flow anisotropy removed (it tore cell ownership — the space-warp below
# replaces it). relief_flow_anisotropy pins on old canvases are simply ignored.
relief_invert_profile      = _relief_default('relief_invert_profile',      0.0)
relief_seam_sharpness      = _relief_default('relief_seam_sharpness',      0.0)
relief_base_amp            = _relief_default('relief_base_amp',            0.0)
relief_base_freq           = _relief_default('relief_base_freq',           0.1)
relief_wall_width          = _relief_default('relief_wall_width',          0.0)
relief_density_noise       = _relief_default('relief_density_noise',       0.0)
relief_density_noise_freq  = _relief_default('relief_density_noise_freq',  0.08)
relief_pillow              = _relief_default('relief_pillow',              0.0)
relief_pillow_coverage     = _relief_default('relief_pillow_coverage',     0.6)
relief_depth_variation     = _relief_default('relief_depth_variation',     0.0)
relief_junction_lift       = _relief_default('relief_junction_lift',       0.0)
relief_crest_variation     = _relief_default('relief_crest_variation',     0.0)
relief_radial_foci_count   = _relief_default('relief_radial_foci_count',   0)
relief_radial_focus1_x     = _relief_default('relief_radial_focus1_x',     0.5)
relief_radial_focus1_y     = _relief_default('relief_radial_focus1_y',     0.25)
relief_radial_focus2_x     = _relief_default('relief_radial_focus2_x',     0.25)
relief_radial_focus2_y     = _relief_default('relief_radial_focus2_y',     0.6)
relief_radial_focus3_x     = _relief_default('relief_radial_focus3_x',     0.75)
relief_radial_focus3_y     = _relief_default('relief_radial_focus3_y',     0.8)
relief_radial_strength     = _relief_default('relief_radial_strength',     1.5)
relief_radial_falloff      = _relief_default('relief_radial_falloff',      0.3)
relief_radial_grow         = _relief_default('relief_radial_grow',         0.45)
relief_radial_warp         = _relief_default('relief_radial_warp',         0.4)
relief_radial_mode         = _relief_default('relief_radial_mode',         'rays')         # 'rays'|'rings'|'spiral'
# warp_freq for the relief sampler — mirrors `warpFreq` in TS sampleReliefParamsFromState.
# Default 0.08 matches the canonical TS relief presets; the input pin can override per-run.
relief_warp_freq           = _relief_default('relief_warp_freq',           0.08)

seed        = int(seed)
octaves     = int(octaves)
resolution  = int(resolution)
frequency   = float(frequency)
persistence = float(persistence)
lacunarity  = float(lacunarity)
distortion  = float(distortion)
gabor_angle = float(gabor_angle)
gabor_bw    = float(gabor_bw)
mesh_x      = float(mesh_x)
mesh_y      = float(mesh_y)

# ── Noise classes ─────────────────────────────────────────────────────────────

class _Mulberry32(object):
    def __init__(self, seed): self.state = int(seed) & 0xffffffff
    def next(self):
        self.state = (self.state + 0x6D2B79F5) & 0xffffffff
        r = self.state
        r = ((r ^ (r >> 15)) * (r | 1)) & 0xffffffff
        r ^= (r + (((r ^ (r >> 7)) * (r | 61)) & 0xffffffff)) & 0xffffffff
        return float((r ^ (r >> 14)) & 0xffffffff) / 4294967296.0

# BEGIN SHARED SITE GRID
class _SiteGrid(object):
    # Squared differences stay finite within this supported coordinate range.
    MAX_COORDINATE = 1e150
    EPSILON = 2.220446049250313e-16

    @staticmethod
    def _dyadic(value):
        if value != value or abs(value) == float('inf'):
            raise ValueError('Metric comparison requires finite coordinates')
        if value == 0.0:
            return (0, 0)
        mantissa, exponent = math.frexp(value)
        return (int(math.ldexp(mantissa, 53)), exponent - 53)

    @staticmethod
    def _dyadic_add(a, b):
        exponent = min(a[1], b[1])
        return ((a[0] << (a[1] - exponent)) + (b[0] << (b[1] - exponent)), exponent)

    @staticmethod
    def _dyadic_sub(a, b):
        return _SiteGrid._dyadic_add(a, (-b[0], b[1]))

    @staticmethod
    def _dyadic_mul(a, b):
        return (a[0] * b[0], a[1] + b[1])

    @staticmethod
    def exact_metric_order(a, b, x, y, c=1.0, s=0.0, scale=1.0):
        if a[0] == b[0] and a[1] == b[1]:
            return 0
        dyadic = _SiteGrid._dyadic
        add = _SiteGrid._dyadic_add
        sub = _SiteGrid._dyadic_sub
        mul = _SiteGrid._dyadic_mul
        ax, ay = dyadic(a[0]), dyadic(a[1])
        ux, uy = sub(dyadic(b[0]), ax), sub(dyadic(b[1]), ay)
        vx = sub(mul((2, 0), sub(dyadic(x), ax)), ux)
        vy = sub(mul((2, 0), sub(dyadic(y), ay)), uy)
        if scale > 1.0001:
            dc, ds, dk = dyadic(c), dyadic(s), dyadic(scale)
            def transform(px, py):
                return mul(add(mul(px, dc), mul(py, ds)), dk), sub(mul(py, dc), mul(px, ds))
            u, v = transform(ux, uy), transform(vx, vy)
        else:
            u, v = (ux, uy), (vx, vy)
        sign = add(mul(u[0], v[0]), mul(u[1], v[1]))[0]
        return -1 if sign < 0 else 1 if sign > 0 else 0

    @staticmethod
    def ordering(sites, x, y, cos_a=1.0, sin_a=0.0, scale=1.0, squared=False, coordinate_scale=None):
        if coordinate_scale is None:
            coordinate_scale = max([1.0] + [abs(v) for p in sites for v in p[:2]])
        factor = 1.0 if scale <= 1.0001 else max(1.0, abs(cos_a) + abs(sin_a)) * max(1.0, abs(scale))
        magnitude = max(1.0, coordinate_scale, abs(x), abs(y)) * factor
        error = 256 * _SiteGrid.EPSILON * magnitude
        def precedes(index, current, distance, current_distance):
            if current < 0 or current_distance == float('inf'):
                return True
            difference = distance - current_distance
            guard = error * (2 * max(1.0, distance, current_distance) + error) if squared else error
            if difference < -guard:
                return True
            if difference > guard:
                return False
            order = _SiteGrid.exact_metric_order(sites[index], sites[current], x, y, cos_a, sin_a, scale)
            return order < 0 or (order == 0 and index < current)
        return precedes

    def __init__(self, sites, spacing, bounds=None):
        self.sites = sites
        if bounds is None:
            if sites:
                xs = [p[0] for p in sites]
                ys = [p[1] for p in sites]
                bounds = (min(xs), min(ys), max(xs), max(ys))
            else:
                bounds = (0.0, 0.0, 0.0, 0.0)
        if any(v != v or abs(v) > self.MAX_COORDINATE for v in bounds) or spacing != spacing or spacing <= 0 or spacing == float('inf'):
            raise ValueError('Site index bounds or spacing exceed supported numeric range')
        self.min_x, self.min_y, self.max_x, self.max_y = bounds
        self.coordinate_scale = max([1.0] + [abs(v) for v in bounds])
        width = self.max_x - self.min_x
        height = self.max_y - self.min_y
        if width < 0 or height < 0:
            raise ValueError('Site index bounds are reversed')
        self.spacing = max(spacing, width / 4096.0, height / 4096.0)
        self.columns = max(1, int(math.floor(width / self.spacing)) + 1)
        self.rows = max(1, int(math.floor(height / self.spacing)) + 1)
        self.buckets = {}
        for i in range(len(sites)):
            self.add(i)

    @classmethod
    def from_sites(cls, sites, bounds=None):
        if not sites:
            return cls(sites, 1.0)
        xs = [p[0] for p in sites]
        ys = [p[1] for p in sites]
        measured = (min(xs), min(ys), max(xs), max(ys))
        bounds = bounds if bounds is not None else measured
        width = measured[2] - measured[0]
        height = measured[3] - measured[1]
        spacing = math.sqrt(width) * math.sqrt(height) / math.sqrt(len(sites))
        if spacing <= 0:
            spacing = max(width, height) / len(sites) or 1.0
        return cls(sites, spacing, bounds)

    def _column(self, x):
        return max(0, min(self.columns - 1, int(math.floor((x - self.min_x) / self.spacing))))

    def _row(self, y):
        return max(0, min(self.rows - 1, int(math.floor((y - self.min_y) / self.spacing))))

    def add(self, index):
        p = self.sites[index]
        if any(v != v or abs(v) > self.MAX_COORDINATE for v in p[:2]):
            raise ValueError('Site coordinates exceed supported numeric range')
        if not (self.min_x <= p[0] <= self.max_x and self.min_y <= p[1] <= self.max_y):
            raise ValueError('Site lies outside index bounds')
        key = (self._column(p[0]), self._row(p[1]))
        self.buckets.setdefault(key, []).append(index)

    def move(self, index, x, y):
        if not (self.min_x <= x <= self.max_x and self.min_y <= y <= self.max_y):
            raise ValueError('Site move lies outside index bounds')
        p = self.sites[index]
        self.buckets[(self._column(p[0]), self._row(p[1]))].remove(index)
        self.coordinate_scale = max(self.coordinate_scale, abs(x), abs(y))
        p[0] = x
        p[1] = y
        self.add(index)

    def has_within(self, x, y, radius, exclude=-1):
        if any(v != v or abs(v) > self.MAX_COORDINATE for v in [x, y, radius]) or radius < 0:
            raise ValueError('Site query coordinates or radius exceed supported numeric range')
        if not self.sites:
            return False
        radius2 = radius * radius
        margin = 16 * self.EPSILON * max(self.coordinate_scale, abs(x), abs(y), radius)
        for j in range(self._row(y - radius - margin), self._row(y + radius + margin) + 1):
            for i in range(self._column(x - radius - margin), self._column(x + radius + margin) + 1):
                for index in self.buckets.get((i, j), ()):
                    if index == exclude:
                        continue
                    dx = self.sites[index][0] - x
                    dy = self.sites[index][1] - y
                    if dx * dx + dy * dy < radius2:
                        return True
        return False

    def within_radius(self, x, y, radius, cos_a=1.0, sin_a=0.0, scale=1.0):
        if radius != radius or radius < 0 or radius > self.MAX_COORDINATE:
            raise ValueError('Site radius exceeds supported numeric range')
        result = []
        margin = 16 * self.EPSILON * max(self.coordinate_scale, abs(x), abs(y), radius)
        isotropic = scale <= 1.0001
        for j in range(self._row(y - radius - margin), self._row(y + radius + margin) + 1):
            for i in range(self._column(x - radius - margin), self._column(x + radius + margin) + 1):
                for index in self.buckets.get((i, j), ()):
                    dx = x - self.sites[index][0]
                    dy = y - self.sites[index][1]
                    xr = dx * cos_a + dy * sin_a
                    yr = -dx * sin_a + dy * cos_a
                    d = math.sqrt(dx * dx + dy * dy) if isotropic else math.sqrt((xr * scale) ** 2 + yr * yr)
                    if d < radius:
                        result.append((index, d))
        return sorted(result, key=lambda item: item[0])

    def bisector_distance(self, x, y, owner, index, cos_a=1.0, sin_a=0.0, scale=1.0):
        dx = self.sites[index][0] - self.sites[owner][0]
        dy = self.sites[index][1] - self.sites[owner][1]
        qx = x - self.sites[owner][0]; qy = y - self.sites[owner][1]
        if scale > 1.0001:
            sx = (dx * cos_a + dy * sin_a) * scale
            dy = -dx * sin_a + dy * cos_a; dx = sx
            tx = (qx * cos_a + qy * sin_a) * scale
            qy = -qx * sin_a + qy * cos_a; qx = tx
        separation = math.hypot(dx, dy)
        if separation == 0.0:
            return float('inf')  # Coincident IDs retain field weights, but define no plane.
        return max(0.0, separation / 2.0 - qx * (dx / separation) - qy * (dy / separation))

    def boundary_distance(self, x, y, owner, nearest, bound, cos_a=1.0, sin_a=0.0, scale=1.0):
        return self.boundary_neighborhood(x, y, owner, nearest, bound, cos_a, sin_a, scale)[0]

    def boundary_neighborhood(self, x, y, owner, nearest, bound, cos_a=1.0, sin_a=0.0, scale=1.0, support_radius=0.0):
        margin = 64 * self.EPSILON * max(self.coordinate_scale, abs(x), abs(y), nearest, bound) * max(1.0, scale)
        candidates = self.within_radius(x, y, max(support_radius, nearest + 2 * bound + margin), cos_a, sin_a, scale)
        for index, distance in candidates:
            if index == owner:
                continue
            plane = self.bisector_distance(x, y, owner, index, cos_a, sin_a, scale)
            bound = min(bound, plane)
        return bound, candidates

    def nearest(self, x, y, distance_limit=float('inf')):
        if x != x or y != y or abs(x) > self.MAX_COORDINATE or abs(y) > self.MAX_COORDINATE:
            raise ValueError('Site query coordinates exceed supported numeric range')
        if distance_limit != distance_limit or distance_limit < 0:
            raise ValueError('Site index distance limit must be nonnegative')
        if not self.sites:
            return 0
        cx = self._column(x)
        cy = self._row(y)
        best = 0
        best_d = distance_limit
        have_owner = False
        precedes = self.ordering(self.sites, x, y, squared=True, coordinate_scale=self.coordinate_scale)
        # Distance to the occupied bounds on the perpendicular axis strengthens the bound
        # for collinear populations and warped queries outside the board.
        dx_bounds = max(0.0, self.min_x - x, x - self.max_x)
        dy_bounds = max(0.0, self.min_y - y, y - self.max_y)
        ring = 0
        while ring < max(self.columns, self.rows):
            left = max(0, cx - ring)
            right = min(self.columns - 1, cx + ring)
            bottom = max(0, cy - ring)
            top = min(self.rows - 1, cy + ring)
            keys = []
            if ring == 0:
                keys.append((cx, cy))
            else:
                if cy - ring >= 0:
                    keys.extend((i, cy - ring) for i in range(left, right + 1))
                if cy + ring < self.rows:
                    keys.extend((i, cy + ring) for i in range(left, right + 1))
                y0 = max(0, cy - ring + 1)
                y1 = min(self.rows - 1, cy + ring - 1)
                if cx - ring >= 0:
                    keys.extend((cx - ring, j) for j in range(y0, y1 + 1))
                if cx + ring < self.columns:
                    keys.extend((cx + ring, j) for j in range(y0, y1 + 1))
            for key in keys:
                for index in self.buckets.get(key, ()):
                    dx = self.sites[index][0] - x
                    dy = self.sites[index][1] - y
                    d = dx * dx + dy * dy
                    # The optional cap admits candidates by the legacy strict Float
                    # predicate. Exact ranking applies only after this eligibility test.
                    if not d < distance_limit:
                        continue
                    if not have_owner:
                        best_d = d
                        best = index
                        have_owner = True
                    elif precedes(index, best, d, best_d):
                        best_d = d
                        best = index
            if left == 0 and right == self.columns - 1 and bottom == 0 and top == self.rows - 1:
                return best
            bounds = []
            if left > 0:
                bounds.append(max(0.0, x - (self.min_x + left * self.spacing)) ** 2 + dy_bounds * dy_bounds)
            if right < self.columns - 1:
                bounds.append(max(0.0, self.min_x + (right + 1) * self.spacing - x) ** 2 + dy_bounds * dy_bounds)
            if bottom > 0:
                bounds.append(max(0.0, y - (self.min_y + bottom * self.spacing)) ** 2 + dx_bounds * dx_bounds)
            if top < self.rows - 1:
                bounds.append(max(0.0, self.min_y + (top + 1) * self.spacing - y) ** 2 + dx_bounds * dx_bounds)
            # Strict inequality includes lower-index sites tied in an unvisited bucket.
            error = 16 * self.EPSILON * max(self.coordinate_scale, abs(x), abs(y))
            tolerance = error * (2 * math.sqrt(best_d) + error) + 16 * self.EPSILON * max(1.0, best_d)
            if min(bounds) > best_d + tolerance:
                return best
            ring += 1
        return best

    def nearest_four(self, x, y, cos_a=1.0, sin_a=0.0, scale=1.0):
        if x != x or y != y or abs(x) > self.MAX_COORDINATE or abs(y) > self.MAX_COORDINATE:
            raise ValueError('Site query coordinates exceed supported numeric range')
        cx = self._column(x)
        cy = self._row(y)
        f1 = float('inf'); f2 = float('inf'); f3 = float('inf'); f4 = float('inf')
        idx = 0; idx2 = -1; idx3 = -1; idx4 = -1
        isotropic = scale <= 1.0001
        precedes = self.ordering(self.sites, x, y, cos_a, sin_a, scale, coordinate_scale=self.coordinate_scale)
        factor = 1.0 if isotropic else max(1.0, abs(cos_a) + abs(sin_a)) * max(1.0, abs(scale))
        error = 256 * self.EPSILON * max(1.0, self.coordinate_scale, abs(x), abs(y)) * factor
        # Rotation is supplied as cos/sin. Account for its rounded norm in pruning.
        minimum_scale = 1.0 if isotropic else min(1.0, abs(scale)) * math.hypot(cos_a, sin_a)
        # Distance to the occupied bounds on the perpendicular axis strengthens the bound
        # for collinear populations and warped queries outside the board.
        dx_bounds = max(0.0, self.min_x - x, x - self.max_x)
        dy_bounds = max(0.0, self.min_y - y, y - self.max_y)
        ring = 0
        while ring < max(self.columns, self.rows):
            left = max(0, cx - ring)
            right = min(self.columns - 1, cx + ring)
            bottom = max(0, cy - ring)
            top = min(self.rows - 1, cy + ring)
            keys = []
            if ring == 0:
                keys.append((cx, cy))
            else:
                if cy - ring >= 0:
                    keys.extend((i, cy - ring) for i in range(left, right + 1))
                if cy + ring < self.rows:
                    keys.extend((i, cy + ring) for i in range(left, right + 1))
                y0 = max(0, cy - ring + 1)
                y1 = min(self.rows - 1, cy + ring - 1)
                if cx - ring >= 0:
                    keys.extend((cx - ring, j) for j in range(y0, y1 + 1))
                if cx + ring < self.columns:
                    keys.extend((cx + ring, j) for j in range(y0, y1 + 1))
            for key in keys:
                for index in self.buckets.get(key, ()):
                    dx = self.sites[index][0] - x
                    dy = self.sites[index][1] - y
                    if isotropic:
                        d = math.sqrt(dx * dx + dy * dy)
                    else:
                        xr = dx * cos_a + dy * sin_a
                        yr = -dx * sin_a + dy * cos_a
                        d = math.sqrt((xr * scale) ** 2 + yr * yr)
                    if precedes(index, idx, d, f1): f4 = f3; idx4 = idx3; f3 = f2; idx3 = idx2; f2 = f1; idx2 = idx; f1 = d; idx = index
                    elif precedes(index, idx2, d, f2): f4 = f3; idx4 = idx3; f3 = f2; idx3 = idx2; f2 = d; idx2 = index
                    elif precedes(index, idx3, d, f3): f4 = f3; idx4 = idx3; f3 = d; idx3 = index
                    elif precedes(index, idx4, d, f4): f4 = d; idx4 = index
            if left == 0 and right == self.columns - 1 and bottom == 0 and top == self.rows - 1:
                break
            bounds = []
            if left > 0:
                bounds.append(max(0.0, x - (self.min_x + left * self.spacing)) ** 2 + dy_bounds * dy_bounds)
            if right < self.columns - 1:
                bounds.append(max(0.0, self.min_x + (right + 1) * self.spacing - x) ** 2 + dy_bounds * dy_bounds)
            if bottom > 0:
                bounds.append(max(0.0, y - (self.min_y + bottom * self.spacing)) ** 2 + dx_bounds * dx_bounds)
            if top < self.rows - 1:
                bounds.append(max(0.0, self.min_y + (top + 1) * self.spacing - y) ** 2 + dx_bounds * dx_bounds)
            # Strict inequality retains tied lower-index sites in unvisited buckets.
            if math.sqrt(min(bounds)) * minimum_scale > f4 + error + 16 * self.EPSILON * max(1.0, f4):
                break
            ring += 1
        if f2 == float('inf'): idx2 = -1
        if f3 == float('inf'): idx3 = -1
        if f4 == float('inf'): idx4 = -1
        return f1, f2, f3, f4, idx, idx2, idx3, idx4
# END SHARED SITE GRID

class SimplexNoise(object):
    GRAD3 = [[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],
             [1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1]]
    def __init__(self, seed=0):
        p = list(range(256))
        rng = _Mulberry32(seed)
        rand = rng.next
        for i in range(255, 0, -1):
            j = int(rand() * (i + 1))
            p[i], p[j] = p[j], p[i]
        self.perm = [p[i & 255] for i in range(512)]
    def _sr(self, s):
        x = math.sin(s) * 10000.0; return x - math.floor(x)
    def _dot(self, g, x, y):
        return g[0]*x + g[1]*y
    def noise(self, xin, yin):
        F2 = 0.5*(math.sqrt(3.0)-1.0); G2 = (3.0-math.sqrt(3.0))/6.0
        s = (xin+yin)*F2
        i = int(math.floor(xin+s)); j = int(math.floor(yin+s))
        t = (i+j)*G2; x0 = xin-(i-t); y0 = yin-(j-t)
        i1 = 1 if x0 > y0 else 0; j1 = 0 if x0 > y0 else 1
        x1 = x0-i1+G2; y1 = y0-j1+G2
        x2 = x0-1.0+2.0*G2; y2 = y0-1.0+2.0*G2
        ii = i & 255; jj = j & 255
        gi0 = self.perm[ii+self.perm[jj]] % 12
        gi1 = self.perm[ii+i1+self.perm[jj+j1]] % 12
        gi2 = self.perm[ii+1+self.perm[jj+1]] % 12
        n0 = n1 = n2 = 0.0
        t0 = 0.5-x0*x0-y0*y0
        if t0 >= 0: t0 *= t0; n0 = t0*t0*self._dot(self.GRAD3[gi0],x0,y0)
        t1 = 0.5-x1*x1-y1*y1
        if t1 >= 0: t1 *= t1; n1 = t1*t1*self._dot(self.GRAD3[gi1],x1,y1)
        t2 = 0.5-x2*x2-y2*y2
        if t2 >= 0: t2 *= t2; n2 = t2*t2*self._dot(self.GRAD3[gi2],x2,y2)
        return 70.0*(n0+n1+n2)


class PerlinNoise(object):
    def __init__(self, seed=0):
        perm = list(range(256))
        for i in range(255, 0, -1):
            x = math.sin(seed+i)*10000.0
            j = min(int((x-math.floor(x))*(i+1)), i)
            perm[i], perm[j] = perm[j], perm[i]
        self.p = [perm[i % 256] for i in range(512)]
    def _fade(self, t): return t*t*t*(t*(t*6.0-15.0)+10.0)
    def _lerp(self, t, a, b): return a+t*(b-a)
    def _grad(self, h, x, y):
        h = h & 15; u = x if h < 8 else y
        v = y if h < 4 else (x if (h == 12 or h == 14) else 0.0)
        return (u if (h&1)==0 else -u)+(v if (h&2)==0 else -v)
    def noise(self, x, y):
        X = int(math.floor(x)) & 255; Y = int(math.floor(y)) & 255
        x -= math.floor(x); y -= math.floor(y)
        u = self._fade(x); v = self._fade(y)
        A = self.p[X]+Y; AA = self.p[A]; AB = self.p[A+1]
        B = self.p[X+1]+Y; BA = self.p[B]; BB = self.p[B+1]
        return self._lerp(v,
            self._lerp(u, self._grad(self.p[AA],x,y),   self._grad(self.p[BA],x-1,y)),
            self._lerp(u, self._grad(self.p[AB],x,y-1), self._grad(self.p[BB],x-1,y-1)))


class ValueNoise(object):
    def __init__(self, seed=0):
        perm = list(range(256))
        for i in range(255, 0, -1):
            x = math.sin(seed+i)*10000.0
            j = min(int((x-math.floor(x))*(i+1)), i)
            perm[i], perm[j] = perm[j], perm[i]
        self.p = [perm[i % 256] for i in range(512)]
        self.values = [0.0]*256
        for i in range(256):
            x = math.sin(seed*1000.0+i*7.13)*10000.0
            self.values[i] = (x-math.floor(x))*2.0-1.0
    def _fade(self, t): return t*t*t*(t*(t*6.0-15.0)+10.0)
    def noise(self, x, y):
        X = int(math.floor(x)) & 255; Y = int(math.floor(y)) & 255
        fx = x-math.floor(x); fy = y-math.floor(y)
        u = self._fade(fx); v = self._fade(fy)
        aa = self.values[(self.p[X]+Y) & 255]
        ba = self.values[(self.p[X+1]+Y) & 255]
        ab = self.values[(self.p[X]+Y+1) & 255]
        bb = self.values[(self.p[X+1]+Y+1) & 255]
        return (1.0-v)*((1.0-u)*aa+u*ba)+v*((1.0-u)*ab+u*bb)


class OpenSimplex2Noise(object):
    def __init__(self, seed=0):
        self.grad2 = [[math.cos((i/24.0)*2.0*math.pi),
                       math.sin((i/24.0)*2.0*math.pi)] for i in range(24)]
        p = list(range(256))
        for i in range(255, 0, -1):
            x = math.sin(seed+i)*10000.0
            j = min(int((x-math.floor(x))*(i+1)), i)
            p[i], p[j] = p[j], p[i]
        self.perm = [p[i & 255] for i in range(512)]
    def noise(self, x, y):
        F2 = 0.3660254037844386; G2 = 0.21132486540518713
        s = (x+y)*F2; i = int(math.floor(x+s)); j = int(math.floor(y+s))
        t = (i+j)*G2; x0 = x-(i-t); y0 = y-(j-t)
        i1 = 1 if x0 > y0 else 0; j1 = 0 if x0 > y0 else 1
        x1 = x0-i1+G2; y1 = y0-j1+G2
        x2 = x0-1.0+2.0*G2; y2 = y0-1.0+2.0*G2
        ii = i & 255; jj = j & 255
        gi0 = self.perm[ii+self.perm[jj]] % 24
        gi1 = self.perm[ii+i1+self.perm[jj+j1]] % 24
        gi2 = self.perm[ii+1+self.perm[jj+1]] % 24
        val = 0.0
        a0 = 0.5-x0*x0-y0*y0
        if a0 > 0: a0 *= a0; val += a0*a0*(self.grad2[gi0][0]*x0+self.grad2[gi0][1]*y0)
        a1 = 0.5-x1*x1-y1*y1
        if a1 > 0: a1 *= a1; val += a1*a1*(self.grad2[gi1][0]*x1+self.grad2[gi1][1]*y1)
        a2 = 0.5-x2*x2-y2*y2
        if a2 > 0: a2 *= a2; val += a2*a2*(self.grad2[gi2][0]*x2+self.grad2[gi2][1]*y2)
        return val*99.20453188556945


class RidgedNoise(object):
    def __init__(self, seed=0): self.base = SimplexNoise(seed)
    def noise(self, x, y): return (1.0-abs(self.base.noise(x,y)))*2.0-1.0


class BillowNoise(object):
    def __init__(self, seed=0): self.base = SimplexNoise(seed)
    def noise(self, x, y): return abs(self.base.noise(x,y))*2.0-1.0
    def fbm(self, x, y, octs, pers, lac):
        val = 0.0; amp = 1.0; freq = 1.0; mx = 0.0
        for i in range(octs):
            val += abs(self.base.noise(x*freq, y*freq))*amp
            mx += amp; amp *= pers; freq *= lac
        return (val/mx)*2.0-1.0


class HybridMultifractal(object):
    def __init__(self, seed=0): self.base = SimplexNoise(seed)
    def noise(self, x, y): return self.base.noise(x, y)
    def fbm(self, x, y, octs, pers, lac):
        result = (self.base.noise(x,y)+1.0)*0.5
        weight = result; amp = pers; freq = lac
        for i in range(1, octs):
            weight = min(weight, 1.0)
            sig = (self.base.noise(x*freq, y*freq)+1.0)*0.5
            result += sig*amp*weight; weight *= sig; amp *= pers; freq *= lac
        return result*2.0-1.0


class HeteroTerrain(object):
    def __init__(self, seed=0): self.base = SimplexNoise(seed)
    def noise(self, x, y): return self.base.noise(x, y)
    def fbm(self, x, y, octs, pers, lac):
        result = self.base.noise(x, y)
        weight = max(0.0, min(1.0, (result+1.0)*0.5))
        amp = pers; freq = lac
        for i in range(1, octs):
            sig = self.base.noise(x*freq, y*freq)*amp
            result += sig*weight
            weight = max(0.0, min(1.0, (result+1.0)*0.5))
            freq *= lac; amp *= pers
        return result


class DomainWarpNoise(object):
    def __init__(self, seed=0):
        self.base = SimplexNoise(seed); self.warp = SimplexNoise(seed+31)
    def noise(self, x, y):
        qx = self.warp.noise(x, y); qy = self.warp.noise(x+5.2, y+1.3)
        return self.base.noise(x+4.0*qx, y+4.0*qy)
    def fbm(self, x, y, octs, pers, lac):
        qx = self.warp.noise(x, y); qy = self.warp.noise(x+5.2, y+1.3)
        rx = self.warp.noise(x+4.0*qx+1.7, y+4.0*qy+9.2)
        ry = self.warp.noise(x+4.0*qx+8.3, y+4.0*qy+2.8)
        wx = x+4.0*rx; wy = y+4.0*ry
        val = 0.0; amp = 1.0; freq = 1.0; mx = 0.0
        for i in range(octs):
            val += self.base.noise(wx*freq, wy*freq)*amp
            mx += amp; amp *= pers; freq *= lac
        return val/mx


class _Cellular(object):
    @staticmethod
    def avalanche(value):
        value &= 0xffffffff
        h = ((value ^ (value >> 16)) * 0x7feb352d) & 0xffffffff
        h = ((h ^ (h >> 15)) * 0x846ca68b) & 0xffffffff
        return (h ^ (h >> 16)) & 0xffffffff
    @staticmethod
    def hash01(x, y, seed):
        h = _Cellular.avalanche((int(seed) & 0xffffffff) ^ 0x9e3779b9)
        h = _Cellular.avalanche(h + int(x) * 0x85ebca6b)
        h = _Cellular.avalanche(h + (int(x) // 4294967296) * 0x9e3779b1)
        h = _Cellular.avalanche(h + int(y) * 0xc2b2ae35)
        h = _Cellular.avalanche(h + (int(y) // 4294967296) * 0x27d4eb2d)
        return float(h) / 4294967296.0
    @staticmethod
    def site(x, y, seed, jitter):
        seed32 = int(seed) & 0xffffffff
        return (x + 0.5 + (_Cellular.hash01(x, y, seed32) - 0.5) * jitter,
                y + 0.5 + (_Cellular.hash01(x, y, (seed32 + 1013) & 0xffffffff) - 0.5) * jitter)
    @staticmethod
    def distances(x, y, seed, jitter, metric):
        if x != x or y != y or abs(x) > 9007199254740987 or abs(y) > 9007199254740987 or jitter != jitter or jitter < 0 or jitter > 1:
            raise ValueError('Cellular samples require finite coordinates and jitter in [0, 1]')
        cx = int(math.floor(x)); cy = int(math.floor(y))
        f1 = float('inf'); f2 = float('inf'); radius = 0
        while True:
            for i in range(-radius, radius + 1):
                for j in range(-radius, radius + 1):
                    if radius and abs(i) != radius and abs(j) != radius: continue
                    px, py = _Cellular.site(cx + i, cy + j, seed, jitter)
                    dx = abs(x - px); dy = abs(y - py)
                    d = dx + dy if metric == 'manhattan' else max(dx, dy) if metric == 'chebyshev' else math.hypot(dx, dy)
                    if d < f1: f2 = f1; f1 = d
                    elif d < f2: f2 = d
            outside = min(x - (cx - radius), cx + radius + 1 - x,
                          y - (cy - radius), cy + radius + 1 - y)
            if outside >= f2: return (f1, f2)
            radius += 1


class VoronoiNoise(object):
    def __init__(self, seed=0, jitter=1.0, metric='euclidean'):
        self.seed = seed; self.jitter = jitter; self.metric = metric
    def noise(self, x, y):
        return 1.0 - _Cellular.distances(x, y, self.seed, self.jitter, self.metric)[0] * 2.0


class WorleyNoise(VoronoiNoise):
    def noise(self, x, y):
        f1, f2 = _Cellular.distances(x, y, self.seed, self.jitter, self.metric)
        return min((f2 - f1) * 1.5, 1.0) * 2.0 - 1.0


class GaborNoise(object):
    def __init__(self, seed=0, angle=45.0, bw=1.5):
        self.seed = seed
        a = angle*math.pi/180.0
        self.cosA = math.cos(a); self.sinA = math.sin(a); self.bw2 = bw*bw
    def _sr(self, s): x = math.sin(s)*10000.0; return x-math.floor(x)
    def _hash(self, x, y):
        return int(math.floor(self._sr(x*374761393.0+y*668265263.0+self.seed)*10000.0))
    def noise(self, x, y):
        cx = int(math.floor(x)); cy = int(math.floor(y))
        val = 0.0; piBw2 = math.pi*self.bw2; twoPi = 2.0*math.pi
        for di in range(-1, 2):
            for dj in range(-1, 2):
                nx = cx+di; ny = cy+dj; h = self._hash(nx, ny)
                nk = 3+(h % 4)
                for k in range(nk):
                    ks = h+k*7; kx = nx+self._sr(ks); ky = ny+self._sr(ks+1)
                    phase = self._sr(ks+2)*twoPi
                    dx = x-kx; dy = y-ky; r2 = dx*dx+dy*dy
                    if r2 > 4.0: continue
                    proj = dx*self.cosA+dy*self.sinA
                    val += math.exp(-piBw2*r2)*math.cos(twoPi*proj+phase)
        return max(-1.0, min(1.0, val*0.5))


class WaveletNoise(object):
    SIZE = 128
    def __init__(self, seed=0):
        n = self.SIZE; self.tile = [0.0]*(n*n)
        base = SimplexNoise(seed); scale = 4.0/n; seedOff = seed*100.0
        for j in range(n):
            for i in range(n):
                val = 0.0; amp = 0.5; freq = scale; total = 0.0
                for o in range(4):
                    val += base.noise(i*freq+seedOff, j*freq+seedOff+500.0)*amp
                    total += amp; amp *= 0.5; freq *= 2.0
                self.tile[j*n+i] = val/total
    def noise(self, x, y):
        n = self.SIZE
        tx = (((x * 8) % n)+n) % n; ty = (((y * 8) % n)+n) % n
        ix = int(math.floor(tx)) & (n-1); iy = int(math.floor(ty)) & (n-1)
        fx = tx-math.floor(tx); fy = ty-math.floor(ty)
        u = fx*fx*(3.0-2.0*fx); v = fy*fy*(3.0-2.0*fy)
        i00 = self.tile[iy*n+ix]
        i10 = self.tile[iy*n+((ix+1)&(n-1))]
        i01 = self.tile[((iy+1)&(n-1))*n+ix]
        i11 = self.tile[((iy+1)&(n-1))*n+((ix+1)&(n-1))]
        return (1.0-v)*((1.0-u)*i00+u*i10)+v*((1.0-u)*i01+u*i11)


# ── Voronoi Relief (grid-aware, not stateless per-pixel) ──────────────────────
# 3D Voronoi cell relief — domed/pocketed cells with deep V-seams.
# Mirrors src/noise/voronoi-relief.ts. Per-cell radius from mean F1 inside the cell.
# Skip domain warp; relief sampler handles its own anisotropy.
# (Class docstring is intentionally a comment, not a triple-quoted string, so this
#  block can be embedded byte-equivalently inside the NOISE_SCRIPT triple-quoted
#  literal in grasshopper/builder/meshcraft_builder.py.)
class VoronoiReliefNoise(object):
    def __init__(self, seed=0):
        self._prng_state = int(seed) & 0xffffffff
        self.wave = SimplexNoise(seed + 17)
    def _rand(self):
        # mulberry32 — byte-equivalent to the TS sampler so the same seed produces the
        # same site layout in both the browser and Grasshopper. The previous sin-based
        # _sr() drifted from the TS mulberry32 sequence even with the same seed.
        self._prng_state = (self._prng_state + 0x6D2B79F5) & 0xffffffff
        r = self._prng_state
        r = (((r ^ (r >> 15)) * (r | 1)) & 0xffffffff)
        r ^= ((r + (((r ^ (r >> 7)) * (r | 61)) & 0xffffffff)) & 0xffffffff)
        return float((r ^ (r >> 14)) & 0xffffffff) / 4294967296.0
    def _smoothstep(self, e0, e1, x):
        if e1 <= e0: return 0.0 if x < e0 else 1.0
        t = (x - e0) / (e1 - e0)
        if t < 0.0: t = 0.0
        elif t > 1.0: t = 1.0
        return t * t * (3.0 - 2.0 * t)
    def _junction_blend(self, pair, neighborhood, support):
        if support == 0.0: return pair
        return (1.0 - support) * pair + support * neighborhood
    def _junction_fields(self, candidates, nearest, *fields):
        if nearest != nearest or nearest < 0 or nearest == float('inf'):
            raise ValueError('Junction nearest distance must be finite and nonnegative')
        weight_sum = 0.0; sums = [0.0 for field in fields]
        for candidate, distance in candidates:
            ratio = distance / max(nearest, 1e-9)
            weight = (1.0 - self._smoothstep(2.0 / 0.98 - 1.0, 2.08, ratio)) ** 2
            if weight == 0.0:
                continue
            weight_sum += weight
            for i in range(len(fields)):
                sums[i] += weight * (fields[i](candidate) if callable(fields[i]) else fields[i][candidate])
        if not weight_sum > 0.0 or any(v != v or abs(v) == float('inf') for v in sums):
            raise ValueError('Junction support must have positive finite weights and fields')
        return tuple(value / weight_sum for value in sums)
    def _crown_weight(self, width, distance, minimum_span):
        span = max(width, minimum_span)
        return self._smoothstep(0.0, minimum_span, width) * (1.0 - self._smoothstep(0.0, span, distance))
    def _edge_hash01(self, a, b, seed):
        # v21 per-EDGE hash. ORDERED (a, b) gives each SIDE of a shared ridge its own
        # value (wall asymmetry); pass (min, max) for a value both sides agree on.
        return self._cell_hash01(((a + 1) * 7919 + b + 1) & 0xffffffff, seed)
    def _smootherstep(self, e0, e1, x):
        # Quintic smootherstep — zero first AND second derivatives at both edges (G2).
        if e1 <= e0:
            return 0.0 if x < e0 else 1.0
        t = (x - e0) / (e1 - e0)
        if t < 0.0: t = 0.0
        elif t > 1.0: t = 1.0
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
    def _cell_hash01(self, idx, seed):
        # Deterministic per-cell hash in [0, 1) from the owning site index — drives which
        # cells get pillowed floors. Mirrors cellHash01 in the TS sampler.
        h = (((idx + 1) * 374761393) + ((seed & 0xffffffff) * 668265263)) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        return float((h ^ (h >> 16)) & 0xffffffff) / 4294967296.0
    def _attractor_mask(self, mode, u, v, ax, ay, radius, falloff):
        if mode == 'none': return 1.0
        if mode == 'vertical':
            # attractorY anchors the peak: 0 = bottom of viewport (lafabrica panel orientation),
            # 1 = top, 0.5 = middle band. Falloff sharpens or broadens the gradient.
            dy = abs(v - ay)
            return pow(max(0.0, 1.0 - dy), max(0.05, falloff))
        if mode == 'horizontal':
            dx = abs(u - ax)
            return pow(max(0.0, 1.0 - dx), max(0.05, falloff))
        dx = u - ax; dy = v - ay
        d = math.sqrt(dx * dx + dy * dy)
        r = max(0.001, radius)
        # Falloff shapes the curve for radial/point modes too: < 1 broadens, > 1 sharpens.
        shaped = max(0.05, falloff)
        if mode == 'radial':
            return pow(1.0 - self._smoothstep(r * 0.5, r, d), shaped)
        return pow(self._smoothstep(r * 0.5, r, d), shaped)  # 'point'
    # (_dome removed with the F2-F1 algorithm — profile is now a falloff curve applied to
    # the normalized F2-F1 differential inside sample_grid, not a per-site radial profile.)
    SITE_COUNT_MAX = 4096
    LOCAL_DENSITY_MAX = 4.0
    # Output clamp magnitude. Used with explicit negative sign at carve sites.
    OUTPUT_HEIGHT_CLAMP = 1.05
    # v16 flow-warp + v16.2 polar-lattice + v18 boundary-distance constants — mirror the TS sampler.
    FLOW_WARP_AMPLITUDE_CELLS = 0.9
    POLAR_ZONE_SIGMAS = 1.0
    POLAR_TANGENTIAL_PITCH_CELLS = 0.85
    POLAR_EXCLUSION_FRACTION = 0.9
    CREST_VARIATION_GAIN = 0.4
    SUPPRESSION_STRENGTH = 0.5
    JUNCTION_LIFT_GAIN = 0.1
    # Crest plateau width modulation along each edge (chunky-to-thin ridge swings),
    # clamped at 0.15x so ridges thin to threads but never vanish.
    RIDGE_WIDTH_SWING = 1.2
    # Junction deltas: the crest plateau flares toward three-way junctions into bold
    # smooth triangular masses, pinching thin mid-edge (wider gate than the lift term).
    JUNCTION_DELTA_GAIN = 6.0
    # v19 scooped floors: per-cell hash-direction tilt shifts each pocket's deepest point
    # off-center. Purely reductive (shallow flank ramps up) so the clamp is never involved.
    FLOOR_TILT_GAIN = 0.7
    # v19 giant merged cells: site-deletion probability at full suppression-field strength.
    SUPPRESSION_KILL = 0.9
    # v20 ridge crown: rounded bead over the crest band (broad convex wall tops, never
    # flat strips). Melted zones keep ghost creases via the 0.35 floor on the bead scale.
    RIDGE_CROWN_GAIN = 0.15
    # v20 stretched fans: radial_grow above 1 shallows the focal zone while the lattice
    # keeps radially-converging walls (drape-like fan creases in a calm mass).
    FOCAL_CALM_GAIN = 0.8
    # v21 edge dissolution ceiling (~6% of edges dissolve strongly, ~20% weaken).
    EDGE_DISSOLVE_MAX = 0.7
    # v21 stock-plane soft cap (pockets polarity): positive excursions saturate into
    # flat plateaus just above the base wave — the references' ridge tops are remnants
    # of the original stock face. Also converts pyramid junctions into saddles.
    STOCK_CAP_START = 0.04
    STOCK_CAP_SPAN = 0.13
    # v21.1 slope budget (normalized depth per inch of wall extent), sized against the
    # tempered profile family's PEAK slope: ~68 deg at the default 2.4in cut depth.
    SLOPE_DEPTH_BUDGET = 0.4
    # v21.1 minimum feature floors — PHYSICAL constants (tool-radius scale), never
    # derived from sample pitch (geometry must not change shape with grid resolution).
    WALL_MIN_PHYS = 0.3
    CELL_MEASUREMENT_PITCH_IN = WALL_MIN_PHYS / 4.0
    CELL_MEASUREMENT_MAX = 320000
    CROWN_MIN_PHYS = 0.25
    # v24 membrane cushions: solved on the physical measurement lattice by conjugate
    # gradients to this relative residual, so the cushion is independent of output density.
    MEMBRANE_TOLERANCE = 1e-10
    SIZE_DEPTH_MIN = 0.8
    SIZE_DEPTH_MAX = 1.2
    DENSITY_NOISE_GAIN = 1.6
    FOCAL_EXPAND_GAIN = 1.7
    FOCAL_EXPAND_CAP = 2.2
    def _representative_indices(self, length, limit, retained=()):
        # One population, required focal nuclei, original order for Cartesian-prefix pinning.
        indices = list(range(length))
        if length <= limit:
            return indices
        required = set(retained)
        available = [i for i in indices if i not in required]
        count = limit - len(required)
        for i in range(count):
            chosen = i + int(self._rand() * (len(available) - i))
            available[i], available[chosen] = available[chosen], available[i]
        return sorted(list(retained) + available[:count])
    def _gen_sites(self, p, density_gen, exclusion_foci, exclusion_r, suppress_gen):
        self._check_site_work(0, 0.0, p['cell_size'], 0, 0, p['mesh_x'], p['mesh_y'])
        # v16: sites live on the unwarped jittered grid and are NEVER displaced — cell flow
        # comes entirely from warping the query points (see _make_warp). Density is modulated
        # by the attractor mask and a low-frequency noise field (giant-vs-small patches).
        spacing = max(0.2, p['cell_size'])
        nx = max(2, int(math.ceil(p['mesh_x'] / spacing)) + 1)
        ny = max(2, int(math.ceil(p['mesh_y'] / spacing)) + 1)
        sx = p['mesh_x'] / nx; sy = p['mesh_y'] / ny
        dn_amt = max(0.0, min(1.5, p.get('density_noise', 0.0)))
        dn_freq = max(0.02, min(0.3, p.get('density_noise_freq', 0.08)))
        # v19 giant merged cells: the SAME low-frequency field that melts depth in the
        # height pass (seed offset +103, freq 0.16/cell_size) deletes sites here — several
        # neighboring cells merge into one giant territory whose surviving perimeter walls
        # read as long sweeping creases across the calm zone.
        dv_amt = max(0.0, min(1.0, p.get('depth_variation', 0.0)))
        suppress_freq_sites = 0.16 / max(0.2, p['cell_size'])
        killed_reserve = []
        sites = []
        separation = _SiteGrid(sites, 0.35 * spacing, (0.0, 0.0, p['mesh_x'], p['mesh_y']))
        # Hard caps prevent O(rows*cols*sites) blowup from crafted params or unwired density attractors.
        for j in range(ny):
            for i in range(nx):
                cx = (i + 0.5) * sx; cy = (j + 0.5) * sy
                u = cx / p['mesh_x']; v = cy / p['mesh_y']
                mask = self._attractor_mask(p['attractor_mode'], u, v,
                    p['attractor_x'], p['attractor_y'],
                    p['attractor_radius'], p['attractor_falloff'])
                if suppress_gen is not None and dv_amt > 0.0:
                    sn01 = (suppress_gen.noise(cx * suppress_freq_sites, cy * suppress_freq_sites) + 1.0) * 0.5
                    kill = self._smoothstep(0.66, 0.8, sn01) * self.SUPPRESSION_KILL * dv_amt
                    if kill > 0.0 and self._rand() < kill:
                        if len(killed_reserve) < 8:
                            killed_reserve.append([cx, cy])
                        continue
                local = max(0.0, min(self.LOCAL_DENSITY_MAX, 1.0 + p['density_strength'] * mask))
                if density_gen is not None and dn_amt > 0.0:
                    n = density_gen.noise(cx * dn_freq, cy * dn_freq)
                    local *= max(0.1, min(self.LOCAL_DENSITY_MAX, 1.0 + dn_amt * n * self.DENSITY_NOISE_GAIN))
                    # v17 heavy-tail spikes: abrupt scale jumps beside calm masses.
                    spike = self._rand()
                    if spike < 0.03 * dn_amt: local *= 3.0
                    elif spike < 0.08 * dn_amt: local *= 0.12
                local = min(self.LOCAL_DENSITY_MAX, max(0.1, local))
                reps = int(math.floor(local))
                if self._rand() < (local - math.floor(local)):
                    reps += 1
                for _ in range(reps):
                    jx = (self._rand() - 0.5) * p['jitter'] * sx
                    jy = (self._rand() - 0.5) * p['jitter'] * sy
                    px = max(0.0, min(p['mesh_x'], cx + jx))
                    py = max(0.0, min(p['mesh_y'], cy + jy))
                    # v21.1 minimum separation: jittered reps can land two sites arbitrarily
                    # close, producing sliver cells narrower than any cuttable feature.
                    if separation.has_within(px, py, 0.35 * spacing):
                        continue
                    # v16.2: polar lattices own the focal zones — Cartesian sites inside
                    # an exclusion disc would shred the petal structure.
                    if exclusion_r > 0.0:
                        excluded = False
                        for f in range(len(exclusion_foci)):
                            dx = px - exclusion_foci[f][0]
                            dy = py - exclusion_foci[f][1]
                            if dx * dx + dy * dy < exclusion_r * exclusion_r:
                                excluded = True
                                break
                        if excluded:
                            continue
                    sites.append([px, py, 0.0])
                    separation.add(len(sites) - 1)
        # Minimum-site floor: deletion is independent per candidate, so a small grid
        # inside a strong suppression field can wipe out EVERY site — restore deleted
        # cell centers (deterministic order) so the panel degrades to giant merged
        # cells, never to the flat zero-site fallback. Reserve centers were captured
        # BEFORE the focal exclusion check — revalidate so a restored site can't land
        # inside a polar-owned disc and shred the petal lattice.
        ri = 0
        while len(sites) < 3 and ri < len(killed_reserve):
            rx = killed_reserve[ri][0]; ry = killed_reserve[ri][1]
            ri += 1
            if exclusion_r > 0:
                excluded = False
                for f in range(len(exclusion_foci)):
                    dx = rx - exclusion_foci[f][0]
                    dy = ry - exclusion_foci[f][1]
                    if dx * dx + dy * dy < exclusion_r * exclusion_r:
                        excluded = True
                        break
                if excluded:
                    continue
            sites.append([rx, ry, 0.0])
        return sites
    def _make_warp(self, p, seed, warp_distortion):
        # Flow warp W (global distortion/warpFreq sliders). Returns None when inactive.
        # Sites are NEVER passed through W — only query points are. (v16.2: the starburst
        # no longer lives here — see _gen_polar_sites.)
        flow_amp = warp_distortion * max(0.2, p['cell_size']) * self.FLOW_WARP_AMPLITUDE_CELLS
        # Finite fallback before the clamp — max() propagates NaN into every warped query.
        ff_raw = float(p.get('warp_frequency', 0.1))
        if ff_raw != ff_raw or ff_raw == float('inf') or ff_raw == float('-inf'):
            ff_raw = 0.1
        flow_freq = max(0.02, ff_raw)
        if flow_amp <= 0:
            return None
        flow_gen = SimplexNoise(seed + 17 + 13)
        def warp(x, y):
            qx = x + flow_gen.noise(x * flow_freq, y * flow_freq) * flow_amp
            qy = y + flow_gen.noise(x * flow_freq + 31.7, y * flow_freq + 17.3) * flow_amp
            return qx, qy
        return warp
    def _check_site_work(self, foci_count, zone_r, cell_size, radial_strength, radial_grow, mesh_x, mesh_y):
        # Shared candidate-loop budget, before ceil/int sizing or either allocation path.
        def refuse():
            raise ValueError('Relief site enumeration exceeds supported work budget')
        values = [zone_r, cell_size, mesh_x, mesh_y]
        if any(v != v or abs(v) == float('inf') for v in values) or mesh_x <= 0.0 or mesh_y <= 0.0 or cell_size <= 0.0:
            refuse()
        budget = 5000000.0
        spacing = max(0.2, cell_size)
        x_cells = mesh_x / spacing
        y_cells = mesh_y / spacing
        if any(v != v or abs(v) == float('inf') or v > budget for v in [x_cells, y_cells]):
            refuse()
        work = max(2, math.ceil(x_cells) + 1.0) * max(2, math.ceil(y_cells) + 1.0) * self.LOCAL_DENSITY_MAX
        if work != work or work == float('inf') or work > budget:
            refuse()
        if foci_count > 0:
            pitch = max(0.3, cell_size * self.POLAR_TANGENTIAL_PITCH_CELLS
                        * (1.0 + 0.5 * max(0.0, min(2.0, 1.0 if radial_grow > 1.0 else radial_grow))))
            ring_bound = zone_r / (pitch * 0.8)
            if ring_bound != ring_bound or ring_bound == float('inf') or ring_bound > budget:
                refuse()
            rings = math.ceil(ring_bound) + 1.0
            max_gap = pitch * (1.0 + radial_strength) * (1.0 + 0.1 * rings)
            sector_bound = 2.0 * math.pi * (zone_r + max_gap * 0.5) / pitch
            if sector_bound != sector_bound or sector_bound == float('inf') or sector_bound > budget:
                refuse()
            work += foci_count * (1.0 + rings * max(4, math.ceil(sector_bound)))
        if work != work or work == float('inf') or work > budget:
            refuse()
    def _gen_polar_sites(self, foci_phys, zone_r, cell_size, radial_strength, radial_grow, jitter_amt, mode, mesh_x, mesh_y, sites):
        # Starburst polar site lattices (v16.2). Around each focus: a nucleus site plus
        # jittered concentric rings whose RADIAL gap is (1 + radialStrength) x the
        # tangential pitch — the Voronoi cells of that lattice are radially elongated
        # petals fanning out of the node. 'rings' swaps the pitches (tangential arcs);
        # 'spiral' advances each ring by the golden angle. Mirrors the TS sampler.
        # v20 fan regime (radial_grow > 1): pitch stops growing with grow, the sector
        # COUNT locks across rings so boundaries align into long radially-converging
        # creases, angular jitter is damped, dropout reduced.
        fan = radial_grow > 1.0
        pitch_grow = 1.0 if fan else radial_grow
        pitch_t = max(0.3, cell_size * self.POLAR_TANGENTIAL_PITCH_CELLS
                      * (1.0 + 0.5 * max(0.0, min(2.0, pitch_grow))))
        elong = 1.0 + max(0.0, min(4.0, radial_strength))
        margin = max(0.2, cell_size)
        nuclei = []
        for k in range(len(foci_phys)):
            nuclei.append(len(sites))
            cpx = foci_phys[k][0]; cpy = foci_phys[k][1]
            sites.append([
                max(0.0, min(mesh_x, cpx + (self._rand() - 0.5) * 0.2 * pitch_t)),
                max(0.0, min(mesh_y, cpy + (self._rand() - 0.5) * 0.2 * pitch_t)),
                0.0])
            base_theta = self._rand() * 2.0 * math.pi
            r = pitch_t * 0.75
            ring = 0
            sectors_locked = 0
            while r < zone_r:
                if mode == 'rings':
                    gap = pitch_t * 0.8
                    pitch = pitch_t * elong
                else:
                    gap = pitch_t * elong * (1.0 + 0.1 * ring)
                    pitch = pitch_t
                r_mid = r + gap * 0.5
                if fan and sectors_locked > 0:
                    sectors = sectors_locked
                else:
                    sectors = max(4, int(round((2.0 * math.pi * r_mid) / pitch)))
                if fan and sectors_locked == 0:
                    sectors_locked = sectors
                spiral_off = ring * 0.381966 * 2.0 * math.pi if mode == 'spiral' else 0.0
                drop_p = 0.1 if fan else 0.25
                jit_scale = 0.35 if fan else 1.0
                for si in range(sectors):
                    # v17 sector dropout — random spoke deletion breaks radial regularity.
                    if self._rand() < drop_p * jitter_amt: continue
                    th = (base_theta + spiral_off + ((si + 0.5) / float(sectors)) * 2.0 * math.pi
                          + (self._rand() - 0.5) * jitter_amt * (2.0 * math.pi / sectors) * jit_scale)
                    rr = r_mid + (self._rand() - 0.5) * jitter_amt * gap * 0.7
                    sx0 = cpx + rr * math.cos(th)
                    sy0 = cpy + rr * math.sin(th)
                    if sx0 < -margin or sx0 > mesh_x + margin or sy0 < -margin or sy0 > mesh_y + margin:
                        continue
                    sites.append([
                        max(0.0, min(mesh_x, sx0)),
                        max(0.0, min(mesh_y, sy0)),
                        0.0])
                r += gap
                ring += 1
        return nuclei
    def _nearest_three(self, sites, x, y, cosA, sinA, aniso_scale, lookup=None):
        # Keep the historical rank tuple and distance arithmetic; share the index
        # across quadrature, site anchors and output queries during sample_grid.
        if lookup is None:
            lookup = _SiteGrid.from_sites(sites)
        return lookup.nearest_four(x, y, cosA, sinA, aniso_scale)
    def _halton(self, index, base):
        result = 0.0; f = 1.0 / base; i = index
        while i > 0:
            result += f * (i % base)
            i = i // base
            f /= base
        return result
    def _lloyd_relax(self, sites, p, samples, warp_fn, pinned_from, pinned=None):
        # One Lloyd pass — move each site toward the centroid of its assigned low-discrepancy
        # samples. Samples are warped through W so relaxation happens in the same space the
        # distance queries use.
        n = len(sites)
        if n > self.SITE_COUNT_MAX or samples < 0 or samples > n * 64:
            raise ValueError('Relief Lloyd sampling exceeds supported work budget')
        lookup = _SiteGrid.from_sites(sites)
        sumX = [0.0] * n; sumY = [0.0] * n; counts = [0] * n
        for s in range(samples):
            x = self._halton(s + 1, 2) * p['mesh_x']
            y = self._halton(s + 1, 3) * p['mesh_y']
            if warp_fn is not None:
                x, y = warp_fn(x, y)
            best_idx = lookup.nearest(x, y)
            sumX[best_idx] += x; sumY[best_idx] += y; counts[best_idx] += 1
        # Ownership queries use the occupied bounds. A separate movement index covers
        # the board so centroids can leave the initial population's bounding box.
        separation = _SiteGrid(sites, 0.3, (0.0, 0.0, p['mesh_x'], p['mesh_y']))
        move_limit = min(n, max(0, pinned_from))
        for i in range(move_limit):
            if pinned is not None and pinned[i]: continue
            if counts[i] > 0:
                # Warped centroids can land slightly outside the physical panel at high
                # distortion — clamp so edge sites cannot drift off-panel and starve
                # boundary cells.
                nx = max(0.0, min(p['mesh_x'], sumX[i] / counts[i]))
                ny = max(0.0, min(p['mesh_y'], sumY[i] / counts[i]))
                # Relaxation must not defeat the minimum separation — reject moves that
                # would land within the feature floor of any other site.
                if not separation.has_within(nx, ny, 0.3, i):
                    separation.move(i, nx, ny)
    def _copy_frozen_sites(self, frozen, p):
        if any(v != v or abs(v) == float('inf') or v <= 0 for v in [p['mesh_x'], p['mesh_y']]):
            raise ValueError('Invalid relief board')
        xy = list(frozen['xy']); ids = list(frozen['ids']); pinned = list(frozen['pinned'])
        n = len(ids)
        if n > self.SITE_COUNT_MAX or len(xy) != n * 2 or len(pinned) != n:
            raise ValueError('Invalid relief site lengths')
        truncated = frozen.get('truncated_from', 0)
        if isinstance(truncated, bool) or int(truncated) != truncated or truncated < 0 or truncated > 5000000 or (truncated != 0 and (n != self.SITE_COUNT_MAX or truncated <= n)):
            raise ValueError('Invalid relief candidate count')
        for i in range(n):
            x = xy[i * 2]; y = xy[i * 2 + 1]; identity = ids[i]
            if isinstance(identity, bool) or int(identity) != identity or identity < 0 or identity > 0xffffffff or (i > 0 and identity <= ids[i - 1]):
                raise ValueError('Invalid relief identity')
            ids[i] = int(identity)
            if pinned[i] not in (0, 1) or isinstance(pinned[i], bool):
                raise ValueError('Invalid relief pin')
            if x != x or y != y or x < 0 or x > p['mesh_x'] or y < 0 or y > p['mesh_y']:
                raise ValueError('Invalid relief coordinate')
        # Coincident producer sites retain their ordered identities and exact coordinates.
        return {'xy': xy, 'ids': ids, 'pinned': pinned, 'truncated_from': int(truncated)}
    def relax_sites(self, p, frozen):
        copy = self._copy_frozen_sites(frozen, p)
        sites = [[copy['xy'][i * 2], copy['xy'][i * 2 + 1], 0.0] for i in range(len(copy['ids']))]
        distortion = p.get('warp_distortion', 0.0)
        if distortion != distortion or abs(distortion) == float('inf'): distortion = 0.0
        warp = self._make_warp(p, int(p.get('seed', 0)) & 0xffffffff, max(0.0, min(2.0, distortion)))
        if sites: self._lloyd_relax(sites, p, len(sites) * 64, warp, len(sites), copy['pinned'])
        copy['xy'] = [v for site in sites for v in site[:2]]
        return copy
    def sample_grid(self, p):
        # Re-seed PRNG + wave generator from p.seed (canonical source). Mirrors the TS
        # sampler — same seed produces same site layout and wave field even when the
        # generator instance is reused across GH evaluations.
        seed = int(p.get('seed', 0)) & 0xffffffff
        self._prng_state = seed
        self.wave = SimplexNoise(seed + 17)
        attractor_noise_gen = SimplexNoise(seed + 17 + 29) if p.get('attractor_noise', 0.0) > 0 else None
        density_noise_gen = SimplexNoise(seed + 17 + 71) if p.get('density_noise', 0.0) > 0 else None
        # Starburst foci — sanitize defensively (mirrors the TS sampler): filter non-finite,
        # clamp to [0,1], cap to 3.
        foci_norm = []
        for f in p.get('radial_foci', []):
            if len(foci_norm) >= 3: break
            fx = float(f[0]); fy = float(f[1])
            if fx != fx or fy != fy: continue
            if fx == float('inf') or fx == float('-inf'): continue
            if fy == float('inf') or fy == float('-inf'): continue
            foci_norm.append([max(0.0, min(1.0, fx)), max(0.0, min(1.0, fy))])
        foci_phys = [[f[0] * p['mesh_x'], f[1] * p['mesh_y']] for f in foci_norm]
        # Finite fallbacks BEFORE clamping — min/max propagate NaN, so a bad pin value
        # could otherwise poison sigma, the polar lattice, or focal expansion.
        def _finite(v, fallback):
            v = float(v)
            if v != v or v == float('inf') or v == float('-inf'):
                return fallback
            return v
        sigma_radial = max(1e-3,
            max(0.02, min(0.6, _finite(p.get('radial_falloff', 0.3), 0.3)))
            * math.sqrt(p['mesh_x'] * p['mesh_x'] + p['mesh_y'] * p['mesh_y']))
        radial_strength = max(0.0, min(4.0, _finite(p.get('radial_strength', 1.5), 0.0)))
        radial_grow = max(0.0, min(2.0, _finite(p.get('radial_grow', 0.45), 0.0)))
        radial_warp_amt = max(0.0, min(1.0, _finite(p.get('radial_warp', 0.4), 0.0))) if foci_phys else 0.0
        radial_mode = str(p.get('radial_mode', 'rays'))
        # Sanitize distortion ONCE — sizes both the warp amplitude and the Rfield padding.
        wd_raw = p.get('warp_distortion', 0.0)
        if wd_raw != wd_raw or wd_raw == float('inf') or wd_raw == float('-inf'):
            wd_raw = 0.0
        warp_distortion = max(0.0, min(2.0, wd_raw))
        warp_fn = self._make_warp(p, seed, warp_distortion)
        # v16.2 starburst: polar lattices own a disc of radius zone_r around each focus.
        # Foci are the sole enable — at radial_strength 0 the lattice pitch is 1:1 (no
        # elongation) but the focal organization remains.
        starburst_active = len(foci_phys) > 0
        zone_r = self.POLAR_ZONE_SIGMAS * sigma_radial if starburst_active else 0.0
        # Shared with the height pass's depth-melt AND the v19 site deletion — one field
        # decides both which zones calm down and which cells merge away.
        suppress_gen = SimplexNoise(seed + 17 + 103) if p.get('depth_variation', 0.0) > 0 else None
        # v22 shared panel field: cushion tilt/amplitude/coverage sample ONE low-frequency
        # field at the site position — neighboring cells lean and inflate together.
        panel_field_gen = SimplexNoise(seed + 17 + 61)
        PANEL_FIELD_FREQ = 0.045
        frozen = p.get('frozen_sites')
        if frozen is not None:
            copy = self._copy_frozen_sites(frozen, p)
            sites = [[copy['xy'][i * 2], copy['xy'][i * 2 + 1], 0.0] for i in range(len(copy['ids']))]
            ids = copy['ids']; pinned = copy['pinned']
        else:
            self._check_site_work(len(foci_phys), zone_r, p['cell_size'], radial_strength,
                                  radial_grow, p['mesh_x'], p['mesh_y'])
            sites = self._gen_sites(p, density_noise_gen,
                                    foci_phys if starburst_active else [],
                                    zone_r * self.POLAR_EXCLUSION_FRACTION if starburst_active else 0.0,
                                    suppress_gen)
            original_cartesian_count = len(sites)
            nuclei = []
            if starburst_active:
                nuclei = self._gen_polar_sites(foci_phys, zone_r, max(0.2, p['cell_size']), radial_strength,
                                               radial_grow, radial_warp_amt, radial_mode,
                                               p['mesh_x'], p['mesh_y'], sites)
            candidate_count = len(sites)
            selected = self._representative_indices(len(sites), self.SITE_COUNT_MAX, nuclei)
            sites = [sites[i] for i in selected]
            cartesian_count = sum(1 for i in selected if i < original_cartesian_count)
            # Lloyd relaxation passes — clamped 0..2. Polar sites are pinned (relaxation would
            # erase their deliberate radial elongation).
            relax_iter = max(0, min(2, int(p.get('relax_iter', 1))))
            if relax_iter > 0:
                lloyd_samples = len(sites) * 64
                for _ in range(relax_iter):
                    self._lloyd_relax(sites, p, lloyd_samples, warp_fn, cartesian_count)
            ids = list(range(len(sites)))
            pinned = [int(i >= cartesian_count) for i in range(len(sites))]
        self.source_sites = {'xy': [v for site in sites for v in site[:2]], 'ids': list(ids), 'pinned': list(pinned),
                             'truncated_from': frozen.get('truncated_from', 0) if frozen is not None else (candidate_count if candidate_count > len(sites) else 0)}
        # NaN guards on the constant metric frame — mirrors the TS sampler's defensive
        # clamps (crafted params or unwired pins can pass non-finite values).
        aniso_raw = p['anisotropy']
        if aniso_raw != aniso_raw or aniso_raw == float('inf') or aniso_raw == float('-inf'):
            aniso_raw = 0.0
        aniso_raw = max(0.0, min(2.0, aniso_raw))
        angle_raw = p['anisotropy_angle']
        if angle_raw != angle_raw or angle_raw == float('inf') or angle_raw == float('-inf'):
            angle_raw = 0.0
        a_rad = angle_raw * math.pi / 180.0
        cosA = math.cos(a_rad); sinA = math.sin(a_rad)
        aniso_scale = 1.0 + aniso_raw * 1.5
        self.source_query = {'implementation': 'meshcraft-relief-query/1', 'meshX': p['mesh_x'], 'meshY': p['mesh_y'], 'seed': seed,
            'metric': {'cosA': 1.0 if aniso_scale <= 1.0001 else cosA, 'sinA': 0.0 if aniso_scale <= 1.0001 else sinA, 'scale': 1.0 if aniso_scale <= 1.0001 else aniso_scale},
            'warp': {'amplitude': warp_distortion * max(0.2, p['cell_size']) * self.FLOW_WARP_AMPLITUDE_CELLS,
                     'frequency': max(0.02, _finite(p.get('warp_frequency', 0.1), 0.1)), 'seed': seed + 30}}
        if not sites: return [0.0] * (p['cols'] * p['rows'])
        # Clamp + hoist transition_softness so pow(mask, exponent) is finite when
        # mask=0 even if a crafted param sneaks past the URL boundary.
        ts_clamped = max(0.0, min(1.0, p['transition_softness']))
        transition_exponent = 0.2 + ts_clamped * 1.8
        # v16 base superposition + wall band params.
        base_amp = max(0.0, min(2.0, p.get('base_amp', 0.0))) if p['base_mode'] == 'wave' else 0.0
        base_freq = max(0.02, min(0.3, p.get('base_freq', 0.1)))
        wall_frac = max(0.0, min(0.9, p.get('wall_width', 0.0)))
        cols = p['cols']; rows = p['rows']
        # Precompute warped query coordinates once — shared by Pass 1 and Pass 2 (identity
        # fast path when no warp is active).
        wx_arr = [0.0] * (rows * cols)
        wy_arr = [0.0] * (rows * cols)
        for j in range(rows):
            v = j / float(max(1, rows - 1)); y = v * p['mesh_y']
            for i in range(cols):
                u = i / float(max(1, cols - 1)); x = u * p['mesh_x']
                idx0 = j * cols + i
                if warp_fn is not None:
                    qx, qy = warp_fn(x, y)
                    wx_arr[idx0] = qx; wy_arr[idx0] = qy
                else:
                    wx_arr[idx0] = x; wy_arr[idx0] = y
        # Competitor ranks seed a bound, never the final bisector support.
        db_cap = p['mesh_x'] + p['mesh_y']
        junction_grid = _SiteGrid.from_sites(sites)
        def boundary_seed(f1, f2, f3, f4, owner, i2, i3, i4, x, y):
            bound = db_cap
            for distance, index in [(f2, i2), (f3, i3), (f4, i4)]:
                if index >= 0 and distance != float('inf'):
                    bound = min(bound, junction_grid.bisector_distance(x, y, owner, index, cosA, sinA, aniso_scale))
            roundoff = 64 * _SiteGrid.EPSILON * max(1.0, abs(x), abs(y), f1, db_cap) * aniso_scale
            return min(db_cap, bound + roundoff)
        def boundary_dist(f1, f2, f3, f4, owner, i2, i3, i4, x, y):
            return junction_grid.boundary_distance(x, y, owner, f1,
                boundary_seed(f1, f2, f3, f4, owner, i2, i3, i4, x, y), cosA, sinA, aniso_scale)
        # Pass 1: accumulate mean F1 per site to derive per-cell radius (in the warped
        # metric — the same one Pass 2 normalizes with).
        # v18: per-cell INRADIUS = max distance-to-shared-boundary observed in the cell —
        # the normalizer for the wall extent.
        n_sites = len(sites)
        radius_sum = [0.0] * n_sites
        radius_n = [0] * n_sites
        inradius = [0.0] * n_sites
        # Physical quadrature, independent of output resolution; cap panel work and
        # query every retained site center so a narrow cell cannot disappear.
        measure_cols = max(2, int(math.ceil(p['mesh_x'] / self.CELL_MEASUREMENT_PITCH_IN)) + 1)
        measure_rows = max(4, int(math.ceil(p['mesh_y'] / self.CELL_MEASUREMENT_PITCH_IN)) + 1)
        if measure_cols * measure_rows > self.CELL_MEASUREMENT_MAX:
            scale = math.sqrt(float(self.CELL_MEASUREMENT_MAX) / (measure_cols * measure_rows))
            measure_cols = min(self.CELL_MEASUREMENT_MAX // 4, max(2, int(math.floor(measure_cols * scale))))
            measure_rows = min(self.CELL_MEASUREMENT_MAX // measure_cols, max(4, int(math.floor(measure_rows * scale))))
        # Boundary distance and nearest ranks per quadrature node, kept for the membrane
        # lattice, which queries the same nodes again (see the v24 membrane pass).
        measure_boundary = [0.0] * (measure_cols * measure_rows)
        keep_ranks = (max(0.0, min(1.0, p.get('pillow', 0.0))) > 0.0 and p.get('invert_profile', 0.0) <= 0.5
                      and max(0.0, min(1.0, p.get('pillow_coverage', 0.6))) > 0.0)
        measure_nearest = [None] * (measure_cols * measure_rows) if keep_ranks else None
        for j in range(measure_rows):
            for i in range(measure_cols):
                x = i / float(measure_cols - 1) * p['mesh_x']
                y = j / float(measure_rows - 1) * p['mesh_y']
                qx, qy = warp_fn(x, y) if warp_fn is not None else (x, y)
                ranks = self._nearest_three(sites, qx, qy, cosA, sinA, aniso_scale, junction_grid)
                f1, f2, f3, f4, idx, idx2, idx3, idx4 = ranks
                radius_sum[idx] += f1; radius_n[idx] += 1
                db = boundary_dist(f1, f2, f3, f4, idx, idx2, idx3, idx4, qx, qy)
                measure_boundary[j * measure_cols + i] = db
                if measure_nearest is not None:
                    measure_nearest[j * measure_cols + i] = ranks
                if db > inradius[idx]: inradius[idx] = db
        geometric_owner = [0] * n_sites
        for k in range(n_sites):
            x, y = sites[k][:2]
            f1, f2, f3, f4, owner, i2, i3, i4 = self._nearest_three(sites, x, y, cosA, sinA, aniso_scale, junction_grid)
            geometric_owner[k] = owner
            anchor = boundary_dist(f1, f2, f3, f4, owner, i2, i3, i4, x, y)
            inradius[k] = max(inradius[k], anchor)
            sites[k][2] = (radius_sum[k] / radius_n[k]) * 2.0 if radius_n[k] > 0 else 4.0 * anchor / 3.0
        for k in range(n_sites):
            owner = geometric_owner[k]
            if owner != k:
                sites[k][2] = sites[owner][2]
                inradius[k] = inradius[owner]
        # v17 size-depth coupling normalizes against the MEDIAN actual cell radius.
        sorted_radii = sorted(s2[2] for s2 in sites)
        median_radius = max(0.05, sorted_radii[len(sorted_radii) // 2])
        # Pass 2: heights. Wall band + bowl profile on the F2-F1 differential, superposed
        # onto the base wave (v16 — base never attenuated by the cell system).
        polarity = -1.0 if p['polarity'] == 'pockets' else 1.0
        cell_size_grad = max(0.0, min(2.0, p.get('cell_size_gradient', 0.0)))
        void_strength = max(0.0, min(1.0, p.get('void_strength', 0.0)))
        attractor_noise_amt = max(0.0, min(1.0, p.get('attractor_noise', 0.0)))
        attractor_noise_freq = max(0.02, min(0.5, p.get('attractor_noise_freq', 0.15)))
        # intensity_strength clamp — parity with the TS sampler's defensive clamp. Out-of-range
        # values would invert (negative) or over-amplify (>1) the relief before output clamp.
        intensity_strength = max(0.0, min(1.0, p['intensity_strength']))
        seam_sharp = max(0.0, min(1.0, p.get('seam_sharpness', 0.0)))
        invert_profile = p.get('invert_profile', 0.0)
        # v16.3 spec mechanisms — mirror src/noise/voronoi-relief.ts + docs/voronoi-relief-target-spec.md.
        depth_variation = max(0.0, min(1.0, p.get('depth_variation', 0.0)))
        junction_lift = max(0.0, min(1.0, p.get('junction_lift', 0.0)))
        wall_noise_gen = SimplexNoise(seed + 17 + 83) if wall_frac > 0 else None
        wall_noise_freq = 0.45 / max(0.2, p['cell_size'])
        crest_variation = max(0.0, min(1.0, p.get('crest_variation', 0.0)))
        crest_gen = SimplexNoise(seed + 17 + 97) if crest_variation > 0 else None
        crest_freq = 0.25 / max(0.2, p['cell_size'])
        # suppress_gen was created before _gen_sites (v19 site deletion shares the field).
        suppress_freq = 0.16 / max(0.2, p['cell_size'])
        seam_depth_base = max(0.05, p['seam_depth'])
        # v21.1 C0 continuity: hash-static per-cell depth multipliers are precomputed per
        # site (with the SLOPE BUDGET folded in: a cell only carves as deep as its walls
        # can descend at the aesthetic ceiling) and BLENDED across the nearest edges per
        # pixel — dissolution lifts boundaries off zero, so unblended per-cell factors
        # would step there.
        cut_depth_in = max(0.05, min(2.6, _finite(p.get('cut_depth_in', 2.4), 2.4)))
        static_mul = [0.0] * n_sites
        slope_mul = [0.0] * n_sites
        for k in range(n_sites):
            s_mul = max(self.SIZE_DEPTH_MIN, min(self.SIZE_DEPTH_MAX,
                math.sqrt(sites[k][2] / median_radius)))
            tier_mul = 1.0
            if depth_variation > 0.0:
                h_depth = self._cell_hash01(ids[k], seed + 13)
                tier_mul = 1.0 - depth_variation * (1.0 - (0.45 + 0.65 * h_depth))
            # Conservative: final per-edge/crest modifiers can narrow the wall to ~0.65x
            # this estimate — budget against the worst case (C0 requires per-cell static).
            w_typ = max(0.05, seam_depth_base * inradius[k] * 0.52)
            slope_mul[k] = min(1.0, self.SLOPE_DEPTH_BUDGET * (2.4 / cut_depth_in) * w_typ)
            static_mul[k] = s_mul * tier_mul * slope_mul[k]
        # Wider deceleration band (v22): the wall flattens BEFORE the cushion rises.
        FILLET_BAND = 0.2
        # v16.1 pillow — ramps on the UNCAPPED bowl saturation ratio (1.0 = just saturated,
        # 1.4 = deep interior); anchoring on normDist toward 1 never fires (measured).
        pillow_amt = max(0.0, min(1.0, p.get('pillow', 0.0)))
        pillow_coverage = max(0.0, min(1.0, p.get('pillow_coverage', 0.6)))
        inv2s2_radial = 1.0 / (2.0 * sigma_radial * sigma_radial)
        geometry_radius = [max(0.01, radius) for radius in inradius]
        seam_scale = [1.0 + (self._cell_hash01(ids[k], seed + 29) - 0.5) * 0.8 * depth_variation for k in range(n_sites)]
        shared_strength = [self._cell_hash01(ids[k], seed + 53) for k in range(n_sites)]
        out = [0.0] * (cols * rows)
        # v23 membrane-cushion buffers: the crown SHAPE comes from a per-cell membrane
        # solve after this pass (Poisson, u=0 clamped at the gutter ring, composed
        # through the quintic) — the medial axis cannot appear.
        cush_a = [0.0] * (cols * rows)
        cush_owner = [-1] * (cols * rows)
        # One pass-2 node at physical (x, y), queried at (qx, qy), with normalized (u, v).
        # Every input is a function of physical position, so a node's height is independent
        # of the grid it belongs to. Returns (height, cushion chain, owner).
        def evaluate_node(x, y, qx, qy, u, v, known=None):
            cushion = 0.0
            if known is None:
                f1, f2, f3, f4, idx, idx2, idx3, idx4 = self._nearest_three(sites, qx, qy, cosA, sinA, aniso_scale, junction_grid)
            else:
                f1, f2, f3, f4, idx, idx2, idx3, idx4 = known
            mask = self._attractor_mask(p['attractor_mode'], u, v,
                p['attractor_x'], p['attractor_y'],
                p['attractor_radius'], p['attractor_falloff'])
            if attractor_noise_gen and attractor_noise_amt > 0.0:
                n = attractor_noise_gen.noise(x * attractor_noise_freq, y * attractor_noise_freq)
                modulator = (n + 1.0) * 0.5
                mask = mask * ((1.0 - attractor_noise_amt) + attractor_noise_amt * modulator * 1.5)
                if mask > 1.0: mask = 1.0
                if mask < 0.0: mask = 0.0
            # Focal proximity (real-space) — drives focal expansion and intensity deepening.
            g_max = 0.0
            for k in range(len(foci_phys)):
                dx = x - foci_phys[k][0]; dy = y - foci_phys[k][1]
                g = math.exp(-(dx * dx + dy * dy) * inv2s2_radial)
                if g > g_max: g_max = g
            # v18 BOUNDARY-DISTANCE CONSTRUCTION (the critique's prescribed q-coordinate).
            # d_b is the exact distance to the SHARED Voronoi boundary (boundary_dist) —
            # its level sets are true inset polygons of the cell, so the floor keeps
            # polygonal ancestry. The wall extent w is normalized per cell against the
            # measured inradius, so the wall spans the FULL territory from the shared
            # boundary to the inset floor: every interior point is crest, wall, or
            # floor — no neutral gaps. q = d_b/w: 0 at the boundary, 1 at the floor edge.
            radius = 2.08 * max(f1, 1e-9)
            db, candidates = junction_grid.boundary_neighborhood(qx, qy, idx, f1,
                boundary_seed(f1, f2, f3, f4, idx, idx2, idx3, idx4, qx, qy), cosA, sinA, aniso_scale, radius)
            jn = 1.0 - min(1.0, (f3 - f1) / max(1e-9, f3 + f1)) if f3 != float('inf') else 0.0
            jn_s = self._smoothstep(0.65, 0.98, jn)
            static_mul_blended, slope_blended, inr, seam, edge_shared, local_side = self._junction_fields(
                candidates, f1, static_mul, slope_mul, geometry_radius, seam_scale, shared_strength,
                lambda index: self._edge_hash01(ids[idx], ids[index], seed + 59))
            owner_fade = min(1.0, db / max(1e-6, 0.35 * inr))
            edge_side = edge_shared + owner_fade * (local_side - edge_shared)
            wall_field_noise = wall_noise_gen.noise(x * wall_noise_freq, y * wall_noise_freq) if wall_noise_gen is not None else 0.0
            dissolve = ((1.0 - self._smoothstep(0.06, 0.3, edge_shared)) * self.EDGE_DISSOLVE_MAX
                        * (1.0 - self._smoothstep(0.45, 0.75, jn)))
            # Ridge crest band: a physical plateau on the shared boundary. The plateau
            # width SWINGS along each edge with the wall-noise field (chunky-to-thin
            # ridges) and widens toward junctions.
            crest_w = wall_frac * max(0.2, p['cell_size']) * 0.5
            # Wall extent = seamDepth fraction of the remaining inradius, varied per cell
            # (asymmetric neighbors), along each edge (noise), and at junctions (widening).
            wall_scale = 0.7 + 0.7 * edge_side
            wall_scale *= seam
            if wall_noise_gen is not None:
                wn = wall_field_noise
                wall_scale *= max(0.3, 1.0 + 0.6 * wn + 1.1 * jn_s)
                # Junction DELTAS use a wider gate than the lift term: the plateau
                # flares well before the corner into bold triangular Y-masses.
                jn_w = self._smoothstep(0.55, 0.95, jn)
                crest_w *= max(0.15, 1.0 + self.RIDGE_WIDTH_SWING * wn + self.JUNCTION_DELTA_GAIN * junction_lift * jn_w)
            if cell_size_grad > 0.0:
                wall_scale *= 1.0 + cell_size_grad * mask * 0.6
            if radial_grow > 0.0 and g_max > 0.0:
                wall_scale /= min(self.FOCAL_EXPAND_CAP, 1.0 + radial_grow * g_max * self.FOCAL_EXPAND_GAIN)
            # v21.1: crest must leave a resolvable wall span; wall extent floors at the
            # physical minimum feature size.
            crest_w = min(crest_w, 0.6 * inr, max(0.0, inr - self.WALL_MIN_PHYS))
            w = max(self.WALL_MIN_PHYS, seam_depth_base * max(0.02, inr - crest_w) * wall_scale)
            bowl_t_raw = max(0.0, (db - crest_w) / w)
            # Smooth floor saturation (C1 fillet into the floor) instead of a hard clamp.
            if bowl_t_raw >= 1.0 + FILLET_BAND:
                bowl_t = 1.0
            elif bowl_t_raw <= 1.0 - FILLET_BAND:
                bowl_t = bowl_t_raw
            else:
                e = 1.0 + FILLET_BAND - bowl_t_raw
                bowl_t = 1.0 - (e * e) / (4.0 * FILLET_BAND)
            # All profiles MUST have dh/dt = 0 at t=0 (boundary). Otherwise the height
            # drops from 0 with non-zero slope and mesh triangulation produces knife-edge
            # spikes along ridges. Mirrors src/noise/voronoi-relief.ts.
            if p['profile'] == 'hemisphere':
                bowl_h = 1.0 - math.sqrt(max(0.0, 1.0 - bowl_t * bowl_t))
            elif p['profile'] == 'cosine':
                # v21: per-edge profile FAMILY — each edge blends toward a late-power
                # curve (shallow shoulder, broad descent, steeper lower third).
                cos_h = 0.5 - 0.5 * math.cos(bowl_t * math.pi)
                # Tempered so the blended profile's PEAK slope stays <= ~1.9x mean.
                late_h = pow(bowl_t, 1.5 + 0.6 * edge_shared)
                prof_mix = 0.15 + 0.45 * edge_side
                bowl_h = (1.0 - prof_mix) * cos_h + prof_mix * late_h
            else:  # parabolic
                bowl_h = bowl_t * bowl_t
            # Seam sharpness — blend toward a linear ramp for V-groove gutters.
            if seam_sharp > 0.0:
                bowl_h = (1.0 - seam_sharp) * bowl_h + seam_sharp * bowl_t
            # v16.1 pillowed floors: past saturation the floor rises back toward the
            # cell center (double-curvature pockets). Per-cell hash gates coverage and
            # varies mound height. Capped at 65% of depth so mounds stay inside pockets.
            # v21 edge dissolution: weak edges melt toward floor level — adjacent
            # cells blend into one shared basin (boundary hierarchy, never all-equal).
            if dissolve > 0.0:
                bowl_h += (1.0 - bowl_h) * dissolve
            # v21 perimeter-clamped CUSHION floors: gutter at the floor edge, broad
            # convex crown following the inset-polygon footprint. SCALE-DEPENDENT —
            # pronounced in the largest cells, absent in small ones.
            # v22 unified profile: wall bottoms out (fillet), HOLDS through a real
            # gutter (to 1.25), then the crown rises via a G2 smootherstep and ends
            # flat by 1.9 — a transition REGION, not a line. Amplitude <= ~25% of
            # depth; coverage is a smooth field threshold (no binary per-cell gate).
            cushion_amp = 0.0
            if pillow_amt > 0.0 and bowl_t_raw > 1.25 and invert_profile <= 0.5:
                size_t = self._smoothstep(0.9, 1.8, inr / max(0.05, median_radius * 0.5))
                if size_t > 0.0:
                    field_v = (panel_field_gen.noise(sites[idx][0] * PANEL_FIELD_FREQ,
                                                     sites[idx][1] * PANEL_FIELD_FREQ) + 1.0) * 0.5
                    # Coverage 0 must fully disable cushions.
                    if pillow_coverage <= 0.0:
                        cov_gate = 0.0
                    else:
                        cov_gate = self._smoothstep(0.8 - pillow_coverage, 1.2 - pillow_coverage, field_v)
                    if cov_gate > 0.0:
                        amt_var = 0.55 + 0.45 * field_v
                        cushion_amp = pillow_amt * amt_var * 0.28 * size_t * cov_gate
            # v19 scooped floors: per-cell hash-direction tilt shifts each pocket's
            # deepest point off-center — steep wall on one flank, long ramp on the
            # other. Purely reductive (shallow flank ramps up) so the output clamp is
            # never involved; factor is 1 at the boundary so shared walls stay put.
            if depth_variation > 0.0 and bowl_h > 0.0:
                # v22: tilt direction from the shared panel field (adjacent pockets
                # lean in related directions), not a per-cell hash.
                tilt_ang = panel_field_gen.noise(sites[idx][0] * PANEL_FIELD_FREQ + 37.1,
                                                 sites[idx][1] * PANEL_FIELD_FREQ + 11.7) * math.pi * 2.0
                rad = max(0.2, sites[idx][2])
                tilt = (math.cos(tilt_ang) * (qx - sites[idx][0])
                        + math.sin(tilt_ang) * (qy - sites[idx][1])) / rad
                tilt_t = (max(-0.9, min(0.9, tilt)) + 0.9) / 1.8
                bowl_h *= 1.0 - self.FLOOR_TILT_GAIN * depth_variation * tilt_t * bowl_h * owner_fade
            # invertProfile: carve the boundary instead of the interior (domed floors).
            if invert_profile > 0.5:
                bowl_h = 1.0 - bowl_h
            # Intensity scales bowl depth by the attractor mask OR focal proximity
            # (whichever is stronger); cellWeight gates cells spatially.
            intensity = (1.0 - intensity_strength) + intensity_strength * max(mask, g_max)
            cw = pow(mask, transition_exponent)
            # v17 depth composition: size coupling + iid tier + SPATIAL suppression
            # (clusters of neighboring cells melt into calm masses).
            # v21.1: hash-static parts (size + depth class + slope budget) come
            # pre-blended across the nearest edges — C0 at dissolved boundaries.
            cell_depth_mul = static_mul_blended
            if depth_variation > 0.0:
                if suppress_gen is not None:
                    sn = (suppress_gen.noise(x * suppress_freq, y * suppress_freq) + 1.0) * 0.5
                    cell_depth_mul *= 1.0 - self.SUPPRESSION_STRENGTH * depth_variation * self._smoothstep(0.62, 0.82, sn)
            # v20 stretched fans: above grow = 1 the focal zone shallows toward the
            # pinch point while its lattice keeps converging walls.
            if radial_grow > 1.0 and g_max > 0.0:
                cell_depth_mul *= 1.0 - self.FOCAL_CALM_GAIN * (radial_grow - 1.0) * g_max
            base = base_amp * self.wave.noise(x * base_freq, y * base_freq) if base_amp > 0.0 else 0.0
            h = base + polarity * bowl_h * cw * intensity * cell_depth_mul
            if cushion_amp > 0.0:
                cushion = cushion_amp * cw * intensity * cell_depth_mul
            # v17 crest variation: ridge-LOCAL height noise (fragments the envelope).
            # Both cell-derived additions are gated by cw so relief cannot reappear
            # where the attractor has faded the cell system out.
            if crest_variation > 0.0 and crest_gen is not None:
                ridge_mask = pow(1.0 - bowl_h, 1.5)
                h += crest_variation * self.CREST_VARIATION_GAIN * crest_gen.noise(x * crest_freq, y * crest_freq) * ridge_mask * cw * slope_blended
            # v17 junction lift: tighter gate, lower gain — tense nodes, not domes.
            if junction_lift > 0.0:
                h += junction_lift * self.JUNCTION_LIFT_GAIN * jn_s * (1.0 - bowl_h) * cw * slope_blended
            # v20 ridge crown: rounded bead over the crest band — dome peaking on the
            # shared boundary. Melted zones keep ghost creases (0.35 floor).
            if wall_frac > 0.0:
                crown = self._crown_weight(crest_w, db, self.CROWN_MIN_PHYS)
                crown_mul = (0.35 + 0.65 * cell_depth_mul) * (0.35 + 0.9 * edge_shared) * (1.0 - dissolve)
                h -= polarity * self.RIDGE_CROWN_GAIN * crown * cw * crown_mul * slope_blended
            # v21 stock-plane soft cap (pockets only): broad crests flatten into
            # plateaus just above the base wave; junction fins become saddles.
            if polarity < 0.0:
                hp = h - base
                if hp > self.STOCK_CAP_START:
                    h = base + self.STOCK_CAP_START + self.STOCK_CAP_SPAN * math.tanh((hp - self.STOCK_CAP_START) / self.STOCK_CAP_SPAN)
            # Void mode pushes h toward the negative clamp where mask + bowl depth are
            # high. Uses bowl_h as the carve-depth proxy (was 'seam' in the old algorithm).
            if void_strength > 0.0:
                void_gate = mask * bowl_h
                void_edge0 = 1.0 - void_strength
                void_edge1 = 1.0 - void_strength * 0.5
                void_t = self._smoothstep(void_edge0, void_edge1, void_gate)
                h = h * (1.0 - void_t) - self.OUTPUT_HEIGHT_CLAMP * void_t
            if h != h or h == float('inf') or h == float('-inf'):  # NaN/Inf guard
                h = 0.0
            if h < -self.OUTPUT_HEIGHT_CLAMP: h = -self.OUTPUT_HEIGHT_CLAMP
            elif h > self.OUTPUT_HEIGHT_CLAMP: h = self.OUTPUT_HEIGHT_CLAMP
            return h, cushion, idx
        for j in range(rows):
            v = j / float(max(1, rows - 1)); y = v * p['mesh_y']
            for i in range(cols):
                u = i / float(max(1, cols - 1)); x = u * p['mesh_x']
                pix = j * cols + i
                h, cushion, owner_idx = evaluate_node(x, y, wx_arr[pix], wy_arr[pix], u, v)
                if cushion > 0.0:
                    cush_a[pix] = cushion
                    cush_owner[pix] = owner_idx
                out[pix] = h
        # v24 membrane cushion pass (mirrors the TS sampler). The cushion region and its
        # owners are evaluated on the physical measurement lattice; one Poisson solve,
        # 4u - sum(neighbors) = 4 with u = 0 outside each cell's region, runs by conjugate
        # gradients to MEMBRANE_TOLERANCE, with neighbors owned by another cell held at
        # zero. Each cushion node reads its own cell's membrane bilinearly at its physical
        # position, normalized by that cell's lattice maximum.
        any_cush = False
        for v0 in cush_a:
            if v0 > 0.0:
                any_cush = True
                break
        if any_cush and measure_cols >= 5 and measure_rows >= 5:
            # Every second quadrature node in each axis: the same exact nearest ranks and
            # boundary distances, a quarter of the node work.
            mc = (measure_cols - 1) // 2 + 1; mr = (measure_rows - 1) // 2 + 1; lattice = mc * mr
            owner = [-1] * lattice
            # bowl_t_raw = (db - crest_w) / w > 1.25 needs db > 1.25 * WALL_MIN_PHYS.
            reach = 1.25 * self.WALL_MIN_PHYS * (1.0 - 1e-9)
            for j in range(1, mr - 1):
                lv = (2 * j) / float(measure_rows - 1); y = lv * p['mesh_y']
                for i in range(1, mc - 1):
                    node = 2 * j * measure_cols + 2 * i
                    if measure_boundary[node] <= reach:
                        continue
                    lu = (2 * i) / float(measure_cols - 1); x = lu * p['mesh_x']
                    qx, qy = warp_fn(x, y) if warp_fn is not None else (x, y)
                    known = measure_nearest[node] if measure_nearest is not None else None
                    _h, cushion, owner_idx = evaluate_node(x, y, qx, qy, lu, lv, known)
                    if cushion > 0.0:
                        owner[j * mc + i] = owner_idx
            nodes = [k for k in range(lattice) if owner[k] >= 0]
            u = [0.0] * lattice; r = [0.0] * lattice
            direction = [0.0] * lattice; applied = [0.0] * lattice
            rr = 0.0
            for k in nodes:
                r[k] = 4.0; direction[k] = 4.0; rr += 16.0
            target = rr * self.MEMBRANE_TOLERANCE * self.MEMBRANE_TOLERANCE
            iteration = 0
            while iteration < 4 * (mc + mr) + 100 and rr > target:
                curvature = 0.0
                for k in nodes:
                    o = owner[k]
                    value = 4.0 * direction[k]
                    for n in (k - 1, k + 1, k - mc, k + mc):
                        if owner[n] == o:
                            value -= direction[n]
                    applied[k] = value
                    curvature += direction[k] * value
                alpha = rr / curvature
                nxt = 0.0
                for k in nodes:
                    u[k] += alpha * direction[k]
                    r[k] -= alpha * applied[k]
                    nxt += r[k] * r[k]
                beta = nxt / rr
                rr = nxt
                for k in nodes:
                    direction[k] = r[k] + beta * direction[k]
                iteration += 1
            u_max = [0.0] * n_sites
            for k in nodes:
                if u[k] > u_max[owner[k]]:
                    u_max[owner[k]] = u[k]
            pol = -1.0 if p['polarity'] == 'pockets' else 1.0
            for j in range(rows):
                gy = min(mr - 1.0, max(0.0, j / float(max(1, rows - 1)) * ((measure_rows - 1) / 2.0)))
                j0 = min(mr - 2, int(math.floor(gy))); fy = gy - j0
                for i in range(cols):
                    idx0 = j * cols + i
                    if cush_a[idx0] <= 0.0:
                        continue
                    o = cush_owner[idx0]
                    if o < 0 or u_max[o] <= 1e-9:
                        continue
                    gx = min(mc - 1.0, max(0.0, i / float(max(1, cols - 1)) * ((measure_cols - 1) / 2.0)))
                    i0 = min(mc - 2, int(math.floor(gx))); fx = gx - i0; k = j0 * mc + i0
                    c00 = u[k] if owner[k] == o else 0.0
                    c10 = u[k + 1] if owner[k + 1] == o else 0.0
                    c01 = u[k + mc] if owner[k + mc] == o else 0.0
                    c11 = u[k + mc + 1] if owner[k + mc + 1] == o else 0.0
                    membrane = (1.0 - fy) * ((1.0 - fx) * c00 + fx * c10) + fy * ((1.0 - fx) * c01 + fx * c11)
                    wv = self._smootherstep(0.0, 1.0, membrane / u_max[o])
                    lifted = out[idx0] - pol * cush_a[idx0] * wv
                    if lifted < -self.OUTPUT_HEIGHT_CLAMP: lifted = -self.OUTPUT_HEIGHT_CLAMP
                    elif lifted > self.OUTPUT_HEIGHT_CLAMP: lifted = self.OUTPUT_HEIGHT_CLAMP
                    out[idx0] = lifted
        return out


# ── Factory ───────────────────────────────────────────────────────────────────
_NOISE_MAP = {
    'simplex':      lambda s, cfg: SimplexNoise(s),
    'perlin':       lambda s, cfg: PerlinNoise(s),
    'value':        lambda s, cfg: ValueNoise(s),
    'opensimplex2': lambda s, cfg: OpenSimplex2Noise(s),
    'ridged':       lambda s, cfg: RidgedNoise(s),
    'billow':       lambda s, cfg: BillowNoise(s),
    'hybrid':       lambda s, cfg: HybridMultifractal(s),
    'hetero':       lambda s, cfg: HeteroTerrain(s),
    'domainwarp':   lambda s, cfg: DomainWarpNoise(s),
    'voronoi':      lambda s, cfg: VoronoiNoise(s, cfg['jitter'], cfg['metric']),
    'worley':       lambda s, cfg: WorleyNoise(s, cfg['jitter'], cfg['metric']),
    'gabor':        lambda s, cfg: GaborNoise(s, cfg.get('angle', 45.0), cfg.get('bw', 1.5)),
    'wavelet':      lambda s, cfg: WaveletNoise(s),
    'voronoi-relief': lambda s, cfg: VoronoiReliefNoise(s),
}

cell_jitter = float(globals().get('cell_jitter') if globals().get('cell_jitter') is not None else 1.0)
cell_metric = globals().get('cell_metric') or 'euclidean'
cfg = {'angle': gabor_angle, 'bw': gabor_bw, 'jitter': cell_jitter, 'metric': cell_metric}
gen = _NOISE_MAP.get(str(noise_type), _NOISE_MAP['simplex'])(seed, cfg)
has_fbm = hasattr(gen, 'fbm')
is_relief = isinstance(gen, VoronoiReliefNoise)

# ── Grid generation ───────────────────────────────────────────────────────────
cols = resolution
rows = max(4, int(round(resolution * (mesh_y / mesh_x))))

if is_relief:
    # Relief sampler skips per-pixel domain warp + octaves; takes its own param dict.
    # warp_distortion + warp_frequency wire the global distortion/warpFreq sliders into the
    # relief sampler's site-position warp pass.
    relief_params = {
        'cols': cols, 'rows': rows,
        'mesh_x': mesh_x, 'mesh_y': mesh_y,
        'seed': int(seed),
        'cut_depth_in': min(2.6, float(relief_cut_depth_in)),
        'cell_size': float(relief_cell_size),
        'jitter': float(relief_jitter),
        'relax_iter': int(relief_relax_iter),
        'polarity': str(relief_polarity),
        'profile': str(relief_profile),
        'seam_depth': float(relief_seam_depth),
        'anisotropy': float(relief_anisotropy),
        'anisotropy_angle': float(relief_anisotropy_angle),
        'attractor_mode': str(relief_attractor_mode),
        'attractor_x': float(relief_attractor_x),
        'attractor_y': float(relief_attractor_y),
        'attractor_radius': float(relief_attractor_radius),
        'attractor_falloff': float(relief_attractor_falloff),
        'density_strength': float(relief_density_strength),
        'intensity_strength': float(relief_intensity_strength),
        'transition_softness': float(relief_transition_softness),
        'base_mode': str(relief_base_mode),
        'cell_size_gradient': float(relief_cell_size_gradient),
        'void_strength': float(relief_void_strength),
        'attractor_noise': float(relief_attractor_noise),
        'attractor_noise_freq': float(relief_attractor_noise_freq),
        'invert_profile': float(relief_invert_profile),
        'seam_sharpness': float(relief_seam_sharpness),
        'base_amp': float(relief_base_amp),
        'base_freq': float(relief_base_freq),
        'wall_width': float(relief_wall_width),
        'density_noise': float(relief_density_noise),
        'density_noise_freq': float(relief_density_noise_freq),
        'pillow': float(relief_pillow),
        'pillow_coverage': float(relief_pillow_coverage),
        'depth_variation': float(relief_depth_variation),
        'junction_lift': float(relief_junction_lift),
        'crest_variation': float(relief_crest_variation),
        'radial_foci': [
            [float(relief_radial_focus1_x), float(relief_radial_focus1_y)],
            [float(relief_radial_focus2_x), float(relief_radial_focus2_y)],
            [float(relief_radial_focus3_x), float(relief_radial_focus3_y)],
        ][:max(0, min(3, int(relief_radial_foci_count)))],
        'radial_strength': float(relief_radial_strength),
        'radial_falloff': float(relief_radial_falloff),
        'radial_grow': float(relief_radial_grow),
        'radial_warp': float(relief_radial_warp),
        'radial_mode': str(relief_radial_mode),
        'warp_distortion': float(distortion),
        'warp_frequency': float(relief_warp_freq),
    }
    z_values = gen.sample_grid(relief_params)
else:
    warp_gen = SimplexNoise(seed) if distortion > 0 else None
    raw = []
    for j in range(rows):
        for i in range(cols):
            u = i / float(cols-1); v = j / float(rows-1)
            x = u * mesh_x; y = v * mesh_y

            if warp_gen:
                x += warp_gen.noise(x*0.1, y*0.1) * distortion * 5.0
                y += warp_gen.noise((x+100.0)*0.1, (y+100.0)*0.1) * distortion * 5.0

            if has_fbm:
                n = gen.fbm(x*frequency, y*frequency, octaves, persistence, lacunarity)
            elif octaves > 1:
                n = 0.0; amp = 1.0; freq = 1.0; mx = 0.0
                for o in range(octaves):
                    n += gen.noise(x*frequency*freq, y*frequency*freq)*amp
                    mx += amp; amp *= persistence; freq *= lacunarity
                n /= mx
            else:
                n = gen.noise(x*frequency, y*frequency)

            raw.append(n)

    z_values = raw
# mesh_x and mesh_y pass through so Shape component can build the point grid
"""

    SHAPE_SCRIPT = """#! python 2
# -*- coding: utf-8 -*-
# GHPython component script — MeshCraft | Shape
# Runtime: IronPython 2.7 (legacy GhPython component, Rhino 9)
#
# Inputs:  z_values (list), cols (int), rows (int), mesh_x (float), mesh_y (float),
#          amplitude, peak_exp, valley_exp, valley_floor,
#          offset, invert
# Outputs: pts (list of Point3d), cols (int passthrough), rows (int passthrough)
import Rhino.Geometry as rg

invert = globals().get('invert', False)

# ── Defaults ──────────────────────────────────────────────────────────────────
if amplitude    is None: amplitude    = 0.65
if peak_exp     is None: peak_exp     = 0.5
if valley_exp   is None: valley_exp   = 0.5
if valley_floor is None: valley_floor = 0.0
if offset       is None: offset       = 0.0

amplitude    = float(amplitude)
peak_exp     = float(peak_exp)
valley_exp   = float(valley_exp)
valley_floor = float(valley_floor)
offset       = float(offset)
cols_i = int(cols)
rows_i = int(rows)
mx = float(mesh_x)
my = float(mesh_y)

# ── Shaping pipeline (signed-amplitude path; web normalizes the shaped grid) ──────────
pts = []
for j in range(rows_i):
    for i in range(cols_i):
        n = float(z_values[j * cols_i + i])

        if bool(invert): n = -n

        # Peak / valley exponents applied to positive / negative halves separately
        if n >= 0:
            n = n ** peak_exp
        else:
            n = -((-n) ** valley_exp)

        # Valley floor — softens negative values toward zero
        if valley_floor > 0 and n < 0:
            n *= (1.0 - valley_floor)

        z = n * amplitude + offset

        u = i / float(cols_i - 1)
        v = j / float(rows_i - 1)
        pts.append(rg.Point3d(u * mx, v * my, z))

# Passthrough so downstream Smooth component knows the grid topology
cols = cols_i
rows = rows_i
"""

    SMOOTH_SCRIPT = """#! python 2
# -*- coding: utf-8 -*-
# GHPython component script: MeshCraft | Smooth
# Runtime: IronPython 2.7 (legacy GhPython component, Rhino 9)
# Inputs: pts (list of Point3d), cols, rows, smooth_radius_in (Gaussian sigma, inches)
# Outputs: pts (list of Point3d)
import math
import Rhino.Geometry as rg

def _transform(real, imag, inverse, cosine, sine):
    n = len(real)
    j = 0
    for i in range(1, n):
        bit = n // 2
        while j & bit:
            j ^= bit
            bit //= 2
        j ^= bit
        if i < j:
            real[i], real[j] = real[j], real[i]
            imag[i], imag[j] = imag[j], imag[i]
    length = 2
    while length <= n:
        half = length // 2
        stride = n // length
        for start in range(0, n, length):
            for j in range(half):
                k = j * stride
                c = cosine[k]
                s = sine[k] if inverse else -sine[k]
                a = start + j
                b = a + half
                re = real[b] * c - imag[b] * s
                im = real[b] * s + imag[b] * c
                real[b], imag[b] = real[a] - re, imag[a] - im
                real[a] += re
                imag[a] += im
        length *= 2
    if inverse:
        for i in range(n):
            real[i] /= n
            imag[i] /= n


def _gaussian_fft_pass(values, rows, cols, weights, horizontal):
    # Zero padding preserves linear convolution. A symmetric kernel has a real
    # spectrum, so two independent lanes fit in one complex transform.
    axis, lanes = (cols, rows) if horizontal else (rows, cols)
    radius = len(weights) - 1
    n = 1
    while n < axis + radius:
        n *= 2
    cosine = [math.cos(2.0 * math.pi * k / n) for k in range(n // 2)]
    sine = [math.sin(2.0 * math.pi * k / n) for k in range(n // 2)]
    real, imag = [0.0] * n, [0.0] * n
    real[0] = weights[0]
    for k in range(1, radius + 1):
        real[k] = real[n - k] = weights[k]
    _transform(real, imag, False, cosine, sine)
    spectrum = real[:]
    prefix = [0.0] * len(weights)
    for k in range(1, radius + 1):
        prefix[k] = prefix[k - 1] + weights[k]
    norm = []
    for i in range(axis):
        total = weights[0] + prefix[min(i, radius)] + prefix[min(axis - 1 - i, radius)]
        if i <= radius: total -= weights[i] * 0.5
        if axis - 1 - i <= radius: total -= weights[axis - 1 - i] * 0.5
        norm.append(total)
    out = [0.0] * len(values)
    for lane in range(0, lanes, 2):
        real, imag = [0.0] * n, [0.0] * n
        for i in range(axis):
            edge = 0.5 if i == 0 or i == axis - 1 else 1.0
            real[i] = values[lane * cols + i if horizontal else i * cols + lane] * edge
            if lane + 1 < lanes:
                imag[i] = values[(lane + 1) * cols + i if horizontal else i * cols + lane + 1] * edge
        _transform(real, imag, False, cosine, sine)
        for i in range(n):
            real[i] *= spectrum[i]
            imag[i] *= spectrum[i]
        _transform(real, imag, True, cosine, sine)
        for i in range(axis):
            out[lane * cols + i if horizontal else i * cols + lane] = real[i] / norm[i]
            if lane + 1 < lanes:
                out[(lane + 1) * cols + i if horizontal else i * cols + lane + 1] = imag[i] / norm[i]
    return out

if smooth_radius_in is None: smooth_radius_in = 0.0
sigma = float(smooth_radius_in)
cols_i = int(cols)
rows_i = int(rows)
pts = list(pts)
if sigma > 0.0 and any(p.Z != pts[0].Z for p in pts):
    xs = [p.X for p in pts]
    ys = [p.Y for p in pts]
    zv = [p.Z for p in pts]
    pitches = [abs(xs[1] - xs[0]), abs(ys[cols_i] - ys[0])]
    for axis in range(2):
        size = cols_i if axis == 0 else rows_i
        pitch = pitches[axis]
        radius = min(size - 1, int(math.ceil(3.0 * sigma / pitch)))
        weights = [math.exp(-0.5 * (i * pitch / sigma) ** 2) for i in range(radius + 1)]
        if len(weights) > 32:
            zv = _gaussian_fft_pass(zv, rows_i, cols_i, weights, axis == 0)
            continue
        out = [0.0] * len(zv)
        for j in range(rows_i):
            for i in range(cols_i):
                total = 0.0
                weighted = 0.0
                for d in range(-radius, radius + 1):
                    x = i + d if axis == 0 else i
                    y = j if axis == 0 else j + d
                    if x < 0 or x >= cols_i or y < 0 or y >= rows_i:
                        continue
                    # Half-weight physical panel endpoints before kernel renormalization.
                    index = x if axis == 0 else y
                    w = weights[abs(d)] * (0.5 if index == 0 or index == size - 1 else 1.0)
                    weighted += zv[y * cols_i + x] * w
                    total += w
                out[j * cols_i + i] = weighted / total
        zv = out
    pts = [rg.Point3d(xs[k], ys[k], zv[k]) for k in range(len(zv))]
"""

    PRESETS_SCRIPT = """#! python 2
# GHPython component script — MeshCraft | Presets
# Runtime: IronPython 2.7 (legacy GhPython component, Rhino 9)
#
# Inputs:  preset (str) — name of preset to load
# Outputs: noise_type, frequency, amplitude, invert, peak_exp, valley_exp,
#          valley_floor, offset, octaves, persistence, lacunarity, distortion,
#          cell_jitter, cell_metric, mesh_x, mesh_y, smooth_radius_in,
#          gabor_angle, gabor_bw
#
# Usage: wire any output to the matching input on Noise/Shape/Smooth components
#        to override the slider value for that parameter.

PRESETS = {
    'gentle-waves': {'noise_type': 'simplex', 'frequency': 0.06, 'amplitude': 0.5, 'peak_exp': 0.5, 'valley_exp': 0.5, 'valley_floor': 0.0, 'offset': 0, 'octaves': 2, 'persistence': 0.3, 'lacunarity': 2, 'distortion': 0, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.07813763041664107},
    'organic-terrain': {'noise_type': 'simplex', 'frequency': 0.1, 'amplitude': 0.8, 'peak_exp': 0.84, 'valley_exp': 0.84, 'valley_floor': 0.0, 'offset': 0, 'octaves': 4, 'persistence': 0.55, 'lacunarity': 2, 'distortion': 0.3, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.040350098842101466},
    'sharp-ridges': {'noise_type': 'ridged', 'frequency': 0.08, 'amplitude': 0.5, 'peak_exp': 2.7, 'valley_exp': 2.7, 'valley_floor': 0.0, 'offset': 0, 'octaves': 3, 'persistence': 0.5, 'lacunarity': 2.2, 'distortion': 0, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.0},
    'voronoi-cells': {'noise_type': 'voronoi', 'frequency': 0.15, 'amplitude': 0.3, 'peak_exp': 0.8, 'valley_exp': 0.8, 'valley_floor': 0.0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.06988842128494586},
    'subtle-texture': {'noise_type': 'perlin', 'frequency': 0.12, 'amplitude': 0.25, 'peak_exp': 0.5, 'valley_exp': 0.5, 'valley_floor': 0.0, 'offset': 0, 'octaves': 3, 'persistence': 0.4, 'lacunarity': 2.5, 'distortion': 0.1, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.0754881226948038},
    'deep-carve': {'noise_type': 'simplex', 'frequency': 0.05, 'amplitude': 2, 'peak_exp': 1.7999999999999998, 'valley_exp': 1.7999999999999998, 'valley_floor': 0.0, 'offset': 0, 'octaves': 5, 'persistence': 0.6, 'lacunarity': 1.8, 'distortion': 0.4, 'mesh_x': 24, 'mesh_y': 18, 'smooth_radius_in': 0.0},
    'sculptural': {'noise_type': 'simplex', 'frequency': 0.04, 'amplitude': 1.5, 'peak_exp': 1.4489999999999998, 'valley_exp': 0.28174999999999994, 'valley_floor': 0.7055174172996764, 'offset': 0, 'octaves': 3, 'persistence': 0.55, 'lacunarity': 1.8, 'distortion': 0.4, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.0605251482631522},
    'hard-wave': {'noise_type': 'simplex', 'frequency': 0.05, 'amplitude': 1.2, 'peak_exp': 1.32, 'valley_exp': 0.198, 'valley_floor': 0.8286104444190472, 'offset': 0, 'octaves': 2, 'persistence': 0.4, 'lacunarity': 2, 'distortion': 0.25, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.07813763041664107},
    'eroded-stone': {'noise_type': 'ridged', 'frequency': 0.06, 'amplitude': 0.5, 'peak_exp': 1.56, 'valley_exp': 0.41600000000000004, 'valley_floor': 0.7079503136385321, 'offset': 0, 'octaves': 4, 'persistence': 0.5, 'lacunarity': 2.2, 'distortion': 0.35, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.03494421064247293},
    'billowy-clouds': {'noise_type': 'billow', 'frequency': 0.07, 'amplitude': 0.8, 'peak_exp': 0.5, 'valley_exp': 0.5, 'valley_floor': 0.0, 'offset': 0, 'octaves': 3, 'persistence': 0.45, 'lacunarity': 2, 'distortion': 0.15, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.06379910807698173},
    'turbulent-marble': {'noise_type': 'billow', 'frequency': 0.08, 'amplitude': 1, 'peak_exp': 0.9099999999999999, 'valley_exp': 0.9099999999999999, 'valley_floor': 0.0, 'offset': 0, 'octaves': 5, 'persistence': 0.55, 'lacunarity': 2.2, 'distortion': 0.3, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.03494421064247293},
    'natural-ridge': {'noise_type': 'hybrid', 'frequency': 0.06, 'amplitude': 1.2, 'peak_exp': 0.792, 'valley_exp': 0.33, 'valley_floor': 0.3565477788936814, 'offset': 0, 'octaves': 4, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0.2, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.040350098842101466},
    'organic-swirl': {'noise_type': 'domainwarp', 'frequency': 0.05, 'amplitude': 1, 'peak_exp': 0.5, 'valley_exp': 0.5, 'valley_floor': 0.0, 'offset': 0, 'octaves': 3, 'persistence': 0.5, 'lacunarity': 1.8, 'distortion': 0, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.06379910807698173},
    'worley-cracks': {'noise_type': 'worley', 'frequency': 0.12, 'amplitude': 0.5, 'peak_exp': 1.04, 'valley_exp': 1.04, 'valley_floor': 0.0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0.1, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.040350098842101466},
    'brushed-metal': {'noise_type': 'gabor', 'frequency': 0.1, 'amplitude': 0.3, 'peak_exp': 0.5, 'valley_exp': 0.5, 'valley_floor': 0.0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0, 'gabor_angle': 15, 'gabor_bw': 1.2, 'mesh_x': 36, 'mesh_y': 24, 'smooth_radius_in': 0.03494421064247293},
    'relief-vertical': {'noise_type': 'voronoi-relief', 'frequency': 0.2, 'amplitude': 0.75, 'peak_exp': 1, 'valley_exp': 1, 'valley_floor': 0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0.55, 'relief_warp_freq': 0.16, 'warp_curl': 0, 'relief_cell_size': 0.8, 'relief_jitter': 0.95, 'relief_relax_iter': 1, 'relief_polarity': 'domes', 'relief_profile': 'parabolic', 'relief_seam_depth': 0.95, 'relief_wall_width': 0.08, 'relief_anisotropy': 0, 'relief_anisotropy_angle': 0, 'relief_attractor_mode': 'vertical', 'relief_attractor_x': 0.5, 'relief_attractor_y': 0, 'relief_attractor_radius': 0.5, 'relief_attractor_falloff': 2.2, 'relief_density_strength': 1.8, 'relief_intensity_strength': 1, 'relief_transition_softness': 0.45, 'relief_base_mode': 'wave', 'relief_base_amp': 0.5, 'relief_base_freq': 0.2, 'relief_cell_size_gradient': 1, 'relief_void_strength': 0.7, 'relief_invert_profile': 0, 'relief_seam_sharpness': 0, 'relief_pillow': 0, 'relief_pillow_coverage': 0.6, 'relief_attractor_noise': 0, 'relief_attractor_noise_freq': 0.3, 'relief_density_noise': 0.3, 'relief_density_noise_freq': 0.16, 'relief_radial_foci_count': 0, 'relief_radial_focus1_x': 0.5, 'relief_radial_focus1_y': 0.25, 'relief_radial_focus2_x': 0.25, 'relief_radial_focus2_y': 0.6, 'relief_radial_focus3_x': 0.75, 'relief_radial_focus3_y': 0.8, 'relief_radial_strength': 1.5, 'relief_radial_falloff': 0.3, 'relief_radial_grow': 0.45, 'relief_radial_warp': 0.4, 'relief_radial_mode': 'rays', 'mesh_x': 12, 'mesh_y': 24, 'smooth_radius_in': 0.027317146052007444},
    'relief-radial': {'noise_type': 'voronoi-relief', 'frequency': 0.15, 'amplitude': 1.333333333333333, 'peak_exp': 1, 'valley_exp': 1, 'valley_floor': 0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0.4, 'relief_warp_freq': 0.105, 'warp_curl': 0, 'relief_cell_size': 1.733333333333333, 'relief_jitter': 0.8, 'relief_relax_iter': 1, 'relief_polarity': 'pockets', 'relief_profile': 'cosine', 'relief_seam_depth': 0.7, 'relief_wall_width': 0.12, 'relief_anisotropy': 0.25, 'relief_anisotropy_angle': 35, 'relief_attractor_mode': 'radial', 'relief_attractor_x': 0.62, 'relief_attractor_y': 0.42, 'relief_attractor_radius': 0.55, 'relief_attractor_falloff': 0.9, 'relief_density_strength': 2, 'relief_intensity_strength': 0.55, 'relief_transition_softness': 0.15, 'relief_base_mode': 'wave', 'relief_base_amp': 0.25, 'relief_base_freq': 0.09, 'relief_cell_size_gradient': 0.8, 'relief_void_strength': 0.38, 'relief_invert_profile': 0, 'relief_seam_sharpness': 0, 'relief_pillow': 0.45, 'relief_pillow_coverage': 0.75, 'relief_depth_variation': 0.2, 'relief_junction_lift': 0.25, 'relief_crest_variation': 0.15, 'relief_attractor_noise': 0.25, 'relief_attractor_noise_freq': 0.15, 'relief_density_noise': 0.55, 'relief_density_noise_freq': 0.09, 'relief_radial_foci_count': 0, 'relief_radial_focus1_x': 0.5, 'relief_radial_focus1_y': 0.25, 'relief_radial_focus2_x': 0.25, 'relief_radial_focus2_y': 0.6, 'relief_radial_focus3_x': 0.75, 'relief_radial_focus3_y': 0.8, 'relief_radial_strength': 1.5, 'relief_radial_falloff': 0.3, 'relief_radial_grow': 0.45, 'relief_radial_warp': 0.4, 'relief_radial_mode': 'rays', 'mesh_x': 16, 'mesh_y': 24, 'smooth_radius_in': 0.028355159145325215},
    'relief-pockets': {'noise_type': 'voronoi-relief', 'frequency': 0.2, 'amplitude': 1.2, 'peak_exp': 1, 'valley_exp': 1, 'valley_floor': 0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0.35, 'relief_warp_freq': 0.12, 'warp_curl': 0, 'relief_cell_size': 2, 'relief_jitter': 0.85, 'relief_relax_iter': 1, 'relief_polarity': 'pockets', 'relief_profile': 'cosine', 'relief_seam_depth': 0.62, 'relief_wall_width': 0.11, 'relief_anisotropy': 0.2, 'relief_anisotropy_angle': 75, 'relief_attractor_mode': 'vertical', 'relief_attractor_x': 0.5, 'relief_attractor_y': 0, 'relief_attractor_radius': 0.5, 'relief_attractor_falloff': 0.35, 'relief_density_strength': 1.2, 'relief_intensity_strength': 0.9, 'relief_transition_softness': 0.35, 'relief_base_mode': 'wave', 'relief_base_amp': 0.4, 'relief_base_freq': 0.14, 'relief_cell_size_gradient': 0.8, 'relief_void_strength': 0, 'relief_invert_profile': 0, 'relief_seam_sharpness': 0, 'relief_pillow': 0.5, 'relief_pillow_coverage': 0.85, 'relief_depth_variation': 0.35, 'relief_junction_lift': 0.3, 'relief_crest_variation': 0.5, 'relief_attractor_noise': 0.5, 'relief_attractor_noise_freq': 0.2, 'relief_density_noise': 1, 'relief_density_noise_freq': 0.09, 'relief_radial_foci_count': 1, 'relief_radial_focus1_x': 0.3, 'relief_radial_focus1_y': 0.42, 'relief_radial_focus2_x': 0.25, 'relief_radial_focus2_y': 0.6, 'relief_radial_focus3_x': 0.75, 'relief_radial_focus3_y': 0.8, 'relief_radial_strength': 2.2, 'relief_radial_falloff': 0.32, 'relief_radial_grow': 1.6, 'relief_radial_warp': 0.5, 'relief_radial_mode': 'rays', 'mesh_x': 12, 'mesh_y': 24, 'smooth_radius_in': 0.020175049421050733},
    'relief-starburst': {'noise_type': 'voronoi-relief', 'frequency': 0.15, 'amplitude': 1, 'peak_exp': 1, 'valley_exp': 1, 'valley_floor': 0, 'offset': 0, 'octaves': 1, 'persistence': 0.5, 'lacunarity': 2, 'distortion': 0.35, 'relief_warp_freq': 0.105, 'warp_curl': 0, 'relief_cell_size': 1.2, 'relief_jitter': 0.55, 'relief_relax_iter': 1, 'relief_polarity': 'pockets', 'relief_profile': 'cosine', 'relief_seam_depth': 0.5, 'relief_wall_width': 0.08, 'relief_anisotropy': 0, 'relief_anisotropy_angle': 0, 'relief_attractor_mode': 'none', 'relief_attractor_x': 0.5, 'relief_attractor_y': 0.5, 'relief_attractor_radius': 0.5, 'relief_attractor_falloff': 1, 'relief_density_strength': 0, 'relief_intensity_strength': 1, 'relief_transition_softness': 0.5, 'relief_base_mode': 'wave', 'relief_base_amp': 0.5, 'relief_base_freq': 0.09, 'relief_cell_size_gradient': 0.4, 'relief_void_strength': 0, 'relief_invert_profile': 0, 'relief_seam_sharpness': 0, 'relief_pillow': 0, 'relief_pillow_coverage': 0.5, 'relief_depth_variation': 0.35, 'relief_junction_lift': 0.25, 'relief_crest_variation': 0.4, 'relief_attractor_noise': 0.2, 'relief_attractor_noise_freq': 0.18, 'relief_density_noise': 0.2, 'relief_density_noise_freq': 0.12, 'relief_radial_foci_count': 3, 'relief_radial_focus1_x': 0.7, 'relief_radial_focus1_y': 0.18, 'relief_radial_focus2_x': 0.2, 'relief_radial_focus2_y': 0.5, 'relief_radial_focus3_x': 0.75, 'relief_radial_focus3_y': 0.85, 'relief_radial_strength': 1.2, 'relief_radial_falloff': 0.3, 'relief_radial_grow': 0.3, 'relief_radial_warp': 0.65, 'relief_radial_mode': 'rays', 'mesh_x': 8, 'mesh_y': 24, 'smooth_radius_in': 0.007765380142771763},
}

p = PRESETS.get(str(preset), PRESETS['gentle-waves'])
invert = False
cell_jitter = 1.0
cell_metric = 'euclidean'

noise_type   = p['noise_type']
frequency    = p['frequency']
amplitude    = p['amplitude']
peak_exp     = p['peak_exp']
valley_exp   = p['valley_exp']
valley_floor = p['valley_floor']
offset       = p['offset']
octaves      = p['octaves']
persistence  = p['persistence']
lacunarity   = p['lacunarity']
distortion   = p['distortion']
mesh_x       = p['mesh_x']
mesh_y       = p['mesh_y']
smooth_radius_in = p['smooth_radius_in']
gabor_angle  = p.get('gabor_angle', 45.0)
gabor_bw     = p.get('gabor_bw', 1.5)
# Voronoi Relief outputs (only meaningful when noise_type == 'voronoi-relief'; non-relief
# presets fall back to the in-component defaults via .get).
relief_cell_size           = p.get('relief_cell_size',           1.5)
relief_jitter              = p.get('relief_jitter',              0.7)
relief_relax_iter          = p.get('relief_relax_iter',          1)
relief_polarity            = p.get('relief_polarity',            'domes')
relief_profile             = p.get('relief_profile',             'hemisphere')
relief_seam_depth          = p.get('relief_seam_depth',          0.6)
relief_anisotropy          = p.get('relief_anisotropy',          0.0)
relief_anisotropy_angle    = p.get('relief_anisotropy_angle',    0.0)
relief_attractor_mode      = p.get('relief_attractor_mode',      'none')
relief_attractor_x         = p.get('relief_attractor_x',         0.5)
relief_attractor_y         = p.get('relief_attractor_y',         0.5)
relief_attractor_radius    = p.get('relief_attractor_radius',    0.5)
relief_attractor_falloff   = p.get('relief_attractor_falloff',   1.0)
relief_density_strength    = p.get('relief_density_strength',    0.0)
relief_intensity_strength  = p.get('relief_intensity_strength',  1.0)
relief_transition_softness = p.get('relief_transition_softness', 0.3)
relief_base_mode           = p.get('relief_base_mode',           'flat')
relief_cell_size_gradient  = p.get('relief_cell_size_gradient',  0.0)
relief_void_strength       = p.get('relief_void_strength',       0.0)
relief_attractor_noise     = p.get('relief_attractor_noise',     0.0)
relief_attractor_noise_freq= p.get('relief_attractor_noise_freq',0.15)
relief_invert_profile      = p.get('relief_invert_profile',      0.0)
relief_seam_sharpness      = p.get('relief_seam_sharpness',      0.0)
relief_base_amp            = p.get('relief_base_amp',            0.0)
relief_base_freq           = p.get('relief_base_freq',           0.1)
relief_wall_width          = p.get('relief_wall_width',          0.0)
relief_density_noise       = p.get('relief_density_noise',       0.0)
relief_density_noise_freq  = p.get('relief_density_noise_freq',  0.08)
relief_pillow              = p.get('relief_pillow',              0.0)
relief_pillow_coverage     = p.get('relief_pillow_coverage',     0.6)
relief_depth_variation     = p.get('relief_depth_variation',     0.0)
relief_junction_lift       = p.get('relief_junction_lift',       0.0)
relief_crest_variation     = p.get('relief_crest_variation',     0.0)
relief_radial_foci_count   = p.get('relief_radial_foci_count',   0)
relief_radial_focus1_x     = p.get('relief_radial_focus1_x',     0.5)
relief_radial_focus1_y     = p.get('relief_radial_focus1_y',     0.25)
relief_radial_focus2_x     = p.get('relief_radial_focus2_x',     0.25)
relief_radial_focus2_y     = p.get('relief_radial_focus2_y',     0.6)
relief_radial_focus3_x     = p.get('relief_radial_focus3_x',     0.75)
relief_radial_focus3_y     = p.get('relief_radial_focus3_y',     0.8)
relief_radial_strength     = p.get('relief_radial_strength',     1.5)
relief_radial_falloff      = p.get('relief_radial_falloff',      0.3)
relief_radial_grow         = p.get('relief_radial_grow',         0.45)
relief_radial_warp         = p.get('relief_radial_warp',         0.4)
relief_radial_mode         = p.get('relief_radial_mode',         'rays')
relief_warp_freq           = p.get('relief_warp_freq',           0.08)

relief_cut_depth_in = min(2.6, amplitude)
"""

    # ── Builder helpers ────────────────────────────────────────────────────
    _dbg("Step 3: Creating GH_Document...")
    doc = ghk.GH_Document()
    _dbg("  GH_Document created: " + str(type(doc)))

    def make_ghpy(nickname, script, x, y):
        _dbg("  Creating component: " + nickname)
        c = ZuiPythonComponent()
        c.NickName = nickname
        c.Name = nickname
        c.Description = nickname
        c.CreateAttributes()
        _dbg("    Attributes created, setting Code (" + str(len(script)) + " chars)...")
        try:
            c.Code = script
            _dbg("    Code set OK")
        except Exception as ex:
            _dbg("    WARNING: Code setter failed: " + str(ex))
            _dbg("    HiddenCodeInput = " + str(c.HiddenCodeInput) if hasattr(c, 'HiddenCodeInput') else "    (no HiddenCodeInput attr)")
        c.Attributes.Pivot = System.Drawing.PointF(x, y)
        doc.AddObject(c, False)
        _dbg("    Added to doc at (" + str(x) + ", " + str(y) + ")")
        return c

    def add_in(comp, name, access=ghk.GH_ParamAccess.item):
        idx = comp.Params.Input.Count
        p = comp.CreateParameter(GH_ParameterSide.Input, idx)
        p.NickName = name; p.Name = name; p.Description = name
        p.Optional = True; p.Access = access
        comp.Params.RegisterInputParam(p)
        return p

    def add_out(comp, name, access=ghk.GH_ParamAccess.item):
        idx = comp.Params.Output.Count
        p = comp.CreateParameter(GH_ParameterSide.Output, idx)
        p.NickName = name; p.Name = name; p.Description = name
        p.Access = access
        comp.Params.RegisterOutputParam(p)
        return p

    def fslider(nick, x, y, mn, mx, default, dec=2):
        s = ghs.GH_NumberSlider(); s.CreateAttributes()
        s.NickName = nick
        s.Slider.Minimum = System.Decimal(mn)
        s.Slider.Maximum = System.Decimal(mx)
        s.Slider.DecimalPlaces = dec
        s.SetSliderValue(System.Decimal(default))
        s.Attributes.Pivot = System.Drawing.PointF(x, y)
        doc.AddObject(s, False); return s

    def islider(nick, x, y, mn, mx, default):
        s = ghs.GH_NumberSlider(); s.CreateAttributes()
        s.NickName = nick
        s.Slider.Minimum = System.Decimal(mn)
        s.Slider.Maximum = System.Decimal(mx)
        s.Slider.DecimalPlaces = 0
        s.SetSliderValue(System.Decimal(default))
        s.Attributes.Pivot = System.Drawing.PointF(x, y)
        doc.AddObject(s, False); return s

    def vlist(x, y, items, default_idx=0):
        vl = ghs.GH_ValueList(); vl.CreateAttributes()
        vl.ListItems.Clear()
        for label, val in items:
            vl.ListItems.Add(ghs.GH_ValueListItem(label, '"' + val + '"'))
        vl.SelectItem(default_idx)
        vl.Attributes.Pivot = System.Drawing.PointF(x, y)
        doc.AddObject(vl, False); return vl

    # ── Noise type + preset lists ──────────────────────────────────────────
    NOISE_TYPES = [
        ("Simplex",             "simplex"),
        ("Perlin",              "perlin"),
        ("Value",               "value"),
        ("OpenSimplex2",        "opensimplex2"),
        ("Ridged",              "ridged"),
        ("Billow",              "billow"),
        ("Hybrid Multifractal", "hybrid"),
        ("Hetero Terrain",      "hetero"),
        ("Domain Warp",         "domainwarp"),
        ("Voronoi",             "voronoi"),
        ("Worley",              "worley"),
        ("Gabor",               "gabor"),
        ("Wavelet",             "wavelet"),
        ("Voronoi Relief",      "voronoi-relief"),
    ]

    # relief_* input pins added to the Noise component when the user wires the
    # voronoi-relief mode. They mirror `relief*` fields in the TS state.
    RELIEF_INPUTS = [
        "relief_cell_size", "relief_jitter", "relief_relax_iter",
        "relief_polarity", "relief_profile",
        "relief_seam_depth", "relief_cut_depth_in",
        "relief_anisotropy", "relief_anisotropy_angle",
        "relief_attractor_mode",
        "relief_attractor_x", "relief_attractor_y",
        "relief_attractor_radius", "relief_attractor_falloff",
        "relief_density_strength", "relief_intensity_strength",
        "relief_transition_softness", "relief_base_mode",
        "relief_cell_size_gradient", "relief_void_strength",
        "relief_attractor_noise", "relief_attractor_noise_freq",
        "relief_invert_profile", "relief_seam_sharpness",
        "relief_base_amp", "relief_base_freq", "relief_wall_width",
        "relief_density_noise", "relief_density_noise_freq",
        "relief_pillow", "relief_pillow_coverage",
        "relief_depth_variation", "relief_junction_lift", "relief_crest_variation",
        "relief_radial_foci_count",
        "relief_radial_focus1_x", "relief_radial_focus1_y",
        "relief_radial_focus2_x", "relief_radial_focus2_y",
        "relief_radial_focus3_x", "relief_radial_focus3_y",
        "relief_radial_strength", "relief_radial_falloff",
        "relief_radial_grow", "relief_radial_warp", "relief_radial_mode",
        "relief_warp_freq",
    ]

    PRESET_NAMES = [
        ("Gentle Waves",      "gentle-waves"),
        ("Organic Terrain",   "organic-terrain"),
        ("Sharp Ridges",      "sharp-ridges"),
        ("Voronoi Cells",     "voronoi-cells"),
        ("Subtle Texture",    "subtle-texture"),
        ("Deep Carve",        "deep-carve"),
        ("Sculptural",        "sculptural"),
        ("Hard Wave",         "hard-wave"),
        ("Eroded Stone",      "eroded-stone"),
        ("Billowy Clouds",    "billowy-clouds"),
        ("Turbulent Marble",  "turbulent-marble"),
        ("Natural Ridge",     "natural-ridge"),
        ("Organic Swirl",     "organic-swirl"),
        ("Worley Cracks",     "worley-cracks"),
        ("Brushed Metal",     "brushed-metal"),
        ("Relief Vertical",   "relief-vertical"),
        ("Relief Radial",     "relief-radial"),
        ("Relief Pockets",    "relief-pockets"),
        ("Relief Starburst",  "relief-starburst"),
    ]

    # ── Canvas x anchors ──────────────────────────────────────────────────
    SL1 = 50      # Noise Gen sliders (left column)
    NC  = 500     # Noise Gen component
    SL2 = 760     # Shape sliders
    SC  = 1150    # Shape component
    SL3 = 1410    # Smooth sliders
    SMC = 1700    # Smooth component
    PVL = -300    # Preset value list (far left)
    PC  = 50      # Presets component (below noise block)
    DY  = 42      # Row height

    a = "checkpoint: step 3 - scripts loaded (Noise:" + str(len(NOISE_SCRIPT)) + " Shape:" + str(len(SHAPE_SCRIPT)) + " Smooth:" + str(len(SMOOTH_SCRIPT)) + " Presets:" + str(len(PRESETS_SCRIPT)) + ")"

    # ── Create MeshCraft | Noise ───────────────────────────────────────────
    a = "checkpoint: step 4 - creating Noise component"
    noise_comp = make_ghpy("MeshCraft | Noise", NOISE_SCRIPT, NC, 330)

    ni = {}
    for name in ["noise_type","seed","frequency","octaves","persistence",
                 "lacunarity","distortion","gabor_angle","gabor_bw",
                 "mesh_x","mesh_y","resolution","cell_jitter","cell_metric"]:
        ni[name] = add_in(noise_comp, name)
    # Voronoi-relief input pins. Unwired by default — the embedded NOISE_SCRIPT
    # handles missing/None values via `_relief_default`, so these pins can sit
    # empty when noise_type != 'voronoi-relief'.
    for name in RELIEF_INPUTS:
        ni[name] = add_in(noise_comp, name)

    no = {}
    no["z_values"] = add_out(noise_comp, "z_values", ghk.GH_ParamAccess.list)
    no["cols"]     = add_out(noise_comp, "cols")
    no["rows"]     = add_out(noise_comp, "rows")
    no["mesh_x"]   = add_out(noise_comp, "mesh_x")
    no["mesh_y"]   = add_out(noise_comp, "mesh_y")

    # ── Create MeshCraft | Shape ───────────────────────────────────────────
    shape_comp = make_ghpy("MeshCraft | Shape", SHAPE_SCRIPT, SC, 380)

    si = {}
    si["z_values"] = add_in(shape_comp, "z_values", ghk.GH_ParamAccess.list)
    for name in ["cols","rows","mesh_x","mesh_y"]:
        si[name] = add_in(shape_comp, name)
    for name in ["amplitude","invert","peak_exp","valley_exp",
                 "valley_floor","offset"]:
        si[name] = add_in(shape_comp, name)

    so = {}
    so["pts"]  = add_out(shape_comp, "pts",  ghk.GH_ParamAccess.list)
    so["cols"] = add_out(shape_comp, "cols")
    so["rows"] = add_out(shape_comp, "rows")

    # ── Create MeshCraft | Smooth ──────────────────────────────────────────
    smooth_comp = make_ghpy("MeshCraft | Smooth", SMOOTH_SCRIPT, SMC, 360)

    smi = {}
    smi["pts"]         = add_in(smooth_comp, "pts",  ghk.GH_ParamAccess.list)
    # Persist RhinoCommon points; an unset hint reopens with GhPython's GUID marshalling.
    smi["pts"].TypeHint = GH_Point3dHint()
    smi["cols"]        = add_in(smooth_comp, "cols")
    smi["rows"]        = add_in(smooth_comp, "rows")
    smi["smooth_radius_in"] = add_in(smooth_comp, "smooth_radius_in")

    smo = {}
    smo["pts"] = add_out(smooth_comp, "pts", ghk.GH_ParamAccess.list)

    # ── Create MeshCraft | Presets ─────────────────────────────────────────
    preset_comp = make_ghpy("MeshCraft | Presets", PRESETS_SCRIPT, PC + 300, 720)

    pri = {}
    pri["preset"] = add_in(preset_comp, "preset")

    pro = {}
    for name in ["noise_type","frequency","amplitude","invert","peak_exp",
                 "valley_exp","valley_floor","offset","octaves","persistence",
                 "lacunarity","distortion",
                 "mesh_x","mesh_y","smooth_radius_in","gabor_angle","gabor_bw","cell_jitter","cell_metric"]:
        pro[name] = add_out(preset_comp, name)
    # Voronoi-relief preset outputs — wire to the Noise component's matching pins
    # to use the relief presets (relief-vertical / relief-radial / relief-pockets).
    for name in RELIEF_INPUTS:
        pro[name] = add_out(preset_comp, name)

    a = "checkpoint: step 5 - creating sliders"
    # ── Sliders: Noise Gen ────────────────────────────────────────────────
    Y = 100
    vl_noise = vlist(SL1, Y, NOISE_TYPES, 0)                              ; Y += DY
    sl = {}
    sl["seed"]        = islider("seed",        SL1, Y,   0, 999,  0)      ; Y += DY
    sl["frequency"]   = fslider("frequency",   SL1, Y, .01,  .5, .1)      ; Y += DY
    sl["octaves"]     = islider("octaves",      SL1, Y,   1,   8,  2)      ; Y += DY
    sl["persistence"] = fslider("persistence", SL1, Y,  .1,  .9, .5)      ; Y += DY
    sl["lacunarity"]  = fslider("lacunarity",  SL1, Y, 1.0, 4.0, 2.0)     ; Y += DY
    sl["distortion"]  = fslider("distortion",  SL1, Y, 0.0, 1.0, 0.0)     ; Y += DY
    sl["gabor_angle"] = fslider("gabor_angle", SL1, Y, 0.0, 180., 45., 1) ; Y += DY
    sl["gabor_bw"]    = fslider("gabor_bw",    SL1, Y, 0.1, 3.0, 1.5)     ; Y += DY
    sl["cell_jitter"] = fslider("cell_jitter", SL1, Y, 0.0, 1.0, 1.0) ; Y += DY
    vl_metric = vlist(SL1, Y, [("Euclidean", "euclidean"), ("Manhattan", "manhattan"), ("Chebyshev", "chebyshev")], 0) ; Y += DY
    sl["mesh_x"]      = fslider("mesh_x",      SL1, Y, 1.0, 36., 36., 1)  ; Y += DY
    sl["mesh_y"]      = fslider("mesh_y",      SL1, Y, 1.0, 24., 24., 1)  ; Y += DY
    sl["resolution"]  = islider("resolution",   SL1, Y,  16, 256, 96)      ; Y += DY

    # ── Sliders: Shape ────────────────────────────────────────────────────
    Y = 100
    sl["amplitude"]    = fslider("amplitude",    SL2, Y, .01, 2.6, .65)   ; Y += DY
    sl["invert"] = islider("invert", SL2, Y, 0, 1, 0) ; Y += DY
    sl["peak_exp"]     = fslider("Peak Shape",     SL2, Y, 0.1, 5.4, 0.5)   ; Y += DY
    sl["valley_exp"]   = fslider("Valley Shape",   SL2, Y, 0.1, 5.4, 0.5)   ; Y += DY
    sl["valley_floor"] = fslider("valley_floor", SL2, Y, 0.0, 1.0, 0.0)   ; Y += DY
    sl["offset"]       = fslider("offset",       SL2, Y,-2.0, 2.0, 0.0)   ; Y += DY

    # ── Sliders: Smooth ───────────────────────────────────────────────────
    Y = 100
    sl["smooth_radius_in"] = fslider("smooth_radius_in", SL3, Y, 0., 1., 0.) ; Y += DY

    # ── Preset value list (placed left of noise block, y=720) ─────────────
    vl_preset = vlist(PVL, 720, PRESET_NAMES, 0)

    a = "checkpoint: step 6 - wiring " + str(len(sl)) + " sliders"
    # ── Wire: sliders → Noise Gen ─────────────────────────────────────────
    ni["noise_type"].AddSource(vl_noise)
    ni["cell_jitter"].AddSource(sl["cell_jitter"])
    ni["cell_metric"].AddSource(vl_metric)
    for k in ["seed","frequency","octaves","persistence","lacunarity",
              "distortion","gabor_angle","gabor_bw","mesh_x","mesh_y","resolution"]:
        ni[k].AddSource(sl[k])

    # ── Wire: Noise Gen → Shape ───────────────────────────────────────────
    si["z_values"].AddSource(no["z_values"])
    si["cols"].AddSource(no["cols"])
    si["rows"].AddSource(no["rows"])
    si["mesh_x"].AddSource(no["mesh_x"])
    si["mesh_y"].AddSource(no["mesh_y"])

    # ── Wire: sliders → Shape ─────────────────────────────────────────────
    for k in ["amplitude","invert","peak_exp","valley_exp",
              "valley_floor","offset"]:
        si[k].AddSource(sl[k])

    # ── Wire: Shape → Smooth ──────────────────────────────────────────────
    smi["pts"].AddSource(so["pts"])
    smi["cols"].AddSource(so["cols"])
    smi["rows"].AddSource(so["rows"])
    smi["smooth_radius_in"].AddSource(sl["smooth_radius_in"])
    ni["relief_cut_depth_in"].AddSource(sl["amplitude"])

    # ── Wire: preset VL → Presets comp (outputs remain unwired) ──────────
    pri["preset"].AddSource(vl_preset)
    # To use a preset: right-click any Noise/Shape/Smooth input,
    # disconnect its slider, and wire the matching Presets output into it.

    a = "checkpoint: step 7 - saving (" + str(doc.ObjectCount) + " objects) to " + _sp

    io = ghk.GH_DocumentIO(doc)
    ok = io.SaveQuiet(_sp)

    if ok and os.path.isfile(_sp):
        fsize = os.path.getsize(_sp)
        a = "SUCCESS: saved " + _sp + " (" + str(fsize) + " bytes, " + str(doc.ObjectCount) + " objects)"
    elif ok:
        a = "WARNING: SaveQuiet=True but file not found at " + _sp
    else:
        a = "FAILED: SaveQuiet returned False for " + _sp

except Exception as e:
    if str(e) != "EARLY_EXIT":
        _dbg("EXCEPTION: " + str(e))
        _dbg("Type: " + str(type(e).__name__))
        _dbg("Traceback:")
        _dbg(traceback.format_exc())
    a = "\n".join(_log)
