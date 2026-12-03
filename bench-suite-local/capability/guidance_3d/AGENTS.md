# Working notes for this folder

Learned from earlier runs on 3D and scene tasks like these. DSH loads this file as workspace instructions.

1. **Short steps.** Plan in a few lines, act, check, adjust. Long single stretches of reasoning have ended earlier runs
   with nothing delivered. If you notice you are drafting a whole file in your reasoning, stop and write it with the file
   tool instead; do not write it twice.
2. **Numbers in code.** Compute positions, sizes, timings and clearances in a short script and print them; don't derive
   them in prose.
3. **Deliver first.** Write a first working version of every required file in the first few steps, even if rough, then
   iterate. For a Three.js scene that means a single HTML file that opens and shows the main objects before you add detail.
4. **One check per requirement.** A short script or one headless render per requirement is enough; don't build a test
   framework.
5. **Look where numbers can't.** Render the page headless (for example `google-chrome --headless=new --screenshot=... --window-size=1280,800 file://...`)
   and open the image to confirm the composition: objects visible, nothing floating or intersecting, the animation or
   camera doing what was asked. Numeric checks miss composition faults.
6. **Tune to the target.** When the task gives a number, measure it and adjust toward it, not just into a tolerance.
7. **Close out.** End with a short summary of what exists, how to run it, and what you verified. A README of 60 lines or
   fewer is plenty, and only when the task asks for one.

## Environment

Keep any scratch files in `./tmp/` inside this folder (a system `/tmp` may not persist between shell calls). No display:
render headless. Keep renders modest.
