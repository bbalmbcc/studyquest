#!/usr/bin/env node
/**
 * Existing 4-Subject Reference Expansion & Extra SVG Diagrams Verification Test
 * - generators/ref_existing_expand.py (--check, get_existing_expansion_specs, EXISTING_EXTRA_DIAGRAM_IDS)
 * - Zero overlap with data/references.json (85 items) & zero Math III
 * - English structured UI compatibility (modules/ref_english_ui.js, zero raw '／')
 * - modules/ref_diagrams_extra.js (UMD export, window.RefDiagrams.register, Light/Dark CSS vars, .svg-halo, .svg-label-pill)
 * - Real questionIds verification & Reference integration rendering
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

const RAW_PATTERNS = [
  ['raw caret exponent (^)', /[A-Za-z0-9\)\]\}⁰-⁹]\^[A-Za-z0-9\+\-\(\{]/],
  ['raw sqrt(...)', /\bsqrt\s*\(/i],
  ['raw log10', /\blog10\b/],
  ['raw <= / >= / ->', /(?<!<)<=|>=|(?<!-)->/],
  ['raw chemical formula', /\b(?:H2O|CO2|H2SO4|HNO3|C3H8|C2H4|C2H6|NH3|CH4|O2|H2|N2|Cl2|SO2|SO4\^?2-|NO3\^?-|MnO4\^?-|Al3\+|Fe2\+|Fe3\+|Cu2\+|Ca2\+|Mg2\+|Zn2\+|NH4\+|OH-)\b/],
  ['U+20D7', /\u20d7/],
  ['U+22C5', /\u22c5/],
  ['U+20D0-U+20FF', /[\u20d0-\u20d6\u20d8-\u20ff]/],
  ['check/cross/star', /[✓✕★☆]/],
  ['decorative emoji / variation selector', /[\u2600-\u27BF\uFE00-\uFE0F\u{1F300}-\u{1FAFF}]/u]
];

function assertCleanText(label, text) {
  assert.strictEqual(typeof text, 'string', `${label} must be a string`);
  for (const [patName, re] of RAW_PATTERNS) {
    const m = text.match(re);
    assert.strictEqual(m, null, `${label} matched forbidden ${patName}: ${m && m[0]} in ${text}`);
  }
  assert(!/数学\s*Ⅲ|数\s*Ⅲ|math-exp-iii-/.test(text), `${label} must not reference Math III`);
}

function assertNoBom(relPath) {
  const buf = fs.readFileSync(path.join(REPO_ROOT, relPath));
  assert.ok(!(buf[0] === 0xEF && buf[1] === 0xBB && buf[2] === 0xBF), `${relPath} must not have UTF-8 BOM`);
  return buf.toString('utf8');
}

function escapeHtml(str) {
  return String(str == null ? '' : str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function stripTags(html) {
  return String(html || '')
    .replace(/<[^>]+>/g, '')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#039;/g, "'")
    .replace(/&amp;/g, '&');
}

function hasTopLevelSlash(text) {
  const opens = new Set(['(', '（', '[', '「', '【']);
  const closes = new Set([')', '）', ']', '」', '】']);
  let depth = 0;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (opens.has(ch)) depth++;
    else if (closes.has(ch) && depth > 0) depth--;
    else if (depth === 0 && ch === '／') return true;
  }
  return false;
}

function loadPythonExpansionDump() {
  const pyCode = [
    'import json, sys',
    'sys.path.insert(0, ".")',
    'from generators import ref_existing_expand as ree',
    'payload = {',
    '  "diagram_ids": list(ree.EXISTING_EXTRA_DIAGRAM_IDS),',
    '  "specs": ree.get_existing_expansion_specs(),',
    '  "items": ree.build_existing_expansion_items()',
    '}',
    'print(json.dumps(payload, ensure_ascii=False))'
  ].join('\n');
  const out = execFileSync('python', ['-c', pyCode], {
    cwd: REPO_ROOT,
    encoding: 'utf8',
    maxBuffer: 10 * 1024 * 1024
  });
  return JSON.parse(out);
}

// ---------------------------------------------------------------------------
// 1. CLI --check & BOM チェック
// ---------------------------------------------------------------------------
test('generators/ref_existing_expand.py --check が正常終了すること', () => {
  assertNoBom('generators/ref_existing_expand.py');
  assertNoBom('modules/ref_diagrams_extra.js');
  const out = execFileSync('python', ['generators/ref_existing_expand.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(out.includes('[PASS] [CHECK]'), `Unexpected --check output: ${out}`);
});

// ---------------------------------------------------------------------------
// 2. スキーマ・件数・非重複・数Ⅲ除外・表記チェック
// ---------------------------------------------------------------------------
test('get_existing_expansion_specs() が既存項目と非重複・数Ⅲゼロ・各分野3件(計12件)であること', () => {
  const refsData = JSON.parse(assertNoBom('data/references.json'));
  const allItems = Array.isArray(refsData.items) ? refsData.items : [];
  assert.strictEqual(allItems.length, 127, 'data/references.json は統合後127件であること');
  const existingItems = allItems.filter(it => !String(it.id || '').startsWith('exp2-'));

  const existingIds = new Set(existingItems.map(it => it.id));
  const existingTitles = new Set(existingItems.map(it => it.title));

  const dump = loadPythonExpansionDump();
  assert(dump.items.length >= 10 && dump.items.length <= 12, `10〜12件であること (actual=${dump.items.length})`);
  assert.strictEqual(dump.items.length, 12, '各教科3件・計12件であること');

  const expectedPrefixes = {
    math: 'exp2-math-',
    english: 'exp2-eng-',
    japanese: 'exp2-jp-',
    chemistry: 'exp2-chem-'
  };
  const counts = { math: 0, english: 0, japanese: 0, chemistry: 0 };
  const seenIds = new Set();
  const seenTitles = new Set();

  for (const item of dump.items) {
    assert(Object.prototype.hasOwnProperty.call(counts, item.category), `不正なカテゴリ: ${item.category}`);
    counts[item.category]++;
    assert(item.id.startsWith(expectedPrefixes[item.category]), `${item.id}: 接頭辞が一致すること`);
    assert(!existingIds.has(item.id), `${item.id}: 既存IDと重複しないこと`);
    assert(!existingTitles.has(item.title), `${item.title}: 既存タイトルと重複しないこと`);
    assert(!seenIds.has(item.id), `${item.id}: 拡張仕様内でID重複なし`);
    assert(!seenTitles.has(item.title), `${item.title}: 拡張仕様内でタイトル重複なし`);
    seenIds.add(item.id);
    seenTitles.add(item.title);

    assert.notStrictEqual(item.subjectName, '数学Ⅲ', `${item.id}: 数学Ⅲでないこと`);
    assertCleanText(`${item.id}.id`, item.id);
    assertCleanText(`${item.id}.subjectName`, item.subjectName);
    assertCleanText(`${item.id}.unitName`, item.unitName);
    assertCleanText(`${item.id}.title`, item.title);
    assertCleanText(`${item.id}.subtitle`, item.subtitle);
    assertCleanText(`${item.id}.summary`, item.summary);
    assertCleanText(`${item.id}.tips`, item.tips);

    assert(Array.isArray(item.formulas) && item.formulas.length >= 3, `${item.id}: formulas >= 3`);
    for (const f of item.formulas) {
      assertCleanText(`${item.id}.formulas.label`, f.label);
      assertCleanText(`${item.id}.formulas.expr`, f.expr);
    }
    assert(Array.isArray(item.steps) && item.steps.length >= 2, `${item.id}: steps >= 2`);
    for (const st of item.steps) assertCleanText(`${item.id}.steps`, st);
    assert(item.example && item.example.problem && item.example.solution, `${item.id}: example 必須`);
    assertCleanText(`${item.id}.example.problem`, item.example.problem);
    assertCleanText(`${item.id}.example.solution`, item.example.solution);
    for (const kw of item.keywords || []) assertCleanText(`${item.id}.keywords`, kw);
  }

  for (const [cat, cnt] of Object.entries(counts)) {
    assert.strictEqual(cnt, 3, `${cat} は3件であること (actual=${cnt})`);
  }
});

// ---------------------------------------------------------------------------
// 3. 実在問題データとの紐づけ検証
// ---------------------------------------------------------------------------
test('全12項目の questionIds が既存問題ファイルに実在し、各12問(最低5問以上)マッチすること', () => {
  const dataDir = path.join(REPO_ROOT, 'data');
  const validIds = new Set();
  for (const fname of fs.readdirSync(dataDir)) {
    if (fname.startsWith('questions') && fname.endsWith('.json')) {
      const parsed = JSON.parse(fs.readFileSync(path.join(dataDir, fname), 'utf8'));
      for (const q of parsed.questions || []) {
        if (q && q.id) validIds.add(q.id);
      }
    }
  }

  const dump = loadPythonExpansionDump();
  for (const item of dump.items) {
    assert(Array.isArray(item.questionIds), `${item.id}: questionIds must be array`);
    assert(item.questionIds.length >= 5, `${item.id}: 最低5問以上マッチすること (actual=${item.questionIds.length})`);
    assert.strictEqual(item.questionIds.length, 12, `${item.id}: 12問マッチすること`);
    assert.strictEqual(item.questionIds.length, new Set(item.questionIds).size, `${item.id}: questionIds 重複なし`);
    for (const qid of item.questionIds) {
      assert(validIds.has(qid), `${item.id}: 実在しない問題ID ${qid}`);
    }
  }
});

// ---------------------------------------------------------------------------
// 4. 英語項目の RefEnglishUI 構造化表示互換性検証
// ---------------------------------------------------------------------------
test('英語3項目が ／ ベタ打ちゼロで RefEnglishUI の構造化表示・プレビューに適合すること', () => {
  const dump = loadPythonExpansionDump();
  const engItems = dump.items.filter(it => it.category === 'english');
  assert.strictEqual(engItems.length, 3);

  const RefEnglishUI = require(path.join(REPO_ROOT, 'modules/ref_english_ui.js'));

  for (const item of engItems) {
    for (const f of item.formulas) {
      assert(!f.expr.includes('／'), `${item.id}: formulas.expr に ／ が含まれないこと -> ${f.expr}`);
    }

    const html = RefEnglishUI.renderFormulas(item, escapeHtml);
    assert(html.includes('class="eng-entry-list'), `${item.id}: .eng-entry-list が出力されること`);
    assert(html.includes('class="eng-entry-row'), `${item.id}: .eng-entry-row が出力されること`);
    assert(!hasTopLevelSlash(stripTags(html)), `${item.id}: レンダリング結果にトップレベル ／ が残らないこと`);

    const prevHtml = RefEnglishUI.renderPreview(item, escapeHtml);
    assert(prevHtml.includes('class="ref-eng-preview-list"'), `${item.id}: .ref-eng-preview-list が出力されること`);
    const rowMatches = prevHtml.match(/<div class="ref-eng-preview-row[^"]*">[\s\S]*?<\/div>/g) || [];
    assert(rowMatches.length >= 1 && rowMatches.length <= 3, `${item.id}: プレビュー行数が1〜3行であること`);
    for (const rowHtml of rowMatches) {
      const text = stripTags(rowHtml).trim();
      assert(text.length > 0 && text.length <= 75, `${item.id}: プレビュー行が簡潔であること (len=${text.length})`);
    }
  }

  // vs 比較を含む項目でペアUIが生成されること
  const tenseVoice = engItems.find(it => it.id === 'exp2-eng-tense-voice-compare');
  const tvHtml = RefEnglishUI.renderFormulas(tenseVoice, escapeHtml);
  assert(tvHtml.includes('class="eng-pair-row"'), 'exp2-eng-tense-voice-compare が .eng-pair-row を生成すること');
  assert(tvHtml.includes('<span class="eng-vs-badge">vs</span>'), 'vs バッジが生成されること');
});

// ---------------------------------------------------------------------------
// 5. modules/ref_diagrams_extra.js の UMD・register・高コントラストSVG検証
// ---------------------------------------------------------------------------
test('modules/ref_diagrams_extra.js が UMD・register 対応で5件の高コントラスト SVG を生成すること', () => {
  const dump = loadPythonExpansionDump();
  const extraIds = dump.diagram_ids;
  assert.strictEqual(extraIds.length, 5, 'EXISTING_EXTRA_DIAGRAM_IDS は5件であること');

  // Node UMD 読み込み
  const RefDiagramsExtra = require(path.join(REPO_ROOT, 'modules/ref_diagrams_extra.js'));
  assert.deepStrictEqual(
    RefDiagramsExtra.listDiagramIds().sort(),
    [...extraIds].sort(),
    'JS と Python の図解 ID 一覧が完全一致すること'
  );

  // 全SVGの構造・CSS変数・halo/pill・禁止文字チェック
  for (const id of extraIds) {
    assert(RefDiagramsExtra.hasDiagram(id), `${id}: hasDiagram が true`);
    const meta = RefDiagramsExtra.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg, `${id}: getDiagramMeta が title/caption/svg を返す`);
    const svg = meta.svg;
    assert(svg.startsWith('<svg ') && svg.includes('</svg>'), `${id}: 有効な SVG 文字列`);
    assert(/viewBox="0 0 \d+ \d+"/.test(svg), `${id}: レスポンシブ viewBox を持つ`);
    assert(svg.includes('var(--'), `${id}: Light/Dark 共通 CSS 変数を使用している`);
    assert(svg.includes('class="svg-halo"'), `${id}: .svg-halo を使用している`);
    assert(svg.includes('class="svg-label-pill"'), `${id}: .svg-label-pill を使用している`);
    assert(!/<script\b/i.test(svg), `${id}: script タグを含まない`);
    assertCleanText(`svg:${id}.title`, meta.title);
    assertCleanText(`svg:${id}.caption`, meta.caption);
    assert(!svg.includes('\u20d7') && !svg.includes('\u22c5'), `${id}: SVG に禁止文字を含まない`);
    assert(!/[✓✕★☆]/.test(svg), `${id}: SVG に装飾記号を含まない`);
  }

  // ブラウザ互換 VM 環境での window.RefDiagrams.register(...) 自動登録検証（2引数版）
  const extraJsCode = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_extra.js'), 'utf8');
  const registered2 = new Map();
  const sandbox2 = {
    console,
    RefDiagrams: {
      register(id, entry) { registered2.set(id, entry); },
      hasDiagram(id) { return registered2.has(id); }
    }
  };
  sandbox2.window = sandbox2;
  sandbox2.globalThis = sandbox2;
  vm.runInContext(extraJsCode, vm.createContext(sandbox2), { filename: 'modules/ref_diagrams_extra.js' });
  assert.strictEqual(registered2.size, 5, '2引数 register(id, entry) で5件すべて自動登録されること');
  for (const id of extraIds) {
    assert(registered2.has(id), `2引数 register で ${id} が登録済み`);
  }

  // 1引数 register(map) 版の互換検証
  const registered1 = new Map();
  const sandbox1 = {
    console,
    RefDiagrams: {
      register(map) {
        for (const [k, v] of Object.entries(map)) registered1.set(k, v);
      },
      hasDiagram(id) { return registered1.has(id); }
    }
  };
  sandbox1.window = sandbox1;
  sandbox1.globalThis = sandbox1;
  vm.runInContext(extraJsCode, vm.createContext(sandbox1), { filename: 'modules/ref_diagrams_extra.js' });
  assert.strictEqual(registered1.size, 5, '1引数 register(map) でも5件すべて自動登録されること');
});

// ---------------------------------------------------------------------------
// 6. Reference モジュールとの統合表示シミュレーション
// ---------------------------------------------------------------------------
test('拡張項目と図解を Reference モジュールへ組み込んで詳細表示できること', () => {
  const dump = loadPythonExpansionDump();
  const elements = new Map();
  for (const id of [
    'ref-category-tabs', 'ref-search-input', 'ref-search-clear',
    'ref-result-count', 'ref-workspace', 'ref-card-list', 'ref-detail-pane'
  ]) {
    const cls = new Set();
    elements.set(id, {
      id,
      value: '',
      hidden: false,
      innerHTML: '',
      textContent: '',
      classList: { toggle: (k, f) => (f ? cls.add(k) : cls.delete(k)), contains: k => cls.has(k) },
      addEventListener() {},
      scrollIntoView() {},
      focus() {}
    });
  }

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
    document: { getElementById: id => elements.get(id) || null }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);

  for (const rel of [
    'modules/symbols.js',
    'modules/ref_english_ui.js',
    'modules/ref_diagrams.js',
    'modules/ref_diagrams_extra.js',
    'modules/reference.js'
  ]) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  // coordinator の配線前に RefDiagrams.register を代替シムして統合動作を確認
  const extraApi = ctx.RefDiagramsExtra;
  const origGetSvg = ctx.RefDiagrams.getDiagramSvg;
  const origGetMeta = ctx.RefDiagrams.getDiagramMeta;
  const origHas = ctx.RefDiagrams.hasDiagram;
  ctx.RefDiagrams.hasDiagram = id => origHas(id) || extraApi.hasDiagram(id);
  ctx.RefDiagrams.getDiagramSvg = id => origGetSvg(id) || extraApi.getDiagramSvg(id);
  ctx.RefDiagrams.getDiagramMeta = id => origGetMeta(id) || extraApi.getDiagramMeta(id);

  const baseData = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
  ctx.Reference.setData({
    version: baseData.version,
    categories: baseData.categories,
    items: [...baseData.items, ...dump.items]
  });

  for (const diagId of dump.diagram_ids) {
    const target = dump.items.find(it => it.diagramId === diagId);
    assert(target, `図解 ${diagId} に紐づく項目が存在すること`);
    ctx.Reference.selectItem(target.id);
    const detailHtml = elements.get('ref-detail-pane').innerHTML;
    assert(detailHtml.includes(`data-diagram-id="${diagId}"`), `${target.id} の詳細に ${diagId} が描画されること`);
    assert(detailHtml.includes('class="ref-diagram-svg"'), `${target.id} の詳細に SVG が描画されること`);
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
  console.log(`\n=== Existing 4-Subject Reference Expansion Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
