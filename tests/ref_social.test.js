#!/usr/bin/env node
/**
 * Social Studies Reference Tab ("歴史総合・世界史探究・公共") Verification Test
 * - generators/ref_social.py (--check, schema, notation, 12-question matching)
 * - modules/ref_diagrams_social.js (UMD export, RefDiagrams.register hook, high-contrast SVG, XML validity)
 * - modules/reference.js integration simulation in Node VM (category filtering, card & diagram rendering)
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
  ['raw caret exponent/charge (^)', /[A-Za-z0-9\)\]\}⁰-⁹]\^[A-Za-z0-9\+\-\(\{]/],
  ['raw sqrt(...)', /\bsqrt\s*\(/i],
  ['raw log10', /\blog10\b/],
  ['raw <= / >= / ->', /(?<!<)<=|>=|(?<!-)->/],
  ['U+20D7', /\u20d7/],
  ['U+22C5', /\u22c5/],
  ['U+20D0-U+20FF', /[\u20d0-\u20d6\u20d8-\u20ff]/],
  ['forbidden emoji or marker', /[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE0F}✓✕★☆]/u]
];

function assertNoBom(relPath) {
  const buf = fs.readFileSync(path.join(REPO_ROOT, relPath));
  assert.ok(!(buf[0] === 0xEF && buf[1] === 0xBB && buf[2] === 0xBF), `${relPath} must not have UTF-8 BOM`);
  return buf.toString('utf8');
}

function assertCleanText(label, text, checkFullwidthSlash = false) {
  assert.strictEqual(typeof text, 'string', `${label} must be string`);
  for (const [patName, re] of RAW_PATTERNS) {
    const m = text.match(re);
    assert.strictEqual(m, null, `${label} matched forbidden ${patName}: ${m && m[0]} in ${text}`);
  }
  if (checkFullwidthSlash) {
    assert(!text.includes('\uff0f'), `${label} must not contain raw fullwidth slash (／): ${text}`);
  }
}

function loadPythonSocialDump() {
  const pyCode = [
    'import json, sys',
    'sys.path.insert(0, ".")',
    'from generators import build_references as br',
    'from generators import ref_social as rs',
    'errors, resolved = rs.validate_social_specs()',
    'existing_data = json.loads((br.OUTPUT_PATH).read_text(encoding="utf-8"))',
    'payload = {',
    '  "errors": errors,',
    '  "specs": rs.get_social_reference_specs(),',
    '  "resolved": resolved,',
    '  "diagram_ids": sorted(rs.SOCIAL_DIAGRAM_IDS),',
    '  "categories": list(rs.SOCIAL_CATEGORIES),',
    '  "existing_ids": [it["id"] for it in existing_data.get("items", []) if not str(it.get("id", "")).startswith("soc-")],',
    '  "existing_titles": [it["title"] for it in existing_data.get("items", []) if not str(it.get("id", "")).startswith("soc-")]',
    '}',
    'print(json.dumps(payload, ensure_ascii=False, default=lambda x: sorted(x) if isinstance(x, set) else str(x)))'
  ].join('\n');
  const out = execFileSync('python', ['-c', pyCode], {
    cwd: REPO_ROOT,
    encoding: 'utf8',
    maxBuffer: 10 * 1024 * 1024
  });
  return JSON.parse(out);
}

function loadAllRealQuestionsMap() {
  const dataDir = path.join(REPO_ROOT, 'data');
  const map = new Map();
  for (const f of fs.readdirSync(dataDir).filter(n => n.startsWith('questions') && n.endsWith('.json')).sort()) {
    const parsed = JSON.parse(fs.readFileSync(path.join(dataDir, f), 'utf8'));
    for (const q of parsed.questions || []) {
      if (q && q.id && !map.has(q.id)) map.set(q.id, q);
    }
  }
  return map;
}

// ---------------------------------------------------------------------------
// 1. CLI --check & ファイル健全性
// ---------------------------------------------------------------------------
test('generators/ref_social.py --check が PASS し、専有3ファイルに BOM がないこと', () => {
  assertNoBom('generators/ref_social.py');
  assertNoBom('modules/ref_diagrams_social.js');
  assertNoBom('tests/ref_social.test.js');

  const out = execFileSync('python', ['generators/ref_social.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(out.includes('[PASS] [CHECK]'), `Unexpected --check output: ${out}`);
});

// ---------------------------------------------------------------------------
// 2. スキーマ・教科別件数・非重複・表記・実在問題紐づけ検証
// ---------------------------------------------------------------------------
test('社会3科目（歴史総合・世界史探究・公共）のまとめ項目がスキーマ・表記・12問紐づけを満たすこと', () => {
  const dump = loadPythonSocialDump();
  assert.deepStrictEqual(dump.errors, [], `Python validation errors: ${dump.errors.join('; ')}`);
  assert.strictEqual(dump.specs.length, 18, '合計18項目（各科目6項目）であること');

  const existingIds = new Set(dump.existing_ids);
  const existingTitles = new Set(dump.existing_titles);
  const qMap = loadAllRealQuestionsMap();

  const expectedMeta = {
    rekishi: { subjectName: '歴史総合', prefix: 'soc-rekishi-' },
    sekaishi: { subjectName: '世界史探究', prefix: 'soc-sekaishi-' },
    koukyou: { subjectName: '公共', prefix: 'soc-koukyou-' }
  };

  const countByCat = { rekishi: 0, sekaishi: 0, koukyou: 0 };
  const diagByCat = { rekishi: 0, sekaishi: 0, koukyou: 0 };
  const seenIds = new Set();
  const seenTitles = new Set();
  const diagramIdSet = new Set(dump.diagram_ids);

  for (let i = 0; i < dump.specs.length; i++) {
    const spec = dump.specs[i];
    const resolved = dump.resolved[i];
    const meta = expectedMeta[spec.category];
    assert(meta, `未知のカテゴリ: ${spec.category}`);
    assert(spec.id.startsWith(meta.prefix), `${spec.id} は ${meta.prefix} で始まること`);
    assert.strictEqual(spec.subjectName, meta.subjectName, `${spec.id}: subjectName が一致すること`);
    assert(!existingIds.has(spec.id), `${spec.id} が既存IDと衝突しないこと`);
    assert(!seenIds.has(spec.id), `${spec.id} が重複しないこと`);
    seenIds.add(spec.id);

    assert(!existingTitles.has(spec.title), `${spec.id}: タイトル重複なし`);
    assert(!seenTitles.has(spec.title), `${spec.id}: 内部タイトル重複なし`);
    seenTitles.add(spec.title);

    countByCat[spec.category]++;
    if (spec.diagramId) {
      assert(diagramIdSet.has(spec.diagramId), `${spec.id}: diagramId=${spec.diagramId} が SOCIAL_DIAGRAM_IDS に含まれること`);
      diagByCat[spec.category]++;
    }

    // 必須フィールドと表記ルール
    for (const k of ['subjectName', 'unitName', 'title', 'subtitle', 'summary', 'tips']) {
      assertCleanText(`${spec.id}.${k}`, spec[k], true);
      assert(spec[k].trim().length > 0, `${spec.id}.${k} が空でないこと`);
    }
    assert(Array.isArray(spec.formulas) && spec.formulas.length >= 4, `${spec.id}: formulas が4件以上あること`);
    spec.formulas.forEach((f, idx) => {
      assertCleanText(`${spec.id}.formulas[${idx}].label`, f.label, true);
      assertCleanText(`${spec.id}.formulas[${idx}].expr`, f.expr, true);
    });
    assert(Array.isArray(spec.steps) && spec.steps.length >= 3, `${spec.id}: steps が3件以上あること`);
    spec.steps.forEach((s, idx) => assertCleanText(`${spec.id}.steps[${idx}]`, s, true));
    assert(spec.example && spec.example.problem && spec.example.solution, `${spec.id}: example が揃っていること`);
    assertCleanText(`${spec.id}.example.problem`, spec.example.problem, true);
    assertCleanText(`${spec.id}.example.solution`, spec.example.solution, true);
    assert(Array.isArray(spec.keywords) && spec.keywords.length >= 5, `${spec.id}: keywords が5件以上あること`);
    spec.keywords.forEach((kw, idx) => assertCleanText(`${spec.id}.keywords[${idx}]`, kw, true));

    assert(spec.match && Array.isArray(spec.match.subjectIds) && spec.match.include, `${spec.id}: match 条件を持つこと`);

    // 紐づけ問題検証（12問、最低5問以上、すべて実在 & 教科一致）
    const qids = resolved.questionIds;
    assert(Array.isArray(qids) && qids.length === 12, `${spec.id}: 12問にマッチすること (got ${qids.length})`);
    assert.strictEqual(new Set(qids).size, qids.length, `${spec.id}: questionIds に重複がないこと`);
    for (const qid of qids) {
      const q = qMap.get(qid);
      assert(q, `${spec.id}: questionId=${qid} が実在すること`);
      assert.strictEqual(q.subjectId, spec.category, `${spec.id}: ${qid} の subjectId が ${spec.category} であること`);
    }
  }

  for (const cat of ['rekishi', 'sekaishi', 'koukyou']) {
    assert(countByCat[cat] >= 5 && countByCat[cat] <= 6, `${cat} の項目数が5〜6であること (got ${countByCat[cat]})`);
    assert(diagByCat[cat] >= 2, `${cat} の図解件数が2件以上であること (got ${diagByCat[cat]})`);
  }
  assert(dump.diagram_ids.length >= 6, `全体図解件数が6件以上であること (got ${dump.diagram_ids.length})`);
});

// ---------------------------------------------------------------------------
// 3. modules/ref_diagrams_social.js UMD（register 無し Node VM / 直接 require）検証
// ---------------------------------------------------------------------------
test('modules/ref_diagrams_social.js が RefDiagrams.register 未存在時でも UMD / Node VM で単体動作すること', () => {
  const code = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_social.js'), 'utf8');
  assertCleanText('modules/ref_diagrams_social.js', code, false);

  // A. 直接 require (CommonJS module.exports)
  const directApi = require(path.join(REPO_ROOT, 'modules/ref_diagrams_social.js'));
  assert(directApi && typeof directApi.getDiagramSvg === 'function' && typeof directApi.listDiagramIds === 'function');
  const ids = directApi.listDiagramIds();
  assert.strictEqual(ids.length, 9, `9種類の社会図解が定義されていること (got ${ids.length})`);

  // B. RefDiagrams 未存在時の Node VM
  const vmNoRegister = vm.createContext({ console, Math, Object, Array, String, Boolean });
  vmNoRegister.window = vmNoRegister;
  vmNoRegister.globalThis = vmNoRegister;
  vm.runInContext(code, vmNoRegister, { filename: 'modules/ref_diagrams_social.js' });
  assert(vmNoRegister.RefDiagramsSocial, 'window.RefDiagramsSocial が公開されること');
  assert.deepStrictEqual(vmNoRegister.RefDiagramsSocial.listDiagramIds(), ids);

  // C. RefDiagrams.register 存在時の自動登録
  const registered = {};
  const vmWithRegister = vm.createContext({
    console,
    Math,
    Object,
    Array,
    String,
    Boolean,
    RefDiagrams: {
      register(map) {
        Object.assign(registered, map);
      }
    }
  });
  vmWithRegister.window = vmWithRegister;
  vmWithRegister.globalThis = vmWithRegister;
  vm.runInContext(code, vmWithRegister, { filename: 'modules/ref_diagrams_social.js' });
  assert.deepStrictEqual(Object.keys(registered).sort(), [...ids].sort(), 'RefDiagrams.register に全9図解が渡されること');

  // D. 全 SVG の品質・テーマCSS変数・XML妥当性チェック
  const svgDict = {};
  for (const id of ids) {
    assert(directApi.hasDiagram(id), `hasDiagram(${id}) が true`);
    const meta = directApi.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg, `${id}: メタ情報と SVG が揃っていること`);
    const svg = meta.svg;
    assert(svg.startsWith('<svg ') && svg.endsWith('</svg>'), `${id}: 有効な <svg> タグで囲まれていること`);
    assert(/viewBox="0 0 \d+ \d+"/.test(svg), `${id}: viewBox が設定されていること`);
    assert(svg.includes('role="img"') && svg.includes('aria-label='), `${id}: アクセシビリティ属性があること`);
    assert(!svg.includes('NaN') && !svg.includes('undefined'), `${id}: NaN や undefined を含まないこと`);

    // ライト/ダーク共通の --diag-* トークンとフォールバック
    assert(svg.includes('var(--diag-text,'), `${id}: --diag-text を使用していること`);
    assert(svg.includes('var(--diag-'), `${id}: --diag-* 変数を使用していること`);
    assert(svg.includes('Noto Sans JP'), `${id}: 日本語フォント指定があること`);
    assertCleanText(`svg:${id}.title`, meta.title, true);
    assertCleanText(`svg:${id}.caption`, meta.caption, true);
    assertCleanText(`svg:${id}`, svg, false);
    svgDict[id] = svg;
  }

  // Python XML パーサーで全9件の SVG が整形式 XML であることを厳密検証
  const xmlCheckPy = [
    'import json, sys, xml.etree.ElementTree as ET',
    'svgs = json.loads(sys.stdin.read())',
    'for k, v in svgs.items():',
    '    root = ET.fromstring(v)',
    '    assert root.tag.endswith("svg"), k'
  ].join('\n');
  execFileSync('python', ['-c', xmlCheckPy], {
    cwd: REPO_ROOT,
    input: JSON.stringify(svgDict),
    encoding: 'utf8'
  });
});

// ---------------------------------------------------------------------------
// 4. Reference モジュール統合シミュレーション（社会3カテゴリ切替・図解描画）
// ---------------------------------------------------------------------------
test('Reference モジュール上で社会3カテゴリと SVG 図解がエラーなく描画されること', () => {
  const dump = loadPythonSocialDump();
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

  const socialDiagrams = require(path.join(REPO_ROOT, 'modules/ref_diagrams_social.js'));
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

  for (const rel of ['modules/symbols.js', 'modules/ref_diagrams.js', 'modules/reference.js']) {
    vm.runInContext(fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8'), ctx, { filename: rel });
  }

  // シミュレーションとして RefDiagrams に社会図解を合成（本統合は coordinator が行う）
  const baseRefDiagrams = ctx.RefDiagrams;
  ctx.RefDiagrams = {
    hasDiagram: (id) => baseRefDiagrams.hasDiagram(id) || socialDiagrams.hasDiagram(id),
    getDiagramMeta: (id) => baseRefDiagrams.getDiagramMeta(id) || socialDiagrams.getDiagramMeta(id),
    getDiagramSvg: (id) => baseRefDiagrams.getDiagramSvg(id) || socialDiagrams.getDiagramSvg(id),
    listDiagramIds: () => [...baseRefDiagrams.listDiagramIds(), ...socialDiagrams.listDiagramIds()]
  };

  ctx.Reference.setData({
    version: 1,
    categories: dump.categories,
    items: dump.resolved
  });

  // 各カテゴリ切替と図解付き項目の描画検証
  for (const [cat, diagItemId, diagId] of [
    ['rekishi', 'soc-rekishi-modernization-waves', 'soc-rekishi-modern-flow'],
    ['sekaishi', 'soc-sekaishi-empires-trade', 'soc-sekaishi-trade-networks'],
    ['koukyou', 'soc-koukyou-market-mechanism', 'soc-koukyou-supply-demand']
  ]) {
    ctx.Reference.selectCategory(cat);
    const listHtml = elements.get('ref-card-list').innerHTML;
    assert(listHtml.includes(diagItemId), `${cat}: カード一覧に ${diagItemId} が描画されること`);
    ctx.Reference.selectItem(diagItemId);
    const detailHtml = elements.get('ref-detail-pane').innerHTML;
    assert(detailHtml.includes(`data-diagram-id="${diagId}"`), `${diagItemId}: 図解 ${diagId} が描画されること`);
    assert(detailHtml.includes('class="ref-diagram-svg ref-diagram-social-svg"'), `${diagItemId}: SVG 要素が含まれること`);
    assert(detailHtml.includes('対応問題 12問'), `${diagItemId}: 対応問題 12問が表示されること`);
  }
});

(async () => {
  for (const { name, fn } of tests) {
    try {
      await fn();
      console.log(`[PASS] ${name}`);
      passed++;
    } catch (err) {
      console.error(`[FAIL] ${name}: ${err && err.stack ? err.stack : err}`);
      failed++;
    }
  }
  console.log(`\n=== Social Reference Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
