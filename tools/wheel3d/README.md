# Auto demo 3D wheel

`wheel3d.src.js` is the source of `demos/assets/wheel3d.js` (three.js 0.170.0, tree-shaken, no CDN).

```
npm i three@0.170.0 esbuild
npx esbuild tools/wheel3d/wheel3d.src.js --bundle --minify --format=esm --outfile=demos/assets/wheel3d.js
```

`demos/auto/index.html` loads it only on screens 900px+ with WebGL and no data saver. Reduced motion gets one still frame.
