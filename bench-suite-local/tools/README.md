# Godot harness tools (T37 fixes)

Copies of the files that live untracked under `tools/` (the engine binary is too large to commit).
Install: download Godot 4.7.2 stable linux x86_64, put the binary at `tools/godot/engine/godot-engine`, copy `godot-guard.sh` to
`tools/godot/Godot_v4.7.2-stable_linux.x86_64` (the guard lives at the engine's old path so every call goes through it),
copy `godot-wrapper` to `tools/bin/godot` and `godot-shot` to `tools/bin/godot-shot`, `chmod +x` all four.
`selfcheck` is the same deal (also copied to `tools/bin/selfcheck`): a public self-check the model runs before it
finishes — `selfcheck <godot|blender|cad> <folder> [deliverable ...]` checks the deliverable named in the brief
(project.godot + run/main_scene + clean headless boot / .blend opens with `blender -b` / .scad/.stl exists and is
non-empty) and prints PASS/FAIL lines plus READY or NOT READY. It is named in the "Deliver early" AGENTS.md note.
The guard adds `--quit-after`, drops `--headless` for movies, forces 854x480 software-GL recording, caps a call at 240 s,
refuses the Project Manager, and prints a `SCRIPT ERRORS FOUND` block last so a `tail` still shows it.
`chrome-shot` (same deal, tracked in `bench-suite-local/tools/chrome-shot`, installed at `tools/bin/chrome-shot`): `chrome-shot <file.html> <out.png> [seconds=5] [WxH=1280x800]` serves the HTML file's folder over a local HTTP server, screenshots it in headless Chrome with the checker's GL flags, prints console errors/warnings, and fails when the PNG is almost uniformly black.
