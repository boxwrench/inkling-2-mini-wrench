## Unity: driving the live editor (live bridge)

The harness has ALREADY started a headless Editor on `project/` before you ran. Do not start, stop, or kill any Editor; leave it running -- the harness starts it and stops it. Drive it with the `unity` CLI:

- `unity command --project-path project` lists command groups (scene, asset, prefab, console, capture, ...). Search with `unity commands --grep <term>`. (Verified from help text on this machine: `unity command --project-path <p>` answers, `unity commands --grep <term>` searches, `unity command capture game_view --project-path <p>` returns the Game view. Run `--help` on any group before guessing flags.)
- To run C#: write an Editor script under `project/Assets/Editor/` (static class, 1 unit = 1 m, Y up) and let the Editor recompile, then invoke it. UNVERIFIED on this install: whether `unity command` exposes an `eval`/`execute-csharp` call -- check with `unity commands --grep eval` and `unity commands --grep script` before assuming; if one exists (e.g. `script eval -- --code ...`), use it to call `VisualKit` and your build directly. Fallback: put your build behind a `[MenuItem("Tools/MyBuild/Run")]` in your script and invoke that menu the same way. Say in your README which path you verified.
- After each change, check compile errors with `unity command --project-path project console get --level error` (also try `--tail 5`; then `unity commands --grep console` if in doubt). Fix and re-run; after a recompile the editor reloads ~10-30 s -- wait and retry, do not restart it.
- Look at the game view after every major change: `unity-capture project Captures/shot.png` (decodes the base64 game view to a PNG). Read the PNG with the read tool and compare against the brief; capture the four deliverables (`Captures/turntable.png`, `shot_torii.png`, `shot_pond.png`, `shot_steps.png`) at 1280x720 before finishing.
- VisualKit is already in `project/Assets/Editor/VisualKit.cs` -- copy nothing. Use `VisualKit.ApplyLook("dusk")` (bloom/vignette/tonemapping + main-camera post), `VisualKit.SetSky(...)`, `VisualKit.AddLantern(...)`, `VisualKit.WaterMaterial(...)` + `AddReflectionProbe(...)`, `VisualKit.SetFog(...)`. Read `VisualKit.Describe()` for the full list. Glow needs emission + bloom together.

Quality checklist (beat the last run):

- Lanterns glow with bloom (HDR emission + point lights), warm and lit windows under every eave.
- Tall slender 30 m pagoda (12 m base), 5 tiers, swept-up eave corners on a 1.5 m platform + steps.
- Reflective pond (dark smooth metallic water + reflection probe) that catches lantern light.
- Dusk sky: deep blue zenith to orange horizon gradient, sun just down; lit mostly by lanterns + cool sky.
- Volume with bloom/vignette/tonemapping on the main camera; stone path; scale references.

Save early: write `Assets/Scenes/PagodaGarden.unity` in the first pass, then refine. Eye height 1.7 m; torii ~6 m; pines 8-12 m; garden ~80 m across. Leave the Editor running.
