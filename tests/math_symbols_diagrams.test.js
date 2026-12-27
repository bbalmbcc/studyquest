#!/usr/bin/env node
/**
 * Math Symbols & Inline SVG Diagrams Verification Test
 * - U+20D7 / U+22C5 等の豆腐文字（□）ゼロ検証
 * - [[vec:...]] トークン描画・XSS エスケープ・検索正規化検証
 * - RefDiagrams レスポンシブ SVG（Light/Dark CSS 変数対応）検証
 */
'use strict';

const assert = require('assert');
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

function listTargetFiles() {
  const files = [];
  for (const dir of ['generators', 'modules']) {
    const abs = path.join(REPO_ROOT, dir);
    for (const name of fs.readdirSync(abs).sort()) {
      if (name.endsWith('.py') || name.endsWith('.js')) {
        files.push(path.join(abs, name));
      }
    }
  }
  const dataDir = path.join(REPO_ROOT, 'data');
  for (const name of fs.readdirSync(dataDir).sort()) {
    if (name === 'references.json' || (name.startsWith('questions') && name.endsWith('.json'))) {
      files.push(path.join(dataDir, name));
    }
  }
  return files;
}

function loadRefContext() {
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

  for (const rel of [
    'modules/symbols.js',
    'modules/ref_diagrams.js',
    'modules/ref_diagrams_social.js',
    'modules/ref_diagrams_bio_info.js',
    'modules/ref_diagrams_extra.js',
    'modules/ref_diagrams_history_maps.js',
    'modules/ref_diagrams_cbi_extra.js',
    'modules/ref_diagrams_math_complete.js',
    'modules/reference.js'
  ]) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }
  return { ctx, elements };
}

// ---------------------------------------------------------------------------
// 1. 豆腐文字 (U+20D7 / U+22C5 / U+20D0-U+20FF) ゼロ保証
// ---------------------------------------------------------------------------
test('全ソース・データに U+20D7 / U+22C5 / U+20D0-U+20FF が残っていないこと', () => {
  const files = listTargetFiles();
  assert(files.length >= 10, '対象ファイルが存在すること');
  const violations = [];
  for (const filePath of files) {
    const content = fs.readFileSync(filePath, 'utf8');
    const rel = path.relative(REPO_ROOT, filePath);
    if (content.includes('\u20d7')) violations.push(`${rel}: contains U+20D7`);
    if (content.includes('\u22c5')) violations.push(`${rel}: contains U+22C5`);
    const m = content.match(/[\u20d0-\u20ff]/g);
    if (m) violations.push(`${rel}: contains U+20D0-U+20FF (${m.length})`);
  }
  assert.deepStrictEqual(violations, [], `禁止結合文字を検出:\n${violations.join('\n')}`);
});

// ---------------------------------------------------------------------------
// 2. renderText / XSS エスケープ / normalizeForSearch
// ---------------------------------------------------------------------------
test('Reference.renderText と normalizeForSearch がベクトル・上付き・XSS を安全に処理すること', () => {
  const { ctx } = loadRefContext();
  const { Reference } = ctx;

  const rendered = Reference.renderText('[[vec:OH]] = 2[[vec:a]] · [[vec:b]] + |[[vec:c]]|² + x³');
  assert(!rendered.includes('[[vec:'), '生トークンが残らない');
  assert(!rendered.includes('\u20d7') && !rendered.includes('\u22c5'), '豆腐文字を含まない');
  assert(rendered.includes('class="math-vec"'), '.math-vec が出力される');
  assert(rendered.includes('aria-label="ベクトルOH"'), 'ベクトルOH の aria-label が出力される');
  assert(rendered.includes('<span class="math-vec-body">a</span>'), 'ベクトルa 本体が描画される');
  assert(rendered.includes('²') && rendered.includes('³'), '上付き文字が保持される');
  assert(rendered.includes('·'), '中黒ドット U+00B7 が保持される');

  // XSS ペイロードは必ずエスケープされる
  const xss1 = Reference.renderText('[[vec:<script>alert(1)</script>]]');
  assert(!xss1.includes('<script>'), '[[vec:...]] 内の <script> がエスケープされる');
  assert(xss1.includes('&lt;script&gt;'), 'エスケープ後の文字列が含まれる');

  const xss2 = Reference.renderText('[[vec:a]]<img src=x onerror=alert(1)>');
  assert(!xss2.includes('<img'), 'HTML タグがそのまま挿入されない');
  assert(xss2.includes('&lt;img'), '<img> がエスケープされる');
  assert(xss2.includes('<span class="math-vec-body">a</span>'), '正当なベクトルは描画される');

  // 検索正規化
  const norm = Reference.normalizeForSearch('[[vec:OH]] = 2[[vec:PA]] + |[[vec:a]]|²');
  assert(norm.includes('oh') && norm.includes('2pa') && norm.includes('|a|2'), `正規化結果が想定通り (got: ${norm})`);
  assert(!norm.includes('[[vec:'), '検索正規化後に [[vec: が残らない');
});

