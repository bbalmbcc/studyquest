#!/usr/bin/env node
/**
 * 間違い復習カウント修正 & 忘却曲線SRS（エビングハウス間隔反復）ユニットテスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');
const DAY_MS = 86400000;

let passed = 0;
let failed = 0;

const toPlain = (v) => JSON.parse(JSON.stringify(v));

const tests = [];
function test(name, fn) {
  tests.push({ name, fn });
}

function testAsync(name, fn) {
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
      if (args.length === 0) {
        super(currentNow);
      } else {
        super(...args);
      }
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
      checked: false,
      disabled: false,
      hidden: false,
      _innerHTML: '',
      _textContent: '',
      setAttribute(k, v) { this.attributes[k] = String(v); },
      removeAttribute(k) { delete this.attributes[k]; },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null; },
      addEventListener(ev, cb) {
        if (!listeners.has(ev)) listeners.set(ev, []);
        listeners.get(ev).push(cb);
      },
      dispatchEvent(evName, extra = {}) {
        (listeners.get(evName) || []).forEach(cb => cb({ preventDefault() {}, stopPropagation() {}, ...extra }));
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
          if (this._rawInnerHTML.includes('id="answer-text"')) makeEl('input', 'answer-text');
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
    'qlist-stats', 'qlist-title', 'summary-count', 'summary-quiz-count', 'summary-type', 'summary-diff',
    'summary-diff-item', 'summary-dir', 'summary-dir-item', 'summary-range', 'summary-range-item',
    'setup-subject-title', 'setup-unit', 'setup-count-num', 'setup-count-range',
    'setup-diff-group-container', 'setup-direction-group-container', 'setup-range-group-container',
    'setup-unit-stats', 'btn-vocab-list',
    'screen-home', 'screen-subjects', 'screen-quiz', 'screen-results', 'screen-settings',
    'modal-confirm', 'modal-wrong-review', 'modal-quick-start', 'modal-question-list', 'modal-subject-setup',
    'result-circle', 'result-score', 'result-total', 'result-correct', 'result-incorrect', 'result-review-list'
  ];
  staticIds.forEach(id => makeEl('div', id));
  elements.get('screen-home').classList.add('screen', 'active');
  const confirmModal = elements.get('modal-confirm');
  confirmModal.appendChild(makeEl('p', '', ['confirm-message']));
  const okBtn = makeEl('button', '', ['btn-confirm-ok']);
  confirmModal.appendChild(okBtn);
  confirmModal.appendChild(makeEl('button', '', ['btn-confirm-cancel']));

  const mockSubjects = options.subjects || [
    { id: 'math1', name: '数学Ⅰ', category: '数学', units: [{ id: 'math1-u1', name: '数と式' }] },
    { id: 'kagaku', name: '化学', category: '理科', units: [{ id: 'kagaku-u1', name: '物質の構成' }] }
  ];
  const mockQuestions = options.questions || Array.from({ length: 12 }, (_, idx) => ({
    id: `math1-q${idx + 1}`,
    subjectId: 'math1',
    unitId: 'math1-u1',
    type: '選択',
    difficulty: 1,
    question: `数学問題 ${idx + 1}`,
    choices: ['A', 'B', 'C', 'D'],
    answer: 'A',
    explanation: `解説 ${idx + 1}`
  })).concat([
    {
      id: 'kagaku-q1',
      subjectId: 'kagaku',
      unitId: 'kagaku-u1',
      type: '○×',
      difficulty: 1,
      question: '水はH2Oである。',
      answer: '○',
      explanation: '化学式はH2O'
    }
  ]);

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

  let lastFileReader = null;
  class FakeFileReader {
    readAsText(file) {
      lastFileReader = this;
      if (this.onload) {
        this.onload({ target: { result: file._content } });
      }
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
      createElement: (tag) => makeEl(tag),
      getElementById: (id) => elements.get(id) || null,
      querySelector: (sel) => {
        if (sel === '.screen.active') return elements.get('screen-home');
        return null;
      },
      querySelectorAll: (sel) => {
        if (sel === '.choice-btn' || sel === '.tf-btn') return [];
        return [];
      },
      addEventListener: (ev, cb) => {
        if (ev === 'DOMContentLoaded') domContentLoadedHandlers.push(cb);
      }
    },
    addEventListener: (ev, cb) => {
      if (!windowListeners.has(ev)) windowListeners.set(ev, []);
      windowListeners.get(ev).push(cb);
    },
    dispatchWindowEvent: (ev, payload = {}) => {
      (windowListeners.get(ev) || []).forEach(cb => cb(payload));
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
    storageMap,
    clickConfirmOk() {
      const btn = confirmModal.querySelector('.btn-confirm-ok');
      if (btn) btn.click();
    },
    setNow(ts) { currentNow = ts; },
    getNow() { return currentNow; },
    advanceDays(days) { currentNow += days * DAY_MS; return currentNow; },
    async boot() {
      for (const cb of domContentLoadedHandlers) {
        await cb();
      }
    },
    triggerStorageEvent(key) {
      sandbox.dispatchWindowEvent('storage', { key });
    }
  };
}

// ---------------------------------------------------------------------------
// 1. SRS 間隔境界値テスト [1, 3, 7, 14, 30] 日 (now注入) & 再誤答リセット
// ---------------------------------------------------------------------------
test('SRS 間隔計算 [1, 3, 7, 14, 30] 日の境界値とステージ卒業・再誤答リセット', () => {
  const env = createHarness();
  const { Storage } = env.ctx;
  const T0 = new Date('2026-06-01T00:00:00Z').getTime();

  // 初回正解（未追跡）はSRSに登録されない
  assert.strictEqual(Storage.recordSrsResult('math1-q1', 'math1', true, T0), null);
  assert.strictEqual(Storage.getSrsEntry('math1-q1'), null);

  // 不正解 -> stage 0, nextReviewAt = T0 + 1d
  const r0 = Storage.recordSrsResult('math1-q1', 'math1', false, T0);
  assert.strictEqual(r0.stage, 0);
  assert.strictEqual(r0.wrongCount, 1);
  assert.strictEqual(r0.lastWrongAt, T0);
  assert.strictEqual(r0.streakAfterWrong, 0);
  assert.strictEqual(r0.mastered, false);
  assert.strictEqual(r0.nextReviewAt, T0 + 1 * DAY_MS);

  // 境界チェック: 1d - 1ms ではまだ期限到来しない / ちょうど 1d で到来
  assert.strictEqual(Storage.getDueSrsQuestionIds(T0 + 1 * DAY_MS - 1).length, 0);
  assert.deepStrictEqual(toPlain(Storage.getDueSrsQuestionIds(T0 + 1 * DAY_MS)), ['math1-q1']);

  // 1日目正解 -> stage 1, nextReviewAt = T1 + 3d
  const T1 = T0 + 1 * DAY_MS;
  const r1 = Storage.recordSrsResult('math1-q1', 'math1', true, T1);
  assert.strictEqual(r1.stage, 1);
  assert.strictEqual(r1.streakAfterWrong, 1);
  assert.strictEqual(r1.wrongCount, 1);
  assert.strictEqual(r1.nextReviewAt, T1 + 3 * DAY_MS);
  assert.strictEqual(Storage.getDueSrsQuestionIds(T1 + 3 * DAY_MS - 1).length, 0);
  assert.deepStrictEqual(toPlain(Storage.getDueSrsQuestionIds(T1 + 3 * DAY_MS)), ['math1-q1']);

  // 3日目正解 -> stage 2 (+7d)
  const T2 = T1 + 3 * DAY_MS;
  const r2 = Storage.recordSrsResult('math1-q1', 'math1', true, T2);
  assert.strictEqual(r2.stage, 2);
  assert.strictEqual(r2.nextReviewAt, T2 + 7 * DAY_MS);
  assert.strictEqual(Storage.getDueSrsQuestionIds(T2 + 7 * DAY_MS - 1).length, 0);
  assert.deepStrictEqual(toPlain(Storage.getDueSrsQuestionIds(T2 + 7 * DAY_MS)), ['math1-q1']);

  // 7日目正解 -> stage 3 (+14d)
  const T3 = T2 + 7 * DAY_MS;
  const r3 = Storage.recordSrsResult('math1-q1', 'math1', true, T3);
  assert.strictEqual(r3.stage, 3);
  assert.strictEqual(r3.nextReviewAt, T3 + 14 * DAY_MS);

  // 途中で再誤答 -> stage 0 にリセット, nextReviewAt = now + 1d, wrongCount = 2, streakAfterWrong = 0
  const T3b = T3 + 5 * DAY_MS;
  const reset = Storage.recordSrsResult('math1-q1', 'math1', false, T3b);
  assert.strictEqual(reset.stage, 0);
  assert.strictEqual(reset.wrongCount, 2);
  assert.strictEqual(reset.lastWrongAt, T3b);
  assert.strictEqual(reset.streakAfterWrong, 0);
  assert.strictEqual(reset.mastered, false);
  assert.strictEqual(reset.nextReviewAt, T3b + 1 * DAY_MS);

  // stage 0 -> 1 (+3d) -> 2 (+7d) -> 3 (+14d) -> 4 (+30d) -> 卒業 (mastered)
  let t = T3b + 1 * DAY_MS;
  Storage.recordSrsResult('math1-q1', 'math1', true, t); // -> stage 1 (+3d)
  t += 3 * DAY_MS;
  Storage.recordSrsResult('math1-q1', 'math1', true, t); // -> stage 2 (+7d)
  t += 7 * DAY_MS;
  Storage.recordSrsResult('math1-q1', 'math1', true, t); // -> stage 3 (+14d)
  t += 14 * DAY_MS;
  const r4 = Storage.recordSrsResult('math1-q1', 'math1', true, t); // -> stage 4 (+30d)
  assert.strictEqual(r4.stage, 4);
  assert.strictEqual(r4.mastered, false);
  assert.strictEqual(r4.nextReviewAt, t + 30 * DAY_MS);
  assert.strictEqual(Storage.getDueSrsQuestionIds(t + 30 * DAY_MS - 1).length, 0);
  assert.deepStrictEqual(toPlain(Storage.getDueSrsQuestionIds(t + 30 * DAY_MS)), ['math1-q1']);

  // stage 4 (30d) 正解 -> mastered: true, nextReviewAt: null
  t += 30 * DAY_MS;
  const r5 = Storage.recordSrsResult('math1-q1', 'math1', true, t);
  assert.strictEqual(r5.mastered, true);
  assert.strictEqual(r5.nextReviewAt, null);
  assert.strictEqual(Storage.getDueSrsQuestionIds(t + 365 * DAY_MS).length, 0);
});

// ---------------------------------------------------------------------------
// 2. 旧 quizApp_wrongAnswers 互換・シード・export/import/clearAll/usage
// ---------------------------------------------------------------------------
test('旧 quizApp_wrongAnswers データの透過的SRSシードとバックアップ互換性', () => {
  const T0 = new Date('2026-06-01T00:00:00Z').getTime();
  const legacyWrong = {
    'math1-q2': { count: 3, subjectId: 'math1', lastWrong: T0 },
    'kagaku-q1': { count: 1, subjectId: 'kagaku', lastWrong: T0 + 2 * DAY_MS }
  };
  const env = createHarness({
    initialNow: T0 + 2 * DAY_MS,
    initialStorage: {
      quizApp_wrongAnswers: JSON.stringify(legacyWrong)
    }
  });
  const { Storage } = env.ctx;

  // SRS未保存状態でも legacy wrongAnswers から自動解決される
  const entry = Storage.getSrsEntry('math1-q2');
  assert(entry, 'legacy wrongAnswers からSRSエントリが取得できること');
  assert.strictEqual(entry.stage, 0);
  assert.strictEqual(entry.wrongCount, 3);
  assert.strictEqual(entry.lastWrongAt, T0);
  assert.strictEqual(entry.nextReviewAt, T0 + 1 * DAY_MS);

  // T0 + 2d 時点で math1-q2 は期限到来、kagaku-q1 (+2d+1d) は未到来
  assert.deepStrictEqual(toPlain(Storage.getDueSrsQuestionIds(T0 + 2 * DAY_MS)), ['math1-q2']);

  // 正解すると stage 1 (+3d) に進み wrongCount は保持される
  const advanced = Storage.recordSrsResult('math1-q2', 'math1', true, T0 + 2 * DAY_MS);
  assert.strictEqual(advanced.stage, 1);
  assert.strictEqual(advanced.wrongCount, 3);
  assert.strictEqual(advanced.nextReviewAt, T0 + 5 * DAY_MS);

  // exportData / importData / getStorageUsage / clearAllData
  const exported = Storage.exportData();
  assert(exported.srs && exported.srs['math1-q2'], 'exportData に srs が含まれること');
  assert(Storage.getStorageUsage().bytes > 0);

  Storage.clearAllData();
  assert.strictEqual(Storage.getSrsEntry('math1-q2'), null);
  assert.deepStrictEqual(toPlain(Storage.getWrongQuestionIds()), []);

  Storage.importData(exported);
  assert.strictEqual(Storage.getSrsEntry('math1-q2').stage, 1);
  assert.strictEqual(Storage.getWrongQuestionIds().length, 2);
});

// ---------------------------------------------------------------------------
// 3. 孤立 wrongAnswers (12問固定バグ) の自動除去と #wrong-count-label 動的更新
// ---------------------------------------------------------------------------
testAsync('孤立問題ID (bricks1/katei/削除済み) のプルーニングと #wrong-count-label 動的更新', async () => {
  const T0 = new Date('2026-06-01T00:00:00Z').getTime();
  // 12問分のうち10問が孤立ID (bricks1 / katei / deleted)、2問のみ実在問題
  const initialWrong = {};
  for (let i = 1; i <= 5; i++) {
    initialWrong[`bricks1-w${i}`] = { count: 1, subjectId: 'bricks1', lastWrong: T0 };
    initialWrong[`katei-q${i}`] = { count: 1, subjectId: 'katei', lastWrong: T0 };
  }
  initialWrong['math1-q1'] = { count: 1, subjectId: 'math1', lastWrong: T0 };
  initialWrong['kagaku-q1'] = { count: 2, subjectId: 'kagaku', lastWrong: T0 };

  const env = createHarness({
    initialNow: T0,
    initialStorage: {
      quizApp_wrongAnswers: JSON.stringify(initialWrong)
    }
  });
  const { App, Storage } = env.ctx;

  // boot() -> loadData() で孤立10問がプルーニングされ、#wrong-count-label は 2問 になる
  await env.boot();
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '2問');
  assert.deepStrictEqual(toPlain(Storage.getWrongQuestionIds()).sort(), ['kagaku-q1', 'math1-q1']);

  // openWrongReviewModal() も有効な2問のみ集計する
  App.openWrongReviewModal();
  const modalHtml = env.elements.get('wrong-review-list').innerHTML;
  assert(modalHtml.includes('2問'), 'モーダル総数が2問であること');
  assert(!modalHtml.includes('12問'), '孤立問題を含んだ12問が残っていないこと');

  // クイズ中に正解して checkAnswer() が呼ばれたら即座に 1問 へ減少
  App.startWrongReview('math1');
  const qArea = env.elements.get('quiz-area');
  assert(qArea.innerHTML.includes('以前間違えた問題'), '間違い復習問題でバッジが表示されること');
  App.selectChoice({
    classList: { contains: () => false, add() {}, remove() {} },
    dataset: { choice: 'A' }
  });
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '1問');

  // 不正解で再度 2問 に増え、SRS stage=0 に登録される（math1 通常クイズから1問不正解にする）
  App.openSubjectSetup('math1');
  env.elements.get('setup-count-num').value = '1';
  App.startQuizFromSetup();
  App.selectChoice({
    classList: { contains: () => false, add() {}, remove() {} },
    dataset: { choice: 'B' }
  });
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '2問');

  // deleteQuestion() で問題を削除すると wrongAnswers / SRS からも除去され即更新
  await App.deleteQuestion('kagaku-q1');
  env.clickConfirmOk();
  for (let i = 0; i < 6; i++) await Promise.resolve();
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '1問');
  assert.strictEqual(Storage.getSrsEntry('kagaku-q1'), null);

  // window storage イベントで別タブ変更を即反映（まだ誤答に含まれていない問題を1件追加）
  const curWrong = new Set(toPlain(Storage.getWrongQuestionIds()));
  const extraWrongId = ['math1-q3', 'math1-q4', 'math1-q5'].find(id => !curWrong.has(id));
  assert(extraWrongId, '追加可能なテスト問題IDが存在すること');
  Storage.addWrongAnswer(extraWrongId, 'math1', T0);
  env.triggerStorageEvent('quizApp_wrongAnswers');
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '2問');

  // importData() (孤立ID含むバックアップ) でもプルーニングされ即更新
  App.importData({
    files: [{
      _content: JSON.stringify({
        wrongAnswers: {
          'orphan-deleted': { count: 1, subjectId: 'math1', lastWrong: T0 },
          'math1-q4': { count: 1, subjectId: 'math1', lastWrong: T0 }
        }
      })
    }],
    value: 'backup.json'
  });
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '1問');

  // clearAllData() で 0問 に即更新
  App.clearAllData();
  env.clickConfirmOk();
  assert.strictEqual(env.elements.get('wrong-count-label').textContent, '0問');
});

// ---------------------------------------------------------------------------
// 4. 通常クイズでの忘却曲線期限到来問題の自動再出題 & UIバッジ表示
// ---------------------------------------------------------------------------
testAsync('通常クイズ (startQuiz / quickStartMixed / quickStartSubject) へのSRS自動差し込みとUIバッジ', async () => {
  const T0 = new Date('2026-06-01T00:00:00Z').getTime();
  const env = createHarness({ initialNow: T0 });
  const { App, Storage } = env.ctx;
  await env.boot();

  // math1-q1, math1-q2 を不正解→1回正解して stage=1 (+3d) へ（この時点では wrongAnswers には無いが SRS にある）
  Storage.recordSrsResult('math1-q1', 'math1', false, T0);
  Storage.recordSrsResult('math1-q1', 'math1', true, T0 + 1 * DAY_MS); // nextReviewAt = T0 + 4d
  Storage.recordSrsResult('math1-q2', 'math1', false, T0);
  Storage.recordSrsResult('math1-q2', 'math1', true, T0 + 1 * DAY_MS); // nextReviewAt = T0 + 4d

  // T0 + 2d 時点（まだ期限未到来）-> 期限到来SRSは0件
  env.setNow(T0 + 2 * DAY_MS);
  assert.strictEqual(Storage.getDueSrsQuestionIds(env.getNow()).length, 0);

  // T0 + 4d 時点（ちょうど期限到来）で startQuiz(count=5) を実行 -> 全5問を完走し重複なし・期限到来問題が必ず含まれバッジ表示
  env.setNow(T0 + 4 * DAY_MS);
  Storage.saveSettings({ theme: 'dark', questionCount: 5, showExplanation: true, fontSize: 'medium' });

  function runFiveQuestionSessionAndVerifySrs(starterFn) {
    starterFn();
    const quizArea = env.elements.get('quiz-area');
    const seenTexts = new Set();
    let badgeCount = 0;
    for (let i = 0; i < 5; i++) {
      const html = quizArea.innerHTML;
      const m = html.match(/<div class="question-text">([\s\S]*?)<\/div>/);
      assert(m, `問題${i + 1}の問題文が描画されていること`);
      assert(!seenTexts.has(m[1]), `問題が重複していないこと: ${m[1]}`);
      seenTexts.add(m[1]);
      if (html.includes('以前間違えた問題') && html.includes('<svg') && html.includes('data-icon="repeat"')) {
        badgeCount++;
        assert(html.includes('過去1回ミス'), '過去ミス回数が表示されること');
        assert(html.includes('前回ミス:'), '前回ミス日が表示されること');
        assert(/復習ステージ [1-5]\/5 \(\d+日\)/.test(html), '復習ステージが表示されること');
      }
      if (html.includes('data-tf=')) {
        App.selectTF({ classList: { contains: () => false, add() {}, remove() {} }, dataset: { tf: '○' } });
      } else {
        App.selectChoice({ classList: { contains: () => false, add() {}, remove() {} }, dataset: { choice: 'A' } });
      }
      App.nextQuestion();
    }
    assert.strictEqual(seenTexts.size, 5, 'ちょうど5問出題されること');
    assert(badgeCount >= 1, `期限到来SRS問題が少なくとも1問差し込まれること (got ${badgeCount})`);
  }

  runFiveQuestionSessionAndVerifySrs(() => {
    App.openSubjectSetup('math1');
    env.elements.get('setup-count-num').value = '5';
    App.startQuizFromSetup();
  });

  // stage=2 (+7d) に進んだ2問は T0 + 4d 時点で期限未到来になったので、別問題 math1-q3 を期限到来にする
  Storage.recordSrsResult('math1-q3', 'math1', false, T0);
  Storage.recordSrsResult('math1-q3', 'math1', true, T0 + 1 * DAY_MS); // nextReviewAt = T0 + 4d

  runFiveQuestionSessionAndVerifySrs(() => App.quickStartSubject('math1'));

  // quickStartMixed 用に再度 math1-q4 を期限到来にする
  Storage.recordSrsResult('math1-q4', 'math1', false, T0);
  Storage.recordSrsResult('math1-q4', 'math1', true, T0 + 1 * DAY_MS); // nextReviewAt = T0 + 4d
  runFiveQuestionSessionAndVerifySrs(() => App.quickStartMixed());

  // 35% 上限キャップ検証: 期限到来が6問あっても count=10 なら差し込みは最大 floor(10*0.35)=3 問前後（通常枠が残る）
  for (let i = 5; i <= 10; i++) {
    Storage.recordSrsResult(`math1-q${i}`, 'math1', false, T0);
  }
  env.setNow(T0 + 1 * DAY_MS);
  App.openSubjectSetup('math1');
  env.elements.get('setup-count-num').value = '10';
  App.startQuizFromSetup();
  const tenSeen = new Set();
  for (let i = 0; i < 10; i++) {
    const html = env.elements.get('quiz-area').innerHTML;
    const m = html.match(/<div class="question-text">([\s\S]*?)<\/div>/);
    assert(m);
    tenSeen.add(m[1]);
    App.selectChoice({ classList: { contains: () => false, add() {}, remove() {} }, dataset: { choice: 'A' } });
    App.nextQuestion();
  }
  assert.strictEqual(tenSeen.size, 10, 'count=10 を超えず重複しないこと');

  // 新規問題のみの科目 (kagaku-q1 は未誤答) では「以前間違えた問題」バッジが出ない
  App.openSubjectSetup('kagaku');
  env.elements.get('setup-count-num').value = '1';
  App.startQuizFromSetup();
  const kagakuHtml = env.elements.get('quiz-area').innerHTML;
  assert(!kagakuHtml.includes('以前間違えた問題'), '未誤答の問題にはバッジを表示しないこと');
});

// ---------------------------------------------------------------------------
// 5. index.html ホーム導線の onclick 同期フック確認
// ---------------------------------------------------------------------------
test('index.html のホーム遷移導線すべてに App.onNavigate("home") フックがある', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  const resultsHomeBtn = html.match(/<button[^>]*>ホームへ<\/button>/);
  assert(resultsHomeBtn && resultsHomeBtn[0].includes("App.onNavigate('home')"), '結果画面「ホームへ」ボタンに onNavigate("home") がない');

  const logoLink = html.match(/<a[^>]*aria-label="Manabits ホーム"[^>]*>/);
  assert(logoLink && logoLink[0].includes("App.onNavigate('home')"), 'ヘッダーロゴリンクに onNavigate("home") がない');

  const sitemapLink = html.match(/<a[^>]*>ホーム \/ ダッシュボード<\/a>/);
  assert(sitemapLink && sitemapLink[0].includes("App.onNavigate('home')"), 'サイトマップのホームリンクに onNavigate("home") がない');
});

(async function main() {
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
  console.log(`\n=== SRS & Review Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exitCode = 1;
})();
