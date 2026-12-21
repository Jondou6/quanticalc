/* The forms on quantisheet.com/tools/: reads the fields, calls QC (calc.js)
 * and writes the answers. No inline handlers: the site's security policy
 * allows only scripts served from quantisheet.com. */
(function () {
  "use strict";
  var QC = window.QC;
  var form = document.querySelector("form[data-calc]");
  if (!QC || !form) return;

  function $(sel, el) { return (el || form).querySelector(sel); }
  function $$(sel, el) { return Array.prototype.slice.call((el || form).querySelectorAll(sel)); }
  // namedItem, not elements[name]: a field called "length" would read the collection's length
  function field(name) { return form.elements.namedItem(name); }
  function val(name) { var el = field(name); return el ? el.value : ""; }
  function num(name) {
    var t = String(val(name)).trim();
    return t === "" ? NaN : QC.parseLength(t);
  }
  function fmt(x, d) {
    return Number(x).toLocaleString("en-US", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
  }
  function fmt2(x) { return Number(x).toLocaleString("en-US", { maximumFractionDigits: 2 }); }
  // a scale with no standard name: 0.115" per foot (1" = 8.73')
  function perFoot(x) { return fmt(x, 3) + "\u2033 per foot (1\u2033 = " + fmt2(1 / x) + "\u2032)"; }
  function money(x) { return "$" + fmt(x, 2); }
  function out(key, text) {
    $$('[data-out="' + key + '"]', document).forEach(function (el) { el.textContent = text; });
  }
  function showError(msg) {
    var box = $(".calc-error", document);
    var res = $(".calc-results", document);
    if (box) { box.textContent = msg || ""; box.hidden = !msg; }
    if (res) res.classList.toggle("is-empty", !!msg);
  }
  function checked(name) { var el = form.querySelector('input[name="' + name + '"]:checked'); return el ? el.value : ""; }
  // fields with data-when="key:value value" show only for those choices
  function syncWhen() {
    $$("[data-when]").forEach(function (el) {
      var p = el.getAttribute("data-when").split(":");
      var on = p[1].split(" ").indexOf(checked(p[0]) || val(p[0])) >= 0;
      el.hidden = !on;
      $$("input, select", el).forEach(function (i) { i.disabled = !on; });
    });
  }
  function need() {
    for (var i = 0; i < arguments.length; i++) {
      var n = arguments[i], v = num(n);
      if (!isFinite(v)) {
        var el = field(n);
        var label = el && el.labels && el.labels[0] ? el.labels[0].textContent.replace(/\s*\(.*$/, "") : n;
        throw new Error("Type a number for " + label.trim().toLowerCase() + ".");
      }
    }
  }

  var calcs = {};

  calcs.concrete = function () {
    var shape = checked("shape");
    var fields = { slab: ["length", "width", "thick_in"], footing: ["length", "width_in", "depth_in"],
                   wall: ["length", "height", "thick_in"], column: ["dia_in", "height"],
                   pier: ["side_in", "height"], steps: ["width", "rise_in", "run_in", "count"] }[shape];
    need.apply(null, fields.concat(["qty", "waste_pct"]));
    var d = {};
    fields.forEach(function (f) { d[f] = num(f); });
    var r = QC.concrete(shape, d, num("qty"), num("waste_pct"));
    var bag = val("bag");
    var b = QC.concreteBags(r.cf_with_waste, bag);
    out("order", fmt2(r.order_cy));
    out("cy", fmt2(r.cy));
    out("cyw", fmt2(r.cy_with_waste));
    out("cf", fmt(r.cf, 1));
    out("m3", fmt2(r.cy_with_waste * 0.764554857984));
    out("trucks", fmt(r.trucks) + (r.trucks === 1 ? " truck" : " trucks"));
    out("bags", fmt(b.bags));
    out("bag", bag);
  };

  calcs.drywall = function () {
    var o = { board: val("board"), layers: num("layers"), waste_pct: num("waste_pct") };
    need("layers", "waste_pct");
    if (checked("mode") === "room") {
      need("room_l", "room_w", "room_h", "doors", "windows");
      var L = num("room_l"), W = num("room_w"), H = num("room_h");
      o.wall_sf = 2 * (L + W) * H;
      o.ceiling_sf = field("ceiling").checked ? L * W : 0;
      o.openings_sf = num("doors") * 21 + num("windows") * 15;
    } else {
      need("wall_sf", "ceiling_sf", "openings_sf");
      o.wall_sf = num("wall_sf"); o.ceiling_sf = num("ceiling_sf"); o.openings_sf = num("openings_sf");
    }
    var r = QC.drywall(o);
    out("boards", fmt(r.boards));
    out("board", o.board.replace(" x ", "\u00d7"));
    out("face", fmt(r.face_sf));
    out("net", fmt(r.net_sf));
    out("tape", fmt(r.tape_lf));
    out("mud", fmt(r.compound_lb));
    out("screws", fmt(r.screws));
  };

  calcs.conduit = function () {
    var wires = $$(".wire-row").map(function (row) {
      var c = QC.parseLength($("input", row).value);
      if (!isFinite(c)) throw new Error("Type how many wires of each size.");
      return [$("select", row).value, c];
    });
    var trade = val("trade");
    var kind = val("kind");
    var r = QC.conduitFill(kind, wires, trade || null);
    out("size", r.trade_size + "\u2033 " + kind);
    out("pct", fmt(r.pct, 1) + "%");
    out("limit", fmt(r.limit_pct) + "%");
    out("count", fmt(r.count));
    out("wire_area", fmt(r.wire_area, 4));
    out("conduit_area", fmt(r.conduit_area, 3));
    out("verdict", r.ok ? "Within the NEC limit" : "Over the NEC limit: go up a size or split the run");
    var res = $(".calc-results", document);
    res.classList.toggle("is-over", !r.ok);
    out("head", trade ? "This conduit is" : "Smallest conduit that fits");
    out("big", trade ? fmt(r.pct, 1) + "% full" : r.trade_size + "\u2033 " + kind);
  };

  calcs.margin = function () {
    var mode = checked("mode");
    need("cost", "value");
    var r = QC.markupMargin(num("cost"), mode, num("value"));
    out("price", money(r.price));
    out("profit", money(r.profit));
    out("markup", fmt(r.markup_pct, 2) + "%");
    out("margin", fmt(r.margin_pct, 2) + "%");
  };

  // known dimension; and paper size, typed or read from a PDF
  calcs.scale = function () {
    var errs = [];
    try {
      need("known_ft", "measured");
      var known = num("known_ft") + (isFinite(num("known_in")) ? num("known_in") / 12 : 0);
      var s = parseFloat(val("stated"));
      var r = QC.scaleCheck(s, known, num("measured"));
      var near = QC.nearestScale(r.actual_in_per_ft);
      var label = $('select[name="stated"] option:checked').textContent;
      var verdict;
      if (r.at_scale) verdict = "At scale. You can trust " + label + " on this sheet.";
      else if (r.half_size) verdict = "Half size. This is a half-size set: " + label + " now measures as " + (near ? near.label : perFoot(r.actual_in_per_ft)) + ".";
      else verdict = "Not at " + label + ". The sheet is printed at " + fmt(r.ratio * 100, 1) + "% of that scale.";
      out("verdict", verdict);
      out("expected", fmt(r.expected_in, 3) + "\u2033");
      out("actual", near ? near.label : perFoot(r.actual_in_per_ft));
      out("ratio", fmt(r.ratio * 100, 1) + "%");
      out("correction", "\u00d7 " + fmt(r.correction, 4));
      $(".scale-a").classList.toggle("is-over", !r.at_scale);
      $(".scale-a").classList.remove("is-empty");
    } catch (e) { errs.push(e.message); $(".scale-a").classList.add("is-empty"); }
    try {
      var dw = val("drawn").split("x"), pw = val("page").split("x");
      if (val("page") === "custom") pw = [num("page_w"), num("page_h")];
      if (!isFinite(pw[0]) || !isFinite(pw[1])) throw new Error("Type the page width and height.");
      var f = QC.sheetFit(dw[0], dw[1], pw[0], pw[1]);
      out("fit", fmt(f.factor * 100, 1) + "%");
      var sel = parseFloat(val("stated"));
      var eff = QC.nearestScale(sel * f.factor);
      out("fit_verdict", f.at_scale ? "Same size. The drawing scale holds."
        : "Scaled to " + fmt(f.factor * 100, 1) + "%. " + $('select[name="stated"] option:checked').textContent
          + " now measures as " + (eff ? eff.label : perFoot(sel * f.factor)) + ".");
      $(".scale-b").classList.toggle("is-over", !f.at_scale);
      $(".scale-b").classList.remove("is-empty");
    } catch (e) { errs.push(e.message); $(".scale-b").classList.add("is-empty"); }
    if (errs.length === 2) throw new Error(errs[0]);
  };

  // ---- PDF page size, read on this device (never uploaded)
  function readMediaBoxes(bytes) {
    var text = "", sizes = {};
    for (var i = 0; i < bytes.length; i += 65536) {
      text += String.fromCharCode.apply(null, bytes.subarray(i, i + 65536));
    }
    var re = /\/MediaBox\s*\[\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\]/g, m;
    function scan(t) {
      while ((m = re.exec(t))) {
        var w = Math.abs(m[3] - m[1]) / 72, h = Math.abs(m[4] - m[2]) / 72;
        var k = (Math.round(Math.min(w, h) * 100) / 100) + "x" + (Math.round(Math.max(w, h) * 100) / 100);
        sizes[k] = (sizes[k] || 0) + 1;
      }
      re.lastIndex = 0;
    }
    scan(text);
    return { text: text, sizes: sizes };
  }
  function inflate(bytes) {
    if (typeof DecompressionStream === "undefined") return Promise.resolve(null);
    var ds = new DecompressionStream("deflate");
    var w = ds.writable.getWriter();
    w.write(bytes).catch(function () {}); w.close().catch(function () {});
    return new Response(ds.readable).arrayBuffer().then(function (b) { return new Uint8Array(b); }, function () { return null; });
  }
  function pdfPageSize(file) {
    return file.arrayBuffer().then(function (buf) {
      var bytes = new Uint8Array(buf);
      var first = readMediaBoxes(bytes);
      if (Object.keys(first.sizes).length) return first.sizes;
      // PDF 1.5+: page objects packed in compressed object streams
      var jobs = [], re = /\/Type\s*\/ObjStm[\s\S]{0,400}?stream\r?\n/g, m;
      while ((m = re.exec(first.text))) {
        var start = m.index + m[0].length, end = first.text.indexOf("endstream", start);
        while (end > start && /[\r\n]/.test(first.text[end - 1])) end--;   // the EOL before endstream
        if (end > start) jobs.push(inflate(bytes.subarray(start, end)));
      }
      return Promise.all(jobs).then(function (parts) {
        var all = {};
        parts.forEach(function (p) {
          if (!p) return;
          var s = readMediaBoxes(p).sizes;
          Object.keys(s).forEach(function (k) { all[k] = (all[k] || 0) + s[k]; });
        });
        return all;
      });
    });
  }

  var run = calcs[form.getAttribute("data-calc")];
  function update() {
    syncWhen();
    try { run(); showError(""); } catch (e) { showError(e.message); }
  }
  form.addEventListener("input", update);
  form.addEventListener("change", update);
  form.addEventListener("submit", function (e) { e.preventDefault(); update(); });

  // conduit: add and remove wire rows
  var addWire = $("[data-add-wire]");
  if (addWire) {
    var tpl = $(".wire-row").cloneNode(true);
    addWire.addEventListener("click", function () {
      var row = tpl.cloneNode(true);
      $("input", row).value = "1";
      $(".wire-rows").appendChild(row);
      update();
      $("select", row).focus();
    });
    form.addEventListener("click", function (e) {
      var b = e.target.closest("[data-remove-wire]");
      if (!b) return;
      var rows = $$(".wire-row");
      if (rows.length > 1) b.closest(".wire-row").remove();
      update();
    });
  }

  // scale: a PDF picked here is read on this device for its page size
  var pdf = $('input[type="file"]');
  if (pdf) {
    pdf.addEventListener("change", function () {
      var f = pdf.files && pdf.files[0];
      var note = $("[data-out=pdf_note]", document);
      if (!f) return;
      note.textContent = "Reading " + f.name + "\u2026";
      pdfPageSize(f).then(function (sizes) {
        var keys = Object.keys(sizes).sort(function (a, b) { return sizes[b] - sizes[a]; });
        if (!keys.length) { note.textContent = "Couldn't find the page size in " + f.name + ". Type it below."; return; }
        var wh = keys[0].split("x");
        field("page").value = "custom";
        field("page_w").value = wh[0];
        field("page_h").value = wh[1];
        note.textContent = f.name + ": " + keys.map(function (k) {
          return k.replace("x", " \u00d7 ") + " in";
        }).join(", ") + (keys.length > 1 ? " (more than one page size; using the most common)" : "") + ". Read on your device, not uploaded.";
        update();
      }, function () { note.textContent = "Couldn't read " + f.name + ". Type the page size below."; });
    });
  }

  update();
})();
