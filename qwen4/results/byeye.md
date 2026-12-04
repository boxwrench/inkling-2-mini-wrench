# By-eye notes (Qwen4-35B-A3B, pi, low effort, one run each)

Written by the owner's assistant from screenshots of the finished pages (checker frames and `chrome-shot` stills). The checker cannot see content, so these notes are the quality record. Not merged with the checker count.

| Task | What the picture shows | What is weak or missing |
|---|---|---|
| Lighthouse (`q4-lighthouse-S4r-low`) | Sunset sky with a bright sun glow, a red-and-white striped lighthouse with a lit lamp on a low-poly rocky island, white foam around the rocks, rolling waves; the night frame has stars, a moon and a dark sea | The sweeping beam is not clearly visible in the saved frames |
| Shader cottage (`q4-shader-cottage-S4r-low`) | A proper cottage (roof, chimney, door, glowing windows) on a rocky islet, ocean ripples, sun glow, clouds, foam | Heavy shader: about 1.1 s per frame in software-rendered Chrome (fine on a real GPU) |
| Shader space (`q4-shader-space-S4r-low`) | A swirling ringed planet, a purple nebula, floating rocks with crystals, a small ship, stars: all five items in the brief | Heavy shader (about 0.9 s per frame in software Chrome) |
| Voxel pagoda (`q4-voxel-vision-S4r-low`) | A five-tier voxel pagoda with teal roofs and red bands, lanterns, pines, a glowing moon, a green island | Fairly dark overall |
| Dusk showpiece (`q4-showpiece-S4r-low`) | Four rounded white slabs with a fine perforation grid, thin upturned eaves, a ringed spire, a huge glowing moon, layered blue ridges, a cloud sea, red torii and stairs, stone lanterns, a red arched bridge, cherry trees, pines, petals | Pond and koi hard to read; waterfall not visible in the first frame |

Comparison with the Inkling runs on the same briefs (one run each, different model and runtime, so a signal not a ranking): Inkling's shader cottage runs showed a plain box or no house; its space run at the generous setting showed a planet with balls and a pink-pattern failure at another setting; its showpiece at high had crumpled eaves and no ridges. Qwen's equivalents look closer to the briefs.
