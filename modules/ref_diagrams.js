/**
 * Reference Diagrams Module - まとめタブ用 レスポンシブ SVG 図解生成＆拡張レジストリ
 * Light（Ocean Glass）・Dark（Abyss）両テーマの --diag-* CSS 変数に追従し、
 * 背景ハロー（.svg-halo）および背景ピル（.svg-label-pill）で文字と線・図形の重なりを防止する。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.RefDiagrams = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  // 図解専用ロール配色トークン（Light / Dark 両テーマで高コントラストを維持）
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
    if ('.,:|·()[]{}\''.includes(ch)) return fs * 0.42;
    if ('=+-×/<>≦≧≠∝⇔⇒'.includes(ch)) return fs * 0.68;
    if ('²³⁴⁰¹⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉'.includes(ch)) return fs * 0.50;
    if ('αβγθφμπσΔ√∞'.includes(ch)) return fs * 0.72;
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
    const fs = o.size || 11;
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
    const fs = o.size || 10.5;
    const weight = o.weight || '700';
    const fill = o.fill || C.text;
    const bg = o.bg || C.pillBg;
    const border = o.border || C.pillBorder;
    const padX = o.padX != null ? o.padX : 8.5;
    const padY = o.padY != null ? o.padY : 3.5;
    const anchor = o.anchor || 'middle';
    const textW = estimateTextWidth(text, fs);
    const w = Math.max(o.minWidth || 0, textW + padX * 2);
    const h = fs + padY * 2;
    const rx = o.rx != null ? o.rx : Math.min(8, h / 2);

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
      '<g class="svg-label-pill">' +
        '<rect class="svg-label-pill-rect" x="' + rectX.toFixed(1) + '" y="' + rectY.toFixed(1) + '" ' +
        'width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="' + rx.toFixed(1) + '" ' +
        'fill="' + bg + '" stroke="' + border + '" stroke-width="1.1"/>' +
        '<text class="svg-label-pill-text" x="' + textX.toFixed(1) + '" y="' + textY.toFixed(1) + '" ' +
        'fill="' + fill + '" font-size="' + fs + '" font-weight="' + weight + '" text-anchor="middle">' +
        escapeXml(text) +
        '</text>' +
      '</g>'
    );
  }

  // SVG 内で結合文字 U+20D7 を使わず、線＋矢印でベクトル記号を描画する（ハロー対応）
  function vecLabel(x, y, name, color, size, opts) {
    const fs = size || 12;
    const col = color || C.text;
    const o = opts || {};
    const useHalo = o.halo !== false;
    const text = String(name || '');
    const w = Math.max(8, text.length * (fs * 0.62));
    const x1 = (x - w * 0.45).toFixed(1);
    const x2 = (x + w * 0.45).toFixed(1);
    const ay = (y - fs * 0.92).toFixed(1);
    const tipY1 = (y - fs * 0.92 - 2.2).toFixed(1);
    const tipY2 = (y - fs * 0.92 + 2.2).toFixed(1);
    const tipX = (x + w * 0.45 - 3).toFixed(1);
    const arrowPts = tipX + ',' + tipY1 + ' ' + x2 + ',' + ay + ' ' + tipX + ',' + tipY2;
    const haloUnder = useHalo
      ? '<line class="svg-vec-halo-line" x1="' + x1 + '" y1="' + ay + '" x2="' + x2 + '" y2="' + ay + '" stroke="' + C.halo + '" stroke-width="3.6" stroke-linecap="round"/>' +
        '<polyline class="svg-vec-halo-line" points="' + arrowPts + '" fill="none" stroke="' + C.halo + '" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
      : '';
    const textCls = useHalo ? ' class="svg-halo"' : '';
    return (
      '<g class="svg-vec-label">' +
        haloUnder +
        '<line x1="' + x1 + '" y1="' + ay + '" x2="' + x2 + '" y2="' + ay + '" stroke="' + col + '" stroke-width="1.35" stroke-linecap="round"/>' +
        '<polyline points="' + arrowPts + '" fill="none" stroke="' + col + '" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<text' + textCls + ' x="' + Number(x).toFixed(1) + '" y="' + Number(y).toFixed(1) + '" fill="' + col + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' + escapeXml(text) + '</text>' +
      '</g>'
    );
  }

  // 1行の数式内にベクトル記号と通常文字を混在させて描画する（ハロー・背景ピル対応）
  function svgMathRow(cx, y, parts, color, size, opts) {
    const fs = size || 10.5;
    const col = color || C.text;
    const o = opts || {};
    const useHalo = o.halo !== false;
    const usePill = Boolean(o.pill);
    const strW = (s) => estimateTextWidth(s, fs);
    const totalW = parts.reduce((acc, p) => acc + strW(p.text), 0);

    let out = '<g class="svg-math-row">';
    if (usePill) {
      const padX = o.padX != null ? o.padX : 8;
      const padY = o.padY != null ? o.padY : 4;
      const w = totalW + padX * 2;
      const h = fs + padY * 2 + 3;
      const rx = o.rx != null ? o.rx : 7;
      out +=
        '<rect class="svg-label-pill-rect" x="' + (cx - w / 2).toFixed(1) + '" y="' + (y - fs - padY + 1).toFixed(1) + '" ' +
        'width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="' + rx + '" ' +
        'fill="' + (o.bg || C.pillBg) + '" stroke="' + (o.border || C.pillBorder) + '" stroke-width="1.1"/>';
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
    const viewBox = vb || '0 0 440 245';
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
    // 左グラフ域 [28..268], 右カード [284..426]
    const fPar = x => 158 - 0.0155 * (x - 166) * (x - 166);
    const curve = samplePath(x => [x, fPar(x)], 76, 242, 42);
    const activeCurve = samplePath(x => [x, fPar(x)], 92, 212, 32);
    const yLeft = fPar(92);   // 73.1
    const yRight = fPar(212); // 125.2

    const body =
      // 軸
      '<line x1="28" y1="186" x2="266" y2="186" stroke="' + C.axis + '" stroke-width="1.4" marker-end="url(#arr-math-quad-vertex-axis)"/>' +
      '<line x1="54" y1="204" x2="54" y2="24" stroke="' + C.axis + '" stroke-width="1.4" marker-end="url(#arr-math-quad-vertex-axis)"/>' +
      haloText(272, 190, 'x', { fill: C.axis, size: 11, anchor: 'start' }) +
      haloText(54, 16, 'y', { fill: C.axis, size: 11 }) +
      haloText(43, 198, 'O', { fill: C.sub, size: 10 }) +
      // 定義域ハイライト帯 [92, 212]
      '<rect x="92" y="34" width="120" height="152" fill="' + C.curve + '" fill-opacity="0.14"/>' +
      '<line x1="92" y1="34" x2="92" y2="186" stroke="' + C.grid + '" stroke-width="1.2" stroke-dasharray="4 3"/>' +
      '<line x1="212" y1="34" x2="212" y2="186" stroke="' + C.grid + '" stroke-width="1.2" stroke-dasharray="4 3"/>' +
      '<line x1="152" y1="44" x2="152" y2="216" stroke="' + C.warn + '" stroke-width="1.2" stroke-dasharray="2 3"/>' +
      // 軸 x = p
      '<line x1="166" y1="34" x2="166" y2="186" stroke="' + C.ok + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      // 放物線（全体・定義域内）
      '<path d="' + curve + '" fill="none" stroke="' + C.axis + '" stroke-width="1.8" stroke-dasharray="4 3" opacity="0.65"/>' +
      '<path d="' + activeCurve + '" fill="none" stroke="' + C.curve + '" stroke-width="3.2" stroke-linecap="round"/>' +
      // 引き出し線（最大値・最小値）
      '<line x1="92" y1="' + yLeft.toFixed(1) + '" x2="132" y2="52" stroke="' + C.warn + '" stroke-width="1.2" stroke-dasharray="2 2"/>' +
      '<line x1="166" y1="158" x2="196" y2="170" stroke="' + C.ok + '" stroke-width="1.2" stroke-dasharray="2 2"/>' +
      // 重要点
      '<circle cx="92" cy="' + yLeft.toFixed(1) + '" r="4.6" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="166" cy="158" r="4.6" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="212" cy="' + yRight.toFixed(1) + '" r="3.8" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      // ラベル（重なりなし）
      haloText(92, 203, 'α', { fill: C.text, size: 11.5 }) +
      haloText(166, 203, 'p(軸)', { fill: C.ok, size: 11 }) +
      haloText(212, 203, 'β', { fill: C.text, size: 11.5 }) +
      labelPill(148, 226, '中央 (α+β)/2', { fill: C.warn, size: 10 }) +
      labelPill(162, 50, '最大: 遠い端 f(α)', { fill: C.warn, size: 10.5 }) +
      labelPill(218, 170, '最小: 頂点(p, q)', { fill: C.ok, size: 10 }) +
      // 右上まとめカード
      '<rect x="284" y="28" width="142" height="84" rx="9" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="294" y="49" fill="' + C.text + '" font-size="11" font-weight="700">場合分けの鉄則 (a&gt;0)</text>' +
      '<line x1="294" y1="58" x2="416" y2="58" stroke="' + C.grid + '" stroke-width="1"/>' +
      '<text x="294" y="76" fill="' + C.ok + '" font-size="10.2" font-weight="700">最小: 軸が左外/内/右外</text>' +
      '<text x="294" y="96" fill="' + C.warn + '" font-size="10.2" font-weight="700">最大: 軸と中央の左右</text>';
    return wrapSvg('math-quad-vertex', '2次関数の頂点・軸と定義域における最大値・最小値の図解', body);
  }

  // 2. 判別式 D と 2次不等式
  function svgQuadDiscriminant() {
    const p1 = samplePath(x => [x, 142 - 0.024 * (x - 81) * (x - 81)], 42, 120, 26);
    const p2 = samplePath(x => [x, 118 - 0.024 * (x - 225) * (x - 225)], 186, 264, 26);
    const p3 = samplePath(x => [x, 90 - 0.024 * (x - 369) * (x - 369)], 330, 408, 26);
    // p1 交点: 142 - 0.024*dx^2 = 118 => dx = sqrt(1000) = 31.62 => x = 49.4, 112.6
    const body =
      // 3カード枠
      '<rect x="14" y="18" width="134" height="208" rx="10" fill="' + C.curve + '" fill-opacity="0.14" stroke="' + C.border + '" stroke-width="1.1"/>' +
      '<rect x="158" y="18" width="134" height="208" rx="10" fill="' + C.ok + '" fill-opacity="0.14" stroke="' + C.border + '" stroke-width="1.1"/>' +
      '<rect x="302" y="18" width="134" height="208" rx="10" fill="' + C.bad + '" fill-opacity="0.14" stroke="' + C.border + '" stroke-width="1.1"/>' +
      // D > 0
      haloText(81, 40, 'D > 0 (2解)', { fill: C.curve, size: 12 }) +
      '<line x1="26" y1="118" x2="136" y2="118" stroke="' + C.axis + '" stroke-width="1.4"/>' +
      '<line x1="49.4" y1="118" x2="112.6" y2="118" stroke="' + C.warn + '" stroke-width="4" stroke-opacity="0.55"/>' +
      '<path d="' + p1 + '" fill="none" stroke="' + C.curve + '" stroke-width="2.6" stroke-linecap="round"/>' +
      '<circle cx="49.4" cy="118" r="3.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="112.6" cy="118" r="3.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(46, 137, 'α', { fill: C.text, size: 11 }) +
      haloText(116, 137, 'β', { fill: C.text, size: 11 }) +
      labelPill(81, 174, '>0: x<α, β<x (外)', { fill: C.ok, size: 9.8 }) +
      labelPill(81, 204, '<0: α<x<β (内)', { fill: C.warn, size: 9.8 }) +
      // D = 0
      haloText(225, 40, 'D = 0 (重解)', { fill: C.ok, size: 12 }) +
      '<line x1="170" y1="118" x2="280" y2="118" stroke="' + C.axis + '" stroke-width="1.4"/>' +
      '<path d="' + p2 + '" fill="none" stroke="' + C.ok + '" stroke-width="2.6" stroke-linecap="round"/>' +
      '<circle cx="225" cy="118" r="4" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(225, 137, 'α', { fill: C.text, size: 11 }) +
      labelPill(225, 174, '>0: x ≠ α', { fill: C.text, size: 10 }) +
      labelPill(225, 204, '<0: 解なし (≦0はx=α)', { fill: C.bad, size: 9.3 }) +
      // D < 0
      haloText(369, 40, 'D < 0 (共有点0)', { fill: C.bad, size: 12 }) +
      '<line x1="314" y1="118" x2="424" y2="118" stroke="' + C.axis + '" stroke-width="1.4"/>' +
      '<path d="' + p3 + '" fill="none" stroke="' + C.bad + '" stroke-width="2.6" stroke-linecap="round"/>' +
      labelPill(369, 174, '>0: すべての実数', { fill: C.ok, size: 10 }) +
      labelPill(369, 204, '<0: 解なし', { fill: C.bad, size: 10 });
    return wrapSvg('math-quad-discriminant', '判別式Dの符号と2次不等式の解の範囲', body, '0 0 450 245');
  }

  // 3. 2次方程式の解の配置（2解とも k より大きい）
  function svgQuadPlacement() {
    // 放物線: 頂点 (176, 166), y = 166 - 0.015*(x-176)^2, x軸 y=124
    // 交点: dx = sqrt(42/0.015) = 52.92 => α=123.1, β=228.9
    // x=k=90 => y = 166 - 0.015*86^2 = 55.06
    const fPar = x => 166 - 0.015 * (x - 176) * (x - 176);
    const curve = samplePath(x => [x, fPar(x)], 74, 264, 40);
    const yK = fPar(90);

    const body =
      '<line x1="26" y1="124" x2="270" y2="124" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-math-quad-placement-axis)"/>' +
      haloText(276, 128, 'x', { fill: C.axis, size: 11, anchor: 'start' }) +
      // x = k 境界線
      '<line x1="90" y1="24" x2="90" y2="190" stroke="' + C.warn + '" stroke-width="1.5" stroke-dasharray="4 3"/>' +
      haloText(90, 210, 'k', { fill: C.warn, size: 11.5 }) +
      // 軸 x = p
      '<line x1="176" y1="24" x2="176" y2="190" stroke="' + C.ok + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      haloText(176, 210, '軸 p', { fill: C.ok, size: 11.5 }) +
      // 軸 > k 矢印
      '<line x1="93" y1="184" x2="171" y2="184" stroke="' + C.ok + '" stroke-width="1.7" marker-end="url(#arr-math-quad-placement-ok)"/>' +
      labelPill(133, 184, 'p > k', { fill: C.ok, size: 10, padX: 6, padY: 2.5 }) +
      // 放物線
      '<path d="' + curve + '" fill="none" stroke="' + C.curve + '" stroke-width="2.9" stroke-linecap="round"/>' +
      // 端点 f(k) > 0 引き出し線
      '<line x1="90" y1="' + yK.toFixed(1) + '" x2="120" y2="38" stroke="' + C.warn + '" stroke-width="1.2" stroke-dasharray="2 2"/>' +
      '<circle cx="90" cy="' + yK.toFixed(1) + '" r="4.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      labelPill(148, 36, 'f(k) > 0', { fill: C.warn, size: 10.5 }) +
      // 解 α, β と頂点
      '<circle cx="123.1" cy="124" r="4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="228.9" cy="124" r="4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="176" cy="166" r="4" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      haloText(113, 141, 'α', { fill: C.text, size: 11.5 }) +
      haloText(239, 141, 'β', { fill: C.text, size: 11.5 }) +
      labelPill(176, 143, 'D ≧ 0', { fill: C.curve, size: 10, padX: 6, padY: 2.5 }) +
      // 右側 3条件カード
      '<rect x="288" y="28" width="138" height="106" rx="9" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="298" y="50" fill="' + C.text + '" font-size="11" font-weight="700">2解が k より大</text>' +
      '<line x1="298" y1="59" x2="416" y2="59" stroke="' + C.grid + '" stroke-width="1"/>' +
      '<text x="298" y="78" fill="' + C.curve + '" font-size="10.8" font-weight="700">① 判別式 D ≧ 0</text>' +
      '<text x="298" y="98" fill="' + C.ok + '" font-size="10.8" font-weight="700">② 軸の位置 p &gt; k</text>' +
      '<text x="298" y="118" fill="' + C.warn + '" font-size="10.8" font-weight="700">③ 端点 f(k) &gt; 0</text>';
    return wrapSvg('math-quad-placement', '2次方程式の解の配置の3条件（判別式・軸・端点）', body);
  }

  // 4. 三角比・正弦定理・余弦定理・外接円
  function svgTrigTriangle() {
    // 外接円中心 O(116, 122), R = 78
    // A: 112deg => (86.8, 49.7), B: 214deg => (51.3, 165.6), C: 334deg => (186.1, 156.2)
    const ox = 116, oy = 122, r = 78;
    const pt = deg => [ox + r * Math.cos(deg * Math.PI / 180), oy - r * Math.sin(deg * Math.PI / 180)];
    const [ax, ay] = pt(112);
    const [bx, by] = pt(214);
    const [cx, cy] = pt(334);
    const body =
      '<circle cx="' + ox + '" cy="' + oy + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.12" stroke="' + C.axis + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      '<circle cx="' + ox + '" cy="' + oy + '" r="3" fill="' + C.axis + '"/>' +
      haloText(ox + 12, oy - 6, 'O', { fill: C.sub, size: 10.5 }) +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + cx.toFixed(1) + '" y2="' + cy.toFixed(1) + '" stroke="' + C.warn + '" stroke-width="1.7" stroke-dasharray="4 2"/>' +
      haloText(156, 130, 'R', { fill: C.warn, size: 11.5 }) +
      // 三角形 ABC
      '<polygon points="' + ax.toFixed(1) + ',' + ay.toFixed(1) + ' ' + bx.toFixed(1) + ',' + by.toFixed(1) + ' ' + cx.toFixed(1) + ',' + cy.toFixed(1) + '" ' +
      'fill="' + C.curve + '" fill-opacity="0.16" stroke="' + C.curve + '" stroke-width="2.4" stroke-linejoin="round"/>' +
      // 頂点ラベル（外接円の外側へ）
      haloText(84, 34, 'A', { fill: C.text, size: 12.5 }) +
      haloText(34, 176, 'B', { fill: C.text, size: 12.5 }) +
      haloText(201, 166, 'C', { fill: C.text, size: 12.5 }) +
      // 辺ラベル
      haloText(118, 179, 'a', { fill: C.ok, size: 12 }) +
      haloText(149, 94, 'b', { fill: C.text, size: 12 }) +
      haloText(58, 102, 'c', { fill: C.text, size: 12 }) +
      // 角 A のマーク
      '<path d="M 81.2 67.3 A 18 18 0 0 0 100.3 61.8" fill="none" stroke="' + C.accent + '" stroke-width="2"/>' +
      // 右側公式ボックス
      '<rect x="224" y="24" width="202" height="196" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="236" y="49" fill="' + C.curve + '" font-size="11" font-weight="700">正弦定理（対辺と角・R）</text>' +
      '<text x="236" y="70" fill="' + C.text + '" font-size="12" font-weight="700">a / sin A = 2R</text>' +
      '<line x1="236" y1="85" x2="414" y2="85" stroke="' + C.grid + '"/>' +
      '<text x="236" y="106" fill="' + C.ok + '" font-size="11" font-weight="700">余弦定理（2辺挟角・3辺）</text>' +
      '<text x="236" y="128" fill="' + C.text + '" font-size="11.5" font-weight="700">a² = b² + c² − 2bc cos A</text>' +
      '<line x1="236" y1="143" x2="414" y2="143" stroke="' + C.grid + '"/>' +
      '<text x="236" y="164" fill="' + C.warn + '" font-size="11" font-weight="700">面積・内接円半径 r</text>' +
      '<text x="236" y="186" fill="' + C.text + '" font-size="11.5" font-weight="700">S = ½bc sin A = ½r(a+b+c)</text>';
    return wrapSvg('math-trig-triangle', '正弦定理・余弦定理と外接円半径Rの図解', body);
  }

  // 5. 単位円と三角関数の合成
  function svgTrigUnitCircle() {
    // 左パネル: 中心 (106, 128), r = 68, θ=44deg => P(154.9, 80.8)
    const cx = 106, cy = 128, r = 68;
    const rad = 44 * Math.PI / 180;
    const px = cx + r * Math.cos(rad);
    const py = cy - r * Math.sin(rad);

    // 右パネル: 原点 (252, 166), A(364, 166), B(364, 78)
    const body =
      // 左パネル: 単位円
      haloText(106, 24, '単位円 x² + y² = 1', { fill: C.curve, size: 12 }) +
      '<line x1="24" y1="' + cy + '" x2="196" y2="' + cy + '" stroke="' + C.axis + '" stroke-width="1.3" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<line x1="' + cx + '" y1="210" x2="' + cx + '" y2="40" stroke="' + C.axis + '" stroke-width="1.3" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.14" stroke="' + C.curve + '" stroke-width="1.9"/>' +
      '<line x1="' + cx + '" y1="' + cy + '" x2="' + px.toFixed(1) + '" y2="' + py.toFixed(1) + '" stroke="' + C.curve + '" stroke-width="2.4"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + px.toFixed(1) + '" y2="' + cy + '" stroke="' + C.ok + '" stroke-width="2" stroke-dasharray="3 2"/>' +
      '<line x1="' + cx + '" y1="' + cy + '" x2="' + px.toFixed(1) + '" y2="' + cy + '" stroke="' + C.warn + '" stroke-width="2.6"/>' +
      '<path d="M ' + (cx + 22) + ' ' + cy + ' A 22 22 0 0 0 ' + (cx + 22 * Math.cos(rad)).toFixed(1) + ' ' + (cy - 22 * Math.sin(rad)).toFixed(1) + '" fill="none" stroke="' + C.accent + '" stroke-width="1.8"/>' +
      haloText(cx + 27, cy - 9, 'θ', { fill: C.accent, size: 11 }) +
      '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="4.3" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="156" y2="56" stroke="' + C.curve + '" stroke-width="1.1" stroke-dasharray="2 2"/>' +
      labelPill(156, 48, '(cosθ, sinθ)', { fill: C.text, size: 10 }) +
      haloText(px + 9, 107, 'sinθ', { fill: C.ok, size: 10.5, anchor: 'start' }) +
      haloText((cx + px) / 2, cy + 16, 'cosθ', { fill: C.warn, size: 10.5 }) +
      haloText(cx + r + 10, cy + 15, '1', { fill: C.sub, size: 10.5 }) +
      // 区切り線
      '<line x1="216" y1="22" x2="216" y2="232" stroke="' + C.grid + '" stroke-dasharray="3 3"/>' +
      // 右パネル: 三角関数の合成
      haloText(334, 24, '合成 a sinθ + b cosθ', { fill: C.ok, size: 12 }) +
      '<line x1="232" y1="166" x2="422" y2="166" stroke="' + C.axis + '" stroke-width="1.3" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<line x1="252" y1="190" x2="252" y2="44" stroke="' + C.axis + '" stroke-width="1.3" marker-end="url(#arr-math-trig-unit-circle-axis)"/>' +
      '<polygon points="252,166 364,166 364,78" fill="' + C.ok + '" fill-opacity="0.16" stroke="' + C.ok + '" stroke-width="2.2" stroke-linejoin="round"/>' +
      '<path d="M 282 166 A 30 30 0 0 0 275.6 147.4" fill="none" stroke="' + C.warn + '" stroke-width="2"/>' +
      haloText(291, 156, 'α', { fill: C.warn, size: 11 }) +
      '<circle cx="364" cy="78" r="4.3" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      haloText(368, 65, '(a, b)', { fill: C.text, size: 11 }) +
      labelPill(286, 102, '√(a²+b²)', { fill: C.ok, size: 10.5 }) +
      haloText(308, 184, 'a (sin係数)', { fill: C.text, size: 10.5 }) +
      haloText(375, 122, 'b', { fill: C.accent, size: 11.5, anchor: 'start' }) +
      labelPill(334, 218, '= √(a²+b²) sin(θ + α)', { fill: C.curve, size: 11 });
    return wrapSvg('math-trig-unit-circle', '単位円と三角関数の合成の図解', body, '0 0 450 250');
  }

  // 6. 点と直線の距離・円との位置関係
  function svgFigDistance() {
    const x1 = 34, y1 = 192, x2 = 236, y2 = 112;
    const dx = x2 - x1, dy = y2 - y1;
    const len2 = dx * dx + dy * dy;
    const len = Math.sqrt(len2);
    const px = 116, py = 74;
    const t = ((px - x1) * dx + (py - y1) * dy) / len2;
    const hx = x1 + t * dx, hy = y1 + t * dy;
    const dist = Math.hypot(px - hx, py - hy); // ~79.5
    const r = 50;
    const ux = dx / len, uy = dy / len;
    const vx = (px - hx) / dist, vy = (py - hy) / dist;
    const s = 9;
    const r1x = hx + ux * s, r1y = hy + uy * s;
    const r2x = r1x + vx * s, r2y = r1y + vy * s;
    const r3x = hx + vx * s, r3y = hy + vy * s;
    // 半径 r を左斜め上方向 (145deg) に表示
    const rx = px + r * Math.cos(145 * Math.PI / 180);
    const ry = py - r * Math.sin(145 * Math.PI / 180);

    const body =
      '<circle cx="' + px + '" cy="' + py + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.14" stroke="' + C.curve + '" stroke-width="1.9" stroke-dasharray="4 3"/>' +
      // 半径 r の破線
      '<line x1="' + px + '" y1="' + py + '" x2="' + rx.toFixed(1) + '" y2="' + ry.toFixed(1) + '" stroke="' + C.accent + '" stroke-width="1.6" stroke-dasharray="3 2"/>' +
      haloText((px + rx) / 2 - 4, (py + ry) / 2 - 8, 'r', { fill: C.accent, size: 11.5 }) +
      // 直線 l
      '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + C.axis + '" stroke-width="2.4" stroke-linecap="round"/>' +
      // 垂線 PH (距離 d)
      '<line x1="' + px + '" y1="' + py + '" x2="' + hx.toFixed(1) + '" y2="' + hy.toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.3"/>' +
      '<polyline points="' + r1x.toFixed(1) + ',' + r1y.toFixed(1) + ' ' + r2x.toFixed(1) + ',' + r2y.toFixed(1) + ' ' + r3x.toFixed(1) + ',' + r3y.toFixed(1) + '" fill="none" stroke="' + C.warn + '" stroke-width="1.5"/>' +
      '<circle cx="' + px + '" cy="' + py + '" r="4.6" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + hx.toFixed(1) + '" cy="' + hy.toFixed(1) + '" r="3.8" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(px + 6, py - 14, 'P(x₀, y₀)', { fill: C.text, size: 11.5 }) +
      haloText(hx + 10, hy + 16, 'H', { fill: C.warn, size: 11.5 }) +
      labelPill((px + hx) / 2 + 16, (py + hy) / 2 + 2, 'd', { fill: C.warn, size: 11.5, padX: 6, padY: 2 }) +
      labelPill(102, 214, 'l: ax + by + c = 0', { fill: C.text, size: 10.5 }) +
      // 右側解説カード
      '<rect x="256" y="72" width="170" height="122" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="266" y="96" fill="' + C.warn + '" font-size="10.8" font-weight="700">d = |ax₀+by₀+c|/√(a²+b²)</text>' +
      '<line x1="266" y1="108" x2="416" y2="108" stroke="' + C.grid + '"/>' +
      '<text x="266" y="130" fill="' + C.ok + '" font-size="10.8" font-weight="700">d &lt; r : 異なる2点で交わる</text>' +
      '<text x="266" y="153" fill="' + C.curve + '" font-size="10.8" font-weight="700">d = r : 円に接する</text>' +
      '<text x="266" y="176" fill="' + C.bad + '" font-size="10.8" font-weight="700">d &gt; r : 共有点なし</text>';
    return wrapSvg('math-fig-distance', '点と直線の距離dと円の位置関係', body);
  }

  // 7. 放物線と直線の面積（1/6公式）
  function svgCalculusIntegral() {
    const fPar = x => 178 - 0.0145 * (x - 150) * (x - 150);
    const xA = 82, xB = 222;
    const yA = fPar(xA), yB = fPar(xB);
    const fLine = x => yA + ((yB - yA) / (xB - xA)) * (x - xA);

    const parCurve = samplePath(x => [x, fPar(x)], 68, 236, 40);
    const fillPts = ['M ' + xA + ' ' + yA.toFixed(1)];
    for (let i = 0; i <= 32; i++) {
      const x = xA + (xB - xA) * (i / 32);
      fillPts.push('L ' + x.toFixed(1) + ' ' + fPar(x).toFixed(1));
    }
    fillPts.push('L ' + xB + ' ' + yB.toFixed(1) + ' Z');

    const body =
      '<line x1="24" y1="204" x2="266" y2="204" stroke="' + C.axis + '" stroke-width="1.4" marker-end="url(#arr-math-calculus-integral-axis)"/>' +
      haloText(272, 208, 'x', { fill: C.axis, size: 11, anchor: 'start' }) +
      '<path d="' + fillPts.join(' ') + '" fill="' + C.curve + '" fill-opacity="0.16"/>' +
      '<line x1="58" y1="' + fLine(58).toFixed(1) + '" x2="248" y2="' + fLine(248).toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.4"/>' +
      '<path d="' + parCurve + '" fill="none" stroke="' + C.curve + '" stroke-width="2.9" stroke-linecap="round"/>' +
      // 垂線 α, β
      '<line x1="' + xA + '" y1="' + yA.toFixed(1) + '" x2="' + xA + '" y2="204" stroke="' + C.grid + '" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<line x1="' + xB + '" y1="' + yB.toFixed(1) + '" x2="' + xB + '" y2="204" stroke="' + C.grid + '" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<circle cx="' + xA + '" cy="' + yA.toFixed(1) + '" r="4.3" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + xB + '" cy="' + yB.toFixed(1) + '" r="4.3" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      haloText(xA, 222, 'α', { fill: C.text, size: 12 }) +
      haloText(xB, 222, 'β', { fill: C.text, size: 12 }) +
      labelPill(152, 134, 'S', { fill: C.text, size: 13.5, padX: 9, padY: 3 }) +
      haloText(246, fLine(246) - 10, '直線', { fill: C.warn, size: 10.5 }) +
      // 公式カード（放物線右端 x=236 から十分離す）
      '<rect x="272" y="96" width="154" height="78" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="349" y="122" fill="' + C.curve + '" font-size="12" font-weight="700" text-anchor="middle">1/6 公式</text>' +
      '<line x1="286" y1="132" x2="412" y2="132" stroke="' + C.grid + '"/>' +
      '<text x="349" y="156" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">S = |a|/6 · (β − α)³</text>';
    return wrapSvg('math-calculus-integral', '定積分と1/6公式による放物線と直線の面積', body);
  }

  // 8. 3次関数「8等分ボックス」と変曲点対称性
  function svgCubic8Box() {
    const cx = 152, cy = 128, dx = 56, dy = 20;
    const fCubic = t => [cx + t * dx, cy - (t * t * t - 3 * t) * dy];
    const curve = samplePath(fCubic, -2.06, 2.06, 56);

    const x0 = cx - 2 * dx, x4 = cx + 2 * dx;
    const yTop = cy - 2 * dy, yBot = cy + 2 * dy;
    let grid = '';
    for (let i = 0; i <= 4; i++) {
      const gx = x0 + i * dx;
      grid += '<line x1="' + gx + '" y1="' + yTop + '" x2="' + gx + '" y2="' + yBot + '" stroke="' + (i === 2 ? C.ok : C.grid) + '" stroke-width="' + (i === 2 ? '1.3' : '1') + '" stroke-dasharray="' + (i === 2 ? '3 2' : 'none') + '"/>';
    }
    for (let j = 0; j <= 2; j++) {
      const gy = yTop + j * (2 * dy);
      grid += '<line x1="' + x0 + '" y1="' + gy + '" x2="' + x4 + '" y2="' + gy + '" stroke="' + (j === 1 ? C.ok : C.grid) + '" stroke-width="' + (j === 1 ? '1.3' : '1') + '" stroke-dasharray="' + (j === 1 ? '3 2' : 'none') + '"/>';
    }

    const body =
      '<rect x="' + x0 + '" y="' + yTop + '" width="' + (4 * dx) + '" height="' + (4 * dy) + '" fill="' + C.curve + '" fill-opacity="0.12" stroke="' + C.axis + '" stroke-width="1.2"/>' +
      grid +
      // 上端接線（極大から交点へ 1:2）
      '<line x1="' + (cx - dx) + '" y1="' + yTop + '" x2="' + x4 + '" y2="' + yTop + '" stroke="' + C.warn + '" stroke-width="1.8" stroke-dasharray="4 2"/>' +
      '<path d="' + curve + '" fill="none" stroke="' + C.curve + '" stroke-width="2.9" stroke-linecap="round"/>' +
      // 上段 1:2 ブラケット
      '<line x1="' + (cx - dx) + '" y1="48" x2="' + x4 + '" y2="48" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<line x1="' + (cx - dx) + '" y1="43" x2="' + (cx - dx) + '" y2="53" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<line x1="' + cx + '" y1="43" x2="' + cx + '" y2="53" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<line x1="' + x4 + '" y1="43" x2="' + x4 + '" y2="53" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      haloText(cx - dx * 0.5, 36, '1', { fill: C.text, size: 11 }) +
      haloText(cx + dx, 36, '2（1:2の法則）', { fill: C.warn, size: 11 }) +
      // 重要点
      '<circle cx="' + (cx - dx) + '" cy="' + yTop + '" r="4.3" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="4.3" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + (cx + dx) + '" cy="' + yBot + '" r="4.3" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + x4 + '" cy="' + yTop + '" r="4.3" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      // 引き出し線（変曲点）
      '<line x1="' + cx + '" y1="' + cy + '" x2="' + (cx - 14) + '" y2="206" stroke="' + C.ok + '" stroke-width="1.2" stroke-dasharray="2 2"/>' +
      // ラベル
      haloText(cx - dx, yTop - 13, '極大', { fill: C.warn, size: 11 }) +
      haloText(x4 - 4, yTop - 13, '接線交点', { fill: C.curve, size: 11, anchor: 'end' }) +
      haloText(cx + dx, yBot + 18, '極小', { fill: C.warn, size: 11 }) +
      labelPill(cx - 24, 214, '変曲点 (点対称)', { fill: C.ok, size: 10.5 }) +
      // 右側解説カード
      '<rect x="292" y="48" width="144" height="142" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="302" y="72" fill="' + C.curve + '" font-size="11" font-weight="700">8等分ボックス</text>' +
      '<line x1="302" y1="81" x2="426" y2="81" stroke="' + C.grid + '"/>' +
      '<text x="302" y="102" fill="' + C.text + '" font-size="10.2" font-weight="600">幅はすべて等間隔</text>' +
      '<text x="302" y="124" fill="' + C.ok + '" font-size="10.2" font-weight="700">変曲点で点対称</text>' +
      '<text x="302" y="146" fill="' + C.warn + '" font-size="10.2" font-weight="700">極値差 = 4|a|h³</text>' +
      '<text x="302" y="168" fill="' + C.curve + '" font-size="10.2" font-weight="700">面積 |a|/12·(β−α)⁴</text>';
    return wrapSvg('math-cubic-8box', '3次関数の8等分ボックスと変曲点対称性・1:2の法則', body, '0 0 450 248');
  }

  // 9. 円周角・接弦定理と方べきの定理
  function svgCirclePower() {
    // 左パネル: 円中心 (126, 108), r=54, 外部点 P(24, 150)
    const ox = 126, oy = 108, r = 54;
    const px = 24, py = 150;
    const d = Math.hypot(px - ox, py - oy);
    const baseAng = Math.atan2(py - oy, px - ox);
    const alpha = Math.acos(r / d);
    // 接点 T（上側）
    const angT = baseAng + alpha;
    const tx = ox + r * Math.cos(angT);
    const ty = oy + r * Math.sin(angT);
    // 割線 y = py の2交点
    const dyLine = py - oy;
    const dxLine = Math.sqrt(r * r - dyLine * dyLine);
    const ax = ox - dxLine, bx = ox + dxLine;

    // 右パネル: 円中心 (338, 108), r2=54, 円周上4点を角度で厳密配置
    const ox2 = 338, oy2 = 108, r2 = 54;
    const onCircle = deg => [ox2 + r2 * Math.cos(deg * Math.PI / 180), oy2 + r2 * Math.sin(deg * Math.PI / 180)];
    const [a2x, a2y] = onCircle(164);
    const [b2x, b2y] = onCircle(354);
    const [c2x, c2y] = onCircle(232);
    const [d2x, d2y] = onCircle(52);
    // 厳密交点 P
    const den = (a2x - b2x) * (c2y - d2y) - (a2y - b2y) * (c2x - d2x);
    const p2x = ((a2x * b2y - a2y * b2x) * (c2x - d2x) - (a2x - b2x) * (c2x * d2y - c2y * d2x)) / den;
    const p2y = ((a2x * b2y - a2y * b2x) * (c2y - d2y) - (a2y - b2y) * (c2x * d2y - c2y * d2x)) / den;

    const outPos = (x, y, cx0, cy0, dist) => {
      const vx = x - cx0, vy = y - cy0;
      const vl = Math.hypot(vx, vy) || 1;
      return [x + (vx / vl) * dist, y + (vy / vl) * dist];
    };
    const [tlx, tly] = outPos(tx, ty, ox, oy, 14);
    const [a2lx, a2ly] = outPos(a2x, a2y, ox2, oy2, 14);
    const [b2lx, b2ly] = outPos(b2x, b2y, ox2, oy2, 14);
    const [c2lx, c2ly] = outPos(c2x, c2y, ox2, oy2, 14);
    const [d2lx, d2ly] = outPos(d2x, d2y, ox2, oy2, 14);

    const body =
      // 左パネル
      haloText(112, 24, '接弦定理・方べき (接線)', { fill: C.curve, size: 11.5 }) +
      '<circle cx="' + ox + '" cy="' + oy + '" r="' + r + '" fill="' + C.curve + '" fill-opacity="0.14" stroke="' + C.curve + '" stroke-width="2"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + (bx + 18).toFixed(1) + '" y2="' + py + '" stroke="' + C.ok + '" stroke-width="2"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + (tx + (tx - px) * 0.25).toFixed(1) + '" y2="' + (ty + (ty - py) * 0.25).toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      '<polygon points="' + tx.toFixed(1) + ',' + ty.toFixed(1) + ' ' + ax.toFixed(1) + ',' + py + ' ' + bx.toFixed(1) + ',' + py + '" fill="' + C.warn + '" fill-opacity="0.16" stroke="' + C.axis + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<circle cx="' + px + '" cy="' + py + '" r="3.8" fill="' + C.text + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="' + tx.toFixed(1) + '" cy="' + ty.toFixed(1) + '" r="4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="' + ax.toFixed(1) + '" cy="' + py + '" r="3.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="' + bx.toFixed(1) + '" cy="' + py + '" r="3.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      haloText(20, 168, 'P', { fill: C.text, size: 11.5 }) +
      haloText(tlx, tly + 3, 'T', { fill: C.warn, size: 11.5 }) +
      haloText(ax, py + 17, 'A', { fill: C.ok, size: 11.5 }) +
      haloText(bx, py + 17, 'B', { fill: C.ok, size: 11.5 }) +
      labelPill(112, 202, 'PA·PB = PT²', { fill: C.warn, size: 11 }) +
      haloText(112, 229, '接弦: ∠PTA = ∠ABT', { fill: C.sub, size: 10.2 }) +
      // 区切り線
      '<line x1="225" y1="20" x2="225" y2="234" stroke="' + C.grid + '" stroke-dasharray="3 3"/>' +
      // 右パネル
      haloText(338, 24, '方べきの定理 (2弦)', { fill: C.ok, size: 11.5 }) +
      '<circle cx="' + ox2 + '" cy="' + oy2 + '" r="' + r2 + '" fill="' + C.ok + '" fill-opacity="0.14" stroke="' + C.ok + '" stroke-width="2"/>' +
      '<line x1="' + a2x.toFixed(1) + '" y1="' + a2y.toFixed(1) + '" x2="' + b2x.toFixed(1) + '" y2="' + b2y.toFixed(1) + '" stroke="' + C.curve + '" stroke-width="2.2"/>' +
      '<line x1="' + c2x.toFixed(1) + '" y1="' + c2y.toFixed(1) + '" x2="' + d2x.toFixed(1) + '" y2="' + d2y.toFixed(1) + '" stroke="' + C.accent + '" stroke-width="2.2"/>' +
      '<circle cx="' + a2x.toFixed(1) + '" cy="' + a2y.toFixed(1) + '" r="3.5" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="' + b2x.toFixed(1) + '" cy="' + b2y.toFixed(1) + '" r="3.5" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="' + c2x.toFixed(1) + '" cy="' + c2y.toFixed(1) + '" r="3.5" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="' + d2x.toFixed(1) + '" cy="' + d2y.toFixed(1) + '" r="3.5" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="' + p2x.toFixed(1) + '" cy="' + p2y.toFixed(1) + '" r="4.2" fill="' + C.text + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      haloText(a2lx, a2ly + 3, 'A', { fill: C.curve, size: 11.5 }) +
      haloText(b2lx, b2ly + 3, 'B', { fill: C.curve, size: 11.5 }) +
      haloText(c2lx, c2ly + 3, 'C', { fill: C.accent, size: 11.5 }) +
      haloText(d2lx, d2ly + 3, 'D', { fill: C.accent, size: 11.5 }) +
      haloText(p2x + 15, p2y - 6, 'P', { fill: C.text, size: 11.5 }) +
      labelPill(338, 202, 'PA·PB = PC·PD', { fill: C.ok, size: 11 }) +
      haloText(338, 229, '円周角の定理で相似', { fill: C.sub, size: 10.2 });
    return wrapSvg('math-circle-power', '接弦定理と方べきの定理の図解', body, '0 0 450 250');
  }

  // 10. 正規分布 N(μ, σ²) と 1σ/2σ/3σ
  function svgNormalDist() {
    const cx = 225, baseY = 158, sx = 52, amp = 108;
    const gauss = z => [cx + z * sx, baseY - amp * Math.exp(-0.5 * z * z)];
    const bandPath = (z1, z2) => {
      const pts = ['M ' + (cx + z1 * sx).toFixed(1) + ' ' + baseY];
      for (let i = 0; i <= 28; i++) {
        const z = z1 + (z2 - z1) * (i / 28);
        const p = gauss(z);
        pts.push('L ' + p[0].toFixed(1) + ' ' + p[1].toFixed(1));
      }
      pts.push('L ' + (cx + z2 * sx).toFixed(1) + ' ' + baseY + ' Z');
      return pts.join(' ');
    };
    const fullCurve = samplePath(gauss, -3.3, 3.3, 66);

    const ticks = [
      [-3, '−3σ'], [-2, '−2σ'], [-1, '−1σ'], [0, 'μ'], [1, '+1σ'], [2, '+2σ'], [3, '+3σ']
    ].map(([z, lbl]) => {
      const x = (cx + z * sx).toFixed(1);
      return (
        '<line x1="' + x + '" y1="' + baseY + '" x2="' + x + '" y2="' + (baseY + 5) + '" stroke="' + C.axis + '"/>' +
        haloText(x, baseY + 20, lbl, { fill: z === 0 ? C.curve : C.text, size: 10.5 })
      );
    }).join('');

    const body =
      '<path d="' + bandPath(-3, 3) + '" fill="' + C.warn + '" fill-opacity="0.14"/>' +
      '<path d="' + bandPath(-2, 2) + '" fill="' + C.ok + '" fill-opacity="0.16"/>' +
      '<path d="' + bandPath(-1, 1) + '" fill="' + C.curve + '" fill-opacity="0.20"/>' +
      '<line x1="26" y1="' + baseY + '" x2="424" y2="' + baseY + '" stroke="' + C.axis + '" stroke-width="1.5"/>' +
      '<line x1="' + cx + '" y1="42" x2="' + cx + '" y2="' + baseY + '" stroke="' + C.curve + '" stroke-width="1.4" stroke-dasharray="3 3"/>' +
      '<path d="' + fullCurve + '" fill="none" stroke="' + C.curve + '" stroke-width="2.8" stroke-linecap="round"/>' +
      ticks +
      // 中央パーセントピル（中心破線を遮断して鮮明表示）
      labelPill(cx, 108, '68.3% (±1σ)', { fill: C.text, size: 11 }) +
      // タイトル＆下部サマリーピル
      haloText(225, 24, '正規分布 N(μ, σ²) の経験則', { fill: C.text, size: 12 }) +
      labelPill(80, 214, '±1σ: 68.3%', { fill: C.curve, size: 10.2 }) +
      labelPill(225, 214, '±2σ: 95.4% (z=1.96)', { fill: C.ok, size: 10.2 }) +
      labelPill(372, 214, '±3σ: 99.7%', { fill: C.warn, size: 10.2 });
    return wrapSvg('math-normal-dist', '正規分布の1σ・2σ・3σの確率範囲（68.3%・95.4%・99.7%）', body, '0 0 450 245');
  }

  // 11. ベクトルの内積・正射影・共線条件
  function svgVectorInnerProduct() {
    // 左: O(34, 152), a=(186, 152), b=(132, 62), 垂線の足 H(132, 152)
    // 右: O'(250, 170), A(286, 56), B(412, 134), P = 0.45A + 0.55B = (355.3, 98.9)
    const body =
      haloText(112, 24, '内積と正射影 (符号付き長)', { fill: C.curve, size: 11.5 }) +
      '<line x1="132" y1="62" x2="132" y2="152" stroke="' + C.axis + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<polyline points="132,142 122,142 122,152" fill="none" stroke="' + C.axis + '" stroke-width="1.2"/>' +
      '<line x1="34" y1="152" x2="132" y2="152" stroke="' + C.warn + '" stroke-width="4.5" stroke-opacity="0.65"/>' +
      '<line x1="34" y1="152" x2="190" y2="152" stroke="' + C.curve + '" stroke-width="2.5" marker-end="url(#arr-math-vector-inner-product-curve)"/>' +
      '<line x1="34" y1="152" x2="132" y2="62" stroke="' + C.ok + '" stroke-width="2.5" marker-end="url(#arr-math-vector-inner-product-ok)"/>' +
      '<path d="M 62 152 A 28 28 0 0 0 54.6 133.1" fill="none" stroke="' + C.accent + '" stroke-width="1.7"/>' +
      haloText(70, 141, 'θ', { fill: C.accent, size: 11 }) +
      haloText(24, 166, 'O', { fill: C.sub, size: 11 }) +
      haloText(132, 168, 'H', { fill: C.sub, size: 10.5 }) +
      vecLabel(176, 174, 'a', C.curve, 12) +
      vecLabel(70, 96, 'b', C.ok, 12) +
      labelPill(82, 178, '|b|cosθ', { fill: C.warn, size: 10, padX: 6, padY: 2.5 }) +
      svgMathRow(112, 222, [
        { text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true },
        { text: ' = |' }, { text: 'a', vec: true }, { text: '||' }, { text: 'b', vec: true }, { text: '|cosθ' }
      ], C.text, 10.5, { pill: true }) +
      // 区切り線
      '<line x1="225" y1="22" x2="225" y2="234" stroke="' + C.grid + '" stroke-dasharray="3 3"/>' +
      // 右: 共線条件 s + t = 1
      haloText(336, 24, '一直線上 (係数和 s+t=1)', { fill: C.ok, size: 11.5 }) +
      '<line x1="266" y1="44" x2="428" y2="144" stroke="' + C.axis + '" stroke-width="1.5" stroke-dasharray="4 3"/>' +
      '<line x1="250" y1="170" x2="286" y2="59" stroke="' + C.curve + '" stroke-width="2.3" marker-end="url(#arr-math-vector-inner-product-curve)"/>' +
      '<line x1="250" y1="170" x2="410" y2="133" stroke="' + C.curve + '" stroke-width="2.3" marker-end="url(#arr-math-vector-inner-product-curve)"/>' +
      '<line x1="250" y1="170" x2="354" y2="99" stroke="' + C.warn + '" stroke-width="2.6" marker-end="url(#arr-math-vector-inner-product-warn)"/>' +
      '<circle cx="286" cy="59" r="3.8" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="410" cy="133" r="3.8" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.2"/>' +
      '<circle cx="354" cy="99" r="4.2" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      haloText(242, 184, 'O', { fill: C.sub, size: 11 }) +
      haloText(276, 48, 'A', { fill: C.curve, size: 11.5 }) +
      haloText(422, 144, 'B', { fill: C.curve, size: 11.5 }) +
      haloText(365, 86, 'P', { fill: C.warn, size: 11.5 }) +
      svgMathRow(336, 222, [
        { text: 'OP', vec: true },
        { text: ' = s' },
        { text: 'OA', vec: true },
        { text: ' + t' },
        { text: 'OB', vec: true },
        { text: ' (s+t=1)' }
      ], C.warn, 10.2, { pill: true });
    return wrapSvg('math-vector-inner-product', 'ベクトルの内積・正射影と共線条件の図解', body, '0 0 450 250');
  }

  // 12. てこの原理（加重重心）と面積比
  function svgVectorLever() {
    const ax = 122, ay = 38, bx = 38, by = 184, cx = 206, cy = 184;
    const px = (2 * ax + 3 * bx + 1 * cx) / 6; // 98.7
    const py = (2 * ay + 3 * by + 1 * cy) / 6; // 135.3
    const dx = (3 * bx + 1 * cx) / 4;          // 80.0
    const body =
      '<polygon points="' + ax + ',' + ay + ' ' + bx + ',' + by + ' ' + cx + ',' + cy + '" fill="' + C.curve + '" fill-opacity="0.12" stroke="' + C.curve + '" stroke-width="2.1" stroke-linejoin="round"/>' +
      '<polygon points="' + px.toFixed(1) + ',' + py.toFixed(1) + ' ' + bx + ',' + by + ' ' + cx + ',' + cy + '" fill="' + C.warn + '" fill-opacity="0.18"/>' +
      '<line x1="' + ax + '" y1="' + ay + '" x2="' + dx.toFixed(1) + '" y2="' + by + '" stroke="' + C.ok + '" stroke-width="1.7" stroke-dasharray="4 3"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + bx + '" y2="' + by + '" stroke="' + C.warn + '" stroke-width="1.9"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + cx + '" y2="' + cy + '" stroke="' + C.warn + '" stroke-width="1.9"/>' +
      '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="4.6" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + dx.toFixed(1) + '" cy="' + by + '" r="3.8" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      // 頂点と重み
      haloText(122, 23, 'A (重み a)', { fill: C.text, size: 11 }) +
      haloText(34, 206, 'B (b)', { fill: C.text, size: 11 }) +
      haloText(80, 206, 'D', { fill: C.ok, size: 11 }) +
      haloText(206, 206, 'C (c)', { fill: C.text, size: 11 }) +
      haloText(px - 14, py - 8, 'P', { fill: C.warn, size: 12 }) +
      // 逆比・面積比（ピルで線上重なり完全防止）
      labelPill(59, 184, 'c', { fill: C.ok, size: 10, padX: 5, padY: 1.5 }) +
      labelPill(143, 184, 'b', { fill: C.ok, size: 10, padX: 5, padY: 1.5 }) +
      labelPill(126, 160, '△PBC ∝ a', { fill: C.warn, size: 10.5 }) +
      // 右側まとめカード
      '<rect x="236" y="24" width="200" height="198" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="248" y="48" fill="' + C.warn + '" font-size="11.2" font-weight="700">加重重心（てこの原理）</text>' +
      svgMathRow(336, 76, [
        { text: 'a' }, { text: 'PA', vec: true },
        { text: ' + b' }, { text: 'PB', vec: true },
        { text: ' + c' }, { text: 'PC', vec: true },
        { text: ' = ' }, { text: '0', vec: true }
      ], C.text, 10.2, { halo: false }) +
      '<text x="248" y="102" fill="' + C.warn + '" font-size="10.5" font-weight="700">△PBC:△PCA:△PAB = a:b:c</text>' +
      '<text x="248" y="124" fill="' + C.ok + '" font-size="10.5" font-weight="700">BD : DC = c : b（逆比）</text>' +
      '<line x1="248" y1="138" x2="424" y2="138" stroke="' + C.grid + '"/>' +
      '<text x="248" y="160" fill="' + C.curve + '" font-size="10.8" font-weight="700">正射影・空間外積</text>' +
      svgMathRow(336, 190, [
        { text: 'OH', vec: true },
        { text: ' = {(' },
        { text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true },
        { text: ')/|' },
        { text: 'a', vec: true },
        { text: '|²}' },
        { text: 'a', vec: true }
      ], C.curve, 10.2, { halo: false });
    return wrapSvg('math-vector-lever', 'てこの原理（加重重心）と面積比の図解', body, '0 0 450 250');
  }

  // 13. 2次曲線（放物線・楕円・双曲線）
  function svgConicsOverview() {
    // 3カード x=12..152, x=160..300, x=308..448 (各w=140, h=208, y=20)
    // 1) 放物線: 頂点(54, 122), 焦点 F(74, 122), 準線 x=34
    const par = samplePath(t => [54 + 0.014 * t * t, 122 + t], -52, 52, 36);
    const parPy = 122 - 38;
    const parPx = 54 + 0.014 * 38 * 38; // 74.2
    // 2) 楕円: (230, 122), rx=50, ry=32, c=38.4 => F'(191.6, 122), F(268.4, 122)
    const ellPx = 230 + 50 * Math.cos(55 * Math.PI / 180); // 258.7
    const ellPy = 122 - 32 * Math.sin(55 * Math.PI / 180); // 95.8
    // 3) 双曲線: (378, 122), a=20, b=24, c=31.2 => F'(346.8, 122), F(409.2, 122)
    const hypR = samplePath(t => [378 + 20 * Math.cosh(t), 122 - 24 * Math.sinh(t)], -1.32, 1.32, 28);
    const hypL = samplePath(t => [378 - 20 * Math.cosh(t), 122 - 24 * Math.sinh(t)], -1.32, 1.32, 28);

    const body =
      '<rect x="12" y="20" width="140" height="208" rx="10" fill="' + C.curve + '" fill-opacity="0.12" stroke="' + C.border + '" stroke-width="1.1"/>' +
      '<rect x="160" y="20" width="140" height="208" rx="10" fill="' + C.ok + '" fill-opacity="0.12" stroke="' + C.border + '" stroke-width="1.1"/>' +
      '<rect x="308" y="20" width="140" height="208" rx="10" fill="' + C.accent + '" fill-opacity="0.12" stroke="' + C.border + '" stroke-width="1.1"/>' +
      // 1) 放物線
      haloText(82, 42, '放物線 y²=4px', { fill: C.curve, size: 11 }) +
      '<line x1="22" y1="122" x2="142" y2="122" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<line x1="34" y1="62" x2="34" y2="174" stroke="' + C.warn + '" stroke-width="1.5" stroke-dasharray="3 2"/>' +
      '<polyline points="34,' + parPy + ' ' + parPx.toFixed(1) + ',' + parPy + ' 74,122" fill="none" stroke="' + C.accent + '" stroke-width="1.4" stroke-dasharray="3 2"/>' +
      '<path d="' + par + '" fill="none" stroke="' + C.curve + '" stroke-width="2.4"/>' +
      '<circle cx="' + parPx.toFixed(1) + '" cy="' + parPy + '" r="3.4" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      '<circle cx="74" cy="122" r="3.6" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      haloText(80, 141, 'F(p,0)', { fill: C.warn, size: 10 }) +
      haloText(86, parPy - 8, 'P', { fill: C.accent, size: 10 }) +
      haloText(24, parPy - 4, 'H', { fill: C.warn, size: 10 }) +
      haloText(46, 185, 'x=−p', { fill: C.warn, size: 9.8 }) +
      labelPill(82, 208, 'PF = PH', { fill: C.text, size: 10 }) +
      // 2) 楕円
      haloText(230, 42, '楕円 x²/a²+y²/b²=1', { fill: C.ok, size: 10.6 }) +
      '<line x1="170" y1="122" x2="290" y2="122" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<line x1="230" y1="74" x2="230" y2="170" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<ellipse cx="230" cy="122" rx="50" ry="32" fill="' + C.ok + '" fill-opacity="0.14" stroke="' + C.ok + '" stroke-width="2.4"/>' +
      '<polyline points="191.6,122 ' + ellPx.toFixed(1) + ',' + ellPy.toFixed(1) + ' 268.4,122" fill="none" stroke="' + C.warn + '" stroke-width="1.4" stroke-dasharray="3 2"/>' +
      '<circle cx="191.6" cy="122" r="3.4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      '<circle cx="268.4" cy="122" r="3.4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      '<circle cx="' + ellPx.toFixed(1) + '" cy="' + ellPy.toFixed(1) + '" r="3.4" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      haloText(191.6, 140, "F'", { fill: C.warn, size: 10 }) +
      haloText(268.4, 140, 'F', { fill: C.warn, size: 10 }) +
      haloText(ellPx + 7, ellPy - 8, 'P', { fill: C.warn, size: 10 }) +
      labelPill(230, 208, "PF + PF' = 2a", { fill: C.text, size: 10 }) +
      // 3) 双曲線
      haloText(378, 42, '双曲線 x²/a²−y²/b²=1', { fill: C.accent, size: 10.6 }) +
      '<line x1="318" y1="122" x2="438" y2="122" stroke="' + C.axis + '" stroke-width="1.1"/>' +
      '<line x1="326" y1="184" x2="430" y2="60" stroke="' + C.axis + '" stroke-width="1.2" stroke-dasharray="3 2"/>' +
      '<line x1="326" y1="60" x2="430" y2="184" stroke="' + C.axis + '" stroke-width="1.2" stroke-dasharray="3 2"/>' +
      '<path d="' + hypR + '" fill="none" stroke="' + C.accent + '" stroke-width="2.4"/>' +
      '<path d="' + hypL + '" fill="none" stroke="' + C.accent + '" stroke-width="2.4"/>' +
      '<circle cx="346.8" cy="122" r="3.4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      '<circle cx="409.2" cy="122" r="3.4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.1"/>' +
      haloText(344, 140, "F'", { fill: C.curve, size: 10 }) +
      haloText(412, 140, 'F', { fill: C.curve, size: 10 }) +
      labelPill(378, 208, "|PF−PF'|=2a, 漸近線", { fill: C.text, size: 9.6 });
    return wrapSvg('math-conics-overview', '2次曲線（放物線・楕円・双曲線）の焦点と漸近線', body, '0 0 460 250');
  }

  // 14. 複素数平面：極形式と積による回転・拡大
  function svgComplexRotation() {
    const ox = 74, oy = 178;
    const z1x = ox + 82 * Math.cos(24 * Math.PI / 180);  // 148.9
    const z1y = oy - 82 * Math.sin(24 * Math.PI / 180);  // 144.6
    const arcEndX = ox + 82 * Math.cos(66 * Math.PI / 180); // 107.4
    const arcEndY = oy - 82 * Math.sin(66 * Math.PI / 180); // 103.1
    const z2x = ox + 126 * Math.cos(66 * Math.PI / 180); // 125.2
    const z2y = oy - 126 * Math.sin(66 * Math.PI / 180); // 62.9

    const body =
      '<line x1="20" y1="' + oy + '" x2="224" y2="' + oy + '" stroke="' + C.axis + '" stroke-width="1.4" marker-end="url(#arr-math-complex-rotation-axis)"/>' +
      '<line x1="' + ox + '" y1="208" x2="' + ox + '" y2="26" stroke="' + C.axis + '" stroke-width="1.4" marker-end="url(#arr-math-complex-rotation-axis)"/>' +
      haloText(230, oy + 4, 'Re', { fill: C.axis, size: 11, anchor: 'start' }) +
      haloText(ox, 17, 'Im', { fill: C.axis, size: 11 }) +
      // 単位円 (破線)
      '<circle cx="' + ox + '" cy="' + oy + '" r="50" fill="' + C.curve + '" fill-opacity="0.08" stroke="' + C.grid + '" stroke-width="1.5" stroke-dasharray="3 2"/>' +
      haloText(32, 134, '|z|=1', { fill: C.sub, size: 9.8 }) +
      // 回転円弧 (r=82)
      '<path d="M ' + z1x.toFixed(1) + ' ' + z1y.toFixed(1) + ' A 82 82 0 0 0 ' + arcEndX.toFixed(1) + ' ' + arcEndY.toFixed(1) + '" fill="none" stroke="' + C.warn + '" stroke-width="2" stroke-dasharray="4 2"/>' +
      // 角度弧 θ
      '<path d="M ' + (ox + 34) + ' ' + oy + ' A 34 34 0 0 0 ' + (ox + 34 * Math.cos(24 * Math.PI / 180)).toFixed(1) + ' ' + (oy - 34 * Math.sin(24 * Math.PI / 180)).toFixed(1) + '" fill="none" stroke="' + C.curve + '" stroke-width="1.5"/>' +
      // ベクトル z と wz
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + z1x.toFixed(1) + '" y2="' + z1y.toFixed(1) + '" stroke="' + C.curve + '" stroke-width="2.5" marker-end="url(#arr-math-complex-rotation-curve)"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + z2x.toFixed(1) + '" y2="' + z2y.toFixed(1) + '" stroke="' + C.ok + '" stroke-width="2.6" marker-end="url(#arr-math-complex-rotation-ok)"/>' +
      '<circle cx="' + z1x.toFixed(1) + '" cy="' + z1y.toFixed(1) + '" r="4" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      '<circle cx="' + z2x.toFixed(1) + '" cy="' + z2y.toFixed(1) + '" r="4" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.3"/>' +
      // 偏角・点ラベル
      haloText(ox + 42, oy - 8, 'θ', { fill: C.curve, size: 11 }) +
      labelPill(172, 102, '+φ 回転', { fill: C.warn, size: 10.5 }) +
      haloText(z1x + 12, z1y + 4, 'z', { fill: C.curve, size: 12 }) +
      haloText(z2x + 14, z2y - 4, 'wz', { fill: C.ok, size: 12 }) +
      haloText(ox - 12, oy + 16, 'O', { fill: C.sub, size: 10.5 }) +
      // 右側解説カード（Reから 24px 離す）
      '<rect x="256" y="24" width="170" height="196" rx="10" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1.2"/>' +
      '<text x="268" y="48" fill="' + C.curve + '" font-size="11.2" font-weight="700">極形式と回転拡大</text>' +
      '<text x="268" y="70" fill="' + C.text + '" font-size="10.5" font-weight="600">z = r(cosθ + i sinθ)</text>' +
      '<text x="268" y="90" fill="' + C.ok + '" font-size="10.5" font-weight="700">w = R(cosφ + i sinφ)</text>' +
      '<text x="268" y="110" fill="' + C.warn + '" font-size="10.5" font-weight="700">⇒ wz: R倍 &amp; +φ回転</text>' +
      '<line x1="268" y1="124" x2="414" y2="124" stroke="' + C.grid + '"/>' +
      '<text x="268" y="146" fill="' + C.curve + '" font-size="11" font-weight="700">ド・モアブルの定理</text>' +
      '<text x="268" y="168" fill="' + C.text + '" font-size="10.5" font-weight="600">zⁿ = rⁿ(cos nθ + i sin nθ)</text>' +
      '<text x="268" y="190" fill="' + C.sub + '" font-size="10.2" font-weight="600">単位円上: |z|=1 ⇔ z̄=1/z</text>';
    return wrapSvg('math-complex-rotation', '複素数平面における極形式と積による回転・拡大', body);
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
      caption: '向かい合う辺と角・外接円 R は正弦定理、2辺挟角・3辺は余弦定理を使い分ける。',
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
    haloText,
    labelPill,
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
