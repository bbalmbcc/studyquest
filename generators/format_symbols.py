"""全24個の data/questions*.json の数式・化学式・イオン表記を Unicode 記号へ統一するスクリプト。

使用方法:
  python generators/format_symbols.py          # 全24ファイルの question/choices/answer/hint/explanation を整形・検証
  python generators/format_symbols.py --check  # ファイルを書き換えずに未整形箇所・不変条件を検証（未整形があれば exit 1）
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

TARGET_FIELDS = ("question", "choices", "answer", "hint", "explanation")

SUP_MAP = {
    "0": "⁰",
    "1": "¹",
    "2": "²",
    "3": "³",
    "4": "⁴",
    "5": "⁵",
    "6": "⁶",
    "7": "⁷",
    "8": "⁸",
    "9": "⁹",
    "+": "⁺",
    "-": "⁻",
    "=": "⁼",
    "(": "⁽",
    ")": "⁾",
    "n": "ⁿ",
    "i": "ⁱ",
}

SUB_MAP = {
    "0": "₀",
    "1": "₁",
    "2": "₂",
    "3": "₃",
    "4": "₄",
    "5": "₅",
    "6": "₆",
    "7": "₇",
    "8": "₈",
    "9": "₉",
    "+": "₊",
    "-": "₋",
    "=": "₌",
    "(": "₍",
    ")": "₎",
    "n": "ₙ",
    "i": "ᵢ",
}

SUP_TRANS = str.maketrans(SUP_MAP)
SUB_TRANS = str.maketrans(SUB_MAP)

# IUPAC 全118元素記号（大文字1〜2文字の化学式判定に使用）
ELEMENTS = frozenset(
    {
        "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne",
        "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca",
        "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
        "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr",
        "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
        "Sb", "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd",
        "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
        "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
        "Tl", "Pb", "Bi", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th",
        "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm",
        "Md", "No", "Lr", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds",
        "Rg", "Cn", "Nh", "Fl", "Mc", "Lv", "Ts", "Og",
    }
)

# 単一元素でも分子・同素体として下付き数字を使う代表例（T2, G1, P680, C1, V1 等の誤変換防止）
HOMONUCLEAR_MOLECULES = frozenset(
    {"H2", "N2", "O2", "O3", "F2", "Cl2", "Br2", "I2", "P4", "S8", "C60"}
)

CHEM_DENYLIST = frozenset({"COP10", "CD4", "C1V1", "C2V2"})

PROSE_SKIP_SUBJECTS = frozenset(
    {
        "eigo_c1",
        "eigo_c2",
        "ronri_e1",
        "ronri_e2",
        "target1900",
        "eiken_pre1_ex",
        "kobun330",
        "gendai",
        "gengo",
        "bungaku",
        "koten",
        "rekishi",
        "sekaishi",
        "koukyou",
    }
)

# HTMLタグ・コードブロック・インラインコード保護パターン
PROTECTED_SPAN_RE = re.compile(
    r"```[\s\S]*?```|`[^`\n]+`|<\/?(?:h[1-6]|p|div|span|code|pre|br|hr|strong|em|b|i|u|a|ul|ol|li|table|tr|td|th|thead|tbody|img|input|button|script|style|sub|sup|section|article|header|footer|nav|main|label|form|select|option|textarea)(?:\s+[^<>]*)?\s*\/?>",
    re.IGNORECASE,
)

CHEM_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:\([A-Za-z0-9]+\)\d+[A-Za-z0-9()]*|[A-Z][A-Za-z0-9()]*\d+[A-Za-z0-9()]*)"
)


def _all_in(s: str, table: dict[str, str]) -> bool:
    return bool(s) and all(ch in table for ch in s)


def _parse_chem_formula(token: str) -> str | None:
    """トークンが妥当な化学式・多原子イオン本体であれば、添字数字を下付き Unicode へ変換して返す。"""
    if not token or token in CHEM_DENYLIST:
        return None
    # 末尾に孤立した閉じ括弧（例: "CO2)"）が付いている場合は対象外にする（外側で切り詰める）
    if token in HOMONUCLEAR_MOLECULES:
        return token.translate(SUB_TRANS)

    i = 0
    n = len(token)
    elem_count = 0
    has_digit = False
    depth = 0
    out: list[str] = []

    while i < n:
        ch = token[i]
        if ch == "(":
            depth += 1
            out.append(ch)
            i += 1
        elif ch == ")":
            if depth == 0:
                return None
            depth -= 1
            out.append(ch)
            i += 1
            # 閉じ括弧の直後に数字がなければ化学式の括弧ではない（例: NaOH(pH13)）
            if i >= n or not token[i].isdigit():
                return None
            while i < n and token[i].isdigit():
                out.append(SUB_MAP[token[i]])
                has_digit = True
                i += 1
        elif ch.isupper():
            if i + 1 < n and token[i + 1].islower() and token[i : i + 2] in ELEMENTS:
                sym = token[i : i + 2]
                i += 2
            elif ch in ELEMENTS:
                sym = ch
                i += 1
            else:
                return None
            elem_count += 1
            out.append(sym)
            while i < n and token[i].isdigit():
                out.append(SUB_MAP[token[i]])
                has_digit = True
                i += 1
        else:
            return None

    if depth != 0 or not has_digit:
        return None
    # 単一元素は HOMONUCLEAR_MOLECULES で既に許可済みのため、ここには 2 元素群以上のみ通す
    if elem_count < 2:
        return None
    return "".join(out)


def _format_chem_in_segment(text: str) -> str:
    """テキスト断片中の化学式（CO2, H2O, H2SO4, SO4^2- の SO4 等）を下付き Unicode 化する。"""
    if not text:
        return text

    def repl(m: re.Match[str]) -> str:
        raw = m.group(0)
        end_pos = m.end()
        # 後ろにアンダースコアが続く識別子（H2O_mass 等）は除外
        if end_pos < len(text) and text[end_pos] == "_":
            return raw
        # 末尾の余分な `)` を剥がしながら最長一致で妥当な化学式を探索
        cand = raw
        suffix = ""
        while cand:
            converted = _parse_chem_formula(cand)
            if converted is not None:
                return converted + suffix
            if cand.endswith(")"):
                suffix = ")" + suffix
                cand = cand[:-1]
            else:
                break
        return raw

    return CHEM_CANDIDATE_RE.sub(repl, text)


def _format_math_segment(text: str, allow_chem: bool, is_joho: bool) -> str:
    """保護区間（HTMLタグ・コード）以外の通常テキストに対して数式・化学式整形を行う。"""
    s = text

    if is_joho:
        # 情報Ⅰ: 進数表記 _(2), _(16) と単独1文字変数の添字 x_i、および数式指数 ^2, ^(24) のみ安全に変換
        # コード比較演算子 (<=, >=, !=) や識別子 (Shift_JIS, max_val, var_1, x_bar) は保持する
        s = re.sub(
            r"(?<![A-Za-z0-9_])([A-Za-z0-9.)\]]*)_\(([0-9ni+\-=]+)\)",
            lambda m: m.group(1) + m.group(2).translate(SUB_TRANS),
            s,
        )
        s = re.sub(
            r"(?<![A-Za-z0-9_])([A-Za-z])_([0-9ni])(?![A-Za-z0-9_])",
            lambda m: m.group(1) + m.group(2).translate(SUB_TRANS),
            s,
        )
        s = re.sub(
            r"\^\(([0-9ni+\-=]+)\)",
            lambda m: m.group(1).translate(SUP_TRANS),
            s,
        )
        s = re.sub(
            r"\^([+-]?[0-9]+|[ni](?![A-Za-z0-9_]))",
            lambda m: m.group(1).translate(SUP_TRANS),
            s,
        )
        return s

    # 1. 同位体表記（例: 35_17 Cl -> ³⁵₁₇Cl）
    if allow_chem:
        s = re.sub(
            r"(?<![A-Za-z0-9_])(\d+)_(\d+)\s+([A-Z][a-z]?)(?![A-Za-z0-9_])",
            lambda m: m.group(1).translate(SUP_TRANS) + m.group(2).translate(SUB_TRANS) + m.group(3),
            s,
        )
        s = _format_chem_in_segment(s)

    # 2. 二重中括弧の整理と lim_{h->0} 等の中身の矢印整形
    s = re.sub(r"_\{\{([^{}]+)\}\}", r"_{\1}", s)
    s = re.sub(r"\^\{\{([^{}]+)\}\}", r"^{\1}", s)

    # 3. 比較・矢印・複合符号
    s = s.replace("<=>", "⇔").replace("=>", "⇒").replace("->", "→")
    s = s.replace("<=", "≦").replace(">=", "≧").replace("!=", "≠")
    # 単項またはスペース区切りの +- のみ ± へ変換（`3+-1` や `-12^2+-5^2` のような負数加算は壊さない）
    s = re.sub(r"(?<![A-Za-z0-9)⁰¹²³⁴⁵⁶⁷⁸⁹ⁿⁱ])\+-|(?<=\s)\+-(?=\s)", "±", s)

    # 4. 平方根 sqrt(...) / sqrt x
    s = re.sub(r"\bsqrt\s*\(([A-Za-z0-9.]+)\)", r"√\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsqrt\s*\(([^()]+)\)", r"√(\1)", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsqrt\s+([A-Za-z0-9.]+)", r"√\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsqrt\(", "√(", s, flags=re.IGNORECASE)

    # 5. 上付き文字 ^...
    s = re.sub(
        r"\^\{([0-9ni+\-=()]+)\}",
        lambda m: m.group(1).translate(SUP_TRANS),
        s,
    )
    s = re.sub(
        r"\^\(([0-9ni+\-=]+)\)",
        lambda m: m.group(1).translate(SUP_TRANS),
        s,
    )
    # イオン価数 Al^3+, SO₄^2-, NH₄^+, e^- （化学/汎用コンテキストのみ。x^2+y^2 や -12^2+-5^2 を誤爆しない）
    if allow_chem:
        s = re.sub(
            r"([A-Z][A-Za-z₀-₉]*|\be)\^([0-9]*[+-])(?![A-Za-z0-9+-])",
            lambda m: m.group(1) + m.group(2).translate(SUP_TRANS),
            s,
        )
    # 通常指数 ^2, ^-3, ^n, ^i
    s = re.sub(
        r"\^([+-]?[0-9]+|[ni](?![A-Za-z0-9_]))",
        lambda m: m.group(1).translate(SUP_TRANS),
        s,
    )

    # 6. 下付き文字 _...（max_val や var_1 等の snake_case 識別子は壊さない）
    s = re.sub(
        r"_\{([0-9ni+\-=()]+)\}",
        lambda m: m.group(1).translate(SUB_TRANS),
        s,
    )
    s = re.sub(
        r"(?<![A-Za-z0-9_])([A-Za-z0-9)\]]*)_\(([0-9ni+\-=]+)\)",
        lambda m: m.group(1) + m.group(2).translate(SUB_TRANS),
        s,
    )
    s = re.sub(
        r"(?<![A-Za-z0-9_])(log|[0-9]*[A-Za-z])_([0-9]+|[ni])(?![A-Za-z0-9_])",
        lambda m: m.group(1) + m.group(2).translate(SUB_TRANS),
        s,
    )

    return s


def format_math_chem(text: str, subject_id: str | None = None) -> str:
    """教科・コンテキストを安全に考慮して数式・化学式・イオン表記を Unicode 記号へ変換する。"""
    if text is None:
        return ""
    s = str(text)
    if not s:
        return s

    sid = (subject_id or "").strip()
    if sid in PROSE_SKIP_SUBJECTS:
        return s

    is_joho = sid == "joho"
    allow_chem = (not sid) or sid in ("kagaku", "seibutsu", "all", "custom")

    parts: list[str] = []
    last = 0
    for m in PROTECTED_SPAN_RE.finditer(s):
        if m.start() > last:
            parts.append(_format_math_segment(s[last : m.start()], allow_chem, is_joho))
        parts.append(m.group(0))
        last = m.end()
    if last < len(s):
        parts.append(_format_math_segment(s[last:], allow_chem, is_joho))
    return "".join(parts)


def process_all_question_files(write: bool = True) -> dict:
    """全24個の data/questions*.json ファイルを整形・検証する。"""
    files = sorted(DATA_DIR.glob("questions*.json"))
    if len(files) != 24:
        raise RuntimeError(f"Expected 24 questions*.json files, found {len(files)}")

    total_questions = 0
    changed_questions = 0
    changed_fields: Counter[str] = Counter()
    choice_mismatch: list[tuple[str, str]] = []
    protected_mutations: list[str] = []
    files_changed = 0

    for path in files:
        raw_bytes = path.read_bytes()
        if raw_bytes.startswith(b"\xef\xbb\xbf"):
            raise RuntimeError(f"BOM detected in {path.name}")
        data = json.loads(raw_bytes.decode("utf-8"))
        questions = data.get("questions", [])
        file_dirty = False

        for q in questions:
            total_questions += 1
            sid = q.get("subjectId", "")
            qid = q.get("id", "?")
            before_meta = {
                k: q.get(k)
                for k in q
                if k not in TARGET_FIELDS
            }
            q_dirty = False

            for field in TARGET_FIELDS:
                if field not in q or q[field] is None:
                    continue
                if field == "choices":
                    if not isinstance(q["choices"], list):
                        continue
                    new_choices = [format_math_chem(c, sid) for c in q["choices"]]
                    if new_choices != q["choices"]:
                        q["choices"] = new_choices
                        changed_fields[field] += 1
                        q_dirty = True
                else:
                    old_val = q[field]
                    new_val = format_math_chem(old_val, sid)
                    if new_val != old_val:
                        q[field] = new_val
                        changed_fields[field] += 1
                        q_dirty = True

            after_meta = {
                k: q.get(k)
                for k in q
                if k not in TARGET_FIELDS
            }
            if before_meta != after_meta:
                protected_mutations.append(qid)

            if q.get("type") == "選択":
                choices = q.get("choices") or []
                if q.get("answer") not in choices:
                    choice_mismatch.append((path.name, qid))

            if q_dirty:
                changed_questions += 1
                file_dirty = True

        if file_dirty:
            files_changed += 1
            if write:
                out_text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
                path.write_text(out_text, encoding="utf-8")
                if path.read_bytes().startswith(b"\xef\xbb\xbf"):
                    raise RuntimeError(f"BOM written to {path.name}")

    return {
        "files": len(files),
        "files_changed": files_changed,
        "total_questions": total_questions,
        "changed_questions": changed_questions,
        "changed_fields": dict(changed_fields),
        "choice_mismatch": choice_mismatch,
        "protected_mutations": protected_mutations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="全問題JSONの数式・化学式・イオン表記のUnicode整形・検証")
    parser.add_argument("--check", action="store_true", help="ファイルを書き換えずに未整形と不変条件のみ検証")
    args = parser.parse_args()

    result = process_all_question_files(write=not args.check)
    print(f"Files processed  : {result['files']}")
    print(f"Files needing fmt: {result['files_changed']}")
    print(f"Total questions  : {result['total_questions']}")
    print(f"Questions changed: {result['changed_questions']}")
    print(f"Fields changed   : {result['changed_fields']}")
    print(f"Choice mismatch  : {len(result['choice_mismatch'])}")
    print(f"Meta mutations   : {len(result['protected_mutations'])}")

    if result["choice_mismatch"]:
        for fname, qid in result["choice_mismatch"][:20]:
            print(f"  CHOICE MISMATCH {fname} [{qid}]", file=sys.stderr)
        return 1
    if result["protected_mutations"]:
        print(f"  META MUTATIONS: {result['protected_mutations'][:10]}", file=sys.stderr)
        return 1
    if args.check and result["changed_questions"] > 0:
        print(f"  UNFORMATTED QUESTIONS REMAINING: {result['changed_questions']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
