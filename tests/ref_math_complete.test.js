#!/usr/bin/env node
/**
 * Math Complete Reference Tab & 12 High-Contrast SVG Diagrams Test
 * - modules/ref_diagrams_math_complete.js (UMD + RefDiagrams.register 1引数/2引数連携)
 * - generators/ref_math_complete.py (--check / 非重複 / 数Ⅲ完全排除 / 12問リンク検証)
 * - 全 12 図解の SVG 整形式 / font-size >= 12 / viewBox 余白 / ピル収まり / 非重複 / --diag-* / 禁止文字ゼロ
 * - modules/reference.js 詳細表示への図解・証明・[[vec:...]] 統合描画検証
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

const EXPECTED_DIAGRAM_IDS = [
  'math-comp-diag-geom-tricks',
  'math-comp-diag-polyhedron-space',
  'math-comp-diag-exp-log-graphs',
  'math-comp-diag-boxplot-outlier',
  'math-comp-diag-regression',
  'math-comp-diag-venn-logic',
  'math-comp-diag-two-circles',
  'math-comp-diag-trig-graphs',
  'math-comp-diag-exp-log-ineq',
  'math-comp-diag-hypothesis-test',
  'math-comp-diag-space-sphere',
  'math-comp-diag-polar-curves'
];

const EMOJI_AND_DECOR_RE = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE00-\uFE0F\u2B50\u2713\u2715\u2605\u2606]/u;
const FORBIDDEN_MATH3_RE = /数学\s*Ⅲ|数\s*Ⅲ|math-exp-iii-|ref_supp_math3/;

function decodeXml(s) {
  return String(s || '')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, '&');
}

function estWidth(txt, fsPx) {
  let w = 0;
  for (const ch of String(txt || '')) {
    if (ch === ' ') w += fsPx * 0.28;
    else if (".,:|·()[]{}'′".includes(ch)) w += fsPx * 0.36;
    else if ('=+-−×/<>≦≧≠∝⇔⇒⊥∩∪⊂¬'.includes(ch)) w += fsPx * 0.64;
    else if ('²³⁴⁰¹⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉ᵢₙₘₖ'.includes(ch)) w += fsPx * 0.44;
    else if ('αβγθφμπσΔ√∞‾̄'.includes(ch)) w += fsPx * 0.60;
    else if (ch.charCodeAt(0) >= 0x2E80) w += fsPx * 1.00;
    else if (ch >= 'A' && ch <= 'Z') w += fsPx * 0.66;
    else w += fsPx * 0.56;
  }
  return w;
}

function loadRefVmContext(useTwoArgRegister) {
  const elements = new Map();
  function makeEl(id = '') {
    const cls = new Set();
    const el = {
      id,
      value: '',
      hidden: false,
      innerHTML: '',
      textContent: '',
      classList: {
        toggle: (k, f) => (f ? cls.add(k) : cls.delete(k)),
        contains: (k) => cls.has(k)
      },
      addEventListener() {},
      scrollIntoView() {},
      focus() {}
    };
    if (id) elements.set(id, el);
    return el;
  }

  [
    'ref-category-tabs', 'ref-search-input', 'ref-search-clear',
    'ref-result-count', 'ref-workspace', 'ref-card-list', 'ref-detail-pane'
  ].forEach(id => makeEl(id));

  const sandbox = {
    console,
    Math,
    JSON,
    Array,
    Object,
    String,
    Number,
    Boolean,
    Set,
    Map,
    RegExp,
    Error,
    document: { getElementById: (id) => elements.get(id) || null }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);

  for (const rel of ['modules/symbols.js', 'modules/ref_diagrams.js', 'modules/ref_math_proofs.js', 'modules/reference.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  // RefDiagrams.register が 2引数版の場合も模擬検証
  if (useTwoArgRegister) {
    const origReg = ctx.RefDiagrams.register;
    ctx.RefDiagrams.register = function (id, spec) {
      const m = {};
      m[id] = spec;
      return origReg(m);
    };
  }

  const mcCode = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_math_complete.js'), 'utf8');
  vm.runInContext(mcCode, ctx, { filename: 'modules/ref_diagrams_math_complete.js' });

  return { ctx, elements };
}

test('UMD エクスポートと 1引数 / 2引数両方の RefDiagrams.register 登録が機能すること', () => {
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_math_complete.js'));
  assert.strictEqual(typeof mod.hasDiagram, 'function');
  assert.strictEqual(typeof mod.getDiagramMeta, 'function');
  assert.strictEqual(typeof mod.getDiagramSvg, 'function');
  assert.strictEqual(typeof mod.listDiagramIds, 'function');
  assert.deepStrictEqual(mod.listDiagramIds().slice().sort(), EXPECTED_DIAGRAM_IDS.slice().sort());
  assert.strictEqual(mod.hasDiagram('not-found'), false);
  assert.strictEqual(mod.getDiagramSvg('not-found'), '');
  assert.strictEqual(mod.getDiagramMeta('not-found'), null);

  for (const useTwoArg of [false, true]) {
    const { ctx } = loadRefVmContext(useTwoArg);
    assert(ctx.RefDiagramsMathComplete, `useTwoArg=${useTwoArg}: window.RefDiagramsMathComplete 公開`);
    for (const id of EXPECTED_DIAGRAM_IDS) {
      assert.strictEqual(ctx.RefDiagrams.hasDiagram(id), true, `useTwoArg=${useTwoArg}: ${id} 登録済`);
      const svg = ctx.RefDiagrams.getDiagramSvg(id);
      assert(svg.startsWith('<svg ') && svg.endsWith('</svg>'), `${id} が有効な SVG 文字列`);
    }
  }
});

test('generators/ref_math_complete.py --check が PASS し、数Ⅲ除外・非重複・問題リンクを満たすこと', () => {
  const out = execFileSync('python', ['generators/ref_math_complete.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(out.includes('[PASS]'), `--check 出力に [PASS] を含む: ${out}`);
  assert(out.includes('7 new items'), `新規 7 項目を確認: ${out}`);
  assert(out.includes('12 total diagrams'), `全 12 図解を確認: ${out}`);

  const pyDump = execFileSync('python', ['-c', [
    'import json, sys',
    'sys.path.insert(0, ".")',
    'from generators.ref_math_complete import get_math_complete_specs, get_math_complete_enrichments, MATH_COMPLETE_DIAGRAM_IDS',
    'print(json.dumps({"specs": get_math_complete_specs(), "enr": get_math_complete_enrichments(), "dids": sorted(MATH_COMPLETE_DIAGRAM_IDS)}, ensure_ascii=False, default=lambda x: sorted(x) if isinstance(x, set) else str(x)))'
  ].join('\n')], { cwd: REPO_ROOT, encoding: 'utf8', maxBuffer: 10 * 1024 * 1024 });
  const dump = JSON.parse(pyDump);
  assert.strictEqual(dump.specs.length, 7);
  assert.deepStrictEqual(dump.dids.sort(), EXPECTED_DIAGRAM_IDS.slice().sort());

  // 既存 references.json で diagramId あり項目を上書きしないことを再検証
  const refJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
  const byId = new Map(refJson.items.map(it => [it.id, it]));
  for (const [tid, enr] of Object.entries(dump.enr)) {
    const base = byId.get(tid);
    assert(base, `enrichment target ${tid} が存在`);
    if (enr.diagramId) {
      assert(!base.diagramId || base.diagramId === enr.diagramId, `${tid} の既存 diagramId (${base.diagramId}) を上書きしないこと`);
    }
  }

  // 数Ⅲゼロ検査
  const rawDump = JSON.stringify(dump);
  assert.strictEqual(FORBIDDEN_MATH3_RE.test(rawDump), false, '数学Ⅲに関する記述・IDが混入していないこと');
  assert.strictEqual(EMOJI_AND_DECOR_RE.test(rawDump), false, '絵文字・装飾記号が混入していないこと');
});

test('全 12 図解の SVG 品質（font-size >= 12 / viewBox 収まり / ピル幅余裕 / --diag-* / 禁止文字ゼロ）', () => {
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_math_complete.js'));
  const rawJs = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_math_complete.js'), 'utf8');
  assert.strictEqual(/\u20d7|\u22c5|[\u20d0-\u20d6\u20d8-\u20ff]/.test(rawJs), false, '結合矢印・ドット演算子ゼロ');
  assert.strictEqual(EMOJI_AND_DECOR_RE.test(rawJs), false, '絵文字・装飾記号ゼロ');
  assert.strictEqual(FORBIDDEN_MATH3_RE.test(rawJs), false, '数学Ⅲ記述ゼロ');
  // 固定カラー HEX がゼロであること
  assert.strictEqual(/#[0-9a-fA-F]{3,8}\b/.test(rawJs), false, 'SVG モジュール内に固定 HEX 色を残さないこと');

  for (const id of EXPECTED_DIAGRAM_IDS) {
    const meta = mod.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg, `${id}: meta が完全`);
    const svg = meta.svg;
    const vbMatch = svg.match(/viewBox="([0-9.\s-]+)"/);
    assert(vbMatch, `${id}: viewBox が存在する`);
    const [, , vw, vh] = vbMatch[1].trim().split(/\s+/).map(Number);

    assert(svg.includes('class="svg-halo"') || svg.includes('svg-halo'), `${id}: .svg-halo を使用`);
    assert(svg.includes('class="svg-label-pill"'), `${id}: .svg-label-pill を使用`);
    assert(svg.includes('var(--diag-'), `${id}: --diag-* CSS 変数を使用`);
    assert.strictEqual(/role="img"/.test(svg) && /aria-label="/.test(svg), true, `${id}: アクセシビリティ属性`);

    // 全 <text> の font-size >= 12 と viewBox 境界収まり検査
    const textRe = /<text\b([^>]*)>([\s\S]*?)<\/text>/g;
    let m;
    const boxes = [];
    while ((m = textRe.exec(svg)) !== null) {
      const attrs = m[1];
      const txt = decodeXml(m[2]);
      const fsMatch = attrs.match(/font-size="([0-9.]+)"/);
      assert(fsMatch, `${id}: font-size 属性あり (${txt})`);
      const fsPx = Number(fsMatch[1]);
      assert(fsPx >= 12, `${id}: font-size=${fsPx} < 12 (${txt})`);

      const xm = attrs.match(/\bx="([0-9.-]+)"/);
      const ym = attrs.match(/\by="([0-9.-]+)"/);
      assert(xm && ym, `${id}: x/y 属性あり (${txt})`);
      const x = Number(xm[1]);
      const y = Number(ym[1]);
      const anchorM = attrs.match(/text-anchor="([a-z]+)"/);
      const anchor = anchorM ? anchorM[1] : 'start';
      const w = estWidth(txt, fsPx);
      const x1 = anchor === 'middle' ? x - w / 2 : (anchor === 'end' ? x - w : x);
      const x2 = x1 + w;
      const y1 = y - fsPx * 0.85;
      const y2 = y + fsPx * 0.25;
      assert(x1 >= 6 && x2 <= vw - 6 && y1 >= 6 && y2 <= vh - 4,
        `${id}: テキスト境界逸脱 "${txt}" box=[${x1.toFixed(1)},${y1.toFixed(1)},${x2.toFixed(1)},${y2.toFixed(1)}] vb=${vw}x${vh}`);
      boxes.push({ txt, x1, y1, x2, y2 });
    }

    // 簡易 AABB 重なり検査（テキスト同士が顕著に重なっていないこと）
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i], b = boxes[j];
        const ox = Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1);
        const oy = Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1);
        assert(!(ox > 2 && oy > 2),
          `${id}: テキスト重なり検出 "${a.txt}" vs "${b.txt}" overlap=${ox.toFixed(1)}x${oy.toFixed(1)}`);
      }
    }

    // ピルの rect 幅 >= 推定文字幅 検査（stroke-width を誤マッチしないよう直前空白必須）
    const pillGroupRe = /<g class="svg-label-pill"><rect class="svg-label-pill-rect"[^>]*\swidth="([0-9.]+)"[^>]*\/><text[^>]*font-size="([0-9.]+)"[^>]*>([\s\S]*?)<\/text><\/g>/g;
    let pm;
    while ((pm = pillGroupRe.exec(svg)) !== null) {
      const pw = Number(pm[1]);
      const pfs = Number(pm[2]);
      const ptxt = decodeXml(pm[3]);
      const ew = estWidth(ptxt, pfs);
      assert(pw >= ew + 2, `${id}: ピル幅不足 "${ptxt}" width=${pw} est=${ew.toFixed(1)}`);
    }
  }
});

test('modules/reference.js 詳細表示に新規図解・証明・[[vec:...]] が安全に統合描画されること', () => {
  const { ctx, elements } = loadRefVmContext(false);
  const pyOut = execFileSync('python', ['-c', [
    'import json, sys',
    'sys.path.insert(0, ".")',
    'from generators.ref_math_complete import get_math_complete_specs',
    's = [x for x in get_math_complete_specs() if x["id"] == "math-comp-space-vectors"][0]',
    's = {k: v for k, v in s.items() if k != "match"}',
    's["questionIds"] = ["mathC-022", "mathC-023", "mathC-024", "mathC-025", "mathC-026"]',
    'print(json.dumps(s, ensure_ascii=False))'
  ].join('\n')], { cwd: REPO_ROOT, encoding: 'utf8' });
  const sampleItem = JSON.parse(pyOut);

  ctx.Reference.setData({
    version: 1,
    categories: [{ id: 'math', label: '数学', icon: '∑', color: 'var(--math)' }],
    items: [sampleItem]
  });
  ctx.Reference.selectItem(sampleItem.id);
  const detailHtml = elements.get('ref-detail-pane').innerHTML;
  assert(detailHtml.includes('class="ref-diagram-svg"'), '図解 SVG が詳細ペインに描画される');
  assert(detailHtml.includes('math-comp-diag-space-sphere') || detailHtml.includes('球面と平面の切り口円'), '該当図解タイトル/ラベルを描画');
  assert(detailHtml.includes('ref-proof-item'), '証明 <details> が描画される');
  assert(detailHtml.includes('class="math-vec"'), '[[vec:...]] が HTML ベクトル記法に変換される');
  assert(!detailHtml.includes('[[vec:'), '未変換の [[vec:...]] が残らない');
});

for (const t of tests) {
  try {
    t.fn();
    passed++;
    console.log(`  PASS: ${t.name}`);
  } catch (err) {
    failed++;
    console.error(`  FAIL: ${t.name}\n    ${err.stack || err.message}`);
  }
}

console.log(`\nResults: ${passed} passed, ${failed} failed (total ${tests.length})`);
process.exit(failed > 0 ? 1 : 0);
