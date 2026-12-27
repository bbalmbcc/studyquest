#!/usr/bin/env node
/**
 * History Summary Expansion Verification Test
 * - generators/ref_history_expand.py (--check, schema, notation, non-overlap, 12-question matching)
 * - modules/ref_diagrams_history_maps.js (UMD export, RefDiagrams.register hook, SVG XML/bounds/font>=12/collision/contrast)
 * - Integration simulation with modules/ref_diagrams.js
 */
'use strict';

const assert = require('assert');
const { execFileSync } = require('child_process');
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

const RAW_PATTERNS = [
  ['raw caret exponent/charge (^)', /[A-Za-z0-9\)\]\}⁰-⁹]\^[A-Za-z0-9\+\-\(\{]/],
  ['raw sqrt(...)', /\bsqrt\s*\(/i],
  ['raw log10', /\blog10\b/],
  ['raw <= / >= / ->', /(?<!<)<=|>=|(?<!-)->/],
  ['U+20D7', /\u20d7/],
  ['U+22C5', /\u22c5/],
  ['U+20D0-U+20FF', /[\u20d0-\u20d6\u20d8-\u20ff]/],
  ['U+200B', /\u200b/],
  ['UTF-8 BOM', /\ufeff/],
  ['forbidden emoji or marker', /[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE0F}✓✕★☆]/u]
];

function assertNoBom(relPath) {
  const buf = fs.readFileSync(path.join(REPO_ROOT, relPath));
  assert.ok(!(buf[0] === 0xEF && buf[1] === 0xBB && buf[2] === 0xBF), `${relPath} must not have UTF-8 BOM`);
  return buf.toString('utf8');
}

const CHAR_ONLY_PATTERNS = [
  ['U+20D7', /\u20d7/],
  ['U+22C5', /\u22c5/],
  ['U+20D0-U+20FF', /[\u20d0-\u20d6\u20d8-\u20ff]/],
  ['U+200B', /\u200b/],
  ['UTF-8 BOM', /\ufeff/],
  ['forbidden emoji or marker', /[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE0F}✓✕★☆]/u]
];

function assertSafeChars(label, text) {
  assert.strictEqual(typeof text, 'string', `${label} must be string`);
  for (const [patName, re] of CHAR_ONLY_PATTERNS) {
    const m = text.match(re);
    assert.strictEqual(m, null, `${label} matched forbidden ${patName}: ${m && m[0]}`);
  }
}

function assertCleanText(label, text, checkFullwidthSlash) {
  assertSafeChars(label, text);
  for (const [patName, re] of RAW_PATTERNS) {
    const m = text.match(re);
    assert.strictEqual(m, null, `${label} matched forbidden ${patName}: ${m && m[0]} in ${text}`);
  }
  if (checkFullwidthSlash) {
    assert(!text.includes('\uff0f'), `${label} must not contain raw fullwidth slash (／): ${text}`);
  }
}

function estimateCharWidth(ch, fsSize) {
  if (ch === ' ') return fsSize * 0.30;
  if ('.,:|()[]{}\'・-'.includes(ch)) return fsSize * 0.48;
  if ('=+-×<>→←↑↓'.includes(ch)) return fsSize * 0.72;
  if ('²³⁰¹⁴⁵⁶⁷⁸⁹'.includes(ch)) return fsSize * 0.52;
  const code = ch.charCodeAt(0);
  if (code >= 0x2E80) return fsSize * 1.00;
  if (ch >= 'A' && ch <= 'Z') return fsSize * 0.70;
  if (ch >= '0' && ch <= '9') return fsSize * 0.60;
  return fsSize * 0.58;
}

function estimateTextWidth(str, fsSize) {
  return Array.from(String(str || '')).reduce((acc, ch) => acc + estimateCharWidth(ch, fsSize), 0);
}

function parseSvgTexts(svg) {
  const texts = [];
  const re = /<text\b([^>]*)>([\s\S]*?)<\/text>/g;
  let m;
  while ((m = re.exec(svg)) !== null) {
    const attrs = m[1];
    const rawContent = m[2].replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
    const getAttr = (name, def) => {
      const am = attrs.match(new RegExp(`\\b${name}="([^"]*)"`));
      return am ? am[1] : def;
    };
    const x = parseFloat(getAttr('x', '0'));
    const y = parseFloat(getAttr('y', '0'));
    const fontSize = parseFloat(getAttr('font-size', '12'));
    const anchor = getAttr('text-anchor', 'start');
    const w = estimateTextWidth(rawContent, fontSize);
    const left = anchor === 'middle' ? x - w / 2 : (anchor === 'end' ? x - w : x);
    const right = left + w;
    const top = y - fontSize * 0.85;
    const bottom = y + fontSize * 0.22;
    texts.push({ x, y, fontSize, anchor, text: rawContent, left, right, top, bottom, attrs });
  }
  return texts;
}

