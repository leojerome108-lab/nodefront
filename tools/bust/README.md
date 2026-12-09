# Engraved bust and demo emblems

Everything here is made in code, no photos or downloaded models.

- `sdf.py`, `head.py`, `head2.py`: the classical bust, sculpted from shapes (`head2.bust` is the one in use).
- `objs.py`: the demo emblems and product drawings (shaving brush, mug, molcajete, acorn, spark plug, pomade tin, etc).
- `mesh.py`: turns a shape into a mesh: `python mesh.py head2 bust 200 raw.glb -1.55,1.55,-1.95,1.75,-1.8,1.5` (needs numpy + scikit-image).
- Compress: `npx gltfpack -i raw.glb -o assets/bust.glb -si 0.28 -cc`
- `engrave.src.js`: the real-time banknote-engraving renderer (three.js 0.170). Build:
  `npx esbuild tools/bust/engrave.src.js --bundle --minify --format=esm --outfile=assets/engrave.js`
  Use: `start(canvas, {model, ink, paper, yaw, swing, density, still})`. Adds class `on` to the canvas after the first frame.

The still images (assets/bust.png, demo emblem and product PNGs) are screenshots of the same renderer.
