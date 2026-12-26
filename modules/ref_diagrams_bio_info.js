/**
 * Reference Diagrams Bio & Info Module
 * 生物基礎・情報Ⅰまとめタブ用 レスポンシブ・高コントラスト SVG 図解生成
 * ライト（Ocean Glass）・ダーク（Abyss）両テーマの CSS 変数（--diag-* + 既存フォールバック）に追従する。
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

  // Light / Dark 両テーマ対応トークン（--diag-* が未定義でも style.css 既存変数へ安全にフォールバック）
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
    var viewBox = vb || '0 0 460 240';
    return (
      '<svg class="ref-diagram-svg" viewBox="' + viewBox + '" width="100%" preserveAspectRatio="xMidYMid meet" ' +
      'style="font-family:' + FONT_FAMILY + ';" role="img" aria-label="' + escapeXml(ariaLabel) + '" xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  function pillBox(x, y, w, h, label, strokeColor, textColor, fontSize) {
    var fs = fontSize || 11;
    var cx = (x + w / 2).toFixed(1);
    var cy = (y + h / 2 + fs * 0.35).toFixed(1);
    return (
      '<g>' +
        '<rect class="svg-label-pill" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="6" ' +
        'fill="' + D.pillBg + '" stroke="' + (strokeColor || D.pillBorder) + '" stroke-width="1.3"/>' +
        '<text x="' + cx + '" y="' + cy + '" fill="' + (textColor || D.text) + '" font-size="' + fs + '" font-weight="700" text-anchor="middle">' +
        escapeXml(label) + '</text>' +
      '</g>'
    );
  }

  function haloText(x, y, label, fillColor, fontSize, anchor, weight) {
    return (
      '<text class="svg-halo" x="' + x + '" y="' + y + '" fill="' + (fillColor || D.text) + '" ' +
      'stroke="' + D.halo + '" stroke-width="4" stroke-linejoin="round" paint-order="stroke fill" ' +
      'font-size="' + (fontSize || 10.5) + '" font-weight="' + (weight || 700) + '" text-anchor="' + (anchor || 'middle') + '">' +
      escapeXml(label) + '</text>'
    );
  }

  // 1. 生物基礎: ATP とエネルギー代謝（光合成・呼吸・ATPサイクル）
  function svgBioAtpMetabolism() {
    var id = 'bio-atp-metabolism';
    var body =
      // 左: 同化（光合成）
      '<rect x="14" y="18" width="128" height="196" rx="10" fill="' + D.ok + '" fill-opacity="0.08" stroke="' + D.ok + '" stroke-width="1.5"/>' +
      pillBox(26, 26, 104, 24, '同化（光合成）', D.ok, D.ok, 11) +
      '<text x="78" y="68" fill="' + D.warn + '" font-size="10.5" font-weight="700" text-anchor="middle">光エネルギー吸収</text>' +
      '<text x="78" y="88" fill="' + D.text + '" font-size="11.5" font-weight="700" text-anchor="middle">CO₂ + H₂O</text>' +
      '<line x1="78" y1="95" x2="78" y2="115" stroke="' + D.ok + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-ok)"/>' +
      pillBox(33, 120, 90, 22, '葉緑体', D.pillBorder, D.text, 10.5) +
      '<line x1="78" y1="145" x2="78" y2="165" stroke="' + D.ok + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<text x="78" y="182" fill="' + D.ok + '" font-size="11.5" font-weight="700" text-anchor="middle">有機物 + O₂</text>' +
      '<text x="78" y="201" fill="' + D.sub + '" font-size="10" font-weight="600" text-anchor="middle">エネルギーを蓄える</text>' +

      // 中央: ATP ⇄ ADP + Pᵢ サイクル
      '<rect x="172" y="22" width="116" height="44" rx="8" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.8"/>' +
      '<text x="230" y="42" fill="' + D.warn + '" font-size="13" font-weight="800" text-anchor="middle">ATP</text>' +
      '<text x="230" y="58" fill="' + D.sub + '" font-size="9.5" font-weight="600" text-anchor="middle">高エネルギーリン酸結合</text>' +

      '<rect x="172" y="170" width="116" height="44" rx="8" fill="' + D.pillBg + '" stroke="' + D.axis + '" stroke-width="1.6"/>' +
      '<text x="230" y="190" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">ADP + Pᵢ</text>' +
      '<text x="230" y="206" fill="' + D.sub + '" font-size="9.5" font-weight="600" text-anchor="middle">リン酸 1分子が遊離</text>' +

      // 左側サイクル矢印（ATP → ADP + Pᵢ：エネルギー放出）
      '<path d="M 198 68 C 184 102, 184 134, 198 166" fill="none" stroke="' + D.warn + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(190, 113, '放出', D.warn, 10.5, 'middle', 700) +
      haloText(190, 128, '生命活動', D.sub, 9.5, 'middle', 600) +

      // 右側サイクル矢印（ADP + Pᵢ → ATP：呼吸エネルギーで合成）
      '<path d="M 262 168 C 276 134, 276 102, 262 70" fill="none" stroke="' + D.curve + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(270, 113, '合成', D.curve, 10.5, 'middle', 700) +
      haloText(270, 128, '結合形成', D.sub, 9.5, 'middle', 600) +

      // 右: 異化（呼吸）
      '<rect x="318" y="18" width="128" height="196" rx="10" fill="' + D.curve + '" fill-opacity="0.08" stroke="' + D.curve + '" stroke-width="1.5"/>' +
      pillBox(330, 26, 104, 24, '異化（呼吸）', D.curve, D.curve, 11) +
      '<text x="382" y="68" fill="' + D.text + '" font-size="11.5" font-weight="700" text-anchor="middle">有機物 + O₂</text>' +
      '<line x1="382" y1="75" x2="382" y2="95" stroke="' + D.curve + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-curve)"/>' +
      pillBox(329, 100, 106, 22, 'ミトコンドリア', D.pillBorder, D.text, 10.5) +
      '<line x1="382" y1="125" x2="382" y2="145" stroke="' + D.curve + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<text x="382" y="162" fill="' + D.sub + '" font-size="11.5" font-weight="700" text-anchor="middle">CO₂ + H₂O</text>' +
      '<text x="382" y="184" fill="' + D.curve + '" font-size="10.5" font-weight="700" text-anchor="middle">エネルギー放出</text>' +
      '<text x="382" y="201" fill="' + D.sub + '" font-size="10" font-weight="600" text-anchor="middle">ATP を再合成</text>' +

      // 呼吸 → ATP合成、ATP放出 → 生命活動 接続矢印
      '<line x1="316" y1="146" x2="274" y2="146" stroke="' + D.curve + '" stroke-width="1.6" stroke-dasharray="3 2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<line x1="186" y1="146" x2="144" y2="146" stroke="' + D.warn + '" stroke-width="1.6" stroke-dasharray="3 2" marker-end="url(#arr-' + id + '-warn)"/>' +

      // 下部まとめバー
      pillBox(14, 222, 432, 22, 'ATP はエネルギーの通貨：異化で得たエネルギーを仲介し、運動・物質輸送・同化へ供給', D.pillBorder, D.text, 10);

    return wrapSvg(id, 'ATPとエネルギー代謝（同化・光合成と異化・呼吸）の循環図', body, '0 0 460 250');
  }

  // 2. 生物基礎: セントラルドグマ（複製・転写・翻訳）
  function svgBioCentralDogma() {
    var id = 'bio-central-dogma';
    var body =
      // 核と細胞質の区画
      '<rect x="14" y="14" width="258" height="178" rx="10" fill="' + D.curve + '" fill-opacity="0.06" stroke="' + D.axis + '" stroke-width="1.4" stroke-dasharray="5 3"/>' +
      pillBox(22, 20, 54, 20, '核 内', D.pillBorder, D.sub, 10) +
      '<rect x="288" y="14" width="158" height="178" rx="10" fill="' + D.warn + '" fill-opacity="0.06" stroke="' + D.grid + '" stroke-width="1.4"/>' +
      pillBox(296, 20, 64, 20, '細胞質', D.pillBorder, D.sub, 10) +

      // DNA 複製ループ
      '<path d="M 52 90 C 52 56, 104 56, 104 88" fill="none" stroke="' + D.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(82, 56, '複製（S期）', D.curve, 10.5, 'middle', 700) +

      // DNA ボックス
      '<rect x="26" y="92" width="104" height="58" rx="8" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.8"/>' +
      '<text x="78" y="112" fill="' + D.curve + '" font-size="12" font-weight="800" text-anchor="middle">DNA（2本鎖）</text>' +
      '<text x="78" y="129" fill="' + D.text + '" font-size="10" font-weight="600" text-anchor="middle">塩基対 A-T / G-C</text>' +
      '<text x="78" y="143" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">糖：デオキシリボース</text>' +

      // 転写矢印
      '<line x1="132" y1="121" x2="168" y2="121" stroke="' + D.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      haloText(150, 109, '転写', D.ok, 11, 'middle', 700) +

      // mRNA ボックス
      '<rect x="170" y="92" width="92" height="58" rx="8" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.8"/>' +
      '<text x="216" y="112" fill="' + D.ok + '" font-size="11.5" font-weight="800" text-anchor="middle">mRNA</text>' +
      '<text x="216" y="129" fill="' + D.text + '" font-size="10" font-weight="600" text-anchor="middle">1本鎖（A-U）</text>' +
      '<text x="216" y="143" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">コドン（3塩基）</text>' +

      // 翻訳矢印（核膜孔通過）
      '<line x1="264" y1="121" x2="310" y2="121" stroke="' + D.warn + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(286, 106, '核膜孔', D.sub, 9.5, 'middle', 700) +
      haloText(286, 138, '翻訳', D.warn, 11, 'middle', 700) +

      // リボソーム・タンパク質ボックス
      '<rect x="312" y="82" width="122" height="78" rx="8" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.8"/>' +
      '<text x="373" y="102" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">リボソーム・tRNA</text>' +
      '<text x="373" y="120" fill="' + D.sub + '" font-size="9.5" font-weight="600" text-anchor="middle">アンチコドンが結合</text>' +
      '<line x1="330" y1="128" x2="416" y2="128" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<text x="373" y="146" fill="' + D.warn + '" font-size="12" font-weight="800" text-anchor="middle">タンパク質</text>' +

      // 下部要点ピル
      pillBox(14, 202, 432, 24, '遺伝情報の一方向の流れ（DNA → mRNA → アミノ酸配列）：3塩基 1組で 1つのアミノ酸を指定', D.pillBorder, D.text, 10);

    return wrapSvg(id, 'セントラルドグマ（DNA複製・転写・翻訳）の仕組み図', body, '0 0 460 238');
  }

  // 3. 生物基礎: 血糖量調節のフィードバック経路
  function svgBioGlucoseFeedback() {
    var id = 'bio-glucose-feedback';
    var body =
      // 中央基準ボックス
      '<rect class="svg-label-pill" x="154" y="102" width="152" height="44" rx="8" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="2"/>' +
      '<text x="230" y="121" fill="' + D.curve + '" font-size="11.5" font-weight="800" text-anchor="middle">正常血糖値 約 0.1%</text>' +
      '<text x="230" y="137" fill="' + D.sub + '" font-size="9.5" font-weight="600" text-anchor="middle">恒常性（ホメオスタシス）</text>' +

      // 上段: 高血糖（低下方向）
      '<rect x="16" y="20" width="110" height="48" rx="8" fill="' + D.bad + '" fill-opacity="0.08" stroke="' + D.bad + '" stroke-width="1.5"/>' +
      '<text x="71" y="40" fill="' + D.bad + '" font-size="11" font-weight="700" text-anchor="middle">高血糖（食後）</text>' +
      '<text x="71" y="57" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">視床下部・副交感神経</text>' +

      '<line x1="128" y1="44" x2="162" y2="44" stroke="' + D.ok + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-ok)"/>' +

      '<rect class="svg-label-pill" x="164" y="20" width="124" height="48" rx="8" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<text x="226" y="40" fill="' + D.ok + '" font-size="11" font-weight="700" text-anchor="middle">すい臓 B細胞</text>' +
      '<text x="226" y="57" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">インスリン分泌</text>' +

      '<line x1="290" y1="44" x2="322" y2="44" stroke="' + D.ok + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-ok)"/>' +

      '<rect x="324" y="20" width="122" height="48" rx="8" fill="' + D.ok + '" fill-opacity="0.08" stroke="' + D.ok + '" stroke-width="1.5"/>' +
      '<text x="385" y="40" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">肝臓・筋肉へ貯蔵</text>' +
      '<text x="385" y="57" fill="' + D.ok + '" font-size="9.5" font-weight="700" text-anchor="middle">グリコーゲン合成</text>' +

      // 下段: 低血糖（上昇方向）
      '<rect x="16" y="182" width="110" height="48" rx="8" fill="' + D.warn + '" fill-opacity="0.08" stroke="' + D.warn + '" stroke-width="1.5"/>' +
      '<text x="71" y="202" fill="' + D.warn + '" font-size="11" font-weight="700" text-anchor="middle">低血糖（空腹時）</text>' +
      '<text x="71" y="219" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">視床下部・交感神経</text>' +

      '<line x1="128" y1="206" x2="156" y2="206" stroke="' + D.warn + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-warn)"/>' +

      '<rect class="svg-label-pill" x="158" y="176" width="136" height="58" rx="8" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.6"/>' +
      '<text x="226" y="195" fill="' + D.warn + '" font-size="10.5" font-weight="700" text-anchor="middle">すい臓 A細胞・副腎</text>' +
      '<text x="226" y="211" fill="' + D.text + '" font-size="10" font-weight="700" text-anchor="middle">グルカゴン・アドレナリン</text>' +
      '<text x="226" y="226" fill="' + D.sub + '" font-size="9" text-anchor="middle">糖質コルチコイドも協調</text>' +

      '<line x1="296" y1="206" x2="322" y2="206" stroke="' + D.warn + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-warn)"/>' +

      '<rect x="324" y="182" width="122" height="48" rx="8" fill="' + D.warn + '" fill-opacity="0.08" stroke="' + D.warn + '" stroke-width="1.5"/>' +
      '<text x="385" y="202" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">肝臓で分解促進</text>' +
      '<text x="385" y="219" fill="' + D.warn + '" font-size="9.5" font-weight="700" text-anchor="middle">グリコーゲン → 糖</text>' +

      // 左側：変動矢印（中央 → 上/下）
      '<path d="M 154 114 L 71 114 L 71 70" fill="none" stroke="' + D.bad + '" stroke-width="1.7" marker-end="url(#arr-' + id + '-bad)"/>' +
      haloText(112, 108, '上昇', D.bad, 10, 'middle', 700) +
      '<path d="M 154 134 L 71 134 L 71 180" fill="none" stroke="' + D.warn + '" stroke-width="1.7" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(112, 148, '低下', D.warn, 10, 'middle', 700) +

      // 右側：負のフィードバック帰還矢印（上/下 → 中央）
      '<path d="M 385 70 L 385 114 L 308 114" fill="none" stroke="' + D.ok + '" stroke-width="1.8" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-ok)"/>' +
      haloText(348, 108, '低下（負のFB）', D.ok, 9.5, 'middle', 700) +
      '<path d="M 385 180 L 385 134 L 308 134" fill="none" stroke="' + D.warn + '" stroke-width="1.8" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(348, 148, '上昇（負のFB）', D.warn, 9.5, 'middle', 700);

    return wrapSvg(id, '血糖量調節（インスリン・グルカゴン・アドレナリン）と負のフィードバック図', body, '0 0 460 250');
  }

  // 4. 生物基礎: 自然免疫と獲得免疫（体液性・細胞性免疫）
  function svgBioImmunePathway() {
    var id = 'bio-immune-pathway';
    var body =
      // 左: 自然免疫
      '<rect x="14" y="20" width="122" height="204" rx="10" fill="' + D.curve + '" fill-opacity="0.08" stroke="' + D.curve + '" stroke-width="1.5"/>' +
      pillBox(24, 28, 102, 24, '自然免疫', D.curve, D.curve, 11) +
      '<text x="75" y="72" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">1. 物理・化学防御</text>' +
      '<text x="75" y="88" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">皮膚・粘膜・リゾチーム</text>' +
      '<line x1="26" y1="100" x2="124" y2="100" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<text x="75" y="120" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">2. 食作用（非特異）</text>' +
      '<text x="75" y="138" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">好中球</text>' +
      '<text x="75" y="154" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">マクロファージ</text>' +
      '<text x="75" y="170" fill="' + D.curve + '" font-size="10" font-weight="700" text-anchor="middle">樹状細胞</text>' +
      '<text x="75" y="208" fill="' + D.sub + '" font-size="9" text-anchor="middle">侵入直後から即応</text>' +

      // 抗原提示矢印
      '<line x1="138" y1="122" x2="182" y2="122" stroke="' + D.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(160, 108, '抗原提示', D.curve, 9.5, 'middle', 700) +

      // 中央: ヘルパーT細胞（司令塔）
      '<rect x="184" y="88" width="90" height="68" rx="8" fill="' + D.pillBg + '" stroke="' + D.accent + '" stroke-width="1.8"/>' +
      '<text x="229" y="110" fill="' + D.accent + '" font-size="11" font-weight="800" text-anchor="middle">ヘルパー</text>' +
      '<text x="229" y="126" fill="' + D.accent + '" font-size="11" font-weight="800" text-anchor="middle">T細胞</text>' +
      '<text x="229" y="145" fill="' + D.sub + '" font-size="9.5" font-weight="600" text-anchor="middle">免疫の司令塔</text>' +

      // 分岐矢印
      '<path d="M 274 110 L 306 68" fill="none" stroke="' + D.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<path d="M 274 134 L 306 176" fill="none" stroke="' + D.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +

      // 右上: 体液性免疫
      '<rect x="308" y="20" width="138" height="96" rx="10" fill="' + D.ok + '" fill-opacity="0.08" stroke="' + D.ok + '" stroke-width="1.5"/>' +
      pillBox(322, 27, 110, 22, '体液性免疫', D.ok, D.ok, 10.5) +
      '<text x="377" y="66" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">B細胞 → 抗体産生細胞</text>' +
      '<text x="377" y="84" fill="' + D.ok + '" font-size="10.5" font-weight="700" text-anchor="middle">抗体で抗原を無毒化</text>' +
      '<text x="377" y="102" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">記憶細胞（二次応答が速い）</text>' +

      // 右下: 細胞性免疫
      '<rect x="308" y="128" width="138" height="96" rx="10" fill="' + D.warn + '" fill-opacity="0.08" stroke="' + D.warn + '" stroke-width="1.5"/>' +
      pillBox(322, 135, 110, 22, '細胞性免疫', D.warn, D.warn, 10.5) +
      '<text x="377" y="174" fill="' + D.text + '" font-size="10.5" font-weight="700" text-anchor="middle">キラーT細胞が活性化</text>' +
      '<text x="377" y="192" fill="' + D.warn + '" font-size="10.5" font-weight="700" text-anchor="middle">感染細胞を直接破壊</text>' +
      '<text x="377" y="210" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">拒絶反応にも関与</text>';

    return wrapSvg(id, '自然免疫と獲得免疫（体液性免疫・細胞性免疫）の経路図', body, '0 0 460 242');
  }

  // 5. 情報Ⅰ: 論理回路（半加算器 XOR + AND）と真理値表
  function svgInfoLogicHalfAdder() {
    var id = 'info-logic-half-adder';
    var body =
      // タイトルピル（左側回路）
      pillBox(14, 14, 144, 22, '半加算器（Half Adder）', D.curve, D.curve, 10.5) +

      // 入力端子 A, B
      '<text x="26" y="68" fill="' + D.text + '" font-size="12" font-weight="800">A</text>' +
      '<text x="26" y="160" fill="' + D.text + '" font-size="12" font-weight="800">B</text>' +

      // 配線: A は (42,64) → XOR上入力(122,64), 分岐(66,64) → 下へ(66,146) → AND上入力(118,146)
      '<line x1="42" y1="64" x2="122" y2="64" stroke="' + D.curve + '" stroke-width="1.9"/>' +
      '<circle cx="66" cy="64" r="3.2" fill="' + D.curve + '"/>' +
      '<path d="M 66 64 L 66 146 L 118 146" fill="none" stroke="' + D.curve + '" stroke-width="1.9"/>' +

      // 配線: B は (42,162) → AND下入力(118,162), 分岐(86,162) → 上へ(86,78) → XOR下入力(122,78)
      '<line x1="42" y1="162" x2="118" y2="162" stroke="' + D.warn + '" stroke-width="1.9"/>' +
      '<circle cx="86" cy="162" r="3.2" fill="' + D.warn + '"/>' +
      '<path d="M 86 162 L 86 151 A 5 5 0 0 1 86 141 L 86 78 L 122 78" fill="none" stroke="' + D.warn + '" stroke-width="1.9"/>' +

      // XOR ゲート (x=118..176, y=50..92)
      '<path d="M 114 50 Q 124 71 114 92" fill="none" stroke="' + D.text + '" stroke-width="1.9"/>' +
      '<path d="M 121 50 Q 131 71 121 92 Q 155 92 174 71 Q 155 50 121 50 Z" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.9"/>' +
      '<text x="145" y="75" fill="' + D.ok + '" font-size="10.5" font-weight="800" text-anchor="middle">XOR</text>' +

      // AND ゲート (x=118..174, y=134..174)
      '<path d="M 118 134 L 146 134 A 20 20 0 0 1 146 174 L 118 174 Z" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.9"/>' +
      '<text x="142" y="158" fill="' + D.curve + '" font-size="10.5" font-weight="800" text-anchor="middle">AND</text>' +

      // 出力配線 + ピル
      '<line x1="174" y1="71" x2="202" y2="71" stroke="' + D.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +
      pillBox(204, 57, 62, 28, 'S（和）', D.ok, D.ok, 11) +

      '<line x1="166" y1="154" x2="202" y2="154" stroke="' + D.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      pillBox(204, 140, 62, 28, 'C（桁上）', D.curve, D.curve, 10.5) +

      // 式まとめ（左下）
      pillBox(14, 198, 258, 26, 'S = A ⊕ B（排他的論理和） C = A · B（論理積）', D.pillBorder, D.text, 9.5) +

      // 右側: 真理値表
      '<rect x="282" y="16" width="164" height="162" rx="8" fill="' + D.pillBg + '" stroke="' + D.grid + '" stroke-width="1.4"/>' +
      '<rect x="282" y="16" width="164" height="30" rx="8" fill="' + D.curve + '" fill-opacity="0.12"/>' +
      '<line x1="282" y1="46" x2="446" y2="46" stroke="' + D.axis + '" stroke-width="1.2"/>' +
      // 列区切り
      '<line x1="316" y1="16" x2="316" y2="178" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<line x1="350" y1="16" x2="350" y2="178" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<line x1="398" y1="16" x2="398" y2="178" stroke="' + D.grid + '" stroke-width="1"/>' +
      // ヘッダ
      '<text x="299" y="35" fill="' + D.text + '" font-size="11" font-weight="800" text-anchor="middle">A</text>' +
      '<text x="333" y="35" fill="' + D.text + '" font-size="11" font-weight="800" text-anchor="middle">B</text>' +
      '<text x="374" y="35" fill="' + D.curve + '" font-size="10.5" font-weight="800" text-anchor="middle">C(桁上)</text>' +
      '<text x="422" y="35" fill="' + D.ok + '" font-size="10.5" font-weight="800" text-anchor="middle">S(和)</text>' +
      // 行1: 0 0 0 0
      '<line x1="282" y1="79" x2="446" y2="79" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<text x="299" y="67" fill="' + D.text + '" font-size="11" text-anchor="middle">0</text>' +
      '<text x="333" y="67" fill="' + D.text + '" font-size="11" text-anchor="middle">0</text>' +
      '<text x="374" y="67" fill="' + D.sub + '" font-size="11" font-weight="700" text-anchor="middle">0</text>' +
      '<text x="422" y="67" fill="' + D.sub + '" font-size="11" font-weight="700" text-anchor="middle">0</text>' +
      // 行2: 0 1 0 1
      '<line x1="282" y1="112" x2="446" y2="112" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<text x="299" y="100" fill="' + D.text + '" font-size="11" text-anchor="middle">0</text>' +
      '<text x="333" y="100" fill="' + D.text + '" font-size="11" text-anchor="middle">1</text>' +
      '<text x="374" y="100" fill="' + D.sub + '" font-size="11" font-weight="700" text-anchor="middle">0</text>' +
      '<text x="422" y="100" fill="' + D.ok + '" font-size="11" font-weight="800" text-anchor="middle">1</text>' +
      // 行3: 1 0 0 1
      '<line x1="282" y1="145" x2="446" y2="145" stroke="' + D.grid + '" stroke-width="1"/>' +
      '<text x="299" y="133" fill="' + D.text + '" font-size="11" text-anchor="middle">1</text>' +
      '<text x="333" y="133" fill="' + D.text + '" font-size="11" text-anchor="middle">0</text>' +
      '<text x="374" y="133" fill="' + D.sub + '" font-size="11" font-weight="700" text-anchor="middle">0</text>' +
      '<text x="422" y="133" fill="' + D.ok + '" font-size="11" font-weight="800" text-anchor="middle">1</text>' +
      // 行4: 1 1 1 0（桁上がりハイライト）
      '<rect x="283" y="146" width="162" height="31" rx="6" fill="' + D.warn + '" fill-opacity="0.12"/>' +
      '<text x="299" y="166" fill="' + D.text + '" font-size="11" font-weight="700" text-anchor="middle">1</text>' +
      '<text x="333" y="166" fill="' + D.text + '" font-size="11" font-weight="700" text-anchor="middle">1</text>' +
      '<text x="374" y="166" fill="' + D.warn + '" font-size="11" font-weight="800" text-anchor="middle">1</text>' +
      '<text x="422" y="166" fill="' + D.text + '" font-size="11" font-weight="700" text-anchor="middle">0</text>' +

      pillBox(282, 198, 164, 26, '1 + 1 = 10₂（C=1, S=0）', D.warn, D.warn, 10.5);

    return wrapSvg(id, '半加算器（XORとANDの論理回路）と真理値表', body, '0 0 460 240');
  }

  // 6. 情報Ⅰ: TCP/IP 4階層モデルとカプセル化
  function svgInfoTcpIpLayers() {
    var id = 'info-tcpip-layers';
    var layers = [
      { y: 18, num: '4', name: 'アプリケーション層', proto: 'HTTP・HTTPS・DNS・SMTP', packet: 'データ', color: D.ok },
      { y: 70, num: '3', name: 'トランスポート層', proto: 'TCP・UDP｜ポート番号', packet: 'TCP + データ', color: D.curve },
      { y: 122, num: '2', name: 'インターネット層', proto: 'IP｜IPアドレス・ルータ', packet: 'IP + TCP + データ', color: D.warn },
      { y: 174, num: '1', name: 'NWインタフェース層', proto: 'Ethernet・Wi-Fi｜MAC', packet: 'MAC + IP + TCP + データ', color: D.accent }
    ];
    var body = '';
    for (var i = 0; i < layers.length; i++) {
      var l = layers[i];
      body +=
        '<rect x="14" y="' + l.y + '" width="246" height="42" rx="8" fill="' + l.color + '" fill-opacity="0.08" stroke="' + l.color + '" stroke-width="1.5"/>' +
        '<rect x="14" y="' + l.y + '" width="6" height="42" rx="3" fill="' + l.color + '"/>' +
        '<text x="30" y="' + (l.y + 18) + '" fill="' + l.color + '" font-size="11" font-weight="800">' + l.num + '. ' + escapeXml(l.name) + '</text>' +
        '<text x="30" y="' + (l.y + 34) + '" fill="' + D.text + '" font-size="10" font-weight="600">' + escapeXml(l.proto) + '</text>' +
        '<line x1="262" y1="' + (l.y + 21) + '" x2="286" y2="' + (l.y + 21) + '" stroke="' + D.axis + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-axis)"/>' +
        pillBox(288, l.y + 6, 158, 30, l.packet, l.color, D.text, 10);
      if (i < layers.length - 1) {
        body += '<line x1="367" y1="' + (l.y + 37) + '" x2="367" y2="' + (l.y + 56) + '" stroke="' + D.axis + '" stroke-width="1.4" marker-end="url(#arr-' + id + '-axis)"/>';
      }
    }
    body += pillBox(14, 224, 432, 22, '送信時は上から下へヘッダを付与（カプセル化）、受信時は下から上へ取り除く', D.pillBorder, D.text, 10);
    return wrapSvg(id, 'TCP/IP 4階層モデルとカプセル化の構造図', body, '0 0 460 254');
  }

  // 7. 情報Ⅰ: 二分探索トレース図（探索値 23）
  function svgInfoBinarySearch() {
    var id = 'info-binary-search';
    var arr = [3, 7, 11, 15, 19, 23, 29, 34, 41];
    var cellW = 34;
    var gap = 4;
    var startX = 16;

    function drawRow(y, lo, hi, mid, statusColor, stepLabel, noteText) {
      var out = '<text x="16" y="' + (y - 6) + '" fill="' + D.text + '" font-size="10" font-weight="700">' + escapeXml(stepLabel) + '</text>';
      for (var i = 0; i < arr.length; i++) {
        var cx = startX + i * (cellW + gap);
        var inRange = i >= lo && i <= hi;
        var isMid = i === mid;
        var fill = isMid ? statusColor : D.pillBg;
        var fillOp = isMid ? '0.16' : '1';
        var stroke = isMid ? statusColor : (inRange ? D.axis : D.grid);
        var sw = isMid ? '2' : '1.1';
        var op = inRange ? '1' : '0.32';
        out +=
          '<g opacity="' + op + '">' +
            '<rect x="' + cx + '" y="' + y + '" width="' + cellW + '" height="26" rx="5" fill="' + fill + '" fill-opacity="' + fillOp + '" stroke="' + stroke + '" stroke-width="' + sw + '"/>' +
            '<text x="' + (cx + cellW / 2) + '" y="' + (y + 17) + '" fill="' + (isMid ? statusColor : D.text) + '" font-size="11" font-weight="' + (isMid ? 800 : 600) + '" text-anchor="middle">' + arr[i] + '</text>' +
          '</g>';
      }
      out += pillBox(362, y, 84, 26, noteText, statusColor, statusColor, 9.5);
      return out;
    }

    var body =
      pillBox(16, 10, 146, 22, '探索値 key = 23（昇順）', D.warn, D.warn, 10.5) +
      '<text x="176" y="25" fill="' + D.sub + '" font-size="10" font-weight="600">添字 0 〜 8（データ数 N = 9）</text>';

    // 添字行
    for (var idx = 0; idx < arr.length; idx++) {
      var ix = startX + idx * (cellW + gap) + cellW / 2;
      body += '<text x="' + ix + '" y="47" fill="' + D.sub + '" font-size="9.5" text-anchor="middle">' + idx + '</text>';
    }

    body += drawRow(74, 0, 8, 4, D.curve, '1回目: left=0, right=8 → mid=4 (19 < 23)', '右半分へ');
    body += drawRow(128, 5, 8, 6, D.warn, '2回目: left=5, right=8 → mid=6 (29 > 23)', '左半分へ');
    body += drawRow(182, 5, 5, 5, D.ok, '3回目: left=5, right=5 → mid=5 (23 = 23)', '発見！');
    body += pillBox(16, 222, 430, 22, '毎回範囲を半減：最大比較回数は ⌈log₂ N⌉ 回（N=1000 で最大約 10回）', D.pillBorder, D.text, 10);

    return wrapSvg(id, '二分探索アルゴリズムの配列トレース図（探索値23）', body, '0 0 460 254');
  }

  // 8. 情報Ⅰ: 散布図・相関係数 r と回帰直線
  function svgInfoCorrelationRegression() {
    var id = 'info-correlation-regression';

    function scatterPanel(ox, title, rText, color, pts, linePts) {
      var gx = ox + 16;
      var gy = 148;
      var w = 104;
      var h = 94;
      var out =
        '<rect x="' + ox + '" y="16" width="136" height="154" rx="8" fill="' + D.pillBg + '" stroke="' + D.grid + '" stroke-width="1.3"/>' +
        '<text x="' + (ox + 68) + '" y="35" fill="' + color + '" font-size="11" font-weight="800" text-anchor="middle">' + escapeXml(title) + '</text>' +
        '<text x="' + (ox + 68) + '" y="50" fill="' + D.sub + '" font-size="10" font-weight="700" text-anchor="middle">' + escapeXml(rText) + '</text>' +
        // 座標軸
        '<line x1="' + gx + '" y1="' + gy + '" x2="' + (gx + w) + '" y2="' + gy + '" stroke="' + D.axis + '" stroke-width="1.3" marker-end="url(#arr-' + id + '-axis)"/>' +
        '<line x1="' + gx + '" y1="' + gy + '" x2="' + gx + '" y2="' + (gy - h) + '" stroke="' + D.axis + '" stroke-width="1.3" marker-end="url(#arr-' + id + '-axis)"/>';
      if (linePts) {
        out += '<line x1="' + (gx + linePts[0]) + '" y1="' + (gy - linePts[1]) + '" x2="' + (gx + linePts[2]) + '" y2="' + (gy - linePts[3]) + '" stroke="' + color + '" stroke-width="2" stroke-dasharray="4 2"/>';
      }
      for (var i = 0; i < pts.length; i++) {
        out += '<circle cx="' + (gx + pts[i][0]) + '" cy="' + (gy - pts[i][1]) + '" r="3.2" fill="' + color + '"/>';
      }
      return out;
    }

    var body =
      scatterPanel(14, '強い正の相関', 'r ≈ +0.90', D.ok,
        [[14, 14], [24, 26], [33, 28], [44, 42], [53, 46], [62, 58], [72, 62], [82, 74], [91, 82]],
        [10, 10, 96, 84]) +
      scatterPanel(162, '相関なし', 'r ≈ 0.00', D.axis,
        [[18, 66], [26, 22], [38, 48], [47, 78], [55, 24], [65, 56], [76, 18], [84, 72], [92, 42]],
        null) +
      scatterPanel(310, '強い負の相関', 'r ≈ −0.90', D.bad,
        [[14, 80], [23, 68], [34, 65], [43, 50], [54, 46], [64, 34], [73, 30], [83, 18], [92, 14]],
        [10, 84, 96, 10]) +
      '<rect class="svg-label-pill" x="14" y="180" width="432" height="44" rx="8" fill="' + D.pillBg + '" stroke="' + D.pillBorder + '" stroke-width="1.3"/>' +
      '<text x="230" y="198" fill="' + D.text + '" font-size="10" font-weight="700" text-anchor="middle">相関係数 r = s_xy ÷ (s_x · s_y) （−1 ≦ r ≦ 1） ｜ 回帰直線の傾き a = s_xy ÷ s_x²</text>' +
      '<text x="230" y="216" fill="' + D.warn + '" font-size="10" font-weight="700" text-anchor="middle">注意：r は直線関係のみ測り、外れ値に影響される（相関関係 ≠ 因果関係）</text>';

    return wrapSvg(id, '散布図・相関係数r・回帰直線の関係図', body, '0 0 460 236');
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