// ---------------------------------------------------------------------------
// 3. RefDiagrams & data/references.json の全 diagramId 網羅検証
// ---------------------------------------------------------------------------
test('data/references.json の全 diagramId が RefDiagrams で有効な SVG を返し詳細表示へ組み込まれること', () => {
  const { ctx, elements } = loadRefContext();
  const { RefDiagrams, Reference } = ctx;

  const refJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
  const allIds = RefDiagrams.listDiagramIds();
  assert(allIds.length >= 10, `10種類以上の図解があること (got ${allIds.length})`);

  const usedDiagramItems = refJson.items.filter(it => Boolean(it.diagramId));
  assert(usedDiagramItems.length >= 10, `references.json に10項目以上の図解紐づけがあること (got ${usedDiagramItems.length})`);

  for (const item of usedDiagramItems) {
    assert(RefDiagrams.hasDiagram(item.diagramId), `${item.id}: diagramId=${item.diagramId} が RefDiagrams に存在する`);
    const svg = RefDiagrams.getDiagramSvg(item.diagramId);
    assert(svg.startsWith('<svg ') && svg.includes('</svg>'), `${item.diagramId}: 有効な SVG を返す`);
    assert(/viewBox="0 0 \d+ \d+"/.test(svg), `${item.diagramId}: レスポンシブ viewBox を持つ`);
    assert(svg.includes('var(--'), `${item.diagramId}: ライト/ダーク共通の CSS 変数を使用している`);
    assert(!svg.includes('\u20d7') && !svg.includes('\u22c5'), `${item.diagramId}: SVG 内に禁止文字を含まない`);
  }

  // 詳細ペインへの描画確認
  Reference.setData(refJson);
  Reference.selectItem('math-vector');
  const detailVec = elements.get('ref-detail-pane').innerHTML;
  assert(detailVec.includes('class="ref-detail-section ref-diagram-card"'), 'math-vector 詳細に .ref-diagram-card が描画される');
  assert(detailVec.includes('data-diagram-id="math-vector-inner-product"'), 'diagramId が属性出力される');
  assert(detailVec.includes('class="math-vec"'), 'math-vector 詳細に .math-vec が描画される');

  Reference.selectItem('math-ext-vector-advanced');
  const detailVecExt = elements.get('ref-detail-pane').innerHTML;
  assert(detailVecExt.includes('aria-label="ベクトルOH"'), 'math-ext-vector-advanced 詳細に [[vec:OH]] が描画される');
  assert(detailVecExt.includes('data-diagram-id="math-vector-lever"'), 'てこの原理図解が描画される');
});

// ---------------------------------------------------------------------------
// 4. index.html / style.css の読み込み・CSS 確認
// ---------------------------------------------------------------------------
test('index.html と style.css に ref_diagrams.js と専用スタイルが正しく組み込まれていること', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  const diagIdx = html.indexOf('src="modules/ref_diagrams.js?v=1"');
  const refIdx = html.indexOf('src="modules/reference.js?v=1"');
  assert(diagIdx > 0 && refIdx > diagIdx, 'index.html で ref_diagrams.js が reference.js より前に読み込まれる');

  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert(css.includes('/* === SWARM: worker-summary-math-fix === */'), 'style.css に専用ブロックがある');
  assert(css.includes('.math-vec') && css.includes('.ref-diagram-card') && css.includes('.ref-diagram-svg'), '必須クラスが定義されている');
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
  console.log(`\n=== Math Symbols & Diagrams Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
