#!/usr/bin/env node
/**
 * Biology & Info Reference Tab + High-Contrast SVG Diagrams Test
 * - modules/ref_diagrams_bio_info.js (UMD + window.RefDiagrams.register 連携)
 * - generators/ref_bio_info.py (12項目・問題紐づけ・表記/絵文字/豆腐文字ゼロ検証)
 * - modules/reference.js 詳細表示への図解・本文組み込み検証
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
  'bio-atp-metabolism',
  'bio-central-dogma',
  'bio-glucose-feedback',
  'bio-immune-pathway',
  'info-logic-half-adder',
  'info-tcpip-layers',
  'info-binary-search',
  'info-correlation-regression'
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

const EMOJI_AND_DECOR_RE = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF\u2B50\u2713\u2715\u2605\u2606]/u;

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

  // @coordinator 統合時に追加される RefDiagrams.register をテスト用に模擬接続
  const extraRegistry = {};
  const origHas = ctx.RefDiagrams.hasDiagram;
  const origMeta = ctx.RefDiagrams.getDiagramMeta;
  const origSvg = ctx.RefDiagrams.getDiagramSvg;
  const origList = ctx.RefDiagrams.listDiagramIds;

  ctx.RefDiagrams.register = useTwoArgRegister
    ? function (id, spec) {
        extraRegistry[id] = spec;
      }
    : function (entries) {
        Object.assign(extraRegistry, entries);
      };
  ctx.RefDiagrams.hasDiagram = (id) => Boolean(origHas(id) || Object.prototype.hasOwnProperty.call(extraRegistry, id));
  ctx.RefDiagrams.getDiagramMeta = (id) => {
    if (origHas(id)) return origMeta(id);
    if (!Object.prototype.hasOwnProperty.call(extraRegistry, id)) return null;
    const e = extraRegistry[id];
    return { id, title: e.title, caption: e.caption, svg: e.render() };
  };
  ctx.RefDiagrams.getDiagramSvg = (id) => (origHas(id) ? origSvg(id) : (extraRegistry[id] ? extraRegistry[id].render() : ''));
  ctx.RefDiagrams.listDiagramIds = () => origList().concat(Object.keys(extraRegistry));

  const bioInfoCode = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_bio_info.js'), 'utf8');
  vm.runInContext(bioInfoCode, ctx, { filename: 'modules/ref_diagrams_bio_info.js' });

  return { ctx, elements };
}

test('UMD エクスポートと 1引数 / 2引数両方の RefDiagrams.register 登録が機能すること', () => {
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_bio_info.js'));
  assert.strictEqual(typeof mod.hasDiagram, 'function');
  assert.strictEqual(typeof mod.getDiagramMeta, 'function');
  assert.strictEqual(typeof mod.getDiagramSvg, 'function');
  assert.strictEqual(typeof mod.listDiagramIds, 'function');
  assert.deepStrictEqual(mod.listDiagramIds().slice().sort(), EXPECTED_DIAGRAM_IDS.slice().sort());
  assert.strictEqual(mod.hasDiagram('non-existent'), false);
  assert.strictEqual(mod.getDiagramSvg('non-existent'), '');
  assert.strictEqual(mod.getDiagramMeta('non-existent'), null);

  for (const useTwoArg of [false, true]) {
    const { ctx } = loadRefVmContext(useTwoArg);
    assert(ctx.RefDiagramsBioInfo, `useTwoArg=${useTwoArg}: window.RefDiagramsBioInfo が公開される`);
    for (const id of EXPECTED_DIAGRAM_IDS) {
      assert(ctx.RefDiagrams.hasDiagram(id), `useTwoArg=${useTwoArg}: ${id} が RefDiagrams に登録される`);
      const svg = ctx.RefDiagrams.getDiagramSvg(id);
      assert(svg.startsWith('<svg ') && svg.includes('</svg>'), `${id}: 有効な SVG が返る`);
    }
  }
});

test('全8図解が高コントラストCSS変数・.svg-halo/.svg-label-pill・余白付きviewBoxを備えること', () => {
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_bio_info.js'));
  const allSvgCombined = [];

  for (const id of EXPECTED_DIAGRAM_IDS) {
    const meta = mod.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg, `${id}: meta が完全であること`);
    const svg = meta.svg;
    allSvgCombined.push(svg);

    const vbMatch = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    assert(vbMatch, `${id}: viewBox="0 0 W H" を持つこと`);
    const vbW = Number(vbMatch[1]);
    const vbH = Number(vbMatch[2]);
    assert(vbW >= 400 && vbH >= 220, `${id}: 十分な viewBox 余白 (${vbW}x${vbH}) を持つこと`);

    assert(svg.includes('role="img"') && svg.includes('aria-label='), `${id}: アクセシビリティ属性を持つこと`);
    assert(svg.includes('class="svg-label-pill"'), `${id}: .svg-label-pill を使用していること`);
    assert(svg.includes('var(--diag-'), `${id}: --diag-* CSS 変数を使用していること`);
    assert(!svg.includes('\u20d7') && !svg.includes('\u22c5'), `${id}: 禁止文字を含まないこと`);
    assert(!EMOJI_AND_DECOR_RE.test(svg), `${id}: 絵文字・装飾記号を含まないこと`);

    // テキスト要素の x, y が viewBox 内かつ端から余白を確保していること
    const textCoordRe = /<text[^>]*\bx="([0-9.]+)"[^>]*\by="([0-9.]+)"/g;
    let m;
    while ((m = textCoordRe.exec(svg)) !== null) {
      const tx = Number(m[1]);
      const ty = Number(m[2]);
      assert(tx >= 10 && tx <= vbW - 10, `${id}: text x=${tx} が左右余白内にあること`);
      assert(ty >= 12 && ty <= vbH - 6, `${id}: text y=${ty} が上下余白内にあること`);
    }
  }

  // .svg-halo が線跨ぎラベルに使われており、12個の --diag-* CSS 変数がすべてモジュール全体で使われていること
  const joined = allSvgCombined.join('\n');
  assert(joined.includes('class="svg-halo"'), '.svg-halo が使用されていること');
  for (const cssVar of REQUIRED_DIAG_VARS) {
    assert(joined.includes(cssVar), `CSS 変数 ${cssVar} が図解内で使用されていること`);
  }
});

test('generators/ref_bio_info.py --check が PASS し 12項目×12問＝144リンクを構築できること', () => {
  const checkOut = execFileSync('python', ['generators/ref_bio_info.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(checkOut.includes('[PASS] [CHECK] generators/ref_bio_info.py valid'), `--check 出力確認: ${checkOut}`);
  assert(checkOut.includes('12 items (biology=6, info=6)'), '12項目 (6+6) であること');
  assert(checkOut.includes('144 verified question links'), '144問リンクであること');
});

test('Python 生成データと Reference.setData / selectItem 統合描画・XSS安全性が検証できること', () => {
  const pyScript = [
    'import json',
    'from generators.ref_bio_info import BIO_INFO_CATEGORIES, build_bio_info_items',
    'items = build_bio_info_items()',
    'print(json.dumps({"categories": BIO_INFO_CATEGORIES, "items": items}, ensure_ascii=False))'
  ].join('\n');

  const rawJson = execFileSync('python', ['-c', pyScript], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  const payload = JSON.parse(rawJson);

  assert.strictEqual(payload.items.length, 12, '12項目が生成されること');
  const bioItems = payload.items.filter(it => it.category === 'biology');
  const infoItems = payload.items.filter(it => it.category === 'info');
  assert.strictEqual(bioItems.length, 6, 'biology が 6項目であること');
  assert.strictEqual(infoItems.length, 6, 'info が 6項目であること');

  const diagramItems = payload.items.filter(it => Boolean(it.diagramId));
  assert(diagramItems.length >= 6, `6件以上の図解紐づけがあること (actual=${diagramItems.length})`);

  const { ctx, elements } = loadRefVmContext(false);
  const { Reference } = ctx;
  Reference.setData({
    version: 1,
    categories: payload.categories,
    items: payload.items
  });

  for (const item of diagramItems) {
    Reference.selectItem(item.id);
    const detailHtml = elements.get('ref-detail-pane').innerHTML;
    assert(detailHtml.includes('class="ref-detail-section ref-diagram-card"'), `${item.id}: .ref-diagram-card が描画される`);
    assert(detailHtml.includes(`data-diagram-id="${item.diagramId}"`), `${item.id}: data-diagram-id が一致する`);
    assert(detailHtml.includes('<svg class="ref-diagram-svg"'), `${item.id}: SVG が埋め込まれる`);
    assert(!detailHtml.includes('undefined'), `${item.id}: undefined が混入しない`);
  }

  // 文字コード・禁止記法の最終チェック
  for (const item of payload.items) {
    const serialized = JSON.stringify(item);
    assert(!EMOJI_AND_DECOR_RE.test(serialized), `${item.id}: 絵文字・装飾記号を含まない`);
    assert(!serialized.includes('\u20d7') && !serialized.includes('\u22c5'), `${item.id}: 豆腐結合文字を含まない`);
    assert(!serialized.includes('／'), `${item.id}: 未構造化の ／ を含まない`);
    assert.strictEqual(item.questionIds.length, 12, `${item.id}: 12問が紐づいている`);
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
  console.log(`\n=== Bio & Info Reference Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
