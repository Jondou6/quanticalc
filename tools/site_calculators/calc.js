/* QuantiCalc's math for the free calculator pages on quantisheet.com/tools/.
 *
 * A line-for-line port of quanticalc.engine (calculators.concrete,
 * tradecalc.concrete_bags, sitecalc.drywall, mepcalc.conduit_fill). The
 * tables below are written in by tools/site_calculators/build.py straight
 * from the Python engine, and tests/test_site_calculators.py runs this file
 * against the engine, so the pages and the apps give the same answers.
 * Markup / margin and the PDF scale check are plain arithmetic of their own.
 */
(function (root) {
  "use strict";
  var T = /*TABLES*/{}/*END*/;

  function pos(v, name) {
    var f = typeof v === "number" ? v : parseFloat(v);
    if (v === "" || v === null || v === undefined || !isFinite(f) || f < 0) {
      throw new Error(name + ": must be 0 or more");
    }
    return f;
  }
  function more(v, name) {
    var f = pos(v, name);
    if (f === 0) throw new Error(name + ": must be more than 0");
    return f;
  }
  // Python round(x, 9) before ceil, so 12.0000000001 stays 12
  function r9(x) { return Math.round(x * 1e9) / 1e9; }
  function up(x) { return x > 0 ? Math.ceil(r9(x)) : 0; }

  // ------------------------------------------------------------ concrete
  function concreteCf(shape, d) {
    var g = function (k) { return pos(d[k] === undefined ? 0 : d[k], k); };
    if (shape === "slab") return g("length") * g("width") * g("thick_in") / 12;
    if (shape === "footing") return g("length") * g("width_in") / 12 * g("depth_in") / 12;
    if (shape === "wall") return g("length") * g("height") * g("thick_in") / 12;
    if (shape === "column") { var r = g("dia_in") / 24; return Math.PI * r * r * g("height"); }
    if (shape === "pier") { var s = g("side_in") / 12; return s * s * g("height"); }
    if (shape === "steps") {
      var n = Math.trunc(g("count"));
      return g("width") * (g("run_in") / 12) * (g("rise_in") / 12) * n * (n + 1) / 2;
    }
    throw new Error("unknown shape " + shape);
  }

  function concrete(shape, d, qty, wastePct) {
    qty = qty === undefined ? 1 : qty;
    wastePct = wastePct === undefined ? 5 : wastePct;
    var cf = concreteCf(shape, d) * pos(qty, "qty");
    var cfw = cf * (1 + pos(wastePct, "waste_pct") / 100);
    var cyw = cfw / T.CY;
    return { cf: cf, cy: cf / T.CY, cf_with_waste: cfw, cy_with_waste: cyw,
             order_cy: Math.ceil(r9(cyw * 4)) / 4,
             trucks: cfw ? Math.ceil(r9(cyw / T.TRUCK_CY)) : 0 };
  }

  function concreteBags(cfWithWaste, bag) {
    var cf = pos(cfWithWaste, "volume");
    var each = T.BAGS[String(bag)];
    if (!each) throw new Error("bag sizes are 80, 60 or 40 lb");
    return { bags: up(cf / each), bag: bag, bag_cf: each };
  }

  // ------------------------------------------------------------- drywall
  function drywall(o) {
    var face = Math.max(0, pos(o.wall_sf || 0, "wall area") +
      pos(o.ceiling_sf || 0, "ceiling area") - pos(o.openings_sf || 0, "openings"));
    var layers = o.layers === undefined ? 1 : o.layers;
    var net = face * Math.max(1, Math.trunc(pos(layers, "layers")));
    var board = o.board || "4 x 8";
    if (!T.BOARD_SF[board]) throw new Error("board: one of " + Object.keys(T.BOARD_SF).join(", "));
    var w = 1 + pos(o.waste_pct === undefined ? 10 : o.waste_pct, "waste") / 100;
    var k = net / 1000, kf = face / 1000;
    return { net_sf: net, face_sf: face,
             boards: up(net * w / T.BOARD_SF[board]),
             tape_lf: up(kf * T.TAPE_LF_PER_1000),
             compound_lb: up(kf * T.COMPOUND_LB_PER_1000),
             screws: up(k * T.SCREWS_PER_1000) };
  }

  // -------------------------------------------------------- conduit fill
  function fillLimit(n) { return n === 1 ? 0.53 : n === 2 ? 0.31 : 0.40; }

  function conduitFill(kind, wires, tradeSize) {
    var areas = T.CONDUIT_AREA[kind];
    if (!areas) throw new Error("conduit: " + kind + "?");
    var total = 0, n = 0;
    wires.forEach(function (w) {
      var size = String(w[0]);
      if (!(size in T.THHN_AREA)) throw new Error("size: " + size + " isn't a wire size");
      var c = Math.trunc(pos(w[1], "wires"));
      total += T.THHN_AREA[size] * c;
      n += c;
    });
    if (n === 0) throw new Error("Add at least one wire");
    var limit = fillLimit(n);
    var sizes = tradeSize ? [tradeSize] : T.TRADE_SIZES;
    for (var i = 0; i < sizes.length; i++) {
      var t = sizes[i];
      if (!(t in areas)) throw new Error("trade size: " + t + "?");
      var pct = total / areas[t];
      if (tradeSize || pct <= limit) {
        return { trade_size: t, wire_area: total, conduit_area: areas[t],
                 pct: pct * 100, limit_pct: limit * 100,
                 ok: pct <= limit + 1e-9, count: n };
      }
    }
    throw new Error("These " + n + " wires need more than 4\" " + kind + ": split the run");
  }

  // ------------------------------------------------------ markup / margin
  // mode "markup" (value = markup %), "margin" (value = margin %) or
  // "price" (value = selling price), from a cost.
  function markupMargin(cost, mode, value) {
    var c = more(cost, "cost"), v = pos(value, mode), price;
    if (mode === "markup") price = c * (1 + v / 100);
    else if (mode === "margin") {
      if (v >= 100) throw new Error("margin: must be under 100%");
      price = c / (1 - v / 100);
    } else if (mode === "price") price = more(v, "price");
    else throw new Error("mode: markup, margin or price");
    var profit = price - c;
    return { cost: c, price: price, profit: profit,
             markup_pct: profit / c * 100, margin_pct: profit / price * 100 };
  }
  function markupToMargin(m) { m = pos(m, "markup"); return m / (100 + m) * 100; }
  function marginToMarkup(m) {
    m = pos(m, "margin");
    if (m >= 100) throw new Error("margin: must be under 100%");
    return m / (100 - m) * 100;
  }

  // ----------------------------------------------------------- PDF scale
  // A scale is paper inches per real foot: 1/4" = 1'-0" is 0.25,
  // 1" = 20' is 0.05, 1:100 is 0.12.
  function scaleCheck(statedInPerFt, knownFt, measuredIn) {
    var s = more(statedInPerFt, "scale"), k = more(knownFt, "known length"),
        m = more(measuredIn, "measured length");
    var actual = m / k, ratio = actual / s;
    return { expected_in: k * s, measured_in: m, actual_in_per_ft: actual,
             ratio: ratio, at_scale: Math.abs(ratio - 1) <= 0.02,
             half_size: Math.abs(ratio - 0.5) <= 0.02,
             correction: 1 / ratio };
  }
  // How a sheet drawn for one paper size comes out on another, fit to page
  function sheetFit(drawnW, drawnH, pageW, pageH) {
    var a = [more(drawnW, "drawn width"), more(drawnH, "drawn height")].sort(function (x, y) { return x - y; });
    var b = [more(pageW, "page width"), more(pageH, "page height")].sort(function (x, y) { return x - y; });
    var f = Math.min(b[0] / a[0], b[1] / a[1]);
    return { factor: f, at_scale: Math.abs(f - 1) <= 0.02 };
  }
  // the nearest scale in T.SCALES to a paper-inches-per-foot value
  function nearestScale(inPerFt) {
    var best = null;
    T.SCALES.forEach(function (s) {
      var d = Math.abs(Math.log(s[1] / inPerFt));
      if (!best || d < best.d) best = { label: s[0], value: s[1], d: d };
    });
    return best && best.d <= Math.log(1.02) ? best : null;
  }
  // "2-1/2", "2 1/2", "2.5", "5/8"
  function parseLength(text) {
    var s = String(text).trim().replace(/["\u2033]/g, "");
    var m = s.match(/^(\d+(?:\.\d+)?)?(?:[\s-]+)?(?:(\d+)\/(\d+))?$/);
    if (!s || !m || (!m[1] && !m[2])) return NaN;
    var v = m[1] ? parseFloat(m[1]) : 0;
    if (m[2]) { if (+m[3] === 0) return NaN; v += +m[2] / +m[3]; }
    return v;
  }

  var api = { T: T, concreteCf: concreteCf, concrete: concrete, concreteBags: concreteBags,
              drywall: drywall, fillLimit: fillLimit, conduitFill: conduitFill,
              markupMargin: markupMargin, markupToMargin: markupToMargin,
              marginToMarkup: marginToMarkup, scaleCheck: scaleCheck, sheetFit: sheetFit,
              nearestScale: nearestScale, parseLength: parseLength };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.QC = api;
})(this);
