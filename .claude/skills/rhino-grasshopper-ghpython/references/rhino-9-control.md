# Controlling Rhino 9 on the modeling Mac

How an agent reaches a running Rhino 9, which engine runs a script, and what not to call. Every row
names where it came from. "Measured" means run on this Mac against Rhino 9.1.26315.13002 (arm64,
.NET 10.0.2, macOS 27.2) on 2026-12-01; receipts are in
`~/Code/sawyer-design/working-cache/rhino-9-implementation-261201/` and the scripts that produced
them in `~/Code/sawyer-design/working-cache/scripts/rhino-9-implementation-261201/`. Rhino 9 is the
only host agents use.

## 1. Engines and entry points

| Entry point | Engine or behavior | Source |
|---|---|---|
| `rhinocode script file.py` (CLI at `/Applications/Rhino 9.app/Contents/Resources/bin/rhinocode`) | CPython 3.13.13 by default; a first line `#! python 2` runs IronPython 2.7.12 | Measured (`a1_ok.py`, `a1_py2.py` through `rhino-run.sh`) |
| `-_RunPythonScript file.py` | IronPython 2.7.12 | Measured by the plan review, `legacy_engine.py`, 2026-12-01 |
| McNeel MCP `run_python` | CPython 3.13.13; the document handle is the injected `__rhino_doc__`. The tool description says not to trust `scriptcontext.doc` or rhinoscriptsyntax there | Measured (`s01_runtime.py`); tool description from `tools/list` |
| `EditPythonScript` | Not a registered command. Registered: `RunPythonScript`, `ScriptEditor`, `StartScriptServer` | Measured, `Rhino.Commands.Command.GetCommandNames` (`s01_runtime.json`) |
| MCP commands | `MCPConnect`, `MCPStart`, `MCPStatus` | Measured, same source |
| Grasshopper commands | `Grasshopper` (GH1 1.0.0009) and `GH2` plus `GH2…` helpers | Measured, same source. `G2` is not a command |

GH1 script components in Rhino 9 (measured, `b2_libs.json`, `ComponentServer.ObjectProxies`):

| Component | GUID | State |
|---|---|---|
| GhPython Script (`GhPython.Component.ZuiPythonComponent`) | `410755b1-224a-4c1e-a407-bf32fb45ea7e` | Obsolete, hidden from the ribbon, still loads and solves. Existing Sawyer and MeshCraft definitions use it |
| Script | `c9b2d725-6f87-4b07-af90-bd9aefef68eb` | Primary |
| Python 3 Script | `719467e6-7cf5-4848-99b0-c5dd57e5442c` | Secondary |
| IronPython 2 Script | `97aa26ef-88ae-4ba6-98a6-ed6ddeca11d1` | Secondary |
| C# Script | `b6ba1144-02d6-4a2d-b53c-ec62e290eeb7` | Secondary. The old C# Script `a9a8ebd2-…` is obsolete; `mesh-maker.gh` and `mesh-maker-dllwip.gh` still carry two of them and solve |

A legacy GhPython component built, saved with `GH_DocumentIO.SaveQuiet` and reopened in Rhino 9
comes back as the same `ZuiPythonComponent`, GUID `410755b1-…`, and solves to the same bits
(measured, `b1-r9-saved-2.json`).

## 2. Finding a running Rhino 9

**rhinocode.** `rhinocode list --json` returns `pipeId`, `processId`, `activeDoc.location`.
It finds nothing unless `TMPDIR` is the per-user temp dir: set
`TMPDIR="$(getconf DARWIN_USER_TEMP_DIR)"` (measured by the plan review; `rhino-run.sh` does it and
its test ran with `TMPDIR` unset). In the 2026-12-01 session launched with `open -a`, the instance was
listed without anyone running `_StartScriptServer`; the plan review's session had run it. If the list is
empty, run `_StartScriptServer` once. `-r` takes the `pipeId` string, for example
`rhinocode_remotepipe_43136`.

**McNeel MCP listeners.** Each open document gets an HTTP listener on 127.0.0.1, starting at 10500
and counting up (measured: seven documents, ports 10500 to 10506). There is no listener until a
document is open. Two places record them, and an agent has to read both:

- `~/Library/Application Support/McNeel/Rhinoceros/ai/listeners/<pid>-<port>.json`, content
  `{"v":1,"pid":…,"port":…,"version":"9"}`. A `.gone` twin marks a closed listener. A force-killed
  Rhino leaves its `.json` with no `.gone`, so also check that the pid is alive.
- `~/Library/Application Support/McNeel/Rhinoceros/ai/state.db`, table `slots`
  (`slot_id, version, port, pid, status, adopted, started_at, router_pid`). Measured 2026-12-01: the
  first time `rhino-mcp-router` ran, it adopted all seven listeners into this table as `ready` slots
  named `aardvark`, `armadillo`, … and the `listeners/` folder was left empty.

Never write a port number into a skill or a script. Discover it, then confirm with an MCP
`initialize`, whose `serverInfo` reads `{"name":"rhino-mcp","version":"9.1.26315.13002"}`.

