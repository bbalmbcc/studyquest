/**
 * Reference Diagrams Social Module - 歴史総合・世界史探究・公共用 高コントラスト SVG 図解
 * Light（Ocean Glass）・Dark（Abyss）両テーマの --diag-* / --text-* CSS 変数に追従し、
 * 全テキスト 12px 以上・十分な viewBox 余白・背景ハロー・背景ピルで視認性を確保する。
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
          'markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
          '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + pair[1] + '"/>' +
          '</marker>'
        );
      }).join('') +
      '</defs>'
    );
  }

  function wrapSvg(id, ariaLabel, body, vb) {
    const viewBox = vb || '0 0 600 330';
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
    const size = Math.max(12, o.size || 12);
    const weight = o.weight || 700;
    const anchor = o.anchor || 'middle';
    const cls = o.cls ? 'svg-halo ' + o.cls : 'svg-halo';
    const tabular = o.tabular ? ' style="font-variant-numeric: tabular-nums"' : '';
    return (
      '<text class="' + cls + '" x="' + Number(x).toFixed(1) + '" y="' + Number(y).toFixed(1) + '" fill="' + fill + '" ' +
      'font-size="' + size + '" font-weight="' + weight + '" text-anchor="' + anchor + '" ' +
      'stroke="' + C.halo + '" stroke-width="4.5" stroke-linejoin="round" paint-order="stroke fill"' + tabular + '>' +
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
    const size = Math.max(12, o.size || 12);
    const weight = o.weight || 700;
    const tabular = o.tabular ? ' style="font-variant-numeric: tabular-nums"' : '';
    return (
      '<g class="svg-label-pill">' +
      '<rect class="svg-label-pill-rect" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + (o.rx || 7) + '" ' +
      'fill="' + bg + '" stroke="' + border + '" stroke-width="1.3"/>' +
      '<text x="' + cx + '" y="' + (cy + size * 0.35).toFixed(1) + '" fill="' + fill + '" ' +
      'font-size="' + size + '" font-weight="' + weight + '" text-anchor="middle"' + tabular + '>' +
      escapeXml(text) +
      '</text>' +
      '</g>'
    );
  }

  function nodeCard(x, y, w, h, title, lines, accentColor, opts) {
    const o = opts || {};
    const titleSize = Math.max(12, o.titleSize || 12.5);
    const lineSize = Math.max(12, o.lineSize || 12);
    const headerH = o.headerH || 26;
    const lineGap = o.lineGap || 20;
    const firstY = y + headerH + (o.padTop || 19);
    const out = [
      '<g class="svg-node-card">',
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="9" ' +
      'fill="' + C.pillBg + '" stroke="' + accentColor + '" stroke-width="1.5"/>',
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + headerH + '" rx="9" ' +
      'fill="' + accentColor + '" fill-opacity="0.14"/>',
      '<line x1="' + x + '" y1="' + (y + headerH) + '" x2="' + (x + w) + '" y2="' + (y + headerH) + '" ' +
      'stroke="' + accentColor + '" stroke-opacity="0.40" stroke-width="1.1"/>',
      '<text x="' + (x + w / 2) + '" y="' + (y + headerH * 0.68).toFixed(1) + '" fill="' + accentColor + '" ' +
      'font-size="' + titleSize + '" font-weight="700" text-anchor="middle" style="font-variant-numeric: tabular-nums">' +
      escapeXml(title) + '</text>'
    ];
    for (let i = 0; i < lines.length; i++) {
      const ly = firstY + i * lineGap;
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
      '<text x="310" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '18〜19世紀：西洋の二重革命と東アジアの開国・近代化</text>' +
      // 上段トラック（西洋）
      haloText(18, 52, '西洋・世界市場', { fill: C.curve, size: 12.5, anchor: 'start' }) +
      nodeCard(18, 60, 178, 76, '1760s 産業革命', ['蒸気機関・工場制', '世界の工場と市場拡大'], C.curve, { headerH: 25, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 }) +
      '<line x1="198" y1="98" x2="218" y2="98" stroke="' + C.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      nodeCard(221, 60, 178, 76, '1776/89 市民革命', ['米独立・人権宣言', '立憲制・国民国家'], C.curve, { headerH: 25, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 }) +
      '<line x1="401" y1="98" x2="421" y2="98" stroke="' + C.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +
      nodeCard(424, 60, 178, 76, '19c後半 帝国主義', ['資本輸出・植民地', '東アジアへ進出'], C.warn, { headerH: 25, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 }) +
      // 連動矢印
      '<line x1="107" y1="138" x2="224" y2="196" stroke="' + C.warn + '" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#arr-' + id + '-warn)"/>' +
      labelPill(152, 166, 134, 24, '軍事圧力・商品市場', { border: C.warn, fill: C.warn, size: 12 }) +
      '<line x1="310" y1="138" x2="394" y2="196" stroke="' + C.ok + '" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#arr-' + id + '-ok)"/>' +
      labelPill(368, 166, 126, 24, '近代法・立憲思想', { border: C.ok, fill: C.ok, size: 12 }) +
      // 下段トラック（東アジア・日本）
      haloText(18, 192, '東アジア・日本', { fill: C.ok, size: 12.5, anchor: 'start' }) +
      nodeCard(18, 200, 134, 86, '伝統秩序', ['清：冊封と朝貢', '日本：鎖国体制'], C.axis, { headerH: 25, titleSize: 12, lineSize: 12, padTop: 20, lineGap: 22 }) +
      '<line x1="154" y1="243" x2="168" y2="243" stroke="' + C.bad + '" stroke-width="1.9" marker-end="url(#arr-' + id + '-bad)"/>' +
      nodeCard(171, 200, 138, 86, '開国・不平等', ['アヘン戦争', '領事裁判・関税無'], C.bad, { headerH: 25, titleSize: 12, lineSize: 12, padTop: 20, lineGap: 22 }) +
      '<line x1="311" y1="243" x2="325" y2="243" stroke="' + C.ok + '" stroke-width="1.9" marker-end="url(#arr-' + id + '-ok)"/>' +
      nodeCard(328, 200, 136, 86, '明治維新', ['廃藩置県・地租', '殖産興業・憲法'], C.ok, { headerH: 25, titleSize: 12, lineSize: 12, padTop: 20, lineGap: 22 }) +
      '<line x1="466" y1="243" x2="480" y2="243" stroke="' + C.accent + '" stroke-width="1.9" marker-end="url(#arr-' + id + '-accent)"/>' +
      nodeCard(483, 200, 119, 86, '条約改正', ['日清・日露', '1894/1911達成'], C.accent, { headerH: 25, titleSize: 12, lineSize: 12, padTop: 20, lineGap: 22 }) +
      // フッター要点
      '<text x="310" y="312" fill="' + C.sub + '" font-size="12" font-weight="600" text-anchor="middle">' +
      '対外危機への対応が「華夷秩序」から「主権国家・立憲体制」への転換を促した</text>';
    return wrapSvg(id, '18〜19世紀の西洋と東アジアの近代化連動フロー図', body, '0 0 620 330');
  }

  // 2. 歴史総合：ヴェルサイユ体制 vs ワシントン体制
  function svgRekishiVersaillesWashington() {
    const id = 'soc-rekishi-versailles-washington';
    const body =
      '<text x="300" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '戦間期の二大国際秩序：ヴェルサイユとワシントン</text>' +
      // 左：ヴェルサイユ体制
      '<rect x="18" y="42" width="274" height="196" rx="11" fill="' + C.curve + '" fill-opacity="0.08" stroke="' + C.curve + '" stroke-width="1.6"/>' +
      labelPill(155, 52, 232, 26, 'ヴェルサイユ体制 (1919〜)', { border: C.curve, fill: C.curve, size: 12, tabular: true }) +
      '<text x="32" y="88" fill="' + C.text + '" font-size="12.5" font-weight="700">中心条約・機構</text>' +
      '<text x="32" y="110" fill="' + C.sub + '" font-size="12">・対独賠償・領土割譲</text>' +
      '<text x="32" y="131" fill="' + C.sub + '" font-size="12">・国際連盟 (全会一致制)</text>' +
      '<text x="32" y="160" fill="' + C.text + '" font-size="12.5" font-weight="700">特徴と安定化</text>' +
      '<text x="32" y="182" fill="' + C.sub + '" font-size="12">・民族自決 (東欧新国家)</text>' +
      '<text x="32" y="203" fill="' + C.sub + '" font-size="12">・ロカルノ(25)・不戦条約(28)</text>' +
      '<text x="32" y="226" fill="' + C.warn + '" font-size="12" font-weight="700">課題: 独排除・米不参加・ソ孤立</text>' +
      // 右：ワシントン体制
      '<rect x="308" y="42" width="274" height="196" rx="11" fill="' + C.ok + '" fill-opacity="0.08" stroke="' + C.ok + '" stroke-width="1.6"/>' +
      labelPill(445, 52, 232, 26, 'ワシントン体制 (1921〜)', { border: C.ok, fill: C.ok, size: 12, tabular: true }) +
      '<text x="322" y="88" fill="' + C.text + '" font-size="12.5" font-weight="700">三大条約の枠組み</text>' +
      '<text x="322" y="110" fill="' + C.sub + '" font-size="12">・四カ国: 日英同盟を廃棄</text>' +
      '<text x="322" y="131" fill="' + C.sub + '" font-size="12">・九カ国: 中国主権・門戸開放</text>' +
      '<text x="322" y="152" fill="' + C.sub + '" font-size="12">・軍縮: 主力艦 米5:英5:日3</text>' +
      '<text x="322" y="180" fill="' + C.text + '" font-size="12.5" font-weight="700">日本の外交と転機</text>' +
      '<text x="322" y="202" fill="' + C.sub + '" font-size="12">・幣原喜重郎の協調外交</text>' +
      '<text x="322" y="226" fill="' + C.warn + '" font-size="12" font-weight="700">課題: 五・四運動など中国反発</text>' +
      // 収束矢印
      '<line x1="155" y1="240" x2="232" y2="262" stroke="' + C.bad + '" stroke-width="1.9" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<line x1="445" y1="240" x2="368" y2="262" stroke="' + C.bad + '" stroke-width="1.9" marker-end="url(#arr-' + id + '-bad)"/>' +
      // 崩壊要因ボックス
      '<rect x="18" y="264" width="564" height="58" rx="9" fill="' + C.bad + '" fill-opacity="0.09" stroke="' + C.bad + '" stroke-width="1.5"/>' +
      '<text x="300" y="288" fill="' + C.bad + '" font-size="12.5" font-weight="700" text-anchor="middle" style="font-variant-numeric: tabular-nums">' +
      '共通の弱点（制裁力不足）＋ 1929年 世界恐慌で動揺</text>' +
      '<text x="300" y="310" fill="' + C.text + '" font-size="12" font-weight="600" text-anchor="middle">' +
      'ブロック経済・ファシズム・満州事変(1931)で二大体制は崩壊</text>';
    return wrapSvg(id, 'ヴェルサイユ体制とワシントン体制の比較および崩壊要因の図解', body, '0 0 600 340');
  }

  // 3. 歴史総合：冷戦と戦後日本・グローバル化年表
  function svgRekishiColdWarTimeline() {
    const id = 'soc-rekishi-cold-war-timeline';
    const pts = [
      { x: 74, yr: '1945–47', top1: '国連発足', top2: '冷戦開始', bot1: 'GHQ改革', bot2: '憲法公布', col: C.curve },
      { x: 192, yr: '1951–55', top1: '朝鮮戦争', top2: 'AA会議', bot1: '講和条約', bot2: '55年体制', col: C.ok },
      { x: 310, yr: '1962–73', top1: 'キューバ危機', top2: 'SALT I', bot1: '所得倍増', bot2: '石油危機', col: C.warn },
      { x: 428, yr: '1978–85', top1: '改革開放', top2: 'NIES台頭', bot1: '日中条約', bot2: 'プラザ合意', col: C.accent },
      { x: 546, yr: '1989–95', top1: '壁崩壊', top2: 'EU・WTO', bot1: '冷戦終結', bot2: '国際協調', col: C.bad }
    ];
    const parts = [
      '<text x="310" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '冷戦の波と戦後日本・経済転換（1945〜1990年代）</text>',
      '<text x="18" y="54" fill="' + C.curve + '" font-size="12" font-weight="700">国際政治・世界経済</text>',
      '<text x="18" y="298" fill="' + C.ok + '" font-size="12" font-weight="700">日本の政治・経済</text>',
      '<line x1="18" y1="170" x2="600" y2="170" stroke="' + C.axis + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-axis)"/>'
    ];
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      parts.push(
        '<line x1="' + p.x + '" y1="132" x2="' + p.x + '" y2="208" stroke="' + p.col + '" stroke-width="1.5" stroke-dasharray="3 2"/>',
        '<circle cx="' + p.x + '" cy="132" r="3.6" fill="' + p.col + '" stroke="' + C.halo + '" stroke-width="1.3"/>',
        '<circle cx="' + p.x + '" cy="208" r="3.6" fill="' + p.col + '" stroke="' + C.halo + '" stroke-width="1.3"/>',
        '<rect x="' + (p.x - 54) + '" y="64" width="108" height="68" rx="8" fill="' + C.pillBg + '" stroke="' + p.col + '" stroke-width="1.4"/>',
        '<text x="' + p.x + '" y="91" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">' + escapeXml(p.top1) + '</text>',
        '<text x="' + p.x + '" y="116" fill="' + C.sub + '" font-size="12" font-weight="600" text-anchor="middle">' + escapeXml(p.top2) + '</text>',
        labelPill(p.x, 170, 76, 24, p.yr, { border: p.col, fill: p.col, size: 12, tabular: true }),
        '<rect x="' + (p.x - 54) + '" y="208" width="108" height="68" rx="8" fill="' + C.pillBg + '" stroke="' + p.col + '" stroke-width="1.4"/>',
        '<text x="' + p.x + '" y="235" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">' + escapeXml(p.bot1) + '</text>',
        '<text x="' + p.x + '" y="260" fill="' + C.sub + '" font-size="12" font-weight="600" text-anchor="middle">' + escapeXml(p.bot2) + '</text>'
      );
    }
    return wrapSvg(id, '冷戦構造と日本の戦後復興・グローバル化の年表図', parts.join(''), '0 0 620 318');
  }

  // 4. 世界史探究：古代ユーラシア4大文明圏の帝国化比較
  function svgSekaishiAncientAxes() {
    const id = 'soc-sekaishi-ancient-axes';
    const body =
      '<text x="300" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '古代ユーラシア4地域：都市国家から広域帝国へ</text>' +
      nodeCard(18, 40, 274, 126, '西アジア（オリエント）', [
        'メソポタミア(楔形文字)・エジプト',
        'アッシリア：初のオリエント統一',
        'アケメネス朝：サトラップ・王の道',
        '駅伝制と諸民族への寛容統治'
      ], C.warn, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 22 }) +
      nodeCard(308, 40, 274, 126, '地中海（ギリシア・ローマ）', [
        'ポリス（直接民主政）・ヘレニズム',
        'ローマ共和政から元首政・五賢帝',
        '市民法と万民法の体系整備',
        'キリスト教の国教化と広域統治'
      ], C.curve, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 22 }) +
      labelPill(300, 184, 240, 24, '紀元前後の帝国・法・交易連動', { border: C.axis, fill: C.text, size: 12 }) +
      nodeCard(18, 202, 274, 126, '南アジア（インド）', [
        'インダス文明・ヴァルナ制',
        'マウリヤ朝：アショーカ王(ダルマ)',
        'クシャーナ朝：ガンダーラ美術',
        'グプタ朝：サンスクリット・ゼロ'
      ], C.ok, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 22 }) +
      nodeCard(308, 202, 274, 126, '東アジア（中国）', [
        '殷(甲骨文字)・周(封建制と宗法)',
        '秦：始皇帝の郡県制・文字統一',
        '漢：郡国制・武帝で儒学官学化',
        '張騫派遣・絹の道と冊封体制'
      ], C.accent, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 22 });
    return wrapSvg(id, '古代ユーラシア4地域の統治制度と文化の比較図', body, '0 0 600 346');
  }

  // 5. 世界史探究：前近代〜近世のユーラシア・大西洋交易ネットワーク
  function svgSekaishiTradeNetworks() {
    const id = 'soc-sekaishi-trade-networks';
    const body =
      '<text x="310" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '前近代〜近世：陸・海・大西洋を結ぶ交易ネットワーク</text>' +
      // ルート曲線（ノードの下層に描画）
      '<path d="M 340 120 Q 422 50 494 94" fill="none" stroke="' + C.warn + '" stroke-width="2.2" stroke-dasharray="5 3" marker-end="url(#arr-' + id + '-warn)"/>' +
      '<path d="M 152 104 Q 98 86 72 132" fill="none" stroke="' + C.bad + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<path d="M 72 192 Q 98 228 140 226" fill="none" stroke="' + C.bad + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<path d="M 192 196 L 200 140" fill="none" stroke="' + C.bad + '" stroke-width="2" stroke-dasharray="4 2" marker-end="url(#arr-' + id + '-bad)"/>' +
      '<line x1="252" y1="112" x2="278" y2="132" stroke="' + C.curve + '" stroke-width="2.2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<path d="M 348 182 Q 378 212 406 196" fill="none" stroke="' + C.ok + '" stroke-width="2.4" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<line x1="486" y1="168" x2="516" y2="144" stroke="' + C.ok + '" stroke-width="2.4" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<path d="M 78 192 Q 312 316 550 144" fill="none" stroke="' + C.accent + '" stroke-width="2.2" stroke-dasharray="5 3" marker-end="url(#arr-' + id + '-accent)"/>' +
      // ノードボックス
      nodeCard(18, 134, 108, 56, 'アメリカ', ['ポトシ銀・砂糖'], C.bad, { headerH: 24, titleSize: 12, lineSize: 12, padTop: 18 }) +
      nodeCard(154, 80, 96, 56, '西欧', ['毛織物・銃'], C.curve, { headerH: 24, titleSize: 12.5, lineSize: 12, padTop: 18 }) +
      nodeCard(142, 198, 114, 56, 'アフリカ', ['奴隷供給(西岸)'], C.bad, { headerH: 24, titleSize: 12, lineSize: 12, padTop: 18 }) +
      nodeCard(280, 122, 118, 58, 'イスラーム圏', ['ダウ船・商業網'], C.curve, { headerH: 24, titleSize: 12, lineSize: 12, padTop: 19 }) +
      nodeCard(408, 170, 112, 56, 'インド・東南', ['香辛料・綿布'], C.ok, { headerH: 24, titleSize: 12, lineSize: 12, padTop: 18 }) +
      nodeCard(492, 84, 110, 56, '東アジア', ['絹・茶・磁器'], C.ok, { headerH: 24, titleSize: 12, lineSize: 12, padTop: 18 }) +
      // ピル注釈
      labelPill(400, 58, 224, 24, '草原・オアシス(モンゴル駅伝)', { border: C.warn, fill: C.warn, size: 12 }) +
      labelPill(458, 246, 178, 24, '海の道(ムスリム/鄭和)', { border: C.ok, fill: C.ok, size: 12 }) +
      labelPill(314, 294, 272, 26, '世界銀の流れ：マニラ=ガレオン貿易', { border: C.accent, fill: C.accent, size: 12 }) +
      haloText(88, 278, '大西洋三角貿易', { fill: C.bad, size: 12, weight: 700 });
    return wrapSvg(id, '前近代から近世にかけてのユーラシア・大西洋交易ネットワーク図', body, '0 0 620 326');
  }

  // 6. 世界史探究：三大宗教の分岐と地域対比
  function svgSekaishiReligionCompare() {
    const id = 'soc-sekaishi-religion-compare';
    const body =
      '<text x="310" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '三大宗教の成立・宗派分岐と伝播地域の対比</text>' +
      // 仏教
      '<rect x="18" y="42" width="186" height="284" rx="10" fill="' + C.ok + '" fill-opacity="0.08" stroke="' + C.ok + '" stroke-width="1.5"/>' +
      labelPill(111, 52, 166, 26, '仏教 (前5c・印)', { border: C.ok, fill: C.ok, size: 12 }) +
      '<text x="111" y="88" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">シッダールタ</text>' +
      '<text x="111" y="109" fill="' + C.sub + '" font-size="12" text-anchor="middle">四諦・八正道・縁起</text>' +
      '<rect x="28" y="124" width="166" height="88" rx="8" fill="' + C.pillBg + '" stroke="' + C.ok + '" stroke-width="1.2"/>' +
      '<text x="111" y="147" fill="' + C.ok + '" font-size="12.5" font-weight="700" text-anchor="middle">上座部仏教</text>' +
      '<text x="111" y="170" fill="' + C.text + '" font-size="12" text-anchor="middle">戒律重視・自己解脱</text>' +
      '<text x="111" y="193" fill="' + C.sub + '" font-size="12" text-anchor="middle">スリランカ・東南亜</text>' +
      '<rect x="28" y="224" width="166" height="88" rx="8" fill="' + C.pillBg + '" stroke="' + C.ok + '" stroke-width="1.2"/>' +
      '<text x="111" y="247" fill="' + C.ok + '" font-size="12.5" font-weight="700" text-anchor="middle">大乗仏教</text>' +
      '<text x="111" y="270" fill="' + C.text + '" font-size="12" text-anchor="middle">他者救済・菩薩信仰</text>' +
      '<text x="111" y="293" fill="' + C.sub + '" font-size="12" text-anchor="middle">中国・朝鮮・日本</text>' +
      // キリスト教
      '<rect x="217" y="42" width="186" height="284" rx="10" fill="' + C.curve + '" fill-opacity="0.08" stroke="' + C.curve + '" stroke-width="1.5"/>' +
      labelPill(310, 52, 168, 26, 'キリスト教 (1c)', { border: C.curve, fill: C.curve, size: 12 }) +
      '<text x="310" y="88" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">イエス・パウロ</text>' +
      '<text x="310" y="109" fill="' + C.sub + '" font-size="12" text-anchor="middle">三位一体説(公会議)</text>' +
      '<rect x="227" y="124" width="166" height="58" rx="8" fill="' + C.pillBg + '" stroke="' + C.curve + '" stroke-width="1.2"/>' +
      '<text x="310" y="147" fill="' + C.curve + '" font-size="12" font-weight="700" text-anchor="middle">カトリック (西欧)</text>' +
      '<text x="310" y="169" fill="' + C.sub + '" font-size="12" text-anchor="middle">教皇首位・中南米</text>' +
      '<rect x="227" y="190" width="166" height="58" rx="8" fill="' + C.pillBg + '" stroke="' + C.curve + '" stroke-width="1.2"/>' +
      '<text x="310" y="213" fill="' + C.curve + '" font-size="12" font-weight="700" text-anchor="middle">正教会 (東欧・露)</text>' +
      '<text x="310" y="235" fill="' + C.sub + '" font-size="12" text-anchor="middle">1054分裂・ビザンツ</text>' +
      '<rect x="227" y="256" width="166" height="58" rx="8" fill="' + C.pillBg + '" stroke="' + C.warn + '" stroke-width="1.2"/>' +
      '<text x="310" y="279" fill="' + C.warn + '" font-size="12" font-weight="700" text-anchor="middle">プロテスタント</text>' +
      '<text x="310" y="301" fill="' + C.sub + '" font-size="12" text-anchor="middle">聖書中心(16c改革)</text>' +
      // イスラーム
      '<rect x="416" y="42" width="186" height="284" rx="10" fill="' + C.warn + '" fill-opacity="0.08" stroke="' + C.warn + '" stroke-width="1.5"/>' +
      labelPill(509, 52, 168, 26, 'イスラーム (7c)', { border: C.warn, fill: C.warn, size: 12 }) +
      '<text x="509" y="88" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">622 ヒジュラ</text>' +
      '<text x="509" y="109" fill="' + C.sub + '" font-size="12" text-anchor="middle">聖典・六信五行</text>' +
      '<rect x="426" y="124" width="166" height="88" rx="8" fill="' + C.pillBg + '" stroke="' + C.warn + '" stroke-width="1.2"/>' +
      '<text x="509" y="147" fill="' + C.warn + '" font-size="12.5" font-weight="700" text-anchor="middle">スンナ派 (多数)</text>' +
      '<text x="509" y="170" fill="' + C.text + '" font-size="12" text-anchor="middle">預言者の慣行重視</text>' +
      '<text x="509" y="193" fill="' + C.sub + '" font-size="12" text-anchor="middle">アッバース/オスマン</text>' +
      '<rect x="426" y="224" width="166" height="88" rx="8" fill="' + C.pillBg + '" stroke="' + C.bad + '" stroke-width="1.2"/>' +
      '<text x="509" y="247" fill="' + C.bad + '" font-size="12.5" font-weight="700" text-anchor="middle">シーア派</text>' +
      '<text x="509" y="270" fill="' + C.text + '" font-size="12" text-anchor="middle">アリー家系の正統性</text>' +
      '<text x="509" y="293" fill="' + C.sub + '" font-size="12" text-anchor="middle">サファヴィー朝など</text>';
    return wrapSvg(id, '三大宗教（仏教・キリスト教・イスラーム）の宗派分岐と特徴の対比図', body, '0 0 620 344');
  }

  // 7. 公共：倫理思想比較と社会契約説
  function svgKoukyouEthicsMap() {
    const id = 'soc-koukyou-ethics-map';
    const body =
      '<text x="310" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '公共的判断の三大倫理枠組みと社会契約説</text>' +
      nodeCard(18, 40, 186, 166, '功利主義 (結果)', [
        '最大多数の最大幸福',
        'ベンサム：量的快楽',
        'ミル：質的快楽・自由',
        '注意：少数者権利への',
        '配慮と多数専制防止'
      ], C.curve, { headerH: 27, titleSize: 12.5, lineSize: 12, padTop: 20, lineGap: 24 }) +
      nodeCard(217, 40, 186, 166, '義務論 (カント)', [
        '基準は動機 (善意志)',
        '定言命法・普遍化原則',
        '人格は常に目的として',
        '扱い、手段にしない',
        '医療同意・人権の根拠'
      ], C.ok, { headerH: 27, titleSize: 12.5, lineSize: 12, padTop: 20, lineGap: 24 }) +
      nodeCard(416, 40, 186, 166, '現代の正義論', [
        'ロールズ：無知ベール',
        '基本自由と格差原理',
        'ノージック：最小国家',
        'サンデル：共通善',
        'セン：潜在能力重視'
      ], C.warn, { headerH: 27, titleSize: 12.5, lineSize: 12, padTop: 20, lineGap: 24 }) +
      // 下段：社会契約説
      '<rect x="18" y="228" width="584" height="106" rx="10" fill="' + C.accent + '" fill-opacity="0.08" stroke="' + C.accent + '" stroke-width="1.4"/>' +
      labelPill(310, 232, 260, 24, '社会契約説の3類型 (国家の根拠)', { border: C.accent, fill: C.accent, size: 12 }) +
      '<text x="115" y="266" fill="' + C.text + '" font-size="12.5" font-weight="700" text-anchor="middle">ホッブズ</text>' +
      '<text x="115" y="289" fill="' + C.sub + '" font-size="12" text-anchor="middle">万人の万人への闘争</text>' +
      '<text x="115" y="313" fill="' + C.curve + '" font-size="12" font-weight="700" text-anchor="middle">自然権譲渡→絶対主権</text>' +
      '<line x1="212" y1="252" x2="212" y2="322" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="310" y="266" fill="' + C.text + '" font-size="12.5" font-weight="700" text-anchor="middle">ロック</text>' +
      '<text x="310" y="289" fill="' + C.sub + '" font-size="12" text-anchor="middle">生命・自由・財産信託</text>' +
      '<text x="310" y="313" fill="' + C.ok + '" font-size="12" font-weight="700" text-anchor="middle">間接民主制・抵抗権</text>' +
      '<line x1="408" y1="252" x2="408" y2="322" stroke="' + C.grid + '" stroke-width="1.2"/>' +
      '<text x="505" y="266" fill="' + C.text + '" font-size="12.5" font-weight="700" text-anchor="middle">ルソー</text>' +
      '<text x="505" y="289" fill="' + C.sub + '" font-size="12" text-anchor="middle">人民主権と一般意志</text>' +
      '<text x="505" y="313" fill="' + C.warn + '" font-size="12" font-weight="700" text-anchor="middle">直接民主制を重視</text>';
    return wrapSvg(id, '功利主義・義務論・現代の正義論と社会契約説の対比図', body, '0 0 620 352');
  }

  // 8. 公共：三権分立と抑制・均衡（議院内閣制）
  function svgKoukyouSeparationPowers() {
    const id = 'soc-koukyou-separation-powers';
    const body =
      '<text x="300" y="24" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '日本の三権分立：抑制と均衡（議院内閣制）</text>' +
      nodeCard(204, 42, 192, 74, '国会（立法権）', ['国権の最高機関', '法律・予算の議決'], C.curve, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 }) +
      nodeCard(18, 212, 184, 76, '内閣（行政権）', ['国会へ連帯責任', '政令・条約締結'], C.ok, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 }) +
      nodeCard(398, 212, 184, 76, '裁判所（司法権）', ['司法権の独立', '憲法の番人'], C.warn, { headerH: 26, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 }) +
      // 国会 ⇄ 内閣
      '<line x1="202" y1="88" x2="108" y2="206" stroke="' + C.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<line x1="130" y1="208" x2="220" y2="118" stroke="' + C.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +
      labelPill(102, 134, 152, 24, '首相指名・不信任決議', { border: C.curve, fill: C.curve, size: 12 }) +
      labelPill(208, 174, 118, 24, '衆議院の解散', { border: C.ok, fill: C.ok, size: 12 }) +
      // 国会 ⇄ 裁判所
      '<line x1="398" y1="88" x2="492" y2="206" stroke="' + C.curve + '" stroke-width="2" marker-end="url(#arr-' + id + '-curve)"/>' +
      '<line x1="470" y1="208" x2="380" y2="118" stroke="' + C.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +
      labelPill(498, 134, 148, 24, '弾劾裁判所の設置', { border: C.curve, fill: C.curve, size: 12 }) +
      labelPill(392, 174, 126, 24, '違憲立法審査権', { border: C.warn, fill: C.warn, size: 12 }) +
      // 内閣 ⇄ 裁判所
      '<line x1="204" y1="242" x2="392" y2="242" stroke="' + C.ok + '" stroke-width="2" marker-end="url(#arr-' + id + '-ok)"/>' +
      '<line x1="392" y1="264" x2="204" y2="264" stroke="' + C.warn + '" stroke-width="2" marker-end="url(#arr-' + id + '-warn)"/>' +
      labelPill(300, 224, 166, 24, '長官指名・裁判官任命', { border: C.ok, fill: C.ok, size: 12 }) +
      labelPill(300, 282, 152, 24, '命令・処分違憲審査', { border: C.warn, fill: C.warn, size: 12 }) +
      // 国民監視注記
      '<text x="300" y="322" fill="' + C.sub + '" font-size="12" font-weight="600" text-anchor="middle">' +
      '国民主権：選挙・最高裁裁判官の国民審査・世論で三権全体を監視</text>';
    return wrapSvg(id, '日本の三権分立における国会・内閣・裁判所の抑制と均衡図', body, '0 0 600 340');
  }

  // 9. 公共：需要と供給の均衡・超過需要/供給・曲線シフト（厳密交点計算）
  function svgKoukyouSupplyDemand() {
    const id = 'soc-koukyou-supply-demand';
    // S: (96, 244) → (356, 68)
    const sx1 = 96, sy1 = 244, sx2 = 356, sy2 = 68;
    const ms = (sy2 - sy1) / (sx2 - sx1);
    // D: (96, 68) → (330, 244)
    const dx1 = 96, dy1 = 68, dx2 = 330, dy2 = 244;
    const md = (dy2 - dy1) / (dx2 - dx1);
    // D': 右へ +54px シフト
    const shiftX = 54;
    const d2x1 = dx1 + shiftX, d2y1 = dy1, d2x2 = dx2 + shiftX, d2y2 = dy2;

    // 厳密交点 E(S ∩ D), E'(S ∩ D')
    const ex = (dy1 - sy1 + ms * sx1 - md * dx1) / (ms - md);
    const ey = sy1 + ms * (ex - sx1);
    const e2x = (d2y1 - sy1 + ms * sx1 - md * d2x1) / (ms - md);
    const e2y = sy1 + ms * (e2x - sx1);

    // 超過供給ライン y=104, 超過需要ライン y=214
    const p1Y = 104, p2Y = 214;
    const p1Dx = dx1 + (p1Y - dy1) / md;
    const p1Sx = sx1 + (p1Y - sy1) / ms;
    const p2Sx = sx1 + (p2Y - sy1) / ms;
    const p2Dx = dx1 + (p2Y - dy1) / md;

    const body =
      '<text x="300" y="22" fill="' + C.text + '" font-size="14" font-weight="700" text-anchor="middle">' +
      '需要・供給曲線と均衡価格の決定（曲線シフト）</text>' +
      // 補助線
      '<line x1="68" y1="' + p1Y + '" x2="386" y2="' + p1Y + '" stroke="' + C.grid + '" stroke-width="1" stroke-dasharray="3 3"/>' +
      '<line x1="68" y1="' + p2Y + '" x2="386" y2="' + p2Y + '" stroke="' + C.grid + '" stroke-width="1" stroke-dasharray="3 3"/>' +
      // 軸
      '<line x1="60" y1="270" x2="394" y2="270" stroke="' + C.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<line x1="68" y1="278" x2="68" y2="40" stroke="' + C.axis + '" stroke-width="1.8" marker-end="url(#arr-' + id + '-axis)"/>' +
      '<text x="392" y="294" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="end">Q(数量)</text>' +
      '<text x="68" y="34" fill="' + C.text + '" font-size="12" font-weight="700" text-anchor="middle">P(価格)</text>' +
      '<text x="54" y="288" fill="' + C.sub + '" font-size="12" font-weight="700" text-anchor="middle">O</text>' +
      // 超過供給・超過需要
      '<line x1="' + p1Dx.toFixed(1) + '" y1="' + p1Y + '" x2="' + p1Sx.toFixed(1) + '" y2="' + p1Y + '" stroke="' + C.bad + '" stroke-width="2.6"/>' +
      labelPill((p1Dx + p1Sx) / 2, p1Y, 126, 23, '超過供給 (P↓)', { border: C.bad, fill: C.bad, size: 12 }) +
      '<line x1="' + p2Sx.toFixed(1) + '" y1="' + p2Y + '" x2="' + p2Dx.toFixed(1) + '" y2="' + p2Y + '" stroke="' + C.accent + '" stroke-width="2.6"/>' +
      labelPill((p2Sx + p2Dx) / 2, p2Y, 126, 23, '超過需要 (P↑)', { border: C.accent, fill: C.accent, size: 12 }) +
      // 曲線 S, D, D'
      '<line x1="' + sx1 + '" y1="' + sy1 + '" x2="' + sx2 + '" y2="' + sy2 + '" stroke="' + C.ok + '" stroke-width="2.8"/>' +
      '<line x1="' + dx1 + '" y1="' + dy1 + '" x2="' + dx2 + '" y2="' + dy2 + '" stroke="' + C.curve + '" stroke-width="2.8"/>' +
      '<line x1="' + d2x1 + '" y1="' + d2y1 + '" x2="' + d2x2 + '" y2="' + d2y2 + '" stroke="' + C.warn + '" stroke-width="2.4" stroke-dasharray="5 3"/>' +
      // シフト矢印
      '<line x1="274" y1="186" x2="314" y2="186" stroke="' + C.warn + '" stroke-width="2.1" marker-end="url(#arr-' + id + '-warn)"/>' +
      // 均衡点への破線
      '<line x1="68" y1="' + ey.toFixed(1) + '" x2="' + ex.toFixed(1) + '" y2="' + ey.toFixed(1) + '" stroke="' + C.axis + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<line x1="' + ex.toFixed(1) + '" y1="' + ey.toFixed(1) + '" x2="' + ex.toFixed(1) + '" y2="270" stroke="' + C.axis + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<line x1="68" y1="' + e2y.toFixed(1) + '" x2="' + e2x.toFixed(1) + '" y2="' + e2y.toFixed(1) + '" stroke="' + C.warn + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      '<line x1="' + e2x.toFixed(1) + '" y1="' + e2y.toFixed(1) + '" x2="' + e2x.toFixed(1) + '" y2="270" stroke="' + C.warn + '" stroke-width="1.3" stroke-dasharray="3 2"/>' +
      // 均衡点
      '<circle cx="' + ex.toFixed(1) + '" cy="' + ey.toFixed(1) + '" r="5" fill="' + C.curve + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      '<circle cx="' + e2x.toFixed(1) + '" cy="' + e2y.toFixed(1) + '" r="5" fill="' + C.warn + '" stroke="' + C.halo + '" stroke-width="1.6"/>' +
      // 軸・点ラベル（重ならない位置へ配置）
      '<text x="60" y="' + (p1Y + 4) + '" fill="' + C.bad + '" font-size="12" font-weight="700" text-anchor="end">P₁</text>' +
      '<text x="60" y="' + (e2y + 4).toFixed(1) + '" fill="' + C.warn + '" font-size="12" font-weight="700" text-anchor="end">P*\'</text>' +
      '<text x="60" y="' + (ey + 4).toFixed(1) + '" fill="' + C.curve + '" font-size="12" font-weight="700" text-anchor="end">P*</text>' +
      '<text x="60" y="' + (p2Y + 4) + '" fill="' + C.accent + '" font-size="12" font-weight="700" text-anchor="end">P₂</text>' +
      '<text x="' + ex.toFixed(1) + '" y="292" fill="' + C.curve + '" font-size="12" font-weight="700" text-anchor="middle">Q*</text>' +
      '<text x="' + e2x.toFixed(1) + '" y="292" fill="' + C.warn + '" font-size="12" font-weight="700" text-anchor="middle">Q*\'</text>' +
      haloText(ex - 16, ey - 8, 'E', { fill: C.curve, size: 13, weight: 700 }) +
      haloText(e2x + 16, e2y - 10, "E'", { fill: C.warn, size: 13, weight: 700 }) +
      haloText(360, 62, 'S', { fill: C.ok, size: 13, weight: 700, anchor: 'start' }) +
      haloText(324, 260, 'D', { fill: C.curve, size: 12.5, weight: 700 }) +
      haloText(384, 252, "D'", { fill: C.warn, size: 12.5, weight: 700, anchor: 'start' }) +
      // 右側解説カード
      nodeCard(412, 46, 174, 224, 'シフトの識別法', [
        '価格変化のみ：',
        '曲線「上」を移動',
        '────────',
        '所得増・嗜好増：',
        'Dが右シフト(D\')',
        'P*上昇・Q*増加',
        '────────',
        '技術革新・費用減：',
        'Sが右シフト'
      ], C.curve, { headerH: 27, titleSize: 12.5, lineSize: 12, padTop: 18, lineGap: 20 });
    return wrapSvg(id, '需要曲線・供給曲線の均衡価格および需要増加による右シフト図', body, '0 0 604 316');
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
