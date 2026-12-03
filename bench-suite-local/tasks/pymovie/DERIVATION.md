# pymovie — derivation

`prompt.txt` is a standalone derived task built for T32 from the owner's video brief:

- Source wording: `bench-suite/tasks/video/BRIEF_free.md` (the stage-5 sentence: "Then make a
  version of the whole thing as a Python-generated 2D animation with sound, no generative models.")
  and `bench-suite/tasks/video/TOOLS.md` ("On this machine": ffmpeg/ffprobe, Python 3, Blender;
  the vision tools are not part of this task).
- Removed: the MOSS-Image still, the MiniMax-H3 clip, the explainer and continuation stages, and
  the generator API documentation. Those stages need models that are not present here.
- Kept: the pagoda subject, the "Python-generated 2D animation with sound, no generative models"
  requirement, and the deliverable/verification spirit (deliver a movie, check it, write a report).
- Labelled as a derived task in the prompt heading, per the T32 addendum.

Tools it needs, as stated in the prompt and verified on this machine 2026-12-02:

- `ffmpeg` 6.1.1 / `ffprobe` 6.1.1 (encode, probe, and generate audio with `-f lavfi`).
- `python3` 3.12 with Pillow 10.2.0 and pycairo 1.25.1 (no NumPy; the standard `wave`, `math` and
  `struct` modules are enough for audio).
- ImageMagick `convert` / `montage` (contact sheet; the checker also uses ffmpeg).
- `blender` 5.3.0 is present but not needed.

The checker is `bench-suite-local/pymovie/check_pymovie.py`.
