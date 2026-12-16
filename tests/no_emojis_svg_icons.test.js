#!/usr/bin/env node
/**
 * 絵文字完全排除 & 統一モノクロ SVG アイコンシステム検証テスト
 */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const REPO_ROOT = path.join(__dirname, '..');

let passed = 0;
let failed = 0;

function test(name, fn) {
  try {
    fn();
    console.log(`[PASS] ${name}`);
    passed++;
  } catch (err) {
    console.error(`[FAIL] ${name}: ${err && err.stack ? err.stack : err}`);
    failed++;
  }
}

const FORBIDDEN_EMOJI_RE = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE0F}✓✕★☆]/gu;

test('全HTML・JS・CSS対象ファイルに禁止Unicode絵文字および✓✕★☆が残っていないこと', () => {
  const moduleFiles = fs.readdirSync(path.join(REPO_ROOT, 'modules'))
    .filter(f => f.endsWith('.js'))
    .sort()
    .map(f => path.join('modules', f));

  const targetFiles = [
    'index.html',
    'about/index.html',
    'contact/index.html',
    'privacy/index.html',
    'terms/index.html',
    'sitemap/index.html',
    '404.html',
    'script.js',
    'style.css',
    ...moduleFiles
  ];

  const violations = [];
  for (const rel of targetFiles) {
    const full = path.join(REPO_ROOT, rel);
    assert(fs.existsSync(full), `対象ファイルが存在すること: ${rel}`);
    const lines = fs.readFileSync(full, 'utf8').split(/\r?\n/);
    lines.forEach((line, idx) => {
      const matches = line.match(FORBIDDEN_EMOJI_RE);
      if (matches) {
        violations.push(`${rel}:${idx + 1} [${matches.join('')}] ${line.trim().slice(0, 100)}`);
      }
    });
  }
  assert.strictEqual(
    violations.length,
    0,
    `禁止絵文字/記号が残存しています:\n${violations.join('\n')}`
  );
});

test('学問・数式・UI記号 (○×→←⇄±≦≧√∑∫∞πθαβ) は引き続き許容されること', () => {
  const allowedSamples = '○×→←⇄±≦≧√∑∫∞πθαβ';
  assert.strictEqual(allowedSamples.match(FORBIDDEN_EMOJI_RE), null);
});

test('index.html のスクリプト読み込み順序と style.css の構文・.ui-icon 定義が正しいこと', () => {
  const html = fs.readFileSync(path.join(REPO_ROOT, 'index.html'), 'utf8');
  const iconsIdx = html.indexOf('src="modules/icons.js?v=1"');
  const uiIdx = html.indexOf('src="modules/ui.js?v=10"');
  assert(iconsIdx !== -1, 'index.html が modules/icons.js?v=1 を読み込むこと');
  assert(uiIdx !== -1 && iconsIdx < uiIdx, 'modules/icons.js が modules/ui.js より前に読み込まれること');
  assert(html.includes('src="modules/ref_diagrams.js?v=1"'), 'ref_diagrams.js?v=1 が維持されていること');
  assert(html.includes('src="modules/reference.js?v=1"'), 'reference.js?v=1 が維持されていること');

  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  assert(css.includes('.ui-icon'), 'style.css に .ui-icon ルールが存在すること');
  assert(css.includes('.ui-icon--filled'), 'style.css に .ui-icon--filled ルールが存在すること');

  // CSS の中括弧バランス確認
  let depth = 0;
  for (const ch of css) {
    if (ch === '{') depth++;
    else if (ch === '}') depth--;
    assert(depth >= 0, 'style.css で閉じ括弧が過剰になっています');
  }
  assert.strictEqual(depth, 0, 'style.css の波括弧 {} が均衡していること');
});

test('Icons モジュールが統一された currentColor インライン SVG を返すこと', () => {
  const code = fs.readFileSync(path.join(REPO_ROOT, 'modules/icons.js'), 'utf8');
  const sandbox = { window: {} };
  sandbox.window = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(code, ctx, { filename: 'modules/icons.js' });

  const Icons = ctx.window.Icons;
  assert(Icons && typeof Icons.svg === 'function' && typeof Icons.iconText === 'function');

  const requiredNames = [
    'sun', 'moon', 'target', 'pin', 'ruler', 'sigma', 'compass', 'edit', 'bulb',
    'star', 'ban', 'repeat', 'check', 'check-circle', 'x', 'x-circle', 'alert',
    'info', 'search', 'trash', 'copy', 'mail', 'eye', 'eye-off', 'book', 'list',
    'play', 'sparkle', 'upload', 'download', 'save', 'shuffle', 'chart', 'clock',
    'megaphone', 'pen', 'eraser', 'undo', 'keyboard', 'key', 'home', 'map',
    'flask', 'globe', 'monitor', 'sliders', 'chevron', 'filter'
  ];

  for (const name of requiredNames) {
    const out = Icons.svg(name);
    assert(out.startsWith('<svg '), `${name} は <svg で始まること`);
    assert(out.includes(`data-icon="${name}"`), `${name} は data-icon 属性を持つこと`);
    assert(out.includes('viewBox="0 0 24 24"'), `${name} は viewBox="0 0 24 24" を持つこと`);
    assert(out.includes('stroke="currentColor"'), `${name} は currentColor を使うこと`);
    assert(out.includes('stroke-width="2"'), `${name} は stroke-width="2" を持つこと`);
    assert(out.includes('aria-hidden="true"'), `${name} は aria-hidden="true" を持つこと`);
    assert.strictEqual(out.match(FORBIDDEN_EMOJI_RE), null, `${name} の SVG に絵文字が含まれないこと`);
  }

  const filledStar = Icons.svg('star', 'ui-icon--filled');
  assert(filledStar.includes('ui-icon--filled') && filledStar.includes('fill="currentColor"'));

  const labeled = Icons.iconText('bulb', 'ヒントを見る');
  assert(labeled.includes('data-icon="bulb"') && labeled.includes('ヒントを見る'));

  const escaped = Icons.iconText('info', '<script>alert(1)</script>');
  assert(!escaped.includes('<script>'), 'iconText はテキストを XSS エスケープすること');
});

console.log(`\n=== No Emojis & SVG Icons Tests: PASS=${passed}, FAIL=${failed} ===`);
if (failed > 0) process.exit(1);
