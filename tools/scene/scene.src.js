// Nodefront background scene: the Chicago street grid in 3D, with elevated L lines, stations (the "nodes")
// and trains running between them. Scroll rides the camera north; each section lights up a different line.
// Build: see tools/scene/README.md. Output: assets/scene.js (loaded by index.html, never blocks the page).
import {
  WebGLRenderer, Scene, PerspectiveCamera, Fog, Color, Vector3, Object3D,
  BufferGeometry, Float32BufferAttribute, LineSegments, LineBasicMaterial,
  CatmullRomCurve3, TubeGeometry, Mesh, MeshBasicMaterial, InstancedMesh,
  SphereGeometry, BoxGeometry, Points, PointsMaterial
} from "three";

const C = {
  red: "#c60c30", purple: "#522398", brown: "#62361b", blue: "#00a1de",
  green: "#009b3a", pink: "#e27ea6", orange: "#f9461c", brand: "#0b5d3b"
};
// Grid units: x east, z south. The Loop sits at the origin; most lines head north (-z), the way the camera rides.
const S = 1.7;
const LINES = [
  ["red",    [[1,-1.5],[1,-22],[0,-24],[0,-95]]],
  ["purple", [[2,-1.5],[2,-22],[3,-24],[3,-95]]],
  ["brown",  [[-1,-1.5],[-1,-12],[-6,-17],[-6,-40],[-14,-48],[-34,-48]]],
  ["blue",   [[-2,0],[-6,0],[-44,-38],[-44,-70]]],
  ["green",  [[-2,0.6],[-60,0.6]]],
  ["pink",   [[-2,1.2],[-8,1.2],[-12,5],[-44,5]]],
  ["orange", [[0,1.5],[0,4],[-10,14],[-30,14]]],
  ["red",    [[1,1.5],[1,44]]],
  ["green",  [[2,1.5],[2,38],[8,38]]]
];
const SECTION_LINE = { top: "brand", pricing: "brown", steps: "blue", work: "pink", about: "purple", contact: "red" };

