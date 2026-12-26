/**
 * Extra Reference Diagrams Module - 既存4教科拡充用 レスポンシブ SVG 図解生成
 * ライト（Ocean Glass）・ダーク（Abyss）両テーマの CSS 変数に追従し、
 * `.svg-halo` と `.svg-label-pill` により文字被りのない高コントラスト図解を提供する。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root && typeof root === 'object') {
    root.RefDiagramsExtra = api;
    if (root.RefDiagrams && typeof root.RefDiagrams.register === 'function') {
      api.registerInto(root.RefDiagrams);
    }
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  const FONT_FAMILY = "system-ui, -apple-system, 'Hiragino Sans', 'Meiryo', 'Noto Sans JP', sans-serif";

  // Light / Dark 両テーマで高コントラストを維持する CSS 変数（--diag-* を優先し既存変数へフォールバック）
  const C = {
    axis: 'var(--diag-axis, var(--text-sub))',
    grid: 'var(--diag-grid, var(--border-color))',
    curve: 'var(--diag-curve, var(--brand-primary))',
    accent: 'var(--diag-accent, var(--brand-primary))',
    ok: 'var(--diag-ok, var(--status-correct))',
    warn: 'var(--diag-warn, var(--status-review))',
    bad: 'var(--diag-bad, var(--status-wrong))',
    text: 'var(--diag-text, var(--text-main))',
    sub: 'var(--diag-text-sub, var(--text-sub))',
    halo: 'var(--diag-halo, var(--bg-surface))',
    pillBg: 'var(--diag-pill-bg, var(--bg-surface))',
    pillBorder: 'var(--diag-pill-border, var(--border-color))'
  };

  function escapeXml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function arrowDefs(id) {
    return (
      '<defs>' +
        '<marker id="arr-' + id + '-axis" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.axis + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-accent" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.accent + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-ok" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.ok + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-warn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.warn + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-bad" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + C.bad + '"/>' +
        '</marker>' +
      '</defs>'
    );
  }

  function wrapSvg(id, ariaLabel, body, viewBox) {
    const vb = viewBox || '0 0 440 245';
    return (
      '<svg class="ref-diagram-svg" viewBox="' + vb + '" width="100%" preserveAspectRatio="xMidYMid meet" ' +
      'font-family="' + escapeXml(FONT_FAMILY) + '" role="img" aria-label="' + escapeXml(ariaLabel) + '" ' +
      'xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  function haloText(x, y, text, color, size, weight, anchor) {
    const fs = size || 11;
    const fw = weight || 700;
    const ta = anchor || 'middle';
    return (
      '<text class="svg-halo" x="' + x + '" y="' + y + '" fill="' + color + '" font-size="' + fs + '" ' +
      'font-weight="' + fw + '" text-anchor="' + ta + '" stroke="' + C.halo + '" stroke-width="4" ' +
      'stroke-linejoin="round" paint-order="stroke" style="font-variant-numeric:tabular-nums">' +
      escapeXml(text) +
      '</text>'
    );
  }

  function pillBox(x, y, w, h, borderColor, rx) {
    return (
      '<rect class="svg-label-pill" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" ' +
      'rx="' + (rx || 7) + '" fill="' + C.pillBg + '" stroke="' + (borderColor || C.pillBorder) + '" stroke-width="1.3"/>'
    );
  }

  // 1. 数学Ⅱ：線形計画法の実行可能領域と目的関数 k の最大化
  function svgMathLinearProg() {
    // 座標系: O(68, 198), 1単位 = 30px (x: 0..5 -> 68..218, y: 0..5 -> 198..48)
    const ox = 68;
    const oy = 198;
    const s = 30;
    const px = (x) => (ox + x * s).toFixed(1);
    const py = (y) => (oy - y * s).toFixed(1);

    // 制約: x>=0, y>=0, x+y<=4, 2x+y<=6 -> 頂点 (0,0), (3,0), (2,2), (0,4)
    const polyPts = [
      px(0) + ',' + py(0),
      px(3) + ',' + py(0),
      px(2) + ',' + py(2),
      px(0) + ',' + py(4)
    ].join(' ');

    const body =
      // 薄い方眼線
      '<g stroke="' + C.grid + '" stroke-width="0.8" stroke-dasharray="2 3">' +
        '<line x1="' + px(1) + '" y1="42" x2="' + px(1) + '" y2="' + oy + '"/>' +
        '<line x1="' + px(2) + '" y1="42" x2="' + px(2) + '" y2="' + oy + '"/>' +
        '<line x1="' + px(3) + '" y1="42" x2="' + px(3) + '" y2="' + oy + '"/>' +
        '<line x1="' + px(4) + '" y1="42" x2="' + px(4) + '" y2="' + oy + '"/>' +
        '<line x1="' + ox + '" y1="' + py(1) + '" x2="224" y2="' + py(1) + '"/>' +
        '<line x1="' + ox + '" y1="' + py(2) + '" x2="224" y2="' + py(2) + '"/>' +
        '<line x1="' + ox + '" y1="' + py(3) + '" x2="224" y2="' + py(3) + '"/>' +
        '<line x1="' + ox + '" y1="' + py(4) + '" x2="224" y2="' + py(4) + '"/>' +
      '</g>' +
      // 実行可能領域
      '<polygon points="' + polyPts + '" fill="' + C.accent + '" fill-opacity="0.16" stroke="' + C.accent + '" stroke-width="2"/>' +
      // 座標軸
      '<line x1="40" y1="' + oy + '" x2="238" y2="' + oy + '" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-exp2-diag-math-linear-prog-axis)"/>' +
      '<line x1="' + ox + '" y1="216" x2="' + ox + '" y2="26" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-exp2-diag-math-linear-prog-axis)"/>' +
      haloText(246, oy + 4, 'x', C.axis, 11, 700, 'start') +
      haloText(ox, 18, 'y', C.axis, 11, 700, 'middle') +
      haloText(ox - 10, oy + 14, 'O', C.sub, 10.5, 600, 'middle') +
      // 境界直線 1: x + y = 4 -> (0,4) to (4,0)
      '<line x1="' + px(-0.3) + '" y1="' + py(4.3) + '" x2="' + px(4.3) + '" y2="' + py(-0.3) + '" stroke="' + C.curve + '" stroke-width="2"/>' +
      // 境界直線 2: 2x + y = 6 -> (0.5,5) to (3.3,-0.6)
      '<line x1="' + px(0.5) + '" y1="' + py(5) + '" x2="' + px(3.25) + '" y2="' + py(-0.5) + '" stroke="' + C.warn + '" stroke-width="2"/>' +
      // 目的直線 x + 2y = k (例: k=6 -> (0,3)-(4,1), k=8 -> (0,4)-(4,2))
      '<line x1="' + px(0) + '" y1="' + py(3) + '" x2="' + px(4) + '" y2="' + py(1) + '" stroke="' + C.ok + '" stroke-width="1.5" stroke-dasharray="5 3"/>' +
      '<line x1="' + px(-0.4) + '" y1="' + py(4.2) + '" x2="' + px(3.8) + '" y2="' + py(2.1) + '" stroke="' + C.ok + '" stroke-width="2.4"/>' +
      // 切片移動矢印
      '<line x1="48" y1="' + py(3) + '" x2="48" y2="' + py(3.92) + '" stroke="' + C.ok + '" stroke-width="1.8" marker-end="url(#arr-exp2-diag-math-linear-prog-ok)"/>' +
      haloText(32, py(3.45), 'k/2 ↑', C.ok, 10, 700, 'middle') +
      // 頂点ドット
      '<circle cx="' + px(0) + '" cy="' + py(0) + '" r="3.5" fill="' + C.axis + '"/>' +
      '<circle cx="' + px(3) + '" cy="' + py(0) + '" r="3.5" fill="' + C.warn + '"/>' +
      '<circle cx="' + px(2) + '" cy="' + py(2) + '" r="4.2" fill="' + C.accent + '"/>' +
      '<circle cx="' + px(0) + '" cy="' + py(4) + '" r="5" fill="' + C.ok + '"/>' +
      // 座標・直線ラベル（被り回避）
      haloText(px(3), oy + 14, '(3,0)', C.text, 10, 700, 'middle') +
      haloText(px(4), oy + 14, '4', C.sub, 10, 600, 'middle') +
      haloText(px(2) - 8, py(2) + 15, '(2,2)', C.accent, 10.5, 700, 'end') +
      haloText(px(0) + 12, py(4) - 8, '最大 (0,4)', C.ok, 10.5, 700, 'start') +
      haloText(px(1.2), py(4.6), '2x+y=6', C.warn, 10, 700, 'start') +
      haloText(px(3.55), py(0.95), 'x+y=4', C.curve, 10, 700, 'start') +
      haloText(px(3.25), py(2.55), 'x+2y=k', C.ok, 10, 700, 'start') +
      // 右側解説カード（余白充分）
      pillBox(262, 24, 166, 196, C.pillBorder, 10) +
      haloText(345, 45, '線形計画法 3ステップ', C.text, 11.5, 700, 'middle') +
      '<line x1="274" y1="54" x2="416" y2="54" stroke="' + C.grid + '" stroke-width="1"/>' +
      haloText(274, 74, '1. 不等式の領域と交点を図示', C.text, 10, 600, 'start') +
      haloText(274, 94, '2. 目的式 x+2y=k を', C.ok, 10, 700, 'start') +
      haloText(286, 110, 'y = −½x + k/2 に変形', C.ok, 10, 700, 'start') +
      haloText(274, 132, '3. 傾き −½ と境界傾きを比較', C.accent, 10, 700, 'start') +
      haloText(286, 148, '|−½| < |−1| < |−2| より', C.sub, 9.8, 600, 'start') +
      haloText(286, 164, '切片 k/2 最大は (0, 4)', C.ok, 10, 700, 'start') +
      '<line x1="274" y1="176" x2="416" y2="176" stroke="' + C.grid + '" stroke-width="1"/>' +
      haloText(345, 196, '最大値 k = 0 + 2×4 = 8', C.ok, 11, 700, 'middle') +
      haloText(345, 212, '最小値 k = 0 (原点 (0,0))', C.sub, 10, 600, 'middle');

    return wrapSvg('exp2-diag-math-linear-prog', '線形計画法の実行可能領域と目的直線 x+2y=k の最大・最小図解', body);
  }

  // 2. 英語：時制12形タイムライン（過去完了・現在完了・未来完了と副詞節の制約）
  function svgEngTenseTimeline() {
    const axisY = 122;
    const xPastPerf = 76;
    const xPast = 158;
    const xNow = 262;
    const xFuture = 366;

    const body =
      // ヘッダピル
      pillBox(18, 14, 404, 30, C.pillBorder, 8) +
      haloText(220, 33, '完了形は「基準時点までのつながり」を表す（矢印の幅で捉える）', C.text, 11, 700, 'middle') +
      // 過去完了バンド (大過去 -> 過去)
      '<rect x="38" y="64" width="' + (xPast - 38) + '" height="18" rx="9" fill="' + C.warn + '" fill-opacity="0.16" stroke="' + C.warn + '" stroke-width="1.2"/>' +
      '<line x1="46" y1="73" x2="' + (xPast - 6) + '" y2="73" stroke="' + C.warn + '" stroke-width="1.8" marker-end="url(#arr-exp2-diag-eng-tense-timeline-warn)"/>' +
      haloText(96, 58, '過去完了: had + p.p.', C.warn, 10.5, 700, 'middle') +
      // 現在完了バンド (過去 -> 現在)
      '<rect x="' + xPast + '" y="88" width="' + (xNow - xPast) + '" height="18" rx="9" fill="' + C.ok + '" fill-opacity="0.16" stroke="' + C.ok + '" stroke-width="1.2"/>' +
      '<line x1="' + (xPast + 8) + '" y1="97" x2="' + (xNow - 6) + '" y2="97" stroke="' + C.ok + '" stroke-width="2" marker-end="url(#arr-exp2-diag-eng-tense-timeline-ok)"/>' +
      haloText((xPast + xNow) / 2, 82, '現在完了: have/has + p.p.', C.ok, 10.5, 700, 'middle') +
      // 未来完了バンド (現在/過去 -> 未来)
      '<rect x="' + xNow + '" y="64" width="' + (xFuture - xNow) + '" height="18" rx="9" fill="' + C.accent + '" fill-opacity="0.16" stroke="' + C.accent + '" stroke-width="1.2"/>' +
      '<line x1="' + (xNow + 8) + '" y1="73" x2="' + (xFuture - 6) + '" y2="73" stroke="' + C.accent + '" stroke-width="1.8" marker-end="url(#arr-exp2-diag-eng-tense-timeline-accent)"/>' +
      haloText((xNow + xFuture) / 2, 58, '未来完了: will have + p.p.', C.accent, 10.5, 700, 'middle') +
      // 時間軸本体
      '<line x1="24" y1="' + axisY + '" x2="416" y2="' + axisY + '" stroke="' + C.axis + '" stroke-width="2" marker-end="url(#arr-exp2-diag-eng-tense-timeline-axis)"/>' +
      // 4基準点
      '<circle cx="' + xPastPerf + '" cy="' + axisY + '" r="4.5" fill="' + C.warn + '"/>' +
      '<circle cx="' + xPast + '" cy="' + axisY + '" r="5" fill="' + C.warn + '"/>' +
      '<circle cx="' + xNow + '" cy="' + axisY + '" r="6" fill="' + C.ok + '"/>' +
      '<circle cx="' + xFuture + '" cy="' + axisY + '" r="5" fill="' + C.accent + '"/>' +
      haloText(xPastPerf, axisY + 18, '大過去', C.sub, 10, 600, 'middle') +
      haloText(xPast, axisY + 18, '過去 (V-ed)', C.text, 10.5, 700, 'middle') +
      haloText(xNow, axisY + 18, '現在 (V / V-s)', C.ok, 10.5, 700, 'middle') +
      haloText(xFuture, axisY + 18, '未来 (will V)', C.accent, 10.5, 700, 'middle') +
      // 下段 2つの入試鉄則ピル
      pillBox(18, 158, 194, 72, C.bad, 8) +
      haloText(115, 177, '現在完了と共起不可', C.bad, 10.5, 700, 'middle') +
      haloText(115, 195, 'yesterday / 3 days ago / when', C.text, 10, 600, 'middle') +
      haloText(115, 213, '→ 過去の1点なので過去形を使う', C.sub, 9.8, 600, 'middle') +
      pillBox(226, 158, 196, 72, C.accent, 8) +
      haloText(324, 177, '時・条件の副詞節 (if / when / until)', C.accent, 10.2, 700, 'middle') +
      haloText(324, 195, '未来のことでも現在形 / 現在完了', C.text, 10, 600, 'middle') +
      haloText(324, 213, '名詞節 (if=〜かどうか) は will 可', C.sub, 9.8, 600, 'middle');

    return wrapSvg('exp2-diag-eng-tense-timeline', '英語の時制と完了形のタイムライン図', body);
  }

  // 3. 国語（古文）：敬意の方向マップ（地の文 vs 会話文・二方面敬語）
  function svgJpKeigoMap() {
    const body =
      // 発信者ボックス（左上）
      pillBox(18, 22, 140, 64, C.accent, 9) +
      haloText(88, 43, '敬意の発信者', C.accent, 11, 700, 'middle') +
      haloText(88, 61, '地の文: 作者', C.text, 10, 600, 'middle') +
      haloText(88, 77, '会話文: 話し手', C.text, 10, 600, 'middle') +
      // 動作の主体ボックス（右上）
      pillBox(272, 22, 150, 56, C.ok, 9) +
      haloText(347, 44, '動作の主体（主語）', C.ok, 11, 700, 'middle') +
      haloText(347, 63, '例: 帝・中宮・光源氏', C.sub, 10, 600, 'middle') +
      // 動作の客体ボックス（右下）
      pillBox(272, 102, 150, 56, C.warn, 9) +
      haloText(347, 124, '動作の客体（対象）', C.warn, 11, 700, 'middle') +
      haloText(347, 143, '〜に・〜を（受け手）', C.sub, 10, 600, 'middle') +
      // 聞き手ボックス（左下）
      pillBox(18, 168, 140, 56, C.curve, 9) +
      haloText(88, 190, '聞き手（読み手）', C.curve, 11, 700, 'middle') +
      haloText(88, 209, '会話・手紙の相手', C.sub, 10, 600, 'middle') +
      // 矢印1: 尊敬語（発信者 -> 主体）
      '<line x1="160" y1="44" x2="266" y2="44" stroke="' + C.ok + '" stroke-width="2.4" marker-end="url(#arr-exp2-diag-jp-keigo-map-ok)"/>' +
      haloText(213, 35, '尊敬語（給ふ・おはす）', C.ok, 10, 700, 'middle') +
      // 矢印2: 謙譲語（発信者 -> 客体）
      '<path d="M 158 72 L 266 126" fill="none" stroke="' + C.warn + '" stroke-width="2.4" marker-end="url(#arr-exp2-diag-jp-keigo-map-warn)"/>' +
      haloText(214, 98, '謙譲語（奉る・申す）', C.warn, 10, 700, 'middle') +
      // 矢印3: 丁寧語（発信者 -> 聞き手）
      '<line x1="88" y1="88" x2="88" y2="162" stroke="' + C.curve + '" stroke-width="2.4" marker-end="url(#arr-exp2-diag-jp-keigo-map-accent)"/>' +
      haloText(96, 138, '丁寧語（侍り・候ふ）', C.curve, 10, 700, 'start') +
      // 右下まとめピル: 二方面敬語
      pillBox(182, 170, 240, 54, C.pillBorder, 8) +
      haloText(302, 190, '二方面敬語: 「謙譲語 ＋ 尊敬語」', C.text, 10.5, 700, 'middle') +
      haloText(302, 210, '例: 奉り給ふ ＝ 客体へ謙譲 ＋ 主体へ尊敬', C.sub, 9.8, 600, 'middle');

    return wrapSvg('exp2-diag-jp-keigo-map', '古文敬語の敬意の方向（尊敬・謙譲・丁寧と二方面敬語）マップ', body);
  }

  // 4. 化学：電気分解の電極反応と電子・イオン移動図
  function svgChemElectrolysis() {
    const body =
      // 電源
      pillBox(166, 14, 108, 30, C.accent, 8) +
      haloText(220, 33, '直流電源', C.text, 11, 700, 'middle') +
      haloText(178, 33, '(+)', C.bad, 11, 700, 'middle') +
      haloText(262, 33, '(−)', C.ok, 11, 700, 'middle') +
      // 導線と電子 e⁻ の流れ (陽極 -> 電源 -> 陰極)
      '<polyline points="118,86 118,29 164,29" fill="none" stroke="' + C.axis + '" stroke-width="2"/>' +
      '<polyline points="276,29 322,29 322,86" fill="none" stroke="' + C.axis + '" stroke-width="2"/>' +
      '<line x1="118" y1="62" x2="118" y2="42" stroke="' + C.warn + '" stroke-width="2" marker-end="url(#arr-exp2-diag-chem-electrolysis-warn)"/>' +
      '<line x1="322" y1="42" x2="322" y2="62" stroke="' + C.warn + '" stroke-width="2" marker-end="url(#arr-exp2-diag-chem-electrolysis-warn)"/>' +
      haloText(104, 56, 'e⁻', C.warn, 11, 700, 'end') +
      haloText(336, 56, 'e⁻', C.warn, 11, 700, 'start') +
      // 電解槽
      '<rect x="74" y="92" width="292" height="104" rx="10" fill="' + C.accent + '" fill-opacity="0.06" stroke="' + C.axis + '" stroke-width="1.6"/>' +
      '<line x1="76" y1="108" x2="364" y2="108" stroke="' + C.accent + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      // 陽極と陰極板
      '<rect x="108" y="84" width="20" height="84" rx="4" fill="' + C.bad + '" fill-opacity="0.22" stroke="' + C.bad + '" stroke-width="1.8"/>' +
      '<rect x="312" y="84" width="20" height="84" rx="4" fill="' + C.ok + '" fill-opacity="0.22" stroke="' + C.ok + '" stroke-width="1.8"/>' +
      // 電極ラベルピル
      pillBox(14, 72, 86, 46, C.bad, 7) +
      haloText(57, 91, '陽極 (+側)', C.bad, 10.5, 700, 'middle') +
      haloText(57, 108, '酸化 (e⁻放出)', C.text, 9.8, 600, 'middle') +
      pillBox(340, 72, 86, 46, C.ok, 7) +
      haloText(383, 91, '陰極 (−側)', C.ok, 10.5, 700, 'middle') +
      haloText(383, 108, '還元 (e⁻受取)', C.text, 9.8, 600, 'middle') +
      // 電解液中のイオン移動
      '<line x1="252" y1="132" x2="142" y2="132" stroke="' + C.bad + '" stroke-width="2" marker-end="url(#arr-exp2-diag-chem-electrolysis-bad)"/>' +
      haloText(198, 125, '陰イオン (Cl⁻, OH⁻) → 陽極へ', C.bad, 9.8, 700, 'middle') +
      '<line x1="188" y1="160" x2="298" y2="160" stroke="' + C.ok + '" stroke-width="2" marker-end="url(#arr-exp2-diag-chem-electrolysis-ok)"/>' +
      haloText(242, 153, '陽イオン (Cu²⁺, H⁺) → 陰極へ', C.ok, 9.8, 700, 'middle') +
      // 下段 優先則ピル
      pillBox(18, 204, 198, 32, C.bad, 7) +
      haloText(117, 224, '陽極: 電極溶解 > Cl⁻系 > H₂O(O₂)', C.text, 9.8, 700, 'middle') +
      pillBox(224, 204, 198, 32, C.ok, 7) +
      haloText(323, 224, '陰極: Ag⁺/Cu²⁺ > H⁺/H₂O(H₂)', C.text, 9.8, 700, 'middle');

    return wrapSvg('exp2-diag-chem-electrolysis', '電気分解における電子と陰イオン・陽イオンの移動図', body);
  }

  // 5. 化学：活性化エネルギー（触媒効果）と化学平衡・ルシャトリエの原理
  function svgChemEquilibrium() {
    // 反応座標曲線（触媒なし: 高い山, 触媒あり: 低い山）
    // 反応物水平: x=36..92, y=126
    // 生成物水平: x=228..276, y=166
    const noCatPath = 'M 92 126 C 122 126, 134 38, 160 38 C 186 38, 198 166, 228 166';
    const withCatPath = 'M 92 126 C 122 126, 134 78, 160 78 C 186 78, 198 166, 228 166';

    const body =
      // 軸
      '<line x1="32" y1="206" x2="286" y2="206" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-exp2-diag-chem-equilibrium-axis)"/>' +
      '<line x1="32" y1="206" x2="32" y2="20" stroke="' + C.axis + '" stroke-width="1.5" marker-end="url(#arr-exp2-diag-chem-equilibrium-axis)"/>' +
      haloText(280, 222, '反応の進行', C.axis, 10, 600, 'end') +
      haloText(40, 26, 'エネルギー', C.axis, 10, 600, 'start') +
      // 反応物・生成物基準線
      '<line x1="36" y1="126" x2="254" y2="126" stroke="' + C.grid + '" stroke-width="1.1" stroke-dasharray="3 3"/>' +
      '<line x1="216" y1="166" x2="274" y2="166" stroke="' + C.grid + '" stroke-width="1.1" stroke-dasharray="3 3"/>' +
      '<line x1="36" y1="126" x2="92" y2="126" stroke="' + C.text + '" stroke-width="2.6"/>' +
      '<line x1="228" y1="166" x2="274" y2="166" stroke="' + C.text + '" stroke-width="2.6"/>' +
      haloText(64, 118, '反応物', C.text, 10.5, 700, 'middle') +
      haloText(252, 182, '生成物', C.text, 10.5, 700, 'middle') +
      // 活性化エネルギー曲線
      '<path d="' + noCatPath + '" fill="none" stroke="' + C.bad + '" stroke-width="2.2" stroke-dasharray="5 3"/>' +
      '<path d="' + withCatPath + '" fill="none" stroke="' + C.ok + '" stroke-width="2.6"/>' +
      // Ea 矢印
      '<line x1="160" y1="125" x2="160" y2="41" stroke="' + C.bad + '" stroke-width="1.5" marker-end="url(#arr-exp2-diag-chem-equilibrium-bad)"/>' +
      '<line x1="176" y1="125" x2="176" y2="81" stroke="' + C.ok + '" stroke-width="1.5" marker-end="url(#arr-exp2-diag-chem-equilibrium-ok)"/>' +
      haloText(152, 32, '触媒なし Ea', C.bad, 10, 700, 'middle') +
      haloText(198, 76, "触媒あり Ea'", C.ok, 10, 700, 'start') +
      // ΔH 矢印
      '<line x1="248" y1="128" x2="248" y2="163" stroke="' + C.accent + '" stroke-width="1.8" marker-end="url(#arr-exp2-diag-chem-equilibrium-accent)"/>' +
      haloText(268, 149, 'ΔH < 0', C.accent, 10, 700, 'middle') +
      // 右側 ルシャトリエまとめピル
      pillBox(294, 24, 136, 196, C.pillBorder, 10) +
      haloText(362, 46, 'ルシャトリエの原理', C.text, 11, 700, 'middle') +
      '<line x1="304" y1="55" x2="420" y2="55" stroke="' + C.grid + '" stroke-width="1"/>' +
      haloText(304, 76, '温度 ↑ → 吸熱方向', C.bad, 10, 700, 'start') +
      haloText(304, 96, '温度 ↓ → 発熱方向', C.accent, 10, 700, 'start') +
      haloText(304, 120, '圧力 ↑ → 気体分子数', C.ok, 10, 700, 'start') +
      haloText(316, 136, '減少する方向', C.ok, 10, 700, 'start') +
      '<line x1="304" y1="148" x2="420" y2="148" stroke="' + C.grid + '" stroke-width="1"/>' +
      haloText(362, 169, '触媒を加えても', C.warn, 10, 700, 'middle') +
      haloText(362, 187, '平衡は移動しない', C.text, 10, 700, 'middle') +
      haloText(362, 206, '（正・逆の速度が同倍）', C.sub, 9.5, 600, 'middle');

    return wrapSvg('exp2-diag-chem-equilibrium', '活性化エネルギーと化学平衡・ルシャトリエの原理の図解', body);
  }

  const EXTRA_DIAGRAMS = {
    'exp2-diag-math-linear-prog': {
      title: '線形計画法の実行可能領域と最大・最小',
      caption: '連立不等式が表す領域の頂点を描き、目的直線 y = −½x + k/2 の傾きを境界と比較して最大・最小の頂点を特定する。',
      render: svgMathLinearProg
    },
    'exp2-diag-eng-tense-timeline': {
      title: '英語の時制と完了形タイムライン',
      caption: '完了形は「過去・現在・未来」のいずれかの基準時点へ至る幅で理解し、時・条件の副詞節や過去副詞との共起制約に注意する。',
      render: svgEngTenseTimeline
    },
    'exp2-diag-jp-keigo-map': {
      title: '古文敬語の敬意の方向マップ',
      caption: '発信者（地の文は作者・会話文は話し手）を起点に、尊敬＝主体・謙譲＝客体・丁寧＝聞き手の矢印で主語と対象を確定する。',
      render: svgJpKeigoMap
    },
    'exp2-diag-chem-electrolysis': {
      title: '電気分解の電子・イオン移動と優先則',
      caption: '電源 (+) 側の陽極で酸化（e⁻ 放出）、(−) 側の陰極で還元（e⁻ 受取）が起こり、電極とイオンの優先順位で反応が決まる。',
      render: svgChemElectrolysis
    },
    'exp2-diag-chem-equilibrium': {
      title: '活性化エネルギーとルシャトリエの原理',
      caption: '触媒は活性化エネルギー Ea を下げて反応を速めるが ΔH や平衡位置は変えない。温度・圧力変化は緩和する向きへ平衡が移動する。',
      render: svgChemEquilibrium
    }
  };

  function hasDiagram(diagramId) {
    return Boolean(diagramId && Object.prototype.hasOwnProperty.call(EXTRA_DIAGRAMS, diagramId));
  }

  function getDiagramMeta(diagramId) {
    if (!hasDiagram(diagramId)) return null;
    const entry = EXTRA_DIAGRAMS[diagramId];
    return {
      id: diagramId,
      title: entry.title,
      caption: entry.caption,
      svg: entry.render()
    };
  }

  function getDiagramSvg(diagramId) {
    if (!hasDiagram(diagramId)) return '';
    return EXTRA_DIAGRAMS[diagramId].render();
  }

  function listDiagramIds() {
    return Object.keys(EXTRA_DIAGRAMS);
  }

  function registerInto(target) {
    if (!target || typeof target.register !== 'function') return false;
    const ids = listDiagramIds();
    if (ids.length === 0) return false;
    if (target.register.length === 1) {
      target.register(EXTRA_DIAGRAMS);
      if (typeof target.hasDiagram !== 'function' || target.hasDiagram(ids[0])) {
        return true;
      }
    }
    for (let i = 0; i < ids.length; i++) {
      const id = ids[i];
      target.register(id, EXTRA_DIAGRAMS[id]);
    }
    return true;
  }

  return {
    DIAGRAMS: EXTRA_DIAGRAMS,
    hasDiagram: hasDiagram,
    getDiagramMeta: getDiagramMeta,
    getDiagramSvg: getDiagramSvg,
    listDiagramIds: listDiagramIds,
    registerInto: registerInto
  };
});
