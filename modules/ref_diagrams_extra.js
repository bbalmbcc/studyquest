/**
 * Extra Reference Diagrams Module - 既存4教科拡充用 レスポンシブ SVG 図解生成
 * Light（Ocean Glass）・Dark（Abyss）両テーマの --diag-* CSS 変数に追従し、
 * 全テキスト 12px 以上・.svg-halo・.svg-label-pill により文字被りのない高コントラスト図解を提供する。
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

  const FONT_FAMILY = "var(--font-main, 'Noto Sans JP', 'Hiragino Sans', 'Meiryo', sans-serif)";

  // Light / Dark 両テーマで WCAG AA 以上を維持する CSS 変数（--diag-* を優先し既存変数へフォールバック）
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
    const vb = viewBox || '0 0 560 310';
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
    const fs = Math.max(12, size || 12);
    const fw = weight || 700;
    const ta = anchor || 'middle';
    return (
      '<text class="svg-halo" x="' + x + '" y="' + y + '" fill="' + color + '" font-size="' + fs + '" ' +
      'font-weight="' + fw + '" text-anchor="' + ta + '" stroke="' + C.halo + '" stroke-width="4.5" ' +
      'stroke-linejoin="round" paint-order="stroke fill" style="font-variant-numeric:tabular-nums">' +
      escapeXml(text) +
      '</text>'
    );
  }

  function pillBox(x, y, w, h, borderColor, rx) {
    return (
      '<rect class="svg-label-pill" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" ' +
      'rx="' + (rx || 8) + '" fill="' + C.pillBg + '" stroke="' + (borderColor || C.pillBorder) + '" stroke-width="1.35"/>'
    );
  }

  // 1. 数学Ⅱ：線形計画法の実行可能領域と目的関数 k の最大化
  function svgMathLinearProg() {
    // 座標系: O(84, 248), 1単位 = 38px (x: 0..5 -> 84..274, y: 0..5 -> 248..58)
    const ox = 84;
    const oy = 248;
    const s = 38;
    const px = (x) => (ox + x * s).toFixed(1);
    const py = (y) => (oy - y * s).toFixed(1);

    const polyPts = [
      px(0) + ',' + py(0),
      px(3) + ',' + py(0),
      px(2) + ',' + py(2),
      px(0) + ',' + py(4)
    ].join(' ');

    const body =
      // 方眼補助線
      '<g stroke="' + C.grid + '" stroke-width="0.9" stroke-dasharray="2 3">' +
        '<line x1="' + px(1) + '" y1="48" x2="' + px(1) + '" y2="' + oy + '"/>' +
        '<line x1="' + px(2) + '" y1="48" x2="' + px(2) + '" y2="' + oy + '"/>' +
        '<line x1="' + px(3) + '" y1="48" x2="' + px(3) + '" y2="' + oy + '"/>' +
        '<line x1="' + px(4) + '" y1="48" x2="' + px(4) + '" y2="' + oy + '"/>' +
        '<line x1="' + ox + '" y1="' + py(1) + '" x2="278" y2="' + py(1) + '"/>' +
        '<line x1="' + ox + '" y1="' + py(2) + '" x2="278" y2="' + py(2) + '"/>' +
        '<line x1="' + ox + '" y1="' + py(3) + '" x2="278" y2="' + py(3) + '"/>' +
        '<line x1="' + ox + '" y1="' + py(4) + '" x2="278" y2="' + py(4) + '"/>' +
      '</g>' +
      // 実行可能領域
      '<polygon points="' + polyPts + '" fill="' + C.accent + '" fill-opacity="0.16" stroke="' + C.accent + '" stroke-width="2.2"/>' +
      // 座標軸
      '<line x1="48" y1="' + oy + '" x2="294" y2="' + oy + '" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-exp2-diag-math-linear-prog-axis)"/>' +
      '<line x1="' + ox + '" y1="270" x2="' + ox + '" y2="30" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-exp2-diag-math-linear-prog-axis)"/>' +
      haloText(302, oy + 4, 'x', C.axis, 13, 700, 'start') +
      haloText(ox, 20, 'y', C.axis, 13, 700, 'middle') +
      haloText(ox - 14, oy + 18, 'O', C.sub, 12, 700, 'middle') +
      // 境界直線 1: x + y = 4
      '<line x1="' + px(-0.3) + '" y1="' + py(4.3) + '" x2="' + px(4.25) + '" y2="' + py(-0.25) + '" stroke="' + C.curve + '" stroke-width="2.2"/>' +
      // 境界直線 2: 2x + y = 6
      '<line x1="' + px(0.5) + '" y1="' + py(5) + '" x2="' + px(3.2) + '" y2="' + py(-0.4) + '" stroke="' + C.warn + '" stroke-width="2.2"/>' +
      // 目的直線 x + 2y = k
      '<line x1="' + px(0) + '" y1="' + py(3) + '" x2="' + px(4.1) + '" y2="' + py(0.95) + '" stroke="' + C.ok + '" stroke-width="1.7" stroke-dasharray="5 3"/>' +
      '<line x1="' + px(-0.4) + '" y1="' + py(4.2) + '" x2="' + px(3.6) + '" y2="' + py(2.2) + '" stroke="' + C.ok + '" stroke-width="2.6"/>' +
      // 切片移動矢印
      '<line x1="60" y1="' + py(3) + '" x2="60" y2="' + py(3.92) + '" stroke="' + C.ok + '" stroke-width="2" marker-end="url(#arr-exp2-diag-math-linear-prog-ok)"/>' +
      haloText(36, py(3.42), 'k/2↑', C.ok, 12, 700, 'middle') +
      // 頂点ドット
      '<circle cx="' + px(0) + '" cy="' + py(0) + '" r="4" fill="' + C.axis + '"/>' +
      '<circle cx="' + px(3) + '" cy="' + py(0) + '" r="4.2" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + px(2) + '" cy="' + py(2) + '" r="4.8" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + px(0) + '" cy="' + py(4) + '" r="5.5" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      // 座標・直線ラベル（被り回避）
      haloText(px(3), oy + 20, '(3,0)', C.text, 12, 700, 'middle') +
      haloText(px(4), oy + 20, '4', C.sub, 12, 700, 'middle') +
      haloText(px(2) - 10, py(2) + 20, '(2,2)', C.accent, 12, 700, 'end') +
      haloText(px(0) + 12, py(4) - 12, '最大(0,4)', C.ok, 12, 700, 'start') +
      haloText(px(1.25), py(4.62), '2x+y=6', C.warn, 12, 700, 'start') +
      haloText(px(3.35), py(0.55), 'x+y=4', C.curve, 12, 700, 'start') +
      haloText(px(2.9), py(2.8), 'x+2y=k', C.ok, 12, 700, 'start') +
      // 右側解説カード（全文字 12px〜13.5px）
      pillBox(326, 22, 218, 258, C.pillBorder, 11) +
      haloText(435, 50, '線形計画法 3ステップ', C.text, 13.5, 700, 'middle') +
      '<line x1="340" y1="62" x2="530" y2="62" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      haloText(340, 88, '1. 領域と交点を図示', C.text, 12, 700, 'start') +
      haloText(340, 118, '2. 目的式 x+2y=k を', C.ok, 12, 700, 'start') +
      haloText(354, 140, 'y = −½x + k/2 と変形', C.ok, 12, 700, 'start') +
      haloText(340, 170, '3. 傾き −½ を境界と比較', C.accent, 12, 700, 'start') +
      haloText(354, 192, '|−½|<|−1|<|−2| より', C.sub, 12, 600, 'start') +
      haloText(354, 214, '最大切片は (0, 4)', C.ok, 12, 700, 'start') +
      '<line x1="340" y1="226" x2="530" y2="226" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      haloText(435, 249, '最大 k=8 / 最小 k=0', C.ok, 12.5, 700, 'middle') +
      haloText(435, 269, '（最小は原点 (0,0)）', C.sub, 12, 600, 'middle');

    return wrapSvg('exp2-diag-math-linear-prog', '線形計画法の実行可能領域と目的直線 x+2y=k の最大・最小図解', body, '0 0 562 302');
  }

  // 2. 英語：時制12形タイムライン（過去完了・現在完了・未来完了と副詞節の制約）
  function svgEngTenseTimeline() {
    const axisY = 152;
    const xPastPerf = 82;
    const xPast = 192;
    const xNow = 326;
    const xFuture = 460;

    const body =
      // ヘッダピル
      pillBox(18, 16, 526, 36, C.pillBorder, 9) +
      haloText(281, 39, '完了形は「基準時点までのつながり」を表す（矢印の幅で捉える）', C.text, 12.5, 700, 'middle') +
      // 過去完了バンド
      '<rect x="44" y="82" width="' + (xPast - 44) + '" height="20" rx="10" fill="' + C.warn + '" fill-opacity="0.16" stroke="' + C.warn + '" stroke-width="1.3"/>' +
      '<line x1="54" y1="92" x2="' + (xPast - 8) + '" y2="92" stroke="' + C.warn + '" stroke-width="2" marker-end="url(#arr-exp2-diag-eng-tense-timeline-warn)"/>' +
      haloText(118, 74, '過去完了: had + p.p.', C.warn, 12, 700, 'middle') +
      // 現在完了バンド
      '<rect x="' + xPast + '" y="110" width="' + (xNow - xPast) + '" height="20" rx="10" fill="' + C.ok + '" fill-opacity="0.16" stroke="' + C.ok + '" stroke-width="1.3"/>' +
      '<line x1="' + (xPast + 10) + '" y1="120" x2="' + (xNow - 8) + '" y2="120" stroke="' + C.ok + '" stroke-width="2.2" marker-end="url(#arr-exp2-diag-eng-tense-timeline-ok)"/>' +
      haloText((xPast + xNow) / 2, 102, 'have/has + p.p.', C.ok, 12, 700, 'middle') +
      // 未来完了バンド
      '<rect x="' + xNow + '" y="82" width="' + (xFuture - xNow) + '" height="20" rx="10" fill="' + C.accent + '" fill-opacity="0.16" stroke="' + C.accent + '" stroke-width="1.3"/>' +
      '<line x1="' + (xNow + 10) + '" y1="92" x2="' + (xFuture - 8) + '" y2="92" stroke="' + C.accent + '" stroke-width="2" marker-end="url(#arr-exp2-diag-eng-tense-timeline-accent)"/>' +
      haloText((xNow + xFuture) / 2, 74, 'will have + p.p.', C.accent, 12, 700, 'middle') +
      // 時間軸本体
      '<line x1="26" y1="' + axisY + '" x2="532" y2="' + axisY + '" stroke="' + C.axis + '" stroke-width="2.2" marker-end="url(#arr-exp2-diag-eng-tense-timeline-axis)"/>' +
      // 4基準点
      '<circle cx="' + xPastPerf + '" cy="' + axisY + '" r="5" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="' + xPast + '" cy="' + axisY + '" r="5.5" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      '<circle cx="' + xNow + '" cy="' + axisY + '" r="6.5" fill="' + C.ok + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + xFuture + '" cy="' + axisY + '" r="5.5" fill="' + C.accent + '" stroke="' + C.halo + '" stroke-width="1.5"/>' +
      haloText(xPastPerf, axisY + 24, '大過去', C.sub, 12, 700, 'middle') +
      haloText(xPast, axisY + 24, '過去 (V-ed)', C.text, 12, 700, 'middle') +
      haloText(xNow, axisY + 24, '現在 (V / V-s)', C.ok, 12, 700, 'middle') +
      haloText(xFuture, axisY + 24, '未来 (will V)', C.accent, 12, 700, 'middle') +
      // 下段 2つの入試鉄則カード
      pillBox(18, 198, 256, 88, C.bad, 9) +
      haloText(146, 222, '現在完了と共起不可', C.bad, 12.5, 700, 'middle') +
      haloText(146, 246, 'yesterday / 3 days ago / when', C.text, 12, 600, 'middle') +
      haloText(146, 270, '過去の1点なら過去形を使う', C.sub, 12, 600, 'middle') +
      pillBox(288, 198, 256, 88, C.accent, 9) +
      haloText(416, 222, '時・条件の副詞節 (if / when)', C.accent, 12.5, 700, 'middle') +
      haloText(416, 246, '未来も現在形 / 現在完了', C.text, 12, 600, 'middle') +
      haloText(416, 270, '名詞節 (if=〜か) は will 可', C.sub, 12, 600, 'middle');

    return wrapSvg('exp2-diag-eng-tense-timeline', '英語の時制と完了形のタイムライン図', body, '0 0 562 304');
  }

  // 3. 国語（古文）：敬意の方向マップ（地の文 vs 会話文・二方面敬語）
  function svgJpKeigoMap() {
    const body =
      // 発信者ボックス（左上）
      pillBox(18, 22, 168, 82, C.accent, 10) +
      haloText(102, 46, '敬意の発信者', C.accent, 13, 700, 'middle') +
      haloText(102, 69, '地の文: 作者', C.text, 12, 600, 'middle') +
      haloText(102, 91, '会話文: 話し手', C.text, 12, 600, 'middle') +
      // 動作の主体ボックス（右上）
      pillBox(362, 22, 182, 72, C.ok, 10) +
      haloText(453, 50, '動作の主体（主語）', C.ok, 13, 700, 'middle') +
      haloText(453, 75, '例: 帝・中宮・光源氏', C.sub, 12, 600, 'middle') +
      // 動作の客体ボックス（右下）
      pillBox(362, 122, 182, 72, C.warn, 10) +
      haloText(453, 150, '動作の客体（対象）', C.warn, 13, 700, 'middle') +
      haloText(453, 175, '〜に・〜を（受け手）', C.sub, 12, 600, 'middle') +
      // 聞き手ボックス（左下）
      pillBox(18, 210, 168, 72, C.curve, 10) +
      haloText(102, 238, '聞き手（読み手）', C.curve, 13, 700, 'middle') +
      haloText(102, 263, '会話・手紙の相手', C.sub, 12, 600, 'middle') +
      // 矢印1: 尊敬語
      '<line x1="188" y1="54" x2="354" y2="54" stroke="' + C.ok + '" stroke-width="2.6" marker-end="url(#arr-exp2-diag-jp-keigo-map-ok)"/>' +
      haloText(272, 42, '尊敬語（給ふ・おはす）', C.ok, 12, 700, 'middle') +
      // 矢印2: 謙譲語
      '<path d="M 188 86 L 354 152" fill="none" stroke="' + C.warn + '" stroke-width="2.6" marker-end="url(#arr-exp2-diag-jp-keigo-map-warn)"/>' +
      haloText(272, 114, '謙譲語（奉る・申す）', C.warn, 12, 700, 'middle') +
      // 矢印3: 丁寧語
      '<line x1="102" y1="106" x2="102" y2="202" stroke="' + C.curve + '" stroke-width="2.6" marker-end="url(#arr-exp2-diag-jp-keigo-map-accent)"/>' +
      haloText(114, 162, '丁寧語（侍り・候ふ）', C.curve, 12, 700, 'start') +
      // 右下まとめピル: 二方面敬語
      pillBox(212, 210, 332, 72, C.pillBorder, 10) +
      haloText(378, 238, '二方面敬語:「謙譲語 ＋ 尊敬語」', C.text, 12.5, 700, 'middle') +
      haloText(378, 263, '例: 奉り給ふ ＝ 客体へ謙譲 ＋ 主体へ尊敬', C.sub, 12, 600, 'middle');

    return wrapSvg('exp2-diag-jp-keigo-map', '古文敬語の敬意の方向（尊敬・謙譲・丁寧と二方面敬語）マップ', body, '0 0 562 302');
  }

  // 4. 化学：電気分解の電極反応と電子・イオン移動図
  function svgChemElectrolysis() {
    const body =
      // 電源
      pillBox(212, 16, 156, 36, C.accent, 9) +
      haloText(290, 39, '直流電源', C.text, 12.5, 700, 'middle') +
      haloText(232, 39, '(+)', C.bad, 12.5, 700, 'middle') +
      haloText(348, 39, '(−)', C.ok, 12.5, 700, 'middle') +
      // 導線と電子 e⁻
      '<polyline points="174,104 174,34 210,34" fill="none" stroke="' + C.axis + '" stroke-width="2.2"/>' +
      '<polyline points="370,34 406,34 406,104" fill="none" stroke="' + C.axis + '" stroke-width="2.2"/>' +
      '<line x1="174" y1="76" x2="174" y2="52" stroke="' + C.warn + '" stroke-width="2.2" marker-end="url(#arr-exp2-diag-chem-electrolysis-warn)"/>' +
      '<line x1="406" y1="52" x2="406" y2="76" stroke="' + C.warn + '" stroke-width="2.2" marker-end="url(#arr-exp2-diag-chem-electrolysis-warn)"/>' +
      haloText(158, 70, 'e⁻', C.warn, 12.5, 700, 'end') +
      haloText(422, 70, 'e⁻', C.warn, 12.5, 700, 'start') +
      // 電解槽
      '<rect x="136" y="106" width="308" height="126" rx="10" fill="' + C.accent + '" fill-opacity="0.06" stroke="' + C.axis + '" stroke-width="1.8"/>' +
      '<line x1="138" y1="126" x2="442" y2="126" stroke="' + C.accent + '" stroke-width="1.2" stroke-dasharray="4 3"/>' +
      // 電極板
      '<rect x="164" y="96" width="22" height="104" rx="4" fill="' + C.bad + '" fill-opacity="0.22" stroke="' + C.bad + '" stroke-width="2"/>' +
      '<rect x="394" y="96" width="22" height="104" rx="4" fill="' + C.ok + '" fill-opacity="0.22" stroke="' + C.ok + '" stroke-width="2"/>' +
      // 左右電極ラベルピル
      pillBox(18, 92, 110, 62, C.bad, 8) +
      haloText(73, 117, '陽極 (+側)', C.bad, 12, 700, 'middle') +
      haloText(73, 141, '酸化 (e⁻放出)', C.text, 12, 600, 'middle') +
      pillBox(452, 92, 110, 62, C.ok, 8) +
      haloText(507, 117, '陰極 (−側)', C.ok, 12, 700, 'middle') +
      haloText(507, 141, '還元 (e⁻受取)', C.text, 12, 600, 'middle') +
      // 電解液中のイオン移動
      '<line x1="358" y1="162" x2="198" y2="162" stroke="' + C.bad + '" stroke-width="2.2" marker-end="url(#arr-exp2-diag-chem-electrolysis-bad)"/>' +
      haloText(286, 152, '陰イオン (Cl⁻, OH⁻) → 陽極', C.bad, 12, 700, 'middle') +
      '<line x1="222" y1="204" x2="382" y2="204" stroke="' + C.ok + '" stroke-width="2.2" marker-end="url(#arr-exp2-diag-chem-electrolysis-ok)"/>' +
      haloText(294, 194, '陽イオン (Cu²⁺, H⁺) → 陰極', C.ok, 12, 700, 'middle') +
      // 下段 優先則ピル
      pillBox(18, 246, 266, 42, C.bad, 8) +
      haloText(151, 272, '陽極: 溶解 > Cl⁻系 > H₂O(O₂)', C.text, 12, 700, 'middle') +
      pillBox(296, 246, 266, 42, C.ok, 8) +
      haloText(429, 272, '陰極: Ag⁺/Cu²⁺ > H⁺/H₂O(H₂)', C.text, 12, 700, 'middle');

    return wrapSvg('exp2-diag-chem-electrolysis', '電気分解における電子と陰イオン・陽イオンの移動図', body, '0 0 580 306');
  }

  // 5. 化学：活性化エネルギー（触媒効果）と化学平衡・ルシャトリエの原理
  function svgChemEquilibrium() {
    const noCatPath = 'M 106 164 C 142 164, 156 54, 190 54 C 224 54, 240 212, 278 212';
    const withCatPath = 'M 106 164 C 142 164, 156 106, 190 106 C 224 106, 240 212, 278 212';

    const body =
      // 軸
      '<line x1="34" y1="256" x2="346" y2="256" stroke="' + C.axis + '" stroke-width="1.7" marker-end="url(#arr-exp2-diag-chem-equilibrium-axis)"/>' +
      '<line x1="34" y1="256" x2="34" y2="28" stroke="' + C.axis + '" stroke-width="1.7" marker-end="url(#arr-exp2-diag-chem-equilibrium-axis)"/>' +
      haloText(340, 278, '反応の進行', C.axis, 12, 700, 'end') +
      haloText(44, 34, 'エネルギー', C.axis, 12, 700, 'start') +
      // 反応物・生成物基準線
      '<line x1="40" y1="164" x2="318" y2="164" stroke="' + C.grid + '" stroke-width="1.2" stroke-dasharray="3 3"/>' +
      '<line x1="256" y1="212" x2="334" y2="212" stroke="' + C.grid + '" stroke-width="1.2" stroke-dasharray="3 3"/>' +
      '<line x1="40" y1="164" x2="106" y2="164" stroke="' + C.text + '" stroke-width="3"/>' +
      '<line x1="278" y1="212" x2="334" y2="212" stroke="' + C.text + '" stroke-width="3"/>' +
      haloText(73, 152, '反応物', C.text, 12.5, 700, 'middle') +
      haloText(306, 232, '生成物', C.text, 12.5, 700, 'middle') +
      // 活性化エネルギー曲線
      '<path d="' + noCatPath + '" fill="none" stroke="' + C.bad + '" stroke-width="2.5" stroke-dasharray="5 3"/>' +
      '<path d="' + withCatPath + '" fill="none" stroke="' + C.ok + '" stroke-width="2.9"/>' +
      // Ea 矢印
      '<line x1="190" y1="163" x2="190" y2="58" stroke="' + C.bad + '" stroke-width="1.7" marker-end="url(#arr-exp2-diag-chem-equilibrium-bad)"/>' +
      '<line x1="210" y1="163" x2="210" y2="110" stroke="' + C.ok + '" stroke-width="1.7" marker-end="url(#arr-exp2-diag-chem-equilibrium-ok)"/>' +
      haloText(190, 34, '触媒なし Ea', C.bad, 12, 700, 'middle') +
      haloText(224, 102, "触媒あり Ea'", C.ok, 12, 700, 'start') +
      // ΔH 矢印
      '<line x1="298" y1="166" x2="298" y2="208" stroke="' + C.accent + '" stroke-width="2" marker-end="url(#arr-exp2-diag-chem-equilibrium-accent)"/>' +
      haloText(308, 192, 'ΔH<0', C.accent, 12, 700, 'start') +
      // 右側 ルシャトリエまとめカード
      pillBox(364, 24, 194, 256, C.pillBorder, 11) +
      haloText(461, 52, 'ルシャトリエの原理', C.text, 13, 700, 'middle') +
      '<line x1="378" y1="64" x2="544" y2="64" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      haloText(378, 92, '温度 ↑ → 吸熱方向', C.bad, 12, 700, 'start') +
      haloText(378, 118, '温度 ↓ → 発熱方向', C.accent, 12, 700, 'start') +
      haloText(378, 148, '圧力 ↑ → 気体分子数が', C.ok, 12, 700, 'start') +
      haloText(390, 170, '減少する方向', C.ok, 12, 700, 'start') +
      '<line x1="378" y1="186" x2="544" y2="186" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      haloText(461, 212, '触媒を加えても', C.warn, 12, 700, 'middle') +
      haloText(461, 236, '平衡は移動しない', C.text, 12, 700, 'middle') +
      haloText(461, 260, '（正・逆の速度が同倍）', C.sub, 12, 600, 'middle');

    return wrapSvg('exp2-diag-chem-equilibrium', '活性化エネルギーと化学平衡・ルシャトリエの原理の図解', body, '0 0 576 304');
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
