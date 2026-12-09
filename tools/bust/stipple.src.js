// Nodefront hero logo, Dec 9 pm v3: the node-dots mark built from hundreds of separate little dots,
// each lit in 3D and printed as grainy stipple + halftone, cream on dark green (the style of the statue in Leo's reel).
// Build: npx esbuild tools/bust/stipple.src.js --bundle --minify --format=esm --outfile=assets/stipple.js
import { WebGLRenderer, Scene, PerspectiveCamera, ShaderMaterial, Color, Vector3, Object3D, Group, InstancedMesh, IcosahedronGeometry, InstancedBufferAttribute } from "three";

const vert = /* glsl */`
attribute vec3 aForm; // normal of the logo's overall shape at this dot, so light falls across the whole mark
uniform vec3 uLight;
varying vec3 vN; varying float vLum;
void main(){
  vec3 F = normalize(normalMatrix * aForm);
  float l = max(dot(F, normalize(uLight)), 0.);
  vLum = clamp(pow(l, 1.1) * 1.15 + .08, 0., 1.);
  // dots in shadow shrink, lit dots swell: the mark reads as a 3D form made of separate dots
  vec4 p = instanceMatrix * vec4(position * (.35 + .75 * vLum), 1.);
  vN = normalize(normalMatrix * mat3(instanceMatrix) * normal);
  gl_Position = projectionMatrix * modelViewMatrix * p;
}`;
const frag = /* glsl */`
uniform vec3 uInk; uniform vec3 uBg; uniform vec3 uLight; uniform float uPx; uniform float uSeed;
varying vec3 vN; varying float vLum;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uSeed) * 43758.5453); }
void main(){
  vec3 N = normalize(vN);
  float own = max(dot(N, normalize(uLight)), 0.) * .5 + .5;
  float lum = clamp(vLum * own, 0., 1.);
  // grainy stipple: a speck of ink wherever a random number falls under the light level
  vec2 cell = floor(gl_FragCoord.xy / uPx);
  float stip = step(h(cell), lum);
  // printed halftone on the brightest faces, like the statue's lit cheek
  vec2 g = fract(gl_FragCoord.xy / (uPx * 3.5)) - .5;
  float tone = step(length(g), sqrt(max(lum - .55, 0.)) * .75);
  float ink = max(stip, tone);
  gl_FragColor = vec4(mix(uBg, uInk, ink), 1.);
}`;

// Seeded random so the logo is the same on every visit.
const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 1 | s) + 0x6d2b79f5 | 0, ((s ^ (s >>> 13)) >>> 0) / 4294967296));

// Dot positions for the mark (24x24 SVG: nodes at (6,6) (6,18) (18,12), three links), centered.
function layout(dens, r) {
  const pts = [];
  const N = [[-6, 6, 3], [-6, -6, 3], [6, 0, 3.4]];
  for (const [x, y, rad] of N) {
    for (const [shell, k] of [[1, 85], [0.8, 30]]) {
      const count = Math.round(rad * rad * k * dens);
      for (let i = 0; i < count; i++) {
        const yy = 1 - (i + 0.5) / count * 2, rr = Math.sqrt(1 - yy * yy), th = i * 2.39996;
        const s = rad * shell * (0.95 + r() * 0.08);
        pts.push([x + Math.cos(th) * rr * s, y + yy * s, Math.sin(th) * rr * s, 0.09 + r() * 0.09, Math.cos(th) * rr, yy, Math.sin(th) * rr]);
      }
    }
  }
  for (const [a, b] of [[0, 2], [1, 2], [0, 1]]) {
    const A = new Vector3(N[a][0], N[a][1], 0), B = new Vector3(N[b][0], N[b][1], 0);
    const dir = B.clone().sub(A).normalize(), side = new Vector3(-dir.y, dir.x, 0);
    const from = N[a][2] * 0.8, to = A.distanceTo(B) - N[b][2] * 0.8, steps = Math.round((to - from) * 7 * dens);
    for (let i = 0; i <= steps; i++) {
      const t = from + (to - from) * i / steps, ring = 12;
      for (let k = 0; k < ring; k++) {
        const ang = k / ring * Math.PI * 2 + i * 0.9, off = 0.85 * (0.9 + r() * 0.2);
        const n = side.clone().multiplyScalar(Math.cos(ang)).add(new Vector3(0, 0, Math.sin(ang)));
        const v = A.clone().addScaledVector(dir, t).addScaledVector(n, off);
        pts.push([v.x, v.y, v.z, 0.08 + r() * 0.07, n.x, n.y, n.z]);
      }
    }
  }
  return pts;
}

