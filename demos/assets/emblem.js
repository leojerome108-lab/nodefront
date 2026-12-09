// Turns the shelf's engraved emblem into a live, slowly turning 3D engraving (same renderer as the Nodefront logo).
// The still image underneath stays when WebGL is missing, the device is weak, or the visitor prefers less motion.
(function(){
  var c=document.querySelector(".shelf-seal canvas");if(!c)return;
  var n=navigator,weak=(n.connection&&n.connection.saveData)||(n.deviceMemory&&n.deviceMemory<=2)||(n.hardwareConcurrency&&n.hardwareConcurrency<=2);
  var gl=false;try{gl=!!document.createElement("canvas").getContext("webgl2")}catch(e){}
  if(weak||!gl||matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  var go=function(){import("/assets/engrave.js").then(function(m){m.start(c,{model:c.dataset.model,ink:c.dataset.ink,paper:c.dataset.paper,yaw:+(c.dataset.yaw||0.4),swing:0.7,density:0.9})}).catch(function(){})};
  new IntersectionObserver(function(es,o){if(es[0].isIntersecting){o.disconnect();go()}},{rootMargin:"300px"}).observe(c);
})();
