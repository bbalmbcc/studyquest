/**
 * Reference Diagrams History Maps Module
 * 歴史総合・世界史探究 拡充用の勢力図・国土面積比較・陸路／海路 SVG マップ（計8件）
 *
 * 設計方針:
 * - Light（Ocean Glass）・Dark（Abyss）両テーマの --diag-* CSS 変数に追従（フォールバック付き）
 * - すべての <text> を 12px 以上とし、背景ハロー（.svg-halo）または背景ピル（.svg-label-pill）を適用
 * - 実線 = 陸路・鉄道・戦線前進、破線 = 海路・運河・交易航路、半透明ポリゴン = 勢力圏・版図
 * - UMD 形式によりブラウザ（RefDiagrams.register 自動登録）と Node VM（module.exports）の両方で動作
 */
(function (root, factory) {
  const api = factory();
  if (root && root.RefDiagrams && typeof root.RefDiagrams.register === 'function') {
    root.RefDiagrams.register(api.DIAGRAMS);
  }
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  } else {
    root.RefDiagramsHistoryMaps = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  const FONT_FAMILY = "'Noto Sans JP', 'Hiragino Sans', 'Meiryo', system-ui, -apple-system, sans-serif";

  // Light / Dark 両テーマで WCAG AA 以上を維持する --diag-* トークン（フォールバック値付き）
  const C = {
    axis: 'var(--diag-axis, #334155)',
    grid: 'var(--diag-grid, #CBD5E1)',
    curve: 'var(--diag-curve, #0284C7)',
    accent: 'var(--diag-accent, #6D28D9)',
    warn: 'var(--diag-warn, #C2410C)',
    ok: 'var(--diag-ok, #047857)',
    bad: 'var(--diag-bad, #BE123C)',
    text: 'var(--diag-text, #0F172A)',
    sub: 'var(--diag-text-sub, #475569)',
    halo: 'var(--diag-halo, #FFFFFF)',
    pillBg: 'var(--diag-pill-bg, #F8FAFC)',
    pillBorder: 'var(--diag-pill-border, #CBD5E1)'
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
    if ('.,:|()[]{}\'・-'.includes(ch)) return fs * 0.50;
    if ('=+-×<>→←↑↓'.includes(ch)) return fs * 0.78;
    if ('²³⁰¹⁴⁵⁶⁷⁸⁹'.includes(ch)) return fs * 0.54;
    const code = ch.charCodeAt(0);
    if (code >= 0x2E80) return fs * 1.03;
    if (ch >= 'A' && ch <= 'Z') return fs * 0.72;
    if (ch >= '0' && ch <= '9') return fs * 0.62;
    return fs * 0.60;
  }

  function estimateTextWidth(str, fs) {
    return Array.from(String(str == null ? '' : str)).reduce(function (acc, ch) {
      return acc + estimateCharWidth(ch, fs);
    }, 0);
  }

  function makeProjector(lonMin, lonMax, latMin, latMax, x0, y0, w, h) {
    return function (lon, lat) {
      const x = x0 + ((lon - lonMin) / (lonMax - lonMin)) * w;
      const y = y0 + ((latMax - lat) / (latMax - latMin)) * h;
      return [Number(x.toFixed(1)), Number(y.toFixed(1))];
    };
  }

  function pathFromLonLat(pts, proj, closed) {
    if (!pts || !pts.length) return '';
    let d = '';
    for (let i = 0; i < pts.length; i++) {
      const p = proj(pts[i][0], pts[i][1]);
      d += (i === 0 ? 'M ' : ' L ') + p[0] + ' ' + p[1];
    }
    return closed ? d + ' Z' : d;
  }

  function arrowDefs(id, clipRects) {
    const specs = [
      ['axis', C.axis],
      ['curve', C.curve],
      ['accent', C.accent],
      ['ok', C.ok],
      ['warn', C.warn],
      ['bad', C.bad]
    ];
    let defs = '<defs>';
    for (let i = 0; i < specs.length; i++) {
      const name = specs[i][0];
      const color = specs[i][1];
      defs +=
        '<marker id="arr-' + id + '-' + name + '" viewBox="0 0 10 10" refX="8" refY="5" ' +
        'markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">' +
        '<path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="' + color + '"/>' +
        '</marker>';
    }
    if (Array.isArray(clipRects)) {
      for (let j = 0; j < clipRects.length; j++) {
        const cr = clipRects[j];
        defs +=
          '<clipPath id="' + cr.id + '">' +
          '<rect x="' + cr.x + '" y="' + cr.y + '" width="' + cr.w + '" height="' + cr.h + '" rx="' + (cr.rx || 8) + '"/>' +
          '</clipPath>';
      }
    }
    defs += '</defs>';
    return defs;
  }

  function wrapSvg(id, ariaLabel, body, opts) {
    const o = opts || {};
    const vb = o.viewBox || '0 0 560 330';
    return (
      '<svg class="ref-diagram-svg ref-diagram-history-map-svg" viewBox="' + vb + '" width="100%" ' +
      'preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + escapeXml(ariaLabel) + '" ' +
      'font-family="' + escapeXml(FONT_FAMILY) + '" xmlns="http://www.w3.org/2000/svg">' +
      arrowDefs(id, o.clips) +
      body +
      '</svg>'
    );
  }

  function headerBar(title, badgeText, badgeColor) {
    let s =
      '<text class="svg-halo" x="16" y="25" fill="' + C.text + '" font-size="14" font-weight="800" ' +
      'text-anchor="start" stroke="' + C.halo + '" stroke-width="4" stroke-linejoin="round" paint-order="stroke" ' +
      'style="font-variant-numeric:tabular-nums">' + escapeXml(title) + '</text>';
    if (badgeText) {
      const bc = badgeColor || C.curve;
      const w = Math.max(66, estimateTextWidth(badgeText, 12) + 18);
      const rx = 544 - w;
      s +=
        '<g class="svg-label-pill">' +
        '<rect class="svg-label-pill-rect" x="' + rx.toFixed(1) + '" y="8" width="' + w.toFixed(1) + '" height="22" rx="11" ' +
        'fill="' + C.pillBg + '" stroke="' + bc + '" stroke-width="1.2"/>' +
        '<text class="svg-label-pill-text" x="' + (rx + w / 2).toFixed(1) + '" y="23.5" fill="' + bc + '" ' +
        'font-size="12" font-weight="700" text-anchor="middle" style="font-variant-numeric:tabular-nums">' +
        escapeXml(badgeText) + '</text></g>';
    }
    return s;
  }

  function mapFrame(x, y, w, h) {
    return (
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="8" ' +
      'fill="' + C.grid + '" fill-opacity="0.20" stroke="' + C.pillBorder + '" stroke-width="1.2"/>'
    );
  }

  function graticule(proj, lons, lats) {
    let out = '<g stroke="' + C.grid + '" stroke-opacity="0.45" stroke-width="0.7" stroke-dasharray="2 3">';
    for (let i = 0; i < lons.length; i++) {
      const p1 = proj(lons[i], lats[0]);
      const p2 = proj(lons[i], lats[lats.length - 1]);
      out += '<line x1="' + p1[0] + '" y1="' + p1[1] + '" x2="' + p2[0] + '" y2="' + p2[1] + '"/>';
    }
    for (let j = 0; j < lats.length; j++) {
      const q1 = proj(lons[0], lats[j]);
      const q2 = proj(lons[lons.length - 1], lats[j]);
      out += '<line x1="' + q1[0] + '" y1="' + q1[1] + '" x2="' + q2[0] + '" y2="' + q2[1] + '"/>';
    }
    out += '</g>';
    return out;
  }

  function landGroup(polys, proj) {
    let out = '<g class="svg-land-group">';
    for (let i = 0; i < polys.length; i++) {
      out +=
        '<path d="' + pathFromLonLat(polys[i], proj, true) + '" ' +
        'fill="' + C.pillBg + '" stroke="' + C.axis + '" stroke-opacity="0.58" stroke-width="1.05" stroke-linejoin="round"/>';
    }
    out += '</g>';
    return out;
  }

  function territoryPoly(pts, proj, color, opacity, strokeDash) {
    const dash = strokeDash ? ' stroke-dasharray="' + strokeDash + '"' : '';
    return (
      '<path d="' + pathFromLonLat(pts, proj, true) + '" ' +
      'fill="' + color + '" fill-opacity="' + (opacity || 0.22) + '" ' +
      'stroke="' + color + '" stroke-opacity="0.88" stroke-width="1.6" stroke-linejoin="round"' + dash + '/>'
    );
  }

  function routeLine(pts, proj, color, opts) {
    const o = opts || {};
    const dash = o.sea ? ' stroke-dasharray="6 4"' : (o.dash ? ' stroke-dasharray="' + o.dash + '"' : '');
    const sw = o.width || 2.3;
    const marker = o.arrow ? ' marker-end="url(#arr-' + o.arrow + ')"' : '';
    return (
      '<path d="' + pathFromLonLat(pts, proj, false) + '" fill="none" stroke="' + color + '" ' +
      'stroke-width="' + sw + '" stroke-linecap="round" stroke-linejoin="round"' + dash + marker + '/>'
    );
  }

  function cityDot(lon, lat, proj, color, r) {
    const p = proj(lon, lat);
    return (
      '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="' + (r || 3.4) + '" ' +
      'fill="' + color + '" stroke="' + C.halo + '" stroke-width="1.4"/>'
    );
  }

  function haloText(x, y, text, opts) {
    const o = opts || {};
    const fill = o.fill || C.text;
    const fs = Math.max(12, o.size || 12);
    const fw = o.weight || 700;
    const anchor = o.anchor || 'middle';
    const sw = o.strokeWidth != null ? o.strokeWidth : 4.2;
    return (
      '<text class="svg-halo" x="' + Number(x).toFixed(1) + '" y="' + Number(y).toFixed(1) + '" ' +
      'fill="' + fill + '" font-size="' + fs + '" font-weight="' + fw + '" text-anchor="' + anchor + '" ' +
      'stroke="' + C.halo + '" stroke-width="' + sw + '" stroke-linejoin="round" paint-order="stroke" ' +
      'style="font-variant-numeric:tabular-nums">' + escapeXml(text) + '</text>'
    );
  }

  function labelPill(cx, cy, text, opts) {
    const o = opts || {};
    const fs = Math.max(12, o.size || 12);
    const fw = o.weight || 700;
    const padX = o.padX != null ? o.padX : 6.5;
    const h = o.h || 20;
    const w = Math.max(o.minW || 0, estimateTextWidth(text, fs) + padX * 2);
    const x = cx - w / 2;
    const y = cy - h / 2;
    const border = o.border || C.pillBorder;
    const fill = o.fill || C.text;
    const bg = o.bg || C.pillBg;
    return (
      '<g class="svg-label-pill">' +
      '<rect class="svg-label-pill-rect" x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" ' +
      'width="' + w.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="6" ' +
      'fill="' + bg + '" fill-opacity="0.94" stroke="' + border + '" stroke-width="1.15"/>' +
      '<text class="svg-label-pill-text" x="' + Number(cx).toFixed(1) + '" y="' + (cy + 4.3).toFixed(1) + '" ' +
      'fill="' + fill + '" font-size="' + fs + '" font-weight="' + fw + '" text-anchor="middle" ' +
      'style="font-variant-numeric:tabular-nums">' + escapeXml(text) + '</text>' +
      '</g>'
    );
  }

  // 下段の凡例（1行または2行・自動等間隔配置）
  function legendRow(items, y, startX) {
    let x = startX != null ? startX : 18;
    let out = '<g class="svg-legend">';
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (it.type === 'poly') {
        out +=
          '<rect x="' + x.toFixed(1) + '" y="' + (y - 9) + '" width="14" height="10" rx="2.5" ' +
          'fill="' + it.color + '" fill-opacity="0.30" stroke="' + it.color + '" stroke-width="1.4"/>';
        x += 19;
      } else if (it.type === 'line') {
        out +=
          '<line x1="' + x.toFixed(1) + '" y1="' + (y - 4) + '" x2="' + (x + 18).toFixed(1) + '" y2="' + (y - 4) + '" ' +
          'stroke="' + it.color + '" stroke-width="2.4" stroke-linecap="round"/>';
        x += 23;
      } else if (it.type === 'dash') {
        out +=
          '<line x1="' + x.toFixed(1) + '" y1="' + (y - 4) + '" x2="' + (x + 18).toFixed(1) + '" y2="' + (y - 4) + '" ' +
          'stroke="' + it.color + '" stroke-width="2.2" stroke-dasharray="5 3" stroke-linecap="round"/>';
        x += 23;
      } else if (it.type === 'dot') {
        out +=
          '<circle cx="' + (x + 5).toFixed(1) + '" cy="' + (y - 4) + '" r="4" fill="' + it.color + '" stroke="' + C.halo + '" stroke-width="1.1"/>';
        x += 14;
      }
      out +=
        '<text x="' + x.toFixed(1) + '" y="' + y + '" fill="' + C.sub + '" font-size="12" font-weight="600" ' +
        'text-anchor="start" style="font-variant-numeric:tabular-nums">' + escapeXml(it.label) + '</text>';
      x += estimateTextWidth(it.label, 12) + (it.gap != null ? it.gap : 14);
    }
    out += '</g>';
    return out;
  }

  // =========================================================================
  // 共通地理シルエット（lon, lat 座標ポリゴン）
  // =========================================================================

  // ユーラシア＋北アフリカ（lon: -12..142, lat: 4..64）
  const EURASIA_MAIN = [
    [-9, 37], [-9, 43], [-2, 43], [-4, 48], [2, 51], [8, 54], [10, 57], [15, 55],
    [20, 55], [24, 60], [30, 60], [30, 66], [62, 66], [105, 68], [136, 65], [142, 58],
    [138, 50], [135, 44], [130, 41], [129, 35], [126, 35], [126, 39], [124, 40], [121, 39],
    [122, 37], [118, 38], [120, 35], [122, 31], [121, 27], [117, 23], [110, 21],
    [106, 20], [109, 15], [109, 11], [105, 9], [101, 13], [100, 7], [104, 2], [101, 3],
    [98, 9], [97, 16], [94, 16], [92, 22], [88, 22], [80, 13], [77, 8], [73, 15],
    [72, 22], [67, 25], [57, 26], [51, 29], [48, 30], [50, 26], [59, 22], [53, 16],
    [43, 12], [35, 29], [36, 36], [30, 36], [26, 38], [28, 41], [35, 42], [41, 41],
    [40, 44], [32, 46], [28, 44], [26, 40], [23, 37], [20, 39], [15, 45], [18, 40],
    [15, 38], [11, 44], [5, 43], [3, 41], [-1, 37], [-6, 36]
  ];
  const EURASIA_SCAND = [
    [6, 59], [10, 64], [18, 68], [30, 68], [28, 61], [22, 61], [17, 60], [14, 56], [11, 58]
  ];
  const EURASIA_BRITAIN = [
    [-5, 50], [-4, 58], [0, 58], [2, 53], [1, 51]
  ];
  const EURASIA_NAFRICA = [
    [-12, 34], [-6, 36], [4, 37], [11, 37], [11, 33], [19, 32], [25, 31], [32, 31],
    [35, 28], [41, 18], [44, 12], [51, 11], [48, 4], [-12, 4]
  ];
  const EURASIA_JAPAN = [
    [130, 31], [133, 33], [136, 34], [140, 35], [142, 40], [141, 45], [144, 44], [140, 42],
    [139, 38], [136, 36], [132, 34], [129, 33]
  ];
  const EURASIA_SLANKA = [[80, 9.5], [81.8, 7.5], [80.4, 5.9], [79.8, 7.8]];
  const EURASIA_TAIWAN = [[120.2, 22], [121.8, 25], [121.9, 22.8], [120.5, 21.9]];
  const EURASIA_PHIL = [[120, 18], [123, 14], [126, 7], [122, 7], [120, 13]];
  const EURASIA_SUMATRA = [[95, 5.5], [99, 2], [105, -5.5], [103, -5], [96, 3]];
  const EURASIA_JAVA = [[105.5, -6], [114.5, -7.8], [114, -8.5], [106, -7.5]];
  const EURASIA_BORNEO = [[109, 1], [117, 6], [119, 1], [115, -3], [110, -2.5]];
  const EURASIA_BLACKSEA = [[28, 42], [31, 46], [39, 45], [41.5, 42], [36, 41]];
  const EURASIA_CASPIAN = [[47, 46], [51, 47], [53, 42], [53, 37], [49, 37], [48, 42]];

  const EURASIA_POLYS = [
    EURASIA_MAIN, EURASIA_SCAND, EURASIA_BRITAIN, EURASIA_NAFRICA,
    EURASIA_JAPAN, EURASIA_SLANKA, EURASIA_TAIWAN, EURASIA_PHIL,
    EURASIA_SUMATRA, EURASIA_JAVA, EURASIA_BORNEO
  ];

  // 世界地図ポリゴン（lon: -130..158, lat: -48..70）
  const WORLD_NA = [
    [-162, 65], [-130, 68], [-92, 68], [-78, 60], [-56, 52], [-66, 44], [-75, 36],
    [-81, 25], [-90, 29], [-97, 25], [-95, 19], [-88, 21], [-83, 10], [-78, 8],
    [-84, 9], [-92, 15], [-105, 20], [-112, 31], [-122, 38], [-126, 49], [-140, 60]
  ];
  const WORLD_GREENLAND = [[-52, 60], [-42, 74], [-22, 76], [-28, 65], [-46, 59]];
  const WORLD_SA = [
    [-78, 9], [-68, 11], [-50, 1], [-35, -6], [-39, -18], [-48, -26], [-56, -35],
    [-68, -54], [-74, -44], [-71, -18], [-81, -5]
  ];
  const WORLD_AFRICA = [
    [-17, 15], [-10, 34], [5, 37], [15, 32], [32, 31], [43, 12], [51, 11],
    [41, -3], [35, -25], [20, -35], [14, -22], [11, -5], [6, 4], [-5, 5], [-14, 10]
  ];
  const WORLD_MADAG = [[44, -25], [49, -13], [50, -16], [47, -25]];
  const WORLD_AUS = [
    [114, -22], [123, -16], [136, -12], [142, -11], [153, -27], [148, -38], [136, -34], [115, -34]
  ];
  const WORLD_EURASIA = [
    [-9, 37], [-9, 43], [-2, 49], [10, 56], [12, 66], [30, 69], [70, 69], [128, 69],
    [152, 62], [140, 50], [132, 42], [129, 35], [121, 39], [122, 31], [114, 22], [108, 19],
    [109, 12], [102, 2], [97, 16], [89, 22], [77, 8], [72, 22], [60, 25], [50, 29],
    [59, 22], [43, 12], [35, 29], [36, 36], [26, 38], [28, 42], [18, 40], [10, 44], [2, 42]
  ];
  const WORLD_BRITAIN = [[-5, 50], [-4, 58], [2, 53]];
  const WORLD_JAPAN = [[130, 31], [140, 36], [144, 44], [139, 40], [131, 34]];
  const WORLD_PHIL = [[120, 18], [125, 8], [121, 10]];
  const WORLD_INDO = [[96, 5], [105, -6], [116, -8], [115, -4], [102, 2]];

  const WORLD_POLYS = [
    WORLD_NA, WORLD_GREENLAND, WORLD_SA, WORLD_AFRICA, WORLD_MADAG,
    WORLD_AUS, WORLD_EURASIA, WORLD_BRITAIN, WORLD_JAPAN, WORLD_PHIL, WORLD_INDO
  ];

  // 東アジア詳細（lon: 98..146, lat: 18..52）
  const EA_MAIN = [
    [98, 18], [98, 52], [138, 52], [141, 49], [135, 44], [130, 41], [129, 35],
    [126, 35], [126, 39], [124, 40], [121, 39], [122.5, 37.3], [118, 38.7], [118.5, 37.3],
    [122, 36.8], [120, 35], [122, 31], [121.2, 28], [118, 24], [114.2, 22.3], [110, 21],
    [108, 20], [106.5, 20], [108.5, 18]
  ];
  const EA_HAINAN = [[108.6, 18.4], [110.9, 19.9], [110.4, 18.3]];
  const EA_TAIWAN = [[120.2, 22.1], [121.8, 25.1], [121.9, 22.9], [120.8, 21.9]];
  const EA_HONSHU = [
    [130.9, 33.9], [134.5, 34.6], [136.8, 34.4], [139.8, 35.3], [141.5, 38.2],
    [141.2, 41.3], [139.7, 39.7], [137.0, 36.8], [134.0, 35.5], [131.0, 34.4]
  ];
  const EA_KYUSHU = [[129.8, 31.3], [131.6, 31.5], [131.6, 33.5], [129.6, 33.2]];
  const EA_SHIKOKU = [[132.4, 33.1], [134.6, 33.5], [133.9, 34.3], [132.6, 33.8]];
  const EA_HOKKAIDO = [[140.2, 41.5], [145.2, 43.3], [144.8, 44.3], [141.6, 45.4], [140.0, 42.6]];
  const EA_SAKHALIN = [[141.8, 46.0], [143.6, 47.0], [143.0, 52.0], [141.6, 52.0]];

  const EAST_ASIA_POLYS = [
    EA_MAIN, EA_HAINAN, EA_TAIWAN, EA_HONSHU, EA_KYUSHU, EA_SHIKOKU, EA_HOKKAIDO, EA_SAKHALIN
  ];

  // =========================================================================
  // 1. 古代四大文明と三大帝国（アケメネス朝・漢・ローマ）＆王の道・シルクロード
  // =========================================================================
  function svgAncientSilkroad() {
    const id = 'hist2-map-ancient-silkroad';
    const fx = 14, fy = 38, fw = 532, fh = 236;
    const proj = makeProjector(-10, 140, 8, 56, fx, fy, fw, fh);

    // 勢力圏ポリゴン（面積の広がりを半透明で比較）
    const rome = [
      [-9, 37], [-7, 43], [-2, 50], [2, 52], [11, 47], [17, 46], [28, 44], [38, 40],
      [37, 31], [32, 26], [24, 31], [11, 33], [-6, 33]
    ];
    const achaemenid = [
      [25, 38], [28, 41], [40, 41], [48, 40], [56, 41], [67, 40], [72, 33],
      [68, 25], [56, 26], [47, 29], [36, 29], [32, 24], [26, 26], [26, 32]
    ];
    const han = [
      [75, 42], [93, 44], [108, 43], [122, 42], [128, 40], [126, 37],
      [122, 31], [118, 24], [106, 20], [99, 24], [97, 35], [82, 37]
    ];

    // 陸路（実線）
    const royalRoad = [[27.2, 38.5], [33.0, 39.2], [38.5, 38.0], [44.2, 34.0], [48.2, 32.2]];
    const silkLand = [
      [108.9, 34.3], [98.5, 39.8], [94.7, 40.1], [85.0, 41.8], [76.0, 39.5],
      [67.0, 39.7], [58.0, 37.8], [48.2, 32.2], [36.2, 36.2]
    ];
    // 海の道（破線：南端が地図枠下端 lat=8 に接触しないよう余白を確保）
    const silkSea = [
      [113.3, 22.8], [109.0, 15.6], [102.2, 11.4], [92.0, 12.6], [77.5, 12.0],
      [67.0, 21.0], [53.0, 16.0], [43.5, 12.6], [34.0, 27.5]
    ];

    const body =
      headerBar('古代三大帝国の勢力図と王の道・シルクロード', '前500〜後200年頃', C.curve) +
      mapFrame(fx, fy, fw, fh) +
      '<g clip-path="url(#clip-' + id + ')">' +
        graticule(proj, [0, 30, 60, 90, 120], [15, 30, 45]) +
        landGroup(EURASIA_POLYS, proj) +
        '<path d="' + pathFromLonLat(EURASIA_BLACKSEA, proj, true) + '" fill="' + C.grid + '" fill-opacity="0.38" stroke="' + C.axis + '" stroke-opacity="0.35" stroke-width="0.7"/>' +
        '<path d="' + pathFromLonLat(EURASIA_CASPIAN, proj, true) + '" fill="' + C.grid + '" fill-opacity="0.38" stroke="' + C.axis + '" stroke-opacity="0.35" stroke-width="0.7"/>' +
        territoryPoly(rome, proj, C.curve, 0.24) +
        territoryPoly(achaemenid, proj, C.warn, 0.24) +
        territoryPoly(han, proj, C.bad, 0.24) +
        routeLine(silkLand, proj, C.ok, { width: 2.6, arrow: id + '-ok' }) +
        routeLine(royalRoad, proj, C.warn, { width: 2.3 }) +
        routeLine(silkSea, proj, C.accent, { sea: true, width: 2.2, arrow: id + '-accent' }) +
        // 主要都市・文明ドット
        cityDot(12.5, 41.9, proj, C.curve, 3.6) +
        cityDot(48.2, 32.2, proj, C.warn, 3.6) +
        cityDot(31.2, 30.0, proj, C.axis, 3.2) +
        cityDot(67.0, 39.7, proj, C.ok, 3.2) +
        cityDot(94.7, 40.1, proj, C.ok, 3.4) +
        cityDot(108.9, 34.3, proj, C.bad, 3.6) +
      '</g>' +
      // 帝国・地域ラベル（重なりゼロ配置）
      labelPill(86, 98, 'ローマ帝国', { border: C.curve, fill: C.curve }) +
      labelPill(222, 138, 'アケメネス朝', { border: C.warn, fill: C.warn }) +
      labelPill(438, 128, '漢帝国', { border: C.bad, fill: C.bad }) +
      haloText(166, 206, 'ナイル', { fill: C.sub, size: 12, weight: 600 }) +
      haloText(286, 174, 'インダス', { fill: C.sub, size: 12, weight: 600 }) +
      haloText(322, 94, 'オアシスの道', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(172, 118, '王の道', { fill: C.warn, size: 12, weight: 700 }) +
      haloText(370, 240, '海の道（季節風）', { fill: C.accent, size: 12, weight: 700 }) +
      haloText(464, 162, '長安', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(392, 148, '敦煌', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(88, 148, 'ローマ', { fill: C.curve, size: 12, weight: 700 }) +
      // 2行凡例
      legendRow([
        { type: 'poly', color: C.curve, label: 'ローマ 約500万km²' },
        { type: 'poly', color: C.warn, label: 'アケメネス朝 約550万km²' },
        { type: 'poly', color: C.bad, label: '漢 約600〜650万km²' }
      ], 297, 26) +
      legendRow([
        { type: 'line', color: C.ok, label: 'オアシスの道（陸路）' },
        { type: 'line', color: C.warn, label: '王の道（駅伝制）' },
        { type: 'dash', color: C.accent, label: '海の道（破線）' }
      ], 319, 26);

    return wrapSvg(
      id,
      '古代ローマ帝国・アケメネス朝・漢帝国の勢力図と王の道・シルクロードの陸路および海路マップ',
      body,
      { clips: [{ id: 'clip-' + id, x: fx, y: fy, w: fw, h: fh }] }
    );
  }

  // =========================================================================
  // 2. イスラーム帝国・モンゴル帝国の大領域と陸海交易路
  // =========================================================================
  function svgIslamMongol() {
    const id = 'hist2-map-islam-mongol';
    const fx = 14, fy = 38, fw = 532, fh = 236;
    const proj = makeProjector(-12, 138, 6, 62, fx, fy, fw, fh);

    // イスラーム圏（ウマイヤ〜アッバース朝最盛期）
    const islam = [
      [-9, 37], [-3, 42], [2, 39], [10, 37], [22, 33], [32, 32], [38, 40], [48, 41],
      [62, 41], [72, 38], [73, 27], [65, 24], [58, 22], [44, 13], [36, 22], [28, 24],
      [12, 26], [-10, 26]
    ];
    // モンゴル帝国（最大版図 13世紀後半・四ハン国+元）
    const mongol = [
      [25, 48], [32, 57], [56, 58], [86, 57], [116, 56], [134, 52], [130, 41],
      [123, 33], [119, 23], [104, 21], [95, 28], [77, 34], [64, 31], [48, 30],
      [39, 36], [35, 42], [26, 44]
    ];

    // 草原の道（実線）
    const steppeRoad = [[116.4, 39.9], [102.8, 47.2], [82.0, 48.5], [60.0, 50.0], [44.0, 48.0], [30.5, 50.4]];
    // ムスリム商圏・海の道（破線）
    const muslimSea = [
      [118.6, 24.9], [108.0, 14.0], [102.2, 2.2], [80.0, 7.2], [75.8, 11.2],
      [56.0, 25.0], [49.0, 29.0]
    ];
    const redSeaRoute = [[75.8, 11.2], [44.0, 12.6], [33.0, 29.5], [31.2, 30.0]];

    const body =
      headerBar('イスラーム帝国・モンゴル帝国の版図と交易路', '8〜14世紀', C.accent) +
      mapFrame(fx, fy, fw, fh) +
      '<g clip-path="url(#clip-' + id + ')">' +
        graticule(proj, [0, 30, 60, 90, 120], [15, 30, 45]) +
        landGroup(EURASIA_POLYS, proj) +
        '<path d="' + pathFromLonLat(EURASIA_BLACKSEA, proj, true) + '" fill="' + C.grid + '" fill-opacity="0.38" stroke="' + C.axis + '" stroke-opacity="0.35" stroke-width="0.7"/>' +
        '<path d="' + pathFromLonLat(EURASIA_CASPIAN, proj, true) + '" fill="' + C.grid + '" fill-opacity="0.38" stroke="' + C.axis + '" stroke-opacity="0.35" stroke-width="0.7"/>' +
        territoryPoly(islam, proj, C.ok, 0.23) +
        territoryPoly(mongol, proj, C.accent, 0.20) +
        routeLine(steppeRoad, proj, C.warn, { width: 2.5, arrow: id + '-warn' }) +
        routeLine(muslimSea, proj, C.curve, { sea: true, width: 2.3, arrow: id + '-curve' }) +
        routeLine(redSeaRoute, proj, C.curve, { sea: true, width: 2.0 }) +
        cityDot(44.4, 33.3, proj, C.ok, 3.6) +
        cityDot(102.8, 47.2, proj, C.accent, 3.5) +
        cityDot(116.4, 39.9, proj, C.accent, 3.6) +
        cityDot(75.8, 11.2, proj, C.curve, 3.4) +
        cityDot(102.2, 2.2, proj, C.curve, 3.4) +
      '</g>' +
      labelPill(148, 186, 'イスラーム圏', { border: C.ok, fill: C.ok }) +
      labelPill(368, 72, 'モンゴル帝国', { border: C.accent, fill: C.accent }) +
      haloText(246, 82, '草原の道（ジャムチ）', { fill: C.warn, size: 12, weight: 700 }) +
      haloText(224, 152, 'バグダード', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(412, 114, 'カラコルム', { fill: C.accent, size: 12, weight: 700 }) +
      haloText(482, 146, '大都', { fill: C.accent, size: 12, weight: 700 }) +
      haloText(322, 224, 'カリカット', { fill: C.curve, size: 12, weight: 700 }) +
      haloText(406, 250, '海の道・ダウ船', { fill: C.curve, size: 12, weight: 700 }) +
      legendRow([
        { type: 'poly', color: C.accent, label: 'モンゴル 最大約2,400万km²' },
        { type: 'poly', color: C.ok, label: 'ウマイヤ朝 約1,110万km²' }
      ], 297, 26) +
      legendRow([
        { type: 'line', color: C.warn, label: '草原の道・駅伝制（陸路）' },
        { type: 'dash', color: C.curve, label: 'ムスリム商圏・陶磁の道（海路）' }
      ], 319, 26);

    return wrapSvg(
      id,
      'イスラーム帝国とモンゴル帝国の版図比較および草原の道・海の道・ムスリム商圏マップ',
      body,
      { clips: [{ id: 'clip-' + id, x: fx, y: fy, w: fw, h: fh }] }
    );
  }

  // =========================================================================
  // 3. 大航海時代の海路（ポルトガル・スペイン・三角貿易・銀の道）
  // =========================================================================
  function svgAgeOfSail() {
    const id = 'hist2-map-age-of-sail';
    const fx = 14, fy = 38, fw = 532, fh = 236;
    const proj = makeProjector(-125, 155, -48, 66, fx, fy, fw, fh);

    // ポルトガル航路（ガマ：リスボン→喜望峰→カリカット）
    const portugal = [
      [-9.1, 38.7], [-19.0, 20.0], [-20.0, -5.0], [18.4, -36.5],
      [35.0, -28.0], [42.0, -8.0], [58.0, 4.0], [75.8, 11.2]
    ];
    // スペイン航路（コロンブス：サンルーカル→カリブ海）
    const spain = [[-6.0, 36.8], [-22.0, 29.0], [-48.0, 24.0], [-74.0, 23.0]];
    // 大西洋三角貿易（欧州→西アフリカ→アメリカ→欧州）
    const tri1 = [[-3.0, 50.0], [-14.0, 12.0], [4.0, 5.0]];
    const tri2 = [[4.0, 5.0], [-25.0, -6.0], [-65.0, 16.0]];
    const tri3 = [[-65.0, 16.0], [-52.0, 36.0], [-3.0, 50.0]];
    // マニラ＝ガレオン貿易（アカプルコ→太平洋→マニラ）
    const galleon = [[-99.9, 16.8], [-125.0, 18.0]];
    const galleonEast = [[155.0, 17.0], [136.0, 16.0], [121.0, 14.6]];
    // ポトシ銀の輸送（南米西岸・パナマへ陸海連絡→大西洋銀艦隊でスペインへ）
    const potosiToPort = [[-65.8, -19.6], [-77.0, -12.0], [-79.5, 9.2]];
    const silverFleet = [[-79.5, 9.2], [-66.0, 19.0], [-42.0, 29.0], [-6.0, 36.8]];

    const body =
      headerBar('大航海時代の海路・三角貿易・銀の地球循環', '15〜17世紀', C.warn) +
      mapFrame(fx, fy, fw, fh) +
      '<g clip-path="url(#clip-' + id + ')">' +
        graticule(proj, [-90, -30, 30, 90, 150], [-30, 0, 30]) +
        landGroup(WORLD_POLYS, proj) +
        routeLine(portugal, proj, C.ok, { sea: true, width: 2.3, arrow: id + '-ok' }) +
        routeLine(spain, proj, C.warn, { sea: true, width: 2.2, arrow: id + '-warn' }) +
        routeLine(tri1, proj, C.bad, { sea: true, width: 2.0, arrow: id + '-bad' }) +
        routeLine(tri2, proj, C.bad, { sea: true, width: 2.0, arrow: id + '-bad' }) +
        routeLine(tri3, proj, C.bad, { sea: true, width: 2.0, arrow: id + '-bad' }) +
        routeLine(galleon, proj, C.accent, { sea: true, width: 2.3, arrow: id + '-accent' }) +
        routeLine(galleonEast, proj, C.accent, { sea: true, width: 2.3, arrow: id + '-accent' }) +
        routeLine(potosiToPort, proj, C.curve, { width: 2.1 }) +
        routeLine(silverFleet, proj, C.curve, { sea: true, width: 2.1, arrow: id + '-curve' }) +
        cityDot(-9.1, 38.7, proj, C.ok, 3.2) +
        cityDot(75.8, 11.2, proj, C.ok, 3.4) +
        cityDot(-99.9, 16.8, proj, C.accent, 3.4) +
        cityDot(121.0, 14.6, proj, C.accent, 3.4) +
        cityDot(-65.8, -19.6, proj, C.curve, 3.5) +
      '</g>' +
      haloText(158, 134, '三角貿易', { fill: C.bad, size: 12, weight: 800 }) +
      haloText(82, 192, 'ポトシ銀', { fill: C.curve, size: 12, weight: 700 }) +
      haloText(324, 244, '喜望峰', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(406, 174, 'カリカット', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(490, 166, 'マニラ', { fill: C.accent, size: 12, weight: 700 }) +
      haloText(58, 134, 'アカプルコ', { fill: C.accent, size: 12, weight: 700 }) +
      haloText(44, 152, '銀の道 →', { fill: C.accent, size: 12, weight: 700 }) +
      legendRow([
        { type: 'dash', color: C.ok, label: 'ポルトガル航路（インド）' },
        { type: 'dash', color: C.warn, label: 'スペイン航路（アメリカ）' },
        { type: 'dash', color: C.bad, label: '大西洋三角貿易' }
      ], 297, 26) +
      legendRow([
        { type: 'dash', color: C.accent, label: 'マニラ・ガレオン銀貿易（太平洋）' },
        { type: 'line', color: C.curve, label: 'ポトシ銀の欧州・アジア流入' }
      ], 319, 26);

    return wrapSvg(
      id,
      '大航海時代のポルトガル・スペイン航路、大西洋三角貿易、マニラ・ガレオン銀貿易の世界マップ',
      body,
      { clips: [{ id: 'clip-' + id, x: fx, y: fy, w: fw, h: fh }] }
    );
  }

  // =========================================================================
  // 4. 19世紀帝国主義のアジア・アフリカ分割とスエズ・パナマ運河・シベリア鉄道
  // =========================================================================
  function svgImperialismRoutes() {
    const id = 'hist2-map-imperialism-routes';
    const fx = 14, fy = 38, fw = 532, fh = 236;
    const proj = makeProjector(-110, 155, -38, 66, fx, fy, fw, fh);

    // 勢力圏ポリゴン（英・仏・露）
    const britAfrica = [[25, 31], [35, 30], [38, 10], [37, -10], [30, -34], [18, -34], [24, -18], [26, 8]];
    const britIndia = [[66, 33], [92, 29], [97, 17], [80, 7], [71, 20]];
    const frAfrica = [[-16, 17], [-6, 34], [10, 34], [18, 22], [18, 5], [10, 4], [-10, 6]];
    const rusEmp = [[28, 62], [65, 65], [118, 64], [142, 58], [134, 44], [92, 49], [66, 42], [44, 42], [32, 48]];

    // シベリア鉄道（実線）
    const siberiaRail = [[37.6, 55.8], [60.6, 56.8], [82.9, 55.0], [104.3, 52.3], [128.0, 49.0], [131.9, 43.1]];
    // 英 3C 連絡線（カイロ〜ケープ〜カルカッタ）
    const brit3C = [[31.2, 30.0], [35.0, 10.0], [34.0, -14.0], [18.4, -33.9]];
    const suezToIndia = [[32.5, 30.5], [43.5, 12.5], [72.8, 19.1], [88.4, 22.6]];

    const body =
      headerBar('帝国主義の勢力分割と運河・シベリア鉄道', '19世紀後半〜1914', C.bad) +
      mapFrame(fx, fy, fw, fh) +
      '<g clip-path="url(#clip-' + id + ')">' +
        graticule(proj, [-60, 0, 60, 120], [-20, 10, 40]) +
        landGroup(WORLD_POLYS, proj) +
        territoryPoly(rusEmp, proj, C.accent, 0.22) +
        territoryPoly(britAfrica, proj, C.bad, 0.24) +
        territoryPoly(britIndia, proj, C.bad, 0.26) +
        territoryPoly(frAfrica, proj, C.curve, 0.22) +
        routeLine(siberiaRail, proj, C.accent, { width: 2.6, arrow: id + '-accent' }) +
        routeLine(brit3C, proj, C.bad, { width: 2.2 }) +
        routeLine(suezToIndia, proj, C.ok, { sea: true, width: 2.2, arrow: id + '-ok' }) +
        // 運河ポイント（強調マーカー）
        cityDot(-79.9, 9.1, proj, C.warn, 5.0) +
        cityDot(32.5, 30.5, proj, C.ok, 5.0) +
        cityDot(131.9, 43.1, proj, C.accent, 3.6) +
        cityDot(37.6, 55.8, proj, C.accent, 3.5) +
      '</g>' +
      haloText(104, 184, 'パナマ運河', { fill: C.warn, size: 12, weight: 800 }) +
      haloText(104, 200, '（1914年）', { fill: C.sub, size: 12, weight: 600 }) +
      haloText(324, 108, 'スエズ運河', { fill: C.ok, size: 12, weight: 800 }) +
      haloText(396, 86, 'シベリア鉄道', { fill: C.accent, size: 12, weight: 800 }) +
      haloText(214, 152, '仏領', { fill: C.curve, size: 12, weight: 700 }) +
      haloText(306, 200, '英3C', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(414, 164, '英領インド', { fill: C.bad, size: 12, weight: 700 }) +
      legendRow([
        { type: 'poly', color: C.bad, label: '英勢力圏（3C）' },
        { type: 'poly', color: C.curve, label: '仏領（アフリカ横断）' },
        { type: 'poly', color: C.accent, label: 'ロシア帝国' }
      ], 297, 26) +
      legendRow([
        { type: 'line', color: C.accent, label: 'シベリア鉄道（陸路）' },
        { type: 'dash', color: C.ok, label: 'スエズ経由海路（1869年）' },
        { type: 'dot', color: C.warn, label: 'パナマ運河' }
      ], 319, 26);

    return wrapSvg(
      id,
      '19世紀後半の帝国主義分割、英仏露の勢力圏、スエズ運河・パナマ運河・シベリア鉄道のマップ',
      body,
      { clips: [{ id: 'clip-' + id, x: fx, y: fy, w: fw, h: fh }] }
    );
  }

  // =========================================================================
  // 5. 第一次・第二次世界大戦の主要戦線・陣営と勢力圏（欧州＋太平洋2面構成）
  // =========================================================================
  function svgWorldWars() {
    const id = 'hist2-map-world-wars';
    // 左パネル：欧州戦線（lon: -10..50, lat: 33..61）
    const lx = 14, ly = 38, lw = 258, lh = 232;
    const pEu = makeProjector(-10, 50, 33, 61, lx, ly, lw, lh);
    // 右パネル：アジア・太平洋戦線（lon: 102..178, lat: -10..48）
    const rx = 288, ry = 38, rw = 258, rh = 232;
    const pPa = makeProjector(102, 178, -10, 48, rx, ry, rw, rh);

    const euBrit = [[-5, 50], [-4, 58], [2, 53]];
    const euMain = [
      [-9, 37], [-9, 43], [-2, 49], [4, 52], [10, 55], [14, 54], [20, 55],
      [25, 60], [32, 61], [50, 61], [50, 44], [38, 45], [30, 46], [26, 40],
      [22, 37], [16, 44], [17, 40], [11, 44], [4, 43], [-2, 37]
    ];
    const euAnat = [[27, 37], [28, 41], [42, 41], [46, 36], [35, 36]];
    const axisCore = [[5, 44], [4, 51], [15, 54], [24, 54], [27, 46], [22, 40], [13, 41]];
    const ussrZone = [[30, 60], [50, 60], [50, 45], [34, 46], [30, 52]];

    // 戦線ライン
    const westFront = [[2.5, 50.8], [5.5, 49.0], [7.2, 47.4]];
    const eastFront = [[30.3, 59.9], [35.0, 53.0], [44.5, 48.7]];
    const normandy = [[-3.0, 50.5], [-0.5, 49.3]];

    // 太平洋勢力圏・主要海路
    const jpSphere = [[118, 46], [134, 46], [145, 44], [148, 28], [138, 12], [118, 10], [105, 16], [112, 34]];
    const paChina = [[102, 18], [102, 48], [134, 48], [130, 38], [122, 38], [122, 30], [114, 22], [106, 20]];
    const paJapan = [[130, 31], [140, 36], [144, 44], [139, 41], [131, 34]];
    const paPhil = [[120, 18], [125, 8], [121, 10]];
    const paTaiwan = [[120.2, 22], [121.8, 25], [121.5, 22]];
    const usAdvance = [[175, 22], [160, 20], [142, 22], [127.7, 26.2]];
    const midwayArrow = [[142, 34], [166, 30]];

    const body =
      headerBar('二つの世界大戦：主要戦線と勢力圏の変遷', '1914〜1945年', C.bad) +
      mapFrame(lx, ly, lw, lh) +
      mapFrame(rx, ry, rw, rh) +
      // 左パネル（欧州）
      '<g clip-path="url(#clip-' + id + '-eu)">' +
        graticule(pEu, [0, 20, 40], [40, 50]) +
        landGroup([euMain, euBrit, euAnat], pEu) +
        territoryPoly(axisCore, pEu, C.bad, 0.25) +
        territoryPoly(ussrZone, pEu, C.warn, 0.22) +
        routeLine(westFront, pEu, C.curve, { width: 2.6 }) +
        routeLine(eastFront, pEu, C.warn, { width: 2.6 }) +
        routeLine(normandy, pEu, C.ok, { sea: true, width: 2.2, arrow: id + '-ok' }) +
        cityDot(44.5, 48.7, pEu, C.warn, 3.6) +
        cityDot(-0.5, 49.3, pEu, C.ok, 3.4) +
        cityDot(13.4, 52.5, pEu, C.bad, 3.4) +
      '</g>' +
      labelPill(lx + lw / 2, 54, '欧州戦線（枢軸 vs 連合）', { border: C.bad, fill: C.text }) +
      haloText(78, 94, 'ノルマンディー', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(120, 152, '枢軸圏', { fill: C.bad, size: 12, weight: 800 }) +
      haloText(224, 108, '東部戦線', { fill: C.warn, size: 12, weight: 700 }) +
      haloText(202, 180, 'スターリングラード', { fill: C.warn, size: 12, weight: 700 }) +
      haloText(74, 182, '西部戦線', { fill: C.curve, size: 12, weight: 700 }) +
      // 右パネル（太平洋）
      '<g clip-path="url(#clip-' + id + '-pa)">' +
        graticule(pPa, [120, 140, 160], [0, 20, 40]) +
        landGroup([paChina, paJapan, paPhil, paTaiwan], pPa) +
        territoryPoly(jpSphere, pPa, C.bad, 0.22) +
        routeLine(usAdvance, pPa, C.ok, { sea: true, width: 2.2, arrow: id + '-ok' }) +
        routeLine(midwayArrow, pPa, C.bad, { sea: true, width: 2.0, arrow: id + '-bad' }) +
        cityDot(127.7, 26.2, pPa, C.ok, 3.6) +
        cityDot(166.0, 29.0, pPa, C.warn, 3.5) +
        cityDot(132.5, 34.4, pPa, C.bad, 3.4) +
      '</g>' +
      labelPill(rx + rw / 2, 54, 'アジア・太平洋戦線', { border: C.curve, fill: C.text }) +
      haloText(366, 118, '日本の最大圏', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(484, 98, 'ミッドウェー', { fill: C.warn, size: 12, weight: 700 }) +
      haloText(358, 146, '沖縄', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(458, 170, '連合軍の反攻', { fill: C.ok, size: 12, weight: 700 }) +
      legendRow([
        { type: 'poly', color: C.bad, label: '枢軸国の最大勢力圏' },
        { type: 'poly', color: C.warn, label: 'ソ連・東部戦線' },
        { type: 'line', color: C.curve, label: '西部戦線（WW1）' }
      ], 297, 26) +
      legendRow([
        { type: 'dash', color: C.ok, label: '連合軍の上陸・反攻路（海路）' },
        { type: 'dash', color: C.bad, label: '日本軍の進攻' }
      ], 319, 26);

    return wrapSvg(
      id,
      '第一次世界大戦・第二次世界大戦の欧州戦線およびアジア・太平洋戦線の勢力圏と進攻経路マップ',
      body,
      {
        clips: [
          { id: 'clip-' + id + '-eu', x: lx, y: ly, w: lw, h: lh },
          { id: 'clip-' + id + '-pa', x: rx, y: ry, w: rw, h: rh }
        ]
      }
    );
  }

  // =========================================================================
  // 6. 冷戦期の二大勢力圏（NATO vs ワルシャワ・非同盟諸国）と戦後アジア独立
  // =========================================================================
  function svgColdwarBlocs() {
    const id = 'hist2-map-coldwar-blocs';
    const fx = 14, fy = 38, fw = 532, fh = 236;
    const proj = makeProjector(-115, 152, -32, 68, fx, fy, fw, fh);

    // NATO 圏（北米＋西欧）
    const natoNA = [[-115, 65], [-60, 62], [-66, 44], [-80, 26], [-98, 28], [-115, 34]];
    const natoEU = [[-9, 37], [-4, 52], [8, 56], [13, 54], [13, 45], [5, 42]];
    // ワルシャワ・社会主義圏（東欧＋ソ連＋中国）
    const eastBloc = [[14, 54], [24, 60], [65, 66], [138, 65], [134, 44], [120, 42], [88, 46], [52, 42], [30, 44], [18, 45]];
    const chinaZone = [[80, 44], [124, 44], [122, 23], [104, 21], [80, 31]];
    // 非同盟・アジアアフリカ独立圏
    const nonAlignedIndia = [[68, 32], [90, 27], [79, 8], [71, 22]];
    const nonAlignedIndo = [[96, 5], [116, -8], [118, -3], [102, 4]];
    const nonAlignedEgypt = [[25, 31], [35, 30], [36, 22], [25, 22]];

    // 鉄のカーテン（実線）
    const ironCurtain = [[11.0, 56.0], [11.5, 49.0], [13.8, 45.0]];

    const body =
      headerBar('冷戦期の二大勢力圏とアジア・アフリカの独立', '1949〜1989年', C.curve) +
      mapFrame(fx, fy, fw, fh) +
      '<g clip-path="url(#clip-' + id + ')">' +
        graticule(proj, [-60, 0, 60, 120], [-20, 10, 40]) +
        landGroup(WORLD_POLYS, proj) +
        territoryPoly(natoNA, proj, C.curve, 0.25) +
        territoryPoly(natoEU, proj, C.curve, 0.28) +
        territoryPoly(eastBloc, proj, C.bad, 0.23) +
        territoryPoly(chinaZone, proj, C.warn, 0.22) +
        territoryPoly(nonAlignedIndia, proj, C.ok, 0.28) +
        territoryPoly(nonAlignedIndo, proj, C.ok, 0.28) +
        territoryPoly(nonAlignedEgypt, proj, C.ok, 0.28) +
        routeLine(ironCurtain, proj, C.text, { width: 2.8 }) +
        // 危機・会議ポイント
        cityDot(-82.4, 23.1, proj, C.bad, 3.8) +
        cityDot(127.0, 37.6, proj, C.bad, 3.6) +
        cityDot(106.7, 16.0, proj, C.warn, 3.5) +
        cityDot(107.6, -6.9, proj, C.ok, 3.8) +
      '</g>' +
      labelPill(74, 88, 'NATO圏', { border: C.curve, fill: C.curve }) +
      labelPill(368, 84, 'ワルシャワ条約・ソ連圏', { border: C.bad, fill: C.bad }) +
      haloText(96, 162, 'キューバ', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(228, 76, '鉄のカーテン', { fill: C.text, size: 12, weight: 700 }) +
      haloText(302, 148, 'スエズ危機', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(390, 162, 'インド', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(462, 198, 'バンドン', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(496, 134, '朝鮮', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(492, 164, 'ベトナム', { fill: C.warn, size: 12, weight: 700 }) +
      legendRow([
        { type: 'poly', color: C.curve, label: '西側・NATO（1949年）' },
        { type: 'poly', color: C.bad, label: '東側・ワルシャワ条約機構（1955年）' }
      ], 297, 26) +
      legendRow([
        { type: 'poly', color: C.warn, label: '中華人民共和国（1949年）' },
        { type: 'poly', color: C.ok, label: '非同盟・AA会議（1955年）' },
        { type: 'line', color: C.text, label: '鉄のカーテン' }
      ], 319, 26);

    return wrapSvg(
      id,
      '冷戦期のNATO圏・ワルシャワ条約機構圏・中国・非同盟諸国と戦後アジア独立の勢力図',
      body,
      { clips: [{ id: 'clip-' + id, x: fx, y: fy, w: fw, h: fh }] }
    );
  }

  // =========================================================================
  // 7. 歴史上の大帝国 国土面積（最大版図）比較バーチャート（単位：万km²）
  // =========================================================================
  function svgEurasiaComparison() {
    const id = 'hist2-map-eurasia-comparison';
    const data = [
      { name: '大英帝国', area: 3550, era: '1920年', color: C.curve },
      { name: 'モンゴル帝国', area: 2400, era: '13世紀末', color: C.accent },
      { name: 'ロシア帝国', area: 2280, era: '1895年', color: C.curve },
      { name: '清朝', area: 1470, era: '1790年', color: C.warn },
      { name: 'ウマイヤ朝', area: 1110, era: '720年', color: C.ok },
      { name: '後漢（漢）', area: 650, era: '100年', color: C.bad },
      { name: 'アケメネス朝', area: 550, era: '前500年', color: C.bad },
      { name: 'ローマ帝国', area: 500, era: '117年', color: C.bad },
      { name: 'オスマン帝国', area: 470, era: '17世紀', color: C.warn }
    ];

    const labelX = 114;
    const barX = 122;
    const maxBarW = 308;
    const maxVal = 3600;
    const topY = 44;
    const rowH = 22.2;

    let body =
      headerBar('歴史上の大帝国 最大版図の広さ比較', '単位：万km²', C.accent) +
      '<rect x="14" y="38" width="532" height="236" rx="8" fill="' + C.grid + '" fill-opacity="0.14" stroke="' + C.pillBorder + '" stroke-width="1.2"/>';

    // 目盛り縦線（0, 1000, 2000, 3000 万km²）
    const ticks = [0, 1000, 2000, 3000];
    for (let t = 0; t < ticks.length; t++) {
      const tx = barX + (ticks[t] / maxVal) * maxBarW;
      body +=
        '<line x1="' + tx.toFixed(1) + '" y1="44" x2="' + tx.toFixed(1) + '" y2="250" ' +
        'stroke="' + C.grid + '" stroke-opacity="0.8" stroke-width="0.9" stroke-dasharray="2 3"/>' +
        haloText(tx, 267, ticks[t] === 0 ? '0' : (ticks[t] / 1000) + '千万', { fill: C.sub, size: 12, weight: 600, strokeWidth: 3 });
    }

    for (let i = 0; i < data.length; i++) {
      const d = data[i];
      const cy = topY + i * rowH + 10;
      const bw = Math.max(8, (d.area / maxVal) * maxBarW);
      body +=
        haloText(labelX, cy + 4, d.name, { anchor: 'end', fill: C.text, size: 12, weight: 700, strokeWidth: 2 }) +
        '<rect x="' + barX + '" y="' + (cy - 7) + '" width="' + bw.toFixed(1) + '" height="14" rx="4" ' +
        'fill="' + d.color + '" fill-opacity="0.72"/>' +
        haloText(barX + bw + 8, cy + 4, d.area.toLocaleString('en-US') + '万 (' + d.era + ')', {
          anchor: 'start',
          fill: C.text,
          size: 12,
          weight: 700,
          strokeWidth: 3
        });
    }

    // 凡例（時代別）
    body +=
      legendRow([
        { type: 'poly', color: C.bad, label: '古代帝国' },
        { type: 'poly', color: C.ok, label: '中世イスラーム' },
        { type: 'poly', color: C.accent, label: 'モンゴル' },
        { type: 'poly', color: C.warn, label: '近世帝国' },
        { type: 'poly', color: C.curve, label: '近代帝国' }
      ], 297, 24) +
      haloText(280, 320, '参考：現代日本の国土面積 約38万km²（推計：Rein Taagepera 等による直轄圏中心の概算）', {
        fill: C.sub,
        size: 12,
        weight: 600,
        strokeWidth: 2
      });

    return wrapSvg(
      id,
      '歴史上の9大帝国（大英・モンゴル・ロシア・清・ウマイヤ・後漢・アケメネス・ローマ・オスマン）の最大版図面積比較グラフ',
      body
    );
  }

  // =========================================================================
  // 8. 近現代の東アジア勢力圏と主要戦争・条約・鉄道マップ
  // =========================================================================
  function svgEastAsiaModern() {
    const id = 'hist2-map-east-asia-modern';
    const fx = 14, fy = 38, fw = 532, fh = 236;
    const proj = makeProjector(100, 147, 18, 52, fx, fy, fw, fh);

    // 勢力圏
    const manchuria = [[116, 51], [134, 49], [130, 41], [122, 39], [116, 42]];
    const koreaZone = [[124.2, 40.2], [130.0, 42.3], [129.4, 35.0], [126.1, 34.8]];
    const taiwanZone = [[119.8, 21.8], [122.4, 25.4], [122.4, 21.8]];

    // 南満洲鉄道・東清鉄道（実線）
    const eastRail = [[116.5, 49.5], [126.6, 45.8], [131.9, 43.1]];
    const smr = [[126.6, 45.8], [123.4, 41.8], [121.6, 38.9]];
    // 対日・対清海路・開戦進路（破線）
    const shimonosekiSea = [[130.9, 33.9], [122.0, 38.0]];
    const nanjingSea = [[114.2, 22.3], [121.5, 31.2], [118.8, 32.1]];

    const body =
      headerBar('近現代の東アジア：戦争・条約・鉄道網', '1842〜1931年', C.warn) +
      mapFrame(fx, fy, fw, fh) +
      '<g clip-path="url(#clip-' + id + ')">' +
        graticule(proj, [110, 120, 130, 140], [25, 35, 45]) +
        landGroup(EAST_ASIA_POLYS, proj) +
        territoryPoly(manchuria, proj, C.warn, 0.20) +
        territoryPoly(koreaZone, proj, C.bad, 0.22) +
        territoryPoly(taiwanZone, proj, C.bad, 0.26) +
        routeLine(eastRail, proj, C.accent, { width: 2.3 }) +
        routeLine(smr, proj, C.bad, { width: 2.6, arrow: id + '-bad' }) +
        routeLine(shimonosekiSea, proj, C.curve, { sea: true, width: 2.0, arrow: id + '-curve' }) +
        routeLine(nanjingSea, proj, C.ok, { sea: true, width: 2.1, arrow: id + '-ok' }) +
        // 主要拠点ドット
        cityDot(116.4, 39.9, proj, C.text, 3.4) +
        cityDot(118.8, 32.1, proj, C.ok, 3.4) +
        cityDot(114.2, 22.3, proj, C.ok, 3.5) +
        cityDot(121.6, 38.9, proj, C.bad, 3.6) +
        cityDot(123.4, 41.8, proj, C.bad, 3.4) +
        cityDot(130.9, 33.9, proj, C.curve, 3.5) +
        cityDot(139.7, 35.7, proj, C.curve, 3.6) +
      '</g>' +
      haloText(142, 120, '北京（辛丑条約）', { fill: C.text, size: 12, weight: 700 }) +
      haloText(286, 86, '満州・東清鉄道', { fill: C.accent, size: 12, weight: 700 }) +
      haloText(314, 128, '奉天', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(238, 150, '旅順・大連', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(334, 160, '韓国併合', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(186, 184, '南京条約', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(168, 260, '香港割譲', { fill: C.ok, size: 12, weight: 700 }) +
      haloText(286, 232, '台湾割譲', { fill: C.bad, size: 12, weight: 700 }) +
      haloText(392, 186, '下関', { fill: C.curve, size: 12, weight: 700 }) +
      haloText(482, 166, '東京', { fill: C.curve, size: 12, weight: 700 }) +
      legendRow([
        { type: 'poly', color: C.bad, label: '日本の領有・支配拡大' },
        { type: 'poly', color: C.warn, label: '満州・権益争奪域' },
        { type: 'line', color: C.bad, label: '南満洲鉄道（陸路）' }
      ], 297, 26) +
      legendRow([
        { type: 'line', color: C.accent, label: '東清鉄道' },
        { type: 'dash', color: C.ok, label: 'アヘン戦争進路（海路）' },
        { type: 'dash', color: C.curve, label: '日清・日露海路' }
      ], 319, 26);

    return wrapSvg(
      id,
      'アヘン戦争・日清戦争・日露戦争・韓国併合・南満洲鉄道・満州事変をめぐる近現代東アジアの勢力図',
      body,
      { clips: [{ id: 'clip-' + id, x: fx, y: fy, w: fw, h: fh }] }
    );
  }

  const DIAGRAMS = {
    'hist2-map-ancient-silkroad': {
      title: '古代三大帝国の勢力図と王の道・シルクロード',
      caption: 'ローマ帝国・アケメネス朝・漢帝国の版図比較と、王の道（駅伝制）・オアシスの道・季節風の海の道。',
      render: svgAncientSilkroad
    },
    'hist2-map-islam-mongol': {
      title: 'イスラーム帝国・モンゴル帝国の版図と交易路',
      caption: '最大約2,400万km²のモンゴル帝国と約1,110万km²のウマイヤ朝の広がり、草原の道とムスリム商圏の海の道。',
      render: svgIslamMongol
    },
    'hist2-map-age-of-sail': {
      title: '大航海時代の海路・三角貿易・銀の地球循環',
      caption: 'ポルトガルとスペインの航路、大西洋三角貿易、ポトシ銀の大西洋還流とマニラ・ガレオン貿易。',
      render: svgAgeOfSail
    },
    'hist2-map-imperialism-routes': {
      title: '帝国主義の勢力分割と運河・シベリア鉄道',
      caption: '19世紀後半の英・仏・露の勢力圏分割と、スエズ運河・パナマ運河・シベリア鉄道による世界の一体化。',
      render: svgImperialismRoutes
    },
    'hist2-map-world-wars': {
      title: '二つの世界大戦：主要戦線と勢力圏の変遷',
      caption: '欧州戦線（西部・東部戦線、ノルマンディー上陸）とアジア・太平洋戦線（ミッドウェー・沖縄）の2面比較。',
      render: svgWorldWars
    },
    'hist2-map-coldwar-blocs': {
      title: '冷戦期の二大勢力圏とアジア・アフリカの独立',
      caption: 'NATO・ワルシャワ条約機構の二極対立と、中国・非同盟諸国（バンドン会議）および紛争焦点の配置。',
      render: svgColdwarBlocs
    },
    'hist2-map-eurasia-comparison': {
      title: '歴史上の大帝国 最大版図の広さ比較',
      caption: '古代〜近代の9大帝国の最大版図面積（万km²）を同一スケールで比較。現代日本（約38万km²）の約12〜93倍。',
      render: svgEurasiaComparison
    },
    'hist2-map-east-asia-modern': {
      title: '近現代の東アジア：戦争・条約・鉄道網',
      caption: '南京条約・下関条約・韓国併合・南満洲鉄道・東清鉄道を結ぶ19〜20世紀前半の東アジア勢力図。',
      render: svgEastAsiaModern
    }
  };

  const MAP_IDS = Object.keys(DIAGRAMS);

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
    return MAP_IDS.slice();
  }

  return {
    DIAGRAMS,
    MAP_IDS,
    hasDiagram,
    getDiagramMeta,
    getDiagramSvg,
    listDiagramIds
  };
});
