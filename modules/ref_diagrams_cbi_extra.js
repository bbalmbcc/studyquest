/**
 * Reference Diagrams Civics / Bio / Info Expansion Module
 * 公共・生物基礎・情報Ⅰ 拡充まとめ用 高視認性・レスポンシブ SVG 図解（計 9 件）
 * - Light / Dark 両テーマの CSS 変数（--diag-* + フォールバック）に完全追従
 * - 全 <text> フォントサイズ 12px 以上、外側余白十分、.svg-halo / .svg-label-pill 徹底
 * - window.RefDiagrams.register 自動登録（1引数・2引数両対応）+ UMD エクスポート
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    var api = factory();
    root.RefDiagramsCbiExtra = api;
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

  // Light / Dark 両テーマ高コントラスト CSS トークン（WCAG AA 配慮＋既存フォールバック）
  var D = {
    axis: 'var(--diag-axis, var(--text-sub, #475569))',
    grid: 'var(--diag-grid, var(--border-color, #CBD5E1))',
    curve: 'var(--diag-curve, #0284C7)',
    accent: 'var(--diag-accent, #6D28D9)',
    warn: 'var(--diag-warn, #C2410C)',
    ok: 'var(--diag-ok, #047857)',
    bad: 'var(--diag-bad, #BE123C)',
    text: 'var(--diag-text, var(--text-main, #0F172A))',
    sub: 'var(--diag-text-sub, var(--text-sub, #475569))',
    halo: 'var(--diag-halo, var(--bg-surface, #FFFFFF))',
    pillBg: 'var(--diag-pill-bg, var(--bg-surface, #F8FAFC))',
    pillBorder: 'var(--diag-pill-border, var(--border-color, #CBD5E1))'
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
    var specs = [
      ['curve', D.curve],
      ['accent', D.accent],
      ['ok', D.ok],
      ['warn', D.warn],
      ['bad', D.bad],
      ['axis', D.axis]
    ];
    var out = '<defs>';
    for (var i = 0; i < specs.length; i++) {
      out +=
        '<marker id="arr-' + id + '-' + specs[i][0] + '" viewBox="0 0 10 10" refX="8" refY="5" ' +
        'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">' +
        '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + specs[i][1] + '"/>' +
        '</marker>';
    }
    return out + '</defs>';
  }

  function wrapSvg(id, ariaLabel, body, vb) {
    var viewBox = vb || '0 0 560 320';
    return (
      '<svg class="ref-diagram-svg" viewBox="' + viewBox + '" width="100%" preserveAspectRatio="xMidYMid meet" ' +
      'style="font-family:' + FONT_FAMILY + ';" role="img" aria-label="' + escapeXml(ariaLabel) + '" ' +
      'xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  function pillBox(x, y, w, h, label, strokeColor, textColor, fontSize) {
    var fs = Math.max(12, fontSize || 12.5);
    var cx = (x + w / 2).toFixed(1);
    var cy = (y + h / 2 + fs * 0.35).toFixed(1);
    return (
      '<g>' +
        '<rect class="svg-label-pill" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="7" ' +
        'fill="' + D.pillBg + '" stroke="' + (strokeColor || D.pillBorder) + '" stroke-width="1.5"/>' +
        '<text x="' + cx + '" y="' + cy + '" fill="' + (textColor || D.text) + '" ' +
        'font-size="' + fs + '" font-weight="700" text-anchor="middle">' +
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

  // =========================================================================
  // 1. 公共: 為替変動（円高・円安）と輸出入・物価フロー
  // =========================================================================
  function svgFxTradeFlow() {
    var id = 'cbi-diag-fx-trade-flow';
    var body =
      // タイトルピル
      pillBox(18, 16, 524, 30, '基準レート：1ドル＝150円（輸入品 100ドル＝15,000円）', D.pillBorder, D.text, 12.5) +

      // 左カラム: 円高 (1ドル＝120円)
      '<rect x="18" y="60" width="250" height="202" rx="10" fill="' + D.curve + '" fill-opacity="0.08" stroke="' + D.curve + '" stroke-width="1.7"/>' +
      pillBox(32, 70, 222, 30, '円高：1ドル＝120円', D.curve, D.curve, 13.5) +
      '<text x="143" y="122" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">円の価値が上昇（ドル安）</text>' +
      '<line x1="36" y1="134" x2="250" y2="134" stroke="' + D.grid + '" stroke-width="1.2"/>' +

      // 輸入ボックス
      '<rect class="svg-label-pill" x="32" y="146" width="222" height="48" rx="7" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.5"/>' +
      '<text x="143" y="166" fill="' + D.ok + '" font-size="12.5" font-weight="800" text-anchor="middle">輸入有利・物価低下</text>' +
      '<text x="143" y="185" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">100ドル → 12,000円（−3,000円）</text>' +

      // 輸出ボックス
      '<rect class="svg-label-pill" x="32" y="204" width="222" height="48" rx="7" fill="' + D.pillBg + '" stroke="' + D.bad + '" stroke-width="1.5"/>' +
      '<text x="143" y="224" fill="' + D.bad + '" font-size="12.5" font-weight="800" text-anchor="middle">輸出不利・収益圧迫</text>' +
      '<text x="143" y="243" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">100ドル売上 → 12,000円（減益）</text>' +

      // 右カラム: 円安 (1ドル＝180円)
      '<rect x="292" y="60" width="250" height="202" rx="10" fill="' + D.warn + '" fill-opacity="0.08" stroke="' + D.warn + '" stroke-width="1.7"/>' +
      pillBox(306, 70, 222, 30, '円安：1ドル＝180円', D.warn, D.warn, 13.5) +
      '<text x="417" y="122" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">円の価値が低下（ドル高）</text>' +
      '<line x1="310" y1="134" x2="524" y2="134" stroke="' + D.grid + '" stroke-width="1.2"/>' +

      // 輸出ボックス
      '<rect class="svg-label-pill" x="306" y="146" width="222" height="48" rx="7" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.5"/>' +
      '<text x="417" y="166" fill="' + D.ok + '" font-size="12.5" font-weight="800" text-anchor="middle">輸出有利・収益増</text>' +
      '<text x="417" y="185" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">100ドル売上 → 18,000円（増益）</text>' +

      // 輸入ボックス
      '<rect class="svg-label-pill" x="306" y="204" width="222" height="48" rx="7" fill="' + D.pillBg + '" stroke="' + D.bad + '" stroke-width="1.5"/>' +
      '<text x="417" y="224" fill="' + D.bad + '" font-size="12.5" font-weight="800" text-anchor="middle">輸入不利・物価上昇</text>' +
      '<text x="417" y="243" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">資源・食料の仕入額上昇</text>' +

      // 中央双方向矢印
      '<line x1="270" y1="160" x2="290" y2="160" stroke="' + D.axis + '" stroke-width="1.8" marker-start="url(#arr-' + id + '-axis)" marker-end="url(#arr-' + id + '-axis)"/>' +

      // 下部要点
      pillBox(18, 274, 524, 30, '判定則：1ドルあたりの円数字が小さい＝円高 ｜ 大きい＝円安', D.accent, D.text, 12.5);

    return wrapSvg(id, '為替レートの円高・円安と輸出入・物価への影響比較図', body, '0 0 560 320');
  }

  // =========================================================================
  // 2. 公共: ローレンツ曲線とジニ係数 G = A ÷ (A + B)
  // =========================================================================
  function svgLorenzGini() {
    var id = 'cbi-diag-lorenz-gini';
    var ox = 72;
    var oy = 256;
    var size = 204;

    // 曲線点 (正規化 x, y -> SVG座標)
    function px(x) { return (ox + x * size).toFixed(1); }
    function py(y) { return (oy - y * size).toFixed(1); }

    // 当初所得 (強い膨らみ: y = x^3.2) と再分配後 (緩やか: y = x^1.8)
    var rawPath = 'M ' + px(0) + ' ' + py(0);
    var redPath = 'M ' + px(0) + ' ' + py(0);
    var areaAPath = 'M ' + px(0) + ' ' + py(0) + ' L ' + px(1) + ' ' + py(1);
    var steps = 20;
    var rawPts = [];
    for (var i = 1; i <= steps; i++) {
      var t = i / steps;
      var yr = Math.pow(t, 3.2);
      var yd = Math.pow(t, 1.85);
      rawPath += ' L ' + px(t) + ' ' + py(yr);
      redPath += ' L ' + px(t) + ' ' + py(yd);
      rawPts.push([t, yr]);
    }
    for (var j = rawPts.length - 1; j >= 0; j--) {
      areaAPath += ' L ' + px(rawPts[j][0]) + ' ' + py(rawPts[j][1]);
    }
    areaAPath += ' Z';

    var body =
      // 正方形外枠 & グリッド
      '<rect x="' + ox + '" y="' + (oy - size) + '" width="' + size + '" height="' + size + '" fill="' + D.pillBg + '" stroke="' + D.grid + '" stroke-width="1.3"/>' +
      '<line x1="' + px(0.5) + '" y1="' + py(0) + '" x2="' + px(0.5) + '" y2="' + py(1) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      '<line x1="' + px(0) + '" y1="' + py(0.5) + '" x2="' + px(1) + '" y2="' + py(0.5) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +

      // 領域 A（不平等面積）塗りつぶし
      '<path d="' + areaAPath + '" fill="' + D.bad + '" fill-opacity="0.16" stroke="none"/>' +

      // 完全平等線 (y = x)
      '<line x1="' + px(0) + '" y1="' + py(0) + '" x2="' + px(1) + '" y2="' + py(1) + '" stroke="' + D.axis + '" stroke-width="2" stroke-dasharray="6 4"/>' +

      // 再分配所得曲線（緑）
      '<path d="' + redPath + '" fill="none" stroke="' + D.ok + '" stroke-width="2.6"/>' +
      // 当初所得曲線（赤）
      '<path d="' + rawPath + '" fill="none" stroke="' + D.bad + '" stroke-width="2.8"/>' +

      // 座標軸
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + (ox + size + 14) + '" y2="' + oy + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + ox + '" y2="' + (oy - size - 16) + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +

      // 軸ラベル
      haloText(ox - 12, oy + 18, '0', D.sub, 12, 'end', 700) +
      haloText(ox + size, oy + 20, '100%', D.sub, 12, 'middle', 700) +
      haloText(ox - 12, oy - size + 5, '100%', D.sub, 12, 'end', 700) +
      haloText(ox + size / 2, oy + 42, '人口の累積比率（低所得 → 高所得）', D.text, 12.5, 'middle', 700) +
      '<text transform="translate(26,' + (oy - size / 2) + ') rotate(-90)" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">所得の累積比率</text>' +

      // 領域 A・B ラベル
      haloText(px(0.49), py(0.36), 'A', D.bad, 15, 'middle', 800) +
      haloText(px(0.84), py(0.16), 'B', D.curve, 15, 'middle', 800) +
      haloText(px(0.36), py(0.56), '完全平等線', D.sub, 12, 'middle', 700) +

      // 右側解説カード
      '<rect x="306" y="34" width="236" height="238" rx="10" fill="' + D.pillBg + '" stroke="' + D.pillBorder + '" stroke-width="1.5"/>' +
      pillBox(322, 46, 204, 30, 'ジニ係数の計算公式', D.curve, D.curve, 13) +
      pillBox(322, 86, 204, 36, 'G ＝ A ÷ (A + B) ＝ 2A', D.bad, D.text, 13.5) +

      '<text x="322" y="146" fill="' + D.text + '" font-size="12" font-weight="700">0：完全平等（曲線＝対角線）</text>' +
      '<text x="322" y="168" fill="' + D.text + '" font-size="12" font-weight="700">1：完全不平等（1人が独占）</text>' +

      '<line x1="322" y1="184" x2="526" y2="184" stroke="' + D.grid + '" stroke-width="1.2"/>' +

      // 凡例
      '<line x1="322" y1="205" x2="352" y2="205" stroke="' + D.bad + '" stroke-width="3"/>' +
      '<text x="360" y="210" fill="' + D.bad + '" font-size="12" font-weight="700">当初所得（例：G ≒ 0.56）</text>' +
      '<line x1="322" y1="232" x2="352" y2="232" stroke="' + D.ok + '" stroke-width="3"/>' +
      '<text x="360" y="237" fill="' + D.ok + '" font-size="12" font-weight="700">再分配後（例：G ≒ 0.38）</text>' +
      '<text x="424" y="260" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">税・社会保障で格差縮小</text>';

    return wrapSvg(id, 'ローレンツ曲線とジニ係数（G=A÷(A+B)）および所得再分配の比較図', body, '0 0 560 318');
  }

  // =========================================================================
  // 3. 公共: 国連主要機関と安全保障理事会の拒否権構造
  // =========================================================================
  function svgUnOrgans() {
    var id = 'cbi-diag-un-organs';
    var body =
      // 上段中央: 総会
      '<rect x="172" y="18" width="216" height="62" rx="9" fill="' + D.curve + '" fill-opacity="0.10" stroke="' + D.curve + '" stroke-width="1.8"/>' +
      '<text x="280" y="42" fill="' + D.curve + '" font-size="13.5" font-weight="800" text-anchor="middle">国連総会</text>' +
      '<text x="280" y="64" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">全加盟国 1国1票（勧告のみ）</text>' +

      // 接続線
      '<path d="M 210 80 L 138 118" fill="none" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<path d="M 350 80 L 422 118" fill="none" stroke="' + D.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      haloText(152, 102, '非常任選出', D.sub, 12, 'end', 600) +
      haloText(408, 102, '委員選出', D.sub, 12, 'start', 600) +

      // 中段左: 安全保障理事会（重点）
      '<rect x="18" y="120" width="256" height="122" rx="10" fill="' + D.bad + '" fill-opacity="0.08" stroke="' + D.bad + '" stroke-width="1.8"/>' +
      pillBox(30, 130, 232, 28, '安全保障理事会（計15カ国）', D.bad, D.bad, 12.5) +
      '<text x="146" y="177" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">常任 5：米・英・仏・露・中</text>' +
      '<text x="146" y="198" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">非常任 10：任期 2年</text>' +
      pillBox(26, 208, 240, 26, '実質事項は拒否権あり（法的拘束力）', D.warn, D.warn, 12) +

      // 中段右: 経済社会理事会・ICJ・事務局
      '<rect x="300" y="120" width="242" height="56" rx="9" fill="' + D.ok + '" fill-opacity="0.10" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<text x="421" y="143" fill="' + D.ok + '" font-size="12.5" font-weight="800" text-anchor="middle">経済社会理事会</text>' +
      '<text x="421" y="164" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">人権・開発・WHO等と連携</text>' +

      '<rect x="300" y="186" width="242" height="56" rx="9" fill="' + D.accent + '" fill-opacity="0.10" stroke="' + D.accent + '" stroke-width="1.6"/>' +
      '<text x="421" y="209" fill="' + D.accent + '" font-size="12.5" font-weight="800" text-anchor="middle">国際司法裁判所（ICJ）</text>' +
      '<text x="421" y="230" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">国家間紛争・両国合意が必要</text>' +

      // 下段: 安保理採決ルール比較バー
      '<rect x="18" y="256" width="524" height="50" rx="8" fill="' + D.pillBg + '" stroke="' + D.pillBorder + '" stroke-width="1.4"/>' +
      '<text x="280" y="277" fill="' + D.warn + '" font-size="12.5" font-weight="800" text-anchor="middle">安保理の議決：手続事項＝9カ国以上の賛成 ｜ 実質事項＝常任5同意＋9カ国以上</text>' +
      '<text x="280" y="297" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">常任1カ国の「反対」＝否決（拒否権） ｜ 「棄権」なら可決可能</text>';

    return wrapSvg(id, '国際連合の主要機関と安全保障理事会の議決・拒否権構造図', body, '0 0 560 320');
  }

  // =========================================================================
  // 4. 生物基礎: 細胞周期と相対 DNA 量（2c → 4c → 2c）推移グラフ
  // =========================================================================
  function svgCellCycleDna() {
    var id = 'cbi-diag-cell-cycle-dna';
    var ox = 74;
    var baseY = 216;
    var y2c = 148;
    var y4c = 68;

    // 1周期分を明確に表示 (G1: 74..190, S: 190..286, G2: 286..346, M: 346..412, 次G1: 412..502)
    var xG1s = 74, xG1e = 190, xSe = 286, xG2e = 346, xMe = 412, xEnd = 510;

    var body =
      // 背景帯（各期の色分け）
      '<rect x="' + xG1s + '" y="46" width="' + (xG1e - xG1s) + '" height="' + (baseY - 46) + '" fill="' + D.curve + '" fill-opacity="0.08"/>' +
      '<rect x="' + xG1e + '" y="46" width="' + (xSe - xG1e) + '" height="' + (baseY - 46) + '" fill="' + D.warn + '" fill-opacity="0.10"/>' +
      '<rect x="' + xSe + '" y="46" width="' + (xG2e - xSe) + '" height="' + (baseY - 46) + '" fill="' + D.accent + '" fill-opacity="0.09"/>' +
      '<rect x="' + xG2e + '" y="46" width="' + (xMe - xG2e) + '" height="' + (baseY - 46) + '" fill="' + D.bad + '" fill-opacity="0.10"/>' +
      '<rect x="' + xMe + '" y="46" width="' + (xEnd - xMe) + '" height="' + (baseY - 46) + '" fill="' + D.curve + '" fill-opacity="0.05"/>' +

      // 水平補助破線
      '<line x1="' + ox + '" y1="' + y4c + '" x2="' + xEnd + '" y2="' + y4c + '" stroke="' + D.grid + '" stroke-width="1.2" stroke-dasharray="5 4"/>' +
      '<line x1="' + ox + '" y1="' + y2c + '" x2="' + xEnd + '" y2="' + y2c + '" stroke="' + D.grid + '" stroke-width="1.2" stroke-dasharray="5 4"/>' +

      // 座標軸
      '<line x1="' + ox + '" y1="' + baseY + '" x2="' + (xEnd + 18) + '" y2="' + baseY + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox + '" y1="' + baseY + '" x2="' + ox + '" y2="30" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +

      // DNA 量折れ線 (2c -> 4c -> 2c)
      '<polyline points="' +
        xG1s + ',' + y2c + ' ' +
        xG1e + ',' + y2c + ' ' +
        xSe + ',' + y4c + ' ' +
        xMe + ',' + y4c + ' ' +
        xMe + ',' + y2c + ' ' +
        xEnd + ',' + y2c +
      '" fill="none" stroke="' + D.ok + '" stroke-width="3.2" stroke-linejoin="round"/>' +

      // 分裂点のハイライト円
      '<circle cx="' + xG1e + '" cy="' + y2c + '" r="4.2" fill="' + D.warn + '"/>' +
      '<circle cx="' + xSe + '" cy="' + y4c + '" r="4.2" fill="' + D.warn + '"/>' +
      '<circle cx="' + xMe + '" cy="' + y4c + '" r="4.5" fill="' + D.bad + '"/>' +
      '<circle cx="' + xMe + '" cy="' + y2c + '" r="4.5" fill="' + D.bad + '"/>' +

      // Y軸目盛・ラベル
      haloText(ox - 12, y4c + 5, '4c', D.text, 12.5, 'end', 800) +
      haloText(ox - 12, y2c + 5, '2c', D.text, 12.5, 'end', 800) +
      haloText(ox - 12, baseY + 5, '0', D.sub, 12, 'end', 700) +
      '<text transform="translate(26,132) rotate(-90)" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">相対 DNA 量</text>' +

      // 各期ラベル（上部余白）
      pillBox(92, 16, 80, 24, 'G₁期', D.curve, D.curve, 12.5) +
      pillBox(200, 16, 76, 24, 'S期', D.warn, D.warn, 12.5) +
      pillBox(284, 16, 62, 24, 'G₂期', D.accent, D.accent, 12.5) +
      pillBox(352, 16, 56, 24, 'M期', D.bad, D.bad, 12.5) +
      pillBox(424, 16, 78, 24, '次のG₁', D.curve, D.sub, 12) +

      // 中央解説ラベル（ハロー付き）
      haloText(238, 122, 'DNA複製', D.warn, 12, 'middle', 800) +
      haloText(412, 114, '細胞質分裂', D.bad, 12, 'start', 800) +
      haloText(132, 190, '準備期', D.sub, 12, 'middle', 600) +
      haloText(316, 190, '2倍維持', D.sub, 12, 'middle', 600) +

      // 横軸ラベル
      haloText(292, 242, '経過時間（細胞周期 1周）', D.text, 12.5, 'middle', 700) +

      // 下部公式ピル
      pillBox(24, 260, 512, 34, '各期の所要時間 ＝ 全周期 T × (その期の細胞数 ÷ 観察した全細胞数)', D.ok, D.text, 12.5);

    return wrapSvg(id, '細胞周期（G1・S・G2・M期）と1細胞あたり相対DNA量の推移グラフ', body, '0 0 560 310');
  }

  // =========================================================================
  // 5. 生物基礎: 酸素解離曲線（肺胞・組織・ボーア効果）
  // =========================================================================
  function svgOxygenDissociation() {
    var id = 'cbi-diag-oxygen-dissociation';
    var ox = 74;
    var oy = 236;
    var w = 310;
    var h = 186;

    function sx(p) { return Math.round((ox + (p / 120) * w) * 10) / 10; }
    function sy(sat) { return Math.round((oy - (sat / 100) * h) * 10) / 10; }

    // ヒル式近似による滑らかな酸素解離曲線（肺胞: n=2.3, P50=27.8 → p=100で95.0% / 組織: n=2.7, P50=36.0 → p=30で38.0%）
    function makeCurve(p50, nExp) {
      var d = '';
      for (var p = 0; p <= 115; p += 2.5) {
        var sat = 100 * Math.pow(p, nExp) / (Math.pow(p, nExp) + Math.pow(p50, nExp));
        d += (p === 0 ? 'M ' : ' L ') + sx(p) + ' ' + sy(sat);
      }
      return d;
    }

    // 教科書定番プロット（肺胞: O2=100, CO2=40 -> 95% / 組織: O2=30, CO2=70 -> 38%）
    var pxAlv = sx(100), pyAlv = sy(95);
    var pxTis = sx(30), pyTis = sy(38);

    var body =
      // グリッド線
      '<line x1="' + sx(30) + '" y1="' + oy + '" x2="' + sx(30) + '" y2="' + (oy - h) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      '<line x1="' + sx(60) + '" y1="' + oy + '" x2="' + sx(60) + '" y2="' + (oy - h) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      '<line x1="' + sx(100) + '" y1="' + oy + '" x2="' + sx(100) + '" y2="' + (oy - h) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      '<line x1="' + ox + '" y1="' + sy(50) + '" x2="' + (ox + w) + '" y2="' + sy(50) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +
      '<line x1="' + ox + '" y1="' + sy(100) + '" x2="' + (ox + w) + '" y2="' + sy(100) + '" stroke="' + D.grid + '" stroke-width="1" stroke-dasharray="4 3"/>' +

      // 座標軸
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + (ox + w + 18) + '" y2="' + oy + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + ox + '" y2="' + (oy - h - 18) + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +

      // 2本の解離曲線
      '<path d="' + makeCurve(27.8, 2.3) + '" fill="none" stroke="' + D.curve + '" stroke-width="3"/>' +
      '<path d="' + makeCurve(36.0, 2.7) + '" fill="none" stroke="' + D.warn + '" stroke-width="3" stroke-dasharray="7 4"/>' +

      // ボーア効果シフト矢印
      '<line x1="' + sx(42) + '" y1="' + sy(78) + '" x2="' + sx(56) + '" y2="' + sy(78) + '" stroke="' + D.bad + '" stroke-width="2" marker-end="url(#arr-' + id + '-bad)"/>' +
      haloText(sx(72), sy(70), 'ボーア効果', D.bad, 12, 'middle', 800) +

      // 肺胞・組織プロット点と破線ガイド
      '<line x1="' + pxAlv + '" y1="' + oy + '" x2="' + pxAlv + '" y2="' + pyAlv + '" stroke="' + D.curve + '" stroke-width="1.5" stroke-dasharray="3 3"/>' +
      '<line x1="' + ox + '" y1="' + pyAlv + '" x2="' + pxAlv + '" y2="' + pyAlv + '" stroke="' + D.curve + '" stroke-width="1.5" stroke-dasharray="3 3"/>' +
      '<circle cx="' + pxAlv + '" cy="' + pyAlv + '" r="5.5" fill="' + D.curve + '" stroke="' + D.halo + '" stroke-width="1.5"/>' +
      pillBox(246, 22, 134, 26, '肺胞 (100, 95%)', D.curve, D.curve, 12) +

      '<line x1="' + pxTis + '" y1="' + oy + '" x2="' + pxTis + '" y2="' + pyTis + '" stroke="' + D.warn + '" stroke-width="1.5" stroke-dasharray="3 3"/>' +
      '<line x1="' + ox + '" y1="' + pyTis + '" x2="' + pxTis + '" y2="' + pyTis + '" stroke="' + D.warn + '" stroke-width="1.5" stroke-dasharray="3 3"/>' +
      '<circle cx="' + pxTis + '" cy="' + pyTis + '" r="5.5" fill="' + D.warn + '" stroke="' + D.halo + '" stroke-width="1.5"/>' +
      haloText(pxTis + 12, pyTis + 18, '組織 (30, 38%)', D.warn, 12, 'start', 800) +

      // 軸目盛
      haloText(ox - 10, sy(0) + 5, '0', D.sub, 12, 'end', 700) +
      haloText(ox - 10, sy(50) + 5, '50', D.sub, 12, 'end', 700) +
      haloText(ox - 10, sy(100) + 5, '100', D.sub, 12, 'end', 700) +
      haloText(sx(30), oy + 20, '30', D.sub, 12, 'middle', 700) +
      haloText(sx(60), oy + 20, '60', D.sub, 12, 'middle', 700) +
      haloText(sx(100), oy + 20, '100', D.sub, 12, 'middle', 700) +
      haloText(ox + w / 2, oy + 46, '酸素分圧 [mmHg]', D.text, 12.5, 'middle', 700) +
      '<text transform="translate(26,' + (oy - h / 2) + ') rotate(-90)" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">酸素ヘモグロビン [%]</text>' +

      // 右側計算パネル
      '<rect x="406" y="42" width="138" height="202" rx="9" fill="' + D.pillBg + '" stroke="' + D.pillBorder + '" stroke-width="1.5"/>' +
      '<line x1="418" y1="68" x2="444" y2="68" stroke="' + D.curve + '" stroke-width="3"/>' +
      '<text x="450" y="72" fill="' + D.curve + '" font-size="12" font-weight="800">CO₂ 40（肺）</text>' +
      '<line x1="418" y1="94" x2="444" y2="94" stroke="' + D.warn + '" stroke-width="3" stroke-dasharray="5 3"/>' +
      '<text x="450" y="98" fill="' + D.warn + '" font-size="12" font-weight="800">CO₂ 70（組織）</text>' +
      '<line x1="418" y1="114" x2="532" y2="114" stroke="' + D.grid + '" stroke-width="1.2"/>' +
      '<text x="475" y="136" fill="' + D.sub + '" font-size="12" font-weight="700" text-anchor="middle">放出率計算例</text>' +
      '<text x="475" y="160" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">(95 − 38) ÷ 95</text>' +
      pillBox(420, 174, 110, 30, '＝ 60% 放出', D.ok, D.ok, 12.5) +
      '<text x="475" y="226" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">高温度・低pHでも右へ</text>';

    return wrapSvg(id, '酸素解離曲線とボーア効果（肺胞CO₂40と組織CO₂70）の比較図', body, '0 0 560 302');
  }

  // =========================================================================
  // 6. 生物基礎: バイオーム分布マップ（年平均気温 × 年降水量）
  // =========================================================================
  function svgBiomeClimateMap() {
    var id = 'cbi-diag-biome-climate-map';
    // 横軸: 年降水量 0..4000 mm (x: 78..532, width=454), 縦軸: 年平均気温 上 30℃ -> 下 -10℃ (y: 36..244, h=208)
    // ※高校教科書で直感的な「上が高温 30℃・下が低温 −10℃」で目盛を明確表示
    var ox = 78;
    var oy = 244;
    var gw = 454;
    var gh = 208;
    function fx(rain) { return Math.round((ox + (rain / 4000) * gw) * 10) / 10; }
    function fy(temp) { return Math.round((oy - ((temp + 10) / 40) * gh) * 10) / 10; }

    function biomeBox(rain0, rain1, t0, t1, label, color) {
      var x = fx(rain0);
      var w = fx(rain1) - x;
      var y = fy(t1);
      var h = fy(t0) - y;
      var cx = Math.round((x + w / 2) * 10) / 10;
      var cy = Math.round((y + h / 2 + 4.5) * 10) / 10;
      return (
        '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" ' +
        'rx="6" fill="' + color + '" fill-opacity="0.16" stroke="' + color + '" stroke-width="1.6"/>' +
        haloText(cx, cy, label, color, 12, 'middle', 800)
      );
    }

    var body =
      // 背景グリッド
      '<rect x="' + ox + '" y="36" width="' + gw + '" height="' + gh + '" fill="' + D.pillBg + '" stroke="' + D.grid + '" stroke-width="1.2"/>' +

      // 各バイオーム領域（重なりゼロ・文字幅十分設計）
      biomeBox(0, 820, -10, -1, 'ツンドラ', D.sub) +
      biomeBox(320, 1480, 0, 7, '針葉樹林', D.curve) +
      biomeBox(0, 560, 8, 29, '砂漠', D.warn) +
      biomeBox(600, 1420, 8, 17, 'ステップ', D.warn) +
      biomeBox(600, 1600, 18, 29, 'サバナ', D.warn) +
      biomeBox(1480, 2500, 8, 13, '硬葉樹林', D.accent) +
      biomeBox(1620, 2720, 14, 19, '照葉樹林', D.ok) +
      biomeBox(1620, 2720, 1, 7, '夏緑樹林', D.ok) +
      biomeBox(2780, 3980, 20, 29, '熱帯多雨林', D.ok) +

      // 座標軸
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + (ox + gw + 12) + '" y2="' + oy + '" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="' + ox + '" y1="' + oy + '" x2="' + ox + '" y2="22" stroke="' + D.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +

      // Y軸目盛（年平均気温）
      haloText(ox - 10, fy(-10) + 4, '−10℃', D.sub, 12, 'end', 700) +
      haloText(ox - 10, fy(0) + 4, '0℃', D.sub, 12, 'end', 700) +
      haloText(ox - 10, fy(10) + 4, '10℃', D.sub, 12, 'end', 700) +
      haloText(ox - 10, fy(20) + 4, '20℃', D.sub, 12, 'end', 700) +
      haloText(ox - 10, fy(30) + 4, '30℃', D.sub, 12, 'end', 700) +
      '<text transform="translate(22,140) rotate(-90)" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">年平均気温 [℃]</text>' +

      // X軸目盛（年降水量）
      haloText(fx(0), oy + 20, '0', D.sub, 12, 'middle', 700) +
      haloText(fx(1000), oy + 20, '1000', D.sub, 12, 'middle', 700) +
      haloText(fx(2000), oy + 20, '2000', D.sub, 12, 'middle', 700) +
      haloText(fx(3000), oy + 20, '3000', D.sub, 12, 'middle', 700) +
      haloText(fx(4000), oy + 20, '4000', D.sub, 12, 'middle', 700) +
      haloText(ox + gw / 2, oy + 46, '年降水量 [mm]（少雨：荒原・草原 → 多雨：森林）', D.text, 12.5, 'middle', 700) +

      // 上部補足ピル（重なりゼロ）
      pillBox(78, 6, 454, 24, '同気温帯では降水量が少ない順に 森林 → 草原 → 砂漠', D.pillBorder, D.text, 12);

    return wrapSvg(id, '年平均気温と年降水量による世界の主要バイオーム分布マップ', body, '0 0 560 310');
  }

  // =========================================================================
  // 7. 情報Ⅰ: 公開鍵暗号とデジタル署名・認証局（CA）フロー
  // =========================================================================
  function svgCryptoSignature() {
    var id = 'cbi-diag-crypto-signature';
    var body =
      // 上段: 公開鍵暗号（秘密保持・盗聴防止）
      '<rect x="16" y="16" width="528" height="122" rx="10" fill="' + D.curve + '" fill-opacity="0.07" stroke="' + D.curve + '" stroke-width="1.6"/>' +
      pillBox(28, 26, 262, 26, '① 公開鍵暗号（盗聴防止・秘密保持）', D.curve, D.curve, 12.5) +

      pillBox(30, 68, 98, 52, '送信者', D.pillBorder, D.text, 13) +
      '<line x1="130" y1="94" x2="216" y2="94" stroke="' + D.curve + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-curve)"/>' +
      haloText(173, 84, '暗号化', D.curve, 12, 'middle', 700) +

      '<rect class="svg-label-pill" x="218" y="64" width="124" height="60" rx="8" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.6"/>' +
      '<text x="280" y="88" fill="' + D.curve + '" font-size="12" font-weight="800" text-anchor="middle">受信者の公開鍵</text>' +
      '<text x="280" y="110" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">→ 暗号文を送信</text>' +

      '<line x1="344" y1="94" x2="430" y2="94" stroke="' + D.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      haloText(387, 84, '復号', D.ok, 12, 'middle', 700) +

      '<rect class="svg-label-pill" x="432" y="64" width="100" height="60" rx="8" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<text x="482" y="88" fill="' + D.ok + '" font-size="12" font-weight="800" text-anchor="middle">受信者</text>' +
      '<text x="482" y="110" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">本人の秘密鍵</text>' +

      // 下段: デジタル署名（なりすまし・改ざん防止）
      '<rect x="16" y="152" width="528" height="122" rx="10" fill="' + D.warn + '" fill-opacity="0.07" stroke="' + D.warn + '" stroke-width="1.6"/>' +
      pillBox(28, 162, 304, 26, '② デジタル署名（本人確認・改ざん検知）', D.warn, D.warn, 12.5) +

      '<rect class="svg-label-pill" x="30" y="200" width="100" height="60" rx="8" fill="' + D.pillBg + '" stroke="' + D.warn + '" stroke-width="1.6"/>' +
      '<text x="80" y="224" fill="' + D.warn + '" font-size="12" font-weight="800" text-anchor="middle">送信者</text>' +
      '<text x="80" y="246" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">本人の秘密鍵</text>' +

      '<line x1="132" y1="230" x2="216" y2="230" stroke="' + D.warn + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-warn)"/>' +
      haloText(174, 220, '署名付与', D.warn, 12, 'middle', 700) +

      '<rect class="svg-label-pill" x="218" y="200" width="124" height="60" rx="8" fill="' + D.pillBg + '" stroke="' + D.accent + '" stroke-width="1.6"/>' +
      '<text x="280" y="224" fill="' + D.accent + '" font-size="12" font-weight="800" text-anchor="middle">ハッシュ値＋署名</text>' +
      '<text x="280" y="246" fill="' + D.sub + '" font-size="12" font-weight="600" text-anchor="middle">公開鍵で検証</text>' +

      '<line x1="344" y1="230" x2="430" y2="230" stroke="' + D.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      haloText(387, 220, '一致確認', D.ok, 12, 'middle', 700) +

      '<rect class="svg-label-pill" x="432" y="200" width="100" height="60" rx="8" fill="' + D.pillBg + '" stroke="' + D.ok + '" stroke-width="1.6"/>' +
      '<text x="482" y="224" fill="' + D.ok + '" font-size="12" font-weight="800" text-anchor="middle">受信者</text>' +
      '<text x="482" y="246" fill="' + D.text + '" font-size="12" font-weight="600" text-anchor="middle">送信者公開鍵</text>' +

      // 最下段: 認証局 CA バー
      pillBox(16, 286, 528, 28, '認証局（CA）が電子証明書を発行し、公開鍵が正当な本人のものかを保証', D.accent, D.text, 12);

    return wrapSvg(id, '公開鍵暗号とデジタル署名・認証局（CA）の鍵の向きフロー図', body, '0 0 560 326');
  }

  // =========================================================================
  // 8. 情報Ⅰ: ハフマン符号木と 2次元偶数パリティ誤り検出
  // =========================================================================
  function svgHuffmanParity() {
    var id = 'cbi-diag-huffman-parity';
    // 左側: ハフマン木 (A=0.50 -> 0, B=0.25 -> 10, C=0.15 -> 110, D=0.10 -> 111)
    var body =
      '<rect x="16" y="16" width="268" height="252" rx="10" fill="' + D.curve + '" fill-opacity="0.06" stroke="' + D.curve + '" stroke-width="1.5"/>' +
      pillBox(30, 26, 240, 26, 'ハフマン符号木（可変長）', D.curve, D.curve, 12.5) +

      // 木のエッジ（各葉ピルの上辺中央へ接続）
      '<line x1="150" y1="78" x2="69" y2="124" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="150" y1="78" x2="206" y2="124" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="206" y1="124" x2="134" y2="176" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="206" y1="124" x2="232" y2="176" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="232" y1="176" x2="164" y2="228" stroke="' + D.axis + '" stroke-width="2"/>' +
      '<line x1="232" y1="176" x2="242" y2="228" stroke="' + D.axis + '" stroke-width="2"/>' +

      // 枝の 0 / 1 ラベル（ハロー付き）
      haloText(104, 98, '0', D.ok, 12.5, 'middle', 800) +
      haloText(188, 98, '1', D.warn, 12.5, 'middle', 800) +
      haloText(162, 150, '0', D.ok, 12.5, 'middle', 800) +
      haloText(228, 150, '1', D.warn, 12.5, 'middle', 800) +
      haloText(190, 204, '0', D.ok, 12.5, 'middle', 800) +
      haloText(246, 204, '1', D.warn, 12.5, 'middle', 800) +

      // 内部節点
      '<circle cx="150" cy="78" r="14" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.8"/>' +
      '<text x="150" y="83" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">1.0</text>' +
      '<circle cx="206" cy="124" r="14" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.8"/>' +
      '<text x="206" y="129" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">.50</text>' +
      '<circle cx="232" cy="176" r="14" fill="' + D.pillBg + '" stroke="' + D.curve + '" stroke-width="1.8"/>' +
      '<text x="232" y="181" fill="' + D.text + '" font-size="12" font-weight="700" text-anchor="middle">.25</text>' +

      // 葉（符号割当ピル：余白十分）
      pillBox(30, 124, 78, 28, 'A：0', D.ok, D.ok, 12) +
      pillBox(92, 176, 84, 28, 'B：10', D.curve, D.curve, 12) +
      pillBox(128, 228, 72, 28, 'C：110', D.warn, D.warn, 12) +
      pillBox(208, 228, 68, 28, 'D：111', D.bad, D.bad, 12) +

      // 右側: 2次元偶数パリティビット行列
      '<rect x="298" y="16" width="246" height="252" rx="10" fill="' + D.warn + '" fill-opacity="0.06" stroke="' + D.warn + '" stroke-width="1.5"/>' +
      pillBox(312, 26, 218, 26, '2次元偶数パリティ誤り検出', D.warn, D.warn, 12.5);

    // 4×4 行列（データ 3×3 + 右/下パリティ）。(row=1, col=2) で 1ビット反転した例
    // 正データ: [1,0,1|0], [0,1,1|0], [1,1,0|0], 列P=[0,0,0]
    // 受信エラー: row1 col2 が 1->0 に反転 → row1 と col2 の両方が奇数！
    var grid = [
      ['1', '0', '1', '0'],
      ['0', '1', '0', '0'],
      ['1', '1', '0', '0'],
      ['0', '0', '0', '']
    ];
    var gx0 = 330;
    var gy0 = 76;
    var cs = 46;

    for (var r = 0; r < 4; r++) {
      for (var c = 0; c < 4; c++) {
        if (r === 3 && c === 3) continue;
        var x = gx0 + c * cs;
        var y = gy0 + r * 36;
        var isErr = (r === 1 && c === 2);
        var isParLine = (r === 1 && c === 3) || (r === 3 && c === 2);
        var isParityCell = (r === 3 || c === 3);
        var bg = isErr ? D.bad : (isParLine ? D.warn : D.pillBg);
        var op = isErr ? '0.24' : (isParLine ? '0.18' : '1');
        var st = isErr ? D.bad : (isParLine ? D.warn : (isParityCell ? D.curve : D.grid));
        body +=
          '<rect x="' + x + '" y="' + y + '" width="40" height="30" rx="5" fill="' + bg + '" fill-opacity="' + op + '" stroke="' + st + '" stroke-width="' + (isErr || isParLine ? '2' : '1.2') + '"/>' +
          '<text x="' + (x + 20) + '" y="' + (y + 20) + '" fill="' + (isErr ? D.bad : (isParityCell ? D.curve : D.text)) + '" font-size="13" font-weight="800" text-anchor="middle">' + grid[r][c] + '</text>';
      }
    }
    body +=
      haloText(489, 70, '行P', D.curve, 12, 'middle', 700) +
      haloText(350, 232, '列P', D.curve, 12, 'middle', 700) +
      pillBox(314, 238, 214, 24, '奇数行2 × 奇数列3 → 特定訂正', D.bad, D.bad, 12) +

      // 最下段まとめ
      pillBox(16, 280, 528, 28, '平均符号長 ＝ 0.50×1 + 0.25×2 + 0.15×3 + 0.10×3 ＝ 1.75 bit/文字', D.pillBorder, D.text, 12);

    return wrapSvg(id, 'ハフマン符号木と2次元偶数パリティビットの誤り位置特定図', body, '0 0 560 322');
  }

  // =========================================================================
  // 9. 情報Ⅰ: モンテカルロ法による円周率 π 推定
  // =========================================================================
  function svgMonteCarlo() {
    var id = 'cbi-diag-monte-carlo';
    var ox = 66;
    var oy = 250;
    var size = 196;

    // 決定論的 LCG 擬似乱数で再現性ある 55 点を描画（円内=ok, 円外=bad）
    var seed = 1234567;
    function nextRand() {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    }

    var dots = '';
    var inside = 0;
    var total = 60;
    for (var i = 0; i < total; i++) {
      var rx = 0.04 + nextRand() * 0.92;
      var ry = 0.04 + nextRand() * 0.92;
      var inCircle = (rx * rx + ry * ry) <= 1.0;
      if (inCircle) inside++;
      var cx = (ox + rx * size).toFixed(1);
      var cy = (oy - ry * size).toFixed(1);
      dots += '<circle cx="' + cx + '" cy="' + cy + '" r="3.4" fill="' + (inCircle ? D.ok : D.bad) + '" fill-opacity="0.88"/>';
    }
    var piEst = (4 * inside / total).toFixed(2);

    var body =
      // 正方形 (0..1, 0..1)
      '<rect x="' + ox + '" y="' + (oy - size) + '" width="' + size + '" height="' + size + '" fill="' + D.pillBg + '" stroke="' + D.axis + '" stroke-width="1.8"/>' +
      // 四分円 (x² + y² ≦ 1)
      '<path d="M ' + ox + ' ' + oy + ' L ' + (ox + size) + ' ' + oy + ' A ' + size + ' ' + size + ' 0 0 0 ' + ox + ' ' + (oy - size) + ' Z" ' +
      'fill="' + D.ok + '" fill-opacity="0.11" stroke="' + D.ok + '" stroke-width="2.4"/>' +
      dots +

      // 軸ラベル
      haloText(ox - 10, oy + 18, '0', D.sub, 12, 'end', 700) +
      haloText(ox + size, oy + 20, '1', D.sub, 12, 'middle', 700) +
      haloText(ox - 12, oy - size + 5, '1', D.sub, 12, 'end', 700) +
      haloText(ox + size / 2, oy + 38, 'x（一様乱数 0〜1）', D.text, 12.5, 'middle', 700) +
      '<text transform="translate(24,' + (oy - size / 2) + ') rotate(-90)" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">y（一様乱数 0〜1）</text>' +
      pillBox(ox + 18, 16, 160, 26, 'x² + y² ≦ 1 の領域', D.ok, D.ok, 12) +

      // 右側解説パネル
      '<rect x="292" y="34" width="250" height="226" rx="10" fill="' + D.pillBg + '" stroke="' + D.pillBorder + '" stroke-width="1.5"/>' +
      pillBox(308, 46, 218, 28, '面積比から π を推定', D.curve, D.curve, 13) +
      '<text x="417" y="98" fill="' + D.text + '" font-size="12.5" font-weight="700" text-anchor="middle">四分円面積 ÷ 正方形面積</text>' +
      pillBox(308, 110, 218, 32, 'π ÷ 4 ≒ 円内点数 ÷ 総数', D.accent, D.text, 12.5) +

      // 凡例と実測表示
      '<circle cx="326" cy="166" r="5" fill="' + D.ok + '"/>' +
      '<text x="340" y="170" fill="' + D.ok + '" font-size="12" font-weight="700">円内：' + inside + ' / ' + total + ' 点</text>' +
      '<circle cx="326" cy="192" r="5" fill="' + D.bad + '"/>' +
      '<text x="340" y="196" fill="' + D.bad + '" font-size="12" font-weight="700">円外：' + (total - inside) + ' / ' + total + ' 点</text>' +
      pillBox(308, 212, 218, 34, '推定値 π ≒ 4×' + inside + '÷' + total + ' ＝ ' + piEst, D.warn, D.warn, 12.5);

    return wrapSvg(id, 'モンテカルロ法による第1象限単位円と円周率πの推定モデル図', body, '0 0 560 306');
  }

  var DIAGRAMS = {
    'cbi-diag-fx-trade-flow': {
      title: '為替レート変動（円高・円安）と輸出入・物価',
      caption: '1ドルあたりの円数字が小さくなると円高（輸入有利・物価低下）、大きくなると円安（輸出有利・輸入物価上昇）となる。',
      render: svgFxTradeFlow
    },
    'cbi-diag-lorenz-gini': {
      title: 'ローレンツ曲線とジニ係数（G = A ÷ (A + B)）',
      caption: '完全平等線とローレンツ曲線で囲まれた面積 A が大きいほど不平等であり、税と社会保障の再分配で曲線は対角線へ近づく。',
      render: svgLorenzGini
    },
    'cbi-diag-un-organs': {
      title: '国連の主要機関と安保理・拒否権の仕組み',
      caption: '総会は1国1票の勧告機関、安全保障理事会は法的拘束力を持ち、実質事項は常任5カ国の同意を含む9カ国以上の賛成で可決される。',
      render: svgUnOrgans
    },
    'cbi-diag-cell-cycle-dna': {
      title: '細胞周期と相対 DNA 量（2c → 4c → 2c）',
      caption: 'S期で DNA が複製されて 2c から 4c に倍増し、M期終期の細胞質分裂で 2つの娘細胞へ分配され 2c に戻る。',
      render: svgCellCycleDna
    },
    'cbi-diag-oxygen-dissociation': {
      title: '酸素解離曲線とボーア効果（肺胞・組織）',
      caption: '組織では CO₂ 分圧が高く曲線が右下方へシフトするため（ボーア効果）、ヘモグロビンが酸素を放出しやすくなる。',
      render: svgOxygenDissociation
    },
    'cbi-diag-biome-climate-map': {
      title: '年平均気温と年降水量によるバイオーム分布',
      caption: '気温と降水量の組合せで森林・草原・砂漠が決まる。夏に乾燥する温帯では硬葉樹林、湿潤な暖温帯では照葉樹林が成立する。',
      render: svgBiomeClimateMap
    },
    'cbi-diag-crypto-signature': {
      title: '公開鍵暗号とデジタル署名・認証局（CA）',
      caption: '公開鍵暗号は受信者の公開鍵で暗号化（秘密保持）、デジタル署名は送信者の秘密鍵で署名（本人確認・改ざん検知）する。',
      render: svgCryptoSignature
    },
    'cbi-diag-huffman-parity': {
      title: 'ハフマン符号木と2次元偶数パリティビット',
      caption: '出現頻度の高い文字に短い符号を割り当てて圧縮する。2次元パリティは縦横の奇数行・奇数列の交点から1ビット誤りを特定できる。',
      render: svgHuffmanParity
    },
    'cbi-diag-monte-carlo': {
      title: 'モンテカルロ法による円周率 π 推定',
      caption: '一様乱数点を正方形内に打ち、四分円 x² + y² ≦ 1 に入った割合を 4倍して π を近似する。試行数が多いほど精度が高まる。',
      render: svgMonteCarlo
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
