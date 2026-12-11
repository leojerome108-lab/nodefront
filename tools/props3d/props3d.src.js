// Small 3D props for the demo heroes: a barber pole, a diner coffee mug, an al pastor trompo.
// Built to demos/assets/props3d.js (see README.md). demos/assets/props3d-load.js decides if a device gets it.
import {WebGLRenderer,Scene,PerspectiveCamera,Group,Mesh,LatheGeometry,CylinderGeometry,SphereGeometry,TorusGeometry,ConeGeometry,CircleGeometry,
  MeshStandardMaterial,MeshBasicMaterial,CanvasTexture,RepeatWrapping,SRGBColorSpace,Vector2,Color,HemisphereLight,DirectionalLight,PointLight,
  PMREMGenerator,ACESFilmicToneMapping,Sprite,SpriteMaterial,Float32BufferAttribute,DoubleSide} from "three";
import {RoomEnvironment} from "three/examples/jsm/environments/RoomEnvironment.js";

const V=(pts)=>pts.map(([x,y])=>new Vector2(x,y));
const tex=(w,h,draw)=>{const c=document.createElement("canvas");c.width=w;c.height=h;draw(c.getContext("2d"),w,h);const t=new CanvasTexture(c);t.colorSpace=SRGBColorSpace;return t;};

function pole(){
  const g=new Group();
  const stripes=tex(256,256,(x,w,h)=>{x.fillStyle="#f4f1ea";x.fillRect(0,0,w,h);
    const band=(col,o)=>{x.fillStyle=col;x.beginPath();x.moveTo(o,h);x.lineTo(o+48,h);x.lineTo(o+48+w/2,0);x.lineTo(o+w/2,0);x.fill();};
    for(const o of [-256,0,256]){band("#b0142f",o-64);band("#1e3c74",o+64);}});
  stripes.wrapS=stripes.wrapT=RepeatWrapping;stripes.repeat.set(2,1.4);
  g.add(new Mesh(new CylinderGeometry(.42,.42,4,48,1,true),new MeshStandardMaterial({map:stripes,roughness:.5})));
  const glass=new Mesh(new CylinderGeometry(.5,.5,4,48,1,true),new MeshStandardMaterial({color:0xffffff,transparent:true,opacity:.16,roughness:.04,metalness:.1,envMapIntensity:2.2}));
  g.add(glass);
  const brass=new MeshStandardMaterial({color:0xc9a25a,metalness:1,roughness:.22});
  const cap=V([[0,0],[.62,0],[.66,.06],[.66,.24],[.56,.3],[.52,.36],[0,.36]]);
  const top=new Mesh(new LatheGeometry(cap,48),brass);top.position.y=2;g.add(top);
  const bot=new Mesh(new LatheGeometry(cap,48),brass);bot.rotation.x=Math.PI;bot.position.y=-2;g.add(bot);
  const ball=new Mesh(new SphereGeometry(.36,40,24),brass);ball.position.y=2.66;g.add(ball);
  const tip=new Mesh(new SphereGeometry(.2,24,16),brass);tip.position.y=-2.5;g.add(tip);
  return {obj:g,cam:[0,.1,8.4],fov:42,tick:(t)=>{stripes.offset.y=-t*.22;}};
}

function mug(){
  const g=new Group();
  const glaze=new MeshStandardMaterial({color:0xfbf8f2,roughness:.18,metalness:0,side:DoubleSide});
  const body=V([[0,0],[.78,0],[.86,.05],[.9,.2],[.96,1.5],[.98,1.62],[.92,1.64],[.86,1.52],[.8,.22],[0,.2]]);
  g.add(new Mesh(new LatheGeometry(body,64),glaze));
  const red=new MeshStandardMaterial({color:0xc21f37,roughness:.22});
  const band=new Mesh(new CylinderGeometry(.985,.975,.2,64,1,true),red);band.position.y=1.3;g.add(band);
  const h=new Mesh(new TorusGeometry(.42,.1,16,40,Math.PI*1.25),glaze);h.position.set(1.0,.86,0);h.rotation.z=-Math.PI*.62;g.add(h);
  const coffee=new Mesh(new CircleGeometry(.85,48),new MeshStandardMaterial({color:0x2a160c,roughness:.08}));coffee.rotation.x=-Math.PI/2;coffee.position.y=1.42;g.add(coffee);
  const saucer=V([[0,-.06],[1.5,-.06],[1.62,.02],[1.6,.06],[1.45,.04],[.9,0],[0,0]]);
  g.add(new Mesh(new LatheGeometry(saucer,64),glaze));
  const puff=tex(64,64,(x,w)=>{const r=x.createRadialGradient(w/2,w/2,0,w/2,w/2,w/2);r.addColorStop(0,"rgba(255,255,255,.55)");r.addColorStop(1,"rgba(255,255,255,0)");x.fillStyle=r;x.fillRect(0,0,w,w);});
  const steam=[];for(let i=0;i<7;i++){const s=new Sprite(new SpriteMaterial({map:puff,transparent:true,depthWrite:false}));g.add(s);steam.push(s);}
  g.position.y=-1;g.rotation.y=-.5;
  return {obj:g,cam:[0,1.6,6.2],look:[0,.1,0],fov:38,tick:(t)=>{steam.forEach((s,i)=>{const k=(t*.18+i/steam.length)%1;
    s.position.set(Math.sin(k*5+i)*.22,1.5+k*1.9,Math.cos(k*4+i)*.15);s.scale.setScalar(.35+k*.9);s.material.opacity=Math.sin(k*Math.PI)*.95;});}};
}

