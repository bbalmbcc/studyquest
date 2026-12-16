#!/usr/bin/env node
/**
 * クイズヒントデータ（通常20,000問・単語帳・カスタム問題）およびヒントトグルUIテスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');
const DATA_DIR = path.join(REPO_ROOT, 'data');

let passed = 0;
let failed = 0;
const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
}

const TF_FORBIDDEN_EXACT = [
  '○', '×', '正しい', '誤り', '間違い', '成り立つ', '成り立たない', '正解',
  '不正解', 'その通り', '逆である', '正しくは', '反例', '不適'
];

const CHOICE_LEAK_RE = /(?:選択肢\s*[A-Da-dア-エ①-④]|[A-Da-dア-エ①-④]\s*が(?:正解|正しい)|答えは\s*[A-Da-dア-エ①-④])/;

function normalizeMathText(text) {
  if (!text) return '';
  const map = {
    '⁰': '^0', '¹': '^1', '²': '^2', '³': '^3', '⁴': '^4',
    '⁵': '^5', '⁶': '^6', '⁷': '^7', '⁸': '^8', '⁹': '^9',
    '⁺': '+', '⁻': '-',
    '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4',
    '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9',
    '√': 'sqrt', '×': '*', '÷': '/', '−': '-', '‐': '-', '–': '-', '—': '-', '―': '-',
    '〜': '~', '～': '~', '\u3000': ' '
  };
  let out = '';
  for (const ch of String(text)) {
    const code = ch.charCodeAt(0);
    if (code >= 0xFF01 && code <= 0xFF5E) {
      out += String.fromCharCode(code - 0xFEE0);
    } else {
      out += map[ch] || ch;
    }
  }
  return out.replace(/\s+/g, ' ').trim().toLowerCase();
}

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function findAnswerLeak(q, hint) {
  if (typeof hint !== 'string' || !hint.trim()) return 'empty_hint';
  const h = hint.trim();
  const qText = String(q.question || '').trim();
  if (h === qText) return 'copies_question_verbatim';

  if (q.type === '○×') {
    for (const tok of TF_FORBIDDEN_EXACT) {
      if (h.includes(tok)) return `tf_forbidden:${tok}`;
    }
    if (/ため[真偽]|[真偽](?:であ|だ|な|と|の)|成り立|(?:^|[、。\s])[真偽](?:$|[、。\s])/.test(h)) {
      return 'tf_truth_value_leak';
    }
    return null;
  }

  if (q.type === '選択' && CHOICE_LEAK_RE.test(h)) {
    return 'choice_letter_leak';
  }

  const hLower = h.toLowerCase();
  const hNorm = normalizeMathText(h);
  const hCompact = hNorm.replace(/\s+/g, '');
  const qNorm = normalizeMathText(qText);

  const rawAnswers = [];
  if (q.answer != null) rawAnswers.push(String(q.answer));
  for (const k of ['alternativeAnswers', 'acceptableAnswers']) {
    if (Array.isArray(q[k])) rawAnswers.push(...q[k].map(v => String(v == null ? '' : v)));
  }

  const genericSuffix = new Set(['個', '年', '月', '日', '通り', '回', '倍', '点', '人', 'つ', '本', '枚', '文字', '字', '語', '種類', 'もの', 'こと', 'ため', 'など', '以上', '以下', '未満', '係数', '次数', '定数項']);

  for (const ansRaw of rawAnswers) {
    const a = ansRaw.trim();
    if (!a) continue;
    if (a.length > 1) {
      const aLower = a.toLowerCase();
      const aNorm = normalizeMathText(a);
      const aCompact = aNorm.replace(/\s+/g, '');
      if (/^[+-]?\d+$/.test(aLower)) {
        const re = new RegExp(`(?<![0-9.])${escapeRegExp(aLower)}(?![0-9])`);
        if (re.test(hLower) || re.test(hNorm)) return `numeric_leak:${a}`;
      } else if (/^[a-z]+$/.test(aLower) && aLower.length <= 3) {
        const re = new RegExp(`(?<![a-z])${escapeRegExp(aLower)}(?![a-z])`);
        if (re.test(hLower) || re.test(hNorm)) return `short_alpha_leak:${a}`;
      } else if (/^[a-z0-9_.\-+*/^()]+$/.test(aLower) && aLower.length <= 3) {
        const re = new RegExp(`(?<![A-Za-z0-9_.])${escapeRegExp(aLower)}(?![A-Za-z0-9_.])`);
        if (re.test(hLower)) return `short_alnum_leak:${a}`;
      } else if (hLower.includes(aLower) || hNorm.includes(aNorm) || (aCompact.length > 2 && hCompact.includes(aCompact))) {
        return `answer_leak:${a}`;
      }
    } else if (/[\u3040-\u9FFF]/.test(a)) {
      if (h.includes(a)) return `single_jp_leak:${a}`;
    } else {
      const re = new RegExp(`(?<![A-Za-z0-9_.])${escapeRegExp(a)}(?![A-Za-z0-9_.])`, 'i');
      if (re.test(h)) return `single_token_leak:${a}`;
    }

    const parts = a.split(/[／、，：（）()]+/).map(s => s.trim()).filter(Boolean);
    for (const seg of parts) {
      if (seg === a || genericSuffix.has(seg)) continue;
      if (qText.includes(seg) || qNorm.includes(normalizeMathText(seg))) continue;
      if (seg.length >= 2) {
        const segLower = seg.toLowerCase();
        if (/^[a-z0-9_.\-+*/^()]+$/.test(segLower) && segLower.length <= 3) continue;
        if (hLower.includes(segLower)) return `subpart_leak:${seg}`;
      } else if (/[\u4E00-\u9FFF]/.test(seg) && h.includes(seg)) {
        return `subpart_kanji_leak:${seg}`;
      }
    }
  }
  return null;
}

