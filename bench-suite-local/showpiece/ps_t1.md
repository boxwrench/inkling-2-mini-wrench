Build a single self-contained index.html that renders a real-time 3D scene with three.js (loaded through an import map; no other external assets: every model, texture and effect must be generated procedurally in code).

This is a showpiece. It will be judged from the very first frame it shows on load, so compose that frame like a film still, then let the camera drift slowly around it. Go as far as you can on craft: silhouette, lighting, atmosphere, material response and small details matter more than object count.

THE SUBJECT
A four-tier pagoda on a cliff-top at the last light of dusk, reimagined by a modernist industrial designer.

- It is made entirely of white-painted sheet metal: satin powder-coat, folded and seamless, with soft broad reflections and crisp shadow gaps where panels meet. No wood, no tile, no ornament carved into it.
- Each tier is the same monolithic block: a square plan with generously rounded corners, roughly twice as wide as it is tall. The four tiers are near-identical and stack precisely, with almost no taper, so the tower reads as four quiet slabs resting on one another.
- Between tiers, a roof made from one impossibly thin sheet of metal projects outward and sweeps up at the corners — the classic upturned eave, reduced to a single knife-edge curve. A small bronze wind bell hangs from each corner and sways.
- The lower band of every tier is perforated with a fine, perfectly regular grid of small round holes. Warm light from inside glows through the perforations like a paper lantern, and spills softly onto the eave below.
- Low on the front face of each tier, one tiny steady white point of light.
- The whole tower appears to hover: it sits on a recessed circular plinth, leaving a dark ring of shadow beneath the lowest tier.
- It is crowned with a slender brushed-metal spire of stacked rings.

THE WORLD AROUND IT
Use every pagoda cliché, and render each one beautifully:

- A sea of clouds below the cliff, with layered ink-wash mountain ridges fading into haze
- An enormous pale moon rising behind the tower, with the first stars in a sky grading from apricot at the horizon to deep indigo
- Old cherry trees in full bloom, with petals drifting on the wind across the whole scene
- Twisted, wind-shaped pines clinging to the rock
- A worn stone staircase climbing to the tower through a vermilion torii gate
- A still koi pond with a red arched bridge, the tower reflected in the water, koi moving beneath the surface
- Stone lanterns with flickering flames lining the path
- A thin waterfall dropping off the cliff into the mist
- A flight of cranes crossing the moon

Keep the palette disciplined: white metal, warm lantern light, cool blue dusk, pink blossom, and vermilion used sparingly as the only strong accent.

TECHNICAL BAR
- Physically based materials, soft shadows, filmic tone mapping, volumetric-feeling fog and mist, bloom on the glowing elements, and depth of field or a subtle vignette if it helps the frame
- Everything that should move does: petals, bells, water, koi, flames, clouds, cranes, tree canopies
- Use instancing where counts are high, and hold a smooth frame rate at full-screen on a modern GPU
- Slow automatic orbit by default, with mouse drag and zoom to take over; resize correctly with the window
- No UI, no text overlays, no loading screen beyond what is strictly needed

Write the complete file to ./index.html in the current folder.
