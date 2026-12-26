#!/usr/bin/env node
/**
 * Math Diagrams Visual Audit & Registry API Test
 * - 全数学図解の viewBox 余白・文字境界収まり・テキスト非重複検証
 * - .svg-halo / .svg-label-pill による文字被り対策検証
 * - Light / Dark 両テーマの --diag-* CSS 変数定義・コントラスト・ロール分離検証
 * - window.RefDiagrams.register() & helpers API / XSS / 禁止文字検証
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

function loadDiagrams() {
  const code = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams.js'), 'utf8');
  const sandbox = {
    console,
    Math,
    Array,
    Object,
    String,
    Number,
    Boolean,
    RegExp
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(code, ctx, { filename: 'modules/ref_diagrams.js' });
  return ctx.RefDiagrams;
}

function estWidth(txt, fsPx) {
  let w = 0;
  for (const ch of String(txt || '')) {
    if (ch === ' ') w += fsPx * 0.28;
    else if (".,:|·()[]{}'".includes(ch)) w += fsPx * 0.36;
    else if ('=+-×/<>≦≧≠∝⇔⇒'.includes(ch)) w += fsPx * 0.62;
    else if ('²³⁴⁰¹⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉'.includes(ch)) w += fsPx * 0.44;
    else if ('αβγθφμπσΔ√∞'.includes(ch)) w += fsPx * 0.64;
    else if (ch.charCodeAt(0) >= 0x2E80) w += fsPx * 1.02;
    else if (ch >= 'A' && ch <= 'Z') w += fsPx * 0.68;
    else w += fsPx * 0.56;
  }
  return w;
}

function decodeXml(s) {
  return String(s || '')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, '&');
}

function hexToRgb(hex) {
  const m = String(hex || '').trim().match(/^#([0-9a-f]{6})$/i);
  assert(m, `Invalid hex color: ${hex}`);
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function relLuminance(hex) {
  const rgb = hexToRgb(hex).map(v => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
}

function contrastRatio(hex1, hex2) {
  const l1 = relLuminance(hex1);
  const l2 = relLuminance(hex2);
  const hi = Math.max(l1, l2);
  const lo = Math.min(l1, l2);
  return (hi + 0.05) / (lo + 0.05);
}

const REQUIRED_MATH_IDS = [
  'math-quad-vertex',
  'math-quad-discriminant',
  'math-quad-placement',
  'math-trig-triangle',
  'math-trig-unit-circle',
  'math-fig-distance',
  'math-calculus-integral',
  'math-cubic-8box',
  'math-circle-power',
  'math-normal-dist',
  'math-vector-inner-product',
  'math-vector-lever',
  'math-conics-overview',
  'math-complex-rotation'
];

const DIAG_VARS = [
  '--diag-axis',
  '--diag-grid',
  '--diag-curve',
  '--diag-accent',
  '--diag-warn',
  '--diag-ok',
  '--diag-bad',
  '--diag-text',
  '--diag-text-sub',
  '--diag-halo',
  '--diag-pill-bg',
  '--diag-pill-border'
];

// ---------------------------------------------------------------------------
// 1. 全図解の viewBox 余白・ハロー/ピル使用・禁止文字・低不透明度塗りつぶし検証
// ---------------------------------------------------------------------------
test('全14数学図解が十分な viewBox 余白・ハロー/ピル・低不透明度塗りつぶし・ロール変数を持つこと', () => {
  const RD = loadDiagrams();
  const ids = RD.listDiagramIds();
  for (const id of REQUIRED_MATH_IDS) {
    assert(RD.hasDiagram(id), `必須図解 ${id} が存在すること`);
  }
  assert.strictEqual(ids.length, REQUIRED_MATH_IDS.length, '既存14図解がすべて登録されていること');

  const FORBIDDEN_RE = /[\u20d0-\u20ff\u22c5\u2600-\u26ff\u2700-\u27bf\ufe0f✓✕★☆]|[\u{1F300}-\u{1FAFF}]/u;

  for (const id of ids) {
    const meta = RD.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption, `${id}: title と caption を持つ`);
    const svg = meta.svg;
    assert(svg.startsWith('<svg ') && svg.includes('</svg>'), `${id}: 有効な SVG であること`);

    const vb = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    assert(vb, `${id}: viewBox が正しい形式であること`);
    const W = Number(vb[1]);
    const H = Number(vb[2]);
    assert(W >= 440 && H >= 245, `${id}: 十分な余白を持つ viewBox (${W}x${H})`);

    assert(
      svg.includes('class="svg-halo') || svg.includes('class="svg-label-pill"'),
      `${id}: 背景ハロー (.svg-halo) または背景ピル (.svg-label-pill) を使用していること`
    );
    assert(svg.includes('var(--diag-'), `${id}: --diag-* ロール変数を使用していること`);
    assert.strictEqual(svg.match(FORBIDDEN_RE), null, `${id}: 禁止文字・絵文字を含まないこと`);

    // 塗りつぶし不透明度が文字を潰さない低不透明度であること
    for (const m of svg.matchAll(/fill-opacity="([^"]+)"/g)) {
      const fo = Number(m[1]);
      assert(fo >= 0.05 && fo <= 0.25, `${id}: fill-opacity=${fo} は低不透明度範囲内であること`);
    }
  }
});

// ---------------------------------------------------------------------------
// 2. 全図解の <text> 境界収まり・テキスト非重複・ピル/カード収まり検証
// ---------------------------------------------------------------------------
test('全14図解の <text> が viewBox 内に収まり、相互重複・ピル/カード溢れがないこと', () => {
  const RD = loadDiagrams();

  for (const id of RD.listDiagramIds()) {
    const svg = RD.getDiagramSvg(id);
    const vb = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    const W = Number(vb[1]);
    const H = Number(vb[2]);

    const texts = [...svg.matchAll(/<text\b([^>]*)>([\s\S]*?)<\/text>/g)].map(m => {
      const attrs = m[1];
      const raw = decodeXml(m[2]);
      const x = Number((attrs.match(/\bx="([^"]+)"/) || [])[1]);
      const y = Number((attrs.match(/\by="([^"]+)"/) || [])[1]);
      const fsPx = Number((attrs.match(/font-size="([^"]+)"/) || [])[1] || 11);
      const anchor = (attrs.match(/text-anchor="([^"]+)"/) || [])[1] || 'start';
      assert(!Number.isNaN(x) && !Number.isNaN(y), `${id}: <text> x/y が数値であること (${raw})`);

      const tw = estWidth(raw, fsPx);
      let x1 = x;
      let x2 = x + tw;
      if (anchor === 'middle') {
        x1 = x - tw / 2;
        x2 = x + tw / 2;
      } else if (anchor === 'end') {
        x1 = x - tw;
        x2 = x;
      }
      const y1 = y - fsPx * 0.85;
      const y2 = y + fsPx * 0.25;

      assert(
        x1 >= 2 && x2 <= W - 2 && y1 >= 2 && y2 <= H - 2,
        `${id}: <text> "${raw}" [${x1.toFixed(1)}..${x2.toFixed(1)}, ${y1.toFixed(1)}..${y2.toFixed(1)}] が viewBox (${W}x${H}) 内に収まること`
      );
      return { raw, x1, x2, y1, y2, cx: (x1 + x2) / 2, cy: y - fsPx * 0.3 };
    });

    // テキスト相互の重複禁止
    for (let i = 0; i < texts.length; i++) {
      for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i];
        const b = texts[j];
        const ox = Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1);
        const oy = Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1);
        assert(
          !(ox > 1.5 && oy > 1.5),
          `${id}: "${a.raw}" と "${b.raw}" が重なっている (ox=${ox.toFixed(1)}, oy=${oy.toFixed(1)})`
        );
      }
    }

    // ピルの幅がテキストを内包すること
    for (const m of svg.matchAll(/<g class="svg-label-pill"><rect\b([^>]*)\/><text\b([^>]*)>([\s\S]*?)<\/text><\/g>/g)) {
      const rAttr = m[1];
      const tAttr = m[2];
      const raw = decodeXml(m[3]);
      const rw = Number((rAttr.match(/\bwidth="([^"]+)"/) || [])[1]);
      const fsPx = Number((tAttr.match(/font-size="([^"]+)"/) || [])[1] || 10.5);
      const tw = estWidth(raw, fsPx);
      assert(rw >= tw + 4, `${id}: ピル "${raw}" の幅 ${rw} が文字幅 ${tw.toFixed(1)} より十分広いこと`);
    }

    // カード枠内のテキストが枠から溢れないこと
    const rects = [...svg.matchAll(/<rect\b([^>]*)\/>/g)].map(m => {
      const a = m[1];
      return {
        cls: (a.match(/class="([^"]+)"/) || [])[1] || '',
        x: Number((a.match(/\bx="([^"]+)"/) || [])[1]),
        y: Number((a.match(/\by="([^"]+)"/) || [])[1]),
        w: Number((a.match(/\bwidth="([^"]+)"/) || [])[1]),
        h: Number((a.match(/\bheight="([^"]+)"/) || [])[1]),
        fo: Number((a.match(/fill-opacity="([^"]+)"/) || [])[1] || 1)
      };
    });
    for (const c of rects.filter(r => !r.cls.includes('svg-label-pill-rect') && r.fo === 1 && r.w >= 100)) {
      for (const t of texts) {
        if (t.cx >= c.x && t.cx <= c.x + c.w && t.cy >= c.y && t.cy <= c.y + c.h) {
          assert(
            t.x1 >= c.x + 2 && t.x2 <= c.x + c.w - 2,
            `${id}: カード内テキスト "${t.raw}" [${t.x1.toFixed(1)}..${t.x2.toFixed(1)}] が枠 [${c.x}..${c.x + c.w}] に収まること`
          );
        }
      }
    }
  }
});

// ---------------------------------------------------------------------------
// 3. style.css の Light / Dark --diag-* 変数定義・コントラスト・ハロー/ピル検証
// ---------------------------------------------------------------------------
test('style.css に SWARM: worker-math-diagrams ブロック・Light/Dark 両変数・高コントラスト・ハロー定義があること', () => {
  const css = fs.readFileSync(path.join(REPO_ROOT, 'style.css'), 'utf8');
  const idx = css.indexOf('/* === SWARM: worker-math-diagrams === */');
  assert(idx > 0, 'style.css に /* === SWARM: worker-math-diagrams === */ ブロックが存在すること');

  const block = css.slice(idx);
  assert(block.includes('.svg-halo'), '.svg-halo クラスが定義されていること');
  assert(block.includes('paint-order: stroke fill'), 'paint-order: stroke fill が定義されていること');
  assert(block.includes('stroke: var(--diag-halo)'), 'stroke: var(--diag-halo) が定義されていること');
  assert(block.includes('stroke-width: 4px'), 'stroke-width: 4px が定義されていること');
  assert(block.includes('stroke-linejoin: round'), 'stroke-linejoin: round が定義されていること');
  assert(block.includes('.svg-label-pill-rect'), '.svg-label-pill-rect が定義されていること');

  const lightMatch = block.match(/:root,\s*\[data-theme="light"\]\s*\{([^}]*)\}/);
  const darkMatch = block.match(/\[data-theme="dark"\]\s*\{([^}]*)\}/);
  assert(lightMatch && darkMatch, 'Light と Dark 両テーマのブロックが存在すること');

  function parseVars(body) {
    const map = {};
    for (const m of body.matchAll(/(--diag-[a-z-]+)\s*:\s*([^;]+);/g)) {
      map[m[1]] = m[2].trim();
    }
    return map;
  }

  const lightVars = parseVars(lightMatch[1]);
  const darkVars = parseVars(darkMatch[1]);

  for (const [themeName, vars] of [['light', lightVars], ['dark', darkVars]]) {
    for (const v of DIAG_VARS) {
      assert(vars[v], `${themeName} テーマに ${v} が定義されていること`);
    }
    const bg = vars['--diag-halo'];
    const textCr = contrastRatio(vars['--diag-text'], bg);
    const subCr = contrastRatio(vars['--diag-text-sub'], bg);
    const curveCr = contrastRatio(vars['--diag-curve'], bg);
    const accCr = contrastRatio(vars['--diag-accent'], bg);
    const okCr = contrastRatio(vars['--diag-ok'], bg);
    const warnCr = contrastRatio(vars['--diag-warn'], bg);
    const badCr = contrastRatio(vars['--diag-bad'], bg);

    assert(textCr >= 10, `${themeName}: --diag-text コントラスト ${textCr.toFixed(2)} >= 10`);
    assert(subCr >= 4.5, `${themeName}: --diag-text-sub コントラスト ${subCr.toFixed(2)} >= 4.5`);
    assert(curveCr >= 3.5, `${themeName}: --diag-curve コントラスト ${curveCr.toFixed(2)} >= 3.5`);
    assert(accCr >= 4.5, `${themeName}: --diag-accent コントラスト ${accCr.toFixed(2)} >= 4.5`);
    assert(okCr >= 4.5, `${themeName}: --diag-ok コントラスト ${okCr.toFixed(2)} >= 4.5`);
    assert(warnCr >= 4.5, `${themeName}: --diag-warn コントラスト ${warnCr.toFixed(2)} >= 4.5`);
    assert(badCr >= 4.5, `${themeName}: --diag-bad コントラスト ${badCr.toFixed(2)} >= 4.5`);
    assert.notStrictEqual(vars['--diag-curve'], vars['--diag-accent'], `${themeName}: 主曲線と副曲線が同色でないこと`);
    assert.notStrictEqual(vars['--diag-text'], vars['--diag-curve'], `${themeName}: テキストと曲線が同色でないこと`);
  }

  // 波括弧の均衡確認
  let depth = 0;
  for (const ch of css) {
    if (ch === '{') depth++;
    else if (ch === '}') depth--;
    assert(depth >= 0, 'style.css の閉じ括弧が過剰でないこと');
  }
  assert.strictEqual(depth, 0, 'style.css の波括弧 {} が均衡していること');
});