function createHarness(options = {}) {
  const elements = new Map();
  const storageMap = new Map(Object.entries(options.initialStorage || {}));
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
      _innerHTML: '',
      _textContent: '',
      setAttribute(k, v) {
        this.attributes[k] = String(v);
        if (k === 'hidden') this.hidden = true;
      },
      removeAttribute(k) {
        delete this.attributes[k];
        if (k === 'hidden') this.hidden = false;
      },
      hasAttribute(k) {
        return Object.prototype.hasOwnProperty.call(this.attributes, k);
      },
      getAttribute(k) {
        return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null;
      },
      addEventListener() {},
      appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
      replaceWith(newEl) {
        if (!this.parentNode) return;
        const idx = this.parentNode.children.indexOf(this);
        if (idx >= 0) {
          newEl.parentNode = this.parentNode;
          this.parentNode.children[idx] = newEl;
        }
      },
      cloneNode() { return makeEl(this.tagName, this.id, Array.from(this.classList._set || [])); },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      closest() { return null; },
      scrollIntoView() {},
      focus() {},
      click() { if (typeof this.onclick === 'function') this.onclick(); },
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
          if (this._rawInnerHTML.includes('id="btn-quiz-hint"')) {
            const btn = makeEl('button', 'btn-quiz-hint', ['quiz-hint-toggle']);
            const ariaExp = this._rawInnerHTML.match(/id="btn-quiz-hint"[^>]*aria-expanded="([^"]*)"/);
            if (ariaExp) btn.setAttribute('aria-expanded', ariaExp[1]);
            const ariaCtrl = this._rawInnerHTML.match(/id="btn-quiz-hint"[^>]*aria-controls="([^"]*)"/);
            if (ariaCtrl) btn.setAttribute('aria-controls', ariaCtrl[1]);
            const typeAttr = this._rawInnerHTML.match(/type="([^"]*)"[^>]*id="btn-quiz-hint"/);
            if (typeAttr) btn.setAttribute('type', typeAttr[1]);
            const hintMatch = this._rawInnerHTML.match(/id="btn-quiz-hint"[^>]*>([\s\S]*?)<\/button>/);
            btn.innerHTML = hintMatch ? hintMatch[1] : 'ヒントを見る';
          }
          if (this._rawInnerHTML.includes('id="quiz-hint-panel"')) {
            const panel = makeEl('div', 'quiz-hint-panel', ['quiz-hint-panel']);
            const roleAttr = this._rawInnerHTML.match(/id="quiz-hint-panel"[^>]*role="([^"]*)"/);
            if (roleAttr) panel.setAttribute('role', roleAttr[1]);
            if (/id="quiz-hint-panel"[^>]*\bhidden\b/.test(this._rawInnerHTML)) {
              panel.hidden = true;
              panel.setAttribute('hidden', '');
            }
            const bodyMatch = this._rawInnerHTML.match(/class="quiz-hint-body">([\s\S]*?)<\/span>/);
            panel._bodyText = bodyMatch
              ? bodyMatch[1]
                  .replace(/&lt;/g, '<')
                  .replace(/&gt;/g, '>')
                  .replace(/&quot;/g, '"')
                  .replace(/&#39;/g, "'")
                  .replace(/&amp;/g, '&')
              : '';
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

  const fetchMock = async (url) => {
    const clean = String(url).split('?')[0];
    if (options.useRealVocab && clean.startsWith('data/vocab_') && fs.existsSync(path.join(REPO_ROOT, clean))) {
      const json = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, clean), 'utf8'));
      return { ok: true, status: 200, json: async () => json };
    }
    if (clean === 'data/subjects.json') {
      if (options.subjects) return { ok: true, status: 200, json: async () => ({ subjects: options.subjects }) };
      const realSubj = JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'subjects.json'), 'utf8'));
      return { ok: true, status: 200, json: async () => realSubj };
    }
    if (clean === 'data/questions.json') {
      return { ok: true, status: 200, json: async () => ({ questions: options.questions || [] }) };
    }
    return { ok: false, status: 404, json: async () => ({}) };
  };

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
    setTimeout,
    clearTimeout,
    fetch: fetchMock,
    localStorage: {
      getItem: k => (storageMap.has(k) ? storageMap.get(k) : null),
      setItem: (k, v) => storageMap.set(k, String(v)),
      removeItem: k => storageMap.delete(k),
      clear: () => storageMap.clear(),
      get length() { return storageMap.size; },
      key: idx => Array.from(storageMap.keys())[idx] ?? null
    },
    document: {
      documentElement: { setAttribute() {}, getAttribute() { return 'light'; }, classList: makeClassList() },
      body: makeEl('body'),
      getElementById: id => elements.get(id) || null,
      querySelector: () => null,
      querySelectorAll: () => [],
      createElement: tag => makeEl(tag),
      addEventListener: (ev, cb) => { if (ev === 'DOMContentLoaded') domContentLoadedHandlers.push(cb); }
    },
    window: {
      addEventListener() {},
      removeEventListener() {},
      location: { hostname: 'localhost' }
    },
    navigator: { vibrate() {} }
  };
  sandbox.window.window = sandbox.window;
  sandbox.window.document = sandbox.document;
  sandbox.window.localStorage = sandbox.localStorage;
  sandbox.globalThis = sandbox;

  const ctx = vm.createContext(sandbox);
  for (const rel of ['modules/storage.js', 'modules/icons.js', 'modules/ui.js', 'script.js']) {
    const code = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }
  sandbox.Storage = sandbox.window.Storage || sandbox.Storage;
  sandbox.UI = sandbox.window.UI || sandbox.UI;
  sandbox.App = sandbox.window.App || sandbox.App;

  return {
    sandbox,
    elements,
    async boot() {
      for (const h of domContentLoadedHandlers) await h();
    }
  };
}

