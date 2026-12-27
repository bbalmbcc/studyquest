/**
 * Reference Diagrams Module - まとめタブ用 レスポンシブ SVG 図解生成＆拡張レジストリ
 * Light（Ocean Glass）・Dark（Abyss）両テーマの --diag-* CSS 変数に追従し、
 * 背景ハロー（.svg-halo）および背景ピル（.svg-label-pill）で文字と線・図形の重なりを防止する。
 * 全テキストを 12px 以上に統一し、十分な viewBox 余白と WCAG AA 以上のコントラストを確保する。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.RefDiagrams = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  // 図解専用ロール配色トークン（Light / Dark 両テーマで WCAG AA 以上を維持）
  const C = {
    pri: 'var(--diag-curve)',
    curve: 'var(--diag-curve)',
    acc: 'var(--diag-accent)',
    accent: 'var(--diag-accent)',
    axis: 'var(--diag-axis)',
    grid: 'var(--diag-grid)',
    text: 'var(--diag-text)',
    sub: 'var(--diag-text-sub)',
    muted: 'var(--diag-text-sub)',
    bg: 'var(--diag-pill-bg)',
    border: 'var(--diag-pill-border)',
    halo: 'var(--diag-halo)',
    pillBg: 'var(--diag-pill-bg)',
    pillBorder: 'var(--diag-pill-border)',
    ok: 'var(--diag-ok)',
    warn: 'var(--diag-warn)',
    bad: 'var(--diag-bad)'
  };

  function escapeXml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function estimateCharWidth(ch, fs) {
    if (ch === ' ') return fs * 0.30;
    if (".,:|·()[]{}'".includes(ch)) return fs * 0.42;
    if ('=+-×/<>≦≧≠∝⇔⇒−'.includes(ch)) return fs * 0.68;
    if ('²³⁴⁰¹⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉'.includes(ch)) return fs * 0.50;
    if ('αβγθφμπσΔ√∞½⊕'.includes(ch)) return fs * 0.72;
    const code = ch.charCodeAt(0);
    if (code >= 0x2E80) return fs * 1.06;
    if (ch >= 'A' && ch <= 'Z') return fs * 0.74;
    if (ch >= '0' && ch <= '9') return fs * 0.64;
    if (ch >= 'a' && ch <= 'z') return fs * 0.62;
    return fs * 0.66;
  }

  function estimateTextWidth(str, fs) {
    return Array.from(String(str == null ? '' : str)).reduce((acc, ch) => acc + estimateCharWidth(ch, fs), 0);
  }

  // 線や図形の近傍テキストに背景ハロー（.svg-halo）を付与して描画する
  function haloText(x, y, text, opts) {
    const o = typeof opts === 'string' ? { fill: opts } : (opts || {});
    const fill = o.fill || C.text;
    const fs = Math.max(12, o.size || 12.5);
    const weight = o.weight || '700';
    const anchor = o.anchor || 'middle';
    const extraCls = o.cls ? ' ' + o.cls : '';
    const baseline = o.baseline ? ' dominant-baseline="' + o.baseline + '"' : '';
    return (
      '<text class="svg-halo' + extraCls + '" x="' + Number(x).toFixed(1) + '" y="' + Number(y).toFixed(1) + '" ' +
      'fill="' + fill + '" font-size="' + fs + '" font-weight="' + weight + '" text-anchor="' + anchor + '"' + baseline + '>' +
      escapeXml(text) +
      '</text>'
    );
  }

  // 角丸背景ピル（.svg-label-pill）付きラベルを描画する（(x, y) はピル中央基準）
  function labelPill(x, y, text, opts) {
    const o = typeof opts === 'string' ? { fill: opts } : (opts || {});
    const fs = Math.max(12, o.size || 12);
    const weight = o.weight || '700';
    const fill = o.fill || C.text;
    const bg = o.bg || C.pillBg;
    const border = o.border || C.pillBorder;
    const padX = o.padX != null ? o.padX : 9;
    const padY = o.padY != null ? o.padY : 4;
    const anchor = o.anchor || 'middle';
    const textW = estimateTextWidth(text, fs);
    const w = Math.max(o.minWidth || 0, textW + padX * 2);
    const h = fs + padY * 2;
    const rx = o.rx != null ? o.rx : Math.min(9, h / 2);

    let rectX = x - w / 2;
    let textX = x;
    if (anchor === 'start') {
      rectX = x;
      textX = x + w / 2;
    } else if (anchor === 'end') {
      rectX = x - w;
      textX = x - w / 2;
    }
    const rectY = y - h / 2;
    const textY = y + fs * 0.34;

    return (
      '<g class="svg-label-pill"><rect class="svg-label-pill-rect" x="' + rectX.toFixed(1) + '" y="' + rectY.toFixed(1) + '" ' +
      'width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="' + rx.toFixed(1) + '" ' +
      'fill="' + bg + '" stroke="' + border + '" stroke-width="1.25"/>' +
      '<text class="svg-label-pill-text" x="' + textX.toFixed(1) + '" y="' + textY.toFixed(1) + '" ' +
      'fill="' + fill + '" font-size="' + fs + '" font-weight="' + weight + '" text-anchor="middle">' +
      escapeXml(text) +
      '</text></g>'
    );
  }

  // 引き出し線＋背景ピルで点や線分から明確に分離してラベルを描画する
  function leaderLabel(px, py, lx, ly, text, opts) {
    const o = typeof opts === 'string' ? { fill: opts } : (opts || {});
    const lineCol = o.lineColor || o.border || o.fill || C.axis;
    return (
      '<line x1="' + Number(px).toFixed(1) + '" y1="' + Number(py).toFixed(1) + '" ' +
      'x2="' + Number(lx).toFixed(1) + '" y2="' + Number(ly).toFixed(1) + '" ' +
      'stroke="' + lineCol + '" stroke-width="1.35" stroke-dasharray="3 2"/>' +
      labelPill(lx, ly, text, o)
    );
  }

  // SVG 内で結合文字 U+20D7 を使わず、線＋矢印でベクトル記号を描画する（ハロー対応）
  function vecLabel(x, y, name, color, size, opts) {
    const fs = Math.max(12, size || 12.5);
    const col = color || C.text;
    const o = opts || {};
    const useHalo = o.halo !== false;
    const text = String(name || '');
    const w = Math.max(9, text.length * (fs * 0.64));
    const x1 = (x - w * 0.45).toFixed(1);
    const x2 = (x + w * 0.45).toFixed(1);
    const ay = (y - fs * 0.94).toFixed(1);
    const tipY1 = (y - fs * 0.94 - 2.4).toFixed(1);
    const tipY2 = (y - fs * 0.94 + 2.4).toFixed(1);
    const tipX = (x + w * 0.45 - 3.2).toFixed(1);
    const arrowPts = tipX + ',' + tipY1 + ' ' + x2 + ',' + ay + ' ' + tipX + ',' + tipY2;
    const haloUnder = useHalo
      ? '<line class="svg-vec-halo-line" x1="' + x1 + '" y1="' + ay + '" x2="' + x2 + '" y2="' + ay + '" stroke="' + C.halo + '" stroke-width="4" stroke-linecap="round"/>' +
        '<polyline class="svg-vec-halo-line" points="' + arrowPts + '" fill="none" stroke="' + C.halo + '" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
      : '';
    const textCls = useHalo ? ' class="svg-halo"' : '';
    return (
      '<g class="svg-vec-label">' +
        haloUnder +
        '<line x1="' + x1 + '" y1="' + ay + '" x2="' + x2 + '" y2="' + ay + '" stroke="' + col + '" stroke-width="1.45" stroke-linecap="round"/>' +
        '<polyline points="' + arrowPts + '" fill="none" stroke="' + col + '" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<text' + textCls + ' x="' + Number(x).toFixed(1) + '" y="' + Number(y).toFixed(1) + '" fill="' + col + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' + escapeXml(text) + '</text>' +
      '</g>'
    );
  }

  // 1行の数式内にベクトル記号と通常文字を混在させて描画する（ハロー・背景ピル対応）
  function svgMathRow(cx, y, parts, color, size, opts) {
    const fs = Math.max(12, size || 12);
    const col = color || C.text;
    const o = opts || {};
    const useHalo = o.halo !== false;
    const usePill = Boolean(o.pill);
    const strW = (s) => estimateTextWidth(s, fs);
    const totalW = parts.reduce((acc, p) => acc + strW(p.text), 0);

    let out = '<g class="svg-math-row">';
    if (usePill) {
      const padX = o.padX != null ? o.padX : 9;
      const padY = o.padY != null ? o.padY : 4.5;
      const w = totalW + padX * 2;
      const h = fs + padY * 2 + 4;
      const rx = o.rx != null ? o.rx : 8;
      out +=
        '<rect class="svg-label-pill-rect" x="' + (cx - w / 2).toFixed(1) + '" y="' + (y - fs - padY + 0.5).toFixed(1) + '" ' +
        'width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="' + rx + '" ' +
        'fill="' + (o.bg || C.pillBg) + '" stroke="' + (o.border || C.pillBorder) + '" stroke-width="1.25"/>';
    }

    let curX = cx - totalW / 2;
    const textCls = useHalo && !usePill ? ' class="svg-halo"' : '';
    for (const p of parts) {
      const w = strW(p.text);
      const midX = curX + w / 2;
      const pCol = p.color || col;
      if (p.vec) {
        out += vecLabel(Number(midX.toFixed(1)), y, p.text, pCol, fs, { halo: useHalo && !usePill });
      } else {
        out += '<text' + textCls + ' x="' + midX.toFixed(1) + '" y="' + Number(y).toFixed(1) + '" fill="' + pCol + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' + escapeXml(p.text) + '</text>';
      }
      curX += w;
    }
    out += '</g>';
    return out;
  }

  function arrowDefs(id) {
    const marker = (suffix, color, size) => (
      '<marker id="arr-' + id + '-' + suffix + '" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="' + size + '" markerHeight="' + size + '" orient="auto-start-reverse">' +
        '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + color + '"/>' +
      '</marker>'
    );
    return (
      '<defs>' +
        marker('pri', C.curve, 6) +
        marker('curve', C.curve, 6) +
        marker('acc', C.accent, 6) +
        marker('ok', C.ok, 6) +
        marker('warn', C.warn, 6) +
        marker('bad', C.bad, 6) +
        marker('sub', C.axis, 5.5) +
        marker('axis', C.axis, 5.5) +
      '</defs>'
    );
  }

  function samplePath(fn, tMin, tMax, steps) {
    const pts = [];
    for (let i = 0; i <= steps; i++) {
      const t = tMin + (tMax - tMin) * (i / steps);
      const p = fn(t);
      pts.push((i === 0 ? 'M ' : 'L ') + p[0].toFixed(1) + ' ' + p[1].toFixed(1));
    }
    return pts.join(' ');
  }

  function wrapSvg(id, ariaLabel, body, vb) {
    const viewBox = vb || '0 0 540 300';
    return (
      '<svg class="ref-diagram-svg" viewBox="' + viewBox + '" width="100%" preserveAspectRatio="xMidYMid meet" ' +
      'role="img" aria-label="' + escapeXml(ariaLabel) + '" xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  // 1. 2次関数の頂点・軸と定義域の最大・最小
  function svgQuadVertex() {
    // 左グラフ域 [24..314], 右解説カード [332..522] (viewBox 540x300)
    const fPar = x => 194 - 0.0145 * (x - 196) * (x - 196);
    const curve = samplePath(x => [x, fPar(x)], 92, 286, 46);
    const activeCurve = samplePath(x => [x, fPar(x)], 108, 250, 36);
    const yLeft = fPar(108);
    const yRight = fPar(250);

    const body =
      // 軸
      '<line x1="28" y1="226" x2="306" y2="226" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-math-quad-vertex-axis)"/>' +
      '<line x1="60" y1="246" x2="60" y2="30" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-math-quad-vertex-axis)"/>' +
      haloText(314, 230, 'x', { fill: C.axis, size: 13, anchor: 'start' }) +
      haloText(60, 20, 'y', { fill: C.axis, size: 13 }) +
      haloText(46, 242, 'O', { fill: C.sub, size: 12 }) +
      // 定義域ハイライト帯 [108, 250]
      '<rect x="108" y="48" width="142" height="178" fill="' + C.curve + '" fill-opacity="0.12"/>' +
      '<line x1="108" y1="48" x2="108" y2="226" stroke="' + C.grid + '" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<line x1="250" y1="48" x2="250" y2="226" stroke="' + C.grid + '" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      // 中央 (α+β)/2 = 179
      '<line x1="179" y1="68" x2="179" y2="256" stroke="' + C.warn + '" stroke-width="1.3" stroke-dasharray="2 3"/>' +
      // 軸 x = p = 196
      '<line x1="196" y1="48" x2="196" y2="226" stroke="' + C.ok + '" stroke-width="1.5" stroke-dasharray="4 3"/>' +
      // 放物線（全体・定義域内）
      '<path d="' + curve + '" fill="none" stroke="' + C.axis + '" stroke-width="1.9" stroke-dasharray="4 3" opacity="0.65"/>' +
      '<path d="' + activeCurve + '" fill="none" stroke="' + C.curve + '" stroke-width="3.4" stroke-linecap="round"/>' +
      // 重要点
      '<circle cx="108" cy="' + yLeft.toFixed(1) + '" r="5" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.8"/>' +
      '<circle cx="196" cy="194" r="5" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.8"/>' +
      '<circle cx="250" cy="' + yRight.toFixed(1) + '" r="4.2" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      // 引き出し線付きラベル
      leaderLabel(108, yLeft, 198, 42, '最大: 遠い端 f(α)', { fill: C.warn, border: C.warn, size: 12 }) +
      leaderLabel(196, 194, 246, 204, '最小: 頂点(p, q)', { fill: C.ok, border: C.ok, size: 12 }) +
      // x軸目盛りラベル
      haloText(108, 246, 'α', { fill: C.text, size: 13 }) +
      haloText(196, 246, 'p(軸)', { fill: C.ok, size: 12 }) +
      haloText(250, 246, 'β', { fill: C.text, size: 13 }) +
      labelPill(179, 274, '中央 (α+β)/2', { fill: C.warn, border: C.warn, size: 12 }) +
      // 右側まとめカード
      '<rect x="334" y="34" width="188" height="128" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="348" y="60" fill="' + C.text + '" font-size="13" font-weight="700">場合分けの鉄則 (a&gt;0)</text>' +
      '<line x1="348" y1="72" x2="508" y2="72" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="348" y="98" fill="' + C.ok + '" font-size="12" font-weight="700">最小: 軸が左外/内/右外</text>' +
      '<text x="348" y="122" fill="' + C.warn + '" font-size="12" font-weight="700">最大: 軸と中央の左右</text>' +
      '<text x="348" y="146" fill="' + C.sub + '" font-size="12" font-weight="600">中央と一致時は両端等価</text>';
    return wrapSvg('math-quad-vertex', '2次関数の頂点・軸と定義域における最大値・最小値の図解', body, '0 0 540 300');
  }

  // 2. 判別式 D と 2次不等式
  function svgQuadDiscriminant() {
    // 3カード x=18, 198, 378 (各 w=168, h=256, y=22, gap=12, 右端=546) viewBox 564x300
    const p1 = samplePath(x => [x, 166 - 0.025 * (x - 102) * (x - 102)], 54, 150, 30);
    const p2 = samplePath(x => [x, 134 - 0.025 * (x - 282) * (x - 282)], 234, 330, 30);
    // D < 0 放物線（ヘッダ文字と十分離す）
    const p3 = samplePath(x => [x, 118 - 0.025 * (x - 462) * (x - 462)], 422, 502, 30);
    // p1 交点 (y=134): dx = sqrt(32/0.025) = sqrt(1280) = 35.78 => 66.2, 137.8
    const body =
      '<rect x="18" y="22" width="168" height="256" rx="11" fill="' + C.curve + '" fill-opacity="0.10" stroke="' + C.border + '" stroke-width="1.25"/>' +
      '<rect x="198" y="22" width="168" height="256" rx="11" fill="' + C.ok + '" fill-opacity="0.10" stroke="' + C.border + '" stroke-width="1.25"/>' +
      '<rect x="378" y="22" width="168" height="256" rx="11" fill="' + C.bad + '" fill-opacity="0.10" stroke="' + C.border + '" stroke-width="1.25"/>' +
      // D > 0
      haloText(102, 48, 'D > 0 (2解)', { fill: C.curve, size: 14 }) +
      '<line x1="34" y1="134" x2="170" y2="134" stroke="' + C.axis + '" stroke-width="1.6"/>' +
      '<line x1="66.2" y1="134" x2="137.8" y2="134" stroke="' + C.warn + '" stroke-width="4.5" stroke-opacity="0.60"/>' +
      '<path d="' + p1 + '" fill="none" stroke="' + C.curve + '" stroke-width="2.9" stroke-linecap="round"/>' +
      '<circle cx="66.2" cy="134" r="4.5" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="137.8" cy="134" r="4.5" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(58, 158, 'α', { fill: C.text, size: 13 }) +
      haloText(146, 158, 'β', { fill: C.text, size: 13 }) +
      labelPill(102, 208, '>0: x<α, β<x', { fill: C.ok, border: C.ok, size: 12 }) +
      labelPill(102, 248, '<0: α<x<β (内)', { fill: C.warn, border: C.warn, size: 12 }) +
      // D = 0
      haloText(282, 48, 'D = 0 (重解)', { fill: C.ok, size: 14 }) +
      '<line x1="214" y1="134" x2="350" y2="134" stroke="' + C.axis + '" stroke-width="1.6"/>' +
      '<path d="' + p2 + '" fill="none" stroke="' + C.ok + '" stroke-width="2.9" stroke-linecap="round"/>' +
      '<circle cx="282" cy="134" r="4.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(282, 158, 'α', { fill: C.text, size: 13 }) +
      labelPill(282, 208, '>0: x ≠ α', { fill: C.text, border: C.ok, size: 12 }) +
      labelPill(282, 248, '≦0: x=α (<0無)', { fill: C.bad, border: C.bad, size: 12 }) +
      // D < 0
      haloText(462, 48, 'D < 0 (共有点0)', { fill: C.bad, size: 14 }) +
      '<line x1="394" y1="134" x2="530" y2="134" stroke="' + C.axis + '" stroke-width="1.6"/>' +
      '<path d="' + p3 + '" fill="none" stroke="' + C.bad + '" stroke-width="2.9" stroke-linecap="round"/>' +
      labelPill(462, 208, '>0: すべての実数', { fill: C.ok, border: C.ok, size: 12 }) +
      labelPill(462, 248, '<0: 解なし', { fill: C.bad, border: C.bad, size: 12 });
    return wrapSvg('math-quad-discriminant', '判別式Dの符号と2次不等式の解の範囲', body, '0 0 564 300');
  }

  // 3. 2次方程式の解の配置（2解とも k より大きい）
  function svgQuadPlacement() {
    // 放物線: 頂点 (210, 206), y = 206 - 0.0155*(x-210)^2, x軸 y=150
    // 交点: dx = sqrt(56/0.0155) = 60.11 => α=149.9, β=270.1
    // x=k=108 => y = 206 - 0.0155*102^2 = 44.7
    const fPar = x => 206 - 0.0155 * (x - 210) * (x - 210);
    const curve = samplePath(x => [x, fPar(x)], 92, 314, 44);
    const yK = fPar(108);

    const body =
      '<line x1="28" y1="150" x2="322" y2="150" stroke="' + C.axis + '" stroke-width="1.7" marker-end="url(#arr-math-quad-placement-axis)"/>' +
      haloText(330, 154, 'x', { fill: C.axis, size: 13, anchor: 'start' }) +
      // x = k 境界線
      '<line x1="108" y1="30" x2="108" y2="236" stroke="' + C.warn + '" stroke-width="1.6" stroke-dasharray="4 3"/>' +
      haloText(108, 258, 'k', { fill: C.warn, size: 13.5 }) +
      // 軸 x = p
      '<line x1="210" y1="30" x2="210" y2="236" stroke="' + C.ok + '" stroke-width="1.5" stroke-dasharray="4 3"/>' +
      haloText(210, 258, '軸 p', { fill: C.ok, size: 13 }) +
      // 軸 > k 矢印
      '<line x1="112" y1="228" x2="204" y2="228" stroke="' + C.ok + '" stroke-width="1.9" marker-end="url(#arr-math-quad-placement-ok)"/>' +
      labelPill(158, 228, 'p > k', { fill: C.ok, border: C.ok, size: 12, padX: 7, padY: 3 }) +
      // 放物線
      '<path d="' + curve + '" fill="none" stroke="' + C.curve + '" stroke-width="3.2" stroke-linecap="round"/>' +
      // 端点 f(k) > 0 引き出し線
      '<circle cx="108" cy="' + yK.toFixed(1) + '" r="5.2" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.8"/>' +
      leaderLabel(108, yK, 198, 42, 'f(k) > 0', { fill: C.warn, border: C.warn, size: 12.5 }) +
      // 解 α, β と頂点
      '<circle cx="149.9" cy="150" r="4.6" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="270.1" cy="150" r="4.6" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="210" cy="206" r="4.6" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(137, 174, 'α', { fill: C.text, size: 13.5 }) +
      haloText(283, 174, 'β', { fill: C.text, size: 13.5 }) +
      labelPill(210, 174, 'D ≧ 0', { fill: C.curve, border: C.curve, size: 12, padX: 7, padY: 3 }) +
      // 右側 3条件カード
      '<rect x="348" y="34" width="174" height="148" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="362" y="60" fill="' + C.text + '" font-size="13" font-weight="700">2解が k より大</text>' +
      '<line x1="362" y1="72" x2="508" y2="72" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="362" y="99" fill="' + C.curve + '" font-size="12.5" font-weight="700">① 判別式 D ≧ 0</text>' +
      '<text x="362" y="128" fill="' + C.ok + '" font-size="12.5" font-weight="700">② 軸の位置 p &gt; k</text>' +
      '<text x="362" y="157" fill="' + C.warn + '" font-size="12.5" font-weight="700">③ 端点 f(k) &gt; 0</text>';
    return wrapSvg('math-quad-placement', '2次方程式の解の配置の3条件（判別式・軸・端点）', body, '0 0 540 296');
  }

  // 4. 三角比・外接円・内接円と正弦定理・余弦定理（厳密幾何計算）
  function svgTrigTriangle() {
    // 外接円: 中心 O(152, 154), 半径 R = 100
    // 頂点角度: A=124°, B=204°, C=348° → |OI| ≈ 31.7px で外心 O と内心 I が明確に分離
    const ox = 152, oy = 154, R = 100;
    const pt = deg => [ox + R * Math.cos(deg * Math.PI / 180), oy - R * Math.sin(deg * Math.PI / 180)];
    const [ax, ay] = pt(124);
    const [bx, by] = pt(204);
    const [cx, cy] = pt(348);

    // 厳密な辺長・内心 I・内接円半径 r の計算
    const aLen = Math.hypot(cx - bx, cy - by);
    const bLen = Math.hypot(ax - cx, ay - cy);
    const cLen = Math.hypot(bx - ax, by - ay);
    const perim = aLen + bLen + cLen;
    const ix = (aLen * ax + bLen * bx + cLen * cx) / perim;
    const iy = (aLen * ay + bLen * by + cLen * cy) / perim;
    const sHalf = perim / 2;
    const area = 0.5 * Math.abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay));
    const rIn = area / sHalf;

    // 垂線の足（内接円の3辺への接点 D:BC上, E:CA上, F:AB上）
    const foot = (px, py, x1, y1, x2, y2) => {
      const dx = x2 - x1, dy = y2 - y1;
      const t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy);
      return [x1 + t * dx, y1 + t * dy];
    };
    const [dxPt, dyPt] = foot(ix, iy, bx, by, cx, cy);
    const [exPt, eyPt] = foot(ix, iy, cx, cy, ax, ay);
    const [fxPt, fyPt] = foot(ix, iy, ax, ay, bx, by);

    // 接点 D における直角マーク（単位ベクトル利用）
    const bcLen = Math.hypot(cx - bx, cy - by);
    const uxBC = (cx - bx) / bcLen, uyBC = (cy - by) / bcLen;
    const vxID = (ix - dxPt) / rIn, vyID = (iy - dyPt) / rIn;
    const sq = 8;
    const sqPts = [
      (dxPt + uxBC * sq).toFixed(1) + ',' + (dyPt + uyBC * sq).toFixed(1),
      (dxPt + uxBC * sq + vxID * sq).toFixed(1) + ',' + (dyPt + uyBC * sq + vyID * sq).toFixed(1),
      (dxPt + vxID * sq).toFixed(1) + ',' + (dyPt + vyID * sq).toFixed(1)
    ].join(' ');

    // 外接円半径 R の端点（弧の右上 38° に描画し、三角形辺・内接円・ラベルから完全分離）
    const [rxEnd, ryEnd] = pt(38);
    // 辺 AB・AC の外側法線方向（頂点ラベル・辺ラベルを線から離す）
    const mid = (x1, y1, x2, y2) => [(x1 + x2) / 2, (y1 + y2) / 2];
    const [mBCx, mBCy] = mid(bx, by, cx, cy);
    const [mCAx, mCAy] = mid(cx, cy, ax, ay);
    const [mABx, mABy] = mid(ax, ay, bx, by);

    // 角 A のアーク（A を頂点に AB・AC 方向の半径 22px）
    const uABx = (bx - ax) / cLen, uABy = (by - ay) / cLen;
    const uACx = (cx - ax) / bLen, uACy = (cy - ay) / bLen;
    const arcR = 22;
    const aArc1x = (ax + uABx * arcR).toFixed(1), aArc1y = (ay + uABy * arcR).toFixed(1);
    const aArc2x = (ax + uACx * arcR).toFixed(1), aArc2y = (ay + uACy * arcR).toFixed(1);

    // O と R の引き出しピル（点・破線・辺 AC から完全分離）
    const oPillX = 186, oPillY = 236;
    const rPillX = 224, rPillY = 132;
    const rMidX = ox + (rxEnd - ox) * 0.56;
    const rMidY = oy + (ryEnd - oy) * 0.56;

    const body =
      // 外接円 (O, R)
      '<circle class="svg-circumcircle" cx="' + ox + '" cy="' + oy + '" r="' + R + '" ' +
      'fill="' + C.curve + '" fill-opacity="0.08" stroke="' + C.curve + '" stroke-width="2" stroke-dasharray="5 3"/>' +
      // 三角形 ABC
      '<polygon points="' + ax.toFixed(1) + ',' + ay.toFixed(1) + ' ' + bx.toFixed(1) + ',' + by.toFixed(1) + ' ' + cx.toFixed(1) + ',' + cy.toFixed(1) + '" ' +
      'fill="' + C.axis + '" fill-opacity="0.06" stroke="' + C.text + '" stroke-width="2.3" stroke-linejoin="round"/>' +
      // 内接円 (I, r)
      '<circle class="svg-incircle" cx="' + ix.toFixed(1) + '" cy="' + iy.toFixed(1) + '" r="' + rIn.toFixed(1) + '" ' +
      'fill="' + C.ok + '" fill-opacity="0.14" stroke="' + C.ok + '" stroke-width="2.2"/>' +
      // 角 A のマーク
      '<path d="M ' + aArc1x + ' ' + aArc1y + ' A ' + arcR + ' ' + arcR + ' 0 0 0 ' + aArc2x + ' ' + aArc2y + '" ' +
      'fill="none" stroke="' + C.accent + '" stroke-width="2"/>' +
      // 外接円半径 R の破線 (O → 円周38°)
      '<line class="svg-radius-R" x1="' + ox + '" y1="' + oy + '" x2="' + rxEnd.toFixed(1) + '" y2="' + ryEnd.toFixed(1) + '" ' +
      'stroke="' + C.warn + '" stroke-width="2.2" stroke-dasharray="5 3"/>' +
      // 内接円半径 r の実線 (I → 接点 D) と直角マーク
      '<line class="svg-radius-r" x1="' + ix.toFixed(1) + '" y1="' + iy.toFixed(1) + '" x2="' + dxPt.toFixed(1) + '" y2="' + dyPt.toFixed(1) + '" ' +
      'stroke="' + C.accent + '" stroke-width="2.2"/>' +
      '<polyline points="' + sqPts + '" fill="none" stroke="' + C.accent + '" stroke-width="1.5"/>' +
      // 接点 D, E, F
      '<circle class="svg-tangent-pt" cx="' + dxPt.toFixed(1) + '" cy="' + dyPt.toFixed(1) + '" r="3.6" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle class="svg-tangent-pt" cx="' + exPt.toFixed(1) + '" cy="' + eyPt.toFixed(1) + '" r="3.6" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle class="svg-tangent-pt" cx="' + fxPt.toFixed(1) + '" cy="' + fyPt.toFixed(1) + '" r="3.6" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      // 外心 O・内心 I ドット
      '<circle class="svg-center-O" cx="' + ox + '" cy="' + oy + '" r="4.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.8"/>' +
      '<circle class="svg-center-I" cx="' + ix.toFixed(1) + '" cy="' + iy.toFixed(1) + '" r="4.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.8"/>' +
      // 頂点 A, B, C（外接円の外側へ大きく離す）
      haloText(ax - 8, ay - 16, 'A', { fill: C.text, size: 14 }) +
      haloText(bx - 18, by + 12, 'B', { fill: C.text, size: 14 }) +
      haloText(cx + 20, cy + 8, 'C', { fill: C.text, size: 14 }) +
      // 辺ラベル a, b, c（各辺の法線外側へ）
      haloText(mBCx - 16, mBCy + 22, 'a', { fill: C.text, size: 13.5 }) +
      haloText(mCAx + 10, mCAy - 14, 'b', { fill: C.text, size: 13.5 }) +
      haloText(mABx - 18, mABy - 2, 'c', { fill: C.text, size: 13.5 }) +
      // 外心 O・半径 R・内心 I・半径 r・接点 D の完全分離ラベル
      leaderLabel(ox, oy, oPillX, oPillY, 'O (外心)', { fill: C.warn, border: C.warn, size: 12, padX: 7, padY: 3 }) +
      leaderLabel(rMidX, rMidY, rPillX, rPillY, 'R', { fill: C.warn, border: C.warn, size: 12.5, padX: 7, padY: 2.5 }) +
      haloText(ix - 18, iy - 10, 'I', { fill: C.ok, size: 13.5 }) +
      haloText((ix + dxPt) / 2 - 14, (iy + dyPt) / 2 + 4, 'r', { fill: C.accent, size: 13 }) +
      haloText(dxPt - 6, dyPt + 20, 'D', { fill: C.ok, size: 12 }) +
      // 下部凡例ピル
      labelPill(152, 282, '外接円 (O, R) ／ 内接円 (I, r)', { fill: C.text, border: C.border, size: 12, padX: 10, padY: 4 }) +
      // 右側公式ボックス（全文字 12px〜14px）
      '<rect x="292" y="24" width="234" height="264" rx="11" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="308" y="54" fill="' + C.curve + '" font-size="13" font-weight="700">正弦定理（外接円 R）</text>' +
      '<text x="308" y="80" fill="' + C.text + '" font-size="14" font-weight="700">a / sin A = 2R</text>' +
      '<text x="308" y="102" fill="' + C.sub + '" font-size="12" font-weight="600">b / sin B = c / sin C = 2R</text>' +
      '<line x1="308" y1="118" x2="510" y2="118" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="308" y="144" fill="' + C.warn + '" font-size="13" font-weight="700">余弦定理（2辺挟角・3辺）</text>' +
      '<text x="308" y="170" fill="' + C.text + '" font-size="13" font-weight="700">a² = b² + c² − 2bc cos A</text>' +
      '<line x1="308" y1="186" x2="510" y2="186" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="308" y="212" fill="' + C.ok + '" font-size="13" font-weight="700">面積と内接円半径 r</text>' +
      '<text x="308" y="238" fill="' + C.text + '" font-size="13.5" font-weight="700">S = ½bc sin A</text>' +
      '<text x="308" y="264" fill="' + C.accent + '" font-size="13" font-weight="700">S = ½r(a + b + c)</text>';
    return wrapSvg('math-trig-triangle', '正弦定理・余弦定理と外接円(O,R)・内接円(I,r)の厳密図解', body, '0 0 544 312');
  }

  // 5. 単位円と三角関数の合成
  function svgTrigUnitCircle() {
    // 左パネル: 中心 (126, 152), r = 78, θ = 44deg
    const cx = 126, cy = 152, r = 78;
    const rad = 44 * Math.PI / 180;
    const px = cx + r * Math.cos(rad);
    const py = cy - r * Math.sin(rad);

    // 右パネル: 原点 (306, 200), A(438, 200), B(438, 96)
    const body =
      // 左パネル: 単位円
      haloText(126, 28, '単位円 x² + y² = 1', { fill: C.curve, size: 13.5 }) +
      '<line x1="26" y1="' + cy + '" x2="232" y2="' + cy + '" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<line x1="' + cx + '" y1="250" x2="' + cx + '" y2="48" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.10" stroke="' + C.curve + '" stroke-width="2.1"/>' +
      '<line x1="' + cx + '" y1="' + cy + '" x2="' + px.toFixed(1) + '" y2="' + py.toFixed(1) + '" stroke="' + C.curve + '" stroke-width="2.6"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + px.toFixed(1) + '" y2="' + cy + '" stroke="' + C.ok + '" stroke-width="2.2" stroke-dasharray="4 2"/>' +
      '<line x1="' + cx + '" y1="' + cy + '" x2="' + px.toFixed(1) + '" y2="' + cy + '" stroke="' + C.warn + '" stroke-width="2.8"/>' +
      '<path d="M ' + (cx + 26) + ' ' + cy + ' A 26 26 0 0 0 ' + (cx + 26 * Math.cos(rad)).toFixed(1) + ' ' + (cy - 26 * Math.sin(rad)).toFixed(1) + '" fill="none" stroke="' + C.accent + '" stroke-width="2"/>' +
      haloText(cx + 34, cy - 10, 'θ', { fill: C.accent, size: 12.5 }) +
      '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="4.8" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      leaderLabel(px, py, 192, 62, '(cosθ, sinθ)', { fill: C.text, border: C.curve, size: 12 }) +
      haloText(px + 10, 126, 'sinθ', { fill: C.ok, size: 12, anchor: 'start' }) +
      haloText((cx + px) / 2, cy + 20, 'cosθ', { fill: C.warn, size: 12 }) +
      haloText(cx + r + 12, cy + 19, '1', { fill: C.sub, size: 12 }) +
      // 区切り線
      '<line x1="264" y1="22" x2="264" y2="282" stroke="' + C.grid + '" stroke-dasharray="4 3"/>' +
      // 右パネル: 三角関数の合成
      haloText(406, 28, '合成 a sinθ + b cosθ', { fill: C.ok, size: 13.5 }) +
      '<line x1="286" y1="200" x2="508" y2="200" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<line x1="306" y1="226" x2="306" y2="54" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<polygon points="306,200 438,200 438,96" fill="' + C.ok + '" fill-opacity="0.14" stroke="' + C.ok + '" stroke-width="2.4" stroke-linejoin="round"/>' +
      '<path d="M 340 200 A 34 34 0 0 0 332.7 178.9" fill="none" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      haloText(352, 189, 'α', { fill: C.warn, size: 12.5 }) +
      '<circle cx="438" cy="96" r="4.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(440, 78, '(a, b)', { fill: C.text, size: 12.5 }) +
      labelPill(344, 122, '√(a²+b²)', { fill: C.ok, border: C.ok, size: 12 }) +
      haloText(372, 222, 'a (sin係数)', { fill: C.text, size: 12 }) +
      haloText(452, 150, 'b', { fill: C.accent, size: 13, anchor: 'start' }) +
      labelPill(402, 266, '= √(a²+b²) sin(θ + α)', { fill: C.curve, border: C.curve, size: 12.5 });
    return wrapSvg('math-trig-unit-circle', '単位円と三角関数の合成の図解', body, '0 0 544 300');
  }

  // 6. 点と直線の距離・円との位置関係
  function svgFigDistance() {
    const x1 = 36, y1 = 230, x2 = 282, y2 = 132;
    const dx = x2 - x1, dy = y2 - y1;
    const len2 = dx * dx + dy * dy;
    const len = Math.sqrt(len2);
    const px = 140, py = 92;
    const t = ((px - x1) * dx + (py - y1) * dy) / len2;
    const hx = x1 + t * dx, hy = y1 + t * dy;
    const dist = Math.hypot(px - hx, py - hy);
    const r = 60;
    const ux = dx / len, uy = dy / len;
    const vx = (px - hx) / dist, vy = (py - hy) / dist;
    const s = 11;
    const r1x = hx + ux * s, r1y = hy + uy * s;
    const r2x = r1x + vx * s, r2y = r1y + vy * s;
    const r3x = hx + vx * s, r3y = hy + vy * s;
    const rx = px + r * Math.cos(148 * Math.PI / 180);
    const ry = py - r * Math.sin(148 * Math.PI / 180);

    const body =
      '<circle cx="' + px + '" cy="' + py + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.12" stroke="' + C.curve + '" stroke-width="2.1" stroke-dasharray="5 3"/>' +
      // 半径 r の破線
      '<line x1="' + px + '" y1="' + py + '" x2="' + rx.toFixed(1) + '" y2="' + ry.toFixed(1) + '" stroke="' + C.accent + '" stroke-width="1.9" stroke-dasharray="3 2"/>' +
      haloText((px + rx) / 2 - 4, (py + ry) / 2 - 12, 'r', { fill: C.accent, size: 13 }) +
      // 直線 l
      '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + C.axis + '" stroke-width="2.6" stroke-linecap="round"/>' +
      // 垂線 PH (距離 d)
      '<line x1="' + px + '" y1="' + py + '" x2="' + hx.toFixed(1) + '" y2="' + hy.toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.5"/>' +
      '<polyline points="' + r1x.toFixed(1) + ',' + r1y.toFixed(1) + ' ' + r2x.toFixed(1) + ',' + r2y.toFixed(1) + ' ' + r3x.toFixed(1) + ',' + r3y.toFixed(1) + '" fill="none" stroke="' + C.warn + '" stroke-width="1.7"/>' +
      '<circle cx="' + px + '" cy="' + py + '" r="5" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + hx.toFixed(1) + '" cy="' + hy.toFixed(1) + '" r="4.4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      haloText(px + 8, py - 18, 'P(x₀, y₀)', { fill: C.text, size: 13 }) +
      haloText(hx + 14, hy + 20, 'H', { fill: C.warn, size: 13 }) +
      labelPill((px + hx) / 2 + 22, (py + hy) / 2 + 4, 'd', { fill: C.warn, border: C.warn, size: 12.5, padX: 7, padY: 2.5 }) +
      labelPill(126, 260, 'l: ax + by + c = 0', { fill: C.text, border: C.border, size: 12 }) +
      // 右側解説カード
      '<rect x="302" y="66" width="222" height="164" rx="11" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="316" y="96" fill="' + C.warn + '" font-size="12" font-weight="700">d = |ax₀+by₀+c|/√(a²+b²)</text>' +
      '<line x1="316" y1="112" x2="510" y2="112" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="316" y="142" fill="' + C.ok + '" font-size="12.5" font-weight="700">d &lt; r : 異なる2点で交わる</text>' +
      '<text x="316" y="172" fill="' + C.curve + '" font-size="12.5" font-weight="700">d = r : 円に接する</text>' +
      '<text x="316" y="202" fill="' + C.bad + '" font-size="12.5" font-weight="700">d &gt; r : 共有点なし</text>';
    return wrapSvg('math-fig-distance', '点と直線の距離dと円の位置関係', body, '0 0 544 296');
  }

  // 7. 放物線と直線の面積（1/6公式）
  function svgCalculusIntegral() {
    const fPar = x => 216 - 0.0155 * (x - 178) * (x - 178);
    const xA = 96, xB = 264;
    const yA = fPar(xA), yB = fPar(xB);
    const fLine = x => yA + ((yB - yA) / (xB - xA)) * (x - xA);

    const parCurve = samplePath(x => [x, fPar(x)], 78, 282, 46);
    const fillPts = ['M ' + xA + ' ' + yA.toFixed(1)];
    for (let i = 0; i <= 34; i++) {
      const x = xA + (xB - xA) * (i / 34);
      fillPts.push('L ' + x.toFixed(1) + ' ' + fPar(x).toFixed(1));
    }
    fillPts.push('L ' + xB + ' ' + yB.toFixed(1) + ' Z');

    const body =
      '<line x1="28" y1="244" x2="314" y2="244" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-math-calculus-integral-axis)"/>' +
      haloText(322, 248, 'x', { fill: C.axis, size: 13, anchor: 'start' }) +
      '<path d="' + fillPts.join(' ') + '" fill="' + C.curve + '" fill-opacity="0.16"/>' +
      '<line x1="68" y1="' + fLine(68).toFixed(1) + '" x2="294" y2="' + fLine(294).toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.6"/>' +
      '<path d="' + parCurve + '" fill="none" stroke="' + C.curve + '" stroke-width="3.2" stroke-linecap="round"/>' +
      // 垂線 α, β
      '<line x1="' + xA + '" y1="' + yA.toFixed(1) + '" x2="' + xA + '" y2="244" stroke="' + C.grid + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      '<line x1="' + xB + '" y1="' + yB.toFixed(1) + '" x2="' + xB + '" y2="244" stroke="' + C.grid + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      '<circle cx="' + xA + '" cy="' + yA.toFixed(1) + '" r="4.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + xB + '" cy="' + yB.toFixed(1) + '" r="4.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(xA, 266, 'α', { fill: C.text, size: 13.5 }) +
      haloText(xB, 266, 'β', { fill: C.text, size: 13.5 }) +
      labelPill(180, 160, 'S', { fill: C.text, border: C.curve, size: 15, padX: 11, padY: 3.5 }) +
      haloText(286, fLine(286) - 14, '直線', { fill: C.warn, size: 12 }) +
      // 公式カード
      '<rect x="332" y="102" width="192" height="104" rx="11" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="428" y="134" fill="' + C.curve + '" font-size="14" font-weight="700" text-anchor="middle">1/6 公式</text>' +
      '<line x1="348" y1="148" x2="508" y2="148" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="428" y="178" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">S = |a|/6 · (β − α)³</text>';
    return wrapSvg('math-calculus-integral', '定積分と1/6公式による放物線と直線の面積', body, '0 0 544 296');
  }

  // 8. 3次関数「8等分ボックス」と変曲点対称性
  function svgCubic8Box() {
    const cx = 176, cy = 152, dx = 64, dy = 24;
    const fCubic = t => [cx + t * dx, cy - (t * t * t - 3 * t) * dy];
    const curve = samplePath(fCubic, -2.06, 2.06, 58);

    const x0 = cx - 2 * dx, x4 = cx + 2 * dx;
    const yTop = cy - 2 * dy, yBot = cy + 2 * dy;
    let grid = '';
    for (let i = 0; i <= 4; i++) {
      const gx = x0 + i * dx;
      grid += '<line x1="' + gx + '" y1="' + yTop + '" x2="' + gx + '" y2="' + yBot + '" stroke="' + (i === 2 ? C.ok : C.grid) + '" stroke-width="' + (i === 2 ? '1.5' : '1.1') + '" stroke-dasharray="' + (i === 2 ? '3 2' : 'none') + '"/>';
    }
    for (let j = 0; j <= 2; j++) {
      const gy = yTop + j * (2 * dy);
      grid += '<line x1="' + x0 + '" y1="' + gy + '" x2="' + x4 + '" y2="' + gy + '" stroke="' + (j === 1 ? C.ok : C.grid) + '" stroke-width="' + (j === 1 ? '1.5' : '1.1') + '" stroke-dasharray="' + (j === 1 ? '3 2' : 'none') + '"/>';
    }

    const body =
      '<rect x="' + x0 + '" y="' + yTop + '" width="' + (4 * dx) + '" height="' + (4 * dy) + '" fill="' + C.curve + '" fill-opacity="0.10" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      grid +
      // 上端接線（極大から交点へ 1:2）
      '<line x1="' + (cx - dx) + '" y1="' + yTop + '" x2="' + x4 + '" y2="' + yTop + '" stroke="' + C.warn + '" stroke-width="2" stroke-dasharray="4 2"/>' +
      '<path d="' + curve + '" fill="none" stroke="' + C.curve + '" stroke-width="3.2" stroke-linecap="round"/>' +
      // 上段 1:2 ブラケット
      '<line x1="' + (cx - dx) + '" y1="54" x2="' + x4 + '" y2="54" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<line x1="' + (cx - dx) + '" y1="48" x2="' + (cx - dx) + '" y2="60" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<line x1="' + cx + '" y1="48" x2="' + cx + '" y2="60" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<line x1="' + x4 + '" y1="48" x2="' + x4 + '" y2="60" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      haloText(cx - dx * 0.5, 38, '1', { fill: C.text, size: 12.5 }) +
      haloText(cx + dx, 38, '2（1:2の法則）', { fill: C.warn, size: 12.5 }) +
      // 重要点
      '<circle cx="' + (cx - dx) + '" cy="' + yTop + '" r="4.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="4.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + (cx + dx) + '" cy="' + yBot + '" r="4.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + x4 + '" cy="' + yTop + '" r="4.8" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      // ラベル
      haloText(cx - dx, yTop - 16, '極大', { fill: C.warn, size: 12.5 }) +
      haloText(x4, yTop - 16, '接線交点', { fill: C.curve, size: 12, anchor: 'end' }) +
      haloText(cx + dx, yBot + 22, '極小', { fill: C.warn, size: 12.5 }) +
      leaderLabel(cx, cy, 134, 260, '変曲点 (点対称)', { fill: C.ok, border: C.ok, size: 12 }) +
      // 右側解説カード
      '<rect x="336" y="54" width="194" height="186" rx="11" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="350" y="84" fill="' + C.curve + '" font-size="13.5" font-weight="700">8等分ボックス</text>' +
      '<line x1="350" y1="98" x2="516" y2="98" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="350" y="126" fill="' + C.text + '" font-size="12" font-weight="600">幅はすべて等間隔</text>' +
      '<text x="350" y="154" fill="' + C.ok + '" font-size="12" font-weight="700">変曲点で点対称</text>' +
      '<text x="350" y="182" fill="' + C.warn + '" font-size="12" font-weight="700">極値差 = 4|a|h³</text>' +
      '<text x="350" y="210" fill="' + C.curve + '" font-size="12" font-weight="700">面積 |a|/12·(β−α)⁴</text>';
    return wrapSvg('math-cubic-8box', '3次関数の8等分ボックスと変曲点対称性・1:2の法則', body, '0 0 548 302');
  }

  // 9. 円周角・接弦定理と方べきの定理
  function svgCirclePower() {
    // 左パネル: 円中心 (154, 132), r=64, 外部点 P(34, 182)
    const ox = 154, oy = 132, r = 64;
    const px = 34, py = 182;
    const d = Math.hypot(px - ox, py - oy);
    const baseAng = Math.atan2(py - oy, px - ox);
    const alpha = Math.acos(r / d);
    const angT = baseAng + alpha;
    const tx = ox + r * Math.cos(angT);
    const ty = oy + r * Math.sin(angT);
    const dyLine = py - oy;
    const dxLine = Math.sqrt(r * r - dyLine * dyLine);
    const ax = ox - dxLine, bx = ox + dxLine;

    // 右パネル: 円中心 (408, 132), r2=64
    const ox2 = 408, oy2 = 132, r2 = 64;
    const onCircle = deg => [ox2 + r2 * Math.cos(deg * Math.PI / 180), oy2 + r2 * Math.sin(deg * Math.PI / 180)];
    const [a2x, a2y] = onCircle(164);
    const [b2x, b2y] = onCircle(354);
    const [c2x, c2y] = onCircle(232);
    const [d2x, d2y] = onCircle(52);
    const den = (a2x - b2x) * (c2y - d2y) - (a2y - b2y) * (c2x - d2x);
    const p2x = ((a2x * b2y - a2y * b2x) * (c2x - d2x) - (a2x - b2x) * (c2x * d2y - c2y * d2x)) / den;
    const p2y = ((a2x * b2y - a2y * b2x) * (c2y - d2y) - (a2y - b2y) * (c2x * d2y - c2y * d2x)) / den;

    const outPos = (x, y, cx0, cy0, dist) => {
      const vx = x - cx0, vy = y - cy0;
      const vl = Math.hypot(vx, vy) || 1;
      return [x + (vx / vl) * dist, y + (vy / vl) * dist];
    };
    const [tlx, tly] = outPos(tx, ty, ox, oy, 18);
    const [a2lx, a2ly] = outPos(a2x, a2y, ox2, oy2, 18);
    const [b2lx, b2ly] = outPos(b2x, b2y, ox2, oy2, 18);
    const [c2lx, c2ly] = outPos(c2x, c2y, ox2, oy2, 18);
    const [d2lx, d2ly] = outPos(d2x, d2y, ox2, oy2, 18);

    const body =
      // 左パネル
      haloText(136, 30, '接弦定理・方べき (接線)', { fill: C.curve, size: 13.5 }) +
      '<circle cx="' + ox + '" cy="' + oy + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.11" stroke="' + C.curve + '" stroke-width="2.2"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + (bx + 22).toFixed(1) + '" y2="' + py + '" stroke="' + C.ok + '" stroke-width="2.3"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + (tx + (tx - px) * 0.22).toFixed(1) + '" y2="' + (ty + (ty - py) * 0.22).toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.4"/>' +
      '<polygon points="' + tx.toFixed(1) + ',' + ty.toFixed(1) + ' ' + ax.toFixed(1) + ',' + py + ' ' + bx.toFixed(1) + ',' + py + '" fill="' + C.warn + '" fill-opacity="0.14" stroke="' + C.axis + '" stroke-width="1.4" stroke-dasharray="3 2"/>' +
      '<circle cx="' + px + '" cy="' + py + '" r="4.4" fill="' + C.text + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + tx.toFixed(1) + '" cy="' + ty.toFixed(1) + '" r="4.6" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="' + ax.toFixed(1) + '" cy="' + py + '" r="4.4" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + bx.toFixed(1) + '" cy="' + py + '" r="4.4" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      haloText(28, 204, 'P', { fill: C.text, size: 13 }) +
      haloText(tlx, tly + 4, 'T', { fill: C.warn, size: 13 }) +
      haloText(ax, py + 22, 'A', { fill: C.ok, size: 13 }) +
      haloText(bx, py + 22, 'B', { fill: C.ok, size: 13 }) +
      labelPill(136, 242, 'PA·PB = PT²', { fill: C.warn, border: C.warn, size: 12.5 }) +
      haloText(136, 276, '接弦: ∠PTA = ∠ABT', { fill: C.sub, size: 12 }) +
      // 区切り線
      '<line x1="272" y1="22" x2="272" y2="282" stroke="' + C.grid + '" stroke-dasharray="4 3"/>' +
      // 右パネル
      haloText(408, 30, '方べきの定理 (2弦)', { fill: C.ok, size: 13.5 }) +
      '<circle cx="' + ox2 + '" cy="' + oy2 + '" r="' + r2 + '" fill="' + C.ok + '" fill-opacity="0.11" stroke="' + C.ok + '" stroke-width="2.2"/>' +
      '<line x1="' + a2x.toFixed(1) + '" y1="' + a2y.toFixed(1) + '" x2="' + b2x.toFixed(1) + '" y2="' + b2y.toFixed(1) + '" stroke="' + C.curve + '" stroke-width="2.4"/>' +
      '<line x1="' + c2x.toFixed(1) + '" y1="' + c2y.toFixed(1) + '" x2="' + d2x.toFixed(1) + '" y2="' + d2y.toFixed(1) + '" stroke="' + C.accent + '" stroke-width="2.4"/>' +
      '<circle cx="' + a2x.toFixed(1) + '" cy="' + a2y.toFixed(1) + '" r="4.2" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + b2x.toFixed(1) + '" cy="' + b2y.toFixed(1) + '" r="4.2" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + c2x.toFixed(1) + '" cy="' + c2y.toFixed(1) + '" r="4.2" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + d2x.toFixed(1) + '" cy="' + d2y.toFixed(1) + '" r="4.2" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + p2x.toFixed(1) + '" cy="' + p2y.toFixed(1) + '" r="4.8" fill="' + C.text + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(a2lx, a2ly + 4, 'A', { fill: C.curve, size: 13 }) +
      haloText(b2lx, b2ly + 4, 'B', { fill: C.curve, size: 13 }) +
      haloText(c2lx, c2ly + 4, 'C', { fill: C.accent, size: 13 }) +
      haloText(d2lx, d2ly + 4, 'D', { fill: C.accent, size: 13 }) +
      haloText(p2x + 19, p2y - 10, 'P', { fill: C.text, size: 13 }) +
      labelPill(408, 242, 'PA·PB = PC·PD', { fill: C.ok, border: C.ok, size: 12.5 }) +
      haloText(408, 276, '円周角の定理で相似', { fill: C.sub, size: 12 });
    return wrapSvg('math-circle-power', '接弦定理と方べきの定理の図解', body, '0 0 544 302');
  }

  // 10. 正規分布 N(μ, σ²) と 1σ/2σ/3σ
  function svgNormalDist() {
    const cx = 272, baseY = 194, sx = 64, amp = 132;
    const gauss = z => [cx + z * sx, baseY - amp * Math.exp(-0.5 * z * z)];
    const bandPath = (z1, z2) => {
      const pts = ['M ' + (cx + z1 * sx).toFixed(1) + ' ' + baseY];
      for (let i = 0; i <= 30; i++) {
        const z = z1 + (z2 - z1) * (i / 30);
        const p = gauss(z);
        pts.push('L ' + p[0].toFixed(1) + ' ' + p[1].toFixed(1));
      }
      pts.push('L ' + (cx + z2 * sx).toFixed(1) + ' ' + baseY + ' Z');
      return pts.join(' ');
    };
    const fullCurve = samplePath(gauss, -3.35, 3.35, 70);

    const ticks = [
      [-3, '−3σ'], [-2, '−2σ'], [-1, '−1σ'], [0, 'μ'], [1, '+1σ'], [2, '+2σ'], [3, '+3σ']
    ].map(([z, lbl]) => {
      const x = (cx + z * sx).toFixed(1);
      return (
        '<line x1="' + x + '" y1="' + baseY + '" x2="' + x + '" y2="' + (baseY + 7) + '" stroke="' + C.axis + '" stroke-width="1.4"/>' +
        haloText(x, baseY + 26, lbl, { fill: z === 0 ? C.curve : C.text, size: 12 })
      );
    }).join('');

    const body =
      '<path d="' + bandPath(-3, 3) + '" fill="' + C.warn + '" fill-opacity="0.12"/>' +
      '<path d="' + bandPath(-2, 2) + '" fill="' + C.ok + '" fill-opacity="0.15"/>' +
      '<path d="' + bandPath(-1, 1) + '" fill="' + C.curve + '" fill-opacity="0.20"/>' +
      '<line x1="28" y1="' + baseY + '" x2="516" y2="' + baseY + '" stroke="' + C.axis + '" stroke-width="1.7"/>' +
      '<line x1="' + cx + '" y1="52" x2="' + cx + '" y2="' + baseY + '" stroke="' + C.curve + '" stroke-width="1.5" stroke-dasharray="4 3"/>' +
      '<path d="' + fullCurve + '" fill="none" stroke="' + C.curve + '" stroke-width="3.2" stroke-linecap="round"/>' +
      ticks +
      labelPill(cx, 134, '68.3% (±1σ)', { fill: C.text, border: C.curve, size: 12.5 }) +
      haloText(272, 30, '正規分布 N(μ, σ²) の経験則', { fill: C.text, size: 14 }) +
      labelPill(92, 260, '±1σ: 68.3%', { fill: C.curve, border: C.curve, size: 12 }) +
      labelPill(272, 260, '±2σ: 95.4% (z=1.96)', { fill: C.ok, border: C.ok, size: 12 }) +
      labelPill(452, 260, '±3σ: 99.7%', { fill: C.warn, border: C.warn, size: 12 });
    return wrapSvg('math-normal-dist', '正規分布の1σ・2σ・3σの確率範囲（68.3%・95.4%・99.7%）', body, '0 0 544 296');
  }

  // 11. ベクトルの内積・正射影・共線条件
  function svgVectorInnerProduct() {
    const body =
      // 左パネル: 内積と正射影
      haloText(136, 30, '内積と正射影 (符号付き長)', { fill: C.curve, size: 13.5 }) +
      '<line x1="164" y1="78" x2="164" y2="188" stroke="' + C.axis + '" stroke-width="1.5" stroke-dasharray="4 2"/>' +
      '<polyline points="164,176 152,176 152,188" fill="none" stroke="' + C.axis + '" stroke-width="1.4"/>' +
      '<line x1="40" y1="188" x2="164" y2="188" stroke="' + C.warn + '" stroke-width="5" stroke-opacity="0.62"/>' +
      '<line x1="40" y1="188" x2="232" y2="188" stroke="' + C.curve + '" stroke-width="2.8" marker-end="url(#arr-math-vector-inner-product-curve)"/>' +
      '<line x1="40" y1="188" x2="164" y2="78" stroke="' + C.ok + '" stroke-width="2.8" marker-end="url(#arr-math-vector-inner-product-ok)"/>' +
      '<path d="M 74 188 A 34 34 0 0 0 65.4 165.4" fill="none" stroke="' + C.accent + '" stroke-width="2"/>' +
      haloText(84, 174, 'θ', { fill: C.accent, size: 12.5 }) +
      haloText(28, 206, 'O', { fill: C.sub, size: 12.5 }) +
      haloText(164, 210, 'H', { fill: C.sub, size: 12 }) +
      vecLabel(218, 214, 'a', C.curve, 13.5) +
      vecLabel(84, 118, 'b', C.ok, 13.5) +
      labelPill(98, 222, '|b|cosθ', { fill: C.warn, border: C.warn, size: 12, padX: 7, padY: 3 }) +
      svgMathRow(136, 268, [
        { text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true },
        { text: ' = |' }, { text: 'a', vec: true }, { text: '||' }, { text: 'b', vec: true }, { text: '|cosθ' }
      ], C.text, 12.5, { pill: true }) +
      // 区切り線
      '<line x1="272" y1="22" x2="272" y2="286" stroke="' + C.grid + '" stroke-dasharray="4 3"/>' +
      // 右パネル: 共線条件 s + t = 1
      haloText(408, 30, '一直線上 (係数和 s+t=1)', { fill: C.ok, size: 13.5 }) +
      '<line x1="316" y1="56" x2="516" y2="178" stroke="' + C.axis + '" stroke-width="1.6" stroke-dasharray="4 3"/>' +
      '<line x1="300" y1="208" x2="342" y2="73" stroke="' + C.curve + '" stroke-width="2.5" marker-end="url(#arr-math-vector-inner-product-curve)"/>' +
      '<line x1="300" y1="208" x2="494" y2="165" stroke="' + C.curve + '" stroke-width="2.5" marker-end="url(#arr-math-vector-inner-product-curve)"/>' +
      '<line x1="300" y1="208" x2="426" y2="124" stroke="' + C.warn + '" stroke-width="2.8" marker-end="url(#arr-math-vector-inner-product-warn)"/>' +
      '<circle cx="342" cy="73" r="4.5" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="494" cy="165" r="4.5" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="426" cy="124" r="5" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      haloText(290, 224, 'O', { fill: C.sub, size: 12.5 }) +
      haloText(328, 60, 'A', { fill: C.curve, size: 13 }) +
      haloText(510, 178, 'B', { fill: C.curve, size: 13 }) +
      haloText(438, 108, 'P', { fill: C.warn, size: 13 }) +
      svgMathRow(408, 268, [
        { text: 'OP', vec: true },
        { text: ' = s' },
        { text: 'OA', vec: true },
        { text: ' + t' },
        { text: 'OB', vec: true },
        { text: ' (s+t=1)' }
      ], C.warn, 12, { pill: true });
    return wrapSvg('math-vector-inner-product', 'ベクトルの内積・正射影と共線条件の図解', body, '0 0 544 302');
  }

  // 12. てこの原理（加重重心）と面積比
  function svgVectorLever() {
    const ax = 138, ay = 50, bx = 38, by = 224, cx = 242, cy = 224;
    const px = (2 * ax + 3 * bx + 1 * cx) / 6;
    const py = (2 * ay + 3 * by + 1 * cy) / 6;
    const dx = (3 * bx + 1 * cx) / 4;
    const body =
      '<polygon points="' + ax + ',' + ay + ' ' + bx + ',' + by + ' ' + cx + ',' + cy + '" fill="' + C.curve + '" fill-opacity="0.11" stroke="' + C.curve + '" stroke-width="2.4" stroke-linejoin="round"/>' +
      '<polygon points="' + px.toFixed(1) + ',' + py.toFixed(1) + ' ' + bx + ',' + by + ' ' + cx + ',' + cy + '" fill="' + C.warn + '" fill-opacity="0.17"/>' +
      '<line x1="' + ax + '" y1="' + ay + '" x2="' + dx.toFixed(1) + '" y2="' + by + '" stroke="' + C.ok + '" stroke-width="1.9" stroke-dasharray="4 3"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + bx + '" y2="' + by + '" stroke="' + C.warn + '" stroke-width="2.1"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + cx + '" y2="' + cy + '" stroke="' + C.warn + '" stroke-width="2.1"/>' +
      '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="5.2" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.7"/>' +
      '<circle cx="' + dx.toFixed(1) + '" cy="' + by + '" r="4.4" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      // 頂点と重み
      haloText(138, 30, 'A (重み a)', { fill: C.text, size: 12.5 }) +
      haloText(38, 250, 'B (b)', { fill: C.text, size: 12.5 }) +
      haloText(dx, 250, 'D', { fill: C.ok, size: 12.5 }) +
      haloText(242, 250, 'C (c)', { fill: C.text, size: 12.5 }) +
      haloText(px - 18, py - 10, 'P', { fill: C.warn, size: 13.5 }) +
      // 逆比・面積比（ピルで線上重なり完全防止）
      labelPill(63, 224, 'c', { fill: C.ok, border: C.ok, size: 12, padX: 6, padY: 2 }) +
      labelPill(165, 224, 'b', { fill: C.ok, border: C.ok, size: 12, padX: 6, padY: 2 }) +
      labelPill(148, 194, '△PBC ∝ a', { fill: C.warn, border: C.warn, size: 12 }) +
      // 右側まとめカード
      '<rect x="278" y="30" width="256" height="236" rx="11" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="294" y="60" fill="' + C.warn + '" font-size="13.5" font-weight="700">加重重心（てこの原理）</text>' +
      svgMathRow(406, 98, [
        { text: 'a' }, { text: 'PA', vec: true },
        { text: ' + b' }, { text: 'PB', vec: true },
        { text: ' + c' }, { text: 'PC', vec: true },
        { text: ' = ' }, { text: '0', vec: true }
      ], C.text, 12, { halo: false }) +
      '<text x="294" y="130" fill="' + C.warn + '" font-size="12" font-weight="700">△PBC:△PCA:△PAB = a:b:c</text>' +
      '<text x="294" y="158" fill="' + C.ok + '" font-size="12" font-weight="700">BD : DC = c : b（逆比）</text>' +
      '<line x1="294" y1="176" x2="518" y2="176" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="294" y="204" fill="' + C.curve + '" font-size="12.5" font-weight="700">正射影ベクトル</text>' +
      svgMathRow(406, 240, [
        { text: 'OH', vec: true },
        { text: ' = {(' },
        { text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true },
        { text: ')/|' },
        { text: 'a', vec: true },
        { text: '|²}' },
        { text: 'a', vec: true }
      ], C.curve, 12, { halo: false });
    return wrapSvg('math-vector-lever', 'てこの原理（加重重心）と面積比の図解', body, '0 0 554 298');
  }

  // 13. 2次曲線（放物線・楕円・双曲線）
  function svgConicsOverview() {
    // 3カード x=18, 200, 382 (各 w=170, h=256, y=22, gap=12, 右端=552) viewBox 570x300
    // 1) 放物線: 頂点(68, 150), 焦点 F(92, 150), 準線 x=44
    const par = samplePath(t => [68 + 0.015 * t * t, 150 + t], -58, 58, 38);
    const parPy = 150 - 44;
    const parPx = 68 + 0.015 * 44 * 44;
    // 2) 楕円: (285, 150), rx=60, ry=38, c=46.4 => F'(238.6, 150), F(331.4, 150)
    const ellPx = 285 + 60 * Math.cos(55 * Math.PI / 180);
    const ellPy = 150 - 38 * Math.sin(55 * Math.PI / 180);
    // 3) 双曲線: (467, 150), a=24, b=28, c=36.9 => F'(430.1, 150), F(503.9, 150)
    const hypR = samplePath(t => [467 + 24 * Math.cosh(t), 150 - 28 * Math.sinh(t)], -1.32, 1.32, 30);
    const hypL = samplePath(t => [467 - 24 * Math.cosh(t), 150 - 28 * Math.sinh(t)], -1.32, 1.32, 30);

    const body =
      '<rect x="18" y="22" width="170" height="256" rx="11" fill="' + C.curve + '" fill-opacity="0.10" stroke="' + C.border + '" stroke-width="1.25"/>' +
      '<rect x="200" y="22" width="170" height="256" rx="11" fill="' + C.ok + '" fill-opacity="0.10" stroke="' + C.border + '" stroke-width="1.25"/>' +
      '<rect x="382" y="22" width="170" height="256" rx="11" fill="' + C.accent + '" fill-opacity="0.10" stroke="' + C.border + '" stroke-width="1.25"/>' +
      // 1) 放物線
      haloText(103, 46, '放物線', { fill: C.curve, size: 13.5 }) +
      haloText(103, 66, 'y² = 4px', { fill: C.sub, size: 12 }) +
      '<line x1="30" y1="150" x2="176" y2="150" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<line x1="44" y1="84" x2="44" y2="206" stroke="' + C.warn + '" stroke-width="1.7" stroke-dasharray="3 2"/>' +
      '<polyline points="44,' + parPy + ' ' + parPx.toFixed(1) + ',' + parPy + ' 92,150" fill="none" stroke="' + C.accent + '" stroke-width="1.6" stroke-dasharray="3 2"/>' +
      '<path d="' + par + '" fill="none" stroke="' + C.curve + '" stroke-width="2.7"/>' +
      '<circle cx="' + parPx.toFixed(1) + '" cy="' + parPy + '" r="4" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="92" cy="150" r="4.2" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(102, 174, 'F(p,0)', { fill: C.warn, size: 12 }) +
      haloText(114, parPy - 8, 'P', { fill: C.accent, size: 12 }) +
      haloText(32, parPy - 6, 'H', { fill: C.warn, size: 12 }) +
      haloText(58, 224, 'x=−p', { fill: C.warn, size: 12 }) +
      labelPill(103, 254, 'PF = PH', { fill: C.text, border: C.curve, size: 12 }) +
      // 2) 楕円
      haloText(285, 46, '楕円', { fill: C.ok, size: 13.5 }) +
      haloText(285, 66, 'x²/a²+y²/b²=1', { fill: C.sub, size: 12 }) +
      '<line x1="212" y1="150" x2="358" y2="150" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<line x1="285" y1="92" x2="285" y2="208" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<ellipse cx="285" cy="150" rx="60" ry="38" fill="' + C.ok + '" fill-opacity="0.13" stroke="' + C.ok + '" stroke-width="2.7"/>' +
      '<polyline points="238.6,150 ' + ellPx.toFixed(1) + ',' + ellPy.toFixed(1) + ' 331.4,150" fill="none" stroke="' + C.warn + '" stroke-width="1.6" stroke-dasharray="3 2"/>' +
      '<circle cx="238.6" cy="150" r="4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="331.4" cy="150" r="4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="' + ellPx.toFixed(1) + '" cy="' + ellPy.toFixed(1) + '" r="4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(238.6, 174, "F'", { fill: C.warn, size: 12 }) +
      haloText(331.4, 174, 'F', { fill: C.warn, size: 12 }) +
      haloText(ellPx + 10, ellPy - 10, 'P', { fill: C.warn, size: 12 }) +
      labelPill(285, 254, "PF + PF' = 2a", { fill: C.text, border: C.ok, size: 12 }) +
      // 3) 双曲線
      haloText(467, 46, '双曲線', { fill: C.accent, size: 13.5 }) +
      haloText(467, 66, 'x²/a²−y²/b²=1', { fill: C.sub, size: 12 }) +
      '<line x1="394" y1="150" x2="540" y2="150" stroke="' + C.axis + '" stroke-width="1.3"/>' +
      '<line x1="406" y1="222" x2="528" y2="78" stroke="' + C.axis + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<line x1="406" y1="78" x2="528" y2="222" stroke="' + C.axis + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<path d="' + hypR + '" fill="none" stroke="' + C.accent + '" stroke-width="2.7"/>' +
      '<path d="' + hypL + '" fill="none" stroke="' + C.accent + '" stroke-width="2.7"/>' +
      '<circle cx="430.1" cy="150" r="4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="503.9" cy="150" r="4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(426, 174, "F'", { fill: C.curve, size: 12 }) +
      haloText(508, 174, 'F', { fill: C.curve, size: 12 }) +
      labelPill(467, 254, "|PF−PF'| = 2a", { fill: C.text, border: C.accent, size: 12 });
    return wrapSvg('math-conics-overview', '2次曲線（放物線・楕円・双曲線）の焦点と漸近線', body, '0 0 570 300');
  }

  // 14. 複素数平面：極形式と積による回転・拡大
  function svgComplexRotation() {
    const ox = 86, oy = 216;
    const z1x = ox + 98 * Math.cos(24 * Math.PI / 180);
    const z1y = oy - 98 * Math.sin(24 * Math.PI / 180);
    const arcEndX = ox + 98 * Math.cos(66 * Math.PI / 180);
    const arcEndY = oy - 98 * Math.sin(66 * Math.PI / 180);
    const z2x = ox + 152 * Math.cos(66 * Math.PI / 180);
    const z2y = oy - 152 * Math.sin(66 * Math.PI / 180);

    const body =
      '<line x1="24" y1="' + oy + '" x2="266" y2="' + oy + '" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-math-complex-rotation-axis)"/>' +
      '<line x1="' + ox + '" y1="254" x2="' + ox + '" y2="34" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-math-complex-rotation-axis)"/>' +
      haloText(272, oy + 4, 'Re', { fill: C.axis, size: 13, anchor: 'start' }) +
      haloText(ox, 24, 'Im', { fill: C.axis, size: 13 }) +
      // 単位円 (破線)
      '<circle cx="' + ox + '" cy="' + oy + '" r="60" fill="' + C.curve + '" fill-opacity="0.08" stroke="' + C.grid + '" stroke-width="1.6" stroke-dasharray="4 3"/>' +
      haloText(38, 152, '|z|=1', { fill: C.sub, size: 12 }) +
      // 回転円弧
      '<path d="M ' + z1x.toFixed(1) + ' ' + z1y.toFixed(1) + ' A 98 98 0 0 0 ' + arcEndX.toFixed(1) + ' ' + arcEndY.toFixed(1) + '" fill="none" stroke="' + C.warn + '" stroke-width="2.2" stroke-dasharray="5 3"/>' +
      // 角度弧 θ
      '<path d="M ' + (ox + 42) + ' ' + oy + ' A 42 42 0 0 0 ' + (ox + 42 * Math.cos(24 * Math.PI / 180)).toFixed(1) + ' ' + (oy - 42 * Math.sin(24 * Math.PI / 180)).toFixed(1) + '" fill="none" stroke="' + C.curve + '" stroke-width="1.8"/>' +
      // ベクトル z と wz
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + z1x.toFixed(1) + '" y2="' + z1y.toFixed(1) + '" stroke="' + C.curve + '" stroke-width="2.8" marker-end="url(#arr-math-complex-rotation-curve)"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + z2x.toFixed(1) + '" y2="' + z2y.toFixed(1) + '" stroke="' + C.ok + '" stroke-width="2.9" marker-end="url(#arr-math-complex-rotation-ok)"/>' +
      '<circle cx="' + z1x.toFixed(1) + '" cy="' + z1y.toFixed(1) + '" r="4.6" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="' + z2x.toFixed(1) + '" cy="' + z2y.toFixed(1) + '" r="4.6" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      // 偏角・点ラベル
      haloText(ox + 52, oy - 10, 'θ', { fill: C.curve, size: 12.5 }) +
      labelPill(218, 128, '+φ 回転', { fill: C.warn, border: C.warn, size: 12 }) +
      haloText(z1x + 15, z1y + 5, 'z', { fill: C.curve, size: 13.5 }) +
      haloText(z2x + 18, z2y - 6, 'wz', { fill: C.ok, size: 13.5 }) +
      haloText(ox - 16, oy + 22, 'O', { fill: C.sub, size: 12 }) +
      // 右側解説カード
      '<rect x="304" y="30" width="222" height="238" rx="11" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.3"/>' +
      '<text x="318" y="60" fill="' + C.curve + '" font-size="13.5" font-weight="700">極形式と回転拡大</text>' +
      '<text x="318" y="88" fill="' + C.text + '" font-size="12" font-weight="600">z = r(cosθ + i sinθ)</text>' +
      '<text x="318" y="114" fill="' + C.ok + '" font-size="12" font-weight="700">w = R(cosφ + i sinφ)</text>' +
      '<text x="318" y="140" fill="' + C.warn + '" font-size="12" font-weight="700">⇒ wz: R倍 &amp; +φ回転</text>' +
      '<line x1="318" y1="158" x2="512" y2="158" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="318" y="186" fill="' + C.curve + '" font-size="13" font-weight="700">ド・モアブルの定理</text>' +
      '<text x="318" y="214" fill="' + C.text + '" font-size="12" font-weight="600">zⁿ = rⁿ(cos nθ + i sin nθ)</text>' +
      '<text x="318" y="242" fill="' + C.sub + '" font-size="12" font-weight="600">単位円上: |z|=1 ⇔ z=1/z</text>' +
      '<line x1="414.2" y1="230.6" x2="420.8" y2="230.6" stroke="' + C.sub + '" stroke-width="1.4" stroke-linecap="round"/>';
    return wrapSvg('math-complex-rotation', '複素数平面における極形式と積による回転・拡大', body, '0 0 544 298');
  }

  const DIAGRAMS = {
    'math-quad-vertex': {
      title: '2次関数の軸と定義域の最大・最小',
      caption: '最小値は頂点（軸の位置）、最大値は定義域の中央 (α+β)/2 からの遠さで決まる。',
      render: svgQuadVertex
    },
    'math-quad-discriminant': {
      title: '判別式 D と2次不等式の解',
      caption: 'y = ax²+bx+c (a>0) と x軸の共有点の個数と不等式の範囲を視覚的に判定。',
      render: svgQuadDiscriminant
    },
    'math-quad-placement': {
      title: '解の配置 3条件（D・軸・端点）',
      caption: '「2解とも k より大」は ①D≧0 ②軸 p>k ③端点 f(k)>0 の3点セットで確認。',
      render: svgQuadPlacement
    },
    'math-trig-triangle': {
      title: '外接円・内接円と正弦・余弦定理',
      caption: '向かい合う辺と角・外接円 R は正弦定理、2辺挟角・3辺は余弦定理、面積と内接円 r は S = ½r(a+b+c) を活用する。',
      render: svgTrigTriangle
    },
    'math-trig-unit-circle': {
      title: '単位円と三角関数の合成',
      caption: '点 (a, b) の偏角 α をとると a sinθ + b cosθ が単一の sin にまとまる。',
      render: svgTrigUnitCircle
    },
    'math-fig-distance': {
      title: '点と直線の距離 d と円の位置関係',
      caption: '中心からの距離 d と半径 r の大小比較だけで、交点2個・接する・離れるを即判定。',
      render: svgFigDistance
    },
    'math-calculus-integral': {
      title: '放物線と直線の面積（1/6 公式）',
      caption: '2交点 α, β を持つ放物線と直線の間の面積は |a|/6 · (β−α)³ で即算できる。',
      render: svgCalculusIntegral
    },
    'math-cubic-8box': {
      title: '3次関数「8等分ボックス」と 1:2 の法則',
      caption: '変曲点を中心に対称で、極大から接線の再交点までの横幅は 1:2 に分かれる。',
      render: svgCubic8Box
    },
    'math-circle-power': {
      title: '接弦定理・方べきの定理',
      caption: '円と直線が交わるとき・接するときは相似を作らず直ちに積の等式を立てる。',
      render: svgCirclePower
    },
    'math-normal-dist': {
      title: '正規分布 N(μ, σ²) の 1σ / 2σ / 3σ',
      caption: '±1σ に約 68.3%、±2σ に約 95.4%（95%信頼区間 z=1.96）、±3σ に約 99.7% が入る。',
      render: svgNormalDist
    },
    'math-vector-inner-product': {
      title: 'ベクトルの内積・正射影と共線条件',
      caption: '内積は正射影の符号付き長さ×|a|、一直線上は係数和 s + t = 1 が基本。',
      render: svgVectorInnerProduct
    },
    'math-vector-lever': {
      title: 'てこの原理（加重重心）と面積比',
      caption: '重みの和・逆比により、3頂点の係数比 a:b:c がそのまま向かい合う三角形の面積比になる。',
      render: svgVectorLever
    },
    'math-conics-overview': {
      title: '2次曲線（放物線・楕円・双曲線）',
      caption: '焦点からの距離の和（楕円）・差（双曲線）・準線との等距離（放物線）の幾何定義。',
      render: svgConicsOverview
    },
    'math-complex-rotation': {
      title: '複素数平面の極形式と回転・拡大',
      caption: '複素数の積 wz は絶対値の積 R 倍と偏角の和 +φ 回転に対応し、|z|=1 なら z̄=1/z。',
      render: svgComplexRotation
    }
  };

  // 他教科モジュール向けの共有ヘルパー群
  const helpers = {
    C,
    escapeXml,
    estimateTextWidth,
    haloText,
    labelPill,
    leaderLabel,
    vecLabel,
    svgMathRow,
    arrowDefs,
    samplePath,
    wrapSvg
  };

  // 他教科図解モジュールが modules/ref_diagrams.js を編集せずに図解を追加登録するための API
  function register(map) {
    if (!map || typeof map !== 'object') return 0;
    let count = 0;
    for (const id of Object.keys(map)) {
      if (!id) continue;
      const spec = map[id];
      if (typeof spec === 'function') {
        DIAGRAMS[id] = {
          title: id,
          caption: '',
          render: () => spec(helpers)
        };
        count++;
      } else if (spec && typeof spec === 'object' && typeof spec.render === 'function') {
        DIAGRAMS[id] = {
          title: spec.title ? String(spec.title) : id,
          caption: spec.caption ? String(spec.caption) : '',
          render: () => spec.render(helpers)
        };
        count++;
      }
    }
    return count;
  }

  function hasDiagram(diagramId) {
    return Boolean(diagramId && Object.prototype.hasOwnProperty.call(DIAGRAMS, diagramId));
  }

  function getDiagramMeta(diagramId) {
    if (!hasDiagram(diagramId)) return null;
    const entry = DIAGRAMS[diagramId];
    return {
      id: diagramId,
      title: entry.title,
      caption: entry.caption,
      svg: entry.render()
    };
  }

  function getDiagramSvg(diagramId) {
    if (!hasDiagram(diagramId)) return '';
    return DIAGRAMS[diagramId].render();
  }

  function listDiagramIds() {
    return Object.keys(DIAGRAMS);
  }

  return {
    helpers,
    register,
    hasDiagram,
    getDiagramMeta,
    getDiagramSvg,
    listDiagramIds
  };
});