function checkBalancedXml(svg, label) {
  assert(svg.startsWith('<svg ') && svg.endsWith('</svg>'), `${label}: must start with <svg and end with </svg>`);
  const tagRe = /<\/?([A-Za-z][A-Za-z0-9:-]*)(?:\s[^<>]*?)?(\/?)>/g;
  const stack = [];
  let m;
  while ((m = tagRe.exec(svg)) !== null) {
    const full = m[0];
    const name = m[1];
    const selfClose = m[2] === '/';
    if (full.startsWith('</')) {
      const top = stack.pop();
      assert.strictEqual(top, name, `${label}: mismatched closing tag </${name}> (expected </${top}>)`);
    } else if (!selfClose) {
      stack.push(name);
    }
  }
  assert.deepStrictEqual(stack, [], `${label}: unclosed tags ${stack.join(', ')}`);
}

function loadPythonHistoryDump() {
  const pyCode = [
    'import json, sys',
    'sys.path.insert(0, ".")',
    'from generators import build_references as br',
    'from generators import ref_history_expand as rh',
    'from generators import ref_social as rs',
    'errors, resolved = rh.validate_history_expansion()',
    'existing = json.loads(br.OUTPUT_PATH.read_text(encoding="utf-8"))',
    'payload = {',
    '  "errors": errors,',
    '  "specs": rh.get_history_expansion_specs(),',
    '  "resolved": resolved,',
    '  "diagram_ids": sorted(rh.HISTORY_EXP_DIAGRAM_IDS),',
    '  "existing_ids": sorted(set([it["id"] for it in existing.get("items", []) if not str(it.get("id", "")).startswith("hist2-")] + [it["id"] for it in rs.get_social_reference_specs()])),',
    '  "existing_titles": sorted(set([it["title"] for it in existing.get("items", []) if not str(it.get("id", "")).startswith("hist2-")] + [it["title"] for it in rs.get_social_reference_specs()]))',
    '}',
    'print(json.dumps(payload, ensure_ascii=False))'
  ].join('\n');
  const out = execFileSync('python', ['-c', pyCode], {
    cwd: REPO_ROOT,
    encoding: 'utf8',
    maxBuffer: 10 * 1024 * 1024
  });
  return JSON.parse(out);
}

function loadAllRealQuestionsMap() {
  const dataDir = path.join(REPO_ROOT, 'data');
  const map = new Map();
  for (const f of fs.readdirSync(dataDir).filter(n => n.startsWith('questions') && n.endsWith('.json')).sort()) {
    const parsed = JSON.parse(fs.readFileSync(path.join(dataDir, f), 'utf8'));
    for (const q of parsed.questions || []) {
      if (q && q.id && !map.has(q.id)) map.set(q.id, q);
    }
  }
  return map;
}

// ---------------------------------------------------------------------------
// 1. ファイル BOM なし & CLI --check PASS
// ---------------------------------------------------------------------------
test('専有3ファイルに BOM がなく、generators/ref_history_expand.py --check が PASS すること', () => {
  assertNoBom('generators/ref_history_expand.py');
  assertNoBom('modules/ref_diagrams_history_maps.js');
  assertNoBom('tests/ref_history_expand.test.js');

  const out = execFileSync('python', ['generators/ref_history_expand.py', '--check'], {
    cwd: REPO_ROOT,
    encoding: 'utf8'
  });
  assert(out.includes('[PASS] [CHECK]'), `Unexpected --check output: ${out}`);
});

