// Loads the hero 3D prop (props3d.js) only where it will run smoothly. Everyone else keeps the flat drawing underneath.
(function(){
  var c=document.querySelector("canvas[data-prop]");if(!c)return;
  var n=navigator,weak=(n.connection&&n.connection.saveData)||(n.deviceMemory&&n.deviceMemory<=2)||(n.hardwareConcurrency&&n.hardwareConcurrency<=2);
  var gl=false;try{gl=!!document.createElement("canvas").getContext("webgl2")}catch(e){}
  if(weak||!gl||!c.offsetWidth)return;
  var still=matchMedia("(prefers-reduced-motion: reduce)").matches;
  var go=function(){import("/demos/assets/props3d.js").then(function(m){m.start(c,{still:still})}).catch(function(){})};
  (window.requestIdleCallback||setTimeout)(go,{timeout:1500});
})();
