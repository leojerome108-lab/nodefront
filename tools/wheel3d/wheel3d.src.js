// Blueprint wheel for the auto demo hero: line-drawn tire, rim, drilled rotor and caliper, slowly turning.
// Built to demos/assets/wheel3d.js (see README.md). Desktop only; the page decides when to load it.
import {WebGLRenderer,Scene,PerspectiveCamera,Group,LineSegments,EdgesGeometry,LineBasicMaterial,TorusGeometry,CylinderGeometry,BoxGeometry,RingGeometry,BufferGeometry,Float32BufferAttribute,LineLoop} from "three";

export function start(canvas,{still=false}={}){
  const r=new WebGLRenderer({canvas,antialias:true,alpha:true});
  r.setPixelRatio(Math.min(devicePixelRatio,1.5));
  const scene=new Scene(),cam=new PerspectiveCamera(32,1,.1,100);cam.position.set(0,0,10.5);
  const line=(hex,op)=>new LineBasicMaterial({color:hex,transparent:true,opacity:op});
  const ink=line(0xd9e6ff,.6),faint=line(0xd9e6ff,.22),hot=line(0xff6a2b,.95);
  const E=(g,m,t=1)=>new LineSegments(new EdgesGeometry(g,t),m);
  const circle=(rad,m,seg=48,x=0,y=0)=>{const p=[];for(let i=0;i<seg;i++){const a=i/seg*Math.PI*2;p.push(x+Math.cos(a)*rad,y+Math.sin(a)*rad,0);}
    const g=new BufferGeometry();g.setAttribute("position",new Float32BufferAttribute(p,3));return new LineLoop(g,m);};
  const rig=new Group(),spin=new Group();rig.add(spin);scene.add(rig);
  spin.add(E(new TorusGeometry(2.35,.62,12,64),faint,25));            // tire
  for(let i=0;i<36;i++){const a=i/36*Math.PI*2;const g=new BufferGeometry();g.setAttribute("position",new Float32BufferAttribute([Math.cos(a)*2.62,Math.sin(a)*2.62,.5,Math.cos(a+.06)*2.97,Math.sin(a+.06)*2.97,0,Math.cos(a+.06)*2.97,Math.sin(a+.06)*2.97,0,Math.cos(a)*2.62,Math.sin(a)*2.62,-.5],3));spin.add(new LineSegments(g,faint));}  // tread sipes
  const rim=E(new CylinderGeometry(1.72,1.72,.7,56,1,true),ink,1);rim.rotation.x=Math.PI/2;spin.add(rim);
  for(let i=0;i<5;i++){const s=E(new BoxGeometry(.2,1.35,.16),ink);const a=i/5*Math.PI*2;s.position.set(Math.cos(a)*1.0,Math.sin(a)*1.0,.32);s.rotation.z=a-Math.PI/2;spin.add(s);}
  const hub=E(new CylinderGeometry(.42,.42,.5,24,1),ink,1);hub.rotation.x=Math.PI/2;hub.position.z=.3;spin.add(hub);
  for(let i=0;i<5;i++){const a=i/5*Math.PI*2+.6;const c=circle(.07,ink,12,Math.cos(a)*.26,Math.sin(a)*.26);c.position.z=.56;spin.add(c);}
  const rotor=E(new RingGeometry(.55,1.42,56,1),faint,1);rotor.position.z=-.2;spin.add(rotor);
  for(let k=0;k<3;k++)for(let i=0;i<12;i++){const a=i/12*Math.PI*2+k*.18;const c=circle(.045,ink,10,Math.cos(a)*(.8+k*.18),Math.sin(a)*(.8+k*.18));c.position.z=-.2;spin.add(c);}
  const cal=E(new BoxGeometry(.62,1.15,.7),hot);cal.position.set(1.15,.55,-.2);cal.rotation.z=-.5;rig.add(cal);  // caliper doesn't turn
  rig.rotation.set(.18,-.62,0);
  let mx=0,my=0;addEventListener("pointermove",e=>{mx=e.clientX/innerWidth-.5;my=e.clientY/innerHeight-.5;},{passive:true});
  function size(){const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;r.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();}
  addEventListener("resize",size);size();
  let on=true;new IntersectionObserver(([e])=>{on=e.isIntersecting;}).observe(canvas);
  function frame(){
    if(on&&!document.hidden){spin.rotation.z-=.006;rig.rotation.y+=((-.62+mx*.35)-rig.rotation.y)*.04;rig.rotation.x+=((.18+my*.2)-rig.rotation.x)*.04;r.render(scene,cam);}
    requestAnimationFrame(frame);
  }
  if(still)r.render(scene,cam);else frame();
  canvas.classList.add("on");
}