export function start(canvas, opts = {}) {
  const still = !!opts.still;
  const phone = matchMedia("(max-width: 700px)").matches;
  let renderer;
  try { renderer = new WebGLRenderer({ canvas, antialias: !phone, alpha: false, powerPreference: "low-power" }); }
  catch (e) { return false; }
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, phone ? 1.25 : 1.6));
  const bg = new Color("#ffffff");
  renderer.setClearColor(bg);

  const scene = new Scene();
  scene.fog = new Fog(bg.clone(), 22, phone ? 64 : 78);
  const cam = new PerspectiveCamera(phone ? 52 : 38, 1, 0.1, 120);

  // Street grid: every block faint, every "mile street" (each 8th) a bit stronger, like Chicago's grid.
  const grid = (step, color, op, skip) => {
    const p = [], R = 70, N = 170;
    for (let x = -R; x <= R; x += step) if (!skip || x % skip) p.push(x, 0, -N, x, 0, 50);
    for (let z = -N; z <= 50; z += step) if (!skip || z % skip) p.push(-R, 0, z, R, 0, z);
    const g = new BufferGeometry(); g.setAttribute("position", new Float32BufferAttribute(p.map(v => v * (S / 1.7)), 3));
    return new LineSegments(g, new LineBasicMaterial({ color, transparent: true, opacity: op, fog: true }));
  };
  scene.add(grid(S * 1, "#c9c6bd", 0.45, 0), grid(S * 8, "#9aa39d", 0.5, 0));

  // L lines: elevated tubes with rounded corners, pylons down to the street, stations along the way.
  const lines = [], pylons = [], stationsXZ = [];
  const H = 0.9;
  for (const [name, pts] of LINES) {
    const v = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = new Vector3(pts[i][0] * S, H, pts[i][1] * S), b = new Vector3(pts[i + 1][0] * S, H, pts[i + 1][1] * S);
      const n = Math.max(2, Math.ceil(a.distanceTo(b) / 1.2));
      for (let k = i ? 1 : 0; k <= n; k++) v.push(a.clone().lerp(b, k / n));
    }
    const curve = new CatmullRomCurve3(v, false, "centripetal", 0.2);
    const len = curve.getLength();
    const mat = new MeshBasicMaterial({ color: C[name], transparent: true, opacity: 0.3, fog: true });
    const tube = new Mesh(new TubeGeometry(curve, Math.ceil(len * 2), phone ? 0.06 : 0.04, 5, false), mat);
    scene.add(tube);
    const stops = [];
    for (let d = 3; d < len - 1; d += 7) {
      const t = d / len, p = curve.getPointAt(t);
      stops.push(t); stationsXZ.push({ p, line: lines.length, t });
    }
    for (let d = 0; d < len; d += 2.4) { const p = curve.getPointAt(d / len); pylons.push(p.x, 0, p.z, p.x, p.y - 0.06, p.z); }
    lines.push({ name, curve, len, mat, stops, trains: [Math.random(), Math.random()], speed: (phone ? 2.2 : 2.6) / len });
  }
  const pg = new BufferGeometry(); pg.setAttribute("position", new Float32BufferAttribute(pylons, 3));
  scene.add(new LineSegments(pg, new LineBasicMaterial({ color: "#7d8681", transparent: true, opacity: 0.35 })));

  const dummy = new Object3D();
  const stations = new InstancedMesh(new SphereGeometry(0.1, 12, 8), new MeshBasicMaterial({ color: "#ffffff" }), stationsXZ.length);
  const rings = new InstancedMesh(new SphereGeometry(0.17, 12, 8), new MeshBasicMaterial({ transparent: true, opacity: 0.7 }), stationsXZ.length);
  stationsXZ.forEach((s, i) => { rings.setColorAt(i, new Color(C[lines[s.line].name])); });
  scene.add(rings, stations);
  rings.renderOrder = 1; stations.renderOrder = 2;

  const nTrains = lines.length * 2;
  const trains = new InstancedMesh(new BoxGeometry(0.12, 0.12, 0.9), new MeshBasicMaterial({ transparent: true, opacity: 0.95 }), nTrains);
  lines.forEach((l, i) => { const c = new Color(C[l.name]); trains.setColorAt(i * 2, c); trains.setColorAt(i * 2 + 1, c); });
  scene.add(trains);

  // A loose constellation of nodes overhead, wired to their neighbors: the "node" in Nodefront.
  const NN = phone ? 26 : 46, nodes = [];
  for (let i = 0; i < NN; i++) nodes.push(new Vector3((Math.random() - 0.5) * 60, 3 + Math.random() * 6, 6 - Math.random() * 170));
  const edges = [];
  nodes.forEach((a, i) => nodes.map((b, j) => [j, a.distanceTo(b)]).filter(([j]) => j > i).sort((x, y) => x[1] - y[1]).slice(0, 2)
    .forEach(([j, d]) => { if (d < 22) edges.push(a.x, a.y, a.z, nodes[j].x, nodes[j].y, nodes[j].z); }));
  const eg = new BufferGeometry(); eg.setAttribute("position", new Float32BufferAttribute(edges, 3));
  const sky = new Object3D();
  const edgeMat = new LineBasicMaterial({ color: C.brand, transparent: true, opacity: 0.16 });
  const ng = new BufferGeometry(); ng.setAttribute("position", new Float32BufferAttribute(nodes.flatMap(n => [n.x, n.y, n.z]), 3));
  const nodeMat = new PointsMaterial({ color: C.brand, size: phone ? 0.34 : 0.26, transparent: true, opacity: 0.55 });
  sky.add(new LineSegments(eg, edgeMat), new Points(ng, nodeMat));
  scene.add(sky);

  // Which section is on screen decides the lit line and a faint tint of the sky.
  let active = "brand";
  const secs = [...document.querySelectorAll("main > section[id], main > .hero")];
  const pickSection = () => {
    const mid = innerHeight * 0.45; let id = "top";
    for (const s of secs) { const r = s.getBoundingClientRect(); if (r.top < mid) id = s.id || "top"; }
    active = SECTION_LINE[id] || "brand";
  };
  const tint = new Color(), target = new Color(), white = new Color("#ffffff");

  let w = 0, h = 0;
  const resize = () => {
    w = innerWidth; h = innerHeight;
    renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
  };
  resize(); addEventListener("resize", resize, { passive: true });

  let mx = 0, my = 0, sx = 0, sy = 0, prog = 0, sp = 0;
  const scroll = () => { const max = document.documentElement.scrollHeight - innerHeight; prog = max > 0 ? scrollY / max : 0; pickSection();
    // Quieter over the hero, which has its own L map; full strength once you scroll.
    canvas.style.opacity = (0.4 + 0.45 * Math.min(1, scrollY / innerHeight * 1.4)).toFixed(3); };
  scroll(); addEventListener("scroll", scroll, { passive: true });
  if (!phone) addEventListener("pointermove", e => { mx = e.clientX / w * 2 - 1; my = e.clientY / h * 2 - 1; }, { passive: true });
  sp = prog;

  const look = new Vector3();
  let last = performance.now(), raf = 0, time = 0, frame = 0;
  const draw = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now; time += dt;
    const k = 1 - Math.pow(0.04, dt);
    sp += (prog - sp) * k; sx += (mx - sx) * k * 0.6; sy += (my - sy) * k * 0.6;

    // Ride north along the grid as the page scrolls; drift a little on its own and with the mouse.
    const z = 16 - sp * 120, drift = Math.sin(time * 0.07) * 1.6;
    cam.position.set(drift + sx * 1.8 + sp * -6, (phone ? 21 : 17) - sy * 1.2 + Math.sin(time * 0.11) * 0.25, z);
    look.set(sp * -10 + sx * 0.6, 0, z - 20);
    cam.lookAt(look);

    target.set(C[active] || C.brand); tint.copy(white).lerp(target, 0.035);
    bg.lerp(tint, k * 0.5); renderer.setClearColor(bg); scene.fog.color.copy(bg);
    edgeMat.color.lerp(target, k * 0.5); nodeMat.color.copy(edgeMat.color);
    sky.position.y = Math.sin(time * 0.2) * 0.4; sky.rotation.y = Math.sin(time * 0.03) * 0.03;

    let si = 0;
    lines.forEach((l, li) => {
      const lit = l.name === active || (active === "brand" && l.name === "green");
      l.mat.opacity += ((lit ? 0.6 : 0.18) - l.mat.opacity) * k;
      l.trains.forEach((t, j) => {
        t = l.trains[j] = still ? t : (t + l.speed * dt) % 1;
        const p = l.curve.getPointAt(t), tan = l.curve.getTangentAt(t);
        dummy.position.copy(p); dummy.lookAt(p.x + tan.x, p.y + tan.y, p.z + tan.z); dummy.scale.setScalar(1); dummy.updateMatrix();
        trains.setMatrixAt(li * 2 + j, dummy.matrix);
      });
      for (const st of l.stops) {
        let glow = 0;
        for (const t of l.trains) { const d = (t - st) * l.len; glow = Math.max(glow, Math.exp(-d * d / 2)); }
        const p = stationsXZ[si].p;
        dummy.position.copy(p); dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(1 + glow * 0.9 + (lit ? 0.25 : 0)); dummy.updateMatrix();
        rings.setMatrixAt(si, dummy.matrix);
        dummy.scale.setScalar(1 + glow * 0.5); dummy.updateMatrix(); stations.setMatrixAt(si, dummy.matrix);
        si++;
      }
    });
    trains.instanceMatrix.needsUpdate = rings.instanceMatrix.needsUpdate = stations.instanceMatrix.needsUpdate = true;
    renderer.render(scene, cam);
  };

  const loop = (now) => {
    raf = requestAnimationFrame(loop);
    if (phone && (frame++ & 1)) return; // 30 fps on phones to save battery
    draw(now);
  };
  if (still) {
    // Reduced motion: one quiet frame, redrawn only when the section changes.
    draw(performance.now());
    let shown = active;
    addEventListener("scroll", () => { if (active !== shown) { shown = active; prog = sp; for (let i = 0; i < 40; i++) draw(last + 50); } }, { passive: true });
    addEventListener("resize", () => draw(last), { passive: true });
  } else {
    raf = requestAnimationFrame(loop);
    document.addEventListener("visibilitychange", () => {
      cancelAnimationFrame(raf);
      if (!document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); }
    });
  }
  canvas.classList.add("on"); scroll();
  return true;
}
