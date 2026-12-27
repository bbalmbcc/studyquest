/**
 * Reference Diagrams Math Complete Module
 * 数学Ⅰ・A・Ⅱ・B・C 全単元網羅・補完用 レスポンシブ・高コントラスト SVG 図解（計 12 件）
 * ライト（Ocean Glass）・ダーク（Abyss）両テーマの --diag-* CSS 変数に完全追従し、
 * 全テキスト 12px 以上・背景ハロー (.svg-halo)・角丸ピル (.svg-label-pill) で重なりを防止する。
 * （対象：数学Ⅰ・A・Ⅱ・B・C のみ）
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    var api = factory();
    root.RefDiagramsMathComplete = api;
    if (root.RefDiagrams && typeof root.RefDiagrams.register === 'function') {
      if (root.RefDiagrams.register.length >= 2) {
        Object.keys(api.DIAGRAMS).forEach(function (id) {
          root.RefDiagrams.register(id, api.DIAGRAMS[id]);
        });
      } else {
        root.RefDiagrams.register(api.DIAGRAMS);
      }
    }
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  var D = {
    axis: 'var(--diag-axis, var(--text-sub))',
    grid: 'var(--diag-grid, var(--border-color))',
    curve: 'var(--diag-curve, var(--brand-primary))',
    accent: 'var(--diag-accent, var(--brand-accent))',
    warn: 'var(--diag-warn, var(--status-review))',
    ok: 'var(--diag-ok, var(--status-correct))',
    bad: 'var(--diag-bad, var(--status-wrong))',
    text: 'var(--diag-text, var(--text-main))',
    sub: 'var(--diag-text-sub, var(--text-sub))',
    halo: 'var(--diag-halo, var(--bg-surface))',
    pillBg: 'var(--diag-pill-bg, var(--bg-surface))',
    pillBorder: 'var(--diag-pill-border, var(--border-color))'
  };

  var FONT_FAMILY = "system-ui, -apple-system, 'Hiragino Sans', 'Meiryo', 'Noto Sans JP', sans-serif";

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function arrowDefs(id) {
    var roles = [
      ['axis', D.axis],
      ['curve', D.curve],
      ['accent', D.accent],
      ['ok', D.ok],
      ['warn', D.warn],
      ['bad', D.bad]
    ];
    return (
      '<defs>' +
      roles.map(function (r) {
        return (
          '<marker id="arr-' + id + '-' + r[0] + '" viewBox="0 0 10 10" refX="8" refY="5" ' +
          'markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + r[1] + '"/>' +
          '</marker>'
        );
      }).join('') +
      '</defs>'
    );
  }

  function wrapSvg(id, ariaLabel, body, vb) {
    var viewBox = vb || '0 0 560 295';
    return (
      '<svg class="ref-diagram-svg" viewBox="' + viewBox + '" width="100%" preserveAspectRatio="xMidYMid meet" ' +
      'style="font-family:' + FONT_FAMILY + ';" role="img" aria-label="' + esc(ariaLabel) + '" xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  function halo(x, y, text, opts) {
    var o = typeof opts === 'string' ? { fill: opts } : (opts || {});
    var fs = Math.max(12, o.size || 12.5);
    var fill = o.fill || D.text;
    var anchor = o.anchor || 'middle';
    var weight = o.weight || '700';
    return (
      '<text class="svg-halo" x="' + Number(x).toFixed(1) + '" y="' + Number(y).toFixed(1) + '" ' +
      'fill="' + fill + '" stroke="' + D.halo + '" stroke-width="4.5" stroke-linejoin="round" ' +
      'paint-order="stroke fill" font-size="' + fs + '" font-weight="' + weight + '" text-anchor="' + anchor + '">' +
      esc(text) + '</text>'
    );
  }

  function overbar(x1, x2, y, color, sw) {
    return (
      '<line x1="' + Number(x1).toFixed(1) + '" y1="' + Number(y).toFixed(1) + '" ' +
      'x2="' + Number(x2).toFixed(1) + '" y2="' + Number(y).toFixed(1) + '" ' +
      'stroke="' + color + '" stroke-width="' + (sw || 1.45) + '" stroke-linecap="round"/>'
    );
  }

  function pill(x, y, w, h, text, stroke, fillText, fontSize) {
    var fs = Math.max(12, fontSize || 12);
    var cx = (x + w / 2).toFixed(1);
    var cy = (y + h / 2 + fs * 0.35).toFixed(1);
    return (
      '<g class="svg-label-pill">' +
      '<rect class="svg-label-pill-rect" x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" ' +
      'width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="7" ' +
      'fill="' + D.pillBg + '" stroke="' + (stroke || D.pillBorder) + '" stroke-width="1.3"/>' +
      '<text class="svg-label-pill-text" x="' + cx + '" y="' + cy + '" ' +
      'fill="' + (fillText || D.text) + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' +
      esc(text) + '</text>' +
      '</g>'
    );
  }

  function panel(x, y, w, h, strokeColor) {
    return (
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="12" ' +
      'fill="' + D.pillBg + '" fill-opacity="0.45" stroke="' + (strokeColor || D.grid) + '" stroke-width="1.2"/>'
    );
  }

  function samplePath(fn, tMin, tMax, steps) {
    var pts = [];
    for (var i = 0; i <= steps; i++) {
      var t = tMin + (tMax - tMin) * (i / steps);
      var p = fn(t);
      if (isFinite(p[0]) && isFinite(p[1])) {
        pts.push((pts.length === 0 ? 'M ' : 'L ') + p[0].toFixed(1) + ' ' + p[1].toFixed(1));
      }
    }
    return pts.join(' ');
  }

  // =========================================================================
  // 1. 既存 math-ext-trig-geom-tricks 用
  // 角の二等分線定理・円内接四角形・3直角四面体
  // =========================================================================
  function svgGeomTricks() {
    var id = 'math-comp-diag-geom-tricks';
    var body =
      // 左パネル: 角の二等分線
      panel(12, 16, 172, 263, D.curve) +
      pill(26, 26, 144, 26, '角の二等分線', D.curve, D.curve, 12.5) +
      '<polygon points="94,76 38,198 156,198" fill="' + D.curve + '" fill-opacity="0.09" stroke="' + D.axis + '" stroke-width="1.9"/>' +
      '<line x1="94" y1="76" x2="88" y2="198" stroke="' + D.warn + '" stroke-width="2.4"/>' +
      '<circle cx="94" cy="76" r="3.4" fill="' + D.text + '"/>' +
      '<circle cx="38" cy="198" r="3.2" fill="' + D.text + '"/>' +
      '<circle cx="156" cy="198" r="3.2" fill="' + D.text + '"/>' +
      '<circle cx="88" cy="198" r="3.4" fill="' + D.warn + '"/>' +
      // 等角弧マーク
      '<path d="M 84 96 A 22 22 0 0 0 92 98" fill="none" stroke="' + D.warn + '" stroke-width="1.7"/>' +
      '<path d="M 93 98 A 22 22 0 0 0 103 95" fill="none" stroke="' + D.warn + '" stroke-width="1.7"/>' +
      halo(94, 69, 'A', { size: 12.5 }) +
      halo(27, 206, 'B', { size: 12.5 }) +
      halo(168, 206, 'C', { size: 12.5 }) +
      halo(88, 217, 'D', { fill: D.warn, size: 12.5 }) +
      halo(54, 136, 'a', { fill: D.curve, size: 12.5 }) +
      halo(137, 136, 'b', { fill: D.curve, size: 12.5 }) +
      halo(62, 214, 'c', { fill: D.sub, size: 12 }) +
      halo(123, 214, 'd', { fill: D.sub, size: 12 }) +
      pill(20, 232, 156, 36, 'AD = √(ab − cd)', D.warn, D.text, 12) +

      // 中パネル: 円に内接する四角形（トレミー・ブラーマグプタ）
      panel(194, 16, 172, 263, D.accent) +
      pill(208, 26, 144, 26, '円内接四角形', D.accent, D.accent, 12.5) +
      '<circle cx="280" cy="142" r="64" fill="' + D.accent + '" fill-opacity="0.06" stroke="' + D.accent + '" stroke-width="1.9"/>' +
      '<polygon points="242,90 330,101 325,190 226,178" fill="' + D.ok + '" fill-opacity="0.10" stroke="' + D.axis + '" stroke-width="1.9"/>' +
      '<line x1="242" y1="90" x2="325" y2="190" stroke="' + D.ok + '" stroke-width="1.7" stroke-dasharray="5,3"/>' +
      '<line x1="330" y1="101" x2="226" y2="178" stroke="' + D.curve + '" stroke-width="1.7" stroke-dasharray="5,3"/>' +
      '<circle cx="242" cy="90" r="3.2" fill="' + D.text + '"/>' +
      '<circle cx="330" cy="101" r="3.2" fill="' + D.text + '"/>' +
      '<circle cx="325" cy="190" r="3.2" fill="' + D.text + '"/>' +
      '<circle cx="226" cy="178" r="3.2" fill="' + D.text + '"/>' +
      halo(232, 81, 'A', { size: 12.5 }) +
      halo(342, 95, 'B', { size: 12.5 }) +
      halo(337, 201, 'C', { size: 12.5 }) +
      halo(213, 187, 'D', { size: 12.5 }) +
      halo(280, 223, '対角の和 180°', { fill: D.accent, size: 12 }) +
      pill(198, 232, 164, 36, 'AC·BD=AB·DC+AD·BC', D.accent, D.text, 12) +

      // 右パネル: 3直角四面体
      panel(376, 16, 172, 263, D.ok) +
      pill(390, 26, 144, 26, '3直角四面体', D.ok, D.ok, 12.5) +
      '<polygon points="444,82 406,192 522,188" fill="' + D.ok + '" fill-opacity="0.11" stroke="' + D.ok + '" stroke-width="1.8"/>' +
      '<line x1="444" y1="164" x2="444" y2="82" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="444" y1="164" x2="406" y2="192" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="444" y1="164" x2="522" y2="188" stroke="' + D.axis + '" stroke-width="2"/>' +
      // 直角マーク
      '<polyline points="444,152 454,156 454,167" fill="none" stroke="' + D.sub + '" stroke-width="1.4"/>' +
      '<polyline points="434,171 444,174 453,167" fill="none" stroke="' + D.sub + '" stroke-width="1.4"/>' +
      // 垂線 h
      '<line x1="444" y1="164" x2="472" y2="148" stroke="' + D.bad + '" stroke-width="2.1" stroke-dasharray="4,3"/>' +
      '<circle cx="444" cy="164" r="3.4" fill="' + D.text + '"/>' +
      '<circle cx="472" cy="148" r="3.2" fill="' + D.bad + '"/>' +
      halo(429, 158, 'O', { size: 12.5 }) +
      halo(444, 72, 'A', { size: 12.5 }) +
      halo(395, 200, 'B', { size: 12.5 }) +
      halo(534, 195, 'C', { size: 12.5 }) +
      halo(483, 145, 'h', { fill: D.bad, size: 12.5 }) +
      halo(463, 219, 'S² = S₁²+S₂²+S₃²', { fill: D.ok, size: 12 }) +
      pill(384, 232, 156, 36, '1/h²=1/a²+1/b²+1/c²', D.ok, D.text, 12);

    return wrapSvg(id, '角の二等分線定理・円内接四角形・3直角四面体の図解', body);
  }

  // =========================================================================
  // 2. 既存 exp2-math-polyhedron-space 用
  // オイラーの多面体定理・正四面体・三垂線の定理
  // =========================================================================
  function svgPolyhedronSpace() {
    var id = 'math-comp-diag-polyhedron-space';
    var body =
      // 左: オイラーの多面体定理 & 正四面体
      panel(12, 16, 260, 263, D.curve) +
      pill(26, 26, 232, 26, 'オイラーの多面体定理 V−E+F=2', D.curve, D.curve, 12) +
      // 正四面体ワイヤーフレーム
      '<polygon points="94,78 44,160 122,175" fill="' + D.curve + '" fill-opacity="0.10" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<polygon points="94,78 122,175 152,140" fill="' + D.accent + '" fill-opacity="0.08" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="44" y1="160" x2="152" y2="140" stroke="' + D.sub + '" stroke-width="1.5" stroke-dasharray="5,3"/>' +
      '<line x1="94" y1="78" x2="106" y2="158" stroke="' + D.bad + '" stroke-width="1.9" stroke-dasharray="4,3"/>' +
      '<circle cx="94" cy="78" r="3.4" fill="' + D.text + '"/>' +
      '<circle cx="106" cy="158" r="3.2" fill="' + D.bad + '"/>' +
      halo(109, 132, 'h', { fill: D.bad, size: 12.5 }) +
      halo(94, 71, 'O', { size: 12 }) +
      halo(102, 194, '正四面体 h=(√6/3)a', { fill: D.text, size: 12 }) +
      // 右側の比較表（文字十分離隔）
      '<rect x="166" y="70" width="96" height="114" rx="8" fill="' + D.halo + '" stroke="' + D.grid + '" stroke-width="1.2"/>' +
      halo(214, 91, '正四: 4−6+4=2', { fill: D.curve, size: 12 }) +
      halo(214, 121, '立方: 8−12+6=2', { fill: D.ok, size: 12 }) +
      halo(214, 151, '正八: 6−12+8=2', { fill: D.accent, size: 12 }) +
      halo(214, 174, 'pF = qV = 2E', { fill: D.sub, size: 12 }) +
      pill(28, 224, 228, 38, 'V = (√2/12)a³（正四面体体積）', D.ok, D.text, 12) +

      // 右: 三垂線の定理
      panel(286, 16, 262, 263, D.warn) +
      pill(322, 26, 190, 26, '三垂線の定理（立体）', D.warn, D.warn, 12.5) +
      // 平面 α
      '<polygon points="310,202 364,142 528,142 486,202" fill="' + D.curve + '" fill-opacity="0.09" stroke="' + D.axis + '" stroke-width="1.7"/>' +
      halo(336, 194, 'α', { fill: D.curve, size: 13 }) +
      // 平面上の直線 l
      '<line x1="406" y1="208" x2="496" y2="146" stroke="' + D.accent + '" stroke-width="2.4"/>' +
      halo(512, 156, 'l', { fill: D.accent, size: 13 }) +
      // 点 P, O, H
      '<line x1="392" y1="80" x2="392" y2="174" stroke="' + D.ok + '" stroke-width="2.3"/>' +
      '<line x1="392" y1="174" x2="452" y2="176" stroke="' + D.ok + '" stroke-width="2.3"/>' +
      '<line x1="392" y1="80" x2="452" y2="176" stroke="' + D.bad + '" stroke-width="2.4"/>' +
      // 直角マーク
      '<polyline points="392,162 404,162 404,174" fill="none" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<polyline points="440,176 446,169 456,169" fill="none" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<circle cx="392" cy="80" r="3.8" fill="' + D.text + '"/>' +
      '<circle cx="392" cy="174" r="3.8" fill="' + D.ok + '"/>' +
      '<circle cx="452" cy="176" r="3.8" fill="' + D.bad + '"/>' +
      halo(376, 80, 'P', { size: 13 }) +
      halo(375, 179, 'O', { fill: D.ok, size: 13 }) +
      halo(468, 184, 'H', { fill: D.bad, size: 13 }) +
      halo(354, 122, 'PO⊥α', { fill: D.ok, size: 12 }) +
      halo(448, 118, 'PH⊥l', { fill: D.bad, size: 12.5 }) +
      pill(302, 224, 230, 38, 'PO⊥α かつ OH⊥l ⇒ PH⊥l', D.warn, D.text, 12);

    return wrapSvg(id, 'オイラーの多面体定理と三垂線の定理の図解', body);
  }

  // =========================================================================
  // 3. 既存 math-ext-trig-exp-log 用
  // 指数・対数関数と三角関数グラフ比較
  // =========================================================================
  function svgExpLogGraphs() {
    var id = 'math-comp-diag-exp-log-graphs';
    // 左パネル座標系: 原点 (122, 182), 1目盛 = 26px
    var ox = 122, oy = 182, s = 26;
    var expPath = samplePath(function (x) { return [ox + x * s, oy - Math.pow(2, x) * s]; }, -2.8, 2.05, 60);
    var logPath = samplePath(function (x) { return [ox + x * s, oy - (Math.log(x) / Math.LN2) * s]; }, 0.14, 4.9, 60);
    var yEqX = 'M ' + (ox - 62) + ' ' + (oy + 62) + ' L ' + (ox + 124) + ' ' + (oy - 124);

    // 右パネル三角関数: x∈[0, 2π], ox2=348, w=180, oy2=148, amp=46
    var ox2 = 348, oy2 = 148, tw = 180, amp = 46;
    var sinPath = samplePath(function (t) { return [ox2 + (t / (2 * Math.PI)) * tw, oy2 - Math.sin(t) * amp]; }, 0, 2 * Math.PI, 64);
    var cosPath = samplePath(function (t) { return [ox2 + (t / (2 * Math.PI)) * tw, oy2 - Math.cos(t) * amp]; }, 0, 2 * Math.PI, 64);

    var body =
      panel(12, 16, 294, 263, D.curve) +
      pill(26, 26, 266, 26, '指数・対数（直線 y=x 対称）', D.curve, D.curve, 12) +
      // 軸
      '<line x1="42" y1="' + oy + '" x2="286" y2="' + oy + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox + '" y1="238" x2="' + ox + '" y2="66" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<path d="' + yEqX + '" stroke="' + D.grid + '" stroke-width="1.6" stroke-dasharray="5,4" fill="none"/>' +
      '<path d="' + expPath + '" stroke="' + D.curve + '" stroke-width="2.6" fill="none"/>' +
      '<path d="' + logPath + '" stroke="' + D.accent + '" stroke-width="2.6" fill="none"/>' +
      '<circle cx="' + ox + '" cy="' + (oy - s) + '" r="3.6" fill="' + D.curve + '"/>' +
      '<circle cx="' + (ox + s) + '" cy="' + oy + '" r="3.6" fill="' + D.accent + '"/>' +
      halo(294, oy + 5, 'x', { fill: D.axis, size: 12 }) +
      halo(ox + 15, 72, 'y', { fill: D.axis, size: 12 }) +
      halo(ox - 24, oy - s - 2, '(0,1)', { fill: D.curve, size: 12 }) +
      halo(ox + s + 10, oy + 19, '(1,0)', { fill: D.accent, size: 12 }) +
      halo(222, 92, 'y = 2ˣ', { fill: D.curve, size: 12.5 }) +
      halo(258, 152, 'y = log₂ x', { fill: D.accent, size: 12.5 }) +
      halo(64, 240, 'y=x', { fill: D.sub, size: 12 }) +
      pill(26, 245, 266, 26, '単調増加・漸近線あり（x軸 / y軸）', D.grid, D.sub, 12) +

      panel(320, 16, 228, 263, D.ok) +
      pill(334, 26, 200, 26, '三角関数（周期・有界）', D.ok, D.ok, 12) +
      '<line x1="336" y1="' + oy2 + '" x2="536" y2="' + oy2 + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox2 + '" y1="224" x2="' + ox2 + '" y2="74" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox2 + '" y1="' + (oy2 - amp) + '" x2="528" y2="' + (oy2 - amp) + '" stroke="' + D.grid + '" stroke-width="1.1" stroke-dasharray="4,4"/>' +
      '<line x1="' + ox2 + '" y1="' + (oy2 + amp) + '" x2="528" y2="' + (oy2 + amp) + '" stroke="' + D.grid + '" stroke-width="1.1" stroke-dasharray="4,4"/>' +
      '<path d="' + sinPath + '" stroke="' + D.ok + '" stroke-width="2.6" fill="none"/>' +
      '<path d="' + cosPath + '" stroke="' + D.warn + '" stroke-width="2.2" stroke-dasharray="6,3" fill="none"/>' +
      halo(336, oy2 - amp + 4, '1', { fill: D.sub, size: 12 }) +
      halo(334, oy2 + amp + 4, '−1', { fill: D.sub, size: 12 }) +
      halo(ox2 + tw, oy2 + 19, '2π', { fill: D.sub, size: 12 }) +
      halo(398, 86, 'sin x', { fill: D.ok, size: 12.5 }) +
      halo(488, 86, 'cos x', { fill: D.warn, size: 12.5 }) +
      pill(334, 245, 200, 26, '周期 2π・値域 [−1, 1]', D.ok, D.text, 12);

    return wrapSvg(id, '指数関数・対数関数と三角関数のグラフ比較図', body);
  }

  // =========================================================================
  // 4. 既存 math-ext-data-analysis 用
  // 箱ひげ図・四分位範囲・外れ値判定
  // =========================================================================
  function svgBoxplotOutlier() {
    var id = 'math-comp-diag-boxplot-outlier';
    // 数直線 x: 40..520 (0..100 -> 4.8px/unit)
    var sx = function (v) { return 40 + v * 4.8; };
    var by = 136;
    var q1 = 30, q2 = 46, q3 = 60, iqr = q3 - q1; // 30
    var minV = 12, maxV = 78, outV = 96;
    var lowF = 0, highF = 90; // Q1-1.5*30 は本来負なので視覚上サンプル値 10 と 88? 正しく整合させよう！
    // 整合数値: Q1=36, Q2=46, Q3=54 -> IQR=18, 1.5*IQR=27 -> 下境界=9, 上境界=81, 最小=16, 最大=76, 外れ値=94
    q1 = 36; q2 = 46; q3 = 54; iqr = 18;
    lowF = q1 - 1.5 * iqr; // 9
    highF = q3 + 1.5 * iqr; // 81
    minV = 16; maxV = 76; outV = 94;

    var ticks = [0, 20, 40, 60, 80, 100];
    var tickSvg = ticks.map(function (t) {
      var x = sx(t);
      return (
        '<line x1="' + x + '" y1="208" x2="' + x + '" y2="217" stroke="' + D.axis + '" stroke-width="1.5"/>' +
        '<text x="' + x + '" y="233" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">' + t + '</text>'
      );
    }).join('');

    var body =
      panel(12, 14, 536, 266, D.grid) +
      pill(160, 24, 240, 26, '箱ひげ図・IQR・外れ値判定', D.curve, D.curve, 12.5) +
      // 外れ値境界フェンス
      '<line x1="' + sx(lowF) + '" y1="78" x2="' + sx(lowF) + '" y2="208" stroke="' + D.bad + '" stroke-width="1.6" stroke-dasharray="5,4"/>' +
      '<line x1="' + sx(highF) + '" y1="78" x2="' + sx(highF) + '" y2="208" stroke="' + D.bad + '" stroke-width="1.6" stroke-dasharray="5,4"/>' +
      // 外れ値ゾーン淡塗り
      '<rect x="' + sx(highF) + '" y="86" width="' + (sx(100) - sx(highF)) + '" height="104" fill="' + D.bad + '" fill-opacity="0.10" rx="6"/>' +
      // ひげ
      '<line x1="' + sx(minV) + '" y1="' + by + '" x2="' + sx(q1) + '" y2="' + by + '" stroke="' + D.axis + '" stroke-width="2.4"/>' +
      '<line x1="' + sx(minV) + '" y1="' + (by - 16) + '" x2="' + sx(minV) + '" y2="' + (by + 16) + '" stroke="' + D.axis + '" stroke-width="2.4"/>' +
      '<line x1="' + sx(q3) + '" y1="' + by + '" x2="' + sx(maxV) + '" y2="' + by + '" stroke="' + D.axis + '" stroke-width="2.4"/>' +
      '<line x1="' + sx(maxV) + '" y1="' + (by - 16) + '" x2="' + sx(maxV) + '" y2="' + (by + 16) + '" stroke="' + D.axis + '" stroke-width="2.4"/>' +
      // 箱
      '<rect x="' + sx(q1) + '" y="' + (by - 28) + '" width="' + (sx(q3) - sx(q1)) + '" height="56" rx="4" ' +
      'fill="' + D.curve + '" fill-opacity="0.20" stroke="' + D.curve + '" stroke-width="2.4"/>' +
      '<line x1="' + sx(q2) + '" y1="' + (by - 28) + '" x2="' + sx(q2) + '" y2="' + (by + 28) + '" stroke="' + D.warn + '" stroke-width="3"/>' +
      // 外れ値プロット
      '<circle cx="' + sx(outV) + '" cy="' + by + '" r="6" fill="' + D.bad + '" stroke="' + D.halo + '" stroke-width="2"/>' +
      // IQR 両矢印
      '<line x1="' + sx(q1) + '" y1="78" x2="' + sx(q3) + '" y2="78" stroke="' + D.curve + '" stroke-width="2" ' +
      'marker-start="url(#arr-' + id + '-curve)" marker-end="url(#arr-' + id + '-curve)"/>' +
      halo((sx(q1) + sx(q3)) / 2, 69, 'IQR = Q₃ − Q₁ = 18', { fill: D.curve, size: 12 }) +
      // 各指標ラベル
      halo(sx(minV), by + 40, '最小', { fill: D.sub, size: 12 }) +
      halo(sx(q1), by + 44, 'Q₁=36', { fill: D.curve, size: 12 }) +
      halo(sx(q2), by - 35, 'Q₂', { fill: D.warn, size: 12 }) +
      halo(sx(q3), by + 44, 'Q₃=54', { fill: D.curve, size: 12 }) +
      halo(sx(maxV), by + 40, '最大', { fill: D.sub, size: 12 }) +
      halo(sx(outV) - 2, by - 16, '外れ値', { fill: D.bad, size: 12 }) +
      // 数直線
      '<line x1="36" y1="208" x2="528" y2="208" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      tickSvg +
      // 下部境界式
      pill(26, 245, 226, 28, '下限：Q₁ − 1.5×IQR = 9', D.bad, D.text, 12) +
      pill(304, 245, 232, 28, '上限：Q₃ + 1.5×IQR = 81', D.bad, D.text, 12);

    return wrapSvg(id, '箱ひげ図と四分位範囲 IQR および外れ値判定基準の図解', body);
  }

  // =========================================================================
  // 5. 既存 math-exp-bc-regression-matrix 用
  // 散布図・回帰直線・残差
  // =========================================================================
  function svgRegression() {
    var id = 'math-comp-diag-regression';
    // 実データ（x∈[1,8], y∈[1,8]）で最小二乗法を厳密計算
    var pts = [
      [1.2, 2.0], [2.1, 2.6], [2.9, 4.1], [4.0, 4.0],
      [4.8, 5.6], [5.8, 5.1], [6.6, 6.9], [7.4, 7.1]
    ];
    var n = pts.length, sx = 0, sy = 0;
    pts.forEach(function (p) { sx += p[0]; sy += p[1]; });
    var mx = sx / n, my = sy / n;
    var sxx = 0, sxy = 0;
    pts.forEach(function (p) {
      sxx += (p[0] - mx) * (p[0] - mx);
      sxy += (p[0] - mx) * (p[1] - my);
    });
    var a = sxy / sxx;
    var b = my - a * mx;
    var px = function (x) { return 48 + x * 39; };
    var py = function (y) { return 244 - y * 24; };

    var dots = pts.map(function (p) {
      return '<circle cx="' + px(p[0]).toFixed(1) + '" cy="' + py(p[1]).toFixed(1) + '" r="4.6" fill="' + D.curve + '" stroke="' + D.halo + '" stroke-width="1.6"/>';
    }).join('');

    // 残差を表示する代表2点 (index 2 と 5)
    var resIdx = [2, 5];
    var residuals = resIdx.map(function (k) {
      var p = pts[k];
      var yHat = a * p[0] + b;
      return (
        '<line x1="' + px(p[0]).toFixed(1) + '" y1="' + py(p[1]).toFixed(1) + '" ' +
        'x2="' + px(p[0]).toFixed(1) + '" y2="' + py(yHat).toFixed(1) + '" ' +
        'stroke="' + D.bad + '" stroke-width="2.4" stroke-dasharray="4,2"/>'
      );
    }).join('');

    var body =
      panel(12, 16, 358, 263, D.curve) +
      pill(26, 26, 240, 26, '散布図・回帰直線・残差', D.curve, D.curve, 12.5) +
      // 軸
      '<line x1="42" y1="244" x2="352" y2="244" stroke="' + D.axis + '" stroke-width="1.7" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="48" y1="252" x2="48" y2="62" stroke="' + D.axis + '" stroke-width="1.7" marker-end="url(#arr-' + id + '-axis)"/>' +
      // 重心の補助破線
      '<line x1="' + px(mx).toFixed(1) + '" y1="244" x2="' + px(mx).toFixed(1) + '" y2="' + py(my).toFixed(1) + '" stroke="' + D.grid + '" stroke-width="1.3" stroke-dasharray="4,3"/>' +
      '<line x1="48" y1="' + py(my).toFixed(1) + '" x2="' + px(mx).toFixed(1) + '" y2="' + py(my).toFixed(1) + '" stroke="' + D.grid + '" stroke-width="1.3" stroke-dasharray="4,3"/>' +
      // 回帰直線
      '<line x1="' + px(0.6).toFixed(1) + '" y1="' + py(a * 0.6 + b).toFixed(1) + '" ' +
      'x2="' + px(7.8).toFixed(1) + '" y2="' + py(a * 7.8 + b).toFixed(1) + '" ' +
      'stroke="' + D.warn + '" stroke-width="2.8"/>' +
      residuals + dots +
      // 重心 (x̄, ȳ) — 結合マクロン U+0304 を使わず SVG <line> でオーバーバーを描画
      '<circle cx="' + px(mx).toFixed(1) + '" cy="' + py(my).toFixed(1) + '" r="6" fill="' + D.ok + '" stroke="' + D.halo + '" stroke-width="2"/>' +
      halo(px(mx), 263, 'x', { fill: D.ok, size: 12.5 }) +
      overbar(px(mx) - 3.8, px(mx) + 3.8, 253.0, D.ok, 1.5) +
      halo(34, py(my) + 4, 'y', { fill: D.ok, size: 12.5 }) +
      overbar(30.2, 37.8, py(my) - 6.2, D.ok, 1.5) +
      halo(px(pts[2][0]) - 26, py(pts[2][1]) + 10, '残差 eᵢ', { fill: D.bad, size: 12 }) +
      halo(px(pts[5][0]) + 28, py(pts[5][1]) + 4, '残差 eᵢ', { fill: D.bad, size: 12 }) +
      '<line x1="158" y1="90" x2="' + (px(mx) - 6).toFixed(1) + '" y2="' + (py(my) - 4).toFixed(1) + '" stroke="' + D.ok + '" stroke-width="1.3" stroke-dasharray="3,2"/>' +
      halo(116, 94, '重心 (x, y)', { fill: D.ok, size: 12 }) +
      overbar(119.8, 126.4, 84.0, D.ok, 1.35) +
      overbar(131.9, 138.5, 84.0, D.ok, 1.35) +
      halo(318, py(a * 7.2 + b) - 22, 'y = ax + b', { fill: D.warn, size: 12.5 }) +
      halo(354, 260, 'x', { fill: D.axis, size: 12 }) +
      halo(38, 66, 'y', { fill: D.axis, size: 12 }) +

      // 右カード
      panel(382, 16, 166, 263, D.warn) +
      pill(394, 28, 142, 26, '最小二乗法の公式', D.warn, D.warn, 12) +
      pill(394, 72, 142, 46, '傾き a = sₓᵧ / sₓ²', D.curve, D.text, 12) +
      pill(394, 130, 142, 46, '切片 b = y − ax', D.ok, D.text, 12) +
      overbar(471.6, 478.2, 146.2, D.text, 1.35) +
      overbar(496.5, 503.1, 146.2, D.text, 1.35) +
      pill(394, 188, 142, 46, 'Σeᵢ² を最小化', D.bad, D.text, 12) +
      halo(465, 258, 'r² で当てはまり評価', { fill: D.sub, size: 12 });

    return wrapSvg(id, '散布図と最小二乗法による回帰直線および残差の図解', body);
  }

  // =========================================================================
  // 6. 新規 math-comp-logic-sets 用
  // ベン図（ド・モルガン）と必要十分 P ⊂ Q
  // =========================================================================
  function svgVennLogic() {
    var id = 'math-comp-diag-venn-logic';
    var body =
      // 左: ド・モルガン (A∪B)‾ = Ā∩B̄
      panel(12, 16, 260, 263, D.accent) +
      pill(26, 26, 232, 26, 'ド・モルガンの法則', D.accent, D.accent, 12.5) +
      '<rect x="30" y="66" width="224" height="148" rx="10" fill="' + D.accent + '" fill-opacity="0.14" stroke="' + D.axis + '" stroke-width="1.6"/>' +
      halo(46, 86, 'U', { fill: D.sub, size: 12.5 }) +
      '<circle cx="116" cy="142" r="46" fill="' + D.halo + '" stroke="' + D.curve + '" stroke-width="2.2"/>' +
      '<circle cx="168" cy="142" r="46" fill="' + D.halo + '" stroke="' + D.warn + '" stroke-width="2.2"/>' +
      // 重なり強調
      '<circle cx="116" cy="142" r="46" fill="' + D.curve + '" fill-opacity="0.10" stroke="none"/>' +
      '<circle cx="168" cy="142" r="46" fill="' + D.warn + '" fill-opacity="0.10" stroke="none"/>' +
      halo(94, 146, 'A', { fill: D.curve, size: 14 }) +
      halo(190, 146, 'B', { fill: D.warn, size: 14 }) +
      halo(142, 146, 'A∩B', { fill: D.text, size: 12 }) +
      halo(142, 204, '塗り領域 = (A∪B) = A∩B', { fill: D.accent, size: 12 }) +
      overbar(137.0, 166.5, 191.5, D.accent, 1.35) +
      overbar(180.8, 190.0, 191.5, D.accent, 1.35) +
      overbar(201.6, 209.7, 191.5, D.accent, 1.35) +
      pill(26, 232, 232, 34, '(A∩B) = A∪B も同様に成立', D.accent, D.text, 12) +
      overbar(70.3, 100.0, 240.9, D.text, 1.35) +
      overbar(113.9, 123.0, 240.9, D.text, 1.35) +
      overbar(134.6, 142.7, 240.9, D.text, 1.35) +

      // 右: 必要条件・十分条件
      panel(286, 16, 262, 263, D.ok) +
      pill(302, 26, 230, 26, '必要条件・十分条件（包含図）', D.ok, D.ok, 12) +
      '<ellipse cx="417" cy="136" rx="108" ry="62" fill="' + D.ok + '" fill-opacity="0.10" stroke="' + D.ok + '" stroke-width="2.2"/>' +
      '<ellipse cx="386" cy="140" rx="58" ry="38" fill="' + D.curve + '" fill-opacity="0.16" stroke="' + D.curve + '" stroke-width="2.2"/>' +
      halo(386, 136, 'P（十分）', { fill: D.curve, size: 12.5 }) +
      halo(386, 155, '元 p', { fill: D.curve, size: 12 }) +
      halo(482, 132, 'Q（必要）', { fill: D.ok, size: 12.5 }) +
      halo(482, 151, '先 q', { fill: D.ok, size: 12 }) +
      halo(417, 217, 'P ⊂ Q  ⇔  p ⇒ q が真', { fill: D.text, size: 12.5 }) +
      pill(302, 232, 230, 34, '対偶 ¬q ⇒ ¬p と真偽が一致', D.ok, D.text, 12);

    return wrapSvg(id, 'ド・モルガンの法則のベン図と必要条件・十分条件の包含図', body);
  }

  // =========================================================================
  // 7. 新規 math-comp-circle-tangents 用
  // 2円の位置関係・共通外接線・弦の長さ
  // =========================================================================
  function svgTwoCircles() {
    var id = 'math-comp-diag-two-circles';
    // 共通外接線を厳密幾何計算: O1=(92, 148), r1=52; O2=(242, 148), r2=30; d=150
    var x1 = 92, y1 = 148, r1 = 52;
    var x2 = 242, y2 = 148, r2 = 30;
    var d = x2 - x1;
    var sinT = (r1 - r2) / d;
    var cosT = Math.sqrt(1 - sinT * sinT);
    // 上側の接点 T1, T2（法線方向 (sinT, -cosT)）
    var tx1 = x1 + r1 * sinT, ty1 = y1 - r1 * cosT;
    var tx2 = x2 + r2 * sinT, ty2 = y2 - r2 * cosT;
    // O2 から O1T1 への垂線の足 K（長さ r1 - r2）
    var kx = x1 + (r1 - r2) * sinT, ky = y1 - (r1 - r2) * cosT;

    var body =
      panel(12, 16, 298, 263, D.curve) +
      pill(26, 26, 270, 26, '2円の共通外接線と中心間距離 d', D.curve, D.curve, 12) +
      '<circle cx="' + x1 + '" cy="' + y1 + '" r="' + r1 + '" fill="' + D.curve + '" fill-opacity="0.10" stroke="' + D.curve + '" stroke-width="2.1"/>' +
      '<circle cx="' + x2 + '" cy="' + y2 + '" r="' + r2 + '" fill="' + D.accent + '" fill-opacity="0.10" stroke="' + D.accent + '" stroke-width="2.1"/>' +
      // 共通外接線
      '<line x1="' + (tx1 - 14).toFixed(1) + '" y1="' + (ty1 - 14 * (ty2 - ty1) / (tx2 - tx1)).toFixed(1) + '" ' +
      'x2="' + (tx2 + 20).toFixed(1) + '" y2="' + (ty2 + 20 * (ty2 - ty1) / (tx2 - tx1)).toFixed(1) + '" ' +
      'stroke="' + D.warn + '" stroke-width="2.4"/>' +
      // 補助直角三角形 O1-K-O2
      '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + tx1.toFixed(1) + '" y2="' + ty1.toFixed(1) + '" stroke="' + D.curve + '" stroke-width="1.8"/>' +
      '<line x1="' + x2 + '" y1="' + y2 + '" x2="' + tx2.toFixed(1) + '" y2="' + ty2.toFixed(1) + '" stroke="' + D.accent + '" stroke-width="1.8"/>' +
      '<line x1="' + kx.toFixed(1) + '" y1="' + ky.toFixed(1) + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + D.ok + '" stroke-width="2" stroke-dasharray="5,3"/>' +
      '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + D.axis + '" stroke-width="1.9"/>' +
      '<circle cx="' + x1 + '" cy="' + y1 + '" r="3.4" fill="' + D.text + '"/>' +
      '<circle cx="' + x2 + '" cy="' + y2 + '" r="3.4" fill="' + D.text + '"/>' +
      '<circle cx="' + tx1.toFixed(1) + '" cy="' + ty1.toFixed(1) + '" r="3.4" fill="' + D.warn + '"/>' +
      '<circle cx="' + tx2.toFixed(1) + '" cy="' + ty2.toFixed(1) + '" r="3.4" fill="' + D.warn + '"/>' +
      halo(x1 - 12, y1 + 18, 'O₁', { size: 12 }) +
      halo(x2 + 12, y2 + 18, 'O₂', { size: 12 }) +
      halo(tx1 - 10, ty1 - 10, 'T₁', { fill: D.warn, size: 12 }) +
      halo(tx2 + 12, ty2 - 10, 'T₂', { fill: D.warn, size: 12 }) +
      halo(74, 122, 'r', { fill: D.curve, size: 12 }) +
      halo(260, 132, "r'", { fill: D.accent, size: 12 }) +
      halo((x1 + x2) / 2, y1 + 19, 'd', { fill: D.axis, size: 12.5 }) +
      halo(161, 219, '離(4) 外接(3) 交(2) 内接(1) 内(0)', { fill: D.sub, size: 12 }) +
      pill(26, 234, 270, 32, '外接線長 = √(d² − (r − r\')²)', D.warn, D.text, 12) +

      // 右: 弦の長さ
      panel(322, 16, 226, 263, D.ok) +
      pill(340, 26, 190, 26, '円の弦の長さと接線', D.ok, D.ok, 12.5) +
      '<circle cx="435" cy="136" r="64" fill="' + D.ok + '" fill-opacity="0.08" stroke="' + D.ok + '" stroke-width="2.1"/>' +
      // 弦 AB: y=170 -> dy=34, dx=sqrt(64^2-34^2)=54.2
      '<line x1="364" y1="170" x2="506" y2="170" stroke="' + D.bad + '" stroke-width="2.6"/>' +
      '<line x1="435" y1="136" x2="435" y2="170" stroke="' + D.warn + '" stroke-width="2" stroke-dasharray="4,3"/>' +
      '<line x1="435" y1="136" x2="489.2" y2="170" stroke="' + D.curve + '" stroke-width="2.2"/>' +
      '<polyline points="435,160 445,160 445,170" fill="none" stroke="' + D.warn + '" stroke-width="1.4"/>' +
      '<circle cx="435" cy="136" r="3.4" fill="' + D.text + '"/>' +
      '<circle cx="380.8" cy="170" r="3.4" fill="' + D.bad + '"/>' +
      '<circle cx="489.2" cy="170" r="3.4" fill="' + D.bad + '"/>' +
      halo(435, 123, 'O', { size: 12.5 }) +
      halo(422, 157, 'd', { fill: D.warn, size: 12 }) +
      halo(472, 146, 'r', { fill: D.curve, size: 12 }) +
      halo(367, 186, 'A', { fill: D.bad, size: 12 }) +
      halo(503, 186, 'B', { fill: D.bad, size: 12 }) +
      halo(435, 217, '接線公式: x₁x + y₁y = r²', { fill: D.sub, size: 12 }) +
      pill(338, 234, 194, 32, '弦 L = 2√(r² − d²)', D.bad, D.text, 12.5);

    return wrapSvg(id, '2円の共通外接線の長さと円の弦の長さの図解', body);
  }

  // =========================================================================
  // 8. 新規 math-comp-trig-graphs 用
  // 扇形 l=rθ と三角関数グラフ移動 y=2sin(2x-π/2)
  // =========================================================================
  function svgTrigGraphs() {
    var id = 'math-comp-diag-trig-graphs';
    // 左: 扇形中心 (44, 174), r=92, θ=52°
    var cx = 44, cy = 174, rad = 92, deg = 52 * Math.PI / 180;
    var ax = cx + rad, ay = cy;
    var bx = cx + rad * Math.cos(deg), by = cy - rad * Math.sin(deg);

    // 右: グラフ移動 x∈[0, 2π], ox=216, w=300, oy=150, amp=36 -> y=1.5*sin(2x-π/2) は amp=54
    var ox = 216, oy = 150, w = 298, unitA = 36;
    var baseSin = samplePath(function (t) { return [ox + (t / (2 * Math.PI)) * w, oy - Math.sin(t) * unitA]; }, 0, 2 * Math.PI, 80);
    var movedSin = samplePath(function (t) { return [ox + (t / (2 * Math.PI)) * w, oy - 1.55 * Math.sin(2 * t - Math.PI / 2) * unitA]; }, 0, 2 * Math.PI, 100);
    // 1周期 [π/4, 5π/4]
    var px1 = ox + (0.25 / 2) * w;
    var px2 = ox + (1.25 / 2) * w;

    var body =
      panel(12, 16, 170, 263, D.accent) +
      pill(26, 26, 142, 26, '弧度法と扇形', D.accent, D.accent, 12.5) +
      '<path d="M ' + cx + ' ' + cy + ' L ' + ax + ' ' + ay + ' A ' + rad + ' ' + rad + ' 0 0 0 ' + bx.toFixed(1) + ' ' + by.toFixed(1) + ' Z" ' +
      'fill="' + D.accent + '" fill-opacity="0.16" stroke="' + D.accent + '" stroke-width="2.2"/>' +
      '<path d="M ' + (cx + 28) + ' ' + cy + ' A 28 28 0 0 0 ' + (cx + 28 * Math.cos(deg)).toFixed(1) + ' ' + (cy - 28 * Math.sin(deg)).toFixed(1) + '" fill="none" stroke="' + D.warn + '" stroke-width="2"/>' +
      halo(cx + 42, cy - 12, 'θ', { fill: D.warn, size: 13 }) +
      halo(cx + 48, cy + 19, 'r', { fill: D.curve, size: 12.5 }) +
      halo(bx + 36, by + 18, 'l = rθ', { fill: D.accent, size: 12.5 }) +
      halo(cx + 46, cy - 30, 'S', { fill: D.ok, size: 13 }) +
      pill(22, 210, 150, 28, 'S = ½r²θ = ½rl', D.ok, D.text, 12) +
      pill(22, 244, 150, 26, 'π [rad] = 180°', D.grid, D.sub, 12) +

      panel(196, 16, 352, 263, D.curve) +
      pill(216, 26, 312, 26, 'y = 2 sin(2x − π/2) の振幅・周期・移動', D.curve, D.curve, 12) +
      '<line x1="208" y1="' + oy + '" x2="532" y2="' + oy + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox + '" y1="226" x2="' + ox + '" y2="68" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<path d="' + baseSin + '" stroke="' + D.sub + '" stroke-width="1.8" stroke-dasharray="5,4" fill="none"/>' +
      '<path d="' + movedSin + '" stroke="' + D.curve + '" stroke-width="2.6" fill="none"/>' +
      // 1周期表示バー
      '<line x1="' + px1.toFixed(1) + '" y1="80" x2="' + px2.toFixed(1) + '" y2="80" stroke="' + D.warn + '" stroke-width="2" ' +
      'marker-start="url(#arr-' + id + '-warn)" marker-end="url(#arr-' + id + '-warn)"/>' +
      '<line x1="' + px1.toFixed(1) + '" y1="80" x2="' + px1.toFixed(1) + '" y2="' + oy + '" stroke="' + D.warn + '" stroke-width="1.2" stroke-dasharray="3,3"/>' +
      '<line x1="' + px2.toFixed(1) + '" y1="80" x2="' + px2.toFixed(1) + '" y2="' + oy + '" stroke="' + D.warn + '" stroke-width="1.2" stroke-dasharray="3,3"/>' +
      halo((px1 + px2) / 2, 72, '周期 π', { fill: D.warn, size: 12 }) +
      halo(px1, oy + 20, '+π/4', { fill: D.warn, size: 12 }) +
      halo(ox + w, oy + 20, '2π', { fill: D.sub, size: 12 }) +
      halo(ox + w - 42, oy - 48, '基準 sin x', { fill: D.sub, size: 12 }) +
      pill(216, 236, 312, 30, '2でくくる: y = 2 sin{2(x − π/4)}', D.curve, D.text, 12);

    return wrapSvg(id, '扇形の弧長・面積と三角関数グラフの振幅・周期・平行移動図', body);
  }

  // =========================================================================
  // 9. 新規 math-comp-exp-log-ineq 用
  // 対数不等式の底 a>1 vs 0<a<1（不等号反転と真数条件）
  // =========================================================================
  function svgExpLogIneq() {
    var id = 'math-comp-diag-exp-log-ineq';
    // 左: a > 1 (y = log2 x), ox=52, oy=160, sx=44, sy=38
    var ox1 = 52, oy1 = 160, sx1 = 44, sy1 = 38;
    var pUp = samplePath(function (x) { return [ox1 + x * sx1, oy1 - (Math.log(x) / Math.LN2) * sy1]; }, 0.25, 4.4, 60);
    var lx1 = 1.6, lx2 = 3.6;

    // 右: 0 < a < 1 (y = log_{1/2} x), ox=326, oy=160
    var ox2 = 326, oy2 = 160;
    var pDn = samplePath(function (x) { return [ox2 + x * sx1, oy2 + (Math.log(x) / Math.LN2) * sy1]; }, 0.25, 4.4, 60);

    var body =
      // 左パネル a > 1
      panel(12, 16, 260, 263, D.ok) +
      pill(26, 26, 232, 26, '底 a > 1：単調増加（向き保持）', D.ok, D.ok, 12) +
      '<line x1="32" y1="' + oy1 + '" x2="258" y2="' + oy1 + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox1 + '" y1="226" x2="' + ox1 + '" y2="62" stroke="' + D.bad + '" stroke-width="2" stroke-dasharray="5,3"/>' +
      '<path d="' + pUp + '" stroke="' + D.ok + '" stroke-width="2.7" fill="none"/>' +
      // x1, x2 点
      '<circle cx="' + (ox1 + lx1 * sx1).toFixed(1) + '" cy="' + (oy1 - Math.log2(lx1) * sy1).toFixed(1) + '" r="4.2" fill="' + D.ok + '"/>' +
      '<circle cx="' + (ox1 + lx2 * sx1).toFixed(1) + '" cy="' + (oy1 - Math.log2(lx2) * sy1).toFixed(1) + '" r="4.2" fill="' + D.ok + '"/>' +
      '<line x1="' + (ox1 + lx1 * sx1).toFixed(1) + '" y1="' + oy1 + '" x2="' + (ox1 + lx1 * sx1).toFixed(1) + '" y2="' + (oy1 - Math.log2(lx1) * sy1).toFixed(1) + '" stroke="' + D.grid + '" stroke-width="1.4" stroke-dasharray="3,3"/>' +
      '<line x1="' + (ox1 + lx2 * sx1).toFixed(1) + '" y1="' + oy1 + '" x2="' + (ox1 + lx2 * sx1).toFixed(1) + '" y2="' + (oy1 - Math.log2(lx2) * sy1).toFixed(1) + '" stroke="' + D.grid + '" stroke-width="1.4" stroke-dasharray="3,3"/>' +
      halo(ox1 + sx1, oy1 + 18, '1', { fill: D.sub, size: 12 }) +
      halo(ox1 + lx1 * sx1, oy1 + 18, 'M', { fill: D.ok, size: 12 }) +
      halo(ox1 + lx2 * sx1, oy1 + 18, 'N', { fill: D.ok, size: 12 }) +
      halo(ox1 + 26, 76, 'x>0', { fill: D.bad, size: 12 }) +
      halo(ox1 + lx2 * sx1 - 6, oy1 - Math.log2(lx2) * sy1 - 14, 'log N > log M', { fill: D.ok, size: 12 }) +
      pill(26, 234, 232, 32, 'logₐ M < logₐ N ⇔ 0 < M < N', D.ok, D.text, 12) +

      // 右パネル 0 < a < 1
      panel(286, 16, 262, 263, D.bad) +
      pill(300, 26, 234, 26, '0 < a < 1：単調減少（向き反転）', D.bad, D.bad, 12) +
      '<line x1="306" y1="' + oy2 + '" x2="534" y2="' + oy2 + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox2 + '" y1="226" x2="' + ox2 + '" y2="62" stroke="' + D.bad + '" stroke-width="2" stroke-dasharray="5,3"/>' +
      '<path d="' + pDn + '" stroke="' + D.bad + '" stroke-width="2.7" fill="none"/>' +
      '<circle cx="' + (ox2 + lx1 * sx1).toFixed(1) + '" cy="' + (oy2 + Math.log2(lx1) * sy1).toFixed(1) + '" r="4.2" fill="' + D.bad + '"/>' +
      '<circle cx="' + (ox2 + lx2 * sx1).toFixed(1) + '" cy="' + (oy2 + Math.log2(lx2) * sy1).toFixed(1) + '" r="4.2" fill="' + D.bad + '"/>' +
      '<line x1="' + (ox2 + lx1 * sx1).toFixed(1) + '" y1="' + oy2 + '" x2="' + (ox2 + lx1 * sx1).toFixed(1) + '" y2="' + (oy2 + Math.log2(lx1) * sy1).toFixed(1) + '" stroke="' + D.grid + '" stroke-width="1.4" stroke-dasharray="3,3"/>' +
      '<line x1="' + (ox2 + lx2 * sx1).toFixed(1) + '" y1="' + oy2 + '" x2="' + (ox2 + lx2 * sx1).toFixed(1) + '" y2="' + (oy2 + Math.log2(lx2) * sy1).toFixed(1) + '" stroke="' + D.grid + '" stroke-width="1.4" stroke-dasharray="3,3"/>' +
      halo(ox2 + sx1, oy2 - 11, '1', { fill: D.sub, size: 12 }) +
      halo(ox2 + lx1 * sx1, oy2 - 11, 'M', { fill: D.bad, size: 12 }) +
      halo(ox2 + lx2 * sx1, oy2 - 11, 'N', { fill: D.bad, size: 12 }) +
      halo(ox2 + 26, 76, 'x>0', { fill: D.bad, size: 12 }) +
      halo(ox2 + lx2 * sx1 - 24, oy2 + Math.log2(lx2) * sy1 - 22, 'log N < log M', { fill: D.bad, size: 12 }) +
      pill(300, 234, 234, 32, 'logₐ M < logₐ N ⇔ M > N > 0', D.bad, D.text, 12);

    return wrapSvg(id, '対数不等式における底 a>1 と 0<a<1 のグラフ増減と不等号反転の図解', body);
  }

  // =========================================================================
  // 10. 新規 math-comp-binom-hypothesis 用
  // 標準正規分布 N(0,1) の両側棄却域 ±1.96 と片側 1.64・信頼区間95%
  // =========================================================================
  function svgHypothesisTest() {
    var id = 'math-comp-diag-hypothesis-test';
    var cx = 280, base = 200, zx = 68, amp = 122;
    var g = function (z) { return Math.exp(-0.5 * z * z); };
    var curve = samplePath(function (z) { return [cx + z * zx, base - g(z) * amp]; }, -3.3, 3.3, 96);

    function areaPath(z1, z2) {
      var parts = ['M ' + (cx + z1 * zx).toFixed(1) + ' ' + base];
      var steps = 32;
      for (var i = 0; i <= steps; i++) {
        var z = z1 + (z2 - z1) * (i / steps);
        parts.push('L ' + (cx + z * zx).toFixed(1) + ' ' + (base - g(z) * amp).toFixed(1));
      }
      parts.push('L ' + (cx + z2 * zx).toFixed(1) + ' ' + base + ' Z');
      return parts.join(' ');
    }

    var body =
      panel(12, 14, 536, 266, D.grid) +
      pill(134, 24, 292, 26, '標準正規分布 N(0, 1) と棄却域', D.curve, D.curve, 12.5) +
      // 採択域 95%
      '<path d="' + areaPath(-1.96, 1.96) + '" fill="' + D.ok + '" fill-opacity="0.16"/>' +
      // 両側棄却域 各2.5%
      '<path d="' + areaPath(-3.3, -1.96) + '" fill="' + D.bad + '" fill-opacity="0.32"/>' +
      '<path d="' + areaPath(1.96, 3.3) + '" fill="' + D.bad + '" fill-opacity="0.32"/>' +
      // 曲線本体
      '<path d="' + curve + '" stroke="' + D.curve + '" stroke-width="2.6" fill="none"/>' +
      // 軸
      '<line x1="42" y1="' + base + '" x2="520" y2="' + base + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      // 臨界線 ±1.96 と 片側 1.64
      '<line x1="' + (cx - 1.96 * zx).toFixed(1) + '" y1="90" x2="' + (cx - 1.96 * zx).toFixed(1) + '" y2="' + base + '" stroke="' + D.bad + '" stroke-width="1.8" stroke-dasharray="5,3"/>' +
      '<line x1="' + (cx + 1.96 * zx).toFixed(1) + '" y1="90" x2="' + (cx + 1.96 * zx).toFixed(1) + '" y2="' + base + '" stroke="' + D.bad + '" stroke-width="1.8" stroke-dasharray="5,3"/>' +
      '<line x1="' + (cx + 1.64 * zx).toFixed(1) + '" y1="112" x2="' + (cx + 1.64 * zx).toFixed(1) + '" y2="' + base + '" stroke="' + D.warn + '" stroke-width="1.8" stroke-dasharray="3,3"/>' +
      '<line x1="' + cx + '" y1="' + (base - amp) + '" x2="' + cx + '" y2="' + base + '" stroke="' + D.grid + '" stroke-width="1.4"/>' +
      // ラベル
      halo(cx, base - 58, '採択域 / 95%信頼区間', { fill: D.ok, size: 13 }) +
      halo(cx - 2.52 * zx, base - 26, '棄却 2.5%', { fill: D.bad, size: 12 }) +
      halo(cx + 2.52 * zx, base - 26, '棄却 2.5%', { fill: D.bad, size: 12 }) +
      halo(cx + 1.64 * zx, 102, '片側 1.64', { fill: D.warn, size: 12 }) +
      halo(cx - 1.96 * zx, 82, '−1.96', { fill: D.bad, size: 12 }) +
      halo(cx + 1.96 * zx, 82, '+1.96', { fill: D.bad, size: 12 }) +
      halo(cx - 1.96 * zx, base + 19, '−1.96', { fill: D.sub, size: 12 }) +
      halo(cx, base + 19, '0', { fill: D.text, size: 12.5 }) +
      halo(cx + 1.96 * zx, base + 19, '+1.96', { fill: D.sub, size: 12 }) +
      halo(526, base + 5, 'Z', { fill: D.axis, size: 12.5 }) +
      pill(26, 236, 242, 32, '5%: 片側 1.64 ／ 両側 1.96', D.warn, D.text, 12) +
      pill(292, 236, 242, 32, '1%: 片側 2.33 ／ 両側 2.58', D.accent, D.text, 12);

    return wrapSvg(id, '標準正規分布における両側5%棄却域±1.96・片側1.64・95%信頼区間の図解', body);
  }

  // =========================================================================
  // 11. 新規 math-comp-space-vectors 用
  // 空間座標・球面と平面の切り口円・法線と交点
  // =========================================================================
  function svgSpaceSphere() {
    var id = 'math-comp-diag-space-sphere';
    var cx = 186, cy = 140, sr = 76;
    var body =
      panel(12, 16, 344, 263, D.curve) +
      pill(26, 26, 224, 26, '球面と平面の切り口円', D.curve, D.curve, 12.5) +
      // 3次元座標軸
      '<line x1="186" y1="228" x2="186" y2="60" stroke="' + D.grid + '" stroke-width="1.3" stroke-dasharray="4,4"/>' +
      '<line x1="56" y1="158" x2="322" y2="122" stroke="' + D.grid + '" stroke-width="1.3" stroke-dasharray="4,4"/>' +
      halo(201, 70, 'z', { fill: D.sub, size: 12 }) +
      halo(332, 126, 'y', { fill: D.sub, size: 12 }) +
      // 球面本体と赤道破線
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + sr + '" fill="' + D.curve + '" fill-opacity="0.09" stroke="' + D.curve + '" stroke-width="2.2"/>' +
      '<ellipse cx="' + cx + '" cy="' + cy + '" rx="' + sr + '" ry="22" fill="none" stroke="' + D.grid + '" stroke-width="1.4" stroke-dasharray="5,4"/>' +
      // 切り取り平面 α と切り口円 (中心 H=(186,184), 半径 r'=62)
      '<polygon points="74,208 118,162 296,162 256,208" fill="' + D.accent + '" fill-opacity="0.11" stroke="' + D.accent + '" stroke-width="1.6"/>' +
      '<ellipse cx="186" cy="184" rx="62" ry="16" fill="' + D.ok + '" fill-opacity="0.18" stroke="' + D.ok + '" stroke-width="2.2"/>' +
      // 法線 CH = d, 半径 CP = r, 切り口半径 HP = r'
      '<line x1="186" y1="140" x2="186" y2="184" stroke="' + D.warn + '" stroke-width="2.2"/>' +
      '<line x1="186" y1="184" x2="248" y2="184" stroke="' + D.ok + '" stroke-width="2.2"/>' +
      '<line x1="186" y1="140" x2="248" y2="184" stroke="' + D.bad + '" stroke-width="2.2"/>' +
      '<polyline points="186,174 196,174 196,184" fill="none" stroke="' + D.warn + '" stroke-width="1.5"/>' +
      '<circle cx="186" cy="140" r="3.8" fill="' + D.text + '"/>' +
      '<circle cx="186" cy="184" r="3.8" fill="' + D.warn + '"/>' +
      '<circle cx="248" cy="184" r="3.8" fill="' + D.bad + '"/>' +
      halo(170, 137, 'C', { size: 12.5 }) +
      halo(172, 165, 'd', { fill: D.warn, size: 12.5 }) +
      halo(170, 198, 'H', { fill: D.warn, size: 12 }) +
      halo(227, 152, 'r', { fill: D.bad, size: 12.5 }) +
      halo(220, 200, "r'", { fill: D.ok, size: 12.5 }) +
      halo(263, 187, 'P', { fill: D.bad, size: 12.5 }) +
      halo(94, 200, '平面α', { fill: D.accent, size: 12 }) +
      pill(26, 236, 316, 30, "三平方: r' = √(r² − d²)（d < r）", D.ok, D.text, 12) +

      // 右カード
      panel(368, 16, 180, 263, D.accent) +
      pill(380, 28, 156, 26, '空間ベクトルの定型', D.accent, D.accent, 12) +
      pill(380, 72, 156, 52, '球面 (x−a)²+…=r²', D.curve, D.text, 12) +
      pill(380, 138, 156, 52, '共面: s+t+u = 1', D.accent, D.text, 12) +
      pill(380, 204, 156, 52, '垂線: PH·AB = 0', D.ok, D.text, 12);

    return wrapSvg(id, '空間座標における球面と平面の切り口円および法線の図解', body);
  }

  // =========================================================================
  // 12. 新規 math-comp-parametric-polar 用
  // 極座標・円 r=2a cos θ とサイクロイド概形
  // =========================================================================
  function svgPolarCurves() {
    var id = 'math-comp-diag-polar-curves';
    // 左: 円 r = 2a cos θ (O=(44, 154), A=(186, 154), 中心=(115, 154), R=71)
    var ox = 44, oy = 154, R = 71, theta = 36 * Math.PI / 180;
    var rP = 2 * R * Math.cos(theta);
    var px = ox + rP * Math.cos(theta), py = oy - rP * Math.sin(theta);

    // 右: サイクロイド x = a(θ - sin θ), y = a(1 - cos θ), a=30, [0, 2π]
    var sx0 = 318, sy0 = 196, a = 31;
    var cyc = samplePath(function (t) {
      return [sx0 + a * (t - Math.sin(t)), sy0 - a * (1 - Math.cos(t))];
    }, 0, 2 * Math.PI, 80);

    var body =
      panel(12, 16, 260, 263, D.curve) +
      pill(26, 26, 232, 26, '極方程式の円 r = 2a cos θ', D.curve, D.curve, 12) +
      '<line x1="28" y1="' + oy + '" x2="254" y2="' + oy + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<circle cx="' + (ox + R) + '" cy="' + oy + '" r="' + R + '" fill="' + D.curve + '" fill-opacity="0.10" stroke="' + D.curve + '" stroke-width="2.2"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + px.toFixed(1) + '" y2="' + py.toFixed(1) + '" stroke="' + D.warn + '" stroke-width="2.4"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + (ox + 2 * R) + '" y2="' + oy + '" stroke="' + D.accent + '" stroke-width="1.8" stroke-dasharray="4,3"/>' +
      '<path d="M ' + (ox + 34) + ' ' + oy + ' A 34 34 0 0 0 ' + (ox + 34 * Math.cos(theta)).toFixed(1) + ' ' + (oy - 34 * Math.sin(theta)).toFixed(1) + '" fill="none" stroke="' + D.warn + '" stroke-width="1.8"/>' +
      '<circle cx="' + ox + '" cy="' + oy + '" r="3.6" fill="' + D.text + '"/>' +
      '<circle cx="' + (ox + 2 * R) + '" cy="' + oy + '" r="3.6" fill="' + D.text + '"/>' +
      '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="4.2" fill="' + D.warn + '"/>' +
      halo(ox - 10, oy + 18, 'O', { size: 12.5 }) +
      halo(ox + 2 * R + 24, oy + 19, 'A(2a,0)', { size: 12 }) +
      halo(px + 4, py - 14, 'P(r,θ)', { fill: D.warn, size: 12.5 }) +
      halo(ox + 44, oy - 12, 'θ', { fill: D.warn, size: 12.5 }) +
      halo(ox + 72, oy - 48, 'r', { fill: D.warn, size: 12.5 }) +
      pill(26, 234, 232, 32, 'x = r cos θ, y = r sin θ', D.curve, D.text, 12) +

      panel(286, 16, 262, 263, D.ok) +
      pill(302, 26, 230, 26, 'サイクロイド（媒介変数表示）', D.ok, D.ok, 12) +
      '<line x1="302" y1="' + sy0 + '" x2="532" y2="' + sy0 + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      // 転がる円（中心 θ=π）
      '<circle cx="' + (sx0 + Math.PI * a).toFixed(1) + '" cy="' + (sy0 - a) + '" r="' + a + '" fill="' + D.grid + '" fill-opacity="0.16" stroke="' + D.sub + '" stroke-width="1.4" stroke-dasharray="4,3"/>' +
      '<path d="' + cyc + '" stroke="' + D.ok + '" stroke-width="2.8" fill="none"/>' +
      '<circle cx="' + (sx0 + Math.PI * a).toFixed(1) + '" cy="' + (sy0 - 2 * a) + '" r="4.2" fill="' + D.ok + '"/>' +
      halo(sx0 + Math.PI * a, sy0 - 2 * a - 14, '(πa, 2a)', { fill: D.ok, size: 12 }) +
      halo(sx0, sy0 + 18, '0', { fill: D.sub, size: 12 }) +
      halo(sx0 + 2 * Math.PI * a, sy0 + 18, '2πa', { fill: D.sub, size: 12 }) +
      pill(298, 224, 238, 44, 'x=a(θ−sinθ), y=a(1−cosθ)', D.ok, D.text, 12);

    return wrapSvg(id, '極方程式の円 r=2a cos θ とサイクロイドの媒介変数表示の図解', body);
  }

  var DIAGRAMS = {
    'math-comp-diag-geom-tricks': {
      title: '角の二等分線・円内接四角形・3直角四面体',
      caption: '角の二等分線長 AD = √(ab − cd)、トレミーの定理、3直角四面体の面積・高さ関係。',
      render: svgGeomTricks
    },
    'math-comp-diag-polyhedron-space': {
      title: 'オイラーの多面体定理と三垂線の定理',
      caption: '凸多面体 V − E + F = 2 と正四面体の計量、空間での垂線関係（三垂線の定理）。',
      render: svgPolyhedronSpace
    },
    'math-comp-diag-exp-log-graphs': {
      title: '指数・対数関数と三角関数のグラフ比較',
      caption: 'y = 2ˣ と y = log₂ x の直線 y = x 対称性と、三角関数 sin/cos の周期性・有界性比較。',
      render: svgExpLogGraphs
    },
    'math-comp-diag-boxplot-outlier': {
      title: '箱ひげ図・四分位範囲 IQR・外れ値判定',
      caption: 'IQR = Q₃ − Q₁ を用いた下限 Q₁ − 1.5×IQR と上限 Q₃ + 1.5×IQR による外れ値の境界。',
      render: svgBoxplotOutlier
    },
    'math-comp-diag-regression': {
      title: '散布図・回帰直線（最小二乗法）・残差',
      caption: '回帰直線は重心 (x̄, ȳ) を通り、各点の縦方向の残差 eᵢ の2乗和 Σeᵢ² を最小化する。',
      render: svgRegression
    },
    'math-comp-diag-venn-logic': {
      title: 'ベン図（ド・モルガン）と必要十分の包含関係',
      caption: '補集合の反転 (A∪B)‾ = Ā∩B̄ と、真理集合 P ⊂ Q から判定する必要条件・十分条件。',
      render: svgVennLogic
    },
    'math-comp-diag-two-circles': {
      title: '2円の共通外接線と円の弦の長さ',
      caption: '中心間距離 d と半径差 r − r\' の直角三角形で共通外接線の長さを求め、弦長は 2√(r² − d²)。',
      render: svgTwoCircles
    },
    'math-comp-diag-trig-graphs': {
      title: '扇形の弧長・面積と三角関数のグラフ移動',
      caption: '弧度法の扇形公式 l = rθ, S = ½r²θ と、y = A sin{ω(x − p)} の振幅・周期・位相移動。',
      render: svgTrigGraphs
    },
    'math-comp-diag-exp-log-ineq': {
      title: '対数不等式の底の場合分けと真数条件',
      caption: '底 a > 1 なら単調増加で不等号保持、0 < a < 1 なら単調減少で不等号反転（常に真数 > 0）。',
      render: svgExpLogIneq
    },
    'math-comp-diag-hypothesis-test': {
      title: '標準正規分布の棄却域と信頼区間',
      caption: '有意水準 5% の両側棄却域 |Z| ≧ 1.96、片側棄却域 1.64、中央 95% 信頼区間の対応。',
      render: svgHypothesisTest
    },
    'math-comp-diag-space-sphere': {
      title: '空間座標における球面と平面の切り口円',
      caption: '球面中心 C から平面 α への垂線の足 H を中心とする切り口円の半径は r\' = √(r² − d²)。',
      render: svgSpaceSphere
    },
    'math-comp-diag-polar-curves': {
      title: '極方程式の円とサイクロイドの媒介変数表示',
      caption: '極座標と直交座標の変換 x = r cos θ, y = r sin θ、円 r = 2a cos θ とサイクロイド概形。',
      render: svgPolarCurves
    }
  };

  function hasDiagram(id) {
    return Boolean(id && Object.prototype.hasOwnProperty.call(DIAGRAMS, id));
  }

  function getDiagramMeta(id) {
    if (!hasDiagram(id)) return null;
    var entry = DIAGRAMS[id];
    return {
      id: id,
      title: entry.title,
      caption: entry.caption,
      svg: entry.render()
    };
  }

  function getDiagramSvg(id) {
    if (!hasDiagram(id)) return '';
    return DIAGRAMS[id].render();
  }

  function listDiagramIds() {
    return Object.keys(DIAGRAMS);
  }

  return {
    DIAGRAMS: DIAGRAMS,
    hasDiagram: hasDiagram,
    getDiagramMeta: getDiagramMeta,
    getDiagramSvg: getDiagramSvg,
    listDiagramIds: listDiagramIds
  };
});
