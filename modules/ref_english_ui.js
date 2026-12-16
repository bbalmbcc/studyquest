/**
 * English Reference UI Module - 英語まとめカード・詳細パネルの構造化レンダラー
 * `／` や `・` で連結された英語まとめ項目を、品詞バッジ・vs 比較ブロック・
 * 1項目1行の走査しやすいリストへ変換する（ゼロ絵文字・XSS 安全設計）。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root && typeof root === 'object') {
    root.RefEnglishUI = api;
  }
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this), function () {
  'use strict';

  const POS_REGEX = /【([ぁ-んァ-ヶ一-龯・]{1,12})】/g;
  const OPEN_BRACKETS = new Set(['(', '（', '[', '「', '【']);
  const CLOSE_BRACKETS = new Set([')', '）', ']', '」', '】']);
  const CIRCLED_RE = /[①-⑳]/g;
  const JAPANESE_CHAR_RE = /[ぁ-んァ-ヶ一-龯]/;

  function defaultEscapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function resolveRenderer(renderText) {
    if (typeof renderText === 'function') {
      return function (raw) {
        return String(renderText(raw == null ? '' : String(raw)));
      };
    }
    if (typeof window !== 'undefined' && window.Reference && typeof window.Reference.renderText === 'function') {
      return function (raw) {
        return String(window.Reference.renderText(raw == null ? '' : String(raw)));
      };
    }
    return defaultEscapeHtml;
  }

  // 括弧・引用符のネスト深度を追跡し、深さ0の位置でのみ区切り文字を分割する
  function splitTopLevel(text, separator) {
    const src = String(text == null ? '' : text);
    if (!src) return [];
    const out = [];
    let buf = '';
    let depth = 0;
    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (OPEN_BRACKETS.has(ch)) {
        depth++;
        buf += ch;
      } else if (CLOSE_BRACKETS.has(ch)) {
        if (depth > 0) depth--;
        buf += ch;
      } else if (depth === 0 && src.startsWith(separator, i)) {
        const trimmed = buf.trim();
        if (trimmed) out.push(trimmed);
        buf = '';
        i += separator.length - 1;
      } else {
        buf += ch;
      }
    }
    const tail = buf.trim();
    if (tail) out.push(tail);
    return out;
  }

  // 深さ0の位置で "vs" / "vs." 区切りを検出し比較配列を返す
  function splitTopLevelVs(text) {
    const src = String(text == null ? '' : text);
    if (!src) return [src];
    const parts = [];
    let start = 0;
    let depth = 0;

    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (OPEN_BRACKETS.has(ch)) {
        depth++;
      } else if (CLOSE_BRACKETS.has(ch)) {
        if (depth > 0) depth--;
      } else if (depth === 0) {
        const slice = src.slice(i);
        const match = slice.match(/^(vs\.?)(?=[\s\u3000（\(【「＋])/i);
        if (match) {
          const prev = i > 0 ? src[i - 1] : '';
          const validLeft = i === 0 || /[\s\u3000】）\)」]/.test(prev);
          if (validLeft) {
            const left = src.slice(start, i).trim();
            if (left) parts.push(left);
            i += match[1].length - 1;
            start = i + 1;
          }
        }
      }
    }
    const tail = src.slice(start).trim();
    if (tail) parts.push(tail);
    return parts.length >= 2 ? parts : [src.trim()];
  }

  // 深さ0で "Step1：... → Step2：..." や "手順1：... → 手順2：..." を分割する
  function splitStepArrowChain(text) {
    const src = String(text == null ? '' : text);
    const matches = [];
    let depth = 0;
    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (OPEN_BRACKETS.has(ch)) depth++;
      else if (CLOSE_BRACKETS.has(ch) && depth > 0) depth--;
      else if (depth === 0) {
        const rest = src.slice(i);
        const m = rest.match(/^\s*→\s*(?=(?:Step|手順)\s*\d+[：:])/i);
        if (m) {
          matches.push({ index: i, len: m[0].length });
          i += m[0].length - 1;
        }
      }
    }
    if (matches.length === 0) return [src];
    const out = [];
    let pos = 0;
    for (const m of matches) {
      const seg = src.slice(pos, m.index).trim();
      if (seg) out.push(seg);
      pos = m.index + m.len;
    }
    const tail = src.slice(pos).trim();
    if (tail) out.push(tail);
    return out;
  }

  // 深さ0の丸数字（①②③...）を検出して分割する
  function splitCircledAtTopLevel(text) {
    const src = String(text == null ? '' : text);
    const positions = [];
    let depth = 0;
    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (OPEN_BRACKETS.has(ch)) depth++;
      else if (CLOSE_BRACKETS.has(ch) && depth > 0) depth--;
      else if (depth === 0 && /[①-⑳]/.test(ch)) {
        positions.push(i);
      }
    }
    if (positions.length < 2) return null;

    const prefix = src.slice(0, positions[0]).trim();
    const items = [];
    for (let k = 0; k < positions.length; k++) {
      const start = positions[k];
      const end = k + 1 < positions.length ? positions[k + 1] : src.length;
      const item = src.slice(start, end).trim().replace(/[→\s]+$/, '').trim();
      if (item) items.push(item);
    }
    return { prefix, items };
  }

  function looksLikeEnglishEntry(segment) {
    return /^[A-Za-z]/.test(segment);
  }

  function hasEntryStructure(segment) {
    return /(?:（[^）]+）|\([^)]+\)|【[^】]+】|⇔)/.test(segment) || splitTopLevelVs(segment).length >= 2;
  }

  // 1つの formula.expr を、走査しやすい独立エントリの配列へ分解する
  function parseFormulaEntries(expr) {
    const raw = String(expr == null ? '' : expr).trim();
    if (!raw) return [];

    // 1. 最上位の `／` で分割
    const slashChunks = splitTopLevel(raw, '／');
    const entries = [];

    for (const chunk of slashChunks) {
      // 2. Step1 → Step2 / 手順1 → 手順2 チェーンの分割
      const stepParts = splitStepArrowChain(chunk);
      for (const part of stepParts) {
        // 3. `群前置詞：...` / `群接続詞：...` など見出し付き読点リストの展開
        const prefixMatch = part.match(/^([^（(\s:：]{2,14})[：:]\s*(.+)$/);
        if (prefixMatch && JAPANESE_CHAR_RE.test(prefixMatch[1]) && !/[①-⑳]/.test(prefixMatch[2])) {
          const commaAfterPrefix = splitTopLevel(prefixMatch[2], '、');
          if (commaAfterPrefix.length >= 2 && commaAfterPrefix.every(looksLikeEnglishEntry)) {
            commaAfterPrefix.forEach(function (sub, idx) {
              entries.push({
                kind: 'entry',
                groupTag: idx === 0 ? prefixMatch[1].trim() : '',
                text: sub
              });
            });
            continue;
          }
        }

        // 4. 深さ0の `・` で複数英単語/語根が並んでいる場合のみ展開
        const dotParts = splitTopLevel(part, '・');
        if (dotParts.length >= 2 && dotParts.every(function (p) { return looksLikeEnglishEntry(p) && hasEntryStructure(p); })) {
          dotParts.forEach(function (sub) {
            entries.push({ kind: 'entry', groupTag: '', text: sub });
          });
          continue;
        }

        // 5. 深さ0の `、` で複数英語フレーズが並んでいる場合のみ展開
        const commaParts = splitTopLevel(part, '、');
        if (commaParts.length >= 2 && commaParts.every(function (p) { return looksLikeEnglishEntry(p) && hasEntryStructure(p); })) {
          commaParts.forEach(function (sub) {
            entries.push({ kind: 'entry', groupTag: '', text: sub });
          });
          continue;
        }

        // 6. 深さ0の丸数字リスト（①②③...）の展開
        const circled = splitCircledAtTopLevel(part);
        if (circled && circled.items.length >= 2) {
          const cleanPrefix = circled.prefix.replace(/[：:]\s*$/, '').trim();
          // `手順2：① → ② → ...` のように矢印で直列接続されたチェック手順は1まとまりのサブリストにする
          if (cleanPrefix && !/→/.test(cleanPrefix)) {
            entries.push({
              kind: 'circled-group',
              groupTag: cleanPrefix,
              items: circled.items,
              text: part
            });
          } else if (!cleanPrefix) {
            circled.items.forEach(function (sub) {
              entries.push({ kind: 'entry', groupTag: '', text: sub });
            });
          } else {
            entries.push({ kind: 'entry', groupTag: '', text: part });
          }
          continue;
        }

        entries.push({ kind: 'entry', groupTag: '', text: part });
      }
    }

    return entries;
  }

  function getPosBadgeVariant(posText) {
    if (/[動自他助]/.test(posText)) return 'eng-pos-badge--verb';
    if (/[名代]/.test(posText)) return 'eng-pos-badge--noun';
    if (/[形副]/.test(posText)) return 'eng-pos-badge--mod';
    if (/[前接冠]/.test(posText)) return 'eng-pos-badge--func';
    return 'eng-pos-badge--other';
  }

  function renderPosBadge(posText, rt) {
    const cls = 'eng-pos-badge ' + getPosBadgeVariant(posText);
    return '<span class="' + cls + '">' + rt(posText) + '</span>';
  }

  // 任意のテキスト片の内部に含まれる `【動】` 等の品詞タグをバッジ化する（生文字列上で分割してから rt を通す）
  function renderInlinePos(text, rt) {
    const src = String(text == null ? '' : text);
    if (!src) return '';
    let html = '';
    let lastIndex = 0;
    POS_REGEX.lastIndex = 0;
    let m;
    while ((m = POS_REGEX.exec(src)) !== null) {
      if (m.index > lastIndex) {
        html += rt(src.slice(lastIndex, m.index));
      }
      html += renderPosBadge(m[1], rt);
      lastIndex = m.index + m[0].length;
    }
    if (lastIndex < src.length) {
      html += rt(src.slice(lastIndex));
    }
    return html;
  }

  // 英語見出し語・品詞バッジ・日本語訳を視覚的に分離してHTML化する
  function renderTermBody(rawBody, rt) {
    const body = String(rawBody == null ? '' : rawBody).trim();
    if (!body) return '';

    // パターン1: `term【動】意味` / `advice【名・不可算】助言` / `complain【動】`
    const posLeadMatch = body.match(/^([A-Za-z][A-Za-z0-9\s\-/'’.〜+＋⇔=,]*?)((?:【[ぁ-んァ-ヶ一-龯・]{1,12}】)+)(.*)$/);
    if (posLeadMatch) {
      const term = posLeadMatch[1].trim();
      const posRaw = posLeadMatch[2];
      const rest = posLeadMatch[3].trim();
      let out = '<span class="eng-term">' + rt(term) + '</span>';
      out += renderInlinePos(posRaw, rt);
      if (rest) {
        out += '<span class="eng-meaning">' + renderInlinePos(rest, rt) + '</span>';
      }
      return out;
    }

    // パターン2: 多義語コア `account（数える・説明）→ 口座・請求書・割合を占める`
    const coreArrowMatch = body.match(/^([A-Za-z][A-Za-z0-9\s\-/'’.〜+＋⇔=,]*?)（([^（）]+)）\s*→\s*(.+)$/);
    if (coreArrowMatch) {
      return (
        '<span class="eng-term">' + rt(coreArrowMatch[1].trim()) + '</span>' +
        '<span class="eng-core">（' + rt(coreArrowMatch[2].trim()) + '）</span>' +
        '<span class="eng-arrow" aria-hidden="true">→</span>' +
        '<span class="eng-meaning">' + renderInlinePos(coreArrowMatch[3].trim(), rt) + '</span>'
      );
    }

    // パターン3: `do → 【自】...・【他】...` のような `英語 → 説明`
    const termArrowMatch = body.match(/^([A-Za-z][A-Za-z0-9\s\-/'’.〜+＋⇔=,]*?)\s*→\s*(.+)$/);
    if (termArrowMatch && !JAPANESE_CHAR_RE.test(termArrowMatch[1])) {
      return (
        '<span class="eng-term">' + rt(termArrowMatch[1].trim()) + '</span>' +
        '<span class="eng-arrow" aria-hidden="true">→</span>' +
        '<span class="eng-meaning">' + renderInlinePos(termArrowMatch[2].trim(), rt) + '</span>'
      );
    }

    // パターン4: `need not have p.p.＝「〜する必要はなかったのに…」` / `what = the thing(s) which 〜（〜すること）`
    const eqMatch = body.match(/^([A-Za-z][A-Za-z0-9\s\-/'’.〜+＋⇔,（）()]*?)\s*[＝=]\s*(.+)$/);
    if (eqMatch && !JAPANESE_CHAR_RE.test(eqMatch[1]) && JAPANESE_CHAR_RE.test(eqMatch[2])) {
      const lhs = eqMatch[1].trim();
      const rhs = eqMatch[2].trim();
      return (
        '<span class="eng-term">' + rt(lhs) + '</span>' +
        '<span class="eng-eq" aria-hidden="true">＝</span>' +
        '<span class="eng-meaning">' + renderInlinePos(rhs, rt) + '</span>'
      );
    }

    // パターン5: `economic（経済の）` / `look forward to 〜ing（楽しみに待つ）` / `＋ to do（努力）`
    const trailingParenMatch = body.match(/^((?:[＋+]\s*)?[A-Za-z][^\n（()）]*?)（([^（）]+)）$/);
    if (trailingParenMatch) {
      const candidateTerm = trailingParenMatch[1].trim();
      const candidateMeaning = trailingParenMatch[2].trim();
      // 見出し語側に日本語（ひらがな・カタカナ・漢字）を含まない場合のみ見出し語＋訳として分離
      if (!JAPANESE_CHAR_RE.test(candidateTerm) && JAPANESE_CHAR_RE.test(candidateMeaning)) {
        if (candidateMeaning.includes('／')) {
          const senses = candidateMeaning.split(/\s*／\s*/).filter(Boolean);
          if (senses.length >= 2) {
            const senseHtml = senses.map(function (s) {
              return '<span class="eng-sense-item">' + renderInlinePos(s, rt) + '</span>';
            }).join('');
            return (
              '<span class="eng-term">' + rt(candidateTerm) + '</span>' +
              '<span class="eng-meaning eng-meaning--split">' + senseHtml + '</span>'
            );
          }
        }
        return (
          '<span class="eng-term">' + rt(candidateTerm) + '</span>' +
          '<span class="eng-meaning">' + renderInlinePos(candidateMeaning, rt) + '</span>'
        );
      }
    }

    // パターン6: 見出し語のみの英語表現（例: `instead of`, `apart/aside from`）
    if (/^[A-Za-z]/.test(body) && !JAPANESE_CHAR_RE.test(body) && !POS_REGEX.test(body)) {
      return '<span class="eng-term">' + rt(body) + '</span>';
    }

    return '<span class="eng-rule-text">' + renderInlinePos(body, rt) + '</span>';
  }

  // `場所: where` / `他動詞（前置詞×）：discuss...` / `1.逆接：but...` の先頭ラベルを分離してレンダリング
  function renderStructuredSegment(rawSegment, rt) {
    const seg = String(rawSegment == null ? '' : rawSegment).trim();
    if (!seg) return '';

    const labelMatch = seg.match(/^([0-9]+\.[^：:]+|Step\s*\d+|手順\s*\d+|[^（(【「→＝:：\s]{1,18}(?:（[^）]{1,14}）)?)[：:]\s*(.+)$/i);
    if (labelMatch) {
      const label = labelMatch[1].trim();
      const rest = labelMatch[2].trim();
      if (
        JAPANESE_CHAR_RE.test(label) ||
        /^(?:Step|手順)\s*\d+$/i.test(label) ||
        /^(?:it|that|as|what|WPM)$/i.test(label)
      ) {
        const isAsciiTerm = /^[A-Za-z]{2,8}$/.test(label) && !/^(?:Step)\s*\d+$/i.test(label);
        return (
          '<span class="eng-sub-label' + (isAsciiTerm ? ' eng-sub-label--term' : '') + '">' + rt(label) + '</span>' +
          renderTermBody(rest, rt)
        );
      }
    }

    return renderTermBody(seg, rt);
  }

  // 比較 `vs` 行かどうかを判定し、共有ラベルがあれば分離する
  function parseComparisonEntry(rawText) {
    const text = String(rawText == null ? '' : rawText).trim();
    if (!text) return null;

    // `間：during(...) vs while(...)` や `期限 vs 継続：by(...) vs until(...)` の共有プレフィックス検出
    const colonIdx = text.search(/[：:]/);
    if (colonIdx > 0) {
      const before = text.slice(0, colonIdx).trim();
      const after = text.slice(colonIdx + 1).trim();
      if (
        before.length <= 18 &&
        !/[（(\[]/.test(before) &&
        JAPANESE_CHAR_RE.test(before)
      ) {
        const afterParts = splitTopLevelVs(after);
        if (afterParts.length >= 2) {
          // `部分否定：not all ... vs 全否定：no ...` のように右側にも `ラベル：` がある場合は共有プレフィックスではない
          const rightHasLabel = afterParts.slice(1).some(function (p) {
            return /^[^（(【「→＝:：\s]{1,14}[：:]/.test(p);
          });
          if (!rightHasLabel) {
            return {
              sharedLabel: before,
              items: afterParts
            };
          }
        }
      }
    }

    const vsParts = splitTopLevelVs(text);
    if (vsParts.length >= 2) {
      return {
        sharedLabel: '',
        items: vsParts
      };
    }

    return null;
  }

  function renderEntryRow(entry, rt) {
    if (entry.kind === 'circled-group') {
      const subItemsHtml = entry.items.map(function (sub) {
        return '<li class="eng-sub-item">' + renderStructuredSegment(sub, rt) + '</li>';
      }).join('');
      const isAsciiGroup = /^[A-Za-z]{2,8}$/.test(entry.groupTag || '');
      const tagCls = 'eng-sub-label' + (isAsciiGroup ? ' eng-sub-label--term' : '');
      return (
        '<li class="eng-entry-row eng-entry-row--group">' +
          (entry.groupTag ? '<div class="eng-entry-group-head"><span class="' + tagCls + '">' + rt(entry.groupTag) + '</span></div>' : '') +
          '<ul class="eng-sub-list">' + subItemsHtml + '</ul>' +
        '</li>'
      );
    }

    const cmp = parseComparisonEntry(entry.text);
    if (cmp) {
      const pairHtml = cmp.items.map(function (side, idx) {
        const sep = idx > 0 ? '<span class="eng-vs-badge">vs</span>' : '';
        return sep + '<div class="eng-pair-item">' + renderStructuredSegment(side, rt) + '</div>';
      }).join('');
      const prefixLabel = entry.groupTag || cmp.sharedLabel;
      return (
        '<li class="eng-entry-row eng-entry-row--pair">' +
          (prefixLabel ? '<div class="eng-entry-group-head"><span class="eng-sub-label">' + rt(prefixLabel) + '</span></div>' : '') +
          '<div class="eng-pair-row">' + pairHtml + '</div>' +
        '</li>'
      );
    }

    return (
      '<li class="eng-entry-row">' +
        (entry.groupTag ? '<span class="eng-sub-label">' + rt(entry.groupTag) + '</span>' : '') +
        renderStructuredSegment(entry.text, rt) +
      '</li>'
    );
  }

  function renderFormulas(item, renderText) {
    if (!item || !Array.isArray(item.formulas) || item.formulas.length === 0) {
      return '';
    }
    const rt = resolveRenderer(renderText);

    return item.formulas.map(function (f) {
      const label = f && f.label ? String(f.label) : '';
      const expr = f && f.expr ? String(f.expr) : '';
      const entries = parseFormulaEntries(expr);
      const useCompactGrid =
        entries.length >= 8 &&
        entries.every(function (e) {
          return e.kind === 'entry' && !parseComparisonEntry(e.text) && e.text.length <= 36;
        });
      const listCls = 'eng-entry-list' + (useCompactGrid ? ' eng-entry-list--grid' : '');
      const rowsHtml = entries.map(function (entry) {
        return renderEntryRow(entry, rt);
      }).join('');

      return (
        '<li class="ref-formula-row eng-formula-row">' +
          (label ? '<div class="ref-formula-label eng-formula-label">' + rt(label) + '</div>' : '') +
          '<div class="ref-formula-expr eng-formula-body">' +
            '<ul class="' + listCls + '">' + rowsHtml + '</ul>' +
          '</div>' +
        '</li>'
      );
    }).join('');
  }

  function truncatePlain(str, maxLen) {
    const s = String(str == null ? '' : str).replace(/\s*／\s*/g, '・').trim();
    if (s.length <= maxLen) return s;
    return s.slice(0, maxLen - 1).trimEnd() + '…';
  }

  function compactVsSide(str, maxLen) {
    const s = String(str == null ? '' : str).replace(/\s*／\s*/g, '・').trim();
    if (s.length <= maxLen) return s;
    const parenMatch = s.match(/^(.+?)（([^（）]+)）$/);
    if (parenMatch) {
      const head = parenMatch[1].trim();
      const gloss = parenMatch[2].trim();
      const budget = maxLen - head.length - 2;
      if (head.length <= maxLen && budget >= 4) {
        return head + '（' + gloss.slice(0, budget - 1) + '…）';
      }
      if (head.length <= maxLen + 4) {
        return truncatePlain(head, maxLen + 4);
      }
    }
    return truncatePlain(s, maxLen);
  }

  // カード一覧プレビュー用：2〜3行に収まるコンパクトな代表項目HTMLを生成する
  function renderPreviewSegment(rawText, rt) {
    const cmp = parseComparisonEntry(rawText);
    if (cmp && cmp.items.length >= 2) {
      const left = cmp.items[0];
      const right = cmp.items[1];
      const leftCompact = compactVsSide(left, 26);
      const rightCompact = compactVsSide(right, 26);
      return (
        '<div class="ref-eng-preview-row ref-eng-preview-row--pair">' +
          (cmp.sharedLabel ? '<span class="eng-sub-label eng-sub-label--sm">' + rt(cmp.sharedLabel) + '</span>' : '') +
          '<span class="ref-eng-preview-side">' + renderStructuredSegment(leftCompact, rt) + '</span>' +
          '<span class="eng-vs-badge eng-vs-badge--sm">vs</span>' +
          '<span class="ref-eng-preview-side">' + renderStructuredSegment(rightCompact, rt) + '</span>' +
        '</div>'
      );
    }

    const compact = truncatePlain(rawText, 46);
    return (
      '<div class="ref-eng-preview-row">' +
        renderStructuredSegment(compact, rt) +
      '</div>'
    );
  }

  function renderPreview(item, renderText) {
    if (!item || !Array.isArray(item.formulas) || item.formulas.length === 0) {
      return '';
    }
    const rt = resolveRenderer(renderText);
    const candidates = [];

    for (let i = 0; i < item.formulas.length && candidates.length < 3; i++) {
      const expr = item.formulas[i] && item.formulas[i].expr ? String(item.formulas[i].expr) : '';
      const entries = parseFormulaEntries(expr);
      for (let j = 0; j < entries.length && candidates.length < 3; j++) {
        const entry = entries[j];
        if (entry.kind === 'circled-group') {
          const summary = (entry.groupTag ? entry.groupTag + '：' : '') + entry.items.slice(0, 2).join(' ');
          candidates.push(summary);
        } else {
          const text = (entry.groupTag ? entry.groupTag + '：' : '') + entry.text;
          candidates.push(text);
        }
      }
      // formulas[0] だけで2〜3行揃っていれば後続の公式は見ない（代表プレビューを簡潔に保つ）
      if (i === 0 && candidates.length >= 2) {
        break;
      }
    }

    if (candidates.length === 0) return '';

    const rowsHtml = candidates.slice(0, 3).map(function (c) {
      return renderPreviewSegment(c, rt);
    }).join('');

    return '<div class="ref-eng-preview-list">' + rowsHtml + '</div>';
  }

  return {
    renderPreview: renderPreview,
    renderFormulas: renderFormulas,
    _parseFormulaEntries: parseFormulaEntries,
    _parseComparisonEntry: parseComparisonEntry
  };
});
