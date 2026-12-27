#!/usr/bin/env node
/**
 * Civics / Bio / Info Expansion Test (`tests/ref_cbi_expand.test.js`)
 * - modules/ref_diagrams_cbi_extra.js (UMD + window.RefDiagrams.register 1/2引数両対応)
 * - 全 9 図解 SVG の font-size >= 12px / viewBox 境界 / --diag-* CSS 変数 / .svg-halo & .svg-label-pill / 禁止文字ゼロ
 * - generators/ref_cbi_expand.py --check (12項目・既存非重複・12問×12=144リンク・禁止記法ゼロ)
 * - Reference.setData / selectItem 統合描画検証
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
  'cbi-diag-fx-trade-flow',
  'cbi-diag-lorenz-gini',
  'cbi-diag-un-organs',
  'cbi-diag-cell-cycle-dna',
  'cbi-diag-oxygen-dissociation',
  'cbi-diag-biome-climate-map',
  'cbi-diag-crypto-signature',
  'cbi-diag-huffman-parity',
  'cbi-diag-monte-carlo'
];

const REQUIRED_DIAG_VARS = [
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

const EMOJI_AND_DECOR_RE = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF\u2B50\u2713\u2715\u2605\u2606\uFE0F]/u;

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
    document: {
      getElementById: (id) => elements.get(id) || null
    }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);

  for (const rel of ['modules/symbols.js', 'modules/ref_diagrams.js', 'modules/reference.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  const extraRegistry = {};
  const origHas = ctx.RefDiagrams.hasDiagram;
  const origMeta = ctx.RefDiagrams.getDiagramMeta;
  const origSvg = ctx.RefDiagrams.getDiagramSvg;
  const origList = ctx.RefDiagrams.listDiagramIds;

  ctx.RefDiagrams.register = useTwoArgRegister
    ? function (id, spec) { extraRegistry[id] = spec; }
    : function (entries) { Object.assign(extraRegistry, entries); };
  ctx.RefDiagrams.hasDiagram = (id) => Boolean(origHas(id) || Object.prototype.hasOwnProperty.call(extraRegistry, id));
  ctx.RefDiagrams.getDiagramMeta = (id) => {
    if (origHas(id)) return origMeta(id);
    if (!Object.prototype.hasOwnProperty.call(extraRegistry, id)) return null;
    const e = extraRegistry[id];
    return { id, title: e.title, caption: e.caption, svg: e.render() };
  };
  ctx.RefDiagrams.getDiagramSvg = (id) => (origHas(id) ? origSvg(id) : (extraRegistry[id] ? extraRegistry[id].render() : ''));
  ctx.RefDiagrams.listDiagramIds = () => origList().concat(Object.keys(extraRegistry));

  const code = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_cbi_extra.js'), 'utf8');
  vm.runInContext(code, ctx, { filename: 'modules/ref_diagrams_cbi_extra.js' });

  return { ctx, elements };
}

test('UMD エクスポートと 1引数・2引数 RefDiagrams.register 自動登録が機能すること', () => {
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_cbi_extra.js'));
  assert.strictEqual(typeof mod.hasDiagram, 'function');
  assert.strictEqual(typeof mod.getDiagramMeta, 'function');
  assert.strictEqual(typeof mod.getDiagramSvg, 'function');
  assert.strictEqual(typeof mod.listDiagramIds, 'function');
  assert.deepStrictEqual(mod.listDiagramIds().slice().sort(), EXPECTED_DIAGRAM_IDS.slice().sort());
  assert.strictEqual(mod.hasDiagram('unknown-cbi-diagram'), false);
  assert.strictEqual(mod.getDiagramSvg('unknown-cbi-diagram'), '');
  assert.strictEqual(mod.getDiagramMeta('unknown-cbi-diagram'), null);

  for (const useTwoArg of [false, true]) {
    const { ctx } = loadRefVmContext(useTwoArg);
    assert(ctx.RefDiagramsCbiExtra, `useTwoArg=${useTwoArg}: window.RefDiagramsCbiExtra が公開されること`);
    for (const id of EXPECTED_DIAGRAM_IDS) {
      assert(ctx.RefDiagrams.hasDiagram(id), `useTwoArg=${useTwoArg}: ${id} が登録されること`);
      const svg = ctx.RefDiagrams.getDiagramSvg(id);
      assert(svg.startsWith('<svg ') && svg.includes('</svg>'), `${id}: 有効な SVG が返ること`);
    }
  }
});

test('全9図解が大フォント(>=12px)・十分余白・--diag-*・.svg-halo/.svg-label-pill・禁止文字ゼロを満たすこと', () => {
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_cbi_extra.js'));
  const combined = [];

  for (const id of EXPECTED_DIAGRAM_IDS) {
    const meta = mod.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg, `${id}: meta が完全であること`);
    const svg = meta.svg;
    combined.push(svg);

    const vbMatch = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    assert(vbMatch, `${id}: viewBox="0 0 W H" を持つこと`);
    const vbW = Number(vbMatch[1]);
    const vbH = Number(vbMatch[2]);
    assert(vbW >= 540 && vbH >= 300, `${id}: 十分な viewBox (${vbW}x${vbH}) を持つこと`);

    assert(svg.includes('role="img"') && svg.includes('aria-label='), `${id}: a11y 属性を持つこと`);
    assert(svg.includes('class="svg-label-pill"'), `${id}: .svg-label-pill を使用していること`);
    assert(svg.includes('var(--diag-'), `${id}: --diag-* CSS 変数を使用していること`);
    assert(!svg.includes('\u20d7') && !svg.includes('\u22c5') && !/[\u20d0-\u20ff]/.test(svg), `${id}: 豆腐文字・結合矢印を含まないこと`);
    assert(!EMOJI_AND_DECOR_RE.test(svg), `${id}: 絵文字・装飾記号を含まないこと`);
    assert(!svg.includes('NaN') && !svg.includes('undefined'), `${id}: NaN / undefined を含まないこと`);

    // すべての <text> の font-size が 12px 以上であることを確認
    const fontRe = /<text[^>]*font-size="([0-9.]+)"/g;
    let fm;
    let fontCount = 0;
    while ((fm = fontRe.exec(svg)) !== null) {
      fontCount++;
      const fsVal = Number(fm[1]);
      assert(fsVal >= 12, `${id}: font-size=${fsVal} が 12px 以上であること`);
    }
    assert(fontCount > 0, `${id}: <text> 要素が存在すること`);

    // x, y を明示する <text> が viewBox 内かつ端から余白を確保していること
    const textCoordRe = /<text(?![^>]*transform=)[^>]*\bx="([0-9.-]+)"[^>]*\by="([0-9.-]+)"/g;
    let tm;
    while ((tm = textCoordRe.exec(svg)) !== null) {
      const tx = Number(tm[1]);
      const ty = Number(tm[2]);
      assert(tx >= 12 && tx <= vbW - 12, `${id}: text x=${tx} が左右余白内 (vbW=${vbW})`);
      assert(ty >= 14 && ty <= vbH - 8, `${id}: text y=${ty} が上下余白内 (vbH=${vbH})`);
    }
  }

  const allSvg = combined.join('\n');
  assert(allSvg.includes('class="svg-halo"'), '.svg-halo が線・図形付近ラベルに使われていること');
  for (const v of REQUIRED_DIAG_VARS) {
    assert(allSvg.includes(v), `CSS 変数 ${v} がモジュール内で使用されていること`);
  }
});

test('generators/ref_cbi_expand.py --check が PASS し 12項目・9図解・144リンクを検証できること', () => {
  const out = execFileSync('python', ['generators/ref_cbi_expand.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(out.includes('[PASS] [CHECK] generators/ref_cbi_expand.py valid'), `出力確認: ${out}`);
  assert(out.includes('12 items'), '12項目であること');
  assert(out.includes('9 diagrams'), '9図解であること');
  assert(out.includes('144 verified question links'), '144問リンクであること');
});

test('拡充12項目が既存18項目とID・タイトル非重複で、Reference 描画に正常統合されること', () => {
  const pyScript = [
    'import json',
    'from generators.ref_cbi_expand import CBI_EXP_CATEGORIES, build_cbi_expansion_items',
    'from generators.ref_social import get_social_reference_specs',
    'from generators.ref_bio_info import get_bio_info_reference_specs',
    'items = build_cbi_expansion_items()',
    'existing = [{"id": s["id"], "title": s["title"]} for s in get_social_reference_specs() + get_bio_info_reference_specs()]',
    'print(json.dumps({"categories": list(CBI_EXP_CATEGORIES), "items": items, "existing": existing}, ensure_ascii=False))'
  ].join('\n');

  const payload = JSON.parse(execFileSync('python', ['-c', pyScript], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  }));

  const existingIds = new Set(payload.existing.map(e => e.id));
  const existingTitles = new Set(payload.existing.map(e => e.title));

  assert.strictEqual(payload.items.length, 12, '12項目であること');
  const counts = { koukyou: 0, biology: 0, info: 0 };
  const diagCounts = { koukyou: 0, biology: 0, info: 0 };
  const prefixes = { koukyou: 'cbi-koukyou-', biology: 'cbi-bio-', info: 'cbi-info-' };

  for (const item of payload.items) {
    assert(item.category in counts, `有効カテゴリ: ${item.category}`);
    counts[item.category]++;
    assert(item.id.startsWith(prefixes[item.category]), `${item.id}: 接頭辞一致`);
    assert(!existingIds.has(item.id), `${item.id}: 既存ID非重複`);
    assert(!existingTitles.has(item.title), `${item.title}: 既存タイトル非重複`);
    assert.strictEqual(item.questionIds.length, 12, `${item.id}: 12問リンク`);

    const serialized = JSON.stringify(item);
    assert(!EMOJI_AND_DECOR_RE.test(serialized), `${item.id}: 絵文字ゼロ`);
    assert(!serialized.includes('\u20d7') && !serialized.includes('\u22c5'), `${item.id}: 豆腐文字ゼロ`);
    assert(!serialized.includes('\uff0f'), `${item.id}: ／ ベタ打ちゼロ`);

    if (item.diagramId) diagCounts[item.category]++;
  }

  assert.deepStrictEqual(counts, { koukyou: 4, biology: 4, info: 4 });
  assert.deepStrictEqual(diagCounts, { koukyou: 3, biology: 3, info: 3 });

  const { ctx, elements } = loadRefVmContext(false);
  ctx.Reference.setData({
    version: 1,
    categories: payload.categories,
    items: payload.items
  });

  for (const item of payload.items) {
    ctx.Reference.selectItem(item.id);
    const html = elements.get('ref-detail-pane').innerHTML;
    assert(html.includes(item.title), `${item.id}: タイトルが詳細に表示される`);
    assert(!html.includes('undefined'), `${item.id}: undefined 非混入`);
    if (item.diagramId) {
      assert(html.includes('class="ref-detail-section ref-diagram-card"'), `${item.id}: 図解カード表示`);
      assert(html.includes(`data-diagram-id="${item.diagramId}"`), `${item.id}: diagramId 一致`);
      assert(html.includes('<svg class="ref-diagram-svg"'), `${item.id}: SVG 埋め込み`);
    }
  }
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
  console.log(`\n=== CBI Expansion Reference Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
