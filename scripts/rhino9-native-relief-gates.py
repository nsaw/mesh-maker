#! python 2
"""Run this repo's two native-relief gates inside the OPEN Rhino 9 without quitting it:

  ~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-run.sh \\
    /Users/sawyer/Code/mesh-maker/scripts/rhino9-native-relief-gates.py /tmp/rhino9-gates.json 900

The parity gate is pointed at the Rhino 9 Libraries copy, because once Grasshopper has loaded
MeshCraftNoise by name a second copy at another path cannot be the one under test. Gate a new build
in a fresh Rhino 9 session before deploying it (see grasshopper/VORONOI_RELIEF_NATIVE.md), then deploy,
then run this. Writes <out>-parity.json, <out>-component.json and a summary at <out>."""
import json, os
OUT = os.environ.get("RHINO_PROBE_OUT", "/tmp/rhino9-gates.json")
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = ("/Users/sawyer/Library/Application Support/McNeel/Rhinoceros/9.0/Plug-ins/"
       "Grasshopper (b45a29b1-4343-4035-989e-044e8580d9cf)/Libraries/MeshCraftNoise.dll")
summary = {}
for name, rel in (("parity", "rhino-native-relief-dll-parity.py"), ("component", "rhino-native-relief-component.py")):
    path = os.path.join(HERE, rel)
    src = open(path).read()
    assert "_-Exit" not in src, "%s runs an Exit command; it would quit Rhino 9" % rel
    os.environ["RHINO_PROBE_OUT"] = os.path.splitext(OUT)[0] + "-" + name + ".json"
    os.environ["MESHCRAFT_DLL"] = LIB
    exec(compile(src, path, "exec"), {"__file__": path, "__name__": "__main__"})
    result = json.load(open(os.environ["RHINO_PROBE_OUT"]))
    summary[name] = {"passed": result.get("passed"), "error": result.get("error"), "file": os.environ["RHINO_PROBE_OUT"]}
os.environ.pop("MESHCRAFT_DLL", None)  # the Rhino 9 process outlives this run; leave no override behind
summary["passed"] = all(v["passed"] is True for v in summary.values())
f = open(OUT, "w"); f.write(json.dumps(summary, indent=1)); f.close()
if not summary["passed"]:
    # Raise so rhino-run.sh's receipt says error and the launcher exits non-zero.
    raise RuntimeError("native relief gates failed: %s" % json.dumps(summary))