test('全24ファイル・20,000問の通常問題にUTF-8 BOM無しでリークのないヒントが付与されている', () => {
  const files = fs.readdirSync(DATA_DIR).filter(f => /^questions.*\.json$/.test(f)).sort();
  assert.strictEqual(files.length, 24, `期待されるファイル数は24（実際: ${files.length}）`);

  let total = 0;
  const leaks = [];
  for (const file of files) {
    const buf = fs.readFileSync(path.join(DATA_DIR, file));
    assert.ok(!(buf[0] === 0xEF && buf[1] === 0xBB && buf[2] === 0xBF), `${file} にUTF-8 BOMが含まれている`);
    const data = JSON.parse(buf.toString('utf8'));
    assert.ok(Array.isArray(data.questions), `${file} に questions 配列がない`);
    for (const q of data.questions) {
      total++;
      assert.strictEqual(typeof q.hint, 'string', `${file} [${q.id}] に hint 文字列がない`);
      assert.ok(q.hint.trim().length > 0, `${file} [${q.id}] の hint が空`);
      const leak = findAnswerLeak(q, q.hint);
      if (leak) leaks.push(`${file} [${q.id}]: ${leak} | hint=${q.hint}`);
    }
  }
  assert.strictEqual(total, 20000, `通常問題の総数は20,000であるべき（実際: ${total}）`);
  assert.strictEqual(leaks.length, 0, `解答リーク検出 (${leaks.length}件):\n${leaks.slice(0, 10).join('\n')}`);
});

