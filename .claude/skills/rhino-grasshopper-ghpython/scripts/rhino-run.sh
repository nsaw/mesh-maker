#!/usr/bin/env bash
# Run one Python script in Rhino on this Mac and wait for proof that it ran.
#
#   rhino-run.sh [--rhino 7] script.py result.json [timeout_seconds]
#   rhino-run.sh --rhino 9 [--pid N] [--doc PATH] script.py result.json [timeout_seconds]
#
# Rhino 7 (the default, so existing callers keep working): launches its own Rhino 7 with
# -runscript, runs the IronPython script through -_RunPythonScript and waits for result.json.
# The script writes result.json itself (path in the RHINO_PROBE_OUT environment variable) and
# ends with Rhino.RhinoApp.RunScript("_-Exit _No", False), which quits the Rhino 7 it started.
# Refuses when a Rhino 7 is already running: on 2026-11-10 a second instance opened no window and
# produced nothing in 200 s. A running Rhino 9 does not block it; on 2026-12-01 Rhino 7 ran three
# -runscript jobs to completion while Rhino 9 stayed up.
#
# Rhino 9: never launches or quits Rhino. It sends the script to an ALREADY RUNNING Rhino 9 through
# the rhinocode CLI and leaves that session open. Measured on 9.1.26315.13002, 2026-12-01:
#   - rhinocode finds no instance unless TMPDIR is the per-user temp dir, so it is exported here;
#   - it exits 0 when the script raises, when the script path is missing and when -r names a dead
#     pipe, and script print output does not come back on stdout.
# So success is decided only by a receipt this launcher's wrapper writes inside Rhino, carrying a
# nonce generated for this run. No receipt, a receipt with another nonce, or status "error" exits
# non-zero whatever rhinocode returned. The script still writes result.json itself; inside the
# wrapper os.environ["RHINO_PROBE_OUT"] is that path and the globals RHINO_RUN_OUT and
# RHINO_RUN_NONCE are set. A first line "#! python 2" runs it in IronPython 2.7.12; otherwise CPython 3.
# A script that would run an Exit command is refused: it would quit Nick's Rhino 9.
# Rhino 9 needs its script server: run _StartScriptServer once per Rhino session. If rhinocode lists
# no instance, this launcher tries that command through the McNeel MCP listener and lists again.
#
# Exit codes: 0 ok, 2 usage or missing script, 3 refused, 4 timeout or no receipt,
#             5 script raised, 6 stale receipt, 7 no Rhino 9 instance or ambiguous instance.
set -uo pipefail

HOST=7; PID_WANT=""; DOC_WANT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --rhino) HOST="$2"; shift 2 ;;
    --pid)   PID_WANT="$2"; shift 2 ;;
    --doc)   DOC_WANT="$2"; shift 2 ;;
    -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
    --) shift; break ;;
    -*) echo "USAGE: unknown option $1" >&2; exit 2 ;;
    *) break ;;
  esac
