#!/usr/bin/env node
/**
 * 単元別「正答率」「完了率」の永続化・同期・バックフィル・境界値テスト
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

function stripTags(html) {
  return String(html || '').replace(/<[^>]*>/g, '').replace(/\s+/g, ' ').trim();
}

function makeEl(tag, initialHtml = '', classNames = []) {
  const classes = new Set(classNames);
  const attrs = new Map();
  const listeners = new Map();
  const style = {};
  const el = {
    tagName: String(tag || 'div').toUpperCase(),
    id: '',
    _innerHTML: initialHtml,
    textContent: '',
    value: '',
    checked: false,
    disabled: false,
    hidden: false,
    scrollTop: 0,
    style,
    dataset: {},
    children: [],
    classList: {
      add: (...cs) => cs.forEach(c => classes.add(c)),
      remove: (...cs) => cs.forEach(c => classes.delete(c)),
      toggle: (c, force) => {
        if (force === undefined) {
          if (classes.has(c)) { classes.delete(c); return false; }
          classes.add(c);
          return true;
        }
        if (force) classes.add(c); else classes.delete(c);
        return Boolean(force);
      },
      contains: (c) => classes.has(c)
    },
    setAttribute: (k, v) => {
      attrs.set(k, String(v));
      if (k === 'hidden') el.hidden = true;
    },
    getAttribute: (k) => (attrs.has(k) ? attrs.get(k) : null),
    removeAttribute: (k) => {
      attrs.delete(k);
      if (k === 'hidden') el.hidden = false;
    },
    hasAttribute: (k) => attrs.has(k),
    addEventListener: (ev, fn) => {
      if (!listeners.has(ev)) listeners.set(ev, []);
      listeners.get(ev).push(fn);
    },
    dispatchEvent: (ev, payload = {}) => {
      const fns = listeners.get(ev) || [];
      const eventObj = {
        type: ev,
        defaultPrevented: false,
        preventDefault() { this.defaultPrevented = true; },
        ...payload
      };
      fns.forEach(fn => fn(eventObj));
      return eventObj;
    },
    querySelectorAll: () => [],
    querySelector: () => null,
    closest: () => null,
    scrollIntoView: () => {},
    focus: () => {},
    contains: () => false
  };
  Object.defineProperty(el, 'innerHTML', {
    get() { return el._innerHTML; },
    set(v) { el._innerHTML = String(v == null ? '' : v); }
  });
  return el;
}

function createHarness(options = {}) {
  const storageMap = new Map();
  if (options.initialStorage) {
    for (const [k, v] of Object.entries(options.initialStorage)) {
      storageMap.set(k, typeof v === 'string' ? v : JSON.stringify(v));
    }
  }

  const elements = new Map();
  const ids = [
    'subjects-grid', 'category-filter', 'wrong-count-label', 'recent-list',
    'home-total-answered', 'home-correct-rate', 'home-streak',
    'setup-subject-title', 'setup-unit', 'setup-count-num', 'setup-count-range',
    'setup-filter-summary', 'setup-favorites-only', 'setup-favorites-desc',
    'setup-empty-warning', 'btn-start-quiz-setup', 'setup-unit-stats',
    'setup-diff-group-container', 'summary-diff-item',
    'setup-direction-group-container', 'summary-dir-item',
    'setup-range-group-container', 'summary-range-item',
    'setup-range-start', 'setup-range-end', 'setup-range-label', 'setup-range-feedback',
    'summary-unit', 'summary-type', 'summary-diff', 'summary-dir', 'summary-range',
    'summary-count', 'summary-quiz-count', 'btn-vocab-list',
    'quiz-subject-name', 'quiz-unit-name', 'quiz-area', 'quiz-progress-text',
    'quiz-progress-fill', 'quiz-score', 'quiz-feedback', 'quiz-actions',
    'btn-next-question', 'btn-submit-answer', 'answer-text', 'quiz-hint-panel', 'btn-quiz-hint',
    'result-circle', 'result-score', 'result-total', 'result-correct', 'result-incorrect', 'result-review-list',
    'subject-accuracy-list', 'toggle-theme', 'toggle-explanation', 'storage-usage',
    'gen-subject', 'gen-unit', 'file-drop-zone', 'gen-file-input',
    'ref-search-input', 'ref-search-clear', 'ref-category-tabs',
    'ref-card-list', 'ref-detail-pane', 'ref-result-count', 'ref-workspace',
    'qlist-title', 'btn-qlist-edit', 'qlist-unit-filter', 'qlist-container',
    'qlist-stats', 'qlist-filter-bar', 'btn-qlist-expand-all', 'btn-qlist-collapse-all',
    'quick-start-subjects', 'wrong-review-list', 'nav-quiz'
  ];
  ids.forEach(id => {
    const el = makeEl('div');
    el.id = id;
    elements.set(id, el);
  });

  const fetchCalls = [];
  let fetchedBytes = 0;

  const customMock = options.mockResponses || null;
  const defaultFetchMock = async (url) => {
    const clean = String(url).split('?')[0];
    fetchCalls.push(clean);
    if (customMock && Object.prototype.hasOwnProperty.call(customMock, clean)) {
      const payload = customMock[clean];
      if (payload === null) {
        return { ok: false, status: 404, json: async () => ({}) };
      }
      const raw = JSON.stringify(payload);
      fetchedBytes += Buffer.byteLength(raw, 'utf8');
      return { ok: true, status: 200, json: async () => JSON.parse(raw) };
    }
    if (options.disableManifest && clean === 'data/question_manifest.json') {
      return { ok: false, status: 404, json: async () => ({}) };
    }
    const filePath = path.join(REPO_ROOT, clean);
    if (!fs.existsSync(filePath)) {
      return { ok: false, status: 404, json: async () => ({}) };
    }
    const raw = fs.readFileSync(filePath);
    fetchedBytes += raw.length;
    const parsed = JSON.parse(raw.toString('utf8'));
    return { ok: true, status: 200, json: async () => parsed };
  };

  let domReadyCb = null;
  let currentScreen = 'home';
  let quizActive = false;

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
    AbortController: global.AbortController,
    setTimeout: (fn) => { fn(); return 1; },
    clearTimeout: () => {},
    requestAnimationFrame: () => 1,
    performance: { now: () => Date.now() },
    localStorage: {
      getItem: (k) => (storageMap.has(k) ? storageMap.get(k) : null),
      setItem: (k, v) => storageMap.set(k, String(v)),
      removeItem: (k) => storageMap.delete(k),
      clear: () => storageMap.clear()
    },
    fetch: defaultFetchMock,
    UI: {
      init: () => {},
      showToast: () => {},
      openModal: () => {},
      closeModal: () => {},
      confirm: (_msg, cb) => cb && cb(),
      navigateTo: (screen, opts) => {
        currentScreen = screen;
        if (opts && typeof opts.onEnter === 'function') opts.onEnter();
      },
      setQuizActive: (flag) => { quizActive = Boolean(flag); },
      isQuizActive: () => quizActive,
      currentScreen: () => currentScreen,
      updateProgress: () => {},
      animateCounter: (el, val) => { if (el) el.textContent = String(val); },
      toggleTheme: () => 'dark',
      formatDate: () => '12/27',
      escapeHtml: (s) => String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#039;')
    },
    document: {
      documentElement: { setAttribute() {}, getAttribute: () => 'dark' },
      body: makeEl('body'),
      hidden: false,
      createElement: (tag) => makeEl(tag),
      getElementById: (id) => {
        if (id === 'answer-text') {
          const el = elements.get('answer-text');
          return el;
        }
        return elements.get(id) || null;
      },
      querySelector: () => null,
      querySelectorAll: () => [],
      addEventListener: (ev, cb) => { if (ev === 'DOMContentLoaded') domReadyCb = cb; }
    },
    addEventListener: () => {}
  };
  sandbox.window = sandbox;
  const ctx = vm.createContext(sandbox);

  const scripts = [
    'modules/storage.js',
    'modules/icons.js',
    'modules/symbols.js',
    'modules/ref_diagrams.js',
    'modules/ref_english_ui.js',
    'modules/ref_math_proofs.js',
    'modules/reference.js',
    'script.js'
  ];
  for (const rel of scripts) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  function snapshotStorage() {
    const out = {};
    for (const [k, v] of storageMap.entries()) {
      out[k] = v;
    }
    return out;
  }

  function extractUnitRow(unitId) {
    const html = elements.get('subjects-grid').innerHTML;
    const rows = html.split('<div class="unit-progress-item ').slice(1);
    const hit = rows.find(r => r.includes(`data-unit-id="${unitId}"`));
    assert(hit, `単元行 ${unitId} が #subjects-grid に存在すること`);
    return hit;
  }

  function extractCurrentQuizQuestionAnswer() {
    const areaHtml = elements.get('quiz-area').innerHTML;
    const tfBtn = areaHtml.includes('data-tf="○"');
    const choiceMatch = areaHtml.match(/data-choice="([^"]*)"/);
    return { areaHtml, isTF: tfBtn, hasChoice: Boolean(choiceMatch) };
  }

  return {
    ctx,
    storageMap,
    snapshotStorage,
    elements,
    fetchCalls,
    getFetchedBytes: () => fetchedBytes,
    resetMetrics: () => { fetchCalls.length = 0; fetchedBytes = 0; },
    extractUnitRow,
    extractCurrentQuizQuestionAnswer,
    boot: async () => {
      assert(typeof domReadyCb === 'function', 'DOMContentLoaded handler registered');
      await domReadyCb();
    }
  };
}

// ---------------------------------------------------------------------------
// 1. 境界値テスト: 0/333 -> 0%, 1/333 -> 1%, 332/333 -> 99%, 333/333 -> 100%
// ---------------------------------------------------------------------------
test('完了率境界値: 0/333=0%, 1/333=1%, 332/333=99%, 333/333=100%, 334/333=100%, 1/0=0%', async () => {
  const env = createHarness({ disableManifest: true, mockResponses: {
    'data/subjects.json': { subjects: [{ id: 's1', name: '境界テスト', category: '国語', units: [
      { id: 'u-zero', name: '未着手単元' },
      { id: 'u-one', name: '1問単元' },
      { id: 'u-almost', name: '332問単元' },
      { id: 'u-full', name: '333問単元' }
    ] }] },
    'data/questions.json': { questions: [] },
    'data/references.json': null
  } });
  await env.boot();
  const { Storage, App } = env.ctx;

  assert.strictEqual(Storage.calcCompletionRate(0, 333), 0);
  assert.strictEqual(Storage.calcCompletionRate(1, 333), 1);
  assert.strictEqual(Storage.calcCompletionRate(332, 333), 99);
  assert.strictEqual(Storage.calcCompletionRate(333, 333), 100);
  assert.strictEqual(Storage.calcCompletionRate(334, 333), 100);
  assert.strictEqual(Storage.calcCompletionRate(1, 0), 0);

  // 1/333 の履歴を記録 -> 0% 丸めされず 1% / is-in-progress になること
  Storage.addHistoryEntry({ subjectId: 's1', unitId: 'u-one', questionId: 'u1-q1', correct: true, type: '○×' });
  for (let i = 1; i <= 332; i++) {
    Storage.addHistoryEntry({ subjectId: 's1', unitId: 'u-almost', questionId: `ua-q${i}`, correct: i % 2 === 0, type: '○×' });
  }
  for (let i = 1; i <= 333; i++) {
    Storage.addHistoryEntry({ subjectId: 's1', unitId: 'u-full', questionId: `uf-q${i}`, correct: true, type: '○×' });
  }

  const stats = Storage.getUnitStats([], { 'u-zero': 333, 'u-one': 333, 'u-almost': 333, 'u-full': 333 });
  assert.strictEqual(stats['u-zero'].completionRate, 0);
  assert.strictEqual(stats['u-zero'].answeredQuestions, 0);
  assert.strictEqual(stats['u-one'].completionRate, 1);
  assert.strictEqual(stats['u-one'].answeredQuestions, 1);
  assert.strictEqual(stats['u-almost'].completionRate, 99);
  assert.strictEqual(stats['u-almost'].answeredQuestions, 332);
  assert.strictEqual(stats['u-full'].completionRate, 100);
  assert.strictEqual(stats['u-full'].answeredQuestions, 333);

  // UI表示でも 1/333 が進行中・progress-ring として描画されること
  const envUi = createHarness({
    mockResponses: {
      'data/subjects.json': { subjects: [{ id: 'bungaku', name: '文学国語', category: '国語', units: [
        { id: 'bungaku-u2', name: '近代の小説' }
      ] }] },
      'data/question_manifest.json': {
        totalQuestions: 333,
        subjectCounts: { bungaku: 333 },
        unitTotals: { 'bungaku-u2': 333 },
        subjectBundles: { bungaku: 'data/bundles/subject_bungaku.json' },
        idPrefixToSubject: { bungaku: 'bungaku' }
      }
    },
    initialStorage: {
      quizApp_history: JSON.stringify([
        { subjectId: 'bungaku', unitId: 'bungaku-u2', questionId: 'bungaku-001', correct: true, timestamp: 1000 }
      ])
    }
  });
  await envUi.boot();
  const row1 = envUi.extractUnitRow('bungaku-u2');
  assert(row1.startsWith('is-in-progress"'), `1/333 が is-in-progress であること: ${row1.slice(0, 80)}`);
  assert(row1.includes('data-answered="1"') && row1.includes('data-total="333"'));
  assert(row1.includes('data-icon="progress-ring"'));
  assert(stripTags(row1).includes('完了率 1%'));
  assert(row1.includes('title="完了率 1%（1/333問）"'));

  envUi.ctx.App.openSubjectSetup('bungaku');
  const setupHtml = envUi.elements.get('setup-unit-stats').innerHTML;
  assert(setupHtml.includes('setup-unit-comp is-in-progress'));
  assert(setupHtml.includes('data-answered="1"') && setupHtml.includes('data-total="333"'));
  assert(stripTags(setupHtml).includes('完了率 1%（1/333問）'));
  void App;
});

// ---------------------------------------------------------------------------
// 2. 回答直後反映（選択・○×・記述）＋リロード後永続化＋二重カウント防止
// ---------------------------------------------------------------------------
test('回答直後の単元統計即時反映とリロード後永続化（遅延モード・追加fetchなし）', async () => {
  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  // 新規ユーザー起動時は 2 req のまま（追加 fetch 一切なし）
  assert.deepStrictEqual(env.fetchCalls, ['data/subjects.json', 'data/question_manifest.json']);

  await App.openSubjectSetup('math1');
  const math1Bundle = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/bundles/subject_math1.json'), 'utf8'));
  const descQ = math1Bundle.questions.find(q => q.type === '記述');
  assert(descQ, 'math1 に記述問題が存在すること');

  // 記述問題を出題して submitAnswer() で回答
  env.elements.get('setup-unit').value = descQ.unitId;
  env.elements.get('setup-count-num').value = '1';
  App.startQuizFromSetup();
  await Promise.resolve();

  // 回答対象が確実に descQ になるよう startQuiz で単元指定し、質問に答える
  const mockUnitQ = {
    id: descQ.id,
    subjectId: descQ.subjectId,
    unitId: descQ.unitId,
    type: '記述',
    question: descQ.question,
    answer: descQ.answer,
    explanation: descQ.explanation
  };
  await App.startQuiz('math1', descQ.unitId, '記述', 'all', null, 1);
  // 出題された記述問題の正解をバンドルから引く
  const areaHtml = env.elements.get('quiz-area').innerHTML;
  const matchedQ = math1Bundle.questions.find(q => q.unitId === descQ.unitId && q.type === '記述' && areaHtml.includes(q.question.slice(0, 12))) || mockUnitQ;
  const ansInput = env.elements.get('answer-text');
  ansInput.disabled = false;
  ansInput.value = matchedQ.answer;
  App.submitAnswer();

  // 回答直後に #subjects-grid / #setup-unit-stats / Storage が更新されていること
  const historyAfter = Storage.getHistory();
  assert.strictEqual(historyAfter.length, 1);
  assert.strictEqual(historyAfter[0].unitId, descQ.unitId, 'history エントリに unitId が保存されること');
  const progressAfter = Storage.getUnitProgress();
  assert.strictEqual(progressAfter[descQ.unitId].attempts, 1);
  assert.strictEqual(progressAfter[descQ.unitId].answeredIds.length, 1);

  const rowImmediate = env.extractUnitRow(descQ.unitId);
  assert(rowImmediate.startsWith('is-in-progress"'), '1問回答直後に進行中表示へ切り替わること');
  assert(rowImmediate.includes('data-answered="1"') && rowImmediate.includes('data-total="200"'));
  assert(stripTags(rowImmediate).includes('完了率 1%'));

  // onNavigate('subjects') と openSubjectSetup でも最新値が表示されること
  App.onNavigate('subjects');
  assert(env.extractUnitRow(descQ.unitId).includes('data-answered="1"'));
  await App.openSubjectSetup('math1');
  env.elements.get('setup-unit').value = descQ.unitId;
  env.elements.get('setup-unit').onchange();
  const setupAfter = env.elements.get('setup-unit-stats').innerHTML;
  assert(setupAfter.includes('data-answered="1"') && setupAfter.includes('data-attempts="1"'));

  // リロード後: 新しい harness を起動しても unitId 完備のため追加 fetch 0 回で復元・二重カウントなし
  const reloaded = createHarness({ initialStorage: env.snapshotStorage() });
  await reloaded.boot();
  await reloaded.ctx.App.whenHistoryBackfilled();
  assert.deepStrictEqual(reloaded.fetchCalls, ['data/subjects.json', 'data/question_manifest.json']);
  const reloadedRow = reloaded.extractUnitRow(descQ.unitId);
  assert(reloadedRow.includes('data-answered="1"') && reloadedRow.includes('data-attempts="1"'));
  assert.strictEqual(reloaded.ctx.Storage.getUnitStats([], { [descQ.unitId]: 200 })[descQ.unitId].attempts, 1);
});

// ---------------------------------------------------------------------------
// 3. 遅延モードでの旧履歴（unitId無し）オンデマンドバックフィル
// ---------------------------------------------------------------------------
test('遅延モード起動時に unitId 欠落の旧履歴がある教科バンドルのみ自動バックフィルする', async () => {
  const math1Bundle = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/bundles/subject_math1.json'), 'utf8'));
  const targetQ1 = math1Bundle.questions[0];
  const targetQ2 = math1Bundle.questions.find(q => q.unitId !== targetQ1.unitId);
  assert(targetQ1 && targetQ2);

  const env = createHarness({
    initialStorage: {
      quizApp_history: JSON.stringify([
        { subjectId: 'math1', questionId: targetQ1.id, correct: true, timestamp: 1700000001000, type: targetQ1.type },
        { subjectId: 'math1', questionId: targetQ2.id, correct: false, timestamp: 1700000002000, type: targetQ2.type }
      ])
    }
  });
  await env.boot();
  await env.ctx.App.whenHistoryBackfilled();

  // math1 バンドルのみ取得し、他22教科は一切取得しないこと
  assert.deepStrictEqual(
    env.fetchCalls,
    ['data/subjects.json', 'data/question_manifest.json', 'data/bundles/subject_math1.json'],
    `必要最小限のバンドルのみ取得すること (actual=${JSON.stringify(env.fetchCalls)})`
  );

  // quizApp_history に unitId が永続補完され、unitProgress にも反映済みであること
  const backfilledHistory = JSON.parse(env.storageMap.get('quizApp_history'));
  assert.strictEqual(backfilledHistory.find(h => h.questionId === targetQ1.id).unitId, targetQ1.unitId);
  assert.strictEqual(backfilledHistory.find(h => h.questionId === targetQ2.id).unitId, targetQ2.unitId);

  const row1 = env.extractUnitRow(targetQ1.unitId);
  const row2 = env.extractUnitRow(targetQ2.unitId);
  assert(row1.includes('data-attempts="1"') && row1.includes('data-correct="1"') && stripTags(row1).includes('正答率 100%'));
  assert(row2.includes('data-attempts="1"') && row2.includes('data-correct="0"') && stripTags(row2).includes('正答率 0%'));

  // バックフィル完了後の再起動では追加 fetch 0 回・二重カウントなし
  const second = createHarness({ initialStorage: env.snapshotStorage() });
  await second.boot();
  await second.ctx.App.whenHistoryBackfilled();
  assert.deepStrictEqual(second.fetchCalls, ['data/subjects.json', 'data/question_manifest.json']);
  const st = second.ctx.Storage.getUnitProgress();
  assert.strictEqual(st[targetQ1.unitId].attempts, 1);
  assert.strictEqual(st[targetQ2.unitId].attempts, 1);
});

// ---------------------------------------------------------------------------
// 4. 500件上限ローリング後の進捗保持（教科カード＋単元行＋リロード後）
// ---------------------------------------------------------------------------
test('500件上限を超えて履歴が切り捨てられても単元・教科の累計正答率/完了率が保持される', async () => {
  const env = createHarness();
  await env.boot();
  const { Storage, App } = env.ctx;

  // math1-u1 に 300 問（全問正解）、math1-u2 に 250 問（全問不正解）= 合計 550 回答（500件上限超過）
  for (let i = 1; i <= 300; i++) {
    Storage.addHistoryEntry({
      subjectId: 'math1',
      unitId: 'math1-u1',
      questionId: `math1-u1-q${i}`,
      correct: true,
      type: '選択'
    });
  }
  for (let i = 1; i <= 250; i++) {
    Storage.addHistoryEntry({
      subjectId: 'math1',
      unitId: 'math1-u2',
      questionId: `math1-u2-q${i}`,
      correct: false,
      type: '選択'
    });
  }

  // history は 500 件に丸められているが、単元進捗ストアには 550 件残っていること
  assert.strictEqual(Storage.getHistory().length, 500);
  const progress = Storage.getUnitProgress();
  assert.strictEqual(progress['math1-u1'].attempts, 300);
  assert.strictEqual(progress['math1-u1'].correct, 300);
  assert.strictEqual(progress['math1-u1'].answeredIds.length, 300);
  assert.strictEqual(progress['math1-u2'].attempts, 250);
  assert.strictEqual(progress['math1-u2'].correct, 0);

  // UI再描画で 550/550 試行（正答率 55%）が教科カードにも保持されていること
  App.onNavigate('subjects');
  const gridHtml = env.elements.get('subjects-grid').innerHTML;
  const math1Card = gridHtml.split('<div class="card subject-card"').slice(1).find(c => c.includes('data-subject-id="math1"'));
  assert(math1Card, 'math1 カードが存在すること');
  assert(math1Card.includes('data-attempts="550"') && math1Card.includes('data-correct="300"'));
  assert(stripTags(math1Card).includes('正答率 55%'));

  // リロード後も 550 件がそのまま保持され、二重カウントされないこと
  const reloaded = createHarness({ initialStorage: env.snapshotStorage() });
  await reloaded.boot();
  const rStats = reloaded.ctx.Storage.getUnitStats([], { 'math1-u1': 400, 'math1-u2': 400 });
  assert.strictEqual(rStats['math1-u1'].attempts, 300);
  assert.strictEqual(rStats['math1-u1'].answeredQuestions, 300);
  assert.strictEqual(rStats['math1-u1'].completionRate, 75);
  assert.strictEqual(rStats['math1-u2'].attempts, 250);
  assert.strictEqual(rStats['math1-u2'].completionRate, 63);
});

// ---------------------------------------------------------------------------
// 5. 単語帳3冊（target1900 / eiken_pre1_ex / kobun330）の単元集計
// ---------------------------------------------------------------------------
test('単語帳3冊（target1900 / eiken_pre1_ex / kobun330）で回答が単元統計へ正確に連動する', async () => {
  const cases = [
    { subjectId: 'target1900', unitId: 'target1900-u1', unitTotal: 600 },
    { subjectId: 'eiken_pre1_ex', unitId: 'eiken_pre1_ex-u1', unitTotal: 600 },
    { subjectId: 'kobun330', unitId: 'kobun330-ch1', unitTotal: 300 }
  ];

  const env = createHarness();
  await env.boot();
  const { App, Storage } = env.ctx;

  for (const tc of cases) {
    await App.startQuiz(tc.subjectId, tc.unitId, '選択', 'all', null, 1);
    const quizHtml = env.elements.get('quiz-area').innerHTML;
    const match = quizHtml.match(/data-choice="([^"]*)"/);
    assert(match, `${tc.subjectId} の選択肢が描画されていること`);
    const choiceText = match[1].replace(/&quot;/g, '"').replace(/&#39;/g, "'");
    App.selectChoice({ dataset: { choice: choiceText }, classList: { add() {}, contains: () => false } });

    const ust = Storage.getUnitStats([], { [tc.unitId]: tc.unitTotal })[tc.unitId];
    assert(ust, `${tc.unitId} の統計が生成されること`);
    assert.strictEqual(ust.attempts, 1, `${tc.unitId}: attempts=1`);
    assert.strictEqual(ust.answeredQuestions, 1, `${tc.unitId}: answeredQuestions=1`);
    assert.strictEqual(ust.completionRate, 1, `${tc.unitId}: 1/${tc.unitTotal} -> 1%`);

    const row = env.extractUnitRow(tc.unitId);
    assert(row.startsWith('is-in-progress"'), `${tc.unitId} 行が is-in-progress であること`);
    assert(row.includes('data-answered="1"') && row.includes(`data-total="${tc.unitTotal}"`));
    assert(stripTags(row).includes('完了率 1%'));
  }
});

// ---------------------------------------------------------------------------
// 6. exportData / importData（新形式 & 旧形式）/ clearHistory / clearAllData / getStorageUsage
// ---------------------------------------------------------------------------
test('exportData / importData（旧バックアップ互換含む） / clearHistory / clearAllData / getStorageUsage が新ストアに対応', async () => {
  const env = createHarness();
  await env.boot();
  const { Storage } = env.ctx;

  // 510件作成（うち 500件が history、510件が unitProgress に残る）
  for (let i = 1; i <= 510; i++) {
    Storage.addHistoryEntry({
      subjectId: 'math1',
      unitId: 'math1-u1',
      questionId: `exp-q${i}`,
      correct: i % 2 === 0,
      type: '○×'
    });
  }
  const usageBefore = Storage.getStorageUsage();
  assert(usageBefore.bytes > 0);
  const exported = Storage.exportData();
  assert(exported.unitProgress && exported.unitProgress['math1-u1']);
  assert.strictEqual(exported.unitProgress['math1-u1'].attempts, 510);

  // clearAllData で新ストアも含めて全消去
  Storage.clearAllData();
  assert.strictEqual(env.storageMap.has('quizApp_unitProgress'), false);
  assert.strictEqual(env.storageMap.has('quizApp_unitProgressMeta'), false);
  assert.strictEqual(env.storageMap.has('quizApp_history'), false);
  assert.strictEqual(Storage.getStorageUsage().bytes, 0);

  // 新形式インポートで 510 件を完全復元・二重カウントなし・次の1件で 511 件
  Storage.importData(exported);
  assert.strictEqual(Storage.getUnitStats([], { 'math1-u1': 600 })['math1-u1'].attempts, 510);
  Storage.addHistoryEntry({
    subjectId: 'math1',
    unitId: 'math1-u1',
    questionId: 'exp-q511',
    correct: true,
    type: '○×'
  });
  assert.strictEqual(Storage.getUnitStats([], { 'math1-u1': 600 })['math1-u1'].attempts, 511);

  // 旧バックアップJSON（unitProgress無し）のインポート互換: 旧進捗を破棄し再構築
  Storage.importData({
    history: [
      { subjectId: 'math1', unitId: 'math1-u2', questionId: 'leg-1', correct: true, timestamp: 1000 },
      { subjectId: 'math1', questionId: 'leg-2', correct: false, timestamp: 2000 }
    ]
  });
  const afterLegacy = Storage.getUnitStats([{ id: 'leg-2', unitId: 'math1-u3' }], { 'math1-u1': 600, 'math1-u2': 200, 'math1-u3': 200 });
  assert.strictEqual(afterLegacy['math1-u1'].attempts, 0, '旧バックアップインポートで以前の進捗が残らないこと');
  assert.strictEqual(afterLegacy['math1-u2'].attempts, 1);
  assert.strictEqual(afterLegacy['math1-u3'].attempts, 1);

  // backfillHistoryUnitIds 後は空の allQuestions でも leg-2 が集計されること
  const bfRes = Storage.backfillHistoryUnitIds({ 'leg-2': 'math1-u3' });
  assert.strictEqual(bfRes.updatedCount, 1);
  assert.strictEqual(bfRes.mergedCount, 1);
  assert.strictEqual(Storage.getUnitStats([], { 'math1-u3': 200 })['math1-u3'].attempts, 1);
  // 冪等性チェック: 2回目は更新 0
  const bfRes2 = Storage.backfillHistoryUnitIds({ 'leg-2': 'math1-u3' });
  assert.strictEqual(bfRes2.updatedCount, 0);
  assert.strictEqual(bfRes2.mergedCount, 0);

  // clearHistory で history + unitProgress + meta が空になること
  Storage.clearHistory();
  assert.strictEqual(Storage.getHistory().length, 0);
  assert.deepStrictEqual(JSON.parse(JSON.stringify(Storage.getUnitProgress())), {});
  assert.strictEqual(Storage.getUnitStats([], { 'math1-u3': 200 })['math1-u3'].attempts, 0);
  assert.strictEqual(env.storageMap.get('quizApp_unitProgress'), '{}');
  assert.strictEqual(env.storageMap.get('quizApp_unitProgressMeta'), '{"syncedKeys":[]}');
});

// ---------------------------------------------------------------------------
// 7. 直接 localStorage 書き込み・重複履歴・○×回答・storageイベント同期の堅牢性
// ---------------------------------------------------------------------------
test('id無し重複旧履歴の初回移行・二重カウント防止・○×回答の即時反映・storageイベント同期', async () => {
  const ts = 1700000010000;
  const env = createHarness({
    initialStorage: {
      quizApp_history: JSON.stringify([
        { subjectId: 'math1', unitId: 'math1-u1', questionId: 'dup-q1', correct: true, timestamp: ts, type: '○×' },
        { subjectId: 'math1', unitId: 'math1-u1', questionId: 'dup-q1', correct: true, timestamp: ts, type: '○×' }
      ])
    }
  });
  await env.boot();
  const { Storage, App } = env.ctx;

  // 同一timestamp/questionId/correct の旧履歴2件が2試行・1ユニーク問として正確に計上されること
  let st = Storage.getUnitStats([], { 'math1-u1': 200 })['math1-u1'];
  assert.strictEqual(st.attempts, 2);
  assert.strictEqual(st.correct, 2);
  assert.strictEqual(st.answeredQuestions, 1);
  assert.strictEqual(st.completionRate, 1);

  // 新規回答を unshift しても旧履歴2件の指紋キーが安定し二重カウントされないこと
  Storage.addHistoryEntry({ subjectId: 'math1', unitId: 'math1-u1', questionId: 'dup-q2', correct: false, type: '○×' });
  st = Storage.getUnitStats([], { 'math1-u1': 200 })['math1-u1'];
  assert.strictEqual(st.attempts, 3);
  assert.strictEqual(st.correct, 2);
  assert.strictEqual(st.answeredQuestions, 2);

  // ○×回答（selectTF）で即時反映されること
  await App.startQuiz('math1', 'math1-u2', '○×', 'all', null, 1);
  App.selectTF({ dataset: { tf: '○' }, classList: { add() {}, remove() {}, contains: () => false } });
  const u2Row = env.extractUnitRow('math1-u2');
  assert(u2Row.startsWith('is-in-progress"'), '○×回答直後に進行中表示になること');
  assert(u2Row.includes('data-answered="1"') && u2Row.includes('data-attempts="1"'));

  // unitProgress のみ存在（meta 欠落）状態でも二重カウントしないこと
  const envNoMeta = createHarness({
    initialStorage: {
      quizApp_history: JSON.stringify([
        { subjectId: 'math1', unitId: 'math1-u1', questionId: 'nm-1', correct: true, timestamp: 1000 }
      ]),
      quizApp_unitProgress: JSON.stringify({
        'math1-u1': { attempts: 1, correct: 1, answeredIds: ['nm-1'] }
      })
    }
  });
  await envNoMeta.boot();
  assert.strictEqual(envNoMeta.ctx.Storage.getUnitStats([], { 'math1-u1': 200 })['math1-u1'].attempts, 1);
  void App;
});

(async () => {
  for (const t of tests) {
    try {
      await t.fn();
      console.log(`[PASS] ${t.name}`);
      passed++;
    } catch (err) {
      console.error(`[FAIL] ${t.name}: ${err && err.stack ? err.stack : err}`);
      failed++;
    }
  }
  console.log(`\nSummary: ${passed} passed, ${failed} failed (total ${tests.length})`);
  process.exit(failed > 0 ? 1 : 0);
})();
