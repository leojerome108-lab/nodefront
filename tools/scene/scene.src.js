// Nodefront hero logo in 3D: the node-dots mark (three nodes, three links) built from hundreds of colored
// spheres that fly in and assemble, then the whole mark spins inside a ring of orbiting spheres.
// Build: see tools/scene/README.md. Output: assets/scene.js (loaded by index.html, never blocks the page).
import {
  WebGLRenderer, Scene, PerspectiveCamera, Color, Vector3, Object3D, Group,
  InstancedMesh, SphereGeometry, MeshStandardMaterial, HemisphereLight, DirectionalLight
} from "three";

// Brand green (weighted heavier) plus the L line colors the site already uses.
const GREENS = ["#0b5d3b", "#084a2f", "#0f6b45", "#13804f", "#1f9a62", "#e8efe9"];
const LCOLORS = ["#c60c30", "#00a1de", "#62361b", "#522398", "#e27ea6", "#f9461c", "#f9e300", "#009b3a"];
// Mostly greens, with L-line colors as sparse accents so it reads as the brand, not a gumball machine.
const pick = (r) => r() < 0.78 ? GREENS[Math.floor(r() * GREENS.length)] : LCOLORS[Math.floor(r() * LCOLORS.length)];

// Seeded random so the logo looks the same on every visit.
const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 1 | s) + 0x6d2b79f5 | 0, ((s ^ (s >>> 13)) >>> 0) / 4294967296));

