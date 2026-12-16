#!/usr/bin/env node
/**
 * お気に入り・出題除外（Favorites & Exclude）ユニット・統合テスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');

let passed = 0;
let failed = 0;

const toPlain = (v) => JSON.parse(JSON.stringify(v));

const tests = [];
function test(name, fn) {
  tests.push({ name, fn });
}

function createHarness(options = {}) {
  const elements = new Map();
  const storageMap = new Map(Object.entries(options.initialStorage || {}));
  const windowListeners = new Map();
  const domContentLoadedHandlers = [];
  let currentNow = options.initialNow || new Date('2026-06-01T09:00:00Z').getTime();

  class FakeDate extends Date {
    constructor(...args) {
      if (args.length === 0) super(currentNow);
      else super(...args);
    }
    static now() {
      return currentNow;
    }
  }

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
      checked: undefined,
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
      dispatchEvent(evName, extra = {}) {
        (listeners.get(evName) || []).forEach(cb => cb({ preventDefault() {}, stopPropagation() {}, target: el, ...extra }));
      },
      appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
      replaceWith(newEl) {
        if (!this.parentNode) return;
        const idx = this.parentNode.children.indexOf(this);
        if (idx >= 0) {
          newEl.parentNode = this.parentNode;
          this.parentNode.children[idx] = newEl;
        }
      },
      cloneNode() {
        return makeEl(this.tagName, this.id, Array.from(this.classList._set || []));
      },
      querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
      querySelectorAll(sel) {
        if (sel === '.confirm-message' || sel === '.btn-confirm-ok' || sel === '.btn-confirm-cancel') {
          const cls = sel.slice(1);
          return this.children.filter(c => c.classList.contains(cls));
        }
        if (sel === '[data-qlist-filter]') {
          return this.children.filter(c => c.dataset && c.dataset.qlistFilter);
        }
        return [];
      },
      closest() { return null; },
      contains(other) { return other === this || this.children.includes(other); },
      scrollIntoView() {},
      focus() {},
      click() {
        if (typeof this.onclick === 'function') this.onclick();
        this.dispatchEvent('click');
      },
      get textContent() { return this._textContent; },
      set textContent(v) {
        this._textContent = String(v == null ? '' : v);
        this._rawInnerHTML = null;
      },
      get innerHTML() {
        if (this._rawInnerHTML !== null && this._rawInnerHTML !== undefined) return this._rawInnerHTML;
        return this._textContent
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;')
          .replace(/'/g, '&#39;');
      },
      set innerHTML(v) {
        this._rawInnerHTML = String(v == null ? '' : v);
        this._textContent = this._rawInnerHTML.replace(/<[^>]+>/g, '');
        if (id === 'quiz-area') {
          const favMatch = this._rawInnerHTML.match(/id="btn-quiz-favorite"[^>]*aria-pressed="(true|false)"[^>]*>([\s\S]*?)<\/button>/);
          if (favMatch) {
            const btn = makeEl('button', 'btn-quiz-favorite', favMatch[1] === 'true' ? ['btn-meta-toggle', 'is-active'] : ['btn-meta-toggle']);
            btn.setAttribute('aria-pressed', favMatch[1]);
            btn.innerHTML = favMatch[2];
          }
          const exclMatch = this._rawInnerHTML.match(/id="btn-quiz-exclude"[^>]*aria-pressed="(true|false)"[^>]*>([\s\S]*?)<\/button>/);
          if (exclMatch) {
            const btn = makeEl('button', 'btn-quiz-exclude', exclMatch[1] === 'true' ? ['btn-meta-toggle', 'is-active'] : ['btn-meta-toggle']);
            btn.setAttribute('aria-pressed', exclMatch[1]);
            btn.innerHTML = exclMatch[2];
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
    'qlist-stats', 'qlist-title', 'qlist-filter-bar', 'btn-qlist-edit',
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
  elements.get('setup-favorites-only').checked = false;

  const filterBar = elements.get('qlist-filter-bar');
  ['all', 'favorites', 'excluded'].forEach(mode => {
    const b = makeEl('button', '', mode === 'all' ? ['qlist-filter-btn', 'active'] : ['qlist-filter-btn']);
    b.dataset.qlistFilter = mode;
    b.setAttribute('aria-pressed', mode === 'all' ? 'true' : 'false');
    filterBar.appendChild(b);
  });

  const confirmModal = elements.get('modal-confirm');
  confirmModal.appendChild(makeEl('p', '', ['confirm-message']));
  confirmModal.appendChild(makeEl('button', '', ['btn-confirm-ok']));
  confirmModal.appendChild(makeEl('button', '', ['btn-confirm-cancel']));

  const mockSubjects = options.subjects || [
    { id: 'math1', name: '数学Ⅰ', category: '数学', units: [{ id: 'math1-u1', name: '数と式' }] },
    { id: 'kagaku', name: '化学', category: '理科', units: [{ id: 'kagaku-u1', name: '物質の構成' }] }
  ];
  const mockQuestions = options.questions || [
    { id: 'math1-q1', subjectId: 'math1', unitId: 'math1-u1', type: '選択', difficulty: 1, question: '数学問題 1', choices: ['A', 'B', 'C', 'D'], answer: 'A', explanation: '解説 1' },
    { id: 'math1-q2', subjectId: 'math1', unitId: 'math1-u1', type: '選択', difficulty: 1, question: '数学問題 2', choices: ['A', 'B', 'C', 'D'], answer: 'A', explanation: '解説 2' },
    { id: 'math1-q3', subjectId: 'math1', unitId: 'math1-u1', type: '選択', difficulty: 2, question: '数学問題 3', choices: ['A', 'B', 'C', 'D'], answer: 'A', explanation: '解説 3' },
    { id: 'math1-q4', subjectId: 'math1', unitId: 'math1-u1', type: '記述', difficulty: 2, question: '数学問題 4', answer: '42', explanation: '解説 4' },
    { id: 'kagaku-q1', subjectId: 'kagaku', unitId: 'kagaku-u1', type: '○×', difficulty: 1, question: '水はH2Oである。', answer: '○', explanation: '化学式はH2O' },
    { id: 'kagaku-q2', subjectId: 'kagaku', unitId: 'kagaku-u1', type: '○×', difficulty: 1, question: '酸素はO3である。', answer: '×', explanation: '酸素はO2' }
  ];

  const fetchMock = async (url) => {
    const clean = String(url).split('?')[0];
    if (clean === 'data/subjects.json') {
      return { ok: true, status: 200, json: async () => ({ subjects: mockSubjects }) };
    }
    if (clean === 'data/questions.json') {
      return { ok: true, status: 200, json: async () => ({ questions: mockQuestions }) };
    }
    return { ok: false, status: 404, json: async () => ({}) };
  };

  class FakeFileReader {
    readAsText(file) {
      if (this.onload) this.onload({ target: { result: file._content } });
    }
  }

  const sandbox = {
    console,
    Math,
    Date: FakeDate,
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
    FileReader: FakeFileReader,
    setTimeout: (fn) => { fn(); return 1; },
    clearTimeout: () => {},
    requestAnimationFrame: () => 1,
    performance: { now: () => currentNow },
    localStorage: {
      getItem: (k) => (storageMap.has(k) ? storageMap.get(k) : null),
      setItem: (k, v) => storageMap.set(k, String(v)),
      removeItem: (k) => storageMap.delete(k),
      clear: () => storageMap.clear()
    },
    fetch: fetchMock,
    document: {
      documentElement: { setAttribute() {}, getAttribute: () => 'dark' },
      body: makeEl('body'),
      hidden: false,
      createElement: (tag) => makeEl(tag),
      getElementById: (id) => elements.get(id) || null,
      querySelector: (sel) => {
        if (sel === '.screen.active') {
          for (const el of elements.values()) {
            if (el.classList.contains('screen') && el.classList.contains('active')) return el;
          }
          return elements.get('screen-home');
        }
        return null;
      },
      querySelectorAll: () => [],
      addEventListener: (ev, cb) => {
        if (ev === 'DOMContentLoaded') domContentLoadedHandlers.push(cb);
      }
    },
    addEventListener: (ev, cb) => {
      if (!windowListeners.has(ev)) windowListeners.set(ev, []);
      windowListeners.get(ev).push(cb);
    }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const ctx = vm.createContext(sandbox);
  for (const rel of ['modules/storage.js', 'modules/icons.js', 'modules/ui.js', 'modules/questionGenerator.js', 'script.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  const toasts = [];
  const origShowToast = ctx.UI.showToast;
  ctx.UI.showToast = (msg, type) => {
    toasts.push({ msg, type });
    return origShowToast(msg, type);
  };

  return {
    ctx,
    elements,
    storageMap,
    toasts,
    setNow(ts) { currentNow = ts; },
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    }
  };
}

// ---------------------------------------------------------------------------
// 1. Storage 永続化・エクスポート/インポート・後方互換・容量/削除
// ---------------------------------------------------------------------------
test('Storage: favorites/excluded CRUD・export/import・旧バックアップ互換・clearAllData・getStorageUsage', () => {
  const T0 = new Date('2026-07-01T10:00:00Z').getTime();
  const env = createHarness({ initialNow: T0 });
  const { Storage } = env.ctx;

  assert.deepStrictEqual(toPlain(Storage.getFavorites()), {});
  assert.deepStrictEqual(toPlain(Storage.getFavoriteIds()), []);
  assert.strictEqual(Storage.isFavorite('math1-q1'), false);

  assert.strictEqual(Storage.toggleFavorite('math1-q1', T0), true);
  assert.strictEqual(Storage.isFavorite('math1-q1'), true);
  assert.deepStrictEqual(toPlain(Storage.getFavoriteIds()), ['math1-q1']);
  assert.deepStrictEqual(toPlain(Storage.getFavorites()), { 'math1-q1': T0 });
  assert.strictEqual(JSON.parse(env.storageMap.get('quizApp_favorites'))['math1-q1'], T0);

  assert.strictEqual(Storage.setFavorite('math1-q2', true, T0 + 1000), true);
  assert.strictEqual(Storage.toggleFavorite('math1-q1'), false);
  assert.strictEqual(Storage.isFavorite('math1-q1'), false);
  assert.deepStrictEqual(toPlain(Storage.getFavoriteIds()), ['math1-q2']);

  assert.strictEqual(Storage.toggleExcluded('kagaku-q1', T0 + 2000), true);
  assert.strictEqual(Storage.isExcluded('kagaku-q1'), true);
  assert.deepStrictEqual(toPlain(Storage.getExcludedIds()), ['kagaku-q1']);
  assert.strictEqual(JSON.parse(env.storageMap.get('quizApp_excluded'))['kagaku-q1'], T0 + 2000);
  assert.strictEqual(Storage.setExcluded('kagaku-q1', false), false);
  assert.strictEqual(Storage.isExcluded('kagaku-q1'), false);

  // export & import
  Storage.setFavorite('math1-q1', true, T0);
  Storage.setExcluded('math1-q3', true, T0 + 500);
  const exported = toPlain(Storage.exportData());
  assert.deepStrictEqual(exported.favorites, { 'math1-q2': T0 + 1000, 'math1-q1': T0 });
  assert.deepStrictEqual(exported.excluded, { 'math1-q3': T0 + 500 });

  const usageBeforeClear = Storage.getStorageUsage();
  assert(usageBeforeClear.bytes > 0, 'getStorageUsage は使用バイト数を返す');

  Storage.clearAllData();
  assert.strictEqual(env.storageMap.has('quizApp_favorites'), false);
  assert.strictEqual(env.storageMap.has('quizApp_excluded'), false);
  assert.deepStrictEqual(toPlain(Storage.getFavorites()), {});
  assert.deepStrictEqual(toPlain(Storage.getExcluded()), {});

  // 旧バックアップ（favorites / excluded 省略）でも安全にインポート可能
  const legacyBackup = {
    history: [{ subjectId: 'math1', questionId: 'math1-q1', correct: true, timestamp: T0 }],
    settings: { theme: 'light', questionCount: 15, showExplanation: true, fontSize: 'medium' }
  };
  assert.strictEqual(Storage.importData(legacyBackup), true);
  assert.strictEqual(Storage.getHistory().length, 1);
  assert.deepStrictEqual(toPlain(Storage.getFavorites()), {});
  assert.deepStrictEqual(toPlain(Storage.getExcluded()), {});

  // 新バックアップの復元
  assert.strictEqual(Storage.importData(exported), true);
  assert.strictEqual(Storage.isFavorite('math1-q1'), true);
  assert.strictEqual(Storage.isFavorite('math1-q2'), true);
  assert.strictEqual(Storage.isExcluded('math1-q3'), true);
});

// ---------------------------------------------------------------------------
// 2. クイズ画面のワンタップトグル
// ---------------------------------------------------------------------------
test('クイズ画面: renderQuestion の .question-meta-row 内ボタンでお気に入り/除外を即座に切替・解除できる', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  App.startQuiz('kagaku', 'all', 'all', 'all', null, 1);
  const html = env.elements.get('quiz-area').innerHTML;
  assert(html.includes('id="btn-quiz-favorite"'), '#btn-quiz-favorite が描画される');
  assert(html.includes('id="btn-quiz-exclude"'), '#btn-quiz-exclude が描画される');
  assert(html.indexOf('btn-quiz-favorite') < html.indexOf('question-text'), 'ボタンは .question-text より前の .question-meta-row 内に配置される');

  // お気に入り ON / OFF
  assert.strictEqual(App.toggleCurrentFavorite(), true);
  let favBtn = env.elements.get('btn-quiz-favorite');
  assert.strictEqual(favBtn.getAttribute('aria-pressed'), 'true');
  assert.strictEqual(favBtn.classList.contains('is-active'), true);
  assert.strictEqual(Storage.getFavoriteIds().length, 1);

  assert.strictEqual(App.toggleCurrentFavorite(), false);
  assert.strictEqual(favBtn.getAttribute('aria-pressed'), 'false');
  assert.strictEqual(favBtn.classList.contains('is-active'), false);
  assert.strictEqual(Storage.getFavoriteIds().length, 0);

  // 出題除外 ON / OFF
  assert.strictEqual(App.toggleCurrentExclude(), true);
  const exclBtn = env.elements.get('btn-quiz-exclude');
  assert.strictEqual(exclBtn.getAttribute('aria-pressed'), 'true');
  assert.strictEqual(exclBtn.classList.contains('is-active'), true);
  assert.strictEqual(Storage.getExcludedIds().length, 1);

  assert.strictEqual(App.toggleCurrentExclude(), false);
  assert.strictEqual(exclBtn.getAttribute('aria-pressed'), 'false');
  assert.strictEqual(Storage.getExcludedIds().length, 0);
  assert(env.toasts.length >= 4, 'トーストフィードバックが通知される');
});

// ---------------------------------------------------------------------------
// 3. 問題一覧フィルタ・除外識別・ワンタップ切替・長押し正解表示維持
// ---------------------------------------------------------------------------
test('問題一覧: フィルタバーカウント・除外済み(.is-excluded + 除外中バッジ)・ワンタップ解除・長押し表示維持', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  Storage.setFavorite('math1-q1', true);
  Storage.setExcluded('math1-q3', true);

  App.openSubjectSetup('math1');
  // デフォルトの getFilteredSetupPool は除外問題を除外する
  assert.strictEqual(App.getFilteredSetupPool().length, 3);
  assert.strictEqual(App.getFilteredSetupPool({ includeExcluded: true }).length, 4);

  App.openQuestionList();
  const filterBtns = env.elements.get('qlist-filter-bar').querySelectorAll('[data-qlist-filter]');
  assert.strictEqual(filterBtns[0].textContent, 'すべて (4)');
  assert.strictEqual(filterBtns[1].textContent.trim(), 'お気に入り (1)');
  assert(filterBtns[1].innerHTML.includes('<svg') && filterBtns[1].innerHTML.includes('data-icon="star"'));
  assert.strictEqual(filterBtns[2].textContent.trim(), '除外済み (1)');
  assert(filterBtns[2].innerHTML.includes('<svg') && filterBtns[2].innerHTML.includes('data-icon="ban"'));

  const qlistHtmlAll = env.elements.get('qlist-container').innerHTML;
  assert(qlistHtmlAll.includes('is-excluded'), '除外済み問題に .is-excluded が付与される');
  assert(qlistHtmlAll.includes('除外中'), '除外中バッジが表示される');
  assert(qlistHtmlAll.includes("App.toggleQuestionFavorite('math1-q1')"), '一覧内お気に入りボタンがある');
  assert(qlistHtmlAll.includes("App.toggleQuestionExclude('math1-q3')"), '一覧内除外解除ボタンがある');
  assert(qlistHtmlAll.includes('qlist-reveal-trigger'), '長押し正解表示トリガーが維持される');

  // 除外済みタブへ切り替え -> math1-q3 のみ表示 -> ワンタップ解除で 0 件に更新
  App.setQlistFilter('excluded');
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 1 問');
  assert.strictEqual(App.toggleQuestionExclude('math1-q3'), false);
  assert.strictEqual(Storage.isExcluded('math1-q3'), false);
  assert.strictEqual(filterBtns[2].textContent.trim(), '除外済み (0)');
  assert(filterBtns[2].innerHTML.includes('<svg') && filterBtns[2].innerHTML.includes('data-icon="ban"'));
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 0 問');

  // お気に入りタブへ切り替え
  App.setQlistFilter('favorites');
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 1 問');
  assert(env.elements.get('qlist-container').innerHTML.includes('数学問題 1'));

  // 編集モードと長押し表示が壊れていないこと
  App.setQlistFilter('all');
  App.toggleQuestionEditMode();
  const editHtml = env.elements.get('qlist-container').innerHTML;
  assert(editHtml.includes('btn-delete-question') && editHtml.includes('btn-edit-question'), '編集モードの編集/削除ボタンも共存する');
  assert(editHtml.includes('btn-qlist-favorite') && editHtml.includes('btn-qlist-exclude'), '編集モード中もお気に入り/除外ボタンがある');

  // 長押しイベント委譲テスト
  const qlistContainer = env.elements.get('qlist-container');
  let revealed = false;
  const fakeBox = {
    classList: { toggle: (cls, f) => { if (cls === 'is-revealed') revealed = Boolean(f); } },
    setAttribute() {},
    querySelector: () => null,
    contains: () => true
  };
  qlistContainer.children.push(fakeBox);
  qlistContainer.dispatchEvent('pointerdown', {
    pointerType: 'touch',
    pointerId: 1,
    target: { closest: (sel) => (sel === '.qlist-answer' ? fakeBox : null) }
  });
  assert.strictEqual(revealed, true, 'pointerdown で正解が表示される');
  qlistContainer.dispatchEvent('pointerup', { pointerId: 1 });
  assert.strictEqual(revealed, false, 'pointerup で正解が再び隠れる');

  // #setup-favorites-only がONでも ignoreFavoritesOnly: true & includeExcluded: true で全件取得できる
  App.setSetupFavoritesOnly(true);
  assert.strictEqual(App.getFilteredSetupPool().length, 1);
  assert.strictEqual(App.getFilteredSetupPool({ includeExcluded: true, ignoreFavoritesOnly: true }).length, 4);
  App.setSetupFavoritesOnly(false);
});

// ---------------------------------------------------------------------------
// 4. 教科カードお気に入り出題・セットアップお気に入りのみ・全出題経路の除外フィルタ
// ---------------------------------------------------------------------------
test('教科カードお気に入り出題・セットアップお気に入りのみトグル・全出題経路から除外問題を排除', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage, UI } = env.ctx;

  Storage.setFavorite('math1-q1', true);
  Storage.setFavorite('math1-q2', true);
  Storage.setFavorite('math1-q3', true);
  Storage.setExcluded('math1-q2', true); // お気に入りかつ除外 -> アクティブお気に入りは q1, q3 の2問

  App.filterCategory(null);
  const gridHtml = env.elements.get('subjects-grid').innerHTML;
  assert(gridHtml.includes('<svg') && gridHtml.includes('data-icon="star"') && gridHtml.includes('2問'), '教科カードにアクティブお気に入り数が表示される');
  assert(gridHtml.includes("event.stopPropagation();App.startFavoriteQuiz('math1')"), '教科カードにワンタップお気に入り出題ボタンがある');

  // startFavoriteQuiz: お気に入りのみかつ非除外のみ出題
  assert.strictEqual(App.startFavoriteQuiz('math1'), true);
  assert.strictEqual(UI.isQuizActive(), true);
  const favQuizIds = [];
  for (let i = 0; i < 2; i++) {
    const html = env.elements.get('quiz-area').innerHTML;
    if (html.includes('数学問題 1')) favQuizIds.push('math1-q1');
    if (html.includes('数学問題 2')) favQuizIds.push('math1-q2');
    if (html.includes('数学問題 3')) favQuizIds.push('math1-q3');
    if (i === 0) App.nextQuestion();
  }
  assert.strictEqual(favQuizIds.includes('math1-q2'), false, '除外問題 math1-q2 はお気に入り出題にも出ない');
  assert.deepStrictEqual(favQuizIds.sort(), ['math1-q1', 'math1-q3']);
  UI.setQuizActive(false);

  // セットアップモーダルの「お気に入りのみ出題」トグルと再オープン時のリセット
  App.openSubjectSetup('math1');
  assert.strictEqual(env.elements.get('setup-favorites-only').checked, false);
  assert.strictEqual(env.elements.get('summary-count').textContent, '3問'); // q1, q3, q4 (q2除外)

  App.setSetupFavoritesOnly(true);
  assert.strictEqual(env.elements.get('setup-favorites-only').checked, true);
  assert.strictEqual(env.elements.get('summary-count').textContent, '2問'); // q1, q3

  // 再オープンでクリーンにリセット
  App.openSubjectSetup('math1');
  assert.strictEqual(env.elements.get('setup-favorites-only').checked, false);
  assert.strictEqual(env.elements.get('summary-count').textContent, '3問');

  // 間違い復習カウント & 復習モーダル & startWrongReview から除外問題を除外
  Storage.addWrongAnswer('math1-q1', 'math1');
  Storage.addWrongAnswer('math1-q2', 'math1'); // 除外済み
  App.openWrongReviewModal();
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '1問');
  const reviewHtml = env.elements.get('wrong-review-list').innerHTML;
  assert(reviewHtml.includes('1問'), '間違い復習モーダルの件数から除外問題が除かれる');
  App.startWrongReview('math1');
  assert(env.elements.get('quiz-area').innerHTML.includes('数学問題 1'), 'startWrongReview は非除外問題のみ出題');
  assert.strictEqual(env.elements.get('quiz-area').innerHTML.includes('数学問題 2'), false);
  UI.setQuizActive(false);

  // SRS 期限到来の問題であっても除外されていれば startQuiz / quickStartMixed に絶対に入らない
  Storage.recordSrsResult('kagaku-q1', 'kagaku', false, new Date('2026-05-01T00:00:00Z').getTime());
  Storage.setExcluded('kagaku-q1', true);
  App.quickStartSubject('kagaku');
  assert(env.elements.get('quiz-area').innerHTML.includes('酸素はO3である。'));
  assert.strictEqual(env.elements.get('quiz-area').innerHTML.includes('水はH2Oである。'), false);

  // quickStartMixed でも除外問題が出ないこと
  UI.setQuizActive(false);
  Storage.setExcluded('math1-q1', true);
  Storage.setExcluded('math1-q3', true);
  Storage.setExcluded('math1-q4', true);
  App.quickStartMixed();
  const mixedHtml = env.elements.get('quiz-area').innerHTML;
  assert(mixedHtml.includes('酸素はO3である。'), 'quickStartMixed は残る非除外問題を出題する');
  assert.strictEqual(mixedHtml.includes('水はH2Oである。'), false);
  assert.strictEqual(mixedHtml.includes('数学問題 1'), false);
  UI.setQuizActive(false);
  Storage.setExcluded('math1-q1', false);
  Storage.setExcluded('math1-q3', false);
  Storage.setExcluded('math1-q4', false);
  App.quickStartSubject('kagaku');

  // 結果からの retryQuiz / retryWrong でも除外問題が弾かれる
  // kagaku-q2 を不正解にしてから除外する
  App.selectTF({ classList: makeBtnClassList(), dataset: { tf: '○' } });
  Storage.setExcluded('kagaku-q2', true);
  App.retryWrong();
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, '出題除外されていない問題がありません');
  App.retryQuiz();
  assert.strictEqual(UI.isQuizActive(), false, 'すべて除外された retryQuiz は空クイズに入らない');
});

function makeBtnClassList() {
  const s = new Set();
  return {
    add: (c) => s.add(c),
    remove: (...cs) => cs.forEach(c => s.delete(c)),
    contains: (c) => s.has(c)
  };
}

// ---------------------------------------------------------------------------
// 5. エッジケース（0件お気に入り・全件除外）およびHTML/CSSガード
// ---------------------------------------------------------------------------
test('エッジケース: 0件お気に入り・全件除外時に空クイズへ入らずエラーも出さず日本語通知', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage, UI } = env.ctx;

  // kagaku はお気に入り 0 件
  assert.strictEqual(App.startFavoriteQuiz('kagaku'), false);
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, 'お気に入り問題がありません');

  // お気に入り登録後に全件除外した場合
  Storage.setFavorite('kagaku-q1', true);
  Storage.setExcluded('kagaku-q1', true);
  assert.strictEqual(App.startFavoriteQuiz('kagaku'), false);
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, '出題除外されていないお気に入り問題がありません');

  // 教科の全問題が除外された状態で startQuiz / quickStartSubject / quickStartMixed / startQuizFromSetup
  Storage.setExcluded('kagaku-q2', true);
  App.startQuiz('kagaku', 'all', 'all', 'all');
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, '出題除外されていない問題がありません');

  App.quickStartSubject('kagaku');
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, '出題除外されていない問題がありません');

  App.openSubjectSetup('kagaku');
  App.startQuizFromSetup();
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, '出題除外されていない問題がありません');

  // 全教科の全問題が除外された状態で quickStartMixed()
  ['math1-q1', 'math1-q2', 'math1-q3', 'math1-q4'].forEach(id => Storage.setExcluded(id, true));
  App.quickStartMixed();
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.toasts[env.toasts.length - 1].msg, '出題除外されていない問題がありません');

  // HTML・CSS スコープ確認
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  assert(html.includes('id="setup-favorites-only"'), 'index.html に #setup-favorites-only がある');
  assert(html.includes('id="qlist-filter-bar"'), 'index.html に #qlist-filter-bar がある');
  assert(html.includes('id="setup-count-num"'), '#modal-subject-setup の出題数設定が維持されている');
  assert(!html.includes('id="setting-count-num"'), '#screen-settings の出題数設定が削除されている');

  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert(css.includes('/* === SWARM: worker-favorites-exclude === */'), 'style.css 末尾に専用CSSブロックがある');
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
  console.log(`\n=== Favorites & Exclude Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
