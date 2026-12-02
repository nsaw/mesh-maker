# Rendering Sawyer furniture in Rhino 9

The Rhino half of the shared method in
`~/.claude/skills/modeling-pipeline/references/rendering-a-piece-in-context.md`. Read that first for the
shot card and the blank-model sequence; this file covers what is specific to Rhino 9 on this Mac. Host
control (finding the instance, running scripts, what not to call) is in `rhino-9-control.md`.

Measurements are from 2026-12-01 on Rhino 9.1.26315.13002, with receipts in
`~/Code/sawyer-design/working-cache/rhino-9-implementation-261201/c4/`.

## 1. Before submitting a render

1. Launch the requested app by its installed path and confirm the running version
   (`Rhino.RhinoApp.Version`), the active document path and the named view. A Rhino 7 window cannot
   satisfy a Rhino 9 request.
2. Read the render device in the running installation:
   ```python
   #! python 3
   import clr; clr.AddReference("RhinoCyclesCore")
   from RhinoCyclesCore.Core import RcCore
   st = RcCore.It.IsDeviceReady(RcCore.It.AllSettings.RenderDevice)
   ready, device = st.Item1, st.Item2   # require ready, device.IsGpu, str(device.Type) == "Metal"
   ```
   Measured: `Apple M3 Ultra (GPU - 60 cores) (Metal), Id 1`, ready, GPU. On disk the selection is
   `<entry key="SelectedDeviceStr">1</entry>` in `~/Library/Application Support/McNeel/Rhinoceros/9.0/Plug-ins/RhinoCycles (9bc28e9e-7a6c-4b8f-a0c6-3d05e02d1b97)/settings/settings-Scheme__Default.xml`.
   Each Rhino session writes `data/RhinoCycles<stamp>-<pid>-<n>.log` in that plug-in folder; its first line
   reads `Render device for 1 is ccl.Device: Apple M3 Ultra (GPU - 60 cores) (Metal)…`, and every render
   appends `RenderWithCycles entry` with a timestamp, the cheapest independent sign that a render is
   running (measured, the log of pid 43136). Device indices are machine-specific.
3. Read the tone mapper (section 2) and the linear workflow. The Meyers scenes read
   `PreProcessGamma 2.2`, `PostProcessGamma 2.2`, `PostProcessGammaOn True`, `PreProcessColors True`,
   `PreProcessTextures True` (`s01_runtime.json`). That 2.2 is a document setting, not a material value.
4. Check render-visible layers, object-level versus inherited material, effective child slots and their
   amounts, bitmap paths, mapping channel, repeat and units. Exercise one native swatch before building
   an expensive floor. Opening an RMTL only proves it opens.
5. Check rectangular light sizes, the reflection environment and the model units after reopening.

## 2. Tone mapping: what is proven and what is not

Rhino 9.1 offers five tone mappers. Ids from `doc.RenderSettings.PostEffects` (measured):

| Name | Id |
|---|---|
| Clamp | `acb8d258-c1d6-499d-aa23-02dcdea2b0a2` |
| Black/White point | `64e53275-0583-4ec4-9bde-b9413df25f08` |
| Logarithmic | `a51d4149-3685-463e-b32f-d9ac986b7c1b` |
| Filmic | `ec302d96-402e-4244-bf25-5d0859ebf37c` |
| False color | `4723b167-50a6-42ce-bba6-ce4f8013495b` |

McNeel's Rhino 9 help page lists only Black/White point and Logarithmic (re-fetched by the plan review on
2026-12-01, not by this pass); the app is ahead of it.
Every tone mapper read `On False` in every scene probed, so `On` says nothing about which one renders.

**Two readbacks, and they can disagree.** Read both and record both:

```python
#! python 3
from System import Guid
from Rhino.Render.PostEffects import PostEffectType
pes = doc.RenderSettings.PostEffects
ok, collection_sel = pes.GetSelectedPostEffect(PostEffectType.ToneMapping)   # CPython returns (bool, Guid)
ui_sel = [p.LocalName for p in pes if str(p.Type) == "ToneMapping"
          and doc.PostEffects.PostEffectFromId(p.Id).IsSelected]
```

| Scene (job-owned copy) | Collection says | `doc.PostEffects…IsSelected` says | Render matches |
|---|---|---|---|
| `satin-clamp.3dm` (lead working-cache, Clamp chosen in the UI on 2026-11-30) | Filmic | Clamp | the selected Clamp reference, mean absolute difference 0.0 on 0-255, PSNR 95 dB |
| `meyers-maple-satin.3dm` (lead source folder) | Filmic | Filmic | `meyers-maple-satin-rhino.png`, MAD 0.0 |
| same file after `SetSelectedPostEffect(ToneMapping, Clamp)`, saved, reopened | Clamp (survives save and reopen) | Filmic | neither: MAD 4.4 against the Clamp reference, 8.9 against the unchanged file |

So `IsSelected` on `doc.PostEffects` tracked the image that rendered in both untouched scenes, and
the collection's `GetSelectedPostEffect` did not. `PostEffectCollection.SetSelectedPostEffect` changes the
render and persists, but the result matched neither the UI's Clamp nor the original; it is not a proven
way to select Clamp. `PostEffect.IsSelected` is read-only (`rhino-api.sh`). Until a setter that reproduces
the UI's Clamp is found, start new Clamp stills from a scene whose `IsSelected` reads Clamp (the
qualified one below), or select Clamp in the Render panel, then confirm with both readbacks and a
small test frame.

**Qualified Clamp scene.** `2026/business/inbound/scott-meyers-slide-rule-cabinet/working-cache/meyers-rhino-studio-261130/maple-satin/satin-clamp.3dm`
(sha256 `de2078b8…`). A scratch copy reopened in Rhino 9, rendered from its saved Perspective view on
Metal in 37 s at 3600 x 2400, reproduced
`source/meyers-rhino-9-studio-261130/meyers-maple-satin-clamp_261130.png` exactly (above). The source
folder's `meyers-maple-satin.3dm` is the Filmic variant, not the Clamp scene.

## 3. Submitting and monitoring

- Run renders through `rhino-run.sh --rhino 9` with a generous timeout. `RhinoApp.RunScript(sn, "_Render", False)`
  returned after the frame finished, and `_-SaveRenderWindowAs "<path>" _Enter` saved it (measured, three
  frames, 26 to 37 s each). Write to a new path; never reuse a reviewed filename.
- Submit once. If the UI stops answering, check the Cycles log and the expected output before doing
  anything else. A busy renderer calls for waiting, a fresh traceback for a fix, a confirmed crash for
  recovering the study. No duplicate submissions, no force-quit.
- After saving, decode the whole image, confirm its size, and compare it with the reference at the same
  crop (`c4_compare.py` prints mean absolute difference, 99th percentile difference and PSNR).
- Confirm the saved study reopens with the intended revision and both tone readbacks.

## 4. Framing and finish checks

Follow the shot card. Rhino-specific points:

- Use a named view and version layers inside the editable study. Record camera location, target, lens and
  projection; a lens in millimeters means nothing without its film gate.
- Keep the room lighting comparison at its established exposure and tone mapper. Change one variable per
  diagnostic.
- Material recipe for waterborne satin maple: `~/Code/sawyer-design/library/materials/waterborne-satin-maple/README.md`.
- Rhino 7 on Mac rendered Cycles on the CPU (McNeel staff forum statement, re-fetched by the plan review on
  2026-12-01, not by this pass). Do not use Rhino 7 for a Rhino 9 request.
