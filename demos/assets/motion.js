/* Shared motion for the Nodefront demo sites. Uses self-hosted GSAP + ScrollTrigger.
   Each page gets one load moment (masked headline) plus a page hook (window.demoMotion).
   Nothing moves with reduced motion; text is never left hidden if a script fails. */
(function(){
  var html=document.documentElement;
  function show(){html.classList.remove("mo");}
  var g=window.gsap;
  if(!g||!window.ScrollTrigger||matchMedia("(prefers-reduced-motion: reduce)").matches){show();return;}
  g.registerPlugin(ScrollTrigger);
  // Split text nodes into masked words; child elements (em, br, span) stay whole.
  function split(el){
    Array.from(el.childNodes).forEach(function(n){
      if(n.nodeType===3){
        var f=document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(function(p){
          if(!p)return;
          if(/^\s+$/.test(p)){f.appendChild(document.createTextNode(p));return;}
          var w=document.createElement("span");w.className="w";
          var i=document.createElement("span");i.className="wi";i.textContent=p;
          w.appendChild(i);f.appendChild(w);
        });
        n.replaceWith(f);
      }else if(n.nodeType===1&&n.tagName!=="BR"){
        var w=document.createElement("span");w.className="w";
        n.replaceWith(w);n.classList.add("wi");w.appendChild(n);
      }
    });
    return el.querySelectorAll(".wi");
  }
  document.querySelectorAll("[data-words]").forEach(function(el){
    var words=split(el), onLoad=el.dataset.words==="load";
    g.from(words,{yPercent:115,duration:.95,ease:"expo.out",stagger:.045,delay:onLoad?.1:0,
      scrollTrigger:onLoad?null:{trigger:el,start:"top 85%",once:true}});
  });
  document.querySelectorAll("[data-enter]").forEach(function(el,i){
    g.from(el,{y:18,autoAlpha:0,duration:.8,ease:"power3.out",delay:.45+i*.08,clearProps:"transform"});
  });
  document.querySelectorAll("[data-drift]").forEach(function(el){
    g.to(el,{yPercent:+el.dataset.drift||-8,ease:"none",scrollTrigger:{trigger:el,start:"top bottom",end:"bottom top",scrub:.6}});
  });
  show();
  if(window.demoMotion)window.demoMotion(g,ScrollTrigger);
})();
