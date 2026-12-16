#!/usr/bin/env node
/**
 * #nav-quiz 可視性制御 & テーマ表記 (Light / Dark) ユニット・統合テスト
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

function makeSampleQuestions() {
  return [
    {
      id: 'math1-q1',
      subjectId: 'math1',
      unitId: 'quad',
      type: '選択',
      difficulty: 1,
      question: 'x² - 4 = 0 の正の解は？',
      choices: ['1', '2', '3', '4'],
      answer: '2',
      hint: 'x² = 4 を解く',
      explanation: 'x = ±2 より正の解は 2。'
    },
    {
      id: 'math1-q2',
      subjectId: 'math1',
      unitId: 'quad',
      type: '記述',
      difficulty: 2,
      question: '2 + 3 = ?',
      answer: '5',
      hint: '足し算',
      explanation: '2 + 3 = 5。'
    },
    {
      id: 'kagaku-q1',
      subjectId: 'kagaku',
      unitId: 'mol',
      type: '○×',
      difficulty: 1,
      question: '水の化学式は H₂O である。',
      answer: '○',
      hint: '水素2つと酸素1つ',
      explanation: '正しい。'
    }
  ];
}

function createHarness(options = {}) {
  const elements = new Map();
  const storageMap = new Map(Object.entries(options.initialStorage || {}));
  const domContentLoadedHandlers = [];
  const windowListeners = new Map();
  const docListeners = new Map();

  let currentLocation = {
    pathname: '/index.html',
    search: options.initialSearch || '',
    hash: options.initialHash || ''
  };
  let replacedUrls = [];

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
        const cloned = makeEl(this.tagName, this.id, Array.from(this.classList._set || []));
        cloned.attributes = { ...this.attributes };
        return cloned;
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
        return this._rawInnerHTML !== null ? this._rawInnerHTML : this._textContent;
      },
      set innerHTML(v) {
        this._rawInnerHTML = String(v == null ? '' : v);
        this._textContent = this._rawInnerHTML;
      }
    };
    if (id) elements.set(id, el);
    return el;
  }

  for (const s of ['home', 'subjects', 'reference', 'quiz', 'results', 'settings']) {
    const cls = s === 'home' ? ['screen', 'active'] : ['screen'];
    const scr = makeEl('section', 'screen-' + s, cls);
    if (s !== 'home') {
      scr.hidden = true;
      scr.setAttribute('hidden', '');
      scr.setAttribute('aria-hidden', 'true');
    }
  }

  const staticIds = [
    'wrong-count-label', 'wrong-review-list', 'recent-list', 'subject-accuracy-list',
    'subjects-grid', 'category-filter', 'stat-total', 'stat-correct', 'stat-rate', 'stat-streak',
    'quiz-area', 'quiz-feedback', 'quiz-actions', 'quiz-progress-fill', 'quiz-progress-text',
    'quiz-subject-name', 'quiz-unit-name', 'btn-next-question', 'toast-container',
    'storage-usage', 'toggle-explanation', 'toggle-theme',
    'gen-subject', 'gen-unit', 'file-drop-zone', 'quick-start-subjects', 'qlist-container',
    'qlist-stats', 'qlist-title', 'qlist-filter-bar', 'qlist-search', 'qlist-unit-filter',
    'api-key-status', 'firebase-status', 'syncStatus',
    'modal-subject-setup', 'modal-question-list', 'modal-quick-start', 'modal-wrong-review',
    'setup-unit', 'setup-subject-title', 'setup-count-num', 'setup-count-slider',
    'summary-count', 'setup-favorites-only', 'setup-favorites-count',
    'ref-category-tabs', 'ref-search-input', 'ref-search-clear', 'ref-result-count',
    'ref-workspace', 'ref-card-list', 'ref-detail-pane',
    'result-circle', 'result-score', 'result-total', 'result-correct', 'result-incorrect', 'result-review-list',
    'main-content'
  ];
  staticIds.forEach(id => makeEl('div', id));

  const headerThemeBtn = makeEl('button', 'btn-header-theme', ['theme-toggle-btn']);
  const themeIconEl = makeEl('span', '', ['theme-toggle-icon']);
  themeIconEl.innerHTML = '<svg class="ui-icon" data-icon="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"></svg>';
  const themeTextEl = makeEl('span', '', ['theme-toggle-text']);
  themeTextEl.textContent = 'Light';
  headerThemeBtn.appendChild(themeIconEl);
  headerThemeBtn.appendChild(themeTextEl);
  headerThemeBtn.querySelector = (sel) => {
    if (sel === '.theme-toggle-icon') return themeIconEl;
    if (sel === '.theme-toggle-text') return themeTextEl;
    return null;
  };

  const confirmModal = makeEl('div', 'modal-confirm', ['modal']);
  const confirmMsg = makeEl('p', '', ['confirm-message']);
  const confirmOk = makeEl('button', '', ['btn-confirm-ok']);
  const confirmCancel = makeEl('button', '', ['btn-confirm-cancel']);
  confirmModal.appendChild(confirmMsg);
  confirmModal.appendChild(confirmOk);
  confirmModal.appendChild(confirmCancel);

  const navQuiz = makeEl('button', 'nav-quiz', ['nav-item']);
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

  const docElAttrs = { 'data-theme': 'dark' };
  const docEl = {
    classList: makeClassList(),
    offsetHeight: 0,
    setAttribute(k, v) { docElAttrs[k] = String(v); },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(docElAttrs, k) ? docElAttrs[k] : null; }
  };

  const subjectsJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/subjects.json'), 'utf8'));
  const referencesJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
  const sampleQuestions = options.questions || makeSampleQuestions();

  const fetchMock = async (url) => {
    const clean = String(url).split('?')[0];
    if (clean === 'data/subjects.json') return { ok: true, status: 200, json: async () => subjectsJson };
    if (clean === 'data/questions.json') return { ok: true, status: 200, json: async () => ({ questions: sampleQuestions }) };
    if (clean === 'data/references.json') return { ok: true, status: 200, json: async () => referencesJson };
    return { ok: false, status: 404, json: async () => ({}) };
  };

  let fakeNow = 1780000000000;
  const sandbox = {
    console, Math, Date, JSON, Array, Object, String, Number, Boolean, Set, Map, RegExp, Error, Promise,
    URLSearchParams, parseInt, parseFloat, isNaN, isFinite, encodeURIComponent, decodeURIComponent,
    setTimeout: (fn) => { fn(); return 1; },
    clearTimeout: () => {},
    requestAnimationFrame: (fn) => {
      if (typeof fn === 'function') {
        fakeNow += 200;
        fn(fakeNow);
      }
      return 1;
    },
    performance: { now: () => fakeNow },
    location: currentLocation,
    history: {
      replaceState(_state, _title, url) {
        replacedUrls.push(url);
        const qIdx = url.indexOf('?');
        const hIdx = url.indexOf('#');
        if (qIdx >= 0) {
          currentLocation.search = hIdx >= 0 ? url.slice(qIdx, hIdx) : url.slice(qIdx);
        } else {
          currentLocation.search = '';
        }
        currentLocation.hash = hIdx >= 0 ? url.slice(hIdx) : '';
      }
    },
    localStorage: {
      getItem: (k) => (storageMap.has(k) ? storageMap.get(k) : null),
      setItem: (k, v) => storageMap.set(k, String(v)),
      removeItem: (k) => storageMap.delete(k),
      clear: () => storageMap.clear()
    },
    fetch: fetchMock,
    document: {
      documentElement: docEl,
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
        if (!docListeners.has(ev)) docListeners.set(ev, []);
        docListeners.get(ev).push(cb);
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
  for (const rel of ['modules/storage.js', 'modules/icons.js', 'modules/ui.js', 'modules/questionGenerator.js', 'modules/reference.js', 'script.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  function makeChoiceBtn(choice) {
    const b = makeEl('button', '', ['choice-btn']);
    b.dataset.choice = choice;
    return b;
  }

  return {
    ctx, elements, storageMap, navItems, navHome, navSubjects, navRef, navQuiz, navSettings,
    headerThemeBtn, themeIconEl, themeTextEl, confirmModal, docEl, currentLocation, replacedUrls,
    makeChoiceBtn,
    triggerHashChange(newHash) {
      currentLocation.hash = newHash;
      (windowListeners.get('hashchange') || []).forEach(cb => cb());
    },
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    }
  };
}

function assertNavQuizHidden(env, msg) {
  assert.strictEqual(env.ctx.UI.isQuizActive(), false, msg + ': UI.isQuizActive() === false');
  assert.strictEqual(env.navQuiz.hidden, true, msg + ': #nav-quiz.hidden === true');
  assert.strictEqual(env.navQuiz.getAttribute('hidden'), '', msg + ': hidden attr present');
  assert.strictEqual(env.navQuiz.getAttribute('aria-hidden'), 'true', msg + ': aria-hidden === "true"');
  assert.strictEqual(env.navQuiz.classList.contains('active'), false, msg + ': .active removed');
}

function assertNavQuizVisible(env, msg) {
  assert.strictEqual(env.ctx.UI.isQuizActive(), true, msg + ': UI.isQuizActive() === true');
  assert.strictEqual(env.navQuiz.hidden, false, msg + ': #nav-quiz.hidden === false');
  assert.strictEqual(env.navQuiz.getAttribute('hidden'), null, msg + ': hidden attr absent');
  assert.strictEqual(env.navQuiz.getAttribute('aria-hidden'), null, msg + ': aria-hidden attr absent');
}

test('CSS/HTML/Docs: #nav-quiz に @starting-style トラップがなく、Ocean Glass / Abyss 表記が残っていない', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert(!/@starting-style\s*\{[\s\S]*?data-nav="quiz"/.test(css), 'style.css の [data-nav="quiz"] に @starting-style が残っていない');
  assert(css.includes('.bottom-nav .nav-item[data-nav="quiz"]:not([hidden]):not([aria-hidden="true"])'), '明示的な表示セレクタがある');
  assert(/\.bottom-nav \.nav-item\[data-nav="quiz"\]:not\(\[hidden\]\):not\(\[aria-hidden="true"\]\)\s*\{[^}]*display:\s*flex;[^}]*opacity:\s*1;[^}]*visibility:\s*visible;/s.test(css), 'display: flex; opacity: 1; visibility: visible; が明示されている');
  assert(/\.bottom-nav \.nav-item\[hidden\],\s*\.bottom-nav \.nav-item\[aria-hidden="true"\]\s*\{\s*display:\s*none\s*!important;/s.test(css), 'hidden / aria-hidden="true" で display: none !important が維持されている');

  const opens = (css.match(/\{/g) || []).length;
  const closes = (css.match(/\}/g) || []).length;
  assert.strictEqual(opens, closes, `style.css の波括弧が一致する (${opens} vs ${closes})`);

  const userFacingFiles = [
    'index.html', '404.html', 'about/index.html', 'contact/index.html',
    'privacy/index.html', 'sitemap/index.html', 'terms/index.html',
    'modules/ui.js', 'script.js', 'README.md'
  ];
  for (const rel of userFacingFiles) {
    const content = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    assert(!/Ocean Glass/i.test(content), `${rel} に Ocean Glass が残っていない`);
    assert(!/\bAbyss\b/i.test(content), `${rel} に Abyss が残っていない`);
  }

  const indexHtml = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  assert(indexHtml.includes('<span class="theme-toggle-text">Light</span>'), 'index.html のヘッダーテーマボタンが Light');
  assert(indexHtml.includes('ダーク (Dark) / ライト (Light) テーマを切り替え'), 'index.html の設定説明が Dark / Light');
});

test('#nav-quiz: 全開始経路・途中タブ切替・戻り・結果終了・中断キャンセル/確定・全データ削除で整合する', async () => {
  const env = createHarness();
  await env.boot();
  const { App, UI, Storage, Reference } = env.ctx;

  assertNavQuizHidden(env, '初期状態');

  // 1. 通常クイズ開始 (startQuiz)
  App.startQuiz('math1', 'quad', 'all', 'all', null, 2);
  assertNavQuizVisible(env, '通常クイズ開始');
  assert.strictEqual(UI.currentScreen(), 'quiz');
  assert.strictEqual(env.navQuiz.classList.contains('active'), true);

  // 2. 途中でまとめタブへ移動しても #nav-quiz は表示され続け、クリックで戻れる
  env.navRef.click();
  assert.strictEqual(UI.currentScreen(), 'reference');
  assertNavQuizVisible(env, 'クイズ中にまとめタブへ切替');
  assert.strictEqual(env.navQuiz.classList.contains('active'), false);

  env.navQuiz.click();
  assert.strictEqual(UI.currentScreen(), 'quiz');
  assertNavQuizVisible(env, '#nav-quiz クリックで復帰');
  assert.strictEqual(env.navQuiz.classList.contains('active'), true);

  // 3. 終了確認モーダル：キャンセル時はアクティブ継続
  App.quitQuiz();
  const cancelBtn = env.confirmModal.querySelector('.btn-confirm-cancel');
  assert(cancelBtn, '確認モーダルにキャンセルボタンがある');
  cancelBtn.click();
  assertNavQuizVisible(env, '終了キャンセル後');
  assert.strictEqual(UI.currentScreen(), 'quiz');

  // 4. 終了確認モーダル（回答0件）：OKでホーム復帰＆#nav-quiz非表示
  App.quitQuiz();
  env.confirmModal.querySelector('.btn-confirm-ok').click();
  assert.strictEqual(UI.currentScreen(), 'home');
  assertNavQuizHidden(env, '回答0件で途中終了後');

  // 5. まとめタブ「この内容の問題を解く」から起動 -> 最後まで解いて結果画面へ
  const refItems = Reference.getAllItems();
  const matchingRef = refItems.find(it => Array.isArray(it.questionIds) && it.questionIds.length > 0);
  // テスト用サンプル問題IDを含む仮想まとめ項目でも確認
  const startedRef = App.startReferenceQuiz({
    id: 'test-ref',
    subjectName: '数学Ⅰ',
    title: '二次方程式',
    questionIds: ['math1-q1']
  });
  assert.strictEqual(startedRef, true);
  assertNavQuizVisible(env, 'まとめ問題スタート');
  assert.strictEqual(UI.currentScreen(), 'quiz');

  // 誤答して次へ -> showResults() で結果画面へ遷移し #nav-quiz 非表示
  App.selectChoice(env.makeChoiceBtn('1'));
  App.nextQuestion();
  assert.strictEqual(UI.currentScreen(), 'results');
  assertNavQuizHidden(env, '結果画面到達後');

  // 6. 結果画面から「間違いだけ復習」「もう一度」で再び表示される
  App.retryWrong();
  assert.strictEqual(UI.currentScreen(), 'quiz');
  assertNavQuizVisible(env, 'retryWrong 後');
  App.selectChoice(env.makeChoiceBtn('2'));
  App.nextQuestion();
  assertNavQuizHidden(env, 'retryWrong 完了後');

  App.retryQuiz();
  assert.strictEqual(UI.currentScreen(), 'quiz');
  assertNavQuizVisible(env, 'retryQuiz 後');

  // 7. 1問回答済みで途中終了 -> results へ遷移し #nav-quiz 非表示
  App.selectChoice(env.makeChoiceBtn('2'));
  App.quitQuiz();
  env.confirmModal.querySelector('.btn-confirm-ok').click();
  assert.strictEqual(UI.currentScreen(), 'results');
  assertNavQuizHidden(env, '回答ありで途中終了後');

  // 8. お気に入り出題 / 間違い復習 / クイックスタート(混合・教科別)
  Storage.setFavorite('math1-q1', true);
  assert.strictEqual(App.startFavoriteQuiz('math1'), true);
  assertNavQuizVisible(env, 'startFavoriteQuiz');

  Storage.addWrongAnswer('math1-q1', 'math1');
  App.startWrongReview('math1');
  assertNavQuizVisible(env, 'startWrongReview');

  App.quickStartSubject('kagaku');
  assertNavQuizVisible(env, 'quickStartSubject');

  App.quickStartMixed();
  assertNavQuizVisible(env, 'quickStartMixed');

  // 9. クイズ中に設定タブでデータ全削除すると安全に終了・非表示化
  env.navSettings.click();
  assertNavQuizVisible(env, '設定タブ移動直後');
  App.clearAllData();
  env.confirmModal.querySelector('.btn-confirm-ok').click();
  assertNavQuizHidden(env, 'clearAllData 実行後');
});

test('#nav-quiz: 未開始状態で #quiz / ?screen=quiz / ?tab=quiz リロード・クリック・hashchange は安全に home へ戻る', async () => {
  const env1 = createHarness({ initialHash: '#quiz' });
  await env1.boot();
  assert.strictEqual(env1.ctx.UI.currentScreen(), 'home');
  assertNavQuizHidden(env1, '#quiz 初期ロード');
  assert.strictEqual(env1.currentLocation.hash, '', '#quiz ハッシュがクリアされる');

  const env2 = createHarness({ initialSearch: '?screen=quiz&foo=1' });
  await env2.boot();
  assert.strictEqual(env2.ctx.UI.currentScreen(), 'home');
  assertNavQuizHidden(env2, '?screen=quiz 初期ロード');
  assert.strictEqual(env2.currentLocation.search, '?foo=1', '他パラメータを残し screen=quiz のみ除去');

  const env3 = createHarness({ initialSearch: '?tab=quiz' });
  await env3.boot();
  assert.strictEqual(env3.ctx.UI.currentScreen(), 'home');
  assertNavQuizHidden(env3, '?tab=quiz 初期ロード');

  // hashchange / 直接クリックでも安全に拒否
  env3.triggerHashChange('#quiz');
  assert.strictEqual(env3.ctx.UI.currentScreen(), 'home');
  assertNavQuizHidden(env3, 'hashchange #quiz');

  env3.navQuiz.click();
  assert.strictEqual(env3.ctx.UI.currentScreen(), 'home');
  assertNavQuizHidden(env3, '非アクティブ時の #nav-quiz クリック');
});

test('Theme: Light / Dark 表示表記と quizApp_settings 後方互換 (light / dark 永続化)', async () => {
  // 既存ユーザー設定 (light + questionCount=15) を引き継いで起動
  const env = createHarness({
    initialStorage: {
      quizApp_settings: JSON.stringify({ theme: 'light', questionCount: 15, showExplanation: true })
    }
  });
  await env.boot();
  const { UI, App, Storage } = env.ctx;

  assert.strictEqual(UI.getTheme(), 'light');
  assert.strictEqual(env.docEl.getAttribute('data-theme'), 'light');
  assert.strictEqual(env.themeTextEl.textContent, 'Dark', 'ライトモード時は Dark へ切替ボタン表示');
  assert(env.themeIconEl.innerHTML.includes('<svg') && env.themeIconEl.innerHTML.includes('data-icon="moon"') && env.themeIconEl.innerHTML.includes('currentColor'));
  assert.strictEqual(env.headerThemeBtn.getAttribute('aria-pressed'), 'false');
  assert(env.headerThemeBtn.getAttribute('aria-label').includes('Dark'), 'aria-label に Dark を含む');
  assert(env.headerThemeBtn.getAttribute('title').includes('Dark'), 'title に Dark を含む');
  assert.strictEqual(env.elements.get('toggle-theme').classList.contains('active'), false);
  assert.strictEqual(env.elements.get('toggle-theme').getAttribute('aria-checked'), 'false');

  // ヘッダーボタンで Dark へ切り替え
  App.toggleThemeFromHeader();
  assert.strictEqual(UI.getTheme(), 'dark');
  assert.strictEqual(env.themeTextEl.textContent, 'Light', 'ダークモード時は Light へ切替ボタン表示');
  assert(env.themeIconEl.innerHTML.includes('<svg') && env.themeIconEl.innerHTML.includes('data-icon="sun"') && env.themeIconEl.innerHTML.includes('currentColor'));
  assert.strictEqual(env.headerThemeBtn.getAttribute('aria-pressed'), 'true');
  assert(env.headerThemeBtn.getAttribute('aria-label').includes('Light'), 'aria-label に Light を含む');
  assert(env.headerThemeBtn.getAttribute('title').includes('Light'), 'title に Light を含む');
  assert.strictEqual(env.elements.get('toggle-theme').classList.contains('active'), true);
  assert.strictEqual(env.elements.get('toggle-theme').getAttribute('aria-checked'), 'true');

  const saved = JSON.parse(env.storageMap.get('quizApp_settings'));
  assert.strictEqual(saved.theme, 'dark', 'localStorage quizApp_settings.theme は "dark" で保存される');
  assert.strictEqual(saved.questionCount, 15, '既存の設定フィールドを破壊しない');

  // 設定トグルで Light へ戻す
  App.toggleTheme(env.elements.get('toggle-theme'));
  assert.strictEqual(UI.getTheme(), 'light');
  assert.strictEqual(Storage.getSettings().theme, 'light');
  assert.strictEqual(env.themeTextEl.textContent, 'Dark');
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
  console.log(`\n=== UI Quiz Tab & Theme Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
