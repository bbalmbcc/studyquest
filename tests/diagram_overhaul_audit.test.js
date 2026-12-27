#!/usr/bin/env node
/**
 * Diagram Overhaul Automated Visual & Geometric Audit Test (全 65 図解)
 * - 全 65 図解（数学 27 + 英語 1 + 国語 1 + 化学 2 + 生物 7 + 情報 7 + 公共 6 + 歴史総合 7 + 世界史探究 7）の XML 妥当性・登録網羅性
 * - 全 <text> 要素の最小フォントサイズ >= 12px 検証
 * - viewBox 境界収まり・<text> 相互非重複・ピル/カード枠内収まり・点との近接分離検証
 * - math-trig-triangle の外接円 (O, R)・内接円 (I, r)・接点 (D, E, F) の厳密幾何検証
 * - style.css SWARM: worker-diagram-overhaul の Light/Dark --diag-* WCAG AA コントラスト検証
 * - 禁止文字・絵文字ゼロ & 共有ヘルパー API 互換検証
 */
'use strict';

const assert = require('assert');
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');

let passed = 0;
let failed = 0;
const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
}

function loadAllDiagrams() {
  const sandbox = {
    console,
    Math,
    Array,
    Object,
    String,
    Number,
    Boolean,
    RegExp
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);
  for (const rel of [
    'modules/ref_diagrams.js',
    'modules/ref_diagrams_social.js',
    'modules/ref_diagrams_bio_info.js',
    'modules/ref_diagrams_extra.js',
    'modules/ref_diagrams_history_maps.js',
    'modules/ref_diagrams_cbi_extra.js',
    'modules/ref_diagrams_math_complete.js'
  ]) {
    vm.runInContext(fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8'), ctx, { filename: rel });
  }
  return ctx.RefDiagrams;
}

function estWidth(txt, fsPx) {
  let w = 0;
  for (const ch of String(txt || '')) {
    if (ch === ' ') w += fsPx * 0.28;
    else if (".,:|·()[]{}'".includes(ch)) w += fsPx * 0.36;
    else if ('=+-×/<>≦≧≠∝⇔⇒−'.includes(ch)) w += fsPx * 0.62;
    else if ('²³⁴⁰¹⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉'.includes(ch)) w += fsPx * 0.44;
    else if ('αβγθφμπσΔ√∞½⊕≈'.includes(ch)) w += fsPx * 0.66;
    else if (ch.charCodeAt(0) >= 0x2E80) w += fsPx * 1.02;
    else if (ch >= 'A' && ch <= 'Z') w += fsPx * 0.68;
    else if (ch >= '0' && ch <= '9') w += fsPx * 0.60;
    else w += fsPx * 0.56;
  }
  return w;
}

function decodeXml(s) {
  return String(s || '')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, '&');
}

