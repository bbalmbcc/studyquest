/**
 * Handwriting Module - 100%オフライン手書き入力・文字認識・数式/イオン正規化モジュール
 * 外部通信・外部CDN・外部WASM・APIキーを一切使用せず、ブラウザとNode.jsの双方で動作する（UMD）。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.Handwriting = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  // === 上付き・下付き文字変換テーブル ===
  const SUPERSCRIPT_MAP = {
    '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
    '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
    '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
    'n': 'ⁿ', 'i': 'ⁱ'
  };
  const SUBSCRIPT_MAP = {
    '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
    '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
    '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
    'n': 'ₙ', 'i': 'ᵢ'
  };

  const REV_SUPERSCRIPT_MAP = Object.create(null);
  Object.keys(SUPERSCRIPT_MAP).forEach((k) => { REV_SUPERSCRIPT_MAP[SUPERSCRIPT_MAP[k]] = k; });
  const REV_SUBSCRIPT_MAP = Object.create(null);
  Object.keys(SUBSCRIPT_MAP).forEach((k) => { REV_SUBSCRIPT_MAP[SUBSCRIPT_MAP[k]] = k; });

  const SUPERSCRIPT_CHAR_RE = /[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ]/;
  const SUPERSCRIPT_RUN_RE = /[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ]+/g;
  const SUBSCRIPT_CHAR_RE = /[₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₙᵢ]/;
  const SUBSCRIPT_RUN_RE = /[₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₙᵢ]/g;

  // === 解答正規化 ===

  /**
   * 記述式解答の表記ゆれを正規化する（日本語・英語・数学・化学イオン対応）
   * - 全角英数記号・全角スペース → 半角
   * - 各種ハイフン/マイナス記号 → `-`（カタカナ長音「ー」は保持）
   * - `×` → `*`、`÷` → `/`、`〜`/`～` → `〜`、`π` → `pi`
   * - `≦`/`≤` → `<=`、`≧`/`≥` → `>=`、`≠` → `!=`、`±` → `+-`、`→`/`⇒`/`⇔` → `->`/`=>`/`<=>`
   * - `√2` / `sqrt(2)` / `√(x+1)` の統一
   * - 上付き・下付きUnicode ⇄ `^` / `^{}` / `_` / `_(...)` / 化学イオン表記の統一
   * @param {string} str
   * @returns {string}
   */
  function normalizeAnswer(str) {
    if (str == null) return '';
    let s = String(str);

    // 1. 全角スペース・全角ASCII（！〜｝）を半角化、波ダッシュを統一
    s = s.replace(/\u3000/g, ' ');
    s = s.replace(/[\uFF01-\uFF5D]/g, (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0));
    s = s.replace(/[〜～\uFF5E]/g, '〜');

    // 2. マイナス・ダッシュ類を半角ハイフンへ統一（カタカナ長音「ー」は除外）
    s = s.replace(/[−‐‑–—―]/g, '-');

    // 3. 演算記号・定数・不等号・矢印表記の統一
    s = s
      .replace(/×/g, '*')
      .replace(/÷/g, '/')
      .replace(/π/g, 'pi')
      .replace(/[≦≤]/g, '<=')
      .replace(/[≧≥]/g, '>=')
      .replace(/≠/g, '!=')
      .replace(/±/g, '+-')
      .replace(/⇔/g, '<=>')
      .replace(/⇒/g, '=>')
      .replace(/→/g, '->');

    // 4. 下付き文字（Unicodeおよび `_` / `_{}` / `_()` 形式）を平文へ展開
    s = s.replace(SUBSCRIPT_RUN_RE, (ch) => REV_SUBSCRIPT_MAP[ch] || ch);
    s = s
      .replace(/_{([A-Za-z0-9+\-=()]+)}/g, '$1')
      .replace(/_\(([A-Za-z0-9+\-=]+)\)/g, '$1')
      .replace(/_([A-Za-z0-9]+)/g, '$1');

    // 5. 連続する上付きUnicode列を `^...` 形式へ展開（例: SO₄²⁻ -> SO4^2-, x² -> x^2, 2ⁿ⁻¹ -> 2^(n-1)）
    s = s.replace(SUPERSCRIPT_RUN_RE, (run) => {
      let mapped = '';
      for (let i = 0; i < run.length; i++) {
        mapped += REV_SUPERSCRIPT_MAP[run[i]] || run[i];
      }
      if (/^[A-Za-z0-9].*[+\-=].*[A-Za-z0-9]$/.test(mapped)) {
        return '^(' + mapped + ')';
      }
      return '^' + mapped;
    });

    // 6. 中括弧付き `^{...}` と単項括弧付き `^(...)` の指数/価数表記を `^...` へ展開（例: Cu^{2+} -> Cu^2+, x^(-3) -> x^-3）
    s = s.replace(/\^\{([^}]+)\}/g, '^$1');
    s = s.replace(/\^\(([+-]?(?:[0-9]+|[ni])|[0-9]*[+-])\)/g, '^$1');

    // 7. 化学イオンの価数表記（`H^+` == `H+`, `Cu^2+` == `Cu2+`, `SO4^2-` == `SO42-`）から
    //    トークン末尾の電荷にかかる `^` を除去（`x^2 - 2` や `2^3`、`10^-3` の指数 `^` は保持）
    s = s.replace(/\^([0-9]*[+-])(?![A-Za-z0-9.(])/g, '$1');

    // 8. 平方根表記（`√2` == `sqrt(2)`、`2√6` == `2sqrt(6)`、`√(x+1)` == `sqrt(x+1)`）を統一
    s = s.replace(/√\s*\(([^)]+)\)/g, 'sqrt($1)');
    s = s.replace(/√\s*([A-Za-z0-9]+)/g, 'sqrt($1)');
    s = s.replace(/√/g, 'sqrt');
    s = s.replace(/\bsqrt\s+([A-Za-z0-9]+)/gi, 'sqrt($1)');
    s = s.replace(/\bsqrt([0-9]+|[A-Za-z])(?![A-Za-z0-9(])/gi, 'sqrt($1)');

    // 9. 空白除去・小文字化
    return s.replace(/\s+/g, '').toLowerCase();
  }

  /**
   * 文字列を上付きUnicodeへ変換する（変換できない文字はそのまま）
   * @param {string} str
   * @returns {string}
   */
  function toSuperscript(str) {
    return String(str || '').split('').map((ch) => SUPERSCRIPT_MAP[ch] || ch).join('');
  }

  /**
   * 文字列を下付きUnicodeへ変換する（変換できない文字はそのまま）
   * @param {string} str
   * @returns {string}
   */
  function toSubscript(str) {
    return String(str || '').split('').map((ch) => SUBSCRIPT_MAP[ch] || ch).join('');
  }

  /**
   * 選択範囲またはカーソル直前の文字を上付き/下付き（または平文へトグル）に変換する
   * @param {HTMLInputElement} input
   * @param {'sup'|'sub'} kind
   */
  function toggleLastScript(input, kind) {
    if (!input) return '';
    const map = kind === 'sup' ? SUPERSCRIPT_MAP : SUBSCRIPT_MAP;
    const rev = kind === 'sup' ? REV_SUPERSCRIPT_MAP : REV_SUBSCRIPT_MAP;
    const val = String(input.value || '');
    const hasSel = typeof input.selectionStart === 'number' && typeof input.selectionEnd === 'number';
    let start = hasSel ? input.selectionStart : val.length;
    let end = hasSel ? input.selectionEnd : val.length;

    if (start === end) {
      if (start === 0) return val;
      start = start - 1;
    }

    const target = val.slice(start, end);
    let converted = '';
    for (let i = 0; i < target.length; i++) {
      const ch = target[i];
      if (rev[ch]) {
        converted += rev[ch];
      } else {
        const plain = REV_SUPERSCRIPT_MAP[ch] || REV_SUBSCRIPT_MAP[ch] || ch;
        converted += map[plain] || ch;
      }
    }

    const nextVal = val.slice(0, start) + converted + val.slice(end);
    input.value = nextVal;
    if (typeof input.setSelectionRange === 'function') {
      const caret = start + converted.length;
      try { input.setSelectionRange(caret, caret); } catch (e) {}
    }
    return nextVal;
  }

  // === ストローク幾何ユーティリティ ===

  function normalizePoint(pt) {
    if (Array.isArray(pt)) return { x: Number(pt[0]) || 0, y: Number(pt[1]) || 0 };
    return { x: Number(pt.x) || 0, y: Number(pt.y) || 0 };
  }

  function cloneStrokes(strokes) {
    return (strokes || []).map((st) => st.map(normalizePoint));
  }

  function strokeLength(pts) {
    let len = 0;
    for (let i = 1; i < pts.length; i++) {
      len += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
    }
    return len;
  }

  function resampleStroke(rawPts, n) {
    const pts = rawPts.map(normalizePoint);
    if (pts.length === 0) return [];
    if (pts.length === 1) {
      return Array.from({ length: n }, () => ({ x: pts[0].x, y: pts[0].y }));
    }
    const totalLen = strokeLength(pts);
    if (totalLen < 1e-4) {
      return Array.from({ length: n }, () => ({ x: pts[0].x, y: pts[0].y }));
    }

    const step = totalLen / (n - 1);
    const out = [{ x: pts[0].x, y: pts[0].y }];
    let acc = 0;
    let i = 1;
    let prev = pts[0];

    while (i < pts.length && out.length < n) {
      const curr = pts[i];
      const d = Math.hypot(curr.x - prev.x, curr.y - prev.y);
      if (acc + d >= step) {
        const t = (step - acc) / (d || 1);
        const nx = prev.x + t * (curr.x - prev.x);
        const ny = prev.y + t * (curr.y - prev.y);
        const np = { x: nx, y: ny };
        out.push(np);
        prev = np;
        acc = 0;
      } else {
        acc += d;
        prev = curr;
        i++;
      }
    }
    while (out.length < n) {
      const last = pts[pts.length - 1];
      out.push({ x: last.x, y: last.y });
    }
    return out;
  }

  function computeBBox(strokes) {
    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    let count = 0;
    for (let s = 0; s < strokes.length; s++) {
      const st = strokes[s];
      for (let i = 0; i < st.length; i++) {
        const p = st[i];
        if (p.x < minX) minX = p.x;
        if (p.y < minY) minY = p.y;
        if (p.x > maxX) maxX = p.x;
        if (p.y > maxY) maxY = p.y;
        count++;
      }
    }
    if (count === 0) {
      return { minX: 0, minY: 0, maxX: 0, maxY: 0, w: 0, h: 0, cx: 0, cy: 0 };
    }
    const w = maxX - minX;
    const h = maxY - minY;
    return {
      minX, minY, maxX, maxY,
      w, h,
      cx: (minX + maxX) / 2,
      cy: (minY + maxY) / 2
    };
  }

  function segmentsIntersect(a1, a2, b1, b2) {
    const ccw = (p1, p2, p3) => (p3.y - p1.y) * (p2.x - p1.x) - (p2.y - p1.y) * (p3.x - p1.x);
    const d1 = ccw(b1, b2, a1);
    const d2 = ccw(b1, b2, a2);
    const d3 = ccw(a1, a2, b1);
    const d4 = ccw(a1, a2, b2);
    if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))) {
      return true;
    }
    // 境界上のわずかな接触も判定
    const onSeg = (p, q, r) => (
      Math.abs(ccw(p, q, r)) < 1e-6 &&
      r.x >= Math.min(p.x, q.x) - 1e-4 && r.x <= Math.max(p.x, q.x) + 1e-4 &&
      r.y >= Math.min(p.y, q.y) - 1e-4 && r.y <= Math.max(p.y, q.y) + 1e-4
    );
    return onSeg(a1, a2, b1) || onSeg(a1, a2, b2) || onSeg(b1, b2, a1) || onSeg(b1, b2, a2);
  }

  function pointToSegmentDist(p, a, b) {
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const lenSq = dx * dx + dy * dy;
    if (lenSq < 1e-8) return Math.hypot(p.x - a.x, p.y - a.y);
    let t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / lenSq;
    if (t < 0) t = 0;
    else if (t > 1) t = 1;
    return Math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy));
  }

  function minStrokeDistance(stA, stB) {
    let best = Infinity;
    for (let i = 0; i < stA.length; i++) {
      const p = stA[i];
      if (stB.length === 1) {
        best = Math.min(best, Math.hypot(p.x - stB[0].x, p.y - stB[0].y));
      } else {
        for (let j = 1; j < stB.length; j++) {
          const d = pointToSegmentDist(p, stB[j - 1], stB[j]);
          if (d < best) best = d;
        }
      }
    }
    for (let i = 0; i < stB.length; i++) {
      const p = stB[i];
      if (stA.length === 1) {
        best = Math.min(best, Math.hypot(p.x - stA[0].x, p.y - stA[0].y));
      } else {
        for (let j = 1; j < stA.length; j++) {
          const d = pointToSegmentDist(p, stA[j - 1], stA[j]);
          if (d < best) best = d;
        }
      }
    }
    return best;
  }

  function strokesIntersectOrTouch(stA, stB, threshold) {
    for (let i = 1; i < stA.length; i++) {
      for (let j = 1; j < stB.length; j++) {
        if (segmentsIntersect(stA[i - 1], stA[i], stB[j - 1], stB[j])) return true;
      }
    }
    return minStrokeDistance(stA, stB) <= threshold;
  }

  function isFlatHorizontalStroke(pts) {
    if (!pts || pts.length < 2) return false;
    const bb = computeBBox([pts]);
    if (bb.w < 4) return false;
    const dyEnd = Math.abs(pts[pts.length - 1].y - pts[0].y);
    const direct = Math.hypot(pts[pts.length - 1].x - pts[0].x, pts[pts.length - 1].y - pts[0].y);
    const len = strokeLength(pts);
    return bb.w >= 2.2 * Math.max(bb.h, 1) && dyEnd <= 0.32 * bb.w && (len === 0 || direct / len >= 0.8);
  }

  function isRadicalStroke(pts) {
    if (!pts || pts.length < 4) return false;
    const bb = computeBBox([pts]);
    if (bb.w < 12 || bb.h < 12) return false;
    const st = resampleStroke(pts, 16);
    const norm = st.map((p) => ({
      x: (p.x - bb.minX) / bb.w,
      y: (p.y - bb.minY) / bb.h
    }));
    // 左中腹から底へ下り、右上頂点を経て右端の上部屋根へ抜ける形状を判定
    const startOk = norm[0].x < 0.35 && norm[0].y > 0.25;
    const endOk = norm[norm.length - 1].x > 0.72 && norm[norm.length - 1].y < 0.35;
    if (!startOk || !endOk) return false;
    let maxY = -1;
    let maxYIdx = 0;
    for (let i = 1; i < norm.length - 2; i++) {
      if (norm[i].y > maxY) { maxY = norm[i].y; maxYIdx = i; }
    }
    let peakY = 2;
    let peakX = 0;
    for (let i = maxYIdx + 1; i < norm.length; i++) {
      if (norm[i].y < peakY) { peakY = norm[i].y; peakX = norm[i].x; }
    }
    return maxY > 0.65 && peakY < 0.28 && peakX < 0.82;
  }

  // === 特徴量抽出 (16x16グリッド・ループ・交差・端点・方向チェーン) ===

  function renderToGrid16(normStrokes, preserveAspect) {
    const GRID = 16;
    const grid = new Float32Array(GRID * GRID);
    const bin = new Uint8Array(GRID * GRID);

    // normStrokes は [0..1] へ正規化済みか、ここで描画変換する
    const bb = computeBBox(normStrokes);
    const w = Math.max(bb.w, 1e-4);
    const h = Math.max(bb.h, 1e-4);
    const pad = 1.5;
    const inner = GRID - 2 * pad;

    const mapPt = (p) => {
      if (preserveAspect) {
        const scale = inner / Math.max(w, h);
        const ox = pad + (inner - w * scale) / 2;
        const oy = pad + (inner - h * scale) / 2;
        return {
          x: ox + (p.x - bb.minX) * scale,
          y: oy + (p.y - bb.minY) * scale
        };
      }
      return {
        x: pad + ((p.x - bb.minX) / w) * inner,
        y: pad + ((p.y - bb.minY) / h) * inner
      };
    };

    const drawSeg = (a, b) => {
      const steps = Math.max(8, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) * 3));
      for (let k = 0; k <= steps; k++) {
        const t = k / steps;
        const gx = a.x + t * (b.x - a.x);
        const gy = a.y + t * (b.y - a.y);
        const cx = Math.max(0, Math.min(GRID - 1, Math.round(gx)));
        const cy = Math.max(0, Math.min(GRID - 1, Math.round(gy)));
        bin[cy * GRID + cx] = 1;

        // ガウス風ぼかしで手書きの僅かなズレを吸収
        for (let dy = -1; dy <= 1; dy++) {
          for (let dx = -1; dx <= 1; dx++) {
            const nx = cx + dx;
            const ny = cy + dy;
            if (nx >= 0 && nx < GRID && ny >= 0 && ny < GRID) {
              const distSq = (gx - nx) * (gx - nx) + (gy - ny) * (gy - ny);
              const val = Math.exp(-distSq / 1.35);
              if (val > grid[ny * GRID + nx]) grid[ny * GRID + nx] = val;
            }
          }
        }
      }
    };

    for (let s = 0; s < normStrokes.length; s++) {
      const st = normStrokes[s].map(mapPt);
      if (st.length === 1) {
        drawSeg(st[0], st[0]);
      } else {
        for (let i = 1; i < st.length; i++) {
          drawSeg(st[i - 1], st[i]);
        }
      }
    }

    // L2正規化
    let norm = 0;
    for (let i = 0; i < grid.length; i++) norm += grid[i] * grid[i];
    norm = Math.sqrt(norm) || 1;
    for (let i = 0; i < grid.length; i++) grid[i] /= norm;

    return { grid, bin };
  }

  function countLoopsFromGrid(bin) {
    // 18x18 パディング格子上で外周から4近傍フラッドフィルし、内部の閉じた穴を数える
    const N = 16;
    const W = 18;
    const visited = new Uint8Array(W * W);
    const isWall = (gx, gy) => {
      if (gx < 0 || gx >= W || gy < 0 || gy >= W) return false;
      if (gx === 0 || gx === W - 1 || gy === 0 || gy === W - 1) return false;
      return bin[(gy - 1) * N + (gx - 1)] === 1;
    };

    const flood = (sx, sy) => {
      const queue = [[sx, sy]];
      visited[sy * W + sx] = 1;
      let area = 0;
      while (queue.length > 0) {
        const [x, y] = queue.pop();
        area++;
        const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
        for (let d = 0; d < 4; d++) {
          const nx = x + dirs[d][0];
          const ny = y + dirs[d][1];
          if (nx >= 0 && nx < W && ny >= 0 && ny < W) {
            const idx = ny * W + nx;
            if (!visited[idx] && !isWall(nx, ny)) {
              visited[idx] = 1;
              queue.push([nx, ny]);
            }
          }
        }
      }
      return area;
    };

    flood(0, 0);
    let loops = 0;
    for (let y = 1; y < W - 1; y++) {
      for (let x = 1; x < W - 1; x++) {
        if (!visited[y * W + x] && !isWall(x, y)) {
          const holeArea = flood(x, y);
          if (holeArea >= 2) loops++;
        }
      }
    }
    return loops;
  }

  function countStrokeIntersectionsAndEndpoints(normStrokes) {
    // 正規化座標 [0..1] 上で交差点数と自由端点の個数を算出
    const resampled = normStrokes.map((st) => resampleStroke(st, 24));
    let intersections = 0;

    // 異なるストローク間の交差
    for (let a = 0; a < resampled.length; a++) {
      for (let b = a + 1; b < resampled.length; b++) {
        let hit = false;
        for (let i = 1; i < resampled[a].length && !hit; i++) {
          for (let j = 1; j < resampled[b].length && !hit; j++) {
            if (segmentsIntersect(resampled[a][i - 1], resampled[a][i], resampled[b][j - 1], resampled[b][j])) {
              hit = true;
            }
          }
        }
        if (hit) intersections++;
      }
    }

    // 同一ストローク内の自己交差（例: 8、α風）
    for (let a = 0; a < resampled.length; a++) {
      const st = resampled[a];
      let selfHit = false;
      for (let i = 1; i < st.length - 4 && !selfHit; i++) {
        for (let j = i + 4; j < st.length; j++) {
          if (segmentsIntersect(st[i - 1], st[i], st[j - 1], st[j])) {
            selfHit = true;
            break;
          }
        }
      }
      if (selfHit) intersections++;
    }

    // 端点チェック: 他点（非近傍）に十分近い端点は閉じている/接続しているとみなす
    let endpoints = 0;
    const snapDist = 0.14;
    for (let a = 0; a < resampled.length; a++) {
      const stA = resampled[a];
      const tips = [
        { pt: stA[0], selfRange: [0, 6] },
        { pt: stA[stA.length - 1], selfRange: [stA.length - 7, stA.length - 1] }
      ];
      for (let t = 0; t < tips.length; t++) {
        const { pt, selfRange } = tips[t];
        let connected = false;
        for (let b = 0; b < resampled.length && !connected; b++) {
          const stB = resampled[b];
          for (let j = 0; j < stB.length; j++) {
            if (a === b && j >= selfRange[0] && j <= selfRange[1]) continue;
            if (Math.hypot(pt.x - stB[j].x, pt.y - stB[j].y) <= snapDist) {
              connected = true;
              break;
            }
          }
        }
        if (!connected) endpoints++;
      }
    }

    return { intersections, endpoints };
  }

  /**
   * 1文字分のストローク群から幾何・位相・16x16グリッド特徴量を抽出する
   * @param {Array<Array<{x:number,y:number}>>} strokes
   * @param {number} [refSize]
   */
  function extractFeatures(strokes, refSize) {
    const raw = cloneStrokes(strokes).filter((st) => st.length > 0);
    const bb = computeBBox(raw);
    const scale = Math.max(bb.w, bb.h, 1);

    // [0..1] 空間（縦横比保持、ただし幅または高さが極小でも中央配置）へ変換
    const norm = raw.map((st) => st.map((p) => ({
      x: bb.w < 1e-4 ? 0.5 : (p.x - bb.minX) / scale + (1 - bb.w / scale) / 2,
      y: bb.h < 1e-4 ? 0.5 : (p.y - bb.minY) / scale + (1 - bb.h / scale) / 2
    })));

    // ストレッチ正規化 [0..1]x[0..1]（点座標比較・開始終点位置用）
    const stretched = raw.map((st) => st.map((p) => ({
      x: bb.w < 1e-4 ? 0.5 : (p.x - bb.minX) / bb.w,
      y: bb.h < 1e-4 ? 0.5 : (p.y - bb.minY) / bb.h
    })));

    const uniform16 = renderToGrid16(norm, true);
    const stretched16 = renderToGrid16(stretched, false);
    const loops = countLoopsFromGrid(uniform16.bin);
    const topo = countStrokeIntersectionsAndEndpoints(norm);

    // 8方向ヒストグラム & 方向チェーン
    const dirHist = new Float32Array(8);
    const dirChain = [];
    let totalLen = 0;
    const resampledStretched = stretched.map((st) => resampleStroke(st, 16));
    const resampledUniform = norm.map((st) => resampleStroke(st, 16));

    for (let s = 0; s < resampledUniform.length; s++) {
      const st = resampledUniform[s];
      for (let i = 1; i < st.length; i++) {
        const dx = st[i].x - st[i - 1].x;
        const dy = st[i].y - st[i - 1].y;
        const d = Math.hypot(dx, dy);
        if (d < 1e-4) continue;
        totalLen += d;
        let bin = Math.round(Math.atan2(dy, dx) / (Math.PI / 4));
        if (bin < 0) bin += 8;
        bin = bin % 8;
        dirHist[bin] += d;
        if (dirChain.length === 0 || dirChain[dirChain.length - 1] !== bin) {
          dirChain.push(bin);
        }
      }
    }
    let dirNorm = 0;
    for (let i = 0; i < 8; i++) dirNorm += dirHist[i] * dirHist[i];
    dirNorm = Math.sqrt(dirNorm) || 1;
    for (let i = 0; i < 8; i++) dirHist[i] /= dirNorm;

    // 4象限のインク密度（6/9, b/d/p/q の判別用）
    let topInk = 0;
    let botInk = 0;
    let leftInk = 0;
    let rightInk = 0;
    for (let y = 0; y < 16; y++) {
      for (let x = 0; x < 16; x++) {
        const v = uniform16.bin[y * 16 + x];
        if (!v) continue;
        if (y < 8) topInk++; else botInk++;
        if (x < 8) leftInk++; else rightInk++;
      }
    }
    const allInk = Math.max(topInk + botInk, 1);

    const firstSt = stretched[0] || [{ x: 0.5, y: 0.5 }];
    const lastSt = stretched[stretched.length - 1] || firstSt;
    const rawTotalLen = raw.reduce((acc, st) => acc + strokeLength(st), 0);
    const endStartDist = raw.length === 1
      ? Math.hypot(firstSt[0].x - firstSt[firstSt.length - 1].x, firstSt[0].y - firstSt[firstSt.length - 1].y)
      : 1;

    return {
      bbox: bb,
      strokeCount: raw.length,
      aspectRatio: bb.w / Math.max(bb.h, 1),
      rawTotalLen,
      endStartDist,
      isTinyDot: raw.length === 1 && ((refSize ? Math.max(bb.w, bb.h) <= 0.24 * refSize : Math.max(bb.w, bb.h) <= 10) && rawTotalLen <= (refSize ? 0.42 * refSize : 18)),
      isFlatBar: raw.length === 1 && isFlatHorizontalStroke(raw[0]),
      gridUniform: uniform16.grid,
      gridStretched: stretched16.grid,
      loops,
      intersections: topo.intersections,
      endpoints: topo.endpoints,
      dirHist,
      dirChain,
      resampledUniform,
      resampledStretched,
      startPt: firstSt[0],
      endPt: lastSt[lastSt.length - 1],
      topRatio: topInk / allInk,
      leftRatio: leftInk / allInk
    };
  }

  // === テンプレート定義（数字・英大文字・英小文字・数式/化学記号・かな） ===

  function parseTemplateSpec(spec) {
    return spec.split(';').map((seg) =>
      seg.trim().split(/\s+/).filter(Boolean).map((pair) => {
        const [x, y] = pair.split(',').map(Number);
        return { x, y };
      })
    ).filter((st) => st.length > 0);
  }

  const CORE_TEMPLATE_SPECS = [
    // 数字 0-9
    ['0', '50,5 25,22 20,50 25,78 50,95 75,78 80,50 75,22 50,5'],
    ['0', '50,5 75,22 80,50 75,78 50,95 25,78 20,50 25,22 50,5'],
    ['1', '50,10 50,90'],
    ['1', '32,26 50,10 50,90'],
    ['1', '32,24 50,10 50,90; 28,90 72,90'],
    ['2', '20,28 34,12 58,10 78,24 72,46 20,90 84,90'],
    ['2', '18,24 45,10 76,20 72,45 18,90 85,90'],
    ['3', '22,20 52,10 78,24 68,45 42,48 74,56 80,76 54,92 20,80'],
    ['4', '62,10 15,66 86,66; 65,10 65,92'],
    ['4', '64,92 64,10 16,66 86,66'],
    ['4', '22,12 20,56 84,56; 68,12 68,92'],
    ['5', '76,12 26,12 24,48 58,44 82,62 72,84 44,92 20,80'],
    ['5', '26,12 24,48 60,46 82,66 56,92 22,82; 26,12 78,12'],
    ['6', '72,12 42,14 22,42 20,76 48,92 78,76 74,54 46,48 22,62'],
    ['7', '18,14 82,14 42,92'],
    ['7', '18,28 18,14 82,14 42,92'],
    ['8', '50,48 26,34 26,14 50,8 74,14 74,34 50,48 22,64 22,84 50,92 78,84 78,64 50,48'],
    ['8', '50,10 26,28 50,48 74,68 50,90 26,68 50,48 74,28 50,10'],
    ['9', '76,28 54,10 26,16 20,38 42,52 76,34 58,92'],
    ['9', '76,28 52,10 26,16 22,40 50,52 76,32; 76,22 76,92'],

    // 大文字 A-Z
    ['A', '50,10 16,90; 50,10 84,90; 28,60 72,60'],
    ['A', '16,90 50,10 84,90; 28,60 72,60'],
    ['B', '22,10 22,90; 22,10 68,14 76,30 64,46 22,48 72,52 80,72 68,88 22,90'],
    ['B', '22,10 22,90 68,88 80,72 68,50 22,48 68,44 74,26 64,12 22,10'],
    ['C', '78,24 54,10 24,24 18,50 24,76 54,90 78,76'],
    ['D', '22,10 22,90; 22,10 66,18 82,50 66,82 22,90'],
    ['E', '22,10 22,90; 22,10 78,10; 22,48 68,48; 22,90 80,90'],
    ['E', '78,10 22,10 22,90 80,90; 22,48 68,48'],
    ['F', '22,10 22,90; 22,10 80,10; 22,50 68,50'],
    ['G', '78,22 52,10 22,26 18,54 26,80 56,90 80,76 80,54 54,54'],
    ['H', '22,10 22,90; 78,10 78,90; 22,50 78,50'],
    ['I', '50,10 50,90; 28,10 72,10; 28,90 72,90'],
    ['J', '68,10 68,72 52,90 28,84 22,68'],
    ['K', '22,10 22,90; 78,12 22,50; 22,50 80,90'],
    ['K', '22,10 22,90; 78,12 24,50 80,90'],
    ['L', '24,10 24,90 80,90'],
    ['M', '16,90 20,10 50,58 80,10 84,90'],
    ['M', '16,10 16,90; 16,10 50,58 84,10; 84,10 84,90'],
    ['N', '20,90 20,10 80,90 80,10'],
    ['N', '20,10 20,90; 20,10 80,90; 80,10 80,90'],
    ['O', '50,10 18,26 14,50 18,74 50,90 82,74 86,50 82,26 50,10'],
    ['P', '22,10 22,90; 22,10 68,14 78,32 66,50 22,52'],
    ['Q', '50,10 18,26 14,50 18,74 50,90 82,74 86,50 82,26 50,10; 58,64 88,92'],
    ['R', '22,10 22,90; 22,10 68,14 76,32 64,48 22,50; 46,50 80,90'],
    ['S', '76,22 52,10 24,22 28,42 74,58 76,78 48,90 20,78'],
    ['T', '14,12 86,12; 50,12 50,90'],
    ['U', '20,12 20,70 36,88 64,88 80,70 80,12'],
    ['V', '16,12 50,90 84,12'],
    ['W', '12,12 30,90 50,36 70,90 88,12'],
    ['X', '18,12 82,88; 82,12 18,88'],
    ['Y', '18,12 50,52 82,12; 50,52 50,90'],
    ['Y', '18,12 50,52; 82,12 50,52 50,90'],
    ['Z', '18,14 82,14 18,86 82,86'],

    // 小文字 a-z
    ['a', '72,34 48,26 24,42 22,70 46,84 72,68 74,34 78,86'],
    ['a', '28,32 54,26 72,42 72,84; 72,56 36,54 20,70 36,86 72,76'],
    ['b', '24,10 24,90; 24,52 48,38 74,50 76,74 54,88 24,78'],
    ['b', '24,10 24,86 52,88 76,74 74,50 50,40 24,54'],
    ['c', '76,38 52,26 24,40 22,68 48,84 76,74'],
    ['d', '74,10 74,90; 74,52 50,38 24,50 22,74 46,88 74,78'],
    ['d', '74,52 48,40 24,52 24,76 48,88 74,74; 74,10 74,90'],
    ['e', '24,56 76,54 72,34 48,26 24,42 24,74 50,86 76,76'],
    ['f', '72,18 54,10 42,24 42,90; 22,46 66,46'],
    ['g', '72,38 48,26 24,40 24,62 48,70 72,54; 72,34 72,84 52,96 26,88'],
    ['h', '24,10 24,88; 24,54 48,38 74,48 76,88'],
    ['i', '50,38 50,86; 50,14 50,18'],
    ['j', '58,38 58,82 40,94 22,84; 58,14 58,18'],
    ['k', '24,10 24,88; 72,40 24,64; 36,58 76,88'],
    ['l', '50,10 50,86'],
    ['l', '44,10 44,78 60,88'],
    ['m', '14,86 16,38 38,40 48,84 54,40 76,40 84,86'],
    ['m', '16,36 16,86; 16,48 34,36 48,48 48,86; 48,48 66,36 82,48 82,86'],
    ['n', '24,36 24,86; 24,50 48,36 74,48 76,86'],
    ['n', '24,86 24,40 50,36 74,48 76,86'],
    ['o', '50,30 24,44 22,64 26,80 50,88 74,80 78,64 74,44 50,30'],
    ['p', '26,34 26,96; 26,46 52,34 76,48 74,70 48,80 26,68'],
    ['q', '74,46 50,34 26,48 26,70 50,80 74,66; 74,34 74,96'],
    ['r', '28,36 28,86; 28,52 48,36 72,42'],
    ['s', '70,38 48,30 28,40 34,54 68,64 70,78 46,86 24,78'],
    ['t', '46,12 46,78 64,88; 24,38 72,38'],
    ['t', '48,12 48,88; 24,38 72,38'],
    ['u', '24,34 24,72 44,86 72,72 74,34 76,86'],
    ['u', '24,34 24,72 48,86 74,72; 74,34 74,86'],
    ['v', '22,34 50,86 78,34'],
    ['w', '14,34 32,86 50,48 68,86 86,34'],
    ['x', '22,32 78,86; 78,32 22,86'],
    ['x', '22,36 46,58 22,84; 78,36 54,58 78,84'],
    ['y', '24,34 48,74; 76,34 34,94'],
    ['z', '22,36 78,36 22,84 78,84'],

    // 数式・化学記号
    ['+', '14,50 86,50; 50,14 50,86'],
    ['+', '50,14 50,86; 14,50 86,50'],
    ['-', '10,50 90,50'],
    ['*', '14,50 86,50; 26,20 74,80; 74,20 26,80'],
    ['/', '82,12 18,88'],
    ['=', '14,34 86,34; 14,66 86,66'],
    ['(', '66,10 38,32 32,50 38,68 66,90'],
    [')', '34,10 62,32 68,50 62,68 34,90'],
    ['^', '18,68 50,18 82,68'],
    ['^', '18,68 50,18; 50,18 82,68'],
    ['√', '10,54 26,50 42,88 60,14 96,14'],
    ['√', '12,56 38,88 58,14 96,14'],
    ['√', '12,56 38,88 58,14; 58,14 96,14'],
    ['π', '14,24 86,24; 36,24 30,86; 68,24 68,86']
  ];

  // 日本語かな（かなモード時に使用）
  const KANA_TEMPLATE_SPECS = [
    ['あ', '22,28 76,24; 50,12 46,84; 70,42 52,78 24,82 22,60 54,48 80,62 68,86'],
    ['い', '24,20 26,74 44,58; 68,24 80,64'],
    ['う', '36,14 60,22; 22,44 68,36 74,64 42,88'],
    ['え', '34,14 64,20; 22,40 72,36 20,82 54,54 78,84'],
    ['お', '20,30 68,26; 46,12 46,84 22,74 42,48 80,54 78,82 56,86; 76,18 88,30'],
    ['か', '18,36 52,32 48,78 36,72; 42,14 22,82; 74,26 86,58'],
    ['き', '22,30 74,24; 22,52 78,44; 44,12 62,64; 24,70 46,86 72,82'],
    ['く', '68,14 26,50 70,86'],
    ['け', '24,18 22,82; 48,38 84,34; 68,14 68,74 48,88'],
    ['こ', '26,24 72,26 60,40; 24,72 48,84 78,80'],
    ['さ', '20,34 78,26; 44,12 64,62; 24,72 48,86 74,82'],
    ['し', '36,14 36,74 58,86 80,70'],
    ['す', '18,28 82,24; 56,10 56,60 40,62 36,46 54,42 62,66 44,90'],
    ['せ', '16,42 84,34; 68,16 66,58 52,58; 34,18 34,76 74,82'],
    ['そ', '28,18 68,18 24,52 78,44 46,66 48,84 70,88'],
    ['た', '18,30 58,24; 42,12 24,84; 56,48 82,48; 54,76 82,82'],
    ['ち', '22,28 74,24; 46,12 34,58 68,52 76,72 44,88'],
    ['つ', '18,34 62,24 82,46 66,74 34,86'],
    ['て', '18,24 80,20 42,50 42,76 68,86'],
    ['と', '36,14 48,54; 76,34 30,58 30,80 76,84'],
    ['な', '16,32 54,28; 36,14 22,74; 70,28 82,38; 64,46 64,82 40,84 42,68 76,82'],
    ['に', '24,18 22,82; 48,34 78,32; 46,74 80,78'],
    ['ぬ', '28,22 36,74; 64,18 52,72 22,78 24,52 62,42 80,64 68,82 54,74'],
    ['ね', '34,14 34,86; 16,34 46,32 16,74 72,32 76,82 58,76'],
    ['の', '54,24 44,72 22,76 20,44 52,24 82,44 76,78 52,88'],
    ['は', '24,18 24,82; 48,36 80,32; 66,14 66,80 44,82 44,64 78,78'],
    ['ひ', '20,30 42,24 28,68 48,84 74,64 78,24 84,68'],
    ['ふ', '42,14 58,24; 46,42 56,64 38,78; 22,60 18,78; 76,56 86,76'],
    ['へ', '14,62 40,30 86,74'],
    ['ほ', '22,18 22,82; 48,28 80,26; 48,50 80,48; 66,26 66,80 44,82 44,64 78,78'],
    ['ま', '22,28 76,24; 24,50 74,46; 54,12 54,82 32,84 32,66 74,78'],
    ['み', '22,26 54,24 38,72 22,70 40,56 80,62; 74,42 66,84'],
    ['む', '18,32 58,28; 38,14 38,66 26,64 26,48 44,50 38,84 76,84 78,56; 76,20 88,34'],
    ['め', '26,22 36,74; 64,18 50,74 22,78 24,50 64,40 82,66 56,88'],
    ['も', '48,14 40,74 62,86 80,68; 22,38 66,34; 22,60 64,56'],
    ['や', '18,46 68,26 78,48 56,60; 64,14 70,32; 34,18 52,86'],
    ['ゆ', '24,20 26,76 58,34 82,48 64,74 34,74; 56,14 54,86'],
    ['よ', '48,34 78,32; 48,14 48,80 26,80 28,64 76,78'],
    ['ら', '38,14 62,22; 32,34 28,64 62,54 74,72 44,88'],
    ['り', '30,18 32,64; 66,18 70,60 44,88'],
    ['る', '28,20 68,18 26,56 64,46 80,68 60,86 38,80 48,68 66,76'],
    ['れ', '34,14 34,86; 16,36 46,34 18,74 70,30 68,78 84,82'],
    ['ろ', '28,20 68,18 26,56 66,50 78,72 46,86'],
    ['わ', '34,14 34,86; 16,36 46,34 18,74 72,32 82,58 54,86'],
    ['を', '22,28 74,24; 46,14 34,54 72,82; 78,46 38,66 44,84 78,86'],
    ['ん', '52,14 20,84 52,54 64,82 84,74'],

    // カタカナ ア-ン
    ['ア', '18,20 82,20 58,50; 48,38 44,74 26,88'],
    ['イ', '74,16 20,58; 52,38 52,88'],
    ['ウ', '50,12 50,28; 20,28 20,50; 20,28 80,28 54,86'],
    ['エ', '22,20 78,20; 50,20 50,82; 16,82 84,82'],
    ['オ', '18,34 82,34; 58,12 58,86 40,78; 56,34 20,76'],
    ['カ', '18,34 76,34 68,82 48,74; 48,14 26,84'],
    ['キ', '20,34 78,30; 16,58 84,52; 44,14 58,86'],
    ['ク', '42,14 20,48; 36,28 76,28 32,88'],
    ['ケ', '40,14 20,52; 32,34 82,34; 56,34 38,88'],
    ['コ', '22,22 76,22 76,78; 22,78 76,78'],
    ['サ', '16,38 84,38; 34,16 34,62; 66,14 64,66 38,88'],
    ['シ', '24,20 42,30; 18,46 36,56; 28,84 82,34'],
    ['ス', '22,22 74,22 22,84; 52,54 80,84'],
    ['セ', '16,42 84,30 62,56; 36,16 36,80 78,80'],
    ['ソ', '24,20 38,44; 78,18 32,86'],
    ['タ', '42,14 18,48; 36,26 76,26 32,88; 38,48 60,64'],
    ['チ', '70,14 24,26; 16,50 84,50; 52,22 46,72 28,88'],
    ['ツ', '20,20 30,44; 46,16 54,40; 80,20 36,86'],
    ['テ', '24,20 76,20; 16,46 84,46; 52,46 36,86'],
    ['ト', '40,14 40,86; 40,42 78,62'],
    ['ナ', '16,40 84,40; 52,14 48,66 28,88'],
    ['ニ', '24,28 76,28; 16,74 84,74'],
    ['ヌ', '22,22 74,22 24,86; 38,46 74,78'],
    ['ネ', '46,12 58,24; 20,34 74,34 20,70; 50,52 50,88; 52,54 80,74'],
    ['ノ', '72,16 24,84'],
    ['ハ', '36,24 18,80; 62,24 82,80'],
    ['ヒ', '26,46 76,34; 26,18 26,80 78,80'],
    ['フ', '20,22 78,22 30,86'],
    ['ヘ', '14,62 40,30 86,74'],
    ['ホ', '18,34 82,34; 50,14 50,86; 30,52 18,78; 70,52 84,78'],
    ['マ', '18,24 80,24 52,64; 38,54 66,84'],
    ['ミ', '28,20 74,32; 24,48 72,60; 20,76 76,88'],
    ['ム', '52,14 20,78 78,74; 66,54 84,84'],
    ['メ', '74,16 22,84; 32,34 74,70'],
    ['モ', '22,26 76,26; 16,52 82,52; 46,26 46,80 78,80'],
    ['ヤ', '16,44 82,30 60,58; 40,14 56,88'],
    ['ユ', '24,26 70,26 66,76; 16,76 84,76'],
    ['ヨ', '24,22 74,22 74,78; 24,50 74,50; 22,78 74,78'],
    ['ラ', '26,20 74,20; 18,44 78,44 38,86'],
    ['リ', '28,18 28,62; 70,16 68,62 40,88'],
    ['ル', '32,20 26,74 16,86; 60,16 60,84 86,58'],
    ['レ', '28,18 28,84 82,52'],
    ['ロ', '22,22 22,80; 22,22 78,22 78,80; 22,80 78,80'],
    ['ワ', '24,20 24,50; 24,20 76,20 34,86'],
    ['ヲ', '22,22 76,22 34,86; 20,48 70,48'],
    ['ン', '22,22 46,38; 24,82 84,32']
  ];

  function buildTemplatePool(specs) {
    return specs.map(([char, spec]) => {
      const strokes = parseTemplateSpec(spec);
      const feat = extractFeatures(strokes);
      return { char, strokes, feat };
    });
  }

  let CORE_TEMPLATES = null;
  let KANA_TEMPLATES = null;

  function getCoreTemplates() {
    if (!CORE_TEMPLATES) CORE_TEMPLATES = buildTemplatePool(CORE_TEMPLATE_SPECS);
    return CORE_TEMPLATES;
  }

  function getKanaTemplates() {
    if (!KANA_TEMPLATES) KANA_TEMPLATES = buildTemplatePool(KANA_TEMPLATE_SPECS);
    return KANA_TEMPLATES;
  }

  // === 文字認識マッチング ===

  function cosineSim(a, b) {
    let dot = 0;
    for (let i = 0; i < a.length; i++) dot += a[i] * b[i];
    return dot;
  }

  function polylineDistance(ptsA, ptsB, allowCyclic) {
    // 順方向・逆方向の最小平均点間距離を算出（閉曲線の場合は開始点ズレも吸収）
    const n = ptsA.length;
    const offsets = allowCyclic ? [0, 4, 8, 12] : [0];
    let best = Infinity;
    for (let o = 0; o < offsets.length; o++) {
      const off = offsets[o];
      let fwd = 0;
      let rev = 0;
      for (let i = 0; i < n; i++) {
        const bFwd = ptsB[(i + off) % n];
        const bRev = ptsB[(n - 1 - i + off) % n];
        fwd += Math.hypot(ptsA[i].x - bFwd.x, ptsA[i].y - bFwd.y);
        rev += Math.hypot(ptsA[i].x - bRev.x, ptsA[i].y - bRev.y);
      }
      best = Math.min(best, fwd / n, rev / n);
    }
    return best;
  }

  function bestStrokeMatchScore(strokesA, strokesB, allowCyclic) {
    const k = strokesA.length;
    if (k !== strokesB.length || k > 4 || k === 0) return 0;

    if (k === 1) {
      const d = polylineDistance(strokesA[0], strokesB[0], allowCyclic);
      return Math.max(0, 1 - d / 0.55);
    }

    // ストローク順序不変の順列ベストマッチング（最大4ストローク=24通り）
    const used = new Array(k).fill(false);
    let bestAvgDist = Infinity;

    function permute(idx, accDist) {
      if (accDist / k >= bestAvgDist) return;
      if (idx === k) {
        bestAvgDist = accDist / k;
        return;
      }
      for (let j = 0; j < k; j++) {
        if (used[j]) continue;
        used[j] = true;
        permute(idx + 1, accDist + polylineDistance(strokesA[idx], strokesB[j]));
        used[j] = false;
      }
    }
    permute(0, 0);
    return Math.max(0, 1 - bestAvgDist / 0.55);
  }

  function scoreTemplate(feat, tpl) {
    const tf = tpl.feat;

    // 16x16グリッド類似度（縦横比保持 + ストレッチの混合）
    const simU = cosineSim(feat.gridUniform, tf.gridUniform);
    const simS = cosineSim(feat.gridStretched, tf.gridStretched);
    const gridScore = 0.62 * simU + 0.38 * simS;

    // ストローク形状・方向ヒストグラム類似度
    const dirSim = cosineSim(feat.dirHist, tf.dirHist);
    const isClosedCandidate = feat.strokeCount === 1 && tf.strokeCount === 1 &&
      feat.endStartDist < 0.30 && tf.endStartDist < 0.30;
    const polySim = feat.strokeCount === tf.strokeCount
      ? bestStrokeMatchScore(feat.resampledUniform, tf.resampledUniform, isClosedCandidate)
      : 0;
    const strokeShapeScore = feat.strokeCount === tf.strokeCount
      ? 0.55 * polySim + 0.45 * dirSim
      : 0.72 * dirSim;

    // 幾何・位相整合性
    const aspectA = Math.log(Math.max(feat.aspectRatio, 0.08));
    const aspectB = Math.log(Math.max(tf.aspectRatio, 0.08));
    const aspectDiff = Math.abs(aspectA - aspectB);

    const effLoopsIn = (feat.loops === 0 && feat.strokeCount === 1 && feat.endStartDist < 0.25) ? 1 : feat.loops;
    const loopDiff = Math.abs(effLoopsIn - tf.loops);
    const interDiff = Math.abs(feat.intersections - tf.intersections);
    const strokeDiff = Math.abs(feat.strokeCount - tf.strokeCount);
    const epDiff = Math.abs(feat.endpoints - tf.endpoints);
    const topDiff = Math.abs(feat.topRatio - tf.topRatio);
    const leftDiff = Math.abs(feat.leftRatio - tf.leftRatio);
    const gapDiff = (feat.strokeCount === 1 && tf.strokeCount === 1)
      ? Math.abs(feat.endStartDist - tf.endStartDist)
      : 0;

    let score = 0.50 * gridScore + 0.35 * strokeShapeScore + 0.15 * Math.max(0, 1 - aspectDiff / 1.4);

    score -= 0.18 * loopDiff;
    score -= 0.11 * interDiff;
    score -= 0.07 * strokeDiff;
    score -= 0.03 * epDiff;
    score -= 0.12 * topDiff;
    score -= 0.10 * leftDiff;
    score -= 0.14 * gapDiff;

    // 特徴的ペアの精密補正
    // `2` vs `Z`：2は上部が弧を描き開始点がやや下または左中腹
    if (tpl.char === '2' || tpl.char === 'Z' || tpl.char === 'z') {
      const st0 = feat.resampledStretched[0];
      if (st0 && st0.length >= 6) {
        const minTopY = Math.min(st0[1].y, st0[2].y, st0[3].y);
        const topCurved = (st0[0].y - minTopY) > 0.08;
        if (tpl.char === '2' && topCurved) score += 0.08;
        if ((tpl.char === 'Z' || tpl.char === 'z') && !topCurved && st0[0].y < 0.2) score += 0.06;
      }
    }

    // `^` vs `A` vs `V`：^は上向き山型、Vは下向き谷型
    if (tpl.char === '^' || tpl.char === 'V' || tpl.char === 'v') {
      if (feat.loops === 0 && feat.strokeCount <= 2) {
        if (tpl.char === '^' && feat.topRatio < 0.48 && feat.startPt.y > 0.5 && feat.endPt.y > 0.5) {
          score += 0.14;
        }
        if ((tpl.char === 'V' || tpl.char === 'v') && feat.startPt.y < 0.35 && feat.endPt.y < 0.35) {
          score += 0.12;
        }
      }
    }

    // `√` の特徴: 左中腹から谷へ下り、上端を通って右上に抜ける屋根
    if (tpl.char === '√') {
      if (feat.startPt.x < 0.3 && feat.startPt.y > 0.3 && feat.endPt.x > 0.72 && feat.endPt.y < 0.35 && feat.loops === 0) {
        score += 0.18;
      }
    }

    // `+` vs `x`/`X`: 直交2線と斜交2線の分離
    if (feat.strokeCount === 2 && feat.intersections >= 1 && feat.resampledUniform.length === 2) {
      const a0 = feat.resampledUniform[0];
      const a1 = feat.resampledUniform[1];
      const ang0 = Math.abs(Math.atan2(a0[a0.length - 1].y - a0[0].y, a0[a0.length - 1].x - a0[0].x));
      const ang1 = Math.abs(Math.atan2(a1[a1.length - 1].y - a1[0].y, a1[a1.length - 1].x - a1[0].x));
      const isOrtho = (ang) => ang < 0.42 || ang > Math.PI - 0.42 || Math.abs(ang - Math.PI / 2) < 0.42;
      if (isOrtho(ang0) && isOrtho(ang1)) {
        if (tpl.char === '+' || tpl.char === 't') score += 0.12;
        if (tpl.char === 'x' || tpl.char === 'X') score -= 0.15;
      } else {
        if (tpl.char === 'x' || tpl.char === 'X') score += 0.10;
        if (tpl.char === '+') score -= 0.14;
      }
    }

    return score;
  }

  /**
   * 1文字分のストローク群をオフライン認識し、スコア順候補リストを返す
   * @param {Array<Array<{x:number,y:number}>>} strokes
   * @param {object} [options]
   * @returns {{ char: string, score: number, candidates: Array<{char:string,score:number}>, features: object }}
   */
  function recognizeChar(strokes, options) {
    const opts = options || {};
    const feat = extractFeatures(strokes, opts.refSize);

    // 明確なピリオド/小数点
    if (feat.isTinyDot) {
      return {
        char: '.',
        score: 0.99,
        candidates: [{ char: '.', score: 0.99 }, { char: '-', score: 0.2 }],
        features: feat
      };
    }

    // 明確な横棒（`-`）
    if (feat.isFlatBar) {
      return {
        char: '-',
        score: 0.98,
        candidates: [{ char: '-', score: 0.98 }, { char: '1', score: 0.25 }, { char: '=', score: 0.2 }],
        features: feat
      };
    }

    // 明確な `=`（2本の水平線）
    if (feat.strokeCount === 2 && feat.intersections === 0 &&
        isFlatHorizontalStroke(strokes[0]) && isFlatHorizontalStroke(strokes[1])) {
      return {
        char: '=',
        score: 0.98,
        candidates: [{ char: '=', score: 0.98 }, { char: '-', score: 0.35 }],
        features: feat
      };
    }

    let pool = getCoreTemplates();
    if (opts.includeKana || opts.mode === 'ja') {
      pool = pool.concat(getKanaTemplates());
    }

    const bestByChar = Object.create(null);
    for (let i = 0; i < pool.length; i++) {
      const tpl = pool[i];
      const sc = scoreTemplate(feat, tpl);
      if (bestByChar[tpl.char] === undefined || sc > bestByChar[tpl.char]) {
        bestByChar[tpl.char] = sc;
      }
    }

    // かなモード時はかな候補にわずかな優先補正を与える
    if (opts.mode === 'ja') {
      const kanaPool = getKanaTemplates();
      for (let i = 0; i < kanaPool.length; i++) {
        const ch = kanaPool[i].char;
        if (bestByChar[ch] !== undefined) bestByChar[ch] += 0.04;
      }
    }

    // 縦線1本（`|`風）のサイズ・文脈候補保証
    if (feat.strokeCount === 1 && feat.aspectRatio < 0.34 && feat.loops === 0) {
      bestByChar['1'] = Math.max(bestByChar['1'] || 0, 0.72);
      bestByChar['l'] = Math.max(bestByChar['l'] || 0, 0.70);
      bestByChar['I'] = Math.max(bestByChar['I'] || 0, 0.66);
    }

    const candidates = Object.keys(bestByChar)
      .map((char) => ({ char, score: bestByChar[char] }))
      .sort((a, b) => b.score - a.score);

    const top = candidates[0] || { char: '', score: 0 };
    return {
      char: top.char,
      score: top.score,
      candidates: candidates.slice(0, 8),
      features: feat
    };
  }

  // === ストローク空間グルーピング ===

  function shouldMergeStrokes(stListA, stListB, allFlatBarFlags, idxListA, idxListB, strokes, boxes, charScale) {
    const bbA = computeBBox(stListA);
    const bbB = computeBBox(stListB);

    const overlapX = Math.max(0, Math.min(bbA.maxX, bbB.maxX) - Math.max(bbA.minX, bbB.minX));
    const overlapY = Math.max(0, Math.min(bbA.maxY, bbB.maxY) - Math.max(bbA.minY, bbB.minY));
    const minW = Math.max(Math.min(bbA.w, bbB.w), 1);
    const minH = Math.max(Math.min(bbA.h, bbB.h), 1);

    // 分数横棒候補は上下の文字と絶対に結合しない
    for (let i = 0; i < idxListA.length; i++) {
      if (allFlatBarFlags.fractionBarIndices.has(idxListA[i])) return false;
    }
    for (let j = 0; j < idxListB.length; j++) {
      if (allFlatBarFlags.fractionBarIndices.has(idxListB[j])) return false;
    }

    // 根号 `√` の屋根の下に収まっているストロークは根号と結合しない
    const isUnderRadicalRoof = (radList, radBb, innerBb) => {
      if (radList.length !== 1 || !isRadicalStroke(radList[0])) return false;
      return innerBb.minX >= radBb.minX + 0.30 * radBb.w &&
        innerBb.minY >= radBb.minY + 0.04 * radBb.h;
    };
    const radProtects = isUnderRadicalRoof(stListA, bbA, bbB) || isUnderRadicalRoof(stListB, bbB, bbA);

    // 1. 実際に交差または極めて近接している場合（+, x, A, H, t, f, 4, π 等）
    const touchThresh = radProtects ? 2.5 : Math.max(4, 0.14 * charScale);
    const enclosedX = (
      (bbA.minX >= bbB.minX - 4 && bbA.maxX <= bbB.maxX + 4) ||
      (bbB.minX >= bbA.minX - 4 && bbB.maxX <= bbA.maxX + 4)
    );
    for (let i = 0; i < stListA.length; i++) {
      for (let j = 0; j < stListB.length; j++) {
        let realCross = false;
        for (let p = 1; p < stListA[i].length && !realCross; p++) {
          for (let q = 1; q < stListB[j].length && !realCross; q++) {
            if (segmentsIntersect(stListA[i][p - 1], stListA[i][p], stListB[j][q - 1], stListB[j][q])) realCross = true;
          }
        }
        if (realCross) {
          if (!radProtects) return true;
        }
        if (minStrokeDistance(stListA[i], stListB[j]) <= touchThresh) {
          if (radProtects) continue;
          const unionW = Math.max(bbA.maxX, bbB.maxX) - Math.min(bbA.minX, bbB.minX);
          if (enclosedX || overlapX >= 0.18 * minW || (overlapX > 0 && unionW <= 1.25 * charScale)) {
            return true;
          }
        }
      }
    }

    if (radProtects) return false;

    // 2. 平行な `=` の2本線判定（分数横棒でない2本の横棒）
    if (stListA.length === 1 && stListB.length === 1 &&
        isFlatHorizontalStroke(stListA[0]) && isFlatHorizontalStroke(stListB[0])) {
      const maxW = Math.max(bbA.w, bbB.w);
      const ratioW = minW / Math.max(maxW, 1);
      const dy = Math.abs(bbA.cy - bbB.cy);
      if (ratioW >= 0.45 && overlapX >= 0.45 * minW && dy > 0.08 * maxW && dy <= 0.95 * maxW) {
        return true;
      }
    }

    // 3. `i` / `j` の点と縦棒の統合
    const checkDotPair = (dotBox, stemBox, dotLen, stemLen) => {
      if (dotLen > 0.4 * charScale || stemBox.h < 0.45 * charScale) return false;
      const gapY = stemBox.minY - dotBox.maxY;
      const dxCenter = Math.abs(dotBox.cx - stemBox.cx);
      return gapY > -0.15 * stemBox.h && gapY < 0.65 * stemBox.h && dxCenter < 0.45 * Math.max(stemBox.h, charScale);
    };
    if (stListA.length === 1 && stListB.length === 1) {
      if (checkDotPair(bbA, bbB, strokeLength(stListA[0]), strokeLength(stListB[0])) ||
          checkDotPair(bbB, bbA, strokeLength(stListB[0]), strokeLength(stListA[0]))) {
        return true;
      }
    }

    // 4. バウンディングボックスが空間的に大きく重なる場合（例: 口, ロ, K, E, F, H, シ, ツ 等）
    if (overlapX >= 0.35 * minW && overlapY >= 0.22 * minH) {
      return true;
    }

    // 5. 横並びではない上下パーツ（例: `T` や `π` の上の棒と下の脚、`エ` の上下横棒、`ニ` 等）
    const gapY = Math.max(0, Math.max(bbA.minY, bbB.minY) - Math.min(bbA.maxY, bbB.maxY));
    const maxH = Math.max(bbA.h, bbB.h, charScale * 0.5);
    if (overlapX >= 0.42 * minW && gapY <= 0.38 * maxH) {
      // ただし一方が非常に幅広で、他方が小さい場合は誤結合を防止
      const maxW = Math.max(bbA.w, bbB.w);
      if (maxW <= 1.85 * Math.max(charScale, minH)) {
        return true;
      }
    }

    return false;
  }

  function detectFractionBarCandidates(strokes, boxes) {
    const fractionBarIndices = new Set();
    for (let i = 0; i < strokes.length; i++) {
      if (!isFlatHorizontalStroke(strokes[i])) continue;
      const bar = boxes[i];
      let hasAbove = false;
      let hasBelow = false;
      const pad = 0.25 * bar.w;
      for (let j = 0; j < strokes.length; j++) {
        if (i === j) continue;
        const other = boxes[j];
        // 横軸範囲が重なるか
        if (other.maxX < bar.minX - pad || other.minX > bar.maxX + pad) continue;
        if (other.cy < bar.minY - 2 && other.maxY <= bar.maxY + 4) hasAbove = true;
        if (other.cy > bar.maxY + 2 && other.minY >= bar.minY - 4) hasBelow = true;
      }
      if (hasAbove && hasBelow) {
        fractionBarIndices.add(i);
      }
    }
    return { fractionBarIndices };
  }

  /**
   * ストローク列を空間的に文字ボックス単位へグルーピングする
   * @param {Array<Array<{x:number,y:number}>>} rawStrokes
   * @returns {{ groups: Array<{strokes:Array,bbox:object,isFractionBar:boolean}>, charScale: number }}
   */
  function groupStrokes(rawStrokes) {
    const strokes = cloneStrokes(rawStrokes).filter((st) => st.length > 0);
    if (strokes.length === 0) return { groups: [], charScale: 40 };

    const boxes = strokes.map((st) => computeBBox([st]));
    const sizes = boxes.map((b) => (b.h > 4 ? b.h : b.w)).filter((s) => s > 4).sort((a, b) => a - b);
    const charScale = sizes.length > 0 ? sizes[Math.floor(sizes.length * 0.5)] : 40;
    const flatFlags = detectFractionBarCandidates(strokes, boxes);

    // Union-Find で空間的近接ストロークを統合
    const parent = strokes.map((_, i) => i);
    const find = (x) => (parent[x] === x ? x : (parent[x] = find(parent[x])));
    const union = (a, b) => {
      const ra = find(a);
      const rb = find(b);
      if (ra !== rb) parent[rb] = ra;
    };

    for (let i = 0; i < strokes.length; i++) {
      for (let j = i + 1; j < strokes.length; j++) {
        if (shouldMergeStrokes([strokes[i]], [strokes[j]], flatFlags, [i], [j], strokes, boxes, charScale)) {
          union(i, j);
        }
      }
    }

    const clusters = new Map();
    for (let i = 0; i < strokes.length; i++) {
      const r = find(i);
      if (!clusters.has(r)) clusters.set(r, []);
      clusters.get(r).push(i);
    }

    const groups = [];
    clusters.forEach((indices) => {
      const grpStrokes = indices.map((idx) => strokes[idx]);
      const bbox = computeBBox(grpStrokes);
      const isFractionBar = indices.length === 1 && flatFlags.fractionBarIndices.has(indices[0]);
      groups.push({ strokes: grpStrokes, bbox, isFractionBar });
    });

    groups.sort((a, b) => a.bbox.minX - b.bbox.minX || a.bbox.cx - b.bbox.cx);
    return { groups, charScale };
  }

  // === 2D空間レイアウトパーサー（分数・平方根・上付き・下付き・文脈補正） ===

  const CHEM_ELEMENT_PREFIXES = new Set([
    'H', 'C', 'N', 'O', 'S', 'P', 'K', 'F', 'I', 'B',
    'Al', 'Cu', 'Fe', 'Na', 'Cl', 'Zn', 'Ca', 'Mg', 'Ag', 'Ba', 'Pb', 'Mn', 'Cr', 'He', 'Li', 'Ne', 'Si', 'Ar', 'Br'
  ]);

  function pickContextChar(token, prevChar, nextToken, role, prevRole) {
    const cands = token.candidates || [];
    if (cands.length === 0) return token.char || '';
    const top = cands[0];
    const second = cands[1];

    // 上付き・下付き位置では数字と `+`/`-` を最優先
    if (role === 'sup' || role === 'sub') {
      const allowed = role === 'sup'
        ? /^[0-9+\-()ni]$/
        : /^[0-9+\-()]$/;
      const filtered = cands.filter((c) => allowed.test(c.char));
      if (filtered.length > 0 && filtered[0].score >= top.score - 0.25) {
        return filtered[0].char;
      }
    }

    // 縦棒系 (1 / l / I) の文脈判別
    if (top.char === '1' || top.char === 'l' || top.char === 'I') {
      const nearTop = cands.filter((c) => (c.char === '1' || c.char === 'l' || c.char === 'I') && c.score >= top.score - 0.14);
      if (nearTop.length > 1) {
        if (prevChar === 'C' || prevChar === 'A') return 'l';
        if (prevChar && /[0-9.+\-*/=(^]/.test(prevChar)) return '1';
        if (nextToken && (nextToken.char === '/' || /[0-9.+\-*/=)]/.test(nextToken.char))) return '1';
      }
    }

    // 0 vs O の判別（H2O, CO2, SO4, NO3, OH- など化学式 vs 数値）
    if ((top.char === '0' || top.char === 'O' || top.char === 'o') && second) {
      const hasZero = cands.find((c) => c.char === '0');
      const hasCapO = cands.find((c) => c.char === 'O');
      if (hasZero && hasCapO && Math.abs(hasZero.score - hasCapO.score) <= 0.18) {
        if (prevRole === 'sub') return 'O';
        if (prevChar && /[HCNSKFB₀₁₂₃₄₅₆₇₈₉]/.test(prevChar)) return 'O';
        if (nextToken && (nextToken.char === 'H' || nextToken.char === '-' || nextToken.char === '⁻')) return 'O';
        if (prevChar && /[0-9.]/.test(prevChar)) return '0';
        if (nextToken && nextToken.char === '.') return '0';
      }
    }

    // 小文字 vs 大文字のサイズ文脈
    if (/^[A-Za-z]$/.test(top.char) && second && second.char.toLowerCase() === top.char.toLowerCase()) {
      if (Math.abs(top.score - second.score) < 0.08) {
        if (prevChar === 'C' && top.char.toLowerCase() === 'u') return 'u';
        if (prevChar === 'F' && top.char.toLowerCase() === 'e') return 'e';
        if (prevChar === 'N' && top.char.toLowerCase() === 'a') return 'a';
        if (prevChar === 'M' && top.char.toLowerCase() === 'g') return 'g';
        if (prevChar === 'Z' && top.char.toLowerCase() === 'n') return 'n';
        if (prevChar && /[0-9+\-*/(]/.test(prevChar) && top.char.toLowerCase() === 'x') return 'x';
      }
    }

    return top.char;
  }

  function isSimpleAtom(str) {
    return /^[A-Za-z0-9⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉]+$/.test(str);
  }

  function formatSuperRuns(chars) {
    if (!chars || chars.length === 0) return { uni: '', ascii: '' };
    const plain = chars.join('');
    let allSup = true;
    let uni = '';
    for (let i = 0; i < plain.length; i++) {
      if (SUPERSCRIPT_MAP[plain[i]]) uni += SUPERSCRIPT_MAP[plain[i]];
      else { allSup = false; break; }
    }
    if (!allSup) uni = plain.length === 1 ? '^' + plain : '^(' + plain + ')';
    const ascii = plain.length === 1 || /^[0-9]+[+-]$/.test(plain) ? '^' + plain : '^{' + plain + '}';
    return { uni, ascii };
  }

  function formatSubRuns(chars) {
    if (!chars || chars.length === 0) return { uni: '', ascii: '' };
    const plain = chars.join('');
    let allSub = true;
    let uni = '';
    for (let i = 0; i < plain.length; i++) {
      if (SUBSCRIPT_MAP[plain[i]]) uni += SUBSCRIPT_MAP[plain[i]];
      else { allSub = false; break; }
    }
    if (!allSub) uni = plain;
    return { uni, ascii: plain };
  }

  function findFullHeightReference(tokens, startIdx) {
    for (let i = startIdx; i < tokens.length; i++) {
      const t = tokens[i];
      if (!t.isTinyDot && !t.isFlatBar && t.bbox.h > 8) {
        return { minY: t.bbox.minY, maxY: t.bbox.maxY, cy: t.bbox.cy, h: t.bbox.h };
      }
    }
    const first = tokens[startIdx];
    return {
      minY: first.bbox.minY,
      maxY: first.bbox.maxY,
      cy: first.bbox.cy,
      h: Math.max(first.bbox.h, 24)
    };
  }

  function parseLinearTokens(tokens) {
    if (!tokens || tokens.length === 0) return { uni: '', ascii: '', annotated: [] };

    const sorted = tokens.slice().sort((a, b) => a.bbox.minX - b.bbox.minX || a.bbox.cx - b.bbox.cx);
    let mainBase = null;
    let uniOut = '';
    let asciiOut = '';
    let pendingSup = [];
    let pendingSub = [];
    let lastVisibleChar = '';
    let lastVisibleRole = 'main';
    const annotated = [];

    const flushScripts = () => {
      if (pendingSub.length > 0) {
        const res = formatSubRuns(pendingSub);
        uniOut += res.uni;
        asciiOut += res.ascii;
        pendingSub = [];
      }
      if (pendingSup.length > 0) {
        const res = formatSuperRuns(pendingSup);
        uniOut += res.uni;
        asciiOut += res.ascii;
        pendingSup = [];
      }
    };

    for (let i = 0; i < sorted.length; i++) {
      const tok = sorted[i];
      const bb = tok.bbox;

      if (!mainBase) {
        mainBase = findFullHeightReference(sorted, i);
      }

      let role = 'main';
      if (i > 0 && mainBase && mainBase.h > 0) {
        const baseH = Math.max(mainBase.h, 12);
        const isSmallHeight = bb.h <= 0.30 * baseH;

        if (isSmallHeight || tok.isFlatBar) {
          // マイナス `-` やドット `.` の判定
          if (bb.cy < mainBase.cy - 0.22 * baseH && !tok.isTinyDot) {
            role = 'sup';
          } else if (bb.cy > mainBase.cy + 0.25 * baseH && !tok.isTinyDot) {
            role = 'sub';
          }
        } else {
          const candChars = (tok.candidates || []).map((c) => c.char);
          const canBeSup = candChars.some((c) => /^[0-9+\-()ni]$/.test(c));
          const canBeSub = candChars.some((c) => /^[0-9+\-()]$/.test(c));

          // 上付き判定: 中心が上にずれており、下端が基準文字の下端まで降りていない
          if (canBeSup &&
              bb.cy < mainBase.cy - 0.19 * baseH &&
              bb.maxY < mainBase.maxY - 0.17 * baseH &&
              bb.minY < mainBase.minY + 0.22 * baseH) {
            role = 'sup';
          } else if (canBeSub &&
              bb.cy > mainBase.cy + 0.19 * baseH &&
              bb.minY > mainBase.minY + 0.22 * baseH) {
            // 下付き判定: 中心が下にずれており、上端も基準文字の上端より十分下がっている
            role = 'sub';
          }
        }
      }

      const resolvedChar = pickContextChar(tok, lastVisibleChar, sorted[i + 1], role, lastVisibleRole);
      annotated.push({ ...tok, char: resolvedChar, role });

      if (role === 'sup') {
        if (pendingSub.length > 0) {
          const res = formatSubRuns(pendingSub);
          uniOut += res.uni;
          asciiOut += res.ascii;
          pendingSub = [];
        }
        pendingSup.push(resolvedChar);
      } else if (role === 'sub') {
        if (pendingSup.length > 0) {
          const res = formatSuperRuns(pendingSup);
          uniOut += res.uni;
          asciiOut += res.ascii;
          pendingSup = [];
        }
        pendingSub.push(resolvedChar);
      } else {
        flushScripts();
        if (resolvedChar === '√') {
          uniOut += '√';
          asciiOut += '√';
        } else {
          uniOut += resolvedChar;
          asciiOut += resolvedChar;
        }
        // 小さい記号（-, .）で基準高さが潰れないよう、通常高さトークンでのみベースライン更新
        if (!tok.isTinyDot && !tok.isFlatBar && bb.h >= 0.48 * mainBase.h) {
          mainBase = {
            minY: bb.minY,
            maxY: bb.maxY,
            cy: bb.cy,
            h: bb.h
          };
        }
      }
      lastVisibleChar = resolvedChar;
      lastVisibleRole = role;
    }

    flushScripts();

    // 根号 `√` のASCII側整形 (`√2` -> `sqrt(2)`, `√(x+1)` -> `sqrt(x+1)`)
    asciiOut = asciiOut.replace(/√([A-Za-z0-9]+)/g, 'sqrt($1)');
    return { uni: uniOut, ascii: asciiOut, annotated };
  }

  /**
   * 認識済みトークン列に対して2D空間レイアウト解析（分数・平方根・上付き・下付き）を実行する
   * @param {Array<object>} tokens
   * @returns {{ text: string, ascii: string, tokens: Array<object> }}
   */
  function parseSpatialLayout(tokens) {
    if (!tokens || tokens.length === 0) return { text: '', ascii: '', tokens: [] };

    // 1. 水平分数棒の探索（最も幅の広い分数棒から再帰的に分割）
    let bestBar = null;
    let bestBarIdx = -1;
    for (let i = 0; i < tokens.length; i++) {
      const t = tokens[i];
      if (!t.isFractionBar) continue;
      const bar = t.bbox;
      const pad = 0.25 * bar.w;
      let aboveCount = 0;
      let belowCount = 0;
      for (let j = 0; j < tokens.length; j++) {
        if (i === j) continue;
        const o = tokens[j].bbox;
        if (o.maxX < bar.minX - pad || o.minX > bar.maxX + pad) continue;
        if (o.cy < bar.minY - 1) aboveCount++;
        if (o.cy > bar.maxY + 1) belowCount++;
      }
      if (aboveCount > 0 && belowCount > 0 && (!bestBar || bar.w > bestBar.bbox.w)) {
        bestBar = t;
        bestBarIdx = i;
      }
    }

    if (bestBar) {
      const bar = bestBar.bbox;
      const pad = 0.25 * bar.w;
      const left = [];
      const above = [];
      const below = [];
      const right = [];

      for (let i = 0; i < tokens.length; i++) {
        if (i === bestBarIdx) continue;
        const t = tokens[i];
        const o = t.bbox;
        const inSpan = o.maxX >= bar.minX - pad && o.minX <= bar.maxX + pad;
        if (inSpan && o.cy < bar.minY - 1) above.push(t);
        else if (inSpan && o.cy > bar.maxY + 1) below.push(t);
        else if (o.cx < bar.minX) left.push(t);
        else right.push(t);
      }

      const lRes = parseSpatialLayout(left);
      const aRes = parseSpatialLayout(above);
      const bRes = parseSpatialLayout(below);
      const rRes = parseSpatialLayout(right);

      const numUni = isSimpleAtom(aRes.text) ? aRes.text : `(${aRes.text})`;
      const denUni = isSimpleAtom(bRes.text) ? bRes.text : `(${bRes.text})`;
      const numAsc = isSimpleAtom(aRes.ascii) ? aRes.ascii : `(${aRes.ascii})`;
      const denAsc = isSimpleAtom(bRes.ascii) ? bRes.ascii : `(${bRes.ascii})`;

      return {
        text: `${lRes.text}${numUni}/${denUni}${rRes.text}`,
        ascii: `${lRes.ascii}${numAsc}/${denAsc}${rRes.ascii}`,
        tokens: [...lRes.tokens, ...aRes.tokens, { ...bestBar, role: 'frac' }, ...bRes.tokens, ...rRes.tokens]
      };
    }

    // 2. 根号 `√` の屋根が文字群の上を覆っている場合のグループ化
    const sorted = tokens.slice().sort((a, b) => a.bbox.minX - b.bbox.minX);
    for (let i = 0; i < sorted.length; i++) {
      const t = sorted[i];
      if (t.char !== '√') continue;
      const rad = t.bbox;
      // 屋根の下に入っているトークン群を検出
      const inside = [];
      const before = [];
      const after = [];
      const roofStartX = rad.minX + 0.35 * rad.w;
      for (let j = 0; j < sorted.length; j++) {
        if (i === j) continue;
        const o = sorted[j];
        const ob = o.bbox;
        if (ob.cx >= roofStartX && ob.maxX <= rad.maxX + 0.25 * rad.h && ob.minY >= rad.minY - 0.15 * rad.h && ob.maxY <= rad.maxY + 0.35 * rad.h) {
          inside.push(o);
        } else if (ob.cx < rad.cx) {
          before.push(o);
        } else {
          after.push(o);
        }
      }
      if (inside.length > 0) {
        const preRes = parseSpatialLayout(before);
        const inRes = parseSpatialLayout(inside);
        const postRes = parseSpatialLayout(after);
        const bodyUni = isSimpleAtom(inRes.text) ? inRes.text : `(${inRes.text})`;
        return {
          text: `${preRes.text}√${bodyUni}${postRes.text}`,
          ascii: `${preRes.ascii}sqrt(${inRes.ascii})${postRes.ascii}`,
          tokens: [...preRes.tokens, { ...t, role: 'sqrt' }, ...inRes.tokens, ...postRes.tokens]
        };
      }
    }

    // 3. 通常行の左右・上付き・下付きパース
    const linear = parseLinearTokens(sorted);
    return {
      text: linear.uni,
      ascii: linear.ascii,
      tokens: linear.annotated
    };
  }

  function buildAlternativeCandidates(primaryText, primaryAscii, layoutTokens) {
    const out = [];
    const seen = new Set();
    const add = (val) => {
      if (val && !seen.has(val)) {
        seen.add(val);
        out.push(val);
      }
    };

    add(primaryText);
    add(primaryAscii);

    // 上付き・下付き平文化バリエーション（例: SO₄²⁻ -> SO42-, Cu²⁺ -> Cu2+）
    if (SUPERSCRIPT_CHAR_RE.test(primaryText) || SUBSCRIPT_CHAR_RE.test(primaryText)) {
      const plain = primaryText
        .replace(SUPERSCRIPT_RUN_RE, (run) => run.split('').map((c) => REV_SUPERSCRIPT_MAP[c] || c).join(''))
        .replace(SUBSCRIPT_RUN_RE, (c) => REV_SUBSCRIPT_MAP[c] || c);
      add(plain);
    }

    // 主要文字ごとの次点候補差し替え（最大4個）
    for (let idx = 0; idx < layoutTokens.length && out.length < 6; idx++) {
      const tok = layoutTokens[idx];
      if (!tok.candidates || tok.candidates.length < 2) continue;
      if (tok.role === 'frac' || tok.role === 'sqrt') continue;

      const altCand = tok.candidates.find((c) => c.char !== tok.char && c.score >= tok.candidates[0].score - 0.16);
      if (!altCand) continue;

      // 該当トークンだけ差し替えて再フォーマット
      const cloned = layoutTokens.map((lt, j) => (j === idx ? { ...lt, char: altCand.char, candidates: [altCand] } : lt));
      const rebuilt = parseSpatialLayout(cloned);
      add(rebuilt.text);
    }

    return out.slice(0, 6);
  }

  /**
   * ストローク配列全体を認識し、数式/化学式/英数/日本語テキストと候補リストを返す
   * @param {Array<Array<{x:number,y:number}>>} strokes
   * @param {object} [options]
   * @returns {{ text: string, ascii: string, candidates: string[], tokens: Array, groups: Array }}
   */
  function recognize(strokes, options) {
    const opts = options || {};
    if (!strokes || strokes.length === 0) {
      return { text: '', ascii: '', candidates: [], tokens: [], groups: [] };
    }

    const { groups, charScale } = groupStrokes(strokes);
    if (groups.length === 0) {
      return { text: '', ascii: '', candidates: [], tokens: [], groups: [] };
    }

    const recognizedTokens = groups.map((grp) => {
      if (grp.isFractionBar) {
        return {
          char: '-',
          score: 0.99,
          candidates: [{ char: '-', score: 0.99 }, { char: '/', score: 0.5 }],
          bbox: grp.bbox,
          isFractionBar: true,
          isFlatBar: true,
          isTinyDot: false
        };
      }
      const res = recognizeChar(grp.strokes, { ...opts, refSize: charScale });
      return {
        char: res.char,
        score: res.score,
        candidates: res.candidates,
        bbox: grp.bbox,
        isFractionBar: false,
        isFlatBar: res.features.isFlatBar,
        isTinyDot: res.features.isTinyDot
      };
    });

    const parsed = parseSpatialLayout(recognizedTokens);
    const candidates = buildAlternativeCandidates(parsed.text, parsed.ascii, parsed.tokens);

    return {
      text: parsed.text,
      ascii: parsed.ascii,
      candidates,
      tokens: parsed.tokens,
      groups
    };
  }

  // === Canvas ストロークモデル（Undo / 消しゴム / 全消去） ===

  /**
   * 手書きキャンバスの状態管理モデルを生成する（DOM非依存でテスト可能）
   * @param {object} [options]
   */
  function createPadModel(options) {
    const opts = options || {};
    let strokes = [];
    const undoStack = [];
    let mode = 'pen'; // 'pen' | 'eraser'
    let scriptMode = opts.scriptMode || 'alnum'; // 'alnum' | 'ja'

    function pushSnapshot(snapshot) {
      undoStack.push(cloneStrokes(snapshot));
      if (undoStack.length > 60) undoStack.shift();
    }

    function pushHistory() {
      pushSnapshot(strokes);
    }

    function addStroke(stroke) {
      const pts = (stroke || []).map(normalizePoint);
      if (pts.length === 0) return false;
      pushHistory();
      strokes.push(pts);
      return true;
    }

    function eraseStroke(index) {
      if (index < 0 || index >= strokes.length) return false;
      pushHistory();
      strokes.splice(index, 1);
      return true;
    }

    function strokeHitsCircle(pts, x, y, radius) {
      if (!pts || pts.length === 0) return false;
      const center = { x, y };
      if (pts.length === 1) {
        return Math.hypot(pts[0].x - x, pts[0].y - y) <= radius;
      }
      for (let i = 1; i < pts.length; i++) {
        if (pointToSegmentDist(center, pts[i - 1], pts[i]) <= radius) return true;
      }
      return false;
    }

    function eraseAt(x, y, radius, recordHistory = true) {
      const r = radius > 0 ? radius : 14;
      const hitIndices = [];
      for (let i = 0; i < strokes.length; i++) {
        if (strokeHitsCircle(strokes[i], x, y, r)) hitIndices.push(i);
      }
      if (hitIndices.length === 0) return 0;
      if (recordHistory) pushHistory();
      for (let i = hitIndices.length - 1; i >= 0; i--) {
        strokes.splice(hitIndices[i], 1);
      }
      return hitIndices.length;
    }

    function undo() {
      if (undoStack.length === 0) return false;
      strokes = undoStack.pop();
      return true;
    }

    function clear() {
      if (strokes.length === 0) return false;
      pushHistory();
      strokes = [];
      return true;
    }

    return {
      addStroke,
      eraseStroke,
      eraseAt,
      undo,
      clear,
      pushHistory,
      pushSnapshot,
      canUndo: () => undoStack.length > 0,
      getStrokes: () => cloneStrokes(strokes),
      getMode: () => mode,
      setMode: (nextMode) => { mode = nextMode === 'eraser' ? 'eraser' : 'pen'; return mode; },
      getScriptMode: () => scriptMode,
      setScriptMode: (next) => { scriptMode = next === 'ja' ? 'ja' : 'alnum'; return scriptMode; },
      recognize: (overrideOpts) => recognize(strokes, {
        mode: scriptMode,
        includeKana: scriptMode === 'ja',
        ...(overrideOpts || {})
      })
    };
  }

  // === ブラウザUIマウント（記述問題用 手書き入力パネル・シンボルパレット） ===

  const PALETTE_SUP = ['⁰', '¹', '²', '³', '⁴', '⁵', '⁶', '⁷', '⁸', '⁹', '⁺', '⁻'];
  const PALETTE_SUB = ['₀', '₁', '₂', '₃', '₄', '₅', '₆', '₇', '₈', '₉'];
  const PALETTE_SYM = ['√', 'π', '×', '÷', '±', '^', '/', '(', ')', '→'];

  let activeSession = null;

  function inferDefaultScriptMode(question) {
    if (!question) return 'alnum';
    const jaSubjects = new Set(['gendai', 'gengo', 'ronri_kokugo', 'bungaku', 'koten', 'rekishi', 'sekaishi', 'koukyou']);
    if (jaSubjects.has(question.subjectId) || question.direction === 'ej') {
      return 'ja';
    }
    return 'alnum';
  }

  function insertTextAtCursor(input, token) {
    if (!input) return;
    const val = String(input.value || '');
    const hasSel = typeof input.selectionStart === 'number' && typeof input.selectionEnd === 'number';
    const start = hasSel ? input.selectionStart : val.length;
    const end = hasSel ? input.selectionEnd : val.length;
    input.value = val.slice(0, start) + token + val.slice(end);
    if (typeof input.focus === 'function') {
      try { input.focus(); } catch (e) {}
    }
    if (typeof input.setSelectionRange === 'function') {
      const caret = start + token.length;
      try { input.setSelectionRange(caret, caret); } catch (e) {}
    }
  }

  function cleanup() {
    if (!activeSession) return;
    if (activeSession.debounceTimer) {
      clearTimeout(activeSession.debounceTimer);
      activeSession.debounceTimer = null;
    }
    if (activeSession.onResize && typeof window !== 'undefined' && typeof window.removeEventListener === 'function') {
      window.removeEventListener('resize', activeSession.onResize);
    }
    activeSession = null;
  }

  function flushRecognition(input) {
    if (!activeSession) return;
    if (activeSession.debounceTimer) {
      clearTimeout(activeSession.debounceTimer);
      activeSession.debounceTimer = null;
      activeSession.runRecognition(true, input);
    }
  }

  /**
   * 記述問題エリアへモード切替・手書きキャンバス・候補チップ・記号パレットをマウントする
   * @param {{ host: HTMLElement, input: HTMLInputElement, question?: object }} cfg
   */
  function mount(cfg) {
    cleanup();
    if (!cfg || !cfg.host || !cfg.input || typeof document === 'undefined' || typeof document.createElement !== 'function') {
      return null;
    }

    const { host, input, question } = cfg;
    const defaultScript = inferDefaultScriptMode(question);
    const pad = createPadModel({ scriptMode: defaultScript });
    let inputMode = activeSession && activeSession.lastInputMode ? activeSession.lastInputMode : 'keyboard';
    // ユーザー直近のモード選択を引き継ぐ
    if (typeof root !== 'undefined' && root.__handwritingInputMode) {
      inputMode = root.__handwritingInputMode;
    }

    let currentStroke = null;
    let isDrawing = false;
    let isErasing = false;
    let eraseSnapshot = null;
    let eraseDirty = false;
    let debounceTimer = null;
    let lastRecognizedText = '';

    host.innerHTML = '';

    const wrapper = document.createElement('div');
    wrapper.className = 'hw-container';

    function hwIconText(name, text) {
      if (typeof window !== 'undefined' && window.Icons && typeof window.Icons.iconText === 'function') {
        return window.Icons.iconText(name, text);
      }
      return text;
    }

    // モード切替タブ（キーボード / 手書き）
    const modeSwitcher = document.createElement('div');
    modeSwitcher.className = 'hw-mode-switcher';
    modeSwitcher.setAttribute('role', 'tablist');
    modeSwitcher.setAttribute('aria-label', '回答入力モード');

    const btnKb = document.createElement('button');
    btnKb.type = 'button';
    btnKb.className = 'hw-mode-btn';
    btnKb.innerHTML = hwIconText('keyboard', 'キーボード');

    const btnHw = document.createElement('button');
    btnHw.type = 'button';
    btnHw.className = 'hw-mode-btn';
    btnHw.innerHTML = hwIconText('pen', '手書き');

    modeSwitcher.appendChild(btnKb);
    modeSwitcher.appendChild(btnHw);
    wrapper.appendChild(modeSwitcher);

    // 手書きパネル本体
    const panel = document.createElement('div');
    panel.className = 'hw-panel';

    // ツールバー
    const toolbar = document.createElement('div');
    toolbar.className = 'hw-toolbar';

    const btnPen = document.createElement('button');
    btnPen.type = 'button';
    btnPen.className = 'hw-tool-btn active';
    btnPen.innerHTML = hwIconText('pen', 'ペン');
    btnPen.title = 'ペンモード';

    const btnEraser = document.createElement('button');
    btnEraser.type = 'button';
    btnEraser.className = 'hw-tool-btn';
    btnEraser.innerHTML = hwIconText('eraser', '消しゴム');
    btnEraser.title = 'なぞった線を消去';

    const btnUndo = document.createElement('button');
    btnUndo.type = 'button';
    btnUndo.className = 'hw-tool-btn';
    btnUndo.innerHTML = hwIconText('undo', '元に戻す');
    btnUndo.disabled = true;

    const btnClear = document.createElement('button');
    btnClear.type = 'button';
    btnClear.className = 'hw-tool-btn';
    btnClear.innerHTML = hwIconText('trash', '全消去');

    const btnScript = document.createElement('button');
    btnScript.type = 'button';
    btnScript.className = 'hw-tool-btn hw-script-btn';

    const btnRecognize = document.createElement('button');
    btnRecognize.type = 'button';
    btnRecognize.className = 'hw-tool-btn hw-recognize-btn';
    btnRecognize.innerHTML = hwIconText('search', '認識実行');

    toolbar.appendChild(btnPen);
    toolbar.appendChild(btnEraser);
    toolbar.appendChild(btnUndo);
    toolbar.appendChild(btnClear);
    toolbar.appendChild(btnScript);
    toolbar.appendChild(btnRecognize);
    panel.appendChild(toolbar);

    // キャンバスラッパー
    const canvasWrap = document.createElement('div');
    canvasWrap.className = 'hw-canvas-wrap';
    const canvas = document.createElement('canvas');
    canvas.className = 'hw-canvas';
    canvas.setAttribute('aria-label', '手書き入力キャンバス');
    const hintOverlay = document.createElement('div');
    hintOverlay.className = 'hw-canvas-placeholder';
    hintOverlay.textContent = 'ここに数式・イオン式・文字を手書きしてください（例: x², H₂O, Cu²⁺, SO₄²⁻, 3/4, √2）';
    canvasWrap.appendChild(canvas);
    canvasWrap.appendChild(hintOverlay);
    panel.appendChild(canvasWrap);

    // 候補チップ領域
    const candRow = document.createElement('div');
    candRow.className = 'hw-candidates';
    candRow.setAttribute('aria-live', 'polite');
    panel.appendChild(candRow);

    // 数式・イオン記号パレット（上付き・下付き・演算記号・ワンタップ変換）
    const palette = document.createElement('div');
    palette.className = 'hw-palette';

    const buildPaletteGroup = (labelText, chars, extraButtons) => {
      const row = document.createElement('div');
      row.className = 'hw-palette-row';
      const lbl = document.createElement('span');
      lbl.className = 'hw-palette-label';
      lbl.textContent = labelText;
      row.appendChild(lbl);
      chars.forEach((ch) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'hw-sym-btn';
        b.textContent = ch;
        b.onclick = () => insertTextAtCursor(input, ch);
        row.appendChild(b);
      });
      if (extraButtons) extraButtons.forEach((eb) => row.appendChild(eb));
      return row;
    };

    const btnToSup = document.createElement('button');
    btnToSup.type = 'button';
    btnToSup.className = 'hw-sym-btn hw-sym-action';
    btnToSup.textContent = '直前を上付きに';
    btnToSup.onclick = () => { toggleLastScript(input, 'sup'); if (typeof input.focus === 'function') input.focus(); };

    const btnToSub = document.createElement('button');
    btnToSub.type = 'button';
    btnToSub.className = 'hw-sym-btn hw-sym-action';
    btnToSub.textContent = '直前を下付きに';
    btnToSub.onclick = () => { toggleLastScript(input, 'sub'); if (typeof input.focus === 'function') input.focus(); };

    palette.appendChild(buildPaletteGroup('上付き:', PALETTE_SUP, [btnToSup]));
    palette.appendChild(buildPaletteGroup('下付き:', PALETTE_SUB, [btnToSub]));
    palette.appendChild(buildPaletteGroup('記号:', PALETTE_SYM));
    panel.appendChild(palette);

    wrapper.appendChild(panel);
    host.appendChild(wrapper);

    // === キャンバス描画 ===
    let cssW = 480;
    let cssH = 190;

    function getThemeStrokeColor() {
      const theme = (typeof document !== 'undefined' && document.documentElement && document.documentElement.getAttribute('data-theme')) || 'dark';
      return theme === 'light' ? '#0B252E' : '#F0F9FF';
    }

    function getGuideColor() {
      const theme = (typeof document !== 'undefined' && document.documentElement && document.documentElement.getAttribute('data-theme')) || 'dark';
      return theme === 'light' ? 'rgba(27, 138, 156, 0.16)' : 'rgba(34, 212, 255, 0.15)';
    }

    function resizeCanvas() {
      if (!canvasWrap.getBoundingClientRect) return;
      const rect = canvasWrap.getBoundingClientRect();
      cssW = Math.max(240, Math.round(rect.width || 480));
      cssH = Math.max(160, Math.round(rect.height || 190));
      const dpr = (typeof window !== 'undefined' && window.devicePixelRatio) ? Math.min(window.devicePixelRatio, 3) : 1;
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      canvas.style.width = cssW + 'px';
      canvas.style.height = cssH + 'px';
      redraw();
    }

    function redraw() {
      const ctx = typeof canvas.getContext === 'function' ? canvas.getContext('2d') : null;
      if (!ctx) return;
      const dpr = (typeof window !== 'undefined' && window.devicePixelRatio) ? Math.min(window.devicePixelRatio, 3) : 1;
      ctx.save();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, cssW, cssH);

      // 補助線（ベースライン・中央線）
      ctx.strokeStyle = getGuideColor();
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 4]);
      [0.33, 0.66].forEach((ratio) => {
        ctx.beginPath();
        ctx.moveTo(0, cssH * ratio);
        ctx.lineTo(cssW, cssH * ratio);
        ctx.stroke();
      });
      ctx.setLineDash([]);

      // 確定ストローク + 描画中ストローク
      const allStrokes = pad.getStrokes();
      if (currentStroke && currentStroke.length > 0) allStrokes.push(currentStroke);

      ctx.strokeStyle = getThemeStrokeColor();
      ctx.fillStyle = getThemeStrokeColor();
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.lineWidth = 3;

      for (let s = 0; s < allStrokes.length; s++) {
        const st = allStrokes[s];
        if (st.length === 0) continue;
        if (st.length === 1) {
          ctx.beginPath();
          ctx.arc(st[0].x, st[0].y, 2, 0, Math.PI * 2);
          ctx.fill();
          continue;
        }
        ctx.beginPath();
        ctx.moveTo(st[0].x, st[0].y);
        for (let i = 1; i < st.length - 1; i++) {
          const midX = (st[i].x + st[i + 1].x) / 2;
          const midY = (st[i].y + st[i + 1].y) / 2;
          ctx.quadraticCurveTo(st[i].x, st[i].y, midX, midY);
        }
        const last = st[st.length - 1];
        ctx.lineTo(last.x, last.y);
        ctx.stroke();
      }

      ctx.restore();
      const hasAny = pad.getStrokes().length > 0 || (currentStroke && currentStroke.length > 0);
      hintOverlay.style.display = hasAny ? 'none' : '';
      btnUndo.disabled = !pad.canUndo();
    }

    function renderCandidates(cands) {
      candRow.innerHTML = '';
      if (!cands || cands.length === 0) return;
      const lbl = document.createElement('span');
      lbl.className = 'hw-cand-label';
      lbl.textContent = '候補:';
      candRow.appendChild(lbl);

      cands.forEach((cand, idx) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'hw-cand-chip' + (idx === 0 ? ' active' : '');
        chip.textContent = cand;
        chip.onclick = () => {
          input.value = cand;
          lastRecognizedText = cand;
          if (typeof candRow.querySelectorAll === 'function') {
            candRow.querySelectorAll('.hw-cand-chip').forEach((c) => c.classList.remove('active'));
          }
          chip.classList.add('active');
        };
        candRow.appendChild(chip);
      });
    }

    function runRecognition(applyToInput, targetInput) {
      const inp = targetInput || input;
      const res = pad.recognize();
      renderCandidates(res.candidates);
      if (applyToInput && res.text) {
        const curVal = String(inp.value || '');
        if (!curVal || curVal === lastRecognizedText) {
          inp.value = res.text;
          lastRecognizedText = res.text;
        } else {
          // 既にユーザーが編集済みでも認識実行ボタン明示時は反映できるよう、引数で制御
          inp.value = res.text;
          lastRecognizedText = res.text;
        }
      }
      return res;
    }

    function scheduleAutoRecognition() {
      if (debounceTimer) clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        debounceTimer = null;
        if (activeSession) activeSession.debounceTimer = null;
        runRecognition(true);
      }, 450);
      if (activeSession) activeSession.debounceTimer = debounceTimer;
    }

    function getCanvasCoords(ev) {
      const rect = canvas.getBoundingClientRect();
      return {
        x: ev.clientX - rect.left,
        y: ev.clientY - rect.top
      };
    }

    canvas.addEventListener('pointerdown', (ev) => {
      if (ev.button && ev.button !== 0) return;
      if (typeof canvas.setPointerCapture === 'function' && ev.pointerId !== undefined) {
        try { canvas.setPointerCapture(ev.pointerId); } catch (e) {}
      }
      const pt = getCanvasCoords(ev);
      if (pad.getMode() === 'eraser') {
        isErasing = true;
        eraseDirty = false;
        eraseSnapshot = pad.getStrokes();
        const removed = pad.eraseAt(pt.x, pt.y, 16, false);
        if (removed > 0) eraseDirty = true;
        redraw();
      } else {
        isDrawing = true;
        currentStroke = [pt];
        redraw();
      }
    });

    canvas.addEventListener('pointermove', (ev) => {
      const pt = getCanvasCoords(ev);
      if (isErasing) {
        const removed = pad.eraseAt(pt.x, pt.y, 16, false);
        if (removed > 0) {
          eraseDirty = true;
          redraw();
        }
        return;
      }
      if (!isDrawing || !currentStroke) return;
      const prev = currentStroke[currentStroke.length - 1];
      if (!prev || Math.hypot(pt.x - prev.x, pt.y - prev.y) >= 1.5) {
        currentStroke.push(pt);
        redraw();
      }
    });

    const finishPointer = (ev) => {
      if (typeof canvas.releasePointerCapture === 'function' && ev && ev.pointerId !== undefined) {
        try { canvas.releasePointerCapture(ev.pointerId); } catch (e) {}
      }
      if (isErasing) {
        isErasing = false;
        if (eraseDirty) {
          if (eraseSnapshot) pad.pushSnapshot(eraseSnapshot);
          if (pad.getStrokes().length === 0) {
            candRow.innerHTML = '';
            if (input.value === lastRecognizedText) {
              input.value = '';
              lastRecognizedText = '';
            }
          } else {
            scheduleAutoRecognition();
          }
        }
        eraseSnapshot = null;
        redraw();
        return;
      }
      if (!isDrawing) return;
      isDrawing = false;
      if (currentStroke && currentStroke.length > 0) {
        pad.addStroke(currentStroke);
        currentStroke = null;
        redraw();
        scheduleAutoRecognition();
      }
    };

    canvas.addEventListener('pointerup', finishPointer);
    canvas.addEventListener('pointercancel', finishPointer);

    // ツールバー操作
    const syncToolButtons = () => {
      const m = pad.getMode();
      btnPen.classList.toggle('active', m === 'pen');
      btnEraser.classList.toggle('active', m === 'eraser');
      canvas.style.cursor = m === 'eraser' ? 'cell' : 'crosshair';
    };

    const syncScriptButton = () => {
      const sm = pad.getScriptMode();
      btnScript.textContent = sm === 'ja' ? 'あ かな+英数' : '123 数式・英数';
      btnScript.title = '認識文字セットを切り替え';
    };

    btnPen.onclick = () => { pad.setMode('pen'); syncToolButtons(); };
    btnEraser.onclick = () => { pad.setMode('eraser'); syncToolButtons(); };
    btnUndo.onclick = () => {
      if (pad.undo()) {
        redraw();
        if (pad.getStrokes().length > 0) scheduleAutoRecognition();
        else {
          candRow.innerHTML = '';
          if (input.value === lastRecognizedText) {
            input.value = '';
            lastRecognizedText = '';
          }
        }
      }
    };
    btnClear.onclick = () => {
      if (debounceTimer) { clearTimeout(debounceTimer); debounceTimer = null; }
      pad.clear();
      currentStroke = null;
      candRow.innerHTML = '';
      if (input.value === lastRecognizedText) input.value = '';
      lastRecognizedText = '';
      redraw();
    };
    btnScript.onclick = () => {
      pad.setScriptMode(pad.getScriptMode() === 'ja' ? 'alnum' : 'ja');
      syncScriptButton();
      if (pad.getStrokes().length > 0) runRecognition(true);
    };
    btnRecognize.onclick = () => {
      if (debounceTimer) { clearTimeout(debounceTimer); debounceTimer = null; }
      const res = runRecognition(true);
      if (!res.text && pad.getStrokes().length === 0 && typeof root !== 'undefined' && root.UI && root.UI.showToast) {
        root.UI.showToast('キャンバスに文字を書いてください', 'info');
      }
    };

    const applyInputMode = (mode) => {
      inputMode = mode;
      if (typeof root !== 'undefined') root.__handwritingInputMode = mode;
      const isHw = mode === 'handwriting';
      btnKb.classList.toggle('active', !isHw);
      btnHw.classList.toggle('active', isHw);
      btnKb.setAttribute('aria-selected', String(!isHw));
      btnHw.setAttribute('aria-selected', String(isHw));
      panel.style.display = isHw ? '' : 'none';
      if (isHw) {
        resizeCanvas();
        if (typeof requestAnimationFrame === 'function') {
          requestAnimationFrame(() => resizeCanvas());
        }
      }
    };

    btnKb.onclick = () => {
      if (debounceTimer) {
        clearTimeout(debounceTimer);
        debounceTimer = null;
        if (activeSession) activeSession.debounceTimer = null;
        runRecognition(true);
      }
      applyInputMode('keyboard');
    };
    btnHw.onclick = () => applyInputMode('handwriting');

    const onResize = () => {
      if (inputMode === 'handwriting') resizeCanvas();
    };
    if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
      window.addEventListener('resize', onResize);
    }

    activeSession = {
      pad,
      input,
      debounceTimer,
      onResize,
      runRecognition,
      lastInputMode: inputMode
    };

    syncToolButtons();
    syncScriptButton();
    applyInputMode(inputMode);

    return activeSession;
  }

  return {
    normalizeAnswer,
    toSuperscript,
    toSubscript,
    toggleLastScript,
    extractFeatures,
    groupStrokes,
    recognizeChar,
    parseSpatialLayout,
    recognize,
    createPadModel,
    mount,
    cleanup,
    flushRecognition
  };
});
