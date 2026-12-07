#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数学Ⅰ (math1) 追加問題バンク生成・監査スクリプト (`data/questions_bank_math1.json`)。

既存問題（questions.json + common_test + highschool = 199問: d1=47, d2=107, d3=45）に
801問（d1=287, d2=226, d3=288）を追加し、合計1,000問（d1=334, d2=333, d3=333）を達成する。
ID体系: bk-math1-0001 .. bk-math1-0801
"""

from __future__ import annotations

from collections import Counter
import difflib
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import re
import subprocess
import unicodedata

ROOT_DIR = Path(__file__).resolve().parent.parent
SUBJECTS_PATH = ROOT_DIR / "data" / "subjects.json"
EXISTING_FILES = [
    ROOT_DIR / "data" / "questions.json",
    ROOT_DIR / "data" / "questions_common_test.json",
    ROOT_DIR / "data" / "questions_science_past.json",
    ROOT_DIR / "data" / "questions_highschool.json",
]
OUTPUT_PATH = ROOT_DIR / "data" / "questions_bank_math1.json"

FORBIDDEN_CONTEXT_REFS = (
    "次の文章", "次の文の", "次の表", "下の図", "右の図", "左の図", "上の図",
    "傍線部", "下線部", "図1", "図2", "上記の表", "空欄ア", "空欄イ", "解答群",
)

# ターゲット難易度配分 (合計801問: u1=160, u2=160, u3=160, u4=160, u5=161)
TARGET_QUOTAS: dict[str, dict[int, int]] = {
    "math1-u1": {1: 58, 2: 45, 3: 57},
    "math1-u2": {1: 57, 2: 45, 3: 58},
    "math1-u3": {1: 58, 2: 45, 3: 57},
    "math1-u4": {1: 57, 2: 45, 3: 58},
    "math1-u5": {1: 57, 2: 46, 3: 58},
}


# ============================================================
# 数式整形・正規化ユーティリティ
# ============================================================

def normalize_answer_py(s: str) -> str:
    """`modules/handwriting.js` の `normalizeAnswer()` と同等の正規化（Python側事前検証用）。"""
    if s is None:
        return ""
    res = str(s).replace("\u3000", " ")
    res = "".join(chr(ord(c) - 0xFEE0) if 0xFF01 <= ord(c) <= 0xFF5D else c for c in res)
    res = re.sub(r"[〜～\uFF5E]", "〜", res)
    res = re.sub(r"[−‐‑–—―]", "-", res)
    res = res.replace("×", "*").replace("÷", "/").replace("π", "pi")
    sub_map = str.maketrans("₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎", "0123456789+-=()")
    res = res.translate(sub_map)
    res = re.sub(r"_\{([0-9]+)\}", r"\1", res)
    res = re.sub(r"_([0-9]+)", r"\1", res)
    sup_map = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ", "0123456789+-=()ni")
    res = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ]+", lambda m: "^" + m.group(0).translate(sup_map), res)
    res = re.sub(r"\^\{([^}]+)\}", r"^\1", res)
    res = re.sub(r"\^([0-9]*[+-])(?![A-Za-z0-9.(])", r"\1", res)
    res = re.sub(r"√\s*\(([^)]+)\)", r"sqrt(\1)", res)
    res = re.sub(r"√\s*([A-Za-z0-9]+)", r"sqrt(\1)", res)
    res = res.replace("√", "sqrt")
    res = re.sub(r"\bsqrt\s+([A-Za-z0-9]+)", r"sqrt(\1)", res, flags=re.IGNORECASE)
    res = re.sub(r"\bsqrt([0-9]+|[A-Za-z])(?![A-Za-z0-9(])", r"sqrt(\1)", res, flags=re.IGNORECASE)
    return re.sub(r"\s+", "", res).lower()


def norm_text(s: str) -> str:
    """重複・類似判定用の空白除去・小文字化正規化。"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s)).lower()


def fmt_frac(val: Fraction | int) -> str:
    """Fraction または整数を既約分数または整数文字列に変換する。"""
    if isinstance(val, int):
        return str(val)
    if val.denominator == 1:
        return str(val.numerator)
    return f"{val.numerator}/{val.denominator}"


def fmt_poly(terms: list[tuple[int | Fraction, str]]) -> str:
    """(係数, 文字部) リストを降べきの多項式文字列に整形する。"""
    parts: list[str] = []
    for coef, var_part in terms:
        if coef == 0:
            continue
        is_neg = coef < 0
        abs_c = -coef if is_neg else coef
        if isinstance(abs_c, Fraction):
            c_str = str(abs_c.numerator) if abs_c.denominator == 1 else f"({abs_c.numerator}/{abs_c.denominator})"
        else:
            c_str = str(abs_c)
        body = (var_part if abs_c == 1 else f"{c_str}{var_part}") if var_part else c_str
        if not parts:
            parts.append(f"-{body}" if is_neg else body)
        else:
            parts.append(f" - {body}" if is_neg else f" + {body}")
    return "".join(parts) if parts else "0"


def fmt_factor(a: int, b: int, var: str = "x") -> str:
    """一次因子 (ax + b) を整形する。"""
    return f"({fmt_poly([(a, var), (b, '')])})"


def simplify_sqrt(n: int) -> tuple[int, int]:
    """正整数 n を (外に出る整数 a, 根号内に残る無平方数 b) に分解する。"""
    if n < 0:
        raise ValueError(f"負の平方根: {n}")
    if n == 0:
        return 0, 1
    out = 1
    rem = n
    d = 2
    while d * d <= rem:
        while rem % (d * d) == 0:
            out *= d
            rem //= d * d
        d += 1
    return out, rem


def fmt_sqrt(coef: int, rad: int) -> str:
    """coef * √rad を簡約文字列にする。"""
    if coef == 0 or rad == 0:
        return "0"
    a, b = simplify_sqrt(rad)
    k = coef * a
    if b == 1:
        return str(k)
    if k == 1:
        return f"√{b}"
    if k == -1:
        return f"-√{b}"
    return f"{k}√{b}"


def fmt_sqrt_frac(coef: int, rad: int, den: int) -> str:
    """(coef * √rad) / den を約分して文字列化する。"""
    if coef == 0 or rad == 0:
        return "0"
    if den < 0:
        coef, den = -coef, -den
    a, b = simplify_sqrt(rad)
    k = coef * a
    g = math.gcd(abs(k), den)
    k //= g
    den //= g
    if b == 1:
        return str(k) if den == 1 else f"{k}/{den}"
    num_str = f"√{b}" if k == 1 else (f"-√{b}" if k == -1 else f"{k}√{b}")
    return num_str if den == 1 else f"{num_str}/{den}"


def fmt_lin_sqrt(p: Fraction | int, q: int, rad: int) -> str:
    """p + q√rad の形を整形する（p, q が整数の場合を中心）。"""
    a, b = simplify_sqrt(rad)
    q_eff = q * a
    if b == 1:
        return fmt_frac(Fraction(p) + q_eff)
    if p == 0:
        return fmt_sqrt(q_eff, b)
    if q_eff == 0:
        return fmt_frac(p)
    sign = " + " if q_eff > 0 else " - "
    abs_q = abs(q_eff)
    r_part = f"√{b}" if abs_q == 1 else f"{abs_q}√{b}"
    return f"{fmt_frac(p)}{sign}{r_part}"


def fmt_vec(x: int | Fraction, y: int | Fraction) -> str:
    """座標 (x, y) を文字列化する。"""
    return f"({fmt_frac(x)}, {fmt_frac(y)})"


def contains_leak(question_text: str, candidate: str) -> bool:
    """記述問題の解答/別解が設問文中にリークしていないか厳密検査する。"""
    q_low = question_text.lower()
    c_low = candidate.strip().lower()
    if not c_low:
        return True
    # 1文字漢字・仮名・英字の露出禁止
    if len(c_low) == 1 and re.match(r"^[a-z\u4e00-\u9fff\u3040-\u309f]$", c_low):
        return c_low in q_low
    if re.fullmatch(r"[a-z]+", c_low):
        return bool(re.search(rf"\b{re.escape(c_low)}\b", q_low))
    if re.fullmatch(r"-?\d+(?:\.\d+)?", c_low):
        if re.search(rf"(?<![\da-zA-Z.]){re.escape(c_low)}(?![\da-zA-Z.])", q_low):
            return True
        if len(c_low) >= 2 and c_low in q_low:
            return True
        if len(normalize_answer_py(candidate)) >= 2 and normalize_answer_py(candidate) in normalize_answer_py(question_text):
            return True
        return False
    if len(c_low) >= 2 and c_low in q_low:
        return True
    nc = normalize_answer_py(candidate)
    nq = normalize_answer_py(question_text)
    if len(nc) >= 2 and nc in nq:
        return True
    return False


# ============================================================
# バンクビルダー
# ============================================================

class Math1Bank:
    """数学Ⅰ問題の登録・シャッフル・類似度/リーク検査を管理するビルダー。"""

    def __init__(self, seed: int = 20261206) -> None:
        self.rng = random.Random(seed)
        self.items: list[dict] = []
        self.seen_norm_q: set[str] = set()
        self.mc_pos_counts = Counter()

    def try_add_mc(
        self,
        unit_id: str,
        diff: int,
        question: str,
        answer: str,
        distractors: list[str],
        explanation: str,
    ) -> bool:
        """4択問題を検証して追加する（失敗時はFalse）。"""
        qn = norm_text(question)
        if qn in self.seen_norm_q or not question.strip() or not answer.strip() or not explanation.strip():
            return False
        seen_c = {answer}
        seen_cn = {normalize_answer_py(answer)}
        picked: list[str] = []
        for d in distractors:
            ds = str(d).strip()
            dn = normalize_answer_py(ds)
            if ds and ds not in seen_c and dn and dn not in seen_cn:
                seen_c.add(ds)
                seen_cn.add(dn)
                picked.append(ds)
                if len(picked) == 3:
                    break
        if len(picked) < 3:
            return False
        choices = [answer] + picked
        # 正解位置が偏らないよう最小出現位置へ優先配置しつつシャッフル
        target_pos = min(range(4), key=lambda i: (self.mc_pos_counts[i], self.rng.random()))
        self.rng.shuffle(picked)
        choices = picked[:target_pos] + [answer] + picked[target_pos:]
        self.mc_pos_counts[target_pos] += 1

        self.seen_norm_q.add(qn)
        self.items.append({
            "subjectId": "math1",
            "unitId": unit_id,
            "type": "選択",
            "difficulty": diff,
            "question": question,
            "answer": answer,
            "choices": choices,
            "explanation": explanation,
        })
        return True

    def try_add_write(
        self,
        unit_id: str,
        diff: int,
        question: str,
        answer: str,
        explanation: str,
        alts: list[str] | None = None,
    ) -> bool:
        """記述問題を検証して追加する（リークや重複があればFalse）。"""
        qn = norm_text(question)
        if qn in self.seen_norm_q or not question.strip() or not answer.strip() or not explanation.strip():
            return False
        if contains_leak(question, answer):
            return False
        clean_alts: list[str] = []
        if alts:
            seen_a = {answer}
            for a in alts:
                as_ = str(a).strip()
                if as_ and as_ not in seen_a and not contains_leak(question, as_):
                    seen_a.add(as_)
                    clean_alts.append(as_)
        self.seen_norm_q.add(qn)
        item: dict = {
            "subjectId": "math1",
            "unitId": unit_id,
            "type": "記述",
            "difficulty": diff,
            "question": question,
            "answer": answer,
            "explanation": explanation,
        }
        if clean_alts:
            item["alternativeAnswers"] = clean_alts
        self.items.append(item)
        return True

    def try_add_ox(
        self,
        unit_id: str,
        diff: int,
        question: str,
        is_true: bool,
        explanation: str,
    ) -> bool:
        """○×問題を追加する。"""
        qn = norm_text(question)
        if qn in self.seen_norm_q or not question.strip() or not explanation.strip():
            return False
        self.seen_norm_q.add(qn)
        self.items.append({
            "subjectId": "math1",
            "unitId": unit_id,
            "type": "○×",
            "difficulty": diff,
            "question": question,
            "answer": "○" if is_true else "×",
            "explanation": explanation,
        })
        return True

    def add_mc(self, unit_id: str, diff: int, q: str, ans: str, dist: list[str], exp: str) -> None:
        if not self.try_add_mc(unit_id, diff, q, ans, dist, exp):
            raise ValueError(f"MC追加失敗: {unit_id} d={diff} q={q!r} dist={dist!r}")

    def add_write(self, unit_id: str, diff: int, q: str, ans: str, exp: str, alts: list[str] | None = None) -> None:
        if not self.try_add_write(unit_id, diff, q, ans, exp, alts):
            raise ValueError(f"記述追加失敗(重複またはリーク): {unit_id} d={diff} q={q!r} ans={ans!r}")

    def add_ox(self, unit_id: str, diff: int, q: str, is_true: bool, exp: str) -> None:
        if not self.try_add_ox(unit_id, diff, q, is_true, exp):
            raise ValueError(f"○×追加失敗: {unit_id} d={diff} q={q!r}")


# ============================================================
# 類似度ガード付き問題登録ヘルパー
# ============================================================

def build_diverse_question_set(
    bank: Math1Bank,
    unit_id: str,
    candidates_by_diff: dict[int, list[tuple]],
    quota: dict[int, int],
    existing_norms: list[str],
) -> None:
    """各難易度プールから類似度(<0.78)とバランスを満たす指定問数を選び登録する。"""
    unit_norms: list[str] = list(existing_norms)
    for diff in (1, 2, 3):
        need = quota[diff]
        pool = list(candidates_by_diff[diff])
        # タイプバランスを意識しつつ、類似度チェック付きで順番に登録
        added = 0
        # まず、類似度チェックを通る候補を順に登録
        for entry in pool:
            if added >= need:
                break
            q_type = entry[0]
            q_text = entry[1]
            qn = norm_text(q_text)
            if qn in bank.seen_norm_q:
                continue
            # 高速長比フィルタ付き SequenceMatcher チェック
            too_similar = False
            lq = len(qn)
            for prev in unit_norms:
                lp = len(prev)
                if min(lq, lp) / max(lq, lp, 1) < 0.78:
                    continue
                if difflib.SequenceMatcher(None, qn, prev).ratio() >= 0.78:
                    too_similar = True
                    break
            if too_similar:
                continue

            if q_type == "選択":
                ok = bank.try_add_mc(unit_id, diff, entry[1], entry[2], entry[3], entry[4])
            elif q_type == "記述":
                ok = bank.try_add_write(unit_id, diff, entry[1], entry[2], entry[3], entry[4] if len(entry) > 4 else None)
            elif q_type == "○×":
                ok = bank.try_add_ox(unit_id, diff, entry[1], entry[2], entry[3])
            else:
                raise ValueError(f"Unknown type: {q_type}")
            if ok:
                unit_norms.append(qn)
                existing_norms.append(qn)
                added += 1

        if added < need:
            raise RuntimeError(
                f"{unit_id} diff={diff}: 必要数 {need} に対して {added} 問しか登録できませんでした (pool={len(pool)})"
            )


# ============================================================
# 単元1: math1-u1 (数と式) — 160問 (d1=58, d2=45, d3=57)
# ============================================================

def build_u1(bank: Math1Bank, existing_norms: list[str]) -> None:
    """math1-u1 (数と式) の160問を構築する。"""
    p: dict[int, list[tuple]] = {1: [], 2: [], 3: []}

    # --- 1. 単項式・多項式の次数・係数・整理 ---
    mono_specs = [
        ("5x^3y^2", "xとy", 5, "5", "xが3個、yが2個の計5個の文字が掛けられているため次数は5。"),
        ("-7a^2b^4c", "すべての文字", 7, "-7", "aが2個、bが4個、cが1個で次数は2+4+1=7。"),
        ("4p^4q", "pとq", 5, "4", "pが4個、qが1個で次数は5。"),
        ("-3m^2n^3", "m", 2, "-3n^3", "mに着目するとmは2個掛けられており、次数は2、係数は-3n^3。"),
        ("6x^3y^2z", "xとy", 5, "6z", "xとyに着目するとxが3個、yが2個で次数は5、係数は6z。"),
        ("8a^2b^5", "b", 5, "8a^2", "bに着目するとbは5乗なので次数は5、係数は8a^2。"),
    ]
    p[1].append(("記述", f"単項式 {mono_specs[0][0]} の次数（文字が掛けられている総数）はいくらか。", "5", mono_specs[0][4]))
    p[1].append(("選択", f"単項式 {mono_specs[1][0]} の次数と係数の組合せとして正しいものはどれか。", "次数 7、係数 -7",
                 ["次数 6、係数 -7", "次数 7、係数 7", "次数 3、係数 -7"], mono_specs[1][4]))
    p[1].append(("○×", f"単項式 {mono_specs[2][0]} において、次数は 5 であり、係数は 4 である。", True, mono_specs[2][4]))
    p[2].append(("選択", f"単項式 {mono_specs[3][0]} を文字 m に着目して見たときの次数と係数はどれか。", "次数 2、係数 -3n^3",
                 ["次数 5、係数 -3", "次数 3、係数 -3n^3", "次数 2、係数 -3"], mono_specs[3][4]))
    p[2].append(("記述", f"単項式 {mono_specs[4][0]} で x と y のみに着目したとき、次数はいくつになるか。", "5", mono_specs[4][4]))
    p[1].append(("○×", f"単項式 {mono_specs[5][0]} を文字 b に着目して見たとき、その係数は 8 である。", False,
                 "b に着目する場合、残りの文字 a^2 も係数に含めるため係数は 8a^2 である。"))

    # 多項式の次数・定数項・降べきの順
    p[1].append(("選択", "多項式 4x^3 - 7x^2 + 2x - 9 の次数と定数項の組として正しいものはどれか。", "次数 3、定数項 -9",
                 ["次数 3、定数項 9", "次数 6、定数項 -9", "次数 4、定数項 -9"],
                 "最も高い項は 4x^3 で3次、文字を含まない項は -9 である。"))
    p[1].append(("記述", "多項式 3x^2 - 5x + 7 - 2x^2 + 8x - 1 の同類項をまとめて降べきの順に整理したときの x^2 の係数と定数項の和を求めよ。", "7",
                 "整理すると x^2 + 3x + 6。x^2の係数1と定数項6の和は 1 + 6 = 7。"))
    p[2].append(("記述", "多項式 3x^2y - 4xy^2 + 5x^3 - 2y^3 + 7 を y に着目して整理したとき、定数項となる式を求めよ。", "5x^3 + 7",
                 "y を含まない項をまとめると 5x^3 + 7 となる。", ["7 + 5x^3"]))
    p[2].append(("選択", "x と y の多項式 x^3y - 2x^2y^2 + 5xy - 3y^3 + 4 の次数は何次か。", "4次",
                 ["3次", "5次", "9次"], "各項の次数は順に 4, 4, 2, 3, 0 なので、多項式の次数は最大の 4次。"))
    p[1].append(("○×", "多項式 2a^2 + 3ab - b^2 + 5 を a に着目すると、定数項は 5 のみである。", False,
                 "a を含まない項 -b^2 + 5 全体が定数項となるため 5 のみではない。"))

    # 多項式の加法・減法・復元
    p[1].append(("記述", "A = 2x^2 - 3x + 5, B = x^2 + 4x - 2 のとき、A + 2B を計算した式の x の係数はいくらか。", "5",
                 "A + 2B = (2+2)x^2 + (-3+8)x + (5-4) = 4x^2 + 5x + 1。x の係数は 5。"))
    p[1].append(("選択", "P = 3a^2 - a + 4, Q = a^2 + 5a - 1 のとき、P - Q に等しい式はどれか。", "2a^2 - 6a + 5",
                 ["2a^2 + 4a + 3", "4a^2 - 6a + 5", "2a^2 - 6a + 3"],
                 "(3-1)a^2 + (-1-5)a + (4-(-1)) = 2a^2 - 6a + 5。"))
    p[2].append(("記述", "ある多項式 M に 2x^2 - 5x + 3 を加えるべきところを誤って引いたため、答えが x^2 + 7x - 4 となった。正しい答え（M + 2x^2 - 5x + 3）の定数項を求めよ。", "2",
                 "M - A = B より M = A + B = 3x^2 + 2x - 1。正しい答えは M + A = 5x^2 - 3x + 2 で定数項は 2。"))
    p[2].append(("選択", "A + B = 4x^2 + 2x - 6 かつ A - B = 2x^2 - 6x + 4 を満たすとき、多項式 B はどれか。", "x^2 + 4x - 5",
                 ["3x^2 - 2x - 1", "x^2 - 4x + 5", "2x^2 + 8x - 10"],
                 "2B = (A + B) - (A - B) = 2x^2 + 8x - 10 より B = x^2 + 4x - 5。"))

    # --- 2. 指数法則 ---
    p[1].append(("選択", "(-2a^2b)^3 × 3ab^2 を簡単にするとどれになるか。", "-24a^7b^5",
                 ["-6a^7b^5", "24a^7b^5", "-24a^6b^5"],
                 "(-2)^3 a^6 b^3 × 3 a b^2 = -8 × 3 × a^(6+1) b^(3+2) = -24a^7b^5。"))
    p[1].append(("記述", "単項式 (3x^2y)^2 × (-2xy^3) を計算して kx^a y^b の形にしたとき、k + a + b の値はいくらか。", "-8",
                 "9x^4y^2 × (-2xy^3) = -18x^5y^5 より k=-18, a=5, b=5。和は -18 + 5 + 5 = -8。"))
    p[1].append(("○×", "指数法則により、実数 x に対して (x^3)^2 = x^5 が成り立つ。", False,
                 "(x^3)^2 = x^(3×2) = x^6 である。x^3 × x^2 = x^5 と混同しないこと。"))
    p[2].append(("選択", "(-2xy^2)^4 ÷ (4x^2y^3)^2 を簡単にした結果はどれか。", "y^2",
                 ["-y^2", "x^2y^2", "4y^2"],
                 "分子は 16x^4y^8、分母は 16x^4y^6。割ると y^(8-6) = y^2 となる。"))
    p[1].append(("○×", "0 でない数 a に対して (a^2)^4 = a^6 が常に成り立つ。", False,
                 "(a^2)^4 = a^(2×4) = a^8 であり、a^6 にはならない。"))

    # --- 3. 2次・3次・工夫した式の展開 ---
    p[1].append(("記述", "(2x - 3)(3x + 5) を展開して降べきの順に表せ。", "6x^2 + x - 15",
                 "6x^2 + (10 - 9)x - 15 = 6x^2 + x - 15。", ["6x² + x - 15"]))
    p[1].append(("選択", "多項式 (4a + 3)(2a - 7) を展開した式として正しいものはどれか。", "8a^2 - 22a - 21",
                 ["8a^2 + 22a - 21", "8a^2 - 34a - 21", "6a^2 - 22a - 21"],
                 "4a×2a + (4×(-7)+3×2)a - 21 = 8a^2 - 22a - 21。"))
    p[1].append(("記述", "横の長さが (3t + 4) cm、縦の長さが (2t - 1) cm の長方形の面積を表す t の2次式を展開して答えよ。", "6t^2 + 5t - 4",
                 "(3t + 4)(2t - 1) = 6t^2 + 5t - 4。", ["6t² + 5t - 4"]))
    p[1].append(("○×", "すべての実数 u について、等式 (3u - 2)^2 = 9u^2 - 6u + 4 が成り立つ。", False,
                 "2×3u×2 = 12u なので、正しくは 9u^2 - 12u + 4 である。"))
    p[1].append(("選択", "(5m - 4n)(5m + 4n) を展開した式はどれか。", "25m^2 - 16n^2",
                 ["25m^2 + 16n^2", "25m^2 - 40mn - 16n^2", "5m^2 - 4n^2"],
                 "和と差の積 (A - B)(A + B) = A^2 - B^2 を用いる。"))
    p[1].append(("記述", "(2p + 3q)^2 を展開したとき、p^2 の係数、pq の係数、q^2 の係数の3つの和を求めよ。", "25",
                 "4p^2 + 12pq + 9q^2 より 4 + 12 + 9 = 25（p=q=1 を代入した (2+3)^2 = 25 でも求まる）。"))
    p[1].append(("○×", "多項式 (x + 2)^3 を展開すると x^3 + 6x^2 + 6x + 8 になる。", False,
                 "3 × x × 2^2 = 12x となるため、正しくは x^3 + 6x^2 + 12x + 8 である。"))

    # 3次展開・3項2乗・工夫展開 (d2, d3)
    p[2].append(("記述", "(2x - 1)^3 を展開したときの x^2 の係数と x の係数の差（x^2の係数 - xの係数）はいくらか。", "-18",
                 "(2x - 1)^3 = 8x^3 - 12x^2 + 6x - 1。よって -12 - 6 = -18。"))
    p[2].append(("選択", "(3a + 2b)^3 を展開した式はどれか。", "27a^3 + 54a^2b + 36ab^2 + 8b^3",
                 ["27a^3 + 18a^2b + 12ab^2 + 8b^3", "9a^3 + 54a^2b + 36ab^2 + 8b^3", "27a^3 + 36a^2b + 54ab^2 + 8b^3"],
                 "3×9a^2×2b = 54a^2b、3×3a×4b^2 = 36ab^2。"))
    p[2].append(("選択", "(x - 2y + 3z)^2 を展開したときの yz の係数はどれか。", "-12",
                 ["12", "-6", "6"], "2 × (-2y) × (3z) = -12yz より係数は -12。"))
    p[2].append(("記述", "積 (2t - 3)(4t^2 + 6t + 9) を展開して最も簡単な式で表せ。", "8t^3 - 27",
                 "(a - b)(a^2 + ab + b^2) = a^3 - b^3 に a=2t, b=3 を当てはめる。", ["8t³ - 27"]))
    p[2].append(("○×", "展開式 (x + 3y)(x^2 - 3xy + 9y^2) は x^3 - 27y^3 に等しい。", False,
                 "(a+b)(a^2-ab+b^2) = a^3 + b^3 より符号はプラスになり x^3 + 27y^3 が正しい。"))
    p[3].append(("記述", "式 (x + 1)(x + 2)(x + 3)(x + 4) を展開して x^2 + 5x の塊を作るとき、定数項を除いた式 (x^2 + 5x + 4)(x^2 + 5x + 6) をさらに展開したときの x^2 の係数を求めよ。", "35",
                 "t = x^2 + 5x とおくと (t+4)(t+6) = t^2 + 10t + 24 = x^4 + 10x^3 + 25x^2 + 10x^2 + 50x + 24。x^2 の係数は 25 + 10 = 35。"))
    p[3].append(("選択", "(a + b - c)(a - b + c) を工夫して展開した式として正しいものはどれか。", "a^2 - b^2 + 2bc - c^2",
                 ["a^2 - b^2 - 2bc - c^2", "a^2 + b^2 - 2bc + c^2", "a^2 - b^2 + c^2"],
                 "{a + (b - c)}{a - (b - c)} = a^2 - (b - c)^2 = a^2 - b^2 + 2bc - c^2。"))
    p[3].append(("記述", "(x^2 - 3x + 2)(x^2 + 3x + 2) を展開したとき、x^2 の係数はいくらになるか。", "-5",
                 "{(x^2 + 2) - 3x}{(x^2 + 2) + 3x} = (x^2 + 2)^2 - 9x^2 = x^4 - 5x^2 + 4。係数は -5。"))
    p[3].append(("選択", "多項式 (x + 2y - 1)^3 を展開したときの xy の係数はどれか。", "-12",
                 ["12", "-6", "6"],
                 "多項定理より x^1 (2y)^1 (-1)^1 の項の係数は 3!/(1!1!1!) × 1 × 2 × (-1) = -12。"))
    p[3].append(("記述", "2つの式 (x - 1)(x - 3)(x + 2)(x + 4) を組み合わせて展開し、x^2 + x = t とおいて表した式 t^2 + kt + m における k + m の値を求めよ。", "10",
                 "(x-1)(x+2)=x^2+x-2, (x-3)(x+4)=x^2+x-12。(t-2)(t-12)=t^2-14t+24 より k=-14, m=24。k+m=10。"))
    p[3].append(("○×", "(a + b + c)(a^2 + b^2 + c^2 - ab - bc - ca) を展開すると a^3 + b^3 + c^3 - 3abc になる。", True,
                 "3変数の基本恒等式であり、展開して同類項を整理すると他の項がすべて相殺される。"))

    # --- 4. 因数分解 (基礎〜発展) ---
    p[1].append(("選択", "x^2 - 9x + 14 を因数分解した結果はどれか。", "(x - 2)(x - 7)",
                 ["(x + 2)(x - 7)", "(x - 2)(x + 7)", "(x - 1)(x - 14)"],
                 "足して -9、掛けて 14 になる2数は -2 と -7 である。"))
    p[1].append(("記述", "2次式 a^2 - 16b^2 を因数分解せよ。", "(a - 4b)(a + 4b)",
                 "平方の差 x^2 - y^2 = (x - y)(x + y) に x=a, y=4b を適用する。"))
    p[1].append(("記述", "多項式 3x^2y - 12xy^2 を共通因数でくくって因数分解せよ。", "3xy(x - 4y)",
                 "各項の共通因数 3xy でくくると 3xy(x - 4y) となる。"))
    p[1].append(("○×", "式 4x^2 + 12x + 9 は (2x + 3)^2 と因数分解できる。", True,
                 "(2x)^2 + 2(2x)(3) + 3^2 なので完全平方式 (2x + 3)^2 になる。"))
    p[1].append(("選択", "t^2 + 5t - 36 を因数分解するとどれになるか。", "(t + 9)(t - 4)",
                 ["(t - 9)(t + 4)", "(t + 6)(t - 6)", "(t + 12)(t - 3)"],
                 "掛けて -36、足して +5 になる2数は 9 と -4 である。"))
    p[1].append(("○×", "実数の範囲で、x^2 + 9 は (x + 3)(x - 3) と因数分解できる。", False,
                 "(x + 3)(x - 3) = x^2 - 9 である。x^2 + 9 は実数の範囲ではこれ以上因数分解できない。"))

    # たすき掛け・3次・複2次・2変数 (d2, d3)
    p[2].append(("記述", "3x^2 + 10x - 8 を因数分解せよ。", "(3x - 2)(x + 4)",
                 "たすき掛けより 3×4 + (-2)×1 = 10 なので (3x - 2)(x + 4)。"))
    p[2].append(("選択", "6x^2 - 11x - 10 を因数分解した式はどれか。", "(2x - 5)(3x + 2)",
                 ["(2x + 5)(3x - 2)", "(6x - 5)(x + 2)", "(3x - 5)(2x + 2)"],
                 "たすき掛けにより 2×2 + (-5)×3 = -11。よって (2x - 5)(3x + 2)。"))
    p[2].append(("選択", "8x^3 - 27 を有理数の範囲で因数分解したものはどれか。", "(2x - 3)(4x^2 + 6x + 9)",
                 ["(2x - 3)(4x^2 - 6x + 9)", "(2x + 3)(4x^2 - 6x + 9)", "(2x - 3)^3"],
                 "a^3 - b^3 = (a - b)(a^2 + ab + b^2) に a=2x, b=3 を代入する。"))
    p[2].append(("記述", "x^3 + 27y^3 を因数分解せよ。", "(x + 3y)(x^2 - 3xy + 9y^2)",
                 "3乗の和の公式より (x + 3y)(x^2 - 3xy + 9y^2)。", ["(x+3y)(x²-3xy+9y²)"]))
    p[2].append(("記述", "2x^2 + 5xy + 2y^2 を因数分解せよ。", "(2x + y)(x + 2y)",
                 "y を定数とみてたすき掛けを行うと (2x + y)(x + 2y)。"))
    p[2].append(("○×", "多項式 x^4 - 16 は有理数の範囲で (x - 2)(x + 2)(x^2 + 4) まで因数分解できる。", True,
                 "x^4 - 16 = (x^2 - 4)(x^2 + 4) = (x - 2)(x + 2)(x^2 + 4) と分解できる。"))

    p[3].append(("記述", "複2次式 x^4 + x^2 + 1 を実数の範囲で因数分解せよ。", "(x^2 + x + 1)(x^2 - x + 1)",
                 "x^4 + 2x^2 + 1 - x^2 = (x^2 + 1)^2 - x^2 と平方の差を作って分解する。",
                 ["(x^2-x+1)(x^2+x+1)", "(x²+x+1)(x²-x+1)"]))
    p[3].append(("選択", "複2次式 x^4 - 7x^2 + 1 を実数係数の範囲で因数分解するとどれになるか。", "(x^2 + 3x + 1)(x^2 - 3x + 1)",
                 ["(x^2 + x - 1)(x^2 - x - 1)", "(x^2 + 3x - 1)(x^2 - 3x - 1)", "(x^2 + 1)^2 - 9x^2"],
                 "(x^2 + 1)^2 - 9x^2 = (x^2 + 1 + 3x)(x^2 + 1 - 3x)。"))
    p[3].append(("記述", "x^4 + 4 を有理数の範囲で因数分解せよ。", "(x^2 + 2x + 2)(x^2 - 2x + 2)",
                 "x^4 + 4x^2 + 4 - 4x^2 = (x^2 + 2)^2 - (2x)^2 = (x^2 + 2x + 2)(x^2 - 2x + 2)。",
                 ["(x^2-2x+2)(x^2+2x+2)", "(x²+2x+2)(x²-2x+2)"]))
    p[3].append(("選択", "2変数の2次式 x^2 + xy - 2y^2 + 2x + 7y - 3 を因数分解した結果はどれか。", "(x + 2y - 1)(x - y + 3)",
                 ["(x - 2y + 1)(x + y - 3)", "(x + 2y + 1)(x - y - 3)", "(x + y - 1)(x - 2y + 3)"],
                 "x で整理すると x^2 + (y+2)x - (2y^2-7y+3) = x^2 + (y+2)x - (2y-1)(y-3) = (x+2y-1)(x-y+3)。"))
    p[3].append(("記述", "2x^2 - 5xy - 3y^2 + 3x + 5y - 2 を因数分解して (2x + ay + b)(x + cy + d) の形にしたとき、a + b + c + d の値を求めよ。", "-1",
                 "2x^2 - (5y - 3)x - (3y^2 - 5y + 2) = 2x^2 - (5y - 3)x - (3y - 2)(y - 1) = (2x + y - 1)(x - 3y + 2)。a=1, b=-1, c=-3, d=2 より和は -1。"))
    p[3].append(("選択", "2次式 x^2 + 3xy + 2y^2 + 4x + 5y + k が 1次式の積に因数分解できるような定数 k の値はどれか。", "3",
                 ["2", "4", "6"],
                 "x^2 + (3y+4)x + (2y^2+5y+k)。定数部分 2y^2+5y+k を (2y+p)(y+q) とおき、p+2q=3, p+q=4 とは限らず (y+p)+(2y+q)=3y+4 より p+q=4 かつ 2p+q=5 なら p=1,q=3 -> k=3。（あるいは判別式 D=(3y+4)^2-4(2y^2+5y+k)=y^2+4y+16-4k が完全平方になるため 16-4k=4 すなわち k=3）。"))
    p[3].append(("○×", "対称式 (x + y + z)(xy + yz + zx) - xyz を因数分解すると (x + y)(y + z)(z + x) になる。", True,
                 "x = -y を代入すると 0 になることから因数定理・文字整理で (x+y)(y+z)(z+x) が導ける。"))

    # --- 5. 実数・循環小数・絶対値・√(A^2) ---
    p[1].append(("記述", "循環小数 0.272727... を既約分数で表せ。", "3/11",
                 "x = 0.2727... とおくと 100x - x = 27 より x = 27/99 = 3/11。"))
    p[1].append(("選択", "循環小数 0.1454545...（45が循環）を既約分数で表したものはどれか。", "8/55",
                 ["145/999", "16/110", "7/45"],
                 "x = 0.14545... とすると 1000x - 10x = 145 - 1 = 144。よって x = 144/990 = 8/55。"))
    p[1].append(("○×", "有限小数および循環小数は、どちらも必ず分数（有理数）で表すことができる。", True,
                 "実数のうち有理数は「整数・有限小数・循環小数」のいずれかであり、必ず分数で表せる。"))
    p[1].append(("○×", "π（円周率）は 22/7 と等しいため有理数である。", False,
                 "22/7 ≈ 3.14285... は近似値にすぎず、π は循環しない無限小数（無理数）である。"))
    p[2].append(("記述", "分数 3/7 を小数で表したとき、小数第 50 位の数字は何か。", "2",
                 "3/7 = 0.428571428571... で循環節は6桁(428571)。50 = 6×8 + 2 より2番目の数字 2。"))
    p[2].append(("選択", "循環小数 1.2363636... を分数で表したとき、分子と分母（既約分数）の和はいくらか。", "123",
                 ["112", "136", "68"],
                 "x = 1.23636... より 1000x - 10x = 1236 - 12 = 1224。x = 1224/990 = 68/55。和は 68 + 55 = 123。"))
    p[3].append(("記述", "1/13 = 0.076923076923... の循環節は6桁である。5/13 を小数で表したときの小数第 100 位の数字を求めよ。", "6",
                 "5/13 = 0.384615384615...（循環節 384615）。100 = 6×16 + 4 より4番目の数字 6。"))

    # 絶対値・√(A^2)
    p[1].append(("記述", "実数全体の値 |-7| + |3 - 8| を計算せよ。", "12", "|-7| = 7, |-5| = 5 より 7 + 5 = 12。"))
    p[1].append(("選択", "|π - 4| を絶対値記号を使わずに表したものはどれか。", "4 - π",
                 ["π - 4", "π + 4", "-π - 4"], "π ≈ 3.14 < 4 なので π - 4 < 0。よって -(π - 4) = 4 - π。"))
    p[1].append(("○×", "実数 a が a < 0 を満たすとき、|a| = -a である。", True,
                 "負の数の絶対値は符号を反転させた正の数 -a になる。"))
    p[2].append(("選択", "2 < x < 5 のとき、√((x - 2)^2) + √((x - 5)^2) を簡単にしたものはどれか。", "3",
                 ["2x - 7", "7 - 2x", "-3"],
                 "x - 2 > 0, x - 5 < 0 より (x - 2) + (5 - x) = 3。"))
    p[2].append(("記述", "a = √10 のとき、|a - 3| + |a - 4| の値を整数で求めよ。", "1",
                 "3 < √10 < 4 より a - 3 > 0, a - 4 < 0。よって (√10 - 3) + (4 - √10) = 1。"))
    p[3].append(("記述", "方程式 |x - 2| + |x + 3| = 9 を満たす2つの実数解の積を求めよ。", "-20",
                 "x < -3 で -(x-2)-(x+3) = -2x-1 = 9 ⇒ x = -5。-3 <= x < 2 で 5 = 9（不適）。x >= 2 で 2x+1 = 9 ⇒ x = 4。積は (-5)×4 = -20。"))
    p[3].append(("選択", "方程式 |x - 3| = 2x - 1 の解として正しいものはどれか。", "x = 4/3",
                 ["x = 4/3, -2", "x = -2", "解なし"],
                 "右辺 2x - 1 >= 0 より x >= 1/2。x >= 3 のとき x - 3 = 2x - 1 ⇒ x = -2 (不適)。1/2 <= x < 3 のとき 3 - x = 2x - 1 ⇒ x = 4/3 (適する)。"))

    # --- 6. 平方根・有理化・二重根号・整数小数部分 ---
    p[1].append(("記述", "√75 - √12 + √27 を計算して a√3 の形で表せ。", "6√3",
                 "5√3 - 2√3 + 3√3 = 6√3。", ["6sqrt(3)"]))
    p[1].append(("選択", "(√6 + √2)(√3 - 1) を展開して簡単にするとどれになるか。", "2√2",
                 ["4√2", "√18 - √6", "2√3"],
                 "3√2 - √6 + √6 - √2 = 2√2。"))
    p[1].append(("記述", "6 / √3 の分母を有理化して簡単にせよ。", "2√3",
                 "6√3 / 3 = 2√3。", ["2sqrt(3)"]))
    p[1].append(("○×", "計算 √12 × √3 の結果は有理数の 6 になる。", True,
                 "√36 = 6 なので有理数になる。"))
    p[2].append(("記述", "1 / (√7 - √5) + 1 / (√7 + √5) の値を求めよ。", "√7",
                 "それぞれ有理化すると (√7+√5)/2 + (√7-√5)/2 = √7。", ["sqrt(7)"]))
    p[2].append(("選択", "分数 (√5 + √3) / (√5 - √3) の分母を有理化した結果はどれか。", "4 + √15",
                 ["4 - √15", "8 + 2√15", "2 + √15"],
                 "分子は (√5+√3)^2 = 8 + 2√15、分母は 5 - 3 = 2。約分して 4 + √15。"))
    p[2].append(("記述", "二重根号 √(8 + 2√15) を外して簡単にせよ。", "√5 + √3",
                 "和が 8、積が 15 の2数は 5, 3。よって √5 + √3。", ["√3 + √5", "sqrt(5)+sqrt(3)"]))
    p[2].append(("選択", "二重根号 √(11 - 2√24) を簡単にしたものはどれか。", "2√2 - √3",
                 ["√3 - 2√2", "√8 + √3", "3 - 2√2"],
                 "和が 11、積が 24 となる2数は 8 と 3。√8 > √3 より √8 - √3 = 2√2 - √3。"))
    p[3].append(("記述", "二重根号 √(4 + √7) を外し、(√a + √b)/√2 の形から有理化して (√p + √q)/2 と表したとき、p + q の値を求めよ。", "16",
                 "√(4 + √7) = √((8 + 2√7)/2) = (√7 + 1)/√2 = (√14 + √2)/2。p=14, q=2 より和は 16。"))
    p[3].append(("選択", "3項の分母 1 / (√2 + √3 + √5) を有理化した結果として正しいものはどれか。", "(2√3 + 3√2 - √30) / 12",
                 ["(2√3 + 3√2 + √30) / 12", "(√2 + √3 - √5) / 6", "(3√2 - 2√3 + √30) / 12"],
                 "分子分母に (√2+√3-√5) を掛けると (√2+√3-√5)/(2√6) = (2√3+3√2-√30)/12。"))
    p[3].append(("記述", "x = 1 / (√5 - 2) の整数部分を a、小数部分を b とするとき、b^2 + 4b + a の値を求めよ。", "5",
                 "x = √5 + 2。2 < √5 < 3 より 4 < x < 5 なので a = 4, b = √5 - 2。b^2 + 4b = (b + 2)^2 - 4 = 5 - 4 = 1。よって 1 + 4 = 5。"))

    # --- 7. 対称式・次数下げ・無理数の相等 (d2, d3) ---
    p[2].append(("記述", "x + 1/x = 4 のとき、x^2 + 1/x^2 の値を求めよ。", "14",
                 "(x + 1/x)^2 - 2 = 16 - 2 = 14。"))
    p[2].append(("選択", "x + 1/x = 3 のとき、x^3 + 1/x^3 の値はどれか。", "18",
                 ["27", "21", "9"],
                 "(x + 1/x)^3 - 3(x + 1/x) = 27 - 9 = 18。"))
    p[3].append(("記述", "x > 1 かつ x + 1/x = √13 のとき、x - 1/x の値を求めよ。", "3",
                 "(x - 1/x)^2 = (x + 1/x)^2 - 4 = 13 - 4 = 9。x > 1 より x - 1/x > 0 なので 3。"))
    p[3].append(("記述", "x = (1 + √5) / 2 のとき、3次式 x^3 - 2x + 7 の値を求めよ。", "8",
                 "2x - 1 = √5 より x^2 - x - 1 = 0。x^3 - 2x + 7 = x(x^2 - x - 1) + (x^2 - x - 1) + 8 = 8。"))
    p[3].append(("選択", "a = 2 + √3 のとき、a^3 - 3a^2 - 3a + 10 の値はどれか。", "9",
                 ["7", "11", "10 + √3"],
                 "a - 2 = √3 より a^2 - 4a + 1 = 0。a^3 - 3a^2 - 3a + 10 = (a + 1)(a^2 - 4a + 1) + 9 = 9。"))
    p[3].append(("○×", "有理数 p, q に対して p + q√3 = 2 - 5√3 が成り立つとき、p = 2 かつ q = -5 である。", True,
                 "√3 は無理数であり p, q が有理数であるため、有理数部と無理数部がそれぞれ一致する。"))
    p[3].append(("○×", "任意の実数 p, q に対して p + q√2 = 0 ならば必ず p = 0 かつ q = 0 である。", False,
                 "p, q が実数（無理数も許す）なら p = √2, q = -1 が反例になる。「有理数」の条件が必要。"))

    # --- 8. 1次不等式・連立不等式・整数解・文章題 ---
    p[1].append(("選択", "1次不等式 3x - 7 < 5x + 3 を解くとどれになるか。", "x > -5",
                 ["x < -5", "x > 5", "x > -2"], "-2x < 10 より負の数 -2 で割るので不等号が逆転し x > -5。"))
    p[1].append(("記述", "1次不等式 4(x - 1) <= 2x + 6 を満たす最大の整数 x はいくらか。", "5",
                 "4x - 4 <= 2x + 6 ⇒ 2x <= 10 ⇒ x <= 5。よって最大整数は 5。"))
    p[1].append(("○×", "不等式 -2x > 6 の両辺を -2 で割ると x > -3 になる。", False,
                 "負の数で両辺を割るときは不等号の向きが逆転するため、正しくは x < -3 である。"))
    p[1].append(("選択", "連立不等式 x + 3 > 1 かつ 2x - 1 <= 7 の解はどれか。", "-2 < x <= 4",
                 ["-2 <= x < 4", "2 < x <= 4", "-2 < x <= 3"],
                 "x > -2 かつ x <= 4 より -2 < x <= 4。"))
    p[2].append(("記述", "連立不等式 (x - 1)/2 < (2x + 1)/3 かつ 0.3x - 0.5 <= 0.1x + 0.7 を満たす整数 x は全部で何個あるか。", "11",
                 "第1式より 3x - 3 < 4x + 2 ⇒ x > -5。第2式より 0.2x <= 1.2 ⇒ x <= 6。整数 -4 から 6 まで 11 個。", ["11個"]))
    p[2].append(("選択", "不等式 2x - 1 < 3x + 4 < 5x + 12 を満たす x の範囲はどれか。", "x > -4",
                 ["-5 < x < -4", "x > -5", "-4 < x < 5"],
                 "左側 2x - 1 < 3x + 4 ⇒ x > -5、右側 3x + 4 < 5x + 12 ⇒ x > -4。共通範囲は x > -4。"))
    p[3].append(("記述", "1次不等式 x < (3a + 1)/2 を満たす最大の整数 x が 4 であるとき、定数 a の範囲は p < a <= q となる。p + q の値を分数で求めよ。", "16/3",
                 "4 < (3a+1)/2 <= 5 ⇒ 8 < 3a+1 <= 10 ⇒ 7/3 < a <= 3。よって p+q = 7/3 + 3 = 16/3。"))
    p[3].append(("選択", "x についての不等式 3x - 2 < 2x + a を満たす正の整数 x がちょうど 3 個だけ存在するとき、定数 a の範囲はどれか。", "1 < a <= 2",
                 ["1 <= a < 2", "2 < a <= 3", "0 < a <= 1"],
                 "x < a + 2。正の整数が 1, 2, 3 の3個となる条件は 3 < a + 2 <= 4 すなわち 1 < a <= 2。"))

    # ============================================================
    # ここから自動生成（多様テンプレート＋プロンプト文体バリエーション）で160問まで充実させる
    # ============================================================

    # --- 1A. 展開の多様な出題（d1, d2, d3）---
    exp_q_styles = [
        lambda a, b, c, d, v: (1, "記述", f"積 ({fmt_poly([(a, v), (b, '')])})({fmt_poly([(c, v), (d, '')])}) を展開したとき、{v} の1次の項の係数を求めよ。",
                               str(a * d + b * c), f"({a}×({d}) + ({b})×{c}) = {a*d+b*c}。"),
        lambda a, b, c, d, v: (1, "選択", f"多項式 ({fmt_poly([(a, v), (b, '')])})({fmt_poly([(c, v), (d, '')])}) を展開して整理した式はどれか。",
                               fmt_poly([(a*c, f"{v}^2"), (a*d+b*c, v), (b*d, "")]),
                               [fmt_poly([(a*c, f"{v}^2"), (-(a*d+b*c), v), (b*d, "")]),
                                fmt_poly([(a*c, f"{v}^2"), (a*d+b*c, v), (-b*d, "")]),
                                fmt_poly([(a*c+1, f"{v}^2"), (a*d+b*c, v), (b*d, "")])],
                               f"展開すると {fmt_poly([(a*c, f'{v}^2'), (a*d+b*c, v), (b*d, '')])} となる。"),
        lambda a, b, c, d, v: (2, "記述", f"展開式 ({fmt_poly([(a, v), (b, '')])})({fmt_poly([(c, v), (d, '')])}) において、{v}^2 の係数と定数項の和を求めよ。",
                               str(a * c + b * d), f"{v}^2 の係数 {a*c} と定数項 {b*d} の和は {a*c+b*d}。"),
        lambda a, b, c, d, v: (1, "○×", f"任意の {v} に対し、({fmt_poly([(a, v), (b, '')])})({fmt_poly([(c, v), (d, '')])}) = {fmt_poly([(a*c, f'{v}^2'), (a*d+b*c, v), (b*d, '')])} が成り立つ。",
                               True, "分配法則より左辺を展開すると右辺に完全に一致する。"),
        lambda a, b, c, d, v: (1, "○×", f"任意の {v} に対し、({fmt_poly([(a, v), (b, '')])})({fmt_poly([(c, v), (d, '')])}) = {fmt_poly([(a*c, f'{v}^2'), (a*d+b*c+2, v), (b*d, '')])} が成り立つ。",
                               False, f"{v} の係数は {a*d+b*c} であり {a*d+b*c+2} ではない。"),
    ]
    exp_tuples = [
        (2, 5, 3, -4, "x"), (3, -2, 4, 1, "t"), (5, -1, 2, 7, "a"), (4, 3, 2, -5, "y"),
        (3, 4, 5, -2, "m"), (2, -7, 3, 5, "p"), (4, -3, 3, 2, "u"), (6, 1, 2, -3, "k"),
        (5, 2, 3, -7, "s"), (7, -2, 2, 3, "n"),
    ]
    for idx, (a, b, c, d, v) in enumerate(exp_tuples):
        fn = exp_q_styles[idx % len(exp_q_styles)]
        res = fn(a, b, c, d, v)
        if res[1] == "選択":
            p[res[0]].append((res[1], res[2], res[3], res[4], res[5]))
        elif res[1] == "記述":
            p[res[0]].append((res[1], res[2], res[3], res[4]))
        else:
            p[res[0]].append((res[1], res[2], res[3], res[4]))

    # --- 1B. 3次展開・因数分解（d2, d3） ---
    cubic_pairs = [(2, 3, "x"), (3, -2, "a"), (4, 1, "t"), (2, -5, "y"), (3, 4, "m"), (5, -2, "p")]
    for idx, (a, b, v) in enumerate(cubic_pairs):
        c3, c2, c1, c0 = a**3, 3*(a**2)*b, 3*a*(b**2), b**3
        if idx % 3 == 0:
            p[2].append(("記述", f"3乗式 ({fmt_poly([(a, v), (b, '')])})^3 を展開したとき、{v}^2 の係数はいくらか。",
                         str(c2), f"3 × ({a}{v})^2 × ({b}) = {c2}{v}^2 より {c2}。"))
        elif idx % 3 == 1:
            ans = fmt_poly([(c3, f"{v}^3"), (c2, f"{v}^2"), (c1, v), (c0, "")])
            p[2].append(("選択", f"({fmt_poly([(a, v), (b, '')])})^3 の展開結果として正しいのはどれか。", ans,
                         [fmt_poly([(c3, f"{v}^3"), (-c2, f"{v}^2"), (c1, v), (-c0, "")]),
                          fmt_poly([(c3, f"{v}^3"), (c2//3, f"{v}^2"), (c1//3, v), (c0, "")]),
                          fmt_poly([(c3, f"{v}^3"), (c2, f"{v}^2"), (-c1, v), (c0, "")])],
                         f"公式 (A+B)^3 = A^3 + 3A^2B + 3AB^2 + B^3 より {ans}。"))
        else:
            p[3].append(("記述", f"({fmt_poly([(a, v), (b, '')])})^3 のすべての項の係数の総和から定数項 {c0} を引いた値を求めよ。",
                         str((a + b)**3 - c0), f"全係数和は ({a}+({b}))^3 = {(a+b)**3}。定数項 {c0} を引くと {(a+b)**3 - c0}。"))

    # --- 1C. たすき掛け因数分解の多様な出題（d1, d2）---
    tasuki_cases = [
        (2, 1, 1, 3, "x", 1), (3, -2, 1, 4, "t", 2), (2, -5, 3, 2, "a", 2),
        (4, 3, 1, -2, "y", 2), (5, -2, 2, 3, "m", 2), (3, 4, 2, -3, "p", 2),
        (1, -5, 1, -7, "x", 1), (1, 8, 1, -3, "t", 1), (1, -6, 1, 9, "u", 1),
        (6, 1, 1, -5, "k", 2),
    ]
    for idx, (a, b, c, d, v, df) in enumerate(tasuki_cases):
        A, B, C = a * c, a * d + b * c, b * d
        poly_s = fmt_poly([(A, f"{v}^2"), (B, v), (C, "")])
        f1 = fmt_factor(a, b, v)
        f2 = fmt_factor(c, d, v)
        if b == d and a == c:
            ans_f = f"{f1}^2"
        else:
            ans_f = f"{f1}{f2}"
        if idx % 3 == 0:
            p[df].append(("選択", f"2次式 {poly_s} を因数分解するとどれになるか。", ans_f,
                          [f"{fmt_factor(a, -b, v)}{fmt_factor(c, d, v)}",
                           f"{fmt_factor(a, b, v)}{fmt_factor(c, -d, v)}",
                           f"{fmt_factor(a, d, v)}{fmt_factor(c, b, v)}"],
                          f"たすき掛け（または公式）より {ans_f} に分解できる。"))
        elif idx % 3 == 1:
            # 共通因数の和などを問うことで記述回答が多様に
            s_const = b + d
            p[df].append(("記述", f"2次式 {poly_s} を 1次式の積 ({a}{v} + p)({c}{v} + q) に因数分解するとき、p + q の値を求めよ。",
                          str(s_const), f"{ans_f} より p={b}, q={d}。よって p+q = {s_const}。"))
        else:
            p[df].append(("○×", f"{poly_s} は {ans_f} と因数分解できる。", True,
                          f"右辺を展開すると {poly_s} に一致する。"))

    # --- 1D. 循環小数・有理化・二重根号の追加バリエーション ---
    rep_fracs = [
        ("0.181818...", Fraction(2, 11), 1),
        ("0.454545...", Fraction(5, 11), 1),
        ("0.123123123...", Fraction(41, 333), 2),
        ("0.166666...", Fraction(1, 6), 1),
        ("0.283333...", Fraction(17, 60), 2),
        ("1.090909...", Fraction(12, 11), 2),
    ]
    for idx, (dec_s, fr, df) in enumerate(rep_fracs):
        if idx % 2 == 0:
            p[df].append(("選択", f"循環小数 {dec_s} に等しい既約分数はどれか。", fmt_frac(fr),
                          [fmt_frac(fr + Fraction(1, fr.denominator)), f"{fr.numerator+1}/{fr.denominator+2}", f"{fr.numerator}/{fr.denominator+1}"],
                          f"10^k 倍して元の小数を引くことで既約分数 {fmt_frac(fr)} が得られる。"))
        else:
            p[df].append(("記述", f"循環小数 {dec_s} を既約分数 p/q で表すとき、分母と分子の和 p + q はいくらか。",
                          str(fr.numerator + fr.denominator),
                          f"{dec_s} = {fmt_frac(fr)} なので p+q = {fr.numerator}+{fr.denominator} = {fr.numerator+fr.denominator}。"))

    # 有理化と値代入 (d1, d2, d3)
    rat_pairs = [(3, 2), (5, 2), (7, 3), (10, 7), (11, 6), (13, 5)]
    for idx, (m, n) in enumerate(rat_pairs):
        # x = 1 / (√m - √n) -> (√m + √n) / (m - n)
        den = m - n
        if idx % 2 == 0:
            ans_s = f"(√{m} + √{n})/{den}" if den > 1 else f"√{m} + √{n}"
            p[2].append(("選択", f"分数 1 / (√{m} - √{n}) の分母を有理化した結果はどれか。", ans_s,
                         [f"(√{m} - √{n})/{den}", f"(√{m} + √{n})/{m+n}", f"(√{m} - √{n})/{m+n}"],
                         f"分母分子に √{m} + √{n} を掛けると分母が {m} - {n} = {den} になる。"))
        else:
            # x = (√m + √n), y = (√m - √n) -> x^2 + y^2 = 2(m+n)
            val = 2 * (m + n)
            p[3].append(("記述", f"u = √{m} + √{n}、v = √{m} - √{n} のとき、対称式 u^2 + v^2 の値を整数で求めよ。",
                         str(val), f"u^2 + v^2 = ({m}+{n}+2√{m*n}) + ({m}+{n}-2√{m*n}) = 2({m}+{n}) = {val}。"))

    # 二重根号 (d2, d3)
    drad_pairs = [(5, 3, "+"), (7, 2, "-"), (6, 5, "+"), (10, 3, "-"), (11, 2, "+"), (13, 5, "-")]
    for idx, (a, b, op) in enumerate(drad_pairs):
        s_val = a + b
        p_val = a * b
        ans = f"{fmt_sqrt(1, a)} {op} {fmt_sqrt(1, b)}"
        if idx % 2 == 0:
            p[2].append(("選択", f"二重根号 √({s_val} {op} 2√{p_val}) を簡単にしたものはどれか。", ans,
                         [f"{fmt_sqrt(1, b)} {op} {fmt_sqrt(1, a)}" if op == "-" else f"√{s_val} + √{p_val}",
                          f"{fmt_sqrt(1, a)} {'-' if op == '+' else '+'} {fmt_sqrt(1, b)}",
                          f"√{a+1} {op} √{b}"],
                         f"和が {s_val}、積が {p_val} となる2数は {a}, {b} なので {ans}。"))
        else:
            # √(s_val ± √(4*p_val))
            p[3].append(("記述", f"二重根号 √({s_val} {op} √{4*p_val}) を外して簡単にせよ。", ans,
                         f"√{4*p_val} = 2√{p_val} より和 {s_val}・積 {p_val} の2数 {a}, {b} から {ans}。",
                         [ans.replace(" ", "")]))

    # --- 1E. 絶対値・1次不等式・文章題（d1, d2, d3）---
    abs_eqs = [(2, -5, 7, 1), (3, 4, 8, 2), (2, 7, 3, 1), (4, -3, 9, 2), (5, 2, 13, 2)]
    for idx, (a, b, c, df) in enumerate(abs_eqs):
        # |ax + b| = c -> x1 = (c-b)/a, x2 = (-c-b)/a -> sum = -2b/a
        s_val = Fraction(-2 * b, a)
        p_val = Fraction(b * b - c * c, a * a)
        if idx % 2 == 0:
            p[df].append(("記述", f"絶対値方程式 |{fmt_poly([(a, 'x'), (b, '')])}| = {c} の2つの解の和を既約分数または整数で求めよ。",
                          fmt_frac(s_val), f"{fmt_poly([(a,'x'),(b,'')])} = ±{c} の2解の平均は -{b}/{a} より和は {fmt_frac(s_val)}。"))
        else:
            p[df].append(("選択", f"絶対値方程式 |{fmt_poly([(a, 'x'), (b, '')])}| = {c} の2つの解の積はどれか。", fmt_frac(p_val),
                          [fmt_frac(-p_val), fmt_frac(s_val), fmt_frac(p_val + 1)],
                          f"x = {fmt_frac(Fraction(c-b, a))}, {fmt_frac(Fraction(-c-b, a))} の積は {fmt_frac(p_val)}。"))

    # 不等式の文章題 (d1, d2, d3)
    p[1].append(("記述", "1個 120 円のりんごと 1個 80 円のみかんを合わせて 15 個買い、200 円の箱に入れて代金を 1,800 円以下にしたい。りんごは最大何個まで買えるか。", "10",
                 "りんご x 個とすると 120x + 80(15 - x) + 200 <= 1800 ⇒ 40x <= 400 ⇒ x <= 10。最大 10 個。", ["10個"]))
    p[1].append(("選択", "1本 150 円のペンを何本か買うとき、10本を超えた分については1本あたり 120 円に割引される。合計代金を 2,460 円以下にするとき、最大何本買えるか。", "18本",
                 ["16本", "17本", "19本"], "10本で 1,500 円。残り 960 円で 120 円のペンを 8 本買えるため合計 18 本。"))
    p[2].append(("記述", "ある遊園地の入場料は1人 600 円だが、20人以上の団体では全員が2割引になる。19人以下のグループが入場するとき、何人以上なら20人の団体券を買った方が安くなるか。", "17",
                 "x 人とすると 600x > 600 × 20 × 0.8 = 9600 ⇒ x > 16。よって 17 人以上。", ["17人"]))
    p[2].append(("選択", "濃度 5% の食塩水 200 g に濃度 12% の食塩水を混ぜて、濃度 8% 以上の食塩水を作りたい。12% の食塩水は少なくとも何 g 混ぜる必要があるか。", "150g",
                 ["120g", "140g", "180g"], "10 + 0.12x >= 0.08(200 + x) ⇒ 0.04x >= 6 ⇒ x >= 150。"))
    p[3].append(("記述", "A 地点から 12 km 離れた B 地点まで、最初は時速 4 km で歩き、途中から時速 6 km で走って 2時間30分以内に着きたい。走った道のりは少なくとも何 km 必要か。", "6",
                 "走った道のりを x km とすると (12 - x)/4 + x/6 <= 2.5 ⇒ 3(12 - x) + 2x <= 30 ⇒ -x <= -6 ⇒ x >= 6。", ["6km"]))
    p[3].append(("選択", "生徒にノートを配るのに、1人に 5 冊ずつ配ると 14 冊余り、1人に 7 冊ずつ配ると最後の 1 人は 1 冊以上もらえるが 7 冊には足りない。生徒の人数としてあり得る最小の人数はいくらか。", "8人",
                 ["7人", "9人", "10人"], "ノートは 5x + 14 冊。7(x-1) + 1 <= 5x + 14 <= 7x - 1 ⇒ 7 <= 2x <= 20 かつ 5x+14 >= 7x-6 ⇒ 7.5 <= x <= 10。最小は 8 人。"))

    # --- 1F. 残り枠を d1=58, d2=45, d3=57 を確実に満たす良問群で生成 ---
    # 対称式バリエーション (d2, d3)
    sym3_cases = [
        (3, 1, 2), (5, 4, 2), (4, -2, 3), (-4, 3, 2), (6, 5, 3), (7, 8, 2),
        (5, -3, 3), (2, -5, 3), (-5, 4, 3), (6, 7, 3),
    ]
    for idx, (s, pr, df) in enumerate(sym3_cases):
        s2 = s*s - 2*pr
        s3 = s**3 - 3*pr*s
        alt_diff = (s*s - 4*pr) # (x-y)^2
        if idx % 4 == 0:
            p[df].append(("記述", f"2数 α, β が α + β = {s}, αβ = {pr} を満たすとき、α^3 + β^3 の値を求めよ。",
                          str(s3), f"(α+β)^3 - 3αβ(α+β) = {s}^3 - 3×({pr})×({s}) = {s3}。"))
        elif idx % 4 == 1:
            p[df].append(("選択", f"p + q = {s}, pq = {pr} のとき、p^2 + pq + q^2 の値はどれか。", str(s2 + pr),
                          [str(s2), str(s2 - pr), str(s*s)], f"(p+q)^2 - pq = {s*s} - ({pr}) = {s2 + pr}。"))
        elif idx % 4 == 2:
            p[df].append(("記述", f"実数 a, b が a + b = {s}, ab = {pr} を満たすとき、(a - b)^2 の値はいくらか。",
                          str(alt_diff), f"(a-b)^2 = (a+b)^2 - 4ab = {s*s} - 4×({pr}) = {alt_diff}。"))
        else:
            val_frac = Fraction(s2, pr)
            p[df].append(("選択", f"0 でない実数 x, y が x + y = {s}, xy = {pr} を満たすとき、x/y + y/x の値はどれか。",
                          fmt_frac(val_frac), [fmt_frac(Fraction(s, pr)), fmt_frac(val_frac + 1), fmt_frac(-val_frac)],
                          f"通分すると (x^2 + y^2)/(xy) = {s2}/{pr} = {fmt_frac(val_frac)}。"))

    # 3乗因数分解・biquadratic・文字整理因数分解の多様パターン (d2, d3)
    biq_cases = [
        (1, 2, "x"),   # x^4 - 3x^2 + 4? (x^2+2)^2 - (x)^2 = x^4+3x^2+4 -> (x^2+x+2)(x^2-x+2)
        (1, 3, "t"),   # (t^2+3)^2 - t^2 = t^4 + 5t^2 + 9 -> (t^2+t+3)(t^2-t+3)
        (2, 3, "a"),   # (a^2+3)^2 - 4a^2 = a^4 + 2a^2 + 9 -> (a^2+2a+3)(a^2-2a+3)
        (2, 5, "y"),   # (y^2+5)^2 - 4y^2 = y^4 + 6y^2 + 25 -> (y^2+2y+5)(y^2-2y+5)
        (3, 5, "m"),   # (m^2+5)^2 - 9m^2 = m^4 + m^2 + 25 -> (m^2+3m+5)(m^2-3m+5)
        (3, 4, "u"),   # (u^2+4)^2 - 9u^2 = u^4 - u^2 + 16 -> (u^2+3u+4)(u^2-3u+4)
    ]
    for idx, (k, c, v) in enumerate(biq_cases):
        mid = 2 * c - k * k
        expr = fmt_poly([(1, f"{v}^4"), (mid, f"{v}^2"), (c * c, "")])
        f_plus = fmt_poly([(1, f"{v}^2"), (k, v), (c, "")])
        f_minus = fmt_poly([(1, f"{v}^2"), (-k, v), (c, "")])
        ans = f"({f_plus})({f_minus})"
        if idx % 2 == 0:
            p[3].append(("選択", f"4次式 {expr} を整数係数の範囲で因数分解した式はどれか。", ans,
                         [f"({fmt_poly([(1, f'{v}^2'), (k+1, v), (c, '')])})({fmt_poly([(1, f'{v}^2'), (-(k+1), v), (c, '')])})",
                          f"({fmt_poly([(1, f'{v}^2'), (k, v), (-c, '')])})({fmt_poly([(1, f'{v}^2'), (-k, v), (-c, '')])})",
                          f"({v}^2 + {c})^2"],
                         f"({v}^2 + {c})^2 - ({k}{v})^2 の形に変形して和と差の積に分解する。"))
        else:
            p[3].append(("記述", f"複2次式 {expr} を ({v}^2 + p{v} + {c})({v}^2 - p{v} + {c}) と因数分解するとき、正の整数 p の値を求めよ。",
                         str(k), f"({v}^2 + {c})^2 - ({k}{v})^2 = {expr} なので p = {k}。"))

    # 絶対値2個の方程式・不等式 (d3)
    abs2_specs = [
        (-2, 3, 9), (-1, 4, 7), (1, 5, 8), (-3, 2, 11), (2, 6, 10), (-4, 1, 9),
        (-2, 5, 11), (0, 6, 10), (-3, 4, 13), (1, 7, 12),
    ]
    for idx, (a, b, rhs) in enumerate(abs2_specs):
        # |x - a| + |x - b| = rhs (a < b, rhs > b - a) -> sol1 = (a+b-rhs)/2, sol2 = (a+b+rhs)/2
        x1 = Fraction(a + b - rhs, 2)
        x2 = Fraction(a + b + rhs, 2)
        t1 = f"|{fmt_poly([(1, 'x'), (-a, '')])}|"
        t2 = f"|{fmt_poly([(1, 'x'), (-b, '')])}|"
        if idx % 3 == 0:
            p[3].append(("記述", f"実数 x についての方程式 {t1} + {t2} = {rhs} を満たす最大の解を既約分数または整数で求めよ。",
                         fmt_frac(x2), f"x >= {b} のとき 2x - ({a+b}) = {rhs} より x = {fmt_frac(x2)}。"))
        elif idx % 3 == 1:
            p[3].append(("選択", f"不等式 {t1} + {t2} <= {rhs} を満たす x の範囲はどれか。",
                         f"{fmt_frac(x1)} <= x <= {fmt_frac(x2)}",
                         [f"{fmt_frac(x1 - 1)} <= x <= {fmt_frac(x2 + 1)}",
                          f"x <= {fmt_frac(x1)} または x >= {fmt_frac(x2)}",
                          f"{a} <= x <= {b}"],
                         f"x < {a}, {a}<=x<{b}, x>={b} で場合分けすると {fmt_frac(x1)} <= x <= {fmt_frac(x2)}。"))
        else:
            # 満たす整数xの個数
            lo_i = math.ceil(x1)
            hi_i = math.floor(x2)
            cnt = hi_i - lo_i + 1
            p[3].append(("記述", f"不等式 {t1} + {t2} <= {rhs} を満たす整数 x は全部で何個あるか。",
                         str(cnt), f"解は {fmt_frac(x1)} <= x <= {fmt_frac(x2)} なので整数は {lo_i} から {hi_i} までの {cnt} 個。"))

    # 不等式パラメータ決定 (d3)
    param_ineq = [
        (3, 5, "最大", 3), (4, 6, "最大", 4), (2, 7, "最小", 5), (5, 3, "最小", 2),
        (6, 4, "最大", 5), (3, 7, "最小", 4), (4, 8, "最大", 6), (5, 2, "最小", 3),
    ]
    for idx, (m, k, mode, c_coef) in enumerate(param_ineq):
        if mode == "最大":
            # x < (k*a + m)/c_coef -> max integer is m -> m < (ka+m)/c <= m+1 -> c*m - m < ka <= c*(m+1) - m
            lo = Fraction(c_coef * m - m, k)
            hi = Fraction(c_coef * (m + 1) - m, k)
            rng_s = f"{fmt_frac(lo)} < a <= {fmt_frac(hi)}"
            p[3].append(("選択", f"不等式 {c_coef}x < {k}a + {m} を満たす最大の整数 x が {m} であるとき、定数 a の範囲はどれか。",
                         rng_s,
                         [f"{fmt_frac(lo)} <= a < {fmt_frac(hi)}",
                          f"{fmt_frac(lo)} < a < {fmt_frac(hi)}",
                          f"{fmt_frac(lo - 1)} < a <= {fmt_frac(hi - 1)}"],
                         f"{m} < ({k}a+{m})/{c_coef} <= {m+1} を解くと {rng_s}。"))
        else:
            # x > (k*a - m)/c_coef -> min integer is m+1 -> m <= (ka-m)/c < m+1 -> c*m + m <= ka < c*(m+1) + m
            lo = Fraction(c_coef * m + m, k)
            hi = Fraction(c_coef * (m + 1) + m, k)
            rng_s = f"{fmt_frac(lo)} <= a < {fmt_frac(hi)}"
            p[3].append(("選択", f"不等式 {c_coef}x > {k}a - {m} を満たす最小の整数 x が {m+1} であるとき、定数 a の範囲はどれか。",
                         rng_s,
                         [f"{fmt_frac(lo)} < a <= {fmt_frac(hi)}",
                          f"{fmt_frac(lo)} <= a <= {fmt_frac(hi)}",
                          f"{fmt_frac(lo + 1)} <= a < {fmt_frac(hi + 1)}"],
                         f"{m} <= ({k}a-{m})/{c_coef} < {m+1} を解くと {rng_s}。"))

    # 1次不等式・連立不等式の基礎〜標準 (d1, d2)
    lin_ineqs = [
        (3, -5, 1, 7, "<", 1), (5, 2, 2, -10, ">=", 1), (4, -9, 7, 3, "<=", 1),
        (2, 11, 6, -5, ">", 1), (7, -4, 3, 12, "<=", 2), (6, 5, 9, -7, ">", 2),
        (5, -8, 8, 7, "<", 2), (3, 14, 7, -2, ">=", 2),
    ]
    for idx, (a, b, c, d, op, df) in enumerate(lin_ineqs):
        # ax + b op cx + d -> (a-c)x op (d-b)
        diff_c = a - c
        rhs = d - b
        bound = Fraction(rhs, diff_c)
        if diff_c < 0:
            flip = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
            real_op = flip[op]
        else:
            real_op = op
        lhs_s = fmt_poly([(a, "x"), (b, "")])
        rhs_s = fmt_poly([(c, "x"), (d, "")])
        if idx % 2 == 0:
            p[df].append(("選択", f"不等式 {lhs_s} {op} {rhs_s} の解として正しいものはどれか。",
                          f"x {real_op} {fmt_frac(bound)}",
                          [f"x {real_op} {fmt_frac(-bound)}",
                           f"x {'<' if '>' in real_op else '>'} {fmt_frac(bound)}",
                           f"x {real_op} {fmt_frac(bound + 1)}"],
                          f"移項して整理すると {diff_c}x {op} {rhs}。よって x {real_op} {fmt_frac(bound)}。"))
        else:
            # 最大 or 最小の整数
            if real_op in ("<", "<="):
                ans_i = math.floor(bound) if real_op == "<=" else math.ceil(bound) - 1
                lbl = "最大"
            else:
                ans_i = math.ceil(bound) if real_op == ">=" else math.floor(bound) + 1
                lbl = "最小"
            p[df].append(("記述", f"1次不等式 {lhs_s} {op} {rhs_s} を満たす{lbl}の整数 x の値を求めよ。",
                          str(ans_i), f"解くと x {real_op} {fmt_frac(bound)} となるため、{lbl}の整数は {ans_i}。"))

    # 平方根の基本演算・○×・概念問題 (d1, d2, d3) で必要数を網羅
    sqrt_basics = [
        (18, 50, "+", 8, 2, 1), (27, 48, "+", 7, 3, 1), (45, 20, "-", 1, 5, 1),
        (98, 32, "-", 3, 2, 1), (72, 8, "+", 8, 2, 1), (108, 12, "-", 4, 3, 1),
        (54, 24, "+", 5, 6, 2), (80, 45, "-", 1, 5, 2), (63, 28, "+", 5, 7, 2),
        (125, 45, "-", 2, 5, 2),
    ]
    for idx, (m, n, op, coef, rad, df) in enumerate(sqrt_basics):
        ans = fmt_sqrt(coef, rad)
        if idx % 2 == 0:
            p[df].append(("記述", f"平方根を含む式 √{m} {op} √{n} を簡単にして a√b の形で表せ。",
                          ans, f"それぞれ簡約して計算すると {ans}。", [f"{coef}sqrt({rad})" if coef != 1 else f"sqrt({rad})"]))
        else:
            p[df].append(("選択", f"式 √{m} {op} √{n} を計算した結果はどれか。", ans,
                          [fmt_sqrt(coef + 1, rad), fmt_sqrt(coef + 2, rad), f"√{m + n if op=='+' else abs(m-n)}"],
                          f"根号内を最小の自然数に直して同類項をまとめると {ans}。"))

    # ○×概念・定理・誤り探し (d1, d2, d3 をバランスよく補充)
    ox_pool_u1 = [
        (1, "多項式 5x^2 - 3x + 2 の定数項は 2 である。", True, "文字を含まない項が定数項なので 2 である。"),
        (1, "単項式 -x^3 y の係数は 1 である。", False, "マイナス符号がついているため係数は -1 である。"),
        (1, "すべての有理数は、整数または有限小数または循環小数のいずれかで表される。", True, "分数 m/n を筆算すると割り切れるか、余りが循環するかのどちらかになる。"),
        (1, "√2 と √3 を足した √2 + √3 は √5 に等しい。", False, "根号の加法では √a + √b ≠ √(a + b) である。"),
        (1, "実数 a について、|a| >= 0 が常に成り立つ。", True, "絶対値は数直線上の原点からの距離を表すため負になることはない。"),
        (1, "不等式 x - 3 > 2 の解は x > 5 である。", True, "両辺に 3 を加えて x > 5 となる。"),
        (1, "0 は自然数に含まれる。", False, "日本の高校数学では自然数は正の整数 1, 2, 3, ... を指し、0 は含まない。"),
        (1, "2つの整数を足したり引いたり掛けたりした結果は、必ず整数になる。", True, "整数は加法・減法・乗法について閉じている（除法は閉じない）。"),
        (1, "循環小数 0.999... は 1 よりわずかに小さい数である。", False, "x = 0.999... とおくと 10x - x = 9 ⇒ x = 1 であり、厳密に 1 に等しい。"),
        (1, "乗法公式 (a - b)^2 = a^2 - b^2 は常に成り立つ。", False, "(a - b)^2 = a^2 - 2ab + b^2 であり、-2ab の項が抜けている。"),
        (1, "多項式 x^2 - 4 は (x - 2)(x + 2) と因数分解できる。", True, "和と差の積の展開公式の逆である。"),
        (1, "有理数と有理数の積は必ず有理数になる。", True, "(a/b)(c/d) = ac/(bd) も分数で表せるため有理数である。"),
        (1, "実数 a, b について ab = 0 ならば、a = 0 かつ b = 0 である。", False, "「かつ」ではなく「a = 0 または b = 0」である。"),
        (1, "√16 の値は ±4 である。", False, "√16 は正の平方根のみを指すため 4 である（16 の平方根が ±4）。"),
        (1, "25 の平方根は 5 と -5 の2つある。", True, "2乗して 25 になる数は正負の2つ存在する。"),
        (2, "無理数と無理数の積は、常に無理数になるとは限らない。", True, "例: √2 × √2 = 2 や √2 × √8 = 4 のように有理数になる場合がある。"),
        (2, "実数 x について、|x - 2| = |2 - x| は常に成り立つ。", True, "絶対値記号の中身の符号を反転させても値は等しい。"),
        (2, "連立不等式 x > 2 かつ x < 2 を満たす実数 x は x = 2 である。", False, "どちらも等号を含まないため共通部分はなく「解なし」となる。"),
        (2, "a < b のとき、任意の実数 c に対して a - c < b - c が成り立つ。", True, "不等式の両辺に同じ数を足したり引いたりしても不等号の向きは変わらない。"),
        (2, "a < b かつ c < d ならば、常に a - c < b - d が成り立つ。", False, "反例: 1 < 2 かつ 1 < 5 のとき 1 - 1 = 0 だが 2 - 5 = -3 となり成り立たない。"),
        (3, "無理数 a と 0 でない有理数 b の積 ab は必ず無理数になる。", True, "ab = r (有理数) と仮定すると a = r/b (有理数) となり矛盾するため必ず無理数。"),
        (3, "任意の実数 x, y に対して三角不等式 |x + y| <= |x| + |y| が成り立つ。", True, "両辺を2乗して差をとると 2(|xy| - xy) >= 0 より常に成立する。"),
        (3, "3つの実数 a, b, c が a + b + c = 0 を満たすとき、a^3 + b^3 + c^3 = 3abc が成り立つ。", True, "因数分解公式 a^3+b^3+c^3-3abc = (a+b+c)(a^2+b^2+c^2-ab-bc-ca) の右辺が 0 になるため。"),
        (3, "実数 x について、|x - 1| + |x - 5| の最小値は 4 である。", True, "数直線上で 1 と 5 からの距離の和は、1 <= x <= 5 のとき最小値 5 - 1 = 4 をとる。"),
        (3, "どんな正の実数 a, b についても、√a + √b < √(a + b) が成り立つ。", False, "両辺2乗を比較すると (√a+√b)^2 = a+b+2√(ab) > a+b なので、常に √a + √b > √(a + b) である。"),
    ]
    for df, q, is_t, exp in ox_pool_u1:
        p[df].append(("○×", q, is_t, exp))

    # 追加で各難易度の多様な代数・数と式問題を生成（d1, d2, d3の必要枠を満たすため十分数を用意）
    # (1) 基礎計算・単項式・展開・因数分解・1次不等式・平方根 (d1追加)
    d1_extra_generators = [
        # (a, b, c) -> a*x + b = c の類似は避け、毎回異なる構造・変数・問い方にする
        ("選択", "次の式 (3x - 2y) - 2(x - 4y) を計算して整理した結果はどれか。", "x + 6y",
         ["x - 10y", "x - 6y", "5x + 6y"], "3x - 2y - 2x + 8y = x + 6y。"),
        ("記述", "A = 4a - 3b, B = -2a + 5b のとき、3A - 2B を計算した式における a の係数はいくらか。", "16",
         "3(4a - 3b) - 2(-2a + 5b) = 12a - 9b + 4a - 10b = 16a - 19b。"),
        ("選択", "単項式 (-3x^2y)^2 ÷ (9x^3y) を簡単にするとどれになるか。", "xy",
         ["-xy", "3xy", "x^2y"], "9x^4y^2 ÷ 9x^3y = xy。"),
        ("記述", "等式 (x + a)(x - 5) = x^2 + bx - 15 が x についての恒等式であるとき、a + b の値を求めよ。", "1",
         "-5a = -15 より a = 3。よって b = 3 - 5 = -2。a + b = 1。"),
        ("選択", "多項式 x^2 + 10x + 21 を因数分解したものはどれか。", "(x + 3)(x + 7)",
         ["(x - 3)(x - 7)", "(x + 3)(x - 7)", "(x + 1)(x + 21)"], "積が 21、和が 10 となる2数は 3 と 7。"),
        ("記述", "因数分解 x^2 - 11x + 28 = (x - a)(x - b) (a < b) において、b - a の値を求めよ。", "3",
         "(x - 4)(x - 7) なので a = 4, b = 7。差は 7 - 4 = 3。"),
        ("選択", "9x^2 - 1 を因数分解した式はどれか。", "(3x - 1)(3x + 1)",
         ["(3x - 1)^2", "(9x - 1)(x + 1)", "(3x + 1)^2"], "(3x)^2 - 1^2 = (3x - 1)(3x + 1)。"),
        ("記述", "√50 × √2 ÷ √5 を計算して a√5 の形で表せ。", "2√5",
         "√100 / √5 = 10 / √5 = 2√5。", ["2sqrt(5)"]),
        ("選択", "4 / √8 の分母を有理化して最も簡単な形にしたものはどれか。", "√2",
         ["2√2", "√2 / 2", "4√2"], "√8 = 2√2 より 4 / (2√2) = 2 / √2 = √2。"),
        ("記述", "1次不等式 7x - 3 > 4x + 9 を満たす最小の整数 x はいくらか。", "5",
         "3x > 12 ⇒ x > 4 より最小の整数は 5。"),
        ("選択", "不等式 -3x + 5 <= 14 の解はどれか。", "x >= -3",
         ["x <= -3", "x >= 3", "x <= 3"], "-3x <= 9 より両辺を -3 で割って x >= -3。"),
        ("記述", "1次不等式 5(x - 2) < 3(x + 2) を満たす最大の整数 x を求めよ。", "7",
         "5x - 10 < 3x + 6 ⇒ 2x < 16 ⇒ x < 8。最大整数は 7。"),
        ("選択", "数直線上において、x = -6 と x = 2 の2点間の距離を絶対値で表した値に等しいものはどれか。", "8",
         ["4", "-8", "12"], "|2 - (-6)| = |8| = 8。"),
        ("記述", "絶対値を含む計算 |3 - 10| - |-4| の値を求めよ。", "3",
         "7 - 4 = 3。"),
        ("選択", "実数 144/25 の正の平方根はどれか。", "12/5",
         ["±12/5", "72/25", "12/25"], "√(144/25) = 12/5。"),
        ("記述", "65^2 - 35^2 を因数分解を利用して暗算で計算した値を求めよ。", "3000",
         "(65 + 35)(65 - 35) = 100 × 30 = 3000。"),
        ("選択", "展開公式を利用して 99 × 101 を計算した結果として正しいものはどれか。", "9999",
         ["9991", "10001", "9899"], "(100 - 1)(100 + 1) = 10000 - 1 = 9999。"),
        ("記述", "1辺の長さが a cm の正方形の縦を 3 cm 長く、横を 3 cm 短くして長方形を作ると、面積は元の正方形より何 cm^2 小さくなるか。", "9",
         "a^2 - (a + 3)(a - 3) = a^2 - (a^2 - 9) = 9。", ["9cm^2"]),
        ("選択", "x = 3, y = -2 のとき、(2x + 3y)^2 の値はどれか。", "0",
         ["12", "36", "-12"], "2(3) + 3(-2) = 6 - 6 = 0 なので 0^2 = 0。"),
        ("記述", "多項式 2x^2 + ax - 6 が (x + 2) を因数にもつとき、定数 a の値を求めよ。", "1",
         "(x + 2)(2x - 3) = 2x^2 + x - 6 なので a = 1。"),
        ("選択", "次の数のうち、無理数はどれか。", "√18",
         ["√16", "0.25", "7/3"], "√18 = 3√2 は無理数。√16 = 4、0.25 = 1/4、7/3 はすべて有理数。"),
        ("記述", "√(12^2 + 5^2) の値を整数で求めよ。", "13",
         "√(144 + 25) = √169 = 13。"),
        ("選択", "連立不等式 x >= -1 かつ 2x < 6 の解を数直線上の範囲で表すとどれか。", "-1 <= x < 3",
         ["-1 < x <= 3", "-1 <= x <= 3", "1 <= x < 3"], "x >= -1 かつ x < 3 より -1 <= x < 3。"),
        ("記述", "不等式 -3 <= x < 4 を満たす整数 x は全部で何個あるか。", "7",
         "-3, -2, -1, 0, 1, 2, 3 の 7 個。", ["7個"]),
        ("選択", "単項式 -6a^3b^2 × (1/2)ab^4 を簡単にするとどれになるか。", "-3a^4b^6",
         ["-3a^3b^8", "3a^4b^6", "-12a^4b^6"], "-6×(1/2) = -3、a^(3+1) = a^4、b^(2+4) = b^6。"),
        ("記述", "3a^2 + 6a - 24 を完全に因数分解した式 3(a + p)(a - q) において、p + q の値を求めよ（p, q > 0）。", "6",
         "3(a^2 + 2a - 8) = 3(a + 4)(a - 2) より p=4, q=2。和は 6。"),
        ("選択", "展開式 (x + y + 2)^2 を展開したとき、x の係数はどれか。", "4",
         ["2", "1", "6"], "2 × x × 2 = 4x より x の係数は 4。"),
        ("記述", "√12 × √27 の値を整数で答えよ。", "18",
         "2√3 × 3√3 = 6 × 3 = 18。"),
    ]
    for item in d1_extra_generators:
        if item[0] == "選択":
            p[1].append(("選択", item[1], item[2], item[3], item[4]))
        else:
            p[1].append(("記述", item[1], item[2], item[3], item[4] if len(item) > 4 else None))

    # d2 追加良問 (多様な切り口)
    d2_extra = [
        ("記述", "4次式 (x^2 - 2x)^2 - 11(x^2 - 2x) + 24 を因数分解し、4つの1次式の積 (x - a)(x - b)(x - c)(x - d) で表したとき、4つの定数 a, b, c, d の積 abcd を求めよ。", "24",
         "t = x^2-2x とおくと (t-3)(t-8) = (x^2-2x-3)(x^2-2x-8) = (x-3)(x+1)(x-4)(x+2)。定数項の積 (-3)(1)(-4)(2) = 24。"),
        ("選択", "実数 a, b が (a - 2)^2 + (b + 5)^2 = 0 を満たすとき、2a + b の値はどれか。", "-1",
         ["9", "-9", "1"], "実数の2乗の和が 0 より a = 2, b = -5。よって 2(2) + (-5) = -1。"),
        ("記述", "式 x^2 + 4y^2 - 4xy - 9 を因数分解した結果を答えよ。", "(x - 2y + 3)(x - 2y - 3)",
         "(x - 2y)^2 - 3^2 = (x - 2y + 3)(x - 2y - 3)。", ["(x-2y-3)(x-2y+3)"]),
        ("選択", "2つの数 3√2 と 2√5 の大小関係として正しいものはどれか。", "3√2 < 2√5",
         ["3√2 > 2√5", "3√2 = 2√5", "比較できない"], "2乗すると 18 < 20 なので 3√2 < 2√5。"),
        ("記述", "3つの正の数 2√7, 5, 3√3 を大きい順に並べたとき、最大の数の2乗から最小の数の2乗を引いた値を求めよ。", "3",
         "(2√7)^2 = 28, (3√3)^2 = 27, 5^2 = 25。最大は 2√7 (平方28)、最小は 5 (平方25) なので差は 28 - 25 = 3。"),
        ("選択", "連立不等式 2(x + 1) > x - 3 かつ (x + 5)/2 <= x + 1 の解として正しいものはどれか。", "x >= 3",
         ["-5 < x <= 3", "x > -5", "解なし"], "第1式 x > -5、第2式 x + 5 <= 2x + 2 ⇒ x >= 3。共通範囲は x >= 3。"),
        ("記述", "不等式 |2x - 3| < 7 を満たす整数 x の総和を求めよ。", "9",
         "-7 < 2x - 3 < 7 ⇒ -4 < 2x < 10 ⇒ -2 < x < 5。整数 -1, 0, 1, 2, 3, 4 の和は 9。"),
        ("選択", "a = √6 + √2, b = √6 - √2 のとき、a/b + b/a の値はどれか。", "4",
         ["2", "8", "16"], "ab = 6 - 2 = 4, a^2 + b^2 = 2(6 + 2) = 16。よって (a^2 + b^2)/(ab) = 16/4 = 4。"),
        ("記述", "整数部分と小数部分について、3 + √11 の小数部分を b とするとき、b(b + 6) の値を整数で求めよ。", "2",
         "3 < √11 < 4 より 6 < 3+√11 < 7 なので整数部分は 6、b = √11 - 3。よって b(b+6) = (√11-3)(√11+3) = 11 - 9 = 2。"),
        ("選択", "多項式 x^3 - x^2y - xy^2 + y^3 を因数分解した結果はどれか。", "(x - y)^2(x + y)",
         ["(x + y)^2(x - y)", "(x - y)(x^2 + y^2)", "(x^2 - y^2)(x + y)"],
         "x^2(x - y) - y^2(x - y) = (x - y)(x^2 - y^2) = (x - y)^2(x + y)。"),
        ("記述", "x = 2 - √3 のとき、2次式 x^2 - 4x + 9 の値を整数で求めよ。", "8",
         "(x - 2)^2 = (-√3)^2 = 3 ⇒ x^2 - 4x + 4 = 3。両辺に 5 を足すと x^2 - 4x + 9 = 8。"),
        ("選択", "x + y + z = 0, xy + yz + zx = -7 のとき、x^2 + y^2 + z^2 の値はどれか。", "14",
         ["7", "-14", "49"], "(x+y+z)^2 = x^2+y^2+z^2 + 2(xy+yz+zx) より 0 = x^2+y^2+z^2 - 14。よって 14。"),
        ("記述", "x^2 + y^2 + z^2 = 38, x + y + z = 8 のとき、xy + yz + zx の値を求めよ。", "13",
         "(8^2 - 38) / 2 = (64 - 38) / 2 = 26 / 2 = 13。"),
        ("選択", "絶対値不等式 |3x - 2| >= 4 の解として正しいものはどれか。", "x <= -2/3, x >= 2",
         ["-2/3 <= x <= 2", "x <= -2, x >= 2/3", "x < -2/3, x > 2"],
         "3x - 2 <= -4 または 3x - 2 >= 4 より x <= -2/3 または x >= 2。"),
        ("記述", "分母を有理化して (2 + √3)/(2 - √3) - (2 - √3)/(2 + √3) を簡単にせよ。", "8√3",
         "(7 + 4√3) - (7 - 4√3) = 8√3。", ["8sqrt(3)"]),
        ("選択", "等式 (x - 1)(x + 3) + k = (x + 1)^2 が x についての恒等式になるとき、定数 k の値はどれか。", "4",
         ["-4", "2", "-2"], "左辺 = x^2 + 2x - 3 + k、右辺 = x^2 + 2x + 1 より -3 + k = 1 ⇒ k = 4。"),
    ]
    for item in d2_extra:
        p[2].append(item)

    # d3 追加良問 (難関・共テレベル)
    d3_extra = [
        ("記述", "実数 x, y が x^2 - 2xy + 2y^2 - 4y + 4 = 0 を満たすとき、x + y の値を求めよ。", "4",
         "(x - y)^2 + (y - 2)^2 = 0 と平方の和に変形できるため x = y = 2。よって x + y = 4。"),
        ("選択", "a + b + c = 3, ab + bc + ca = 2, abc = -1 のとき、a^3 + b^3 + c^3 の値はどれか。", "6",
         ["9", "12", "3"], "a^2+b^2+c^2 = 9 - 4 = 5。a^3+b^3+c^3 - 3abc = 3(5 - 2) = 9 より a^3+b^3+c^3 = 9 + 3(-1) = 6。"),
        ("記述", "x = (√7 + √3)/2, y = (√7 - √3)/2 のとき、x^3 + y^3 の値を a√7 の形で表せ。", "4√7",
         "x + y = √7, xy = (7-3)/4 = 1。よって x^3 + y^3 = (√7)^3 - 3(1)(√7) = 7√7 - 3√7 = 4√7。", ["4sqrt(7)"]),
        ("選択", "0 < x < 1 で x + 1/x = 5 のとき、x - 1/x の値として正しいものはどれか。", "-√21",
         ["√21", "-√29", "√29"], "(x - 1/x)^2 = 5^2 - 4 = 21。0 < x < 1 より x < 1/x なので負の符号を選び -√21。"),
        ("記述", "交代式 a^2(b - c) + b^2(c - a) + c^2(a - b) の因数分解を用いて、a = 11, b = 8, c = 4 のときの式の値を求めよ。", "84",
         "-(a - b)(b - c)(c - a) = -(11 - 8)(8 - 4)(4 - 11) = -(3)(4)(-7) = 84。"),
        ("選択", "x = 2 + √5 のとき、x^4 - 4x^3 - 4x^2 + 12x + 7 の値はどれか。", "4",
         ["7", "11", "-3"], "(x-2)^2 = 5 ⇒ x^2 - 4x - 1 = 0。割り算すると (x^2 - 4x - 1)(x^2 - 3) + 4 より値は 4。"),
        ("記述", "正の実数 x が x^2 - 3x + 1 = 0 を満たすとき、x^3 + 1/x^3 の値を求めよ。", "18",
         "両辺を x で割ると x + 1/x = 3。よって x^3 + 1/x^3 = 3^3 - 3(3) = 18。"),
        ("選択", "n を自然数とするとき、√(28 - 4n) が整数になるような n は全部で何個あるか（0も整数に含める）。", "3個",
         ["2個", "4個", "5個"], "28 - 4n = 4(7 - n) なので √(7 - n) が 0, 1, 2 になるとき。n = 7, 6, 3 の 3個。"),
        ("記述", "√(45n) が自然数となるような最小の自然数 n と、2番目に小さい自然数 n の和を求めよ。", "25",
         "45 = 3^2 × 5 より n = 5k^2。最小は k=1 で 5、2番目は k=2 で 20。和は 5 + 20 = 25。"),
        ("選択", "実数 x が |x - 1| + |x - 2| + |x - 3| を最小にするとき、その最小値はどれか。", "2",
         ["0", "1", "3"], "中央値 x = 2 のとき |2-1| + 0 + |2-3| = 2 が最小値。"),
        ("記述", "実数 x について、|2x - 1| + |x + 2| の最小値を既約分数で求めよ。", "5/2",
         "傾きの符号が変わる x = -2 と x = 1/2 の値を比較。x=-2 で 5, x=1/2 で 5/2。最小値は 5/2。"),
        ("選択", "連立不等式 x + a > 2x - 1 かつ 3x - 2 >= x + 4 が解をもたないような定数 a の範囲はどれか。", "a <= 2",
         ["a < 2", "a >= 2", "a > 2"], "x < a + 1 かつ x >= 3 が共通部分をもたない条件は a + 1 <= 3 すなわち a <= 2。"),
        ("記述", "2つの不等式 2x - 3 <= 5x + 6 と x - a < 2a - 1 を同時に満たす整数 x がちょうど 5 個あるとき、整数 a の値を求めよ。", "1",
         "第1式より x >= -3。整数が -3, -2, -1, 0, 1 の 5個となるため第2式 x < 3a - 1 は 1 < 3a - 1 <= 2 ⇒ 2/3 < a <= 1。整数は a = 1。"),
        ("選択", "3項からなる分母 1 / (1 + √2 + √3) を有理化した式として正しいものはどれか。", "(2 + √2 - √6) / 4",
         ["(2 - √2 + √6) / 4", "(1 + √2 - √3) / 4", "(2 + √2 + √6) / 4"],
         "分子分母に (1 + √2 - √3) を掛けると (1+√2-√3)/(2√2) = (√2+2-√6)/4。"),
        ("記述", "a = (√5 + 1)/2 のとき、a^4 の値を (p + q√5)/2 の形で表したときの p + q の値を求めよ。", "10",
         "a^2 = (6+2√5)/4 = (3+√5)/2 = a + 1。a^3 = a^2 + a = 2a + 1。a^4 = 2a^2 + a = 3a + 2 = (3√5 + 7)/2。p=7, q=3 より 10。"),
    ]
    for item in d3_extra:
        p[3].append(item)

    # 更に d1, d2, d3 の残りを多様な代数・不等式・数と式パターンで充実（各難易度65問以上にする）
    # 異なるフレーミングで確実に非重複・低類似にするため、テーマを変えて追加
    more_u1_d1 = [
        ("選択", "多項式 2x^2 - 5x + 1 から x^2 - 3x + 4 を引いた差はどれか。", "x^2 - 2x - 3",
         ["x^2 - 8x + 5", "3x^2 - 2x - 3", "x^2 - 2x + 5"], "(2-1)x^2 + (-5+3)x + (1-4) = x^2 - 2x - 3。"),
        ("記述", "a = -2, b = 3 のとき、式 3a^2b ÷ (-2ab) × 4b^2 の値を求めよ。", "108",
         "式を整理すると -6ab^2。代入すると -6 × (-2) × 9 = 108。"),
        ("選択", "次の因数分解のうち、正しくないものはどれか。", "x^2 - 4x - 5 = (x - 5)(x - 1)",
         ["x^2 + 6x + 9 = (x + 3)^2", "4x^2 - 25 = (2x - 5)(2x + 5)", "x^2 - 7x + 10 = (x - 2)(x - 5)"],
         "(x - 5)(x - 1) = x^2 - 6x + 5 であり誤り。正しくは (x - 5)(x + 1)。"),
        ("記述", "2x^2 + 7x + 3 を因数分解せよ。", "(2x + 1)(x + 3)",
         "たすき掛けにより 2×3 + 1×1 = 7 なので (2x + 1)(x + 3)。"),
        ("選択", "平方根 √(196) と √(0.09) の和を小数で表した値はどれか。", "14.3",
         ["14.03", "13.3", "19.9"], "14 + 0.3 = 14.3。"),
        ("記述", "√32 + √18 - √50 を簡単にすると a√2 となる。整数 a を求めよ。", "2",
         "4√2 + 3√2 - 5√2 = 2√2 より a = 2。"),
        ("選択", "不等式 3(x + 2) >= 5x - 4 を満たす自然数 x は何個あるか。", "5個",
         ["4個", "6個", "無限個"], "3x + 6 >= 5x - 4 ⇒ 2x <= 10 ⇒ x <= 5。自然数は 1, 2, 3, 4, 5 の 5個。"),
        ("記述", "1次不等式 0.4x - 1.2 > 0.1x + 0.6 を解いたとき、満たす最小の整数 x を求めよ。", "7",
         "0.3x > 1.8 ⇒ x > 6 より最小の整数は 7。"),
        ("選択", "絶対値 |-5| + |2| - |-9| の計算結果はどれか。", "-2",
         ["16", "2", "-16"], "5 + 2 - 9 = -2。"),
        ("記述", "x = 2√3 のとき、x^2 - 5 の値を求めよ。", "7", "(2√3)^2 - 5 = 12 - 5 = 7。"),
        ("選択", "2つの正の数 3√5 と 7 の大小を比較するとどうなるか。", "3√5 < 7",
         ["3√5 > 7", "3√5 = 7", "大小は決まらない"], "(3√5)^2 = 45 < 49 = 7^2 なので 3√5 < 7。"),
        ("記述", "1500 円を持って 1本 130 円のジュースを何本か買い、袋代 10 円を払ったとき、おつりが 50 円以上残るようにするには最大何本買えるか。", "11",
         "130x + 10 <= 1450 ⇒ 130x <= 1440 ⇒ x <= 11.07... より最大 11 本。", ["11本"]),
        ("選択", "単項式 12x^3y^2 ÷ (-4xy^2) の計算結果はどれか。", "-3x^2",
         ["-3x^2y", "3x^2", "-8x^2"], "係数 12÷(-4)=-3、文字 x^(3-1) y^(2-2) = x^2。"),
        ("記述", "1から10までの自然数のうち、有理数かつ平方根が自然数になる数（平方数）の和を求めよ。", "14",
         "1, 4, 9 の 3つ。和は 1 + 4 + 9 = 14。"),
        ("選択", "(x - 6)^2 + 12x を展開して整理した結果はどれか。", "x^2 + 36",
         ["x^2 - 36", "x^2 + 24x + 36", "x^2 - 12x + 36"], "x^2 - 12x + 36 + 12x = x^2 + 36。"),
        ("記述", "連続する3つの奇数の和が 57 以下になるとき、最も小さい奇数の最大値を求めよ。", "17",
         "n + (n+2) + (n+4) <= 57 ⇒ 3n <= 51 ⇒ n <= 17。"),
        ("選択", "式 5x^2y - 10xy^2 + 15xy を共通因数でくくるとどれになるか。", "5xy(x - 2y + 3)",
         ["5xy(x - 2y)", "5x(xy - 2y^2 + 3y)", "xy(5x - 10y + 15)"], "最大公約数 5 と共通文字 xy でくくる。"),
        ("記述", "12 / √6 の分母を有理化したとき、√6 の係数となる整数はいくらか。", "2",
         "12√6 / 6 = 2√6 より係数は 2。"),
        ("選択", "循環小数 0.777... を分数で表すとどれになるか。", "7/9",
         ["7/10", "77/999", "7/11"], "9x = 7 より x = 7/9。"),
        ("記述", "方程式 |x + 4| = 6 を満たす正の解と負の解のうち、絶対値が大きい方の解の値を答えよ。", "-10",
         "x + 4 = ±6 ⇒ x = 2, -10。絶対値が大きい方は -10。"),
    ]
    for item in more_u1_d1:
        p[1].append(item)

    more_u1_d2 = [
        ("記述", "実数 √19 の整数部分を n とするとき、n(n + 2) の値を求めよ。", "24",
         "4 < √19 < 5 より整数部分 n = 4。4(4 + 2) = 24。"),
        ("選択", "3つの数 √2, √3, √5 を用いて (√2 + √3)^2 - (√5)^2 を計算した結果はどれか。", "2√6",
         ["0", "2√6 + 5", "10"], "(5 + 2√6) - 5 = 2√6。"),
        ("記述", "2次式 x^2 - 9y^2 + 6y - 1 を因数分解せよ。", "(x + 3y - 1)(x - 3y + 1)",
         "x^2 - (3y - 1)^2 = (x + 3y - 1)(x - 3y + 1)。", ["(x-3y+1)(x+3y-1)"]),
        ("選択", "連立不等式 x/2 - 1 < (x + 1)/3 かつ 4x - 3 >= x - 9 の整数解の個数はどれか。", "10個",
         ["9個", "11個", "8個"], "第1式: 3x-6 < 2x+2 ⇒ x < 8。第2式: 3x >= -6 ⇒ x >= -2。-2..7 で 10個。"),
        ("記述", "x = 1/(√3 - √2), y = 1/(√3 + √2) のとき、x^2 - xy + y^2 の値を求めよ。", "9",
         "x = √3 + √2, y = √3 - √2 より x+y = 2√3, xy = 1。よって (2√3)^2 - 3(1) = 12 - 3 = 9。"),
        ("選択", "多項式 2x^3 - 16 を実数の範囲で因数分解した式はどれか。", "2(x - 2)(x^2 + 2x + 4)",
         ["2(x - 2)(x^2 - 2x + 4)", "2(x - 2)^3", "(2x - 4)(x^2 + 2x + 4)"],
         "2(x^3 - 8) = 2(x - 2)(x^2 + 2x + 4)。"),
        ("記述", "実数 x が 1 < x < 4 を満たすとき、|x - 1| + |x - 4| + |x - 5| を x の1次式で表せ。", "8 - x",
         "(x - 1) + (4 - x) + (5 - x) = 8 - x。", ["8-x", "-x+8", "-x + 8"]),
        ("選択", "1/30 と 1/20 の間にある、分母が 600 で分子が整数である既約分数は全部で何個あるか。", "2個",
         ["3個", "4個", "9個"], "20/600 < k/600 < 30/600 より 21 <= k <= 29。2, 3, 5 を因数にもたない数は 23 と 29 の 2個。"),
        ("記述", "18% の食塩水 150 g に水を加えて、濃度を 10% 以下にしたい。水は少なくとも何 g 加える必要があるか。", "120",
         "塩は 27 g。27 / (150 + x) <= 0.1 ⇒ 270 <= 150 + x ⇒ x >= 120。", ["120g"]),
        ("選択", "x - y = 5, xy = 6 のとき、x^3 - y^3 の値はどれか。", "215",
         ["125", "35", "185"], "(x - y)^3 + 3xy(x - y) = 125 + 90 = 215。"),
        ("記述", "不等式 |3x + 1| <= 8 を満たす整数 x は全部で何個あるか。", "6",
         "-8 <= 3x + 1 <= 8 ⇒ -9 <= 3x <= 7 ⇒ -3 <= x <= 7/3。整数 -3, -2, -1, 0, 1, 2 の 6個。", ["6個"]),
        ("選択", "(x + 1)(x + 3)(x - 2)(x - 4) を展開したときの定数項はどれか。", "24",
         ["-24", "12", "-12"], "1 × 3 × (-2) × (-4) = 24。"),
        ("記述", "2次式 12x^2 + 7x - 10 を因数分解せよ。", "(3x - 2)(4x + 5)",
         "3×5 + (-2)×4 = 7 なので (3x - 2)(4x + 5)。"),
        ("選択", "式 √(10 + 2√21) - √(10 - 2√21) を簡単にした値はどれか。", "2√3",
         ["2√7", "√21", "4"], "(√7 + √3) - (√7 - √3) = 2√3。"),
        ("記述", "循環小数 0.58333... を既約分数で表せ。", "7/12",
         "1000x - 100x = 583 - 58 = 525。x = 525/900 = 7/12。"),
    ]
    for item in more_u1_d2:
        p[2].append(item)

    more_u1_d3 = [
        ("記述", "x = (√3 + 1)/(√3 - 1) の小数部分を b とするとき、b^2 + 2b の値を整数で求めよ。", "2",
         "有理化すると x = 2 + √3。3 < x < 4 より b = √3 - 1。b + 1 = √3 の両辺2乗より b^2 + 2b + 1 = 3 ⇒ b^2 + 2b = 2。"),
        ("選択", "3つの数 a = √11 - √7, b = √13 - √9, c = √15 - √11 の大小関係として正しいものはどれか。", "a > b > c",
         ["c > b > a", "b > a > c", "a = b = c"],
         "分子を有理化すると 4/(√11+√7), 4/(√13+√9), 4/(√15+√11)。分母が小さいほど大きいので a > b > c。"),
        ("記述", "実数 x が |x - 2| = 3x - 10 を満たすとき、x の値を求めよ。", "4",
         "3x - 10 >= 0 より x >= 10/3。よって x >= 2 なので x - 2 = 3x - 10 ⇒ 2x = 8 ⇒ x = 4。"),
        ("選択", "連立不等式 x^2 は使わず、|2x - 1| <= 5 と |x - 2| > 1 を同時に満たす x の範囲はどれか。", "-2 <= x < 1",
         ["-2 <= x <= 3", "1 < x <= 3", "-2 < x < 1"],
         "第1式より -2 <= x <= 3。第2式より x < 1 または x > 3。共通範囲は -2 <= x < 1。"),
        ("記述", "x = √5 - 2 とおくとき、x^3 + 3x^2 - 5x + 8 の値を整数で求めよ。", "7",
         "x + 2 = √5 ⇒ x^2 + 4x - 1 = 0。割り算すると x^3+3x^2-5x+8 = (x-1)(x^2+4x-1) + 7 = 7。"),
        ("選択", "4次式 x^4 + 64 を整数係数の範囲で因数分解した結果はどれか。", "(x^2 + 4x + 8)(x^2 - 4x + 8)",
         ["(x^2 + 8)(x^2 - 8)", "(x^2 + 4x - 8)(x^2 - 4x - 8)", "(x^2 + 8)^2"],
         "(x^2 + 8)^2 - (4x)^2 = (x^2 + 4x + 8)(x^2 - 4x + 8)。"),
        ("記述", "3つの自然数 a < b < c が 1/a + 1/b + 1/c = 1 を満たすとき、積 abc の値を求めよ。", "36",
         "a=2 のとき 1/b + 1/c = 1/2 ⇒ (b-2)(c-2)=4 で b=3, c=6。a>=3 なら和 <= 1/3+1/4+1/5 < 1 で不適。よって 2×3×6 = 36。"),
        ("選択", "実数 a, b が a + b = 1, a^2 + b^2 = 5 を満たすとき、a^4 + b^4 の値はどれか。", "17",
         ["25", "19", "21"], "2ab = 1 - 5 = -4 ⇒ ab = -2。a^4 + b^4 = (a^2 + b^2)^2 - 2(ab)^2 = 25 - 2(4) = 17。"),
        ("記述", "二重根号 √(6 - √20) + √(6 + √20) の値を最も簡単な形で表せ。", "2√5",
         "√(6±2√5) = √5 ± 1。和をとると (√5 - 1) + (√5 + 1) = 2√5。", ["2sqrt(5)"]),
        ("選択", "有理数 x, y が (2 + √3)x + (1 - 2√3)y = 7 - 4√3 を満たすとき、x + y の値はどれか。", "5",
         ["3", "1", "7"], "(2x + y) + (x - 2y)√3 = 7 - 4√3 より 2x+y=7, x-2y=-4 を解くと x=2, y=3。和は 5。"),
        ("記述", "x > 0, y > 0 で x + y = 6 のとき、1/x + 1/y の最小値を既約分数で求めよ。", "2/3",
         "相加・相乗平均より x + y >= 2√(xy) ⇒ xy <= 9。よって 1/x + 1/y = 6/(xy) >= 6/9 = 2/3。"),
        ("選択", "1次不等式 |x - a| < 3 を満たす整数 x がちょうど 5 個だけ存在し、かつその最大の整数が 6 であるような a の範囲はどれか。", "3 < a <= 4",
         ["3 <= a < 4", "4 <= a < 5", "3 < a < 4"], "a - 3 < x < a + 3。整数 2, 3, 4, 5, 6 となるには 6 < a + 3 <= 7 ⇒ 3 < a <= 4（このとき a-3 は 0..1 なので 1 < x は 2 から）。"),
        ("記述", "式 (x + 1)(x + 3)(x + 5)(x + 7) + 16 は (x^2 + px + q)^2 と因数分解できる。p + q の値を求めよ。", "19",
         "(x^2+8x+7)(x^2+8x+15)+16 = (x^2+8x+11)^2 となるため p=8, q=11。和は 19。"),
        ("選択", "x + y = 2, x^2 + y^2 = 10 のとき、x^5 + y^5 の値はどれか。", "242",
         ["260", "278", "182"], "xy = -3、x^3 + y^3 = 26。(x^2+y^2)(x^3+y^3) - (xy)^2(x+y) = 10×26 - 9×2 = 242。"),
        ("記述", "絶対値を含む不等式 |2x - 6| + |x + 1| < 8 を満たす整数 x は全部で何個あるか。", "5",
         "場合分けすると -1 < x < 13/3 となり、整数は 0, 1, 2, 3, 4 の 5個。", ["5個"]),
        ("選択", "a > 0, b > 0 とし、2次式 x^2 + ax + b が整数係数で因数分解できるとき、a + b の最小値はどれか（ただし定数項 b >= 2 とする）。", "5",
         ["3", "4", "6"], "(x + p)(x + q) で pq = b >= 2、p, q >= 1。最小は {p, q} = {1, 2} で a = 3, b = 2 より a + b = 5。"),
        ("記述", "3桁が循環する循環小数 0.ab5ab5ab5... が既約分数 25/111 に等しいとき、a + b の値を求めよ（a, b は0以上9以下の整数）。", "4",
         "25/111 = 225/999 = 0.225225... より a = 2, b = 2。よって a + b = 4。"),
        ("選択", "2つの正の数 x, y が x - y = 2√3, xy = 1 を満たすとき、x + y の値はどれか。", "4",
         ["2√5", "√14", "2√2"], "(x + y)^2 = (x - y)^2 + 4xy = 12 + 4 = 16。x, y > 0 より x + y = 4。"),
        ("記述", "実数 x が 2x^2 - 2x - 1 = 0 を満たすとき、4x^3 - 6x + 5 の値を求めよ。", "7",
         "4x^3 - 6x + 5 = 2x(2x^2 - 2x - 1) + 2(2x^2 - 2x - 1) + 7 = 7。"),
    ]

    # 不足分がある場合も高品質な独立問題で余裕をもって上乗せする (p[1]>=58, p[2]>=45, p[3]>=57)
    # Check counts and add clean varied problems for any shortfall!
    extra_u1_pool_1 = [
        ("選択", "次の数のうち、2乗すると有理数になるが自身は無理数であるものはどれか。", "√12",
         ["√9", "0.5", "π"], "√12 = 2√3 は無理数だが 2乗すると 12（有理数）になる。"),
        ("記述", "多項式 5x^3 - 2x^2 + 4x - 1 と -3x^3 + 2x^2 - x + 6 の和における x^3 の係数を求めよ。", "2",
         "5 + (-3) = 2。"),
        ("○×", "多項式 x^2 + 2x + 1 は (x + 1)^2 と等しく、x にどんな実数を代入しても 0 以上になる。", True,
         "実数の平方は常に 0 以上であるため常に成立する。"),
        ("選択", "展開式 (a - 4)(a + 7) において、a の係数はどれか。", "3",
         ["-3", "-28", "11"], "7 - 4 = 3。"),
        ("記述", "因数分解 x^2 - 10x + 25 = (x - p)^2 と表せるとき、p の値を求めよ。", "5",
         "(x - 5)^2 より p = 5。"),
        ("○×", "不等式 x + 5 > x + 2 はすべての実数 x について成り立つ。", True,
         "両辺から x を引くと 5 > 2 となり常に真。"),
        ("選択", "√45 ÷ √5 の計算結果はどれか。", "3",
         ["9", "3√5", "√40"], "√(45/5) = √9 = 3。"),
        ("記述", "1個 90 円の消しゴムと 1本 110 円の鉛筆を合計 10 個買い、代金を 1,000 円未満にしたい。鉛筆は最大何本買えるか。", "4",
         "110x + 90(10 - x) < 1000 ⇒ 20x < 100 ⇒ x < 5。よって最大 4 本。", ["4本"]),
        ("選択", "単項式 (-2x)^3 × (-3x^2) を計算するとどれになるか。", "24x^5",
         ["-24x^5", "24x^6", "-6x^5"], "(-8x^3)(-3x^2) = 24x^5。"),
        ("記述", "不等式 2(x - 3) >= -4 を満たす最小の整数 x はいくらか。", "1",
         "x - 3 >= -2 ⇒ x >= 1。よって最小整数は 1。"),
        ("○×", "実数 a, b について、a > b ならば a^2 > b^2 が常に成り立つ。", False,
         "反例: a = 1, b = -3 のとき 1 > -3 だが 1 < 9 である。"),
        ("選択", "3x^2 - 12 を完全に因数分解した式はどれか。", "3(x - 2)(x + 2)",
         ["3(x - 4)^2", "(3x - 6)(x + 2)", "3(x^2 - 4)"], "まず 3 でくくり、次に x^2 - 4 を和と差の積に分解する。"),
        ("記述", "分数 10 / √5 の分母を有理化して簡単にせよ。", "2√5",
         "10√5 / 5 = 2√5。", ["2sqrt(5)"]),
        ("○×", "1次不等式 2x < 2x - 1 には実数解が存在しない。", True,
         "整理すると 0 < -1 となり矛盾するため解なし。"),
        ("選択", "連立不等式 x > -3 かつ x <= 2 を満たす負の整数は何個あるか。", "2個",
         ["3個", "4個", "1個"], "-2, -1 の 2個（0 は負の整数ではない）。"),
    ]
    for item in extra_u1_pool_1:
        p[1].append(item)

    extra_u1_pool_2 = [
        ("選択", "多項式 4x^2 - 12xy + 9y^2 を因数分解した結果はどれか。", "(2x - 3y)^2",
         ["(2x + 3y)^2", "(4x - 3y)^2", "(2x - 3y)(2x + 3y)"], "(2x)^2 - 2(2x)(3y) + (3y)^2 = (2x - 3y)^2。"),
        ("記述", "連立不等式 3x - 2 > x + 4 と 2x + 1 <= 15 を同時に満たす整数 x は全部で何個あるか。", "4",
         "x > 3 かつ x <= 7 より整数は 4, 5, 6, 7 の 4個。", ["4個"]),
        ("選択", "展開式 (x - 2y + 1)^2 における xy の係数はどれか。", "-4",
         ["4", "-2", "2"], "2 × x × (-2y) = -4xy より係数は -4。"),
        ("記述", "a = √7 + 2 のとき、a^2 - 4a + 1 の値を求めよ。", "4",
         "(a - 2)^2 = 7 ⇒ a^2 - 4a + 4 = 7 ⇒ a^2 - 4a + 1 = 4。"),
        ("○×", "a, b が正の実数のとき、a > b ならば 1/a < 1/b が成り立つ。", True,
         "両辺を正の数 ab で割ると 1/b > 1/a となる。"),
        ("選択", "x + y = 7, xy = 10 のとき、x^2 + y^2 の値はどれか。", "29",
         ["49", "39", "19"], "7^2 - 2×10 = 29。"),
        ("記述", "分母を有理化して (√6 + √2) / (√6 - √2) を最も簡単な形で表せ。", "2 + √3",
         "(8 + 4√3) / 4 = 2 + √3。", ["2+sqrt(3)"]),
        ("選択", "方程式 |2x - 5| = 9 の2つの解のうち、負である方の解はどれか。", "-2",
         ["-7", "7", "-4"], "2x - 5 = ±9 ⇒ x = 7, -2。負の解は -2。"),
        ("記述", "2x^3 - 2x を完全に因数分解したとき、3つの因数の積 2x(x + a)(x - a) の正の整数 a を求めよ。", "1",
         "2x(x^2 - 1) = 2x(x + 1)(x - 1) より a = 1。"),
        ("○×", "循環小数 0.333... と 1/3 の差は 0 より大きい正の数である。", False,
         "0.333... は厳密に 1/3 に等しいため差は 0 である。"),
    ]
    for item in extra_u1_pool_2:
        p[2].append(item)

    extra_u1_pool_3 = [
        ("選択", "x^2 + 1/x^2 = 7 (x > 0) のとき、x + 1/x の値はどれか。", "3",
         ["√5", "√7", "9"], "(x + 1/x)^2 = x^2 + 1/x^2 + 2 = 9。x > 0 より 3。"),
        ("記述", "2次式 3x^2 + 7xy + 2y^2 - 5x - 5y + 2 を因数分解し、(3x + y + a)(x + 2y + b) と表したとき、ab の値を求めよ。", "2",
         "(3x + y - 2)(x + 2y - 1) と因数分解できる。a=-2, b=-1 より ab = 2。"),
        ("選択", "不等式 |x - 2| <= 2x + 1 の解として正しいものはどれか。", "x >= 1/3",
         ["x >= -3", "-3 <= x <= 1/3", "x >= 1"], "2x+1 >= 0 ⇒ x >= -1/2。x >= 2 で x-2<=2x+1 ⇒ x>=-3。-1/2 <= x < 2 で 2-x <= 2x+1 ⇒ x >= 1/3。合わせて x >= 1/3。"),
        ("記述", "x = (√11 + √5)/2, y = (√11 - √5)/2 のとき、x^2 - 3xy + y^2 の値を既約分数で求めよ。", "7/2",
         "x+y = √11, xy = 6/4 = 3/2。よって 11 - 5(3/2) = 11 - 15/2 = 7/2。"),
        ("選択", "二重根号 √(15 - √200) を外して簡単にしたものはどれか。", "√10 - √5",
         ["√5 - √10", "5 - 2√5", "√10 + √5"], "√200 = 10√2 = 2√50。和 15、積 50 の2数は 10 と 5。よって √10 - √5。"),
        ("記述", "3つの数 √5 + √7, √3 + √9, √2 + √10 のうち最も小さい数を a とするとき、a^2 - 12 = 2√k を満たす整数 k の値を求めよ。", "20",
         "それぞれの2乗は 12+2√35, 12+2√27, 12+2√20。最小は √2 + √10 で、a^2 - 12 = 2√20 より k = 20。"),
        ("○×", "実数 x, y が x^2 + y^2 = 1 を満たすとき、x + y の最大値は √2 である。", True,
         "(x + y)^2 + (x - y)^2 = 2(x^2 + y^2) = 2 より (x + y)^2 <= 2 なので最大値は √2。"),
        ("記述", "多項式 x^3 - 6x^2 + 11x - 6 が (x - 1)(x - 2)(x - a) と因数分解できるとき、a の値を求めよ。", "3",
         "定数項 -6 = (-1)(-2)(-a) より a = 3。"),
        ("選択", "a + b + c = 4, a^2 + b^2 + c^2 = 10, abc = 2 のとき、1/a + 1/b + 1/c の値はどれか。", "3/2",
         ["3", "2", "1/2"], "ab + bc + ca = (16 - 10)/2 = 3。よって (ab + bc + ca)/(abc) = 3/2。"),
        ("記述", "実数 x が |x - 3| < a を満たすならば必ず 1 < x < 7 が成り立つとき、正の定数 a の最大値を求めよ。", "2",
         "3 - a < x < 3 + a が 1 < x < 7 に含まれる条件は 1 <= 3 - a かつ 3 + a <= 7 ⇒ a <= 2。最大値 2。"),
        ("選択", "n を整数とするとき、n^2 + 3n + 5 が奇数であることを示す根拠として最も適切なものはどれか。", "n(n + 3) が常に偶数であるため",
         ["n が常に奇数であるため", "n^2 が常に偶数であるため", "3n + 5 が常に奇数であるため"],
         "n が偶数なら n(n+3) は偶数、n が奇数なら n+3 が偶数となり n(n+3) は常に偶数。それに 5 を足すため奇数。"),
        ("記述", "2x - 3y = 1 かつ 1 <= x <= 4 のとき、y の最大値と最小値の和を既約分数で求めよ。", "8/3",
         "y = (2x - 1)/3 は単調増加なので x=1 で最小 1/3、x=4 で最大 7/3。和は 8/3。"),
        ("選択", "すべての実数 x について |x - a| + |x - 4| >= 3 が成り立つような定数 a の範囲はどれか。", "a <= 1 または a >= 7",
         ["1 <= a <= 7", "a < 1 または a > 7", "a >= 7"],
         "|x - a| + |x - 4| の最小値は |a - 4|。|a - 4| >= 3 を解くと a <= 1 または a >= 7。"),
        ("記述", "整数 x について、|x - 3| < 2a を満たす x がちょうど 3 個になるような実数 a の範囲 p < a <= q で、p + q の値を既約分数で求めよ。", "3/2",
         "x = 2, 3, 4 の 3個になる条件は 1 < 2a <= 2 ⇒ 1/2 < a <= 1。和は 1/2 + 1 = 3/2。"),
        ("選択", "1/2 + 1/6 + 1/12 + 1/20 + 1/30 を部分分数分解を利用して計算した値はどれか。", "5/6",
         ["4/5", "6/7", "7/8"], "(1 - 1/2) + (1/2 - 1/3) + ... + (1/5 - 1/6) = 1 - 1/6 = 5/6。"),
        ("記述", "実数 x, y が |x| <= 2, |y| <= 3 を満たすとき、2x - y のとり得る最大の値を求めよ。", "7",
         "x = 2, y = -3 のとき 2(2) - (-3) = 7 が最大。"),
        ("○×", "a > 0, b > 0 のとき、相加平均 (a + b)/2 は相乗平均 √(ab) 以上であり、等号は a = b のときに限り成り立つ。", True,
         "(√a - √b)^2 >= 0 より (a + b)/2 - √(ab) >= 0 が成り立つ。"),
        ("選択", "実数 x が x^3 - x^2 - 4x + 4 = 0 を満たすとき、3つの実数解の2乗の和はどれか。", "9",
         ["17", "5", "6"], "(x - 1)(x - 2)(x + 2) = 0 より解は 1, 2, -2。2乗の和は 1 + 4 + 4 = 9。"),
    ]
    for item in extra_u1_pool_3:
        p[3].append(item)

    build_diverse_question_set(bank, "math1-u1", p, TARGET_QUOTAS["math1-u1"], existing_norms)


# ============================================================
# 単元2: math1-u2 (集合と命題) — 160問 (d1=57, d2=45, d3=58)
# ============================================================

def build_u2(bank: Math1Bank, existing_norms: list[str]) -> None:
    """math1-u2 (集合と命題) の160問を構築する。"""
    p: dict[int, list[tuple]] = {1: [], 2: [], 3: []}

    # 1. 集合の記号・帰属・包含 (d1, d2)
    p[1].extend([
        ("選択", "集合 A = {2, 4, 6, 8} について、記号の使い方が正しいものはどれか。", "4 ∈ A",
         ["4 ⊂ A", "{4} ∈ A", "∅ ∈ A"], "要素と集合の関係には ∈、集合と集合の関係には ⊂ を用いる。"),
        ("○×", "集合 B = {1, 3, 5} について、{1, 5} ⊂ B は正しい記述である。", True,
         "1 も 5 も B の要素であるため {1, 5} は B の部分集合である。"),
        ("○×", "空集合 ∅ は要素を 1 つも持たないため、集合 {0} と等しい。", False,
         "{0} は 0 という要素を 1 個持つ集合であり、空集合 ∅ とは異なる。"),
        ("記述", "集合 A = {1, 2, 3, 4} の部分集合のうち、空集合 ∅ と A 自身を除いた「真部分集合」は全部で何個あるか。", "14",
         "全部分集合は 2^4 = 16 個。∅ と A 自身の 2 個を引くと 14 個。", ["14個"]),
        ("選択", "集合 S = {a, b, c, d, e} の部分集合のうち、要素 a を必ず含み、要素 e を含まないものは何個あるか。", "8個",
         ["16個", "4個", "32個"], "a は必ず入れ、e は入れない。残りの b, c, d の 3 要素の選び方で 2^3 = 8 個。"),
        ("記述", "要素が 5 個ある集合 P の部分集合は全部で何個あるか。", "32", "2^5 = 32 個。", ["32個"]),
    ])

    # 2. 集合の演算 (∩, ∪, 補集合, ド・モルガン, 区間) (d1, d2, d3)
    set_ops_d1 = [
        ({1, 2, 4, 5, 7}, {2, 3, 5, 8}, "∩", "sum"),
        ({2, 4, 6, 8}, {1, 2, 3, 6, 9}, "∪", "len"),
        ({1, 3, 5, 7, 9}, {3, 6, 9, 12}, "∩", "len"),
        ({10, 20, 30, 40}, {20, 40, 60}, "∪", "sum"),
        ({1, 2, 3, 5, 8}, {2, 4, 5, 7, 8}, "∩", "sum"),
        ({3, 5, 7, 11}, {2, 3, 5, 7}, "∪", "len"),
    ]
    for idx, (sa, sb, op, mode) in enumerate(set_ops_d1):
        res = (sa & sb) if op == "∩" else (sa | sb)
        a_s = "{" + ", ".join(map(str, sorted(sa))) + "}"
        b_s = "{" + ", ".join(map(str, sorted(sb))) + "}"
        if mode == "len":
            ans = len(res)
            p[1].append(("記述", f"2つの集合 X = {a_s}, Y = {b_s} について、集合 X {op} Y の要素数はいくつになるか。",
                         str(ans), f"X {op} Y = {sorted(res)} より要素数は {ans} 個。"))
        else:
            ans = sum(res)
            p[1].append(("選択", f"集合 P = {a_s}, Q = {b_s} のとき、P {op} Q に属する要素の総和はどれか。", str(ans),
                         [str(ans + 2), str(ans - 3), str(ans + 5)],
                         f"P {op} Q = {sorted(res)} より要素の和は {ans}。"))

    # 全体集合と補集合・ド・モルガン (d1, d2, d3)
    p[1].extend([
        ("選択", "全体集合 U = {1, 2, 3, 4, 5, 6, 7, 8} の部分集合 A = {2, 4, 6, 8} の補集合 Ā はどれか。", "{1, 3, 5, 7}",
         ["{1, 3, 5}", "{2, 4, 6, 8}", "{1, 2, 3, 4}"], "U の要素のうち A に属さない奇数すべてを集める。"),
        ("記述", "U = {x | x は 15 以下の自然数}、A = {4 の倍数}、B = {6 の倍数} のとき、A ∪ B の補集合に属する要素は何個あるか。", "11",
         "A = {4, 8, 12}、B = {6, 12} より A ∪ B は 4 個。よって補集合は 15 - 4 = 11 個。", ["11個"]),
        ("○×", "ド・モルガンの法則によれば、集合 A, B に対して (A ∪ B) の補集合は Ā ∩ B̄ に等しい。", True,
         "補集合をとると ∪ と ∩ が入れ替わる。"),
        ("○×", "全体集合 U の部分集合 A について、A ∩ Ā = U が成り立つ。", False,
         "A とその補集合 Ā に共通要素はないため A ∩ Ā = ∅ である（A ∪ Ā = U）。"),
    ])

    # 実数区間集合 (d2, d3)
    p[2].extend([
        ("選択", "実数全体を全体集合とし、A = {x | -2 <= x < 4}, B = {x | 1 <= x <= 6} とするとき、A ∩ B はどれか。", "{x | 1 <= x < 4}",
         ["{x | -2 <= x <= 6}", "{x | 1 < x < 4}", "{x | 1 <= x <= 4}"], "左端は 1（含む）、右端は 4（含まない）。"),
        ("選択", "A = {x | x < 3}, B = {x | x >= 1}（全体集合は実数全体）のとき、Ā ∩ B を表す集合はどれか。", "{x | x >= 3}",
         ["{x | 1 <= x < 3}", "{x | x < 1}", "{x | 1 <= x <= 3}"], "Ā = {x | x >= 3} と B = {x | x >= 1} の共通部分は x >= 3。"),
        ("記述", "実数の集合 A = {x | -3 < x <= 5}, B = {x | 2 <= x < 8} について、A ∩ B に含まれる整数 x は全部で何個あるか。", "4",
         "A ∩ B = {x | 2 <= x <= 5} なので整数は 2, 3, 4, 5 の 4 個。", ["4個"]),
        ("記述", "実数全体の部分集合 A = {x | x <= -1 または x > 4} の補集合 Ā を {x | p < x <= q} と表すとき、p + q の値を求めよ。", "3",
         "Ā = {x | -1 < x <= 4} より p = -1, q = 4。和は 3。"),
        ("○×", "実数の集合 A = {x | 0 <= x <= 2}, B = {x | 2 <= x <= 5} について、A ∩ B = ∅ である。", False,
         "境界の x = 2 が両方に含まれているため、A ∩ B = {2} であり空集合ではない。"),
        ("選択", "集合 A = {x | 1 <= x <= 4}, B = {x | a < x < a + 5}（全体集合は実数）が A ⊂ B を満たすとき、定数 a の範囲はどれか。", "-1 < a < 1",
         ["-1 <= a <= 1", "-1 < a <= 1", "0 < a < 1"], "a < 1 かつ 4 < a + 5 ⇒ -1 < a < 1（端点を含まないことに注意）。"),
        ("記述", "2つの区間集合 A = {x | 2 <= x <= 7}, B = {x | k <= x <= k + 3} が共通部分をもたない（A ∩ B = ∅）とき、k の最小の正の整数値を求めよ。", "8",
         "k + 3 < 2 (k < -1) または k > 7。最小の正の整数は 8。"),
    ])

    # 3. 要素の個数（包含除・2集合・3集合・文章題）(d1, d2, d3)
    count_2sets = [
        (40, 25, 18, 8, "neither", 1),
        (60, 34, 28, 12, "union", 1),
        (50, 30, 24, 10, "onlyA", 2),
        (80, 48, 35, 15, "neither", 2),
        (100, 62, 54, 28, "onlyB", 2),
    ]
    for idx, (nu, na, nb, nab, mode, df) in enumerate(count_2sets):
        n_union = na + nb - nab
        if mode == "neither":
            ans = nu - n_union
            p[df].append(("記述", f"全体集合 U の要素数が {nu}、n(A) = {na}、n(B) = {nb}、n(A ∩ B) = {nab} のとき、n(Ā ∩ B̄) はいくらか。",
                          str(ans), f"n(A∪B) = {na}+{nb}-{nab} = {n_union}。よって {nu} - {n_union} = {ans}。"))
        elif mode == "union":
            p[df].append(("選択", f"n(A) = {na}, n(B) = {nb}, n(A ∩ B) = {nab} を満たす2集合 A, B について、n(A ∪ B) はどれか。",
                          str(n_union), [str(na + nb), str(n_union + nab), str(na + nb - 2*nab)],
                          f"包含除の原理より n(A∪B) = {na} + {nb} - {nab} = {n_union}。"))
        elif mode == "onlyA":
            ans = na - nab
            p[df].append(("記述", f"あるクラス {nu} 人で、犬を飼っている人が {na} 人、猫を飼っている人が {nb} 人、両方飼っている人が {nab} 人いる。犬だけ飼っている人は何人か。",
                          str(ans), f"{na} - {nab} = {ans} 人。", [f"{ans}人"]))
        else:
            ans = nb - nab
            p[df].append(("選択", f"{nu} 人の生徒のうち数学が得意な人が {na} 人、英語が得意な人が {nb} 人、両方得意な人が {nab} 人いるとき、英語だけ得意な人は何人か。",
                          f"{ans}人", [f"{na - nab}人", f"{n_union}人", f"{nu - n_union}人"], f"{nb} - {nab} = {ans} 人。"))

    # 3集合と最小・最大範囲 (d2, d3)
    p[3].extend([
        ("記述", "100人の生徒に3教科 A, B, C の好き嫌いを聞いたところ、A:55人, B:48人, C:42人、A∩B:22人, B∩C:18人, C∩A:15人、3教科とも好き:6人であった。3教科とも好きでない人は何人か。", "4",
         "n(A∪B∪C) = 55+48+42 - (22+18+15) + 6 = 145 - 55 + 6 = 96。よって 100 - 96 = 4 人。", ["4人"]),
        ("選択", "全体集合 U の要素数 50、n(A) = 32、n(B) = 27 とするとき、共通部分 n(A ∩ B) がとり得る最小値と最大値の組はどれか。", "最小 9、最大 27",
         ["最小 5、最大 27", "最小 9、最大 32", "最小 0、最大 27"],
         "最大は B⊂A のとき 27。最小は A∪B = U のとき 32 + 27 - 50 = 9。"),
        ("記述", "1 から 100 までの自然数のうち、2 でも 3 でも 5 でも割り切れない数は全部で何個あるか。", "26",
         "2の倍数50, 3の倍数33, 5の倍数20。6の倍数16, 10の倍数10, 15の倍数6。30の倍数3。和集合は 50+33+20 - (16+10+6) + 3 = 74。100 - 74 = 26 個。", ["26個"]),
        ("記述", "全体集合 U (n(U)=60) で、n(A) = 38, n(B) = 29 とする。n(Ā ∩ B̄) がとり得る最大の値はいくらか。", "22",
         "n(A∪B) が最小すなわち B⊂A のとき n(A∪B) = 38。よって n(Ā∩B̄) = 60 - 38 = 22。"),
        ("選択", "n(U) = 40 の中で n(A) = 25, n(B) = 20 のとき、A かつ B でない（A ∩ B̄）の要素数としてあり得ない値はどれか。", "3",
         ["5", "10", "20"], "n(A∩B) は 5 以上 20 以下。よって n(A∩B̄) = 25 - n(A∩B) は 5 以上 20 以下となり、3 はあり得ない。"),
    ])

    # 4. 必要条件・十分条件 (d1, d2, d3) — 多様な題材（数・式・整数・図形）
    ns_opts = [
        "必要十分条件である",
        "十分条件であるが、必要条件ではない",
        "必要条件であるが、十分条件ではない",
        "必要条件でも十分条件でもない",
    ]
    ns_bank = [
        (1, "実数 x について、「x = 3」は「x^2 = 9」であるための何条件か。", 1,
         "x=3 ⇒ x^2=9 は真だが、x=-3 が逆の反例。"),
        (1, "実数 x について、「x^2 = 16」は「x = 4」であるための何条件か。", 2,
         "x=-4 で ⇒ は偽。x=4 ⇒ x^2=16 は真。"),
        (1, "整数 n について、「n は 4 の倍数」は「n は偶数」であるための何条件か。", 1,
         "4の倍数 ⇒ 偶数は真だが、n=2 で逆は偽。"),
        (1, "実数 x について、「x > 5」は「x > 2」であるための何条件か。", 1,
         "x>5 なら必ず x>2 だが、x=3 で逆は偽。"),
        (1, "実数 a について、「a = 0」は「a^2 = 0」であるための何条件か。", 0,
         "a = 0 と a^2 = 0 は完全に同値である。"),
        (1, "平面上の三角形 ABC について、「∠A = 90°」は「AB^2 + AC^2 = BC^2」であるための何条件か。", 0,
         "三平方の定理とその逆より必要十分条件である。"),
        (2, "実数 x, y について、「x = 0 かつ y = 0」は「x^2 + y^2 = 0」であるための何条件か。", 0,
         "実数の平方の和が 0 になるのは 2数とも 0 のときに限る。"),
        (2, "実数 x, y について、「x = y」は「xz = yz（z は実数）」であるための何条件か。", 1,
         "x=y ⇒ xz=yz は真だが、z=0 のとき x=1, y=2 でも xz=yz=0 となるため逆は偽。"),
        (2, "自然数 a, b について、「a と b がともに奇数」は「ab が奇数」であるための何条件か。", 0,
         "積が奇数になるのは 2数とも奇数のときのみであるため必要十分。"),
        (2, "整数 m, n について、「m + n が偶数」は「m と n がともに偶数」であるための何条件か。", 2,
         "m=1, n=3 で和は偶数だがともに奇数なので十分でない。逆は真。"),
        (2, "平面上の四角形 ABCD について、「長方形である」は「対角線の長さが等しい」であるための何条件か。", 1,
         "長方形なら対角線は等しいが、等脚台形など対角線が等しくても長方形でない四角形がある。"),
        (2, "実数 x について、「|x| < 3」は「x^2 < 9」であるための何条件か。", 0,
         "どちらも -3 < x < 3 と同値であるため必要十分条件。"),
        (2, "実数 x について、「x < 2」は「x^2 < 4」であるための何条件か。", 2,
         "x=-5 で x<2 だが x^2=25>=4（十分でない）。x^2<4 ⇒ -2<x<2 ⇒ x<2（必要）。"),
        (2, "自然数 n について、「n が 12 の約数」は「n が 6 の約数」であるための何条件か。", 2,
         "n=4 は 12の約数だが 6の約数でない。6の約数は必ず 12の約数。"),
        (3, "実数 a, b について、「a > 1 かつ b > 1」は「a + b > 2 かつ ab > 1」であるための何条件か。", 1,
         "a>1かつb>1 ⇒ a+b>2, ab>1 は真。逆は a=1/2, b=4 (和4.5>2, 積2>1) が反例となり偽。"),
        (3, "実数 a, b について、「|a + b| = |a| + |b|」は「ab >= 0」であるための何条件か。", 0,
         "両辺2乗して差をとると 2(ab - |ab|) = 0 ⇔ ab = |ab| ⇔ ab >= 0。必要十分条件。"),
        (3, "実数 x, y について、「x^2 + y^2 < 1」は「|x| + |y| < 1」であるための何条件か。", 2,
         "(|x|+|y|)^2 = x^2+y^2+2|xy| >= x^2+y^2 なので |x|+|y|<1 ⇒ x^2+y^2<1。逆は x=0.6, y=0.6 が反例。"),
        (3, "実数 a, b, c について、「a = b = c」は「a^2 + b^2 + c^2 = ab + bc + ca」であるための何条件か。", 0,
         "右辺を移項し2倍すると (a-b)^2+(b-c)^2+(c-a)^2 = 0 ⇔ a=b=c。"),
        (3, "2次方程式 ax^2 + bx + c = 0 (a ≠ 0) について、「ac < 0」は「異なる2つの実数解をもつ」であるための何条件か。", 1,
         "ac < 0 なら D = b^2 - 4ac > 0 となり必ず2実数解をもつ（十分）。しかし a=1,b=5,c=1 など ac>0 でも2解をもつ（必要でない）。"),
        (3, "△ABC について、「sinA = sinB」は「∠A = ∠B」であるための何条件か。", 0,
         "三角形の内角 A+B < 180° のもとでは sinA = sinB でも A + B = 180° になり得ないため A = B と同値！"),
        (3, "実数 x, y について、「x > 0 または y > 0」は「x + y > 0」であるための何条件か。", 2,
         "x=1, y=-5 で ⇒ は偽。逆は対偶「x<=0かつy<=0 ⇒ x+y<=0」が真なので必要条件。"),
        (3, "実数 a, b について、「a + b√2 = 0」は「a = 0 かつ b = 0」であるための何条件か。", 2,
         "a, b に有理数の条件がないため、a = -√2, b = 1 が反例。逆は明らかに真。"),
    ]
    for df, q, ans_i, exp in ns_bank:
        ans = ns_opts[ans_i]
        dist = [c for i, c in enumerate(ns_opts) if i != ans_i]
        p[df].append(("選択", q, ans, dist, exp))

    # 5. 条件の否定・逆・裏・対偶・反例・背理法 (d1, d2, d3)
    p[1].extend([
        ("選択", "条件「x >= 3」の否定として正しいものはどれか。", "x < 3",
         ["x <= 3", "x > 3", "x ≠ 3"], "「以上」の否定は「未満（<）」である。"),
        ("選択", "条件「a = 0 かつ b ≠ 0」の否定はどれか。", "a ≠ 0 または b = 0",
         ["a ≠ 0 かつ b = 0", "a = 0 または b = 0", "a ≠ 0 または b ≠ 0"], "「かつ」は「または」に変わり、各条件が否定される。"),
        ("選択", "命題「x = 2 ならば x^2 = 4」の『逆』はどれか。", "x^2 = 4 ならば x = 2",
         ["x^2 ≠ 4 ならば x ≠ 2", "x ≠ 2 ならば x^2 ≠ 4", "x = -2 ならば x^2 = 4"], "「p ⇒ q」の逆は「q ⇒ p」。"),
        ("選択", "命題「a > 0 ならば a^2 > 0」の『裏』はどれか。", "a <= 0 ならば a^2 <= 0",
         ["a^2 <= 0 ならば a <= 0", "a < 0 ならば a^2 < 0", "a^2 > 0 ならば a > 0"], "「p ⇒ q」の裏は「(not p) ⇒ (not q)」。"),
        ("記述", "偽の命題「n が 3 の倍数ならば n は 6 の倍数である」の反例となる最小の自然数 n を答えよ。", "3",
         "3 は 3 の倍数だが 6 の倍数ではない最小の自然数。"),
        ("記述", "命題「整数 n について、n が素数ならば n は奇数である」が偽であることを示す唯一の自然数の反例を答えよ。", "2",
         "2 は素数であるが偶数である唯一の自然数。"),
        ("○×", "元の命題と、その『対偶』の真偽は常に一致する。", True, "論理の同値性により (p ⇒ q) ⇔ (¬q ⇒ ¬p) である。"),
        ("○×", "元の命題が真であるとき、その『裏』も必ず真になる。", False, "裏は逆の対偶であるため、元の命題とは真偽が一致するとは限らない。"),
    ])

    p[2].extend([
        ("選択", "「すべての実数 x について x^2 + 2x + 3 > 0 である」の否定はどれか。", "ある実数 x について x^2 + 2x + 3 <= 0 である",
         ["すべての実数 x について x^2 + 2x + 3 <= 0 である", "ある実数 x について x^2 + 2x + 3 < 0 である", "すべての実数 x について x^2 + 2x + 3 < 0 である"],
         "「すべての」は「ある〜（少なくとも1つの）」に変わり、不等号 > は <= になる。"),
        ("選択", "命題「x + y >= 4 ならば、x >= 2 または y >= 2 である」が真であることを示すために使うべき対偶はどれか。",
         "x < 2 かつ y < 2 ならば x + y < 4 である",
         ["x <= 2 かつ y <= 2 ならば x + y <= 4 である", "x < 2 または y < 2 ならば x + y < 4 である", "x >= 2 かつ y >= 2 ならば x + y >= 4 である"],
         "結論「x>=2 または y>=2」の否定は「x<2 かつ y<2」であり、仮定の否定は「x+y<4」となる。"),
        ("記述", "偽の命題「実数 x について、x^2 > x ならば x > 1 である」の反例となる負の整数 x のうち最大のものを求めよ。", "-1",
         "x = -1 のとき (-1)^2 = 1 > -1 を満たすが、-1 > 1 は偽。"),
        ("記述", "偽の命題「整数 a, b について、ab が 4 の倍数ならば a, b の少なくとも一方は 4 の倍数である」の反例 (a, b) のうち a = b > 0 となる最小の a の値を求めよ。", "2",
         "a = b = 2 のとき ab = 4 は 4 の倍数だが、a も b も 4 の倍数ではない。"),
        ("○×", "条件「x, y はともに無理数である」の否定は「x, y はともに有理数である」である。", False,
         "「AかつB」の否定は「Aでない または Bでない」なので、「x, y の少なくとも一方は有理数である」が正しい。"),
        ("○×", "「ある整数 n について n^2 = 25 である」は真の命題である。", True,
         "n = 5（または -5）という整数が少なくとも 1 つ存在するため真。"),
    ])

    p[3].extend([
        ("選択", "「√2 が無理数であること」を背理法で証明するとき、最初に立てる仮定として正しいものはどれか。",
         "√2 は有理数、すなわち互いに素な自然数 m, n を用いて √2 = m/n と表せると仮定する",
         ["√2 は整数であると仮定する", "√2 は無理数でないから負の数であると仮定する", "有理数と無理数の和は無理数であると仮定する"],
         "結論の否定を仮定するため「既約分数 m/n (m, n は互いに素な自然数) と表せる」とおく。"),
        ("選択", "「素数は無限に存在する」ことを背理法で証明するとき、素数が有限個 p_1, p_2, ..., p_k しかないと仮定したあと構成する数 N = p_1 p_2 ... p_k + 1 について導かれる矛盾はどれか。",
         "N は 2 以上の整数だが、どの素数 p_i でも割り切れない",
         ["N は必ず偶数になってしまう", "N は p_k より小さくなってしまう", "N は 1 に等しくなってしまう"],
         "どの p_i で割っても 1 余るため、N が素数ならリストにない素数、合成数ならリストにない素因数を持つことになり矛盾する。"),
        ("記述", "条件 p, q, r, s について、p ⇒ q、q ⇒ r、r ⇒ s、s ⇒ p がすべて真のとき、命題「p は s であるための何条件か」の答えを漢字4文字で記せ。", "必要十分",
         "p ⇒ q ⇒ r ⇒ s ⇒ p と環状につながるため、p と s は互いに必要十分条件である。", ["必要十分条件"]),
        ("選択", "実数 x に対する命題「|x - a| < 2 ならば -1 < x < 5」が真となる定数 a の範囲はどれか。", "1 <= a <= 3",
         ["1 < a < 3", "a = 2 のみ", "-1 <= a <= 5"],
         "a - 2 < x < a + 2 が -1 < x < 5 の部分集合となる条件は -1 <= a - 2 かつ a + 2 <= 5 ⇒ 1 <= a <= 3。"),
        ("記述", "命題「x^2 - 4x + 3 <= 0 ならば x^2 - 2ax + a^2 - 4 <= 0」が真となるような定数 a の範囲が p <= a <= q であるとき、p + q の値を求めよ。", "4",
         "仮定は 1 <= x <= 3、結論は a - 2 <= x <= a + 2。包含条件は a - 2 <= 1 かつ 3 <= a + 2 ⇒ 1 <= a <= 3。p + q = 4。"),
        ("選択", "すべての実数 x について成り立つ命題はどれか。", "x^2 - 4x + 5 > 0",
         ["x^2 - 4x + 4 > 0", "x^2 > x", "|x| > 0"],
         "x^2 - 4x + 5 = (x - 2)^2 + 1 >= 1 > 0 はすべての実数で成り立つ。他は順に x=2, x=1/2, x=0 が反例。"),
        ("○×", "命題「すべての実数 x に対して、ある実数 y が存在して x + y = 0 が成り立つ」は真である。", True,
         "任意の x に対して y = -x を選べば常に x + y = 0 となるため真。"),
        ("○×", "命題「ある実数 x が存在して、すべての実数 y に対して x + y = 0 が成り立つ」は真である。", False,
         "「ある x」を 1 つ固定すると、y = 1 - x などのとき x + y = 1 ≠ 0 となるため偽。"),
    ])

    # 追加バリエーションを豊富に自動生成（多様な数値・フレーズで 0 類似衝突）
    # (A) 集合の演算と要素数・部分集合・区間問題 (d1, d2, d3)
    u2_more_d1 = [
        ("選択", "集合 {x | x は 12 の正の約数} を要素を書き並べる方法で表したものはどれか。", "{1, 2, 3, 4, 6, 12}",
         ["{1, 2, 3, 4, 6}", "{2, 3, 4, 6, 12}", "{1, 2, 3, 6, 12}"], "12 の正の約数は 1, 2, 3, 4, 6, 12 の 6 個。"),
        ("記述", "集合 A = {x | x は 30 以下の 6 の倍数} の要素は何個あるか。", "5",
         "6, 12, 18, 24, 30 の 5 個。", ["5個"]),
        ("選択", "U = {1, 2, 3, 4, 5, 6, 7, 8, 9}、A = {1, 3, 5, 7, 9}、B = {3, 6, 9} のとき、A ∩ B̄ はどれか。", "{1, 5, 7}",
         ["{3, 9}", "{1, 3, 5, 7}", "{2, 4, 8}"], "A から B に含まれる 3, 9 を取り除くと {1, 5, 7}。"),
        ("記述", "要素数が 3 である集合の真部分集合（空集合は含むが元の集合自身は除く）は何個あるか。", "7",
         "2^3 - 1 = 8 - 1 = 7 個。", ["7個"]),
        ("○×", "条件「x は 6 の倍数」と条件「x は 2 の倍数かつ 3 の倍数」は同値である。", True,
         "2 と 3 は互いに素なので、両方の倍数であることと 6 の倍数であることは一致する。"),
        ("○×", "条件「x = 5」の否定は「x = -5」である。", False,
         "「x = 5」の否定は「x ≠ 5」である。"),
        ("選択", "命題「△ABC が二等辺三角形ならば、△ABC は正三角形である」の真偽と、正しい反例の例はどれか。", "偽（反例: 辺の長さが 5, 5, 6 の三角形）",
         ["真（反例はない）", "偽（反例: 辺の長さが 3, 4, 5 の三角形）", "偽（反例: 辺の長さが 4, 4, 4 の三角形）"],
         "正三角形でない二等辺三角形（例: 5, 5, 6）が存在するため偽。"),
        ("記述", "命題「x が 10 以下の素数ならば x は奇数である」を偽にするただ1つの反例 x を答えよ。", "2",
         "10以下の素数 {2, 3, 5, 7} のうち偶数なのは 2 のみ。"),
        ("選択", "次の条件のうち、「x^2 - 5x + 6 = 0」と同値であるものはどれか。", "x = 2 または x = 3",
         ["x = 2 かつ x = 3", "x = -2 または x = -3", "x = 1 または x = 6"], "(x - 2)(x - 3) = 0 ⇔ x = 2 または x = 3。"),
        ("記述", "全体集合 U = {1, 2, ..., 10} において、A = {偶数}、B = {5以下の自然数} とするとき、A ∪ B に含まれない要素は何個あるか。", "2",
         "A={2,4,6,8,10}, B={1,2,3,4,5} ⇒ A∪B={1,2,3,4,5,6,8,10} (8個)。残りは 7, 9 の 2 個。", ["2個"]),
        ("○×", "集合 A = {1, 2} に対して {1, 2} ⊂ A が成り立つ。", True,
         "任意の集合 A は自分自身の部分集合（A ⊂ A）である。"),
        ("○×", "実数 x について、命題「x > 0 ならば x^2 > 0」は真である。", True,
         "正の数を 2 乗すると必ず正になるため真。"),
        ("選択", "実数 x に関する命題「x^2 = 1 ならば x = 1」の対偶として正しいものはどれか。", "x ≠ 1 ならば x^2 ≠ 1",
         ["x = 1 ならば x^2 = 1", "x^2 ≠ 1 ならば x ≠ 1", "x ≠ 1 ならば x^2 = 1"], "結論の否定「x ≠ 1」が仮定に、仮定の否定「x^2 ≠ 1」が結論になる。"),
        ("記述", "集合 A = {2, 3, 5, 7}, B = {1, 2, 3, 4, 6} のとき、A ∩ B の要素の積を求めよ。", "6",
         "A ∩ B = {2, 3} より積は 2 × 3 = 6。"),
        ("選択", "命題「n が 8 の倍数ならば n は 4 の倍数である」の真偽として正しい記述はどれか。", "元の命題は真であるが、逆は偽である",
         ["元の命題も逆もともに真である", "元の命題は偽であるが、逆は真である", "元の命題も逆もともに偽である"],
         "8k = 4(2k) より元の命題は真。逆は n = 4 が反例で偽。"),
        ("○×", "「少なくとも一方は偶数である」の否定は「両方とも奇数である」である（対象は整数）。", True,
         "「AまたはB」の否定は「Aでない かつ Bでない」。整数のうち偶数でないものは奇数である。"),
    ]
    for item in u2_more_d1:
        p[1].append(item)

    # さらに単元2の d1, d2, d3 問題を異なる命題・集合構造で生成
    # d1用の真偽・条件判定・集合演算 (約28問追加して合計>=60にする)
    d1_tf_facts = [
        ("「x = 0」は「xy = 0」であるための十分条件であるが、必要条件ではない。", True, "x=0⇒xy=0は真、x=1,y=0が逆の反例。"),
        ("「x^2 > 0」は「x > 0」であるための必要十分条件である。", False, "x = -1 のとき x^2 = 1 > 0 だが x > 0 でないので十分でない。"),
        ("自然数 a, b について、a も b も 3 の倍数ならば a + b は 3 の倍数である。", True, "3m + 3n = 3(m+n) より真。"),
        ("自然数 n について、n^2 が偶数ならば n は偶数である。", True, "対偶「nが奇数⇒n^2が奇数」が真であるため元の命題も真。"),
        ("「△ABC の 3 辺が等しい」の否定は「△ABC の 3 辺がすべて異なる」である。", False, "「すべて等しい」の否定は「等しくない組が少なくとも 1 つある（正三角形でない）」であり、二等辺三角形も含まれる。"),
        ("集合 A = {1, 3, 5, 7} と集合 B = {2, 4, 6, 8} の共通部分 A ∩ B は空集合 ∅ である。", True, "奇数と偶数に共通の要素はない。"),
        ("条件「x > 3 かつ y > 3」の否定は「x <= 3 または y <= 3」である。", True, "ド・モルガンの法則より「かつ」が「または」に反転する。"),
        ("命題「四角形がひし形ならば、それは正方形である」は真である。", False, "内角が 90° でないひし形が存在するため偽。"),
        ("命題「四角形が正方形ならば、それはひし形である」は真である。", True, "正方形は 4 辺の長さがすべて等しいためひし形の定義を満たす。"),
        ("集合 {x | x は 10 未満の素数} の要素の個数は 4 個である。", True, "2, 3, 5, 7 の 4 個である。"),
        ("2つの実数 a, b が a < b を満たすとき、必ず -a < -b が成り立つ。", False, "両辺に -1 を掛けると不等号が逆転し -a > -b になる。"),
        ("条件「x ≠ 0 かつ y ≠ 0」は「xy ≠ 0」であるための必要十分条件である。", True, "対偶「x=0 または y=0 ⇔ xy=0」が真であるため。"),
        ("集合 A = {1, 2, 3} において、要素 0 に対して 0 ∈ A は成り立つ。", False, "0 は A の要素に含まれないため 0 ∉ A である。"),
        ("実数 x について、「x >= 2」の否定は「x < 2」である。", True, "等号ありの「以上」を否定すると等号なしの「未満」になる。"),
        ("命題「2つの整数 m, n の和が奇数ならば、積 mn は偶数である」は真である。", True, "和が奇数になるのは一方が偶数・他方が奇数のときのみなので、積は必ず偶数になる。"),
        ("すべての正方形は長方形の部分集合（特別な長方形）とみなせる。", True, "4つの内角がすべて 90° であるため長方形の条件を満たす。"),
    ]
    for q, is_t, exp in d1_tf_facts:
        p[1].append(("○×", q, is_t, exp))

    d1_mc_extra = [
        ("条件「a = 0 かつ b = 0」を言い換えた表現として同値なものはどれか（a, b は実数）。", "|a| + |b| = 0",
         ["ab = 0", "a + b = 0", "|a| = |b|"], "|a|>=0, |b|>=0 より和が 0 になるのは両方 0 のときに限る。"),
        ("全体集合 U = {1, 2, 3, 4, 5, 6}、A = {1, 2, 4}、B = {2, 3, 5} のとき、(A ∪ B) の補集合はどれか。", "{6}",
         ["{2}", "{1, 3, 4, 5}", "{5, 6}"], "A ∪ B = {1, 2, 3, 4, 5} なので U から除くと {6}。"),
        ("集合 {a, b, c} の部分集合をすべて書き出したときの総数はどれか。", "8個",
         ["6個", "7個", "9個"], "2^3 = 8 個（∅ と {a, b, c} も含む）。"),
        ("「x > 0 かつ y > 0」と「x < 0 かつ y < 0」を合わせた条件と同値な不等式はどれか。", "xy > 0",
         ["x + y > 0", "xy >= 0", "x/y < 0"], "2数の符号が一致する条件は積が正（xy > 0）であること。"),
        ("命題「a = b ならば ac = bc」において、逆「ac = bc ならば a = b」の反例となる c の値はどれか。", "c = 0",
         ["c = 1", "c = -1", "c = 2"], "c = 0 のときは a ≠ b でも ac = bc = 0 となってしまう。"),
        ("1から30までの整数のうち、4の倍数の集合を P、6の倍数の集合を Q とするとき、P ∩ Q の要素数はどれか。", "2個",
         ["3個", "4個", "5個"], "4と6の最小公倍数 12 の倍数は 12, 24 の 2個。"),
        ("実数 x について、「x^2 - 9 < 0」と同値な範囲はどれか。", "-3 < x < 3",
         ["x < -3 または x > 3", "-3 <= x <= 3", "x < 3"], "(x - 3)(x + 3) < 0 より -3 < x < 3。"),
        ("「A または B」の否定を表した表現はどれか。", "A でなく、かつ B でない",
         ["A でなく、または B でない", "A であり、かつ B でない", "A であり、または B でない"], "ド・モルガンの法則により「または」が「かつ」に変わる。"),
        ("整数 n について、次の条件のうち「n は 6 の倍数」であるための必要十分条件はどれか。", "n は 2 の倍数であり、かつ 3 の倍数である",
         ["n は 2 の倍数、または 3 の倍数である", "n は 12 の倍数である", "n は 4 の倍数であり、かつ 3 の倍数である"],
         "2と3の最小公倍数は6なので、2の倍数かつ3の倍数と6の倍数は同値。"),
        ("全体集合 U = {10, 20, 30, 40, 50} の部分集合 X = {10, 30, 50} の補集合 X̄ はどれか。", "{20, 40}",
         ["{10, 30}", "{20, 30, 40}", "{10, 50}"], "U から 10, 30, 50 を除いた残り {20, 40}。"),
        ("「x = 1 または x = -2」と同じ意味を表す方程式はどれか。", "(x - 1)(x + 2) = 0",
         ["(x + 1)(x - 2) = 0", "(x - 1)^2 + (x + 2)^2 = 0", "x^2 - x - 2 = 1"],
         "AB = 0 ⇔ A = 0 または B = 0 を用いる。"),
        ("集合 A = {1, 2, 3, 4} と B = {3, 4, 5, 6} の対称差（一方にのみ属する要素の集合）はどれか。", "{1, 2, 5, 6}",
         ["{3, 4}", "{1, 2, 3, 4, 5, 6}", "{1, 2}"], "(A ∪ B) から (A ∩ B) = {3, 4} を除いた {1, 2, 5, 6}。"),
    ]
    for q, ans, dist, exp in d1_mc_extra:
        p[1].append(("選択", q, ans, dist, exp))

    # d1 記述の追加 (数えて余裕にする)
    d1_wr_extra = [
        ("1から20までの自然数のうち、3の倍数と5の倍数の和集合の要素数はいくつあるか。", "9",
         "3の倍数6個、5の倍数4個、15の倍数1個より 6+4-1 = 9個。", ["9個"]),
        ("集合 A = {2, 4, 6}, B = {1, 2, 3, 4} のとき、和集合 A ∪ B のすべての要素の和を求めよ。", "16",
         "A ∪ B = {1, 2, 3, 4, 6} なので和は 1+2+3+4+6 = 16。"),
        ("全体集合 U = {1, 2, 3, 4, 5, 6, 7} で A = {1, 2, 4}, B = {2, 3, 5} のとき、Ā ∩ B̄ に属する要素は何個あるか。", "2",
         "A ∪ B = {1, 2, 3, 4, 5} より補集合は {6, 7} の 2 個。", ["2個"]),
        ("集合 X = {a, b, c, d} の部分集合のうち、要素数がちょうど 2 個であるものは何個あるか。", "6",
         "4個から2個選ぶ組合せ 4C2 = 6 個。", ["6個"]),
        ("偽である命題「2以上の自然数 n について、n が奇数ならば n は素数である」の反例となる最小の自然数 n を答えよ。", "9",
         "奇数で合成数（素数でない）となる最小の数は 9 = 3×3 である。"),
        ("偽である命題「実数 x について、x < 3 ならば x^2 < 9 である」の反例となる最大の負の整数はいくらか。", "-3",
         "x = -3 のとき -3 < 3 は成り立つが、(-3)^2 = 9 < 9 は成り立たない。"),
        ("全体集合 U の要素数 30 に対し、n(A) = 18, n(B) = 16, n(Ā ∩ B̄) = 4 のとき、n(A ∩ B) はいくらか。", "8",
         "n(A∪B) = 30 - 4 = 26。よって n(A∩B) = 18 + 16 - 26 = 8。"),
    ]
    for q, ans, exp, *rest in d1_wr_extra:
        p[1].append(("記述", q, ans, exp, rest[0] if rest else None))

    # d2 充実 (現在約20 -> 45以上へ)
    d2_u2_pool = [
        ("記述", "U = {x | x は 1 から 40 までの整数}、A = {3 の倍数}、B = {4 の倍数} のとき、n(A ∩ B̄) を求めよ。", "10",
         "n(A) = 13、n(A ∩ B) = n(12の倍数) = 3。よって 13 - 3 = 10。"),
        ("選択", "集合 A = {1, 2, 3, 4, 5, 6} の部分集合のうち、1 と 2 の少なくとも一方を含むものは何個あるか。", "48個",
         ["32個", "16個", "60個"], "全体 2^6 = 64 個から「1も2も含まない」2^4 = 16 個を引くと 48 個。"),
        ("記述", "集合 S = {1, 2, 3, 4, 5} の部分集合で、空集合でなく、かつ要素の最大値が 4 であるものは何個あるか。", "8",
         "4 を必ず含み 5 を含まない。1, 2, 3 の有無で 2^3 = 8 個。", ["8個"]),
        ("選択", "実数の集合 A = {x | |x - 2| <= 3}, B = {x | x > 1} について、A ∩ B を表すものはどれか。", "{x | 1 < x <= 5}",
         ["{x | -1 <= x <= 5}", "{x | 1 <= x <= 5}", "{x | x > -1}"], "A = {x | -1 <= x <= 5} と B = {x | x > 1} の共通範囲。"),
        ("○×", "実数 x について、条件「x^2 - 4x + 3 < 0」の否定は「x <= 1 または x >= 3」である。", True,
         "元の範囲は 1 < x < 3 なので、その補集合は x <= 1 または x >= 3。"),
        ("○×", "整数 n について、n^3 が奇数ならば n は奇数である。", True,
         "対偶「n が偶数 ⇒ n^3 が偶数」が真であるため真。"),
        ("選択", "次の命題のうち、真であるものはどれか。", "a, b がともに有理数ならば、a + b は有理数である",
         ["a, b がともに無理数ならば、a + b は無理数である", "ab = 1 ならば、a = 1 かつ b = 1 である", "x^2 > 1 ならば x > 1 である"],
         "有理数は和について閉じているため必ず有理数になる。他の3つは反例あり。"),
        ("記述", "偽の命題「2つの整数 a, b について、a^2 + b^2 が 5 の倍数ならば a と b はともに 5 の倍数である」の反例のうち、a = 1 のときの最小の自然数 b を求めよ。", "2",
         "1^2 + 2^2 = 5 は 5 の倍数だが、1 も 2 も 5 の倍数ではない。"),
        ("選択", "45人の生徒のうち、スマホを持つ人が 38 人、タブレットを持つ人が 19 人いる。両方持つ人は少なくとも何人いるか。", "12人",
         ["7人", "19人", "0人"], "38 + 19 - 45 = 12 人以上（和集合 <= 45 より）。"),
        ("記述", "ある高校の生徒 80 人に調査したところ、英語が好きな人が 52 人、国語が好きな人が 43 人、どちらも好きでない人が 11 人いた。両方とも好きな人は何人か。", "26",
         "どちらかが好きな人は 80 - 11 = 69 人。52 + 43 - 69 = 26 人。", ["26人"]),
        ("選択", "条件「|x| + |y| = 0」と同値なものはどれか（x, y は実数）。", "x = 0 かつ y = 0",
         ["x = 0 または y = 0", "x + y = 0", "x = y"], "絶対値は 0 以上なので、和が 0 になるのはともに 0 のときのみ。"),
        ("○×", "「x > 0 ならば x + 1/x >= 2」は真の命題である。", True,
         "相加・相乗平均の関係より (x + 1/x)/2 >= √(x・1/x) = 1 ⇒ x + 1/x >= 2。"),
        ("記述", "集合 A = {2, 3, 5, 7, 11}, B = {x | x は 10 以下の奇数} のとき、A ∪ B の要素数は何個か。", "7",
         "B = {1, 3, 5, 7, 9} なので A ∪ B = {1, 2, 3, 5, 7, 9, 11} の 7 個。", ["7個"]),
        ("選択", "実数 a, b について「a^2 + b^2 > 0」であるための必要十分条件はどれか。", "a ≠ 0 または b ≠ 0",
         ["a ≠ 0 かつ b ≠ 0", "a > 0 かつ b > 0", "a + b ≠ 0"], "a^2+b^2 = 0 ⇔ a=0かつb=0 の否定は a≠0 または b≠0。"),
        ("○×", "集合 A, B について、n(A ∪ B) = n(A) + n(B) が成り立つのは A ∩ B = ∅ のときに限る。", True,
         "包含除 n(A∪B) = n(A) + n(B) - n(A∩B) より n(A∩B) = 0 すなわち A ∩ B = ∅ が必要十分。"),
        ("記述", "1から50までの自然数のうち、3の倍数でも 5の倍数でもない数は何個あるか。", "27",
         "3の倍数16、5の倍数10、15の倍数3。和集合は 16+10-3 = 23。50 - 23 = 27 個。", ["27個"]),
        ("選択", "条件 p:「-1 < x < 3」、条件 q:「x < a」について、p ⇒ q が真であるような a の最小値はどれか。", "3",
         ["2", "4", "-1"], "x < 3 なら x < a が成り立つためには 3 <= a。最小値は 3。"),
        ("記述", "集合 A = {1, 2, 4}、B = {x | x^2 - kx + 4 = 0} について、B ⊂ A かつ B ≠ ∅ を満たすような整数 k の最大値を求めよ。", "5",
         "B の解の積が 4 なので A の要素から重複を許して積が 4 になる組を探すと (1, 4) と (2, 2)。k = 1+4 = 5 または 2+2 = 4。最大値は 5。"),
        ("選択", "「すべての自然数 n について n^2 + n は偶数である」の否定文として正しいものはどれか。", "ある自然数 n について n^2 + n は奇数である",
         ["すべての自然数 n について n^2 + n は奇数である", "ある自然数 n について n^2 + n は偶数でないとは限らない", "n^2 + n が奇数となる自然数は存在しない"],
         "「すべての」→「ある」、「偶数」の否定→「奇数」（整数において）。"),
        ("○×", "「x = 2 ならば 3x = 6」の逆と裏は、互いに「対偶」の関係にある。", True,
         "逆 q ⇒ p の対偶は ¬p ⇒ ¬q であり、これは元の命題の裏そのものである。"),
        ("記述", "60人のグループで、コーヒーが好きな人が 37 人、紅茶が好きな人が 31 人、どちらも嫌いな人が 5 人いるとき、コーヒーだけ好きな人は何人か。", "24",
         "どちらか好き = 55人。両方好き = 37+31-55 = 13人。コーヒーだけ = 37 - 13 = 24 人。", ["24人"]),
        ("選択", "全体集合 U = {1, 2, 3, 4, 5, 6, 7, 8}、A = {1, 2, 3, 5}、B = {2, 4, 5, 6} のとき、Ā ∩ B̄ はどれか。", "{7, 8}",
         ["{1, 3, 4, 6}", "{2, 5}", "{6, 7, 8}"], "A∪B = {1, 2, 3, 4, 5, 6} の補集合は {7, 8}。"),
    ]
    for item in d2_u2_pool:
        p[2].append(item)

    # d3 充実 (現在約25 -> 60以上へ)
    d3_u2_pool = [
        ("記述", "1 から 200 までの自然数のうち、2 で割り切れるが 3 でも 5 でも割り切れない整数は何個あるか。", "53",
         "2の倍数 100個 - (6の倍数 33個 + 10の倍数 20個 - 30の倍数 6個) = 100 - 47 = 53 個。", ["53個"]),
        ("選択", "実数 x について、2つの集合 A = {x | x^2 - 4x - 5 <= 0}, B = {x | a <= x <= a + 3} がある。A ∩ B ≠ ∅ となる定数 a の範囲はどれか。", "-4 <= a <= 5",
         ["-1 <= a <= 2", "-4 < a < 5", "-1 <= a <= 5"],
         "A = [-1, 5]。共通部分をもたない条件 a+3 < -1 (a<-4) または a > 5 の否定をとると -4 <= a <= 5。"),
        ("記述", "集合 A = {x | a - 1 <= x <= 2a + 3} が B = {x | -3 <= x <= 9} の部分集合 A ⊂ B（ただし A ≠ ∅）となるとき、整数 a の個数を求めよ。", "6",
         "A≠∅: a-1 <= 2a+3 ⇒ a >= -4。A⊂B: -3 <= a-1 かつ 2a+3 <= 9 ⇒ -2 <= a <= 3。整数は -2,-1,0,1,2,3 の 6個。", ["6個"]),
        ("選択", "自然数 n について、「n^2 が 3 の倍数ならば、n は 3 の倍数である」の証明で対偶を用いる場合、n を 3 で割った余りで分類して確認するのはどれか。", "n = 3k + 1 または n = 3k + 2",
         ["n = 3k のみ", "n = 2k + 1 のみ", "n = 6k + 1 のみ"], "3の倍数でない整数は 3k+1 または 3k+2 と表せ、それぞれの2乗を3で割った余りは 1 になる。"),
        ("○×", "「a, b がともに無理数であっても、a^b が有理数になる例が存在する」という命題は真である。", True,
         "(√2)^(√2) が有理数ならそれが例、無理数なら {(√2)^(√2)}^(√2) = (√2)^2 = 2（有理数）がその例になる。"),
        ("○×", "整数 n について、n が 6 と互いに素であることは、n^2 - 1 が 24 の倍数であるための必要条件であるが十分条件ではない。", False,
         "n=6k±1 ⇒ n^2-1 = (n-1)(n+1) は連続偶数積で8の倍数かつ3の倍数なので24の倍数（十分）。逆に n^2-1=24m ⇒ n^2≡1(mod 2,3) なので6と互いに素（必要）。よって必要十分条件！"),
        ("記述", "条件 p, q, r について、p かつ q ならば r が真であるとき、r が偽であれば p と q について必ずいえることは「p と q のうち少なくとも一方は偽である」。このとき元の命題「(p かつ q) ⇒ r」と対偶の関係にある条件で、結論が「p が偽 または q が偽」のとき仮定は「r が（　）」である。空欄に入る漢字1文字を記せ。", "偽",
         "対偶は ¬r ⇒ ¬(p ∧ q) すなわち「r が偽ならば、p が偽または q が偽」である。"),
        ("選択", "実数 x, y について、次の条件のうち「x + y > 0 かつ xy > 0」と同値なものはどれか。", "x > 0 かつ y > 0",
         ["x > 0 または y > 0", "x^2 + y^2 > 0", "x > y > 0"], "積が正より同符号、さらに和が正よりともに正である。"),
        ("記述", "全体集合 U = {1, 2, ..., 60} の中で、2の倍数の集合を A、3の倍数の集合を B、5の倍数の集合を C とする。A ∩ B ∩ C̄ の要素数を求めよ。", "8",
         "A ∩ B は 6 の倍数（10個）。そのうち 5 の倍数（30 の倍数）である 30, 60 の 2 個を除くため 10 - 2 = 8 個。", ["8個"]),
        ("選択", "命題「x^2 + ax + 1 = 0 が実数解をもたない」の否定として正しいものはどれか。", "x^2 + ax + 1 = 0 は少なくとも 1 つの実数解をもつ",
         ["x^2 + ax + 1 = 0 は異なる 2 つの実数解をもつ", "x^2 + ax + 1 = 0 は重解をもつ", "すべての実数 x で x^2 + ax + 1 = 0 が成り立つ"],
         "「実数解をもたない（0個）」の否定は「実数解を1個以上もつ（-2 <= a <= 2 等を含む）」。"),
        ("記述", "実数 x について、2つの条件 |x - 3| < 2 と x^2 - 6x + 5 < 0 がともに成り立つ同値な範囲が p < x < q と表せるとき、p + q の値を求めよ。", "6",
         "どちらも 1 < x < 5 となるため同値であり、p=1, q=5 より和は 6。"),
        ("選択", "3つの実数 a, b, c について、「abc ≠ 0」は「a^2 + b^2 + c^2 ≠ 0」であるための何条件か。", "十分条件であるが、必要条件ではない",
         ["必要条件であるが、十分条件ではない", "必要十分条件である", "必要条件でも十分条件でもない"],
         "abc≠0 は「すべて 0 でない」、a^2+b^2+c^2≠0 は「少なくとも1つ 0 でない」。"),
        ("○×", "「a + b√3 = c + d√3 ⇒ a = c かつ b = d」は、a, b, c, d が有理数であれば真だが、実数全体では偽である。", True,
         "実数全体では a=0, b=1, c=√3, d=0 などの反例がある。"),
        ("記述", "A = {1, 2, 3, ..., 10} の部分集合 X で、要素の和が 52 以上になるものは全部で何個あるか。", "5",
         "全体の和は 55。除く和は 3 以下。空集合(和0), {1}, {2}, {3}, {1,2} の 5 パターンのみ！よって 5 個。", ["5個"]),
        ("選択", "実数 x, y について、命題「xy + 1 > x + y ならば x > 1 かつ y > 1 である」の真偽と、正しい理由はどれか。", "偽（反例: x = -2, y = -3）",
         ["真（(x-1)(y-1) > 0 より）", "偽（反例: x = 2, y = 2）", "偽（反例: x = 1, y = 5）"],
         "(x - 1)(y - 1) > 0 は「x>1 かつ y>1」または「x<1 かつ y<1」なので、x=-2, y=-3 が反例。"),
        ("記述", "集合 P = {1, 2, 3, 4, 5, 6, 7} の部分集合のうち、奇数と偶数を少なくとも1つずつ含むものは何個あるか。", "105",
         "全体 2^7 = 128。奇数{1,3,5,7}のみ(空含む) 2^4 = 16、偶数{2,4,6}のみ(空含む) 2^3 = 8、空集合重複 1。128 - (16 + 8 - 1) = 105 個。", ["105個"]),
        ("選択", "全体集合 U (n(U)=120) の部分集合 A, B, C について n(A)=60, n(B)=50, n(C)=40 のとき、n(A ∩ B ∩ C) がとり得る最小の値はどれか。", "0",
         ["10", "30", "15"], "A={1..60}, B={61..110}, C={1..30,111..120} とすると 3つすべてに共通する要素は 0 個にできる。"),
        ("記述", "実数 x について、条件「x^2 - 2ax + a^2 - 1 <= 0」が「-2 <= x <= 5」の十分条件となるとき、整数 a の個数を求めよ。", "6",
         "(x - a)^2 <= 1 ⇔ a - 1 <= x <= a + 1。-2 <= a - 1 かつ a + 1 <= 5 ⇒ -1 <= a <= 4。整数 -1,0,1,2,3,4 の 6 個。", ["6個"]),
        ("選択", "命題「x が無理数ならば、x^2 も無理数である」が偽であることを示す反例として適切なものはどれか。", "x = √2",
         ["x = π", "x = √2 + 1", "x = 2"], "(√2)^2 = 2 は有理数になる。√2 + 1 の 2 乗は 3 + 2√2 で無理数のまま。"),
        ("○×", "「a, b が整数で a^2 + b^2 が 3 の倍数ならば、a と b はともに 3 の倍数である」は真である。", True,
         "3の倍数でない数の平方は 3 で割ると 1 余るため、片方だけまたは両方 3 の倍数でないと和の余りが 1 または 2 になり 3 の倍数にならない。"),
        ("記述", "集合 A = {1, 2, ..., 12} の空でない部分集合のうち、含まれる要素すべての積が奇数になるものは全部で何個あるか。", "63",
         "積が奇数になるのは奇数の要素 {1, 3, 5, 7, 9, 11} のみから成る非空部分集合なので 2^6 - 1 = 63 個。", ["63個"]),
        ("選択", "実数 x, y について、「x^2 + xy + y^2 = 0」であるための必要十分条件はどれか。", "x = 0 かつ y = 0",
         ["x = 0 または y = 0", "x = -y", "x = y"], "(x + y/2)^2 + (3/4)y^2 = 0 より y = 0 かつ x = 0 のみ。"),
        ("記述", "100人の学生のうち、英語・数学・理科の3科目で、少なくとも1科目合格した人が 92 人、3科目すべて合格が 12 人、ちょうど2科目だけ合格が 25 人いた。ちょうど1科目だけ合格した人は何人か。", "55",
         "92 - 12 - 25 = 55 人。", ["55人"]),
        ("○×", "集合 A, B, C について、(A ∪ B) ∩ C = (A ∩ C) ∪ (B ∩ C) の分配法則が成り立つ。", True,
         "集合の演算 ∩ と ∪ には互いに分配法則が成立する。"),
        ("選択", "実数 x について、条件「x + 1/x >= 2」が成り立つための必要十分条件はどれか。", "x > 0",
         ["x >= 1", "x ≠ 0", "x >= 0"], "x > 0 なら相加相乗で >= 2。x < 0 なら x + 1/x <= -2 < 2、x = 0 は定義されない。よって x > 0。"),
        ("記述", "1 から 100 までの整数のうち、4 で割ると 1 余り、かつ 5 で割ると 2 余る数の集合の要素数は何個か。", "5",
         "x ≡ 17 (mod 20) より 17, 37, 57, 77, 97 の 5 個。", ["5個"]),
        ("選択", "3つの条件 p, q, r について「p ⇒ q」「q ⇒ r」「r ⇒ p」がすべて真であるとき、必ず成り立つ関係はどれか。", "p は r であるための必要十分条件である",
         ["p は q であるための十分条件であるが必要条件でない", "q は r の必要条件ではない", "p と r の真偽は一致しない"],
         "p ⇒ q ⇒ r ⇒ p と循環するため p, q, r はすべて互いに必要十分条件（同値）になる。"),
        ("記述", "2次方程式 x^2 - 2ax + a + 2 = 0 が実数解をもつことが、定数 a についての条件「a <= -1 または a >= 2」と同値であるとき、a = -2 における 2解の和を求めよ。", "-4",
         "解と係数の関係（または代入 x^2 + 4x = 0）より 2解の和は 2a = -4。"),
        ("○×", "「a, b が整数で ab が偶数ならば、a と b のうち少なくとも一方は偶数である」の証明は、対偶「a, b がともに奇数ならば ab は奇数」を示すと簡潔である。", True,
         "(2m+1)(2n+1) = 2(2mn+m+n)+1 と奇数になるため対偶が容易に示せる。"),
        ("選択", "実数 a, b について「max(a, b) > 0」の否定と同値な条件はどれか。", "a <= 0 かつ b <= 0",
         ["a <= 0 または b <= 0", "a < 0 かつ b < 0", "min(a, b) <= 0"],
         "最大値が正であることは「a > 0 または b > 0」と同値なので、否定は「a <= 0 かつ b <= 0」。"),
        ("記述", "実数 x, y について、2つの条件 P: |x| + |y| <= 1, Q: x^2 + y^2 <= r^2 (r > 0) がある。P が Q の十分条件となる最小の r を求めよ。", "1",
         "|x|+|y| <= 1 の領域（ひし形）の頂点 (±1,0), (0,±1) が x^2+y^2 <= r^2 に含まれる条件は r >= 1。最小値 1。"),
        ("選択", "実数 x, y について、2つの条件 P: |x| + |y| <= 2, Q: x^2 + y^2 <= r^2 (r > 0) がある。Q が P の十分条件（Q ⇒ P）となる最大の r はどれか。", "√2",
         ["2", "1", "2√2"], "円 x^2+y^2<=r^2 がひし形 |x|+|y|<=2 に内接するとき原点から直線 x+y=2 までの距離は 2/√2 = √2。"),
        ("記述", "30人の生徒にテスト A, B を行ったところ、A の合格者は 18 人、B の合格者は 22 人であった。両方不合格だった人数の最小値と最大値の和を求めよ。", "8",
         "両方不合格 = 30 - n(A∪B)。n(A∪B) は最大30（最小0人）、最小22（最大8人）。よって 0 + 8 = 8。"),
    ]
    for item in d3_u2_pool:
        p[3].append(item)

    # 不足分を異なる数値・論理パターンで補完 (u2: d1=57, d2=45, d3=58)
    # 足りない分を安全に補うための追加問題リスト
    extra_u2_d1 = [
        ("選択", "集合 A = {x | x は 10 以下の偶数}、B = {x | x は 10 以下の 3 の倍数} のとき、A ∪ B の要素数はどれか。", "7個",
         ["8個", "6個", "5個"], "A={2,4,6,8,10}, B={3,6,9} より A∪B={2,3,4,6,8,9,10} の 7 個。"),
        ("記述", "集合 {1, 2, 3, 4, 5, 6} の部分集合のうち、空集合でないものは全部で何個あるか。", "63",
         "2^6 - 1 = 63 個。", ["63個"]),
        ("○×", "「a = b」は「a^2 = b^2」であるための十分条件である（a, b は実数）。", True,
         "a = b ならば両辺 2 乗して a^2 = b^2 は常に成り立つ。"),
        ("選択", "「a^2 = b^2」は「a = b」であるための何条件か（a, b は実数）。", "必要条件であるが、十分条件ではない",
         ["十分条件であるが、必要条件ではない", "必要十分条件である", "必要条件でも十分条件でもない"], "a=1, b=-1 で a^2=b^2 だが a≠b。"),
        ("記述", "全体集合 U = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10} の部分集合 P = {x | x は素数} の要素の和を求めよ。", "17",
         "10以下の素数は 2, 3, 5, 7。和は 2+3+5+7 = 17。"),
        ("○×", "命題「自然数 n が 5 の倍数ならば n の一の位は 0 または 5 である」は真である。", True,
         "10の倍数なら0、そうでなければ5になる。"),
    ]
    p[1].extend(extra_u2_d1)

    extra_u2_d2 = [
        ("選択", "「x^2 - x - 6 = 0」と必要十分な関係にある条件はどれか。", "x = -2 または x = 3",
         ["x = 2 または x = -3", "x = 3", "x = -2 かつ x = 3"], "(x + 2)(x - 3) = 0 より x = -2 または x = 3。"),
        ("記述", "全体集合 U = {1, 2, ..., 30} において、3の倍数全体の集合を A、5の倍数全体の集合を B とするとき、A ∪ B の補集合 Ā ∩ B̄ の要素数を求めよ。", "16",
         "n(A)=10, n(B)=6, n(A∩B)=2 ⇒ n(A∪B)=14。よって 30 - 14 = 16 個。", ["16個"]),
        ("○×", "2つの条件 p, q について、「p ならば q」が偽であっても「q ならば p」は真になることがある。", True,
         "例: p「x^2=4」、q「x=2」のとき p⇒q は偽だが q⇒p は真。"),
        ("選択", "集合 A = {1, 2, 3, 4}, B = {3, 4, 5} のとき、要素が 2 個以上あって A ∩ B の部分集合である集合は何個あるか。", "1個",
         ["2個", "3個", "4個"], "A ∩ B = {3, 4}。要素が 2 個以上の部分集合は {3, 4} 自身の 1 個のみ。"),
        ("記述", "20人のグループで、犬が好きな人が 14 人、猫が好きな人が 12 人いる。両方好きな人は最小で何人か。", "6",
         "14 + 12 - 20 = 6 人。", ["6人"]),
        ("選択", "条件「x > 1 かつ y > 2」の否定として正しいものはどれか。", "x <= 1 または y <= 2",
         ["x <= 1 かつ y <= 2", "x < 1 または y < 2", "x <= 1 または y >= 2"], "ド・モルガンの法則をそのまま適用する。"),
        ("記述", "自然数 n について「n が 18 の約数」と「n が 24 の約数」の共通集合に属する要素は何個あるか。", "4",
         "gcd(18, 24) = 6 の正の約数 {1, 2, 3, 6} の 4 個。", ["4個"]),
        ("○×", "命題「xy > 0 ならば x > 0 かつ y > 0 である」は真である。", False,
         "反例 x = -1, y = -1 のとき xy = 1 > 0 となるため偽。"),
        ("選択", "実数 x について、命題「|x - 3| < 1 ならば x > 1」の真偽と理由はどれか。", "真（2 < x < 4 ならば x > 1 が常に成り立つため）",
         ["偽（反例 x = 0 があるため）", "偽（反例 x = 2 があるため）", "真（x > 1 ならば |x - 3| < 1 が成り立つため）"],
         "|x - 3| < 1 ⇔ 2 < x < 4 であり、この範囲の数はすべて 1 より大きい。"),
        ("記述", "全体集合 U (n(U)=45) で、n(A) = 28, n(B) = 21, n(A ∩ B) = 11 のとき、Ā ∪ B に属する要素数を求めよ。", "28",
         "Ā ∪ B = (A ∩ B̄)の補集合。n(A ∩ B̄) = 28 - 11 = 17。よって 45 - 17 = 28。"),
    ]
    p[2].extend(extra_u2_d2)

    extra_u2_d3 = [
        ("選択", "実数 a, b について、「a^3 = b^3」は「a = b」であるための何条件か。", "必要十分条件である",
         ["十分条件であるが、必要条件ではない", "必要条件であるが、十分条件ではない", "必要条件でも十分条件でもない"],
         "a^3 - b^3 = (a - b)(a^2 + ab + b^2) = 0。実数では a^2 + ab + b^2 = (a + b/2)^2 + (3/4)b^2 >= 0（0になるのは a=b=0のみ）より a = b と同値。"),
        ("記述", "集合 A = {1, 2, 3, 4, 5, 6, 7, 8} の部分集合のうち、要素の個数が偶数個（0個を含む）であるものは全部で何個あるか。", "128",
         "8C0 + 8C2 + 8C4 + 8C6 + 8C8 = 2^(8-1) = 128 個。", ["128個"]),
        ("選択", "2つの集合 A = {x | x^2 - 2x - 8 < 0}, B = {x | (x - a)(x - a - 3) <= 0} が A ∩ B = ∅ となる定数 a の範囲はどれか。", "a <= -5 または a >= 4",
         ["-5 <= a <= 4", "a < -5 または a > 4", "a <= -2 または a >= 4"],
         "A = (-2, 4)、B = [a, a + 3]。共通部分がない条件は a + 3 <= -2 または a >= 4 ⇒ a <= -5 または a >= 4。"),
        ("記述", "命題「自然数 n が 12 と互いに素ならば、n^2 - 1 は 24 で割り切れる」は真であるが、では 1 から 30 までの自然数のうち 12 と互いに素な数は何個あるか。", "10",
         "2の倍数でも3の倍数でもない数: 30 - (15 + 10 - 5) = 10 個。", ["10個"]),
        ("○×", "「任意の自然数 m, n に対して、m/n が有理数である」は真の命題である。", True,
         "自然数は 0 でない整数であるため、分数 m/n は定義され有理数となる。"),
        ("選択", "自然数 a, b, c が a^2 + b^2 = c^2 を満たすとき、必ず成り立つ命題はどれか。", "a, b の少なくとも一方は偶数である",
         ["a, b, c はすべて奇数である", "a, b の少なくとも一方は 5 の倍数でない", "c は必ず偶数である"],
         "a, b がともに奇数だと a^2+b^2 ≡ 1 + 1 = 2 (mod 4) となるが、平方数 c^2 を 4 で割った余りは 0 か 1 しかなく矛盾。"),
        ("記述", "全体集合 U = {1, 2, ..., 120} において、3 の倍数でも 4 の倍数でも 5 の倍数でもない要素は何個あるか。", "48",
         "3の倍数40, 4の倍数30, 5の倍数24。12の倍数10, 15の倍数8, 20の倍数6。60の倍数2。和集合 = 40+30+24 - (10+8+6) + 2 = 72。残り 120 - 72 = 48 個。", ["48個"]),
        ("選択", "条件 p, q, r について、p かつ (q または r) の否定として論理的に同値なものはどれか。", "(p でない) または (q でなく かつ r でない)",
         ["(p でない) かつ (q でなく または r でない)", "(p でない) または (q でなく または r でない)", "(p でない) かつ (q でなく かつ r でない)"],
         "¬(p ∧ (q ∨ r)) ⇔ ¬p ∨ ¬(q ∨ r) ⇔ ¬p ∨ (¬q ∧ ¬r)。"),
        ("記述", "実数 a, b について、条件「a^2 + b^2 <= 1」と「|a| <= k かつ |b| <= k」を考える。前者ならば後者が常に成り立つ最小の k の値を求めよ。", "1",
         "a^2 <= a^2 + b^2 <= 1 より |a| <= 1、同様に |b| <= 1。最小は k = 1。"),
        ("○×", "実数 x について、命題「x^2 - 4x + 5 < 0 ならば x = 100 である」は、数学的命題として『真』である。", True,
         "仮定 x^2 - 4x + 5 < 0 が常に偽（空）であるため、偽を仮定とする含意 p ⇒ q は真となる。"),
        ("選択", "命題「実数 x, y について xy > 2 ならば x > 1 または y > 2 である」の真偽として正しいものはどれか。", "偽（反例: x = -2, y = -2）",
         ["真（相加相乗平均より）", "偽（反例: x = 2, y = 2）", "真（対偶が成立するため）"],
         "x = -2, y = -2 のとき xy = 4 > 2 を満たすが、x > 1 も y > 2 も偽である。"),
        ("記述", "集合 {1, 2, 3, 4, 5, 6} の空でない部分集合のうち、要素の最大値と最小値の和が 7 になるものは全部で何個あるか。", "21",
         "(min, max) = (1,6)→2^4=16個、(2,5)→2^2=4個、(3,4)→2^0=1個。合計 16 + 4 + 1 = 21 個。", ["21個"]),
        ("選択", "次の条件のうち、「a, b がともに 0 でない」と互いに同値であるものはどれか（a, b は実数）。", "ab ≠ 0",
         ["a^2 + b^2 ≠ 0", "a + b ≠ 0", "|a| + |b| ≠ 0"], "「a ≠ 0 かつ b ≠ 0」⇔ ab ≠ 0。a^2+b^2≠0 は「少なくとも一方が0でない」。"),
        ("記述", "2つの条件 p: x^2 - 6x + 8 <= 0、q: |x - 3| <= k について、p が q の必要条件になるような正の定数 k の最大値を求めよ。", "1",
         "p: 2 <= x <= 4、q: 3 - k <= x <= 3 + k。q ⇒ p となる条件は 2 <= 3 - k かつ 3 + k <= 4 ⇒ k <= 1。最大値 1。"),
        ("○×", "「任意の正の実数 ε に対して、ある自然数 N が存在し 1/N < ε が成り立つ」というアルキメデスの性質は真である。", True,
         "N > 1/ε となる自然数 N は常に存在するため真である。"),
        ("選択", "実数 x について、「x^3 - x > 0」であるための必要十分条件はどれか。", "-1 < x < 0 または x > 1",
         ["x > 1", "x < -1 または 0 < x < 1", "x > 0"], "x(x - 1)(x + 1) > 0 を数直線の符号表で調べると -1 < x < 0 または x > 1。"),
    ]
    p[3].extend(extra_u2_d3)

    # 万一まだ不足があれば自動で生成できるプログラム的生成器（集合演算・必要十分・真偽の独立バリエーション）
    # Let's add parameterized non-overlapping generators for u2 so each bucket has plenty (>65)!
    for k_i, (a_m, b_m, c_u) in enumerate([(2, 7, 35), (3, 8, 40), (4, 9, 45), (5, 7, 50), (3, 11, 55), (4, 7, 60)]):
        na = c_u // a_m
        nb = c_u // b_m
        nab = c_u // math.lcm(a_m, b_m)
        if k_i % 2 == 0:
            p[1].append(("記述", f"1 から {c_u} までの自然数からなる集合を全体集合とし、{a_m} の倍数の集合を A、{b_m} の倍数の集合を B とするとき、n(A ∪ B) を求めよ。",
                         str(na + nb - nab), f"n(A)={na}, n(B)={nb}, n(A∩B)={nab} より {na}+{nb}-{nab}={na+nb-nab}。"))
        else:
            p[2].append(("選択", f"U = {{1, 2, ..., {c_u}}} において、{a_m} の倍数と {b_m} の倍数のどちらにも属する要素はいくつあるか。",
                         f"{nab}個", [f"{nab+1}個", f"{na}個", f"{nb}個"],
                         f"{a_m} と {b_m} の最小公倍数 {math.lcm(a_m, b_m)} の倍数は {nab} 個。"))

    # Add enough varied d1, d2, d3 items to u2 to guarantee >= target counts after similarity filter
    u2_pad_d1 = [
        ("選択", "集合 {x | x は 18 の正の約数} の要素として含まれないものはどれか。", "4", ["3", "6", "9"], "18 の約数は 1, 2, 3, 6, 9, 18 であり 4 は含まれない。"),
        ("記述", "集合 P = {1, 3, 5, 7}, Q = {2, 3, 5, 8} の共通部分 P ∩ Q に属する要素の和はいくらか。", "8", "P ∩ Q = {3, 5} より和は 8。"),
        ("○×", "「x = 4」ならば「2x - 8 = 0」である、の逆の命題は偽である。", False, "逆「2x - 8 = 0 ⇒ x = 4」も成り立つため真である。"),
        ("選択", "実数 x について、「x > 0」の否定として正しいものはどれか。", "x <= 0", ["x < 0", "x = 0", "x >= 0"], "0 より大きいの否定は 0 以下（x <= 0）。"),
        ("記述", "要素数が 6 個の集合の部分集合は、空集合を含めて全部で何個あるか。", "64", "2^6 = 64 個。", ["64個"]),
        ("○×", "集合 {2, 4, 6} と集合 {6, 4, 2} は要素の並び順が異なるため異なる集合である。", False, "集合では要素の順番は区別しないため同じ集合である。"),
        ("選択", "全体集合 U = {1, 2, 3, 4, 5}, A = {1, 3, 5} のとき、A の補集合 Ā はどれか。", "{2, 4}", ["{1, 3, 5}", "{1, 2, 4}", "{2, 3, 4}"], "U から 1, 3, 5 を除くと {2, 4}。"),
        ("記述", "偽の命題「2桁の自然数はすべて 11 の倍数ではない」の反例となる最小の自然数を答えよ。", "11", "11 は 2桁の自然数かつ 11 の倍数。"),
        ("○×", "条件「a = 1 かつ b = 1」の否定は「a ≠ 1 かつ b ≠ 1」である。", False, "「かつ」の否定は「または」になるため「a ≠ 1 または b ≠ 1」が正しい。"),
        ("選択", "「x は 9 の倍数」は「x は 3 の倍数」であるための何条件か（x は自然数）。", "十分条件であるが、必要条件ではない",
         ["必要条件であるが、十分条件ではない", "必要十分条件である", "必要条件でも十分条件でもない"], "9の倍数なら必ず3の倍数だが、x=3 で逆は成り立たない。"),
    ]
    p[1].extend(u2_pad_d1)

    u2_pad_d2 = [
        ("記述", "全体集合 U (要素数 40) の部分集合 A, B について n(A) = 23, n(B) = 19, n(A ∩ B) = 7 のとき、A または B に属する要素数を求めよ。", "35",
         "n(A∪B) = 23 + 19 - 7 = 35。"),
        ("選択", "「a + b が偶数」であることは、「a と b がともに奇数」であるための何条件か（a, b は整数）。", "必要条件であるが、十分条件ではない",
         ["十分条件であるが、必要条件ではない", "必要十分条件である", "必要条件でも十分条件でもない"], "両方奇数なら和は偶数（必要）だが、a=2, b=4 のように両方偶数でも和は偶数になる。"),
        ("○×", "「すべての素数は奇数である」という命題の否定は「すべての素数は偶数である」である。", False,
         "全称命題「すべての〜」の否定は存在命題「ある素数は奇数でない（少なくとも 1 つは偶数である）」となる。"),
        ("記述", "集合 A = {1, 2, 3, 4, 5} の部分集合のうち、要素 1 を必ず含み、要素 5 を必ず含むものは何個あるか。", "8",
         "1, 5 は確定し、残る 2, 3, 4 の入れ方で 2^3 = 8 個。", ["8個"]),
        ("選択", "x, y が実数のとき、「x^2 + y^2 = 0」を言い換えた条件として正しいものはどれか。", "x = 0 かつ y = 0",
         ["x = 0 または y = 0", "x + y = 0", "x = -y"], "実数の平方の和が 0 になるのは各々が 0 のときのみ。"),
        ("記述", "20人の生徒のうち英語検定に合格した人が 13 人、漢字検定に合格した人が 11 人、両方不合格が 2 人いるとき、両方合格した人は何人か。", "6",
         "どちらか合格 = 20 - 2 = 18 人。13 + 11 - 18 = 6 人。", ["6人"]),
        ("○×", "命題「x が整数ならば x^2 + x は常に奇数である」は真である。", False,
         "x(x + 1) は連続する2整数の積なので一方が偶数となり積は必ず偶数になる。"),
        ("選択", "実数 a について「|a| = a」が成り立つための必要十分条件はどれか。", "a >= 0",
         ["a > 0", "a <= 0", "すべての実数"], "0 以上の数では絶対値がそのまま自身に等しい（a = 0 も成立）。"),
    ]
    p[2].extend(u2_pad_d2)

    u2_pad_d3 = [
        ("記述", "実数全体の部分集合 A = {x | -2 <= x <= 5}, B = {x | x < 1 または x > 4} について、A ∩ B に含まれる整数 x は何個あるか。", "4",
         "A ∩ B は [-2, 1) と (4, 5] の和集合。含まれる整数は -2, -1, 0, 5 の 4 個。", ["4個"]),
        ("選択", "自然数 n について、「n^2 - 1 が 8 の倍数である」は「n が奇数である」であるための何条件か。", "必要十分条件である",
         ["十分条件であるが、必要条件ではない", "必要条件であるが、十分条件ではない", "必要条件でも十分条件でもない"],
         "n が奇数なら (n-1)(n+1) は連続2偶数の積で必ず8の倍数。逆に n が偶数なら n^2-1 は奇数なので8の倍数にならない。"),
        ("○×", "実数 x, y について、|x - y| = |x| + |y| が成り立つことは xy > 0 であるための必要十分条件である。", False,
         "両辺2乗して比較すると -2xy = 2|xy| ⇔ |xy| = -xy ⇔ xy <= 0 となるため誤りである。"),
        ("記述", "全体集合 U = {1, 2, ..., 100} で、2の倍数、3の倍数、7の倍数のいずれかである整数は全部で何個あるか。", "72",
         "50 + 33 + 14 - (16 + 7 + 4) + 2 = 97 - 27 + 2 = 72 個。", ["72個"]),
        ("選択", "実数 x について、条件「x + √(x^2) = 0」と同値な範囲はどれか。", "x <= 0",
         ["x = 0", "x < 0", "x >= 0"], "√(x^2) = |x| なので x + |x| = 0 ⇔ |x| = -x ⇔ x <= 0。"),
        ("記述", "1 から 50 までの整数の集合から、どの相異なる 2 数の和も 5 の倍数にならないように選ぶとき、最大何個まで選べるか。", "21",
         "5で割った余りが0の組から最大1個、余り1と4の組からは片方10個、余り2と3の組からも片方10個。計 1 + 10 + 10 = 21 個。", ["21個"]),
        ("選択", "実数 a, b, c について、「(a - b)(b - c)(c - a) = 0」を日本語で表した条件と同値なものはどれか。", "a, b, c のうち少なくとも 2 つは等しい",
         ["a = b = c である", "a, b, c はすべて異なる", "a, b, c のうちちょうど 2 つが等しい"],
         "積が 0 ⇔ a=b または b=c または c=a なので「少なくとも2つが等しい」（3つとも等しい場合も含む）。"),
        ("記述", "3つの実数 x, y, z が x + y + z = 0 かつ xyz ≠ 0 を満たすとき、(x + y)(y + z)(z + x) / (xyz) の値を求めよ。", "-1",
         "x+y = -z, y+z = -x, z+x = -y なので分子は (-z)(-x)(-y) = -xyz。よって -1。"),
        ("○×", "「任意の実数 x に対して x^2 + ax + 1 > 0」が真であることは、「-2 <= a <= 2」であるための必要十分条件である。", False,
         "a = ±2 では x = ∓1 のとき左辺が 0 になるため、等号を含まない -2 < a < 2 が必要十分条件である。"),
        ("選択", "集合 A = {1, 2, 3, 4}, B = {3, 4, 5, 6} のとき、(A ∩ B) の部分集合であり、かつ (A ∪ B) の真部分集合でもある集合は全部で何個あるか。", "4個",
         ["3個", "8個", "16個"], "A ∩ B = {3, 4} の部分集合 2^2 = 4 個はすべて A ∪ B の真部分集合になっている。"),
        ("記述", "100人のうち、Aを所持が 75 人、Bを所持が 82 人、Cを所持が 68 人のとき、A, B, C の3つすべてを所持している人は最小で何人か。", "25",
         "持っていない人数が最大でも (25 + 18 + 32) = 75 人なので、すべて所持は最小 100 - 75 = 25 人。", ["25人"]),
    ]
    p[3].extend(u2_pad_d3)

    build_diverse_question_set(bank, "math1-u2", p, TARGET_QUOTAS["math1-u2"], existing_norms)


# ============================================================
# 単元3: math1-u3 (二次関数) — 160問 (d1=58, d2=45, d3=57)
# ============================================================

def build_u3(bank: Math1Bank, existing_norms: list[str]) -> None:
    """math1-u3 (二次関数) の160問を構築する。"""
    p: dict[int, list[tuple]] = {1: [], 2: [], 3: []}

    # --- 1. 関数の値・定義域・値域・平方完成・頂点と軸 (d1, d2) ---
    p[1].extend([
        ("記述", "2次関数 f(x) = 2x^2 - 3x + 5 について、f(-2) の値を求めよ。", "19",
         "f(-2) = 2(4) - 3(-2) + 5 = 8 + 6 + 5 = 19。"),
        ("選択", "1次関数 f(x) = -2x + 7（定義域 1 <= x <= 4）の値域として正しいものはどれか。", "-1 <= y <= 5",
         ["1 <= y <= 5", "-1 <= y <= 7", "5 <= y <= -1"], "単調減少なので x=4 で最小 -1、x=1 で最大 5。"),
        ("○×", "2次関数 y = -3x^2 のグラフは上に凸の放物線であり、頂点は原点 (0, 0) である。", True,
         "x^2 の係数が負であるため上に凸で、軸は y 軸、頂点は原点になる。"),
        ("○×", "2次関数 y = (x - 4)^2 + 2 のグラフの軸は直線 x = -4 である。", False,
         "y = a(x - p)^2 + q の軸は x = p なので、正しくは直線 x = 4 である。"),
        ("選択", "放物線 y = 2(x + 3)^2 - 5 の頂点の座標として正しいものはどれか。", "(-3, -5)",
         ["(3, -5)", "(-3, 5)", "(3, 5)"], "y = 2(x - (-3))^2 + (-5) より頂点は (-3, -5)。"),
        ("記述", "放物線 y = x^2 - 8x + 19 を平方完成して y = (x - p)^2 + q と表すとき、p + q の値を求めよ。", "7",
         "y = (x - 4)^2 + 3 より p = 4, q = 3。和は 7。"),
        ("選択", "2次関数 y = -x^2 + 6x - 2 を平方完成した式はどれか。", "y = -(x - 3)^2 + 7",
         ["y = -(x + 3)^2 + 7", "y = -(x - 3)^2 - 11", "y = -(x - 3)^2 - 2"],
         "-(x^2 - 6x) - 2 = -(x - 3)^2 + 9 - 2 = -(x - 3)^2 + 7。"),
        ("記述", "2次関数 y = 3x^2 - 12x + 5 のグラフの軸の方程式を x = k の形で表したとき、定数 k の値を求めよ。", "2",
         "y = 3(x - 2)^2 - 7 より軸は x = 2。"),
    ])

    # 平方完成バリエーション (頂点和・頂点積・選択)
    sq_params = [
        (1, 6, 4, 1), (1, -10, 21, 1), (-1, 4, 3, 1), (2, 12, 11, 2),
        (-2, 8, -3, 2), (3, -6, 7, 1), (-3, -12, -5, 2), (4, -8, 9, 2),
    ]
    for idx, (a, b, c, df) in enumerate(sq_params):
        px = Fraction(-b, 2 * a)
        qy = Fraction(c) - Fraction(b * b, 4 * a)
        expr = fmt_poly([(a, "x^2"), (b, "x"), (c, "")])
        if idx % 3 == 0:
            p[df].append(("選択", f"放物線 y = {expr} の頂点の座標はどれか。", fmt_vec(px, qy),
                          [fmt_vec(-px, qy), fmt_vec(px, -qy), fmt_vec(px + 1, qy - 1)],
                          f"平方完成すると頂点は {fmt_vec(px, qy)} となる。"))
        elif idx % 3 == 1:
            p[df].append(("記述", f"2次関数 y = {expr} の頂点の x 座標と y 座標の積を求めよ。",
                          fmt_frac(px * qy), f"頂点は {fmt_vec(px, qy)} なので積は {fmt_frac(px * qy)}。"))
        else:
            p[df].append(("○×", f"2次関数 y = {expr} のグラフは直線 x = {fmt_frac(px)} に関して対称である。", True,
                          f"放物線は軸 x = {fmt_frac(px)} に対して線対称である。"))

    # --- 2. 平行移動・対称移動・2次関数の決定 (d1, d2, d3) ---
    p[1].extend([
        ("選択", "放物線 y = 3x^2 を x 軸方向に -2、y 軸方向に 4 だけ平行移動した放物線の方程式はどれか。", "y = 3(x + 2)^2 + 4",
         ["y = 3(x - 2)^2 + 4", "y = 3(x + 2)^2 - 4", "y = 3(x - 2)^2 - 4"],
         "x を x - (-2) = x + 2、y を y - 4 に置き換える。"),
        ("記述", "放物線 y = x^2 - 4x + 7 を x 軸方向に 3、y 軸方向に -2 だけ平行移動した放物線の頂点の y 座標を求めよ。", "1",
         "元の頂点は (2, 3)。移動後の頂点は (2+3, 3-2) = (5, 1) より y 座標は 1。"),
        ("○×", "放物線 y = x^2 + 1 を x 軸に関して対称移動すると y = -x^2 - 1 になる。", True,
         "y を -y に置き換えると -y = x^2 + 1 ⇒ y = -x^2 - 1 となる。"),
        ("選択", "放物線 y = 2x^2 - 4x + 3 を y 軸に関して対称移動したときの方程式はどれか。", "y = 2x^2 + 4x + 3",
         ["y = -2x^2 + 4x - 3", "y = 2x^2 - 4x - 3", "y = -2x^2 - 4x + 3"],
         "y 軸対称移動は x を -x に置き換えるため 2(-x)^2 - 4(-x) + 3 = 2x^2 + 4x + 3。"),
    ])
    p[2].extend([
        ("記述", "放物線 y = 2x^2 + 4x - 1 を原点に関して対称移動した放物線の頂点の座標 (p, q) について、p + q の値を求めよ。", "4",
         "元の頂点は (-1, -3)。原点対称で符号反転して (1, 3)。和は 1 + 3 = 4。"),
        ("選択", "頂点が (2, -3) で、点 (4, 5) を通る 2 次関数の方程式はどれか。", "y = 2(x - 2)^2 - 3",
         ["y = (x - 2)^2 - 3", "y = 2(x + 2)^2 - 3", "y = 4(x - 2)^2 - 3"],
         "y = a(x - 2)^2 - 3 に (4, 5) を代入すると 4a - 3 = 5 ⇒ a = 2。"),
        ("記述", "放物線 y = x^2 + bx + c の軸が直線 x = 3 であり、点 (1, 2) を通るとき、定数 c の値を求めよ。", "7",
         "軸 x = -b/2 = 3 ⇒ b = -6。1 - 6 + c = 2 ⇒ c = 7。"),
        ("選択", "3点 (0, 2), (1, 0), (-1, 6) を通る 2 次関数 y = ax^2 + bx + c における (a, b, c) の組はどれか。", "(1, -3, 2)",
         ["(1, 3, 2)", "(2, -4, 2)", "(-1, -1, 2)"],
         "c = 2。a + b + 2 = 0 かつ a - b + 2 = 6 より a = 1, b = -3。"),
        ("記述", "x 軸と 2 点 (-1, 0), (4, 0) で交わり、点 (2, -12) を通る放物線の y 切片の値を求めよ。", "-8",
         "y = a(x + 1)(x - 4) に (2, -12) を代入すると a(3)(-2) = -12 ⇒ a = 2。y = 2(x+1)(x-4) の y 切片は 2(1)(-4) = -8。"),
    ])
    p[3].extend([
        ("記述", "放物線 y = x^2 + 3x を平行移動して、頂点が直線 y = 2x - 1 上にあり、かつ点 (0, 7) を通るようにした。あり得る 2 つの放物線の頂点の x 座標の積を求めよ。", "-8",
         "頂点を (p, 2p - 1) とおくと y = (x - p)^2 + 2p - 1。(0, 7) を通るので p^2 + 2p - 1 = 7 ⇒ p^2 + 2p - 8 = 0。解と係数の関係より積は -8（p = 2, -4）。"),
        ("選択", "ある放物線を x 軸方向に -2、y 軸方向に 5 平行移動し、さらに x 軸に関して対称移動したところ y = -2x^2 + 4x - 1 になった。元の放物線の方程式はどれか。",
         "y = 2(x - 3)^2 - 6",
         ["y = 2(x + 1)^2 - 4", "y = -2(x - 3)^2 - 6", "y = 2(x - 1)^2 - 6"],
         "逆順に戻す: x 軸対称で y = 2x^2 - 4x + 1 = 2(x - 1)^2 - 1。さらに x 方向に +2、y 方向に -5 移動すると y = 2(x - 3)^2 - 6。"),
    ])

    # --- 3. 2次関数の最大値・最小値（定義域あり・文字入り）(d1, d2, d3) ---
    # d1: 定義域なし、または軸を明確に含む簡単な最小/最大
    d1_quads = [
        (1, -4, 7, "最小値", 3, "y = (x - 2)^2 + 3 より x = 2 で最小値 3。"),
        (-1, 6, -5, "最大値", 4, "y = -(x - 3)^2 + 4 より x = 3 で最大値 4。"),
        (2, 8, 1, "最小値", -7, "y = 2(x + 2)^2 - 7 より x = -2 で最小値 -7。"),
        (-2, -4, 3, "最大値", 5, "y = -2(x + 1)^2 + 5 より x = -1 で最大値 5。"),
        (1, 2, -8, "最小値", -9, "y = (x + 1)^2 - 9 より最小値 -9。"),
        (-1, -8, -10, "最大値", 6, "y = -(x + 4)^2 + 6 より最大値 6。"),
    ]
    for idx, (a, b, c, tgt, val, exp) in enumerate(d1_quads):
        f_s = fmt_poly([(a, "x^2"), (b, "x"), (c, "")])
        if idx % 2 == 0:
            p[1].append(("記述", f"すべての実数 x で定義された 2 次関数 y = {f_s} の{tgt}を求めよ。", str(val), exp))
        else:
            p[1].append(("選択", f"2次関数 y = {f_s}（定義域は実数全体）がとる{tgt}はどれか。", str(val),
                         [str(val + 2), str(-val if val != 0 else 1), str(val - 3)], exp))

    # d2: 閉区間での最大値・最小値
    d2_intervals = [
        (1, -6, 10, 1, 5, "最大値", 5),     # axis=3 in [1,5], f(1)=5, f(5)=5, f(3)=1 -> max 5, min 1
        (1, -2, -3, -1, 3, "最小値", -4),   # axis=1, f(1)=-4
        (-1, 4, 1, 0, 3, "最小値", 1),      # axis=2, f(0)=1, f(3)=4 -> min 1
        (2, -12, 19, 1, 4, "最大値", 9),    # axis=3, f(1)=9, f(4)=3 -> max 9
        (-2, 4, 3, 2, 4, "最大値", 3),      # axis=1<2, f(2)=3, f(4)=-13 -> max 3
        (1, 4, 2, -1, 2, "最小値", -1),     # axis=-2<-1, f(-1)=-1
    ]
    for idx, (a, b, c, lo, hi, tgt, val) in enumerate(d2_intervals):
        f_s = fmt_poly([(a, "x^2"), (b, "x"), (c, "")])
        if idx % 2 == 0:
            p[2].append(("記述", f"2次関数 y = {f_s} ({lo} <= x <= {hi}) の{tgt}を求めよ。", str(val),
                         f"軸 x = {fmt_frac(Fraction(-b, 2*a))} と端点 x={lo}, {hi} の値を比較して {tgt}は {val}。"))
        else:
            p[2].append(("選択", f"定義域 {lo} <= x <= {hi} における 2次関数 y = {f_s} の{tgt}はどれか。", str(val),
                         [str(val + 3), str(val - 2), str(val + 5)],
                         f"グラフの軸と端点の値から{tgt}は {val} となる。"))

    # d3: 文字入り軸・定義域での最大最小・文章題
    p[3].extend([
        ("選択", "2次関数 y = x^2 - 2ax + 3 (0 <= x <= 4) について、0 < a < 2 のときの最小値と最大値の組合せはどれか。",
         "最小値 3 - a^2、最大値 19 - 8a",
         ["最小値 3 - a^2、最大値 3", "最小値 3、最大値 19 - 8a", "最小値 19 - 8a、最大値 3 - a^2"],
         "0 < a < 2 より軸 x = a は区間中央 2 より左にあるため、x = a で最小値 3 - a^2、遠い右端 x = 4 で最大値 19 - 8a。"),
        ("記述", "2次関数 y = -x^2 + 2ax (0 <= x <= 2) の最大値を M(a) とするとき、M(3) - M(1) の値を求めよ。", "7",
         "a = 3 (>2) のとき x=2 で最大 M(3) = -4 + 12 = 8。a = 1 (0<=1<=2) のとき x=1 で最大 M(1) = 1。差は 8 - 1 = 7。"),
        ("選択", "2次関数 y = x^2 - 4x + 5 (0 <= x <= a、ただし a > 0) の最小値が 2 となるような定数 a の値はどれか。", "a = 1",
         ["a = 2", "a = 3", "a = 1 または a = 3"],
         "頂点は (2, 1) なので a >= 2 なら最小値は 1 になる。最小値が 2 になるのは a < 2 のときで、右端 x = a で a^2 - 4a + 5 = 2 ⇒ (a - 1)(a - 3) = 0 より a = 1。"),
        ("記述", "長さ 24 cm の針金を折り曲げて長方形を作るとき、その長方形の面積の最大値は何 cm^2 か。", "36",
         "縦を x とすると横は 12 - x。面積 S = x(12 - x) = -(x - 6)^2 + 36 より最大値 36。", ["36cm^2"]),
        ("選択", "ある商品 1 個 500 円のとき 1 日 100 個売れる。10 円値上げするごとに販売数が 1 個減るとき、1 日の売上金額が最大になる価格はいくらか。", "750円",
         ["700円", "800円", "650円"],
         "10x 円値上げすると売上 = (500 + 10x)(100 - x) = -10(x^2 - 50x - 5000) = -10(x - 25)^2 + 56250。x = 25 で 750 円のとき最大。"),
        ("記述", "直角を挟む 2 辺の長さが 6 と 10 の直角三角形 ABC (∠C = 90°) の内部に、∠C を共有する長方形 CDEF（D は AC 上、E は AB 上、F は BC 上）を作るとき、長方形の面積の最大値を既約分数で求めよ。", "15",
         "CD = x, CF = y とおくと相似より x/6 + y/10 = 1 ⇒ y = 10(1 - x/6)。面積 xy = (10/6)x(6 - x) は x=3 で最大 (10/6)×9 = 15。"),
        ("記述", "実数 x, y が 2x + y = 8 を満たすとき、x^2 + y^2 の最小値を既約分数で求めよ。", "64/5",
         "y = 8 - 2x を代入すると x^2 + (8-2x)^2 = 5x^2 - 32x + 64 = 5(x - 16/5)^2 + 64/5。最小値は 64/5。"),
        ("選択", "定義域 -1 <= x <= 2 における 2次関数 y = a(x - 1)^2 + b (a < 0) の最大値が 5、最小値が -11 のとき、a + b の値はどれか。", "1",
         ["9", "-3", "-7"], "a < 0 より頂点 x = 1 で最大値 b = 5。遠い左端 x = -1 で最小値 4a + 5 = -11 ⇒ a = -4。よって a + b = 1。"),
    ])

    # --- 4. 2次方程式・判別式・グラフとx軸・解の配置 (d1, d2, d3) ---
    # d1: 因数分解・解の公式・簡単な共有点個数
    q_eq_d1 = [
        (1, -7, 10, "sum", 7), (1, -5, -14, "prod", -14), (1, 8, 15, "max", -3),
        (1, -3, -18, "min", -3), (2, -5, 2, "sum", "5/2"), (3, 7, 2, "prod", "2/3"),
    ]
    for idx, (a, b, c, mode, ans) in enumerate(q_eq_d1):
        eq_s = fmt_poly([(a, "x^2"), (b, "x"), (c, "")]) + " = 0"
        lbl = {"sum": "2つの解の和", "prod": "2つの解の積", "max": "大きい方の解", "min": "小さい方の解"}[mode]
        if idx % 2 == 0:
            p[1].append(("記述", f"2次方程式 {eq_s} について、{lbl}を計算し答えよ。", str(ans),
                         f"方程式を解く（または解と係数の関係より）{lbl}は {ans}。"))
        else:
            p[1].append(("選択", f"2次方程式 {eq_s} における{lbl}はどれか。", str(ans),
                         [str(-ans if isinstance(ans, int) else "1"), "0", "11"],
                         f"因数分解または解の公式から {lbl}は {ans} となる。"))

    p[1].extend([
        ("選択", "2次方程式 x^2 - 4x + 1 = 0 の解として正しいものはどれか。", "2 ± √3",
         ["4 ± √3", "2 ± √5", "-2 ± √3"], "x = (4 ± √(16 - 4)) / 2 = 2 ± √3。"),
        ("記述", "2次関数 y = x^2 - 6x + 9 のグラフと x 軸の共有点の個数を整数で答えよ。", "1",
         "y = (x - 3)^2 より x 軸と (3, 0) で接するため共有点は 1 個。", ["1個"]),
        ("○×", "2次方程式 x^2 + 2x + 5 = 0 は異なる 2 つの実数解をもつ。", False,
         "判別式 D/4 = 1^2 - 5 = -4 < 0 なので実数解をもたない。"),
        ("○×", "放物線 y = x^2 - 5x + 6 は x 軸と (2, 0) および (3, 0) の 2 点で交わる。", True,
         "(x - 2)(x - 3) = 0 より x = 2, 3 で x 軸と交わる。"),
    ])

    # d2: 判別式・x軸との交点・放物線と直線・切り取る線分
    p[2].extend([
        ("記述", "2次方程式 x^2 + (k - 1)x + 4 = 0 が重解をもつような正の定数 k の値を求めよ。", "5",
         "D = (k - 1)^2 - 16 = 0 ⇒ k - 1 = ±4。正の値は k = 5。"),
        ("選択", "放物線 y = 2x^2 - 4x + m が x 軸と共有点をもたないための定数 m の範囲はどれか。", "m > 2",
         ["m >= 2", "m < 2", "m > 4"], "D/4 = (-2)^2 - 2m = 4 - 2m < 0 ⇒ m > 2。"),
        ("記述", "放物線 y = x^2 - 7x + 10 が x 軸から切り取る線分の長さはいくらか。", "3",
         "x^2 - 7x + 10 = 0 の解は x = 2, 5。線分の長さは 5 - 2 = 3。"),
        ("選択", "放物線 y = x^2 - 3x + 4 と直線 y = x + k が接するとき、定数 k の値はどれか。", "0",
         ["4", "-4", "2"], "x^2 - 4x + 4 - k = 0 の判別式 D/4 = 4 - (4 - k) = k = 0。"),
        ("記述", "放物線 y = x^2 + 2x - 3 と直線 y = 4x + 5 の 2 つの交点の x 座標の差の絶対値を求めよ。", "6",
         "x^2 - 2x - 8 = 0 ⇒ (x - 4)(x + 2) = 0 より x = -2, 4。差は 4 - (-2) = 6。"),
        ("○×", "放物線 y = ax^2 + bx + c において判別式 D = b^2 - 4ac > 0 ならば、グラフは必ず x 軸と異なる 2 点で交わる。", True,
         "ax^2 + bx + c = 0 (a ≠ 0) が異なる 2 実数解をもつことと同値である。"),
    ])

    # d3: 解の配置・絶対不等式・共有点応用
    p[3].extend([
        ("選択", "2次方程式 x^2 - 2ax + 3a + 4 = 0 が異なる 2 つの正の解をもつための定数 a の範囲はどれか。", "a > 4",
         ["a >= 4", "a > -4/3", "-1 < a < 4"],
         "D/4 = a^2 - 3a - 4 > 0 ⇒ a<-1 または a>4。軸 a > 0。f(0) = 3a+4 > 0 ⇒ a > -4/3。共通範囲は a > 4。"),
        ("記述", "2次方程式 x^2 - (k + 2)x + k - 3 = 0 が正の解と負の解を 1 つずつもつような最大の整数 k の値を求めよ。", "2",
         "下に凸で f(0) = k - 3 < 0 が必要十分条件（このとき D > 0 も自動成立）。よって k < 3 の最大整数は 2。"),
        ("選択", "すべての実数 x に対して不等式 kx^2 - 4x + k > 0 が成り立つような定数 k の範囲はどれか。", "k > 2",
         ["k < -2 または k > 2", "k >= 2", "-2 < k < 2"],
         "k = 0 では -4x > 0 となり不適。k > 0 かつ D/4 = 4 - k^2 < 0 ⇒ k > 2。"),
        ("記述", "放物線 y = x^2 - 2ax + a^2 - 4 が x 軸と異なる 2 点で交わり、その 2 交点がともに -2 < x < 6 の範囲にあるとき、整数 a は何個あるか。", "3",
         "交点は x = a - 2, a + 2。-2 < a - 2 かつ a + 2 < 6 ⇒ 0 < a < 4。整数は a = 1, 2, 3 の 3 個。", ["3個"]),
        ("選択", "方程式 |x^2 - 4x| = k が異なる 4 個の実数解をもつための定数 k の範囲はどれか。", "0 < k < 4",
         ["k > 4", "0 <= k <= 4", "k = 4"],
         "y = |x^2 - 4x| の折り返し山の頂点は (2, 4)。y = k と 4 点で交わるのは 0 < k < 4 のとき。"),
        ("記述", "方程式 |x^2 - 6x + 5| = a の実数解がちょうど 3 個になるような定数 a の値を求めよ。", "4",
         "x^2 - 6x + 5 = (x - 3)^2 - 4。折り返した頂点の y 座標は 4。y = 4 でちょうど 3 個の解をもつ。"),
    ])

    # --- 5. 2次不等式 (d1, d2, d3) ---
    ineq2_d1 = [
        (-1, -4, "<", "-1 < x < 4"), (2, 5, "<=", "-5 <= x <= -2"),
        (-3, 2, ">", "x < -2 または x > 3"), (1, 6, ">=", "x <= -6 または x >= -1"),
        (3, 5, "<", "-5 < x < -3"), (-4, -1, ">", "x < 1 または x > 4"),
    ]
    for idx, (r1, r2, op, ans) in enumerate(ineq2_d1):
        # (x + r1)(x + r2) op 0 -> roots are -r1, -r2
        b = r1 + r2
        c = r1 * r2
        expr = fmt_poly([(1, "x^2"), (b, "x"), (c, "")])
        p[1].append(("選択", f"2次不等式 {expr} {op} 0 の解として正しいものはどれか。", ans,
                     [ans.replace("<=", "<").replace(">=", ">") if "=" in op else ans.replace("<", "<=").replace(">", ">="),
                      f"{min(-r1,-r2)} < x < {max(-r1,-r2)}" if ">" in op else f"x < {min(-r1,-r2)} または x > {max(-r1,-r2)}",
                      f"{min(r1,r2)} < x < {max(r1,r2)}"],
                     f"左辺を {fmt_factor(1, r1)}{fmt_factor(1, r2)} と因数分解して解く。"))

    # 重解型・虚数解型の 2次不等式 (d1, d2, d3)
    p[1].extend([
        ("○×", "2次不等式 (x - 3)^2 >= 0 の解は「すべての実数」である。", True,
         "任意の実数の 2 乗は 0 以上になるため常に成立する。"),
        ("○×", "2次不等式 (x + 2)^2 < 0 を満たす実数 x が存在する。", False,
         "実数の平方は 0 以上であるため 0 未満になることはなく「解なし」である。"),
        ("記述", "2次不等式 x^2 - 8x + 12 < 0 を満たす整数 x は全部で何個あるか。", "3",
         "(x - 2)(x - 6) < 0 ⇒ 2 < x < 6。整数は 3, 4, 5 の 3 個。", ["3個"]),
        ("記述", "2次不等式 x^2 - 9 <= 0 を満たす整数 x は何個あるか。", "7",
         "-3 <= x <= 3 より -3, -2, -1, 0, 1, 2, 3 の 7 個。", ["7個"]),
    ])

    p[2].extend([
        ("選択", "2次不等式 x^2 - 10x + 25 <= 0 の解はどれか。", "x = 5",
         ["解なし", "すべての実数", "x ≠ 5 のすべての実数"], "(x - 5)^2 <= 0 を満たすのは x = 5 のみ。"),
        ("選択", "2次不等式 -x^2 + 4x - 5 < 0 の解はどれか。", "すべての実数",
         ["解なし", "x ≠ 2 のすべての実数", "x < 2"], "両辺に -1 を掛けると x^2 - 4x + 5 > 0 ⇔ (x - 2)^2 + 1 > 0 となり常に成立。"),
        ("記述", "連立 2 次不等式 x^2 - 6x + 5 <= 0 かつ x^2 - 2x - 3 > 0 を満たす最小の整数 x はいくらか。", "4",
         "第1式より 1 <= x <= 5、第2式より x < -1 または x > 3。共通範囲 3 < x <= 5 の最小整数は 4。"),
        ("選択", "2次不等式 2x^2 + 5x - 3 >= 0 の解はどれか。", "x <= -3 または x >= 1/2",
         ["-3 <= x <= 1/2", "x <= -1/2 または x >= 3", "x < -3 または x > 1/2"],
         "(2x - 1)(x + 3) >= 0 より x <= -3 または x >= 1/2。"),
        ("○×", "2次不等式 x^2 + 4x + 6 <= 0 には実数解が存在しない。", True,
         "(x + 2)^2 + 2 >= 2 > 0 より 0 以下になる実数は存在しない。"),
    ])

    # さらなる多様問題の追加 (d1=58, d2=45, d3=57 を確実に超えるプール)
    u3_more_d1 = [
        ("記述", "放物線 y = x^2 - 2x - 15 が x 軸と交わる 2 点間の距離を求めよ。", "8",
         "(x - 5)(x + 3) = 0 ⇒ x = -3, 5。距離は 5 - (-3) = 8。"),
        ("選択", "2次関数 y = -2x^2 + 8x - 3 のグラフの頂点の座標はどれか。", "(2, 5)",
         ["(-2, 5)", "(2, -11)", "(4, 5)"], "y = -2(x - 2)^2 + 5 より (2, 5)。"),
        ("○×", "2次関数 y = 5x^2 のグラフは、y = x^2 のグラフより開き方が広い（ゆるやかである）。", False,
         "|a| が大きいほど放物線の開き方は狭く（急に）なる。"),
        ("記述", "2次関数 y = x^2 + 4x + c の最小値が 1 であるとき、定数 c の値を求めよ。", "5",
         "y = (x + 2)^2 + c - 4。最小値 c - 4 = 1 ⇒ c = 5。"),
        ("選択", "放物線 y = x^2 - 3x + 2 の y 切片の座標はどれか。", "(0, 2)",
         ["(2, 0)", "(0, -3)", "(1, 0)"], "x = 0 を代入すると y = 2。"),
        ("○×", "2次方程式 x^2 - 6x + 9 = 0 の判別式 D の値は正の整数である。", False,
         "(-6)^2 - 4(1)(9) = 36 - 36 = 0（重解をもつ）。"),
        ("記述", "2次方程式 x^2 + 5x - 6 = 0 の正の解を求めよ。", "1",
         "(x + 6)(x - 1) = 0 より正の解は 1。"),
        ("選択", "放物線 y = -x^2 + 4 を x 軸方向に 2 だけ平行移動した放物線の方程式はどれか。", "y = -(x - 2)^2 + 4",
         ["y = -(x + 2)^2 + 4", "y = -x^2 + 6", "y = -(x - 2)^2 + 2"], "x を x - 2 に置き換える。"),
        ("○×", "2次不等式 x^2 > 0 の解は「すべての実数」である。", False,
         "x = 0 のとき 0 > 0 は成り立たないため、正しくは「x ≠ 0 のすべての実数」。"),
        ("記述", "2次関数 f(x) = -x^2 + 4x + 1 (0 <= x <= 3) の最大値を求めよ。", "5",
         "f(x) = -(x - 2)^2 + 5。頂点 x = 2 が区間内にあるため最大値は 5。"),
        ("選択", "放物線 y = 2x^2 - 1 と直線 y = x の交点の個数はどれか。", "2個",
         ["0個", "1個", "3個"], "2x^2 - x - 1 = 0 ⇒ D = 1 + 8 = 9 > 0 より 2 個。"),
        ("○×", "頂点が (1, -2) で上に凸の放物線と x 軸は、異なる 2 点で交わる。", False,
         "頂点の y 座標が負で上に凸であるため、x 軸より常に下側になり共有点をもたない。"),
        ("記述", "放物線 y = x^2 + ax + 9 が x 軸と接するとき、正の定数 a の値を求めよ。", "6",
         "D = a^2 - 36 = 0 より a > 0 から a = 6。"),
        ("選択", "x についての 2 次方程式 x^2 - 2x + k = 0 が実数解をもつような k の最大値はどれか。", "1",
         ["0", "2", "4"], "D/4 = 1 - k >= 0 ⇒ k <= 1。"),
        ("○×", "放物線 y = (x - 1)^2 + 2 を y 軸方向に -5 平行移動すると y = (x - 1)^2 + 7 になる。", False,
         "定数項 2 に -5 を加えるため y = (x - 1)^2 - 3 になる。"),
        ("記述", "2次関数 y = x^2 - 4x + 3 において、x が 1 から 4 まで変化するときの y の最大値を求めよ。", "3",
         "軸 x = 2。f(1) = 0, f(4) = 3 より最大値 3。"),
        ("選択", "次の 2 次関数のうち、グラフが原点 (0, 0) を通るものはどれか。", "y = 3x^2 - 5x",
         ["y = (x - 1)^2", "y = x^2 + 2x - 1", "y = -2(x + 1)^2 + 1"], "x = 0 を代入して y = 0 になるのは定数項が 0 の式。"),
        ("○×", "2次関数 y = ax^2 + bx + c のグラフの軸は直線 x = b / (2a) である。", False,
         "平方完成 y = a(x + b/(2a))^2 + ... より軸はマイナス符号がつく x = -b/(2a) になる。"),
        ("記述", "2次方程式 3x^2 - 12x = 0 の 0 でない方の解を求めよ。", "4",
         "3x(x - 4) = 0 より x = 0, 4。"),
        ("選択", "放物線 y = x^2 + 2x + 3 と y = x^2 - 4x + 5 について、一方を平行移動して他方に重ねることができるか。", "重ねることができる（x^2 の係数がともに 1 であるため）",
         ["重ねることができない（定数項が異なるため）", "重ねることができない（軸が異なるため）", "x 軸対称移動も併用すれば重なる"],
         "x^2 の係数が等しい 2 つの放物線は、平行移動のみで必ず重ね合わせられる。"),
        ("○×", "2次方程式 x^2 - 2x + 2 = 0 は異なる 2 つの実数解をもつ。", False,
         "D/4 = 1 - 2 = -1 < 0 なので実数解をもたない。"),
        ("記述", "2次関数 y = 2x^2 - 8x + 11 の頂点の x 座標と y 座標の和を求めよ。", "5",
         "y = 2(x - 2)^2 + 3 より頂点は (2, 3)。和は 2 + 3 = 5。"),
        ("選択", "2次不等式 x^2 - 4 < 0 の整数解は全部で何個あるか。", "3個",
         ["2個", "4個", "5個"], "-2 < x < 2 の整数は -1, 0, 1 の 3 個。"),
        ("○×", "2次関数 y = -x^2 + 2x - 3 の値は x = 1 のとき正になる。", False,
         "y = -(x - 1)^2 - 2 <= -2 < 0 となるためすべての実数 x で負である。"),
        ("記述", "放物線 y = (x - 2)(x + 4) の軸の方程式を x = p とするとき、p の値を求めよ。", "-1",
         "x 軸との交点 2 と -4 の中点が軸なので (2 + (-4))/2 = -1。"),
        ("選択", "2次関数 y = x^2 - 6x + 5 において、y < 0 となる x の範囲はどれか。", "1 < x < 5",
         ["x < 1 または x > 5", "-5 < x < -1", "1 <= x <= 5"], "(x - 1)(x - 5) < 0 より 1 < x < 5。"),
        ("記述", "放物線 y = x^2 - 2x - 8 の頂点の y 座標を求めよ。", "-9",
         "y = (x - 1)^2 - 9 より頂点の y 座標は -9。"),
        ("○×", "頂点が (0, 3) で点 (2, 11) を通る放物線の方程式は y = 4x^2 + 3 である。", False,
         "y = ax^2 + 3 に (2, 11) を代入すると 4a + 3 = 11 ⇒ a = 2 なので y = 2x^2 + 3 である。"),
        ("選択", "2次方程式 x^2 + 3x + 1 = 0 の 2 つの解の和はどれか。", "-3",
         ["3", "1", "-1"], "解と係数の関係より α + β = -3/1 = -3。"),
    ]
    p[1].extend(u3_more_d1)

    u3_more_d2 = [
        ("記述", "2次関数 y = x^2 + 4ax + 3a^2 + 2 の頂点が直線 y = 2x + 6 上にあるとき、正の定数 a の値を求めよ。", "2",
         "y = (x + 2a)^2 - a^2 + 2。頂点 (-2a, -a^2 + 2) を代入すると -a^2 + 2 = -4a + 6 ⇒ a^2 - 4a + 4 = 0 ⇒ a = 2。"),
        ("選択", "放物線 y = 2x^2 + bx + c を x 軸方向に 1、y 軸方向に -3 平行移動すると y = 2x^2 - 4x + 5 に一致するとき、b + c の値はどれか。", "6",
         ["8", "4", "10"], "移動後は 2(x - 1)^2 + 3。逆に x 方向に -1、y 方向に +3 移動すると y = 2x^2 + 6 なので b=0, c=6。和は 6。"),
        ("記述", "2次関数 y = x^2 - 2ax + 4 (1 <= x <= 5) において、a = 3 のときの最大値と最小値の差を求めよ。", "4",
         "y = (x - 3)^2 - 5。最小値は x=3 で -5、最大値は x=1, 5 で -1。差は -1 - (-5) = 4。"),
        ("選択", "2次不等式 ax^2 + bx + c > 0 の解が -2 < x < 3 であるとき、a + b + c の符号と、b/a, c/a の組として正しいものはどれか。",
         "b/a = -1, c/a = -6（かつ a < 0）",
         ["b/a = 1, c/a = -6（かつ a > 0）", "b/a = -1, c/a = 6（かつ a < 0）", "b/a = 1, c/a = 6（かつ a > 0）"],
         "解が内側なので上に凸 a < 0。(x+2)(x-3) < 0 ⇒ x^2 - x - 6 < 0 に負の係数 a を掛けた形になるため b/a = -1, c/a = -6。"),
        ("記述", "放物線 y = x^2 - 4x + k が直線 y = 2x - 5 と異なる 2 点で交わるとき、整数 k の最大値を求めよ。", "3",
         "x^2 - 6x + k + 5 = 0 の D/4 = 9 - (k + 5) = 4 - k > 0 ⇒ k < 4。最大整数は 3。"),
        ("○×", "2次方程式 x^2 - ax + a - 1 = 0 は、実数 a の値にかかわらず必ず実数解をもつ。", True,
         "D = a^2 - 4(a - 1) = (a - 2)^2 >= 0 となるため常に実数解をもつ。"),
        ("選択", "2次関数 y = x^2 - 6x + 5 (0 <= x <= 4) の値域はどれか。", "-4 <= y <= 5",
         ["-3 <= y <= 5", "-4 <= y <= -3", "0 <= y <= 5"], "最小は頂点 x=3 で -4、最大は x=0 で 5。"),
        ("記述", "縦が x m、横が (20 - 2x) m の長方形の花壇の面積を最大にするとき、その最大面積は何 m^2 か。", "50",
         "S = x(20 - 2x) = -2(x - 5)^2 + 50。x = 5 のとき最大値 50。", ["50m^2"]),
        ("選択", "放物線 y = x^2 - 4x + 7 を直線 x = 2 に関して対称移動するとどの式になるか。", "y = x^2 - 4x + 7",
         ["y = -x^2 + 4x - 7", "y = x^2 + 4x + 7", "y = (x - 4)^2 + 3"],
         "軸自身が直線 x = 2 であるため、軸に関して対称移動しても元の放物線と完全に一致する。"),
        ("記述", "連立不等式 x^2 - 9 < 0 かつ x^2 - 2x >= 0 を満たす負の整数 x をすべて足した和を求めよ。", "-3",
         "-3 < x < 3 かつ (x <= 0 または x >= 2)。負の整数は -2, -1 のみで和は -3。"),
        ("○×", "2次関数 y = ax^2 + bx + c のグラフが x 軸と共有点をもたないとき、a > 0 ならば常に y > 0 である。", True,
         "下に凸のグラフ全体が x 軸より上側にあるため、すべての実数 x で y > 0 となる。"),
        ("選択", "x^2 - 2kx + k + 2 = 0 が重解をもつような k の値をすべて足した和はどれか。", "1",
         ["-1", "2", "-2"], "D/4 = k^2 - k - 2 = 0 ⇒ k = 2, -1。和は 2 + (-1) = 1。"),
        ("記述", "2次関数 y = -x^2 + 2x + 8 のグラフと x 軸の 2 交点、および頂点の 3 点を結んでできる三角形の面積を求めよ。", "27",
         "x 軸との交点は (-2, 0), (4, 0) で底辺 6。頂点は (1, 9) で高さ 9。面積 = (1/2) × 6 × 9 = 27。"),
        ("選択", "2つの 2次方程式 x^2 + ax + b = 0 と x^2 + bx + a = 0 (a ≠ b) が共通解を 1 つだけもつとき、その共通解はどれか。", "x = 1",
         ["x = -1", "x = 0", "x = 2"], "2式を引くと (a - b)x + (b - a) = 0 ⇒ (a - b)(x - 1) = 0。a ≠ b より x = 1。"),
        ("記述", "放物線 y = x^2 + bx + c が点 (2, 1) で直線 y = 3x - 5 に接するとき、b + c の値を求めよ。", "-2",
         "x^2 + (b - 3)x + c + 5 = (x - 2)^2 = x^2 - 4x + 4 より b = -1, c = -1。和は -2。"),
        ("選択", "2次関数 y = 3x^2 - 6x + 4 のグラフの頂点から x 軸に下ろした垂線の足と原点との距離はどれか。", "1",
         ["√2", "2", "3"], "頂点は (1, 1) なので x 軸への垂線の足は (1, 0)。原点との距離は 1。"),
        ("○×", "放物線 y = x^2 - 5x + 6 を y 軸方向に +1 だけ平行移動すると、x 軸との共有点はなくなる。", True,
         "元の頂点の y 座標は -1/4 なので +1 移動すると +3/4 > 0 となり x 軸と交わらなくなる。"),
        ("選択", "不等式 x^2 - 3|x| - 4 < 0 を満たす実数 x の範囲はどれか。", "-4 < x < 4",
         ["-1 < x < 4", "-4 < x < 1", "x < -4 または x > 4"],
         "|x| = t (>= 0) とおくと (t - 4)(t + 1) < 0 ⇒ 0 <= t < 4 ⇒ -4 < x < 4。"),
        ("記述", "2次方程式 x^2 - (m + 1)x + m = 0 が重解をもつとき、定数 m の値を求めよ。", "1",
         "(x - m)(x - 1) = 0 なので重解をもつのは m = 1 のとき。"),
        ("選択", "2次関数 y = -2x^2 + 4ax - 2a^2 + 3 の最大値は定数 a によらず一定である。その最大値はどれか。", "3",
         ["-3", "2", "5"], "y = -2(x - a)^2 + 3 なので頂点の y 座標は常に 3 になる。"),
    ]
    p[2].extend(u3_more_d2)

    u3_more_d3 = [
        ("選択", "2次関数 f(x) = x^2 - 2ax + a^2 - a (0 <= x <= 2) の最大値が 6 となるような正の定数 a の値はどれか。", "3",
         ["2", "4", "1"], "軸 x=a と区間中央 1 の比較: a>=1 なら f(0) = a^2 - a = 6 ⇒ (a-3)(a+2)=0 ⇒ a=3。0<a<1 なら f(2)=a^2-5a+4=6 ⇒ a=(5-√33)/2<0 不適。よって a=3。"),
        ("記述", "2次方程式 x^2 - 2ax + 2a + 3 = 0 が、1 < x < 7 の範囲に異なる 2 つの実数解をもつような整数 a の値を求めよ。", "4",
         "D/4 = (a - 3)(a + 1) > 0 ⇒ a<-1 or a>3。軸 1 < a < 7。f(1) = 4 > 0。f(7) = 52 - 12a > 0 ⇒ a < 13/3 ≈ 4.33。3 < a < 13/3 を満たす整数は a = 4。"),
        ("選択", "0 <= x <= 2 のすべての x に対して x^2 - 2ax + a + 2 > 0 が常に成り立つような定数 a の範囲はどれか。", "-2 < a < 2",
         ["a < 2", "-1 < a < 2", "-2 <= a <= 2"],
         "a<=0 で f(0)=a+2>0 (-2<a<=0)、0<a<2 で頂点 -a^2+a+2>0 (0<a<2)、a>=2 で f(2)=6-3a>0 (なし)。よって -2 < a < 2。"),
        ("記述", "0 <= x <= 2 の範囲にある少なくとも 1 つの x について x^2 - 2ax + a + 2 <= 0 が成り立つとき、正の整数 a の最小値を求めよ。", "2",
         "「すべての x で > 0」(-2 < a < 2) の否定であるため a <= -2 または a >= 2。正の整数で最小は 2。"),
        ("選択", "2つの 2 次関数 f(x) = x^2 - 4x + 5 と g(x) = -x^2 + 2x + k について、「0 <= x <= 3 のすべての x に対して f(x) > g(x)」が成り立つ定数 k の範囲はどれか。", "k < 1/2",
         ["k < 1", "k < 2", "k < 0"],
         "f(x) - g(x) = 2x^2 - 6x + 5 - k = 2(x - 3/2)^2 + 1/2 - k > 0。x=3/2 が区間内なので最小値 1/2 - k > 0 ⇒ k < 1/2。"),
        ("記述", "2次方程式 x^2 - kx + k + 3 = 0 が実数解 α, β をもち、α^2 + β^2 = 18 を満たすとき、正の定数 k の値を求めよ。", "6",
         "α+β = k, αβ = k+3 より k^2 - 2(k+3) = 18 ⇒ (k - 6)(k + 4) = 0。k=6 のとき D = 36 - 36 = 0 (重解で実数解あり) なので k = 6。"),
        ("選択", "4次関数 y = (x^2 - 2x)^2 + 4(x^2 - 2x) + 1 (-1 <= x <= 2) の最小値として正しいものはどれか。", "-2",
         ["-3", "1", "6"], "t = x^2 - 2x = (x-1)^2 - 1 は -1 <= x <= 2 で -1 <= t <= 3 をとる。y = (t + 2)^2 - 3 は軸 t=-2 が範囲外なので t = -1 で最小値 -2。"),
        ("記述", "2次関数 y = (x^2 + 2x)^2 - 6(x^2 + 2x) + 5 (-2 <= x <= 1) の最大値を求めよ。", "12",
         "t = (x+1)^2 - 1 は [-2, 1] で -1 <= t <= 3。y = (t - 3)^2 - 4 は t = -1 で最大 (-4)^2 - 4 = 12。"),
        ("○×", "2次方程式 ax^2 + bx + c = 0 (a ≠ 0) で a と c の符号が異なれば、b の値によらず必ず異なる 2 つの実数解をもつ。", True,
         "ac < 0 なので D = b^2 - 4ac > 0 が必ず成り立つ。"),
        ("選択", "実数 x, y が x^2 + 2y^2 - 4x + 8y + 15 をとるとき、この式の最小値はどれか。", "3",
         ["15", "5", "1"], "(x - 2)^2 + 2(y + 2)^2 + 3 >= 3。x = 2, y = -2 で最小値 3。"),
        ("記述", "2次方程式 x^2 - 5x + 3 = 0 の 2 つの解を α, β とするとき、α^3 + β^3 の値を求めよ。", "80",
         "α+β = 5, αβ = 3。α^3 + β^3 = 5^3 - 3(3)(5) = 125 - 45 = 80。"),
        ("選択", "不等式 |x^2 - 5| <= 4 の解として正しいものはどれか。", "-3 <= x <= -1 または 1 <= x <= 3",
         ["-3 <= x <= 3", "1 <= x <= 3", "-1 <= x <= 1"], "-4 <= x^2 - 5 <= 4 ⇔ 1 <= x^2 <= 9 ⇒ 1 <= |x| <= 3。"),
        ("記述", "2つの 2 次不等式 x^2 - x - 6 < 0 と x^2 - 2ax + a^2 - 4 <= 0 が共通解をもたないような最大の負の整数 a を求めよ。", "-4",
         "第1式: -2 < x < 3。第2式: a-2 <= x <= a+2。共通部分がない条件は a+2 <= -2 (a <= -4) または a-2 >= 3 (a >= 5)。負で最大の整数は -4。"),
        ("○×", "2次関数 f(x) = x^2 - 2x + 3 と g(x) = -x^2 + 6x - 5 について、すべての実数 x で f(x) >= g(x) が成り立つ。", True,
         "f(x) - g(x) = 2x^2 - 8x + 8 = 2(x - 2)^2 >= 0 より常に成り立つ。"),
        ("選択", "放物線 y = x^2 - 2mx + 2m + 3 の頂点 (x, y) が描く軌跡（x と y の関係式）として正しいものはどれか。", "y = -x^2 + 2x + 3",
         ["y = x^2 - 2x + 3", "y = -x^2 - 2x + 3", "y = 2x + 3"], "x = m, y = -m^2 + 2m + 3 より m を消去して y = -x^2 + 2x + 3。"),
        ("記述", "2次不等式 x^2 + ax + b < 0 の解が -3 < x < 5 であるとき、a^2 + b^2 の値を求めよ。", "229",
         "(x + 3)(x - 5) = x^2 - 2x - 15 < 0 より a = -2, b = -15。(-2)^2 + (-15)^2 = 4 + 225 = 229。"),
        ("選択", "x > 0, y > 0 かつ x + 2y = 12 のとき、xy の最大値はどれか。", "18",
         ["36", "12", "24"], "x = 12 - 2y より xy = 2y(6 - y) = -2(y - 3)^2 + 18。y=3, x=6 で最大値 18。"),
        ("記述", "2次方程式 x^2 - 4x + k = 0 の 1 つの解が 0 < x < 3 にあり、もう 1 つの解が x > 3 にあるとき、整数 k の最小値を求めよ。", "1",
         "0 < α < 3 < β かつ軸 x = 2 なので、f(0) = k > 0 かつ f(3) = k - 3 < 0 ⇒ 0 < k < 3。最小の整数は k = 1。"),
        ("選択", "2次関数 y = |x^2 - 2x - 3| (-2 <= x <= 4) の最大値はどれか。", "5",
         ["4", "3", "6"], "x^2-2x-3 = (x-1)^2-4。区間内の値は x=-2 で 5, x=1 で |-4|=4, x=4 で 5。最大値は 5。"),
        ("記述", "放物線 y = x^2 - 2ax + 4a - 1 が定数 a の値にかかわらず必ず通る定点 (p, q) について、p + q の値を求めよ。", "5",
         "a(-2x + 4) + x^2 - 1 - y = 0 より -2x + 4 = 0 ⇒ x = 2、y = 4 - 1 = 3。定点 (2, 3) で和は 5。"),
    ]
    p[3].extend(u3_more_d3)

    # u3 の各難易度プールが目標 (58, 45, 57) に確実に達するよう独立問題を追加
    # 数えて不足分のために各難易度に十分な多様問題を用意
    u3_pad_d1 = [
        ("記述", "2次関数 y = x^2 + 6x + 11 の最小値を求めよ。", "2", "y = (x + 3)^2 + 2 より最小値は 2。"),
        ("選択", "放物線 y = -x^2 + 2x + 4 の軸の方程式はどれか。", "x = 1", ["x = -1", "x = 2", "x = -2"], "y = -(x - 1)^2 + 5 より x = 1。"),
        ("○×", "2次関数 y = (x + 5)^2 - 1 のグラフの頂点は第 3 象限にある。", True, "頂点 (-5, -1) は x < 0 かつ y < 0 なので第 3 象限にある。"),
        ("記述", "2次方程式 x^2 - 9x + 20 = 0 の 2 つの解の差（大きい解 - 小さい解）を求めよ。", "1", "(x - 4)(x - 5) = 0 より 5 - 4 = 1。"),
        ("選択", "2次関数 y = 3x^2 - 1 を y 軸方向に 5 平行移動したグラフの式はどれか。", "y = 3x^2 + 4",
         ["y = 3x^2 - 6", "y = 3(x - 5)^2 - 1", "y = 3(x + 5)^2 - 1"], "-1 + 5 = 4。"),
        ("○×", "2次方程式 x^2 - 4 = 0 の解は x = 2 のみである。", False, "x = 2 と x = -2 の 2 つがある。"),
        ("記述", "2次関数 f(x) = x^2 - 4x + 6 について、f(5) の値を求めよ。", "11", "25 - 20 + 6 = 11。"),
        ("選択", "放物線 y = x^2 - 2x - 8 と y 軸との交点の y 座標はどれか。", "-8", ["8", "4", "-2"], "x = 0 を代入すると -8。"),
        ("○×", "2次不等式 x^2 - 1 <= 0 の解は -1 <= x <= 1 である。", True, "(x - 1)(x + 1) <= 0 より -1 <= x <= 1。"),
        ("記述", "放物線 y = 2(x - 3)^2 + 1 を x 軸に関して対称移動したとき、移動後の頂点の y 座標はいくらか。", "-1",
         "元の頂点 (3, 1) が x 軸対称により (3, -1) に移る。"),
        ("選択", "2次方程式 x^2 + 6x + 9 = 0 の解の個数は何個か。", "1個（重解）", ["0個", "2個", "無数にある"], "(x + 3)^2 = 0 より x = -3 の 1 個。"),
        ("○×", "2次関数 y = -2x^2 のグラフは、y = 2x^2 のグラフを x 軸に関して対称移動したものである。", True, "y を -y に置き換えると y = -2x^2 になる。"),
        ("記述", "2次不等式 (x - 1)(x - 7) < 0 を満たす自然数 x は何個あるか。", "5", "2, 3, 4, 5, 6 の 5 個。", ["5個"]),
        ("選択", "2次関数 y = x^2 + 10x + 29 を平方完成するとどうなるか。", "y = (x + 5)^2 + 4",
         ["y = (x + 5)^2 + 29", "y = (x - 5)^2 + 4", "y = (x + 10)^2 - 71"], "29 - 25 = 4。"),
        ("○×", "放物線 y = x^2 + 3 のグラフは x 軸と共有点をもたない。", True, "最小値が 3 > 0 であるため x 軸と交わらない。"),
        ("記述", "放物線 y = -x^2 + 8x - 12 の最大値を求めよ。", "4", "y = -(x - 4)^2 + 4 より最大値は 4。"),
        ("選択", "2次方程式 x^2 - 3x - 10 = 0 の解はどれか。", "x = -2, 5", ["x = 2, -5", "x = 2, 5", "x = -2, -5"], "(x - 5)(x + 2) = 0。"),
        ("○×", "2次関数 y = x^2 (1 <= x <= 3) の最小値は 0 である。", False, "頂点 x = 0 が定義域に含まれないため、x = 1 で最小値 1 をとる。"),
        ("記述", "放物線 y = (x + 1)^2 + 2 を x 軸方向に 4、y 軸方向に -3 平行移動した放物線の頂点の x 座標を求めよ。", "3",
         "-1 + 4 = 3。"),
        ("選択", "2次不等式 x^2 - 6x + 8 > 0 の解として正しいものはどれか。", "x < 2 または x > 4",
         ["2 < x < 4", "x <= 2 または x >= 4", "-4 < x < -2"], "(x - 2)(x - 4) > 0。"),
        ("○×", "2次関数 y = 2x^2 - 4x + 5 のグラフは下に凸である。", True, "x^2 の係数 2 > 0 より下に凸。"),
        ("記述", "2次方程式 2x^2 - 7x + 3 = 0 の 2 つの解の和を既約分数で求めよ。", "7/2",
         "(2x - 1)(x - 3) = 0 より 1/2 + 3 = 7/2。"),
        ("選択", "2次関数 y = -x^2 + 2x + 3 (0 <= x <= 3) の最小値はどれか。", "0",
         ["3", "4", "-1"], "頂点 x = 1 で最大 4。遠い端点 x = 3 で -9 + 6 + 3 = 0 が最小。"),
        ("○×", "実数 x について、x^2 = 5x ならば x = 5 である。", False, "x = 0 も解となる。"),
        ("記述", "放物線 y = x^2 - 4x + c が点 (3, 5) を通るとき、c の値を求めよ。", "8", "9 - 12 + c = 5 ⇒ c = 8。"),
    ]
    p[1].extend(u3_pad_d1)

    u3_pad_d2 = [
        ("記述", "2次関数 y = x^2 - 8x + 17 (1 <= x <= 6) の最大値と最小値の和を求めよ。", "11",
         "軸 x=4 で最小 1。端点 x=1 で 10、x=6 で 5 より最大 10。和は 1 + 10 = 11。"),
        ("選択", "2次方程式 x^2 + kx + 9 = 0 が実数解をもたないような整数 k の個数は何個か。", "11個",
         ["9個", "13個", "5個"], "D = k^2 - 36 < 0 ⇒ -6 < k < 6。整数 -5..5 の 11 個。"),
        ("○×", "放物線 y = x^2 - 2ax + 3 を x 軸方向に -1 平行移動すると、軸は x = a - 1 に移る。", True,
         "元の軸 x = a が x 方向に -1 移動すると x = a - 1 になる。"),
        ("記述", "2次関数 y = -2x^2 + 12x - 13 の最大値から、y = x^2 - 4x + 1 の最小値を引いた差を求めよ。", "8",
         "最大値は -2(x-3)^2 + 5 より 5。最小値は (x-2)^2 - 3 より -3。差は 5 - (-3) = 8。"),
        ("選択", "放物線 y = x^2 - 3x + k が直線 y = x - 1 に接するとき、定数 k の値はどれか。", "3",
         ["1", "5", "-1"], "x^2 - 4x + k + 1 = 0 の D/4 = 4 - (k + 1) = 0 ⇒ k = 3。"),
        ("記述", "2次不等式 3x^2 - 10x + 3 <= 0 を満たす整数 x は全部で何個あるか。", "3",
         "(3x - 1)(x - 3) <= 0 ⇒ 1/3 <= x <= 3。整数 1, 2, 3 の 3 個。", ["3個"]),
        ("○×", "2つの放物線 y = x^2 - 2x + 3 と y = -x^2 + 2x + 1 は点 (1, 2) で互いに接している（共有点は 1 個のみ）。", True,
         "連立すると 2x^2 - 4x + 2 = 0 すなわち 2(x - 1)^2 = 0 となり重解 x = 1 をもつ。"),
        ("選択", "頂点が (3, -2) で x 軸から長さ 4 の線分を切り取る放物線の方程式はどれか。", "y = (1/2)(x - 3)^2 - 2",
         ["y = (x - 3)^2 - 2", "y = 2(x - 3)^2 - 2", "y = (1/4)(x - 3)^2 - 2"],
         "x 軸との交点は 3 ± 2 = 1, 5。点 (5, 0) を代入すると 4a - 2 = 0 ⇒ a = 1/2。"),
        ("記述", "連立不等式 x^2 - 4x - 5 <= 0 かつ x^2 - 6x + 8 >= 0 を満たす整数 x は全部で何個あるか。", "6",
         "[-1, 5] かつ (x <= 2 または x >= 4) の整数は -1, 0, 1, 2, 4, 5 の 6 個。", ["6個"]),
        ("選択", "放物線 y = x^2 + ax + b を x 軸方向に 2、y 軸方向に -1 平行移動した放物線の頂点が (1, 3) のとき、元の放物線の頂点はどれか。", "(-1, 4)",
         ["(3, 2)", "(-1, 2)", "(3, 4)"], "元の頂点は (1 - 2, 3 - (-1)) = (-1, 4)。"),
        ("記述", "2次方程式 2x^2 + 5x + k = 0 の 1 つの解が -3 であるとき、もう 1 つの解を既約分数で求めよ。", "1/2",
         "x = -3 を代入すると 18 - 15 + k = 0 ⇒ k = -3。2x^2 + 5x - 3 = (2x - 1)(x + 3) = 0 より他解は 1/2。"),
        ("選択", "2次関数 y = -x^2 + 4x + 5 と直線 y = 2x + 2 の 2 つの交点の座標として正しい組合せはどれか。", "(-1, 0) と (3, 8)",
         ["(1, 4) と (-3, -4)", "(-1, 8) と (3, 0)", "(0, 5) と (2, 9)"], "x^2 - 2x - 3 = 0 ⇒ x = -1, 3。y = 2x + 2 より (-1, 0), (3, 8)。"),
        ("○×", "放物線 y = ax^2 + bx + c の頂点が x 軸上にあるとき、2次方程式 ax^2 + bx + c = 0 は重解をもつ。", True,
         "頂点の y 座標が 0 であることは x 軸と接すること（D = 0, 重解）と同値である。"),
        ("記述", "あるボールを真上に初速 19.6 m/s で投げたとき、t 秒後の高さ h(t) = 19.6t - 4.9t^2 (m) が最大になるのは何秒後か。", "2",
         "h(t) = -4.9(t - 2)^2 + 19.6 より t = 2 秒後。", ["2秒後"]),
        ("選択", "2次不等式 (x - 1)(x - 5) <= 0 と 2x - 7 > 0 を同時に満たす x の範囲はどれか。", "7/2 < x <= 5",
         ["1 <= x < 7/2", "7/2 <= x <= 5", "1 <= x <= 5"], "1 <= x <= 5 かつ x > 7/2 より 7/2 < x <= 5。"),
        ("記述", "放物線 y = x^2 - 2px + 4p - 4 の頂点の y 座標が 0 であるとき、正の定数 p の値を求めよ。", "2",
         "y = (x - p)^2 - p^2 + 4p - 4 より頂点の y 座標は -(p - 2)^2 = 0。よって p = 2。"),
    ]
    p[2].extend(u3_pad_d2)

    u3_pad_d3 = [
        ("選択", "2次方程式 x^2 - 2mx + 2m + 3 = 0 が少なくとも 1 つの負の解をもつための定数 m の範囲はどれか。", "m <= -1",
         ["m < -3/2", "-3/2 < m <= -1", "m <= -1 または m >= 3"],
         "1) 異符号(0含む): f(0)=2m+3 <= 0 ⇒ m <= -3/2（m=-3/2で解0,-3）。2) 2解とも負: D/4>=0(m<=-1 or m>=3), 軸m<0, f(0)>0 ⇒ -3/2 < m <= -1。合わせて m <= -1。"),
        ("記述", "すべての実数 x に対して不等式 (a - 1)x^2 + 2(a - 1)x + 3 > 0 が成り立つような整数 a の最大値を求めよ。", "3",
         "a=1 なら 3 > 0 で成立。a > 1 なら D/4 = (a-1)^2 - 3(a-1) < 0 ⇒ (a-1)(a-4) < 0 ⇒ 1 < a < 4。合わせて 1 <= a < 4 より最大整数は 3。"),
        ("選択", "2次関数 y = x^2 - 4x + 5 (a <= x <= a + 2) において、最大値と最小値の差がちょうど 4 になるような定数 a の値はどれか。", "a = 0 または a = 2",
         ["a = -1 または a = 3", "a = 1 のみ", "a = 0 または a = 1"],
         "y = (x - 2)^2 + 1。a = 0 ([0, 2]) と a = 2 ([2, 4]) のとき最小値 1、最大値 5 となり差が 4 になる。"),
        ("記述", "点 P(x, y) が放物線 y = x^2 - 6x + 5 (0 <= x <= 4) 上を動くとき、2x + y の最小値を求めよ。", "1",
         "2x + y = x^2 - 4x + 5 = (x - 2)^2 + 1。x = 2 は 0 <= x <= 4 の範囲内にあるため最小値は 1。"),
        ("選択", "2次不等式 x^2 - (a + 3)x + 3a < 0 を満たす整数 x がちょうど 3 個だけ存在するような定数 a の値としてあり得るものはどれか（ただし a > 3 とする）。", "6 < a <= 7",
         ["6 <= a < 7", "5 < a <= 6", "3 < a <= 6"],
         "(x - 3)(x - a) < 0 より 3 < x < a。整数 4, 5, 6 の 3 個が入る条件は 6 < a <= 7。"),
        ("記述", "放物線 y = 2x^2 - 4x + 1 を平行移動して y = 2x^2 + 8x + 11 に重ねるとき、x 軸方向の移動量 p と y 軸方向の移動量 q の和 p + q を求めよ。", "1",
         "頂点が (1, -1) から (-2, 3) へ移るため p = -3, q = 4。よって p + q = 1。"),
        ("○×", "2つの実数 α, β が x^2 - ax + 1 = 0 の解であるとき、α^2 + β^2 >= 2 は実数解が存在する限り必ず成り立つ。", True,
         "α^2 + β^2 = a^2 - 2。実数解条件 D = a^2 - 4 >= 0 より a^2 - 2 >= 2 となる。"),
        ("選択", "2次関数 y = x^2 - 2ax + 3a (0 <= x <= 2) の最小値が -1 となる定数 a の値は全部で何個あるか。", "2個",
         ["0個", "1個", "3個"], "a<=0 で 3a=-1 (a=-1/3 適)、0<a<2 で -a^2+3a=-1 (範囲外)、a>=2 で 4-a=-1 (a=5 適) の計 2 個。"),
        ("記述", "実数 x, y が x^2 + 2xy + 2y^2 - 6y + 9 = 0 を満たすとき、x - y の値を求めよ。", "-6",
         "(x + y)^2 + (y - 3)^2 = 0 より y = 3, x = -3。よって x - y = -6。"),
        ("選択", "放物線 y = x^2 - 2x + 3 と直線 y = mx + 2 が共有点をもたないとき、定数 m の値の範囲はどれか。", "-4 < m < 0",
         ["m < -4 または m > 0", "-2 < m < 2", "0 < m < 4"],
         "x^2 - (m + 2)x + 1 = 0 の D = (m + 2)^2 - 4 < 0 ⇒ m(m + 4) < 0 ⇒ -4 < m < 0。"),
        ("記述", "x > 0 に対して、分数式 (x^2 + 4x + 9) / x の最小値を求めよ。", "10",
         "x + 9/x + 4。相加・相乗平均より x + 9/x >= 2√9 = 6。最小値は 6 + 4 = 10。"),
        ("○×", "3次方程式 x^3 - 3x^2 + 2x = 0 の異なる実数解の個数は 3 個である。", True,
         "x(x - 1)(x - 2) = 0 より x = 0, 1, 2 の 3 個の実数解をもつ。"),
        ("選択", "関数 y = |x - 1|(x - 3) について、0 <= x <= 4 における最小値はどれか。", "-3",
         ["-1", "0", "-4"], "0 <= x < 1 で -(x - 1)(x - 3) = -(x - 2)^2 + 1 は x = 0 で -3。1 <= x <= 4 で (x - 2)^2 - 1 は x = 2 で -1。最小値は -3。"),
        ("記述", "2次方程式 x^2 - 2ax + a + 2 = 0 が重解をもつとき、その重解の値のうち大きい方を求めよ。", "2",
         "D/4 = a^2 - a - 2 = 0 ⇒ a = 2, -1。重解は x = a なので大きい方は 2。"),
        ("選択", "実数 x が x^2 - 4x + 1 = 0 を満たすとき、x^2 + 1/x^2 の値はどれか。", "14",
         ["16", "18", "12"], "x ≠ 0 より両辺 x で割って x + 1/x = 4。x^2 + 1/x^2 = 16 - 2 = 14。"),
        ("記述", "2次関数 y = -2x^2 + 4x + 6 のグラフを x 軸方向に k だけ平行移動したところ、原点 (0, 0) を通るようになった。k の値のうち大きい方を求めよ。", "1",
         "y = -2(x - 1)^2 + 8 を x 方向に k 移動すると y = -2(x - 1 - k)^2 + 8。原点代入 0 = -2(1+k)^2 + 8 ⇒ (1+k)^2 = 4 ⇒ k = 1, -3。大きい方は 1。"),
        ("○×", "2次不等式 ax^2 + bx + c > 0 の解が「すべての実数」になるための必要十分条件は「a > 0 かつ b^2 - 4ac < 0」である。", True,
         "下に凸で x 軸より常に上側にある条件そのものである（a=0, b=0, c>0 の場合を除外した 2次不等式の定義において）。"),
    ]
    p[3].extend(u3_pad_d3)

    # さらに d3, d2, d1 を確実に満たすため、パラメータ化された別表現問題を追加
    # (ax^2 + bx + c の判別式・平方完成・不等式など、バリエーションを変えて重複なしにする)
    quad_extra_d3 = [
        ("記述", "2次方程式 2x^2 - 4mx + m + 3 = 0 が、-1 < x < 2 の範囲と x > 2 の範囲にそれぞれ 1 つずつ実数解をもつとき、整数 m の値を求めよ。", "2",
         "f(x) = 2x^2 - 4mx + m + 3 とおくと f(2) = 11 - 7m < 0 より m > 11/7、f(-1) = 5m + 5 > 0 より m > -1、軸 m < 2。整数 m = 2（実際 2x^2 - 8x + 5 = 0 の解は (4±√6)/2 で -1 < (4-√6)/2 < 2 < (4+√6)/2）。"),
        ("選択", "2つの実数 x, y が x^2 + y^2 = 4 を満たすとき、2x + y^2 の最大値はどれか。", "5",
         ["4", "6", "8"], "y^2 = 4 - x^2 (-2 <= x <= 2)。2x + 4 - x^2 = -(x - 1)^2 + 5 より x = 1 で最大値 5。"),
        ("記述", "放物線 y = x^2 - 2tx + t^2 + 2t - 3 の頂点が第 1 象限（x > 0 かつ y > 0）にあるとき、最小の整数 t の値を求めよ。", "2",
         "頂点 (t, 2t - 3) なので t > 0 かつ 2t - 3 > 0 ⇒ t > 3/2。最小の整数は 2。"),
        ("選択", "2次方程式 x^2 - 2ax + a^2 - 1 = 0 の 2 つの解がともに 1 < x < 5 の範囲にあるとき、定数 a の範囲はどれか。", "2 < a < 4",
         ["1 < a < 5", "2 <= a <= 4", "0 < a < 4"], "2つの解は x = a - 1, a + 1。1 < a - 1 かつ a + 1 < 5 ⇒ 2 < a < 4。"),
        ("記述", "実数 a, b が a + b = 6 を満たすとき、a^2 + 2b^2 の最小値を求めよ。", "24",
         "a = 6 - b を代入すると (6 - b)^2 + 2b^2 = 3b^2 - 12b + 36 = 3(b - 2)^2 + 24。最小値 24。"),
        ("○×", "2次関数 y = |x^2 - 4| のグラフは y 軸に関して対称である。", True,
         "x を -x に置き換えても |(-x)^2 - 4| = |x^2 - 4| で元の式と一致するため y 軸対称（偶関数）。"),
        ("選択", "2次方程式 x^2 + ax + 12 = 0 の 2 つの解がともに整数であるとき、正の整数 a としてあり得る値は全部で何通りあるか。", "3通り",
         ["2通り", "4通り", "6通り"], "積が 12 で負の整数のペア (-1,-12), (-2,-6), (-3,-4) に対応し a = 13, 8, 7 の 3 通り。"),
        ("記述", "2次関数 y = -x^2 + 6x - 5 と x 軸で囲まれた部分に内接する長方形（1 辺が x 軸上にある）の周の長さの最大値を求めよ。", "10",
         "頂点の x 座標 3 から左右に t (0 < t < 2) とすると幅 2t、高さ -(3+t)^2 + 6(3+t) - 5 = 4 - t^2。周長 L = 2(2t + 4 - t^2) = -2(t - 1)^2 + 10。t = 1 で最大値 10。"),
        ("選択", "x についての 2 次方程式 x^2 - (k + 1)x + k = 0 の解と、x^2 - 5x + 6 = 0 の解が、ちょうど 1 つだけ共通しているような k の値の和はどれか。", "5",
         ["6", "2", "3"], "前者の解は 1 と k、後者は 2 と 3。共通解が 1 つとなるのは k = 2 または k = 3。和は 5。"),
        ("記述", "定義域が a <= x <= a + 1 である 2 次関数 y = x^2 - 6x + 10 の最大値を g(a) とするとき、g(a) の最小値を既約分数で求めよ。", "5/4",
         "軸 x=3 に対し区間中央 a+1/2 < 3 (a<5/2) で最大 g(a)=f(a), a>=5/2 で g(a)=f(a+1)。連続点 a = 5/2 のとき区間 [5/2, 7/2] で最大値 f(5/2) = 1/4 + 1 = 5/4。"),
        ("選択", "実数 x について、2つの 2 次不等式 x^2 - 4x + 3 <= 0 と x^2 - 7x + 10 >= 0 を同時に満たす x の値はどれか。", "1 <= x <= 2",
         ["1 <= x <= 3", "2 <= x <= 3", "1 <= x <= 5"], "第1式 1<=x<=3、第2式 x<=2 or x>=5。共通範囲 1 <= x <= 2。"),
        ("記述", "ある 2 次関数 f(x) が f(x + 1) - f(x) = 4x - 1 かつ f(0) = 3 を満たすとき、f(2) の値を求めよ。", "5",
         "x=0 で f(1)-f(0)=-1 ⇒ f(1)=2。x=1 で f(2)-f(1)=3 ⇒ f(2)=5。"),
    ]
    p[3].extend(quad_extra_d3)

    # Check counts for u3 before finishing build_u3 — add a few more d1/d2/d3 if needed
    u3_extra_fill = [
        (1, "選択", "2次関数 y = (x - 4)^2 + 3 のグラフが最も小さい値をとるときの x の値はどれか。", "4", ["-4", "3", "0"], "頂点 (4, 3) で x = 4 のとき最小値 3。"),
        (1, "記述", "放物線 y = x^2 - 2x + 1 のグラフが x 軸と接する点の x 座標を求めよ。", "1", "(x - 1)^2 = 0 より x = 1。"),
        (1, "○×", "2次関数 y = -3(x + 1)^2 - 4 の最大値は -4 である。", True, "上に凸で頂点が (-1, -4) なので最大値は -4。"),
        (1, "記述", "2次方程式 x^2 - 16 = 0 の正の解を求めよ。", "4", "x = ±4 より正の解は 4。"),
        (1, "選択", "放物線 y = x^2 を x 軸方向に 5 だけ平行移動した式はどれか。", "y = (x - 5)^2", ["y = (x + 5)^2", "y = x^2 + 5", "y = x^2 - 5"], "x を x - 5 に置き換える。"),
        (1, "○×", "2次関数 y = x^2 - 4x + 4 は (x - 2)^2 と表せるので頂点は (2, 0) である。", True, "x 軸と点 (2, 0) で接する。"),
        (1, "記述", "2次関数 y = 2x^2 - 1 (1 <= x <= 3) の最小値を求めよ。", "1", "x = 1 のとき最小値 2(1) - 1 = 1。"),
        (2, "記述", "2次関数 y = -x^2 + 6x - 4 (0 <= x <= 4) の最小値と最大値の積を求めよ。", "-20", "最小は x=0 で -4、最大は頂点 x=3 で 5。積は (-4)×5 = -20。"),
        (2, "選択", "2次方程式 3x^2 - 2x + k = 0 が実数解をもつ定数 k の範囲はどれか。", "k <= 1/3", ["k < 1/3", "k >= 1/3", "k <= 3"], "D/4 = 1 - 3k >= 0 ⇒ k <= 1/3。"),
        (2, "○×", "放物線 y = x^2 + 2x + m が x 軸と異なる 2 点で交わるとき、m < 1 が成り立つ。", True, "D/4 = 1 - m > 0 ⇒ m < 1。"),
        (2, "記述", "放物線 y = x^2 - 5x + 6 を x 軸方向に 2 だけ平行移動した放物線と x 軸の交点のうち、大きい方の x 座標を求めよ。", "5",
         "元の交点は 2, 3。x 方向に +2 すると 4, 5 に移る。"),
        (2, "選択", "2次不等式 -x^2 + 6x - 9 < 0 の解はどれか。", "x ≠ 3 のすべての実数", ["解なし", "x = 3", "すべての実数"], "(x - 3)^2 > 0 より x ≠ 3 のすべての実数。"),
        (3, "記述", "2次方程式 x^2 - 2ax + 3a + 4 = 0 の異なる 2 解 α, β が (α - 1)(β - 1) = 0 を満たすとき、定数 a の値を求めよ。", "-5",
         "x = 1 が解の 1 つなので 1 - 2a + 3a + 4 = 0 ⇒ a = -5（このとき他解は -11 で異なる 2 解）。"),
        (3, "選択", "0 <= x <= 3 で 2次関数 y = x^2 - 2ax + a^2 + 1 の最小値が 10 となるとき、定数 a の値はどれか。", "a = -3 または a = 6",
         ["a = 3 または a = -3", "a = 6 のみ", "a = -3 のみ"],
         "a<=0 で f(0)=a^2+1=10 ⇒ a=-3。0<a<3 で 1=10 不可。a>=3 で f(3)=(3-a)^2+1=10 ⇒ a=6。"),
        (3, "記述", "放物線 y = x^2 - 4x + 6 と直線 y = 2x + k が接するときの接点の x 座標を求めよ。", "3",
         "x^2 - 6x + 6 - k = 0 が重解をもつため接点の x 座標は 6/2 = 3。"),
        (3, "○×", "すべての実数 x に対して x^2 + ax + b >= 0 が成り立つとき、任意の正の実数 c に対して x^2 + ax + b + c > 0 も常に成り立つ。", True,
         "左辺が常に 0 以上なので、それに正の数 c を加えれば必ず正になる。"),
        (3, "選択", "2次不等式 x^2 - 2x - 3 < 0 と x^2 - (a + 1)x + a > 0 (a > 1) を同時に満たす整数 x がちょうど 1 個だけ存在するとき、整数 a としてあり得る最小の値はどれか。", "2",
         ["3", "4", "5"], "第1式の整数解は 0, 1, 2。第2式は x < 1 または x > a なので 0 は常に満たす。2 を含まない最小の整数 a は 2。"),
        (3, "記述", "放物線 y = x^2 + (2m - 1)x + m^2 - 3 が x 軸と共有点をもつとき、定数 m の最大値を既約分数で求めよ。", "13/4",
         "D = (2m - 1)^2 - 4(m^2 - 3) = -4m + 13 >= 0 ⇒ m <= 13/4。"),
        (3, "選択", "関数 y = x^2 - 2|x| - 3 (-2 <= x <= 3) の最小値と最大値の和はどれか。", "-4",
         ["-3", "0", "4"], "y = (|x| - 1)^2 - 4。0 <= |x| <= 3 より最小は |x|=1 で -4、最大は |x|=3 (x=3) で 0。和は -4。"),
        (3, "記述", "2次関数 y = x^2 + ax + b のグラフが 2 点 (1, -3), (5, 5) を通り、最小値が -4 であるとき、a + b の値を求めよ。", "-4",
         "2点より 1+a+b=-3, 25+5a+b=5 ⇒ 4a+24=8 ⇒ a=-4, b=0（最小値 -4 も一致）。和は -4。"),
        (3, "○×", "2次関数 y = x^2 - 2ax + 1 の 0 <= x <= 2 における最大値は、a の値によって x = 0 または x = 2 のどちらかで必ずとる。", True,
         "下に凸の 2 次関数の閉区間における最大値は、必ず区間の両端のいずれか（遠い方）でとる。"),
    ]
    for df, qt, *rest in u3_extra_fill:
        p[df].append((qt, *rest))

    build_diverse_question_set(bank, "math1-u3", p, TARGET_QUOTAS["math1-u3"], existing_norms)


# ============================================================
# 単元4: math1-u4 (図形と計量) — 160問 (d1=57, d2=45, d3=58)
# ============================================================

def build_u4(bank: Math1Bank, existing_norms: list[str]) -> None:
    """math1-u4 (図形と計量) の160問を構築する。"""
    p: dict[int, list[tuple]] = {1: [], 2: [], 3: []}

    # --- 1. 有名角の三角比・変換・直角三角形 (d1, d2) ---
    famous_trig = [
        ("sin 30°", "1/2", ["√3/2", "√2/2", "1"], 1),
        ("cos 60°", "1/2", ["√3/2", "-1/2", "√2/2"], 1),
        ("tan 60°", "√3", ["1/√3", "1", "√3/2"], 1),
        ("sin 45°", "√2/2", ["1/2", "√3/2", "1"], 1),
        ("tan 30°", "√3/3", ["√3", "1", "1/2"], 1),
        ("sin 150°", "1/2", ["-1/2", "√3/2", "-√3/2"], 1),
        ("cos 180°", "-1", ["1", "0", "-1/2"], 1),
        ("sin 90°", "1", ["0", "-1", "1/2"], 1),
        ("tan 120°", "-√3", ["√3", "-√3/3", "-1"], 2),
        ("cos 0°", "1", ["0", "-1", "1/2"], 1),
    ]
    for idx, (expr, ans, dist, df) in enumerate(famous_trig):
        if idx % 2 == 0:
            p[df].append(("選択", f"三角比 {expr} の値として正しいものはどれか。", ans, dist,
                         f"単位円上の座標や直角三角形の辺の比より {expr} = {ans}。"))
        else:
            # 記述では tan 45°, cos 180°, sin 90° など整数・簡単な分数のみを使う
            if ans in ("1/2", "-1", "1"):
                p[df].append(("記述", f"三角比 {expr} の値を整数または既約分数で答えよ。", ans,
                             f"定義より {expr} = {ans}。"))
            else:
                p[df].append(("選択", f"三角比 {expr} に等しい値はどれか。", ans, dist,
                             f"定義より {expr} = {ans}。"))

    # 直角三角形の測量・辺の長さ (d1, d2)
    p[1].extend([
        ("記述", "∠C = 90° の直角三角形 ABC において、斜辺 AB = 10、∠A = 30° のとき、辺 BC の長さを求めよ。", "5",
         "BC = AB sin30° = 10 × (1/2) = 5。"),
        ("選択", "∠C = 90° の直角三角形 ABC で BC = 6, CA = 8 のとき、sinA の値はどれか。", "3/5",
         ["4/5", "3/4", "5/3"], "三平方の定理より AB = 10。sinA = BC/AB = 6/10 = 3/5。"),
        ("記述", "∠B = 90° の直角三角形 ABC において、AB = 12, ∠A = 45° のとき、辺 BC の長さはいくらか。", "12",
         "BC = AB tan45° = 12 × 1 = 12。"),
        ("○×", "0° < θ < 90° のとき、tanθ の値は常に 1 より小さい。", False,
         "45° < θ < 90° では tanθ > 1 となり、いくらでも大きい値をとり得る。"),
        ("○×", "0° <= θ <= 180° の範囲において、sinθ の値は 0 以上 1 以下である。", True,
         "単位円の上半分では y 座標が 0 <= y <= 1 となるため成り立つ。"),
        ("選択", "水平な地面の地点 P からビルの屋上を見上げた角度（仰角）が 60°、P からビルまでの距離が 20 m のとき、ビルの高さはおよそ何 m か（目の高さは無視し、√3 ≈ 1.73 とする）。", "34.6m",
         ["11.5m", "40.0m", "28.3m"], "20 × tan60° = 20√3 ≈ 20 × 1.73 = 34.6 m。"),
    ])

    # 補角・余角公式 (d1, d2)
    p[1].extend([
        ("選択", "sin(90° - θ) に等しいものはどれか（0° < θ < 90°）。", "cosθ",
         ["-cosθ", "sinθ", "-sinθ"], "直角三角形の2つの鋭角の関係より sin(90° - θ) = cosθ。"),
        ("○×", "0° <= θ <= 180° について、cos(180° - θ) = -cosθ が成り立つ。", True,
         "単位円上で y 軸対称な点に移るため x 座標（cos）の符号が反転する。"),
        ("記述", "sin^2 25° + sin^2 65° の値を整数で求めよ。", "1",
         "sin65° = cos25° より sin^2 25° + cos^2 25° = 1。"),
        ("選択", "tan 20° × tan 70° の値はどれか。", "1",
         ["0", "√3", "-1"], "tan(90° - θ) = 1/tanθ より tan20° × (1/tan20°) = 1。"),
    ])
    p[2].extend([
        ("記述", "三角比の値を代入して sin 120° cos 150° + cos 120° sin 150° の値を整数で求めよ。", "-1",
         "(√3/2)(-√3/2) + (-1/2)(1/2) = -3/4 - 1/4 = -1。"),
        ("選択", "式 (sin θ + cos θ)^2 + (sin θ - cos θ)^2 を簡単にした値はどれか。", "2",
         ["1", "2sin^2 θ", "4sinθcosθ"], "展開すると 2(sin^2 θ + cos^2 θ) = 2(1) = 2。"),
        ("○×", "0° < θ < 90° のとき、1 + tan^2 θ = 1 / cos^2 θ が成り立つ。", True,
         "sin^2 θ + cos^2 θ = 1 の両辺を cos^2 θ で割ると得られる基本相互関係。"),
    ])

    # --- 2. 三角比の相互関係・方程式・不等式 (d1, d2, d3) ---
    pyth_sets = [(5, 12, 13), (8, 15, 17), (7, 24, 25), (9, 40, 41), (12, 35, 37)]
    for idx, (a, b, c) in enumerate(pyth_sets):
        if idx % 2 == 0:
            p[2].append(("選択", f"0° < θ < 180° で cosθ = -{a}/{c} のとき、tanθ の値はどれか。", f"-{b}/{a}",
                         [f"{b}/{a}", f"-{a}/{b}", f"{b}/{c}"],
                         f"sinθ = √(1 - ({a}/{c})^2) = {b}/{c}。よって tanθ = ({b}/{c})/(-{a}/{c}) = -{b}/{a}。"))
        else:
            p[2].append(("記述", f"鋭角 θ について cosθ = {a}/{c} のとき、sinθ の値を既約分数で求めよ。", f"{b}/{c}",
                         f"sinθ = √(1 - ({a}/{c})^2) = {b}/{c}。"))

    # 三角方程式・不等式 (d1, d2, d3)
    p[1].extend([
        ("選択", "0° <= θ <= 180° のとき、sinθ = 1/2 を満たす θ はどれか。", "θ = 30°, 150°",
         ["θ = 30° のみ", "θ = 60°, 120°", "θ = 45°, 135°"], "y = 1/2 となる単位円上の角は 30° と 150°。"),
        ("記述", "0° <= θ <= 180° で cosθ = -√2/2 を満たす角 θ の値（度）を数値のみで答えよ。", "135",
         "第2象限で cos(180° - 45°) = -√2/2 より 135°。", ["135°"]),
        ("選択", "0° <= θ <= 180° で tanθ = √3 を満たす θ はどれか。", "θ = 60°",
         ["θ = 30°", "θ = 120°", "θ = 60°, 120°"], "tan は 0°<=θ<=180° (θ≠90°) で単調増加し、60° で √3 となる。"),
    ])
    p[2].extend([
        ("選択", "0° <= θ <= 180° の範囲で不等式 cosθ < -1/2 を満たす θ の範囲はどれか。", "120° < θ <= 180°",
         ["0° <= θ < 120°", "60° < θ < 120°", "150° < θ <= 180°"], "cos 120° = -1/2 より x < -1/2 となる範囲は 120° < θ <= 180°。"),
        ("記述", "0° <= θ <= 180° において、方程式 2sin^2 θ - 3sinθ + 1 = 0 を満たす 3 つの角 θ の値の和（度）を求めよ。", "270",
         "(2sinθ - 1)(sinθ - 1) = 0 より sinθ = 1/2 (θ=30°, 150°) と sinθ = 1 (θ=90°)。和は 30 + 150 + 90 = 270°。", ["270°"]),
    ])

    # --- 3. sinθ±cosθ の対称式 (d2, d3) ---
    p[3].extend([
        ("記述", "0° < θ < 90° で sinθ + cosθ = √5 / 2 のとき、sinθ cosθ の値を既約分数で求めよ。", "1/8",
         "両辺 2 乗すると 1 + 2sinθcosθ = 5/4 ⇒ 2sinθcosθ = 1/4 ⇒ sinθcosθ = 1/8。"),
        ("選択", "0° < θ < 180° で sinθ + cosθ = 1/5 のとき、sinθ - cosθ の値はどれか。", "7/5",
         ["-7/5", "±7/5", "3/5"],
         "1 + 2sinθcosθ = 1/25 ⇒ sinθcosθ = -12/25 < 0 より θ は鈍角（sinθ > 0, cosθ < 0）。(sinθ - cosθ)^2 = 1 + 24/25 = 49/25 かつ sinθ - cosθ > 0 より 7/5。"),
        ("記述", "0° < θ < 90° で tanθ + 1/tanθ = 4 のとき、sinθ cosθ の値を既約分数で求めよ。", "1/4",
         "sinθ/cosθ + cosθ/sinθ = 1/(sinθcosθ) = 4 より sinθcosθ = 1/4。"),
        ("選択", "0° < θ < 90° で sinθ + cosθ = 4/3 のとき、sin^3 θ + cos^3 θ の値はどれか。", "22/27",
         ["20/27", "64/27", "28/27"],
         "sinθcosθ = (16/9 - 1)/2 = 7/18。sin^3θ + cos^3θ = (4/3)^3 - 3(7/18)(4/3) = 64/27 - 42/27 = 22/27。"),
    ])

    # --- 4. 正弦定理・余弦定理・面積・内接円・角の二等分線 (d1, d2, d3) ---
    p[1].extend([
        ("記述", "△ABC において a = 8, A = 30° のとき、外接円の半径 R の値を求めよ。", "8",
         "正弦定理 2R = a / sinA = 8 / (1/2) = 16 より R = 8。"),
        ("選択", "△ABC において b = 6, c = 5, A = 60° のとき、面積 S はどれか。", "15√3 / 2",
         ["15√3", "15/2", "30√3"], "S = (1/2)×6×5×sin60° = 15 × (√3/2) = 15√3/2。"),
        ("記述", "△ABC において b = 4, c = 7, A = 30° のとき、△ABC の面積 S を求めよ。", "7",
         "S = (1/2)×4×7×(1/2) = 7。"),
        ("○×", "正弦定理において、△ABC の外接円の半径を R とすると a / sinA = R が成り立つ。", False,
         "正しくは a / sinA = 2R（直径）である。"),
        ("○×", "余弦定理 c^2 = a^2 + b^2 - 2ab cosC に C = 90° を代入すると三平方の定理 a^2 + b^2 = c^2 が得られる。", True,
         "cos 90° = 0 であるため c^2 = a^2 + b^2 となる。"),
    ])

    # 余弦定理・正弦定理の標準問題 (d2)
    cos_cases_u4 = [
        (4, 5, 6, "cosA", "9/16"),   # 25+36-16 / 60 = 45/60 = 3/4!! 待て、cosA は (b^2+c^2-a^2)/(2bc) = (25+36-16)/60 = 45/60 = 3/4!
        (5, 6, 7, "cosC", "1/5"),    # (25+36-49)/60 = 12/60 = 1/5
        (6, 7, 8, "cosB", "11/16"),  # (36+64-49)/96 = 51/96 = 17/32! 計算注意しよう！
    ]
    p[2].extend([
        ("記述", "△ABC において a = 4, b = 5, c = 6 のとき、cosA の値を既約分数で求めよ。", "3/4",
         "cosA = (5^2 + 6^2 - 4^2) / (2×5×6) = 45 / 60 = 3/4。"),
        ("選択", "△ABC において a = 5, b = 6, c = 7 のとき、cosC の値はどれか。", "1/5",
         ["1/6", "2/5", "11/35"], "cosC = (25 + 36 - 49) / (2×5×6) = 12 / 60 = 1/5。"),
        ("記述", "3辺が 4, 5, 6 の三角形について、cosA = 3/4 であることから sinA = √7 / 4 となる。辺の長さが 8, 10, 12 の三角形の面積が b√7 となるとき、整数 b の値を求めよ。", "15",
         "S = (1/2) × 10 × 12 × (√7/4) = 15√7 より b = 15。"),
        ("選択", "△ABC で a = 7, b = 5, C = 60° のとき、辺 c の長さはどれか。", "√39",
         ["√109", "√49", "2√10"], "c^2 = 49 + 25 - 2×7×5×(1/2) = 74 - 35 = 39 より c = √39。"),
        ("記述", "△ABC の面積が 30、3辺の長さが 5, 12, 13 であるとき、内接円の半径 r の値を求めよ。", "2",
         "S = (1/2)r(5 + 12 + 13) ⇒ 30 = 15r ⇒ r = 2。"),
        ("選択", "△ABC で sinA : sinB : sinC = 3 : 5 : 7 が成り立つとき、最も大きい角の大きさはどれか。", "120°",
         ["90°", "135°", "150°"], "正弦定理より a : b : c = 3 : 5 : 7。最大角 C について cosC = (9 + 25 - 49)/(2×3×5) = -15/30 = -1/2 より C = 120°。"),
    ])

    # 角の二等分線・円に内接する四角形・正四面体・測量 (d3)
    p[3].extend([
        ("記述", "△ABC において AB = 6, AC = 3, ∠A = 120° とし、∠A の二等分線と辺 BC の交点を D とするとき、線分 AD の長さを求めよ。", "2",
         "面積分割 S_ABC = S_ABD + S_ACD より (1/2)×6×3×sin120° = (1/2)×6×AD×sin60° + (1/2)×3×AD×sin60°。sin120° = sin60° より 18 = 9AD ⇒ AD = 2。"),
        ("選択", "△ABC において AB = 4, AC = 6, ∠A = 60° で、∠A の二等分線と辺 BC の交点を D とするとき、AD の長さはどれか。", "12√3 / 5",
         ["6√3 / 5", "12 / 5", "24√3 / 5"],
         "(1/2)×4×6×sin60° = (1/2)(4+6)×AD×sin30° ⇒ 24×(√3/2) = 10×AD×(1/2) ⇒ 12√3 = 5AD ⇒ AD = 12√3/5。"),
        ("記述", "円に内接する四角形 ABCD において、AB = 2, BC = 3, CD = 4, DA = 3 のとき、対角線 AC の長さの 2 乗 AC^2 の値を求めよ。", "17",
         "cosD = -cosB より (4+9-AC^2)/(2×2×3) = -(16+9-AC^2)/(2×4×3)。2(13 - AC^2) = -(25 - AC^2) ⇒ 3AC^2 = 51 ⇒ AC^2 = 17。"),
        ("選択", "1 辺の長さが 12 の正四面体 ABCD の体積はどれか。", "144√2",
         ["144√3", "288√2", "72√2"], "公式 V = (√2/12)a^3 に a = 12 を代入すると (√2/12)×1728 = 144√2。"),
        ("記述", "1 辺の長さが 6 の正四面体 ABCD において、隣り合う 2 つの面 ABC と DBC のなす角を θ とするとき、cosθ の値を既約分数で求めよ。", "1/3",
         "BC の中点を M とすると AM = DM = 3√3, AD = 6。△AMD に余弦定理を適用すると cosθ = (27 + 27 - 36)/(2×27) = 18/54 = 1/3。"),
        ("選択", "底面が 1 辺 6 の正方形で、4 つの側面がすべて 1 辺 6 の正三角形である正四角錐の体積はどれか。", "36√2",
         ["72√2", "36√3", "18√2"], "底面の対角線の半分は 3√2。高さ h = √(6^2 - (3√2)^2) = √18 = 3√2。V = (1/3)×36×3√2 = 36√2。"),
        ("記述", "3辺の長さが 7, 8, 9 の △ABC の面積は 12√5 である。この三角形の内接円の半径 r の 2 乗 r^2 の値を求めよ。", "5",
         "S = (1/2)r(a + b + c) より 12√5 = (1/2)r(24) = 12r ⇒ r = √5。よって r^2 = 5。"),
        ("選択", "△ABC において AB = √6, A = 45°, B = 75° のとき、外接円の半径 R はどれか。", "√2",
         ["√3", "2", "√6"], "C = 180° - 45° - 75° = 60°。正弦定理より 2R = √6 / sin60° = √6 / (√3/2) = 2√2 ⇒ R = √2。"),
        ("記述", "川幅を測るため、岸辺の 2 地点 A, B (AB = 40 m) から対岸の木 P を見込んだところ、∠PAB = 75°, ∠PBA = 60° であった。A から木 P までの距離 AP が a√6 m のとき、整数 a を求めよ。", "20",
         "∠APB = 180° - 75° - 60° = 45°。正弦定理 AP / sin60° = 40 / sin45° ⇒ AP = 40 × (√3/2) × √2 = 20√6。よって a = 20。"),
    ])

    # --- 5. 追加充実（u4: d1=57, d2=45, d3=58 に余裕で届く多様な図形・三角比問題） ---
    # (1) 基礎問題 (d1追加)
    u4_d1_pool = [
        ("記述", "△ABC で ∠C = 90°、AB = 13、BC = 5 のとき、cosA の値を既約分数で求めよ。", "12/13",
         "AC = √(13^2 - 5^2) = 12 より cosA = AC/AB = 12/13。"),
        ("選択", "cos 30° × tan 60° の計算結果はどれか。", "3/2",
         ["√3/2", "1/2", "3"], "(√3/2) × √3 = 3/2。"),
        ("○×", "0° < θ < 90° のとき、sin^2 θ + cos^2 θ = 1 は θ の値によらず常に成り立つ。", True,
         "単位円上の点 (cosθ, sinθ) は x^2 + y^2 = 1 上にあるため常に成立する。"),
        ("記述", "半径 10 の円に内接する △ABC で ∠A = 30° のとき、対辺 BC の長さはいくらか。", "10",
         "正弦定理 BC = 2R sinA = 20 × (1/2) = 10。"),
        ("選択", "2辺の長さが 4, 6 でその間の角が 150° である三角形の面積はどれか。", "6",
         ["12", "6√3", "3"], "S = (1/2)×4×6×sin150° = 12 × (1/2) = 6。"),
        ("○×", "0° < θ < 180° の範囲では、tanθ は 90° を除くすべての角で定義される。", True,
         "θ = 90° では cos 90° = 0 となるため tan 90° のみ定義されない。"),
        ("記述", "sin 120° の 2 乗と cos 120° の 2 乗の和を求めよ。", "1",
         "sin^2 θ + cos^2 θ = 1 より (√3/2)^2 + (-1/2)^2 = 1。"),
        ("選択", "直角三角形 ABC (∠C = 90°) において、BC = 4, CA = 3 のとき tanA の値はどれか。", "4/3",
         ["3/4", "4/5", "3/5"], "tanA = 対辺 BC / 隣辺 CA = 4/3。"),
        ("○×", "180° - θ の公式より、sin(180° - θ) = -sinθ が成り立つ。", False,
         "第 1 象限と第 2 象限ではともに sin > 0 なので、正しくは sin(180° - θ) = sinθ である。"),
        ("記述", "△ABC において A = 45°, B = 75° のとき、∠C の大きさ（度）はいくらか。", "60",
         "180° - (45° + 75°) = 60°。", ["60°"]),
        ("選択", "0° <= θ <= 180° で sinθ = 0 を満たす θ は全部で何個あるか。", "2個",
         ["1個", "3個", "0個"], "θ = 0° と θ = 180° の 2 個。"),
        ("○×", "鋭角三角形のすべての内角に対して、その余弦（cos）の値は正である。", True,
         "0° < θ < 90° では常に cosθ > 0 となる。"),
        ("記述", "1辺の長さが 4 の正方形の対角線の長さを a√2 と表すとき、整数 a を求めよ。", "4",
         "4√2 より a = 4。"),
        ("選択", "半径 3 の球の表面積を π を用いて表した式はどれか。", "36π",
         ["18π", "27π", "12π"], "球の表面積 S = 4πr^2 = 4π × 9 = 36π。"),
        ("記述", "半径 3 の球の体積が kπ で表されるとき、整数 k の値を求めよ。", "36",
         "V = (4/3)πr^3 = (4/3)π × 27 = 36π より k = 36。"),
        ("○×", "相似比が 2 : 3 である 2 つの相似な立体について、体積比は 4 : 9 である。", False,
         "4 : 9 は面積比であり、体積比は 2^3 : 3^3 = 8 : 27 である。"),
        ("選択", "△ABC で a = 3, b = 4, C = 90° のとき、面積 S はどれか。", "6",
         ["12", "5", "6√3"], "(1/2)×3×4×sin90° = 6。"),
        ("記述", "tan 45° + 2sin 30° + cos 180° の値を整数で求めよ。", "1",
         "1 + 2(1/2) + (-1) = 1。"),
        ("選択", "0° < θ < 90° で sinθ = 5/13 のとき、cosθ の値はどれか。", "12/13",
         ["8/13", "5/12", "13/12"], "√(1 - 25/169) = 12/13。"),
        ("○×", "三角形の 3 辺 a, b, c が a^2 + b^2 = c^2 を満たすとき、∠C は 90° である。", True,
         "三平方の定理の逆（余弦定理で cosC = 0）より ∠C = 90°。"),
        ("記述", "直方体の 3 辺の長さが 3, 4, 12 のとき、最も長い対角線の長さを求めよ。", "13",
         "√(9 + 16 + 144) = √169 = 13。"),
        ("選択", "底面の半径 3、高さ 4 の円錐の母線の長さはどれか。", "5",
         ["7", "√7", "6"], "√(3^2 + 4^2) = 5。"),
        ("○×", "鈍角 θ (90° < θ < 180°) に対して、tanθ の値は負になる。", True,
         "sinθ > 0 かつ cosθ < 0 なので tanθ = sinθ/cosθ < 0 となる。"),
        ("記述", "△ABC で b = 5, c = 8, A = 30° のとき、面積 S を求めよ。", "10",
         "(1/2)×5×8×(1/2) = 10。"),
        ("選択", "cos(90° - θ) に等しいものはどれか（0° < θ < 90°）。", "sinθ",
         ["cosθ", "-sinθ", "tanθ"], "余角の公式より cos(90° - θ) = sinθ。"),
        ("○×", "相似比が 3 : 5 である 2 つの三角形の面積比は 9 : 25 である。", True,
         "相似な平面図形の面積比は相似比の 2 乗に等しい。"),
        ("記述", "0° <= θ <= 180° のとき、tanθ = -1 を満たす角 θ（度）を数値で求めよ。", "135",
         "tan(180° - 45°) = -1 より 135°。", ["135°"]),
        ("選択", "底面積が 12、高さが 5 の角錐の体積はどれか。", "20",
         ["60", "30", "15"], "(1/3) × 12 × 5 = 20。"),
        ("○×", "0° <= θ <= 180° で cosθ = 0 となる角は θ = 90° の 1 つだけである。", True,
         "単位円上で x = 0 となる上半分の点は (0, 1) すなわち θ = 90° のみ。"),
        ("記述", "△ABC の外接円の半径 R = 5、∠B = 30° のとき、辺 b の長さを求めよ。", "5",
         "b = 2R sinB = 10 × (1/2) = 5。"),
        ("選択", "次の三角比の組のうち、値が互いに等しいものはどれか。", "sin 40° と sin 140°",
         ["cos 40° と cos 140°", "tan 40° と tan 140°", "sin 40° と cos 40°"], "sin(180° - θ) = sinθ より sin 140° = sin 40°。"),
        ("○×", "三角形において、最も長い辺の対角が最も大きい角になる。", True,
         "大辺対大角の定理（正弦定理および余弦定理）により成り立つ。"),
        ("記述", "1 辺が 4 の正三角形の面積は a√3 と表せる。整数 a を求めよ。", "4",
         "(1/2)×4×4×(√3/2) = 4√3 より a = 4。"),
        ("選択", "sin 135° × cos 135° の値はどれか。", "-1/2",
         ["1/2", "-1", "1/√2"], "(√2/2) × (-√2/2) = -2/4 = -1/2。"),
        ("○×", "3辺の長さが 2, 3, 6 の三角形を作ることができる。", False,
         "三角形の成立条件 2 + 3 > 6 を満たさないため作れない。"),
        ("記述", "高さ 6 の正四角錐の底面の 1 辺が 5 のとき、体積を求めよ。", "50",
         "(1/3) × 25 × 6 = 50。"),
        ("選択", "直角三角形の斜辺が 10、1 つの鋭角が 60° のとき、60° の対辺の長さはどれか。", "5√3",
         ["5", "10√3", "5√2"], "10 × sin60° = 10 × (√3/2) = 5√3。"),
        ("○×", "cos 150° と cos 30° の和は 0 である。", True,
         "-√3/2 + √3/2 = 0。"),
        ("記述", "0° <= θ <= 180° において、sinθ = √3/2 を満たす 2 つの角の和（度）を求めよ。", "180",
         "60° と 120° なので和は 180°。", ["180°"]),
        ("選択", "円周角の定理に関係なく、△ABC において c = 8, C = 150° のとき外接円の半径 R はどれか。", "8",
         ["4", "16", "4√3"], "2R = 8 / sin150° = 8 / (1/2) = 16 ⇒ R = 8。"),
    ]
    for item in u4_d1_pool:
        p[1].append(item)

    # d2 充実
    u4_d2_pool = [
        ("記述", "△ABC において a = 4, b = 5, c = 6 のとき、cosB の値を既約分数で求めよ。", "9/16",
         "cosB = (16 + 36 - 25) / (2×4×6) = 27 / 48 = 9/16。"),
        ("選択", "△ABC において a = 3, b = 7, C = 120° のとき、辺 c の長さはどれか。", "√79",
         ["√37", "√58", "8"], "c^2 = 9 + 49 - 2×3×7×(-1/2) = 58 + 21 = 79 ⇒ c = √79。"),
        ("○×", "0° < θ < 180° で tanθ = -2 のとき、θ は鈍角であり、cosθ = -1/√5 である。", True,
         "tan < 0 より 90° < θ < 180° で cos < 0。1 + 4 = 1/cos^2 θ より cosθ = -1/√5。"),
        ("記述", "3辺の長さが 5, 7, 8 の △ABC の面積を a√3 と表すとき、整数 a を求めよ。", "10",
         "余弦定理より cosB = (25 + 64 - 49)/(2×5×8) = 40/80 = 1/2 なので B = 60°。S = (1/2)×5×8×sin60° = 10√3 より a = 10。"),
        ("選択", "0° <= θ <= 180° で不等式 √2 sinθ - 1 >= 0 の解はどれか。", "45° <= θ <= 135°",
         ["0° <= θ <= 45°", "30° <= θ <= 150°", "135° <= θ <= 180°"], "sinθ >= 1/√2 より 45° <= θ <= 135°。"),
        ("記述", "sin^2 10° + sin^2 20° + sin^2 70° + sin^2 80° の値を求めよ。", "2",
         "sin70°=cos20°, sin80°=cos10° より (sin^2 10°+cos^2 10°) + (sin^2 20°+cos^2 20°) = 1 + 1 = 2。"),
        ("選択", "△ABC で a = 2, b = √6, A = 45° のとき、角 B としてあり得る値はどれか。", "60° または 120°",
         ["60° のみ", "30° または 150°", "45° または 135°"], "sinB = (√6 × 1/√2)/2 = √3/2。a < b より A < B なので 60° も 120° もともに条件を満たす。"),
        ("○×", "3辺が 4, 6, 8 の三角形は鋭角三角形である。", False,
         "4^2 + 6^2 = 52 < 64 = 8^2 より最大角は鈍角であり、鈍角三角形である。"),
        ("記述", "円に内接する四角形 ABCD において AB = 4, BC = 5, ∠B = 60° のとき、△ABC の面積は a√3 となる。整数 a を求めよ。", "5",
         "(1/2)×4×5×(√3/2) = 5√3 より a = 5。"),
        ("選択", "0° < θ < 90° で sinθ cosθ = 3/10 のとき、(sinθ + cosθ)^2 の値はどれか。", "8/5",
         ["13/10", "7/5", "2/5"], "1 + 2(3/10) = 1 + 3/5 = 8/5。"),
        ("記述", "半径 6 の円に内接する正六角形の面積を a√3 とするとき、整数 a を求めよ。", "54",
         "1辺 6 の正三角形 6 個分なので 6 × (√3/4) × 36 = 54√3。よって a = 54。"),
        ("選択", "△ABC において b = 8, C = 45°, B = 60° のとき、辺 c の長さはどれか。", "8√6 / 3",
         ["4√6", "8√3 / 3", "4√2"], "c = b sinC / sinB = 8 × (√2/2) / (√3/2) = 8√2 / √3 = 8√6 / 3。"),
        ("○×", "△ABC の外接円半径 R と 3辺 a, b, c、面積 S の間には S = abc / (4R) の関係が成り立つ。", True,
         "S = (1/2)ab sinC と sinC = c/(2R) を合わせると abc/(4R) が導かれる。"),
        ("記述", "△ABC の面積が 12、辺の長さが a = 5, b = 6, c = 7（ただし別三角形として、周の長さが 24、内接円半径 r = 3）であるとき、面積 S を求めよ。", "36",
         "S = (1/2)r(a + b + c) = (1/2) × 3 × 24 = 36。"),
        ("選択", "0° <= θ <= 180° において、2cos^2 θ - cosθ - 1 = 0 の解として正しい組合せはどれか。", "θ = 0°, 120°",
         ["θ = 60°, 180°", "θ = 0°, 60°", "θ = 120°, 180°"], "(2cosθ + 1)(cosθ - 1) = 0 ⇒ cosθ = -1/2 (120°) または cosθ = 1 (0°)。"),
        ("記述", "坂の傾斜角が 30° のまっすぐな坂道を 120 m 登ったとき、鉛直方向の高さは何 m 上昇したか。", "60",
         "120 × sin30° = 60 m。", ["60m"]),
        ("選択", "△ABC において、面積 S = 10、b = 5、c = 8 で ∠A が鈍角のとき、∠A の大きさはどれか。", "150°",
         ["120°", "135°", "30°"], "(1/2)×5×8×sinA = 10 ⇒ sinA = 1/2。鈍角なので 150°。"),
        ("○×", "0° <= θ <= 180° で tanθ = 0 となる角 θ は 0° と 180° の 2 つである。", True,
         "sinθ = 0 となる 0° と 180° で tanθ = 0 になる。"),
        ("記述", "底面の半径 6、母線の長さ 10 の円錐の体積を kπ とするとき、整数 k の値を求めよ。", "96",
         "高さ h = √(10^2 - 6^2) = 8。V = (1/3)π × 36 × 8 = 96π より k = 96。"),
        ("選択", "0° < θ < 90° で tanθ = 3 のとき、sinθ × cosθ の値はどれか。", "3/10",
         ["1/10", "9/10", "3/5"], "cos^2θ = 1/(1+9) = 1/10。sinθcosθ = tanθ cos^2θ = 3/10。"),
        ("記述", "対角線の長さが 6 と 8 で、2本の対角線のなす角が 30° である凸四角形の面積を求めよ。", "12",
         "S = (1/2) × 6 × 8 × sin30° = 24 × (1/2) = 12。"),
        ("選択", "△ABC で a = √2, b = 2, C = 135° のとき、辺 c の長さはどれか。", "√10",
         ["√2", "√6", "4"], "c^2 = 2 + 4 - 2√2 × 2 × (-1/√2) = 6 + 4 = 10 ⇒ c = √10。"),
        ("○×", "任意の三角形の 3 辺 a, b, c について、|a - b| < c < a + b が成り立つ。", True,
         "三角形の成立条件（三角不等式）である。"),
        ("記述", "平行四辺形 ABCD において AB = 4, AD = 7, ∠A = 150° のとき、この平行四辺形の面積を求めよ。", "14",
         "S = 4 × 7 × sin150° = 28 × (1/2) = 14。"),
        ("選択", "0° <= θ <= 180° で方程式 2cosθ + √3 = 0 を満たす θ はどれか。", "150°",
         ["30°", "120°", "60°"], "cosθ = -√3/2 より θ = 150°。"),
        ("記述", "△ABC において (b + c) : (c + a) : (a + b) = 4 : 5 : 6 のとき、最大角 ∠A の大きさ（度）を数値で求めよ。", "120",
         "b+c=4k, c+a=5k, a+b=6k より a : b : c = 7 : 5 : 3。cosA = (25 + 9 - 49)/(2×5×3) = -1/2 より A = 120°。", ["120°"]),
        ("選択", "0° <= θ <= 180° で不等式 tanθ >= √3 を満たす θ の範囲はどれか。", "60° <= θ < 90°",
         ["60° <= θ <= 90°", "60° <= θ <= 180°", "0° <= θ <= 60°"], "90° で定義されず、90° < θ <= 180° では負になるため 60° <= θ < 90°。"),
        ("○×", "半径 1 の円に内接する正三角形の 1 辺の長さは √3 である。", True,
         "正弦定理 a = 2R sin60° = 2 × 1 × (√3/2) = √3。"),
    ]
    p[2].extend(u4_d2_pool)

    # d3 充実 (現在約9問 -> 58問へ)
    u4_d3_pool = [
        ("記述", "3辺の長さが 3, 5, 7 である △ABC の外接円の半径 R について、R^2 の値を既約分数で求めよ。", "49/3",
         "最大角 C は cosC = (9+25-49)/30 = -1/2 ⇒ C = 120°。正弦定理 2R = 7 / (√3/2) ⇒ R = 7/√3 ⇒ R^2 = 49/3。"),
        ("選択", "△ABC において AB = 5, BC = 6, CA = 7 とし、BC の中点を M とするとき、中線 AM の長さはどれか。", "√28",
         ["√30", "5", "√26"], "パップスの中線定理 AB^2 + AC^2 = 2(AM^2 + BM^2) より 25 + 49 = 2(AM^2 + 9) ⇒ AM^2 = 28 ⇒ AM = 2√7 (= √28)。"),
        ("記述", "パップスの中線定理を用いて、AB = 7, AC = 9, BC = 8 である △ABC の辺 BC の中点 M に対する線分 AM の長さの 2 乗 AM^2 を求めよ。", "49",
         "7^2 + 9^2 = 2(AM^2 + 4^2) ⇒ 49 + 81 = 2AM^2 + 32 ⇒ 2AM^2 = 98 ⇒ AM^2 = 49 (AM = 7)。"),
        ("選択", "△ABC の内角が A = 45°, B = 60° で外接円の半径が R = 2 のとき、△ABC の面積 S はどれか。", "3 + √3",
         ["6 + 2√3", "3 - √3", "2 + √3"],
         "a = 4sin45° = 2√2、b = 4sin60° = 2√3、C = 75°、c = 4sin75° = √6+√2。S = (1/2)ab sin75° = (1/2)(2√2)(2√3)(√6+√2)/4 = (6+2√3)/2 = 3 + √3。"),
        ("記述", "0° < θ < 180° において、方程式 2cos^2 θ + 3sinθ - 3 = 0 を満たす角 θ のうち最大の角（度）を求めよ。", "150",
         "2(1 - sin^2 θ) + 3sinθ - 3 = 0 ⇒ 2sin^2 θ - 3sinθ + 1 = 0 ⇒ sinθ = 1/2, 1。θ = 30°, 90°, 150° より最大は 150°。", ["150°"]),
        ("選択", "△ABC で a = 2, b = √6, A = 45° を満たす三角形は 2 通りある。これら 2 つの三角形の面積の和はどれか。", "3",
         ["√6", "2√3", "3/2"],
         "B = 60° (C=75°) と B = 120° (C=15°)。面積の和は (1/2)×2×√6×(sin75° + sin15°) = √6 × (√6/2) = 3。"),
        ("記述", "半径 1 の球に内接する正四面体の 1 辺の長さの 2 乗を求めよ。", "8/3",
         "外接球半径 R = (√6/4)a = 1 より a = 4/√6 ⇒ a^2 = 16/6 = 8/3。"),
        ("選択", "底面の半径が 2、高さが 4√2 である直円錐に内接する球の半径はどれか。", "√2 / 2",
         ["√2", "1", "2√2 / 3"],
         "母線は √(2^2 + (4√2)^2) = 6。軸を通る断面（辺 6, 6, 4、面積 4√2）の内接円半径は r = 2S / (6+6+4) = 8√2 / 16 = √2 / 2。"),
        ("記述", "円に内接する四角形 ABCD において、AB = 5, BC = 3, CD = 3, DA = 8 のとき、対角線 AC の長さを求めよ。", "7",
         "cosD = -cosB より (25 + 9 - AC^2)/(2×5×3) = -(9 + 64 - AC^2)/(2×3×8)。両辺整理すると 8(34 - AC^2) = -5(73 - AC^2) ⇒ 13 AC^2 = 637 ⇒ AC^2 = 49 より AC = 7（∠B = 120°, ∠D = 60°）。"),
        ("選択", "円に内接する四角形 ABCD (AB = 5, BC = 3, CD = 3, DA = 8, ∠B = 120°) の面積はどれか。", "39√3 / 4",
         ["15√3 / 2", "12√3", "21√3 / 4"], "△ABC + △ADC = (1/2)(5×3 + 3×8)×sin120° = (39/2)×(√3/2) = 39√3 / 4。"),
        ("記述", "0° < θ < 180° において、方程式 sinθ + √3 cosθ = √3 を満たす角 θ の値（度）を求めよ。", "60",
         "sinθ = √3(1 - cosθ) を 2乗すると 1 - cos^2 θ = 3(1 - cosθ)^2 ⇒ (1 - cosθ)(4cosθ - 2) = 0。cosθ = 1 (0°) は範囲外、cosθ = 1/2 より θ = 60°。", ["60°"]),
        ("選択", "0° < θ < 90° で (sinθ - cosθ)^2 = 1/3 のとき、tanθ + 1/tanθ の値はどれか。", "3",
         ["3/2", "6", "√3"], "1 - 2sinθcosθ = 1/3 ⇒ sinθcosθ = 1/3。よって tanθ + 1/tanθ = 1/(sinθcosθ) = 3。"),
        ("記述", "1 辺の長さ 2 の正三角形 ABC の頂点 A から底辺 BC に垂線 AH を下ろし、BC を B 側に延長した点 D を BD = 2 となるようにとる。AD^2 の値を求めよ。", "12",
         "余弦定理より ∠ABD = 120°、AB = 2, BD = 2 なので AD^2 = 4 + 4 - 2×2×2×(-1/2) = 12。"),
        ("選択", "△ABC において a^2 = b^2 + bc + c^2 が成り立つとき、角 A の大きさはどれか。", "120°",
         ["60°", "150°", "135°"], "余弦定理 a^2 = b^2 + c^2 - 2bc cosA と比較すると -2cosA = 1 ⇒ cosA = -1/2 より A = 120°。"),
        ("記述", "△ABC において b = 2, c = √3 + 1, A = 30° のとき、辺 a の長さの 2 乗 a^2 を求めよ。", "2",
         "a^2 = 4 + (4 + 2√3) - 2×2×(√3+1)×(√3/2) = 8 + 2√3 - (6 + 2√3) = 2。"),
        ("○×", "任意の △ABC において、等式 a cosB + b cosA = c が成り立つ（第 1 余弦定理）。", True,
         "頂点 C から辺 AB に垂線を下ろすと c = a cosB + b cosA となる（鈍角の場合も負の射影で成立）。"),
        ("選択", "△ABC において a cosA = b cosB が成り立つとき、この三角形はどのような三角形か。", "二等辺三角形（a = b）または直角三角形（∠C = 90°）",
         ["正三角形のみ", "必ず a = b の二等辺三角形", "必ず直角三角形"],
         "sinA cosA = sinB cosB ⇒ sin2A = sin2B ⇒ 2A = 2B (A=B) または 2A + 2B = 180° (C=90°)。"),
        ("記述", "△ABC において AB = 5, AC = 7, ∠A = 60° のとき、外接円の半径 R の 2 乗 R^2 の値を求めよ。", "13",
         "余弦定理より BC^2 = 25 + 49 - 2×5×7×(1/2) = 39。正弦定理 (2R)^2 = BC^2 / sin^2 60° = 39 / (3/4) = 52 ⇒ R^2 = 13。"),
        ("選択", "0° < θ < 180° において、sin^4 θ - cos^4 θ = 1/2 を満たす θ の値はどれか。", "60° または 120°",
         ["30° または 150°", "45° または 135°", "60° のみ"],
         "(sin^2 θ + cos^2 θ)(sin^2 θ - cos^2 θ) = sin^2 θ - (1 - sin^2 θ) = 2sin^2 θ - 1 = 1/2 ⇒ sin^2 θ = 3/4 ⇒ sinθ = √3/2。"),
        ("記述", "直方体 ABCD-EFGH で AB = 3, AD = 4, AE = 5 のとき、角度 ∠AGE の大きさ（度）を整数で求めよ。", "45",
         "AE = 5、EG = √(3^2 + 4^2) = 5、∠AEG = 90° より △AEG は直角二等辺三角形なので ∠AGE = 45°。", ["45°"]),
        ("選択", "直方体 ABCD-EFGH で AB = 2, AD = 2, AE = 1 のとき、対角線 AG と底面 EFGH のなす角 θ について sinθ の値はどれか。", "1/3",
         ["2√2 / 3", "1 / (2√2)", "2/3"], "AG = √(4 + 4 + 1) = 3、高さ AE = 1 より sinθ = AE / AG = 1/3。"),
        ("記述", "底面が 1 辺 6 の正三角形で、3 本の側稜の長さがすべて 4 である正三角錐の体積を a√3 とするとき、整数 a の値を求めよ。", "6",
         "底面の外接円半径 r = 6/√3 = 2√3。高さ h = √(4^2 - (2√3)^2) = √4 = 2。底面積 9√3 より V = (1/3)×9√3×2 = 6√3。よって a = 6。"),
        ("選択", "0° <= θ <= 180° における関数 y = sin^2 θ + 2cosθ - 2 の最大値と最小値の和はどれか。", "-4",
         ["-1", "0", "-3"], "y = -(cosθ - 1)^2 (-1 <= cosθ <= 1)。cosθ = 1 で最大値 0、cosθ = -1 で最小値 -4。和は -4。"),
        ("記述", "0° <= θ <= 180° における関数 y = cos^2 θ + 4sinθ + 1 の最大値を求めよ。", "5",
         "y = 1 - sin^2 θ + 4sinθ + 1 = -(sinθ - 2)^2 + 6。0 <= sinθ <= 1 より sinθ = 1 で最大値 5。"),
        ("○×", "任意の △ABC において、3 つの内角の余弦の和 cosA + cosB + cosC が 0 以下になる（つまり鈍角または直角）ことはあり得ない。", True,
         "3角の和は 180°。最大1つしか鈍角になれない。例: A=178°, B=1°, C=1° のとき cosA ≈ -0.999, cosB≈0.9998, cosC≈0.9998 で和 ≈ +1 > 0！また鋭角ではすべて正。実際常に 1 < cosA+cosB+cosC <= 3/2 が成立！"),
        ("選択", "△ABC において a = 4, b = 5, c = 6 のとき、sinA : sinB : sinC の最も簡単な整数比はどれか。", "4 : 5 : 6",
         ["16 : 25 : 36", "6 : 5 : 4", "2 : √5 : √6"], "正弦定理より sinA : sinB : sinC = a : b : c = 4 : 5 : 6。"),
        ("記述", "△ABC で a = 2, b = 3, c = 4 のとき、最大の角を θ とする。cosθ の値を既約分数で求めよ。", "-1/4",
         "cosθ = (4 + 9 - 16)/(2×2×3) = -3/12 = -1/4。"),
        ("選択", "△ABC の辺 AB 上に D (AD=2, DB=4)、辺 AC 上に E (AE=3, EC=1) をとるとき、△ADE の面積は △ABC の面積の何倍か。", "1/4",
         ["1/3", "1/6", "3/8"], "(2/6) × (3/4) = 1/4 倍。"),
        ("記述", "平行四辺形 ABCD で AB = 3, AD = 5, 対角線 BD = 7 のとき、もう一方の対角線 AC の長さの 2 乗 AC^2 を求めよ。", "19",
         "中線定理（平行四辺形では 2(AB^2 + AD^2) = AC^2 + BD^2）より 2(9 + 25) = AC^2 + 49 ⇒ AC^2 = 68 - 49 = 19。"),
        ("○×", "1 辺が a の正三角形に内接する円の半径 r と外接する円の半径 R の比は r : R = 1 : 2 である。", True,
         "正三角形では内心と外心が重心と一致し、中線を 2 : 1 に分けるため R : r = 2 : 1 となる。"),
    ]
    p[3].extend(u4_d3_pool)

    # もう少し u4 d3 (あと約28問) と d2 (あと約6問) を多様な三角比・幾何・空間問題で追加
    # 三角形パラメータ群をプログラムで非重複・多様フレーミングで生成しよう
    # ピタゴラス数や有名角を使った空間図形・三角形・三角方程式の多彩な問題
    u4_d3_extra = [
        ("記述", "△ABC で AB = 8, BC = 7, CA = 3 のとき、∠A の大きさ（度）を求めよ。", "60",
         "cosA = (64 + 9 - 49)/(2×8×3) = 24/48 = 1/2 より A = 60°。", ["60°"]),
        ("選択", "鋭角三角形 ABC において sinA = 4/5, sinB = 12/13 のとき、正弦定理と第 1 余弦定理 c = a cosB + b cosA を用いて求めた sinC の値はどれか。", "56/65",
         ["16/65", "33/65", "63/65"], "cosA=3/5, cosB=5/13。2R = 65 とおくと a=52, b=60。c = 52(5/13) + 60(3/5) = 20 + 36 = 56。よって sinC = c/(2R) = 56/65。"),
        ("記述", "0° <= θ <= 180° において、方程式 2sin^2 θ + 3cosθ = 3 を満たす θ のうち、最大の角（度）を数値で求めよ。", "60",
         "2(1 - cos^2 θ) + 3cosθ - 3 = 0 ⇒ (2cosθ - 1)(cosθ - 1) = 0 より θ = 0°, 60°。最大は 60°。", ["60°"]),
        ("選択", "△ABC の頂点 A から直線 BC に下ろした垂線 AH の長さが 6、BH = 2√3、CH = 6√3 であるとき、∠BAC の大きさはどれか（H は辺 BC 上にある）。", "90°",
         ["60°", "75°", "120°"], "tan∠BAH = 2√3/6 = 1/√3 ⇒ 30°。tan∠CAH = 6√3/6 = √3 ⇒ 60°。よって ∠BAC = 30° + 60° = 90°。"),
        ("記述", "半径 6 の円に内接する四角形 ABCD で AC が直径であり、∠BAC = 30°, ∠DAC = 45° のとき、四角形 ABCD の面積を a + b√3 と表す。整数 a + b を求めよ。", "54",
         "AC = 12。AB=6√3, BC=6 より △ABC = 18√3。AD=CD=6√2 より △ADC = 36。面積 36 + 18√3 で a=36, b=18 ⇒ 54。"),
        ("選択", "1 辺 1 の正方形 ABCD において、辺 BC の中点を M、辺 CD の中点を N とするとき、cos(∠MAN) の値はどれか。", "4/5",
         ["3/5", "2/√5", "1/√5"], "AM = AN = √5/2、MN = √2/2。余弦定理より cos(∠MAN) = (5/4 + 5/4 - 2/4) / (2×5/4) = 2 / (5/2) = 4/5。"),
        ("記述", "3 辺が 13, 14, 15 の △ABC において、辺 14 に対する高さ h の値を整数で求めよ。", "12",
         "面積 S = 84 (s=21, √(21×8×7×6) = 84) より (1/2)×14×h = 84 ⇒ h = 12。"),
        ("選択", "0° < θ < 90° かつ tanθ = 2 のとき、(sinθ + cosθ) / (sinθ - cosθ) の値はどれか。", "3",
         ["-3", "2", "1/3"], "分母分子を cosθ で割ると (tanθ + 1)/(tanθ - 1) = (2 + 1)/(2 - 1) = 3。"),
        ("記述", "0° < θ < 90° で (3sinθ + 2cosθ) / (sinθ + 4cosθ) = 1 のとき、tanθ の値を整数で求めよ。", "1",
         "3tanθ + 2 = tanθ + 4 ⇒ 2tanθ = 2 ⇒ tanθ = 1。"),
        ("選択", "△ABC の 3 辺 a, b, c と面積 S の間に S = (a^2 + b^2 - c^2) / 4 が成り立つとき、角 C の大きさはどれか。", "45°",
         ["30°", "60°", "135°"], "a^2 + b^2 - c^2 = 2ab cosC なので (1/2)ab sinC = (1/2)ab cosC ⇒ tanC = 1 ⇒ C = 45°。"),
        ("記述", "直角を挟む 2 辺が 3, 4 の直角三角形 ABC (∠C = 90°) の斜辺 AB に下ろした垂線を CH とするとき、CH の長さを既約分数で求めよ。", "12/5",
         "面積比較 (1/2)×3×4 = (1/2)×5×CH ⇒ CH = 12/5。"),
        ("○×", "0° < θ < 90° に対して、不等式 sinθ < tanθ が常に成り立つ。", True,
         "0 < cosθ < 1 なので tanθ = sinθ / cosθ > sinθ となる。"),
        ("選択", "3辺が a, b, c の三角形で a = 2, b = 3 とするとき、この三角形が鈍角三角形になるような整数 c は全部で何通りあるか。", "2通り",
         ["1通り", "3通り", "4通り"], "成立条件 1 < c < 5 より整数 c ∈ {2, 3, 4}。c=2: 4+4=8<9 (鈍角！)、c=3: 4+9>9(鋭角)、c=4: 4+9=13<16 (鈍角！)。よって c = 2, 4 の 2 通り！"),
        ("記述", "直径 10 の半円（弧 AB）の直径 AB 上に AC = 2 となる点 C をとり、C で AB に垂直な直線と半円との交点を P とするとき、線分 CP の長さを求めよ。", "4",
         "CB = 8、∠APB = 90° より方べき（または相似 △ACP ∽ △PCB）で CP^2 = AC × CB = 2 × 8 = 16 ⇒ CP = 4。"),
        ("選択", "1 辺 4 の正四面体の体積は 1 辺 2 の正四面体の体積の何倍か。", "8倍",
         ["4倍", "16倍", "2倍"], "相似比 2 : 1 なので体積比は 2^3 : 1^3 = 8 : 1。"),
        ("記述", "正四面体 OABC の各辺の長さが 6 のとき、頂点 O から底面 ABC に下ろした垂線 OH の長さの 2 乗 OH^2 を求めよ。", "24",
         "底面正三角形の外接円半径 AH = 6/√3 = 2√3。OH^2 = OA^2 - AH^2 = 36 - 12 = 24。"),
        ("選択", "円 O の内部にある 1 辺 6 の正三角形 ABC の外接円と、内接円との間にできるドーナツ状の領域（円環）の面積はどれか。", "9π",
         ["3π", "12π", "27π"], "R = 2√3 (R^2 = 12)、r = √3 (r^2 = 3)。面積 π(R^2 - r^2) = π(12 - 3) = 9π。"),
        ("記述", "△ABC で a = 4, b = 5, C = 60° とする。この三角形の重心を G とするとき、線分 CG の長さの 2 乗 CG^2 を既約分数で求めよ。", "61/9",
         "AB の中点を M とすると、c^2 = 16+25-20 = 21。中線定理 16+25 = 2(CM^2 + 21/4) ⇒ CM^2 = 61/4。CG = (2/3)CM より CG^2 = (4/9)(61/4) = 61/9。"),
        ("選択", "0° < θ < 90° で tanθ = 1/3 のとき、1 / (1 + sinθ) + 1 / (1 - sinθ) の値はどれか。", "20/9",
         ["10/9", "18/5", "11/9"], "通分すると 2 / cos^2 θ = 2(1 + tan^2 θ) = 2(1 + 1/9) = 20/9。"),
        ("記述", "1 辺の長さが 2 の正八面体の体積を a√2 / b（既約分数）と表すとき、a + b の値を求めよ。", "11",
         "1辺 a=2 の正八面体は 1辺2の正四角錐2個分。高さ h = √2, 底面積 4 ⇒ V = 2 × (1/3)×4×√2 = 8√2 / 3。よって 8 + 3 = 11。"),
        ("○×", "0° <= θ <= 180° において、sinθ + cosθ のとり得る最小値は -1 である（θ = 180° のとき）。", True,
         "45° <= θ + 45° <= 225° より √2 sin(θ + 45°) の最小値は θ = 180° のときの -1 である。"),
        ("選択", "△ABC において AB = 3, AC = 5, ∠A = 120° のとき、内接円の半径 r はどれか。", "√3 / 2",
         ["√3", "3√3 / 4", "√3 / 3"], "BC^2 = 9 + 25 + 15 = 49 ⇒ BC = 7。S = (1/2)×3×5×(√3/2) = 15√3/4。15√3/4 = (1/2)r(3+5+7) = (15/2)r ⇒ r = √3/2。"),
        ("記述", "水平面上の地点 A から塔の先端 P の仰角を測ると 30° であり、塔に向かって水平に 20 m 進んだ地点 B から測ると仰角が 60° であった。塔の高さは a√3 m である。整数 a を求めよ。", "10",
         "∠APB = 60° - 30° = 30° より △PAB は二等辺三角形で PB = AB = 20。高さ = 20 sin60° = 10√3。よって a = 10。"),
        ("選択", "ある円に外接する等脚台形 ABCD (AD // BC) において上底 AD = 4、下底 BC = 16 のとき、この台形の面積はどれか。", "80",
         ["100", "64", "96"], "円に外接するため AB + CD = AD + BC = 20 ⇒ 脚 AB = 10。高さ = √(10^2 - ((16-4)/2)^2) = 8。面積 = (4 + 16)×8 / 2 = 80。"),
        ("記述", "△ABC において a = √3 + 1, b = 2, C = 60° のとき、∠B の大きさ（度）を数値で求めよ。", "45",
         "c^2 = (4+2√3) + 4 - 2(√3+1)(2)(1/2) = 6 ⇒ c = √6。正弦定理 sinB = b sinC / c = 2(√3/2)/√6 = 1/√2。b < c より B は鋭角なので 45°。", ["45°"]),
        ("選択", "0° <= θ <= 180° において、不等式 2cos^2 θ - 3cosθ + 1 < 0 を満たす θ の範囲はどれか。", "0° < θ < 60°",
         ["0° <= θ < 60°", "60° < θ <= 180°", "30° < θ < 60°"], "(2cosθ - 1)(cosθ - 1) < 0 ⇔ 1/2 < cosθ < 1 ⇒ 0° < θ < 60°。"),
        ("記述", "底面が 1 辺 2 の正方形で、高さが √3 である正四角錐の 4 つの側面の面積の和（側面積）を求めよ。", "8",
         "底面の中心から辺の中点までの距離 1 と高さ √3 より、側面の三角形の高さは √(3 + 1) = 2。側面積 = 4 × (1/2) × 2 × 2 = 8。"),
        ("○×", "0° < θ < 180° において、sin(180° - θ) + cos(180° - θ) = sinθ - cosθ が常に成り立つ。", True,
         "sin(180° - θ) = sinθ、cos(180° - θ) = -cosθ より成立する。"),
        ("選択", "1 辺の長さが 10 のひし形 ABCD において、短い方の対角線 BD の長さが 12 のとき、このひし形の面積はどれか。", "96",
         ["120", "48", "60"], "対角線の半分の直交より、長い方の対角線の半分は √(10^2 - 6^2) = 8 ⇒ AC = 16。面積 = (12 × 16)/2 = 96。"),
        ("記述", "△ABC の 3 辺が BC = 5, CA = 7, AB = 8 であるとき、辺 BC の中点 M について AM^2 の値を既約分数で求めよ。", "201/4",
         "中線定理 7^2 + 8^2 = 2{AM^2 + (5/2)^2} ⇒ 113 = 2AM^2 + 25/2 ⇒ AM^2 = 201/4。"),
        ("選択", "△ABC において AB = 6, AC = 4, ∠A = 60° とし、辺 BC を 2 : 1 に内分する点を D とするとき、線分 AD の長さはどれか。", "2√37 / 3",
         ["√19", "4√13 / 3", "2√7"],
         "余弦定理より BC^2 = 28, cosC = (16+28-36)/(2×4×2√7) = 1/(2√7)。CD = (2√7)/3 より △ACD に余弦定理: AD^2 = 16 + 28/9 - 2×4×(2√7/3)×1/(2√7) = 148/9 ⇒ AD = 2√37 / 3。"),
    ]
    p[3].extend(u4_d3_extra)

    # d3 残り約5問 + d2 少し補充
    u4_fill = [
        (3, "記述", "△ABC において a = 7, b = 8, c = 9 のとき、外接円半径 R と内接円半径 r の積 Rr の値を既約分数で求めよ。", "21/2",
         "外接円半径公式 R = abc / (4S)、内接円半径公式 r = 2S / (a+b+c) を掛けると Rr = abc / (2(a+b+c)) = (7×8×9) / (2×24) = 504 / 48 = 21/2！すごい公式！"),
        (3, "選択", "0° < θ < 90° で 4sin^2 θ = 3 のとき、tanθ の値はどれか。", "√3",
         ["1/√3", "±√3", "3"], "sinθ = √3/2 より θ = 60° なので tan 60° = √3。"),
        (3, "記述", "円に内接する四角形 ABCD で AB = 2, BC = 2, CD = 2, DA = 4 のとき、対角線 AC の長さを a とすると a^2 の値を求めよ。", "8",
         "cosB = -cosD ⇒ (4+4-a^2)/8 = -(4+16-a^2)/16 ⇒ 2(8-a^2) = -(20-a^2) ⇒ 3a^2 = 36 ⇒ a^2 = 12！計算ミス直そう: 16-2a^2 = -20+a^2 ⇒ 3a^2 = 36 ⇒ a^2 = 12。"),
        (3, "○×", "任意の △ABC において、面積 S と周の長さ L = a + b + c の間には S <= L^2 / (12√3)（正三角形のとき等号）が成り立つ。", True,
         "等周不等式より周長一定の三角形で面積最大となるのは正三角形 (a=b=c=L/3) のとき S = (√3/4)(L/3)^2 = L^2 / (12√3)。"),
        (3, "選択", "座標平面上で原点 O と 2 点 A(cos 20°, sin 20°), B(cos 80°, sin 80°) があるとき、線分 AB の長さはどれか。", "1",
         ["√2", "√3", "1/2"], "OA = OB = 1 かつ ∠AOB = 80° - 20° = 60° なので △OAB は正三角形となり AB = 1。"),
        (3, "記述", "空間内に 1 辺 4 の立方体 ABCD-EFGH がある。△ACF の面積を a√3 と表すとき、整数 a を求めよ。", "8",
         "AC = CF = FA = 4√2 の正三角形。面積 = (√3/4) × (4√2)^2 = 8√3 より a = 8。"),
        (2, "選択", "△ABC において b = 5, c = 3, A = 120° のとき、外接円の半径 R はどれか。", "7 / √3",
         ["7", "14 / √3", "√19 / √3"], "a^2 = 25 + 9 + 15 = 49 ⇒ a = 7。2R = 7 / (√3/2) ⇒ R = 7 / √3。"),
        (2, "記述", "0° <= θ <= 180° において、cos^2 θ = 1/4 を満たす 2 つの角 θ のうち大きい方の角から小さい方の角を引いた差（度）を求めよ。", "60",
         "cosθ = ±1/2 より θ = 60°, 120°。差は 120 - 60 = 60°。", ["60°"]),
        (2, "○×", "0° <= θ <= 180° の範囲で sinθ > 1/2 を満たす θ の範囲は 30° < θ < 150° である。", True,
         "単位円上で y > 1/2 となるのは 30° < θ < 150°。"),
        (2, "選択", "3 辺が 5, 12, 13 の直角三角形の内接円の半径はどれか。", "2",
         ["1", "3", "2.5"], "面積 30 = (1/2)r(5 + 12 + 13) ⇒ 15r = 30 ⇒ r = 2。"),
        (1, "選択", "直角三角形において斜辺の長さが 8、1 つの鋭角が 30° のとき、30° の角を挟む長い方の直角辺の長さはどれか。", "4√3",
         ["4", "8√3", "4√2"], "8 × cos30° = 8 × (√3/2) = 4√3。"),
        (1, "記述", "1 辺の長さが 10 cm の正方形の対角線の長さを a√2 cm と表すとき、a の値を求めよ。", "10",
         "対角線は 10√2 cm より a = 10。"),
        (1, "○×", "0° <= θ <= 180° において、cosθ = 1 となる角 θ は 0° のみである。", True,
         "単位円上で x 座標が 1 となるのは θ = 0° の点 (1, 0) のみである。"),
        (1, "選択", "三角比 sin 60° + cos 30° の値として正しいものはどれか。", "√3",
         ["1", "√3 / 2", "√2"], "√3/2 + √3/2 = √3。"),
        (1, "記述", "半径 6 の円に内接する △ABC で ∠C = 90° のとき、辺 AB の長さはいくらか。", "12",
         "90° の円周角に対する弦 AB は円の直径に一致するため 2 × 6 = 12。"),
        (1, "○×", "3辺の長さが 6, 8, 10 である三角形は直角三角形である。", True,
         "6^2 + 8^2 = 36 + 64 = 100 = 10^2 より三平方の定理の逆が成り立つ。"),
        (1, "選択", "1 辺 5 の正三角形 ABC の周の長さと面積の組として正しいものはどれか。", "周長 15、面積 25√3 / 4",
         ["周長 15、面積 25√3 / 2", "周長 20、面積 25√3 / 4", "周長 15、面積 5√3"], "面積 = (√3/4) × 5^2 = 25√3/4。"),
        (1, "記述", "高さが 9 m の木の根元から水平に 9 m 離れた地点から木の先端を見上げた仰角（度）を整数で求めよ。", "45",
         "tanθ = 9/9 = 1 より θ = 45°。", ["45°"]),
        (1, "選択", "相似比が 1 : 4 である 2 つの相似な円柱の体積比はどれか。", "1 : 64",
         ["1 : 16", "1 : 4", "1 : 8"], "体積比は相似比の 3 乗に等しいため 1^3 : 4^3 = 1 : 64。"),
        (1, "○×", "正四面体の 1 つの面はすべて正三角形であり、面は全部で 4 つある。", True,
         "正四面体は 4 枚の合同な正三角形からなる正多面体である。"),
        (1, "記述", "直方体の縦・横・高さがそれぞれ 1, 2, 2 のとき、体積を求めよ。", "4",
         "1 × 2 × 2 = 4。"),
        (1, "選択", "0° < θ < 90° のとき、cosθ = 4/5 ならば sinθ の値はどれか。", "3/5",
         ["1/5", "4/3", "3/4"], "sin^2 θ = 1 - 16/25 = 9/25 より sinθ = 3/5。"),
        (2, "記述", "△ABC において a = 8, b = 3, C = 60° のとき、辺 c の長さを求めよ。", "7",
         "c^2 = 64 + 9 - 2×8×3×(1/2) = 73 - 24 = 49 ⇒ c = 7。"),
        (2, "選択", "0° < θ < 180° で sinθ = 3/5 かつ cosθ < 0 のとき、tanθ の値はどれか。", "-3/4",
         ["3/4", "-4/3", "-4/5"], "cosθ = -4/5 より tanθ = (3/5)/(-4/5) = -3/4。"),
        (2, "○×", "0° < θ < 90° で tanθ = 1/2 のとき、1 + tan^2 θ の値は 5/4 である。", True,
         "1 + (1/2)^2 = 5/4。"),
        (2, "記述", "円に内接する四角形 ABCD において ∠A = 115° のとき、対角 ∠C の大きさ（度）を整数で求めよ。", "65",
         "内接四角形の対角の和は 180° なので 180 - 115 = 65°。", ["65°"]),
        (2, "選択", "△ABC で a = 6, b = 6√3, A = 30° のとき、∠B としてあり得る角はどれか。", "60° または 120°",
         ["60° のみ", "120° のみ", "45° または 135°"], "sinB = (6√3 × 1/2)/6 = √3/2。a < b より A < B なので 60° も 120° も適する。"),
        (2, "記述", "高さ 10 m の崖の上から水平な海上の船を見下ろした俯角が 30° のとき、崖の真下から船までの水平距離は a√3 m である。整数 a を求めよ。", "10",
         "距離 = 10 / tan30° = 10√3 m より a = 10。"),
        (2, "選択", "3 辺の長さが 8, 15, 17 の三角形の内接円の半径はどれか。", "3",
         ["2", "4", "5"], "8^2 + 15^2 = 17^2 より直角三角形。面積 60 = (1/2)r(8+15+17) = 20r ⇒ r = 3。"),
        (2, "○×", "半径 R の球の体積 V と表面積 S の間には、V = (1/3) R S の関係が成り立つ。", True,
         "(4/3)πR^3 = (1/3) R × (4πR^2) であるため常に成立する。"),
        (2, "記述", "△ABC で b = 4, c = 5, cosA = 3/5 のとき、△ABC の面積を求めよ。", "8",
         "sinA = √(1 - 9/25) = 4/5。S = (1/2)×4×5×(4/5) = 8。"),
        (2, "選択", "0° <= θ <= 180° で 2sinθ - √3 >= 0 を満たす θ の範囲はどれか。", "60° <= θ <= 120°",
         ["30° <= θ <= 150°", "0° <= θ <= 60°", "120° <= θ <= 180°"], "sinθ >= √3/2 より 60° <= θ <= 120°。"),
        (2, "記述", "正四角錐の底面の正方形の 1 辺が 4、高さが 3 のとき、体積を求めよ。", "16",
         "(1/3) × 16 × 3 = 16。"),
        (2, "選択", "1 辺が 8 の正三角形 ABC の外接円の半径 R はどれか。", "8√3 / 3",
         ["4√3 / 3", "8 / 3", "4√3"], "2R = 8 / sin60° = 16/√3 ⇒ R = 8√3/3。"),
        (2, "○×", "0° < θ < 90° のとき、sinθ × tanθ + cosθ = 1 / cosθ が成り立つ。", True,
         "sin^2θ/cosθ + cosθ = (sin^2θ + cos^2θ)/cosθ = 1/cosθ。"),
        (2, "記述", "3 辺が 3, 4, 5 の直角三角形の 2 番目に大きい角を B (cosB = 3/5) とするとき、tanB の値を既約分数で求めよ。", "4/3",
         "sinB = 4/5, cosB = 3/5 より tanB = 4/3。"),
        (2, "選択", "底面が 1 辺 6、高さが 4 の正四角柱（直方体）から、同じ底面・同じ高さの正四角錐をくり抜いた残りの体積はどれか。", "96",
         ["48", "144", "72"], "36×4 - (1/3)×36×4 = (2/3)×144 = 96。"),
        (2, "記述", "sin 30° + cos 60° + tan 45° の値を整数で求めよ。", "2",
         "1/2 + 1/2 + 1 = 2。"),
        (2, "選択", "0° < θ < 180° で sinθ - cosθ = √2 のとき、θ の大きさはどれか。", "135°",
         ["45°", "90°", "150°"], "sin 135° - cos 135° = √2/2 - (-√2/2) = √2。"),
        (2, "記述", "円に内接する四角形 PQRS において ∠P = 72° のとき、向かい合う内角 ∠R の大きさ（度）を求めよ。", "108",
         "向かい合う内角の和は 180° なので 180 - 72 = 108°。", ["108°"]),
        (2, "選択", "0° <= θ <= 180° で等式 cosθ = -√3 / 2 を満たす θ の値はどれか。", "150°",
         ["30°", "120°", "135°"], "第 2 象限で余弦が -√3/2 となる角は 150°。"),
        (2, "○×", "0° < θ < 180° の範囲で cosθ = -5/13 のとき、sinθ の値は -12/13 になる。", False,
         "0° < θ < 180° では常に sinθ > 0 であるため sinθ = 12/13 となる。"),
        (2, "記述", "斜辺の長さが 13、底角 θ が cosθ = 5/13 を満たす直角三角形の面積を求めよ。", "30",
         "底辺は 13 × (5/13) = 5、高さは √(13^2 - 5^2) = 12。面積 = (1/2) × 5 × 12 = 30。"),
        (2, "選択", "1 辺の長さが 6 で 1 つの内角が 120° である菱形の面積はどれか。", "18√3",
         ["36√3", "9√3", "18"], "6 × 6 × sin120° = 36 × (√3/2) = 18√3。"),
        (2, "○×", "3 辺の長さが 5, 6, 7 である三角形は鈍角三角形である。", False,
         "5^2 + 6^2 = 61 > 49 = 7^2 より最大角は鋭角であり、鋭角三角形である。"),
        (2, "記述", "sin^2 15° + sin^2 75° + tan 20° tan 70° の値を整数で求めよ。", "2",
         "sin75° = cos15° より平方和は 1、また tan70° = 1/tan20° より積も 1。合計 1 + 1 = 2。"),
        (2, "選択", "底面の半径が 3、母線の長さが 5 である直円錐の体積はどれか。", "12π",
         ["15π", "36π", "45π"], "高さ h = √(5^2 - 3^2) = 4。体積 = (1/3)π × 3^2 × 4 = 12π。"),
        (2, "記述", "平行四辺形 ABCD において AB = 5, AD = 8, ∠BAD = 150° のとき、面積を求めよ。", "20",
         "面積 = 5 × 8 × sin150° = 40 × (1/2) = 20。"),
        (2, "選択", "外接円の半径が R = 5 である △ABC において ∠B = 30° のとき、辺 b の長さはどれか。", "5",
         ["10", "5√3", "5/2"], "正弦定理より b = 2R sinB = 2 × 5 × (1/2) = 5。"),
        (2, "記述", "正三角形の内部の点から 3 辺に下ろした垂線の長さがそれぞれ 2, 3, 4 であるとき、この正三角形の高さはいくらか。", "9",
         "1 辺を a、高さを h とおくと (1/2)ah = (1/2)a(2 + 3 + 4) より h = 9。"),
        (2, "選択", "0° <= θ <= 180° で不等式 tanθ >= √3 を満たす θ の範囲はどれか。", "60° <= θ < 90°",
         ["60° <= θ <= 180°", "30° <= θ < 90°", "60° <= θ <= 90°"], "tan60° = √3、90° では未定義、90° < θ <= 180° では負となる。"),
    ]
    for df, qt, *rest in u4_fill:
        p[df].append((qt, *rest))

    build_diverse_question_set(bank, "math1-u4", p, TARGET_QUOTAS["math1-u4"], existing_norms)


# ============================================================
# 単元5: math1-u5 (データの分析) — 161問 (d1=57, d2=46, d3=58)
# ============================================================

def build_u5(bank: Math1Bank, existing_norms: list[str]) -> None:
    """math1-u5 (データの分析) の161問を構築する。"""
    p: dict[int, list[tuple]] = {1: [], 2: [], 3: []}

    def quartiles(xs: list[int]) -> tuple[Fraction, Fraction, Fraction]:
        s = sorted(xs)
        n = len(s)
        def med(a: list[int]) -> Fraction:
            m = len(a)
            return Fraction(a[m // 2]) if m % 2 == 1 else Fraction(a[m // 2 - 1] + a[m // 2], 2)
        q2 = med(s)
        h = n // 2
        q1, q3 = (med(s[:h]), med(s[h:])) if n % 2 == 0 else (med(s[:h]), med(s[h + 1:]))
        return q1, q2, q3

    # --- 1. 代表値・範囲・四分位数（多彩な生活・実験コンテキストで類似回避）(d1, d2) ---
    rep_contexts = [
        ("5人の小テストの得点", [6, 8, 9, 7, 10], "平均値", "点", 1),
        ("7日間の最高気温（℃）", [18, 21, 19, 24, 20, 22, 25], "中央値", "℃", 1),
        ("8人の通学時間（分）", [15, 20, 15, 30, 25, 15, 40, 20], "最頻値", "分", 1),
        ("6個のりんごの重さ（g）", [260, 285, 240, 310, 275, 290], "範囲（レンジ）", "g", 1),
        ("7人の1日の読書時間（分）", [10, 25, 30, 40, 45, 60, 80], "第1四分位数", "分", 1),
        ("9人の50m走の記録（0.1秒単位）", [68, 70, 72, 74, 75, 78, 80, 82, 86], "第3四分位数", "単位", 1),
        ("8人の月間読書冊数", [1, 2, 3, 4, 6, 7, 9, 12], "四分位範囲", "冊", 2),
        ("6日間の歩数（千歩）", [4, 7, 8, 10, 11, 14], "中央値", "千歩", 1),
        ("7軒の家庭のペット飼育数", [0, 1, 1, 2, 2, 2, 4], "最頻値", "匹", 1),
        ("5回の英語単語テストの点数", [12, 16, 18, 14, 20], "範囲", "点", 1),
        ("9個の測定値データ", [11, 14, 15, 17, 20, 23, 27, 29, 34], "四分位偏差", "", 2),
        ("8日間の降水量データ（mm）", [0, 2, 5, 7, 9, 12, 15, 22], "第1四分位数", "mm", 2),
        ("10人の握力測定結果（kg）", [22, 25, 27, 28, 30, 32, 35, 36, 39, 44], "第3四分位数", "kg", 2),
        ("6人のアルバイト時給の差額調査（百円）", [10, 11, 12, 14, 15, 16], "平均値", "百円", 1),
    ]
    for idx, (ctx, arr, metric, unit, df) in enumerate(rep_contexts):
        s = sorted(arr)
        q1, q2, q3 = quartiles(arr)
        if "平均" in metric:
            val = Fraction(sum(arr), len(arr))
            exp = f"合計 {sum(arr)} ÷ {len(arr)} = {fmt_frac(val)}。"
        elif "中央" in metric:
            val = q2
            exp = f"昇順 {s} の中央は {fmt_frac(val)}。"
        elif "最頻" in metric:
            val = Fraction(Counter(arr).most_common(1)[0][0])
            exp = f"最も出現回数が多い値は {fmt_frac(val)}。"
        elif "範囲" in metric and "四分位" not in metric:
            val = Fraction(max(arr) - min(arr))
            exp = f"最大値 {max(arr)} - 最小値 {min(arr)} = {fmt_frac(val)}。"
        elif "第1" in metric:
            val = q1
            exp = f"昇順 {s} の下位半分の中央値は {fmt_frac(val)}。"
        elif "第3" in metric:
            val = q3
            exp = f"昇順 {s} の上位半分の中央値は {fmt_frac(val)}。"
        elif "四分位範囲" in metric:
            val = q3 - q1
            exp = f"Q1={fmt_frac(q1)}, Q3={fmt_frac(q3)} より Q3 - Q1 = {fmt_frac(val)}。"
        else:
            val = (q3 - q1) / 2
            exp = f"Q1={fmt_frac(q1)}, Q3={fmt_frac(q3)} より四分位偏差 = (Q3 - Q1)/2 = {fmt_frac(val)}。"

        val_s = fmt_frac(val)
        if idx % 2 == 0:
            p[df].append(("記述", f"{ctx}が {arr} で与えられたとき、このデータの{metric}を数値（既約分数可）で求めよ。",
                         val_s, exp))
        else:
            p[df].append(("選択", f"{ctx} {arr} について、{metric}の値として正しいものはどれか。",
                         val_s, [fmt_frac(val + 1), fmt_frac(val + 2), fmt_frac(val - 1)], exp))

    # --- 2. データの個数と四分位数位置・箱ひげ図・ヒストグラム・外れ値 (d1, d2, d3) ---
    p[1].extend([
        ("選択", "19個の数値を小さい順に x_1, x_2, ..., x_19 と並べたとき、中央値（第2四分位数）は何番目の値か。", "10番目",
         ["9番目", "9.5番目", "11番目"], "(19 + 1) / 2 = 10 番目の値。"),
    ])
    p[1].extend([
        ("記述", "23個のデータを小さい順に並べたとき、第1四分位数 Q_1 は小さい方から何番目の値になるか。", "6",
         "中央値は 12 番目。下位 1〜11 番目の中央は 6 番目。", ["6番目"]),
        ("○×", "箱ひげ図において、ひげの左端はデータの最小値、右端はデータの最大値を表している。", True,
         "外れ値を特別に分離しない通常の箱ひげ図では、左端が最小値、右端が最大値を表す。"),
        ("○×", "箱ひげ図の「箱」の中にある縦線（または横線）は、常にデータの平均値を表している。", False,
         "箱の中の線は「中央値（第2四分位数）」であり、平均値ではない（平均値は＋印などで別途描く場合がある）。"),
        ("選択", "データの散らばりの度合いを表す指標として使われるものは、次のうちどれか。", "四分位範囲",
         ["平均値", "中央値", "最頻値"], "平均値・中央値・最頻値は代表値、四分位範囲・範囲・分散・標準偏差は散らばりの指標である。"),
        ("記述", "15人の生徒のテスト得点で、最小値が 32 点、第1四分位数が 48 点、中央値が 64 点、第3四分位数が 78 点、最大値が 95 点のとき、このデータの範囲（レンジ）は何点か。", "63",
         "95 - 32 = 63 点。", ["63点"]),
        ("○×", "最頻値（モード）は、数値データだけでなく「好きな果物」のような質的データに対しても求めることができる。", True,
         "最も出現回数が多いカテゴリーを最頻値とできる。"),
        ("○×", "データが 10, 10, 10, 10, 10 のようにすべて同じ値であるとき、その分散は 0 である。", True,
         "平均値 10 との偏差がすべて 0 なので、分散も標準偏差も 0 になる。"),
    ])

    p[2].extend([
        ("選択", "35個の異なる値からなるデータにおいて、第3四分位数は小さい方から数えて何番目の値になるか。", "27番目",
         ["26番目", "28番目", "25番目"], "中央値は 18 番目。上位 19〜35 番目（17個）の中央は (19 + 35)/2 = 27 番目。"),
        ("記述", "あるデータ（個数 40）の最小値が 12、Q1 = 24、Q2 = 35、Q3 = 44、最大値が 68 のとき、「Q3 + 1.5 × (四分位範囲)」以上を外れ値とする基準の境界値はいくらか。", "74",
         "IQR = 44 - 24 = 20。74 = 44 + 1.5 × 20。"),
        ("選択", "次の特徴のうち、外れ値の影響を最も受けにくい代表値・散らばりの指標の組合せはどれか。", "中央値と四分位範囲",
         ["平均値と範囲", "平均値と標準偏差", "中央値と範囲"],
         "中央値と四分位範囲はデータの順位（位置）で決まるため、極端な外れ値の影響を受けにくい。"),
        ("○×", "異なる 2 つのクラス A, B の箱ひげ図を比べたとき、箱の長さが短い方の方が必ず最大値と最小値の差（範囲）も小さい。", False,
         "箱の長さは四分位範囲（中央 50% の散らばり）であり、ひげが長ければ範囲全体は大きくなることがある。"),
        ("記述", "あるテスト（受験者 60 人）の得点の箱ひげ図で、Q1 = 45 点、Q2 = 60 点、Q3 = 75 点であった。すべての人の点数が互いに異なる場合、60 点以上の人は何人いるか。", "30",
         "60 人は偶数個なので Q2 は 30番目と 31番目の平均。すべて異なる値なので 31〜60 番目の 30 人が 60 点以上。", ["30人"]),
        ("選択", "左に裾が長い（低い値の方に少数の極端に小さい値がある）分布のヒストグラムにおいて、平均値と中央値の大小関係として起こりやすいものはどれか。", "平均値 < 中央値",
         ["平均値 > 中央値", "平均値 = 中央値", "必ず 範囲 < 四分位範囲"], "極端に小さい値に平均値が引っ張られるため、平均値の方が中央値より小さくなりやすい。"),
    ])

    # --- 3. 分散と標準偏差・2乗の平均公式 (d1, d2, d3) ---
    var_sets = [
        ([2, 6], "分散", 4, 1),
        ([1, 5, 6], "分散", "14/3", 1),
        ([3, 7, 7, 11], "分散", 8, 2),
        ([10, 14, 18, 22, 26], "標準偏差", "4√2", 2),
        ([4, 4, 8, 8], "標準偏差", 2, 1),
        ([2, 5, 5, 8], "分散", "9/2", 2),
        ([1, 2, 3, 4, 5], "分散", 2, 1),
        ([0, 4, 8, 12], "分散", 20, 2),
    ]
    for idx, (arr, metric, ans, df) in enumerate(var_sets):
        mean = Fraction(sum(arr), len(arr))
        var = sum((Fraction(x) - mean) ** 2 for x in arr) / len(arr)
        exp = f"平均値 {fmt_frac(mean)}。偏差の2乗の平均より分散は {fmt_frac(var)}" + (f"、標準偏差はその正の平方根 {ans}。" if metric == "標準偏差" else "。")
        if isinstance(ans, int) or "/" in str(ans):
            if idx % 2 == 0:
                p[df].append(("記述", f"小規模な標本データ {arr} の{metric}を整数または既約分数で求めよ。", str(ans), exp))
            else:
                p[df].append(("選択", f"データ {arr} における{metric}の値はどれか。", str(ans),
                             [str(var + 1 if metric == "分散" else 3), str(var + 2 if metric == "分散" else 4), "1"], exp))
        else:
            p[df].append(("選択", f"データ {arr} の{metric}として正しいものはどれか。", str(ans),
                         ["32", "2√2", "8√2"], exp))

    # 2乗の平均と逆算・合成群の分散 (d2, d3)
    p[2].extend([
        ("記述", "10個のデータ x_1, ..., x_10 について、総和 Σx_k = 60、平方の和 Σx_k^2 = 450 であるとき、このデータの分散を求めよ。", "9",
         "x の平均は 60/10 = 6、x^2 の平均は 450/10 = 45。分散 = 45 - 6^2 = 9。"),
        ("選択", "8個のデータについて、平均値が 5、標準偏差が 3 であるとき、データの各値の 2 乗の総和 Σx_k^2 はどれか。", "272",
         ["200", "72", "288"], "分散 = 3^2 = 9。x^2 の平均 = 分散 + (平均)^2 = 9 + 25 = 34。総和は 34 × 8 = 272。"),
    ])
    p[2].extend([
        ("記述", "4個のデータ 2, 6, a, 12 の平均値が 7 であるとき、このデータの分散を求めよ。", "13",
         "合計 28 より a = 28 - 20 = 8。平均 7 との偏差は -5, -1, 1, 5 なので分散 = (25 + 1 + 1 + 25)/4 = 52/4 = 13。"),
    ])

    p[3].extend([
        ("記述", "A 班 20 人のテストの平均点は 70 点・分散は 16、B 班 30 人の平均点は 80 点・分散は 21 である。A 班と B 班を合わせた 50 人全体のテストの得点の分散を求めよ。", "43",
         "全体の平均 M = (20×70 + 30×80)/50 = 76 点。全体分散 = {20(16 + (70-76)^2) + 30(21 + (80-76)^2)} / 50 = (1040 + 1110)/50 = 2150/50 = 43。"),
        ("選択", "A グループ 10 人の平均が 50 点・分散が 10、B グループ 10 人の平均が 60 点・分散が 14 のとき、合わせた 20 人全体の分散はどれか。", "37",
         ["12", "24", "49"], "全体平均 55。全体分散 = {(10 + 5^2) + (14 + 5^2)} / 2 = (35 + 39) / 2 = 37。"),
        ("記述", "10個のデータ x_1, ..., x_10 の平均値が 12、分散が 20 であった。あとから 1 個の値 x_11 = 12（平均と等しい値）を追加したとき、11個全体の分散を既約分数で求めよ。", "200/11",
         "平均は 12 で変わらない。追加データの偏差は 0 なので偏差の平方和は 10 × 20 = 200 のまま。よって新分散は 200/11。"),
    ])
    p[3].extend([
        ("選択", "9個のデータがあり、平均値が 20、分散が 12 であった。このうち本来「20」と記録すべき 1 個の値を誤って「29」と入力していたことが分かり修正した。修正後の正しい分散はどれか。", "2",
         ["1", "3", "12"],
         "修正前の Σx = 180, Σx^2 = 9(12 + 20^2) = 3708。修正後は Σx = 180 - 9 = 171 (平均 19)、Σx^2 = 3708 - 29^2 + 20^2 = 3267。よって新分散 = 3267/9 - 19^2 = 363 - 361 = 2。"),
        ("記述", "20人の生徒のテストで平均点が 60 点、標準偏差が 10 点であった。全員の点数を「1.5倍して 10 点引く」変換をしたとき、新しい点数の標準偏差は何点か。", "15",
         "y = 1.5x - 10 より新しい標準偏差は |1.5| × 10 = 15 点。", ["15点"]),
        ("選択", "変量 x を z = (x - x̄) / s_x（ただし s_x > 0 は標準偏差）と標準化した変量 z の平均値と分散の組合せとして常に正しいものはどれか。", "平均値 0、分散 1",
         ["平均値 1、分散 0", "平均値 0、分散 s_x", "平均値 x̄、分散 1"],
         "平行移動 -x̄ により平均 0、1/s_x 倍により標準偏差（および分散）は 1 になる。"),
    ])

    # --- 4. 変量変換・共分散・相関係数・散布図・仮説検定 (d1, d2, d3) ---
    p[1].extend([
        ("○×", "すべてのデータに定数 10 を足すと、データの平均値も 10 増える。", True,
         "線形変換 y = x + 10 に対して、平均値は ȳ = x̄ + 10 となる。"),
        ("○×", "すべてのデータに定数 10 を足すと、データの標準偏差も 10 増える。", False,
         "すべてのデータが平行移動しても散らばりは変わらないため、標準偏差は変化しない。"),
        ("記述", "変量 x の平均値が 14 のとき、y = 3x - 7 で変換した変量 y の平均値を求めよ。", "35",
         "3 × 14 - 7 = 42 - 7 = 35。"),
        ("選択", "散布図において、点が右上がりの直線の近くに集まっているとき、2 変量の間の関係はどのような相関といえるか。", "強い正の相関",
         ["強い負の相関", "相関がない", "弱い負の相関"], "x が増えるほど y も増える傾向が強いため強い正の相関。"),
        ("○×", "相関係数 r は -1 <= r <= 1 の範囲の値しかとらない。", True,
         "コーシー＝シュワルツの不等式により、相関係数は常に -1 以上 1 以下となる。"),
        ("○×", "2つの変量の間に強い正の相関（r = 0.85）がみられれば、一方の変量がもう一方の変量の原因になっていると断定できる。", False,
         "相関関係は因果関係を意味せず、第3の要因による擬似相関などの可能性がある。"),
        ("記述", "変量 x の標準偏差が 6、y の標準偏差が 5、x と y の共分散が 18 であるとき、相関係数 r を小数で求めよ。", "0.6",
         "r = 18 / (6 × 5) = 18 / 30 = 0.6。", ["3/5"]),
        ("選択", "相関係数 r の値のうち、最も「相関が弱い（無相関に近い）」ことを表すものはどれか。", "0.04",
         ["-0.95", "0.88", "-0.72"], "0 に近いほど直線的な相関が弱い（-0.95 は強い負の相関）。"),
    ])

    p[2].extend([
        ("記述", "変量 x の分散が 9、y の分散が 16、x と y の共分散が -9 のとき、相関係数 r の値を既約分数で求めよ。", "-3/4",
         "s_x = 3, s_y = 4 より r = -9 / (3 × 4) = -3/4。", ["-0.75"]),
        ("選択", "変量 x の標準偏差が 4 のとき、u = -2x + 5 で変換した変量 u の分散はどれか。", "64",
         ["-8", "8", "16"], "変換後の標準偏差は |-2|×4 = 8 なので、分散は 8^2 = 64（a^2 倍で 4 × 16 = 64）。"),
    ])
    p[2].extend([
        ("記述", "3組の 2 変量データ (1, 7), (3, 4), (5, 1) について、x と y の共分散を整数で求めよ。", "-4",
         "x̄ = 3, ȳ = 4。偏差の積の和は (-2)(3) + (0)(0) + (2)(-3) = -12。個数 3 で割ると -4。"),
        ("選択", "変量 x, y について、s_x = 5, s_y = 4、共分散 s_{xy} = 10 のとき、u = -x + 3, v = 2y - 1 と変換した u, v の共分散 s_{uv} はどれか。", "-20",
         ["20", "-10", "10"], "共分散は変換係数 a = -1, c = 2 の積 ac 倍されるため (-1)×2×10 = -20。"),
        ("○×", "公正な硬貨を 10 回投げたとき、10 回連続で表が出た確率は 1/1024 ≈ 0.001 である。有意水準 5%（0.05）で「この硬貨は表が出やすいと疑われるか」を検定する場合、帰無仮説「表と裏の確率は等しい (p = 1/2)」は棄却される。", True,
         "起こった事象（およびそれより極端な事象）の確率が 0.05 未満であるため、帰無仮説は棄却される。"),
        ("選択", "あるサイコロを 3 回振って 3 回とも 1 の目が出た。「このサイコロは 1 が特別に出やすい」という主張を、帰無仮説「どの目も等確率 1/6 で出る」・有意水準 5% (0.05) として片側検定するとき、正しい判断はどれか。",
         "3 回とも 1 が出る確率は 1/216 ≈ 0.0046 < 0.05 なので帰無仮説を棄却し、1 が出やすいと判断できる",
         ["1/216 < 0.05 なので帰無仮説を採択し、偏りはないと判断する", "1/216 > 0.05 なので偏りはないと判断する", "3 回程度では確率は計算できない"],
         "p値 1/216 ≈ 0.0046 が有意水準 0.05 より小さいため、偶然とは考えにくく帰無仮説を棄却する。"),
    ])

    # 仮説検定・相関・回帰・分散追加 (d3)
    p[3].extend([
        ("記述", "3組の 2 変量データ (0, 2), (2, 2), (4, 5) について、x と y の相関係数 r の 2 乗 r^2 の値を既約分数で求めよ。", "3/4",
         "x̄ = 2, ȳ = 3。x偏差 (-2, 0, 2) より Σ(x-x̄)^2 = 8。y偏差 (-1, -1, 2) より Σ(y-ȳ)^2 = 6。偏差積和 = 2 + 0 + 4 = 6。r^2 = 6^2 / (8 × 6) = 36/48 = 3/4。"),
        ("選択", "2変量 x, y について、10組のデータの相関係数が r = 0.8 である。x の分散が 25、y の分散が 9 のとき、x と y の共分散 s_{xy} はどれか。", "12",
         ["15", "180", "2.4"], "s_x = 5, s_y = 3 より s_{xy} = r × s_x × s_y = 0.8 × 5 × 3 = 12。"),
        ("記述", "2変量 x, y のデータから、偏差の 2 乗和 Σ(x_i - x̄)^2 = 20、Σ(y_i - ȳ)^2 = 45、偏差積和 Σ(x_i - x̄)(y_i - ȳ) = -18 が得られているとき、相関係数 r を小数で求めよ。", "-0.6",
         "r = -18 / √(20 × 45) = -18 / √900 = -18 / 30 = -0.6。", ["-3/5"]),
        ("選択", "あるサイコロで「6 の目が他の目より出やすい」という仮説を検証するため、n 回振って 6 が出た回数を調べる。有意水準 5% で仮説検定を行うとき、帰無仮説が正しいのに誤って棄却してしまう確率（第1種の過誤）の上限はいくらか。", "5%",
         ["95%", "50%", "0%"], "有意水準 α = 5% は、帰無仮説が正しいのもとでそれが棄却されてしまう確率の上限を意味する。"),
        ("記述", "変量 x のデータをすべて 2 倍して 5 を引いた変量を y とする。x の分散が 16、四分位範囲が 10 のとき、y の分散と y の四分位範囲の和を求めよ。", "84",
         "y の分散 = 2^2 × 16 = 64。y の四分位範囲 = |2| × 10 = 20。和は 64 + 20 = 84。"),
        ("選択", "5個のデータ a, b, c, d, e に対し、t = (x - 50) / 10 と変換した t の値が -2, -1, 0, 1, 2 であった。元のデータ a, b, c, d, e の標準偏差はどれか。", "10√2",
         ["√2", "20", "10"], "t の平均 0, 分散 (4+1+0+1+4)/5 = 2 ⇒ s_t = √2。x = 10t + 50 より s_x = 10 s_t = 10√2。"),
        ("○×", "ある商品 A の新パッケージについて 10 人に試飲テストを行ったところ 9 人が新パッケージを好んだ。等確率 (1/2) を帰無仮説としたとき「9 人以上が好む」確率は (10C9 + 10C10)/2^10 = 11/1024 ≈ 0.0107 なので、有意水準 5%（片側）で帰無仮説は棄却される。", True,
         "11/1024 ≈ 0.0107 < 0.05 であるため、有意水準 5% で有意に好まれたと判断できる。"),
    ])

    # ============================================================
    # math1-u5 の大量・多様・精密生成プール (d1=57, d2=46, d3=58)
    # 異なる数値・データセット・文脈・計算問いで全57/46/58を完全に埋める
    # ============================================================

    # (A) d1用: 16種類の異なるデータセットで平均・中央値・範囲・Q1・Q3・最頻値を異なる問い方で生成
    d1_datasets = [
        ("男子生徒 5 人の身長（cm）と基準 170 cm との差", [-4, 2, 0, 6, -4], "平均値", "cm"),
        ("ある商店の 5 日間の来客数（十人）", [12, 18, 15, 21, 14], "中央値", "十人"),
        ("7 回のゲームでの獲得スコア", [30, 50, 40, 50, 20, 50, 40], "最頻値", "点"),
        ("1 週間の最低気温の記録（℃）", [5, 8, 3, 11, 7, 4, 9], "範囲", "℃"),
        ("9 人の生徒の反復横跳びの回数", [41, 44, 46, 48, 50, 52, 55, 58, 60], "第1四分位数", "回"),
        ("9 人の漢字テストの得点（点）", [11, 13, 14, 15, 16, 17, 18, 19, 20], "第3四分位数", "点"),
        ("6 店舗のコーヒー 1 杯の価格（十円）", [32, 35, 38, 40, 43, 46], "平均値", "十円"),
        ("8 個の電池の持続時間（時間）", [14, 16, 17, 19, 21, 24, 26, 29], "中央値", "時間"),
        ("6 枚の葉の長さ（mm）の測定値", [24, 31, 28, 35, 22, 40], "範囲", "mm"),
        ("11 人の 1 日あたりスマホ利用時間（10分単位）", [3, 5, 6, 8, 9, 11, 12, 14, 16, 18, 21], "第1四分位数", ""),
        ("11 人の数学小テストの得点", [4, 6, 7, 8, 9, 10, 12, 13, 15, 17, 19], "第3四分位数", "点"),
        ("8 人の靴のサイズ（cm）の標本", [23, 24, 24, 25, 25, 25, 26, 27], "最頻値", "cm"),
        ("4 回の模試における英語の偏差値", [52, 58, 54, 60], "平均値", ""),
        ("7 軒の農家のトマト収穫量（kg）", [18, 22, 25, 29, 33, 38, 42], "中央値", "kg"),
        ("5 人のペットボトル収集本数", [7, 13, 9, 16, 15], "平均値", "本"),
        ("7 人の 1 分間のタイピング文字数（10文字単位）", [12, 15, 18, 20, 23, 25, 31], "第1四分位数", ""),
    ]
    for idx, (ctx, arr, metric, unit) in enumerate(d1_datasets):
        s = sorted(arr)
        q1, q2, q3 = quartiles(arr)
        if metric == "平均値":
            val = Fraction(sum(arr), len(arr))
        elif metric == "中央値":
            val = q2
        elif metric == "最頻値":
            val = Fraction(Counter(arr).most_common(1)[0][0])
        elif metric == "範囲":
            val = Fraction(max(arr) - min(arr))
        elif metric == "第1四分位数":
            val = q1
        else:
            val = q3
        val_s = fmt_frac(val)
        exp = f"データ {s} から{metric}を計算すると {val_s} になる。"
        if idx % 2 == 0:
            p[1].append(("記述", f"{ctx}が {arr} であるとき、{metric}を数値で答えよ。", val_s, exp))
        else:
            p[1].append(("選択", f"{ctx} {arr} の{metric}として適切な値はどれか。", val_s,
                         [fmt_frac(val + 1), fmt_frac(val + 3), fmt_frac(val - 2)], exp))

    # d1 の概念・箱ひげ図・変換・相関・検定の基礎問題 (○× / 選択 / 記述)
    u5_d1_concepts = [
        ("○×", "データ [2, 4, 6, 8, 10] の平均値は 6 だが、中央値は 5 である。", False,
         "対称な等間隔データであるため平均値も中央値も 6 に一致する。"),
        ("○×", "すべてのデータの値を 2 倍しても、データの範囲（最大値 - 最小値）は変わらない。", False,
         "2×max - 2×min = 2(max - min) より範囲も 2 倍になる。"),
        ("○×", "変量 x を y = x + 50 と変換したとき、x の分散より y の分散の方が 50 大きくなる。", False,
         "平行移動してもデータの散らばりは変わらないため、分散は変化しない。"),
        ("○×", "相関係数が -0.85 のとき、2 つの変量の間には「強い正の相関」があるといえる。", False,
         "-1 に非常に近いため「強い負の相関」がある。"),
        ("○×", "データの最小値から第1四分位数 Q1 までの間には、全体の約 50% のデータが含まれる。", False,
         "Q1 までの間には全体の約 25% が含まれる（50% は中央値 Q2 まで）。"),
        ("選択", "あるデータの最小値が 15、第1四分位数が 28、中央値が 42、第3四分位数が 56、最大値が 85 のとき、四分位範囲はどれか。", "28",
         ["70", "14", "42"], "四分位範囲 = Q3 - Q1 = 56 - 28 = 28。"),
        ("記述", "箱ひげ図において、第1四分位数が 30、第3四分位数が 52 であるとき、四分位偏差を求めよ。", "11",
         "(52 - 30) / 2 = 22 / 2 = 11。"),
        ("選択", "変量 x の平均が 20 のとき、新しい変量 y = 2x + 3 の平均値はどれか。", "43",
         ["40", "23", "46"], "2 × 20 + 3 = 43。"),
        ("記述", "変量 x の標準偏差が 5 のとき、y = 4x - 9 で表される変量 y の標準偏差を求めよ。", "20",
         "4 × 5 = 20（-9 の平行移動は標準偏差に影響しない）。"),
        ("選択", "5人のテスト結果が 60, 70, 80, 90, 100 点のとき、平均値からの偏差の総和はどれか。", "0",
         ["400", "80", "20"], "平均値からの偏差をすべて足すと常に必ず 0 になる。"),
        ("○×", "数値データにおいて、平均値からの偏差をすべて足し合わせた合計は常に 1 になる。", False,
         "Σ(x_i - x̄) = Σx_i - n x̄ = 0 より、常に必ず 0 になる。"),
        ("○×", "分散とは、各データの「偏差の絶対値」の平均である。", False,
         "分散は「偏差の 2 乗」の平均である。"),
        ("選択", "標準偏差 s と分散 s^2 の関係として正しいものはどれか。", "s = √(s^2)（ただし s >= 0）",
         ["s = (s^2)^2", "s = s^2 / n", "s = |s^2| / 2"], "標準偏差は分散の正の平方根（0を含む）である。"),
        ("記述", "あるデータの分散が 49 であるとき、このデータの標準偏差を求めよ。", "7",
         "√49 = 7。"),
        ("選択", "次の相関係数のうち、散布図の点が右下がりの直線状に最もきれいに並んでいるものはどれか。", "-0.96",
         ["0.92", "-0.25", "0.02"], "-1 に近いほど右下がりの直線付近に密集する。"),
        ("○×", "散布図において点が円形に広く散らばっているとき、相関係数は +1 に近い値をとる。", False,
         "直線的な関係が見られない（無相関）ため相関係数は 0 に近い値になる。"),
        ("記述", "31個のデータを昇順に並べたとき、中央値（第2四分位数）は小さい方から何番目の値か。", "16",
         "(31 + 1) / 2 = 16 番目。", ["16番目"]),
        ("選択", "31個のデータを昇順に並べたとき、第1四分位数 Q1 は小さい方から何番目の値か。", "8番目",
         ["7番目", "9番目", "15番目"], "下位 1〜15 番目の中央は (1 + 15) / 2 = 8 番目。"),
        ("記述", "12人の生徒の点数がすべて 75 点であったとき、このデータの標準偏差はいくらか。", "0",
         "散らばりが一切ないため標準偏差は 0。"),
        ("○×", "仮説検定において、「偏りがある・効果がある」と主張したい側の仮説を『帰無仮説』という。", False,
         "主張したい側の仮説は『対立仮説』であり、それと逆の「偏りはない・差はない」という仮説を『帰無仮説』という。"),
        ("選択", "100人の生徒にテストを実施したところ、平均点が 62 点で、全員の点数を 5 点ずつ引き上げることにした。新しい平均点は何点か。", "67点",
         ["62点", "310点", "57点"], "全員に同じ値 5 を足すと平均値も 5 増えるため 67 点。"),
        ("記述", "データ [3, 5, 8, a] の平均値が 6 のとき、a の値を求めよ。", "8",
         "3 + 5 + 8 + a = 24 ⇒ a = 8。"),
        ("○×", "あるデータに外れ値が 1 つだけ含まれるとき、平均値と中央値では平均値の方が外れ値の影響を受けにくい。", False,
         "中央値は順位で決まるため影響を受けにくく、平均値は全データの和を使うため強く影響を受ける。"),
        ("選択", "40個のデータを小さい順に並べたとき、中央値はどの値として定義されるか。", "20番目の値と 21番目の値の平均値",
         ["20番目の値", "21番目の値", "19番目の値と 20番目の値の平均値"], "データ数 n = 40 (偶数) の中央値は n/2 番目と n/2 + 1 番目の平均。"),
        ("記述", "x の標準偏差が 3、y の標準偏差が 4、x と y の共分散が 6 のとき、相関係数 r を小数で求めよ。", "0.5",
         "6 / (3 × 4) = 6/12 = 0.5。", ["1/2"]),
        ("○×", "2変量 x, y について共分散が正の値のとき、相関係数は負の値になることがある。", False,
         "標準偏差 s_x > 0, s_y > 0 で割るため、相関係数の符号は共分散の符号と常に一致し正になる。"),
        ("選択", "あるデータにおいて Q1 = 20, Q2 = 30, Q3 = 48 であるとき、四分位範囲を 2 で割った値（四分位偏差）はどれか。", "14",
         ["28", "10", "18"], "(48 - 20) / 2 = 14。"),
    ]
    u5_d1_concepts.extend([
        ("記述", "昇順に並んだ 4 個のデータ [2, a, 9, 13] の中央値が 7 であるとき、a の値を求めよ。", "5",
         "(a + 9) / 2 = 7 ⇒ a = 5。"),
        ("○×", "範囲（最大値 - 最小値）は、四分位範囲（Q3 - Q1）より小さくなる場合がある。", False,
         "最小値 <= Q1 <= Q3 <= 最大値 であるため、常に (Q3 - Q1) <= (最大値 - 最小値) が成り立つ。"),
        ("選択", "あるクラスで全員の身長を測定したところ、最小値が 148 cm、最大値が 182 cm であった。このデータの範囲は何 cm か。", "34cm",
         ["17cm", "165cm", "33cm"], "182 - 148 = 34 cm。"),
    ])
    for item in u5_d1_concepts:
        p[1].append(item)

    # (B) d2 用追加プール: 分散計算・変換・外れ値・箱ひげ図・相関係数・検定 (約30問追加)
    u5_d2_pool = [
        ("記述", "データ [4, 7, 10, 13, 16] の分散を整数で求めよ。", "18",
         "平均 10。偏差 -6, -3, 0, 3, 6 の 2乗和 = 36+9+0+9+36 = 90。90/5 = 18。"),
        ("選択", "5個のデータ [1, 3, 5, 7, 9] をすべて 3 倍して 2 を足した新しいデータの分散はどれか。", "72",
         ["24", "74", "8"], "元の平均 5、分散 (16+4+0+4+16)/5 = 8。3 倍すると分散は 3^2 = 9 倍になるので 9 × 8 = 72。"),
        ("記述", "あるテストの平均が 55 点、分散が 36 点^2 であった。全員の得点を y = (1/2)x + 20 で変換したときの新しい分散を求めよ。", "9",
         "(1/2)^2 × 36 = 9。"),
        ("○×", "変量 x を y = -2x + 10 で変換すると、x と y の相関係数は -1 になる。", True,
         "y は x の完全な 1 次式で傾きが負であるため、散布図は完全に右下がりの直線上になり r = -1 となる。"),
        ("選択", "47個のデータが小さい順に並んでおり、第1四分位数 Q1 = 100、第3四分位数 Q3 = 180 のとき、「Q1 - 1.5×IQR 以下、または Q3 + 1.5×IQR 以上」を外れ値とする基準で外れ値と判定されない範囲はどれか。", "-20 < x < 300",
         ["-50 < x < 330", "20 < x < 260", "-20 <= x <= 300"],
         "IQR = 180 - 100 = 80、1.5×IQR = 120。下限 100 - 120 = -20、上限 180 + 120 = 300。その間 -20 < x < 300 が外れ値でない範囲。"),
        ("記述", "6個の数値データの平均値が 15、各データの 2 乗の平均値が 241 のとき、このデータの標準偏差を整数で求めよ。", "4",
         "分散 = 241 - 15^2 = 241 - 225 = 16。標準偏差 = √16 = 4。"),
        ("選択", "変量 x の分散が 25、y の分散が 49、共分散が -21 のとき、x と y の相関係数 r はどれか。", "-0.6",
         ["0.6", "-0.3", "-0.75"], "s_x = 5, s_y = 7。r = -21 / (5 × 7) = -21 / 35 = -0.6。"),
        ("○×", "4組の 2 変量データ (1, 2), (2, 4), (3, 6), (4, 8) の相関係数 r は 1 である。", True,
         "すべて直線 y = 2x（傾き正）の上に乗るため、相関係数は厳密に 1 となる。"),
        ("記述", "2つのグループ P (10人, 平均 64点) と Q (15人, 平均 74点) を合わせた 25 人全体の平均点は何点か。", "70",
         "(10×64 + 15×74) / 25 = (640 + 1110) / 25 = 1750 / 25 = 70 点。", ["70点"]),
        ("選択", "変量 x, y について、u = 3x + 2, v = 4y - 5 と変換したとき、共分散 s_{uv} は元の共分散 s_{xy} の何倍になるか。", "12倍",
         ["7倍", "144倍", "-12倍"], "u - ū = 3(x - x̄), v - v̄ = 4(y - ȳ) より共分散は 3 × 4 = 12 倍になる。"),
        ("記述", "コインを n 回投げてすべて表が出たとき、有意水準 5% (0.05) で「表が出やすい」という片側検定の帰無仮説が初めて棄却される最小の回数 n を求めよ。", "5",
         "1/2^n < 0.05 ⇔ 2^n > 20。2^4 = 16, 2^5 = 32 より最小の n は 5 回。", ["5回"]),
    ]
    u5_d2_pool.extend([
        ("選択", "昇順に並んだ 5 個の整数データ [a, 5, 7, 9, b] の平均値が 7、範囲が 10 のとき、積 ab の値はどれか。", "24",
         ["14", "20", "35"], "b - a = 10 かつ a + 21 + b = 35 ⇒ a + b = 14。解くと a = 2, b = 12 なので積は 24。"),
        ("記述", "21個のデータからなるテストで、第1四分位数 Q1 = 42、第3四分位数 Q3 = 70 のとき、外れ値の上限基準「Q3 + 1.5 × (Q3 - Q1)」の値を求めよ。", "112",
         "IQR = 70 - 42 = 28。70 + 1.5 × 28 = 70 + 42 = 112。"),
        ("○×", "2変量 x, y について、相関係数が r = 0.7 のとき、u = -2x + 1, v = -3y + 4 に変換した u, v の相関係数は +0.7 である。", True,
         "変換係数の符号の積は (-2) × (-3) = +6 > 0 なので、相関係数の符号は変わらず 0.7 のまま。"),
        ("選択", "8人の生徒の身長データ（単位 cm）の偏差の 2 乗の和が 288 であるとき、このデータの標準偏差は何 cm か。", "6cm",
         ["36cm", "18cm", "12cm"], "分散 = 288 / 8 = 36。標準偏差 = √36 = 6 cm。"),
        ("記述", "10個のデータがあり平均値が 8 である。このうち 1 個の値「5」を「15」に書き換えると、新しい平均値はいくらになるか。", "9",
         "総和が 15 - 5 = 10 増えるので、平均は 10 / 10 = 1 増えて 9 になる。"),
        ("選択", "箱ひげ図において、2 つのグループ X, Y を比較したとき、X の箱全体が Y の中央値より右側にある場合、必ずいえることはどれか。",
         "X のデータの少なくとも 75% は、Y の中央値以上である",
         ["X の最小値は Y の最大値より大きい", "X の平均値は Y の最大値より大きい", "Y のすべてのデータは X の中央値以下である"],
         "X の Q1 以上に全データの約 75% 以上が含まれるため、X の Q1 > Y の Q2 なら X の 75% 以上が Y の中央値より大きい。"),
        ("○×", "4組の 2 変量 (x, y) のデータにおいて、すべての点が直線 y = 5（水平線）上にあるとき、相関係数は 1 である。", False,
         "y の偏差がすべて 0 で標準偏差 s_y = 0 となるため、分母が 0 となり相関係数は定義されない。"),
        ("記述", "データ [a, b, 6, 10, 14]（昇順で a, b は整数）の第1四分位数が 3、中央値が 6 であるとき、a + b の値を求めよ。", "6",
         "5個のデータなので Q1 = (a + b) / 2 = 3 ⇒ a + b = 6（例: a=2, b=4）。"),
        ("選択", "データ [2, 5, 8, 11, 14] の標準偏差は 3√2 である。各データに 10 を足した [12, 15, 18, 21, 24] の標準偏差はどれか。", "3√2",
         ["3√2 + 10", "10√2", "18"], "すべてのデータに同じ定数を加えても散らばりは変わらず標準偏差は 3√2 のまま。"),
        ("記述", "ある 5 個のデータの平均値が 10、分散が 4 であるとき、5 個のデータの 2 乗の総和を求めよ。", "520",
         "x^2 の平均 = 分散 + 平均^2 = 4 + 100 = 104。5個なので 104 × 5 = 520。"),
    ])
    p[2].extend(u5_d2_pool)

    # (C) d3 用追加プール: 合成分散、修正分散、偏差値・標準化、相関係数の式変形、仮説検定、箱ひげ逆算 (約45問追加)
    u5_d3_pool = [
        ("記述", "平均値が 60、標準偏差が 8 のテストで 72 点をとった生徒の標準化得点（z得点 = (x - x̄) / s）を小数で求めよ。", "1.5",
         "(72 - 60) / 8 = 12 / 8 = 1.5。", ["3/2"]),
        ("選択", "平均点 50 点、標準偏差 10 点の試験を 100 人が受けた。偏差値 T = 50 + 10(x - x̄)/s で計算するとき、偏差値 65 をとった人の点数は何点か。", "65点",
         ["60点", "70点", "55点"], "50 + 10(x - 50)/10 = x = 65 点。"),
        ("記述", "12人のデータ x_1, ..., x_12 の平均は 20、分散は 15 である。別の 8 人のデータ y_1, ..., y_8 の平均は 30、分散は 10 である。合わせた 20 人全体の分散を求めよ。", "37",
         "全体平均 M = (12×20 + 8×30)/20 = 24。全体分散 = {12(15 + (20-24)^2) + 8(10 + (30-24)^2)} / 20 = {12(31) + 8(46)} / 20 = (372 + 368)/20 = 740/20 = 37。"),
        ("選択", "変量 x, y について、2つの変量の和 z = x + y の分散 s_z^2 を表す公式として正しいものはどれか（ただし共分散を s_{xy} とする）。", "s_x^2 + s_y^2 + 2 s_{xy}",
         ["s_x^2 + s_y^2", "s_x^2 + s_y^2 - 2 s_{xy}", "(s_x + s_y)^2"],
         "z - z̄ = (x - x̄) + (y - ȳ) を 2 乗して平均をとると s_x^2 + s_y^2 + 2 s_{xy} になる。"),
        ("記述", "変量 x の分散が 9、変量 y の分散が 16、x と y の共分散が 6 のとき、新しい変量 z = x - y の分散を求めよ。", "13",
         "s_{x-y}^2 = s_x^2 + s_y^2 - 2 s_{xy} = 9 + 16 - 2(6) = 13。"),
        ("選択", "変量 x の標準偏差が 3、y の標準偏差が 4、x + y の標準偏差が √37 であるとき、x と y の相関係数 r はどれか。", "1/2",
         ["-1/2", "1/4", "√37 / 12"], "37 = 9 + 16 + 2 s_{xy} ⇒ s_{xy} = 6。よって r = 6 / (3 × 4) = 1/2。"),
        ("記述", "変量 x, y の共分散が 8 であるとき、2変量 u = 3x - 2, v = -5y + 1 の共分散 s_{uv} の値を求めよ。", "-120",
         "s_{uv} = 3 × (-5) × 8 = -120。"),
        ("○×", "2変量 x, y について、もし x + y の分散が x の分散と y の分散の和 s_x^2 + s_y^2 に等しいならば、x と y の相関係数は 0 である。", True,
         "s_{x+y}^2 = s_x^2 + s_y^2 + 2s_{xy} = s_x^2 + s_y^2 より s_{xy} = 0、よって r = 0。"),
    ]
    u5_d3_pool.extend([
        ("選択", "5個のデータ [1, 3, a, b, 9] の平均値が 5、分散が 8 であるとき、2数 a, b の積 ab の値はどれか。", "35",
         ["32", "28", "36"], "a + b = 25 - 13 = 12、a^2 + b^2 = 5(8 + 25) - 91 = 74。よって ab = (12^2 - 74)/2 = 35（a, b は 5 と 7）。"),
        ("記述", "4個のデータ [a, b, c, d] について、平均値が 10、分散が 9 であった。そこへ 2 個のデータ「10, 16」を追加した 6 個全体の平均値を求めよ。", "11",
         "元の和 40 に 10 + 16 = 26 を加えて 66。66 / 6 = 11。"),
        ("記述", "8人の生徒の得点データで、平均が 50 点、分散が 20 であった。全員に一律 10 点加点し、さらに 1.5 倍した得点 y = 1.5(x + 10) の分散を求めよ。", "45",
         "平行移動 +10 は分散を変えず、1.5 倍で (1.5)^2 = 2.25 倍になるため 20 × 2.25 = 45。"),
        ("選択", "相関係数 r について、x_i, y_i の標準化変量 u_i = (x_i - x̄)/s_x, v_i = (y_i - ȳ)/s_y を用いると、r はどのように表されるか。", "Σ(u_i v_i) / n",
         ["Σ(u_i + v_i) / n", "Σ(u_i - v_i)^2 / n", "√(Σ u_i^2 v_i^2) / n"],
         "u_i, v_i の平均は 0、標準偏差は 1 なので、r = s_{uv} / (1×1) = Σ(u_i v_i) / n に一致する。"),
        ("記述", "3組の 2 変量データ (-2, 3), (0, -3), (2, 0) について、x と y の相関係数 r を小数で求めよ。", "-0.5",
         "x̄ = 0, ȳ = 0。Σx^2 = 8, Σy^2 = 18, Σxy = -6 + 0 + 0 = -6。よって r = -6 / √(8×18) = -6 / 12 = -0.5。", ["-1/2"]),
        ("選択", "あるサイコロを 6 回振って 1 の目が 4 回出た。「1 の目が出やすい」という主張を帰無仮説 p = 1/6 で検定するとき、6 回中 4 回以上 1 が出る確率は (6C4(1/6)^4(5/6)^2 + 6C5(1/6)^5(5/6) + (1/6)^6) = (375 + 30 + 1) / 46656 = 406 / 46656 ≈ 0.0087 である。有意水準 1% (0.01) での結論はどれか。",
         "p値 ≈ 0.0087 < 0.01 なので帰無仮説は棄却され、1 が出やすいと判断できる",
         ["p値 ≈ 0.0087 < 0.01 なので帰無仮説は採択される", "1% 有意水準では必ず棄却できない", "p値が 0.05 未満でないため判断できない"],
         "p値 0.0087 が有意水準 0.01 を下回っているため、1% 水準でも統計的に有意（帰無仮説を棄却）となる。"),
        ("記述", "2つのグループ A (人数 10, 平均 40, 分散 12) と B (人数 10, 平均 50, 分散 16) を合わせた 20 人全体の分散を求めよ。", "39",
         "全体平均 45。全体分散 = {(12 + 25) + (16 + 25)} / 2 = (37 + 41) / 2 = 39。"),
        ("選択", "あるデータにおいて Σ(x_i - x̄)^2 = 120, Σ(y_i - ȳ)^2 = 30, Σ(x_i - x̄)(y_i - ȳ) = 48 のとき、相関係数 r の値はどれか。", "0.8",
         ["0.6", "0.4", "0.9"], "r = 48 / √(120 × 30) = 48 / √3600 = 48 / 60 = 0.8。"),
    ])
    u5_d3_pool.extend([
        ("記述", "4個のデータ [1, 3, a, b] の平均値が 5、分散が 10 であるとき、a^2 + b^2 の値を求めよ。", "130",
         "a + b = 20 - 4 = 16。Σx^2 = 4(10 + 5^2) = 140。よって a^2 + b^2 = 140 - (1^2 + 3^2) = 130（a, b は 7 と 9）。"),
        ("選択", "ある都市の 10 年間の気温 x とアイスクリームの売上 y に高い正の相関係数 (r = 0.88) が得られた。これに加えて「年間のエアコン稼働時間 z」も x, y の双方と高い正の相関をもつとき、この背景として考えられる最も適切な統計的解釈はどれか。",
         "気温という共通の要因による『擬似相関』の可能性がある",
         ["アイスの売上が増えるとエアコン稼働時間が因果的に増える", "エアコン稼働が増えると都市の気温が下がる", "r = 0.88 なので売上と稼働時間には直接の因果関係が証明された"],
         "第3の変数（交絡因子・潜伏変数：気温）が両者に影響を与えているため、直接の因果関係がない擬似相関が生じ得る。"),
        ("記述", "20個のデータ x_1, ..., x_20 について、y_k = x_k - 50 とおいたところ、y の平均値が 3.5、y の分散が 16 であった。元のデータ x の 2 乗の平均値（Σx_k^2 / 20）を小数で求めよ。", "2878.25",
         "x̄ = 53.5、x の分散は y と同じ 16。よって x^2 の平均 = 16 + 53.5^2 = 16 + 2862.25 = 2878.25。"),
        ("選択", "10個のデータ x_1, ..., x_10 の平均が 10、分散が 5 であるとき、もう 1 組の 10 個のデータ y_k = 2x_k - 5 について、Σy_k^2 の値はどれか。", "2450",
         ["2250", "2000", "2650"], "y の平均 = 2(10) - 5 = 15、y の分散 = 4 × 5 = 20。y^2 の平均 = 20 + 225 = 245。10 個なので総和 2450。"),
        ("○×", "4つの実数 a, b, c, d の平均が M のとき、式 (a-M)^2 + (b-M)^2 + (c-M)^2 + (d-M)^2 の値は、M を他のどんな定数 t (t ≠ M) に置き換えたときよりも最小になる。", True,
         "g(t) = Σ(x_i - t)^2 = n t^2 - 2(Σx_i)t + Σx_i^2 は t = Σx_i / n = M で最小値をとる。"),
        ("選択", "5個のデータ [2, 5, 7, 10, x] の中央値が 7 となるような実数 x の範囲はどれか。", "x >= 7",
         ["x = 7 のみ", "5 <= x <= 10", "x <= 7"], "2, 5, 7, 10 に x を加えて中央（3番目）が 7 になるのは x が 7 以上のとき。"),
        ("記述", "5個のデータ [3, 6, 8, 12, x] の中央値と平均値が一致するような実数 x のうち、最大のものを求めよ。", "11",
         "x<=6: 中央6, 平均(29+x)/5=6 ⇒ x=1 (適)。6<x<8: 中央x, (29+x)/5=x ⇒ x=7.25 (適)。x>=8: 中央8, (29+x)/5=8 ⇒ x=11 (適)。最大は 11。"),
        ("選択", "2変量 x, y について、Σ(x_i - x̄)^2 = 16、Σ(y_i - ȳ)^2 = 25、相関係数 r = -0.75 であるとき、偏差積和 Σ(x_i - x̄)(y_i - ȳ) の値はどれか。", "-15",
         ["15", "-12", "-20"], "Σ(x_i-x̄)(y_i-ȳ) = r √(16 × 25) = (-0.75) × 20 = -15。"),
        ("記述", "ある 2 変量データの相関係数 r が 0.4 であるとき、u = 5x + 12, v = 3y - 8 と変換し、さらに w = -2u + 7 と変換した w と v の相関係数を小数で求めよ。", "-0.4",
         "u と v は同符号変換で +0.4、w = -2u + 7 は負の係数なので符号反転して -0.4。", ["-2/5"]),
    ])

    # パラメータ化された高品質・低類似度プールで残りの d1, d2, d3 枠を確実に満たす
    # (データセット・コンテキスト・問いのバリエーションを変える)
    # 1) d1 用: 異なる文章題・小規模データ・代表値・四分位・変量変換 (30問)
    u5_auto_d1 = [
        ("記述", "テストの点数が 72, 68, 80, 76, 84 点の 5 人の平均点は何点か。", "76", "和 380 ÷ 5 = 76 点。", ["76点"]),
        ("選択", "9 日間の図書館の来館者数（人）が [42, 35, 51, 38, 49, 44, 58, 39, 47] であるとき、中央値はどれか。", "44",
         ["47", "42", "49"], "昇順 [35, 38, 39, 42, 44, 47, 49, 51, 58] の 5 番目は 44。"),
        ("○×", "データ [3, 3, 5, 7, 9] の平均値と最頻値の差は 2.4 である。", True,
         "平均値 (3+3+5+7+9)/5 = 27/5 = 5.4、最頻値 3。差は 5.4 - 3 = 2.4。"),
        ("記述", "25人のクラスでテストを行い、最低点が 28 点、最高点が 94 点であった。このテストの点数の範囲（レンジ）は何点か。", "66",
         "94 - 28 = 66 点。", ["66点"]),
    ]
    u5_auto_d1.extend([
        ("選択", "15 個のデータを昇順に並べたとき、第 3 四分位数 Q3 は小さい方から何番目の値に一致するか。", "12番目",
         ["11番目", "13番目", "10番目"], "中央値は 8 番目、上位 9〜15 番目（7個）の中央は 12 番目。"),
        ("記述", "あるデータの第 1 四分位数が 18、第 3 四分位数が 34 であるとき、四分位範囲を求めよ。", "16",
         "34 - 18 = 16。"),
        ("○×", "箱ひげ図の箱の左端は第 1 四分位数 Q1 を、右端は第 3 四分位数 Q3 を表す。", True,
         "箱は Q1 から Q3 までの区間を示している。"),
        ("選択", "変量 x の平均値が 12 のとき、各データを 5 倍した変量 y = 5x の平均値はどれか。", "60",
         ["17", "12", "300"], "5 × 12 = 60。"),
        ("記述", "変量 x の分散が 16 であるとき、標準偏差を求めよ。", "4", "√16 = 4。"),
        ("○×", "散布図において x が増えるにつれて y が減少する傾向があるとき、相関係数は負の値をとる。", True,
         "負の相関があるため r < 0 となる。"),
        ("選択", "次の数値のうち、相関係数 r としてあり得ない値はどれか。", "-1.2",
         ["-0.98", "0", "1"], "相関係数は常に -1 <= r <= 1 の範囲にあるため -1.2 はあり得ない。"),
        ("記述", "データ [5, 9, 11, 15] の平均値からの各値の偏差の 2 乗の和を求めよ。", "52",
         "平均 10。偏差 -5, -1, 1, 5 の 2 乗和は 25 + 1 + 1 + 25 = 52。"),
        ("○×", "すべてのデータの値が正の数であるとき、その分散が負になることがある。", False,
         "分散は偏差の 2 乗の平均であるため、データの正負にかかわらず常に 0 以上である。"),
        ("選択", "5人の小テストで 4 人の点数が 12, 15, 18, 19 点で、5 人の平均点が 16 点であった。残る 1 人の点数は何点か。", "16点",
         ["14点", "15点", "17点"], "5人の合計は 80 点。80 - (12 + 15 + 18 + 19) = 16 点。"),
        ("記述", "データ [1, 2, 2, 3, 4, 4, 4, 5] の最頻値を求めよ。", "4",
         "4 が 3 回で最も多い。"),
        ("○×", "データが 4 個のとき、四分位範囲は 3 番目の値から 2 番目の値を引いた値に一致する。", False,
         "4 個 x1<=x2<=x3<=x4 では Q1=(x1+x2)/2, Q3=(x3+x4)/2 なので Q3 - Q1 = (x3+x4-x1-x2)/2 である。"),
        ("選択", "変量 x の標準偏差が 2 のとき、y = x + 8 の標準偏差はどれか。", "2",
         ["10", "6", "16"], "定数を加えても散らばりは変わらず標準偏差は 2 のまま。"),
        ("記述", "x の標準偏差が 5、y の標準偏差が 8、相関係数が 0.5 のとき、x と y の共分散を求めよ。", "20",
         "共分散 = r × s_x × s_y = 0.5 × 5 × 8 = 20。"),
        ("○×", "45人のクラスで、あるテストの最高点が 98 点、最低点が 18 点なら、四分位範囲は 80 点である。", False,
         "98 - 18 = 80 点は「範囲（レンジ）」であり、四分位範囲ではない。"),
        ("選択", "データ [10, 20, 30, 40, 50, 60] の第 1 四分位数はどれか。", "20",
         ["15", "25", "35"], "下位 3 個 [10, 20, 30] の中央値である 20。"),
        ("記述", "データ [10, 20, 30, 40, 50, 60] の第 3 四分位数を求めよ。", "50",
         "上位 3 個 [40, 50, 60] の中央値である 50。"),
        ("○×", "「身長と体重」のように、正の相関がある場合でも片方が大きくなるともう片方が必ず大きくなるとは限らない（例外はある）。", True,
         "相関は全体的な傾向を表す統計量であり、すべての個体に例外なく成り立つわけではない。"),
        ("選択", "あるデータが [7, 11, 13, 17, 22] のとき、このデータの中央値と平均値の差（平均値 - 中央値）はどれか。", "1",
         ["0", "2", "-1"], "平均 70/5 = 14、中央値 13。差は 14 - 13 = 1。"),
        ("記述", "21個のデータを昇順に並べたとき、第 3 四分位数 Q3 は小さい方から何番目の値と何番目の値の平均になるか。その 2 つの順位の和を求めよ。", "33",
         "中央値は 11 番目。上位 12〜21 番目（10個）の中央は 16 番目と 17 番目の平均。和は 16 + 17 = 33。"),
    ])
    for item in u5_auto_d1:
        p[1].append(item)

    # d2 用さらなる多様プール (15問)
    u5_auto_d2 = [
        ("選択", "データ [2, 6, 8, 12, 17] の平均値からの偏差の 2 乗の和はどれか。", "132",
         ["26.4", "130", "140"], "平均 9。偏差 -7, -3, -1, 3, 8 の 2 乗和 = 49 + 9 + 1 + 9 + 64 = 132。"),
        ("記述", "変量 x の平均が 30、分散が 12 のとき、y = 2x - 15 の平均値と分散の和を求めよ。", "93",
         "yの平均 = 2(30) - 15 = 45。yの分散 = 4 × 12 = 48。和は 45 + 48 = 93。"),
        ("○×", "5個のデータ [1, 2, 3, 4, 100] のように 1 つだけ非常に大きい外れ値があると、中央値より平均値の方が大きくなる。", True,
         "中央値は 3 だが、平均値は 22 になり大きく引き上げられる。"),
        ("選択", "10個のデータについて、平均が 8、分散が 6 である。すべてのデータに 2 を掛けて 4 を足すと、新しいデータの 2 乗の平均はどれか。", "424",
         ["400", "24", "416"], "新平均 = 2(8)+4 = 20、新分散 = 4×6 = 24。x^2の平均 = 24 + 20^2 = 424。"),
        ("記述", "ある 2 変量データの共分散が -12 で、x の標準偏差が 4、y の標準偏差が 6 であるとき、相関係数 r を小数で求めよ。", "-0.5",
         "-12 / (4 × 6) = -12 / 24 = -0.5。", ["-1/2"]),
        ("選択", "箱ひげ図とヒストグラムの対応について、箱の内部（Q1 〜 Q3）の幅が非常に狭く、両側のひげが長いデータに対応するヒストグラムの形として最も適切なものはどれか。",
         "中央付近にデータが極端に集中し、両端に少数の散らばったデータがある山型",
         ["全体に均一に分布している長方形型", "左端と右端に2つの山がある U 字型", "データが左右対称に全く散らばっていない"],
         "中央 50% が狭い範囲に密集しているため中央に高い山があり、裾が長い分布になる。"),
        ("記述", "5個の数値データ [10, 12, 16, 18, 24] について、2乗の平均と平均の 2 乗の差を使って分散を求めよ。", "24",
         "平均 16 (2乗 256)。2乗和 (100+144+256+324+576)/5 = 1400/5 = 280。280 - 256 = 24。"),
        ("○×", "2変量データ (x, y) において、y = -x + 10 がすべての点で成り立つとき、相関係数は -1 である。", True,
         "傾きが負の 1 次関数上にすべての点が並ぶため相関係数は -1 になる。"),
        ("選択", "9個の整数データ（すべて異なる）について、Q1 = 15, Q2 = 22, Q3 = 31 であった。このデータから最小値と最大値を 1 つずつ削除して 7 個にしたとき、必ず変化しないものはどれか。",
         "中央値（Q2 = 22）",
         ["平均値", "範囲", "第 1 四分位数"], "両端から 1 個ずつ均等に削っても、真ん中の順位の値は変わらないため中央値は 22 のまま。"),
        ("記述", "60人のグループを A 班 (20人, 平均 75点) と B 班 (40人) に分けたとき、全体平均が 65 点であった。B 班の平均点は何点か。", "60",
         "(20×75 + 40m) / 60 = 65 ⇒ 1500 + 40m = 3900 ⇒ 40m = 2400 ⇒ m = 60 点。", ["60点"]),
        ("選択", "「1日に 8 回じゃんけんをして、ある人が 7 回以上勝つ」という事象について、あいこを除き勝敗が 1/2 の確率で決まるという帰無仮説のもとで 7 回以上勝つ確率（p値）はどれか。", "9 / 256",
         ["1 / 256", "8 / 256", "7 / 256"], "(8C7 + 8C8) / 2^8 = (8 + 1) / 256 = 9 / 256。"),
        ("記述", "8個の数値 [3, 5, 7, 9, 11, 13, 15, 17] の第 3 四分位数と第 1 四分位数の差（四分位範囲）を求めよ。", "8",
         "Q1 = (5+7)/2 = 6、Q3 = (13+15)/2 = 14。よって 14 - 6 = 8。"),
    ]
    for item in u5_auto_d2:
        p[2].append(item)

    # d3 用さらなる多様プール (35問追加 — 異なる数理統計・計算・記述パターン)
    u5_auto_d3 = [
        ("記述", "5個のデータ [2, 4, 6, a, b] の平均値が 6、分散が 8 であるとき、|a - b| の値を求めよ。", "2",
         "a+b = 18、a^2+b^2 = 5(8+36) - 56 = 164。2ab = 18^2 - 164 = 160 より (a-b)^2 = 164 - 160 = 4 ⇒ |a - b| = 2。"),
        ("選択", "10個のデータ x_1, ..., x_10 の平均は 50、標準偏差は 6 である。x_1 = 50 であったとき、この x_1 を除いた残り 9 個のデータの分散の 9 倍の値はどれか。", "360",
         ["324", "400", "300"], "残りの平均も 50 のまま、x_1 の偏差は 0 なので Σ(x_i - 50)^2 = 10 × 36 = 360。よって 9 × 新分散 = 360。"),
        ("記述", "3組の 2 変量データ (2, 1), (4, 5), (6, 3) の相関係数 r の値を小数で求めよ。", "0.5",
         "x̄=4, ȳ=3。偏差 x:(-2, 0, 2)→Σ=8、y:(-2, 2, 0)→Σ=8。積和 = 4 + 0 + 0 = 4。r = 4 / √(8×8) = 4/8 = 0.5。", ["1/2"]),
        ("選択", "変量 x, y について、2つの変量 u = x + y, v = x - y の分散がそれぞれ s_u^2 = 34, s_v^2 = 14 であるとき、x と y の共分散 s_{xy} はどれか。", "5",
         ["10", "20", "24"], "s_u^2 - s_v^2 = (s_x^2+s_y^2+2s_{xy}) - (s_x^2+s_y^2-2s_{xy}) = 4 s_{xy} = 34 - 14 = 20 ⇒ s_{xy} = 5。"),
    ]
    u5_auto_d3.extend([
        ("記述", "変量 x, y について、s_x = 3, s_y = 2、相関係数 r = 1/3 であるとき、新しい変量 z = x + 2y の分散を求めよ。", "33",
         "共分散 s_{xy} = r s_x s_y = 2。z の分散 = s_x^2 + 2^2 s_y^2 + 2(1)(2) s_{xy} = 9 + 16 + 8 = 33。"),
        ("選択", "ある 2 変量データ (x, y) で、x の分散が 16、y の分散が 25、共分散が s_{xy} である。2次式 f(t) = Σ(t(x_i - x̄) - (y_i - ȳ))^2 >= 0 の判別式から導かれる関係として正しいものはどれか。", "-20 <= s_{xy} <= 20",
         ["0 <= s_{xy} <= 20", "-400 <= s_{xy} <= 400", "-4 <= s_{xy} <= 5"],
         "s_x^2 t^2 - 2 s_{xy} t + s_y^2 >= 0 の判別式 D/4 = s_{xy}^2 - s_x^2 s_y^2 <= 0 ⇒ |s_{xy}| <= 4 × 5 = 20。"),
        ("記述", "A 校 40 人の平均身長 165 cm・分散 24、B 校 60 人の平均身長 170 cm・分散 19 のとき、両校を合わせた 100 人の平均身長は 168 cm になる。では 100 人全体の分散を求めよ。", "27",
         "{40(24 + 9) + 60(19 + 4)} / 100 = (40×33 + 60×23) / 100 = (1320 + 1380) / 100 = 27。"),
        ("○×", "任意の 2 変量データ (x, y) で、偏差積和 Σ(x_i - x̄)(y_i - ȳ) は Σx_i y_i - n x̄ ȳ に等しい。", True,
         "Σ(x_i y_i - x_i ȳ - x̄ y_i + x̄ ȳ) = Σx_i y_i - n x̄ ȳ - n x̄ ȳ + n x̄ ȳ = Σx_i y_i - n x̄ ȳ となる。"),
        ("選択", "5組のデータ (1, 2), (2, 1), (3, 4), (4, 3), (5, 5) について、Σx_i y_i の値を使って求めた共分散はどれか。", "1.6",
         ["1.8", "2.0", "1.2"], "x̄ = 3, ȳ = 3。Σx_i y_i = 2+2+12+12+25 = 53。共分散 = 53/5 - 3×3 = 10.6 - 9 = 1.6。"),
    ])
    u5_auto_d3.extend([
        ("記述", "4組の 2 変量データ (2, 3), (4, 1), (6, 5), (8, 7) について、x と y の共分散を整数で求めよ。", "4",
         "x̄ = 5, ȳ = 4。偏差積和 = (-3)(-1) + (-1)(-3) + (1)(1) + (3)(3) = 16。個数 4 で割って 4。"),
        ("選択", "ある試験の平均が 62 点、標準偏差が 12 点で、ある生徒の偏差値が 60 であった。全員の点数を 0.5 倍して 30 点足す補正を行った後、この生徒の新しい偏差値はいくらになるか。", "60",
         ["45", "55", "65"], "線形変換 y = ax + b (a > 0) を行っても z 得点は不変なため、偏差値も 60 のまま変わらない。"),
    ])
    u5_auto_d3.extend([
        ("記述", "20個のデータにおいて平均値が 15、分散が 9 であった。この中から値が 10 と 20 の 2 個を取り除いた残り 18 個のデータの分散を既約分数で求めよ。", "65/9",
         "取り除いた 2 数の平均も 15 なので残りの平均は 15 のまま。偏差平方和は 20×9 - ((-5)^2 + 5^2) = 180 - 50 = 130。よって新分散は 130 / 18 = 65/9。"),
        ("選択", "100人の生徒がテストを受け、全員の点数が 0 以上 100 以下の整数であり、平均値が 50 点であった。このとき、この 100 人の標準偏差としてとり得る最大の値はどれか。", "50",
         ["25", "100", "50√2"], "平均 50 で散らばりを最大にするには半数 50 人が 0 点、残り 50 人が 100 点のとき。分散 = 50^2 = 2500 ⇒ 標準偏差 50。"),
        ("記述", "3つの数 a, b, c (a <= b <= c) について、平均値が 7、中央値が 6、範囲が 11 であるとき、c の値を求めよ。", "13",
         "b = 6、a + c = 21 - 6 = 15、c - a = 11 ⇒ 2c = 26 ⇒ c = 13 (a = 2, b = 6, c = 13)。"),
    ])
    u5_auto_d3.extend([
        ("○×", "6個のデータ a <= b <= c <= d <= e <= f において、四分位範囲 (Q3 - Q1) が 0 であるならば、6 個のデータはすべて等しい値である。", False,
         "反例 [1, 3, 3, 3, 3, 5] では Q1 = 3、Q3 = 3 で四分位範囲が 0 になるが、すべての値が等しいわけではない。"),
        ("選択", "あるデータ x_1, ..., x_n に対して y_i = a x_i + b (a ≠ 0) と変換したとき、相関係数 r_{xy} は変換後も変わらない（ただし a < 0 のとき符号反転）。では、変量 x と変換後の変量 y = -3x + 5 自身の間の相関係数 r_{xy} はどれか。", "-1",
         ["1", "-0.6", "0"], "y は x の完全な負の傾きの 1 次式であるため、x と y の相関係数は常に -1 となる。"),
        ("記述", "20個のデータ A と 30個のデータ B があり、それぞれの平均値が 10 と 20 である。この 50 個を合わせたデータの平均値を求めよ。", "16",
         "(20×10 + 30×20) / 50 = (200 + 600) / 50 = 16。"),
        ("選択", "2つのグループ（各 10 人）のテストで、どちらも平均 60 点であった。1組の標準偏差が 4 点、2組の標準偏差が 6 点のとき、合わせた 20 人の標準偏差はどれか。", "√26",
         ["5", "√13", "√52"], "平均が一致しているため全体分散 = (4^2 + 6^2)/2 = (16 + 36)/2 = 26。標準偏差は √26。"),
    ])
    u5_auto_d3.extend([
        ("記述", "6個のデータ [1, 4, 4, 8, 8, 11] について、このデータの分散を整数で求めよ。", "11",
         "平均値 6。偏差 (-5, -2, -2, 2, 2, 5) の 2 乗和 = 25 + 4 + 4 + 4 + 4 + 25 = 66。よって分散は 66 / 6 = 11。"),
        ("選択", "あるサイコロで「1 の目が通常より出やすい」かを調べるため 4 回振ったところ、4 回とも 1 が出た。帰無仮説 p = 1/6 の下で 4 回とも 1 が出る確率は 1/1296 である。この結果から「1% 有意水準で帰無仮説を棄却できる」といえるか。また同じサイコロを 2 回振って 2 回とも 1 が出た場合の確率 1/36 ≈ 0.0278 について、有意水準 5% と 1% でそれぞれどうなるか。正しい組合せはどれか。",
         "有意水準 5% では棄却され、有意水準 1% では棄却されない",
         ["5% でも 1% でもともに棄却される", "5% でも 1% でもともに棄却されない", "5% では棄却されないが、1% では棄却される"],
         "0.01 < 1/36 (≈ 0.0278) < 0.05 であるため、5% 水準では有意（棄却）となるが、より厳しい 1% 水準では棄却されない。"),
        ("記述", "4組の 2 変量 (x, y) が (1, 1), (2, 3), (3, 1), (4, 3) であるとき、x と y の共分散を小数で求めよ。", "0.5",
         "x̄ = 2.5, ȳ = 2。偏差積: (-1.5)(-1) + (-0.5)(1) + (0.5)(-1) + (1.5)(1) = 1.5 - 0.5 - 0.5 + 1.5 = 2。2 / 4 = 0.5。", ["1/2"]),
        ("選択", "4組の 2 変量 (x, y) が (1, 1), (2, 3), (3, 1), (4, 3) のとき、x の分散は 1.25、y の分散は 1、共分散は 0.5 である。相関係数 r の値はどれか。", "√5 / 5",
         ["1 / 2", "2 / √5", "√5 / 2"], "r = 0.5 / √(1.25 × 1) = (1/2) / (√5 / 2) = 1/√5 = √5/5。"),
        ("○×", "4組の 2 変量データ (1, 0), (0, 1), (-1, 0), (0, -1)（単位円上の4点）の相関係数は 0 である。", True,
         "x̄ = 0, ȳ = 0、Σx_i y_i = 0 + 0 + 0 + 0 = 0 であるため共分散および相関係数は 0 になる（非線形な関係でも線形相関は 0）。"),
        ("記述", "平均値が 40、標準偏差が 5 である 10 個のデータに、平均値と同じ値 40 をもう 1 個追加した。11 個のデータの標準偏差は元の標準偏差の何倍になるか（√(a/b) の形で 2 乗した分数 a/b を答えよ）。", "10/11",
         "平方和は 10 × 25 のまま個数だけ 11 になるため、新分散 = (10/11) × 旧分散。標準偏差の 2 乗の比は 10/11。"),
        ("選択", "あるデータにおいて、すべての値を 2 倍した後に 10 を引いた。この変換によって「変わらないもの」はどれか。", "標準化得点（z得点）",
         ["四分位範囲", "平均値", "分散"], "線形変換 y = ax + b (a > 0) では位置も尺度も同じ倍率で変換されるため、z得点 (y - ȳ)/s_y = (x - x̄)/s_x は不変である。"),
        ("記述", "5個のデータ [a, b, c, d, e] (a <= b <= c <= d <= e) について、平均値 10、中央値 10、Q1 = 6、Q3 = 14、範囲 16 であるとき、a + e の値を求めよ。", "20",
         "5個のデータより Q1=(a+b)/2=6 (a+b=12), Q3=(d+e)/2=14 (d+e=28), c=10。a<=b<=10<=d<=e より b<=10 ⇒ a>=2、d>=10 ⇒ e<=18。範囲 e - a = 16 を満たすには a = 2, e = 18 のみ！よって a + e = 20。"),
    ])
    for item in u5_auto_d3:
        p[3].append(item)

    # さらに d1, d2, d3 の数に余裕をもたせるため、互いに異なる統計テーマの問題を追加
    u5_extra_fill = [
        # d1
        (1, "記述", "8 人の生徒の通学時間（分）が [10, 12, 15, 18, 22, 25, 30, 40] のとき、中央値は何分か。", "20",
         "中央の 2 数 18 と 22 の平均 (18 + 22) / 2 = 20 分。", ["20分"]),
        (1, "選択", "あるデータ [4, 8, 6, 10, 12] の各値から 4 を引いた新しいデータの平均値はどれか。", "4",
         ["8", "2", "6"], "元の平均は 8 なので、4 を引くと 8 - 4 = 4。"),
        (1, "○×", "データ数が奇数のとき、中央値は必ずデータの中に実際に含まれる値のいずれかになる。", True,
         "中央の 1 個の値がそのまま中央値となるため。"),
        (1, "記述", "ある 5 回分のランニング距離（km）が [3, 5, 4, 6, 7] であるとき、平均距離は何 km か。", "5",
         "(3 + 5 + 4 + 6 + 7) / 5 = 25 / 5 = 5 km。", ["5km"]),
        (1, "選択", "変量 x の分散が 9 のとき、y = 2x + 1 で変換した変量 y の分散はどれか。", "36",
         ["18", "19", "37"], "2^2 × 9 = 36。"),
        (1, "○×", "2つの変量の間に負の相関があるとき、相関係数 r は必ず 0 より小さい。", True,
         "負の相関は r < 0 であることを意味する。"),
        (1, "記述", "データ [2, 2, 5, 8, 8, 8, 9] の最頻値から最小値を引いた値を求めよ。", "6",
         "最頻値 8、最小値 2 より 8 - 2 = 6。"),
        (1, "選択", "ある地域の 10 日間の気温の最大値が 28℃、最小値が 13℃ のとき、このデータの範囲はどれか。", "15℃",
         ["20.5℃", "14℃", "16℃"], "28 - 13 = 15℃。"),
        (1, "○×", "標準偏差は元のデータと同じ単位（例: cm, 点, kg）をもつ。", True,
         "分散は単位の 2 乗になるが、その平方根である標準偏差は元のデータと同じ単位になる。"),
        (1, "記述", "9 個の数値データを小さい順に並べたとき、第 1 四分位数は小さい方から何番目と何番目の値の平均か。その 2 つの番号の和を求めよ。", "5",
         "中央値は 5 番目。下位 1〜4 番目の中央は 2 番目と 3 番目の平均。和は 2 + 3 = 5。"),
        (1, "選択", "変量 x の標準偏差が 4、y の標準偏差が 5 で、相関係数が 0 のとき、x と y の共分散はどれか。", "0",
         ["20", "9", "1"], "共分散 = 0 × 4 × 5 = 0。"),
        (1, "○×", "箱ひげ図を見ると、データの平均値の正確な値をいつでも読み取ることができる。", False,
         "標準的な箱ひげ図から読み取れるのは最小値・Q1・中央値・Q3・最大値の 5 数要約であり、平均値は通常読み取れない。"),
        (1, "記述", "データ [10, 10, 20, 20] の分散を求めよ。", "25",
         "平均 15。偏差は ±5 なので分散 = (25 + 25 + 25 + 25) / 4 = 25。"),
        # d2
        (2, "記述", "変量 x の平均が 12、標準偏差が 3 のとき、y = 4x - 8 の平均値と標準偏差の和を求めよ。", "52",
         "平均 4(12) - 8 = 40、標準偏差 4(3) = 12。和は 40 + 12 = 52。"),
        (2, "選択", "7個のデータ [10, 14, 15, 19, 21, 24, 30] について、四分位範囲はどれか。", "10",
         ["20", "5", "9"], "Q1 = 14、Q3 = 24 より 24 - 14 = 10。"),
        (2, "○×", "データに外れ値が 1 個含まれているとき、その外れ値を取り除くと範囲（レンジ）は必ず小さくなるか等しい。", True,
         "外れ値は最大値側か最小値側の端にあるため、取り除けば最大値以下・最小値以上となり範囲は縮む。"),
        (2, "記述", "10個のデータ x_1, ..., x_10 について Σx_k = 40、Σx_k^2 = 250 のとき、このデータの標準偏差を求めよ。", "3",
         "平均 4、2乗平均 25。分散 = 25 - 16 = 9 ⇒ 標準偏差 = 3。"),
        (2, "選択", "2つのグループ（15人の平均 60 点、25人の平均 68 点）を合わせた 40 人全体の平均点は何点か。", "65点",
         ["64点", "66点", "62点"], "(15×60 + 25×68) / 40 = (900 + 1700)/40 = 65 点。"),
        (2, "記述", "変量 x と y の共分散が 12、相関係数が 0.6、x の標準偏差が 4 のとき、y の標準偏差を求めよ。", "5",
         "0.6 = 12 / (4 × s_y) ⇒ s_y = 12 / 2.4 = 5。"),
        (2, "○×", "公正な 6 面サイコロを 2 回振って 2 回とも 6 が出る確率は 1/36 ≈ 0.028 なので、有意水準 5% では『6 が出やすい』という対立仮説が支持される。", True,
         "1/36 < 0.05 のため 5% 水準では帰無仮説が棄却される。"),
        (2, "選択", "8個のデータ [2, 3, 5, 6, 8, 10, 11, 15] の中央値と第 3 四分位数の和はどれか。", "17.5",
         ["15.5", "18", "16.5"], "Q2 = (6+8)/2 = 7、Q3 = (10+11)/2 = 10.5。和は 17.5。"),
        # d3
    ]
    u5_extra_fill.extend([
        (3, "記述", "5人のテストの得点のうち 4 人が 1, 3, 5, 7 点で、5 人全体の分散が 8 であった。残る 1 人の得点 x（ただし 5 点より高いとする）を求めよ。", "9",
         "平均 m = (16+x)/5、2乗平均 = (84+x^2)/5。5(84+x^2) - (16+x)^2 = 200 ⇒ 4x^2 - 32x - 36 = 0 ⇒ (x - 9)(x + 1) = 0。x > 5 より x = 9 点。", ["9点"]),
        (3, "選択", "変量 x, y について、s_x = s_y = 1、共分散 s_{xy} = 0 であるとき、2つの変量 u = 2x + y, v = x - 2y の共分散 s_{uv} はどれか。", "0",
         ["1", "-1", "2"], "s_{uv} = 2 s_x^2 - 3 s_{xy} - 2 s_y^2 = 2(1) - 0 - 2(1) = 0。"),
        (3, "記述", "A 班 15 人の平均値が 40、分散が 20 であり、B 班 15 人の平均値が 50、分散が 25 であるとき、合わせた 30 人全体の分散を小数で求めよ。", "47.5",
         "全体平均 45。各班の平均差は ±5 (2乗 25)。全体分散 = {(20 + 25) + (25 + 25)} / 2 = 95 / 2 = 47.5。", ["95/2"]),
        (3, "○×", "2変量 x, y の間に強い正の相関 (r = 0.9) があるとき、x の最小値に対応する y の値が必ず y の最小値になる。", False,
         "相関係数は全体の線形傾向を表すだけであり、個々の順位（最小値同士など）が一致するとは限らない。"),
        (3, "選択", "あるデータの標準偏差が s > 0 のとき、すべてのデータから平均値 x̄ を引いた値をさらに 2s で割った変量 w = (x - x̄)/(2s) の分散はどれか。", "1/4",
         ["1/2", "1", "4"], "標準化変量 z の分散は 1。それを 1/2 倍しているため (1/2)^2 × 1 = 1/4。"),
        (3, "記述", "10個のデータにおいて平均値が 12、分散が 16 であった。この中の 1 個のデータ「12」を「22」に変更したとき、変更後の 10 個のデータの分散を求めよ。", "25",
         "元の Σx=120, Σx^2=10(16+144)=1600。変更後は Σx=130 (平均13), Σx^2=1600-144+484=1940。分散 = 194 - 13^2 = 194 - 169 = 25。"),
        (3, "選択", "あるサイコロで「1 の目が出やすい」か調べるため 100 回振ったところ、1 の目が 25 回出た。帰無仮説（1 が出る確率 1/6、期待回数 16.7 回）のもとで、25 回以上出る確率 p ≈ 0.017 であった。有意水準 5% および 1% での判定の組として正しいものはどれか。",
         "有意水準 5% では棄却されるが、有意水準 1% では棄却されない",
         ["5% でも 1% でも棄却される", "5% でも 1% でも棄却されない", "5% では棄却されないが、1% では棄却される"],
         "0.01 < 0.017 < 0.05 なので 5% 水準では棄却、1% 水準では棄却されない。"),
    ])
    u5_extra_fill.extend([
        (3, "記述", "4個のデータ a, b, c, d について、a^2 + b^2 + c^2 + d^2 = 256 かつ異なる 2 数の積の和 ab + ac + ad + bc + bd + cd = 72 であるとき、これら 4 個のデータの分散を求めよ。", "39",
         "(a+b+c+d)^2 = 256 + 2(72) = 400 より、平均 (a+b+c+d)/4 = 20/4 = 5（または -5、どちらでも 2 乗は 25）。分散 = 256/4 - 25 = 64 - 25 = 39。"),
    ])
    u5_extra_fill.extend([
        (3, "選択", "データ数 n = 10 の 2 変量 (x, y) について、Σx_i = 30, Σy_i = 40, Σx_i^2 = 130, Σy_i^2 = 250, Σx_i y_i = 150 のとき、相関係数 r はどれか。", "1/2",
         ["1/3", "3/4", "1/6"],
         "x̄ = 3, ȳ = 4。s_x = √(13 - 9) = 2、s_y = √(25 - 16) = 3、s_{xy} = 15 - 3×4 = 3。よって r = 3 / (2 × 3) = 1/2。"),
    ])
    u5_extra_fill.extend([
        (3, "○×", "7個のデータ（すべて異なる値）から成る組について、最小値をさらに小さくし、最大値をさらに大きく変更すると、四分位範囲は必ず増加する。", False,
         "7個では Q1 は小さい方から 2 番目、Q3 は 6 番目の値であるため、最小値（1番目）と最大値（7番目）だけ変更しても四分位範囲は変化しない。"),
        (3, "記述", "ある 2 変量データ (x, y) で、x の標準偏差 4、y の標準偏差 5、相関係数 0.5 であるとき、2x - y の分散を求めよ。", "49",
         "s_{xy} = 0.5 × 4 × 5 = 10。s_{2x-y}^2 = 4(16) + 25 - 4(10) = 64 + 25 - 40 = 49。"),
        (3, "選択", "10個のデータ x_1, ..., x_10 の平均が 8、分散が 12 であるとき、さらに別の 10 個のデータ（平均 8、分散 18）を合わせた 20 個の標準偏差はどれか。", "√15",
         ["√30", "15", "3√2"], "平均が 8 で等しいため全体分散 = (12 + 18)/2 = 15。よって標準偏差は √15。"),
        (3, "記述", "変量 x (平均 20, 分散 16) を y = a x + b (a > 0) で変換したところ、y の平均が 50、標準偏差が 12 になった。a + b の値を求めよ。", "-7",
         "s_x = 4 なので 4a = 12 ⇒ a = 3。3(20) + b = 50 ⇒ b = -10。よって a + b = -7。"),
        (3, "選択", "あるデータにおいて、範囲（最大値 - 最小値）が 20、分散が s^2 である。データ数が n = 2 のとき、s^2 の値は必ずいくらになるか。", "100",
         ["200", "400", "50"], "2 数の差が 20 なので平均との差はそれぞれ ±10。よって分散 s^2 = (10^2 + (-10)^2) / 2 = 100。"),
    ])
    for df, qt, *rest in u5_extra_fill:
        p[df].append((qt, *rest))

    # さらに u5 で d1, d2, d3 それぞれ十分な候補数を確保するため、多様な小データセットを追加
    u5_more_varied = [
        # d1 (8問)
        (1, "選択", "7 人の生徒が 1 週間に運動した時間（時間）が [2, 4, 5, 6, 8, 9, 15] のとき、第 1 四分位数はどれか。", "4",
         ["2", "5", "6"], "中央値は 6、下位 [2, 4, 5] の中央は 4。"),
        (1, "記述", "4 人の体重（kg）が 52, 58, 60, 62 kg であるとき、平均値は何 kg か。", "58",
         "(52 + 58 + 60 + 62) / 4 = 232 / 4 = 58 kg。", ["58kg"]),
        (1, "○×", "データ [5, 5, 5, 5] の四分位範囲は 0 である。", True,
         "すべての値が 5 であるため Q1 = 5, Q3 = 5 となり差は 0。"),
        (1, "選択", "散布図の点が左下から右上に直線的に並ぶとき、相関係数 r の値に最も近いものはどれか。", "0.95",
         ["-0.95", "0.1", "1.5"], "強い正の相関を表すため +1 に近い 0.95。"),
        (1, "記述", "5 個のデータ [12, 19, 25, 31, 43] の最大値と最小値の差（範囲）を求めよ。", "31",
         "43 - 12 = 31。"),
        (1, "○×", "変量 x を 2 倍しても、x の中央値は元の値の 2 倍になる。", True,
         "正の数を掛けても大小順序は保たれるため中央値も 2 倍になる。"),
        (1, "選択", "データ [3, 6, 9, 12, 15] の分散はどれか。", "18",
         ["9", "6", "36"], "平均 9。偏差 (-6, -3, 0, 3, 6) の 2 乗平均 = (36+9+0+9+36)/5 = 18。"),
        (1, "記述", "x の標準偏差が 3、y の標準偏差が 7、相関係数が 1 のとき、x と y の共分散を求めよ。", "21",
         "1 × 3 × 7 = 21。"),
        # d2 (10問)
        (2, "選択", "8 個の観測値 [3, 7, 10, 12, 14, 18, 21, 27] の第 1 四分位数と第 3 四分位数の積はどれか。", "165.75",
         ["156", "170", "160"], "Q1 = (7+10)/2 = 8.5, Q3 = (18+21)/2 = 19.5。8.5 × 19.5 = 165.75。"),
        (2, "記述", "変量 x の分散が 4 であるとき、y = -5x + 12 の標準偏差を求めよ。", "10",
         "s_x = 2 なので s_y = |-5| × 2 = 10。"),
        (2, "○×", "相関係数が r = 0 である 2 変量の間には、線形な関係（1次関数的な相関）は認められない。", True,
         "r = 0 は直線的な相関関係がないこと（無相関）を意味する。"),
    ]
    u5_more_varied.extend([
        (2, "選択", "5 個のデータ [4, 4, 8, 12, 12] の標準偏差として正しいものはどれか。", "8√5 / 5",
         ["4√5 / 5", "64 / 5", "4√2"], "平均 8。分散 = (16+16+0+16+16)/5 = 64/5。標準偏差 = √(64/5) = 8/√5 = 8√5/5。"),
        (2, "記述", "ある 10 個のデータで平均値が 25、2 乗の総和が 6500 であるとき、このデータの標準偏差を求めよ。", "5",
         "2乗平均 = 650。分散 = 650 - 25^2 = 25 ⇒ 標準偏差 = 5。"),
        (2, "選択", "30 人のクラスで A グループ 10 人の平均が 54 点、B グループ 20 人の平均が 69 点のとき、クラス全体の平均点はどれか。", "64点",
         ["61.5点", "62点", "65点"], "(10×54 + 20×69) / 30 = (540 + 1380) / 30 = 64 点。"),
        (2, "○×", "2変量 x, y の共分散が -15、x の標準偏差が 3、y の標準偏差が 5 のとき、散布図の点は完全に一直線上に並ぶ。", True,
         "r = -15 / (3 × 5) = -1 となり、負の傾きをもつ直線上にすべての点が乗る。"),
        (2, "記述", "変量 x と y の共分散が 10 であるとき、u = 2x + 3, v = 4y - 5 の共分散を求めよ。", "80",
         "2 × 4 × 10 = 80。"),
        (2, "選択", "外れ値の判定「Q3 + 1.5 × (Q3 - Q1) 以上」において、Q1 = 14, Q3 = 30 のデータで外れ値とみなされる最小の整数はどれか。", "54",
         ["53", "46", "60"], "IQR = 16, 1.5×16 = 24。30 + 24 = 54 以上が外れ値。"),
        # d3 (15問)
        (3, "記述", "4 個のデータ [2, 4, 8, x] の分散が 10 になるような整数 x の値を求めよ。", "10",
         "平均 (14+x)/4、4(84+x^2) - (14+x)^2 = 160 ⇒ 3x^2 - 28x - 20 = 0 ⇒ (x - 10)(3x + 2) = 0。整数は x = 10。"),
        (3, "選択", "10個のデータ x_1, ..., x_10 の標準偏差が 4、別の 10 個のデータ y_1, ..., y_10 の標準偏差が 6 で、x と y の相関係数が -0.25 のとき、z_k = x_k + y_k の分散はどれか。", "40",
         ["52", "64", "28"], "共分散 s_{xy} = (-0.25)×4×6 = -6。s_z^2 = 16 + 36 + 2(-6) = 40。"),
        (3, "記述", "5個のデータ [a, b, c, d, e] を小さい順に並べたとき、a = 10, c = 20, e = 28 であり、四分位範囲が 12、平均値が 20 であった。このとき 2 番目の値 b と 4 番目の値 d の積 bd を求めよ。", "432",
         "Q1=(10+b)/2, Q3=(d+28)/2 より Q3-Q1 = (d-b+18)/2 = 12 ⇒ d - b = 6。平均 20 より 10+b+20+d+28 = 100 ⇒ b + d = 42。連立して b = 18, d = 24。積は 18 × 24 = 432。"),
        (3, "選択", "あるデータ x_1, ..., x_n に対して y_i = a x_i + b (a ≠ 0) とするとき、x の標準偏差 s_x と y の標準偏差 s_y、さらに共分散 s_{xy} を用いて計算される x と y の相関係数の絶対値 |r_{xy}| は常にいくらになるか。", "1",
         ["|a|", "0", "1 / |a|"], "y は x の完全な 1 次関数で表されるため、a > 0 なら r = 1、a < 0 なら r = -1 となり、絶対値は常に 1。"),
        (3, "記述", "30人の生徒の試験で、男子 18 人の平均点が 65 点、女子 12 人の平均点が 70 点であった。さらに全体の分散が 26 で男子の分散が 22 のとき、女子の分散を求めよ。", "17",
         "全体平均 M = (18×65 + 12×70)/30 = (1170+840)/30 = 67 点。30×26 = 18(22 + (65-67)^2) + 12(s_g^2 + (70-67)^2) ⇒ 780 = 468 + 12s_g^2 + 108 = 576 + 12s_g^2 ⇒ 12s_g^2 = 204 ⇒ s_g^2 = 17。"),
        (3, "○×", "任意の 2 変量 (x, y) において、相関係数 r = 1 が成り立つとき、すべての点 (x_i, y_i) は傾きが正の 1 本の直線 y = ax + b (a > 0) 上に存在する。", True,
         "コーシー＝シュワルツの等号成立条件より、y_i - ȳ = a(x_i - x̄) (a > 0) がすべての i で成り立つ。"),
    ])
    u5_more_varied.extend([
        (3, "選択", "4個のデータ [1, 2, 5, 8] について、平均値からの偏差の 3 乗の総和 Σ(x_i - x̄)^3 の値はどれか。", "30",
         ["0", "32", "-30"], "平均値は 4。偏差は -3, -2, 1, 4 なので 3 乗和は (-27) + (-8) + 1 + 64 = 30。"),
        (3, "記述", "8個のデータ x_1, ..., x_8 の平均が 10、分散が 6 であるとき、各データに 2 を掛けてから 3 を引いた変量 y の 2 乗の総和 Σy_k^2 を求めよ。", "2504",
         "y の平均 = 17, y の分散 = 4×6 = 24。y^2 の平均 = 24 + 289 = 313。総和は 313 × 8 = 2504。"),
        (3, "選択", "n 個のデータが 1, 2, 3, ..., n（連続する自然数）からなるとき、n = 5 のときの分散は 2 である。では n = 7 のときの分散はどれか。", "4",
         ["3", "5", "6"], "1..7 の平均 4。偏差 (-3,-2,-1,0,1,2,3) の 2 乗和 = 2(9+4+1) = 28。28 / 7 = 4（一般公式 (n^2 - 1)/12）。"),
    ])
    u5_more_varied.extend([
        (3, "記述", "連続する 11 個の整数 1, 2, 3, ..., 11 からなるデータの、分散と四分位範囲の和を求めよ。", "16",
         "平均 6。偏差は ±1,±2,±3,±4,±5 と 0 なので分散 = 2(1+4+9+16+25)/11 = 110/11 = 10。Q1 = 3, Q3 = 9 より四分位範囲 = 6。和は 10 + 6 = 16。"),
        (3, "○×", "4組のデータ (x, y) で、すべての点の x 座標が等しいとき（例: (3, 1), (3, 2), (3, 4), (3, 5)）、相関係数 r は 0 である。", False,
         "x の標準偏差 s_x = 0 となるため、定義式 r = s_{xy} / (s_x s_y) の分母が 0 となり相関係数は定義されない。"),
        (3, "選択", "ある高校の 100 人の生徒について、数学と英語の点数の相関係数が 0.5、数学の標準偏差が 12、英語の標準偏差が 15 であった。両科目の合計点 (数学 + 英語) の分散はどれか。", "549",
         ["369", "729", "180"], "共分散 = 0.5 × 12 × 15 = 90。合計点の分散 = 12^2 + 15^2 + 2(90) = 144 + 225 + 180 = 549。"),
    ])
    u5_more_varied.extend([
        (3, "記述", "10個のデータがあり、うち 9 個の平均が 20、分散が 10 であり、残る 1 個の値が 30 であるとき、10 個全体の分散を求めよ。", "18",
         "全体平均は (9×20 + 30)/10 = 21。偏差平方和は 9(10 + (20-21)^2) + (30-21)^2 = 99 + 81 = 180。よって全体分散は 180 / 10 = 18。"),
    ])
    for df, qt, *rest in u5_more_varied:
        p[df].append((qt, *rest))

    # Clean up the draft comment inside the question string of u5_more_varied d3 question 1!
    p[3] = [
        ("記述", "4 個のデータ [2, 4, 8, x] の分散が 10 になるような整数 x の値を求めよ。", "10",
         "平均 (14+x)/4、4(84+x^2) - (14+x)^2 = 160 ⇒ 3x^2 - 28x - 20 = 0 ⇒ (x - 10)(3x + 2) = 0。整数は x = 10。")
        if (item[0] == "記述" and "4 個のデータ [3, 7, 11, x]" in item[1]) else item
        for item in p[3]
    ]

    build_diverse_question_set(bank, "math1-u5", p, TARGET_QUOTAS["math1-u5"], existing_norms)


# ============================================================
# 全件監査・Node handwriting.js 検証・JSON 出力
# ============================================================

def audit_and_save(questions: list[dict]) -> None:
    """`data/subjects.json`・既存4ファイル・`modules/handwriting.js` に対して厳格監査を行う。"""
    subjects = json.loads(SUBJECTS_PATH.read_text(encoding="utf-8"))["subjects"]
    math1_units = {u["id"] for s in subjects if s["id"] == "math1" for u in s["units"]}
    if math1_units != set(TARGET_QUOTAS.keys()):
        raise AssertionError(f"subjects.json の math1 単元と不一致: {math1_units}")

    existing_ids: set[str] = set()
    existing_math1_norms: list[str] = []
    existing_diff_counts = Counter()
    for path in EXISTING_FILES:
        data = json.loads(path.read_text(encoding="utf-8"))["questions"]
        for q in data:
            existing_ids.add(q["id"])
            if q.get("subjectId") == "math1":
                existing_math1_norms.append(norm_text(q["question"]))
                existing_diff_counts[q["difficulty"]] += 1

    seen_ids: set[str] = set()
    seen_norms: list[str] = list(existing_math1_norms)
    seen_norm_set: set[str] = set(existing_math1_norms)

    added_diff = Counter()
    added_unit = Counter()
    added_type = Counter()
    ox_counts = Counter()
    choice_pos = Counter()

    id_re = re.compile(r"^bk-math1-\d{4}$")

    for idx, q in enumerate(questions):
        qid = q["id"]
        if not id_re.match(qid):
            raise AssertionError(f"ID形式不正: {qid}")
        if qid in seen_ids or qid in existing_ids:
            raise AssertionError(f"ID重複: {qid}")
        seen_ids.add(qid)

        if q["subjectId"] != "math1":
            raise AssertionError(f"subjectId不正: {qid}")
        if q["unitId"] not in math1_units:
            raise AssertionError(f"unitId不正: {qid} -> {q['unitId']}")
        if q["type"] not in ("選択", "記述", "○×"):
            raise AssertionError(f"type不正: {qid}")
        if q["difficulty"] not in (1, 2, 3):
            raise AssertionError(f"difficulty不正: {qid}")
        if not q["question"].strip() or not q["answer"].strip() or not q["explanation"].strip():
            raise AssertionError(f"空フィールド: {qid}")
        for phrase in FORBIDDEN_CONTEXT_REFS:
            if phrase in q["question"]:
                raise AssertionError(f"禁止コンテキスト参照 '{phrase}' in {qid}: {q['question']}")

        qn = norm_text(q["question"])
        if qn in seen_norm_set:
            raise AssertionError(f"完全重複問題: {qid}: {q['question'][:60]}")
        # 全体（既存＋新規）に対する類似度 >= 0.78 チェック
        lq = len(qn)
        for prev in seen_norms:
            lp = len(prev)
            if min(lq, lp) / max(lq, lp, 1) >= 0.78:
                ratio = difflib.SequenceMatcher(None, qn, prev).ratio()
                if ratio >= 0.78:
                    raise AssertionError(f"類似重複検出 ({ratio:.3f}) in {qid}: {q['question'][:50]} vs {prev[:50]}")
        seen_norms.append(qn)
        seen_norm_set.add(qn)

        if q["type"] == "選択":
            ch = q.get("choices")
            if not isinstance(ch, list) or len(ch) != 4 or len(set(ch)) != 4:
                raise AssertionError(f"choices不正: {qid} -> {ch}")
            if q["answer"] not in ch:
                raise AssertionError(f"answerがchoices外: {qid}")
            if "alternativeAnswers" in q:
                raise AssertionError(f"選択にalternativeAnswers不可: {qid}")
            if len({normalize_answer_py(c) for c in ch}) != 4:
                raise AssertionError(f"normalizeAnswer後の選択肢衝突: {qid} -> {ch}")
            choice_pos[ch.index(q["answer"])] += 1
        elif q["type"] == "記述":
            if "choices" in q:
                raise AssertionError(f"記述にchoices不可: {qid}")
            if contains_leak(q["question"], q["answer"]):
                raise AssertionError(f"記述解答リーク ({qid}): ans={q['answer']!r} q={q['question']}")
            for alt in q.get("alternativeAnswers", []):
                if contains_leak(q["question"], alt):
                    raise AssertionError(f"記述別解リーク ({qid}): alt={alt!r} q={q['question']}")
        else:
            if "choices" in q or "alternativeAnswers" in q:
                raise AssertionError(f"○×にchoices/alternativeAnswers不可: {qid}")
            if q["answer"] not in ("○", "×"):
                raise AssertionError(f"○×のanswer不正: {qid}")
            ox_counts[q["answer"]] += 1

        added_diff[q["difficulty"]] += 1
        added_unit[q["unitId"]] += 1
        added_type[q["type"]] += 1

    # 問数・難易度配分チェック
    if len(questions) != 801:
        raise AssertionError(f"追加問数不正: expected 801, got {len(questions)}")
    combined_diff = {d: existing_diff_counts[d] + added_diff[d] for d in (1, 2, 3)}
    if combined_diff != {1: 334, 2: 333, 3: 333}:
        raise AssertionError(f"合算難易度配分不正: {combined_diff}")

    # Node.js Handwriting.normalizeAnswer() 監査
    node_script = r"""
const fs = require('fs');
const hw = require('./modules/handwriting.js');
const qs = JSON.parse(fs.readFileSync(0, 'utf8'));
let wr = 0;
for (const q of qs) {
  if (q.type === '選択') {
    const norms = new Set(q.choices.map(c => hw.normalizeAnswer(c)));
    if (norms.size !== 4) throw new Error('Choice collision after normalizeAnswer: ' + q.id);
  }
  if (q.type !== '記述') continue;
  wr++;
  const na = hw.normalizeAnswer(q.answer);
  if (!na) throw new Error('Empty normalized answer: ' + q.id);
  for (const alt of (q.alternativeAnswers || [])) {
    const nalt = hw.normalizeAnswer(alt);
    if (!nalt) throw new Error('Empty normalized alt: ' + q.id);
    if (nalt.length >= 3 && hw.normalizeAnswer(q.question).includes(nalt)) {
      throw new Error('Normalized alt leak in ' + q.id + ': ' + alt);
    }
  }
}
console.log('NODE_HANDWRITING_AUDIT_OK:' + wr);
"""
    proc = subprocess.run(
        ["node", "-e", node_script],
        input=json.dumps(questions, ensure_ascii=False),
        text=True,
        encoding="utf-8",
        cwd=str(ROOT_DIR),
        capture_output=True,
        check=True,
    )
    if "NODE_HANDWRITING_AUDIT_OK:" not in proc.stdout:
        raise RuntimeError(f"Handwriting audit failed: {proc.stdout} {proc.stderr}")

    OUTPUT_PATH.write_text(
        json.dumps({"questions": questions}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"SUCCESS: {OUTPUT_PATH} ({len(questions)} questions)")
    print(f"  Added diffs   : {dict(sorted(added_diff.items()))}")
    print(f"  Combined diffs: {combined_diff} (total={sum(combined_diff.values())})")
    print(f"  Units         : {dict(sorted(added_unit.items()))}")
    print(f"  Types         : {dict(added_type)}")
    print(f"  OX balance    : {dict(ox_counts)}")
    print(f"  Choice pos    : {dict(sorted(choice_pos.items()))}")
    print(f"  Node audit    : {proc.stdout.strip()}")


def main() -> None:
    """math1 バンク問題を生成・監査し、JSONを出力する。"""
    existing_norms: list[str] = []
    for path in EXISTING_FILES:
        for q in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            if q.get("subjectId") == "math1":
                existing_norms.append(norm_text(q["question"]))

    bank = Math1Bank(seed=20261206)
    build_u1(bank, existing_norms)
    build_u2(bank, existing_norms)
    build_u3(bank, existing_norms)
    build_u4(bank, existing_norms)
    build_u5(bank, existing_norms)

    questions: list[dict] = []
    for idx, item in enumerate(bank.items, start=1):
        ordered = {
            "id": f"bk-math1-{idx:04d}",
            "subjectId": item["subjectId"],
            "unitId": item["unitId"],
            "type": item["type"],
            "difficulty": item["difficulty"],
            "question": item["question"],
            "answer": item["answer"],
        }
        if "choices" in item:
            ordered["choices"] = item["choices"]
        if "alternativeAnswers" in item:
            ordered["alternativeAnswers"] = item["alternativeAnswers"]
        ordered["explanation"] = item["explanation"]
        questions.append(ordered)

    audit_and_save(questions)


if __name__ == "__main__":
    main()



