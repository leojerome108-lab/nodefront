# Dotted logo, engraved demo emblems

Everything here is made in code, no photos or downloaded models.

- `stipple.src.js` -> `assets/stipple.js`: the hero logo. Leo's node-dots mark built from thousands of separate dots, lit as one 3D form and printed as grainy stipple, cream on dark green (the look of the statue in his reference reel). Build: `npx esbuild tools/bust/stipple.src.js --bundle --minify --format=esm --outfile=assets/stipple.js`. `start(canvas,{still, yaw, ink, bg, points, dist, dotScale})`.
- `sample.py`: samples dots on a shape for `points` (used for the demo header seals, rendered to PNG).
- `logo.py`: shapes for the demo logos (diner ring, auto wheel, lawn leaf, taco), all with a rough surface.
- `sdf.py`, `head.py`, `head2.py`: an earlier classical bust (not used; Leo wanted his own logo kept).
- `objs.py`: the demo emblems and product drawings (shaving brush, mug, molcajete, acorn, spark plug, pomade tin, etc).
- `mesh.py`: turns a shape into a mesh: `python mesh.py logo mark 170 raw.glb -1.6,1.6,-1.6,1.6,-0.8,0.8` (needs numpy + scikit-image).
- Compress: `npx gltfpack -i raw.glb -o assets/mark.glb -si 0.28 -cc`
- `engrave.src.js`: the real-time banknote-engraving renderer (three.js 0.170). Build:
  `npx esbuild tools/bust/engrave.src.js --bundle --minify --format=esm --outfile=assets/engrave.js`
  Use: `start(canvas, {model, ink, paper, yaw, swing, density, still})`. Adds class `on` to the canvas after the first frame.

The still images (assets/logo.png, demo emblem and product PNGs) are screenshots of the same renderer.