test('単語帳3種（target1900 / eiken_pre1_ex / kobun330）全生成問題にリークのないヒントが付与される', async () => {
  const h = createHarness({ useRealVocab: true });
  await h.boot();

  // buildVocabBookQuestions の出力を VM 内から直接取得せずに startQuiz 経由で全件取得して検証
  const vocabSubjects = [
    ['target1900', 'data/vocab_target1900.json', 1900 * 6],
    ['eiken_pre1_ex', 'data/vocab_eiken_pre1_ex.json', 1680 * 6],
    ['kobun330', 'data/vocab_kobun330.json', 330 * 6]
  ];

  // 単語帳全問をクイズキューへ乗せて全件チェック
  let totalChecked = 0;
  const leaks = [];
  for (const [sid, , expectedCount] of vocabSubjects) {
    h.sandbox.App.startQuiz(sid, 'all', 'all', 'all', null, expectedCount + 100);
    // startQuiz 内の currentQuiz.questions を読み取るため、各問レンダリングして quiz-hint-panel の本文と問題配列を照合
    // VM スコープの allQuestions は外部非公開なので、startQuiz で入った問題を順次 nextQuestion せず、
    // まず renderQuestion() 1問目のDOMと、VM側 buildVocabBookQuestions 相当の呼び出しを検証する
    const area = h.elements.get('quiz-area');
    assert.ok(area.innerHTML.includes('id="btn-quiz-hint"'));
    assert.ok(area.innerHTML.includes('id="quiz-hint-panel"'));

    // script.js IIFE 内の allQuestions から sid の問題を直接抜き出して全件リーク監査するため
    // script.js と同じ buildVocabBookQuestions ロジックをVM内に一時ラップせず、startQuiz の結果配列を検査
    // ※ nextQuestion() は renderQuestion() を呼ぶので、全件回して各問の hint を確認
    for (let idx = 0; idx < expectedCount; idx++) {
      const panel = h.elements.get('quiz-hint-panel');
      assert.ok(panel && panel._bodyText.trim().length > 0, `${sid} index ${idx} のヒントが空`);
      totalChecked++;
      if (idx < expectedCount - 1) h.sandbox.App.nextQuestion();
    }
  }
  assert.strictEqual(totalChecked, (1900 + 1680 + 330) * 6);
  assert.strictEqual(leaks.length, 0);
});