**Registered MCP server.** Claude Code (user scope, `~/.claude.json`) and Codex
(`~/.codex/config.toml`) both carry `rhino` = `"/Users/sawyer/Library/Application Support/McNeel/Rhinoceros/ai/bin/rhino-mcp-router" --default-version 9`
(added 2026-12-01 with `claude mcp add --scope user` and `codex mcp add`). Speaking stdio to that
command returned `serverInfo {"name":"rhino-mcp-router","version":"Rhino 9.1"}` and 44 tools
(`a5_router_probe.py`). McNeel's Codex page shows the same form with the bare command name:
https://mcneel.github.io/RhinoAI/docs/getting-started/codex/ (fetched 2026-12-01).

**Do not run `MCPConnect` from a script.** It opens a "Connect Rhino to your AI Agent" window with
Install buttons for each detected agent, and while that window is open Rhino runs no script: an MCP
`run_command` timed out at 120 s and a `rhinocode` job got no receipt in 30 s (measured 2026-12-01).
The router answered `get_context` meanwhile, so a responding router does not prove Rhino will run work.

## 3. Destructive MCP tools

From the router's `tools/list` descriptions:

- `close_doc` with no path discards unsaved changes.
- `open_doc` imports into the current document.
- `save_doc` overwrites its target.
- `_router_quit_app` quits Rhino; `_router_close_listener` closes a document without saving.

Rule: never call `close_doc`, `_router_quit_app` or `_router_close_listener` on a session the agent
did not start or that holds a document the user opened, and never `save_doc` over a path the job did
not declare. The Sawyer project hook also blocks Rhino MCP save and close calls; do saves of
job-owned scratch files inside a confined script, to a path under `working-cache/`.

## 4. rhinocode cannot be trusted by exit code

Measured by the plan review and again here:

| Case | stdout | Exit |
|---|---|---|
| `TMPDIR` unset | `[]` from `list --json`, "no running instance" from `script` | 0 |
| Script raises `ValueError` | nothing | 0 |
| Script path does not exist | nothing | 0 |
| `-r rhinocode_remotepipe_1` (dead) | `Post timeout … Failed to connect … NullReferenceException` | 0 |

Script `print` output does not come back on stdout. So use
`~/.claude/skills/rhino-grasshopper-ghpython/scripts/rhino-run.sh`, which wraps the job,
has Rhino write a receipt with a fresh nonce, and decides success from that receipt. Measured
2026-12-01 against the open Rhino 9 with `TMPDIR` unset: a good job exits 0 and prints its result;
a raising job exits 5 with the traceback; a missing script exits 2; a script containing an
`RunScript(... Exit ...)` call is refused with exit 3 before it is sent; a dead pipe with an old receipt
in place exits 6 (stale); `--pid 1` exits 7; Rhino 9 was still running afterwards. A job that runs
longer than the timeout returns 4 and may still be running: check Rhino before resending.

`RhinoDoc.Open(path)` from a rhinocode script opened the window but returned `None` on its first
call, and the new window did not become `ActiveDoc` inside that script (measured, `c4_render.json`).
A second call returned the document with `wasAlreadyOpen` true. Send commands to a specific
document with `RhinoApp.RunScript(doc.RuntimeSerialNumber, "...", False)`.

## 5. Standalone scripts that use ghpythonlib

On a Rhino 9 where Grasshopper is not loaded yet, `import ghpythonlib.components` from
`-_RunPythonScript` fails with "Could not load file or assembly '…/Components\GhPython.gha'" and
raises a modal "Exception Occurred" dialog that blocks the run (plan review, 2026-12-01). The cause
is in the shipped `RhinoDLR_Python.rhp/RssLib/ghpythonlib/__init__.py`: its fallback joins the
path with a Windows backslash. Load the assembly by absolute path first:

```python
#! python 2
import clr
clr.AddReferenceToFileAndPath("/Applications/Rhino 9.app/Contents/Frameworks/RhCore.framework/Versions/A/"
                              "Resources/ManagedPlugIns/GrasshopperPlugin.rhp/Components/GhPython.gha")
import ghpythonlib.components as ghcomp
```

Measured 2026-12-01: mesh-maker's DLL parity gate ran this way inside the running Rhino 9
(`b1_r9_parity.py`) and passed.

## 6. Modal prompts that stall unattended work

- Legacy definitions and files: opening a V7 `.3dm` in the Rhino 9 UI raises "Auto Save disabled: … is a
  Rhino V7 file"; `RhinoDoc.OpenHeadless` opens it with no prompt (`e2-template.json`). Save a V9 copy once and use that.
- `MCPConnect` (section 2) and an uncaught exception in `-_RunPythonScript` both block until a
  person dismisses them.

## 7. Files Rhino 9 writes

`FileWriteOptions().FileVersion` defaults to 9 (measured, `s01_runtime.json`). Inside Rhino 9, write new
files as archive version 9 (`File3dm.Write(path, 9)` or the default). Outside Rhino, the `rhino3dm`
8.35 Python package cannot write version 9: `Write(path, 9)` returns `True` and silently writes archive
80 (measured 2026-12-02 in `tools/commission-estimates/.venv`: 7 gave 70, 8, 9 and 0 gave 80). Sawyer
`rhino3dm` scripts therefore pass `0`, the newest archive the library can write, and Rhino 9 opens it.
No Sawyer consumer needs archive 7: shop handoffs are STL, DXF and SVG.
`FileStlReadOptions.STLModelUnits` defaults to Millimeters: an inch STL read into an inch document with
default options came back 25.4 times too small (2 x 3 x 4 in read as 0.07874 x 0.11811 x 0.15748); with
`STLModelUnits = Inches` it read 2 x 3 x 4 (measured, `e1_stl_units.py`).
