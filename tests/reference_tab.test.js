#!/usr/bin/env node
/**
 * Reference Tab ("公式・解法・暗記まとめ") ユニット・統合テスト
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

function loadAllRealQuestions() {
  const dataDir = path.join(REPO_ROOT, 'data');
  const files = fs.readdirSync(dataDir)
    .filter(f => f.startsWith('questions') && f.endsWith('.json'))
    .sort();
  const questions = [];
  const seen = new Set();
  for (const f of files) {
    const parsed = JSON.parse(fs.readFileSync(path.join(dataDir, f), 'utf8'));
    for (const q of parsed.questions || []) {
      if (q && q.id && !seen.has(q.id)) {
        seen.add(q.id);
        questions.push(q);
      }
    }
  }
  return questions;
}

function createHarness(options = {}) {
  const elements = new Map();
  const storageMap = new Map(Object.entries(options.initialStorage || {}));
  const domContentLoadedHandlers = [];
  const currentNow = options.initialNow || new Date('2026-06-01T09:00:00Z').getTime();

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
      _rawInnerHTML: '',
      _textContent: '',
      setAttribute(k, v) {
        this.attributes[k] = String(v);
        if (k === 'hidden') this.hidden = true;
      },
      removeAttribute(k) {
        delete this.attributes[k];
        if (k === 'hidden') this.hidden = false;
      },
      getAttribute(k) {
        return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null;
      },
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
        return [];
      },
      closest() { return null; },
      contains(other) { return other === this || this.children.includes(other); },
      scrollIntoView() {},
      scrollTo() {},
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
          .replace(/'/g, '&#039;');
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
    'storage-usage', 'toggle-explanation', 'toggle-theme',
    'gen-subject', 'gen-unit', 'file-drop-zone', 'quick-start-subjects', 'qlist-container',
    'qlist-stats', 'qlist-title', 'qlist-filter-bar', 'btn-qlist-edit',
    'summary-count', 'summary-quiz-count', 'summary-type', 'summary-diff',
    'summary-diff-item', 'summary-dir', 'summary-dir-item', 'summary-range', 'summary-range-item',
    'setup-subject-title', 'setup-unit', 'setup-count-num', 'setup-count-range',
    'setup-favorites-only', 'setup-favorites-desc',
    'setup-diff-group-container', 'setup-direction-group-container', 'setup-range-group-container',
    'setup-unit-stats', 'btn-vocab-list',
    'screen-home', 'screen-subjects', 'screen-reference', 'screen-quiz', 'screen-results', 'screen-settings',
    'ref-category-tabs', 'ref-search-input', 'ref-search-clear', 'ref-result-count',
    'ref-workspace', 'ref-card-list', 'ref-detail-pane',
    'modal-confirm', 'modal-wrong-review', 'modal-quick-start', 'modal-question-list', 'modal-subject-setup',
    'result-circle', 'result-score', 'result-total', 'result-correct', 'result-incorrect', 'result-review-list',
    'nav-quiz'
  ];
  staticIds.forEach(id => makeEl('div', id));
  elements.get('screen-home').classList.add('screen', 'active');
  const navQuiz = elements.get('nav-quiz');
  navQuiz.dataset.nav = 'quiz';
  navQuiz.hidden = true;
  navQuiz.setAttribute('hidden', '');
  navQuiz.setAttribute('aria-hidden', 'true');

  const navHome = makeEl('button', '', ['nav-item', 'active']);
  navHome.dataset.nav = 'home';
  const navSubjects = makeEl('button', '', ['nav-item']);
  navSubjects.dataset.nav = 'subjects';
  const navRef = makeEl('button', '', ['nav-item']);
  navRef.dataset.nav = 'reference';
  const navSettings = makeEl('button', '', ['nav-item']);
  navSettings.dataset.nav = 'settings';
  const navItems = [navHome, navSubjects, navRef, navQuiz, navSettings];

  const subjectsJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/subjects.json'), 'utf8'));
  const referencesJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
  const realQuestions = options.questions || loadAllRealQuestions();

  const fetchMock = async (url) => {
    const clean = String(url).split('?')[0];
    if (clean === 'data/subjects.json') {
      return { ok: true, status: 200, json: async () => subjectsJson };
    }
    if (clean === 'data/questions.json') {
      return { ok: true, status: 200, json: async () => ({ questions: realQuestions }) };
    }
    if (clean === 'data/references.json') {
      return { ok: true, status: 200, json: async () => referencesJson };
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
    Symbols: options.symbolsMock || undefined,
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
        if (sel === '[data-nav="quiz"]') return navQuiz;
        return null;
      },
      querySelectorAll: (sel) => {
        if (sel === '[data-nav]') return navItems;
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
  for (const rel of ['modules/storage.js', 'modules/ui.js', 'modules/questionGenerator.js', 'modules/reference.js', 'script.js']) {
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
    toasts,
    navItems,
    navQuiz,
    navRef,
    referencesJson,
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    }
  };
}

// ---------------------------------------------------------------------------
// 1. HTML / CSS / UI ナビゲーション配線チェック (#nav-quiz 可視性非干渉)
// ---------------------------------------------------------------------------
test('HTML/CSS/UI: まとめタブ配線と #nav-quiz 非表示ルール維持', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  assert(html.includes('data-nav="reference"'), 'index.html に data-nav="reference" ボタンがある');
  assert(html.includes('>まとめ<'), 'index.html に まとめ ラベルがある');
  assert(html.includes('id="screen-reference"'), 'index.html に #screen-reference がある');
  assert(html.includes('src="modules/reference.js?v=1"'), 'index.html が modules/reference.js を読み込む');
  assert(/id="nav-quiz"[^>]*hidden[^>]*aria-hidden="true"/.test(html), '#nav-quiz は初期状態で hidden + aria-hidden="true"');

  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert(css.includes('/* === SWARM: worker-reference-tab === */'), 'style.css に専用CSSブロックがある');
  assert(css.includes('@media (prefers-reduced-motion: reduce)'), 'style.css に prefers-reduced-motion 対応がある');
});

