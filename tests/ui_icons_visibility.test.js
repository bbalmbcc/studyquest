#!/usr/bin/env node
/**
 * 問題タイプ「○×」および教科・単元の「完了率チェックマーク」視認性改善テスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');
const FORBIDDEN_EMOJI_RE = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE0F}✓✕★☆]/gu;

let passed = 0;
let failed = 0;
const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
}

function createAppHarness({ subjects, questions, initialStorage = {} }) {
  const elements = new Map();
  const storageMap = new Map(Object.entries(initialStorage));
  const domContentLoadedHandlers = [];
  const tfButtonsMock = [];

  function makeClassList(initial = []) {
    const set = new Set(initial);
    return {
      _set: set,
      add: (...cls) => cls.forEach(c => c && set.add(c)),
      remove: (...cls) => cls.forEach(c => set.delete(c)),
      toggle: (c, f) => {
        if (f === undefined) {
          if (set.has(c)) { set.delete(c); return false; }
          set.add(c); return true;
        }
        if (f) set.add(c); else set.delete(c);
        return Boolean(f);
      },
      contains: c => set.has(c)
    };
  }

  function makeEl(tag, id = '', classes = []) {
    const listeners = new Map();
    const el = {
      tagName: String(tag || 'div').toUpperCase(),
      id,
      classList: makeClassList(classes),
      dataset: {},
      attributes: {},
      style: { setProperty(k, v) { this[k] = v; } },
      children: [],
      options: [],
      value: '',
      checked: false,
      disabled: false,
      hidden: false,
      scrollTop: 0,
      _rawInnerHTML: '',
      _textContent: '',
      setAttribute(k, v) { this.attributes[k] = String(v); },
      removeAttribute(k) { delete this.attributes[k]; },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null; },
      addEventListener(ev, cb) {
        if (!listeners.has(ev)) listeners.set(ev, []);
        listeners.get(ev).push(cb);
      },
      appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
      querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
      querySelectorAll(sel) {
        if (sel === '[data-qlist-filter]') return this.children.filter(c => c.dataset && c.dataset.qlistFilter);
        return [];
      },
      closest() { return null; },
      contains(other) { return other === this || this.children.includes(other); },
      scrollIntoView() {},
      focus() {},
      get textContent() { return this._textContent; },
      set textContent(v) {
        this._textContent = String(v == null ? '' : v);
        this._rawInnerHTML = null;
      },
      get innerHTML() {
        if (this._rawInnerHTML !== null && this._rawInnerHTML !== undefined) return this._rawInnerHTML;
        return this._textContent;
      },
      set innerHTML(v) {
        this._rawInnerHTML = String(v == null ? '' : v);
        this._textContent = this._rawInnerHTML.replace(/<[^>]+>/g, '');
        if (id === 'quiz-area') {
          tfButtonsMock.length = 0;
          const re = /<button[^>]*class="([^"]*tf-btn[^"]*)"[^>]*data-tf="([^"]+)"[^>]*>/g;
          let m;
          while ((m = re.exec(this._rawInnerHTML)) !== null) {
            const btn = makeEl('button', '', m[1].split(/\s+/));
            btn.dataset.tf = m[2];
            tfButtonsMock.push(btn);
          }
        }
      }
    };
    if (id) elements.set(id, el);
    return el;
  }

  const staticIds = [
    'wrong-count-label', 'wrong-review-list', 'recent-list', 'subject-accuracy-list',
    'subjects-grid', 'category-filter', 'stat-total', 'stat-correct', 'stat-rate', 'stat-streak',
    'quiz-area', 'quiz-feedback', 'quiz-actions', 'quiz-progress-fill', 'quiz-progress-text',
    'quiz-subject-name', 'quiz-unit-name', 'btn-next-question', 'toast-container',
    'storage-usage', 'setting-count-num', 'setting-count-range', 'toggle-explanation', 'toggle-theme',
    'gen-subject', 'gen-unit', 'file-drop-zone', 'quick-start-subjects', 'qlist-container',
    'qlist-stats', 'qlist-title', 'qlist-filter-bar', 'btn-qlist-edit', 'qlist-unit-filter',
    'summary-count', 'summary-quiz-count', 'summary-type', 'summary-diff',
    'summary-diff-item', 'summary-dir', 'summary-dir-item', 'summary-range', 'summary-range-item',
    'setup-subject-title', 'setup-unit', 'setup-count-num', 'setup-count-range',
    'setup-favorites-only', 'setup-favorites-desc',
    'setup-diff-group-container', 'setup-direction-group-container', 'setup-range-group-container',
    'setup-unit-stats', 'btn-vocab-list',
    'screen-home', 'screen-subjects', 'screen-quiz', 'screen-results', 'screen-settings',
    'modal-confirm', 'modal-wrong-review', 'modal-quick-start', 'modal-question-list', 'modal-subject-setup',
    'result-circle', 'result-score', 'result-total', 'result-correct', 'result-incorrect', 'result-review-list'
  ];
  staticIds.forEach(id => makeEl('div', id));
  elements.get('screen-home').classList.add('screen', 'active');

  const filterBar = elements.get('qlist-filter-bar');
  ['all', 'favorites', 'excluded'].forEach(mode => {
    const b = makeEl('button', '', mode === 'all' ? ['qlist-filter-btn', 'active'] : ['qlist-filter-btn']);
    b.dataset.qlistFilter = mode;
    filterBar.appendChild(b);
  });

  const sandbox = {
    console,
    Math,
    Date,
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
    Promise,
    parseInt,
    parseFloat,
    isNaN,
    isFinite,
    encodeURIComponent,
    decodeURIComponent,
    setTimeout: (fn) => { fn(); return 1; },
    clearTimeout: () => {},
    requestAnimationFrame: () => 1,
    localStorage: {
      getItem: (k) => (storageMap.has(k) ? storageMap.get(k) : null),
      setItem: (k, v) => storageMap.set(k, String(v)),
      removeItem: (k) => storageMap.delete(k),
      clear: () => storageMap.clear()
    },
    fetch: async (url) => {
      const clean = String(url).split('?')[0];
      if (clean === 'data/subjects.json') return { ok: true, status: 200, json: async () => ({ subjects }) };
      if (clean === 'data/questions.json') return { ok: true, status: 200, json: async () => ({ questions }) };
      return { ok: false, status: 404, json: async () => ({}) };
    },
    document: {
      documentElement: { setAttribute() {}, getAttribute: () => 'light' },
      body: makeEl('body'),
      hidden: false,
      createElement: (tag) => makeEl(tag),
      getElementById: (id) => elements.get(id) || null,
      querySelector: (sel) => {
        if (sel === '.screen.active') return elements.get('screen-home');
        return null;
      },
      querySelectorAll: (sel) => {
        if (sel === '.tf-btn') return tfButtonsMock;
        return [];
      },
      addEventListener: (ev, cb) => {
        if (ev === 'DOMContentLoaded') domContentLoadedHandlers.push(cb);
      }
    },
    addEventListener: () => {}
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const ctx = vm.createContext(sandbox);
  for (const rel of ['modules/icons.js', 'modules/storage.js', 'modules/ui.js', 'script.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }
  return {
    ctx,
    elements,
    tfButtonsMock,
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    }
  };
}

test('index.html の問題タイプ「○×」ボタン・チップが data-icon="ox" に置換されスクリプト順序も維持されていること', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');

  const filterMatch = html.match(/id="filter-type-group"[\s\S]*?<\/div>/);
  assert(filterMatch, '#filter-type-group が存在すること');
  const filterHtml = filterMatch[0];
  assert(filterHtml.includes('data-type="○×"'), '#filter-type-group に data-type="○×" が存在すること');
  assert(filterHtml.includes('data-icon="ox"'), '#filter-type-group の ○× ボタンが data-icon="ox" であること');
  assert(!filterHtml.includes('data-icon="circle-dot"'), '#filter-type-group に旧 circle-dot が残らないこと');

  const genMatch = html.match(/class="btn-group gen-type-group"[\s\S]*?<\/div>/);
  assert(genMatch, '.gen-type-group が存在すること');
  const genHtml = genMatch[0];
  assert(genHtml.includes('value="○×"'), '.gen-type-group に value="○×" が存在すること');
  assert(genHtml.includes('data-icon="ox"'), '.gen-type-group の ○× チップが data-icon="ox" であること');
  assert(!genHtml.includes('data-icon="circle-dot"'), '.gen-type-group に旧 circle-dot が残らないこと');

  assert(html.includes('src="modules/icons.js?v=1"'), 'modules/icons.js?v=1 が維持されていること');
  assert(html.includes('src="modules/ui.js?v=10"'), 'modules/ui.js?v=10 が維持されていること');
  assert(html.includes('src="modules/ref_diagrams.js?v=1"'), 'modules/ref_diagrams.js?v=1 が維持されていること');
  assert(html.includes('src="modules/reference.js?v=1"'), 'modules/reference.js?v=1 が維持されていること');
  assert.strictEqual(html.match(FORBIDDEN_EMOJI_RE), null, 'index.html に禁止絵文字が含まれないこと');
});

test('modules/icons.js が新規高視認性アイコンと強化アイコンを currentColor / 絵文字ゼロで返すこと', () => {
  const code = fs.readFileSync(path.join(REPO_ROOT, 'modules/icons.js'), 'utf8');
  const sandbox = { window: {} };
  sandbox.window = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(code, ctx, { filename: 'modules/icons.js' });

  const Icons = ctx.window.Icons;
  const newAndEnhanced = ['ox', 'ox-circle', 'ox-cross', 'check-badge', 'progress-ring', 'circle-empty', 'check', 'check-circle'];
  for (const name of newAndEnhanced) {
    assert(Icons.has(name), `Icons.has('${name}') が true であること`);
    const svg = Icons.svg(name);
    assert(svg.startsWith('<svg '), `${name} が <svg で始まること`);
    assert(svg.includes(`data-icon="${name}"`), `${name} に data-icon が設定されていること`);
    assert(svg.includes('viewBox="0 0 24 24"'), `${name} が viewBox="0 0 24 24" を持つこと`);
    assert(svg.includes('stroke="currentColor"'), `${name} が stroke="currentColor" を維持すること`);
    assert.strictEqual(svg.match(FORBIDDEN_EMOJI_RE), null, `${name} に禁止絵文字が含まれないこと`);
  }

  const oxSvg = Icons.svg('ox');
  assert(oxSvg.includes('class="ox-o"'), 'ox アイコンに .ox-o クラスがあること');
  assert(oxSvg.includes('class="ox-x"'), 'ox アイコンに .ox-x クラスがあること');
  assert(/stroke-width="2\.[456]"/.test(oxSvg), 'ox アイコンが太線 stroke-width (2.4-2.6) を持つこと');

  const oxCircle = Icons.svg('ox-circle');
  const oxCross = Icons.svg('ox-cross');
  assert(oxCircle.includes('stroke-width="3"'), 'ox-circle が stroke-width="3" を持つこと');
  assert(oxCross.includes('stroke-width="3"'), 'ox-cross が stroke-width="3" を持つこと');
});

test('script.js: ○×クイズボタン (.tf-btn--o/.tf-btn--x)・タイプバッジ・完了率チェック状態 (完了/進行中/未着手) が正しく描画されること', async () => {
  const subjects = [
    {
      id: 'subj-done',
      name: '完了教科',
      category: '理科',
      units: [
        { id: 'u-done', name: '完了単元' },
        { id: 'u-prog', name: '進行単元' },
        { id: 'u-none', name: '未着手単元' }
      ]
    },
    {
      id: 'subj-full',
      name: '全単元完了',
      category: '社会',
      units: [{ id: 'u-full-1', name: '全完了単元' }]
    },
    {
      id: 'subj-zero',
      name: '未学習教科',
      category: '数学',
      units: [{ id: 'u-zero-1', name: '未着手単元2' }]
    }
  ];

  const questions = [
    { id: 'q-done-1', subjectId: 'subj-done', unitId: 'u-done', type: '○×', difficulty: 1, question: '水はH2Oである。', answer: '○', explanation: '正しい' },
    { id: 'q-prog-1', subjectId: 'subj-done', unitId: 'u-prog', type: '○×', difficulty: 1, question: '地球は丸い。', answer: '○', explanation: '正しい' },
    { id: 'q-prog-2', subjectId: 'subj-done', unitId: 'u-prog', type: '選択', difficulty: 1, question: '選択問題', choices: ['A', 'B'], answer: 'A', explanation: '解説' },
    { id: 'q-none-1', subjectId: 'subj-done', unitId: 'u-none', type: '記述', difficulty: 2, question: '記述問題', answer: 'X', explanation: '解説' },
    { id: 'q-full-1', subjectId: 'subj-full', unitId: 'u-full-1', type: '○×', difficulty: 1, question: '江戸幕府は1603年。', answer: '○', explanation: '正しい' },
    { id: 'q-zero-1', subjectId: 'subj-zero', unitId: 'u-zero-1', type: '○×', difficulty: 1, question: '1+1=2', answer: '○', explanation: '正しい' }
  ];

  const initialStorage = {
    quizApp_history: JSON.stringify([
      { subjectId: 'subj-done', questionId: 'q-done-1', correct: true, type: '○×', timestamp: Date.now() },
      { subjectId: 'subj-done', questionId: 'q-prog-1', correct: false, type: '○×', timestamp: Date.now() },
      { subjectId: 'subj-full', questionId: 'q-full-1', correct: true, type: '○×', timestamp: Date.now() }
    ])
  };

  const env = createAppHarness({ subjects, questions, initialStorage });
  const { ctx, elements, tfButtonsMock } = env;
  await env.boot();

  // 1. 教科カード & 単元別完了率の3状態検証
  const gridHtml = elements.get('subjects-grid').innerHTML;
  assert(gridHtml.includes('subject-stat-comp is-completed') && gridHtml.includes('data-icon="check-badge"'), '100% 完了教科に .is-completed と check-badge が付くこと');
  assert(gridHtml.includes('subject-stat-comp is-in-progress') && gridHtml.includes('data-icon="progress-ring"'), '進行中教科に .is-in-progress と progress-ring が付くこと');
  assert(gridHtml.includes('subject-stat-comp is-unstudied') && gridHtml.includes('data-icon="circle-empty"'), '未着手教科に .is-unstudied と circle-empty が付くこと');
  assert(gridHtml.includes('unit-metric-comp is-completed'), '100% 完了単元に .unit-metric-comp.is-completed が付くこと');
  assert(gridHtml.includes('unit-metric-comp is-in-progress'), '進行中単元に .unit-metric-comp.is-in-progress が付くこと');
  assert(gridHtml.includes('unit-metric-comp is-unstudied'), '未着手単元に .unit-metric-comp.is-unstudied が付くこと');

  // 2. 出題設定モーダル #setup-unit-stats の完了率状態検証
  ctx.window.App.openSubjectSetup('subj-full');
  const setupStatsHtml = elements.get('setup-unit-stats').innerHTML;
  assert(setupStatsHtml.includes('setup-unit-comp is-completed') && setupStatsHtml.includes('data-icon="check-badge"'), '#setup-unit-stats に完了バッジが表示されること');

  // 3. 問題一覧 (.qlist-item と .qlist-type-badge.is-ox)
  ctx.window.App.openQuestionList();
  const qlistHtml = elements.get('qlist-container').innerHTML;
  assert(qlistHtml.includes('<div class="qlist-item '), '<div class="qlist-item " 契約が維持されていること');
  assert(qlistHtml.includes('qlist-type-badge is-ox') && qlistHtml.includes('data-icon="ox"'), '問題一覧の ○× バッジに is-ox と ox アイコンが付くこと');

  // 4. クイズ画面の ○× ボタン (.tf-btn--o / .tf-btn--x) と選択・正誤判定
  ctx.window.App.openSubjectSetup('subj-full');
  elements.get('setup-unit').value = 'u-full-1';
  ctx.window.App.startQuizFromSetup();
  const quizHtml = elements.get('quiz-area').innerHTML;
  assert(quizHtml.includes('question-type is-ox') && quizHtml.includes('data-icon="ox"'), 'クイズヘッダーの ○× タイプ表示に is-ox と ox アイコンが付くこと');
  assert(quizHtml.includes('tf-btn tf-btn--o') && quizHtml.includes('data-tf="○"') && quizHtml.includes('data-icon="ox-circle"'), '○ボタンに .tf-btn--o と ox-circle SVG があること');
  assert(quizHtml.includes('tf-btn tf-btn--x') && quizHtml.includes('data-tf="×"') && quizHtml.includes('data-icon="ox-cross"'), '×ボタンに .tf-btn--x と ox-cross SVG があること');
  assert(quizHtml.includes('aria-label="正しい（○）"') && quizHtml.includes('aria-label="誤り（×）"'), '○×ボタンに分かりやすい aria-label があること');
  assert(quizHtml.includes('onclick="App.selectTF(this)"'), 'onclick="App.selectTF(this)" が維持されていること');

  assert.strictEqual(tfButtonsMock.length, 2, '2つの .tf-btn が認識されること');
  ctx.window.App.selectTF(tfButtonsMock[0]);
  assert(tfButtonsMock[0].classList.contains('correct'), '正解の ○ ボタンに .correct クラスが付与されること');
});

test('style.css: SWARM worker-ui-icons セクション・Light/Dark 両テーマ定義・AAコントラスト・波括弧バランス・絵文字ゼロ', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert.strictEqual(css.match(FORBIDDEN_EMOJI_RE), null, 'style.css に禁止絵文字が含まれないこと');

  const marker = '/* === SWARM: worker-ui-icons === */';
  const idx = css.indexOf(marker);
  assert(idx !== -1, 'style.css に SWARM: worker-ui-icons セクションが存在すること');
  const section = css.slice(idx);

  assert(section.includes(':root, [data-theme="light"]'), 'Light テーマ用カスタムプロパティ定義があること');
  assert(section.includes('[data-theme="dark"]'), 'Dark テーマ用カスタムプロパティ定義があること');
  assert(section.includes('.tf-btn.tf-btn--o') && section.includes('.tf-btn.tf-btn--x'), '.tf-btn--o / .tf-btn--x スタイルが存在すること');
  assert(section.includes('.unit-metric-comp.is-completed') && section.includes('.unit-metric-comp.is-in-progress') && section.includes('.unit-metric-comp.is-unstudied'), '単元完了状態の3クラススタイルが存在すること');
  assert(section.includes('@media (prefers-reduced-motion: reduce)'), 'prefers-reduced-motion 対応が存在すること');

  let depth = 0;
  for (const ch of css) {
    if (ch === '{') depth++;
    else if (ch === '}') depth--;
    assert(depth >= 0, 'style.css で閉じ括弧が過剰でないこと');
  }
  assert.strictEqual(depth, 0, 'style.css の波括弧 {} が均衡していること');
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
  console.log(`\n=== UI Icons & Visibility Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