done
[ $# -ge 2 ] || { echo "USAGE: rhino-run.sh [--rhino 7|9] [--pid N] [--doc PATH] script.py result.json [timeout]" >&2; exit 2; }
[ -f "$1" ] || { echo "MISSING: script not found: $1" >&2; exit 2; }
SCRIPT="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
OUT_DIR="$(cd "$(dirname "$2")" 2>/dev/null && pwd)" || { echo "MISSING: result directory does not exist: $(dirname "$2")" >&2; exit 2; }
OUT="$OUT_DIR/$(basename "$2")"; T="${3:-180}"
PY=/usr/bin/python3

if [ "$HOST" = 7 ]; then
  # Match the Rhino 7 binary only. "MacOS/Rhinoceros" alone also matches Rhino 9.
  R7='Rhino 7.app/Contents/MacOS/Rhinoceros'
  if pgrep -f "$R7" >/dev/null; then
    echo "REFUSED: Rhino 7 is already running (pid $(pgrep -f "$R7" | tr '\n' ' ')). Ask Nick to close it, or use a route that needs no Rhino." >&2; exit 3
  fi
  rm -f "$OUT"
  RHINO_PROBE_OUT="$OUT" "/Applications/Rhino 7.app/Contents/MacOS/Rhinoceros" -nosplash -runscript="-_RunPythonScript \"$SCRIPT\"" >/dev/null 2>&1 &
  PID=$!
  for _ in $(seq 1 $((T / 2))); do [ -s "$OUT" ] && break; sleep 2; done
  if [ ! -s "$OUT" ]; then echo "TIMEOUT: no result after ${T}s. Killing the instance this script started (pid $PID)." >&2; kill "$PID" 2>/dev/null; exit 4; fi
  for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$PID" 2>/dev/null || break; sleep 2; done
  kill -0 "$PID" 2>/dev/null && echo "WARNING: Rhino (pid $PID) did not exit; the script may be missing its _-Exit line." >&2
  cat "$OUT"
  exit 0
fi

[ "$HOST" = 9 ] || { echo "USAGE: --rhino takes 7 or 9" >&2; exit 2; }

# ---------------------------------------------------------------- Rhino 9
APP9="/Applications/Rhino 9.app"
RC="$APP9/Contents/Resources/bin/rhinocode"
[ -x "$RC" ] || { echo "MISSING: $RC" >&2; exit 2; }
if grep -Eiq 'RunScript\([^)]*Exit' "$SCRIPT"; then
  echo "REFUSED: $SCRIPT runs an Exit command. On Rhino 9 that quits Nick's open session. Remove it; this launcher never needs it." >&2; exit 3
fi
pgrep -f 'Rhino 9.app/Contents/MacOS/Rhinoceros' >/dev/null || {
  echo "NO-INSTANCE: Rhino 9 is not running. This launcher never starts or quits Rhino 9; open it first." >&2; exit 7; }
TMPDIR="$(getconf DARWIN_USER_TEMP_DIR)"; export TMPDIR

list_json() { "$RC" list --json 2>/dev/null; }

# Pick one instance: by --pid, else by --doc, else the only one. Prints "pipeId<TAB>pid<TAB>doc".
pick() {
  "$PY" -c '
import json, sys
want_pid, want_doc = sys.argv[1], sys.argv[2]
try:
    rows = json.loads(sys.stdin.read() or "[]")
except ValueError:
    rows = []
def doc(r):
    d = r.get("activeDoc") or {}
    return d.get("location") or ""
if want_pid:
    rows = [r for r in rows if str(r.get("processId")) == want_pid]
if want_doc:
    rows = [r for r in rows if doc(r) == want_doc]
if len(rows) != 1:
    sys.stderr.write("instances matching: %d\n" % len(rows))
    sys.exit(1)
r = rows[0]
print("%s\t%s\t%s" % (r.get("pipeId", ""), r.get("processId", ""), doc(r)))
' "$PID_WANT" "$DOC_WANT"
}

LIST="$(list_json)"
if [ -z "$LIST" ] || [ "$LIST" = "[]" ]; then
  # No script server yet. Ask a live McNeel MCP listener to start it (read-only on the document).
  "$PY" - <<'EOF' >&2
import glob, json, os, sqlite3, urllib.request
# Live listeners appear as <pid>-<port>.json files until rhino-mcp-router adopts them; it then deletes the
# files and keeps them as rows of the slots table in state.db (seen 2026-12-01). Read both; keep live pids.
ai = os.path.expanduser("~/Library/Application Support/McNeel/Rhinoceros/ai")
cands = []
for f in sorted(glob.glob(os.path.join(ai, "listeners", "*.json")), key=os.path.getmtime, reverse=True):
    if not os.path.exists(f[:-5] + ".gone"):
        try:
            cands.append(json.load(open(f)))
        except Exception:
            pass
try:
    con = sqlite3.connect("file:%s?mode=ro" % os.path.join(ai, "state.db"), uri=True)
    cands += [{"pid": p, "port": q} for p, q in con.execute("select pid, port from slots where status='ready'")]
except Exception:
    pass
for info in cands:
    try:
        os.kill(int(info["pid"]), 0)
    except Exception:
        continue
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "run_command", "arguments": {"command": "_StartScriptServer"}}}).encode()
    req = urllib.request.Request("http://127.0.0.1:%s/" % info["port"], body,
        {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
        print("started the script server through MCP listener on port %s" % info["port"])
    except Exception as e:
        print("MCP listener on port %s did not answer: %s" % (info["port"], e))
    break
else:
    print("no live MCP listener (Rhino 9 has none until a document is open)")
EOF
  sleep 3; LIST="$(list_json)"
fi
SEL="$(printf '%s' "$LIST" | pick)" || {
  echo "NO-INSTANCE: could not select exactly one Rhino 9 script server (pid '${PID_WANT}', doc '${DOC_WANT}')." >&2
  echo "rhinocode list --json returned: ${LIST:-<empty>}" >&2
  echo "Run _StartScriptServer in Rhino 9, or pass --pid / --doc to choose between instances." >&2; exit 7; }
PIPE="${RHINO_RUN_PIPE:-$(printf '%s' "$SEL" | cut -f1)}"   # RHINO_RUN_PIPE exists only for the dead-pipe test
RPID="$(printf '%s' "$SEL" | cut -f2)"; RDOC="$(printf '%s' "$SEL" | cut -f3)"

NONCE="$("$PY" -c 'import uuid; print(uuid.uuid4().hex)')"
RECEIPT="$OUT.receipt.json"
WRAP="$TMPDIR/rhino-run-$NONCE.py"
FIRST="$(head -1 "$SCRIPT")"
case "$FIRST" in "#! python 2"*|"#!python 2"*) HEADER="#! python 2" ;; *) HEADER="#! python 3" ;; esac
"$PY" - "$WRAP" "$HEADER" "$SCRIPT" "$OUT" "$RECEIPT" "$NONCE" <<'EOF'
import json, sys
wrap, header, script, out, receipt, nonce = sys.argv[1:]
open(wrap, "w").write(header + "\n" + """# Generated by rhino-run.sh for one run. Runs the job script, then writes the receipt.
import json, os, sys, traceback
RHINO_RUN_SCRIPT = %s
RHINO_RUN_OUT = %s
RHINO_RUN_RECEIPT = %s
RHINO_RUN_NONCE = %s
os.environ["RHINO_PROBE_OUT"] = RHINO_RUN_OUT
_r = {"nonce": RHINO_RUN_NONCE, "script": RHINO_RUN_SCRIPT, "engine": sys.version.split()[0]}
try:
    import Rhino
    _r["rhino"] = str(Rhino.RhinoApp.Version)
    _d = Rhino.RhinoDoc.ActiveDoc
    _r["doc"] = _d.Path if _d else None
    _ns = {"__name__": "__main__", "__file__": RHINO_RUN_SCRIPT,
           "RHINO_RUN_OUT": RHINO_RUN_OUT, "RHINO_RUN_NONCE": RHINO_RUN_NONCE}
    exec(compile(open(RHINO_RUN_SCRIPT).read(), RHINO_RUN_SCRIPT, "exec"), _ns)
    _r["status"] = "ok"
except BaseException:
    _r["status"] = "error"
    _r["traceback"] = traceback.format_exc()
_f = open(RHINO_RUN_RECEIPT, "w"); _f.write(json.dumps(_r, indent=1)); _f.close()
""" % tuple(json.dumps(v) for v in (script, out, receipt, nonce)))
EOF