// ---------------------------------------------------------------------------
// 4. 拡張レジストリ API (register / helpers) と XSS 安全検証
// ---------------------------------------------------------------------------
test('RefDiagrams.register() と helpers API が他教科図解モジュールから利用可能で XSS 安全であること', () => {
  const RD = loadDiagrams();
  assert(RD.helpers && typeof RD.helpers === 'object', 'helpers が公開されていること');
  for (const key of ['C', 'escapeXml', 'haloText', 'labelPill', 'vecLabel', 'svgMathRow', 'wrapSvg']) {
    assert(RD.helpers[key], `helpers.${key} が公開されていること`);
  }
  assert.strictEqual(typeof RD.register, 'function', 'register() 関数が公開されていること');

  // helpers 単体出力・XSS エスケープ検証
  const h = RD.helpers;
  const ht = h.haloText(100, 50, '<script>x</script>', { fill: h.C.curve });
  assert(ht.includes('class="svg-halo"') && ht.includes('&lt;script&gt;') && !ht.includes('<script>'));

  const lp = h.labelPill(120, 60, 'ラベル<img src=x>', { fill: h.C.ok });
  assert(lp.includes('class="svg-label-pill"') && lp.includes('class="svg-label-pill-rect"') && !lp.includes('<img'));

  const vl = h.vecLabel(80, 40, 'AB', h.C.curve, 12);
  assert(vl.includes('class="svg-halo"') && vl.includes('class="svg-vec-halo-line"'));

  const mr = h.svgMathRow(150, 90, [{ text: 'a', vec: true }, { text: '·' }, { text: 'b', vec: true }], h.C.text, 11, { pill: true });
  assert(mr.includes('class="svg-label-pill-rect"') && !mr.includes('\u20d7') && !mr.includes('\u22c5'));

  // register() による他教科モジュール登録検証
  const registeredCount = RD.register({
    'social-supply-demand': {
      title: '需要曲線と供給曲線',
      caption: '均衡価格の決定メカニズム。',
      render: (helpers) => helpers.wrapSvg(
        'social-supply-demand',
        '需要と供給',
        helpers.haloText(120, 80, '均衡点 E', { fill: helpers.C.ok }) +
        helpers.labelPill(220, 140, '価格 P*', { fill: helpers.C.curve })
      )
    },
    'info-binary-tree': (helpers) => helpers.wrapSvg(
      'info-binary-tree',
      '二分探索木',
      helpers.labelPill(200, 100, 'Root', { fill: helpers.C.accent })
    )
  });

  assert.strictEqual(registeredCount, 2, '2件の図解が登録されること');
  assert(RD.hasDiagram('social-supply-demand'), '登録した social-supply-demand が hasDiagram で true');
  assert(RD.hasDiagram('info-binary-tree'), '関数形式で登録した info-binary-tree が hasDiagram で true');

  const meta = RD.getDiagramMeta('social-supply-demand');
  assert.strictEqual(meta.title, '需要曲線と供給曲線');
  assert(meta.svg.includes('均衡点 E') && meta.svg.includes('価格 P*'));
  assert(RD.listDiagramIds().includes('social-supply-demand'));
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
  console.log(`\n=== Math Diagrams Visual Audit Tests: PASS=${passed}, FAIL=${failed} ===`);
  if (failed > 0) process.exit(1);
})();
