#!/usr/bin/env node
/**
 * English Reference UI (`modules/ref_english_ui.js`, `styles/ref_english.css`) テスト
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

function escapeHtml(str) {
  return String(str == null ? '' : str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function stripTags(html) {
  return String(html || '')
    .replace(/<[^>]+>/g, '')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#039;/g, "'")
    .replace(/&amp;/g, '&');
}

// 括弧・引用符の外側（深さ0）に `／` が残っていないか判定する
function hasTopLevelSlash(text) {
  const opens = new Set(['(', '（', '[', '「', '【']);
  const closes = new Set([')', '）', ']', '」', '】']);
  let depth = 0;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (opens.has(ch)) depth++;
    else if (closes.has(ch) && depth > 0) depth--;
    else if (depth === 0 && ch === '／') return true;
  }
  return false;
}

// <li class="eng-entry-row...">...</li> ブロックのテキストを抽出する（ネストした <li> も安全に走査）
function extractEntryRowsText(html) {
  const results = [];
  const openRe = /<li class="eng-entry-row[^"]*">/g;
  let m;
  while ((m = openRe.exec(html)) !== null) {
    let depth = 1;
    let pos = m.index + m[0].length;
    while (depth > 0 && pos < html.length) {
      const nextOpen = html.indexOf('<li', pos);
      const nextClose = html.indexOf('</li>', pos);
      if (nextClose === -1) break;
      if (nextOpen !== -1 && nextOpen < nextClose) {
        depth++;
        pos = nextOpen + 3;
      } else {
        depth--;
        if (depth === 0) {
          results.push(stripTags(html.slice(m.index + m[0].length, nextClose)));
        }
        pos = nextClose + 5;
      }
    }
  }
  return results;
}

const EmojiRegex = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF\u2B50\u26A0-\u26FF\u2700-\u27BF]/u;

const refJson = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'data/references.json'), 'utf8'));
const englishItems = (refJson.items || []).filter(it => it && it.category === 'english');
const RefEnglishUI = require(path.join(REPO_ROOT, 'modules/ref_english_ui.js'));

test('基本公開APIと23件の英語まとめ項目の存在確認', () => {
  assert.strictEqual(typeof RefEnglishUI.renderPreview, 'function');
  assert.strictEqual(typeof RefEnglishUI.renderFormulas, 'function');
  assert.strictEqual(englishItems.length, 23, 'data/references.json に英語項目が23件あること');

  // ブラウザ互換 VM コンテキストでも window.RefEnglishUI が公開されること
  const sandbox = { console };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const code = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_english_ui.js'), 'utf8');
  vm.runInNewContext(code, sandbox, { filename: 'modules/ref_english_ui.js' });
  assert.strictEqual(typeof sandbox.window.RefEnglishUI.renderPreview, 'function');
  assert.strictEqual(typeof sandbox.window.RefEnglishUI.renderFormulas, 'function');
});

test('全23件の英語項目で renderFormulas が未分割 `／` ブロブを残さないこと', () => {
  for (const item of englishItems) {
    const html = RefEnglishUI.renderFormulas(item, escapeHtml);
    assert(html.includes('class="eng-entry-list'), `${item.id}: .eng-entry-list が出力されること`);
    assert(html.includes('class="eng-entry-row'), `${item.id}: .eng-entry-row が出力されること`);

    const rows = extractEntryRowsText(html);
    assert(rows.length >= item.formulas.length, `${item.id}: 行数が式ブロック数以上あること`);
    for (const rowText of rows) {
      assert(!hasTopLevelSlash(rowText), `${item.id}: .eng-entry-row 内に最上位の未分割 ／ が残っている -> ${rowText}`);
    }
  }
});

test('vs 比較エントリが .eng-pair-row / .eng-pair-item / .eng-vs-badge を生成すること', () => {
  const expectedVsIds = [
    'eng-tense-inf',
    'eng-ext-confusable-words',
    'eng-ext-tense-aux',
    'eng-ext-verbals-nuance',
    'eng-ext-negation-ellipsis',
    'eng-ext-noun-article',
    'eng-ext-adj-prep-conj',
    'eng-ext-discourse-markers'
  ];

  for (const id of expectedVsIds) {
    const item = englishItems.find(it => it.id === id);
    assert(item, `${id} が存在すること`);
    const html = RefEnglishUI.renderFormulas(item, escapeHtml);
    assert(html.includes('class="eng-pair-row"'), `${id}: .eng-pair-row が含まれること`);
    assert(html.includes('class="eng-pair-item"'), `${id}: .eng-pair-item が含まれること`);
    assert(html.includes('<span class="eng-vs-badge">vs</span>'), `${id}: .eng-vs-badge が含まれること`);
  }

  // 紛らわしい英単語ペア: 3項比較 (adapt vs adopt vs adept) と `・` 区切り (rise vs raise・lie vs lay) も展開されること
  const confusable = englishItems.find(it => it.id === 'eng-ext-confusable-words');
  const confHtml = RefEnglishUI.renderFormulas(confusable, escapeHtml);
  const pairCount = (confHtml.match(/class="eng-pair-row"/g) || []).length;
  assert(pairCount >= 15, `eng-ext-confusable-words の比較ブロック数が15以上であること (actual=${pairCount})`);
  assert(confHtml.includes('>adapt<'), 'adapt が含まれること');
  assert(confHtml.includes('>adopt<'), 'adopt が含まれること');
  assert(confHtml.includes('>adept<'), 'adept が含まれること');
  assert(confHtml.includes('>rise<') && confHtml.includes('>raise<'), 'rise vs raise が展開されること');
  assert(confHtml.includes('>lie<') && confHtml.includes('>lay<'), 'lie vs lay が展開されること');
});

test('品詞タグ（【動】【名】【名・不可算】【形】【副】【前】【接】【自】【他】【助】）が .eng-pos-badge になること', () => {
  const poly = englishItems.find(it => it.id === 'eng-ext-polysemy');
  const polyHtml = RefEnglishUI.renderFormulas(poly, escapeHtml);
  assert(polyHtml.includes('class="eng-pos-badge eng-pos-badge--verb">自</span>'), '【自】バッジ');
  assert(polyHtml.includes('class="eng-pos-badge eng-pos-badge--verb">他</span>'), '【他】バッジ');

  const conf = englishItems.find(it => it.id === 'eng-ext-confusable-words');
  const confHtml = RefEnglishUI.renderFormulas(conf, escapeHtml);
  assert(confHtml.includes('class="eng-pos-badge eng-pos-badge--verb">動</span>'), '【動】バッジ');
  assert(confHtml.includes('class="eng-pos-badge eng-pos-badge--noun">名</span>'), '【名】バッジ');
  assert(confHtml.includes('class="eng-pos-badge eng-pos-badge--noun">名・不可算</span>'), '【名・不可算】バッジ');
  assert(confHtml.includes('class="eng-pos-badge eng-pos-badge--func">前</span>'), '【前】バッジ');

  // 全品詞タグの網羅テスト
  const synthetic = {
    id: 'eng-synthetic-pos',
    category: 'english',
    formulas: [{
      label: '全品詞テスト',
      expr: 'run【動】走る ／ book【名】本 ／ advice【名・不可算】助言 ／ fast【形】速い ／ quickly【副】素早く ／ in【前】〜の中に ／ although【接】〜だけれども ／ rise【自】上がる ／ raise【他】上げる ／ must【助】〜しなければならない'
    }]
  };
  const synHtml = RefEnglishUI.renderFormulas(synthetic, escapeHtml);
  for (const tag of ['動', '名', '名・不可算', '形', '副', '前', '接', '自', '他', '助']) {
    assert(synHtml.includes(`>${tag}</span>`), `品詞バッジ ${tag} が生成されること`);
  }
  assert(synHtml.includes('class="eng-term"'), '.eng-term が生成されること');
  assert(synHtml.includes('class="eng-meaning"'), '.eng-meaning が生成されること');
});

test('全23件のカード一覧プレビューが2〜3行以内かつ簡潔で `／` を含まないこと', () => {
  for (const item of englishItems) {
    const prevHtml = RefEnglishUI.renderPreview(item, escapeHtml);
    assert(prevHtml.includes('class="ref-eng-preview-list"'), `${item.id}: .ref-eng-preview-list があること`);
    const rowCount = (prevHtml.match(/class="ref-eng-preview-row/g) || []).length;
    assert(rowCount >= 1 && rowCount <= 3, `${item.id}: プレビュー行数が1〜3行であること (actual=${rowCount})`);
    assert(!prevHtml.includes('／'), `${item.id}: プレビューに ／ が残らないこと`);

    const rowMatches = prevHtml.match(/<div class="ref-eng-preview-row[^"]*">[\s\S]*?<\/div>/g) || [];
    for (const rowHtml of rowMatches) {
      const text = stripTags(rowHtml).trim();
      assert(text.length > 0 && text.length <= 75, `${item.id}: プレビュー各行が簡潔であること (len=${text.length}: ${text})`);
    }
  }
});

test('XSS ペイロードが renderText / エスケープを通して完全に無害化されること', () => {
  const xssItem = {
    id: 'eng-xss-test',
    category: 'english',
    formulas: [
      {
        label: '<script>alert("label")</script>',
        expr: '<img src=x onerror=alert(1)>【動】テスト vs "><svg onload=alert(2)>【名】<script>evil()</script> ／ <b onmouseover=alert(3)>foo</b>（<script>x</script>）'
      },
      {
        label: 'pos-xss',
        expr: 'safe【<script>alert(9)</script>】テスト'
      }
    ]
  };

  const formulasHtml = RefEnglishUI.renderFormulas(xssItem, escapeHtml);
  const previewHtml = RefEnglishUI.renderPreview(xssItem, escapeHtml);
  // renderText 未指定のフォールバックでも安全であること
  const fallbackHtml = RefEnglishUI.renderFormulas(xssItem);

  for (const out of [formulasHtml, previewHtml, fallbackHtml]) {
    assert(!/<script\b/i.test(out), '生の <script タグが出力されないこと');
    assert(!/<img\b/i.test(out), '生の <img タグが出力されないこと');
    assert(!/<svg\b/i.test(out), '生の <svg タグが出力されないこと');
    // 出力される全 HTML タグがホワイトリスト内であり、イベント属性を持たないことを検証
    const tags = out.match(/<\/?[a-z][^>]*>/gi) || [];
    for (const tag of tags) {
      assert(/^<\/?(?:div|ul|li|span)(?:\s+(?:class|aria-hidden)="[^"]*")*>$/.test(tag), `不正または未エスケープのタグを検出: ${tag}`);
      assert(!/\bon\w+=/i.test(tag), `タグ内にイベント属性を検出: ${tag}`);
    }
    assert(out.includes('&lt;script&gt;') || out.includes('&lt;img'), 'XSS文字列がテキストとしてエスケープ保持されること');
  }
});

test('styles/ref_english.css の主要クラス・Light/Dark・モバイル対応確認', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'styles/ref_english.css'), 'utf8');
  const requiredSelectors = [
    '.eng-entry-list',
    '.eng-entry-row',
    '.eng-pair-row',
    '.eng-pair-item',
    '.eng-vs-badge',
    '.eng-pos-badge',
    '.eng-term',
    '.eng-meaning',
    '.ref-eng-preview-list',
    '.ref-eng-preview-row',
    '[data-theme="dark"]',
    '@media (max-width: 600px)'
  ];
  for (const sel of requiredSelectors) {
    assert(css.includes(sel), `styles/ref_english.css に ${sel} が含まれること`);
  }
});

test('全所有ファイルおよび生成HTMLに絵文字がゼロであること', () => {
  const files = [
    'modules/ref_english_ui.js',
    'styles/ref_english.css',
    'generators/ref_english_ext.py'
  ];
  for (const rel of files) {
    const content = fs.readFileSync(path.join(REPO_ROOT, rel), 'utf8');
    const match = content.match(EmojiRegex);
    assert(!match, `${rel} に絵文字が含まれてはいけない (found=${match && match[0]})`);
  }

  for (const item of englishItems) {
    const fHtml = RefEnglishUI.renderFormulas(item, escapeHtml);
    const pHtml = RefEnglishUI.renderPreview(item, escapeHtml);
    assert(!EmojiRegex.test(fHtml), `${item.id}: renderFormulas 出力に絵文字が含まれてはいけない`);
    assert(!EmojiRegex.test(pHtml), `${item.id}: renderPreview 出力に絵文字が含まれてはいけない`);
  }
});

(async function run() {
  for (const t of tests) {
    try {
      await t.fn();
      passed++;
      console.log(`PASS: ${t.name}`);
    } catch (err) {
      failed++;
      console.error(`FAIL: ${t.name}\n  ${err && err.stack ? err.stack : err}`);
    }
  }
  console.log(`\nSummary: ${passed} passed, ${failed} failed (total ${tests.length})`);
  if (failed > 0) process.exit(1);
})();