echo "rhino-run: Rhino 9 pid $RPID, pipe $PIPE, active doc ${RDOC:-<none>}, nonce $NONCE" >&2
RC_OUT="$("$RC" -r "$PIPE" script "$WRAP" 2>&1)"; RC_EXIT=$?
[ -n "$RC_OUT" ] && echo "rhinocode (exit $RC_EXIT, not trusted): $RC_OUT" >&2

state=""
for _ in $(seq 1 $(( (T + 1) / 2 ))); do
  if [ -s "$RECEIPT" ]; then
    state="$("$PY" -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r.get("status") if r.get("nonce")==sys.argv[2] else "stale")' "$RECEIPT" "$NONCE" 2>/dev/null)"
    if [ "$state" = ok ] || [ "$state" = error ]; then break; fi
  fi
  sleep 2
done
rm -f "$WRAP"
case "$state" in
  ok)    [ -f "$OUT" ] && cat "$OUT"; echo "RECEIPT ok: $RECEIPT" >&2; exit 0 ;;
  error) "$PY" -c 'import json,sys; print(json.load(open(sys.argv[1])).get("traceback",""))' "$RECEIPT" >&2
         echo "SCRIPT-ERROR: the script raised inside Rhino 9 (receipt $RECEIPT)." >&2; exit 5 ;;
  stale) echo "STALE: $RECEIPT is from another run (nonce differs) and no receipt for this run arrived in ${T}s." >&2; exit 6 ;;
  *)     echo "TIMEOUT: no receipt for nonce $NONCE after ${T}s. The script may still be running; check Rhino before resending." >&2; exit 4 ;;
esac