// ---------------------------------------------------------------------------
// 2. データ読み込み・4カテゴリ網羅・正式記号表記・検索/フィルタ動作
// ---------------------------------------------------------------------------
test('Reference: 4分野網羅・カテゴリ切替・キーワード検索（H2O/x^2正規化検索含む）・詳細描画', async () => {
  let formatCalled = 0;
  const env = createHarness({
    symbolsMock: {
      formatMathChem: (s) => {
        formatCalled++;
        return s;
      }
    }
  });
  await env.boot();

  const { Reference, UI, App } = env.ctx;

  // 初期画面では #nav-quiz は非表示のまま
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.navQuiz.hidden, true);
  assert.strictEqual(env.navQuiz.getAttribute('aria-hidden'), 'true');

  // reference タブへ遷移しても #nav-quiz は非表示のまま
  UI.navigateTo('reference');
  App.onNavigate('reference');
  assert.strictEqual(UI.currentScreen(), 'reference');
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.navQuiz.hidden, true);

  // 4カテゴリ網羅確認
  const allItems = Reference.getAllItems();
  assert(allItems.length >= 20, `20件以上のまとめ項目がある (got ${allItems.length})`);
  for (const cat of ['math', 'english', 'japanese', 'chemistry']) {
    const sub = allItems.filter(it => it.category === cat);
    assert(sub.length >= 5, `カテゴリ ${cat} に5件以上ある (got ${sub.length})`);
  }

  // Symbols.formatMathChem がロードされていれば経由すること
  assert(formatCalled > 0, 'window.Symbols.formatMathChem が呼ばれている');

  // カテゴリ切替 (chemistry)
  Reference.selectCategory('chemistry');
  const chemItems = Reference.getFilteredItems();
  assert(chemItems.length >= 5 && chemItems.every(it => it.category === 'chemistry'));
  const detailHtml = env.elements.get('ref-detail-pane').innerHTML;
  assert(detailHtml.includes('この内容の問題を解く'), '詳細パネルに「この内容の問題を解く」ボタンがある');

  // キーワード検索（ASCII入力 H2O で H₂O を含む化学項目がヒットすること）
  Reference.selectCategory('all');
  Reference.setSearchQuery('H2O');
  const h2oHits = Reference.getFilteredItems();
  assert(h2oHits.length >= 1, 'H2O 検索で化学項目がヒットする');

  // 該当なし検索で空状態カードが出る
  Reference.setSearchQuery('存在しない謎キーワードXYZ999');
  assert.strictEqual(Reference.getFilteredItems().length, 0);
  assert(env.elements.get('ref-card-list').innerHTML.includes('該当するまとめが見つかりません'));

  Reference.resetFilters();
  assert.strictEqual(Reference.getFilteredItems().length, allItems.length);
});

// ---------------------------------------------------------------------------
// 3. 「この内容の問題を解く」ワンタップ出題・除外フィルタ・全件除外エッジケース
// ---------------------------------------------------------------------------
test('App.startReferenceQuiz: 関連問題の通常クイズ起動・除外フィルタ・全件除外時の安全停止', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Reference, Storage, UI } = env.ctx;

  const targetItem = Reference.getAllItems().find(it => it.id === 'chem-neutralization');
  assert(targetItem && targetItem.questionIds.length >= 5);

  const initialCount = Reference.getActiveQuestionCount(targetItem);
  assert.strictEqual(initialCount, targetItem.questionIds.length);

  // 1問を除外するとアクティブカウントが1減る
  const firstQid = targetItem.questionIds[0];
  Storage.setExcluded(firstQid, true);
  assert.strictEqual(Reference.getActiveQuestionCount(targetItem), initialCount - 1);

  // 「この内容の問題を解く」を起動
  const started = Reference.launchQuiz(targetItem.id);
  assert.strictEqual(started, true);
  assert.strictEqual(UI.isQuizActive(), true);
  assert.strictEqual(UI.currentScreen(), 'quiz');
  assert.strictEqual(env.navQuiz.hidden, false);

  const quizHtml = env.elements.get('quiz-area').innerHTML;
  assert(quizHtml.includes('btn-quiz-favorite') && quizHtml.includes('btn-quiz-exclude'), 'クイズ画面のお気に入り/除外ボタンが機能する');
  assert(quizHtml.includes('btn-quiz-hint'), 'クイズ画面のヒントボタンが機能する');

  // すべて除外した状態では空クイズに入らず日本語トーストを表示して false を返す
  UI.setQuizActive(false);
  targetItem.questionIds.forEach(id => Storage.setExcluded(id, true));
  assert.strictEqual(Reference.getActiveQuestionCount(targetItem), 0);

  const blocked = App.startReferenceQuiz(targetItem);
  assert.strictEqual(blocked, false);
  assert.strictEqual(UI.isQuizActive(), false);
  assert.strictEqual(env.navQuiz.hidden, true);
  const lastToast = env.toasts[env.toasts.length - 1];
  assert(lastToast && lastToast.msg.includes('除外'), `全件除外時の日本語トーストが通知される (got ${lastToast && lastToast.msg})`);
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
  console.log(`\n=== Reference Tab Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
