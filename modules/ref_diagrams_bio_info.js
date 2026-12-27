/**
 * Reference Diagrams Bio & Info Module
 * 生物基礎・情報Ⅰまとめタブ用 レスポンシブ・高コントラスト SVG 図解生成
 * 全テキスト 12px 以上・Light（Ocean Glass）・Dark（Abyss）両テーマの --diag-* CSS 変数に追従する。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    var api = factory();
    root.RefDiagramsBioInfo = api;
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

  // Light / Dark 両テーマ対応トークン（--diag-* を優先し未定義時は style.css 既存変数へフォールバック）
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

  var FONT_FAMILY = "var(--font-main, 'Noto Sans JP', 'Hiragino Sans', 'Meiryo', sans-serif)";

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
        '<marker id="arr-' + id + '-curve" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + D.curve + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-ok" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + D.ok + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-warn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + D.warn + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-bad" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + D.bad + '"/>' +
        '</marker>' +
        '<marker id="arr-' + id + '-axis" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">' +
          '<path d="M 1 2 L 8.5 5 L 1 8 z" fill="' + D.axis + '"/>' +
        '</marker>' +
      '</defs>'
    );
  }

  function wrapSvg(id, ariaLabel, body, vb) {
    var viewBox = vb || '0 0 580 316';
    return (
      '<svg class="ref-diagram-svg" viewBox="' + viewBox + '" width="100%" preserveAspectRatio="xMidYMid meet" ' +
      'style="font-family:' + FONT_FAMILY + ';" role="img" aria-label="' + escapeXml(ariaLabel) + '" xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  function pillBox(x, y, w, h, label, strokeColor, textColor, fontSize) {
    var fs = Math.max(12, fontSize || 12);
    var cx = (x + w / 2).toFixed(1);
    var cy = (y + h / 2 + fs * 0.35).toFixed(1);
    return (
      '<g>' +
        '<rect class="svg-label-pill" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="7" ' +
        'fill="' + D.pillBg + '" stroke="' + (strokeColor || D.pillBorder) + '" stroke-width="1.35"/>' +
        '<text x="' + cx + '" y="' + cy + '" fill="' + (textColor || D.text) + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' +
        escapeXml(label) + '</text>' +
      '</g>'
    );
  }

  function haloText(x, y, label, fillColor, fontSize, anchor, weight) {
    var fs = Math.max(12, fontSize || 12);
    return (
      '<text class="svg-halo" x="' + x + '" y="' + y + '" fill="' + (fillColor || D.text) + '" ' +
      'stroke="' + D.halo + '" stroke-width="4.5" stroke-linejoin="round" paint-order="stroke fill" ' +
      'font-size="' + fs + '" font-weight="' + (weight || 700) + '" text-anchor="' + (anchor || 'middle') + '">' +
      escapeXml(label) + '</text>'
    );
  }

  // 1. 生物基礎: ATP とエネルギー代謝（光合成・呼吸・ATPサイクル）
  function svgBioAtpMetabolism() {
    var id = 'bio-atp-metabolism';
    var body =
      // 左: 同化（光合成）
      '<rect x="18" y="20" width="160" height="240" rx="11" fill="' + D.ok + '" fill-opacity="0.09" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      pillBox(30, 30, 136, 28, '同化（光合成）', D.ok, D.ok, 12.5) +
      '<text x="98" y="82" fill="' + D.warn + '" font-size="12" font-weight="700" text-anchor="middle">光エネルギー吸収</text>' +
      '<text x="98" y="108" fill="' + D.text + '" font-size="13.5" font-weight="700" text-anchor="middle">CO₂ + H₂O</text>' +
      '<line x1="98" y1="118" x2="98" y2="142" stroke="' + D.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +
      pillBox(46, 148, 104, 28, '葉緑体', D.pillBorder, D.text, 12) +
      '<line x1="98" y1="180" x2="98" y2="202" stroke="' + D.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<text x="98" y="224" fill="' + D.ok + '" font-size="13.5" font-weight="700" text-anchor="middle">有機物 + O₂</text>' +
      '<text x="98" y="246" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">エネルギーを蓄える</text>' +

      // 中央: ATP ⇄ ADP + Pᵢ サイクル
      '<rect x="210" y="26" width="160" height="58" rx="9" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.9"/>' +
      '<text x="290" y="50" fill="' + D.warn + '" font-size="15" font-weight="800" text-anchor="middle">ATP</text>' +
      '<text x="290" y="72" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">高エネルギーリン酸結合</text>' +

      '<rect x="210" y="198" width="160" height="58" rx="9" fill="' + D.pillBg + '" stroke="' + D.axis + '" stroke-width="1.7"/>' +
      '<text x="290" y="222" fill="' + D.text + '" font-size="13.5" font-weight="700" text-anchor="middle">ADP + Pᵢ</text>' +
      '<text x="290" y="244" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">リン酸1分子が遊離</text>' +

      // 左側サイクル矢印（放出）
      '<path d="M 244 86 C 224 126, 224 156, 244 194" fill="none" stroke="' + D.warn + '" stroke-width="2.4" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(234, 134, '放出', D.warn, 12, 'middle', 700) +
      haloText(234, 154, '生命活動', D.sub, 12, 'middle', 600) +

      // 右側サイクル矢印（合成）
      '<path d="M 336 196 C 356 156, 356 126, 336 88" fill="none" stroke="' + D.curve + '" stroke-width="2.4" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(346, 134, '合成', D.curve, 12, 'middle', 700) +
      haloText(346, 154, '結合形成', D.sub, 12, 'middle', 600) +

      // 右: 異化（呼吸）
      '<rect x="402" y="20" width="160" height="240" rx="11" fill="' + D.curve + '" fill-opacity="0.09" stroke="' + D.curve + '" stroke-width="1.6"/>' +
      pillBox(414, 30, 136, 28, '異化（呼吸）', D.curve, D.curve, 12.5) +
      '<text x="482" y="82" fill="' + D.text + '" font-size="13.5" font-weight="700" text-anchor="middle">有機物 + O₂</text>' +
      '<line x1="482" y1="92" x2="482" y2="116" stroke="' + D.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      pillBox(416, 122, 132, 28, 'ミトコンドリア', D.pillBorder, D.text, 12) +
      '<line x1="482" y1="154" x2="482" y2="178" stroke="' + D.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<text x="482" y="200" fill="' + D.sub + '" font-size="13.5" font-weight="700" text-anchor="middle">CO₂ + H₂O</text>' +
      '<text x="482" y="224" fill="' + D.curve + '" font-size="12" font-weight="700" text-anchor="middle">エネルギー放出</text>' +
      '<text x="482" y="246" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">ATP を再合成</text>' +

      // 接続矢印
      '<line x1="400" y1="176" x2="348" y2="176" stroke="' + D.curve + '" stroke-width="1.8" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<line x1="232" y1="176" x2="180" y2="176" stroke="' + D.warn + '" stroke-width="1.8" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-warn)"/>' +

      // 下部まとめバー
      pillBox(18, 272, 544, 30, 'ATP はエネルギーの通貨：異化で合成し、運動・物質輸送・同化へ供給', D.pillBorder, D.text, 12);

    return wrapSvg(id, 'ATPとエネルギー代謝（同化・光合成と異化・呼吸）の循環図', body, '0 0 580 318');
  }

  // 2. 生物基礎: セントラルドグマ（複製・転写・翻訳）
  function svgBioCentralDogma() {
    var id = 'bio-central-dogma';
    var body =
      // 核と細胞質の区画
      '<rect x="18" y="18" width="322" height="222" rx="11" fill="' + D.curve + '" fill-opacity="0.07" stroke="' + D.axis + '" stroke-width="1.5" stroke-dasharray="5 3"/>' +
      pillBox(30, 28, 72, 26, '核 内', D.pillBorder, D.sub, 12) +
      '<rect x="360" y="18" width="202" height="222" rx="11" fill="' + D.warn + '" fill-opacity="0.07" stroke="' + D.grid + '" stroke-width="1.5"/>' +
      pillBox(372, 28, 86, 26, '細胞質', D.pillBorder, D.sub, 12) +

      // DNA 複製ループ
      '<path d="M 62 110 C 62 66, 130 66, 130 108" fill="none" stroke="' + D.curve + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(96, 66, '複製（S期）', D.curve, 12, 'middle', 700) +

      // DNA ボックス
      '<rect x="30" y="112" width="138" height="86" rx="9" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.9"/>' +
      '<text x="99" y="138" fill="' + D.curve + '" font-size="13.5" font-weight="800" text-anchor="middle">DNA（2本鎖）</text>' +
      '<text x="99" y="162" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">A-T / G-C 塩基対</text>' +
      '<text x="99" y="184" fill="' + D.sub + '" font-size="12" text-anchor="middle">デオキシリボース</text>' +

      // 転写矢印
      '<line x1="170" y1="155" x2="206" y2="155" stroke="' + D.ok + '" stroke-width="2.4" marker-end="url(#arr-' + id + '-ok)"/>' +
      haloText(188, 138, '転写', D.ok, 12.5, 'middle', 700) +

      // mRNA ボックス
      '<rect x="208" y="112" width="118" height="86" rx="9" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.9"/>' +
      '<text x="267" y="138" fill="' + D.ok + '" font-size="13.5" font-weight="800" text-anchor="middle">mRNA</text>' +
      '<text x="267" y="162" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">1本鎖（A-U）</text>' +
      '<text x="267" y="184" fill="' + D.sub + '" font-size="12" text-anchor="middle">コドン 3塩基</text>' +

      // 翻訳矢印（核膜孔通過）
      '<line x1="328" y1="155" x2="380" y2="155" stroke="' + D.warn + '" stroke-width="2.4" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(354, 134, '核膜孔', D.sub, 12, 'middle', 700) +
      haloText(354, 180, '翻訳', D.warn, 12.5, 'middle', 700) +

      // リボソーム・タンパク質ボックス
      '<rect x="382" y="96" width="166" height="114" rx="9" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.9"/>' +
      '<text x="465" y="124" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">リボソーム・tRNA</text>' +
      '<text x="465" y="150" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">アンチコドンが結合</text>' +
      '<line x1="398" y1="164" x2="532" y2="164" stroke="' + D.grid + '" stroke-width="1.2"/>' +
      '<text x="465" y="192" fill="' + D.warn + '" font-size="14" font-weight="800" text-anchor="middle">タンパク質</text>' +

      // 下部要点ピル
      pillBox(18, 254, 544, 30, '遺伝情報の一方向流（DNA → mRNA → タンパク質）：3塩基で1アミノ酸を指定', D.pillBorder, D.text, 12);

    return wrapSvg(id, 'セントラルドグマ（DNA複製・転写・翻訳）の仕組み図', body, '0 0 580 302');
  }

  // 3. 生物基礎: 血糖量調節のフィードバック経路
  function svgBioGlucoseFeedback() {
    var id = 'bio-glucose-feedback';
    var body =
      // 中央基準ボックス
      '<rect class="svg-label-pill" x="196" y="126" width="198" height="60" rx="9" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="2.1"/>' +
      '<text x="295" y="152" fill="' + D.curve + '" font-size="13.5" font-weight="800" text-anchor="middle">正常血糖値 約 0.1%</text>' +
      '<text x="295" y="174" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">恒常性（ホメオスタシス）</text>' +

      // 上段: 高血糖（低下方向）
      '<rect x="18" y="20" width="152" height="64" rx="9" fill="' + D.bad + '" fill-opacity="0.09" stroke="' + D.bad + '" stroke-width="1.6"/>' +
      '<text x="94" y="46" fill="' + D.bad + '" font-size="12.5" font-weight="700" text-anchor="middle">高血糖（食後）</text>' +
      '<text x="94" y="69" fill="' + D.sub + '" font-size="12" text-anchor="middle">視床下部・副交感</text>' +

      '<line x1="172" y1="52" x2="206" y2="52" stroke="' + D.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +

      '<rect class="svg-label-pill" x="208" y="20" width="174" height="64" rx="9" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.7"/>' +
      '<text x="295" y="46" fill="' + D.ok + '" font-size="12.5" font-weight="700" text-anchor="middle">すい臓 B細胞</text>' +
      '<text x="295" y="69" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">インスリン分泌</text>' +

      '<line x1="384" y1="52" x2="416" y2="52" stroke="' + D.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +

      '<rect x="418" y="20" width="154" height="64" rx="9" fill="' + D.ok + '" fill-opacity="0.09" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<text x="495" y="46" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">肝臓・筋肉へ貯蔵</text>' +
      '<text x="495" y="69" fill="' + D.ok + '" font-size="12" font-weight="700" text-anchor="middle">グリコーゲン合成</text>' +

      // 下段: 低血糖（上昇方向）
      '<rect x="18" y="226" width="152" height="68" rx="9" fill="' + D.warn + '" fill-opacity="0.09" stroke="' + D.warn + '" stroke-width="1.6"/>' +
      '<text x="94" y="253" fill="' + D.warn + '" font-size="12.5" font-weight="700" text-anchor="middle">低血糖（空腹時）</text>' +
      '<text x="94" y="276" fill="' + D.sub + '" font-size="12" text-anchor="middle">視床下部・交感神経</text>' +

      '<line x1="172" y1="260" x2="198" y2="260" stroke="' + D.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +

      '<rect class="svg-label-pill" x="200" y="220" width="190" height="80" rx="9" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.7"/>' +
      '<text x="295" y="244" fill="' + D.warn + '" font-size="12" font-weight="700" text-anchor="middle">すい臓 A細胞・副腎</text>' +
      '<text x="295" y="266" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">グルカゴン・アドレナリン</text>' +
      '<text x="295" y="288" fill="' + D.sub + '" font-size="12" text-anchor="middle">糖質コルチコイド協調</text>' +

      '<line x1="392" y1="260" x2="416" y2="260" stroke="' + D.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +

      '<rect x="418" y="226" width="154" height="68" rx="9" fill="' + D.warn + '" fill-opacity="0.09" stroke="' + D.warn + '" stroke-width="1.6"/>' +
      '<text x="495" y="253" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">肝臓で分解促進</text>' +
      '<text x="495" y="276" fill="' + D.warn + '" font-size="12" font-weight="700" text-anchor="middle">グリコーゲン → 糖</text>' +

      // 左側：変動矢印
      '<path d="M 196 142 L 94 142 L 94 86" fill="none" stroke="' + D.bad + '" stroke-width="2" marker-end="url(#arr-' + id + '-bad)"/>' +
      haloText(142, 134, '上昇', D.bad, 12, 'middle', 700) +
      '<path d="M 196 170 L 94 170 L 94 224" fill="none" stroke="' + D.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(142, 190, '低下', D.warn, 12, 'middle', 700) +

      // 右側：負のフィードバック帰還矢印
      '<path d="M 495 86 L 495 142 L 396 142" fill="none" stroke="' + D.ok + '" stroke-width="2" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-ok)"/>' +
      haloText(448, 134, '低下 (負FB)', D.ok, 12, 'middle', 700) +
      '<path d="M 495 224 L 495 170 L 396 170" fill="none" stroke="' + D.warn + '" stroke-width="2" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(448, 190, '上昇 (負FB)', D.warn, 12, 'middle', 700);

    return wrapSvg(id, '血糖量調節（インスリン・グルカゴン・アドレナリン）と負のフィードバック図', body, '0 0 590 318');
  }

  // 4. 生物基礎: 自然免疫と獲得免疫（体液性・細胞性免疫）
  function svgBioImmunePathway() {
    var id = 'bio-immune-pathway';
    var body =
      // 左: 自然免疫
      '<rect x="18" y="22" width="166" height="266" rx="11" fill="' + D.curve + '" fill-opacity="0.09" stroke="' + D.curve + '" stroke-width="1.6"/>' +
      pillBox(30, 32, 142, 28, '自然免疫', D.curve, D.curve, 12.5) +
      '<text x="101" y="88" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">1. 物理・化学防御</text>' +
      '<text x="101" y="110" fill="' + D.sub + '" font-size="12" text-anchor="middle">皮膚・粘膜・酵素</text>' +
      '<line x1="34" y1="126" x2="168" y2="126" stroke="' + D.grid + '" stroke-width="1.2"/>' +
      '<text x="101" y="152" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">2. 食作用（非特異）</text>' +
      '<text x="101" y="178" fill="' + D.sub + '" font-size="12" text-anchor="middle">好中球</text>' +
      '<text x="101" y="200" fill="' + D.sub + '" font-size="12" text-anchor="middle">マクロファージ</text>' +
      '<text x="101" y="224" fill="' + D.curve + '" font-size="12" font-weight="700" text-anchor="middle">樹状細胞</text>' +
      '<text x="101" y="266" fill="' + D.sub + '" font-size="12" text-anchor="middle">侵入直後に即応</text>' +

      // 抗原提示矢印
      '<line x1="186" y1="156" x2="232" y2="156" stroke="' + D.curve + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(209, 138, '抗原提示', D.curve, 12, 'middle', 700) +

      // 中央: ヘルパーT細胞
      '<rect x="234" y="108" width="114" height="96" rx="9" fill="' + D.pillBg + '" stroke="' + D.accent + '" stroke-width="1.9"/>' +
      '<text x="291" y="138" fill="' + D.accent + '" font-size="13" font-weight="800" text-anchor="middle">ヘルパー</text>' +
      '<text x="291" y="160" fill="' + D.accent + '" font-size="13" font-weight="800" text-anchor="middle">T細胞</text>' +
      '<text x="291" y="186" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">免疫の司令塔</text>' +

      // 分岐矢印
      '<path d="M 348 140 L 382 86" fill="none" stroke="' + D.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<path d="M 348 172 L 382 226" fill="none" stroke="' + D.warn + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-warn)"/>' +

      // 右上: 体液性免疫
      '<rect x="384" y="22" width="188" height="124" rx="11" fill="' + D.ok + '" fill-opacity="0.09" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      pillBox(404, 32, 148, 28, '体液性免疫', D.ok, D.ok, 12.5) +
      '<text x="478" y="84" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">B細胞 → 抗体産生細胞</text>' +
      '<text x="478" y="108" fill="' + D.ok + '" font-size="12" font-weight="700" text-anchor="middle">抗体で抗原を無毒化</text>' +
      '<text x="478" y="132" fill="' + D.sub + '" font-size="12" text-anchor="middle">記憶細胞（二次応答）</text>' +

      // 右下: 細胞性免疫
      '<rect x="384" y="164" width="188" height="124" rx="11" fill="' + D.warn + '" fill-opacity="0.09" stroke="' + D.warn + '" stroke-width="1.6"/>' +
      pillBox(404, 174, 148, 28, '細胞性免疫', D.warn, D.warn, 12.5) +
      '<text x="478" y="226" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">キラーT細胞が活性化</text>' +
      '<text x="478" y="250" fill="' + D.warn + '" font-size="12" font-weight="700" text-anchor="middle">感染細胞を直接破壊</text>' +
      '<text x="478" y="274" fill="' + D.sub + '" font-size="12" text-anchor="middle">拒絶反応にも関与</text>';

    return wrapSvg(id, '自然免疫と獲得免疫（体液性免疫・細胞性免疫）の経路図', body, '0 0 590 310');
  }

  // 5. 情報Ⅰ: 論理回路（半加算器 XOR + AND）と真理値表
  function svgInfoLogicHalfAdder() {
    var id = 'info-logic-half-adder';
    var body =
      // タイトルピル
      pillBox(18, 18, 196, 28, '半加算器（Half Adder）', D.curve, D.curve, 12) +

      // 入力端子 A, B
      '<text x="30" y="92" fill="' + D.text + '" font-size="14" font-weight="800">A</text>' +
      '<text x="30" y="204" fill="' + D.text + '" font-size="14" font-weight="800">B</text>' +

      // 配線
      '<line x1="48" y1="86" x2="146" y2="86" stroke="' + D.curve + '" stroke-width="2.1"/>' +
      '<circle cx="78" cy="86" r="3.8" fill="' + D.curve + '"/>' +
      '<path d="M 78 86 L 78 184 L 142 184" fill="none" stroke="' + D.curve + '" stroke-width="2.1"/>' +

      '<line x1="48" y1="204" x2="142" y2="204" stroke="' + D.warn + '" stroke-width="2.1"/>' +
      '<circle cx="102" cy="204" r="3.8" fill="' + D.warn + '"/>' +
      '<path d="M 102 204 L 102 190 A 6 6 0 0 1 102 178 L 102 104 L 146 104" fill="none" stroke="' + D.warn + '" stroke-width="2.1"/>' +

      // XOR ゲート
      '<path d="M 136 68 Q 148 95 136 122" fill="none" stroke="' + D.text + '" stroke-width="2.1"/>' +
      '<path d="M 145 68 Q 157 95 145 122 Q 186 122 208 95 Q 186 68 145 68 Z" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="2.1"/>' +
      '<text x="174" y="100" fill="' + D.ok + '" font-size="12" font-weight="800" text-anchor="middle">XOR</text>' +

      // AND ゲート
      '<path d="M 142 170 L 176 170 A 24 24 0 0 1 176 218 L 142 218 Z" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="2.1"/>' +
      '<text x="170" y="199" fill="' + D.curve + '" font-size="12" font-weight="800" text-anchor="middle">AND</text>' +

      // 出力配線 + ピル
      '<line x1="208" y1="95" x2="238" y2="95" stroke="' + D.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      pillBox(242, 78, 86, 34, 'S（和）', D.ok, D.ok, 12) +

      '<line x1="200" y1="194" x2="238" y2="194" stroke="' + D.curve + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-curve)"/>' +
      pillBox(242, 177, 86, 34, 'C(桁上)', D.curve, D.curve, 12) +

      // 式まとめ（左下）
      pillBox(18, 254, 316, 32, 'S = A ⊕ B（XOR）　C = A · B（AND）', D.pillBorder, D.text, 12) +

      // 右側: 真理値表
      '<rect x="352" y="20" width="212" height="214" rx="9" fill="' + D.pillBg + '" stroke="' + D.grid + '" stroke-width="1.5"/>' +
      '<rect x="352" y="20" width="212" height="38" rx="9" fill="' + D.curve + '" fill-opacity="0.12"/>' +
      '<line x1="352" y1="58" x2="564" y2="58" stroke="' + D.axis + '" stroke-width="1.3"/>' +
      // 列区切り
      '<line x1="396" y1="20" x2="396" y2="234" stroke="' + D.grid + '" stroke-width="1.1"/>' +
      '<line x1="440" y1="20" x2="440" y2="234" stroke="' + D.grid + '" stroke-width="1.1"/>' +
      '<line x1="504" y1="20" x2="504" y2="234" stroke="' + D.grid + '" stroke-width="1.1"/>' +
      // ヘッダ
      '<text x="374" y="44" fill="' + D.text + '" font-size="12.5" font-weight="800" text-anchor="middle">A</text>' +
      '<text x="418" y="44" fill="' + D.text + '" font-size="12.5" font-weight="800" text-anchor="middle">B</text>' +
      '<text x="472" y="44" fill="' + D.curve + '" font-size="12" font-weight="800" text-anchor="middle">C(桁上)</text>' +
      '<text x="534" y="44" fill="' + D.ok + '" font-size="12" font-weight="800" text-anchor="middle">S(和)</text>' +
      // 行1
      '<line x1="352" y1="102" x2="564" y2="102" stroke="' + D.grid + '" stroke-width="1.1"/>' +
      '<text x="374" y="85" fill="' + D.text + '" font-size="12.5" text-anchor="middle">0</text>' +
      '<text x="418" y="85" fill="' + D.text + '" font-size="12.5" text-anchor="middle">0</text>' +
      '<text x="472" y="85" fill="' + D.sub + '" font-size="12.5" font-weight="700" text-anchor="middle">0</text>' +
      '<text x="534" y="85" fill="' + D.sub + '" font-size="12.5" font-weight="700" text-anchor="middle">0</text>' +
      // 行2
      '<line x1="352" y1="146" x2="564" y2="146" stroke="' + D.grid + '" stroke-width="1.1"/>' +
      '<text x="374" y="129" fill="' + D.text + '" font-size="12.5" text-anchor="middle">0</text>' +
      '<text x="418" y="129" fill="' + D.text + '" font-size="12.5" text-anchor="middle">1</text>' +
      '<text x="472" y="129" fill="' + D.sub + '" font-size="12.5" font-weight="700" text-anchor="middle">0</text>' +
      '<text x="534" y="129" fill="' + D.ok + '" font-size="12.5" font-weight="800" text-anchor="middle">1</text>' +
      // 行3
      '<line x1="352" y1="190" x2="564" y2="190" stroke="' + D.grid + '" stroke-width="1.1"/>' +
      '<text x="374" y="173" fill="' + D.text + '" font-size="12.5" text-anchor="middle">1</text>' +
      '<text x="418" y="173" fill="' + D.text + '" font-size="12.5" text-anchor="middle">0</text>' +
      '<text x="472" y="173" fill="' + D.sub + '" font-size="12.5" font-weight="700" text-anchor="middle">0</text>' +
      '<text x="534" y="173" fill="' + D.ok + '" font-size="12.5" font-weight="800" text-anchor="middle">1</text>' +
      // 行4: 桁上がりハイライト
      '<rect x="353" y="191" width="210" height="42" rx="7" fill="' + D.warn + '" fill-opacity="0.14"/>' +
      '<text x="374" y="217" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">1</text>' +
      '<text x="418" y="217" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">1</text>' +
      '<text x="472" y="217" fill="' + D.warn + '" font-size="12.5" font-weight="800" text-anchor="middle">1</text>' +
      '<text x="534" y="217" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">0</text>' +

      pillBox(352, 254, 212, 32, '1 + 1 = 10₂（C=1, S=0）', D.warn, D.warn, 12);

    return wrapSvg(id, '半加算器（XORとANDの論理回路）と真理値表', body, '0 0 582 306');
  }

  // 6. 情報Ⅰ: TCP/IP 4階層モデルとカプセル化
  function svgInfoTcpIpLayers() {
    var id = 'info-tcpip-layers';
    var layers = [
      { y: 20, num: '4', name: 'アプリケーション層', proto: 'HTTP・HTTPS・DNS・SMTP', packet: 'データ', color: D.ok },
      { y: 86, num: '3', name: 'トランスポート層', proto: 'TCP・UDP｜ポート番号', packet: 'TCP + データ', color: D.curve },
      { y: 152, num: '2', name: 'インターネット層', proto: 'IP｜IPアドレス・ルータ', packet: 'IP + TCP + データ', color: D.warn },
      { y: 218, num: '1', name: 'NWインタフェース層', proto: 'Ethernet・Wi-Fi｜MAC', packet: 'MAC + IP + TCP + データ', color: D.accent }
    ];
    var body = '';
    for (var i = 0; i < layers.length; i++) {
      var l = layers[i];
      body +=
        '<rect x="18" y="' + l.y + '" width="302" height="54" rx="9" fill="' + l.color + '" fill-opacity="0.09" stroke="' + l.color + '" stroke-width="1.6"/>' +
        '<rect x="18" y="' + l.y + '" width="7" height="54" rx="3.5" fill="' + l.color + '"/>' +
        '<text x="36" y="' + (l.y + 23) + '" fill="' + l.color + '" font-size="13" font-weight="800">' + l.num + '. ' + escapeXml(l.name) + '</text>' +
        '<text x="36" y="' + (l.y + 44) + '" fill="' + D.text + '" font-size="12" font-weight="600">' + escapeXml(l.proto) + '</text>' +
        '<line x1="322" y1="' + (l.y + 27) + '" x2="352" y2="' + (l.y + 27) + '" stroke="' + D.axis + '" stroke-width="1.7" marker-end="url(#arr-' + id + '-axis)"/>' +
        pillBox(356, l.y + 9, 206, 36, l.packet, l.color, D.text, 12);
      if (i < layers.length - 1) {
        body += '<line x1="459" y1="' + (l.y + 47) + '" x2="459" y2="' + (l.y + 71) + '" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>';
      }
    }
    body += pillBox(18, 286, 544, 30, '送信時は上から下へヘッダを付与（カプセル化）、受信時は下から上へ解除', D.pillBorder, D.text, 12);
    return wrapSvg(id, 'TCP/IP 4階層モデルとカプセル化の構造図', body, '0 0 580 332');
  }

  // 7. 情報Ⅰ: 二分探索トレース図（探索値 23）
  function svgInfoBinarySearch() {
    var id = 'info-binary-search';
    var arr = [3, 7, 11, 15, 19, 23, 29, 34, 41];
    var cellW = 43;
    var gap = 5;
    var startX = 18;

    function drawRow(y, lo, hi, mid, statusColor, stepLabel, noteText) {
      var out = '<text x="18" y="' + (y - 9) + '" fill="' + D.text + '" font-size="12" font-weight="700">' + escapeXml(stepLabel) + '</text>';
      for (var i = 0; i < arr.length; i++) {
        var cx = startX + i * (cellW + gap);
        var inRange = i >= lo && i <= hi;
        var isMid = i === mid;
        var fill = isMid ? statusColor : D.pillBg;
        var fillOp = isMid ? '0.18' : '1';
        var stroke = isMid ? statusColor : (inRange ? D.axis : D.grid);
        var sw = isMid ? '2.2' : '1.2';
        var op = inRange ? '1' : '0.35';
        out +=
          '<g opacity="' + op + '">' +
            '<rect x="' + cx + '" y="' + y + '" width="' + cellW + '" height="34" rx="6" fill="' + fill + '" fill-opacity="' + fillOp + '" stroke="' + stroke + '" stroke-width="' + sw + '"/>' +
            '<text x="' + (cx + cellW / 2) + '" y="' + (y + 22) + '" fill="' + (isMid ? statusColor : D.text) + '" font-size="12.5" font-weight="' + (isMid ? 800 : 600) + '" text-anchor="middle">' + arr[i] + '</text>' +
          '</g>';
      }
      out += pillBox(462, y, 108, 34, noteText, statusColor, statusColor, 12);
      return out;
    }

    var body =
      pillBox(18, 14, 198, 28, '探索値 key = 23（昇順）', D.warn, D.warn, 12) +
      '<text x="232" y="33" fill="' + D.sub + '" font-size="12" font-weight="600">添字 0〜8（データ数 N = 9）</text>';

    for (var idx = 0; idx < arr.length; idx++) {
      var ix = startX + idx * (cellW + gap) + cellW / 2;
      body += '<text x="' + ix + '" y="62" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">' + idx + '</text>';
    }

    body += drawRow(94, 0, 8, 4, D.curve, '1回目: left=0, right=8 → mid=4 (19 < 23)', '右半分へ');
    body += drawRow(164, 5, 8, 6, D.warn, '2回目: left=5, right=8 → mid=6 (29 > 23)', '左半分へ');
    body += drawRow(234, 5, 5, 5, D.ok, '3回目: left=5, right=5 → mid=5 (23 = 23)', '発見');
    body += pillBox(18, 286, 552, 30, '毎回範囲を半減：最大比較回数は ⌈log₂ N⌉ 回（N=1000 で最大約10回）', D.pillBorder, D.text, 12);

    return wrapSvg(id, '二分探索アルゴリズムの配列トレース図（探索値23）', body, '0 0 588 332');
  }

  // 8. 情報Ⅰ: 散布図・相関係数 r と回帰直線
  function svgInfoCorrelationRegression() {
    var id = 'info-correlation-regression';

    function scatterPanel(ox, title, rText, color, pts, linePts) {
      var gx = ox + 22;
      var gy = 186;
      var w = 128;
      var h = 112;
      var out =
        '<rect x="' + ox + '" y="18" width="172" height="190" rx="10" fill="' + D.pillBg + '" stroke="' + D.grid + '" stroke-width="1.4"/>' +
        '<text x="' + (ox + 86) + '" y="42" fill="' + color + '" font-size="13" font-weight="800" text-anchor="middle">' + escapeXml(title) + '</text>' +
        '<text x="' + (ox + 86) + '" y="62" fill="' + D.sub + '" font-size="12" font-weight="700" text-anchor="middle">' + escapeXml(rText) + '</text>' +
        '<line x1="' + gx + '" y1="' + gy + '" x2="' + (gx + w) + '" y2="' + gy + '" stroke="' + D.axis + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-axis)"/>' +
        '<line x1="' + gx + '" y1="' + gy + '" x2="' + gx + '" y2="' + (gy - h) + '" stroke="' + D.axis + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-axis)"/>';
      if (linePts) {
        out += '<line x1="' + (gx + linePts[0]) + '" y1="' + (gy - linePts[1]) + '" x2="' + (gx + linePts[2]) + '" y2="' + (gy - linePts[3]) + '" stroke="' + color + '" stroke-width="2.2" stroke-dasharray="4 2"/>';
      }
      for (var i = 0; i < pts.length; i++) {
        out += '<circle cx="' + (gx + pts[i][0]) + '" cy="' + (gy - pts[i][1]) + '" r="3.8" fill="' + color + '"/>';
      }
      return out;
    }

    var body =
      scatterPanel(18, '強い正の相関', 'r ≈ +0.90', D.ok,
        [[18, 16], [30, 30], [42, 34], [54, 50], [66, 56], [78, 70], [90, 74], [102, 88], [114, 98]],
        [12, 12, 118, 100]) +
      scatterPanel(204, '相関なし', 'r ≈ 0.00', D.axis,
        [[22, 80], [34, 26], [48, 56], [58, 92], [68, 28], [82, 66], [96, 22], [106, 86], [116, 50]],
        null) +
      scatterPanel(390, '強い負の相関', 'r ≈ −0.90', D.bad,
        [[18, 94], [30, 82], [42, 76], [54, 60], [66, 54], [78, 40], [90, 34], [102, 22], [114, 16]],
        [12, 100, 118, 12]) +
      '<rect class="svg-label-pill" x="18" y="224" width="544" height="62" rx="9" fill="' + D.pillBg + '" stroke="' + D.pillBorder + '" stroke-width="1.4"/>' +
      '<text x="290" y="249" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">相関係数 r = s_xy ÷ (s_x · s_y)（−1≦r≦1）｜回帰直線の傾き a = s_xy ÷ s_x²</text>' +
      '<text x="290" y="274" fill="' + D.warn + '" font-size="12" font-weight="700" text-anchor="middle">注意：r は直線関係のみ測り、外れ値に影響される（相関 ≠ 因果）</text>';

    return wrapSvg(id, '散布図・相関係数r・回帰直線の関係図', body, '0 0 580 306');
  }

  var DIAGRAMS = {
    'bio-atp-metabolism': {
      title: 'ATP とエネルギー代謝（光合成・呼吸）',
      caption: '異化（呼吸）で放出したエネルギーで ADP + Pᵢ から ATP を合成し、同化や生命活動へ供給する。',
      render: svgBioAtpMetabolism
    },
    'bio-central-dogma': {
      title: 'セントラルドグマ（複製・転写・翻訳）',
      caption: '核内で DNA の複製と mRNA への転写が行われ、細胞質のリボソームでコドンに従いタンパク質へ翻訳される。',
      render: svgBioCentralDogma
    },
    'bio-glucose-feedback': {
      title: '血糖量調節と負のフィードバック',
      caption: '食後の高血糖はインスリンで低下させ、低血糖はグルカゴン・アドレナリン等で上昇させて約 0.1% に保つ。',
      render: svgBioGlucoseFeedback
    },
    'bio-immune-pathway': {
      title: '自然免疫と獲得免疫の連携経路',
      caption: '食細胞の抗原提示を受けたヘルパーT細胞が司令塔となり、体液性免疫（抗体）と細胞性免疫（直接破壊）を導く。',
      render: svgBioImmunePathway
    },
    'info-logic-half-adder': {
      title: '半加算器（XOR・AND）と真理値表',
      caption: '1桁の2進数加算 A + B において、和 S = A ⊕ B（XOR）、桁上がり C = A · B（AND）で計算する。',
      render: svgInfoLogicHalfAdder
    },
    'info-tcpip-layers': {
      title: 'TCP/IP 4階層モデルとカプセル化',
      caption: '送信側では上位層から下位層へ各層のヘッダを付加して送信し、受信側では下位層から順にヘッダを解釈する。',
      render: svgInfoTcpIpLayers
    },
    'info-binary-search': {
      title: '二分探索のトレース（昇順配列）',
      caption: '中央値 mid と探索値を比較して毎回探索範囲を半分に絞るため、データ数 N に対して計算量は O(log N) となる。',
      render: svgInfoBinarySearch
    },
    'info-correlation-regression': {
      title: '散布図・相関係数 r と回帰直線',
      caption: '相関係数 r は −1 から +1 の範囲で直線的な相関の強さを表すが、外れ値や擬似相関に注意が必要。',
      render: svgInfoCorrelationRegression
    }
  };

  var DIAGRAM_IDS = Object.keys(DIAGRAMS);

  function hasDiagram(diagramId) {
    return Boolean(diagramId && Object.prototype.hasOwnProperty.call(DIAGRAMS, diagramId));
  }

  function getDiagramMeta(diagramId) {
    if (!hasDiagram(diagramId)) return null;
    var entry = DIAGRAMS[diagramId];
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
    return DIAGRAM_IDS.slice();
  }

  return {
    DIAGRAMS: DIAGRAMS,
    DIAGRAM_IDS: DIAGRAM_IDS,
    hasDiagram: hasDiagram,
    getDiagramMeta: getDiagramMeta,
    getDiagramSvg: getDiagramSvg,
    listDiagramIds: listDiagramIds
  };
});