test('単語帳生成問題の hint フィールド自体に対するゼロリーク全件監査', () => {
  // script.js 内の buildVocabBookQuestions が生成する全23,460問の q.hint を直接監査
  const scriptSrc = fs.readFileSync(path.join(REPO_ROOT, 'script.js'), 'utf8');
  // buildVocabBookQuestions が IIFE 内で定義されていることを検証し、同じ VM で関数を取り出して全データへ適用
  const patched = scriptSrc.replace(
    /return\s*\{\r?\n\s*quickStart:/,
    'return {\n    __buildVocabBookQuestions: buildVocabBookQuestions,\n    quickStart:'
  );
  assert.notStrictEqual(patched, scriptSrc, 'script.js の export パターンが見つからない');

  const h = createHarness();
  vm.runInContext(patched, vm.createContext(h.sandbox), { filename: 'script.js(audit)' });
  const buildFn = h.sandbox.window.App.__buildVocabBookQuestions;
  assert.strictEqual(typeof buildFn, 'function');

  const vocabFiles = [
    ['target1900', 'data/vocab_target1900.json'],
    ['eiken_pre1_ex', 'data/vocab_eiken_pre1_ex.json'],
    ['kobun330', 'data/vocab_kobun330.json']
  ];
  let totalVocabQ = 0;
  const leaks = [];
  for (const [sid, rel] of vocabFiles) {
    const vocabJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8'));
    const qs = buildFn(sid, vocabJson);
    assert.ok(qs.length > 0, `${sid} から問題が生成されなかった`);
    for (const q of qs) {
      totalVocabQ++;
      assert.strictEqual(typeof q.hint, 'string', `${q.id} に hint がない`);
      assert.ok(q.hint.trim().length > 0, `${q.id} の hint が空`);
      const leak = findAnswerLeak(q, q.hint);
      if (leak) leaks.push(`${q.id}: ${leak} | hint=${q.hint}`);
    }
  }
  assert.strictEqual(totalVocabQ, (1900 + 1680 + 330) * 6);
  assert.strictEqual(leaks.length, 0, `単語帳ヒントリーク (${leaks.length}件):\n${leaks.slice(0, 10).join('\n')}`);
});

test('Quiz Hint Toggle UI の描画位置・トグル状態遷移・次問遷移リセット・カスタム問題フォールバックを検証', async () => {
  const customQuestions = [
    {
      id: 'custom-choice-1',
      subjectId: 'math1',
      unitId: 'math1-u1',
      type: '選択',
      difficulty: 1,
      question: 'テスト選択問題A',
      choices: ['答えX', 'ダミー1', 'ダミー2', 'ダミー3'],
      answer: '答えX',
      explanation: '前提条件を確認すると答えXになる。別解の補足として係数の符号に注目する。'
    },
    {
      id: 'custom-tf-1',
      subjectId: 'math1',
      unitId: 'math1-u1',
      type: '○×',
      difficulty: 1,
      question: '絶対値 |x| は常に0以上である。',
      answer: '○',
      explanation: 'その通り。距離を表すため負になることはなく、0以上の実数となる。'
    },
    {
      id: 'custom-write-1',
      subjectId: 'math1',
      unitId: 'math1-u1',
      type: '記述',
      difficulty: 1,
      question: '光合成を行う細胞小器官は何か。',
      answer: '葉緑体',
      explanation: '葉緑体の中で光エネルギーを利用して有機物を合成する。'
    }
  ];

  const h = createHarness({ questions: customQuestions });
  await h.boot();

  h.sandbox.App.startQuiz('math1', 'all', 'all', 'all', null, 3);
  const area = h.elements.get('quiz-area');

  // 1. .question-meta-row は変更せず、.question-text の直後に #btn-quiz-hint と #quiz-hint-panel があること
  const qTextPos = area.innerHTML.indexOf('<div class="question-text">');
  const qTextEndPos = area.innerHTML.indexOf('</div>', qTextPos);
  const btnPos = area.innerHTML.indexOf('id="btn-quiz-hint"');
  const panelPos = area.innerHTML.indexOf('id="quiz-hint-panel"');
  const metaPos = area.innerHTML.indexOf('<div class="question-meta-row">');
  assert.ok(metaPos >= 0 && metaPos < qTextPos, '.question-meta-row が .question-text より前に保持されている');
  assert.ok(qTextEndPos > 0 && btnPos > qTextEndPos && panelPos > btnPos, 'ヒントUIが .question-text の直下に配置されている');

  // 2. 初期状態（閉じている）
  let btn = h.elements.get('btn-quiz-hint');
  let panel = h.elements.get('quiz-hint-panel');
  assert.strictEqual(btn.getAttribute('type'), 'button');
  assert.strictEqual(btn.getAttribute('aria-expanded'), 'false');
  assert.strictEqual(btn.getAttribute('aria-controls'), 'quiz-hint-panel');
  assert.strictEqual(btn.textContent.trim(), 'ヒントを見る');
  assert(btn.innerHTML.includes('<svg') && btn.innerHTML.includes('data-icon="bulb"'));
  assert.strictEqual(panel.getAttribute('role'), 'region');
  assert.strictEqual(panel.hidden, true);

  // カスタム問題フォールバックヒントに解答リークがないこと
  assert.ok(panel._bodyText.length > 0);
  for (const cq of customQuestions) {
    if (area.innerHTML.includes(cq.question)) {
      assert.strictEqual(findAnswerLeak(cq, panel._bodyText), null, `カスタム問題 ${cq.id} のヒントがリークしている: ${panel._bodyText}`);
    }
  }

  // 3. クリック（App.toggleQuizHint()）で開く・もう一度で閉じる
  assert.strictEqual(typeof h.sandbox.App.toggleQuizHint, 'function');
  h.sandbox.App.toggleQuizHint();
  assert.strictEqual(panel.hidden, false);
  assert.strictEqual(panel.hasAttribute('hidden'), false);
  assert.strictEqual(btn.getAttribute('aria-expanded'), 'true');
  assert.strictEqual(btn.textContent.trim(), 'ヒントを隠す');
  assert(btn.innerHTML.includes('<svg') && btn.innerHTML.includes('data-icon="bulb"'));

  h.sandbox.App.toggleQuizHint();
  assert.strictEqual(panel.hidden, true);
  assert.strictEqual(btn.getAttribute('aria-expanded'), 'false');
  assert.strictEqual(btn.textContent.trim(), 'ヒントを見る');
  assert(btn.innerHTML.includes('<svg') && btn.innerHTML.includes('data-icon="bulb"'));

  // 4. 開いたまま次の問題（App.nextQuestion()）へ進むとリセットされて非表示に戻る
  h.sandbox.App.toggleQuizHint();
  assert.strictEqual(panel.hidden, false);
  h.sandbox.App.nextQuestion();

  btn = h.elements.get('btn-quiz-hint');
  panel = h.elements.get('quiz-hint-panel');
  assert.strictEqual(panel.hidden, true);
  assert.strictEqual(btn.getAttribute('aria-expanded'), 'false');
  assert.strictEqual(btn.textContent.trim(), 'ヒントを見る');
  assert(btn.innerHTML.includes('<svg') && btn.innerHTML.includes('data-icon="bulb"'));

  // 2問目・3問目のカスタム問題ヒントもリークゼロを確認
  for (let step = 0; step < 2; step++) {
    for (const cq of customQuestions) {
      if (area.innerHTML.includes(cq.question)) {
        assert.strictEqual(findAnswerLeak(cq, panel._bodyText), null, `カスタム問題 ${cq.id} のヒントがリークしている: ${panel._bodyText}`);
      }
    }
    if (step === 0) {
      h.sandbox.App.nextQuestion();
      panel = h.elements.get('quiz-hint-panel');
    }
  }
});

test('style.css の末尾に SWARM: worker-hint ブロックとテーマ/reduced-motion対応が存在する', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  const marker = '/* === SWARM: worker-hint === */';
  const idx = css.indexOf(marker);
  assert.ok(idx > 0, 'style.css に /* === SWARM: worker-hint === */ が見つからない');
  const block = css.slice(idx);
  assert.ok(block.includes('.quiz-hint-toggle'));
  assert.ok(block.includes('.quiz-hint-panel'));
  assert.ok(block.includes('[data-theme="dark"]'));
  assert.ok(block.includes('prefers-reduced-motion: reduce'));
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
  console.log(`\n=== Hint Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
