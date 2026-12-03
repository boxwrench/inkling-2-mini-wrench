#!/usr/bin/env bash
# Guard around the real Godot 4.7.2 engine (godot/engine/godot-engine). Lives at the engine's old path so any way of
# calling Godot goes through it. T37 showed three harness problems that are not model problems:
#  1. a game never exits, so every playtest ran until the model's own `timeout` (about 91 of 120 min in one run);
#  2. `--headless` has no renderer, and with no project it opens the Project Manager, so "looks" were of that window;
#  3. `--write-movie` without a limit records until killed, at 1920x1080.
# This script only fixes those; it does not change what the model builds or may do. Every adjustment is announced on stderr.
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); eng="$here/engine/godot-engine"
case " $* " in
  *" --version "*|*" --help "*|*" -h "*|*" --script "*|*" -s "*|*" --doctool "*|*" --check-only "*) exec "$eng" "$@";;
esac
args=("$@"); proj=""; prev=""; have_quit=0; have_movie=0; have_res=0; have_fps=0; import=0; out=()
for a in "${args[@]}"; do
  [ "$prev" = "--path" ] && proj="$a"
  case "$a" in --quit-after|--quit) have_quit=1;; --write-movie) have_movie=1;; --resolution) have_res=1;; --fixed-fps) have_fps=1;; --import) import=1;; esac
  prev="$a"
done
if [ -z "$proj" ]; then for a in "${args[@]}"; do case "$a" in -*) ;; *) [ -d "$a" ] && [ -f "$a/project.godot" ] && proj="$a" && break;; esac; done; fi
[ -z "$proj" ] && proj="$PWD"
if [ ! -f "$proj/project.godot" ]; then
  echo "godot guard: no project.godot in '$proj'. Create it first, then run: godot --path <folder with project.godot> --quit-after N   (or: godot-shot <folder> out.png). Not starting the Project Manager." >&2
  exit 2
fi
notes=()
for a in "${args[@]}"; do
  if [ "$have_movie" = 1 ] && [ "$a" = "--headless" ]; then notes+=("removed --headless (it has no renderer, so a movie would be blank; a display is available)"); continue; fi
  out+=("$a")
done
if [ "$have_movie" = 1 ]; then
  [ "$have_res" = 0 ] && out+=(--resolution 854x480) && notes+=("added --resolution 854x480")
  [ "$have_fps" = 0 ] && out+=(--fixed-fps 10) && notes+=("added --fixed-fps 10")
  [ "$have_quit" = 0 ] && out+=(--quit-after 60) && notes+=("added --quit-after 60 frames (6 s)")
  # T37: Godot's default Vulkan/Forward+ path drew no 3D here (HUD only); the owner's kit records with software GL + compatibility.
  case " ${out[*]} " in *" --rendering-driver "*) ;; *) out+=(--rendering-driver opengl3 --rendering-method gl_compatibility); notes+=("recording with software OpenGL (gl_compatibility); the default Vulkan renderer drew no 3D here");; esac
  export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
elif [ "$have_quit" = 0 ] && [ "$import" = 0 ]; then
  out+=(--quit-after 600); notes+=("added --quit-after 600 frames; a game does not exit by itself. Pass --quit-after N for another length")
fi
[ ${#notes[@]} -gt 0 ] && echo "godot guard: ${notes[*]}" >&2
# T37: a game with a broken script keeps running and draws nothing, and the model's `| tail` hid every error. Run, then
# print a one-block error summary LAST so a tail still shows it.
log=$(mktemp); timeout 240 "$eng" "${out[@]}" 2>&1 | tee "$log"; rc=${PIPESTATUS[0]}
errs=$(grep -E "SCRIPT ERROR|Parse Error|Failed to load script|^ERROR: .*(script|Script|Invalid|Cannot|Nonexistent)|at: .*\.gd:" "$log" | grep -v "RID allocations" | awk '!s[$0]++' | head -8)
if [ -n "$errs" ]; then
  echo "=== godot guard: SCRIPT ERRORS FOUND ($(printf '%s\n' "$errs" | wc -l)+). The game is probably drawing nothing. Fix these first (check class names in toolkit/godot4_notes.md): ===" >&2
  printf '%s\n' "$errs" >&2; echo "===" >&2
fi
# T39e: empty/missing run/main_scene means nothing can run (T40 ended with run/main_scene=""); warn last too.
msc=$(sed -n 's/^run\/main_scene[[:space:]]*=[[:space:]]*//p' "$proj/project.godot" | head -1 | tr -d '"' | tr -d "'")
if [ -z "$msc" ] || [ ! -f "$proj/${msc#res://}" ]; then
  echo "godot guard: NO MAIN SCENE (run/main_scene is empty or missing); the game will not run" >&2
fi
rm -f "$log"; exit $rc
