#!/usr/bin/env node
/**
 * オフライン手書き入力・文字認識・正規化ユニットテスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const http = require('http');
const https = require('https');

const HW_PATH = path.join(__dirname, '..', 'modules', 'handwriting.js');
const Handwriting = require(HW_PATH);

let passed = 0;
let failed = 0;

function test(name, fn) {
  try {
    fn();
    passed++;
    console.log(`[PASS] ${name}`);
  } catch (err) {
    failed++;
    console.error(`[FAIL] ${name}: ${err && err.stack ? err.stack : err}`);
  }
}

// テスト用の自然な手書きストローク生成ヘルパー（位置・サイズ変換＋わずかな揺らぎ付与）
function makePts(coords, ox, oy, sx, sy, jitter = 0) {
  return coords.map(([x, y], idx) => {
    const jx = jitter ? Math.sin(idx * 2.1 + x) * jitter : 0;
    const jy = jitter ? Math.cos(idx * 1.7 + y) * jitter : 0;
    return { x: ox + x * sx + jx, y: oy + y * sy + jy };
  });
}

function makeCircle(cx, cy, rx, ry, steps = 20, startAngle = -Math.PI / 2) {
  const pts = [];
  for (let i = 0; i <= steps; i++) {
    const a = startAngle + (i / steps) * Math.PI * 2;
    pts.push({ x: cx + Math.cos(a) * rx, y: cy + Math.sin(a) * ry });
  }
  return pts;
}

// 1. オフライン保証テスト（外部HTTP通信・外部URLゼロ）
test('オフライン専用: 外部通信・外部URL・APIキー参照が存在しない', () => {
  const src = fs.readFileSync(HW_PATH, 'utf8');
  assert(!/https?:\/\//i.test(src), '外部HTTP/HTTPS URLが含まれている');
  assert(!/\bfetch\s*\(/i.test(src), 'fetch呼び出しが含まれている');
  assert(!/XMLHttpRequest/i.test(src), 'XMLHttpRequestが含まれている');

  // 実行中にグローバルfetch/http/httpsが一切呼ばれないことをスパイで確認
  let netCalls = 0;
  const origFetch = global.fetch;
  const origHttpReq = http.request;
  const origHttpsReq = https.request;
  global.fetch = () => { netCalls++; throw new Error('Network call forbidden'); };
  http.request = () => { netCalls++; throw new Error('HTTP call forbidden'); };
  https.request = () => { netCalls++; throw new Error('HTTPS call forbidden'); };

  try {
    Handwriting.normalizeAnswer('SO₄²⁻');
    const pad = Handwriting.createPadModel();
    pad.addStroke([{ x: 20, y: 20 }, { x: 20, y: 80 }]);
    pad.recognize();
    assert.strictEqual(netCalls, 0, 'オフライン実行中に通信が発生');
  } finally {
    global.fetch = origFetch;
    http.request = origHttpReq;
    https.request = origHttpsReq;
  }
});

// 2. normalizeAnswer の網羅テスト
test('normalizeAnswer: 化学イオン・化学式・数式・全角記号・日本語表記ゆれを統一', () => {
  const eqPairs = [
    ['H⁺', 'H+'],
    ['H⁺', 'H^+'],
    ['OH⁻', 'OH-'],
    ['OH⁻', 'OH^-'],
    ['Cu²⁺', 'Cu2+'],
    ['Cu²⁺', 'Cu^2+'],
    ['Cu²⁺', 'Cu^{2+}'],
    ['SO₄²⁻', 'SO4^2-'],
    ['SO₄²⁻', 'SO42-'],
    ['SO₄²⁻', 'SO₄^2-'],
    ['NO₃⁻', 'NO3^-'],
    ['NO₃⁻', 'NO3-'],
    ['H₂O', 'H2O'],
    ['Al₂(SO₄)₃', 'Al2(SO4)3'],
    ['x² - 2x - 15', 'x^2 - 2x - 15'],
    ['x² - 2x - 15', 'x²−2x−15'],
    ['ｘ²　−　２ｘ　−　１５', 'x^2 - 2x - 15'],
    ['√2', 'sqrt(2)'],
    ['2√6', '2sqrt(6)'],
    ['√(x + 1)', 'sqrt(x+1)'],
    ['３×ｘ÷２＝６．５', '3*x/2=6.5'],
    ['〜を取り除く', '～を取り除く'],
    ['ジャン＝ジャック・ルソー', 'ジャン=ジャック・ルソー']
  ];

  for (const [a, b] of eqPairs) {
    assert.strictEqual(
      Handwriting.normalizeAnswer(a),
      Handwriting.normalizeAnswer(b),
      `一致すべきペアが不一致: "${a}" vs "${b}" -> "${Handwriting.normalizeAnswer(a)}" vs "${Handwriting.normalizeAnswer(b)}"`
    );
  }

  // 誤一致してはならないケース
  assert.notStrictEqual(Handwriting.normalizeAnswer('2^3'), Handwriting.normalizeAnswer('23'));
  assert.notStrictEqual(Handwriting.normalizeAnswer('10^-3'), Handwriting.normalizeAnswer('10-3'));
  assert.notStrictEqual(Handwriting.normalizeAnswer('ウィルヒョー'), Handwriting.normalizeAnswer('ウィルヒョ-'));
});

// 3. 単一文字・数字・記号のストローク認識テスト
test('単一文字認識: 数字 0-9', () => {
  const samples = {
    '0': [makeCircle(50, 50, 26, 42, 24)],
    '1': [makePts([[32, 24], [50, 10], [50, 90]], 10, 10, 1, 1)],
    '2': [makePts([[20, 28], [38, 12], [62, 12], [78, 28], [66, 52], [20, 88], [84, 88]], 10, 10, 1, 1)],
    '3': [makePts([[22, 20], [52, 10], [78, 24], [64, 46], [42, 48], [74, 56], [80, 76], [54, 92], [20, 80]], 10, 10, 1, 1)],
    '4': [
      makePts([[60, 10], [16, 66], [84, 66]], 10, 10, 1, 1),
      makePts([[64, 10], [64, 92]], 10, 10, 1, 1)
    ],
    '5': [
      makePts([[26, 14], [24, 48], [60, 46], [82, 66], [56, 92], [22, 82]], 10, 10, 1, 1),
      makePts([[26, 14], [78, 14]], 10, 10, 1, 1)
    ],
    '6': [makePts([[72, 12], [42, 14], [22, 42], [20, 76], [48, 92], [78, 76], [74, 54], [46, 48], [22, 62]], 10, 10, 1, 1)],
    '7': [makePts([[18, 14], [82, 14], [42, 92]], 10, 10, 1, 1)],
    '8': [makePts([[50, 48], [26, 34], [26, 14], [50, 8], [74, 14], [74, 34], [50, 48], [22, 64], [22, 84], [50, 92], [78, 84], [78, 64], [50, 48]], 10, 10, 1, 1)],
    '9': [makePts([[76, 28], [54, 10], [26, 16], [20, 38], [42, 52], [76, 34], [58, 92]], 10, 10, 1, 1)]
  };

  for (const [expected, strokes] of Object.entries(samples)) {
    const res = Handwriting.recognizeChar(strokes);
    assert.strictEqual(res.char, expected, `数字 ${expected} 認識失敗: got "${res.char}" (cands: ${JSON.stringify(res.candidates.slice(0, 3))})`);
  }
});

test('単一文字認識: 英字・記号 (+, -, =, /, √, x, H, O, C, u, S)', () => {
  const samples = {
    '+': [makePts([[14, 50], [86, 50]], 0, 0, 1, 1), makePts([[50, 14], [50, 86]], 0, 0, 1, 1)],
    '-': [makePts([[10, 50], [90, 50]], 0, 0, 1, 1)],
    '=': [makePts([[14, 34], [86, 34]], 0, 0, 1, 1), makePts([[14, 66], [86, 66]], 0, 0, 1, 1)],
    '/': [makePts([[82, 12], [18, 88]], 0, 0, 1, 1)],
    '√': [makePts([[10, 54], [26, 50], [42, 88], [60, 14], [96, 14]], 0, 0, 1, 1)],
    'H': [makePts([[22, 10], [22, 90]], 0, 0, 1, 1), makePts([[78, 10], [78, 90]], 0, 0, 1, 1), makePts([[22, 50], [78, 50]], 0, 0, 1, 1)],
    'C': [makePts([[78, 24], [54, 10], [24, 24], [18, 50], [24, 76], [54, 90], [78, 76]], 0, 0, 1, 1)],
    'S': [makePts([[76, 22], [52, 10], [24, 22], [28, 42], [74, 58], [76, 78], [48, 90], [20, 78]], 0, 0, 1, 1)]
  };

  for (const [expected, strokes] of Object.entries(samples)) {
    const res = Handwriting.recognizeChar(strokes);
    assert.strictEqual(res.char, expected, `記号/英字 ${expected} 認識失敗: got "${res.char}" (cands: ${JSON.stringify(res.candidates.slice(0, 3))})`);
  }

  // `x`（2本斜め交差）は大小x/Xのいずれかに認識され、正規化一致する
  const xStrokes = [makePts([[20, 20], [80, 80]], 0, 0, 1, 1), makePts([[80, 20], [20, 80]], 0, 0, 1, 1)];
  const xRes = Handwriting.recognizeChar(xStrokes);
  assert(['x', 'X'].includes(xRes.char), `x 認識失敗: got "${xRes.char}"`);
});

// 文字部品を任意矩形へ配置するヘルパー
function glyphH(ox, oy, s) {
  return [
    makePts([[22, 10], [22, 90]], ox, oy, s, s, 0.4),
    makePts([[78, 10], [78, 90]], ox, oy, s, s, 0.4),
    makePts([[22, 50], [78, 50]], ox, oy, s, s, 0.4)
  ];
}
function glyphO(ox, oy, s) {
  return [makeCircle(ox + 50 * s, oy + 50 * s, 34 * s, 40 * s, 22)];
}
function glyphC(ox, oy, s) {
  return [makePts([[78, 24], [54, 10], [24, 24], [18, 50], [24, 76], [54, 90], [78, 76]], ox, oy, s, s)];
}
function glyphU(ox, oy, s) {
  return [makePts([[24, 34], [24, 72], [44, 86], [72, 72], [74, 34], [76, 86]], ox, oy, s, s)];
}
function glyphS(ox, oy, s) {
  return [makePts([[76, 22], [52, 10], [24, 22], [28, 42], [74, 58], [76, 78], [48, 90], [20, 78]], ox, oy, s, s)];
}
function glyphX(ox, oy, s) {
  return [
    makePts([[22, 32], [78, 86]], ox, oy, s, s),
    makePts([[78, 32], [22, 86]], ox, oy, s, s)
  ];
}
function glyph2(ox, oy, s) {
  return [makePts([[20, 28], [34, 12], [58, 10], [78, 24], [72, 46], [20, 90], [84, 90]], ox, oy, s, s)];
}
function glyph3(ox, oy, s) {
  return [makePts([[22, 20], [52, 10], [78, 24], [68, 45], [42, 48], [74, 56], [80, 76], [54, 92], [20, 80]], ox, oy, s, s)];
}
function glyph4(ox, oy, s) {
  return [
    makePts([[62, 10], [15, 66], [86, 66]], ox, oy, s, s),
    makePts([[65, 10], [65, 92]], ox, oy, s, s)
  ];
}
function glyphPlus(ox, oy, s) {
  return [
    makePts([[14, 50], [86, 50]], ox, oy, s, s),
    makePts([[50, 14], [50, 86]], ox, oy, s, s)
  ];
}
function glyphMinus(ox, oy, s) {
  return [makePts([[10, 50], [90, 50]], ox, oy, s, s)];
}
function glyphSqrt(ox, oy, s, widthScale = 1) {
  return [makePts([[10, 54], [26, 50], [42, 88], [60, 14], [96 * widthScale, 14]], ox, oy, s, s)];
}

// 4. 2D空間レイアウト・複合式認識テスト
test('複合認識: x^2 / x²', () => {
  const strokes = [
    ...glyphX(20, 60, 0.7),
    ...glyph2(95, 25, 0.42)
  ];
  const res = Handwriting.recognize(strokes);
  assert.strictEqual(Handwriting.normalizeAnswer(res.text), 'x^2', `x^2 認識失敗: text="${res.text}", ascii="${res.ascii}"`);
  assert(res.text.includes('²'), `上付き²が出力されていない: "${res.text}"`);
});

test('複合認識: H₂O / H2O', () => {
  const strokes = [
    ...glyphH(20, 40, 0.7),
    ...glyph2(100, 75, 0.42),
    ...glyphO(155, 40, 0.7)
  ];
  const res = Handwriting.recognize(strokes);
  assert.strictEqual(Handwriting.normalizeAnswer(res.text), 'h2o', `H2O 認識失敗: text="${res.text}"`);
  assert.strictEqual(res.text, 'H₂O', `下付き₂のUnicode出力不一致: got "${res.text}"`);
});

test('複合認識: H⁺ および Cu²⁺', () => {
  const hPlusStrokes = [
    ...glyphH(20, 50, 0.75),
    ...glyphPlus(105, 25, 0.38)
  ];
  const hRes = Handwriting.recognize(hPlusStrokes);
  assert.strictEqual(hRes.text, 'H⁺', `H⁺ 認識失敗: got "${hRes.text}"`);
  assert.strictEqual(Handwriting.normalizeAnswer(hRes.text), 'h+');

  const cu2PlusStrokes = [
    ...glyphC(20, 50, 0.75),
    ...glyphU(95, 55, 0.65),
    ...glyph2(165, 25, 0.38),
    ...glyphPlus(210, 25, 0.36)
  ];
  const cuRes = Handwriting.recognize(cu2PlusStrokes);
  assert.strictEqual(Handwriting.normalizeAnswer(cuRes.text), 'cu2+', `Cu²⁺ 認識失敗: got "${cuRes.text}"`);
  assert(cuRes.text === 'Cu²⁺' || cuRes.text === 'cu²⁺', `Cu²⁺ 上付き不一致: got "${cuRes.text}"`);
});

test('複合認識: SO₄²⁻ (下付きと上付きの連続)', () => {
  const strokes = [
    ...glyphS(20, 50, 0.75),
    ...glyphO(95, 50, 0.75),
    ...glyph4(175, 82, 0.40),
    ...glyph2(225, 22, 0.38),
    ...glyphMinus(270, 24, 0.36)
  ];
  const res = Handwriting.recognize(strokes);
  assert.strictEqual(res.text, 'SO₄²⁻', `SO₄²⁻ 認識失敗: got "${res.text}"`);
  assert.strictEqual(Handwriting.normalizeAnswer(res.text), 'so42-');
});

test('複合認識: 平方根 √2 と水平分数 3/4', () => {
  const sqrtStrokes = [
    ...glyphSqrt(20, 40, 0.85, 1.5),
    ...glyph2(82, 58, 0.55)
  ];
  const sqrtRes = Handwriting.recognize(sqrtStrokes);
  assert.strictEqual(Handwriting.normalizeAnswer(sqrtRes.text), 'sqrt(2)', `√2 認識失敗: got "${sqrtRes.text}"`);

  // 水平分数棒による 3/4
  const fracStrokes = [
    ...glyph3(55, 20, 0.52),
    makePts([[25, 88], [135, 88]], 0, 0, 1, 1),
    ...glyph4(55, 102, 0.52)
  ];
  const fracRes = Handwriting.recognize(fracStrokes);
  assert.strictEqual(fracRes.text, '3/4', `水平分数 3/4 認識失敗: got "${fracRes.text}"`);

  // スラッシュによる 3/4
  const slashFracStrokes = [
    ...glyph3(20, 45, 0.6),
    makePts([[104, 48], [76, 102]], 0, 0, 1, 1),
    ...glyph4(115, 45, 0.6)
  ];
  const slashRes = Handwriting.recognize(slashFracStrokes);
  assert.strictEqual(slashRes.text, '3/4', `斜線分数 3/4 認識失敗: got "${slashRes.text}"`);
});

test('複合認識: OH⁻, NO₃⁻, x² - 2x - 15 および幾何特徴量チェック', () => {
  // 幾何特徴量チェック (ループ数・交差数)
  const feat0 = Handwriting.extractFeatures([makeCircle(50, 50, 26, 42, 24)]);
  const feat8 = Handwriting.extractFeatures([
    makePts([[50, 48], [26, 34], [26, 14], [50, 8], [74, 14], [74, 34], [50, 48], [22, 64], [22, 84], [50, 92], [78, 84], [78, 64], [50, 48]], 0, 0, 1, 1)
  ]);
  const featPlus = Handwriting.extractFeatures(glyphPlus(0, 0, 1));
  const featEq = Handwriting.extractFeatures([
    makePts([[14, 34], [86, 34]], 0, 0, 1, 1),
    makePts([[14, 66], [86, 66]], 0, 0, 1, 1)
  ]);
  assert.strictEqual(feat0.loops, 1);
  assert.strictEqual(feat8.loops, 2);
  assert(featPlus.intersections >= 1);
  assert.strictEqual(featEq.intersections, 0);

  // OH⁻
  const ohMinus = [
    ...glyphO(20, 50, 0.75),
    ...glyphH(95, 50, 0.75),
    ...glyphMinus(170, 25, 0.36)
  ];
  const ohRes = Handwriting.recognize(ohMinus);
  assert.strictEqual(ohRes.text, 'OH⁻', `OH⁻ 認識失敗: got "${ohRes.text}"`);
  assert.strictEqual(Handwriting.normalizeAnswer(ohRes.text), 'oh-');

  // x² - 2x - 15
  const glyph1 = (ox, oy, s) => [makePts([[32, 24], [50, 10], [50, 90]], ox, oy, s, s)];
  const glyph5 = (ox, oy, s) => [
    makePts([[26, 14], [24, 48], [60, 46], [82, 66], [56, 92], [22, 82]], ox, oy, s, s),
    makePts([[26, 14], [78, 14]], ox, oy, s, s)
  ];
  const polyStrokes = [
    ...glyphX(10, 55, 0.65),
    ...glyph2(72, 24, 0.38),
    ...glyphMinus(115, 62, 0.45),
    ...glyph2(170, 50, 0.65),
    ...glyphX(230, 55, 0.65),
    ...glyphMinus(295, 62, 0.45),
    ...glyph1(350, 50, 0.65),
    ...glyph5(405, 50, 0.65)
  ];
  const polyRes = Handwriting.recognize(polyStrokes);
  assert.strictEqual(
    Handwriting.normalizeAnswer(polyRes.text),
    Handwriting.normalizeAnswer('x^2 - 2x - 15'),
    `多項式 x²-2x-15 認識失敗: got "${polyRes.text}"`
  );
});

test('日本語かなモード: かな文字列の認識', () => {
  const aKana = [
    makePts([[22, 28], [76, 24]], 10, 10, 1, 1),
    makePts([[50, 12], [46, 84]], 10, 10, 1, 1),
    makePts([[70, 42], [52, 78], [24, 82], [22, 60], [54, 48], [80, 62], [68, 86]], 10, 10, 1, 1)
  ];
  const res = Handwriting.recognize(aKana, { mode: 'ja', includeKana: true });
  assert.strictEqual(res.text, 'あ', `ひらがな「あ」認識失敗: got "${res.text}"`);
});

// 5. Canvasモデル（Undo / 消しゴム / 全消去）状態テスト
test('Canvasモデル: addStroke / Undo / Eraser / Clear の状態遷移', () => {
  const pad = Handwriting.createPadModel();
  assert.strictEqual(pad.getStrokes().length, 0);
  assert.strictEqual(pad.canUndo(), false);

  // 2ストローク追加
  pad.addStroke([{ x: 10, y: 10 }, { x: 10, y: 90 }]);
  pad.addStroke([{ x: 100, y: 10 }, { x: 100, y: 90 }]);
  assert.strictEqual(pad.getStrokes().length, 2);
  assert.strictEqual(pad.canUndo(), true);

  // Undoで1本に戻る
  assert.strictEqual(pad.undo(), true);
  assert.strictEqual(pad.getStrokes().length, 1);

  // もう1本追加して消しゴムで1本目を消去
  pad.addStroke([{ x: 120, y: 20 }, { x: 180, y: 80 }]);
  assert.strictEqual(pad.getStrokes().length, 2);
  pad.setMode('eraser');
  assert.strictEqual(pad.getMode(), 'eraser');
  const erasedCount = pad.eraseAt(10, 50, 12);
  assert.strictEqual(erasedCount, 1);
  assert.strictEqual(pad.getStrokes().length, 1);

  // Undoで消しゴム取り消し
  assert.strictEqual(pad.undo(), true);
  assert.strictEqual(pad.getStrokes().length, 2);

  // 全消去 & Undo復元
  assert.strictEqual(pad.clear(), true);
  assert.strictEqual(pad.getStrokes().length, 0);
  assert.strictEqual(pad.clear(), false);
  assert.strictEqual(pad.undo(), true);
  assert.strictEqual(pad.getStrokes().length, 2);
});

// 6. 上付き・下付きパレット変換ヘルパーテスト
test('上付き・下付き変換ヘルパー: toSuperscript / toSubscript / toggleLastScript', () => {
  assert.strictEqual(Handwriting.toSuperscript('2+'), '²⁺');
  assert.strictEqual(Handwriting.toSubscript('4'), '₄');

  const fakeInput = {
    value: 'H2O',
    selectionStart: 2,
    selectionEnd: 2,
    setSelectionRange(s, e) { this.selectionStart = s; this.selectionEnd = e; }
  };
  Handwriting.toggleLastScript(fakeInput, 'sub');
  assert.strictEqual(fakeInput.value, 'H₂O');
  Handwriting.toggleLastScript(fakeInput, 'sub');
  assert.strictEqual(fakeInput.value, 'H2O');

  const fakeIon = {
    value: 'Cu2+',
    selectionStart: 2,
    selectionEnd: 4,
    setSelectionRange(s, e) { this.selectionStart = s; this.selectionEnd = e; }
  };
  Handwriting.toggleLastScript(fakeIon, 'sup');
  assert.strictEqual(fakeIon.value, 'Cu²⁺');
});

// 7. Node VM 統合テスト: script.js + Handwriting 記述式正誤判定・同期フラッシュ
test('script.js 統合: 記述問題での正規化判定と手書きマウント・送信', () => {
  const vm = require('vm');
  const elements = new Map();
  const makeClassList = () => {
    const s = new Set();
    return {
      add: (...a) => a.forEach(x => x && s.add(x)),
      remove: (...a) => a.forEach(x => s.delete(x)),
      toggle: (x, f) => { if (f === undefined) { if (s.has(x)) { s.delete(x); return false; } s.add(x); return true; } if (f) s.add(x); else s.delete(x); return !!f; },
      contains: x => s.has(x)
    };
  };
  const makeEl = (tag, id = '') => {
    const listeners = {};
    const el = {
      tagName: String(tag).toUpperCase(),
      id,
      classList: makeClassList(),
      style: { setProperty() {} },
      dataset: {},
      attributes: {},
      children: [],
      value: '',
      disabled: false,
      hidden: false,
      _innerHTML: '',
      _textContent: '',
      setAttribute(k, v) { this.attributes[k] = String(v); },
      removeAttribute(k) { delete this.attributes[k]; },
      getAttribute(k) { return this.attributes[k] ?? null; },
      addEventListener(ev, cb) { (listeners[ev] = listeners[ev] || []).push(cb); },
      dispatch(ev, extra = {}) { (listeners[ev] || []).forEach(fn => fn({ preventDefault() {}, stopPropagation() {}, ...extra })); },
      appendChild(c) { this.children.push(c); return c; },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      getBoundingClientRect() { return { left: 0, top: 0, width: 420, height: 180 }; },
      getContext() {
        return {
          save() {}, restore() {}, setTransform() {}, clearRect() {},
          beginPath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {}, arc() {},
          stroke() {}, fill() {}, setLineDash() {}
        };
      },
      set innerHTML(v) {
        this._innerHTML = String(v || '');
        this._textContent = this._innerHTML.replace(/<[^>]+>/g, '');
        if (id === 'quiz-area') {
          if (this._innerHTML.includes('id="handwriting-host"')) makeEl('div', 'handwriting-host');
          if (this._innerHTML.includes('id="answer-text"')) makeEl('input', 'answer-text');
        }
      },
      get innerHTML() { return this._innerHTML; },
      set textContent(v) { this._textContent = String(v || ''); },
      get textContent() { return this._textContent; }
    };
    if (id) elements.set(id, el);
    return el;
  };
  ['quiz-feedback', 'quiz-actions', 'quiz-area', 'quiz-progress-fill', 'quiz-progress-text',
   'quiz-subject-name', 'quiz-unit-name', 'btn-next-question', 'toast-container'].forEach(id => makeEl('div', id));

  const storageData = new Map();
  const sandbox = {
    console, Math, Date, JSON, Array, Object, String, Number, Boolean, Set, Map, RegExp, Error, Promise,
    parseInt, parseFloat, isNaN, encodeURIComponent, decodeURIComponent,
    setTimeout, clearTimeout,
    devicePixelRatio: 1,
    localStorage: {
      getItem: k => storageData.get(k) ?? null,
      setItem: (k, v) => storageData.set(k, String(v)),
      removeItem: k => storageData.delete(k)
    },
    document: {
      documentElement: { setAttribute() {}, getAttribute: () => 'dark' },
      createElement: tag => makeEl(tag),
      getElementById: id => elements.get(id) || null,
      querySelector: () => null,
      querySelectorAll: () => [],
      addEventListener() {}
    },
    fetch: async () => ({ ok: false, status: 404, json: async () => ({}) })
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);
  for (const rel of ['modules/storage.js', 'modules/ui.js', 'modules/questionGenerator.js', 'modules/handwriting.js', 'script.js']) {
    const code = fs.readFileSync(path.join(__dirname, '..', rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }

  // checkAnswer 経由と同等の正規化＋実記述問題チェック（questions.json の記述問題で確認）
  const qJson = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'questions.json'), 'utf8'));
  const mathQ = qJson.questions.find(q => q.type === '記述' && q.answer === 'x² - 2x - 15');
  const ionQ = qJson.questions.find(q => q.type === '記述' && q.answer === 'SO₄²⁻');
  const sqrtQ = qJson.questions.find(q => q.type === '記述' && q.answer === '2√6');
  assert(mathQ && ionQ && sqrtQ, 'questions.json に検証対象の記述問題が見つからない');

  assert.strictEqual(ctx.Handwriting.normalizeAnswer('ｘ²−２ｘ−１５'), ctx.Handwriting.normalizeAnswer(mathQ.answer));
  assert.strictEqual(ctx.Handwriting.normalizeAnswer('x^2 - 2x - 15'), ctx.Handwriting.normalizeAnswer(mathQ.answer));
  assert.strictEqual(ctx.Handwriting.normalizeAnswer('SO₄²⁻'), ctx.Handwriting.normalizeAnswer(ionQ.answer));
  assert.strictEqual(ctx.Handwriting.normalizeAnswer('SO4^2-'), ctx.Handwriting.normalizeAnswer(ionQ.answer));
  assert.strictEqual(ctx.Handwriting.normalizeAnswer('2sqrt(6)'), ctx.Handwriting.normalizeAnswer(sqrtQ.answer));

  // mount -> モード切替 -> 手書きボタン類の存在確認
  const host = makeEl('div', 'test-host');
  const inp = makeEl('input', 'test-input');
  const session = ctx.Handwriting.mount({ host, input: inp, question: ionQ });
  assert(session && host.children.length === 1, 'Handwriting.mount 失敗');
  const switcher = host.children[0].children[0];
  assert.strictEqual(switcher.children.length, 2, 'キーボード/手書き切替ボタン数不正');
  assert(switcher.children[0].textContent.includes('キーボード'));
  assert(switcher.children[1].textContent.includes('手書き'));

  // 手書きパネル内のツールバーとキャンバス確認
  const panel = host.children[0].children[1];
  const toolbar = panel.children[0];
  const labels = toolbar.children.map(b => b.textContent);
  assert(labels.some(l => l.includes('元に戻す')), '元に戻すボタン欠落');
  assert(labels.some(l => l.includes('消しゴム')), '消しゴムボタン欠落');
  assert(labels.some(l => l.includes('全消去')), '全消去ボタン欠落');
  assert(labels.some(l => l.includes('認識実行')), '認識実行ボタン欠落');
  ctx.Handwriting.cleanup();
});

console.log(`\n=== Handwriting Tests: PASS=${passed}, FAIL=${failed} ===`);
if (failed > 0) process.exitCode = 1;