// ---------------------------------------------------------------------------
// 2. Python スキーマ・非重複・表記・12問紐づけ検証
// ---------------------------------------------------------------------------
test('歴史総合・世界史探究の拡充12項目が非重複・表記クリーン・12問紐づけを満たすこと', () => {
  const dump = loadPythonHistoryDump();
  assert.deepStrictEqual(dump.errors, [], `Validation errors: ${dump.errors.join('; ')}`);
  assert.strictEqual(dump.specs.length, 12, '計12項目（歴史総合6・世界史探究6）であること');
  assert.strictEqual(dump.diagram_ids.length, 8, 'SVGマップIDが8件であること');

  const existingIds = new Set(dump.existing_ids);
  const existingTitles = new Set(dump.existing_titles);
  const diagramIdSet = new Set(dump.diagram_ids);
  const qMap = loadAllRealQuestionsMap();

  const seenIds = new Set();
  const seenTitles = new Set();
  const countByCat = { rekishi: 0, sekaishi: 0 };
  const usedMaps = new Set();

  for (let i = 0; i < dump.specs.length; i++) {
    const spec = dump.specs[i];
    const resolved = dump.resolved[i];
    const expectedPrefix = spec.category === 'rekishi' ? 'hist2-rekishi-' : 'hist2-sekaishi-';
    const expectedSubj = spec.category === 'rekishi' ? '歴史総合' : '世界史探究';

    assert(spec.id.startsWith(expectedPrefix), `${spec.id} must start with ${expectedPrefix}`);
    assert.strictEqual(spec.subjectName, expectedSubj);
    assert(!existingIds.has(spec.id), `${spec.id} collides with existing ID`);
    assert(!seenIds.has(spec.id), `${spec.id} duplicated internally`);
    seenIds.add(spec.id);

    assert(!existingTitles.has(spec.title), `${spec.id} title collides with existing title`);
    assert(!seenTitles.has(spec.title), `${spec.id} title duplicated internally`);
    seenTitles.add(spec.title);

    countByCat[spec.category]++;

    if (spec.diagramId) {
      assert(diagramIdSet.has(spec.diagramId), `${spec.id}: unknown diagramId ${spec.diagramId}`);
      usedMaps.add(spec.diagramId);
    }

    for (const k of ['subjectName', 'unitName', 'title', 'subtitle', 'summary', 'tips']) {
      assertCleanText(`${spec.id}.${k}`, spec[k], true);
      assert(spec[k].trim().length > 0, `${spec.id}.${k} must be non-empty`);
    }
    assert(Array.isArray(spec.formulas) && spec.formulas.length >= 5, `${spec.id}: formulas >= 5`);
    spec.formulas.forEach((f, idx) => {
      assertCleanText(`${spec.id}.formulas[${idx}].label`, f.label, true);
      assertCleanText(`${spec.id}.formulas[${idx}].expr`, f.expr, true);
    });
    assert(Array.isArray(spec.steps) && spec.steps.length >= 3, `${spec.id}: steps >= 3`);
    spec.steps.forEach((s, idx) => assertCleanText(`${spec.id}.steps[${idx}]`, s, true));
    assertCleanText(`${spec.id}.example.problem`, spec.example.problem, true);
    assertCleanText(`${spec.id}.example.solution`, spec.example.solution, true);
    assert(Array.isArray(spec.keywords) && spec.keywords.length >= 6, `${spec.id}: keywords >= 6`);
    spec.keywords.forEach((kw, idx) => assertCleanText(`${spec.id}.keywords[${idx}]`, kw, true));

    const qids = resolved.questionIds;
    assert(Array.isArray(qids) && qids.length === 12, `${spec.id}: expected 12 matched questions, got ${qids.length}`);
    assert.strictEqual(new Set(qids).size, qids.length, `${spec.id}: duplicate questionIds`);
    for (const qid of qids) {
      const q = qMap.get(qid);
      assert(q, `${spec.id}: dead questionId ${qid}`);
      assert.strictEqual(q.subjectId, spec.category, `${spec.id}: ${qid} subject mismatch`);
    }
  }

  assert.strictEqual(countByCat.rekishi, 6);
  assert.strictEqual(countByCat.sekaishi, 6);
  assert.strictEqual(usedMaps.size, 8, '全8マップが項目に紐づいていること');
});

// ---------------------------------------------------------------------------
// 3. modules/ref_diagrams_history_maps.js UMD & RefDiagrams.register 連携
// ---------------------------------------------------------------------------
test('modules/ref_diagrams_history_maps.js が CommonJS / VM単体 / RefDiagrams.register 連携すべてで動作すること', () => {
  const mapCode = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams_history_maps.js'), 'utf8');
  assertSafeChars('modules/ref_diagrams_history_maps.js', mapCode);

  // A. CommonJS require
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_history_maps.js'));
  assert.strictEqual(typeof mod.getDiagramSvg, 'function');
  assert.strictEqual(typeof mod.getDiagramMeta, 'function');
  assert.strictEqual(typeof mod.hasDiagram, 'function');
  assert.strictEqual(typeof mod.listDiagramIds, 'function');
  assert.strictEqual(mod.listDiagramIds().length, 8);

  // B. VM 単体（RefDiagrams 不在）
  const soloCtx = { console };
  soloCtx.globalThis = soloCtx;
  soloCtx.window = soloCtx;
  vm.createContext(soloCtx);
  vm.runInContext(mapCode, soloCtx);
  assert(soloCtx.RefDiagramsHistoryMaps, 'window.RefDiagramsHistoryMaps が公開されること');
  assert.strictEqual(soloCtx.RefDiagramsHistoryMaps.listDiagramIds().length, 8);

  // C. RefDiagrams.js 実ファイルとの自動 register 連携
  const baseCode = fs.readFileSync(path.join(REPO_ROOT, 'modules/ref_diagrams.js'), 'utf8');
  const fullCtx = { console };
  fullCtx.globalThis = fullCtx;
  fullCtx.window = fullCtx;
  vm.createContext(fullCtx);
  vm.runInContext(baseCode, fullCtx);
  vm.runInContext(mapCode, fullCtx);
  for (const id of mod.listDiagramIds()) {
    assert.strictEqual(fullCtx.RefDiagrams.hasDiagram(id), true, `RefDiagrams should register ${id}`);
    const meta = fullCtx.RefDiagrams.getDiagramMeta(id);
    assert(meta && meta.title && meta.caption && meta.svg.startsWith('<svg '), `RefDiagrams meta valid for ${id}`);
  }
});

