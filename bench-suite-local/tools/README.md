# Godot harness tools (T37 fixes)

Copies of the files that live untracked under `tools/` (the engine binary is too large to commit).
Install: download Godot 4.7.2 stable linux x86_64, put the binary at `tools/godot/engine/godot-engine`, copy `godot-guard.sh` to
`tools/godot/Godot_v4.7.2-stable_linux.x86_64` (the guard lives at the engine's old path so every call goes through it),
copy `godot-wrapper` to `tools/bin/godot` and `godot-shot` to `tools/bin/godot-shot`, `chmod +x` all four.
The guard adds `--quit-after`, drops `--headless` for movies, forces 854x480 software-GL recording, caps a call at 240 s,
refuses the Project Manager, and prints a `SCRIPT ERRORS FOUND` block last so a `tail` still shows it.
