#!/usr/bin/env node
/**
 * 教科タブ（教科カード・単元行・セットアップ画面）の「正答率」「完了率」区別明確化テスト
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
      addEventListener() {},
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
    'setup-favorites-only', 'setup-favorites-desc', 'setup-empty-warning', 'btn-start-quiz-setup',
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
      querySelector: (sel) => (sel === '.screen.active' ? elements.get('screen-home') : null),
      querySelectorAll: () => [],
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
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    }
  };
}

function stripTags(html) {
  return String(html || '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
}

function srgbToLin(c) {
  const v = c / 255;
  return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
}
function parseHexOrRgba(str, baseHex) {
  const s = String(str).trim();
  if (/^#[0-9a-fA-F]{6}$/.test(s)) return s.toUpperCase();
  const m = s.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([0-9.]+)\s*)?\)$/);
  if (!m) throw new Error(`Unsupported color: ${str}`);
  const r = Number(m[1]), g = Number(m[2]), b = Number(m[3]);
  const a = m[4] !== undefined ? Number(m[4]) : 1;
  const base = baseHex.replace('#', '');
  const br = parseInt(base.slice(0, 2), 16);
  const bg = parseInt(base.slice(2, 4), 16);
  const bb = parseInt(base.slice(4, 6), 16);
  return '#' + [
    Math.round(r * a + br * (1 - a)),
    Math.round(g * a + bg * (1 - a)),
    Math.round(b * a + bb * (1 - a))
  ].map(n => n.toString(16).padStart(2, '0')).join('').toUpperCase();
}
function contrastRatio(fg, bg, baseHex = '#FFFFFF') {
  const f = parseHexOrRgba(fg, baseHex);
  const b = parseHexOrRgba(bg, baseHex);
  const lum = (h) => {
    const x = h.replace('#', '');
    return 0.2126 * srgbToLin(parseInt(x.slice(0, 2), 16)) +
      0.7152 * srgbToLin(parseInt(x.slice(2, 4), 16)) +
      0.0722 * srgbToLin(parseInt(x.slice(4, 6), 16));
  };
  const l1 = lum(f);
  const l2 = lum(b);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

test('教科カード .subject-stats で正答率と完了率が明確なラベル・アイコン・未学習ハイフン表記で描画されること', async () => {
  const subjects = [
    {
      id: 'subj-prog',
      name: '進行中教科',
      category: '数学',
      units: [
        { id: 'u-1', name: '単元A' },
        { id: 'u-2', name: '単元B' }
      ]
    },
    {
      id: 'subj-zero-acc',
      name: '全問不正解教科',
      category: '英語',
      units: [{ id: 'u-za', name: '単元ZA' }]
    },
    {
      id: 'subj-unstudied',
      name: '未学習教科',
      category: '理科',
      units: [{ id: 'u-un', name: '未学習単元' }]
    }
  ];

  const questions = [
    { id: 'q-1', subjectId: 'subj-prog', unitId: 'u-1', type: '○×', difficulty: 1, question: 'Q1', answer: '○', explanation: 'E1' },
    { id: 'q-2', subjectId: 'subj-prog', unitId: 'u-2', type: '○×', difficulty: 1, question: 'Q2', answer: '○', explanation: 'E2' },
    { id: 'q-3', subjectId: 'subj-prog', unitId: 'u-2', type: '○×', difficulty: 1, question: 'Q3', answer: '○', explanation: 'E3' },
    { id: 'q-za', subjectId: 'subj-zero-acc', unitId: 'u-za', type: '○×', difficulty: 1, question: 'QZA', answer: '○', explanation: 'EZA' },
    { id: 'q-un', subjectId: 'subj-unstudied', unitId: 'u-un', type: '○×', difficulty: 1, question: 'QUN', answer: '○', explanation: 'EUN' }
  ];

  // subj-prog: q-1 正解, q-2 不正解 -> 正答率 50%, 完了率 67% (2/3問)
  // subj-zero-acc: q-za 不正解 -> 正答率 0% (試行あり), 完了率 100% (1/1問)
  // subj-unstudied: 試行なし -> 正答率 —, 完了率 0%
  const initialStorage = {
    quizApp_history: JSON.stringify([
      { subjectId: 'subj-prog', questionId: 'q-1', correct: true, timestamp: Date.now() },
      { subjectId: 'subj-prog', questionId: 'q-2', correct: false, timestamp: Date.now() },
      { subjectId: 'subj-zero-acc', questionId: 'q-za', correct: false, timestamp: Date.now() }
    ])
  };

  const env = createAppHarness({ subjects, questions, initialStorage });
  await env.boot();

  const gridHtml = env.elements.get('subjects-grid').innerHTML;
  assert.strictEqual(gridHtml.match(FORBIDDEN_EMOJI_RE), null, '描画HTMLに禁止絵文字/記号が含まれないこと');

  // 進行中教科のカード抽出
  const cards = gridHtml.split('<div class="card subject-card"').slice(1);
  assert.strictEqual(cards.length, 3, '3教科カードが描画されること');

  // 1. subj-prog: 正答率 50% (target), 完了率 67% (progress-ring)
  const progText = stripTags(cards[0]);
  assert(cards[0].includes('subject-stat-rate has-attempts') && cards[0].includes('data-icon="target"'), '試行あり教科の正答率に .has-attempts と target アイコンが付くこと');
  assert(progText.includes('正答率 50%'), `教科カードに「正答率 50%」と表示されること (actual: ${progText})`);
  assert(cards[0].includes('subject-stat-comp is-in-progress') && cards[0].includes('data-icon="progress-ring"'), '進行中教科の完了率に .is-in-progress と progress-ring が付くこと');
  assert(progText.includes('完了率 67%'), `教科カードに「完了率 67%」と表示されること (actual: ${progText})`);

  // 2. subj-zero-acc: 試行あり0%は「正答率 0%」、完了率は「完了率 100%」
  const zaText = stripTags(cards[1]);
  assert(cards[1].includes('subject-stat-rate has-attempts'), '0%正答でも試行ありなら .has-attempts であること');
  assert(zaText.includes('正答率 0%'), `全問不正解教科は「正答率 0%」であること (actual: ${zaText})`);
  assert(cards[1].includes('subject-stat-comp is-completed') && cards[1].includes('data-icon="check-badge"'), '完了教科に .is-completed と check-badge が付くこと');
  assert(zaText.includes('完了率 100%'), `全問回答済み教科は「完了率 100%」であること (actual: ${zaText})`);

  // 3. subj-unstudied: 試行0回は「正答率 —」、完了率は「完了率 0%」
  const unText = stripTags(cards[2]);
  assert(cards[2].includes('subject-stat-rate is-unstudied') && cards[2].includes('data-icon="target"'), '未学習教科の正答率に .is-unstudied と target が付くこと');
  assert(unText.includes('正答率 —'), `未学習教科の正答率は「正答率 —」であること (actual: ${unText})`);
  assert(cards[2].includes('subject-stat-comp is-unstudied') && cards[2].includes('data-icon="circle-empty"'), '未学習教科の完了率に .is-unstudied と circle-empty が付くこと');
  assert(unText.includes('完了率 0%'), `未学習教科の完了率は「完了率 0%」であること (actual: ${unText})`);
});

test('単元行 .unit-progress-item で正答率/完了率のラベル・アイコン・ロール別プログレスバーが正しく描画されること', async () => {
  const subjects = [
    {
      id: 'subj-1',
      name: 'テスト教科',
      category: '化学',
      units: [
        { id: 'u-done', name: '完了単元' },
        { id: 'u-prog', name: '進行単元' },
        { id: 'u-none', name: '未着手単元' }
      ]
    }
  ];
  const questions = [
    { id: 'q-d1', subjectId: 'subj-1', unitId: 'u-done', type: '○×', difficulty: 1, question: 'D1', answer: '○', explanation: 'E' },
    { id: 'q-p1', subjectId: 'subj-1', unitId: 'u-prog', type: '○×', difficulty: 1, question: 'P1', answer: '○', explanation: 'E' },
    { id: 'q-p2', subjectId: 'subj-1', unitId: 'u-prog', type: '○×', difficulty: 1, question: 'P2', answer: '○', explanation: 'E' },
    { id: 'q-n1', subjectId: 'subj-1', unitId: 'u-none', type: '○×', difficulty: 1, question: 'N1', answer: '○', explanation: 'E' }
  ];
  const initialStorage = {
    quizApp_history: JSON.stringify([
      { subjectId: 'subj-1', questionId: 'q-d1', correct: true, timestamp: Date.now() },
      { subjectId: 'subj-1', questionId: 'q-p1', correct: true, timestamp: Date.now() },
      { subjectId: 'subj-1', questionId: 'q-p1', correct: false, timestamp: Date.now() }
    ])
  };

  const env = createAppHarness({ subjects, questions, initialStorage });
  await env.boot();

  const gridHtml = env.elements.get('subjects-grid').innerHTML;
  const unitRows = gridHtml.split('<div class="unit-progress-item ').slice(1);
  assert.strictEqual(unitRows.length, 3, '3単元行が描画されること');

  // 単元1: u-done -> 正答率 100%, 完了率 100%
  const u1 = unitRows[0];
  assert(u1.includes('unit-metric-rate has-attempts') && u1.includes('data-icon="target"') && stripTags(u1).includes('正答率 100%'));
  assert(u1.includes('unit-metric-comp is-completed') && u1.includes('data-icon="check-badge"') && stripTags(u1).includes('完了率 100%'));
  assert(u1.includes('unit-progress-bars') && u1.includes('unit-progress-bar--rate has-attempts') && u1.includes('unit-progress-fill--rate" style="width:100%"'));
  assert(u1.includes('unit-progress-bar--comp is-completed') && u1.includes('unit-progress-fill--comp" style="width:100%"'));

  // 単元2: u-prog -> 正答率 50%, 完了率 50%
  const u2 = unitRows[1];
  assert(u2.includes('unit-metric-rate has-attempts') && stripTags(u2).includes('正答率 50%'));
  assert(u2.includes('unit-metric-comp is-in-progress') && u2.includes('data-icon="progress-ring"') && stripTags(u2).includes('完了率 50%'));
  assert(u2.includes('unit-progress-fill--rate" style="width:50%"'));
  assert(u2.includes('unit-progress-fill--comp" style="width:50%"'));

  // 単元3: u-none -> 正答率 —, 完了率 0%
  const u3 = unitRows[2];
  assert(u3.includes('unit-metric-rate is-unstudied') && stripTags(u3).includes('正答率 —'));
  assert(u3.includes('unit-metric-comp is-unstudied') && u3.includes('data-icon="circle-empty"') && stripTags(u3).includes('完了率 0%'));
  assert(u3.includes('unit-progress-bar--rate is-unstudied') && u3.includes('unit-progress-fill--rate" style="width:0%"'));
  assert(u3.includes('unit-progress-bar--comp is-unstudied') && u3.includes('unit-progress-fill--comp" style="width:0%"'));
});

test('セットアップ画面 #setup-unit-stats で全単元・個別単元（学習済み/未学習）の正答率と完了率が区別表示されること', async () => {
  const subjects = [
    {
      id: 'subj-setup',
      name: '設定テスト教科',
      category: '数学',
      units: [
        { id: 'u-studied', name: '学習済み単元' },
        { id: 'u-fresh', name: '未学習単元' }
      ]
    }
  ];
  const questions = [
    { id: 'qs-1', subjectId: 'subj-setup', unitId: 'u-studied', type: '○×', difficulty: 1, question: 'Q1', answer: '○', explanation: 'E' },
    { id: 'qs-2', subjectId: 'subj-setup', unitId: 'u-studied', type: '○×', difficulty: 1, question: 'Q2', answer: '○', explanation: 'E' },
    { id: 'qs-3', subjectId: 'subj-setup', unitId: 'u-fresh', type: '○×', difficulty: 1, question: 'Q3', answer: '○', explanation: 'E' }
  ];
  const initialStorage = {
    quizApp_history: JSON.stringify([
      { subjectId: 'subj-setup', questionId: 'qs-1', correct: true, timestamp: Date.now() },
      { subjectId: 'subj-setup', questionId: 'qs-2', correct: false, timestamp: Date.now() }
    ])
  };

  const env = createAppHarness({ subjects, questions, initialStorage });
  await env.boot();
  const { App } = env.ctx;

  // 全単元: 正答率 50%, 完了率 67% (2/3問)
  App.openSubjectSetup('subj-setup');
  let html = env.elements.get('setup-unit-stats').innerHTML;
  let text = stripTags(html);
  assert.strictEqual(html.match(FORBIDDEN_EMOJI_RE), null, '#setup-unit-stats に禁止絵文字が含まれないこと');
  assert(html.includes('setup-unit-rate has-attempts') && html.includes('data-icon="target"'), '#setup-unit-stats に .setup-unit-rate.has-attempts と target アイコンがあること');
  assert(text.includes('正答率 50%'), `全単元に「正答率 50%」が表示されること (actual: ${text})`);
  assert(html.includes('setup-unit-comp is-in-progress') && html.includes('data-icon="progress-ring"'), '#setup-unit-stats に .setup-unit-comp.is-in-progress と progress-ring があること');
  assert(text.includes('完了率 67%（2/3問）'), `全単元に「完了率 67%（2/3問）」が表示されること (actual: ${text})`);
  assert(html.includes('unit-progress-bar--rate has-attempts') && html.includes('unit-progress-fill--rate" style="width:50%"'));
  assert(html.includes('unit-progress-bar--comp is-in-progress') && html.includes('unit-progress-fill--comp" style="width:67%"'));

  // 学習済み単元に切替: 正答率 50%, 完了率 100% (2/2問)
  env.elements.get('setup-unit').value = 'u-studied';
  env.elements.get('setup-unit').onchange();
  html = env.elements.get('setup-unit-stats').innerHTML;
  text = stripTags(html);
  assert(html.includes('setup-unit-comp is-completed') && html.includes('data-icon="check-badge"'));
  assert(text.includes('完了率 100%（2/2問）'));

  // 未学習単元に切替: 正答率 —（未学習）, 完了率 0% (0/1問)
  env.elements.get('setup-unit').value = 'u-fresh';
  env.elements.get('setup-unit').onchange();
  html = env.elements.get('setup-unit-stats').innerHTML;
  text = stripTags(html);
  assert(html.includes('setup-unit-rate is-unstudied') && html.includes('data-icon="target"'));
  assert(text.includes('正答率 —（未学習）'), `未学習単元に「正答率 —（未学習）」が表示されること (actual: ${text})`);
  assert(html.includes('setup-unit-comp is-unstudied') && html.includes('data-icon="circle-empty"'));
  assert(text.includes('完了率 0%（0/1問）'));
  assert(html.includes('unit-progress-fill--rate" style="width:0%"'));
  assert(html.includes('unit-progress-fill--comp" style="width:0%"'));
});

test('style.css: SWARM worker-subjects-labels ブロック・Light/Dark AAコントラスト・モバイル対応・波括弧均衡・絵文字ゼロ', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert.strictEqual(css.match(FORBIDDEN_EMOJI_RE), null, 'style.css に禁止絵文字が含まれないこと');

  const marker = '/* === SWARM: worker-subjects-labels === */';
  const idx = css.indexOf(marker);
  assert(idx !== -1, 'style.css に SWARM: worker-subjects-labels ブロックが存在すること');
  const section = css.slice(idx);

  assert(section.includes(':root, [data-theme="light"]'), 'Light テーマ変数が定義されていること');
  assert(section.includes('[data-theme="dark"]'), 'Dark テーマ変数が定義されていること');
  assert(section.includes('.unit-progress-bars'), 'ロール別プログレスバーコンテナが存在すること');
  assert(section.includes('@media (max-width: 480px)'), 'スマホ幅（360px〜390px 含む <=480px）向けメディアクエリが存在すること');

  // CSS カスタムプロパティから Light / Dark のカラー値を抽出し WCAG AA コントラスト検証
  const lightBlockMatch = section.match(/:root,\s*\[data-theme="light"\]\s*\{([\s\S]*?)\}/);
  const darkBlockMatch = section.match(/\[data-theme="dark"\]\s*\{([\s\S]*?)\}/);
  assert(lightBlockMatch && darkBlockMatch, 'Light/Dark 変数ブロックを抽出できること');

  const parseVars = (block) => {
    const vars = {};
    const re = /(--[a-z0-9-]+)\s*:\s*([^;]+);/gi;
    let m;
    while ((m = re.exec(block)) !== null) {
      vars[m[1]] = m[2].trim();
    }
    return vars;
  };
  const lightVars = parseVars(lightBlockMatch[1]);
  const darkVars = parseVars(darkBlockMatch[1]);

  // Light AA (テキスト >= 4.5:1, バー >= 3:1)
  assert(contrastRatio(lightVars['--rate-active-text'], lightVars['--rate-active-bg'], '#FFFFFF') >= 4.5, 'Light rate-active text >= 4.5:1');
  assert(contrastRatio(lightVars['--rate-none-text'], lightVars['--rate-none-bg'], '#FFFFFF') >= 4.5, 'Light rate-none text >= 4.5:1');
  assert(contrastRatio(lightVars['--rate-bar-fill'], lightVars['--rate-bar-track'], '#FFFFFF') >= 3.0, 'Light rate bar >= 3.0:1');
  assert(contrastRatio(lightVars['--comp-bar-done-fill'], lightVars['--comp-bar-done-track'], '#FFFFFF') >= 3.0, 'Light comp-done bar >= 3.0:1');
  assert(contrastRatio(lightVars['--comp-bar-prog-fill'], lightVars['--comp-bar-prog-track'], '#FFFFFF') >= 3.0, 'Light comp-prog bar >= 3.0:1');

  // Dark AA (表面 #07142E 上でテキスト >= 4.5:1, バー >= 3:1)
  assert(contrastRatio(darkVars['--rate-active-text'], darkVars['--rate-active-bg'], '#07142E') >= 4.5, 'Dark rate-active text >= 4.5:1');
  assert(contrastRatio(darkVars['--rate-none-text'], darkVars['--rate-none-bg'], '#07142E') >= 4.5, 'Dark rate-none text >= 4.5:1');
  assert(contrastRatio(darkVars['--rate-bar-fill'], darkVars['--rate-bar-track'], '#07142E') >= 3.0, 'Dark rate bar >= 3.0:1');
  assert(contrastRatio(darkVars['--comp-bar-done-fill'], darkVars['--comp-bar-done-track'], '#07142E') >= 3.0, 'Dark comp-done bar >= 3.0:1');
  assert(contrastRatio(darkVars['--comp-bar-prog-fill'], darkVars['--comp-bar-prog-track'], '#07142E') >= 3.0, 'Dark comp-prog bar >= 3.0:1');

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
  console.log(`\n=== Subjects Labels Clarity Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
