/**
 * Reference Diagrams Social Module - 歴史総合・世界史探究・公共用 高コントラスト SVG 図解
 * ライト（Ocean Glass）・ダーク（Abyss）両テーマの --diag-* / --text-* CSS 変数に追従する。
 * UMD 形式によりブラウザ（RefDiagrams.register 連携）と Node VM（module.exports）の双方で動作する。
 */
(function (root, factory) {
  const api = factory();
  if (root && root.RefDiagrams && typeof root.RefDiagrams.register === 'function') {
    root.RefDiagrams.register(api.DIAGRAMS);
  }
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  } else {
    root.RefDiagramsSocial = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  // ライト・ダーク両テーマ追従トークン（--diag-* を優先し未定義時は既存テーマ変数へフォールバック）
  const C = {
    axis: 'var(--diag-axis, var(--text-sub))',
    grid: 'var(--diag-grid, var(--border-color))',
    curve: 'var(--diag-curve, var(--brand-primary))',
    accent: 'var(--diag-accent, var(--brand-accent, var(--brand-primary)))',
    warn: 'var(--diag-warn, var(--status-review))',
    ok: 'var(--diag-ok, var(--status-correct))',
    bad: 'var(--diag-bad, var(--status-wrong))',
    text: 'var(--diag-text, var(--text-main))',
    sub: 'var(--diag-text-sub, var(--text-sub))',
    halo: 'var(--diag-halo, var(--bg-surface))',
    pillBg: 'var(--diag-pill-bg, var(--bg-surface))',
    pillBorder: 'var(--diag-pill-border, var(--border-color))'
  };

  const FONT_FAMILY = "var(--font-main, 'Noto Sans JP', 'Hiragino Sans', 'Meiryo', sans-serif)";

  function escapeXml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function arrowDefs(id) {
    const specs = [
      ['axis', C.axis],
      ['curve', C.curve],
      ['accent', C.accent],
      ['ok', C.ok],
      ['warn', C.warn],
      ['bad', C.bad]
    ];
    return (
      '<defs>' +
      specs.map(function (pair) {
        return (
          '<marker id="arr-' + id + '-' + pair[0] + '" viewBox="0 0 10 10" refX="8" refY="5" ' +
          'markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + pair[1] + '"/>' +
          '</marker>'
        );
      }).join('') +
      '</defs>'
    );
  }

  function wrapSvg(id, ariaLabel, body, vb) {
    const viewBox = vb || '0 0 440 240';
    return (
      '<svg class="ref-diagram-svg ref-diagram-social-svg" viewBox="' + viewBox + '" width="100%" ' +
      'preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + escapeXml(ariaLabel) + '" ' +
      'font-family="' + FONT_FAMILY + '" xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id) +
      body +
      '</svg>'
    );
  }

  function haloText(x, y, text, opts) {
    const o = opts || {};
    const fill = o.fill || C.text;
    const size = o.size || 10;
    const weight = o.weight || 700;
    const anchor = o.anchor || 'middle';
    const cls = o.cls ? 'svg-halo ' + o.cls : 'svg-halo';
    const tabular = o.tabular ? ' style="font-variant-numeric: tabular-nums"' : '';
    return (
      '<text class="' + cls + '" x="' + x + '" y="' + y + '" fill="' + fill + '" ' +
      'font-size="' + size + '" font-weight="' + weight + '" text-anchor="' + anchor + '" ' +
      'stroke="' + C.halo + '" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' + tabular + '>' +
      escapeXml(text) +
      '</text>'
    );
  }

  function labelPill(cx, cy, w, h, text, opts) {
    const o = opts || {};
    const x = (cx - w / 2).toFixed(1);
    const y = (cy - h / 2).toFixed(1);
    const border = o.border || C.pillBorder;
    const fill = o.fill || C.text;
    const bg = o.bg || C.pillBg;
    const size = o.size || 9.5;
    const weight = o.weight || 700;
    const tabular = o.tabular ? ' style="font-variant-numeric: tabular-nums"' : '';
    return (
      '<g class="svg-label-pill">' +
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + (o.rx || 6) + '" ' +
      'fill="' + bg + '" stroke="' + border + '" stroke-width="1.15"/>' +
      '<text x="' + cx + '" y="' + (cy + size * 0.36).toFixed(1) + '" fill="' + fill + '" ' +
      'font-size="' + size + '" font-weight="' + weight + '" text-anchor="middle"' + tabular + '>' +
      escapeXml(text) +
      '</text>' +
      '</g>'
    );
  }

  function nodeCard(x, y, w, h, title, lines, accentColor, opts) {
    const o = opts || {};
    const titleSize = o.titleSize || 10.5;
    const lineSize = o.lineSize || 9;
    const headerH = o.headerH || 20;
    const lineGap = o.lineGap || 13;
    const out = [
      '<g class="svg-node-card">',
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="8" ' +
      'fill="' + C.pillBg + '" stroke="' + accentColor + '" stroke-width="1.4"/>',
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + headerH + '" rx="8" ' +
      'fill="' + accentColor + '" fill-opacity="0.14"/>',
      '<line x1="' + x + '" y1="' + (y + headerH) + '" x2="' + (x + w) + '" y2="' + (y + headerH) + '" ' +
      'stroke="' + accentColor + '" stroke-opacity="0.35" stroke-width="1"/>',
      '<text x="' + (x + w / 2) + '" y="' + (y + headerH * 0.68).toFixed(1) + '" fill="' + accentColor + '" ' +
      'font-size="' + titleSize + '" font-weight="700" text-anchor="middle" style="font-variant-numeric: tabular-nums">' +
      escapeXml(title) + '</text>'
    ];
    for (let i = 0; i < lines.length; i++) {
      const ly = y + headerH + 14 + i * lineGap;
      out.push(
        '<text x="' + (x + w / 2) + '" y="' + ly + '" fill="' + C.text + '" ' +
        'font-size="' + lineSize + '" font-weight="600" text-anchor="middle" style="font-variant-numeric: tabular-nums">' +
        escapeXml(lines[i]) + '</text>'
      );
    }
    out.push('</g>');
    return out.join('');
  }

  // 1. 歴史総合：近代化の連動フロー（18〜19世紀）
  function svgRekishiModernFlow() {
    const id = 'soc-rekishi-modern-flow';
    const body =
      // タイトル行
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '18〜19世紀：西洋の二重革命と東アジアの開国・近代化</text>' +
      // 上段トラック（西洋）
      '<text x="14" y="42" fill="' + C.curve + '" font-size="9.5" font-weight="700">西洋・世界市場</text>' +
      nodeCard(14, 48, 122, 54, '1760s 産業革命', ['蒸気機関・工場制', '世界の工場化と市場拡大'], C.curve, { headerH: 18, titleSize: 10, lineSize: 8.8 }) +
      '<line x1="138" y1="75" x2="156" y2="75" stroke="' + C.curve + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-curve)"/>' +
      nodeCard(159, 48, 122, 54, '1776/89 市民革命', ['アメリカ独立・人権宣言', '立憲制・国民国家の形成'], C.curve, { headerH: 18, titleSize: 10, lineSize: 8.8 }) +
      '<line x1="283" y1="75" x2="301" y2="75" stroke="' + C.warn + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-warn)"/>' +
      nodeCard(304, 48, 122, 54, '19c後半 帝国主義', ['資本輸出・植民地分割', '東アジアへ軍事・経済進出'], C.warn, { headerH: 18, titleSize: 10, lineSize: 8.8 }) +
      // 連動矢印（上段 → 下段）
      '<line x1="75" y1="104" x2="152" y2="146" stroke="' + C.warn + '" stroke-width="1.5" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-warn)"/>' +
      labelPill(102, 125, 88, 16, '軍事圧力・商品市場', { border: C.warn, fill: C.warn, size: 8.5 }) +
      '<line x1="220" y1="104" x2="275" y2="146" stroke="' + C.ok + '" stroke-width="1.5" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-ok)"/>' +
      labelPill(260, 125, 82, 16, '近代法・立憲思想', { border: C.ok, fill: C.ok, size: 8.5 }) +
      // 下段トラック（東アジア・日本）
      '<text x="14" y="142" fill="' + C.ok + '" font-size="9.5" font-weight="700">東アジア・日本</text>' +
      nodeCard(14, 149, 92, 62, '伝統秩序', ['清：冊封と朝貢', '日本：鎖国と四つの口'], C.axis, { headerH: 18, titleSize: 9.8, lineSize: 8.5, lineGap: 14 }) +
      '<line x1="108" y1="180" x2="122" y2="180" stroke="' + C.bad + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-bad)"/>' +
      nodeCard(125, 149, 96, 62, '開国と不平等条約', ['アヘン戦争・南京条約', '領事裁判権・関税欠如'], C.bad, { headerH: 18, titleSize: 9.5, lineSize: 8.3, lineGap: 14 }) +
      '<line x1="223" y1="180" x2="237" y2="180" stroke="' + C.ok + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-ok)"/>' +
      nodeCard(240, 149, 92, 62, '明治維新・近代化', ['廃藩置県・地租改正', '殖産興業・帝国憲法'], C.ok, { headerH: 18, titleSize: 9.5, lineSize: 8.5, lineGap: 14 }) +
      '<line x1="334" y1="180" x2="348" y2="180" stroke="' + C.accent + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-accent)"/>' +
      nodeCard(351, 149, 76, 62, '条約改正', ['日清・日露戦争', '1894/1911達成'], C.accent, { headerH: 18, titleSize: 9.5, lineSize: 8.3, lineGap: 14 }) +
      // フッター要点
      '<text x="220" y="229" fill="' + C.sub + '" font-size="9" font-weight="600" text-anchor="middle">' +
      '対外危機への対応が「伝統的華夷秩序」から「主権国家・立憲体制」への転換を促した</text>';
    return wrapSvg(id, '18〜19世紀の西洋と東アジアの近代化連動フロー図', body, '0 0 440 240');
  }

  // 2. 歴史総合：ヴェルサイユ体制 vs ワシントン体制
  function svgRekishiVersaillesWashington() {
    const id = 'soc-rekishi-versailles-washington';
    const body =
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '戦間期の二大国際秩序：ヴェルサイユ体制とワシントン体制</text>' +
      // 左：ヴェルサイユ体制
      '<rect x="14" y="28" width="198" height="142" rx="10" fill="' + C.curve + '" fill-opacity="0.06" stroke="' + C.curve + '" stroke-width="1.4"/>' +
      labelPill(113, 38, 166, 18, 'ヴェルサイユ体制（欧州・1919〜）', { border: C.curve, fill: C.curve, size: 9.5, tabular: true }) +
      '<text x="26" y="64" fill="' + C.text + '" font-size="9.5" font-weight="700">中心条約・機構</text>' +
      '<text x="26" y="79" fill="' + C.sub + '" font-size="9">・ヴェルサイユ条約（独へ巨額賠償・領土割譲）</text>' +
      '<text x="26" y="93" fill="' + C.sub + '" font-size="9">・国際連盟（1920発足：全会一致制）</text>' +
      '<text x="26" y="112" fill="' + C.text + '" font-size="9.5" font-weight="700">特徴と安定化</text>' +
      '<text x="26" y="127" fill="' + C.sub + '" font-size="9">・民族自決（東欧に新国家多数誕生）</text>' +
      '<text x="26" y="141" fill="' + C.sub + '" font-size="9">・ロカルノ条約(1925)と不戦条約(1928)</text>' +
      '<text x="26" y="157" fill="' + C.warn + '" font-size="9" font-weight="700">課題：敗戦国排除・米の不参加とソ連孤立</text>' +
      // 右：ワシントン体制
      '<rect x="228" y="28" width="198" height="142" rx="10" fill="' + C.ok + '" fill-opacity="0.06" stroke="' + C.ok + '" stroke-width="1.4"/>' +
      labelPill(327, 38, 174, 18, 'ワシントン体制（太平洋・1921〜）', { border: C.ok, fill: C.ok, size: 9.5, tabular: true }) +
      '<text x="240" y="64" fill="' + C.text + '" font-size="9.5" font-weight="700">三大条約の枠組み</text>' +
      '<text x="240" y="79" fill="' + C.sub + '" font-size="9">・四カ国条約：太平洋現状維持（日英同盟廃棄）</text>' +
      '<text x="240" y="93" fill="' + C.sub + '" font-size="9">・九カ国条約：中国主権尊重・門戸開放</text>' +
      '<text x="240" y="107" fill="' + C.sub + '" font-size="9">・海軍軍縮条約：主力艦保有比率 米5:英5:日3</text>' +
      '<text x="240" y="126" fill="' + C.text + '" font-size="9.5" font-weight="700">日本の外交と転機</text>' +
      '<text x="240" y="141" fill="' + C.sub + '" font-size="9">・幣原喜重郎の協調外交（対中国不干渉）</text>' +
      '<text x="240" y="157" fill="' + C.warn + '" font-size="8.5" font-weight="700">課題：五・四運動など中国の反発高揚</text>' +
      // 下向きの収束矢印
      '<line x1="113" y1="172" x2="170" y2="188" stroke="' + C.bad + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<line x1="327" y1="172" x2="270" y2="188" stroke="' + C.bad + '" stroke-width="1.5" marker-end="url(#arr-' + id + '-bad)"/>' +
      // 崩壊要因ボックス
      '<rect x="24" y="191" width="392" height="38" rx="8" fill="' + C.bad + '" fill-opacity="0.08" stroke="' + C.bad + '" stroke-width="1.3"/>' +
      '<text x="220" y="207" fill="' + C.bad + '" font-size="10" font-weight="700" text-anchor="middle" style="font-variant-numeric: tabular-nums">' +
      '共通の脆弱性（軍事制裁力の欠如）→ 1929年 世界恐慌で動揺</text>' +
      '<text x="220" y="222" fill="' + C.text + '" font-size="9" font-weight="600" text-anchor="middle">' +
      'ブロック経済・ファシズム・満州事変(1931)と日独の連盟脱退により二大体制は崩壊</text>';
    return wrapSvg(id, 'ヴェルサイユ体制とワシントン体制の比較および崩壊要因の図解', body, '0 0 440 240');
  }

  // 3. 歴史総合：冷戦と戦後日本・グローバル化年表
  function svgRekishiColdWarTimeline() {
    const id = 'soc-rekishi-cold-war-timeline';
    const pts = [
      { x: 44, yr: '1945–47', top1: '国際連合発足', top2: '冷戦開始・マーシャル', bot1: 'GHQ五大改革', bot2: '日本国憲法公布', col: C.curve },
      { x: 132, yr: '1951–55', top1: '朝鮮戦争', top2: 'アジア・アフリカ会議', bot1: 'サンフランシスコ', bot2: '55年体制・高度成長', col: C.ok },
      { x: 220, yr: '1962–73', top1: 'キューバ危機', top2: 'デタント・SALT I', bot1: '所得倍増・公害', bot2: '第1次石油危機', col: C.warn },
      { x: 308, yr: '1978–85', top1: '中国 改革開放', top2: '新冷戦・NIES台頭', bot1: '日中平和友好条約', bot2: 'プラザ合意(円高)', col: C.accent },
      { x: 396, yr: '1989–95', top1: 'ベルリンの壁崩壊', top2: 'ソ連解体・EU/WTO', bot1: '冷戦終結', bot2: 'グローバル化進展', col: C.bad }
    ];
    const parts = [
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '冷戦の波と戦後日本・経済転換（1945〜1990年代）</text>',
      '<text x="14" y="40" fill="' + C.curve + '" font-size="9.2" font-weight="700">国際政治・世界経済</text>',
      '<text x="14" y="218" fill="' + C.ok + '" font-size="9.2" font-weight="700">日本の政治・経済</text>',
      // 中央年表ライン
      '<line x1="20" y1="126" x2="424" y2="126" stroke="' + C.axis + '" stroke-width="2" marker-end="url(#arr-' + id + '-axis)"/>'
    ];
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      parts.push(
        '<line x1="' + p.x + '" y1="98" x2="' + p.x + '" y2="154" stroke="' + p.col + '" stroke-width="1.2" stroke-dasharray="3 2"/>',
        '<circle cx="' + p.x + '" cy="126" r="4.5" fill="' + p.col + '" stroke="' + C.halo + '" stroke-width="1.5"/>',
        // 上段カード
        '<rect x="' + (p.x - 41) + '" y="46" width="82" height="50" rx="6" fill="' + C.pillBg + '" stroke="' + p.col + '" stroke-width="1.15"/>',
        '<text x="' + p.x + '" y="65" fill="' + C.text + '" font-size="8.4" font-weight="700" text-anchor="middle">' + escapeXml(p.top1) + '</text>',
        '<text x="' + p.x + '" y="82" fill="' + C.sub + '" font-size="8" font-weight="600" text-anchor="middle">' + escapeXml(p.top2) + '</text>',
        // 年代ピル
        labelPill(p.x, 126, 56, 16, p.yr, { border: p.col, fill: p.col, size: 8.5, tabular: true }),
        // 下段カード
        '<rect x="' + (p.x - 41) + '" y="154" width="82" height="50" rx="6" fill="' + C.pillBg + '" stroke="' + p.col + '" stroke-width="1.15"/>',
        '<text x="' + p.x + '" y="173" fill="' + C.text + '" font-size="8.4" font-weight="700" text-anchor="middle">' + escapeXml(p.bot1) + '</text>',
        '<text x="' + p.x + '" y="190" fill="' + C.sub + '" font-size="8" font-weight="600" text-anchor="middle">' + escapeXml(p.bot2) + '</text>'
      );
    }
    return wrapSvg(id, '冷戦構造と日本の戦後復興・グローバル化の年表図', parts.join(''), '0 0 440 230');
  }

  // 4. 世界史探究：古代ユーラシア4大文明圏の帝国化比較
  function svgSekaishiAncientAxes() {
    const id = 'soc-sekaishi-ancient-axes';
    const body =
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '古代ユーラシア4地域：都市国家から広域帝国への統治システム</text>' +
      nodeCard(14, 28, 200, 88, '西アジア（オリエント）', [
        'メソポタミア(楔形文字)・エジプト',
        'アッシリア：初のオリエント統一',
        'アケメネス朝：サトラップ制・王の道',
        '駅伝制と諸民族への寛容統治'
      ], C.warn, { headerH: 19, titleSize: 9.8, lineSize: 8.2, lineGap: 15 }) +
      nodeCard(226, 28, 200, 88, '地中海（ギリシア・ローマ）', [
        'ギリシア：ポリス（直接民主政）',
        'ヘレニズム：東西融合・コイネー',
        'ローマ：共和政→元首政（五賢帝）',
        '万民法・市民法・キリスト教国教化'
      ], C.curve, { headerH: 19, titleSize: 9.8, lineSize: 8.2, lineGap: 15 }) +
      nodeCard(14, 140, 200, 88, '南アジア（インド）', [
        'インダス文明→アーリヤ人ヴァルナ制',
        'マウリヤ朝：アショーカ王（ダルマ）',
        'クシャーナ朝：ガンダーラ美術',
        'グプタ朝：サンスクリット文化・ゼロ'
      ], C.ok, { headerH: 19, titleSize: 9.8, lineSize: 8.2, lineGap: 15 }) +
      nodeCard(226, 140, 200, 88, '東アジア（中国）', [
        '殷（甲骨文字）・周（封建制と宗法）',
        '秦：始皇帝の郡県制・文字貨幣統一',
        '漢：郡国制→武帝で儒学の官学化',
        '張騫派遣・シルクロードと冊封体制'
      ], C.accent, { headerH: 19, titleSize: 9.8, lineSize: 8.2, lineGap: 15 }) +
      // 中央接続ピル（上下カード間の余白に独立配置）
      labelPill(220, 128, 152, 16, '紀元前後の帝国・法・交易連動', { border: C.axis, fill: C.text, size: 8.4 });
    return wrapSvg(id, '古代ユーラシア4地域の統治制度と文化の比較図', body, '0 0 440 238');
  }

  // 5. 世界史探究：前近代〜近世のユーラシア・大西洋交易ネットワーク
  function svgSekaishiTradeNetworks() {
    const id = 'soc-sekaishi-trade-networks';
    const body =
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '前近代〜近世：陸・海・大西洋を結ぶ広域交易ネットワーク</text>' +
      // ルート曲線（ノードの下に描画）
      // 草原の道・オアシスの道（上弧：西欧・イスラーム北縁 → 東アジア左端）
      '<path d="M 248 94 Q 302 42 352 86" fill="none" stroke="' + C.warn + '" stroke-width="2" stroke-dasharray="5 3" marker-end="url(#arr-' + id + '-warn)"/>' +
      // 大西洋三角貿易（左ループ）
      '<path d="M 110 88 Q 72 72 52 105" fill="none" stroke="' + C.bad + '" stroke-width="2" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<path d="M 52 150 Q 72 178 102 172" fill="none" stroke="' + C.bad + '" stroke-width="2" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<path d="M 138 150 L 144 111" fill="none" stroke="' + C.bad + '" stroke-width="1.8" stroke-dasharray="3 2" marker-end="url(#arr-' + id + '-bad)"/>' +
      // 西欧 ↔ イスラーム ↔ インド洋 ↔ 東アジア（海の道）
      '<line x1="182" y1="95" x2="206" y2="110" stroke="' + C.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<path d="M 254 139 Q 278 164 300 144" fill="none" stroke="' + C.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<line x1="364" y1="118" x2="378" y2="113" stroke="' + C.ok + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-ok)"/>' +
      // ガレオン貿易（アメリカ銀 → 東アジア下端）
      '<path d="M 58 150 Q 225 222 392 115" fill="none" stroke="' + C.accent + '" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr-' + id + '-accent)"/>' +
      // ノードボックス
      nodeCard(14, 108, 76, 40, 'アメリカ大陸', ['ポトシ銀・砂糖'], C.bad, { headerH: 17, titleSize: 9.2, lineSize: 8.2 }) +
      nodeCard(112, 70, 68, 38, '西欧', ['毛織物・銃'], C.curve, { headerH: 17, titleSize: 9.5, lineSize: 8.2 }) +
      nodeCard(104, 152, 76, 38, 'アフリカ', ['奴隷供給(西岸)'], C.bad, { headerH: 17, titleSize: 9.2, lineSize: 8.2 }) +
      nodeCard(208, 96, 80, 42, 'イスラーム圏', ['ダウ船・商業網'], C.curve, { headerH: 17, titleSize: 9.2, lineSize: 8.2 }) +
      nodeCard(302, 118, 74, 40, 'インド・東南', ['香辛料・綿布'], C.ok, { headerH: 17, titleSize: 9, lineSize: 8.2 }) +
      nodeCard(354, 72, 74, 40, '東アジア', ['絹・茶・陶磁器'], C.ok, { headerH: 17, titleSize: 9.2, lineSize: 8.2 }) +
      // ピル注釈
      labelPill(288, 52, 134, 17, '草原・オアシス(モンゴル駅伝制)', { border: C.warn, fill: C.warn, size: 8.3 }) +
      labelPill(292, 168, 106, 16, '海の道(ムスリム/鄭和)', { border: C.ok, fill: C.ok, size: 8.3 }) +
      labelPill(222, 206, 178, 17, '世界銀の流れ：マニラ=ガレオン貿易', { border: C.accent, fill: C.accent, size: 8.5 }) +
      haloText(78, 198, '大西洋三角貿易', { fill: C.bad, size: 8.5, weight: 700 });
    return wrapSvg(id, '前近代から近世にかけてのユーラシア・大西洋交易ネットワーク図', body, '0 0 440 232');
  }

  // 6. 世界史探究：三大宗教の分岐と地域対比
  function svgSekaishiReligionCompare() {
    const id = 'soc-sekaishi-religion-compare';
    const body =
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '三大宗教の成立・宗派分岐と伝播地域の対比</text>' +
      // 仏教
      '<rect x="14" y="30" width="132" height="196" rx="9" fill="' + C.ok + '" fill-opacity="0.06" stroke="' + C.ok + '" stroke-width="1.3"/>' +
      labelPill(80, 42, 114, 18, '仏教（前5c インド）', { border: C.ok, fill: C.ok, size: 9.5 }) +
      '<text x="80" y="66" fill="' + C.text + '" font-size="8.8" font-weight="700" text-anchor="middle">開祖：シッダールタ</text>' +
      '<text x="80" y="79" fill="' + C.sub + '" font-size="8.3" text-anchor="middle">四諦・八正道・縁起</text>' +
      '<rect x="22" y="88" width="116" height="60" rx="6" fill="' + C.pillBg + '" stroke="' + C.ok + '" stroke-width="1"/>' +
      '<text x="80" y="103" fill="' + C.ok + '" font-size="9" font-weight="700" text-anchor="middle">上座部仏教</text>' +
      '<text x="80" y="117" fill="' + C.text + '" font-size="8.2" text-anchor="middle">厳しい戒律・自己の解脱</text>' +
      '<text x="80" y="131" fill="' + C.sub + '" font-size="8" text-anchor="middle">地域：スリランカ・東南アジア</text>' +
      '<rect x="22" y="156" width="116" height="60" rx="6" fill="' + C.pillBg + '" stroke="' + C.ok + '" stroke-width="1"/>' +
      '<text x="80" y="171" fill="' + C.ok + '" font-size="9" font-weight="700" text-anchor="middle">大乗仏教</text>' +
      '<text x="80" y="185" fill="' + C.text + '" font-size="8.2" text-anchor="middle">他者救済・菩薩信仰</text>' +
      '<text x="80" y="199" fill="' + C.sub + '" font-size="8" text-anchor="middle">地域：中国・朝鮮・日本</text>' +
      // キリスト教
      '<rect x="154" y="30" width="132" height="196" rx="9" fill="' + C.curve + '" fill-opacity="0.06" stroke="' + C.curve + '" stroke-width="1.3"/>' +
      labelPill(220, 42, 118, 18, 'キリスト教（1c 西アジア）', { border: C.curve, fill: C.curve, size: 9.2 }) +
      '<text x="220" y="66" fill="' + C.text + '" font-size="8.8" font-weight="700" text-anchor="middle">イエス・パウロの世界化</text>' +
      '<text x="220" y="79" fill="' + C.sub + '" font-size="8.3" text-anchor="middle">三位一体説（ニケーア）</text>' +
      '<rect x="162" y="88" width="116" height="40" rx="6" fill="' + C.pillBg + '" stroke="' + C.curve + '" stroke-width="1"/>' +
      '<text x="220" y="103" fill="' + C.curve + '" font-size="8.8" font-weight="700" text-anchor="middle">カトリック（西欧）</text>' +
      '<text x="220" y="117" fill="' + C.sub + '" font-size="8" text-anchor="middle">ローマ教皇首位・中南米</text>' +
      '<rect x="162" y="133" width="116" height="40" rx="6" fill="' + C.pillBg + '" stroke="' + C.curve + '" stroke-width="1"/>' +
      '<text x="220" y="148" fill="' + C.curve + '" font-size="8.8" font-weight="700" text-anchor="middle">正教会（東欧・露）</text>' +
      '<text x="220" y="162" fill="' + C.sub + '" font-size="8" text-anchor="middle">1054東西分裂・ビザンツ</text>' +
      '<rect x="162" y="178" width="116" height="40" rx="6" fill="' + C.pillBg + '" stroke="' + C.warn + '" stroke-width="1"/>' +
      '<text x="220" y="193" fill="' + C.warn + '" font-size="8.8" font-weight="700" text-anchor="middle">プロテスタント（16c）</text>' +
      '<text x="220" y="207" fill="' + C.sub + '" font-size="8" text-anchor="middle">聖書中心・ルター/カルヴァン</text>' +
      // イスラーム
      '<rect x="294" y="30" width="132" height="196" rx="9" fill="' + C.warn + '" fill-opacity="0.06" stroke="' + C.warn + '" stroke-width="1.3"/>' +
      labelPill(360, 42, 118, 18, 'イスラーム（7c アラビア）', { border: C.warn, fill: C.warn, size: 9.2 }) +
      '<text x="360" y="66" fill="' + C.text + '" font-size="8.8" font-weight="700" text-anchor="middle">ムハンマド・622ヒジュラ</text>' +
      '<text x="360" y="79" fill="' + C.sub + '" font-size="8.3" text-anchor="middle">クルアーン・六信五行・偶像禁</text>' +
      '<rect x="302" y="88" width="116" height="60" rx="6" fill="' + C.pillBg + '" stroke="' + C.warn + '" stroke-width="1"/>' +
      '<text x="360" y="103" fill="' + C.warn + '" font-size="9" font-weight="700" text-anchor="middle">スンナ派（多数派）</text>' +
      '<text x="360" y="117" fill="' + C.text + '" font-size="8.2" text-anchor="middle">預言者の慣行を重視</text>' +
      '<text x="360" y="131" fill="' + C.sub + '" font-size="8" text-anchor="middle">ウマイヤ/アッバース/オスマン</text>' +
      '<rect x="302" y="156" width="116" height="60" rx="6" fill="' + C.pillBg + '" stroke="' + C.bad + '" stroke-width="1"/>' +
      '<text x="360" y="171" fill="' + C.bad + '" font-size="9" font-weight="700" text-anchor="middle">シーア派</text>' +
      '<text x="360" y="185" fill="' + C.text + '" font-size="8.2" text-anchor="middle">アリーと子孫の正統性</text>' +
      '<text x="360" y="199" fill="' + C.sub + '" font-size="8" text-anchor="middle">ファーティマ/サファヴィー朝</text>';
    return wrapSvg(id, '三大宗教（仏教・キリスト教・イスラーム）の宗派分岐と特徴の対比図', body, '0 0 440 238');
  }

  // 7. 公共：倫理思想比較と社会契約説
  function svgKoukyouEthicsMap() {
    const id = 'soc-koukyou-ethics-map';
    const body =
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '公共的判断の三大倫理枠組みと社会契約説</text>' +
      nodeCard(14, 28, 132, 126, '帰結主義（功利主義）', [
        '判断基準：行為の結果',
        '最大多数の最大幸福',
        'ベンサム：快楽の量的計算',
        'J.S.ミル：質的快楽・自由論',
        '注意：多数者の専制・少数',
        '者の権利侵害への配慮'
      ], C.curve, { headerH: 20, titleSize: 9.8, lineSize: 8.4, lineGap: 16 }) +
      nodeCard(154, 28, 132, 126, '義務論（カント）', [
        '判断基準：動機（善意志）',
        '定言命法（無条件の義務）',
        '普遍化可能性の原則',
        '人格の尊厳：手段でなく',
        '常に目的として扱う',
        '医療同意・人権の根拠'
      ], C.ok, { headerH: 20, titleSize: 9.8, lineSize: 8.4, lineGap: 16 }) +
      nodeCard(294, 28, 132, 126, '現代の正義論', [
        'ロールズ：無知のベール',
        '基本自由と格差原理',
        'ノージック：最小国家論',
        'サンデル：共同体・共通善',
        'セン：潜在能力（選択の幅）',
        '公正と効率のバランス'
      ], C.warn, { headerH: 20, titleSize: 9.8, lineSize: 8.4, lineGap: 16 }) +
      // 下段：社会契約説の3者比較バー
      '<rect x="14" y="164" width="412" height="66" rx="9" fill="' + C.accent + '" fill-opacity="0.06" stroke="' + C.accent + '" stroke-width="1.2"/>' +
      labelPill(220, 174, 154, 16, '社会契約説の3類型（国家の正当性）', { border: C.accent, fill: C.accent, size: 8.8 }) +
      '<text x="82" y="196" fill="' + C.text + '" font-size="9" font-weight="700" text-anchor="middle">ホッブズ『リヴァイアサン』</text>' +
      '<text x="82" y="210" fill="' + C.sub + '" font-size="8.2" text-anchor="middle">万人の万人に対する闘争</text>' +
      '<text x="82" y="222" fill="' + C.curve + '" font-size="8.2" font-weight="700" text-anchor="middle">自然権譲渡→絶対主権</text>' +
      '<line x1="150" y1="186" x2="150" y2="224" stroke="' + C.grid + '" stroke-width="1"/>' +
      '<text x="220" y="196" fill="' + C.text + '" font-size="9" font-weight="700" text-anchor="middle">ロック『統治二論』</text>' +
      '<text x="220" y="210" fill="' + C.sub + '" font-size="8.2" text-anchor="middle">生命・自由・財産権の信託</text>' +
      '<text x="220" y="222" fill="' + C.ok + '" font-size="8.2" font-weight="700" text-anchor="middle">間接民主制・抵抗権</text>' +
      '<line x1="290" y1="186" x2="290" y2="224" stroke="' + C.grid + '" stroke-width="1"/>' +
      '<text x="358" y="196" fill="' + C.text + '" font-size="9" font-weight="700" text-anchor="middle">ルソー『社会契約論』</text>' +
      '<text x="358" y="210" fill="' + C.sub + '" font-size="8.2" text-anchor="middle">人民主権と一般意志</text>' +
      '<text x="358" y="222" fill="' + C.warn + '" font-size="8.2" font-weight="700" text-anchor="middle">直接民主制の重視</text>';
    return wrapSvg(id, '功利主義・義務論・現代の正義論と社会契約説の対比図', body, '0 0 440 240');
  }

  // 8. 公共：三権分立と抑制・均衡（議院内閣制）
  function svgKoukyouSeparationPowers() {
    const id = 'soc-koukyou-separation-powers';
    const body =
      '<text x="220" y="18" fill="' + C.text + '" font-size="11.5" font-weight="700" text-anchor="middle">' +
      '日本の三権分立：抑制と均衡（議院内閣制）</text>' +
      // 3ノード（三角形配置）
      nodeCard(158, 28, 124, 52, '国会（立法権）', ['国権の最高機関', '法律・予算の議決'], C.curve, { headerH: 19, titleSize: 10.2, lineSize: 8.6, lineGap: 13 }) +
      nodeCard(16, 154, 134, 54, '内閣（行政権）', ['国会に対し連帯責任', '政令制定・条約締結'], C.ok, { headerH: 19, titleSize: 10.2, lineSize: 8.6, lineGap: 13 }) +
      nodeCard(290, 154, 134, 54, '裁判所（司法権）', ['法の支配・司法権の独立', '憲法の番人（最高裁）'], C.warn, { headerH: 19, titleSize: 10.2, lineSize: 8.6, lineGap: 13 }) +
      // 国会 ⇄ 内閣（左斜辺）
      '<line x1="156" y1="62" x2="78" y2="150" stroke="' + C.curve + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<line x1="94" y1="152" x2="170" y2="82" stroke="' + C.ok + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-ok)"/>' +
      labelPill(74, 92, 118, 16, '首相指名・不信任決議', { border: C.curve, fill: C.curve, size: 8.3 }) +
      labelPill(148, 124, 96, 16, '衆議院の解散', { border: C.ok, fill: C.ok, size: 8.3 }) +
      // 国会 ⇄ 裁判所（右斜辺）
      '<line x1="284" y1="62" x2="362" y2="150" stroke="' + C.curve + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<line x1="346" y1="152" x2="270" y2="82" stroke="' + C.warn + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-warn)"/>' +
      labelPill(364, 92, 114, 16, '弾劾裁判所の設置', { border: C.curve, fill: C.curve, size: 8.3 }) +
      labelPill(292, 124, 108, 16, '違憲立法審査権', { border: C.warn, fill: C.warn, size: 8.3 }) +
      // 内閣 ⇄ 裁判所（底辺）
      '<line x1="152" y1="173" x2="286" y2="173" stroke="' + C.ok + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<line x1="286" y1="191" x2="152" y2="191" stroke="' + C.warn + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-warn)"/>' +
      labelPill(220, 162, 118, 15, '長官指名・裁判官任命', { border: C.ok, fill: C.ok, size: 8.1 }) +
      labelPill(220, 202, 116, 15, '命令・処分の違憲審査', { border: C.warn, fill: C.warn, size: 8.1 }) +
      // 国民と衆院の優越注記
      '<text x="220" y="230" fill="' + C.sub + '" font-size="8.8" font-weight="600" text-anchor="middle">' +
      '国民主権：選挙（国会）・最高裁裁判官の国民審査・世論により三権全体を監視</text>';
    return wrapSvg(id, '日本の三権分立における国会・内閣・裁判所の抑制と均衡図', body, '0 0 440 242');
  }

  // 9. 公共：需要と供給の均衡・超過需要/供給・曲線シフト
  function svgKoukyouSupplyDemand() {
    const id = 'soc-koukyou-supply-demand';
    // 座標系: 原点 O(54, 198), X軸 end(296, 198), Y軸 top(54, 28)
    // S: (76, 178) → (268, 48) : y = 178 - (x-76)*(130/192)
    // D: (76, 48)  → (248, 178): y = 48  + (x-76)*(130/172)
    // 交点 E: 178 - 0.67708*(x-76) = 48 + 0.75581*(x-76) ⇒ 130 = 1.43289*(x-76) ⇒ x-76 = 90.73 ⇒ x=166.7, y=116.6
    // D' (右シフト +46px): (122, 48) → (286, 172) : y = 48 + (x-122)*(124/164) = 48 + 0.7561*(x-122)
    // 交点 E': 178 - 0.67708*(x-76) = 48 + 0.7561*(x-122)
    //   178 - 0.67708x + 51.46 = 48 + 0.7561x - 92.24 ⇒ 229.46 - 0.67708x = -44.24 + 0.7561x
    //   273.70 = 1.43318x ⇒ x = 191.0, y = 178 - 0.67708*115 = 100.1
    const ex = 166.7, ey = 116.6;
    const e2x = 191.0, e2y = 100.1;
    // 高価格帯 P1 = 74: S上 x = 76 + (178-74)/0.67708 = 229.6, D上 x = 76 + (74-48)/0.75581 = 110.4
    // 低価格帯 P2 = 156: S上 x = 76 + (178-156)/0.67708 = 108.5, D上 x = 76 + (156-48)/0.75581 = 218.9
    const body =
      '<text x="220" y="16" fill="' + C.text + '" font-size="11.2" font-weight="700" text-anchor="middle">' +
      '需要・供給曲線と均衡価格の決定（曲線シフト）</text>' +
      // 補助グリッド
      '<line x1="54" y1="74" x2="290" y2="74" stroke="' + C.grid + '" stroke-width="0.9" stroke-dasharray="3 3"/>' +
      '<line x1="54" y1="156" x2="290" y2="156" stroke="' + C.grid + '" stroke-width="0.9" stroke-dasharray="3 3"/>' +
      // 軸
      '<line x1="48" y1="198" x2="294" y2="198" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="54" y1="204" x2="54" y2="26" stroke="' + C.axis + '" stroke-width="1.6" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<text x="288" y="213" fill="' + C.text + '" font-size="10" font-weight="700" text-anchor="end">Q(数量)</text>' +
      '<text x="54" y="20" fill="' + C.text + '" font-size="10" font-weight="700" text-anchor="middle">P(価格)</text>' +
      '<text x="44" y="210" fill="' + C.sub + '" font-size="9.5">O</text>' +
      // 超過供給・超過需要ブラケット（D-S 間の水平線中央にピルを配置）
      '<line x1="110.4" y1="74" x2="229.6" y2="74" stroke="' + C.bad + '" stroke-width="2.4"/>' +
      labelPill(170, 74, 86, 15, '超過供給 (P↓)', { border: C.bad, fill: C.bad, size: 8.3 }) +
      '<line x1="108.5" y1="156" x2="218.9" y2="156" stroke="' + C.accent + '" stroke-width="2.4"/>' +
      labelPill(164, 156, 86, 15, '超過需要 (P↑)', { border: C.accent, fill: C.accent, size: 8.3 }) +
      // 曲線 S, D, D'
      '<line x1="76" y1="178" x2="268" y2="48" stroke="' + C.ok + '" stroke-width="2.5"/>' +
      '<line x1="76" y1="48" x2="248" y2="178" stroke="' + C.curve + '" stroke-width="2.5"/>' +
      '<line x1="122" y1="48" x2="286" y2="172" stroke="' + C.warn + '" stroke-width="2.2" stroke-dasharray="5 3"/>' +
      // 曲線シフト矢印
      '<line x1="215" y1="138" x2="246" y2="138" stroke="' + C.warn + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-warn)"/>' +
      // 均衡点への破線
      '<line x1="54" y1="' + ey.toFixed(1) + '" x2="' + ex.toFixed(1) + '" y2="' + ey.toFixed(1) + '" stroke="' + C.axis + '" stroke-width="1.1" stroke-dasharray="3 2"/>' +
      '<line x1="' + ex.toFixed(1) + '" y1="' + ey.toFixed(1) + '" x2="' + ex.toFixed(1) + '" y2="198" stroke="' + C.axis + '" stroke-width="1.1" stroke-dasharray="3 2"/>' +
      '<line x1="54" y1="' + e2y.toFixed(1) + '" x2="' + e2x.toFixed(1) + '" y2="' + e2y.toFixed(1) + '" stroke="' + C.warn + '" stroke-width="1.1" stroke-dasharray="3 2"/>' +
      '<line x1="' + e2x.toFixed(1) + '" y1="' + e2y.toFixed(1) + '" x2="' + e2x.toFixed(1) + '" y2="198" stroke="' + C.warn + '" stroke-width="1.1" stroke-dasharray="3 2"/>' +
      // 均衡点ドット
      '<circle cx="' + ex.toFixed(1) + '" cy="' + ey.toFixed(1) + '" r="4.2" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      '<circle cx="' + e2x.toFixed(1) + '" cy="' + e2y.toFixed(1) + '" r="4.2" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.4"/>' +
      // 軸・点ラベル（重ならない位置へ配置）
      '<text x="48" y="77" fill="' + C.bad + '" font-size="9" font-weight="700" text-anchor="end">P₁</text>' +
      '<text x="48" y="103" fill="' + C.warn + '" font-size="9.5" font-weight="700" text-anchor="end">P*\'</text>' +
      '<text x="48" y="120" fill="' + C.curve + '" font-size="9.5" font-weight="700" text-anchor="end">P*</text>' +
      '<text x="48" y="159" fill="' + C.accent + '" font-size="9" font-weight="700" text-anchor="end">P₂</text>' +
      '<text x="' + ex.toFixed(1) + '" y="212" fill="' + C.curve + '" font-size="9.5" font-weight="700" text-anchor="middle">Q*</text>' +
      '<text x="' + e2x.toFixed(1) + '" y="212" fill="' + C.warn + '" font-size="9.5" font-weight="700" text-anchor="middle">Q*\'</text>' +
      haloText(ex - 11, ey - 5, 'E', { fill: C.curve, size: 10.5, weight: 700 }) +
      haloText(e2x + 12, e2y - 6, "E'", { fill: C.warn, size: 10.5, weight: 700 }) +
      haloText(274, 48, 'S(供給)', { fill: C.ok, size: 9.5, weight: 700, anchor: 'start' }) +
      haloText(248, 190, 'D', { fill: C.curve, size: 9.8, weight: 700 }) +
      haloText(290, 174, "D'", { fill: C.warn, size: 9.8, weight: 700, anchor: 'start' }) +
      // 右側解説カード
      nodeCard(308, 34, 122, 146, 'シフトの識別法', [
        '価格変化のみ：',
        '曲線「上」を移動',
        '────────',
        '所得増・嗜好増：',
        'D が右シフト(D\')',
        '⇒ P*上昇・Q*増加',
        '────────',
        '技術革新・費用減：',
        'S が右シフト',
        '⇒ P*低下・Q*増加'
      ], C.curve, { headerH: 20, titleSize: 9.5, lineSize: 8.1, lineGap: 12.2 });
    return wrapSvg(id, '需要曲線・供給曲線の均衡価格および需要増加による右シフト図', body, '0 0 440 232');
  }

  const DIAGRAMS = {
    'soc-rekishi-modern-flow': {
      title: '近代化の連動フロー（18〜19世紀）',
      caption: '西洋の産業革命・市民革命と帝国主義の波が、東アジアの開国・明治維新・立憲制・条約改正と連動した流れを整理。',
      render: svgRekishiModernFlow
    },
    'soc-rekishi-versailles-washington': {
      title: 'ヴェルサイユ体制とワシントン体制の対比',
      caption: '戦間期の二大国際協調枠組みの条約・特徴と、軍事制裁力不足から世界恐慌後に崩壊する共通構造を比較。',
      render: svgRekishiVersaillesWashington
    },
    'soc-rekishi-cold-war-timeline': {
      title: '冷戦構造と日本・経済転換の年表',
      caption: '二極対立からキューバ危機・緊張緩和・冷戦終結まで、国際政治と日本の復興・成長・円高転換を上下2段で対照。',
      render: svgRekishiColdWarTimeline
    },
    'soc-sekaishi-ancient-axes': {
      title: '古代ユーラシア4文明圏の統治システム',
      caption: '西アジア・地中海・南アジア・東アジアがそれぞれ都市国家から広域帝国へ発展した際の統治制度と法を整理。',
      render: svgSekaishiAncientAxes
    },
    'soc-sekaishi-trade-networks': {
      title: '前近代〜近世の広域交易ネットワーク',
      caption: '草原・オアシスの道、ムスリム商人と鄭和の海の道、大西洋三角貿易、アメリカ銀が東アジアへ還流する連関図。',
      render: svgSekaishiTradeNetworks
    },
    'soc-sekaishi-religion-compare': {
      title: '三大宗教の分岐・教義・地域対比',
      caption: '仏教（上座部・大乗）、キリスト教（カトリック・正教会・プロテスタント）、イスラーム（スンナ派・シーア派）の整理。',
      render: svgSekaishiReligionCompare
    },
    'soc-koukyou-ethics-map': {
      title: '三大倫理枠組みと社会契約説の対比',
      caption: '功利主義（結果）・義務論（動機と人格尊厳）・現代の正義論（無知のベール・共通善）と社会契約説3類型を対照。',
      render: svgKoukyouEthicsMap
    },
    'soc-koukyou-separation-powers': {
      title: '日本の三権分立と抑制・均衡（議院内閣制）',
      caption: '国会・内閣・裁判所の相互チェック関係と、議院内閣制における連帯責任・衆議院解散・違憲審査権の構造。',
      render: svgKoukyouSeparationPowers
    },
    'soc-koukyou-supply-demand': {
      title: '需要・供給の均衡と曲線シフト',
      caption: '均衡価格 P* における自動調節（超過供給・超過需要）と、所得変化等による曲線右シフト（D→D\'）の影響を可視化。',
      render: svgKoukyouSupplyDemand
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
    DIAGRAMS,
    hasDiagram,
    getDiagramMeta,
    getDiagramSvg,
    listDiagramIds
  };
});
