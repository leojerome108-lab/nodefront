# Background 3D scene

`scene.src.js` is the source of `assets/scene.js` (three.js 0.170.0, tree-shaken and minified into one file, so nothing loads from a CDN).

Rebuild after editing:

```
npm i three@0.170.0 esbuild
npx esbuild tools/scene/scene.src.js --bundle --minify --format=esm --outfile=assets/scene.js
```

`index.html` loads it after the page is idle, and only when WebGL works and the device isn't a low-memory or data-saver one. Otherwise a flat CSS grid shows instead. Reduced motion gets one still frame.