function hexToRgb(hex) {
  const m = String(hex || '').trim().match(/^#([0-9a-f]{6})$/i);
  assert(m, `Invalid hex color: ${hex}`);
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function relLuminance(hex) {
  const rgb = hexToRgb(hex).map(v => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
}

function contrastRatio(hex1, hex2) {
  const l1 = relLuminance(hex1);
  const l2 = relLuminance(hex2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

function distPtToSeg(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len2 = dx * dx + dy * dy;
  if (len2 === 0) return Math.hypot(px - x1, py - y1);
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / len2));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function rectContainsPt(r, px, py, pad = 0) {
  return px >= r.x1 - pad && px <= r.x2 + pad && py >= r.y1 - pad && py <= r.y2 + pad;
}

const FORBIDDEN_RE = /[\u20d0-\u20ff\u22c5\u2600-\u26ff\u2700-\u27bf\ufe0f✓✕★☆]|[\u{1F300}-\u{1FAFF}]/u;

const DIAG_VARS = [
  '--diag-axis',
  '--diag-grid',
  '--diag-curve',
  '--diag-accent',
  '--diag-warn',
  '--diag-ok',
  '--diag-bad',
  '--diag-text',
  '--diag-text-sub',
  '--diag-halo',
  '--diag-pill-bg',
  '--diag-pill-border'
];

// ---------------------------------------------------------------------------
// 1. 全 65 図解の登録整合・XML 整形式・禁止文字ゼロ
// ---------------------------------------------------------------------------
test('全 65 図解が RefDiagrams に登録され、references.json と完全一致し XML 整形式・禁止文字ゼロであること', () => {
  const RD = loadAllDiagrams();
  const refJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
  const expectedIds = [...new Set(refJson.items.map(it => it.diagramId).filter(Boolean))].sort();
  const actualIds = RD.listDiagramIds().slice().sort();

  assert.strictEqual(actualIds.length, 65, `全65図解が登録されていること (got ${actualIds.length})`);
  assert.deepStrictEqual(actualIds, expectedIds, 'references.json の全 diagramId と完全一致すること');

  const svgDict = {};
  for (const id of actualIds) {
    const meta = RD.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg, `${id}: meta が完全であること`);
    assert.strictEqual(meta.svg.match(FORBIDDEN_RE), null, `${id}: SVG に禁止文字・絵文字を含まないこと`);
    assert.strictEqual(meta.title.match(FORBIDDEN_RE), null, `${id}: title に禁止文字を含まないこと`);
    assert.strictEqual(meta.caption.match(FORBIDDEN_RE), null, `${id}: caption に禁止文字を含まないこと`);
    assert(!meta.svg.includes('NaN') && !meta.svg.includes('undefined'), `${id}: NaN/undefined を含まないこと`);
    assert(meta.svg.includes('var(--diag-'), `${id}: --diag-* ロール変数を使用していること`);
    assert(
      meta.svg.includes('svg-halo') || meta.svg.includes('svg-label-pill'),
      `${id}: ハローまたはピル保護を使用していること`
    );
    svgDict[id] = meta.svg;
  }

  // Python ElementTree による厳密 XML パース
  const xmlCheck = [
    'import json, sys, xml.etree.ElementTree as ET',
    'svgs = json.loads(sys.stdin.read())',
    'for k, v in svgs.items():',
    '    root = ET.fromstring(v)',
    '    assert root.tag.endswith("svg"), k'
  ].join('\n');
  execFileSync('python', ['-c', xmlCheck], {
    cwd: REPO_ROOT,
    input: JSON.stringify(svgDict),
    encoding: 'utf8'
  });
});

// ---------------------------------------------------------------------------
// 2. 全 65 図解の最小フォントサイズ >= 12px & viewBox 余白検証
// ---------------------------------------------------------------------------
test('全 65 図解のすべての <text> が font-size >= 12px かつ viewBox 余白内に収まること', () => {
  const RD = loadAllDiagrams();
  const failures = [];

  for (const id of RD.listDiagramIds()) {
    const svg = RD.getDiagramSvg(id);
    const vb = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    assert(vb, `${id}: viewBox 形式が正しいこと`);
    const W = Number(vb[1]);
    const H = Number(vb[2]);
    if (W < 480 || H < 270) {
      failures.push(`${id}: viewBox ${W}x${H} が小さすぎます`);
    }

    for (const m of svg.matchAll(/<text\b([^>]*)>([\s\S]*?)<\/text>/g)) {
      const attrs = m[1];
      const raw = decodeXml(m[2]);
      const rotMatch = attrs.match(/transform="translate\(\s*([^,\s]+)[,\s]+([^)\s]+)\s*\)\s*rotate\(-90\)"/);
      const rawX = (attrs.match(/\bx="([^"]+)"/) || [])[1];
      const rawY = (attrs.match(/\by="([^"]+)"/) || [])[1];
      const x = rawX !== undefined ? Number(rawX) : (rotMatch ? Number(rotMatch[1]) : NaN);
      const y = rawY !== undefined ? Number(rawY) : (rotMatch ? Number(rotMatch[2]) : NaN);
      const fsMatch = attrs.match(/font-size="([^"]+)"/);
      const fsPx = fsMatch ? Number(fsMatch[1]) : 0;
      const anchor = (attrs.match(/text-anchor="([^"]+)"/) || [])[1] || 'start';

      if (!(fsPx >= 12)) {
        failures.push(`${id}: "${raw}" font-size=${fsPx} < 12`);
      }
      if (Number.isNaN(x) || Number.isNaN(y)) {
        failures.push(`${id}: "${raw}" x/y が数値ではありません`);
        continue;
      }

      const tw = estWidth(raw, fsPx);
      let x1, x2, y1, y2;
      if (rotMatch) {
        x1 = x - fsPx * 0.85;
        x2 = x + fsPx * 0.25;
        y1 = anchor === 'middle' ? y - tw / 2 : (anchor === 'end' ? y : y - tw);
        y2 = anchor === 'middle' ? y + tw / 2 : (anchor === 'end' ? y + tw : y);
      } else {
        x1 = x;
        x2 = x + tw;
        if (anchor === 'middle') { x1 = x - tw / 2; x2 = x + tw / 2; }
        else if (anchor === 'end') { x1 = x - tw; x2 = x; }
        y1 = y - fsPx * 0.85;
        y2 = y + fsPx * 0.25;
      }

      if (x1 < 2 || x2 > W - 2 || y1 < 2 || y2 > H - 2) {
        failures.push(`${id}: "${raw}" bbox [${x1.toFixed(1)}..${x2.toFixed(1)}, ${y1.toFixed(1)}..${y2.toFixed(1)}] が viewBox (${W}x${H}) 逸脱`);
      }
    }
  }

  assert.deepStrictEqual(failures, [], `フォントサイズ/境界違反:\n${failures.join('\n')}`);
});

// ---------------------------------------------------------------------------
// 3. 全 65 図解の <text> 相互非重複・カード/ピル収まり・点との非衝突検証
// ---------------------------------------------------------------------------
test('全 65 図解で <text> 同士の重なり・ピル/カード溢れ・中心点被りがないこと', () => {
  const RD = loadAllDiagrams();
  const failures = [];

  for (const id of RD.listDiagramIds()) {
    const svg = RD.getDiagramSvg(id);
    const texts = [...svg.matchAll(/<text\b([^>]*)>([\s\S]*?)<\/text>/g)].map(m => {
      const attrs = m[1];
      const raw = decodeXml(m[2]);
      const x = Number((attrs.match(/\bx="([^"]+)"/) || [])[1]);
      const y = Number((attrs.match(/\by="([^"]+)"/) || [])[1]);
      const fsPx = Number((attrs.match(/font-size="([^"]+)"/) || [])[1] || 12);
      const anchor = (attrs.match(/text-anchor="([^"]+)"/) || [])[1] || 'start';
      const tw = estWidth(raw, fsPx);
      let x1 = x;
      let x2 = x + tw;
      if (anchor === 'middle') { x1 = x - tw / 2; x2 = x + tw / 2; }
      else if (anchor === 'end') { x1 = x - tw; x2 = x; }
      return { raw, x1, x2, y1: y - fsPx * 0.82, y2: y + fsPx * 0.22, cx: (x1 + x2) / 2, cy: y - fsPx * 0.3, fsPx };
    });

    // テキスト相互重複
    for (let i = 0; i < texts.length; i++) {
      for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i];
        const b = texts[j];
        const ox = Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1);
        const oy = Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1);
        if (ox > 1.5 && oy > 1.5) {
          failures.push(`${id}: テキスト重複 "${a.raw}" vs "${b.raw}" (ox=${ox.toFixed(1)}, oy=${oy.toFixed(1)})`);
        }
      }
    }

    // すべての <rect>（背景カード・ピル）との収まり確認
    const rects = [...svg.matchAll(/<rect\b([^>]*)\/>/g)].map(m => {
      const a = m[1];
      return {
        cls: (a.match(/class="([^"]+)"/) || [])[1] || '',
        x: Number((a.match(/\bx="([^"]+)"/) || [])[1]),
        y: Number((a.match(/\by="([^"]+)"/) || [])[1]),
        w: Number((a.match(/\bwidth="([^"]+)"/) || [])[1]),
        h: Number((a.match(/\bheight="([^"]+)"/) || [])[1]),
        fo: Number((a.match(/fill-opacity="([^"]+)"/) || [])[1] || 1)
      };
    });

    // ピル（単独ラベルピル）の幅チェック
    for (const m of svg.matchAll(/<g class="svg-label-pill">\s*<rect\b([^>]*)\/>\s*<text\b([^>]*)>([\s\S]*?)<\/text>\s*<\/g>/g)) {
      const rw = Number((m[1].match(/\bwidth="([^"]+)"/) || [])[1]);
      const fsPx = Number((m[2].match(/font-size="([^"]+)"/) || [])[1] || 12);
      const raw = decodeXml(m[3]);
      const tw = estWidth(raw, fsPx);
      if (rw < tw + 3) {
        failures.push(`${id}: ピル "${raw}" 幅不足 (rect=${rw}, text=${tw.toFixed(1)})`);
      }
    }

    // カード枠（高さ>=48, 幅>=96）内テキストのはみ出し
    for (const c of rects.filter(r => r.fo === 1 && r.w >= 96 && r.h >= 48)) {
      for (const t of texts) {
        if (t.cx >= c.x && t.cx <= c.x + c.w && t.cy >= c.y && t.cy <= c.y + c.h) {
          if (t.x1 < c.x + 1 || t.x2 > c.x + c.w - 1) {
            failures.push(`${id}: カード [${c.x}..${c.x + c.w}] から "${t.raw}" [${t.x1.toFixed(1)}..${t.x2.toFixed(1)}] が逸脱`);
          }
        }
      }
    }

    // 小さい点マーカー（r <= 7）の上にテキストが被っていないこと
    const dots = [...svg.matchAll(/<circle\b([^>]*)\/>/g)].map(m => {
      const a = m[1];
      return {
        cx: Number((a.match(/\bcx="([^"]+)"/) || [])[1]),
        cy: Number((a.match(/\bcy="([^"]+)"/) || [])[1]),
        r: Number((a.match(/\br="([^"]+)"/) || [])[1])
      };
    }).filter(d => d.r > 0 && d.r <= 7);

    for (const d of dots) {
      for (const t of texts) {
        if (rectContainsPt(t, d.cx, d.cy, d.r * 0.5)) {
          failures.push(`${id}: テキスト "${t.raw}" が点 (${d.cx.toFixed(1)}, ${d.cy.toFixed(1)}) に重なっています`);
        }
      }
    }
  }

  assert.deepStrictEqual(failures, [], `レイアウト衝突検出:\n${failures.join('\n')}`);
});

// ---------------------------------------------------------------------------
// 4. math-trig-triangle の外接円・内接円・接点・O/R 非重複の厳密幾何検証
// ---------------------------------------------------------------------------
test('math-trig-triangle が厳密な外接円(O,R)・内接円(I,r)・3接点(D,E,F)を持ち O/R が非重複であること', () => {
  const RD = loadAllDiagrams();
  const svg = RD.getDiagramSvg('math-trig-triangle');

  const circumM = svg.match(/<circle class="svg-circumcircle"[^>]*cx="([^"]+)"[^>]*cy="([^"]+)"[^>]*r="([^"]+)"/);
  const inM = svg.match(/<circle class="svg-incircle"[^>]*cx="([^"]+)"[^>]*cy="([^"]+)"[^>]*r="([^"]+)"/);
  const polyM = svg.match(/<polygon points="([^"]+)"/);
  const radiusRM = svg.match(/<line class="svg-radius-R"[^>]*x1="([^"]+)"[^>]*y1="([^"]+)"[^>]*x2="([^"]+)"[^>]*y2="([^"]+)"/);
  const radiusrM = svg.match(/<line class="svg-radius-r"[^>]*x1="([^"]+)"[^>]*y1="([^"]+)"[^>]*x2="([^"]+)"[^>]*y2="([^"]+)"/);
  const tangentMs = [...svg.matchAll(/<circle class="svg-tangent-pt"[^>]*cx="([^"]+)"[^>]*cy="([^"]+)"/g)];

  assert(circumM, '外接円 (.svg-circumcircle) が存在すること');
  assert(inM, '内接円 (.svg-incircle) が存在すること');
  assert(polyM, '三角形 polygon が存在すること');
  assert(radiusRM, '外接円半径 R 線 (.svg-radius-R) が存在すること');
  assert(radiusrM, '内接円半径 r 線 (.svg-radius-r) が存在すること');
  assert.strictEqual(tangentMs.length, 3, '内接円の接点 3点 (.svg-tangent-pt) が存在すること');

  const O = { x: Number(circumM[1]), y: Number(circumM[2]), R: Number(circumM[3]) };
  const I = { x: Number(inM[1]), y: Number(inM[2]), r: Number(inM[3]) };
  const pts = polyM[1].trim().split(/\s+/).map(p => {
    const [x, y] = p.split(',').map(Number);
    return { x, y };
  });
  assert.strictEqual(pts.length, 3, '頂点が3つであること');

  // 外接円の厳密検証: |OA| = |OB| = |OC| = R
  for (let i = 0; i < 3; i++) {
    const d = Math.hypot(pts[i].x - O.x, pts[i].y - O.y);
    assert(Math.abs(d - O.R) < 0.6, `頂点 ${i} が外接円周上にあること (d=${d.toFixed(2)}, R=${O.R})`);
  }

  // 内接円の厳密検証: 3辺との距離 = r
  const sides = [[pts[0], pts[1]], [pts[1], pts[2]], [pts[2], pts[0]]];
  for (let i = 0; i < 3; i++) {
    const d = distPtToSeg(I.x, I.y, sides[i][0].x, sides[i][0].y, sides[i][1].x, sides[i][1].y);
    assert(Math.abs(d - I.r) < 0.6, `内接円が辺 ${i} に正確に接すること (d=${d.toFixed(2)}, r=${I.r})`);
  }

  // 接点 D, E, F が各辺上かつ距離 r であること
  for (const tm of tangentMs) {
    const tx = Number(tm[1]);
    const ty = Number(tm[2]);
    const distI = Math.hypot(tx - I.x, ty - I.y);
    assert(Math.abs(distI - I.r) < 0.6, `接点 (${tx},${ty}) が内接円周上にあること`);
    const minSideDist = Math.min(...sides.map(s => distPtToSeg(tx, ty, s[0].x, s[0].y, s[1].x, s[1].y)));
    assert(minSideDist < 0.6, `接点 (${tx},${ty}) が三角形の辺上にあること (err=${minSideDist.toFixed(2)})`);
  }

  // 外心 O と内心 I が視覚的に明確に離れていること
  const distOI = Math.hypot(O.x - I.x, O.y - I.y);
  assert(distOI >= 25, `外心 O と内心 I が十分分離していること (|OI|=${distOI.toFixed(1)}px)`);

  // ラベル O / R / I / r / D が存在し、O / R が中心点・破線に重ならないこと
  const rLine = {
    x1: Number(radiusRM[1]), y1: Number(radiusRM[2]),
    x2: Number(radiusRM[3]), y2: Number(radiusRM[4])
  };
  for (const requiredText of ['O (外心)', 'R', 'I', 'r', 'D', 'S = ½r(a + b + c)']) {
    assert(svg.includes(requiredText), `必須ラベル "${requiredText}" が含まれること`);
  }
  const pillMatches = [...svg.matchAll(/<g class="svg-label-pill"><rect\b([^>]*)\/><text\b[^>]*>([\s\S]*?)<\/text><\/g>/g)];
  for (const labelName of ['O (外心)', 'R']) {
    const pm = pillMatches.find(m => decodeXml(m[2]) === labelName);
    assert(pm, `"${labelName}" が背景ピル (.svg-label-pill) 内に描画されていること`);
    const rx = Number((pm[1].match(/\bx="([^"]+)"/) || [])[1]);
    const ry = Number((pm[1].match(/\by="([^"]+)"/) || [])[1]);
    const rw = Number((pm[1].match(/\bwidth="([^"]+)"/) || [])[1]);
    const rh = Number((pm[1].match(/\bheight="([^"]+)"/) || [])[1]);
    const rBox = { x1: rx, y1: ry, x2: rx + rw, y2: ry + rh };
    assert(!rectContainsPt(rBox, O.x, O.y, 4), `"${labelName}" ピルが外心 O ドットと重ならないこと`);
    assert(!rectContainsPt(rBox, I.x, I.y, 4), `"${labelName}" ピルが内心 I ドットと重ならないこと`);
    const dLine = distPtToSeg((rx + rx + rw) / 2, (ry + ry + rh) / 2, rLine.x1, rLine.y1, rLine.x2, rLine.y2);
    assert(dLine >= 12, `"${labelName}" ピルが半径 R 破線から離れていること (d=${dLine.toFixed(1)}px)`);
  }
});

// ---------------------------------------------------------------------------
// 5. style.css SWARM: worker-diagram-overhaul の Light/Dark WCAG AA 検証
// ---------------------------------------------------------------------------
test('style.css の worker-diagram-overhaul ブロックが Light/Dark 両テーマで WCAG AA (>=4.5:1) を満たすこと', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  const idx = css.indexOf('/* === SWARM: worker-diagram-overhaul === */');
  assert(idx > 0, 'style.css に /* === SWARM: worker-diagram-overhaul === */ ブロックがあること');

  const block = css.slice(idx);
  assert(block.includes('stroke-width: 4.5px'), '.svg-halo の stroke-width が 4.5px であること');
  assert(block.includes('paint-order: stroke fill'), 'paint-order: stroke fill が定義されていること');
  assert(block.includes('.svg-label-pill-rect'), '.svg-label-pill-rect が定義されていること');

  const lightMatch = block.match(/:root,\s*\[data-theme="light"\]\s*\{([^}]*)\}/);
  const darkMatch = block.match(/\[data-theme="dark"\]\s*\{([^}]*)\}/);
  assert(lightMatch && darkMatch, 'Light/Dark 両ブロックが存在すること');

  function parseVars(body) {
    const map = {};
    for (const m of body.matchAll(/(--diag-[a-z-]+)\s*:\s*([^;]+);/g)) {
      map[m[1]] = m[2].trim();
    }
    return map;
  }

  const themes = [
    ['light', parseVars(lightMatch[1])],
    ['dark', parseVars(darkMatch[1])]
  ];

  const fgRoles = ['--diag-axis', '--diag-curve', '--diag-accent', '--diag-warn', '--diag-ok', '--diag-bad', '--diag-text', '--diag-text-sub'];
  for (const [themeName, vars] of themes) {
    for (const v of DIAG_VARS) {
      assert(vars[v], `${themeName}: ${v} が定義されていること`);
    }
    for (const bgKey of ['--diag-halo', '--diag-pill-bg']) {
      const bg = vars[bgKey];
      for (const fgKey of fgRoles) {
        const cr = contrastRatio(vars[fgKey], bg);
        const minCr = fgKey === '--diag-text' ? 12.0 : 4.5;
        assert(cr >= minCr, `${themeName}: ${fgKey} (${vars[fgKey]}) vs ${bgKey} (${bg}) コントラスト ${cr.toFixed(2)} >= ${minCr}`);
      }
    }
    // 主要ロールの色相・カラーコード非重複
    const distinctKeys = ['--diag-curve', '--diag-accent', '--diag-warn', '--diag-ok', '--diag-bad', '--diag-text'];
    const vals = distinctKeys.map(k => vars[k].toUpperCase());
    assert.strictEqual(new Set(vals).size, distinctKeys.length, `${themeName}: 全主要ロールが互いに異なる色であること`);
  }

  // 波括弧バランス確認
  let depth = 0;
  for (const ch of css) {
    if (ch === '{') depth++;
    else if (ch === '}') depth--;
    assert(depth >= 0, 'style.css の閉じ括弧が過剰でないこと');
  }
  assert.strictEqual(depth, 0, 'style.css の波括弧 {} が均衡していること');
});

// ---------------------------------------------------------------------------
// 6. RefDiagrams 共有ヘルパー API 互換性検証
// ---------------------------------------------------------------------------
test('RefDiagrams.helpers の全共有 API と register() が互換性を保ち機能すること', () => {
  const RD = loadAllDiagrams();
  for (const key of ['C', 'escapeXml', 'estimateTextWidth', 'haloText', 'labelPill', 'leaderLabel', 'vecLabel', 'svgMathRow', 'arrowDefs', 'samplePath', 'wrapSvg']) {
    assert(RD.helpers && RD.helpers[key], `helpers.${key} が公開されていること`);
  }
  assert.strictEqual(typeof RD.register, 'function');

  // 12px 未満を指定してもヘルパー側で最小 12px にガードされること
  const ht = RD.helpers.haloText(100, 60, 'テスト', { size: 9 });
  assert(ht.includes('font-size="12"'), 'haloText が 12px 未満をガードすること');
  const lp = RD.helpers.labelPill(100, 60, 'テスト', { size: 8.5 });
  assert(lp.includes('font-size="12"'), 'labelPill が 12px 未満をガードすること');
  const ll = RD.helpers.leaderLabel(10, 10, 60, 40, '引き出し', { fill: RD.helpers.C.warn });
  assert(ll.includes('<line ') && ll.includes('class="svg-label-pill"'), 'leaderLabel が引き出し線+ピルを描画すること');
});

(async () => {
  for (const t of tests) {
    try {
      await t.fn();
      passed++;
      console.log(`[PASS] ${t.name}`);
    } catch (err) {
      failed++;
      console.error(`[FAIL] ${t.name}: ${err && err.stack ? err.stack : err}`);
    }
  }
  console.log(`\n=== Diagram Overhaul Audit Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
