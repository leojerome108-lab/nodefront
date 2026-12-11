/* Tiny chart kit for the Nodefront demo dashboards (no libraries).
   Everything drawn here is made-up sample data for example businesses.
   Charts redraw on resize; every chart card has a "Table" toggle so no value is hover-only. */
const Dash = (() => {
  const NS = "http://www.w3.org/2000/svg";
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

  // Seeded random numbers, so the sample data is the same on every visit.
  function rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const money = (v, d = 0) => (v < 0 ? "-$" : "$") + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const num = v => Math.round(v).toLocaleString("en-US");
  const pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
  const compact = v => Math.abs(v) >= 10000 ? (v / 1000).toFixed(Math.abs(v) >= 100000 ? 0 : 1).replace(/\.0$/, "") + "K" : num(v);

  function h(tag, attrs = {}, parent, text) {
    const e = document.createElement(tag);
    for (const k in attrs) attrs[k] != null && e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function s(tag, attrs = {}, parent, text) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) attrs[k] != null && e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  const roundTop = (x, y, w, hh, r) => { r = Math.max(0, Math.min(r, hh, w / 2)); return `M${x},${y + hh}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + hh}Z`; };
  function nice(max, count = 4) {
    if (max <= 0) return { step: 1, top: count };
    const raw = max / count, p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    const step = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
    return { step, top: Math.ceil(max / step) * step };
  }

  // ---------- tooltip ----------
  let tip;
  function tipShow(title, rows, x, y) {
    if (!tip) { tip = h("div", { id: "tip", role: "presentation" }, document.body); }
    tip.replaceChildren();
    if (title) h("div", { class: "tt" }, tip, title);
    rows.forEach(r => {
      const row = h("div", { class: "r" }, tip), lab = h("span", {}, row);
      if (r.color) { const i = h("i", {}, lab); i.style.background = r.color; }
      lab.append(r.label || "");
      h("b", {}, row, r.value);
    });
    tip.classList.add("on");
    const w = tip.offsetWidth, hh = tip.offsetHeight;
    let left = x + 14, top = y - hh - 12;
    if (left + w > innerWidth - 8) left = x - w - 14;
    if (left < 8) left = 8;
    if (top < 8) top = y + 18;
    tip.style.left = left + "px"; tip.style.top = top + "px";
  }
  const tipHide = () => tip && tip.classList.remove("on");
  addEventListener("scroll", tipHide, { passive: true });
  function bindTip(node, getContent) {
    node.addEventListener("pointermove", e => { const c = getContent(e); tipShow(c.title, c.rows, e.clientX, e.clientY); });
    node.addEventListener("pointerleave", tipHide);
    node.addEventListener("focus", () => { const r = node.getBoundingClientRect(), c = getContent(null); tipShow(c.title, c.rows, r.left + r.width / 2, r.top); });
    node.addEventListener("blur", tipHide);
  }

  // ---------- card with chart/table toggle + redraw on resize ----------
  const cards = [];
  function card(host, { title, sub, cls = "span6", draw, table, legend }) {
    const c = h("section", { class: "card " + cls }, host);
    const head = h("div", { class: "card-h" }, c), t = h("div", {}, head);
    h("h2", {}, t, title);
    const subEl = sub ? h("p", {}, t, sub) : null;
    const body = h("div", { class: "chart" }, c), tbl = h("div", { class: "twrap", hidden: "" }, c), leg = h("div", { class: "legend" }, c);
    let btn;
    const api = { el: c, body, setSub: v => subEl && (subEl.textContent = v), draw, table, legend, redraw() {
      body.replaceChildren(); leg.replaceChildren();
      api.draw(body, api);
      if (api.legend) api.legend.forEach(l => { const sp = h("span", {}, leg), i = h("i", { class: l.line ? "ln" : "" }, sp); i.style.background = l.color; sp.append(l.label); });
      if (btn && btn.getAttribute("aria-pressed") === "true") renderTable();
    } };
    function renderTable() {
      tbl.replaceChildren(); const d = api.table(); const tb = h("table", { class: "data" }, tbl);
      const tr = h("tr", {}, h("thead", {}, tb)); d.head.forEach((x, i) => h("th", { class: i ? "n" : "", scope: "col" }, tr, x));
      const bodyT = h("tbody", {}, tb); d.rows.forEach(r => { const row = h("tr", {}, bodyT); r.forEach((x, i) => h("td", { class: i ? "n" : "" }, row, x)); });
    }
    if (table) {
      btn = h("button", { class: "tview", type: "button", "aria-pressed": "false" }, head, "Table");
      btn.addEventListener("click", () => {
        const on = btn.getAttribute("aria-pressed") !== "true"; btn.setAttribute("aria-pressed", on);
        body.hidden = on; leg.hidden = on; tbl.hidden = !on; if (on) renderTable();
      });
    }
    for (let i = cards.length - 1; i >= 0; i--) if (!cards[i].el.isConnected) cards.splice(i, 1);
    cards.push(api); requestAnimationFrame(() => api.redraw());
    return api;
  }
  let rt, lastW = innerWidth;
  addEventListener("resize", () => { if (innerWidth === lastW) return; lastW = innerWidth; clearTimeout(rt); rt = setTimeout(() => cards.forEach(c => c.el.isConnected && !c.body.hidden && c.redraw()), 120); });
  const redrawAll = () => cards.forEach(c => c.el.isConnected && c.redraw());

  // ---------- column chart (stacked when >1 series) ----------
  function columns(host, { labels, series, height = 220, fmt = num, total = true }) {
    const W = Math.max(260, host.clientWidth), H = height, m = { l: 44, r: 6, t: 12, b: 26 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b, n = labels.length;
    const sums = labels.map((_, i) => series.reduce((a, sr) => a + sr.values[i], 0));
    const { step, top } = nice(Math.max(...sums));
    const svg = s("svg", { width: W, height: H, role: "img", "aria-label": series.map(x => x.name).join(" and ") + " by " + labels[0] + " to " + labels[n - 1] }, host);
    const y = v => m.t + ph - (v / top) * ph;
    for (let v = 0; v <= top + 1e-9; v += step) {
      s("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v === 0 ? css("--axis") : css("--grid"), "shape-rendering": "crispEdges" }, svg);
      s("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, svg, fmt === num ? compact(v) : fmt(v));
    }
    const band = pw / n, bw = Math.min(24, band * 0.72);
    const every = Math.max(1, Math.ceil(n * 46 / pw));
    labels.forEach((lab, i) => {
      const cx = m.l + band * i + band / 2;
      let base = 0;
      series.forEach((sr, si) => {
        const v = sr.values[i]; if (v <= 0) return;
        const y0 = y(base), y1 = y(base + v); base += v;
        const isTop = si === series.length - 1 || series.slice(si + 1).every(z => z.values[i] <= 0);
        const gap = base - v > 0 ? 2 : 0, hh = Math.max(0, y0 - y1 - gap);
        s("path", { d: isTop ? roundTop(cx - bw / 2, y1, bw, hh, 4) : `M${cx - bw / 2},${y1}h${bw}v${hh}h${-bw}Z`, fill: sr.color }, svg);
      });
      if (i % every === 0) s("text", { x: cx, y: H - 8, "text-anchor": "middle" }, svg, lab);
      const hit = s("rect", { x: m.l + band * i, y: m.t, width: band, height: ph, fill: "transparent", tabindex: i === 0 ? 0 : -1, role: "graphics-symbol", "aria-label": lab + ": " + series.map(sr => sr.name + " " + fmt(sr.values[i])).join(", ") }, svg);
      hit.addEventListener("pointerenter", () => hit.setAttribute("fill", "rgba(0,0,0,.04)"));
      hit.addEventListener("pointerleave", () => hit.setAttribute("fill", "transparent"));
      hit.addEventListener("keydown", e => { const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0; if (!d) return; e.preventDefault(); const hits = svg.querySelectorAll("rect[role]"); const nx = hits[i + d]; if (nx) { hit.tabIndex = -1; nx.tabIndex = 0; nx.focus(); } });
      bindTip(hit, () => ({ title: lab, rows: [...series.map(sr => ({ label: sr.name, value: fmt(sr.values[i]), color: sr.color })), ...(total && series.length > 1 ? [{ label: "Total", value: fmt(sums[i]) }] : [])] }));
    });
    return svg;
  }

  // ---------- line chart with crosshair ----------
  function line(host, { labels, series, height = 220, fmt = num, area = true }) {
    const W = Math.max(260, host.clientWidth), H = height, m = { l: 48, r: 56, t: 14, b: 26 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b, n = labels.length;
    const { step, top } = nice(Math.max(...series.flatMap(x => x.values)));
    const svg = s("svg", { width: W, height: H, role: "img", "aria-label": series.map(x => x.name).join(" and ") + " over time" }, host);
    const x = i => m.l + (n === 1 ? pw / 2 : (i / (n - 1)) * pw), y = v => m.t + ph - (v / top) * ph;
    for (let v = 0; v <= top + 1e-9; v += step) {
      s("line", { x1: m.l, x2: m.l + pw, y1: y(v), y2: y(v), stroke: v === 0 ? css("--axis") : css("--grid"), "shape-rendering": "crispEdges" }, svg);
      s("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, svg, fmt(v));
    }
    const every = Math.max(1, Math.ceil(n * 52 / pw));
    labels.forEach((l, i) => { if (i % every === 0) s("text", { x: x(i), y: H - 8, "text-anchor": "middle" }, svg, l); });
    series.forEach((sr, si) => {
      const pts = sr.values.map((v, i) => `${x(i)},${y(v)}`).join(" ");
      if (area && si === 0) s("polygon", { points: `${x(0)},${y(0)} ${pts} ${x(n - 1)},${y(0)}`, fill: sr.color, "fill-opacity": .1 }, svg);
      s("polyline", { points: pts, fill: "none", stroke: sr.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
      const lv = sr.values[n - 1];
      s("circle", { cx: x(n - 1), cy: y(lv), r: 4, fill: sr.color, stroke: css("--surface") || "#fff", "stroke-width": 2 }, svg);
      s("text", { x: x(n - 1) + 8, y: y(lv) + 4, class: "lbl" }, svg, fmt(lv));
    });
    const cross = s("line", { y1: m.t, y2: m.t + ph, stroke: css("--axis"), visibility: "hidden" }, svg);
    const dots = series.map(sr => s("circle", { r: 4, fill: sr.color, stroke: "#fff", "stroke-width": 2, visibility: "hidden" }, svg));
    const ov = s("rect", { x: m.l, y: m.t, width: pw, height: ph, fill: "transparent", tabindex: 0, role: "img", "aria-label": series.map(x => x.name).join(" and ") + ". Use left and right arrows to read values" }, svg);
    let idx = n - 1;
    const show = (i, cx, cy) => {
      idx = Math.max(0, Math.min(n - 1, i));
      cross.setAttribute("x1", x(idx)); cross.setAttribute("x2", x(idx)); cross.setAttribute("visibility", "visible");
      dots.forEach((d, k) => { d.setAttribute("cx", x(idx)); d.setAttribute("cy", y(series[k].values[idx])); d.setAttribute("visibility", "visible"); });
      const r = svg.getBoundingClientRect();
      tipShow(labels[idx], series.map(sr => ({ label: sr.name, value: fmt(sr.values[idx]), color: sr.color })), cx ?? r.left + x(idx), cy ?? r.top + y(series[0].values[idx]));
    };
    const hide = () => { cross.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); tipHide(); };
    ov.addEventListener("pointermove", e => { const r = svg.getBoundingClientRect(); show(Math.round(((e.clientX - r.left - m.l) / pw) * (n - 1)), e.clientX, e.clientY); });
    ov.addEventListener("pointerleave", hide); ov.addEventListener("blur", hide);
    ov.addEventListener("focus", () => show(idx));
    ov.addEventListener("keydown", e => { const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0; if (d) { e.preventDefault(); show(idx + d); } });
    return svg;
  }

  // ---------- small sparkline ----------
  function spark(host, values, color) {
    const W = 200, H = 34, n = values.length, mx = Math.max(...values), mn = Math.min(...values);
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", "aria-hidden": "true" }, host);
    const x = i => 4 + (i / (n - 1)) * (W - 8), y = v => 4 + (H - 8) * (1 - (v - mn) / ((mx - mn) || 1));
    s("polyline", { points: values.map((v, i) => `${x(i)},${y(v)}`).join(" "), fill: "none", stroke: "#b9bdc4", "stroke-width": 2, "vector-effect": "non-scaling-stroke", "stroke-linejoin": "round" }, svg);
    s("line", { x1: x(n - 2), y1: y(values[n - 2]), x2: x(n - 1), y2: y(values[n - 1]), stroke: color, "stroke-width": 2.5, "vector-effect": "non-scaling-stroke", "stroke-linecap": "round" }, svg);
    return svg;
  }

  // ---------- stat tile ----------
  function stat(host, { label, value, delta, goodWhenUp = true, vs = "vs previous period", trend, color, cls = "span3", hero = false }) {
    const c = h("section", { class: "card stat " + cls }, host);
    h("div", { class: "label" }, c, label);
    h("div", { class: "value" + (hero ? " hero" : "") }, c, value);
    if (delta != null) {
      const dir = Math.abs(delta) < 0.005 ? "flat" : (delta > 0) === goodWhenUp ? "up" : "down";
      const d = h("div", { class: "delta " + dir }, c);
      d.textContent = (dir === "flat" ? "■ " : delta > 0 ? "▲ +" : "▼ ") + (dir === "flat" && delta > 0 ? "+" : "") + pct(delta, 1) + " ";
      h("span", { class: "vs" }, d, vs);
      h("span", { class: "sr" }, d, dir === "up" ? "(good)" : dir === "down" ? "(needs attention)" : "(no change)");
    }
    if (trend) spark(c, trend, color || css("--accent"));
    return c;
  }

  // ---------- horizontal bars (HTML, single series) ----------
  function hbars(host, { items, color, fmt = num, sort = true }) {
    const list = sort ? [...items].sort((a, b) => b.value - a.value) : items, mx = Math.max(...list.map(i => i.value)) || 1;
    const g = h("div", { class: "hb" }, host);
    list.forEach(it => {
      const row = h("div", { class: "row" }, g);
      h("div", {}, row, it.label);
      const t = h("div", { class: "t" }, row), b = h("div", { class: "b" }, t);
      b.style.width = Math.max(0.5, (it.value / mx) * 100) + "%"; b.style.background = it.color || color;
      h("div", { class: "v" }, row, fmt(it.value));
      if (it.note) { t.tabIndex = 0; t.setAttribute("role", "img"); t.setAttribute("aria-label", it.label + ": " + fmt(it.value) + ", " + it.note); bindTip(t, () => ({ title: it.label, rows: [{ label: it.note, value: fmt(it.value) }] })); }
    });
    return g;
  }

  // ---------- heatmap (sequential, one hue) ----------
  // heatmap ramp: from near-white to the page's first series colour (its accent), ending a little darker
  const RAMP = (() => {
    const c = (css("--s1") || "#0066cc").replace("#", ""), v = [0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16));
    return [0.07, 0.18, 0.32, 0.48, 0.64, 0.82, 1, 1.35].map(k => "#" + v.map(x => Math.round(k <= 1 ? 255 + (x - 255) * k : x / k).toString(16).padStart(2, "0")).join(""));
  })();
  function heat(host, { rows, cols, values, fmt = num, unit = "" }) {
    const mx = Math.max(...values.flat()) || 1;
    const g = h("div", { class: "heat", role: "img", "aria-label": "Heatmap; use the Table button for every value" }, host);
    g.style.gridTemplateColumns = `auto repeat(${cols.length},1fr)`;
    h("div", {}, g);
    const step = host.clientWidth < 420 ? 2 : 1;
    cols.forEach((c, i) => h("div", { class: "cl" }, g, i % step ? "" : c));
    rows.forEach((r, ri) => {
      h("div", { class: "rl" }, g, r);
      cols.forEach((c, ci) => {
        const v = values[ri][ci], k = v <= 0 ? 0 : 1 + Math.min(RAMP.length - 2, Math.floor((v / mx) * (RAMP.length - 1)));
        const cell = h("div", { class: "c" }, g); cell.style.background = RAMP[k];
        bindTip(cell, () => ({ title: r + " · " + c, rows: [{ label: unit, value: fmt(v) }] }));
      });
    });
    const ramp = h("div", { class: "ramp" }, host); h("span", {}, ramp, "Fewer");
    const i = h("i", {}, ramp); i.style.background = `linear-gradient(90deg,${RAMP.join(",")})`; h("span", {}, ramp, "More");
    return g;
  }

  // ---------- segmented bar (one whole, split into parts) ----------
  // relative luminance; fills lighter than ~0.18 get near-black labels for contrast
  function lum(hex) { const c = hex.replace("#", "").match(/../g).map(x => { const v = parseInt(x, 16) / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
  function segbar(host, { parts, fmt = num, darkText = [] }) {
    const total = parts.reduce((a, p) => a + p.value, 0) || 1;
    const bar = h("div", { class: "segbar", role: "img", "aria-label": parts.map(p => `${p.label} ${fmt(p.value)} (${pct(p.value / total)})`).join(", ") }, host);
    const W = host.clientWidth || 300;
    parts.forEach(p => {
      if (p.value <= 0) return;
      const d = h("div", { class: darkText.includes(p.color) || lum(p.color) > 0.18 ? "dark" : "" }, bar);
      d.style.flex = String(p.value); d.style.background = p.color;
      const share = p.value / total;
      if (share * W > 44) d.textContent = pct(share);
      bindTip(d, () => ({ title: p.label, rows: [{ label: pct(share), value: fmt(p.value) }] }));
    });
    return bar;
  }

  function toast(msg) {
    let t = document.querySelector(".toast"); if (!t) t = h("div", { class: "toast", role: "status" }, document.body);
    t.textContent = msg; t.classList.add("on"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("on"), 2600);
  }

  // segmented-control helper: buttons with aria-pressed; calls cb(value)
  function segmented(group, cb) {
    group.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; group.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); cb(b.dataset.v); });
  }
  // tabs helper
  function tabs(list) {
    const btns = [...list.querySelectorAll("[role=tab]")];
    const sel = b => { btns.forEach(x => { const on = x === b; x.setAttribute("aria-selected", on); x.tabIndex = on ? 0 : -1; document.getElementById(x.getAttribute("aria-controls")).hidden = !on; }); redrawAll(); };
    btns.forEach((b, i) => { b.addEventListener("click", () => sel(b)); b.addEventListener("keydown", e => { const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0; if (d) { const nb = btns[(i + d + btns.length) % btns.length]; sel(nb); nb.focus(); } }); });
  }

  return { rng, money, num, pct, compact, h, s, card, columns, line, spark, stat, hbars, heat, segbar, toast, segmented, tabs, tipShow, tipHide, bindTip, redrawAll, css };
})();