function trompo(){
  const g=new Group();
  const prof=[];for(let i=0;i<=60;i++){const y=i/60*2.8;let r=.45+.75*Math.pow(i/60,.7);r+=Math.sin(i*2.3)*.012+(i%9===0?-.03:0);prof.push([r,y]);}
  prof.unshift([0,0]);prof.push([.3,2.86],[0,2.86]);
  const geo=new LatheGeometry(V(prof),72);
  const p=geo.attributes.position,col=[],c=new Color(),seed=(a)=>{const s=Math.sin(a*12.9898)*43758.5453;return s-Math.floor(s);};
  for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),a=Math.atan2(z,x);
    const n=Math.sin(a*9+y*7)*.5+Math.sin(a*23-y*13)*.3+seed(Math.round(a*40)+Math.round(y*30)*7)*.4;const f=1+n*.07;p.setXYZ(i,x*f,y,z*f);
    const char=Math.max(0,n-.35);c.setRGB(.66-char*.55+n*.05,.17+n*.03-char*.1,.05,SRGBColorSpace);col.push(c.r,c.g,c.b);}
  geo.setAttribute("color",new Float32BufferAttribute(col,3));geo.computeVertexNormals();
  const meat=new Mesh(geo,new MeshStandardMaterial({vertexColors:true,roughness:.42}));meat.position.y=-1.4;g.add(meat);
  const steel=new MeshStandardMaterial({color:0xdadfe4,metalness:1,roughness:.25});
  const spit=new Mesh(new CylinderGeometry(.05,.05,5,12),steel);spit.position.y=.2;g.add(spit);
  const plate=new Mesh(new CylinderGeometry(.75,.75,.06,40),steel);plate.position.y=-1.45;g.add(plate);
  const pine=new Mesh(new SphereGeometry(.42,32,20),new MeshStandardMaterial({color:0xb8791a,roughness:.75}));pine.scale.y=1.2;pine.position.y=1.85;g.add(pine);
  const leaf=new MeshStandardMaterial({color:0x2f7a3a,roughness:.7});
  for(let i=0;i<9;i++){const l=new Mesh(new ConeGeometry(.07,.6,6),leaf);const a=i/9*Math.PI*2;l.position.set(Math.cos(a)*.08,2.5,Math.sin(a)*.08);l.rotation.set(Math.sin(a)*.5,0,-Math.cos(a)*.5);g.add(l);}
  return {obj:g,cam:[0,.6,7.4],fov:40,light:0xff7a2a,tick:()=>{}};
}

const KINDS={pole,mug,trompo};

export function start(canvas,{still=false}={}){
  const r=new WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:"low-power"});
  r.setPixelRatio(Math.min(devicePixelRatio,innerWidth<700?1.5:2));r.toneMapping=ACESFilmicToneMapping;r.toneMappingExposure=.9;
  const scene=new Scene(),pm=new PMREMGenerator(r);scene.environment=pm.fromScene(new RoomEnvironment(),.04).texture;pm.dispose();
  scene.add(new HemisphereLight(0xffffff,0x443322,.6));const d=new DirectionalLight(0xffffff,1.6);d.position.set(3,5,4);scene.add(d);
  const P=KINDS[canvas.dataset.prop]();if(P.light){const pl=new PointLight(P.light,14,9);pl.position.set(-2.2,.4,1.6);scene.add(pl);}
  const cam=new PerspectiveCamera(P.fov,1,.1,50);cam.position.set(...P.cam);cam.lookAt(...(P.look||[0,0,0]));
  const rig=new Group();rig.add(P.obj);scene.add(rig);
  let mx=0;addEventListener("pointermove",e=>{mx=e.clientX/innerWidth-.5;},{passive:true});
  function size(){const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;r.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();}
  addEventListener("resize",size);size();
  let on=true,t0=performance.now();new IntersectionObserver(([e])=>{on=e.isIntersecting;}).observe(canvas);
  function frame(now){
    if(on&&!document.hidden){const t=(now-t0)/1000;P.obj.rotation.y+=canvas.dataset.prop==="pole"?0:.004;rig.rotation.y+=(mx*.5-rig.rotation.y)*.05;P.tick(t);r.render(scene,cam);}
    requestAnimationFrame(frame);
  }
  if(still){P.tick(1.2);r.render(scene,cam);}else requestAnimationFrame(frame);
  canvas.classList.add("on");document.documentElement.classList.add("prop3d-on");
}
