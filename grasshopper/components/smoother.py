# GHPython component script: MeshCraft | Smooth
# Runtime: IronPython 2.7 (Rhino 7)
# Inputs: pts (list of Point3d), cols, rows, smooth_radius_in (Gaussian sigma, inches)
# Outputs: pts (list of Point3d)
import math
import Rhino.Geometry as rg

if smooth_radius_in is None: smooth_radius_in = 0.0
sigma = float(smooth_radius_in)
cols_i = int(cols)
rows_i = int(rows)
pts = list(pts)
if sigma > 0.0:
    xs = [p.X for p in pts]
    ys = [p.Y for p in pts]
    zv = [p.Z for p in pts]
    pitches = [abs(xs[1] - xs[0]), abs(ys[cols_i] - ys[0])]
    for axis in range(2):
        size = cols_i if axis == 0 else rows_i
        pitch = pitches[axis]
        radius = min(size - 1, int(math.ceil(3.0 * sigma / pitch)))
        weights = [math.exp(-0.5 * (i * pitch / sigma) ** 2) for i in range(radius + 1)]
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
