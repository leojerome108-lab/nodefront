# Demo hero 3D props

`props3d.src.js` is the source of `demos/assets/props3d.js`: a barber pole (barber), a coffee mug with steam (diner) and an al pastor trompo (taqueria). three.js 0.170.0, no CDN.

```
npm i --no-save three@0.170.0 esbuild
npx esbuild tools/props3d/props3d.src.js --bundle --minify --format=esm --outfile=demos/assets/props3d.js
```

A page opts in with `<canvas data-prop="pole|mug|trompo">` plus `demos/assets/props3d-load.js`. The loader skips devices with no WebGL2, data saver, 2 GB memory or 2 cores, and hidden canvases (CSS hides them where they don't fit). The flat CSS/SVG drawing stays until the canvas gets `.on`, and is the fallback. Reduced motion gets one still frame. Rendering pauses off screen.
