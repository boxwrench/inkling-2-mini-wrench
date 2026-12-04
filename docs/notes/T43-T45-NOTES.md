# T43-T45: budget-clock repeats, and the Blender shot at low and high

All runs: pi 1.7.0, merged adapter card `128k-sampler-pi`, guidance_3d (lighthouse) or guidance_v4 plus the starter kit (Blender), vision, `chrome-shot` available. One run per Blender cell.

## Lighthouse repeats (cap 1,200 s, `low`)
- S1 status only: 1,010 s 8/8, 935 s 7/8 (console error), 699 s 8/8, 1,101 s 8/8.
- S2 floor: 793 s, 459 s, 623 s, 1,131 s, all 8/8. Median about 700 s against about 970 s for S1.
- S0 no clock: 1,200 s (cap) 8/8, 1,100 s 8/8.
- The lighthouse brief passes at `low` whichever arm runs it, so it separates time, not quality.

## Blender shot (`bl_t3`, cap 5,400 s)
| Run | Wall | Delivered | Model share | Turns | Output tokens | First image | Images |
|---|---|---|---|---|---|---|---|
| Floor clock, low (T43) | 4,523 s | yes | 73% | 144 | 71k | 8 min | 20 |
| Floor clock, high (T44) | 4,561 s | yes | 90% | 137 | 121k | 29 min | 11 |
| No clock, low rerun (T45) | 5,400 s cap | no video | 89% | 376 | 157k | 5 min | 59 |
| No clock, low (T43) | 417 s | no | n/a | 73 | n/a | n/a | 0 |
| Earlier no-kit low (T36) | 3,344 s | yes | 79% | 130 | 55k | 3 min | 20 |

Notes
- The floor clock is the only arm that finished the kit version of the task at both effort levels. The no-clock arm runs to the cap with no video (T38, T45).
- The T43 no-clock run ended on one empty assistant reply (stop, 42 output tokens, no content). It is the only such turn in about 2,930 turns across T35-T43. Treated as a fault, not a result.
- High effort thought about twice as much, looked at a render much later and viewed fewer images. By eye its pagoda has ten flat red tiers and lit lanterns, but a large dark wall fills the frame and there is no sun or water. The low run is plainer and cleaner. It did not beat low here.
- The T43 low and the older T36 pagoda are nearly identical frame for frame, so the model's design for this brief is stable at the same sampler settings. The T44 high run is different.
- The first T44 attempt hung for 33 minutes on `blender -V` inside the model's command and was restarted. Kept as `t44-bl-S2-high-hung-blender-V`. Idea for later: a short timeout on quick Blender probes plus a default shell timeout in the budget extension, so a hang becomes an error the model sees.

Profiles were produced with `bench-suite-local/tools/run-profile.py`. Its call categories are approximate; time and token totals are exact.

## Addendum: T46-T48 (showpiece and shader scene)
- Dusk-pagoda showpiece: `high` finished sooner and looked better than `low`; the first `low` run kept making tool calls after it was done (about 6 minutes of copying backups). A reworded stop text (end the session by replying with no tool call; status lines are from the harness, not the user) made `low` stop itself at 52% of budget, and all three shader runs with it stopped before the cap.
- The checker cannot see content: the 600 s shader run passed 7/7 with no cottage in the picture. Rate looks by eye.
- The new "save a runnable version" wording led to many backup HTML copies, failing the one-file check. `check_lighthouse.py` now still tests the root `index.html` and reports the extra files as a failed `one_html` check.
- `bench-suite-local/tools/page-video.py` records a page on a controlled clock (each frame advances page time by 1/fps) so software-rendered scenes play at true speed in a video.
- Ember (muse-ember-1.0, xhigh) was run on the shader brief as a reference: 92 s, no way to look at its page. It is stronger than Inkling 2 Mini, not an upper bound.
