/**
 * Reference Diagrams Module - 数学まとめタブ用 レスポンシブ SVG 図解生成
 * ライト（Ocean Glass）・ダーク（Abyss）両テーマの CSS 変数に追従するインライン SVG を提供する。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.RefDiagrams = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  // CSS 変数トークン（ライト・ダーク共通で高コントラストを維持）
  const C = {
    pri: 'var(--brand-primary)',
    acc: 'var(--brand-accent)',
    text: 'var(--text-main)',
    sub: 'var(--text-sub)',
    muted: 'var(--text-muted)',
    bg: 'var(--bg-surface)',
    border: 'var(--border-color)',
    ok: 'var(--status-correct)',
    warn: 'var(--status-review)',
    bad: 'var(--status-wrong)'
  };

  function escapeXml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // SVG 内で結合文字 U+20D7 を使わず、線＋矢印でベクトル記号を描画する
  function vecLabel(x, y, name, color, size) {
    const fs = size || 12;
    const text = String(name || '');
    const w = Math.max(8, text.length * (fs * 0.62));
    const x1 = (x - w * 0.45).toFixed(1);
    const x2 = (x + w * 0.45).toFixed(1);
    const ay = (y - fs * 0.92).toFixed(1);
    const tipY1 = (y - fs * 0.92 - 2.2).toFixed(1);
    const tipY2 = (y - fs * 0.92 + 2.2).toFixed(1);
    const tipX = (x + w * 0.45 - 3).toFixed(1);
    return (
      '<g class="svg-vec-label">' +
        '<line x1="' + x1 + '" y1="' + ay + '" x2="' + x2 + '" y2="' + ay + '" stroke="' + color + '" stroke-width="1.25" stroke-linecap="round"/>' +
        '<polyline points="' + tipX + ',' + tipY1 + ' ' + x2 + ',' + ay + ' ' + tipX + ',' + tipY2 + '" fill="none" stroke="' + color + '" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<text x="' + x + '" y="' + y + '" fill="' + color + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' + escapeXml(text) + '</text>' +
      '</g>'
    );
  }

  // 1行の数式内にベクトル記号と通常文字を混在させて描画する（vec: true の部分だけ上に矢印を描く）
  function svgMathRow(cx, y, parts, color, size) {
    const fs = size || 10.5;
    const charW = (ch) => {
      if (ch === ' ') return fs * 0.28;
      if ('.,:|·()[]{}'.includes(ch)) return fs * 0.34;
      if ('=+-×'.includes(ch)) return fs * 0.58;
      if (ch >= 'A' && ch <= 'Z') return fs * 0.68;
      return fs * 0.56;
    };
    const strW = (s) => Array.from(s).reduce((acc, ch) => acc + charW(ch), 0);
    const totalW = parts.reduce((acc, p) => acc + strW(p.text), 0);
    let curX = cx - totalW / 2;
    let out = '<g class="svg-math-row">';
    for (const p of parts) {
      const w = strW(p.text);
      const midX = curX + w / 2;
      if (p.vec) {
        out += vecLabel(Number(midX.toFixed(1)), y, p.text, color, fs);
      } else {
        out += '<text x="' + midX.toFixed(1) + '" y="' + y + '" fill="' + color + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' + escapeXml(p.text) + '</text>';
      }
      curX += w;
    }
    out += '</g>';
    return out;
  }

  function arrowDefs(id) {
    return (
      '<defs>' +
        '<marker id="arr-' + id + '-pri" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.pri + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-ok" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.ok + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-warn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.warn + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-sub" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">' +
          '<path d="M 1 2 L 8.5 5 L 1 8 z" fill="' + C.sub + '"/>' +
        '</marker>' +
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
    const viewBox = vb || '0 0 380 210';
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
    // y = a(x - p)^2 + q, 頂点 (195, 148)
    const curve = samplePath(x => [x, 148 - 0.0145 * (x - 195) * (x - 195)], 95, 295, 40);
    // 定義域 [118, 240]
    const yLeft = 148 - 0.0145 * (118 - 195) * (118 - 195); // ~62.0
    const yRight = 148 - 0.0145 * (240 - 195) * (240 - 195); // ~118.6
    const activeCurve = samplePath(x => [x, 148 - 0.0145 * (x - 195) * (x - 195)], 118, 240, 30);
    const body =
      // 軸
      '<line x1="40" y1="168" x2="345" y2="168" stroke="' + C.sub + '" stroke-width="1.3" marker-end="url(#arr-math-quad-vertex-sub)"/>' +
      '<line x1="65" y1="185" x2="65" y2="20" stroke="' + C.sub + '" stroke-width="1.3" marker-end="url(#arr-math-quad-vertex-sub)"/>' +
      '<text x="352" y="172" fill="' + C.sub + '" font-size="11" font-weight="600">x</text>' +
      '<text x="65" y="14" fill="' + C.sub + '" font-size="11" font-weight="600" text-anchor="middle">y</text>' +
      '<text x="55" y="180" fill="' + C.sub + '" font-size="10">O</text>' +
      // 定義域ハイライト帯
      '<rect x="118" y="26" width="122" height="142" fill="' + C.pri + '" fill-opacity="0.08"/>' +
      '<line x1="118" y1="26" x2="118" y2="168" stroke="' + C.sub + '" stroke-width="1.1" stroke-dasharray="4 3"/>' +
      '<line x1="240" y1="26" x2="240" y2="168" stroke="' + C.sub + '" stroke-width="1.1" stroke-dasharray="4 3"/>' +
      '<line x1="179" y1="36" x2="179" y2="168" stroke="' + C.warn + '" stroke-width="1.1" stroke-dasharray="2 3"/>' +
      // 軸 x = p
      '<line x1="195" y1="26" x2="195" y2="168" stroke="' + C.ok + '" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      // 放物線（全体・定義域内）
      '<path d="' + curve + '" fill="none" stroke="' + C.sub + '" stroke-width="1.8" stroke-dasharray="4 3" opacity="0.65"/>' +
      '<path d="' + activeCurve + '" fill="none" stroke="' + C.pri + '" stroke-width="3" stroke-linecap="round"/>' +
      // 重要点
      '<circle cx="118" cy="' + yLeft.toFixed(1) + '" r="4.5" fill="' + C.warn + '"/>' +
      '<circle cx="195" cy="148" r="4.5" fill="' + C.ok + '"/>' +
      '<circle cx="240" cy="' + yRight.toFixed(1) + '" r="3.5" fill="' + C.pri + '"/>' +
      // ラベル
      '<text x="118" y="182" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">α</text>' +
      '<text x="175" y="196" fill="' + C.warn + '" font-size="10" font-weight="600" text-anchor="middle">中央 (α+β)/2</text>' +
      '<text x="198" y="182" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="start">p(軸)</text>' +
      '<text x="240" y="182" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">β</text>' +
      '<text x="195" y="138" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">最小: 頂点(p, q)</text>' +
      '<text x="126" y="' + (yLeft - 6).toFixed(1) + '" fill="' + C.warn + '" font-size="11" font-weight="700">最大: 遠い端 f(α)</text>' +
      // 右上まとめカード
      '<rect x="255" y="20" width="118" height="62" rx="8" fill="' + C.bg + '" stroke="' + C.border + '" stroke-width="1"/>' +
      '<text x="263" y="37" fill="' + C.text + '" font-size="10.5" font-weight="700">場合分けの鉄則 (a&gt;0)</text>' +
      '<text x="263" y="54" fill="' + C.ok + '" font-size="10">最小: 軸が左外/内/右外</text>' +
      '<text x="263" y="70" fill="' + C.warn + '" font-size="10">最大: 軸と中央の左右</text>';
    return wrapSvg('math-quad-vertex', '2次関数の頂点・軸と定義域における最大値・最小値の図解', body);
  }

  // 2. 判別式 D と 2次不等式
  function svgQuadDiscriminant() {
    const p1 = samplePath(x => [x, 125 - 0.025 * (x - 70) * (x - 70)], 30, 110, 24);
    const p2 = samplePath(x => [x, 108 - 0.025 * (x - 190) * (x - 190)], 150, 230, 24);
    const p3 = samplePath(x => [x, 82 - 0.025 * (x - 310) * (x - 310)], 272, 348, 24);
    // p1 roots: 125 - 0.025*(dx)^2 = 108 => dx = sqrt(17/0.025) = sqrt(680) ~ 26.1 => x = 43.9, 96.1
    const body =
      // 3つのカード枠
      '<rect x="12" y="16" width="114" height="178" rx="10" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.border + '"/>' +
      '<rect x="133" y="16" width="114" height="178" rx="10" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.border + '"/>' +
      '<rect x="254" y="16" width="114" height="178" rx="10" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.border + '"/>' +
      // D > 0
      '<text x="69" y="35" fill="' + C.pri + '" font-size="12" font-weight="700" text-anchor="middle">D &gt; 0 (2解)</text>' +
      '<line x1="22" y1="108" x2="118" y2="108" stroke="' + C.sub + '" stroke-width="1.3"/>' +
      '<line x1="44" y1="108" x2="96" y2="108" stroke="' + C.warn + '" stroke-width="3.5" stroke-opacity="0.5"/>' +
      '<path d="' + p1 + '" fill="none" stroke="' + C.pri + '" stroke-width="2.4"/>' +
      '<circle cx="43.9" cy="108" r="3.5" fill="' + C.ok + '"/>' +
      '<circle cx="96.1" cy="108" r="3.5" fill="' + C.ok + '"/>' +
      '<text x="43.9" y="124" fill="' + C.text + '" font-size="10.5" font-weight="700" text-anchor="middle">α</text>' +
      '<text x="96.1" y="124" fill="' + C.text + '" font-size="10.5" font-weight="700" text-anchor="middle">β</text>' +
      '<text x="69" y="150" fill="' + C.ok + '" font-size="10" font-weight="700" text-anchor="middle">&gt;0: x&lt;α, β&lt;x (外)</text>' +
      '<text x="69" y="168" fill="' + C.warn + '" font-size="10" font-weight="700" text-anchor="middle">&lt;0: α&lt;x&lt;β (内)</text>' +
      // D = 0
      '<text x="190" y="35" fill="' + C.ok + '" font-size="12" font-weight="700" text-anchor="middle">D = 0 (重解)</text>' +
      '<line x1="143" y1="108" x2="237" y2="108" stroke="' + C.sub + '" stroke-width="1.3"/>' +
      '<path d="' + p2 + '" fill="none" stroke="' + C.ok + '" stroke-width="2.4"/>' +
      '<circle cx="190" cy="108" r="3.8" fill="' + C.ok + '"/>' +
      '<text x="190" y="124" fill="' + C.text + '" font-size="10.5" font-weight="700" text-anchor="middle">α</text>' +
      '<text x="190" y="150" fill="' + C.text + '" font-size="10" font-weight="600" text-anchor="middle">&gt;0: x ≠ α</text>' +
      '<text x="190" y="168" fill="' + C.bad + '" font-size="10" font-weight="600" text-anchor="middle">&lt;0: 解なし (≦0はx=α)</text>' +
      // D < 0
      '<text x="311" y="35" fill="' + C.bad + '" font-size="12" font-weight="700" text-anchor="middle">D &lt; 0 (共有点0)</text>' +
      '<line x1="264" y1="108" x2="358" y2="108" stroke="' + C.sub + '" stroke-width="1.3"/>' +
      '<path d="' + p3 + '" fill="none" stroke="' + C.bad + '" stroke-width="2.4"/>' +
      '<text x="311" y="150" fill="' + C.ok + '" font-size="10" font-weight="700" text-anchor="middle">&gt;0: すべての実数</text>' +
      '<text x="311" y="168" fill="' + C.bad + '" font-size="10" font-weight="700" text-anchor="middle">&lt;0: 解なし</text>';
    return wrapSvg('math-quad-discriminant', '判別式Dの符号と2次不等式の解の範囲', body);
  }

  // 3. 2次方程式の解の配置（2解とも k より大きい）
  function svgQuadPlacement() {
    // 放物線: 頂点 (180, 152), y = 152 - 0.015*(x-180)^2
    // x軸 y=118 => 0.015*(dx)^2 = 34 => dx = 47.6 => α=132.4, β=227.6
    // 基準点 x=k=96 => y = 152 - 0.015*(84)^2 = 46.2
    const curve = samplePath(x => [x, 152 - 0.015 * (x - 180) * (x - 180)], 84, 276, 36);
    const body =
      '<line x1="30" y1="118" x2="292" y2="118" stroke="' + C.sub + '" stroke-width="1.4" marker-end="url(#arr-math-quad-placement-sub)"/>' +
      '<text x="298" y="122" fill="' + C.sub + '" font-size="11" font-weight="600">x</text>' +
      // x = k 境界線
      '<line x1="96" y1="24" x2="96" y2="178" stroke="' + C.warn + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      '<text x="96" y="192" fill="' + C.warn + '" font-size="11" font-weight="700" text-anchor="middle">k</text>' +
      // 軸 x = p
      '<line x1="180" y1="24" x2="180" y2="178" stroke="' + C.ok + '" stroke-width="1.3" stroke-dasharray="4 3"/>' +
      '<text x="180" y="192" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">軸 p</text>' +
      // 軸 > k 矢印
      '<line x1="98" y1="172" x2="176" y2="172" stroke="' + C.ok + '" stroke-width="1.5" marker-end="url(#arr-math-quad-placement-ok)"/>' +
      '<text x="137" y="167" fill="' + C.ok + '" font-size="10" font-weight="700" text-anchor="middle">p &gt; k</text>' +
      // 放物線
      '<path d="' + curve + '" fill="none" stroke="' + C.pri + '" stroke-width="2.8" stroke-linecap="round"/>' +
      // 端点 f(k) > 0
      '<circle cx="96" cy="46.2" r="4.8" fill="' + C.warn + '"/>' +
      '<text x="104" y="42" fill="' + C.warn + '" font-size="11" font-weight="700">f(k) &gt; 0</text>' +
      // 解 α, β と頂点
      '<circle cx="132.4" cy="118" r="3.8" fill="' + C.pri + '"/>' +
      '<circle cx="227.6" cy="118" r="3.8" fill="' + C.pri + '"/>' +
      '<circle cx="180" cy="152" r="3.8" fill="' + C.ok + '"/>' +
      '<text x="132.4" y="133" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">α</text>' +
      '<text x="227.6" y="133" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">β</text>' +
      '<text x="180" y="144" fill="' + C.pri + '" font-size="10" font-weight="700" text-anchor="middle">D≧0</text>' +
      // 右側 3条件カード
      '<rect x="262" y="24" width="110" height="84" rx="8" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="270" y="42" fill="' + C.text + '" font-size="10.5" font-weight="700">2解が k より大</text>' +
      '<text x="270" y="61" fill="' + C.pri + '" font-size="10.5" font-weight="700">① 判別式 D ≧ 0</text>' +
      '<text x="270" y="79" fill="' + C.ok + '" font-size="10.5" font-weight="700">② 軸の位置 p &gt; k</text>' +
      '<text x="270" y="97" fill="' + C.warn + '" font-size="10.5" font-weight="700">③ 端点 f(k) &gt; 0</text>';
    return wrapSvg('math-quad-placement', '2次方程式の解の配置の3条件（判別式・軸・端点）', body);
  }

  // 4. 三角比・正弦定理・余弦定理・外接円
  function svgTrigTriangle() {
    // 外接円中心 O(120, 108), R = 74
    // A: 110deg => (120 - 25.3, 108 - 69.5) = (94.7, 38.5)
    // B: 215deg => (120 - 60.6, 108 + 42.4) = (59.4, 150.4)
    // C: 332deg => (120 + 65.3, 108 + 34.7) = (185.3, 142.7)
    const body =
      '<circle cx="120" cy="108" r="74" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.sub + '" stroke-width="1.4" stroke-dasharray="4 3"/>' +
      '<circle cx="120" cy="108" r="2.8" fill="' + C.sub + '"/>' +
      '<text x="128" y="106" fill="' + C.sub + '" font-size="10.5" font-weight="600">O</text>' +
      '<line x1="120" y1="108" x2="185.3" y2="142.7" stroke="' + C.warn + '" stroke-width="1.5" stroke-dasharray="3 2"/>' +
      '<text x="158" y="121" fill="' + C.warn + '" font-size="11" font-weight="700">R</text>' +
      // 三角形 ABC
      '<polygon points="94.7,38.5 59.4,150.4 185.3,142.7" fill="' + C.pri + '" fill-opacity="0.12" stroke="' + C.pri + '" stroke-width="2.4" stroke-linejoin="round"/>' +
      // 頂点ラベル
      '<text x="90" y="29" fill="' + C.text + '" font-size="12" font-weight="700">A</text>' +
      '<text x="45" y="160" fill="' + C.text + '" font-size="12" font-weight="700">B</text>' +
      '<text x="192" y="153" fill="' + C.text + '" font-size="12" font-weight="700">C</text>' +
      // 辺ラベル
      '<text x="122" y="162" fill="' + C.ok + '" font-size="12" font-weight="700" text-anchor="middle">a</text>' +
      '<text x="150" y="88" fill="' + C.text + '" font-size="11.5" font-weight="700">b</text>' +
      '<text x="67" y="92" fill="' + C.text + '" font-size="11.5" font-weight="700">c</text>' +
      // 角 A のマーク
      '<path d="M 89.2 56 A 18 18 0 0 0 107.6 51.3" fill="none" stroke="' + C.warn + '" stroke-width="1.8"/>' +
      // 右側公式ボックス
      '<rect x="214" y="26" width="156" height="156" rx="10" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="224" y="48" fill="' + C.pri + '" font-size="11" font-weight="700">正弦定理（対辺と角・R）</text>' +
      '<text x="224" y="67" fill="' + C.text + '" font-size="11.5" font-weight="700">a / sin A = 2R</text>' +
      '<line x1="224" y1="80" x2="358" y2="80" stroke="' + C.border + '"/>' +
      '<text x="224" y="99" fill="' + C.ok + '" font-size="11" font-weight="700">余弦定理（2辺挟角・3辺）</text>' +
      '<text x="224" y="118" fill="' + C.text + '" font-size="11" font-weight="700">a² = b² + c² − 2bc cos A</text>' +
      '<line x1="224" y1="131" x2="358" y2="131" stroke="' + C.border + '"/>' +
      '<text x="224" y="150" fill="' + C.warn + '" font-size="11" font-weight="700">面積・内接円半径 r</text>' +
      '<text x="224" y="169" fill="' + C.text + '" font-size="11" font-weight="700">S = ½bc sin A = ½r(a+b+c)</text>';
    return wrapSvg('math-trig-triangle', '正弦定理・余弦定理と外接円半径Rの図解', body);
  }

  // 5. 単位円と三角関数の合成
  function svgTrigUnitCircle() {
    // 左: 単位円中心 (95, 110), r = 64, θ=48deg => (95+42.8, 110-47.6) = (137.8, 62.4)
    // 右: 合成 (285, 130), 点(a, b) = (285+58, 130-42) = (343, 88)
    const body =
      // 左パネル: 単位円
      '<text x="95" y="22" fill="' + C.pri + '" font-size="11.5" font-weight="700" text-anchor="middle">単位円 x² + y² = 1</text>' +
      '<line x1="20" y1="110" x2="174" y2="110" stroke="' + C.sub + '" stroke-width="1.2" marker-end="url(#arr-math-trig-unit-circle-sub)"/>' +
      '<line x1="95" y1="188" x2="95" y2="32" stroke="' + C.sub + '" stroke-width="1.2" marker-end="url(#arr-math-trig-unit-circle-sub)"/>' +
      '<circle cx="95" cy="110" r="64" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.pri + '" stroke-width="1.8"/>' +
      '<line x1="95" y1="110" x2="137.8" y2="62.4" stroke="' + C.pri + '" stroke-width="2.2"/>' +
      '<line x1="137.8" y1="62.4" x2="137.8" y2="110" stroke="' + C.ok + '" stroke-width="1.8" stroke-dasharray="3 2"/>' +
      '<line x1="95" y1="110" x2="137.8" y2="110" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      '<path d="M 115 110 A 20 20 0 0 0 108.4 95.1" fill="none" stroke="' + C.pri + '" stroke-width="1.6"/>' +
      '<text x="119" y="102" fill="' + C.pri + '" font-size="10.5" font-weight="700">θ</text>' +
      '<circle cx="137.8" cy="62.4" r="4" fill="' + C.pri + '"/>' +
      '<text x="142" y="54" fill="' + C.text + '" font-size="10" font-weight="700">(cosθ, sinθ)</text>' +
      '<text x="116" y="124" fill="' + C.warn + '" font-size="10" font-weight="700" text-anchor="middle">cosθ</text>' +
      '<text x="144" y="89" fill="' + C.ok + '" font-size="10" font-weight="700">sinθ</text>' +
      '<text x="163" y="123" fill="' + C.sub + '" font-size="10">1</text>' +
      // 区切り線
      '<line x1="194" y1="22" x2="194" y2="192" stroke="' + C.border + '" stroke-dasharray="3 3"/>' +
      // 右パネル: 三角関数の合成
      '<text x="288" y="22" fill="' + C.ok + '" font-size="11.5" font-weight="700" text-anchor="middle">合成 a sinθ + b cosθ</text>' +
      '<line x1="212" y1="142" x2="365" y2="142" stroke="' + C.sub + '" stroke-width="1.2" marker-end="url(#arr-math-trig-unit-circle-sub)"/>' +
      '<line x1="232" y1="164" x2="232" y2="42" stroke="' + C.sub + '" stroke-width="1.2" marker-end="url(#arr-math-trig-unit-circle-sub)"/>' +
      '<polygon points="232,142 322,142 322,82" fill="' + C.ok + '" fill-opacity="0.1" stroke="' + C.ok + '" stroke-width="2" stroke-linejoin="round"/>' +
      '<path d="M 258 142 A 26 26 0 0 0 253.6 127.6" fill="none" stroke="' + C.warn + '" stroke-width="1.8"/>' +
      '<text x="263" y="135" fill="' + C.warn + '" font-size="10.5" font-weight="700">α</text>' +
      '<circle cx="322" cy="82" r="4" fill="' + C.ok + '"/>' +
      '<text x="326" y="75" fill="' + C.text + '" font-size="10.5" font-weight="700">(a, b)</text>' +
      '<text x="272" y="104" fill="' + C.ok + '" font-size="10.5" font-weight="700" text-anchor="middle">√(a²+b²)</text>' +
      '<text x="277" y="156" fill="' + C.text + '" font-size="10.5" font-weight="700" text-anchor="middle">a (sin係数)</text>' +
      '<text x="330" y="114" fill="' + C.text + '" font-size="10.5" font-weight="700">b</text>' +
      '<text x="288" y="186" fill="' + C.pri + '" font-size="11" font-weight="700" text-anchor="middle">= √(a²+b²) sin(θ + α)</text>';
    return wrapSvg('math-trig-unit-circle', '単位円と三角関数の合成の図解', body);
  }

  // 6. 点と直線の距離・円との位置関係
  function svgFigDistance() {
    // 円中心 P(130, 84), r = 46, 直線 l: (50, 178) -> (245, 78) (法線方向が斜め)
    // 直線式: dx=195, dy=-100 => unit=(-100, -195)/219.15
    // 点 P(120, 74) から直線上の点 H を厳密に求める
    const x1 = 42, y1 = 176, x2 = 252, y2 = 90;
    const dx = x2 - x1, dy = y2 - y1;
    const len2 = dx * dx + dy * dy;
    const px = 112, py = 72;
    const t = ((px - x1) * dx + (py - y1) * dy) / len2;
    const hx = x1 + t * dx, hy = y1 + t * dy;
    const dist = Math.hypot(px - hx, py - hy);
    // 直角記号用の単位ベクトル
    const ux = dx / Math.sqrt(len2), uy = dy / Math.sqrt(len2);
    const vx = (px - hx) / dist, vy = (py - hy) / dist;
    const s = 9;
    const r1x = hx + ux * s, r1y = hy + uy * s;
    const r2x = r1x + vx * s, r2y = r1y + vy * s;
    const r3x = hx + vx * s, r3y = hy + vy * s;

    const body =
      '<circle cx="' + px + '" cy="' + py + '" r="' + (dist * 0.72).toFixed(1) + '" fill="' + C.pri + '" fill-opacity="0.08" stroke="' + C.pri + '" stroke-width="1.6" stroke-dasharray="4 3"/>' +
      '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + C.text + '" stroke-width="2.2" stroke-linecap="round"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + hx.toFixed(1) + '" y2="' + hy.toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      '<polyline points="' + r1x.toFixed(1) + ',' + r1y.toFixed(1) + ' ' + r2x.toFixed(1) + ',' + r2y.toFixed(1) + ' ' + r3x.toFixed(1) + ',' + r3y.toFixed(1) + '" fill="none" stroke="' + C.warn + '" stroke-width="1.4"/>' +
      '<circle cx="' + px + '" cy="' + py + '" r="4.5" fill="' + C.pri + '"/>' +
      '<circle cx="' + hx.toFixed(1) + '" cy="' + hy.toFixed(1) + '" r="3.5" fill="' + C.warn + '"/>' +
      '<text x="' + (px - 8) + '" y="' + (py - 10) + '" fill="' + C.pri + '" font-size="11.5" font-weight="700" text-anchor="middle">P(x₀, y₀)</text>' +
      '<text x="' + (hx + 10) + '" y="' + (hy + 16) + '" fill="' + C.warn + '" font-size="11" font-weight="700">H</text>' +
      '<text x="' + ((px + hx) / 2 - 14).toFixed(1) + '" y="' + ((py + hy) / 2 + 4).toFixed(1) + '" fill="' + C.warn + '" font-size="12" font-weight="700">d</text>' +
      '<text x="210" y="90" fill="' + C.text + '" font-size="10.5" font-weight="700">ax + by + c = 0</text>' +
      // 右側解説カード
      '<rect x="232" y="112" width="138" height="82" rx="8" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="242" y="131" fill="' + C.warn + '" font-size="10.5" font-weight="700">d = |ax₀+by₀+c|/√(a²+b²)</text>' +
      '<text x="242" y="152" fill="' + C.ok + '" font-size="10">d &lt; r : 異なる2点で交わる</text>' +
      '<text x="242" y="168" fill="' + C.pri + '" font-size="10">d = r : 円に接する</text>' +
      '<text x="242" y="184" fill="' + C.bad + '" font-size="10">d &gt; r : 共有点なし</text>';
    return wrapSvg('math-fig-distance', '点と直線の距離dと円の位置関係', body);
  }

  // 7. 放物線と直線の面積（1/6公式）
  function svgCalculusIntegral() {
    // 放物線 y = 160 - 0.014*(x - 175)^2 (下に凸)
    // 直線: x = 100 (y = 78.25) と x = 250 (y = 78.25) ではなく傾けた直線を通す
    // y_par(x) = 158 - 0.015*(x - 165)^2 (x=95 => 84.5, x=245 => 62.0)
    // 実際は SVG 下向きが +y なので下に凸は y = 158 - 0.015*(x-165)^2 となる！
    const fPar = x => 158 - 0.015 * (x - 165) * (x - 165);
    const xA = 95, xB = 245;
    const yA = fPar(xA), yB = fPar(xB);
    const fLine = x => yA + ((yB - yA) / (xB - xA)) * (x - xA);

    const parCurve = samplePath(x => [x, fPar(x)], 75, 265, 38);
    // 塗りつぶしパス（直線と放物線の間）
    const fillPts = ['M ' + xA + ' ' + yA.toFixed(1)];
    for (let i = 0; i <= 30; i++) {
      const x = xA + (xB - xA) * (i / 30);
      fillPts.push('L ' + x.toFixed(1) + ' ' + fPar(x).toFixed(1));
    }
    fillPts.push('L ' + xB + ' ' + yB.toFixed(1) + ' Z');

    const body =
      '<line x1="32" y1="176" x2="348" y2="176" stroke="' + C.sub + '" stroke-width="1.3" marker-end="url(#arr-math-calculus-integral-sub)"/>' +
      '<text x="354" y="180" fill="' + C.sub + '" font-size="11" font-weight="600">x</text>' +
      '<path d="' + fillPts.join(' ') + '" fill="' + C.pri + '" fill-opacity="0.20"/>' +
      '<line x1="72" y1="' + fLine(72).toFixed(1) + '" x2="275" y2="' + fLine(275).toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      '<path d="' + parCurve + '" fill="none" stroke="' + C.pri + '" stroke-width="2.6" stroke-linecap="round"/>' +
      // 垂線 α, β
      '<line x1="' + xA + '" y1="' + yA.toFixed(1) + '" x2="' + xA + '" y2="176" stroke="' + C.sub + '" stroke-dasharray="4 3"/>' +
      '<line x1="' + xB + '" y1="' + yB.toFixed(1) + '" x2="' + xB + '" y2="176" stroke="' + C.sub + '" stroke-dasharray="4 3"/>' +
      '<circle cx="' + xA + '" cy="' + yA.toFixed(1) + '" r="4" fill="' + C.warn + '"/>' +
      '<circle cx="' + xB + '" cy="' + yB.toFixed(1) + '" r="4" fill="' + C.warn + '"/>' +
      '<text x="' + xA + '" y="191" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">α</text>' +
      '<text x="' + xB + '" y="191" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">β</text>' +
      '<text x="170" y="114" fill="' + C.pri + '" font-size="15" font-weight="800" text-anchor="middle">S</text>' +
      // 公式カード
      '<rect x="248" y="110" width="124" height="54" rx="8" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="310" y="131" fill="' + C.pri + '" font-size="11.5" font-weight="700" text-anchor="middle">1/6 公式</text>' +
      '<text x="310" y="151" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">S = |a|/6 · (β − α)³</text>';
    return wrapSvg('math-calculus-integral', '定積分と1/6公式による放物線と直線の面積', body);
  }

  // 8. 3次関数「8等分ボックス」と変曲点対称性
  function svgCubic8Box() {
    // 中心(変曲点) (160, 102), 1マス幅=52, 1マス高さ=36 => 全幅208 (56..264), 全高72 (66..138)
    // y_math = t^3 - 3t for t in [-2.12, 2.12]: at t=-1 => +2 (SVG上では上=66), t=+1 => -2 (SVG上では下=138)
    const cx = 160, cy = 102, dx = 52, dy = 18; // dy*2 = 36
    const fCubic = t => [cx + t * dx, cy - (t * t * t - 3 * t) * dy];
    const curve = samplePath(fCubic, -2.08, 2.08, 56);

    const x0 = cx - 2 * dx, x4 = cx + 2 * dx;
    const yTop = cy - 2 * dy, yBot = cy + 2 * dy;
    let grid = '';
    for (let i = 0; i <= 4; i++) {
      const gx = x0 + i * dx;
      grid += '<line x1="' + gx + '" y1="' + yTop + '" x2="' + gx + '" y2="' + yBot + '" stroke="' + (i === 2 ? C.ok : C.border) + '" stroke-width="' + (i === 2 ? '1.3' : '1') + '" stroke-dasharray="' + (i === 2 ? '3 2' : 'none') + '"/>';
    }
    for (let j = 0; j <= 2; j++) {
      const gy = yTop + j * (2 * dy);
      grid += '<line x1="' + x0 + '" y1="' + gy + '" x2="' + x4 + '" y2="' + gy + '" stroke="' + (j === 1 ? C.ok : C.border) + '" stroke-width="' + (j === 1 ? '1.3' : '1') + '" stroke-dasharray="' + (j === 1 ? '3 2' : 'none') + '"/>';
    }

    const body =
      '<rect x="' + x0 + '" y="' + yTop + '" width="' + (4 * dx) + '" height="' + (4 * dy) + '" fill="' + C.pri + '" fill-opacity="0.05" stroke="' + C.sub + '" stroke-width="1.2"/>' +
      grid +
      // 上端接線（極大から交点へ 1:2）
      '<line x1="' + (cx - dx) + '" y1="' + yTop + '" x2="' + x4 + '" y2="' + yTop + '" stroke="' + C.warn + '" stroke-width="1.5" stroke-dasharray="4 2"/>' +
      '<path d="' + curve + '" fill="none" stroke="' + C.pri + '" stroke-width="2.8" stroke-linecap="round"/>' +
      // 重要点: 極大 (-1,+2), 変曲点 (0,0), 極小 (+1,-2), 同値交点 (+2,+2)
      '<circle cx="' + (cx - dx) + '" cy="' + yTop + '" r="4.2" fill="' + C.warn + '"/>' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="4.2" fill="' + C.ok + '"/>' +
      '<circle cx="' + (cx + dx) + '" cy="' + yBot + '" r="4.2" fill="' + C.warn + '"/>' +
      '<circle cx="' + x4 + '" cy="' + yTop + '" r="4.2" fill="' + C.pri + '"/>' +
      // 比率注釈
      '<text x="' + (cx - dx) + '" y="' + (yTop - 10) + '" fill="' + C.warn + '" font-size="10.5" font-weight="700" text-anchor="middle">極大</text>' +
      '<text x="' + (cx + 12) + '" y="' + (cy - 7) + '" fill="' + C.ok + '" font-size="10" font-weight="700">変曲点(対称)</text>' +
      '<text x="' + (cx + dx) + '" y="' + (yBot + 15) + '" fill="' + C.warn + '" font-size="10.5" font-weight="700" text-anchor="middle">極小</text>' +
      '<text x="' + (x4 - 6) + '" y="' + (yTop - 10) + '" fill="' + C.pri + '" font-size="10.5" font-weight="700" text-anchor="end">接線交点</text>' +
      '<text x="' + (cx - dx * 0.5) + '" y="' + (yTop - 22) + '" fill="' + C.sub + '" font-size="10" font-weight="700" text-anchor="middle">1</text>' +
      '<text x="' + (cx + dx * 0.85) + '" y="' + (yTop - 22) + '" fill="' + C.warn + '" font-size="10" font-weight="700" text-anchor="middle">2（1:2の法則）</text>' +
      // 右側解説
      '<rect x="280" y="54" width="94" height="98" rx="8" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="287" y="74" fill="' + C.pri + '" font-size="10.2" font-weight="700">8等分ボックス</text>' +
      '<text x="287" y="93" fill="' + C.text + '" font-size="9.8">幅はすべて等間隔</text>' +
      '<text x="287" y="110" fill="' + C.ok + '" font-size="9.8">変曲点で点対称</text>' +
      '<text x="287" y="128" fill="' + C.warn + '" font-size="9.8">極値差 = 4|a|h³</text>' +
      '<text x="287" y="144" fill="' + C.pri + '" font-size="9.8">面積 |a|/12·(β−α)⁴</text>';
    return wrapSvg('math-cubic-8box', '3次関数の8等分ボックスと変曲点対称性・1:2の法則', body);
  }

  // 9. 円周角・接弦定理と方べきの定理
  function svgCirclePower() {
    // 左パネル: 円中心 O1(105, 92), r=52, 外部点 P(24, 152)
    // T を上側接点付近、A, B を割線上に配置
    // 正確に円 (x-105)^2 + (y-92)^2 = 52^2 と直線 y=132 (P(24,132) からの水平割線) の交点:
    // (x-105)^2 + 40^2 = 52^2 => (x-105)^2 = 2704 - 1600 = 1104 => dx = 33.23 => A=(71.8, 132), B=(138.2, 132)
    // 接線 PT: P(24,132) から O1(105,92) までの距離 D = sqrt(81^2 + 40^2) = 90.34, r=52 => PT = sqrt(90.34^2 - 52^2) = 73.88
    // 角度計算で正確な接点 T を求める
    const ox = 108, oy = 90, r = 50;
    const px = 22, py = 130;
    const d = Math.hypot(px - ox, py - oy);
    const baseAng = Math.atan2(py - oy, px - ox);
    const alpha = Math.acos(r / d);
    const tx = ox + r * Math.cos(baseAng + alpha); // 上側接点
    const ty = oy + r * Math.sin(baseAng + alpha);
    const dyLine = py - oy;
    const dxLine = Math.sqrt(r * r - dyLine * dyLine);
    const ax = ox - dxLine, bx = ox + dxLine;

    // 右パネル: 円中心 O2(288, 92), r2=52, 交点 P(274, 98) で 2弦 AB, CD が交わる
    const ox2 = 288, oy2 = 90, r2 = 52;
    const body =
      // 左: 接弦定理・方べき (接線型)
      '<text x="95" y="20" fill="' + C.pri + '" font-size="11" font-weight="700" text-anchor="middle">接弦定理・方べき (接線)</text>' +
      '<circle cx="' + ox + '" cy="' + oy + '" r="' + r + '" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.pri + '" stroke-width="1.8"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + (bx + 12).toFixed(1) + '" y2="' + py + '" stroke="' + C.ok + '" stroke-width="1.8"/>' +
      '<line x1="' + px + '" y1="' + py + '" x2="' + (tx + (tx - px) * 0.25).toFixed(1) + '" y2="' + (ty + (ty - py) * 0.25).toFixed(1) + '" stroke="' + C.warn + '" stroke-width="2"/>' +
      '<polygon points="' + tx.toFixed(1) + ',' + ty.toFixed(1) + ' ' + ax.toFixed(1) + ',' + py + ' ' + bx.toFixed(1) + ',' + py + '" fill="' + C.warn + '" fill-opacity="0.12" stroke="' + C.sub + '" stroke-width="1.2" stroke-dasharray="3 2"/>' +
      '<circle cx="' + px + '" cy="' + py + '" r="3.5" fill="' + C.text + '"/>' +
      '<circle cx="' + tx.toFixed(1) + '" cy="' + ty.toFixed(1) + '" r="3.5" fill="' + C.warn + '"/>' +
      '<circle cx="' + ax.toFixed(1) + '" cy="' + py + '" r="3.5" fill="' + C.ok + '"/>' +
      '<circle cx="' + bx.toFixed(1) + '" cy="' + py + '" r="3.5" fill="' + C.ok + '"/>' +
      '<text x="16" y="144" fill="' + C.text + '" font-size="11" font-weight="700">P</text>' +
      '<text x="' + (tx - 6).toFixed(1) + '" y="' + (ty - 8).toFixed(1) + '" fill="' + C.warn + '" font-size="11" font-weight="700">T</text>' +
      '<text x="' + ax.toFixed(1) + '" y="' + (py + 14) + '" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">A</text>' +
      '<text x="' + bx.toFixed(1) + '" y="' + (py + 14) + '" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">B</text>' +
      '<text x="95" y="176" fill="' + C.warn + '" font-size="11" font-weight="700" text-anchor="middle">PA·PB = PT²</text>' +
      '<text x="95" y="193" fill="' + C.sub + '" font-size="10" text-anchor="middle">接弦: ∠PTA = ∠ABT</text>' +
      // 区切り
      '<line x1="194" y1="18" x2="194" y2="196" stroke="' + C.border + '" stroke-dasharray="3 3"/>' +
      // 右: 2弦の交点型
      '<text x="288" y="20" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">方べきの定理 (2弦)</text>' +
      '<circle cx="' + ox2 + '" cy="' + oy2 + '" r="' + r2 + '" fill="' + C.ok + '" fill-opacity="0.06" stroke="' + C.ok + '" stroke-width="1.8"/>' +
      // 弦1: (-48,-18) -> (+48,+18) っぽい弦、厳密に円周上の点
      '<line x1="242" y1="66" x2="334" y2="114" stroke="' + C.pri + '" stroke-width="2"/>' +
      '<line x1="252" y1="128" x2="322" y2="52" stroke="' + C.warn + '" stroke-width="2"/>' +
      // 交点付近 P(280, 86)
      '<circle cx="283" cy="88" r="3.8" fill="' + C.text + '"/>' +
      '<text x="234" y="64" fill="' + C.pri + '" font-size="11" font-weight="700">A</text>' +
      '<text x="338" y="120" fill="' + C.pri + '" font-size="11" font-weight="700">B</text>' +
      '<text x="244" y="138" fill="' + C.warn + '" font-size="11" font-weight="700">C</text>' +
      '<text x="325" y="48" fill="' + C.warn + '" font-size="11" font-weight="700">D</text>' +
      '<text x="289" y="82" fill="' + C.text + '" font-size="11" font-weight="700">P</text>' +
      '<text x="288" y="176" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">PA·PB = PC·PD</text>' +
      '<text x="288" y="193" fill="' + C.sub + '" font-size="10" text-anchor="middle">円周角の定理で相似</text>';
    return wrapSvg('math-circle-power', '接弦定理と方べきの定理の図解', body);
  }

  // 10. 正規分布 N(μ, σ²) と 1σ/2σ/3σ
  function svgNormalDist() {
    const cx = 190, baseY = 148, sx = 46, amp = 104;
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
        '<line x1="' + x + '" y1="' + baseY + '" x2="' + x + '" y2="' + (baseY + 5) + '" stroke="' + C.sub + '"/>' +
        '<text x="' + x + '" y="' + (baseY + 17) + '" fill="' + (z === 0 ? C.pri : C.text) + '" font-size="10" font-weight="700" text-anchor="middle">' + lbl + '</text>'
      );
    }).join('');

    const body =
      '<path d="' + bandPath(-3, 3) + '" fill="' + C.warn + '" fill-opacity="0.12"/>' +
      '<path d="' + bandPath(-2, 2) + '" fill="' + C.ok + '" fill-opacity="0.16"/>' +
      '<path d="' + bandPath(-1, 1) + '" fill="' + C.pri + '" fill-opacity="0.24"/>' +
      '<line x1="22" y1="' + baseY + '" x2="358" y2="' + baseY + '" stroke="' + C.sub + '" stroke-width="1.4"/>' +
      '<line x1="' + cx + '" y1="34" x2="' + cx + '" y2="' + baseY + '" stroke="' + C.pri + '" stroke-width="1.3" stroke-dasharray="3 3"/>' +
      '<path d="' + fullCurve + '" fill="none" stroke="' + C.pri + '" stroke-width="2.6" stroke-linecap="round"/>' +
      ticks +
      // 経験則パーセント表示
      '<text x="' + cx + '" y="96" fill="' + C.text + '" font-size="11.5" font-weight="800" text-anchor="middle">68.3%</text>' +
      '<text x="' + cx + '" y="114" fill="' + C.pri + '" font-size="10" font-weight="700" text-anchor="middle">(±1σ)</text>' +
      // ブラケット / サマリー行
      '<text x="190" y="22" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">正規分布 N(μ, σ²) の経験則</text>' +
      '<text x="64" y="191" fill="' + C.pri + '" font-size="10.5" font-weight="700" text-anchor="middle">±1σ: 68.3%</text>' +
      '<text x="190" y="191" fill="' + C.ok + '" font-size="10.5" font-weight="700" text-anchor="middle">±2σ: 95.4% (95%区間 z=1.96)</text>' +
      '<text x="320" y="191" fill="' + C.warn + '" font-size="10.5" font-weight="700" text-anchor="middle">±3σ: 99.7%</text>';
    return wrapSvg('math-normal-dist', '正規分布の1σ・2σ・3σの確率範囲（68.3%・95.4%・99.7%）', body);
  }

  // 11. ベクトルの内積・正射影・共線条件
  function svgVectorInnerProduct() {
    // 左: O(28, 140), a=(155, 140), b=(118, 56) -> 垂線の足 H(118, 140)
    // 右: O'(216, 154), A(252, 46), B(350, 120), P = 0.45A + 0.55B = (305.9, 86.7)
    const body =
      '<text x="95" y="22" fill="' + C.pri + '" font-size="11" font-weight="700" text-anchor="middle">内積と正射影 (符号付き長)</text>' +
      '<line x1="118" y1="56" x2="118" y2="140" stroke="' + C.sub + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<polyline points="118,131 109,131 109,140" fill="none" stroke="' + C.sub + '" stroke-width="1.2"/>' +
      '<line x1="28" y1="140" x2="118" y2="140" stroke="' + C.warn + '" stroke-width="4" stroke-opacity="0.5"/>' +
      '<line x1="28" y1="140" x2="164" y2="140" stroke="' + C.pri + '" stroke-width="2.4" marker-end="url(#arr-math-vector-inner-product-pri)"/>' +
      '<line x1="28" y1="140" x2="118" y2="56" stroke="' + C.ok + '" stroke-width="2.4" marker-end="url(#arr-math-vector-inner-product-ok)"/>' +
      '<path d="M 54 140 A 26 26 0 0 0 47.2 122.1" fill="none" stroke="' + C.sub + '" stroke-width="1.5"/>' +
      '<text x="58" y="130" fill="' + C.text + '" font-size="10.5" font-weight="700">θ</text>' +
      '<text x="20" y="152" fill="' + C.sub + '" font-size="10.5" font-weight="700">O</text>' +
      vecLabel(152, 160, 'a', C.pri, 12) +
      vecLabel(64, 92, 'b', C.ok, 12) +
      '<text x="73" y="157" fill="' + C.warn + '" font-size="10" font-weight="700" text-anchor="middle">|b|cosθ</text>' +
      svgMathRow(95, 186, [
        { text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true },
        { text: ' = |' }, { text: 'a', vec: true }, { text: '||' }, { text: 'b', vec: true }, { text: '|cosθ' }
      ], C.text, 10.5) +
      // 区切り
      '<line x1="194" y1="20" x2="194" y2="192" stroke="' + C.border + '" stroke-dasharray="3 3"/>' +
      // 右: 共線条件 s + t = 1
      '<text x="290" y="22" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">一直線上 (係数和 s+t=1)</text>' +
      '<line x1="234" y1="36" x2="364" y2="132" stroke="' + C.sub + '" stroke-width="1.5" stroke-dasharray="4 3"/>' +
      '<line x1="216" y1="154" x2="252" y2="49" stroke="' + C.pri + '" stroke-width="2.2" marker-end="url(#arr-math-vector-inner-product-pri)"/>' +
      '<line x1="216" y1="154" x2="348" y2="120" stroke="' + C.pri + '" stroke-width="2.2" marker-end="url(#arr-math-vector-inner-product-pri)"/>' +
      '<line x1="216" y1="154" x2="305" y2="88" stroke="' + C.warn + '" stroke-width="2.4" marker-end="url(#arr-math-vector-inner-product-warn)"/>' +
      '<circle cx="252" cy="49" r="3.5" fill="' + C.pri + '"/>' +
      '<circle cx="348" cy="120" r="3.5" fill="' + C.pri + '"/>' +
      '<circle cx="305" cy="88" r="4" fill="' + C.warn + '"/>' +
      '<text x="208" y="164" fill="' + C.sub + '" font-size="10.5" font-weight="700">O</text>' +
      '<text x="242" y="42" fill="' + C.pri + '" font-size="11" font-weight="700">A</text>' +
      '<text x="355" y="128" fill="' + C.pri + '" font-size="11" font-weight="700">B</text>' +
      '<text x="313" y="83" fill="' + C.warn + '" font-size="11" font-weight="700">P</text>' +
      svgMathRow(290, 186, [
        { text: 'OP', vec: true },
        { text: ' = s' },
        { text: 'OA', vec: true },
        { text: ' + t' },
        { text: 'OB', vec: true },
        { text: ' (s+t=1)' }
      ], C.warn, 10.2);
    return wrapSvg('math-vector-inner-product', 'ベクトルの内積・正射影と共線条件の図解', body);
  }

  // 12. てこの原理（加重重心）と面積比
  function svgVectorLever() {
    // △ABC: A(115, 32), B(36, 162), C(194, 162)
    // 重み a=2(A), b=3(B), c=1(C) => P = (2A + 3B + 1C)/6 = (92, 118.7)
    // 辺 BC 上の分点 D = (3B + 1C)/4 = (75.5, 162)
    const ax = 115, ay = 32, bx = 36, by = 162, cx = 194, cy = 162;
    const px = (2 * ax + 3 * bx + 1 * cx) / 6;
    const py = (2 * ay + 3 * by + 1 * cy) / 6;
    const dx = (3 * bx + 1 * cx) / 4;
    const body =
      '<polygon points="' + ax + ',' + ay + ' ' + bx + ',' + by + ' ' + cx + ',' + cy + '" fill="' + C.pri + '" fill-opacity="0.06" stroke="' + C.pri + '" stroke-width="2" stroke-linejoin="round"/>' +
      // △PBC 塗りつぶし
      '<polygon points="' + px.toFixed(1) + ',' + py.toFixed(1) + ' ' + bx + ',' + by + ' ' + cx + ',' + cy + '" fill="' + C.warn + '" fill-opacity="0.18"/>' +
      // チェバ線 AD と PB, PC
      '<line x1="' + ax + '" y1="' + ay + '" x2="' + dx.toFixed(1) + '" y2="' + by + '" stroke="' + C.ok + '" stroke-width="1.6" stroke-dasharray="4 3"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + bx + '" y2="' + by + '" stroke="' + C.warn + '" stroke-width="1.8"/>' +
      '<line x1="' + px.toFixed(1) + '" y1="' + py.toFixed(1) + '" x2="' + cx + '" y2="' + cy + '" stroke="' + C.warn + '" stroke-width="1.8"/>' +
      '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="4.5" fill="' + C.warn + '"/>' +
      '<circle cx="' + dx.toFixed(1) + '" cy="' + by + '" r="3.5" fill="' + C.ok + '"/>' +
      // 頂点と重み
      '<text x="115" y="22" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">A (重み a)</text>' +
      '<text x="30" y="180" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">B (b)</text>' +
      '<text x="198" y="180" fill="' + C.text + '" font-size="11" font-weight="700" text-anchor="middle">C (c)</text>' +
      '<text x="' + (px - 12).toFixed(1) + '" y="' + (py - 6).toFixed(1) + '" fill="' + C.warn + '" font-size="11.5" font-weight="800">P</text>' +
      '<text x="' + dx.toFixed(1) + '" y="177" fill="' + C.ok + '" font-size="10.5" font-weight="700" text-anchor="middle">D</text>' +
      '<text x="55" y="156" fill="' + C.ok + '" font-size="10" font-weight="700">c</text>' +
      '<text x="132" y="156" fill="' + C.ok + '" font-size="10" font-weight="700">b</text>' +
      '<text x="115" y="144" fill="' + C.warn + '" font-size="11" font-weight="700" text-anchor="middle">△PBC ∝ a</text>' +
      // 右側まとめ
      '<rect x="216" y="24" width="154" height="156" rx="10" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="226" y="45" fill="' + C.warn + '" font-size="11" font-weight="700">加重重心（てこの原理）</text>' +
      svgMathRow(293, 69, [
        { text: 'a' }, { text: 'PA', vec: true },
        { text: ' + b' }, { text: 'PB', vec: true },
        { text: ' + c' }, { text: 'PC', vec: true },
        { text: ' = ' }, { text: '0', vec: true }
      ], C.text, 10) +
      '<text x="226" y="91" fill="' + C.warn + '" font-size="10.5" font-weight="700">△PBC:△PCA:△PAB = a:b:c</text>' +
      '<text x="226" y="110" fill="' + C.ok + '" font-size="10.5" font-weight="700">BD : DC = c : b（逆比）</text>' +
      '<line x1="226" y1="122" x2="360" y2="122" stroke="' + C.border + '"/>' +
      '<text x="226" y="141" fill="' + C.pri + '" font-size="10.5" font-weight="700">正射影・空間外積</text>' +
      svgMathRow(293, 165, [
        { text: 'OH', vec: true },
        { text: ' = {(' },
        { text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true },
        { text: ')/|' },
        { text: 'a', vec: true },
        { text: '|²}' },
        { text: 'a', vec: true }
      ], C.pri, 10.2);
    return wrapSvg('math-vector-lever', 'てこの原理（加重重心）と面積比の図解', body);
  }

  // 13. 2次曲線（放物線・楕円・双曲線）
  function svgConicsOverview() {
    // 3分割: [10..124], [133..247], [256..370]
    // 1) 放物線 y^2 = 4px: vertex (44, 110), x = 44 + 0.015*dy^2
    const par = samplePath(t => [42 + 0.014 * t * t, 110 + t], -56, 56, 36);
    // 2) 楕円 (190, 110), rx=46, ry=30, c=sqrt(46^2-30^2)=34.9
    // 3) 双曲線 (313, 110), a=19, b=22, x=a cosh t, y=b sinh t
    const hypR = samplePath(t => [313 + 19 * Math.cosh(t), 110 - 22 * Math.sinh(t)], -1.35, 1.35, 28);
    const hypL = samplePath(t => [313 - 19 * Math.cosh(t), 110 - 22 * Math.sinh(t)], -1.35, 1.35, 28);

    const body =
      '<rect x="10" y="18" width="114" height="174" rx="10" fill="' + C.pri + '" fill-opacity="0.05" stroke="' + C.border + '"/>' +
      '<rect x="133" y="18" width="114" height="174" rx="10" fill="' + C.ok + '" fill-opacity="0.05" stroke="' + C.border + '"/>' +
      '<rect x="256" y="18" width="114" height="174" rx="10" fill="' + C.warn + '" fill-opacity="0.05" stroke="' + C.border + '"/>' +
      // 放物線
      '<text x="67" y="37" fill="' + C.pri + '" font-size="11" font-weight="700" text-anchor="middle">放物線 y²=4px</text>' +
      '<line x1="20" y1="110" x2="114" y2="110" stroke="' + C.sub + '" stroke-width="1"/>' +
      '<line x1="26" y1="54" x2="26" y2="156" stroke="' + C.warn + '" stroke-width="1.4" stroke-dasharray="3 2"/>' +
      '<path d="' + par + '" fill="none" stroke="' + C.pri + '" stroke-width="2.2"/>' +
      '<circle cx="58" cy="110" r="3.4" fill="' + C.warn + '"/>' +
      '<text x="58" y="124" fill="' + C.warn + '" font-size="10" font-weight="700" text-anchor="middle">F(p,0)</text>' +
      '<text x="26" y="168" fill="' + C.warn + '" font-size="9.5" text-anchor="middle">x=−p</text>' +
      '<text x="72" y="178" fill="' + C.text + '" font-size="10" font-weight="700" text-anchor="middle">PF = PH</text>' +
      // 楕円
      '<text x="190" y="37" fill="' + C.ok + '" font-size="11" font-weight="700" text-anchor="middle">楕円 x²/a²+y²/b²=1</text>' +
      '<line x1="140" y1="110" x2="240" y2="110" stroke="' + C.sub + '" stroke-width="1"/>' +
      '<line x1="190" y1="68" x2="190" y2="152" stroke="' + C.sub + '" stroke-width="1"/>' +
      '<ellipse cx="190" cy="110" rx="44" ry="29" fill="' + C.ok + '" fill-opacity="0.1" stroke="' + C.ok + '" stroke-width="2.2"/>' +
      '<circle cx="157" cy="110" r="3.2" fill="' + C.warn + '"/>' +
      '<circle cx="223" cy="110" r="3.2" fill="' + C.warn + '"/>' +
      '<polyline points="157,110 205,83 223,110" fill="none" stroke="' + C.warn + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<text x="157" y="124" fill="' + C.warn + '" font-size="9.5" font-weight="700" text-anchor="middle">F\'</text>' +
      '<text x="223" y="124" fill="' + C.warn + '" font-size="9.5" font-weight="700" text-anchor="middle">F</text>' +
      '<text x="190" y="178" fill="' + C.text + '" font-size="10" font-weight="700" text-anchor="middle">PF + PF\' = 2a</text>' +
      // 双曲線
      '<text x="313" y="37" fill="' + C.warn + '" font-size="11" font-weight="700" text-anchor="middle">双曲線 x²/a²−y²/b²=1</text>' +
      '<line x1="264" y1="110" x2="362" y2="110" stroke="' + C.sub + '" stroke-width="1"/>' +
      '<line x1="268" y1="162" x2="358" y2="58" stroke="' + C.sub + '" stroke-width="1.2" stroke-dasharray="3 2"/>' +
      '<line x1="268" y1="58" x2="358" y2="162" stroke="' + C.sub + '" stroke-width="1.2" stroke-dasharray="3 2"/>' +
      '<path d="' + hypR + '" fill="none" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      '<path d="' + hypL + '" fill="none" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      '<circle cx="284" cy="110" r="3.2" fill="' + C.pri + '"/>' +
      '<circle cx="342" cy="110" r="3.2" fill="' + C.pri + '"/>' +
      '<text x="313" y="178" fill="' + C.text + '" font-size="10" font-weight="700" text-anchor="middle">|PF−PF\'|=2a, 漸近線</text>';
    return wrapSvg('math-conics-overview', '2次曲線（放物線・楕円・双曲線）の焦点と漸近線', body);
  }

  // 14. 複素数平面：極形式と積による回転・拡大
  function svgComplexRotation() {
    // 原点 O(110, 146)
    // z1: r1=66, θ=28deg => (110+58.3, 146-31.0) = (168.3, 115.0)
    // w*z1: r2=96, θ+φ=72deg => (110+29.7, 146-91.3) = (139.7, 54.7)
    const ox = 104, oy = 148;
    const z1x = ox + 68 * Math.cos(28 * Math.PI / 180);
    const z1y = oy - 68 * Math.sin(28 * Math.PI / 180);
    const z2x = ox + 100 * Math.cos(70 * Math.PI / 180);
    const z2y = oy - 100 * Math.sin(70 * Math.PI / 180);

    const body =
      '<line x1="26" y1="' + oy + '" x2="210" y2="' + oy + '" stroke="' + C.sub + '" stroke-width="1.3" marker-end="url(#arr-math-complex-rotation-sub)"/>' +
      '<line x1="' + ox + '" y1="186" x2="' + ox + '" y2="22" stroke="' + C.sub + '" stroke-width="1.3" marker-end="url(#arr-math-complex-rotation-sub)"/>' +
      '<text x="215" y="' + (oy + 4) + '" fill="' + C.sub + '" font-size="10.5" font-weight="700">Re</text>' +
      '<text x="' + ox + '" y="15" fill="' + C.sub + '" font-size="10.5" font-weight="700" text-anchor="middle">Im</text>' +
      // 単位円 (破線)
      '<circle cx="' + ox + '" cy="' + oy + '" r="46" fill="none" stroke="' + C.border + '" stroke-width="1.4" stroke-dasharray="3 2"/>' +
      // 回転円弧
      '<path d="M ' + (ox + 68 * Math.cos(28 * Math.PI / 180)).toFixed(1) + ' ' + (oy - 68 * Math.sin(28 * Math.PI / 180)).toFixed(1) + ' A 68 68 0 0 0 ' + (ox + 68 * Math.cos(70 * Math.PI / 180)).toFixed(1) + ' ' + (oy - 68 * Math.sin(70 * Math.PI / 180)).toFixed(1) + '" fill="none" stroke="' + C.warn + '" stroke-width="1.8" stroke-dasharray="3 2"/>' +
      // ベクトル z と wz
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + z1x.toFixed(1) + '" y2="' + z1y.toFixed(1) + '" stroke="' + C.pri + '" stroke-width="2.4" marker-end="url(#arr-math-complex-rotation-pri)"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + z2x.toFixed(1) + '" y2="' + z2y.toFixed(1) + '" stroke="' + C.ok + '" stroke-width="2.4" marker-end="url(#arr-math-complex-rotation-ok)"/>' +
      '<circle cx="' + z1x.toFixed(1) + '" cy="' + z1y.toFixed(1) + '" r="3.8" fill="' + C.pri + '"/>' +
      '<circle cx="' + z2x.toFixed(1) + '" cy="' + z2y.toFixed(1) + '" r="3.8" fill="' + C.ok + '"/>' +
      // 偏角 θ, φ
      '<text x="' + (ox + 34) + '" y="' + (oy - 7) + '" fill="' + C.pri + '" font-size="10" font-weight="700">θ</text>' +
      '<text x="' + (ox + 44) + '" y="' + (oy - 44) + '" fill="' + C.warn + '" font-size="10.5" font-weight="700">+φ回転</text>' +
      '<text x="' + (z1x + 8).toFixed(1) + '" y="' + (z1y + 4).toFixed(1) + '" fill="' + C.pri + '" font-size="11" font-weight="700">z</text>' +
      '<text x="' + (z2x + 8).toFixed(1) + '" y="' + (z2y - 2).toFixed(1) + '" fill="' + C.ok + '" font-size="11" font-weight="700">wz</text>' +
      '<text x="' + (ox - 10) + '" y="' + (oy + 14) + '" fill="' + C.sub + '" font-size="10.5">O</text>' +
      // 右側解説カード
      '<rect x="218" y="26" width="152" height="156" rx="10" fill="' + C.bg + '" stroke="' + C.border + '"/>' +
      '<text x="228" y="47" fill="' + C.pri + '" font-size="11" font-weight="700">極形式と回転拡大</text>' +
      '<text x="228" y="67" fill="' + C.text + '" font-size="10">z = r(cosθ + i sinθ)</text>' +
      '<text x="228" y="85" fill="' + C.ok + '" font-size="10" font-weight="700">w = R(cosφ + i sinφ)</text>' +
      '<text x="228" y="103" fill="' + C.warn + '" font-size="10" font-weight="700">⇒ wz: R倍 &amp; +φ回転</text>' +
      '<line x1="228" y1="115" x2="360" y2="115" stroke="' + C.border + '"/>' +
      '<text x="228" y="135" fill="' + C.pri + '" font-size="10.5" font-weight="700">ド・モアブルの定理</text>' +
      '<text x="228" y="153" fill="' + C.text + '" font-size="10">zⁿ = rⁿ(cos nθ + i sin nθ)</text>' +
      '<text x="228" y="171" fill="' + C.sub + '" font-size="10">単位円上: |z|=1 ⇔ z̄=1/z</text>';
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
    hasDiagram,
    getDiagramMeta,
    getDiagramSvg,
    listDiagramIds
  };
});
