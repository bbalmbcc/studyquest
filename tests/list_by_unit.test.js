#!/usr/bin/env node
/**
 * 単元ごと問題一覧（#modal-question-list アコーディオン・単元フィルタ・長押し正解表示・ページネーション）テスト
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

function decodeHtml(str) {
  return String(str || '')
    .replace(/&quot;/g, '"')
    .replace(/&#0*39;/g, "'")
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&');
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
      _unitGroups: [],
      setAttribute(k, v) {
        this.attributes[k] = String(v);
        if (k === 'hidden') this.hidden = true;
      },
      removeAttribute(k) {
        delete this.attributes[k];
        if (k === 'hidden') this.hidden = false;
      },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null; },
      addEventListener(ev, cb) {
        if (!listeners.has(ev)) listeners.set(ev, []);
        listeners.get(ev).push(cb);
      },
      dispatchEvent(evName, extra = {}) {
        const ev = {
          defaultPrevented: false,
          preventDefault() { this.defaultPrevented = true; },
          stopPropagation() {},
          target: el,
          ...extra
        };
        (listeners.get(evName) || []).forEach(cb => cb(ev));
        return ev;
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
      contains(other) {
        if (other === this) return true;
        return this.children.some(c => c === other || (typeof c.contains === 'function' && c.contains(other)));
      },
      scrollIntoView() {},
      focus() {},
      click() {
        const res = typeof this.onclick === 'function' ? this.onclick() : undefined;
        this.dispatchEvent('click');
        return res;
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
        const html = String(v == null ? '' : v);
        this._rawInnerHTML = html;
        this._textContent = decodeHtml(html.replace(/<[^>]+>/g, ''));
        if (id === 'qlist-unit-filter') {
          const opts = [];
          const optRe = /<option\s+value="([^"]*)"[^>]*>([\s\S]*?)<\/option>/g;
          let m;
          while ((m = optRe.exec(html)) !== null) {
            opts.push({ value: decodeHtml(m[1]), text: decodeHtml(m[2]) });
          }
          this.options = opts;
        } else if (id === 'qlist-container') {
          if (html.includes('id="btn-qlist-more"')) {
            if (!elements.has('btn-qlist-more')) makeEl('button', 'btn-qlist-more');
          } else {
            elements.delete('btn-qlist-more');
          }
          const groups = [];
          const groupBlocks = html.split('<section class="qlist-unit-group').slice(1);
          for (const gBlk of groupBlocks) {
            const uidMatch = gBlk.match(/data-unit-id="([^"]*)"/);
            const expMatch = gBlk.match(/aria-expanded="(true|false)"/);
            const titleMatch = gBlk.match(/<span class="qlist-unit-title">([\s\S]*?)<\/span>/);
            const cntMatch = gBlk.match(/<span class="qlist-unit-count-badge">([\s\S]*?)<\/span>/);
            const favMatch = gBlk.match(/<span class="qlist-unit-fav-badge"[^>]*>([\s\S]*?)<\/span>/);
            const exclMatch = gBlk.match(/<span class="qlist-unit-excl-badge"[^>]*>([\s\S]*?)<\/span>/);
            const isBodyHidden = /<div class="qlist-unit-body"[^>]*\bhidden\b/.test(gBlk);
            const qids = [];
            const itemBlocks = gBlk.split('<div class="qlist-item ').slice(1);
            for (const ib of itemBlocks) {
              const qidM = ib.match(/data-qid="([^"]*)"/);
              if (qidM) qids.push(decodeHtml(qidM[1]));
            }
            groups.push({
              unitId: uidMatch ? decodeHtml(uidMatch[1]) : '',
              isCollapsedClass: gBlk.startsWith(' is-collapsed'),
              ariaExpanded: expMatch ? expMatch[1] : null,
              title: titleMatch ? decodeHtml(titleMatch[1]) : '',
              countBadge: cntMatch ? decodeHtml(cntMatch[1]) : '',
              favBadge: favMatch ? decodeHtml(favMatch[1]) : null,
              exclBadge: exclMatch ? decodeHtml(exclMatch[1]) : null,
              bodyHidden: isBodyHidden,
              qids
            });
          }
          this._unitGroups = groups;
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
    'gen-subject', 'gen-unit', 'file-drop-zone', 'quick-start-subjects',
    'qlist-container', 'qlist-stats', 'qlist-title', 'qlist-filter-bar', 'btn-qlist-edit',
    'qlist-unit-filter', 'btn-qlist-expand-all', 'btn-qlist-collapse-all',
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
  elements.get('qlist-unit-filter').value = 'all';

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
    {
      id: 'math1',
      name: '数学Ⅰ',
      category: '数学',
      units: [
        { id: 'math1-u1', name: '数と式' },
        { id: 'math1-u2', name: '集合と命題' },
        { id: 'math1-u3', name: '二次関数' },
        { id: 'math1-u4', name: '図形と計量' }
      ]
    }
  ];

  // あえて単元順をバラバラにして並べる（u3 -> u1 -> custom空 -> u2 -> custom未知）
  const mockQuestions = options.questions || [
    { id: 'q-u3-1', subjectId: 'math1', unitId: 'math1-u3', type: '選択', difficulty: 2, question: '二次関数Q1', choices: ['A', 'B', 'C', 'D'], answer: 'A', explanation: '' },
    { id: 'q-u1-1', subjectId: 'math1', unitId: 'math1-u1', type: '選択', difficulty: 1, question: '数と式Q1', choices: ['1', '2', '3', '4'], answer: '1', explanation: '' },
    { id: 'q-custom-empty', subjectId: 'math1', unitId: '', type: '記述', difficulty: 1, question: 'カスタム空単元', answer: '答え', explanation: '' },
    { id: 'q-u2-1', subjectId: 'math1', unitId: 'math1-u2', type: '○×', difficulty: 1, question: '集合と命題Q1', answer: '○', explanation: '' },
    { id: 'q-u1-2', subjectId: 'math1', unitId: 'math1-u1', type: '記述', difficulty: 2, question: '数と式Q2', answer: 'x=2', explanation: '' },
    { id: 'q-custom-unknown', subjectId: 'math1', unitId: 'nonexistent-unit', type: '○×', difficulty: 3, question: 'カスタム未知単元', answer: '×', explanation: '' }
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
      querySelector: () => null,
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

  return {
    ctx,
    elements,
    makeEl,
    windowListeners,
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    }
  };
}

// ---------------------------------------------------------------------------
// 1. subjects.json 単元順グループ化 + 「その他」フォールバック + バッジ表示
// ---------------------------------------------------------------------------
test('単元ごとグループ化: subjects.json の単元順・空単元スキップ・「その他」末尾フォールバック・件数/Fav/除外バッジ', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  Storage.setFavorite('q-u1-1', true);
  Storage.setFavorite('q-u1-2', true);
  Storage.setExcluded('q-u1-2', true);
  Storage.setExcluded('q-custom-unknown', true);

  App.openSubjectSetup('math1');
  App.openQuestionList();

  const container = env.elements.get('qlist-container');
  const groups = container._unitGroups;

  // math1-u4 は0件のためスキップ、順序は u1 -> u2 -> u3 -> __other__
  assert.deepStrictEqual(
    groups.map(g => g.unitId),
    ['math1-u1', 'math1-u2', 'math1-u3', '__other__']
  );
  assert.deepStrictEqual(
    groups.map(g => g.title),
    ['数と式', '集合と命題', '二次関数', 'その他']
  );

  // 各単元内の問題順序とID
  assert.deepStrictEqual(groups[0].qids, ['q-u1-1', 'q-u1-2']);
  assert.deepStrictEqual(groups[1].qids, ['q-u2-1']);
  assert.deepStrictEqual(groups[2].qids, ['q-u3-1']);
  assert.deepStrictEqual(groups[3].qids, ['q-custom-empty', 'q-custom-unknown']);

  // バッジ表示（>0 のみ表示）
  assert.strictEqual(groups[0].countBadge, '2問');
  assert(groups[0].favBadge.includes('<svg') && groups[0].favBadge.includes('data-icon="star"'));
  assert.strictEqual(groups[0].favBadge.replace(/<[^>]+>/g, '').trim(), '2');
  assert(groups[0].exclBadge.includes('<svg') && groups[0].exclBadge.includes('data-icon="ban"'));
  assert.strictEqual(groups[0].exclBadge.replace(/<[^>]+>/g, '').trim(), '1');

  assert.strictEqual(groups[1].countBadge, '1問');
  assert.strictEqual(groups[1].favBadge, null);
  assert.strictEqual(groups[1].exclBadge, null);

  assert.strictEqual(groups[3].countBadge, '2問');
  assert.strictEqual(groups[3].favBadge, null);
  assert(groups[3].exclBadge.includes('<svg') && groups[3].exclBadge.includes('data-icon="ban"'));
  assert.strictEqual(groups[3].exclBadge.replace(/<[^>]+>/g, '').trim(), '1');

  // 初期状態はすべて展開済み
  for (const g of groups) {
    assert.strictEqual(g.ariaExpanded, 'true');
    assert.strictEqual(g.isCollapsedClass, false);
    assert.strictEqual(g.bodyHidden, false);
  }
  assert.strictEqual(env.elements.get('btn-qlist-expand-all').disabled, true);
  assert.strictEqual(env.elements.get('btn-qlist-collapse-all').disabled, false);
});

// ---------------------------------------------------------------------------
// 2. アコーディオン開閉 & お気に入り/除外/削除/編集再描画での開閉状態保持
// ---------------------------------------------------------------------------
test('アコーディオン開閉状態: toggleQlistUnit / すべて展開・折りたたみ・再描画での unitId ごと状態保持', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  App.openSubjectSetup('math1');
  App.openQuestionList();

  // 単体折りたたみ（フォールバック再描画パス）
  assert.strictEqual(App.toggleQlistUnit('math1-u1'), false);
  let groups = env.elements.get('qlist-container')._unitGroups;
  assert.strictEqual(groups[0].ariaExpanded, 'false');
  assert.strictEqual(groups[0].isCollapsedClass, true);
  assert.strictEqual(groups[0].bodyHidden, true);
  assert.strictEqual(groups[1].ariaExpanded, 'true');
  assert.strictEqual(env.elements.get('btn-qlist-expand-all').disabled, false);
  assert.strictEqual(env.elements.get('btn-qlist-collapse-all').disabled, false);

  // お気に入り・除外・編集モード切替の再描画でも math1-u1 は閉じたまま維持される
  App.toggleQuestionFavorite('q-u2-1');
  App.toggleQuestionExclude('q-u3-1');
  App.toggleQuestionEditMode();
  groups = env.elements.get('qlist-container')._unitGroups;
  assert.strictEqual(groups[0].unitId, 'math1-u1');
  assert.strictEqual(groups[0].ariaExpanded, 'false', 'お気に入り/除外/編集モード切替後も閉じた状態を保持');
  assert.strictEqual(groups[0].bodyHidden, true);
  assert.strictEqual(groups[1].ariaExpanded, 'true');

  // 削除後の再描画でも開閉状態を保持
  App.deleteQuestion('q-u2-1');
  const confirmOk = env.elements.get('modal-confirm').querySelector('.btn-confirm-ok');
  await confirmOk.click();
  await Promise.resolve();
  await Promise.resolve();
  groups = env.elements.get('qlist-container')._unitGroups;
  assert.strictEqual(groups[0].unitId, 'math1-u1');
  assert.strictEqual(groups[0].ariaExpanded, 'false', '削除再描画後も math1-u1 は閉じたまま');

  // DOM要素を渡すインプレース開閉パス
  const mockGroupEl = env.makeEl('section', '', ['qlist-unit-group']);
  const mockBtnEl = env.makeEl('button', '', ['qlist-unit-header']);
  const mockBodyEl = env.makeEl('div', '', ['qlist-unit-body']);
  mockBtnEl.closest = (sel) => (sel === '.qlist-unit-group' ? mockGroupEl : null);
  mockGroupEl.querySelector = (sel) => (sel === '.qlist-unit-body' ? mockBodyEl : null);

  assert.strictEqual(App.toggleQlistUnit('math1-u3', mockBtnEl), false);
  assert.strictEqual(mockBtnEl.getAttribute('aria-expanded'), 'false');
  assert.strictEqual(mockGroupEl.classList.contains('is-collapsed'), true);
  assert.strictEqual(mockBodyEl.hidden, true);

  assert.strictEqual(App.toggleQlistUnit('math1-u3', mockBtnEl), true);
  assert.strictEqual(mockBtnEl.getAttribute('aria-expanded'), 'true');
  assert.strictEqual(mockGroupEl.classList.contains('is-collapsed'), false);
  assert.strictEqual(mockBodyEl.hidden, false);

  // すべて折りたたむ / すべて展開
  App.collapseAllQlistUnits();
  groups = env.elements.get('qlist-container')._unitGroups;
  assert(groups.every(g => g.ariaExpanded === 'false' && g.bodyHidden && g.isCollapsedClass));
  assert.strictEqual(env.elements.get('btn-qlist-expand-all').disabled, false);
  assert.strictEqual(env.elements.get('btn-qlist-collapse-all').disabled, true);

  App.expandAllQlistUnits();
  groups = env.elements.get('qlist-container')._unitGroups;
  assert(groups.every(g => g.ariaExpanded === 'true' && !g.bodyHidden && !g.isCollapsedClass));
  assert.strictEqual(env.elements.get('btn-qlist-expand-all').disabled, true);
  assert.strictEqual(env.elements.get('btn-qlist-collapse-all').disabled, false);

  // 再びモーダルを開いた時はすべて展開状態へリセット
  App.collapseAllQlistUnits();
  App.openQuestionList();
  groups = env.elements.get('qlist-container')._unitGroups;
  assert(groups.every(g => g.ariaExpanded === 'true'));
  assert.strictEqual(Storage.isFavorite('q-u2-1'), false, '削除時にfavoritesもクリーンアップされる');
});

// ---------------------------------------------------------------------------
// 3. #qlist-unit-filter と #qlist-filter-bar の連携
// ---------------------------------------------------------------------------
test('単元クイックフィルタ (#qlist-unit-filter) と すべて/お気に入り/除外済みフィルタの併用', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  Storage.setFavorite('q-u1-1', true);
  Storage.setFavorite('q-u3-1', true);
  Storage.setExcluded('q-u1-2', true);

  App.openSubjectSetup('math1');
  App.openQuestionList();

  const unitSelect = env.elements.get('qlist-unit-filter');
  assert.deepStrictEqual(
    unitSelect.options.map(o => o.value),
    ['all', 'math1-u1', 'math1-u2', 'math1-u3', '__other__']
  );
  assert.strictEqual(unitSelect.options[0].text, 'すべての単元 (6)');
  assert.strictEqual(unitSelect.options[1].text, '数と式 (2)');

  // 「数と式」のみ選択
  App.setQlistUnitFilter('math1-u1');
  let groups = env.elements.get('qlist-container')._unitGroups;
  assert.deepStrictEqual(groups.map(g => g.unitId), ['math1-u1']);
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 2 問');

  // フィルタバーカウントも選択単元に連動する
  const filterBtns = env.elements.get('qlist-filter-bar').querySelectorAll('[data-qlist-filter]');
  assert.strictEqual(filterBtns[0].textContent, 'すべて (2)');
  assert.strictEqual(filterBtns[1].textContent.trim(), 'お気に入り (1)');
  assert(filterBtns[1].innerHTML.includes('<svg') && filterBtns[1].innerHTML.includes('data-icon="star"'));
  assert.strictEqual(filterBtns[2].textContent.trim(), '除外済み (1)');
  assert(filterBtns[2].innerHTML.includes('<svg') && filterBtns[2].innerHTML.includes('data-icon="ban"'));

  // 単元フィルタ + お気に入りモード併用
  App.setQlistFilter('favorites');
  groups = env.elements.get('qlist-container')._unitGroups;
  assert.deepStrictEqual(groups[0].qids, ['q-u1-1']);
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 1 問');

  // 単元フィルタ + 除外済みモードで0件単元へ切り替え
  App.setQlistFilter('excluded');
  App.setQlistUnitFilter('math1-u2');
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 0 問');
  assert(env.elements.get('qlist-container').innerHTML.includes('出題除外された問題はありません'));

  // 「その他」単元でフィルタ
  App.setQlistFilter('all');
  App.setQlistUnitFilter('__other__');
  groups = env.elements.get('qlist-container')._unitGroups;
  assert.deepStrictEqual(groups.map(g => g.unitId), ['__other__']);
  assert.deepStrictEqual(groups[0].qids, ['q-custom-empty', 'q-custom-unknown']);
});

// ---------------------------------------------------------------------------
// 4. 単元グループ内での長押し正解表示（マウス・タッチ・キーボード・選択防止）
// ---------------------------------------------------------------------------
test('単元グループ内で長押し正解表示（タッチ・キーボード・コンテキストメニュー/テキスト選択防止）が動作する', async () => {
  const env = createHarness();
  await env.boot();
  const { App } = env.ctx;

  App.openSubjectSetup('math1');
  App.openQuestionList();

  const container = env.elements.get('qlist-container');
  let revealed = false;
  let ariaPressed = 'false';
  let bodyAriaHidden = 'true';

  const triggerEl = {
    setAttribute(k, v) { if (k === 'aria-pressed') ariaPressed = v; },
    closest: (sel) => (sel === '.qlist-answer' ? boxEl : null)
  };
  const bodyEl = {
    setAttribute(k, v) { if (k === 'aria-hidden') bodyAriaHidden = v; }
  };
  const boxEl = {
    classList: { toggle: (c, f) => { if (c === 'is-revealed') revealed = Boolean(f); } },
    setAttribute() {},
    querySelector: (sel) => (sel === '.qlist-reveal-trigger' ? triggerEl : (sel === '.qlist-answer-body' ? bodyEl : null)),
    contains: (other) => other === boxEl || other === triggerEl || other === bodyEl
  };
  container.children.push(boxEl);

  // タッチ長押し
  container.dispatchEvent('pointerdown', {
    pointerType: 'touch',
    pointerId: 7,
    target: { closest: (sel) => (sel === '.qlist-answer' ? boxEl : null) }
  });
  assert.strictEqual(revealed, true);
  assert.strictEqual(ariaPressed, 'true');
  assert.strictEqual(bodyAriaHidden, 'false');

  // コンテキストメニュー・テキスト選択防止
  const ctxEv = container.dispatchEvent('contextmenu', {
    target: { closest: (sel) => (sel === '.qlist-answer' ? boxEl : null) }
  });
  assert.strictEqual(ctxEv.defaultPrevented, true);
  const selEv = container.dispatchEvent('selectstart', {
    target: { closest: (sel) => (sel === '.qlist-answer' ? boxEl : null) }
  });
  assert.strictEqual(selEv.defaultPrevented, true);

  container.dispatchEvent('pointerup', { pointerId: 7 });
  assert.strictEqual(revealed, false);
  assert.strictEqual(ariaPressed, 'false');
  assert.strictEqual(bodyAriaHidden, 'true');

  // キーボード Space 長押し
  const kdEv = container.dispatchEvent('keydown', {
    key: ' ',
    code: 'Space',
    target: { closest: (sel) => (sel === '.qlist-reveal-trigger' ? triggerEl : null) }
  });
  assert.strictEqual(kdEv.defaultPrevented, true);
  assert.strictEqual(revealed, true);

  container.dispatchEvent('keyup', {
    key: ' ',
    code: 'Space',
    target: { closest: (sel) => (sel === '.qlist-reveal-trigger' ? triggerEl : null) }
  });
  assert.strictEqual(revealed, false);
});

// ---------------------------------------------------------------------------
// 5. #btn-qlist-more ページネーション & Check #16 マークアップ契約
// ---------------------------------------------------------------------------
test('ページネーション (#btn-qlist-more) と <div class="qlist-item " マークアップ契約', async () => {
  const manyQuestions = [];
  for (let u = 1; u <= 3; u++) {
    for (let i = 1; i <= 150; i++) {
      manyQuestions.push({
        id: `m-u${u}-${i}`,
        subjectId: 'math1',
        unitId: `math1-u${u}`,
        type: '選択',
        difficulty: 1,
        question: `U${u} Q${i}`,
        choices: ['A', 'B', 'C', 'D'],
        answer: 'A',
        explanation: ''
      });
    }
  }
  const env = createHarness({ questions: manyQuestions });
  await env.boot();
  const { App } = env.ctx;

  App.openSubjectSetup('math1');
  App.openQuestionList();

  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 450 問（先頭 200 問を表示中）');
  let groups = env.elements.get('qlist-container')._unitGroups;
  assert.deepStrictEqual(groups.map(g => g.unitId), ['math1-u1', 'math1-u2']);
  assert.strictEqual(groups[0].countBadge, '150問');
  assert.strictEqual(groups[1].countBadge, '50/150問');
  assert(env.elements.has('btn-qlist-more'), '#btn-qlist-more が存在する');

  // 200 -> 400
  env.elements.get('btn-qlist-more').onclick();
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 450 問（先頭 400 問を表示中）');
  groups = env.elements.get('qlist-container')._unitGroups;
  assert.deepStrictEqual(groups.map(g => g.unitId), ['math1-u1', 'math1-u2', 'math1-u3']);
  assert.strictEqual(groups[1].countBadge, '150問');
  assert.strictEqual(groups[2].countBadge, '100/150問');

  // 400 -> 450 (全件表示完了で #btn-qlist-more 消滅)
  env.elements.get('btn-qlist-more').onclick();
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 450 問');
  assert(!env.elements.has('btn-qlist-more'), '全件表示後に #btn-qlist-more が消える');

  // Check #16 と同一の分割パーサで 450 件すべて抽出できること
  const html = env.elements.get('qlist-container').innerHTML;
  const blocks = html.split('<div class="qlist-item ').slice(1);
  assert.strictEqual(blocks.length, 450);

  // 500件展開後に特定単元へ切り替えても正常に表示され、他の単元へ飛べる
  App.setQlistUnitFilter('math1-u3');
  assert.strictEqual(env.elements.get('qlist-stats').textContent, '全 150 問');
  assert.strictEqual(env.elements.get('qlist-container')._unitGroups[0].qids.length, 150);

  // HTML / CSS スコープ確認
  const indexHtml = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  assert(indexHtml.includes('id="qlist-unit-filter"'));
  assert(indexHtml.includes('id="btn-qlist-expand-all"'));
  assert(indexHtml.includes('id="btn-qlist-collapse-all"'));
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert(css.includes('/* === SWARM: worker-list-by-unit === */'));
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
  console.log(`\n=== List by Unit Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