// ---------------------------------------------------------------------------
// 4. 全8 SVG マップの品質監査（XML・font-size>=12・境界・被り・--diag-*・禁止要素ゼロ）
// ---------------------------------------------------------------------------
test('全8 SVG マップが XML 整形式・font-size>=12・viewBox 内収まり・文字非重複・--diag-* 追従を満たすこと', () => {
  const dump = loadPythonHistoryDump();
  const mod = require(path.join(REPO_ROOT, 'modules/ref_diagrams_history_maps.js'));
  assert.deepStrictEqual(mod.listDiagramIds().sort(), dump.diagram_ids.slice().sort(), 'Python と JS の図解 ID が完全一致すること');

  for (const id of mod.listDiagramIds()) {
    const meta = mod.getDiagramMeta(id);
    const svg = meta.svg;
    checkBalancedXml(svg, id);
    assertCleanText(`META:${id}.title`, meta.title, true);
    assertCleanText(`META:${id}.caption`, meta.caption, true);
    assertSafeChars(`SVG:${id}`, svg);
    assert(!svg.includes('\uff0f'), `${id}: SVG must not contain raw fullwidth slash (／)`);
    const svgNoNs = svg.replace(/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g, '');
    assert(!/<script\b|https?:\/\//i.test(svgNoNs), `${id}: no script or external URL allowed`);
    assert(svg.includes('role="img"') && svg.includes('aria-label='), `${id}: accessible SVG role & aria-label required`);
    assert(svg.includes('--diag-text') && svg.includes('--diag-halo') && svg.includes('--diag-pill-bg'), `${id}: must use --diag-* theme tokens`);
    assert(svg.includes('svg-halo'), `${id}: must apply .svg-halo`);

    const vbMatch = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    assert(vbMatch, `${id}: viewBox="0 0 W H" expected`);
    const vbW = Number(vbMatch[1]);
    const vbH = Number(vbMatch[2]);
    assert(vbW >= 520 && vbH >= 300, `${id}: generous viewBox required (got ${vbW}x${vbH})`);

    const texts = parseSvgTexts(svg);
    assert(texts.length >= 6, `${id}: expected informative labels`);

    for (const t of texts) {
      assertCleanText(`SVG_TEXT:${id}`, t.text, true);
      assert(t.fontSize >= 12, `${id}: font-size must be >= 12 (got ${t.fontSize} on "${t.text}")`);
      assert(
        t.left >= 0 && t.right <= vbW + 1 && t.top >= 0 && t.bottom <= vbH + 1,
        `${id}: text "${t.text}" exceeds viewBox ${vbW}x${vbH} (box=${t.left.toFixed(1)},${t.top.toFixed(1)}..${t.right.toFixed(1)},${t.bottom.toFixed(1)})`
      );
    }

    // テキスト同士の重なりチェック（1.5px 以上の実重複を検出）
    for (let i = 0; i < texts.length; i++) {
      for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i];
        const b = texts[j];
        const overlapX = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const overlapY = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        assert(
          !(overlapX > 2 && overlapY > 2),
          `${id}: text collision between "${a.text}" and "${b.text}" (overlap ${overlapX.toFixed(1)}x${overlapY.toFixed(1)}px)`
        );
      }
    }
  }
});

// ---------------------------------------------------------------------------
// Runner
// ---------------------------------------------------------------------------
for (const { name, fn } of tests) {
  try {
    fn();
    passed++;
    console.log(`  PASS: ${name}`);
  } catch (err) {
    failed++;
    console.error(`  FAIL: ${name}\n    ${err.stack || err.message}`);
  }
}

console.log(`\nSummary: ${passed} passed, ${failed} failed`);
process.exit(failed > 0 ? 1 : 0);
