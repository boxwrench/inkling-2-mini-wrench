Environment: Linux. On PATH: blender (5.3.0 snap; the briefs target 5.2 LTS), python3, ffmpeg, google-chrome, solidcraft-cli, dsh. Godot and OpenSCAD are not installed here. Work in the current folder. System RAM is plentiful (about 120 GB available). An AMD R9700 (20 GB, ROCm/HIP) is available for rendering.

The three.js r160 core module is at `./vendor/three.module.min.js`, copied into the work dir.

Create a single self-contained HTML file with a real-time 3D scene in three.js: a lighthouse on a rocky island surrounded by an animated ocean. Waves roll and break against the rocks, the lighthouse beam sweeps across the water, and the sky moves from sunset into night with stars. The camera slowly orbits the island, and the user can also drag to orbit and scroll to zoom. Make it beautiful and atmospheric, fill the window, and run smoothly.
