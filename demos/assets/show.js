/* The "show": a pinned, scroll-scrubbed sequence of pre-rendered frames (Apple's product-page method).
   Markup: <section class="show" data-show="../assets/seq/NAME/" data-count="120">
             <div class="show-stage"><canvas aria-hidden="true"></canvas><img class="poster" …>
               <div class="beat top" data-beat="0,.16">…</div> … </div></section>
   Frames live in NAME/d/001.webp… (desktop) and NAME/m/001.webp… (phones); NAME/bounds.json holds each
   frame's object box, so the object glides and shrinks out of the way of whichever text is showing.
   With reduced motion or no JS the section stays a still poster with its text stacked (CSS default). */
(function () {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var wide = matchMedia("(min-width: 1000px)"); // side text sits beside the object (same query as apple.css)
  var shows = document.querySelectorAll(".show[data-show]");
  for (var s = 0; s < shows.length; s++) start(shows[s]);

  function store(k, v) { try { return v ? sessionStorage.setItem(k, v) : sessionStorage.getItem(k); } catch (e) { return null; } }
  function ss(x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }

  function start(sec) {
    var stage = sec.querySelector(".show-stage"),
      cv = sec.querySelector("canvas"),
      cx = cv.getContext("2d"),
      n = +sec.dataset.count,
      conn = navigator.connection,
      phone = innerWidth < 761,
      base = sec.dataset.show + (phone || (conn && conn.saveData) ? "m/" : "d/"),
      fit = +(sec.dataset.fit || 0.92), // desktop: image height as a share of the stage
      fitM = +(sec.dataset.fitM || 1), // phones: image width as a share of the stage
      lift = +(sec.dataset.lift || 0), // desktop: move the image down (+) or up (-), share of stage height
      liftM = +(sec.dataset.liftM || 0),
      imgs = new Array(n + 64), ok = new Uint8Array(n + 64), bounds = null, cut = null,
      framed = self !== top,
      intro = +(sec.dataset.intro || 0), // share of the frames that play by themselves when the page opens; scroll takes over after
      introN = Math.round(intro * (n - 1)), // last frame of that entrance
      introFps = +(sec.dataset.introFps || 0), // set: the entrance plays at this frame rate, evenly, so it hands over to the loop without a jolt
      seenKey = "nf-show:" + sec.dataset.show, // the entrance plays once a visit: back on this page, the object is already turning
      ia = intro && !framed && !store(seenKey) ? 0 : 1, playing = false, introLoaded = 0, // how far the entrance has played
      // data-panel: the object stays put on one side (computers: left, phones: top) and the text takes turns on the
      // other, each block held at least 2 s before scrolling brings the next
      panel = sec.hasAttribute("data-panel"), bi = 0, since = 0,
      // set-speed playback, so the object moves at its own pace however fast people scroll:
      // data-stops: scroll picks the nearest stop and the frames run to it at data-speed (show progress per second)
      // data-loop: after the entrance the frames after it turn forever, one turn in data-loop seconds; data-blend
      // extra frames at the end repeat the turn's first angles with the steam carrying on, to cross-fade each wrap
      stops = !framed && sec.dataset.stops ? sec.dataset.stops.split(",").map(Number) : null,
      speed = +(sec.dataset.speed || 0.16), pp = -1, vel = 0,
      loopSec = framed ? 0 : +(sec.dataset.loop || 0), blendN = loopSec ? +(sec.dataset.blend || 0) : 0,
      lq = -1, cycle = 0, last = 0, vis = true, all = n + blendN,
      beats = [].map.call(sec.querySelectorAll("[data-beat]"), function (el) {
        var r = el.dataset.beat.split(","), side = el.className.match(/\b(left|right)\b/);
        return { el: el, a: +r[0], b: +r[1], o: 0, side: side && side[1] };
      }),
      bg = getComputedStyle(stage).backgroundColor,
      rgb = bg.match(/[\d.]+/g) || [255, 255, 255],
      clear = "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + ",0)",
      target = 0, cur = -1, raf = 0, W = 0, H = 0, cover = 0, drop = 0;

    sec.classList.add("live");
    function url(i) { return base + String(i + 1).padStart(3, "0") + ".webp"; }
    fetch(sec.dataset.show + "bounds.json").then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { bounds = j; cut = j && cuts(j); cur = -1; kick(); }, function () {});

    // coarse-to-fine load order, so scrubbing works before every frame has arrived
    // a framed preview (the Nodefront homepage cards) never scrolls, so it only needs the first frame;
    // a real visit loads the rest once the page itself has loaded
    // with an entrance, its frames come first and in order (a framed preview only needs the frame it ends on)
    var order = framed ? [introN] : [0], seen = {}, next = 0, busy = 0, more = !framed && document.readyState === "complete";
    seen[order[0]] = 1;
    if (!framed) for (var e = 1; e <= introN; e++) { seen[e] = 1; order.push(e); }
    if (!framed && !more) addEventListener("load", function () { more = true; pump(); });
    for (var step = 32; step >= 1; step >>= 1)
      for (var i = 0; i < n; i += step) if (!seen[i]) { seen[i] = 1; order.push(i); }
    if (!seen[n - 1]) order.push(n - 1);
    for (var x = n; x < all; x++) order.push(x);
    function pump() {
      while (busy < 6 && next < order.length && (next === 0 || more || (!framed && next <= introN))) {
        var k = order[next++];
        if (imgs[k]) continue;
        busy++;
        get(k);
      }
    }
    function get(k) {
      var im = new Image();
      im.decoding = "async";
      im.onload = function () {
        ok[k] = 1; busy--;
        if (k <= introN && !framed && ++introLoaded > introN) play();
        if (Math.abs(k - pos() * (n - 1)) < 4 || cur < 0) kick();
        pump();
      };
      im.onerror = function () { busy--; pump(); };
      im.src = url(k);
      imgs[k] = im;
    }
    pump();

    function nearest(k) {
      if (ok[k]) return k;
      for (var d = 1; d < n; d++) {
        if (k - d >= 0 && ok[k - d]) return k - d;
        if (k + d < n && ok[k + d]) return k + d;
      }
      return -1;
    }

    // where each text block sits on the stage (offsets ignore the fade transform)
    function boxes() {
      for (var j = 0; j < beats.length; j++) {
        var b = beats[j], el = b.el, t = el.offsetTop, h = el.offsetHeight;
        if (b.side && wide.matches) { t -= h / 2; b.kind = b.side; } // CSS centres side text with translate: 0 -50%
        else b.kind = t + h / 2 < H / 2 ? "top" : "bottom";
        b.box = [t, t + h, el.offsetLeft, el.offsetLeft + el.offsetWidth];
      }
    }

    function size() {
      var w = stage.clientWidth, h = stage.clientHeight;
      // phone URL bars resize the viewport while scrolling: ignore small height changes
      if (w === W && Math.abs(h - H) < 90) return;
      W = w; H = h;
      // what hides the stage's bottom edge: the phone action bar always; on the first screen, also the part of
      // the stage still below the fold until the page scrolls (the demo banner pushes it down)
      var bar = document.querySelector(".sticky"), t0 = sec.getBoundingClientRect().top + scrollY;
      cover = bar && bar.offsetHeight ? Math.max(0, innerHeight - bar.getBoundingClientRect().top) : 0;
      sec.style.setProperty("--cover", cover + "px");
      drop = t0 < innerHeight && W >= 761 ? Math.max(0, t0 + H - innerHeight) : 0; // phones: the object may start low and rise into view
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cx.setTransform(dpr, 0, 0, dpr, 0, 0);
      boxes();
      cur = -1; kick();
    }

    // per frame and side (top, bottom, left, right): 1 where the frame edge cuts the object (a close-up), eased over nearby frames
    function cuts(b) {
      var raw = b.map(function (o) {
        return [o[0], 1 - o[1], o[2], 1 - o[3]].map(function (m) { return Math.max(0, Math.min(1, (0.012 - m) / 0.012)); });
      });
      return raw.map(function (_, k) {
        return [0, 1, 2, 3].map(function (j) {
          var s = 0, c = 0;
          for (var d = -3; d <= 3; d++) if (raw[k + d]) { s += raw[k + d][j]; c++; }
          return s / c;
        });
      });
    }

    // g: how much of a close-up this frame is (cut on two or more sides); close-ups grow to fill the stage
    function rect(im, g) {
      var r = im.naturalWidth / im.naturalHeight, w, h, y;
      if (panel) { // left half of a computer screen, top 30% of a phone; never moves
        var aw = W >= 761 ? W * 0.5 : W, ah = W >= 761 ? H : H * 0.3;
        h = W >= 761 ? H * fit : W * fitM / r; w = h * r;
        if (w > aw) { w = aw; h = w / r; }
        if (h > ah) { h = ah; w = h * r; }
        return [(aw - w) / 2 + (W >= 761 ? W * 0.02 : 0), (ah - h) / 2 + (W >= 761 ? lift * H : liftM * H), w, h];
      }
      if (W >= 761) {
        h = H * Math.max(fit, fit + (1 - fit) * g); w = h * r;
        if (w > W) { w = W; h = w / r; }
        y = (H - h) / 2 + lift * H * (1 - g);
      } else {
        w = W * Math.max(fitM, fitM + (1 - fitM) * g); h = w / r;
        if (h > H) { h = H; w = h * r; }
        y = (H - h) / 2 + liftM * H;
      }
      return [(W - w) / 2, y, w, h];
    }

    // move (and if needed shrink) the image so the object in this frame (box o) clears one text block
    function clearOf(r, o, b) {
      var bx = b.box, nav = 16, m = 16, g = b.kind === "left" || b.kind === "right" ? 48 : 8, s = 1, span, room,
        low = H - m - cover - (b.a <= 0 ? drop : 0); // lowest the object may reach under top text
      if (b.kind === "top" || b.kind === "bottom") {
        span = (o[1] - o[0]) * r[3];
        room = b.kind === "top" ? low - bx[1] - g : bx[0] - g - nav;
      } else {
        span = (o[3] - o[2]) * r[2];
        room = b.kind === "left" ? W - m - bx[3] - g : bx[2] - g - m;
      }
      if (span > room) s = Math.max(0.45, room / span);
      var w = r[2] * s, h = r[3] * s, x = r[0] + (r[2] - w) / 2, y = r[1] + (r[3] - h) / 2;
      if (b.kind === "top") y = Math.max(Math.min(y, low - o[1] * h), bx[1] + g - o[0] * h);
      else if (b.kind === "bottom") y = Math.min(y, bx[0] - g - o[1] * h);
      else if (b.kind === "left") x = Math.max(x, bx[3] + g - o[2] * w);
      else x = Math.min(x, bx[2] - g - o[3] * w);
      return [x, y, w, h];
    }
    function place(r, k) {
      var o = bounds && bounds[k];
      if (!o) return r;
      for (var j = 0; j < beats.length; j++) {
        var b = beats[j];
        if (b.o < 0.002 || !b.box) continue;
        var q = clearOf(r, o, b);
        for (var c = 0; c < 4; c++) r[c] += (q[c] - r[c]) * b.o;
      }
      return r;
    }

    function feather(x, y, w, h, q) {
      var f = Math.min(w, h) * (W < 761 ? 0.035 : 0.06), wide = Math.min(w, h) * 0.2, g; // softer edge on computers, where close-ups get shrunk beside text; phones keep more of the object
      // a side where the frame cuts the object dissolves into the page, unless that side already sits at the stage edge
      function e(j, room) { return q ? f + (wide - f) * q[j] * Math.max(0, Math.min(1, room / wide)) : f; }
      var ft = e(0, y), fb = e(1, H - y - h), fl = e(2, x), fr = e(3, W - x - w);
      g = cx.createLinearGradient(x, 0, x + fl, 0); g.addColorStop(0, bg); g.addColorStop(1, clear); cx.fillStyle = g; cx.fillRect(x - 1, y, fl + 1, h);
      g = cx.createLinearGradient(x + w, 0, x + w - fr, 0); g.addColorStop(0, bg); g.addColorStop(1, clear); cx.fillStyle = g; cx.fillRect(x + w - fr, y, fr + 1, h);
      g = cx.createLinearGradient(0, y, 0, y + ft); g.addColorStop(0, bg); g.addColorStop(1, clear); cx.fillStyle = g; cx.fillRect(x, y - 1, w, ft + 1);
      g = cx.createLinearGradient(0, y + h, 0, y + h - fb); g.addColorStop(0, bg); g.addColorStop(1, clear); cx.fillStyle = g; cx.fillRect(x, y + h - fb, w, fb + 1);
    }

    // the entrance: plays once (about 2 s) when its frames are in, or after 3 s with what has arrived
    function play() {
      if (ia >= 1 || playing) return;
      playing = true;
      var t0 = performance.now();
      requestAnimationFrame(function step(now) {
        var x = Math.min(1, (now - t0) / (introFps ? (introN + 1) * 1000 / introFps : 2200));
        ia = introFps ? x : x < 0.5 ? 2 * x * x : 1 - Math.pow(2 - 2 * x, 2) / 2;
        text(Math.max(cur, 0)); kick();
        if (x < 1) requestAnimationFrame(step); else store(seenKey, 1);
      });
    }
    if (ia < 1) setTimeout(play, 3000);
    function pos() { return ia * (intro + (1 - intro) * Math.max(cur, 0)); }

    function draw(now) {
      raf = 0;
      var prev = cur;
      cur = cur < 0 ? target : cur + (target - cur) * 0.22;
      if (Math.abs(target - cur) < 0.0004) cur = target; else kick();
      if (prev !== cur || panel) text(cur);
      var dt = last && now ? Math.min(0.1, (now - last) / 1000) : 0, f, mix = 0, mixI = -1;
      last = now || 0;
      if (stops) {
        var goal = stops[0];
        for (var s = 1; s < stops.length; s++) if (cur >= (stops[s - 1] + stops[s]) / 2) goal = stops[s];
        if (pp < 0) pp = goal;
        var d = goal - pp, want = (d < 0 ? -1 : 1) * Math.min(speed, Math.sqrt(2 * speed * 2.5 * Math.abs(d)));
        vel += (want - vel) * Math.min(1, dt * 5);
        pp += vel * dt;
        if ((goal - pp) * d <= 0 || Math.abs(goal - pp) < 0.0004) { pp = goal; vel = 0; } else kick();
        f = pp * (n - 1);
      } else if (loopSec && ia >= 1) {
        var L = n - 1 - introN;
        if (vis) { lq += dt * L / loopSec; kick(); }
        if (lq >= L) { lq -= L; cycle++; }
        f = introN + 1 + lq;
        if (cycle && lq < blendN) { mixI = Math.floor(lq); mix = lq / blendN; f = n + mixI; } // steam cross-fade
      } else f = loopSec ? ia * introN : pos() * (n - 1);
      var i0 = Math.floor(f), t = mixI < 0 ? f - i0 : 0, i1 = Math.min(n - 1, i0 + 1);
      if (mixI >= 0 && !ok[i0]) { i0 = introN + 1 + mixI; mixI = -1; } // blend frames not in yet: plain turn
      var a = nearest(i0);
      if (a < 0) return;
      var q = cut && cut[a], g = q ? q.slice().sort(function (u, v) { return v - u; })[1] : 0;
      var r = panel ? rect(imgs[a], 0) : place(rect(imgs[a], g), a);
      cx.fillStyle = bg; cx.fillRect(0, 0, W, H);
      cx.drawImage(imgs[a], r[0], r[1], r[2], r[3]);
      if (mixI >= 0 && ok[introN + 1 + mixI]) i1 = introN + 1 + mixI, t = mix;
      if (a === i0 && t > 0.02 && ok[i1]) { cx.globalAlpha = t; cx.drawImage(imgs[i1], r[0], r[1], r[2], r[3]); cx.globalAlpha = 1; }
      feather(r[0], r[1], r[2], r[3], q);
    }

    function text(p) {
      if (panel) {
        var ti = 0, now = performance.now();
        for (var k = 1; k < beats.length; k++) if (p >= beats[k].a) ti = k;
        // forward only, one block at a time; scrolling back up never replays them, only the very top brings the first back
        if (ti > bi && now - since >= 2000) { bi++; since = now; } else if (ti === 0 && bi > 0) { bi = 0; since = now; }
        if (ia < 0.85) since = now; // the first block's 2 s start once it shows
        for (var m = 0; m < beats.length; m++) beats[m].el.classList.toggle("on", m === bi && ia >= 0.85);
        return;
      }
      for (var j = 0; j < beats.length; j++) {
        var b = beats[j], fin = b.a <= 0 ? ss((ia - 0.7) / 0.3) : ss((p - b.a) / 0.05), fout = b.b >= 1 ? 1 : ss((b.b - p) / 0.05); // opening text waits for the entrance
        b.o = Math.min(fin, fout);
        b.el.style.opacity = b.o.toFixed(3);
        b.el.style.transform = "translateY(" + ((1 - fin) * 34 - (1 - fout) * 34).toFixed(1) + "px)";
        b.el.classList.toggle("on", b.o > 0.6);
      }
    }

    function kick() { if (!raf) raf = requestAnimationFrame(draw); }
    function measure() {
      var total = sec.offsetHeight - stage.offsetHeight, pin = parseFloat(getComputedStyle(stage).top) || 0, // stage pins under the nav
        rc = sec.getBoundingClientRect(), p = total > 0 ? (pin - rc.top) / total : 0;
      vis = rc.top < innerHeight && rc.bottom > 0;
      target = p < 0 ? 0 : p > 1 ? 1 : p;
      kick();
    }
    addEventListener("scroll", measure, { passive: true });
    addEventListener("resize", function () { size(); measure(); });
    if (document.fonts) document.fonts.ready.then(function () { boxes(); cur = -1; kick(); });
    size(); measure(); text(target);
  }
})();
