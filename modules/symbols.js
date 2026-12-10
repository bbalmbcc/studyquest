/**
 * Symbols Module - 数式・化学式・イオン表記の Unicode 表示整形ユーティリティ
 * ブラウザ（window.Symbols）と Node.js（module.exports）の双方で動作する（UMD）。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.Symbols = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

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

  const ELEMENTS = new Set([
    'H', 'He', 'Li', 'Be', 'B', 'C', 'N', 'O', 'F', 'Ne',
    'Na', 'Mg', 'Al', 'Si', 'P', 'S', 'Cl', 'Ar', 'K', 'Ca',
    'Sc', 'Ti', 'V', 'Cr', 'Mn', 'Fe', 'Co', 'Ni', 'Cu', 'Zn',
    'Ga', 'Ge', 'As', 'Se', 'Br', 'Kr', 'Rb', 'Sr', 'Y', 'Zr',
    'Nb', 'Mo', 'Tc', 'Ru', 'Rh', 'Pd', 'Ag', 'Cd', 'In', 'Sn',
    'Sb', 'Te', 'I', 'Xe', 'Cs', 'Ba', 'La', 'Ce', 'Pr', 'Nd',
    'Pm', 'Sm', 'Eu', 'Gd', 'Tb', 'Dy', 'Ho', 'Er', 'Tm', 'Yb',
    'Lu', 'Hf', 'Ta', 'W', 'Re', 'Os', 'Ir', 'Pt', 'Au', 'Hg',
    'Tl', 'Pb', 'Bi', 'Po', 'At', 'Rn', 'Fr', 'Ra', 'Ac', 'Th',
    'Pa', 'U', 'Np', 'Pu', 'Am', 'Cm', 'Bk', 'Cf', 'Es', 'Fm',
    'Md', 'No', 'Lr', 'Rf', 'Db', 'Sg', 'Bh', 'Hs', 'Mt', 'Ds',
    'Rg', 'Cn', 'Nh', 'Fl', 'Mc', 'Lv', 'Ts', 'Og'
  ]);

  const HOMONUCLEAR_MOLECULES = new Set([
    'H2', 'N2', 'O2', 'O3', 'F2', 'Cl2', 'Br2', 'I2', 'P4', 'S8', 'C60'
  ]);

  const CHEM_DENYLIST = new Set(['COP10', 'CD4', 'C1V1', 'C2V2']);

  const PROSE_SKIP_SUBJECTS = new Set([
    'eigo_c1', 'eigo_c2', 'ronri_e1', 'ronri_e2',
    'target1900', 'eiken_pre1_ex', 'kobun330',
    'gendai', 'gengo', 'bungaku', 'koten', 'rekishi', 'sekaishi', 'koukyou'
  ]);

  const PROTECTED_SPAN_RE = /```[\s\S]*?```|`[^`\n]+`|<\/?(?:h[1-6]|p|div|span|code|pre|br|hr|strong|em|b|i|u|a|ul|ol|li|table|tr|td|th|thead|tbody|img|input|button|script|style|sub|sup|section|article|header|footer|nav|main|label|form|select|option|textarea)(?:\s+[^<>]*)?\s*\/?>/gi;
  const CHEM_CANDIDATE_RE = /(?<![A-Za-z0-9_])(?:\([A-Za-z0-9]+\)\d+[A-Za-z0-9()]*|[A-Z][A-Za-z0-9()]*\d+[A-Za-z0-9()]*)/g;

  function mapChars(str, table) {
    let out = '';
    for (let i = 0; i < str.length; i++) {
      out += table[str[i]] || str[i];
    }
    return out;
  }

  function parseChemFormula(token) {
    if (!token || CHEM_DENYLIST.has(token)) return null;
    if (HOMONUCLEAR_MOLECULES.has(token)) return mapChars(token, SUBSCRIPT_MAP);

    let i = 0;
    const n = token.length;
    let elemCount = 0;
    let hasDigit = false;
    let depth = 0;
    let out = '';

    while (i < n) {
      const ch = token[i];
      if (ch === '(') {
        depth++;
        out += ch;
        i++;
      } else if (ch === ')') {
        if (depth === 0) return null;
        depth--;
        out += ch;
        i++;
        if (i >= n || token[i] < '0' || token[i] > '9') return null;
        while (i < n && token[i] >= '0' && token[i] <= '9') {
          out += SUBSCRIPT_MAP[token[i]];
          hasDigit = true;
          i++;
        }
      } else if (ch >= 'A' && ch <= 'Z') {
        let sym = '';
        if (i + 1 < n && token[i + 1] >= 'a' && token[i + 1] <= 'z' && ELEMENTS.has(token.slice(i, i + 2))) {
          sym = token.slice(i, i + 2);
          i += 2;
        } else if (ELEMENTS.has(ch)) {
          sym = ch;
          i += 1;
        } else {
          return null;
        }
        elemCount++;
        out += sym;
        while (i < n && token[i] >= '0' && token[i] <= '9') {
          out += SUBSCRIPT_MAP[token[i]];
          hasDigit = true;
          i++;
        }
      } else {
        return null;
      }
    }

    if (depth !== 0 || !hasDigit || elemCount < 2) return null;
    return out;
  }

  function formatChemInSegment(text) {
    if (!text) return text;
    return text.replace(CHEM_CANDIDATE_RE, function (raw, offset, full) {
      const endPos = offset + raw.length;
      if (endPos < full.length && full[endPos] === '_') return raw;
      let cand = raw;
      let suffix = '';
      while (cand) {
        const converted = parseChemFormula(cand);
        if (converted !== null) return converted + suffix;
        if (cand.endsWith(')')) {
          suffix = ')' + suffix;
          cand = cand.slice(0, -1);
        } else {
          break;
        }
      }
      return raw;
    });
  }

  function formatMathSegment(text, allowChem, isJoho) {
    let s = text;

    if (isJoho) {
      s = s.replace(/(?<![A-Za-z0-9_])([A-Za-z0-9.)\]]*)_\(([0-9ni+\-=]+)\)/g, (_, base, sub) => base + mapChars(sub, SUBSCRIPT_MAP));
      s = s.replace(/(?<![A-Za-z0-9_])([A-Za-z])_([0-9ni])(?![A-Za-z0-9_])/g, (_, base, sub) => base + mapChars(sub, SUBSCRIPT_MAP));
      s = s.replace(/\^\(([0-9ni+\-=]+)\)/g, (_, sup) => mapChars(sup, SUPERSCRIPT_MAP));
      s = s.replace(/\^([+-]?[0-9]+|[ni](?![A-Za-z0-9_]))/g, (_, sup) => mapChars(sup, SUPERSCRIPT_MAP));
      return s;
    }

    if (allowChem) {
      s = s.replace(/(?<![A-Za-z0-9_])(\d+)_(\d+)\s+([A-Z][a-z]?)(?![A-Za-z0-9_])/g,
        (_, mass, atomic, elem) => mapChars(mass, SUPERSCRIPT_MAP) + mapChars(atomic, SUBSCRIPT_MAP) + elem);
      s = formatChemInSegment(s);
    }

    s = s.replace(/_\{\{([^{}]+)\}\}/g, '_{$1}').replace(/\^\{\{([^{}]+)\}\}/g, '^{$1}');

    s = s.replace(/<=>/g, '⇔').replace(/=>/g, '⇒').replace(/->/g, '→');
    s = s.replace(/<=/g, '≦').replace(/>=/g, '≧').replace(/!=/g, '≠');
    s = s.replace(/(?<![A-Za-z0-9)⁰¹²³⁴⁵⁶⁷⁸⁹ⁿⁱ])\+-|(?<=\s)\+-(?=\s)/g, '±');

    s = s.replace(/\bsqrt\s*\(([A-Za-z0-9.]+)\)/gi, '√$1');
    s = s.replace(/\bsqrt\s*\(([^()]+)\)/gi, '√($1)');
    s = s.replace(/\bsqrt\s+([A-Za-z0-9.]+)/gi, '√$1');
    s = s.replace(/\bsqrt\(/gi, '√(');

    s = s.replace(/\^\{([0-9ni+\-=()]+)\}/g, (_, sup) => mapChars(sup, SUPERSCRIPT_MAP));
    s = s.replace(/\^\(([0-9ni+\-=]+)\)/g, (_, sup) => mapChars(sup, SUPERSCRIPT_MAP));
    if (allowChem) {
      s = s.replace(/([A-Z][A-Za-z₀-₉]*|\be)\^([0-9]*[+-])(?![A-Za-z0-9+-])/g,
        (_, base, sup) => base + mapChars(sup, SUPERSCRIPT_MAP));
    }
    s = s.replace(/\^([+-]?[0-9]+|[ni](?![A-Za-z0-9_]))/g, (_, sup) => mapChars(sup, SUPERSCRIPT_MAP));

    s = s.replace(/_\{([0-9ni+\-=()]+)\}/g, (_, sub) => mapChars(sub, SUBSCRIPT_MAP));
    s = s.replace(/(?<![A-Za-z0-9_])([A-Za-z0-9)\]]*)_\(([0-9ni+\-=]+)\)/g, (_, base, sub) => base + mapChars(sub, SUBSCRIPT_MAP));
    s = s.replace(/(?<![A-Za-z0-9_])(log|[0-9]*[A-Za-z])_([0-9]+|[ni])(?![A-Za-z0-9_])/g, (_, base, sub) => base + mapChars(sub, SUBSCRIPT_MAP));

    return s;
  }

  /**
   * 教科・文脈に応じて数式・化学式・イオン表記を Unicode 記号へ整形する
   * @param {string} text
   * @param {string} [subjectId]
   * @returns {string}
   */
  function formatMathChem(text, subjectId) {
    if (text == null) return '';
    const s = String(text);
    if (!s) return s;

    const sid = String(subjectId || '').trim();
    if (PROSE_SKIP_SUBJECTS.has(sid)) return s;

    const isJoho = sid === 'joho';
    const allowChem = !sid || sid === 'kagaku' || sid === 'seibutsu' || sid === 'all' || sid === 'custom';

    let out = '';
    let last = 0;
    PROTECTED_SPAN_RE.lastIndex = 0;
    let m;
    while ((m = PROTECTED_SPAN_RE.exec(s)) !== null) {
      if (m.index > last) {
        out += formatMathSegment(s.slice(last, m.index), allowChem, isJoho);
      }
      out += m[0];
      last = m.index + m[0].length;
    }
    if (last < s.length) {
      out += formatMathSegment(s.slice(last), allowChem, isJoho);
    }
    return out;
  }

  return { formatMathChem };
});
