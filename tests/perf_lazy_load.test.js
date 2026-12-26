#!/usr/bin/env node
/**
 * 遅延読み込み・O(1)索引化・軽量インデックス分離の統合検証＆ベンチマークテスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { execFileSync } = require('child_process');

const REPO_ROOT = path.join(__dirname, '..');
const DATA_DIR = path.join(REPO_ROOT, 'data');

let passed = 0;
let failed = 0;
const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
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
    'subjects-grid', 'category-filter', 'wrong-count-label', 'recent-activity',
    'home-total-answered', 'home-correct-rate', 'home-streak',
    'setup-subject-title', 'setup-unit', 'setup-count-num', 'setup-count-range',
    'setup-filter-summary', 'setup-favorites-only', 'setup-favorites-desc',
    'setup-empty-warning', 'btn-start-quiz-setup', 'setup-unit-stats-hint',
    'setup-diff-group-container', 'summary-diff-item',
    'setup-direction-group-container', 'summary-dir-item',
    'setup-range-group-container', 'summary-range-item',
    'setup-range-start', 'setup-range-end', 'setup-range-label', 'setup-range-feedback',
    'summary-unit', 'summary-type', 'summary-diff', 'summary-dir', 'summary-range',
    'summary-count', 'summary-quiz-count', 'btn-vocab-list',
    'qlist-title', 'btn-qlist-edit', 'qlist-unit-filter', 'qlist-container',
    'qlist-stats', 'qlist-filter-bar', 'btn-qlist-expand-all', 'btn-qlist-collapse-all',
    'quiz-subject-name', 'quiz-unit-name', 'quiz-area', 'quiz-progress-text',
    'quiz-progress-fill', 'quiz-score',
    'quick-start-subjects', 'wrong-review-list',
    'ref-search-input', 'ref-search-clear', 'ref-category-tabs',
    'ref-card-list', 'ref-detail-pane', 'ref-result-count', 'ref-workspace',
    'toggle-theme', 'toggle-explanation', 'storage-usage',
    'subject-accuracy-list', 'nav-quiz',
    'gen-subject', 'gen-unit', 'file-drop-zone', 'gen-file-input',
    'quiz-question-text', 'quiz-options', 'quiz-feedback', 'quiz-actions',
    'quiz-explanation', 'quiz-next-btn', 'btn-quiz-hint', 'quiz-hint-panel', 'answer-text'
  ];
  ids.forEach(id => {
    const el = makeEl('div');
    el.id = id;
    elements.set(id, el);
  });

  // フィルタボタン群の最低限モック
  const qlistFilterAll = makeEl('button', '', ['qlist-filter-btn']);
  qlistFilterAll.dataset.qlistFilter = 'all';
  const qlistFilterFav = makeEl('button', '', ['qlist-filter-btn']);
  qlistFilterFav.dataset.qlistFilter = 'favorites';
  const qlistFilterExcl = makeEl('button', '', ['qlist-filter-btn']);
  qlistFilterExcl.dataset.qlistFilter = 'excluded';
  elements.get('qlist-filter-bar').querySelectorAll = () => [qlistFilterAll, qlistFilterFav, qlistFilterExcl];

  const fetchCalls = [];
  let fetchedBytes = 0;

  const defaultFetchMock = async (url) => {
    const clean = String(url).split('?')[0];
    fetchCalls.push(clean);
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
  const toasts = [];
  const modalsOpen = new Set();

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
    fetch: options.fetchMock ? (u) => options.fetchMock(u, defaultFetchMock) : defaultFetchMock,
    UI: {
      init: () => {},
      showToast: (msg, type) => toasts.push({ msg, type }),
      openModal: (id) => modalsOpen.add(id),
      closeModal: (id) => modalsOpen.delete(id),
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
      formatDate: () => '12/20',
      escapeHtml: (s) => String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#039;')
    },
    document: {
      documentElement: { setAttribute() {}, getAttribute: () => 'dark' },
      body: makeEl('body'),
      hidden: false,
      createElement: (tag) => makeEl(tag),
      getElementById: (id) => elements.get(id) || null,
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

  return {
    ctx,
    elements,
    fetchCalls,
    getFetchedBytes: () => fetchedBytes,
    resetMetrics: () => { fetchCalls.length = 0; fetchedBytes = 0; },
    toasts,
    modalsOpen,
    boot: async () => {
      assert(typeof domReadyCb === 'function', 'DOMContentLoaded handler registered');
      await domReadyCb();
    }
  };
}

// ---------------------------------------------------------------------------
// 1. 初期転送量削減 & マニフェスト・バンドル整合性
// ---------------------------------------------------------------------------
test('初期転送量が 50 KB 未満に削減され（vs 16.93 MB）、build_perf_bundles --check が通ること', async () => {
  execFileSync('python', [path.join(REPO_ROOT, 'generators/build_perf_bundles.py'), '--check'], {
    cwd: REPO_ROOT,
    stdio: 'pipe'
  });

  // 既存29ファイルの合計サイズ計算
  const legacyFiles = [
    'data/subjects.json',
    'data/questions.json',
    'data/references.json',
    'data/vocab_target1900.json',
    'data/vocab_eiken_pre1_ex.json',
    'data/vocab_kobun330.json',
    ...fs.readdirSync(DATA_DIR).filter(f => f.startsWith('questions_') && f.endsWith('.json')).map(f => `data/${f}`)
  ];
  const legacyTotalBytes = legacyFiles.reduce((sum, rel) => sum + fs.statSync(path.join(REPO_ROOT, rel)).size, 0);
  assert(legacyTotalBytes > 16 * 1024 * 1024, `既存29ファイル合計は16MB超であること (actual=${legacyTotalBytes})`);

  // 遅延モード起動時の fetch 回数と転送バイト数
  const env = createHarness();
  await env.boot();

  assert.deepStrictEqual(env.fetchCalls, ['data/subjects.json', 'data/question_manifest.json']);
  const startupBytes = env.getFetchedBytes();
  const reductionPct = ((1 - startupBytes / legacyTotalBytes) * 100).toFixed(2);
  assert(startupBytes < 50 * 1024, `初期転送量が50KB未満であること (actual=${startupBytes} bytes)`);
  console.log(`  [Benchmark] 初期転送量: ${(legacyTotalBytes / (1024 * 1024)).toFixed(2)} MB -> ${(startupBytes / 1024).toFixed(2)} KB (${reductionPct}% 削減, 29リクエスト -> ${env.fetchCalls.length}リクエスト)`);
});

// ---------------------------------------------------------------------------
// 2. references_index.json / references_cat_*.json の構造と英語プレビュー互換
// ---------------------------------------------------------------------------
test('references_index.json は軽量メタデータのみで全127件揃い、英語カードのプレビューが完全一致すること', () => {
  const fullRefs = JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'references.json'), 'utf8'));
  const idxRaw = fs.readFileSync(path.join(DATA_DIR, 'references_index.json'));
  assert(!idxRaw.slice(0, 3).equals(Buffer.from([0xef, 0xbb, 0xbf])), 'UTF-8 BOM なし');
  const idxRefs = JSON.parse(idxRaw.toString('utf8'));

  assert.strictEqual(idxRefs.items.length, fullRefs.items.length);
  assert.strictEqual(idxRefs.items.length, 127);
  const forbiddenHeavy = ['formulas', 'steps', 'proofs', 'example', 'summary', 'tips'];
  for (const it of idxRefs.items) {
    for (const k of forbiddenHeavy) {
      assert(!Object.prototype.hasOwnProperty.call(it, k), `${it.id} に重いフィールド ${k} が含まれないこと`);
    }
    assert(Array.isArray(it.subjectIds) && it.subjectIds.length >= 1, `${it.id} に subjectIds があること`);
  }

  // カテゴリ別詳細JSONの件数合算が全127件一致
  const allCats = ['math', 'english', 'japanese', 'chemistry', 'biology', 'info', 'rekishi', 'sekaishi', 'koukyou'];
  assert.strictEqual(idxRefs.categories.length, allCats.length);
  let catCountSum = 0;
  for (const cat of allCats) {
    const catObj = JSON.parse(fs.readFileSync(path.join(DATA_DIR, `references_cat_${cat}.json`), 'utf8'));
    catCountSum += catObj.items.length;
    assert(catObj.items.every(x => x.category === cat));
  }
  assert.strictEqual(catCountSum, 127);

  // 英語 23 項目のカードプレビュー一致検証
  const RefEnglishUI = require(path.join(REPO_ROOT, 'modules/ref_english_ui.js'));
  const idxById = new Map(idxRefs.items.map(it => [it.id, it]));
  for (const fullItem of fullRefs.items.filter(it => it.category === 'english')) {
    const idxItem = idxById.get(fullItem.id);
    const fullPreview = RefEnglishUI.renderPreview(fullItem);
    const idxSource = Array.isArray(idxItem.preview)
      ? { formulas: idxItem.preview.map(expr => ({ expr })) }
      : { formulas: [{ expr: idxItem.preview }] };
    const idxPreview = RefEnglishUI.renderPreview(idxSource);
    assert.strictEqual(idxPreview, fullPreview, `英語プレビューが完全一致: ${fullItem.id}`);
  }
});

// ---------------------------------------------------------------------------
// 3. オンデマンド教科バンドル読み込み・多重fetch抑止・アコーディオン遅延描画
// ---------------------------------------------------------------------------
test('オンデマンド読み込み・メモリキャッシュ・多重リクエスト防止・全出題経路＆アコーディオン遅延描画', async () => {
  const env = createHarness({
    initialStorage: {
      quizApp_favorites: JSON.stringify({ 'math1-001': 1000, 'mathA-001': 1000 }),
      quizApp_wrongAnswers: JSON.stringify({ 'kagaku-001': { count: 1, subjectId: 'kagaku', lastWrong: 1000 } }),
      quizApp_history: JSON.stringify([
        { subjectId: 'math1', unitId: 'quad', questionId: 'math1-001', correct: true, timestamp: 1000 }
      ])
    }
  });
  await env.boot();
  const { App } = env.ctx;

  // 初期状態では全教科未ロードでも subjects-grid に正確な問題数・完了率が出る
  const gridHtml = env.elements.get('subjects-grid').innerHTML;
  assert(gridHtml.includes('1000問'), 'math1 の総問題数 1000問 がマニフェストから表示される');
  assert(gridHtml.includes('11400問'), 'target1900 の総問題数 11400問 がマニフェストから表示される');
  assert.strictEqual(App.isSubjectLoaded('math1'), false);

  // renderSubjects(23教科) のベンチマーク計測
  const tSubj0 = performance.now();
  for (let i = 0; i < 20; i++) App.filterCategory(null);
  const subjMs = performance.now() - tSubj0;
  console.log(`  [Benchmark] renderSubjects(23教科) × 20回: ${subjMs.toFixed(2)}ms (1回あたり ${(subjMs / 20).toFixed(2)}ms)`);

  env.resetMetrics();

  // 同時並列で ensureSubjectLoaded('math1') を3回呼んでも fetch は 1 回だけ
  await Promise.all([
    App.ensureSubjectLoaded('math1'),
    App.ensureSubjectLoaded('math1'),
    App.ensureSubjectLoaded('math1')
  ]);
  assert.strictEqual(env.fetchCalls.length, 1);
  assert.strictEqual(env.fetchCalls[0], 'data/bundles/subject_math1.json');
  assert.strictEqual(App.isSubjectLoaded('math1'), true);

  // ロード済み教科の openSubjectSetup / openQuestionList / startFavoriteQuiz は追加 fetch 無しで即同期実行
  env.resetMetrics();
  App.openSubjectSetup('math1');
  App.openQuestionList();
  assert.strictEqual(App.startFavoriteQuiz('math1'), true);
  assert.strictEqual(env.fetchCalls.length, 0);

  // 単元折りたたみ時は閉じている単元のカードDOM生成を遅延し、展開時にハイドレートする
  App.collapseAllQlistUnits();
  const collapsedHtml = env.elements.get('qlist-container').innerHTML;
  assert(!collapsedHtml.includes('<div class="qlist-item '), '全折りたたみ時は qlist-item DOM を生成しない');
  assert(collapsedHtml.includes('data-qlist-lazy="1"'), '遅延描画マーカーが付与される');

  // 未ロード教科 mathA の startFavoriteQuiz / startQuiz / quickStartSubject は対象バンドルのみ遅延取得する
  env.resetMetrics();
  assert.strictEqual(await App.startFavoriteQuiz('mathA'), true);
  assert.deepStrictEqual(env.fetchCalls, ['data/bundles/subject_mathA.json']);

  env.resetMetrics();
  await App.quickStartSubject('math2');
  assert.deepStrictEqual(env.fetchCalls, ['data/bundles/subject_math2.json']);

  // 未ロード教科 kagaku の startWrongReview は kagaku バンドルのみをオンデマンド取得して開始する
  env.resetMetrics();
  await App.startWrongReview('kagaku');
  assert.deepStrictEqual(env.fetchCalls, ['data/bundles/subject_kagaku.json']);
  assert.strictEqual(env.ctx.UI.currentScreen(), 'quiz');

  // 未ロード教科 target1900 の openSubjectSetup -> 語彙JSONのみ遅延ロード
  env.resetMetrics();
  await App.openSubjectSetup('target1900');
  assert.deepStrictEqual(env.fetchCalls, ['data/vocab_target1900.json']);
  assert.strictEqual(App.isSubjectLoaded('target1900'), true);

  // quickStartMixed -> 残りの全教科を一括ロードして開始できること
  await App.quickStartMixed();
  assert.strictEqual(App.isSubjectLoaded('sekaishi'), true);
  assert.strictEqual(env.ctx.UI.currentScreen(), 'quiz');
});

// ---------------------------------------------------------------------------
// 4. まとめタブの遅延読み込み・O(1)索引化・検索キャッシュ＆ベンチマーク
// ---------------------------------------------------------------------------
test('まとめタブのオンデマンド読み込み・カテゴリ詳細キャッシュ・高速検索ベンチマーク', async () => {
  const env = createHarness({
    initialStorage: {
      quizApp_excluded: JSON.stringify({ 'chem-1': 1000 })
    }
  });
  await env.boot();
  const { App, Reference } = env.ctx;

  // 起動直後は references_index.json も references.json も読まない
  assert(!env.fetchCalls.some(u => u.includes('references')));

  // まとめタブへ遷移 -> references_index.json と初期選択カテゴリ (math) のみ取得
  env.resetMetrics();
  App.onNavigate('reference');
  await new Promise(r => setTimeout(r, 30));
  assert(env.fetchCalls.includes('data/references_index.json'), 'references_index.json を取得する');
  assert(env.fetchCalls.includes('data/references_cat_math.json'), '初期選択の math 詳細のみ取得する');
  assert(!env.fetchCalls.includes('data/references_cat_chemistry.json'), '他カテゴリはまだ取得しない');
  assert(!env.fetchCalls.includes('data/references.json'), '巨大 references.json は取得しない');
  assert.strictEqual(Reference.getAllItems().length, 127);

  // chemistry タブへ切替 -> references_cat_chemistry.json をオンデマンド取得
  env.resetMetrics();
  Reference.selectCategory('chemistry');
  await new Promise(r => setTimeout(r, 30));
  assert.deepStrictEqual(env.fetchCalls, ['data/references_cat_chemistry.json']);

  // 再切替してもキャッシュ済みのため追加 fetch ゼロ
  env.resetMetrics();
  Reference.selectCategory('math');
  Reference.selectCategory('chemistry');
  assert.strictEqual(env.fetchCalls.length, 0);

  // H2O 検索とベンチマーク（50回連続検索・再描画が高速に終わること）
  const t0 = performance.now();
  for (let i = 0; i < 50; i++) {
    Reference.setSearchQuery(i % 2 === 0 ? 'H2O' : '酸化');
  }
  const searchMs = performance.now() - t0;
  Reference.setSearchQuery('H2O');
  const hits = Reference.getFilteredItems();
  assert(hits.length >= 1, 'H2O 正規化検索でヒットすること');
  assert(searchMs < 500, `50回連続検索+描画が500ms未満であること (actual=${searchMs.toFixed(1)}ms)`);
  console.log(`  [Benchmark] まとめタブ50回連続検索+描画: ${searchMs.toFixed(2)}ms`);

  // startReferenceQuiz で対象アイテムの関連教科のみロードしてクイズ起動できること
  env.resetMetrics();
  const chemItem = hits[0];
  const ok = await Reference.launchQuiz(chemItem.id);
  assert.strictEqual(ok, true);
  assert(env.fetchCalls.every(u => !u.includes('target1900') && !u.includes('math')), '不要な他教科をロードしない');
});

// ---------------------------------------------------------------------------
// 5. Storage.getUnitStats 未ロード対応＆履歴メモ化ベンチマーク + レガシーフォールバック
// ---------------------------------------------------------------------------
test('Storage.getUnitStats の未ロード集計＆メモ化高速化とレガシー一括フォールバック互換', async () => {
  const env = createHarness({
    disableManifest: true
  });
  await env.boot();
  const { App, Storage } = env.ctx;

  // レガシーフォールバックで起動できていること
  assert(env.fetchCalls.includes('data/questions.json'), 'マニフェスト404時は従来の一括ロードにフォールバックする');
  assert(env.fetchCalls.includes('data/references.json'));
  assert.strictEqual(App.getManifest(), null);

  // Storage.getUnitStats(allQuestions, unitTotalsMap) の未ロード計算検証
  env.ctx.localStorage.setItem('quizApp_history', JSON.stringify([
    { subjectId: 'math1', unitId: 'quad', questionId: 'math1-q1', correct: true, timestamp: 1000 },
    { subjectId: 'math1', unitId: 'quad', questionId: 'math1-q2', correct: false, timestamp: 2000 },
    { subjectId: 'math1', unitId: 'quad', questionId: 'math1-q2', correct: true, timestamp: 3000 }
  ]));
  const stats = Storage.getUnitStats([], { quad: 200, trig: 150 });
  assert.strictEqual(stats.quad.totalQuestions, 200);
  assert.strictEqual(stats.quad.answeredQuestions, 2);
  assert.strictEqual(stats.quad.attempts, 3);
  assert.strictEqual(stats.quad.correct, 2);
  assert.strictEqual(stats.quad.rate, 67);
  assert.strictEqual(stats.quad.completionRate, 1);
  assert.strictEqual(stats.trig.totalQuestions, 150);
  assert.strictEqual(stats.trig.rate, null);

  // 大規模配列 (20,000問) に対するメモ化効果計測
  const bigQuestions = [];
  for (let i = 0; i < 20000; i++) {
    bigQuestions.push({ id: `q-${i}`, subjectId: 'math1', unitId: i % 2 === 0 ? 'quad' : 'trig' });
  }
  const tCold = performance.now();
  Storage.getUnitStats(bigQuestions);
  const coldMs = performance.now() - tCold;

  const tWarm = performance.now();
  for (let i = 0; i < 100; i++) {
    Storage.getUnitStats(bigQuestions);
  }
  const warmTotalMs = performance.now() - tWarm;
  assert(warmTotalMs < 100, `メモ化済み getUnitStats × 100回が100ms未満であること (actual=${warmTotalMs.toFixed(2)}ms)`);
  console.log(`  [Benchmark] Storage.getUnitStats(20,000問): 初回=${coldMs.toFixed(2)}ms, メモ化100回=${warmTotalMs.toFixed(2)}ms`);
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
  console.log(`\n=== Perf Lazy Load Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
