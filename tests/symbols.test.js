#!/usr/bin/env node
/**
 * 数式・化学式・イオン Unicode 変換・コンテキスト保護・解答正規化テスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');
const DATA_DIR = path.join(REPO_ROOT, 'data');

const Symbols = require(path.join(REPO_ROOT, 'modules', 'symbols.js'));
const Handwriting = require(path.join(REPO_ROOT, 'modules', 'handwriting.js'));

let passed = 0;
let failed = 0;

const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
}

test('Symbols.formatMathChem: 数学・化学・イオン表記の Unicode 変換', () => {
  assert.strictEqual(Symbols.formatMathChem('x^2 + y^3', 'math1'), 'x² + y³');
  assert.strictEqual(Symbols.formatMathChem('x^-3 + 10^-5', 'math2'), 'x⁻³ + 10⁻⁵');
  assert.strictEqual(Symbols.formatMathChem('2^(n-1) + a_{n+1} + a_{{n+2}}', 'mathB'), '2ⁿ⁻¹ + aₙ₊₁ + aₙ₊₂');
  assert.strictEqual(Symbols.formatMathChem('Al^3+ + SO4^2- + NH4^+', 'kagaku'), 'Al³⁺ + SO₄²⁻ + NH₄⁺');
  assert.strictEqual(Symbols.formatMathChem('H2O + CO2 + H2SO4 -> Al2(SO4)3', 'kagaku'), 'H₂O + CO₂ + H₂SO₄ → Al₂(SO₄)₃');
  assert.strictEqual(Symbols.formatMathChem('35_17 Cl と 23_11 Na', 'kagaku'), '³⁵₁₇Cl と ²³₁₁Na');
  assert.strictEqual(Symbols.formatMathChem('sqrt(2) + sqrt(x+1)', 'math1'), '√2 + √(x+1)');
  assert.strictEqual(Symbols.formatMathChem('a <= b, c >= d, e != f, x = +-3', 'math1'), 'a ≦ b, c ≧ d, e ≠ f, x = ±3');
  assert.strictEqual(Symbols.formatMathChem('((3+-1+7)/3) と √(-12^2+-5^2)', 'mathC'), '((3+-1+7)/3) と √(-12²+-5²)');
  assert.strictEqual(Symbols.formatMathChem('p -> q => r <=> s', 'mathA'), 'p → q ⇒ r ⇔ s');
  assert.strictEqual(Symbols.formatMathChem('x_1, a_n, 101101_(2), _(3), log_2(8)', 'mathA'), 'x₁, aₙ, 101101₂, ₃, log₂(8)');
  assert.strictEqual(Symbols.formatMathChem('Al^3+ + H2O + SO4^2- <= 2'), 'Al³⁺ + H₂O + SO₄²⁻ ≦ 2');
});

test('コンテキスト安全: 情報コード・HTML・識別子・英語・生物固有表記を破壊しない', () => {
  assert.strictEqual(Symbols.formatMathChem('if x >= 80 and n <= 1 and b != 0:', 'joho'), 'if x >= 80 and n <= 1 and b != 0:');
  assert.strictEqual(Symbols.formatMathChem('Shift_JIS, max_val, var_1, order_id', 'joho'), 'Shift_JIS, max_val, var_1, order_id');
  assert.strictEqual(Symbols.formatMathChem('`2^n - 1` と 2^8 と 101101_(2)', 'joho'), '`2^n - 1` と 2⁸ と 101101₂');
  assert.strictEqual(Symbols.formatMathChem('<h2>Title</h2> max_val + var_1 + x_1'), '<h2>Title</h2> max_val + var_1 + x₁');
  assert.strictEqual(Symbols.formatMathChem('buy O1 O2 -> He goes', 'ronri_e1'), 'buy O1 O2 -> He goes');
  assert.strictEqual(Symbols.formatMathChem('T2 ファージ、G1期、G2期、P680、CO2、O2', 'seibutsu'), 'T2 ファージ、G1期、G2期、P680、CO₂、O₂');
});

test('Handwriting.normalizeAnswer: ASCII と Unicode 正式表記が双方向で一致する', () => {
  const pairs = [
    ['x^2', 'x²'],
    ['x^-3', 'x⁻³'],
    ['10^-5', '10⁻⁵'],
    ['Al^3+', 'Al³⁺'],
    ['SO4^2-', 'SO₄²⁻'],
    ['NH4^+', 'NH₄⁺'],
    ['H2O', 'H₂O'],
    ['CO2', 'CO₂'],
    ['H2SO4', 'H₂SO₄'],
    ['sqrt(2)', '√2'],
    ['sqrt(x+1)', '√(x+1)'],
    ['<=', '≦'],
    ['>=', '≧'],
    ['!=', '≠'],
    ['+-', '±'],
    ['->', '→'],
    ['=>', '⇒'],
    ['<=>', '⇔'],
    ['a_n', 'aₙ'],
    ['x_1', 'x₁'],
    ['101101_(2)', '101101₂'],
    ['2^(n-1)', '2ⁿ⁻¹'],
    ['2^(n-1)', '2⁽ⁿ⁻¹⁾'],
    ['log_2(8)', 'log₂(8)']
  ];
  for (const [ascii, unicode] of pairs) {
    assert.strictEqual(
      Handwriting.normalizeAnswer(ascii),
      Handwriting.normalizeAnswer(unicode),
      `不一致: "${ascii}" vs "${unicode}"`
    );
  }
  assert.notStrictEqual(Handwriting.normalizeAnswer('2^3'), Handwriting.normalizeAnswer('23'));
  assert.notStrictEqual(Handwriting.normalizeAnswer('10^-3'), Handwriting.normalizeAnswer('10-3'));
  assert.notStrictEqual(Handwriting.normalizeAnswer('2^(n-1)'), Handwriting.normalizeAnswer('2^n - 1'));
});

test('全24 data/questions*.json の不変条件・UTF-8 BOM無し・べき等性', () => {
  const files = fs.readdirSync(DATA_DIR).filter(f => /^questions.*\.json$/.test(f)).sort();
  assert.strictEqual(files.length, 24);
  let total = 0;
  for (const file of files) {
    const buf = fs.readFileSync(path.join(DATA_DIR, file));
    assert.ok(!(buf[0] === 0xEF && buf[1] === 0xBB && buf[2] === 0xBF), `${file} に BOM あり`);
    const data = JSON.parse(buf.toString('utf8'));
    for (const q of data.questions) {
      total++;
      if (q.type === '選択') {
        assert.ok(Array.isArray(q.choices) && q.choices.includes(q.answer), `${file} [${q.id}] answer not in choices`);
      }
      for (const field of ['question', 'answer', 'hint', 'explanation']) {
        if (q[field] != null) {
          assert.strictEqual(
            Symbols.formatMathChem(q[field], q.subjectId),
            q[field],
            `${file} [${q.id}].${field} が JS 側と不一致または未整形`
          );
        }
      }
    }
  }
  assert.strictEqual(total, 20000);
});

test('script.js VM 統合: renderQuestion / showFeedback / renderReviewList / 解答判定の Unicode 整形と互換性', async () => {
  const elements = new Map();
  const storageMap = new Map();
  const domHandlers = [];
  const makeClassList = () => {
    const set = new Set();
    return {
      add: (...a) => a.forEach(c => c && set.add(c)),
      remove: (...a) => a.forEach(c => set.delete(c)),
      toggle: (c, f) => { if (f === undefined) { if (set.has(c)) { set.delete(c); return false; } set.add(c); return true; } if (f) set.add(c); else set.delete(c); return Boolean(f); },
      contains: c => set.has(c)
    };
  };
  const makeEl = (tag, id = '') => {
    const el = {
      tagName: String(tag).toUpperCase(), id, classList: makeClassList(),
      dataset: {}, attributes: {}, style: { setProperty() {} }, children: [],
      value: '', disabled: false, hidden: false, _innerHTML: '', _textContent: '',
      setAttribute(k, v) { this.attributes[k] = String(v); if (k === 'hidden') this.hidden = true; },
      removeAttribute(k) { delete this.attributes[k]; if (k === 'hidden') this.hidden = false; },
      getAttribute(k) { return this.attributes[k] ?? null; },
      addEventListener() {}, appendChild(c) { this.children.push(c); return c; },
      querySelector() { return null; }, querySelectorAll() { return []; },
      closest() { return null; }, getBoundingClientRect() { return { left: 0, top: 0, width: 400, height: 180 }; },
      getContext() { return { save() {}, restore() {}, setTransform() {}, clearRect() {}, beginPath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {}, arc() {}, stroke() {}, fill() {}, setLineDash() {} }; },
      set innerHTML(v) {
        this._rawInnerHTML = String(v || '');
        this._textContent = this._rawInnerHTML.replace(/<[^>]+>/g, '');
        if (id === 'quiz-area') {
          if (this._rawInnerHTML.includes('id="handwriting-host"')) makeEl('div', 'handwriting-host');
          if (this._rawInnerHTML.includes('id="answer-text"')) makeEl('input', 'answer-text');
          if (this._rawInnerHTML.includes('id="btn-quiz-hint"')) makeEl('button', 'btn-quiz-hint');
          if (this._rawInnerHTML.includes('id="quiz-hint-panel"')) makeEl('div', 'quiz-hint-panel');
        }
      },
      get innerHTML() {
        if (this._rawInnerHTML != null) return this._rawInnerHTML;
        return this._textContent
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;')
          .replace(/'/g, '&#39;');
      },
      set textContent(v) { this._textContent = String(v == null ? '' : v); this._rawInnerHTML = null; },
      get textContent() { return this._textContent; }
    };
    if (id) elements.set(id, el);
    return el;
  };
  ['wrong-count-label', 'wrong-review-list', 'recent-list', 'subject-accuracy-list', 'subjects-grid', 'category-filter',
   'stat-total', 'stat-correct', 'stat-rate', 'stat-streak', 'quiz-area', 'quiz-feedback', 'quiz-actions',
   'quiz-progress-fill', 'quiz-progress-text', 'quiz-subject-name', 'quiz-unit-name', 'btn-next-question', 'toast-container',
   'storage-usage', 'toggle-explanation', 'toggle-theme', 'gen-subject', 'gen-unit', 'file-drop-zone', 'quick-start-subjects',
   'qlist-container', 'qlist-stats', 'qlist-title', 'summary-count', 'summary-quiz-count', 'summary-type', 'summary-diff',
   'summary-diff-item', 'summary-dir', 'summary-dir-item', 'summary-range', 'summary-range-item', 'setup-subject-title',
   'setup-unit', 'setup-count-num', 'setup-count-range', 'setup-diff-group-container', 'setup-direction-group-container',
   'setup-range-group-container', 'setup-unit-stats', 'btn-vocab-list', 'screen-home', 'screen-subjects', 'screen-quiz',
   'screen-results', 'screen-settings', 'modal-confirm', 'modal-wrong-review', 'modal-quick-start', 'modal-question-list',
   'modal-subject-setup', 'result-circle', 'result-score', 'result-total', 'result-correct', 'result-incorrect', 'result-review-list'
  ].forEach(id => makeEl('div', id));
  elements.get('screen-home').classList.add('screen', 'active');

  const customQuestions = [
    {
      id: 'c-write-1', subjectId: 'kagaku', unitId: 'kagaku-u1', type: '記述', difficulty: 1,
      question: '硫酸イオン SO4^2- と水 H2O の式を書け。',
      answer: 'Al³⁺',
      hint: 'Al^3+ の電荷を確認しよう。',
      explanation: 'Al^3+ と SO4^2- が反応して H2O を生じる。'
    },
    {
      id: 'c-choice-1', subjectId: 'math1', unitId: 'math1-u1', type: '選択', difficulty: 1,
      question: 'x^2 >= 0 のとき sqrt(2) を含む選択肢を選べ。',
      choices: ['sqrt(2)', 'x^3'],
      answer: '√2',
      hint: 'sqrt(2) を選ぼう。',
      explanation: 'x^2 >= 0 より √2。'
    }
  ];

  const sandbox = {
    console, Math, Date, JSON, Array, Object, String, Number, Boolean, Set, Map, RegExp, Error, Promise,
    parseInt, parseFloat, isNaN, setTimeout, clearTimeout,
    fetch: async (url) => {
      const clean = String(url).split('?')[0];
      if (clean === 'data/subjects.json') return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'subjects.json'), 'utf8')) };
      if (clean === 'data/questions.json') return { ok: true, status: 200, json: async () => ({ questions: customQuestions }) };
      return { ok: false, status: 404, json: async () => ({}) };
    },
    localStorage: { getItem: k => storageMap.get(k) ?? null, setItem: (k, v) => storageMap.set(k, String(v)), removeItem: k => storageMap.delete(k) },
    document: {
      documentElement: { setAttribute() {}, getAttribute: () => 'light', classList: makeClassList() },
      body: makeEl('body'),
      getElementById: id => elements.get(id) || null,
      querySelector: () => null,
      querySelectorAll: () => [],
      createElement: tag => makeEl(tag),
      addEventListener: (ev, cb) => { if (ev === 'DOMContentLoaded') domHandlers.push(cb); }
    },
    addEventListener() {},
    removeEventListener() {},
    location: { hostname: 'localhost' },
    navigator: { vibrate() {} }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const ctx = vm.createContext(sandbox);
  for (const rel of ['modules/storage.js', 'modules/ui.js', 'modules/symbols.js', 'modules/handwriting.js', 'script.js']) {
    vm.runInContext(fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8'), ctx, { filename: rel });
  }
  sandbox.App = sandbox.window.App || sandbox.App;
  for (const h of domHandlers) await h();

  // 1. カスタム化学記述問題: ASCII入力 'Al^3+' でも正解になり、問題・ヒント・解説が Unicode 表示される
  sandbox.App.startQuiz('kagaku', 'all', '記述', 'all', null, 1);
  const quizHtml1 = elements.get('quiz-area').innerHTML;
  assert.ok(quizHtml1.includes('SO₄²⁻') && quizHtml1.includes('H₂O'), 'renderQuestion が化学式を整形していない');
  assert.ok(quizHtml1.includes('Al³⁺'), 'renderQuestion がヒントを整形していない');
  elements.get('answer-text').value = 'Al^3+';
  sandbox.App.submitAnswer();
  const fbHtml1 = elements.get('quiz-feedback').innerHTML;
  assert.ok(fbHtml1.includes('正解！'), 'ASCII入力 Al^3+ が Al³⁺ に対して正解になっていない');
  assert.ok(fbHtml1.includes('Al³⁺') && fbHtml1.includes('SO₄²⁻') && fbHtml1.includes('H₂O'), 'showFeedback の解説が整形されていない');

  // 2. カスタム選択問題: data-choice='sqrt(2)' でも answer='√2' と正規化一致する
  sandbox.App.startQuiz('math1', 'all', '選択', 'all', null, 1);
  const quizHtml2 = elements.get('quiz-area').innerHTML;
  assert.ok(quizHtml2.includes('x² ≧ 0') && quizHtml2.includes('data-choice="sqrt(2)"') && quizHtml2.includes('>√2</button>'), '選択ボタン表示整形または data-choice が不正');
  sandbox.App.selectChoice({ classList: makeClassList(), dataset: { choice: 'sqrt(2)' } });
  const fbHtml2 = elements.get('quiz-feedback').innerHTML;
  assert.ok(fbHtml2.includes('正解！'), 'data-choice の正規化チェックが失敗');

  // 3. 結果画面レビュー (renderReviewList) が Unicode 整形されていることを確認
  sandbox.App.nextQuestion();
  const reviewHtml = elements.get('result-review-list').innerHTML;
  assert.ok(reviewHtml.includes('x² ≧ 0') && reviewHtml.includes('√2'), 'renderReviewList の問題・解説が整形されていない');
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
  console.log(`\n=== Symbols Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exitCode = 1;
})();