export function start(canvas, opts = {}) {
  const phone = matchMedia("(max-width: 700px)").matches;
  let renderer;
  try { renderer = new WebGLRenderer({ canvas, antialias: false, alpha: true, powerPreference: "low-power", preserveDrawingBuffer: !!opts.still }); }
  catch (e) { return false; }
  const dpr = Math.min(devicePixelRatio || 1, 2);
  renderer.setPixelRatio(dpr); renderer.setClearColor(0x000000, 0);
  const scene = new Scene(), cam = new PerspectiveCamera(30, 1, 0.1, 200);
  const mat = new ShaderMaterial({
    vertexShader: vert, fragmentShader: frag,
    uniforms: { uInk: { value: new Color(opts.ink || "#e9eec9") }, uBg: { value: new Color(opts.bg || "#17402c") },
      uLight: { value: new Vector3(-0.6, 0.55, 0.7) }, uPx: { value: dpr * 1.25 }, uSeed: { value: 0 } }
  });
  const r = rng(7), pts = opts.points || layout(phone ? 0.6 : 1, r);
  const geo = new IcosahedronGeometry(1, 1);
  const mesh = new InstancedMesh(geo, mat, pts.length), dummy = new Object3D();
  const form = new Float32Array(pts.length * 3);
  pts.forEach(([x, y, z, s, nx, ny, nz], i) => { dummy.position.set(x, y, z); dummy.scale.setScalar(s * (opts.dotScale || 1)); dummy.updateMatrix(); mesh.setMatrixAt(i, dummy.matrix); form.set([nx, ny, nz], i * 3); });
  geo.setAttribute("aForm", new InstancedBufferAttribute(form, 3));
  const spin = new Group(); spin.add(mesh); scene.add(spin);
  const box = canvas.parentElement;
  const resize = () => {
    const w = box.clientWidth, hgt = box.clientHeight;
    renderer.setSize(w, hgt, false); cam.aspect = w / hgt;
    cam.position.z = (opts.dist || 50) / Math.min(1, w / hgt); cam.updateProjectionMatrix();
  };
  resize(); addEventListener("resize", resize, { passive: true });
  let mx = 0, my = 0, sx = 0, sy = 0;
  if (!phone) addEventListener("pointermove", e => { mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1; }, { passive: true });
  let time = 0, last = performance.now(), raf = 0, visible = true, grain = 0;
  const draw = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now; time += dt;
    const k = 1 - Math.pow(0.04, dt); sx += (mx - sx) * k; sy += (my - sy) * k;
    spin.rotation.y = (opts.yaw ?? 0.35) + Math.sin(time * 0.3) * 0.5 + sx * 0.35 - Math.min(1, scrollY / innerHeight) * 0.8;
    spin.rotation.x = sy * 0.15 + Math.sin(time * 0.4) * 0.05;
    // re-roll the grain a few times a second so it shimmers like a live print, not TV static
    if ((grain += dt) > 0.12) { grain = 0; mat.uniforms.uSeed.value = (mat.uniforms.uSeed.value + 1.7) % 100; }
    renderer.render(scene, cam);
  };
  draw(performance.now()); canvas.classList.add("on");
  if (opts.still) return true;
  const loop = (now) => { raf = requestAnimationFrame(loop); draw(now); };
  const run = () => { cancelAnimationFrame(raf); if (visible && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); } };
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; run(); }).observe(canvas);
  document.addEventListener("visibilitychange", run);
  run(); return true;
}
