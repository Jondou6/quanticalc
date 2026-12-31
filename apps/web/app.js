// QuantiCalc on the web (and inside the iPhone, iPad and Android apps).
// The calculators are QuantiSheet's own Python - the shared quanticalc
// package - run in this browser by Pyodide: the desktop's Calculators
// dialog, headless (quanticalc/ui/webcalc.py), so every number and every
// word matches QuantiSheet. This page only draws the card home and the
// open calculator's rows, and sends each change back. Nothing is uploaded.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  // In the iPhone and iPad app the page is the app's screen, not a web
  // page: it never zooms, so a field's keyboard can't leave it enlarged
  // and shifted sideways (the Concrete Length field did in 0.3.0/0.3.1)
  try {
    if (window.Capacitor && window.Capacitor.getPlatform() === "ios") {
      const vp = document.querySelector('meta[name="viewport"]');
      if (vp) vp.setAttribute("content", "width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover");
    }
  } catch (e) { /* the web build keeps pinch zoom */ }
  const BASE = new URL(".", document.baseURI);
  let py = null, busy = Promise.resolve(), state = null, listOpen = false;

  function say(t) { $("say").textContent = t; }
  function fail(e) {
    const m = String((e && e.message) || e).split("\n").filter(Boolean);
    // a Python error: its last line is the message a person can act on
    $("err").textContent = m[m.length - 1] || "Something went wrong.";
    $("err").hidden = false;
  }

  // the forms' answers are QuantiSheet's own little HTML (bold, tables,
  // line breaks); anything else is dropped
  const OK = new Set(["B", "I", "BR", "SMALL", "SPAN", "TABLE", "TBODY", "TR",
    "TD", "TH", "SUP", "SUB", "U", "P", "DIV", "UL", "OL", "LI", "FONT"]);
  // a calculator's own drawing (Stairs): only drawing elements and their
  // geometry and paint attributes are kept
  const SVG_OK = new Set(["svg", "g", "path", "line", "rect", "polyline", "polygon", "circle", "text"]);
  const SVG_ATTR = /^(viewBox|width|height|x|y|x1|y1|x2|y2|cx|cy|r|d|points|fill|fill-opacity|stroke|stroke-width|stroke-dasharray|font-size|font-family|font-weight|text-anchor|role|aria-label|xmlns)$/;
  // the view picked on a drawing with several (Side / Plan / 3D), kept
  // while you change the numbers
  let drawView = "";
  function drawSvg(svg) {
    const box = $("drawing");
    box.textContent = "";
    box.hidden = !svg;
    $("calc").classList.toggle("hasdraw", !!svg);
    if (!svg) return;
    for (const part of svg.split("</svg>").filter((p) => p.trim())) {
      const doc = new DOMParser().parseFromString(part + "</svg>", "image/svg+xml");
      const root = doc.documentElement;
      if (!root || root.nodeName !== "svg") continue;
      const walk = (n) => {
        for (const c of [...n.children]) {
          if (!SVG_OK.has(c.nodeName)) { c.remove(); continue; }
          for (const a of [...c.attributes]) if (!SVG_ATTR.test(a.name) || /url|javascript/i.test(a.value)) c.removeAttribute(a.name);
          walk(c);
        }
      };
      for (const a of [...root.attributes]) if (!SVG_ATTR.test(a.name)) root.removeAttribute(a.name);
      walk(root);
      box.appendChild(document.importNode(root, true));
    }
    const views = [...box.querySelectorAll("svg")];
    if (views.length < 2) return;
    const name = (v) => (v.getAttribute("aria-label") || "").replace(/ view$/i, "");
    if (!views.some((v) => name(v) === drawView)) drawView = name(views[0]);
    const bar = document.createElement("div");
    bar.className = "views";
    bar.setAttribute("role", "tablist");
    const show = () => {
      views.forEach((v) => v.classList.toggle("off", name(v) !== drawView));
      [...bar.children].forEach((b) => {
        b.classList.toggle("on", b.textContent === drawView);
        b.setAttribute("aria-selected", b.textContent === drawView);
      });
    };
    for (const v of views) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.textContent = name(v);
      b.addEventListener("click", () => { drawView = name(v); show(); });
      bar.appendChild(b);
    }
    box.prepend(bar);
    show();
  }

  function safeHtml(html) {
    const doc = new DOMParser().parseFromString("<div>" + (html || "") + "</div>", "text/html");
    const walk = (n) => {
      for (const c of [...n.childNodes]) {
        if (c.nodeType === 1) {
          if (!OK.has(c.tagName)) { c.replaceWith(...c.childNodes); walk(n); return; }
          for (const a of [...c.attributes]) {
            const keep = a.name === "align" || a.name === "colspan" ||
              (a.name === "style" && !/url|expression|@import/i.test(a.value));
            if (!keep) c.removeAttribute(a.name);
          }
          walk(c);
        } else if (c.nodeType !== 3) c.remove();
      }
    };
    walk(doc.body.firstChild);
    return doc.body.firstChild.innerHTML;
  }

  // the card home comes ready-made in the page (build_web.py), so it shows
  // at once; a card tapped before Python is ready opens when it is
  let ready = null;
  const pyReady = new Promise((ok) => { ready = ok; });
  busy = pyReady;
  function homeFirst() {
    try {
      const h = JSON.parse($("qchome").textContent);
      if (!h || !h.cards) return false;
      let units = "imperial";
      try { units = localStorage.getItem("qcUnits") || "imperial"; } catch (e) { /* private mode */ }
      draw({ page: "home", cards: h.cards, tabs: h.tabs, units });
      $("loading").hidden = true;
      return true;
    } catch (e) { return false; }
  }
  async function start() {
    say("Loading the calculators…");
    const shown = homeFirst();
    const s = document.createElement("script");
    s.src = new URL("pyodide/pyodide.js", BASE).href;
    await new Promise((ok, no) => { s.onload = ok; s.onerror = () => no(new Error("Couldn't load the calculators - check your connection and reload.")); document.head.appendChild(s); });
    py = await window.loadPyodide({ indexURL: new URL("pyodide/", BASE).href });
    const zip = await (await fetch(new URL("py/quanticalc.zip?v=" + VERSION, BASE).href)).arrayBuffer();
    py.FS.mkdirTree("/qc");
    py.unpackArchive(zip, "zip", { extractDir: "/qc" });
    py.runPython([
      "import sys, json",
      "sys.path.insert(0, '/qc')",
      "from quanticalc.ui import webcalc",
      "from quanticalc.engine import calcunits",
      "def qc_call(name, args):",
      "    return json.dumps(getattr(webcalc, name)(**json.loads(args)), default=str)",
    ].join("\n"));
    let units = null;
    try { units = localStorage.getItem("qcUnits"); } catch (e) { /* private mode */ }
    const st = JSON.parse(py.globals.get("qc_call")("open", JSON.stringify({ units: units || null })));
    if (!shown || !waiting) draw(st);
    $("loading").hidden = true;
    ready();
    // the Windows app's start-up check waits for this (apps/windows)
    document.documentElement.dataset.qcReady = "1";
  }

  let waiting = 0;
  function call(name, args) {
    if (!py) {
      // tapped before Python is ready: say so, then carry on when it is
      waiting++;
      say("Getting the calculators ready…");
      $("loading").hidden = false;
      $("home").hidden = true;
    }
    const run = busy.then(() => {
      if (waiting) { waiting = 0; $("loading").hidden = true; }
      $("err").hidden = true;
      const out = py.globals.get("qc_call")(name, JSON.stringify(args || {}));
      return JSON.parse(out);
    });
    busy = run.catch(() => null);
    return run.catch((e) => { fail(e); return state; });
  }

  // ---- drawing
  function draw(st) {
    if (!st) return;
    state = st;
    document.querySelectorAll(".units button").forEach((b) =>
      b.classList.toggle("on", b.dataset.u === st.units));
    const home = st.page === "home" && !listOpen, pad = st.page === "keypad";
    $("home").hidden = !home;
    $("list").hidden = !listOpen;
    $("calc").hidden = st.page === "home" || pad;
    $("keypad").hidden = !pad;
    $("back").hidden = home;
    if (listOpen) { drawList(); return; }
    $("units").hidden = st.page === "more" || pad || listOpen;
    if (home) drawHome(st); else if (pad) drawKeypad(st);
    else if (st.page === "more") drawMore(st); else drawCalc(st);
  }

  function drawHome(st) {
    const box = $("cards");
    if (box.dataset.n !== String(st.cards.length)) {
      box.innerHTML = "";
      for (const c of st.cards) {
        const b = document.createElement("button");
        b.type = "button"; b.className = "card"; b.dataset.key = c.key;
        b.dataset.hay = [c.title, c.subtitle, c.words, (c.tabs || []).map((t) => st.tabs[t] || "").join(" ")].join(" ").toLowerCase();
        const ic = document.createElement("span"); ic.className = "ic"; ic.innerHTML = c.svg;
        const t = document.createElement("span");
        const bt = document.createElement("b"); bt.textContent = c.title;
        const sm = document.createElement("small"); sm.textContent = c.subtitle;
        t.append(bt, sm); b.append(ic, t);
        b.addEventListener("click", () => openCard(c));
        box.appendChild(b);
      }
      box.dataset.n = String(st.cards.length);
    }
    filter();
    drawRecent();
    drawListButton();
  }

  // Recently used (Dec 23): the last cards opened, kept on this device,
  // shown above the full list
  const RECENT_KEY = "qcRecent";
  function recentKeys() {
    try { const v = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]"); return Array.isArray(v) ? v : []; }
    catch (e) { return []; }
  }
  function openCard(c) {
    try { localStorage.setItem(RECENT_KEY, JSON.stringify([c.key, ...recentKeys().filter((k) => k !== c.key)].slice(0, 8))); }
    catch (e) { /* private mode */ }
    return c.key === "more" ? openMore() : c.key === "calc" ? openKeypad() : openTab(c.tab);
  }
  function drawRecent() {
    const box = $("recent"), cards = document.querySelectorAll("#cards .card");
    box.textContent = "";
    const byKey = new Map([...cards].map((b) => [b.dataset.key, b]));
    const keys = recentKeys().filter((k) => byKey.has(k)).slice(0, 4);
    for (const k of keys) {
      const b = byKey.get(k).cloneNode(true);
      b.addEventListener("click", () => byKey.get(k).click());
      box.appendChild(b);
    }
    $("recentWrap").hidden = !keys.length || !!$("search").value.trim();
  }

  function filter() {
    const words = $("search").value.toLowerCase().split(/\s+/).filter(Boolean);
    document.querySelectorAll("#cards .card").forEach((b) => {
      b.hidden = !words.every((w) => b.dataset.hay.includes(w));
    });
  }

  function drawCalc(st) {
    const chips = $("chips");
    chips.innerHTML = "";
    for (const ch of st.chips || []) {
      const i = typeof ch === "object" ? ch.tab : ch;
      const label = typeof ch === "object" ? ch.title : st.tabs[ch];
      const b = document.createElement("button");
      b.type = "button"; b.textContent = label;
      if (i === st.tab) b.className = "on";
      b.addEventListener("click", () => openTab(i));
      chips.appendChild(b);
    }
    $("result").innerHTML = safeHtml(st.result);
    drawSvg(st.svg);
    drawRows($("rows"), st.rows);
    document.title = st.tabs[st.tab] + " - QuantiCalc";
  }

  // the Date and Time Calculators (the More card) answer through more_set
  function drawMore(st) {
    $("chips").innerHTML = "";
    const h = document.createElement("h2");
    h.className = "ttl"; h.textContent = st.title;
    $("chips").appendChild(h);
    $("result").innerHTML = safeHtml(st.result);
    drawSvg(st.svg);
    drawRows($("rows"), st.rows);
    document.title = st.title + " - QuantiCalc";
  }

  // ---- the Calculator card: keys drawn here, every press worked out by
  // the engine's Keypad (quanticalc/engine/keypad.py)
  let padMode = "basic";
  try { padMode = localStorage.getItem("qcPadMode") || "basic"; } catch (e) { /* private mode */ }
  const OPS = new Set(["÷", "×", "−", "+"]), FNS = new Set(["AC", "⌫", "%", "±"]);
  // what a screen reader says for keys whose face is a symbol
  const SPOKEN = { "AC": "All clear", "\u232b": "Delete", "\u00f7": "Divide", "\u00d7": "Times", "\u2212": "Minus", "+": "Plus",
    "=": "Equals", "%": "Percent", "\u00b1": "Plus or minus", ".": "Point", "(": "Open bracket", ")": "Close bracket",
    "ft": "Feet", "in": "Inches", "/": "Fraction", "yd": "Yards", "m": "Metres", "sq": "Squared", "pow": "To the power of",
    "sqrt": "Square root", "cbrt": "Cube root", "fact": "Factorial", "inv": "One over", "tenx": "Ten to the power of",
    "pi": "Pi", "asin": "Inverse sine", "acos": "Inverse cosine", "atan": "Inverse tangent", "ans": "Last answer",
    "mm": "Millimetres", "M+": "Memory add", "MR": "Memory recall", "MC": "Memory clear", "oc": "On-center spacing",
    "hip": "Hip or valley rafter", "bdft": "Board feet", "diag": "Diagonal" };
  function buildKeys(box, rows, labels) {
    if (box.dataset.built) return;
    for (const row of rows) for (const k of row) {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = labels[k] || k; b.dataset.k = k;
      if (SPOKEN[k]) b.setAttribute("aria-label", SPOKEN[k]);
      if (k === "=") b.className = "eq"; else if (OPS.has(k)) b.className = "op"; else if (FNS.has(k)) b.className = "fn";
      b.addEventListener("click", () => press(k));
      box.appendChild(b);
    }
    box.dataset.built = "1";
  }
  const FT_FNS = new Set(["ft", "in", "/", "yd", "m", "(", ")"]);
  // the Construction keypad (Dec 29): units like Feet-Inch, plus the
  // store-and-solve keys
  const CON_UNITS = new Set(["ft", "in", "/", "yd", "m", "mm", "oc", "sq", "sqrt", "M+", "MR", "MC"]);
  const CON_SOLVE = new Set(["rise", "run", "diag", "pitch", "hip", "jack", "stair", "circle", "arc", "bdft", "weight", "studs"]);
  const isCon = () => padMode === "con";
  const isFt = () => padMode === "ftin" || isCon();
  const padFn = (n) => (isCon() ? "conpad_" : padMode === "ftin" ? "ftin_" : "keypad_") + n;
  function drawKeypad(st) {
    if (st.basic) { buildKeys($("kbasic"), st.basic, st.labels); buildKeys($("ksci"), st.sci, st.labels); }
    if (st.ftin) {
      buildKeys($("kftin"), st.ftin, st.ftlabels);
      $("kftin").querySelectorAll("button").forEach((b) => { if (FT_FNS.has(b.dataset.k)) b.className = "fn"; });
      const sel = $("kdenom");
      if (!sel.options.length) for (const d of st.denoms) { const o = document.createElement("option"); o.value = "1/" + d; o.textContent = "1/" + d + "\u2033"; sel.appendChild(o); }
    }
    if (st.con) {
      buildKeys($("kcon"), st.con, st.conlabels);
      $("kcon").querySelectorAll("button").forEach((b) => {
        if (CON_SOLVE.has(b.dataset.k)) b.className = "solve";
        else if (CON_UNITS.has(b.dataset.k)) b.className = "fn";
      });
      const sel = $("kdenom");
      if (!sel.options.length) for (const d of st.denoms) { const o = document.createElement("option"); o.value = "1/" + d; o.textContent = "1/" + d + "\u2033"; sel.appendChild(o); }
    }
    $("ksci").hidden = padMode !== "sci";
    $("kbasic").hidden = isFt();
    $("kftin").hidden = padMode !== "ftin";
    $("kcon").hidden = !isCon();
    $("keypad").classList.toggle("conmode", isCon());
    drawSolved(isCon() ? st : null);
    $("angle").hidden = padMode !== "sci";
    $("kdenom").hidden = !isFt();
    if (isFt() && st.denom) $("kdenom").value = "1/" + st.denom;
    document.querySelectorAll("[data-mode]").forEach((b) => b.classList.toggle("on", b.dataset.mode === padMode));
    document.querySelectorAll("#angle button").forEach((b) => b.classList.toggle("on", b.dataset.k === st.angle));
    const ex = $("kexpr");
    ex.placeholder = isFt() ? "12\u2032 6-3/8\u2033" : "0";
    if (document.activeElement !== ex || st.pressed) ex.value = st.expr === "0" ? "" : st.expr;
    const v = $("kval");
    v.className = "kval";
    if (st.error) {
      if (st.pressed === "=") { v.textContent = st.error; v.classList.add("err"); }
      else { v.classList.add("prev"); v.textContent = "\u2026"; }
    } else {
      v.textContent = st.value;
      if (!st.done && st.expr !== "0") v.classList.add("prev");
    }
    const lines = $("klines");
    lines.textContent = (!st.error && st.lines && st.lines.length) ? st.lines.join("  \u00b7  ") : "";
    lines.hidden = !lines.textContent;
    const h = $("khist"); h.textContent = "";
    for (const [e, val] of (st.history || []).slice(0, 6)) {
      const d = document.createElement("div");
      const a = document.createElement("span"); a.textContent = e + " =";
      const b = document.createElement("b"); b.textContent = val;
      d.append(a, b);
      d.addEventListener("click", () => call(padFn("set"), { expr: e }).then(draw));
      h.appendChild(d);
    }
    document.title = "Calculator - QuantiCalc";
  }
  // what the Construction keys have stored, and the last solve's results
  // with the steps that got them
  function drawSolved(st) {
    const strip = $("kstored"), box = $("ksolved");
    strip.textContent = ""; box.textContent = "";
    if (!st) { strip.hidden = true; box.hidden = true; return; }
    const items = (st.stored || []).map(([k, v]) => k + " " + v);
    if (st.memory) items.push("M " + st.memory);
    strip.textContent = items.length ? items.join("  \u00b7  ") : "Type a value and press Rise, Run, Diag or Pitch to store it; press a key with nothing typed to solve it.";
    strip.hidden = false;
    const s = st.solved;
    if (!s) { box.hidden = true; return; }
    const h = document.createElement("b"); h.textContent = s.title; box.appendChild(h);
    const t = document.createElement("table");
    for (const [a, b] of s.rows) {
      const tr = document.createElement("tr");
      const td1 = document.createElement("td"); td1.textContent = a;
      const td2 = document.createElement("td"); td2.textContent = b;
      tr.append(td1, td2); t.appendChild(tr);
    }
    box.appendChild(t);
    if (s.steps && s.steps.length) {
      const w = document.createElement("b"); w.textContent = "How it's worked out"; box.appendChild(w);
      const ol = document.createElement("ol");
      for (const x of s.steps) { const li = document.createElement("li"); li.textContent = x; ol.appendChild(li); }
      box.appendChild(ol);
    }
    box.hidden = false;
  }
  function press(k) { return call(padFn("press"), { key: k }).then(draw); }
  function openKeypad() { call(padFn("open")).then((st) => { draw(st); window.scrollTo(0, 0); }); }
  document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => {
    padMode = b.dataset.mode;
    try { localStorage.setItem("qcPadMode", padMode); } catch (e) { /* private mode */ }
    call(padFn("open")).then(draw);
  }));
  document.querySelectorAll("#angle button").forEach((b) => b.addEventListener("click", () => press(b.dataset.k)));
  $("kdenom").addEventListener("change", () => press($("kdenom").value));
  $("kexpr").addEventListener("input", () => call(padFn("set"), { expr: $("kexpr").value }).then(draw));
  // a keyboard works too: digits, + - * / ^ ( ) . %, Enter, Backspace, Esc;
  // on Feet-Inch, ' and " are feet and inches and / is a fraction
  const KEYMAP = { "*": "\u00d7", "/": "\u00f7", "-": "\u2212", "+": "+", "Enter": "=", "=": "=", "Backspace": "\u232b", "Escape": "AC",
    "^": "pow", "(": "(", ")": ")", ".": ".", "%": "%", "!": "fact" };
  const FT_KEYMAP = { "*": "\u00d7", "x": "\u00d7", "/": "/", "-": "\u2212", "+": "+", "Enter": "=", "=": "=", "Backspace": "\u232b",
    "Escape": "AC", "(": "(", ")": ")", ".": ".", "'": "ft", "\"": "in", "f": "ft", "i": "in" };
  document.addEventListener("keydown", (e) => {
    if ($("keypad").hidden || e.target === $("kexpr") || e.target === $("kdenom") || e.metaKey || e.ctrlKey || e.altKey) return;
    const k = /^[0-9]$/.test(e.key) ? e.key : (isFt() ? FT_KEYMAP : KEYMAP)[e.key];
    if (!k) return;
    e.preventDefault();
    press(k);
  });

  function openMore() {
    call("more_open", { name: "datecalc" }).then((st) => { draw(st); window.scrollTo(0, 0); });
  }

  const set = (id, value) => call(state && state.page === "more" ? "more_set" : "set", { id, value }).then(draw);

  function field(r) {
    if (r.kind === "choice" || r.kind === "list") {
      const s = document.createElement("select");
      (r.options || []).forEach((o, i) => { const op = document.createElement("option"); op.value = String(i); op.textContent = o; s.appendChild(op); });
      s.value = String(r.value);
      s.addEventListener("change", () => set(r.id, Number(s.value)));
      return s;
    }
    if (r.kind === "combo") {
      const inp = document.createElement("input");
      const dl = document.createElement("datalist");
      dl.id = "dl" + r.id;
      (r.options || []).forEach((o) => { const op = document.createElement("option"); op.value = o; dl.appendChild(op); });
      inp.setAttribute("list", dl.id); inp.value = r.text != null ? r.text : (r.options || [])[r.value] || "";
      inp.addEventListener("change", () => set(r.id, inp.value));
      const w = document.createElement("div"); w.append(inp, dl); return w;
    }
    if (r.kind === "number") {
      const w = document.createElement("div"); w.className = "num";
      const inp = document.createElement("input");
      inp.type = "number"; inp.inputMode = "decimal"; inp.value = String(r.value);
      if (r.min != null) inp.min = String(r.min);
      if (r.max != null) inp.max = String(r.max);
      inp.step = r.decimals ? String(Math.pow(10, -r.decimals)) : "1";
      inp.addEventListener("input", () => { clearTimeout(inp._t); inp._t = setTimeout(() => set(r.id, inp.value === "" ? 0 : Number(inp.value)), 250); });
      w.appendChild(inp);
      if (r.suffix && r.suffix.trim()) { const sp = document.createElement("span"); sp.textContent = r.suffix.trim(); w.appendChild(sp); }
      return w;
    }
    if (r.kind === "textarea") {
      const t = document.createElement("textarea");
      t.value = r.value || ""; t.placeholder = r.placeholder || "";
      t.addEventListener("input", () => { clearTimeout(t._t); t._t = setTimeout(() => set(r.id, t.value), 400); });
      return t;
    }
    if (r.kind === "check") {
      const l = document.createElement("label");
      l.className = "chk";
      const c = document.createElement("input");
      c.type = "checkbox"; c.checked = !!r.value;
      c.addEventListener("change", () => set(r.id, c.checked));
      l.append(c, document.createTextNode(" " + (r.text || "").replace(/&(?!&)/g, "")));
      return l;
    }
    if (r.kind === "button") {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = (r.text || r.label || "").replace(/&/g, "");
      b.addEventListener("click", () => set(r.id, null));
      return b;
    }
    if (r.kind === "date" || r.kind === "time") {
      const inp = document.createElement("input");
      inp.type = r.kind; inp.value = r.value || "";
      inp.addEventListener("change", () => set(r.id, inp.value));
      return inp;
    }
    // text, and anything new: a plain box
    const inp = document.createElement("input");
    inp.value = r.value != null ? r.value : ""; inp.placeholder = r.placeholder || "";
    inp.addEventListener("input", () => { clearTimeout(inp._t); inp._t = setTimeout(() => set(r.id, inp.value), 350); });
    return inp;
  }

  function drawRows(box, rows) {
    // keep the box being typed in, so a redraw never takes the cursor away
    const act = document.activeElement;
    const keep = act && act.dataset && act.dataset.id;
    box.innerHTML = "";
    const full = (el) => { el.classList.add("full"); box.appendChild(el); };
    for (const r of rows) {
      if (r.kind === "label" || r.kind === "note") {
        const d = document.createElement("div");
        d.className = "note";
        d.innerHTML = safeHtml((r.label ? r.label.replace(/:\s*$/, "") + ": " : "") + (r.text || ""));
        full(d); continue;
      }
      if (r.kind === "group") {
        const d = document.createElement("div"); d.className = "grp"; d.textContent = r.label || ""; full(d); continue;
      }
      if (r.kind === "tabs") {
        const d = document.createElement("div"); d.className = "tabs";
        (r.options || []).forEach((o, i) => {
          const b = document.createElement("button"); b.type = "button"; b.textContent = o;
          if (i === r.value) b.className = "on";
          b.addEventListener("click", () => set(r.id, i)); d.appendChild(b);
        });
        full(d); continue;
      }
      if (r.kind === "table") {
        const t = document.createElement("table");
        if (r.heads && r.heads.length) {
          const tr = document.createElement("tr");
          r.heads.forEach((h) => { const th = document.createElement("th"); th.textContent = h; tr.appendChild(th); });
          t.appendChild(tr);
        }
        (r.rows || []).forEach((cells) => {
          const tr = document.createElement("tr");
          cells.forEach((c) => { const td = document.createElement("td"); td.textContent = c.text != null ? c.text : c; tr.appendChild(td); });
          t.appendChild(tr);
        });
        full(t); continue;
      }
      const f = field(r);
      const input = f.matches("input,select,textarea") ? f : f.querySelector("input,select,textarea");
      if (input) { input.dataset.id = String(r.id); input.disabled = r.enabled === false; input.id = "f" + r.id; }
      if (r.tip) f.title = r.tip;
      if (r.kind === "button" || !r.label) { full(f); continue; }
      const l = document.createElement("label");
      l.textContent = r.label.replace(/:\s*$/, "").replace(/&(?!&)/g, "");
      if (input) l.htmlFor = input.id;
      box.append(l, f);
    }
    if (keep) {
      const again = box.querySelector('[data-id="' + keep + '"]');
      if (again) {
        again.focus();
        try { const n = again.value.length; if (again.setSelectionRange && again.type !== "number") again.setSelectionRange(n, n); } catch (e) { /* not a text box */ }
      }
    }
  }

  function openTab(i) {
    if (i === null || i === undefined) return;
    call("tab", { i }).then((st) => { draw(st); window.scrollTo(0, 0); });
  }

  // ---- My list (Dec 23): answers kept on this device to copy or share
  // together, e.g. everything for one job
  const LIST_KEY = "qcList", LIST_MAX = 100;
  function loadList() {
    try { const v = JSON.parse(localStorage.getItem(LIST_KEY) || "[]"); return Array.isArray(v) ? v : []; }
    catch (e) { return []; }
  }
  function saveList(items) {
    try { localStorage.setItem(LIST_KEY, JSON.stringify(items.slice(-LIST_MAX))); return true; }
    catch (e) { return false; }
  }
  function currentTitle() {
    if (!state) return "";
    if (state.page === "keypad") return isCon() ? "Construction" : isFt() ? "Feet-Inch" : "Calculator";
    if (state.page === "more") return state.title || "";
    return (state.tabs || [])[state.tab] || "";
  }
  function listText(items) {
    return items.map((it, i) => `${i + 1}. ${it.text}`).join("\n");
  }
  function flash(btn, msg) {
    const was = btn.dataset.label || btn.textContent;
    btn.dataset.label = was; btn.textContent = msg;
    setTimeout(() => { btn.textContent = was; }, 1400);
  }
  const SHORT = "Estimates only—not engineering, code-compliance, or construction drawings. Verify every result against local codes, plans, and field conditions before you build, order, or bid. Calculations can be wrong; use at your own risk.";
  const withShort = (t) => (t ? `${t.trimEnd()}\n\n${SHORT}` : t);
  async function copyText(btn, t) {
    if (!t) { flash(btn, "Nothing to copy"); return; }
    try { await navigator.clipboard.writeText(t); flash(btn, "Copied"); }
    catch (e) { flash(btn, "Couldn't copy"); }
  }
  async function shareText(t, title) {
    if (!t || !navigator.share) return;
    try { await navigator.share({ title: title || "QuantiCalc", text: t }); } catch (e) { /* closed */ }
  }
  function addToList(btn) {
    const t = (state && state.text) || "";
    if (!t) { flash(btn, "Nothing to add"); return; }
    const title = currentTitle();
    const text = title && !t.startsWith(title) ? `${title} - ${t}` : t;
    const items = loadList();
    if (items.length && items[items.length - 1].text === text) { flash(btn, "Already added"); return; }
    items.push({ text, at: Date.now() });
    flash(btn, saveList(items) ? `Added (${Math.min(items.length, LIST_MAX)})` : "Couldn't save");
    drawListButton();
  }
  function drawListButton() {
    const n = loadList().length;
    $("listbtn").hidden = !n;
    $("listbtn").textContent = `My list \u00b7 ${n} answer${n === 1 ? "" : "s"}`;
  }
  function drawList() {
    const items = loadList(), box = $("litems");
    box.textContent = "";
    items.forEach((it, i) => {
      const li = document.createElement("li");
      const t = document.createElement("span"); t.textContent = it.text;
      const x = document.createElement("button");
      x.type = "button"; x.className = "x"; x.textContent = "\u00d7";
      x.setAttribute("aria-label", "Remove");
      x.addEventListener("click", () => { const all = loadList(); all.splice(i, 1); saveList(all); drawList(); });
      li.append(t, x); box.appendChild(li);
    });
    if (!items.length) { const p = document.createElement("p"); p.className = "sub"; p.textContent = "Nothing here yet. Tap Add to list under any answer."; box.appendChild(p); }
    $("lcopy").disabled = $("lclear").disabled = !items.length;
    document.title = "My list - QuantiCalc";
  }
  if (navigator.share) ["share", "kshare", "lshare"].forEach((id) => { $(id).hidden = false; });
  $("listbtn").addEventListener("click", () => { listOpen = true; draw(state); window.scrollTo(0, 0); });
  $("addlist").addEventListener("click", () => addToList($("addlist")));
  $("kadd").addEventListener("click", () => addToList($("kadd")));
  $("share").addEventListener("click", () => shareText(withShort(state && state.text), currentTitle()));
  $("kshare").addEventListener("click", () => shareText(state && state.text, currentTitle()));
  $("kcopy").addEventListener("click", () => copyText($("kcopy"), state && state.text));
  $("lcopy").addEventListener("click", () => copyText($("lcopy"), withShort(listText(loadList()))));
  $("lshare").addEventListener("click", () => shareText(withShort(listText(loadList())), "QuantiCalc list"));
  $("lclear").addEventListener("click", () => {
    if (!confirm("Clear every answer from My list?")) return;
    saveList([]); drawList(); drawListButton();
  });

  // ---- the bar, search and Copy Results
  $("back").addEventListener("click", () => { listOpen = false; call("home").then(draw); });
  $("search").addEventListener("input", () => { filter(); drawRecent(); });
  document.querySelectorAll(".units button").forEach((b) => b.addEventListener("click", () => {
    try { localStorage.setItem("qcUnits", b.dataset.u); } catch (e) { /* private mode */ }
    call("units", { u: b.dataset.u }).then(draw);
  }));
  $("copy").addEventListener("click", () => copyText($("copy"), withShort(state && state.text)));
  // Print / PDF: the iPhone, iPad and Android web views ignore
  // window.print() (Dec 30), so the apps open their system print screen,
  // which also saves a PDF; browsers and the Windows app print as usual
  function printPage() {
    const C = window.Capacitor;
    try {
      if (C && C.isNativePlatform && C.isNativePlatform()) {
        const P = C.registerPlugin ? C.registerPlugin("QCPrint") : (C.Plugins || {}).QCPrint;
        if (P && P.print) {
          P.print({ name: document.title || "QuantiCalc" }).catch(() => {
            alert("Printing isn't available on this device.");
          });
          return;
        }
      }
    } catch (e) { /* fall through to the browser's print */ }
    window.print();
  }
  $("print").addEventListener("click", printPage);

  const VERSION = document.querySelector('script[src^="app.js"]').src.split("v=")[1] || "";

  // About & Legal: which license this copy is under depends on where it
  // came from (LICENSING.md) - the App Store build is under Apple's
  // Standard EULA; the web, desktop and Android builds are the AGPL code
  const SRC = "https://github.com/Jondou6/quanticalc";
  function platform() {
    try { return (window.Capacitor && window.Capacitor.getPlatform()) || "web"; } catch (e) { return "web"; }
  }
  function about() {
    const p = platform();
    $("aboutVer").textContent = "QuantiCalc " + VERSION + " - QuantiSheet's construction calculators, by Allstate Services LLC.";
    const lic = $("aboutLicense");
    lic.textContent = "";
    if (p === "ios") {
      lic.append("QuantiCalc for iOS is licensed by Allstate Services LLC under Apple's Standard End User License Agreement (EULA), not the GNU AGPL. Open-source source code is separately available under GNU AGPL-3.0-or-later at ");
    } else {
      lic.append("This copy of QuantiCalc is free software under the GNU Affero General Public License, version 3 or later, with no warranty. Its source code is at ");
    }
    const a = document.createElement("a"); a.href = SRC; a.textContent = SRC.replace("https://", ""); a.target = "_blank"; a.rel = "noopener";
    lic.append(a, ". See LICENSING.md there for how QuantiCalc is licensed.");
    const third = [["Pyodide (runs the calculators in this app)", "Mozilla Public License 2.0", "https://github.com/pyodide/pyodide/blob/main/LICENSE"],
      ["CPython, included in Pyodide", "Python Software Foundation License", "https://docs.python.org/3/license.html"]];
    if (p !== "web") third.push(["Capacitor (the app shell)", "MIT License", "https://github.com/ionic-team/capacitor/blob/main/LICENSE"]);
    const ul = $("aboutThird"); ul.textContent = "";
    for (const [n, l, u] of third) {
      const li = document.createElement("li"); const x = document.createElement("a");
      x.href = u; x.textContent = l; x.target = "_blank"; x.rel = "noopener";
      li.append(n + " - ", x); ul.appendChild(li);
    }
    $("about").showModal();
  }
  $("aboutBtn").addEventListener("click", about);
  // the disclaimer (engine/disclaimer.py): shown once before first use,
  // again whenever its wording changes, and from every answer's link
  const TERMS = "2026-12-28.1";
  let agreed = false;
  try { agreed = localStorage.getItem("qcTerms") === TERMS; } catch (e) { /* private mode */ }
  document.querySelectorAll(".termsLink").forEach((b) => b.addEventListener("click", () => $("terms").showModal()));
  $("termsOk").addEventListener("click", () => {
    agreed = true;
    try { localStorage.setItem("qcTerms", TERMS); } catch (e) { /* private mode */ }
  });
  // the first time (and when the wording changes) it can only be closed by
  // agreeing: Escape and clicks outside don't close it
  $("terms").addEventListener("cancel", (e) => { if (!agreed) e.preventDefault(); });
  if (!agreed) $("terms").showModal();
  // the Windows app (WebView2) serves every file from the app itself, so it
  // needs no offline cache
  const inWindowsApp = !!(window.chrome && window.chrome.webview);
  if ("serviceWorker" in navigator && location.protocol === "https:" && !inWindowsApp) {
    navigator.serviceWorker.register("sw.js").catch(() => null);
  }
  start().catch((e) => { $("loading").hidden = true; fail(e); });
})();
