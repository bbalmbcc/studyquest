#!/usr/bin/env node
/**
 * Manabits 改修（メール保護・Firebase機能フラグ・領域分離・Gemini 4 Hydrogen一本化・出題設定・APIキー管理）統合テスト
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

function createDomSandbox(options = {}) {
  const storageMap = new Map(Object.entries(options.initialStorage || {}));
  const elementsById = new Map();
  const docListeners = new Map();
  const windowListeners = new Map();
  const clipboardWrites = [];
  const toasts = [];
  let execCopyText = '';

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

  function makeEl(tag, id = '', classes = [], attrs = {}) {
    const listeners = new Map();
    const children = [];
    const el = {
      tagName: String(tag || 'div').toUpperCase(),
      id,
      classList: makeClassList(classes),
      dataset: {},
      attributes: Object.assign({}, attrs),
      style: { setProperty(k, v) { this[k] = v; } },
      children,
      parentNode: null,
      ownerDocument: null,
      hidden: Boolean(attrs.hidden),
      disabled: Boolean(attrs.disabled),
      checked: Boolean(attrs.checked),
      _value: attrs.value !== undefined ? String(attrs.value) : '',
      get value() { return this._value; },
      set value(v) { this._value = String(v == null ? '' : v); },
      type: attrs.type || '',
      href: attrs.href || '',
      min: attrs.min !== undefined ? String(attrs.min) : '',
      max: attrs.max !== undefined ? String(attrs.max) : '',
      _innerHTML: '',
      _textContent: '',
      get innerHTML() { return this._innerHTML; },
      set innerHTML(v) {
        this._innerHTML = String(v == null ? '' : v);
        if (this._innerHTML === '') children.length = 0;
      },
      get textContent() {
        if (children.length > 0 && !this._textContent) {
          return children.map(c => c.textContent).join(' ');
        }
        return this._textContent;
      },
      set textContent(v) {
        const s = String(v == null ? '' : v);
        this._textContent = s;
        children.length = 0;
        this._innerHTML = s
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;');
      },
      set className(v) {
        this.classList = makeClassList(String(v || '').split(/\s+/).filter(Boolean));
      },
      get className() {
        return Array.from(this.classList._set).join(' ');
      },
      appendChild(child) {
        child.parentNode = this;
        children.push(child);
        return child;
      },
      removeChild(child) {
        const idx = children.indexOf(child);
        if (idx >= 0) children.splice(idx, 1);
        child.parentNode = null;
        return child;
      },
      select() { execCopyText = this.value; },
      focus() {},
      blur() {},
      click() { this.dispatchEvent({ type: 'click', target: this }); },
      setAttribute(k, v) {
        this.attributes[k] = String(v);
        if (k === 'hidden') this.hidden = v !== 'false' && v !== false;
        if (k === 'disabled') this.disabled = v !== 'false' && v !== false;
        if (k === 'type') this.type = String(v);
      },
      getAttribute(k) {
        if (k === 'hidden') return this.hidden ? '' : null;
        return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null;
      },
      hasAttribute(k) {
        return k === 'hidden' ? this.hidden : Object.prototype.hasOwnProperty.call(this.attributes, k);
      },
      removeAttribute(k) {
        delete this.attributes[k];
        if (k === 'hidden') this.hidden = false;
        if (k === 'disabled') this.disabled = false;
      },
      addEventListener(type, fn) {
        if (!listeners.has(type)) listeners.set(type, []);
        listeners.get(type).push(fn);
      },
      removeEventListener(type, fn) {
        const arr = listeners.get(type) || [];
        listeners.set(type, arr.filter(x => x !== fn));
      },
      dispatchEvent(evt) {
        const event = Object.assign({ type: evt && evt.type ? evt.type : 'event', target: this, preventDefault() {}, stopPropagation() {} }, evt);
        for (const fn of (listeners.get(event.type) || [])) fn(event);
        return true;
      },
      querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
      querySelectorAll(sel) {
        const out = [];
        const match = (node) => {
          if (sel.startsWith('.')) return node.classList && node.classList.contains(sel.slice(1));
          if (sel.startsWith('#')) return node.id === sel.slice(1);
          if (sel === '[data-contact-email]') return node.hasAttribute('data-contact-email');
          if (sel === '[data-feature-flag]') return node.hasAttribute('data-feature-flag');
          if (sel === '.setup-count-preset-btn') return node.classList && node.classList.contains('setup-count-preset-btn');
          return false;
        };
        const walk = (n) => {
          for (const ch of n.children || []) {
            if (match(ch)) out.push(ch);
            walk(ch);
          }
        };
        walk(this);
        return out;
      },
      closest() { return null; }
    };
    if (id) elementsById.set(id, el);
    return el;
  }

  const body = makeEl('body', 'doc-body');
  const docEl = makeEl('html', 'doc-html');

  const contact1 = makeEl('span', 'contact-1', ['contact-email-widget'], { 'data-contact-email': '' });
  const contact2 = makeEl('span', 'contact-2', ['contact-email-widget'], { 'data-contact-email': '' });
  body.appendChild(contact1);
  body.appendChild(contact2);

  const firebaseSection = makeEl('div', 'section-firebase-sync', ['settings-section', 'card'], {
    'data-feature-flag': 'enableFirebaseSync',
    hidden: true,
    'aria-hidden': 'true'
  });
  const firebaseModal = makeEl('div', 'modal-firebase-config', ['modal'], {
    'data-feature-flag': 'enableFirebaseSync',
    hidden: true,
    'aria-hidden': 'true'
  });
  body.appendChild(firebaseSection);
  body.appendChild(firebaseModal);

  const setupRangeFeedback = makeEl('div', 'setup-range-feedback', ['setup-range-feedback'], { hidden: true });
  const setupEmptyWarning = makeEl('div', 'setup-empty-warning', ['setup-empty-warning'], { hidden: true });
  const btnStartQuizSetup = makeEl('button', 'btn-start-quiz-setup', ['btn', 'btn-primary']);
  const setupCountPresets = makeEl('div', 'setup-count-presets', ['setup-count-presets']);
  for (const val of ['10', '20', '50', '100', 'all']) {
    const b = makeEl('button', `preset-${val}`, ['btn', 'btn-sm', 'setup-count-preset-btn']);
    b.dataset.count = val;
    setupCountPresets.appendChild(b);
  }
  const setupCountNum = makeEl('input', 'setup-count-num', ['input'], { type: 'number', value: '10' });
  const setupCountRange = makeEl('input', 'setup-count-range', ['setup-count-range'], { type: 'range', value: '10' });
  const setupUnit = makeEl('select', 'setup-unit', ['select'], { value: 'all' });
  const setupRangeStart = makeEl('input', 'setup-range-start', ['input'], { type: 'number', value: '1' });
  const setupRangeEnd = makeEl('input', 'setup-range-end', ['input'], { type: 'number', value: '100' });
  const setupFavoritesOnly = makeEl('input', 'setup-favorites-only', [], { type: 'checkbox', checked: false });
  const setupFavoritesDesc = makeEl('span', 'setup-favorites-desc');
  const setupSubjectTitle = makeEl('h2', 'setup-subject-title');
  const setupRangeLabel = makeEl('label', 'setup-range-label');
  const setupDiffContainer = makeEl('div', 'setup-diff-group-container');
  const summaryDiffItem = makeEl('div', 'summary-diff-item');
  const setupDirContainer = makeEl('div', 'setup-direction-group-container');
  const summaryDirItem = makeEl('div', 'summary-dir-item');
  const setupRangeContainer = makeEl('div', 'setup-range-group-container');
  const summaryRangeItem = makeEl('div', 'summary-range-item');
  const summaryType = makeEl('span', 'summary-type');
  const summaryDiff = makeEl('span', 'summary-diff');
  const summaryDir = makeEl('span', 'summary-dir');
  const summaryRange = makeEl('span', 'summary-range');
  const summaryCount = makeEl('span', 'summary-count');
  const summaryQuizCount = makeEl('span', 'summary-quiz-count');
  const setupUnitStats = makeEl('div', 'setup-unit-stats');
  const btnVocabList = makeEl('button', 'btn-vocab-list');

  [
    setupRangeFeedback, setupEmptyWarning, btnStartQuizSetup, setupCountPresets,
    setupCountNum, setupCountRange, setupUnit, setupRangeStart, setupRangeEnd,
    setupFavoritesOnly, setupFavoritesDesc, setupSubjectTitle, setupRangeLabel,
    setupDiffContainer, summaryDiffItem, setupDirContainer, summaryDirItem,
    setupRangeContainer, summaryRangeItem, summaryType, summaryDiff, summaryDir,
    summaryRange, summaryCount, summaryQuizCount, setupUnitStats, btnVocabList
  ].forEach(el => body.appendChild(el));

  const apiKeyInput = makeEl('input', 'api-key-input', ['input'], { type: 'password', autocomplete: 'off', value: '' });
  const btnToggleVis = makeEl('button', 'btn-toggle-api-key-visibility', ['btn', 'btn-sm', 'btn-secondary'], { 'aria-pressed': 'false' });
  const btnDeleteKey = makeEl('button', 'btn-delete-api-key', ['btn', 'btn-sm', 'btn-danger']);
  const apiKeyStatus = makeEl('div', 'api-key-status');
  const webSearchQuery = makeEl('input', 'web-search-query', ['input'], { type: 'text', value: '' });
  const webSearchStatus = makeEl('div', 'web-search-status', ['hidden']);
  const webSearchResults = makeEl('div', 'web-search-results', ['hidden']);
  const btnWebSearch = makeEl('button', 'btn-web-search', ['btn', 'btn-primary']);
  const storageUsageEl = makeEl('span', 'storage-usage');
  const toggleThemeEl = makeEl('button', 'toggle-theme', ['toggle']);
  const toggleExpEl = makeEl('button', 'toggle-explanation', ['toggle']);

  [
    apiKeyInput, btnToggleVis, btnDeleteKey, apiKeyStatus,
    webSearchQuery, webSearchStatus, webSearchResults, btnWebSearch,
    storageUsageEl, toggleThemeEl, toggleExpEl
  ].forEach(el => body.appendChild(el));

  // Quiz & dashboard elements required cleanly
  [
    'wrong-count-label', 'recent-list', 'subject-accuracy-list', 'subjects-grid', 'category-filter',
    'gen-subject', 'gen-unit', 'quiz-area', 'quiz-progress-text', 'quiz-progress-fill',
    'quiz-subject-badge', 'quiz-counter', 'question-text', 'question-meta', 'answer-area',
    'quiz-feedback', 'btn-next-question', 'btn-hint-toggle', 'question-hint-box', 'quiz-nav-hint'
  ].forEach(id => body.appendChild(makeEl('div', id)));

  const localStorageMock = {
    getItem: (k) => (storageMap.has(String(k)) ? storageMap.get(String(k)) : null),
    setItem: (k, v) => { storageMap.set(String(k), String(v)); },
    removeItem: (k) => { storageMap.delete(String(k)); },
    key: (i) => Array.from(storageMap.keys())[i] || null,
    get length() { return storageMap.size; }
  };

  const documentMock = {
    readyState: 'complete',
    body,
    documentElement: docEl,
    getElementById: (id) => elementsById.get(id) || null,
    querySelector: (sel) => body.querySelector(sel),
    querySelectorAll: (sel) => {
      if (sel === '[data-contact-email]') return [contact1, contact2];
      if (sel === '[data-feature-flag]') return [firebaseSection, firebaseModal];
      return body.querySelectorAll(sel);
    },
    createElement: (tag) => {
      const el = makeEl(tag);
      el.ownerDocument = documentMock;
      return el;
    },
    execCommand: (cmd) => cmd === 'copy' && Boolean(execCopyText),
    addEventListener: (t, fn) => {
      if (!docListeners.has(t)) docListeners.set(t, []);
      docListeners.get(t).push(fn);
    }
  };
  contact1.ownerDocument = documentMock;
  contact2.ownerDocument = documentMock;

  const uiMock = {
    init() {},
    isQuizActive: () => false,
    setQuizActive() {},
    navigateTo() {},
    openModal() {},
    closeModal() {},
    showToast(msg, type) { toasts.push({ msg, type }); },
    confirm(_msg, cb) { if (cb) cb(); },
    formatDate() { return 'たった今'; }
  };

  let onlineState = true;
  const navigatorMock = {
    get onLine() { return onlineState; },
    clipboard: options.disableClipboardApi ? null : {
      writeText: async (text) => { clipboardWrites.push(text); }
    }
  };

  const defaultFetch = async (url) => {
    if (String(url).includes('subjects.json')) {
      return {
        ok: true,
        json: async () => ({
          subjects: [
            {
              id: 'target1900',
              name: 'ターゲット1900 6訂版',
              category: '英語',
              units: [
                { id: 'u1', name: 'Part 1 (1〜100)' }
              ]
            },
            {
              id: 'math1',
              name: '数学Ⅰ',
              category: '数学',
              units: [
                { id: 'quad', name: '二次関数' },
                { id: 'empty_u', name: '空の単元' }
              ]
            }
          ]
        })
      };
    }
    if (String(url).includes('vocab_target1900.json')) {
      const words = [];
      for (let n = 1; n <= 100; n++) {
        words.push({ num: n, word: `word${n}`, meaning: `意味${n}` });
      }
      return { ok: true, json: async () => ({ units: { u1: words } }) };
    }
    if (String(url).includes('data/questions.json')) {
      const qs = [];
      for (let i = 1; i <= 15; i++) {
        qs.push({
          id: `math1-q${i}`,
          subjectId: 'math1',
          unitId: 'quad',
          type: '選択',
          difficulty: 1,
          question: `問題${i}`,
          choices: ['A', 'B', 'C', 'D'],
          answer: 'A',
          hint: 'ヒント',
          explanation: '解説'
        });
      }
      return { ok: true, json: async () => ({ questions: qs }) };
    }
    if (String(url).includes('data/questions_') || String(url).includes('data/vocab_') || String(url).includes('references.json')) {
      return { ok: false, status: 404, json: async () => ({}) };
    }
    return { ok: false, status: 404, json: async () => ({}) };
  };

  const fetchMock = options.fetchImpl
    ? (url, init) => options.fetchImpl(url, init, defaultFetch)
    : defaultFetch;

  const ctx = {
    window: null,
    document: documentMock,
    localStorage: localStorageMock,
    navigator: navigatorMock,
    fetch: fetchMock,
    AbortController: global.AbortController,
    URL: { createObjectURL: () => 'blob:mock', revokeObjectURL() {} },
    Blob: function (parts) { this.parts = parts; },
    FileReader: function () {},
    UI: uiMock,
    console,
    setTimeout,
    clearTimeout,
    atob: (s) => Buffer.from(s, 'base64').toString('utf8'),
    btoa: (s) => Buffer.from(s, 'utf8').toString('base64')
  };
  ctx.window = ctx;
  ctx.globalThis = ctx;
  vm.createContext(ctx);

  const storageSrc = fs.readFileSync(path.join(REPO_ROOT, 'modules/storage.js'), 'utf8');
  const contactSrc = fs.readFileSync(path.join(REPO_ROOT, 'modules/contact.js'), 'utf8');
  const scriptSrc = fs.readFileSync(path.join(REPO_ROOT, 'script.js'), 'utf8');

  vm.runInContext(storageSrc, ctx);
  vm.runInContext(contactSrc, ctx);
  vm.runInContext(scriptSrc, ctx);

  async function boot() {
    for (const fn of (docListeners.get('DOMContentLoaded') || [])) {
      await fn();
    }
  }

  return {
    ctx,
    elementsById,
    storageMap,
    contact1,
    contact2,
    firebaseSection,
    firebaseModal,
    clipboardWrites,
    getExecCopyText: () => execCopyText,
    toasts,
    setOnline: (v) => { onlineState = Boolean(v); },
    boot
  };
}

// ---------------------------------------------------------------------------
// 1. Task 1: 連絡先メールアドレス保護
// ---------------------------------------------------------------------------
test('Task 1: HTML/JSソースに平文アドレスと直リンクが存在せず、複数箇所の公開・コピーが動作すること', async () => {
  const secretEmail = Buffer.from('d2V3ZTM1MTA0QGdtYWlsLmNvbQ==', 'base64').toString('utf8');
  const mailScheme = ['mail', 'to:'].join('');
  const checkFiles = [
    'index.html',
    'about/index.html',
    'contact/index.html',
    'privacy/index.html',
    'terms/index.html',
    'sitemap/index.html',
    '404.html',
    'script.js',
    'modules/ui.js',
    'modules/contact.js'
  ];
  for (const rel of checkFiles) {
    const content = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    assert(!content.includes(secretEmail), `${rel} に平文メールアドレスが含まれている`);
    assert(!content.toLowerCase().includes(mailScheme), `${rel} に直 mailto: リンク文字列が含まれている`);
  }

  // index.html / about / contact が contact.js を読み込み data-contact-email を持つこと
  const idxHtml = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  assert(idxHtml.includes('data-contact-email'), 'index.html に data-contact-email がある');
  assert(idxHtml.includes('src="modules/contact.js?v=1"'), 'index.html が modules/contact.js を読み込む');
  for (const rel of ['about/index.html', 'contact/index.html']) {
    const html = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    assert(html.includes('data-contact-email'), `${rel} に data-contact-email がある`);
    assert(html.includes('src="../modules/contact.js?v=1"'), `${rel} が ../modules/contact.js を読み込む`);
  }

  // オフライン・非セキュアコンテキスト（clipboard API 無効）フォールバック含め複数要素を同時初期化・切替検証
  const env = createDomSandbox({ disableClipboardApi: true });
  await env.boot();

  for (const c of [env.contact1, env.contact2]) {
    const btn = c.querySelector('.contact-reveal-btn');
    const slot = c.querySelector('.contact-email-slot');
    assert(btn && slot, '表示ボタンとスロットが生成されている');
    assert.strictEqual(slot.hidden, true, '初期状態は非表示');
    assert.strictEqual(btn.getAttribute('aria-expanded'), 'false');

    // クリックで表示
    btn.click();
    assert.strictEqual(slot.hidden, false, 'クリック後は表示される');
    assert.strictEqual(btn.getAttribute('aria-expanded'), 'true');
    const link = slot.querySelector('.contact-email-link');
    assert(link && link.textContent === secretEmail && link.href === mailScheme + secretEmail);

    // コピーボタン（execCommand フォールバック）
    const copyBtn = slot.querySelector('.contact-copy-btn');
    assert(copyBtn, 'コピーボタンが存在する');
    await copyBtn.click();
    assert.strictEqual(env.getExecCopyText(), secretEmail, 'オフライン/フォールバックコピーが機能する');

    // 再クリックで非表示
    btn.click();
    assert.strictEqual(slot.hidden, true, '再クリックで非表示に戻る');
    assert.strictEqual(slot.children.length, 0, '非表示時に DOM からアドレスを除去する');
  }
});

// ---------------------------------------------------------------------------
// 2. Task 2: Firebase クラウド同期 UI の非表示化と安全ガード
// ---------------------------------------------------------------------------
test('Task 2: Firebase 機能フラグが false で関連 UI が非表示かつ null 参照エラーを起こさないこと', async () => {
  const env = createDomSandbox();
  await env.boot();

  assert.strictEqual(env.ctx.App.FEATURE_FLAGS.enableFirebaseSync, false);
  assert.strictEqual(env.firebaseSection.hidden, true);
  assert.strictEqual(env.firebaseSection.getAttribute('aria-hidden'), 'true');
  assert.strictEqual(env.firebaseModal.hidden, true);
  assert.strictEqual(env.firebaseModal.getAttribute('aria-hidden'), 'true');

  // Firebase DOM が完全に削除されていたとしても init / settings / 各ハンドラが例外を投げないこと
  env.elementsById.delete('section-firebase-sync');
  env.elementsById.delete('modal-firebase-config');
  env.elementsById.delete('firebase-config-input');
  env.elementsById.delete('firebase-status');
  assert.doesNotThrow(() => env.ctx.App.onNavigate('settings'));
  assert.doesNotThrow(() => env.ctx.App.renderFirebaseStatus());
  assert.doesNotThrow(() => env.ctx.App.openFirebaseConfigModal());
  assert.doesNotThrow(() => env.ctx.App.saveFirebaseConfig());
  assert.doesNotThrow(() => env.ctx.App.deleteFirebaseConfig());
  await env.ctx.App.uploadToFirebase();
});

// ---------------------------------------------------------------------------
// 3. Task 3: アプリ領域と解説・規約領域の分離
// ---------------------------------------------------------------------------
test('Task 3: トップ画面から重複長文セクションを分離し、折りたたみ概要とフッター実ページリンクを保つこと', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  for (const dupId of ['about-section', 'contact-section', 'privacy-section', 'terms-section', 'sitemap-section']) {
    assert(!html.includes(`id="${dupId}"`), `index.html に重複セクション #${dupId} が残っていない`);
  }
  assert(html.includes('<details class="card mt-16 home-about-details"'), '折りたたみ概要 details がある');
  assert(!/<details[^>]*open/.test(html), '折りたたみ概要は初期状態で閉じている');

  const footerMatch = html.match(/<footer class="site-footer">[\s\S]*?<\/footer>/);
  assert(footerMatch, 'site-footer が存在する');
  for (const pageDir of ['about', 'contact', 'privacy', 'terms', 'sitemap']) {
    assert(footerMatch[0].includes(`href="${pageDir}/"`), `フッターに href="${pageDir}/" がある`);
    assert(fs.existsSync(path.join(REPO_ROOT, pageDir, 'index.html')), `${pageDir}/index.html が存在する`);
  }
});

// ---------------------------------------------------------------------------
// 4. Task 4: Gemini 4 Hydrogen 一本化 + 旧LocalStorage掃除 + 異常系回復
// ---------------------------------------------------------------------------
test('Task 4: Gemini 4 Hydrogen に一本化され旧モデル・旧クオータ文字が残らず異常系で確実に回復すること', async () => {
  const idxHtml = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  const scriptJs = fs.readFileSync(path.join(REPO_ROOT, 'script.js'), 'utf8');
  for (const fileText of [idxHtml, scriptJs]) {
    assert(!/gemini-3\.8|gemini-2\.5|3\.8\s*Flash|2\.5\s*Flash/i.test(fileText), '旧モデル名が除去されている');
    assert(!fileText.includes('web-search-model'), 'モデル選択ドロップダウン ID が除去されている');
    assert(!fileText.includes('web-search-remaining'), '旧プレースホルダー残件数 ID が除去されている');
    assert(!fileText.includes('web-search-rpm'), '旧プレースホルダー RPM ID が除去されている');
  }
  assert(idxHtml.includes('Gemini 4 Hydrogen'), 'モデルラベルに Gemini 4 Hydrogen が表示される');
  assert(idxHtml.includes('Google AI Studio'), '無料枠案内文が明確になっている');

  // 実際の fetch をモックしてエンドポイント・ヘッダ・Search Grounding・異常系を検証
  const seenRequests = [];
  let fetchMode = 'ok';
  let slowAbortReject = null;

  const customFetch = async (url, init, defaultFetch) => {
    const urlStr = String(url);
    if (!urlStr.includes('generativelanguage.googleapis.com')) {
      return defaultFetch(url, init);
    }
    seenRequests.push({ url: urlStr, init });
    if (fetchMode === '404') {
      return { ok: false, status: 404, json: async () => ({ error: { message: 'Model not found' } }) };
    }
    if (fetchMode === '429') {
      return { ok: false, status: 429, json: async () => ({ error: { message: 'Quota exceeded' } }) };
    }
    if (fetchMode === 'abort_wait') {
      return new Promise((_, reject) => {
        slowAbortReject = reject;
        if (init && init.signal) {
          init.signal.addEventListener('abort', () => {
            const err = new Error('Aborted');
            err.name = 'AbortError';
            reject(err);
          }, { once: true });
        }
      });
    }
    return {
      ok: true,
      json: async () => ({
        candidates: [{
          content: { parts: [{ text: '【トピック概要】\n光合成の概要です。' }] },
          groundingMetadata: { webSearchQueries: ['光合成 仕組み'], groundingChunks: [] }
        }]
      })
    };
  };

  const mockKey = 'AIza' + '000000000000';
  const env = createDomSandbox({
    fetchImpl: customFetch,
    initialStorage: {
      quizApp_history: JSON.stringify([{ subjectId: 'math1', total: 5, correct: 4 }]),
      quizApp_favorites: JSON.stringify(['math1-q1']),
      quizApp_excluded: JSON.stringify(['math1-q2']),
      quizApp_settings: JSON.stringify({ theme: 'light', showExplanation: true }),
      manabits_geminiApiKey: mockKey,
      manabits_geminiModel: 'gemini-3.8-flash',
      studyquest_geminiModel: 'gemini-2.5-flash',
      manabits_geminiSearchCount: '{"date":"2026-12-15","count":3}',
      manabits_geminiRPM: '[1700000000000]'
    }
  });
  await env.boot();

  // 旧モデル/クオータキーは掃除され、APIキーと学習履歴は保持される
  assert.strictEqual(env.storageMap.has('manabits_geminiModel'), false);
  assert.strictEqual(env.storageMap.has('studyquest_geminiModel'), false);
  assert.strictEqual(env.storageMap.has('manabits_geminiSearchCount'), false);
  assert.strictEqual(env.storageMap.has('manabits_geminiRPM'), false);
  assert.strictEqual(env.storageMap.get('manabits_geminiApiKey'), mockKey);
  assert(env.storageMap.has('quizApp_history') && env.storageMap.has('quizApp_favorites'));

  assert.strictEqual(env.ctx.App.GEMINI_AI_CONFIG.modelId, 'gemini-4-hydrogen');
  assert.strictEqual(env.ctx.App.GEMINI_AI_CONFIG.displayName, 'Gemini 4 Hydrogen');

  // 正常検索: URL・x-goog-api-key・google_search tool
  env.elementsById.get('web-search-query').value = '光合成';
  await env.ctx.App.searchWeb();
  assert.strictEqual(seenRequests.length, 1);
  assert.strictEqual(
    seenRequests[0].url,
    'https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent'
  );
  assert.strictEqual(seenRequests[0].init.headers['x-goog-api-key'], mockKey);
  const parsedBody = JSON.parse(seenRequests[0].init.body);
  assert.deepStrictEqual(parsedBody.tools, [{ google_search: {} }]);
  assert.strictEqual(env.elementsById.get('btn-web-search').disabled, false);

  // 404 エラー回復
  fetchMode = '404';
  await env.ctx.App.searchWeb();
  assert(env.elementsById.get('web-search-status').innerHTML.includes('404'), '404エラーが表示される');
  assert.strictEqual(env.elementsById.get('btn-web-search').disabled, false, '404後にボタン復帰');

  // オフライン異常系
  env.setOnline(false);
  const countBeforeOffline = seenRequests.length;
  await env.ctx.App.searchWeb();
  assert.strictEqual(seenRequests.length, countBeforeOffline, 'オフライン時は fetch しない');
  assert(env.elementsById.get('web-search-status').innerHTML.includes('オフライン'), 'オフライン案内を表示');
  assert.strictEqual(env.elementsById.get('btn-web-search').disabled, false);
  env.setOnline(true);

  // キャンセル動作 (AbortController)
  fetchMode = 'abort_wait';
  const pendingSearch = env.ctx.App.searchWeb();
  await new Promise(r => setTimeout(r, 20));
  assert.strictEqual(env.elementsById.get('btn-web-search').disabled, true, '検索中は送信ボタン無効');
  env.ctx.App.cancelWebSearch();
  await pendingSearch;
  assert.strictEqual(env.elementsById.get('btn-web-search').disabled, false, 'キャンセル後にボタン復帰');
  assert(env.elementsById.get('web-search-status').innerHTML.includes('キャンセル'), 'キャンセルメッセージを表示');
});

// ---------------------------------------------------------------------------
// 5. Task 5: 出題設定モーダルのプリセット・0問ガード・範囲バリデーション
// ---------------------------------------------------------------------------
test('Task 5: 出題数プリセット連動・0問スタート無効化＆早期リターン・逆転範囲補正が動作すること', async () => {
  const env = createDomSandbox({
    initialStorage: {
      quizApp_favorites: JSON.stringify([])
    }
  });
  await env.boot();

  // 1) 通常教科でプリセット連動・0問ガード検証
  env.ctx.App.openSubjectSetup('math1');
  assert.strictEqual(env.elementsById.get('btn-start-quiz-setup').disabled, false);
  assert.strictEqual(env.elementsById.get('setup-empty-warning').hidden, true);

  // 20問プリセット -> プール15問なので実行数は15問・入力値20・ボタンactive
  env.ctx.App.setSetupQuestionCount(20);
  assert.strictEqual(env.elementsById.get('setup-count-num').value, '20');
  assert.strictEqual(env.elementsById.get('summary-quiz-count').textContent, '15問');
  assert(env.elementsById.get('preset-20').classList.contains('active'));

  // 全問プリセット
  env.ctx.App.setSetupQuestionCount('all');
  assert.strictEqual(env.elementsById.get('setup-count-num').value, '15');
  assert.strictEqual(env.elementsById.get('summary-quiz-count').textContent, '15問');
  assert(env.elementsById.get('preset-all').classList.contains('active'));

  // お気に入りのみON（0件） -> 0問、スタートボタン disabled、警告表示、直接呼び出しでも開始されない
  env.ctx.App.setSetupFavoritesOnly(true);
  assert.strictEqual(env.elementsById.get('summary-count').textContent, '0問');
  assert.strictEqual(env.elementsById.get('btn-start-quiz-setup').disabled, true);
  assert.strictEqual(env.elementsById.get('setup-empty-warning').hidden, false);

  env.ctx.App.startQuizFromSetup();
  assert(env.toasts.some(t => t.msg.includes('お気に入り')), '0問時は開始せず通知して早期リターンする');

  // 2) 単語帳で開始番号 > 終了番号の自動補正検証
  env.ctx.App.setSetupFavoritesOnly(false);
  env.ctx.App.openSubjectSetup('target1900');
  const startEl = env.elementsById.get('setup-range-start');
  const endEl = env.elementsById.get('setup-range-end');
  startEl.value = '80';
  endEl.value = '20';
  startEl.oninput();
  assert.strictEqual(env.elementsById.get('summary-range').textContent, 'No.20〜80');
  assert.strictEqual(env.elementsById.get('setup-count-num').value !== '0', true);
  assert.strictEqual(env.elementsById.get('setup-range-feedback').hidden, false, '入力時に逆転フィードバック表示');

  startEl.onchange();
  assert.strictEqual(startEl.value, '20', '確定時に開始番号が小さい方へ補正される');
  assert.strictEqual(endEl.value, '80', '確定時に終了番号が大きい方へ補正される');
  assert.strictEqual(env.elementsById.get('btn-start-quiz-setup').disabled, false);
});

// ---------------------------------------------------------------------------
// 6. Task 6 & Task 4x6連携: APIキー表示切替・削除・キャッシュ残留ゼロ確認
// ---------------------------------------------------------------------------
test('Task 6 & Task 4x6連携: APIキー保護注記・表示切替・保存・即座削除後にAI検索が未設定エラーになること', async () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  assert(/id="api-key-input"[^>]*type="password"[^>]*autocomplete="off"|type="password"[^>]*id="api-key-input"[^>]*autocomplete="off"/.test(html));
  assert(html.includes('学校・塾・家族と共有している端末で利用した場合は、使用後に必ずAPIキーを削除してください。'));
  assert(html.includes('id="btn-toggle-api-key-visibility"'));
  assert(html.includes('id="btn-delete-api-key"'));

  let fetchCalls = 0;
  const legacyDummy = 'AIza' + '111111111111';
  const freshDummy = 'AIza' + '222222222222';
  const env = createDomSandbox({
    initialStorage: {
      studyquest_geminiApiKey: legacyDummy
    },
    fetchImpl: async (url, init, defaultFetch) => {
      if (String(url).includes('generativelanguage.googleapis.com')) {
        fetchCalls++;
        return { ok: true, json: async () => ({}) };
      }
      return defaultFetch(url, init);
    }
  });
  await env.boot();

  // 表示/非表示トグル
  const inputEl = env.elementsById.get('api-key-input');
  const toggleBtn = env.elementsById.get('btn-toggle-api-key-visibility');
  assert.strictEqual(inputEl.type, 'password');
  env.ctx.App.toggleApiKeyVisibility();
  assert.strictEqual(inputEl.type, 'text');
  assert.strictEqual(toggleBtn.getAttribute('aria-pressed'), 'true');
  env.ctx.App.toggleApiKeyVisibility();
  assert.strictEqual(inputEl.type, 'password');

  // 新キーを保存
  inputEl.value = freshDummy;
  env.ctx.App.saveApiKeyFromInput();
  assert.strictEqual(env.storageMap.get('manabits_geminiApiKey'), freshDummy);
  assert.strictEqual(env.elementsById.get('btn-delete-api-key').disabled, false);

  // 即座削除（確認待ちなし） -> 新・旧両方のキーが消滅、ボタン無効、即AI検索で未設定エラー・fetch 0回
  env.ctx.App.deleteApiKey();
  assert.strictEqual(env.storageMap.has('manabits_geminiApiKey'), false, '新APIキーが完全削除される');
  assert.strictEqual(env.storageMap.has('studyquest_geminiApiKey'), false, '旧APIキーも完全削除される');
  assert.strictEqual(env.elementsById.get('btn-delete-api-key').disabled, true, '未設定時は削除ボタン無効');

  env.elementsById.get('web-search-query').value = '相対性理論';
  await env.ctx.App.searchWeb();
  assert.strictEqual(fetchCalls, 0, 'APIキー削除直後のAI検索はメモリキャッシュを使わず通信しない');
  assert(env.elementsById.get('web-search-status').innerHTML.includes('APIキーが設定されていません'));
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
  console.log(`\n=== Security / UX / Gemini 4 Hydrogen Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
