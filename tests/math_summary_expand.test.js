#!/usr/bin/env node
/**
 * Math Summary Expansion & Proofs Verification Test
 * - generators/ref_math_expand.py (enrichments + math-exp-* specs + --check)
 * - data/ref_supp_math3.json (schema, non-leaking hints, 0 raw notation/tofu/emojis/BOM)
 * - modules/ref_math_proofs.js (collapsible <details>, closed by default, [[vec:...]], XSS safety, 0 emojis)
 * - styles/ref_proofs.css (Light/Dark/responsive/reduced-motion tokens, 0 BOM)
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
  ['U+20D7', /\u20d7/],
  ['U+22C5', /\u22c5/],
  ['U+20D0-U+20FF', /[\u20d0-\u20d6\u20d8-\u20ff]/],
  ['decorative emoji / variation selector', /[\u2600-\u27BF\uFE00-\uFE0F\u{1F300}-\u{1FAFF}]/u]
];

function assertCleanText(label, text) {
  assert.strictEqual(typeof text, 'string', `${label} must be string`);
  for (const [patName, re] of RAW_PATTERNS) {
    const m = text.match(re);
    assert.strictEqual(m, null, `${label} matched forbidden ${patName}: ${m && m[0]} in ${text}`);
  }
}

function assertNoBom(relPath) {
  const buf = fs.readFileSync(path.join(REPO_ROOT, relPath));
  assert.ok(!(buf[0] === 0xEF && buf[1] === 0xBB && buf[2] === 0xBF), `${relPath} must not have UTF-8 BOM`);
  return buf.toString('utf8');
}

function loadPythonExpansionDump() {
  const pyCode = [
    'import json, sys',
    'sys.path.insert(0, ".")',
    'from generators import build_references as br',
    'from generators import ref_math_ext as rme',
    'from generators import ref_math_expand as rmx',
    'base_math = [s for s in br.build_reference_specs() if s.get("category") == "math"]',
    'ext_math = rme.get_math_extension_specs()',
    'payload = {',
    '  "existing_math": base_math + ext_math,',
    '  "enrichments": rmx.get_math_proof_enrichments(),',
    '  "exp_specs": rmx.get_math_expansion_specs(),',
    '  "exp_items": rmx.build_math_expansion_items()',
    '}',
    'print(json.dumps(payload, ensure_ascii=False, default=lambda x: sorted(x) if isinstance(x, set) else str(x)))'
  ].join('\n');
  const out = execFileSync('python', ['-c', pyCode], { cwd: REPO_ROOT, encoding: 'utf8', maxBuffer: 10 * 1024 * 1024 });
  return JSON.parse(out);
}

function loadProofsContext() {
  const elements = new Map();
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
  for (const rel of ['modules/symbols.js', 'modules/reference.js', 'modules/ref_math_proofs.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }
  return ctx;
}

// ---------------------------------------------------------------------------
// 1. CLI --check & BOM/記法チェック
// ---------------------------------------------------------------------------
test('generators/ref_math_expand.py --check が正常終了すること', () => {
  assertNoBom('generators/ref_math_expand.py');
  const out = execFileSync('python', ['generators/ref_math_expand.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(out.includes('[PASS] [CHECK]'), `Unexpected --check output: ${out}`);
});

// ---------------------------------------------------------------------------
// 2. get_math_proof_enrichments() の全件検証
// ---------------------------------------------------------------------------
test('get_math_proof_enrichments() が既存24件の数学項目を非重複で拡充すること', () => {
  const data = loadPythonExpansionDump();
  const existingById = new Map(data.existing_math.map(it => [it.id, it]));
  assert.strictEqual(existingById.size, 24, '既存数学項目は24件であること');

  const enrKeys = Object.keys(data.enrichments);
  assert.strictEqual(enrKeys.length, 24, '全24件の数学項目が拡充対象であること');

  for (const [id, existing] of existingById.entries()) {
    const enr = data.enrichments[id];
    assert(enr && typeof enr === 'object', `${id} の拡充データが欠落`);
    assert(Array.isArray(enr.extraFormulas) && enr.extraFormulas.length >= 1, `${id}: extraFormulas が必要`);
    assert(Array.isArray(enr.proofs) && enr.proofs.length >= 1, `${id}: proofs が必要`);

    const existingLabels = new Set((existing.formulas || []).map(f => f.label));
    const existingExprs = new Set((existing.formulas || []).map(f => f.expr));
    for (const ef of enr.extraFormulas) {
      assert(!existingLabels.has(ef.label), `${id}: extraFormulas label 重複: ${ef.label}`);
      assert(!existingExprs.has(ef.expr), `${id}: extraFormulas expr 重複: ${ef.expr}`);
      assertCleanText(`${id}.extraFormulas.label`, ef.label);
      assertCleanText(`${id}.extraFormulas.expr`, ef.expr);
    }
    for (const pr of enr.proofs) {
      assert(pr.title && pr.title.trim(), `${id}: proof title が空`);
      assert(pr.body && pr.body.trim(), `${id}: proof body が空`);
      assertCleanText(`${id}.proofs.title`, pr.title);
      assertCleanText(`${id}.proofs.body`, pr.body);
    }
  }
});

// ---------------------------------------------------------------------------
// 3. get_math_expansion_specs() の非重複・数学Ⅲ網羅・問題リンク検証
// ---------------------------------------------------------------------------
test('get_math_expansion_specs() が既存24件と非重複で数学Ⅲ全単元を含み各5問以上の有効リンクをもつこと', () => {
  const data = loadPythonExpansionDump();
  const existingIds = new Set(data.existing_math.map(it => it.id));
  const existingTitles = new Set(data.existing_math.map(it => it.title));

  assert(data.exp_items.length >= 8, `math-exp-* 項目が8件以上あること（実際: ${data.exp_items.length}）`);
  const itemIds = new Set(data.exp_items.map(it => it.id));
  for (const reqId of [
    'math-exp-a-number-euclid-mod',
    'math-exp-bc-regression-matrix',
    'math-exp-iii-seq-limit',
    'math-exp-iii-func-limit',
    'math-exp-iii-diff-formulas',
    'math-exp-iii-diff-apps',
    'math-exp-iii-int-formulas',
    'math-exp-iii-int-apps'
  ]) {
    assert(itemIds.has(reqId), `必須項目 ${reqId} が存在すること`);
  }

  for (const item of data.exp_items) {
    assert(item.id.startsWith('math-exp-'), `${item.id}: math-exp- 接頭辞`);
    assert.strictEqual(item.category, 'math');
    assert(!existingIds.has(item.id), `${item.id}: 既存IDと重複`);
    assert(!existingTitles.has(item.title), `${item.title}: 既存タイトルと重複`);
    assert(Array.isArray(item.proofs) && item.proofs.length >= 1, `${item.id}: proofs 必須`);
    assert(Array.isArray(item.questionIds) && item.questionIds.length >= 5, `${item.id}: questionIds >= 5`);
    assert.strictEqual(item.questionIds.length, new Set(item.questionIds).size, `${item.id}: questionIds 重複なし`);

    assertCleanText(`${item.id}.title`, item.title);
    assertCleanText(`${item.id}.subtitle`, item.subtitle);
    assertCleanText(`${item.id}.summary`, item.summary);
    assertCleanText(`${item.id}.tips`, item.tips);
    for (const f of item.formulas) {
      assertCleanText(`${item.id}.formulas.label`, f.label);
      assertCleanText(`${item.id}.formulas.expr`, f.expr);
    }
    for (const st of item.steps) assertCleanText(`${item.id}.steps`, st);
    assertCleanText(`${item.id}.example.problem`, item.example.problem);
    assertCleanText(`${item.id}.example.solution`, item.example.solution);
    for (const pr of item.proofs) {
      assertCleanText(`${item.id}.proofs.title`, pr.title);
      assertCleanText(`${item.id}.proofs.body`, pr.body);
    }
  }
});

// ---------------------------------------------------------------------------
// 4. data/ref_supp_math3.json のスキーマ・ヒントリーク・リンク先実在検証
// ---------------------------------------------------------------------------
test('data/ref_supp_math3.json が全問有効スキーマ・非リークヒント・禁止文字ゼロであること', () => {
  const raw = assertNoBom('data/ref_supp_math3.json');
  const parsed = JSON.parse(raw);
  assert(Array.isArray(parsed.questions) && parsed.questions.length >= 72, '72問以上の補助問題があること');

  const subjects = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/subjects.json'), 'utf8')).subjects;
  const validSubjectIds = new Set(subjects.map(s => s.id));

  // tests/hint.test.js の findAnswerLeak を再利用して全問チェック
  const hintSrc = fs.readFileSync(path.join(REPO_ROOT, 'tests/hint.test.js'), 'utf8');
  const m = hintSrc.match(/const TF_FORBIDDEN_EXACT[\s\S]*?return null;\r?\n\}/);
  assert(m, 'findAnswerLeak 関数が抽出できること');
  const findAnswerLeak = new Function(`${m[0]}; return findAnswerLeak;`)();

  const seenIds = new Set();
  for (const q of parsed.questions) {
    assert(typeof q.id === 'string' && q.id.startsWith('ref_supp_math3_'), `invalid id: ${q.id}`);
    assert(!seenIds.has(q.id), `duplicate id: ${q.id}`);
    seenIds.add(q.id);
    assert(validSubjectIds.has(q.subjectId), `${q.id}: invalid subjectId ${q.subjectId}`);
    assert(['選択', '記述', '○×'].includes(q.type), `${q.id}: invalid type ${q.type}`);
    assert([1, 2, 3].includes(q.difficulty), `${q.id}: invalid difficulty ${q.difficulty}`);
    if (q.type === '選択') {
      assert(Array.isArray(q.choices) && q.choices.length >= 2 && q.choices.includes(q.answer), `${q.id}: invalid choices`);
      q.choices.forEach((c, idx) => assertCleanText(`${q.id}.choices[${idx}]`, c));
    }
    if (q.type === '○×') {
      assert(['○', '×'].includes(q.answer), `${q.id}: invalid ○× answer`);
    }
    assertCleanText(`${q.id}.question`, q.question);
    assertCleanText(`${q.id}.answer`, q.answer);
    assertCleanText(`${q.id}.explanation`, q.explanation);
    assertCleanText(`${q.id}.hint`, q.hint);
    assert.strictEqual(findAnswerLeak(q, q.hint), null, `${q.id}: hint leaked answer`);
  }

  // 全 math-exp-* の questionIds が実在問題（24ファイル + ref_supp_math3.json）に存在すること
  const dataDir = path.join(REPO_ROOT, 'data');
  const allValidIds = new Set(seenIds);
  for (const fname of fs.readdirSync(dataDir)) {
    if (fname.startsWith('questions') && fname.endsWith('.json')) {
      const qdata = JSON.parse(fs.readFileSync(path.join(dataDir, fname), 'utf8'));
      for (const q of qdata.questions || []) {
        if (q && q.id) allValidIds.add(q.id);
      }
    }
  }
  const dump = loadPythonExpansionDump();
  for (const item of dump.exp_items) {
    for (const qid of item.questionIds) {
      assert(allValidIds.has(qid), `${item.id}: dead questionId ${qid}`);
    }
  }
});

// ---------------------------------------------------------------------------
// 5. modules/ref_math_proofs.js & styles/ref_proofs.css 検証
// ---------------------------------------------------------------------------
test('RefMathProofs.renderProofs() が初期閉じ状態・絵文字ゼロ・ベクトル・XSS安全に描画すること', () => {
  const jsSrc = assertNoBom('modules/ref_math_proofs.js');
  assertCleanText('modules/ref_math_proofs.js', jsSrc);

  const ctx = loadProofsContext();
  const { RefMathProofs, Reference } = ctx;
  assert(RefMathProofs && typeof RefMathProofs.renderProofs === 'function', 'window.RefMathProofs.renderProofs が公開されていること');

  assert.strictEqual(RefMathProofs.renderProofs(null, Reference.renderText), '');
  assert.strictEqual(RefMathProofs.renderProofs({ proofs: [] }, Reference.renderText), '');

  const html = RefMathProofs.renderProofs({
    proofs: [
      {
        title: '内積と <script>alert(1)</script> の証明',
        body: '[[vec:a]] · [[vec:b]] = a₁b₁ + a₂b₂ & <img src=x onerror=alert(1)>'
      },
      {
        title: '2つ目の導出',
        body: 'a² + b² ≧ 2ab'
      }
    ]
  }, Reference.renderText);

  assert(html.includes('class="ref-proof-item"'), '.ref-proof-item が出力される');
  assert(html.includes('class="ref-proof-summary"'), '.ref-proof-summary が出力される');
  assert(html.includes('class="ref-proof-body"'), '.ref-proof-body が出力される');
  assert(!/<details\b[^>]*\bopen\b/i.test(html), '初期状態で <details> が閉じていること');
  assert(html.includes('class="math-vec"'), '[[vec:a]] が .math-vec に変換される');
  assert(!html.includes('<script>') && !html.includes('<img '), 'XSS タグがエスケープされる');
  assert(!/[\u2600-\u27BF\uFE00-\uFE0F\u{1F300}-\u{1FAFF}]/u.test(html), '絵文字がゼロであること');
  assert(!html.includes('\u20d7') && !html.includes('\u22c5'), '豆腐結合文字がゼロであること');
});

test('styles/ref_proofs.css が Light/Dark・レスポンシブ・reduced-motion 対応であること', () => {
  const css = assertNoBom('styles/ref_proofs.css');
  assertCleanText('styles/ref_proofs.css', css);
  assert(css.includes('.ref-proof-item'), '.ref-proof-item スタイルがある');
  assert(css.includes('.ref-proof-summary'), '.ref-proof-summary スタイルがある');
  assert(css.includes('.ref-proof-body'), '.ref-proof-body スタイルがある');
  assert(css.includes('[data-theme="dark"]'), 'ダークモード対応がある');
  assert(css.includes('@media (max-width: 640px)'), 'モバイルレスポンシブ対応がある');
  assert(css.includes('prefers-reduced-motion: reduce'), 'reduced-motion 対応がある');
});

(async () => {
  for (const t of tests) {
    try {
      await t.fn();
      console.log(`[PASS] ${t.name}`);
      passed++;
    } catch (err) {
      console.error(`[FAIL] ${t.name}`);
      console.error(err && err.stack ? err.stack : err);
      failed++;
    }
  }
  console.log(`\n=== Math Summary Expand Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
