// Homepage intro: the 3D mark pushes in once, then glides beside the headline and keeps turning.
// Frames DIR/{d,m}/NNN.webp: 1..I the push, I+1..I+L one seamless turn, played at a set speed (not tied to scroll).
// The push plays once per visit; reduced motion or Save-Data shows the still poster.
(function () {
  'use strict';
  var S = document.querySelector('.intro3d');
  if (!S) return;
  var cv = S.querySelector('canvas'), slot = S.querySelector('.intro-obj'), ctx = cv && cv.getContext('2d');
  var I = +S.dataset.intro, L = +S.dataset.loop, FPS = +S.dataset.fps || 24;
  var save = navigator.connection && navigator.connection.saveData;
  if (!ctx || save || matchMedia('(prefers-reduced-motion: reduce)').matches) { S.classList.add('settled', 'static'); return; }

  var dir = S.dataset.frames + (matchMedia('(max-width: 760px)').matches ? 'm/' : 'd/');
  var imgs = [];
  function get(n) {
    var im = imgs[n];
    if (!im) { im = imgs[n] = new Image(); im.decoding = 'async'; im.src = dir + ('00' + n).slice(-3) + '.webp'; }
    return im;
  }
  function ok(n) { var im = imgs[n]; return !!im && im.complete && im.naturalWidth > 0; }

  var push = true;
  try { push = !sessionStorage.getItem('nf-intro'); sessionStorage.setItem('nf-intro', '1'); } catch (e) {}
  for (var n = push ? 1 : I + 1; n <= I + L; n++) get(n);   // requested in playing order

  var big, small, dpr = 1, docked = false, phase = 'wait', clock = 0, last = 0, stall = 0, vis = true;
  var cur = 0, nxt = 0, mix = 0;

  function box(el) {
    var r = el.getBoundingClientRect(), s = S.getBoundingClientRect();
    return { x: r.left - s.left, y: r.top - s.top, s: r.width };
  }
  function fit(r) {
    var px = Math.min(1600, Math.round(r.s * dpr));
    if (cv.width !== px) cv.width = cv.height = px;
    cv.style.width = cv.style.height = r.s + 'px';
    cv.style.left = r.x + 'px';
    cv.style.top = r.y + 'px';
  }
  function aim() {
    cv.style.transform = 'translate(' + (small.x - big.x) + 'px,' + (small.y - big.y) + 'px) scale(' + small.s / big.s + ')';
  }
  function paint() {
    if (!ok(cur)) return;
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.drawImage(imgs[cur], 0, 0, cv.width, cv.height);
    if (mix > 0.02 && ok(nxt)) {          // cross-fade toward the next frame: smooth turning at any refresh rate
      ctx.globalAlpha = mix;
      ctx.drawImage(imgs[nxt], 0, 0, cv.width, cv.height);
      ctx.globalAlpha = 1;
    }
    S.classList.add('live');
  }
  function measure() {
    dpr = Math.min(window.devicePixelRatio || 1, 3);
    var w = S.clientWidth, h = Math.min(S.clientHeight, innerHeight - S.offsetTop), side = Math.min(h * 1.08, w * 0.98);
    big = { x: (w - side) / 2, y: (h - side) / 2, s: side };
    small = box(slot);
    if (docked) { fit(small); cv.style.transform = 'none'; }
    else { fit(big); if (phase !== 'wait' && phase !== 'push') aim(); }
    paint();
  }
  function dock() {
    if (docked) return;
    docked = true;
    cv.style.transition = 'none';
    cv.style.transform = 'none';
    fit(small);
    paint();
  }
  function settle(glide) {
    S.classList.add('settled');
    phase = 'loop';
    clock = 0;
    if (!glide) return dock();
    cv.addEventListener('transitionend', dock, { once: true });
    setTimeout(dock, 1700);               // in case transitionend never comes
    aim();
  }

  function tick(now) {
    requestAnimationFrame(tick);
    var dt = last ? Math.min(now - last, 100) : 0;
    last = now;
    if (!vis) return;
    if (phase === 'wait') {               // start the push once its first frames are in
      for (var i = 1; i <= Math.min(I, 12); i++) if (!ok(i)) break;
      if (i > Math.min(I, 12)) phase = 'push';
      else if ((stall += dt) > 2500) settle(false);
      return;
    }
    if (phase === 'push') {
      var g = Math.min(I, Math.floor(clock * FPS / 1000) + 1);
      if (ok(g)) { cur = g; mix = 0; paint(); clock += dt; stall = 0; }
      else if ((stall += dt) > 3000) return settle(false);   // frames too slow: skip to the turntable
      if (clock * FPS / 1000 >= I) settle(true);
      return;
    }
    var x = (clock * FPS / 1000) % L, a = Math.floor(x);
    cur = I + 1 + a; nxt = I + 1 + (a + 1) % L; mix = x - a;
    if (ok(cur)) { paint(); clock += dt; }   // a frame still loading pauses the turn instead of jumping
  }

  measure();
  if (!push) settle(false);
  addEventListener('resize', function () { requestAnimationFrame(measure); });
  if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { vis = e[0].isIntersecting; }).observe(S);
  requestAnimationFrame(tick);
})();