export function start(canvas, opts = {}) {
  const still = !!opts.still;
  const phone = matchMedia("(max-width: 700px)").matches;
  let renderer;
  try { renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" }); }
  catch (e) { return false; }
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, phone ? 1.5 : 2));
  renderer.setClearColor(0xffffff, 0);

  const scene = new Scene();
  const cam = new PerspectiveCamera(32, 1, 0.1, 100);
  cam.position.set(0, 0, 47);
  scene.add(new HemisphereLight("#ffffff", "#c9c6bd", 1.6));
  const sun = new DirectionalLight("#ffffff", 2.2); sun.position.set(6, 10, 12); scene.add(sun);

  const r = rng(7);
  const items = []; // {home: Vector3, size, color}
  // Logo geometry, from the 24x24 SVG mark, centered: nodes at (6,6) (6,18) (18,12).
  const N = [[-6, 6, 3], [-6, -6, 3], [6, 0, 3.5]].map(([x, y, rad]) => ({ p: new Vector3(x, y, 0), rad }));
  const dens = phone ? 0.55 : 1;

  // Each node: a shell of spheres on a Fibonacci sphere plus a few inside, so it reads as solid.
  for (const n of N) {
    const count = Math.round(n.rad * n.rad * 30 * dens);
    for (let i = 0; i < count; i++) {
      const y = 1 - (i + 0.5) / count * 2, rr = Math.sqrt(1 - y * y), th = i * 2.39996;
      const v = new Vector3(Math.cos(th) * rr, y, Math.sin(th) * rr).multiplyScalar(n.rad * (0.92 + r() * 0.1));
      items.push({ home: v.add(n.p), size: 0.2 + r() * 0.2, color: pick(r) });
    }
  }
  // Links: tubes of spheres between nodes (the three strokes of the mark).
  for (const [a, b] of [[0, 2], [1, 2], [0, 1]]) {
    const A = N[a].p, B = N[b].p, len = A.distanceTo(B), steps = Math.round(len * 3.2 * dens);
    for (let i = 0; i <= steps; i++) {
      const t = i / steps, ring = phone ? 3 : 5;
      for (let k = 0; k < ring; k++) {
        const ang = k / ring * Math.PI * 2 + i * 0.7, off = 0.42;
        const dir = B.clone().sub(A).normalize(), side = new Vector3(-dir.y, dir.x, 0);
        const v = A.clone().lerp(B, t).addScaledVector(side, Math.cos(ang) * off).add(new Vector3(0, 0, Math.sin(ang) * off));
        items.push({ home: v, size: 0.14 + r() * 0.1, color: pick(r) });
      }
    }
  }
  const logoCount = items.length;
  // Orbit: a tilted ring of small spheres circling the mark.
  const orbitCount = phone ? 90 : 170;
  for (let i = 0; i < orbitCount; i++) {
    const a = i / orbitCount * Math.PI * 2, rad = 11.6 + (r() - 0.5) * 1.4;
    items.push({ home: new Vector3(Math.cos(a) * rad, (r() - 0.5) * 0.7, Math.sin(a) * rad), size: 0.1 + r() * 0.16, color: pick(r), orbit: true });
  }

  const geo = new SphereGeometry(1, phone ? 12 : 16, phone ? 8 : 12);
  const mat = new MeshStandardMaterial({ roughness: 0.28, metalness: 0.25 });
  const logo = new InstancedMesh(geo, mat, logoCount);
  const orbit = new InstancedMesh(geo, mat, orbitCount);
  const starts = items.map(() => new Vector3((r() - 0.5) * 60, (r() - 0.5) * 40, (r() - 0.5) * 30 - 10));
  const delays = items.map(() => r() * 0.6);
  items.forEach((it, i) => (it.orbit ? orbit : logo).setColorAt(it.orbit ? i - logoCount : i, new Color(it.color)));

  const spin = new Group(); spin.add(logo); scene.add(spin);
  const ring = new Group(); ring.add(orbit); ring.rotation.set(0.42, 0, -0.32); scene.add(ring);

  const dummy = new Object3D();
  const place = (t) => {
    items.forEach((it, i) => {
      // Fly in from scattered spots and settle with an ease-out, staggered so the mark builds up.
      const e = Math.min(1, Math.max(0, (t - delays[i]) / 1.6)), k = 1 - Math.pow(1 - e, 3);
      dummy.position.copy(starts[i]).lerp(it.home, k);
      dummy.scale.setScalar(it.size * (0.3 + 0.7 * k));
      dummy.updateMatrix();
      if (it.orbit) orbit.setMatrixAt(i - logoCount, dummy.matrix); else logo.setMatrixAt(i, dummy.matrix);
    });
    logo.instanceMatrix.needsUpdate = orbit.instanceMatrix.needsUpdate = true;
  };

  const box = canvas.parentElement;
  const resize = () => {
    const w = box.clientWidth, h = box.clientHeight;
    renderer.setSize(w, h, false); cam.aspect = w / h;
    cam.position.z = w / h < 1 ? 47 / (w / h) * 0.95 : 47; // keep the orbit inside narrow boxes
    cam.updateProjectionMatrix();
  };
  resize(); addEventListener("resize", resize, { passive: true });

  let mx = 0, my = 0, sx = 0, sy = 0;
  if (!phone) addEventListener("pointermove", e => { mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1; }, { passive: true });

  let time = 0, last = performance.now(), raf = 0, visible = true, built = false;
  const draw = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now; time += dt;
    if (!built) { place(time); built = time > 2.4; }
    const k = 1 - Math.pow(0.05, dt);
    sx += (mx - sx) * k; sy += (my - sy) * k;
    spin.rotation.y = time * 0.45;
    spin.rotation.x = sy * 0.25 + Math.sin(time * 0.5) * 0.06;
    spin.position.y = Math.sin(time * 0.8) * 0.3;
    ring.rotation.y = -time * 0.25; ring.rotation.z = -0.32 + sx * 0.15;
    renderer.render(scene, cam);
  };
  const loop = (now) => { raf = requestAnimationFrame(loop); draw(now); };
  const run = () => { cancelAnimationFrame(raf); if (visible && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); } };

  if (still) {
    // Reduced motion: the finished mark, at a slight angle, drawn once.
    place(99); spin.rotation.y = 0.5; ring.rotation.y = 0.3; renderer.render(scene, cam);
    addEventListener("resize", () => renderer.render(scene, cam), { passive: true });
  } else {
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; run(); }).observe(box);
    document.addEventListener("visibilitychange", run);
    run();
  }
  canvas.classList.add("on");
  return true;
}
