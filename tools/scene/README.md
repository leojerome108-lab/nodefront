# Hero 3D logo

`scene.src.js` is the source of `assets/scene.js` (three.js 0.170.0, tree-shaken and minified into one file, so nothing loads from a CDN).

Rebuild after editing:

```
npm i three@0.170.0 esbuild
npx esbuild tools/scene/scene.src.js --bundle --minify --format=esm --outfile=assets/scene.js
```

`index.html` loads it after the page is idle, and only when WebGL works and the device isn't a low-memory or data-saver one. Otherwise the flat SVG logo underneath stays. Reduced motion gets one still frame. It pauses when the hero is off screen or the tab is hidden.
