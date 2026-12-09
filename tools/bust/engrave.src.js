// Nodefront hero: a classical bust drawn as a banknote engraving, in real time.
// The mesh (assets/bust.glb) is sculpted in code by tools/bust/head.py; the look is all in the shader below:
// two layers of engraved lines that wrap around the form, thick where the light is low, like a portrait on paper money.
// Build: see tools/bust/README.md. Output: assets/engrave.js (loaded by index.html when the page is idle).
import { WebGLRenderer, Scene, PerspectiveCamera, ShaderMaterial, Color, Vector3, Box3, Matrix4 } from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

const vert = /* glsl */`
uniform mat4 uQ; // undoes the mesh's quantization, so line spacing is in model units
varying vec3 vObj; varying vec3 vN; varying vec3 vV;
void main(){
  vObj = (uQ * vec4(position,1.)).xyz;
  vec4 mv = modelViewMatrix * vec4(position,1.);
  vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
  gl_Position = projectionMatrix * mv;
}`;
const frag = /* glsl */`
uniform vec3 uInk; uniform vec3 uPaper; uniform float uFreq; uniform vec3 uLight; uniform float uTime;
varying vec3 vObj; varying vec3 vN; varying vec3 vV;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
float vn(vec3 p){ return sin(p.x*7.1+sin(p.y*5.3))*sin(p.y*6.7+sin(p.z*4.9))*sin(p.z*5.9+sin(p.x*6.1)); }
// one engraved line set: 1 = ink. "w" is how much of each period the line fills.
float lines(float ph, float w){
  float d = abs(fract(ph) - .5) * 2.;           // 0 at line center, 1 midway between lines
  float aa = fwidth(ph) * 2.;
  return 1. - smoothstep(w - aa, w + aa, d);
}
void main(){
  vec3 N = normalize(vN), V = normalize(vV);
  float key = max(dot(N, normalize(uLight)), 0.);
  float fill = max(dot(N, normalize(vec3(.6,-.2,.5))), 0.) * .25;
  float t = clamp(key * .95 + fill + .06, 0., 1.);            // 1 = lit paper, 0 = deep shadow
  float rough = vn(vObj * 3.) * .08 + (h(floor(gl_FragCoord.xy)) - .5) * .06; // ink bleed + paper tooth
  // set A: near-horizontal lines that bow around the form (cross-contour engraving)
  float a = vObj.y * uFreq + sin(vObj.x * 2.2 + vObj.z * 1.7) * .9 + vn(vObj * 1.3) * .6;
  float inkA = lines(a, clamp((1. - t) * .95 + rough, 0., .95));
  // set B: diagonal cross-hatch, only in the darker half
  float b = (vObj.x * .8 - vObj.z * .6 + vObj.y * .35) * uFreq * .9;
  float inkB = lines(b, clamp((.55 - t) * 1.4 + rough, 0., .9));
  // contour line where the surface turns away from the eye
  float rim = smoothstep(.32, .12, abs(dot(N, V)));
  float ink = max(max(inkA, inkB), rim * .9);
  gl_FragColor = vec4(mix(uPaper, uInk, ink), 1.);
}`;

export function start(canvas, opts = {}) {
  const phone = matchMedia("(max-width: 700px)").matches;
  let renderer;
  try { renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power", preserveDrawingBuffer: !!opts.still }); }
  catch (e) { return Promise.resolve(false); }
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, phone ? 1.5 : 2));
  renderer.setClearColor(0xffffff, 0);
  const scene = new Scene();
  const cam = new PerspectiveCamera(24, 1, 0.1, 100);
  const mat = new ShaderMaterial({
    vertexShader: vert, fragmentShader: frag,
    uniforms: {
      uInk: { value: new Color(opts.ink || "#0b3d27") }, uPaper: { value: new Color(opts.paper || "#f3eee0") },
      uFreq: { value: 30 }, uQ: { value: new Matrix4() }, uLight: { value: new Vector3(-0.55, 0.65, 0.75) }, uTime: { value: 0 }
    }
  });
  const box = canvas.parentElement;
  let size = 3.6;
  const resize = () => {
    const w = box.clientWidth, hgt = box.clientHeight;
    renderer.setSize(w, hgt, false); cam.aspect = w / hgt;
    const fit = size / 2 / Math.tan(cam.fov * Math.PI / 360);
    cam.position.set(0, 0, w / hgt < 0.82 ? fit * 0.82 / (w / hgt) : fit);
    cam.updateProjectionMatrix();
    // line spacing: about 3.2 device px per line, whatever the canvas size
    mat.uniforms.uFreq.value = Math.max(10, Math.min(70, hgt * renderer.getPixelRatio() / size / 3.4 * (opts.density || 1)));
  };
  let mx = 0, my = 0, sx = 0, sy = 0;
  if (!phone) addEventListener("pointermove", e => { mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1; }, { passive: true });
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  return new Promise(res => loader.load(opts.model, g => {
    const model = g.scene; let mesh;
    model.traverse(o => { if (o.isMesh && !mesh) mesh = o; });
    mesh.geometry.computeVertexNormals();
    mesh.material = mat; model.updateMatrixWorld(true); mat.uniforms.uQ.value.copy(mesh.matrixWorld);
    const bb = new Box3().setFromObject(model), c = bb.getCenter(new Vector3()), d = bb.getSize(new Vector3());
    size = Math.max(d.y, d.x * 1.3, d.z * 1.3); // fit tall things by height, wide things by width
    model.position.sub(c);
    const pivot = new Scene(); pivot.add(model); scene.add(pivot);
    resize(); addEventListener("resize", resize, { passive: true });
    let time = 0, last = performance.now(), raf = 0, visible = true;
    const base = opts.yaw ?? 0.25;
    const draw = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000); last = now; time += dt;
      const k = 1 - Math.pow(0.04, dt); sx += (mx - sx) * k; sy += (my - sy) * k;
      // slow turn back and forth, plus a little follow of the mouse
      const sc = Math.min(1, scrollY / innerHeight);
      pivot.rotation.y = base + Math.sin(time * 0.35) * (opts.swing ?? 0.45) + sx * 0.3 - sc * 0.9;
      pivot.rotation.x = sy * 0.12;
      // the light drifts too, so the engraving lines visibly re-cut themselves
      mat.uniforms.uLight.value.set(-0.55 + Math.sin(time * 0.5) * 0.35, 0.65, 0.75);
      renderer.render(scene, cam);
    };
    draw(performance.now()); canvas.classList.add("on");
    if (opts.still) { res(true); return; }
    const loop = (now) => { raf = requestAnimationFrame(loop); draw(now); };
    const run = () => { cancelAnimationFrame(raf); if (visible && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); } };
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; run(); }).observe(canvas);
    document.addEventListener("visibilitychange", run);
    run(); res(true);
  }, undefined, () => res(false)));
}
