"""数学Ⅱ（math2）大規模問題バンクジェネレータ（803問）。

既存 197問（d1=33, d2=114, d3=50）と合算して
合計 1,000問（d1=334, d2=333, d3=333）となるように
803問（d1=301, d2=219, d3=283）を生成し、`data/questions_bank_math2.json` に出力する。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from difflib import SequenceMatcher
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import re

ROOT = Path(__file__).resolve().parents[1]

EXISTING_FILES = [
    ROOT / "data" / "questions.json",
    ROOT / "data" / "questions_common_test.json",
    ROOT / "data" / "questions_highschool.json",
    ROOT / "data" / "questions_science_past.json",
]

# 単元ごとの追加問題数目標 (d1, d2, d3) -> 合計 (301, 219, 283) = 803
UNIT_TARGETS: dict[str, tuple[int, int, int]] = {
    "math2-u1": (52, 33, 49),  # 134
    "math2-u2": (50, 39, 46),  # 135
    "math2-u3": (50, 37, 47),  # 134
    "math2-u4": (49, 36, 49),  # 134
    "math2-u5": (47, 39, 48),  # 134
    "math2-u6": (53, 35, 44),  # 132
}


# ============================================================
# フォーマット・数学ユーティリティ
# ============================================================

def norm_q_text(text: str) -> str:
    """重複検出用に問題文を正規化する。"""
    s = re.sub(r"\s+", "", text).lower()
    return s


def load_existing_questions(subject_id: str) -> tuple[set[str], list[tuple[str, str, str]]]:
    """既存4ファイルの問題文（正規化済み集合と、同一科目の問題・回答タプル一覧）を読み込む。"""
    seen: set[str] = set()
    same_subject: list[tuple[str, str, str]] = []
    for path in EXISTING_FILES:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        for q in data.get("questions", []):
            q_text = q.get("question", "")
            nq = norm_q_text(q_text)
            seen.add(nq)
            if q.get("subjectId") == subject_id:
                same_subject.append((q_text, nq, str(q.get("answer", ""))))
    return seen, same_subject


def fmt_frac(val: Fraction | int) -> str:
    if isinstance(val, int):
        return str(val)
    if val.denominator == 1:
        return str(val.numerator)
    return f"{val.numerator}/{val.denominator}"


def fmt_poly(terms: list[tuple[int | Fraction, str]]) -> str:
    """(係数, 文字部) のリストを降べき・標準表記の多項式に整形する。"""
    parts: list[str] = []
    for coef, var_part in terms:
        if coef == 0:
            continue
        is_neg = coef < 0
        abs_c = -coef if is_neg else coef
        if isinstance(abs_c, Fraction) and abs_c.denominator != 1:
            c_str = f"({abs_c.numerator}/{abs_c.denominator})" if var_part else f"{abs_c.numerator}/{abs_c.denominator}"
        else:
            c_val = abs_c.numerator if isinstance(abs_c, Fraction) else abs_c
            c_str = str(c_val)
        if var_part:
            body = var_part if c_str == "1" else f"{c_str}{var_part}"
        else:
            body = c_str
        if not parts:
            parts.append(f"-{body}" if is_neg else body)
        else:
            parts.append(f" - {body}" if is_neg else f" + {body}")
    return "".join(parts) if parts else "0"


def fmt_lin_expr(a: int | Fraction, b: int | Fraction, var: str = "x") -> str:
    return fmt_poly([(a, var), (b, "")])


def fmt_quad_expr(a: int | Fraction, b: int | Fraction, c: int | Fraction, var: str = "x") -> str:
    return fmt_poly([(a, f"{var}^2"), (b, var), (c, "")])


def fmt_cubic_expr(a: int | Fraction, b: int | Fraction, c: int | Fraction, d: int | Fraction, var: str = "x") -> str:
    return fmt_poly([(a, f"{var}^3"), (b, f"{var}^2"), (c, var), (d, "")])


def simplify_sqrt(n: int) -> tuple[int, int]:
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
    if coef == 0 or rad == 0:
        return "0"
    if den < 0:
        coef = -coef
        den = -den
    a, b = simplify_sqrt(rad)
    k = coef * a
    g = math.gcd(abs(k), den)
    k //= g
    den //= g
    if b == 1:
        return str(k) if den == 1 else f"{k}/{den}"
    if k == 1:
        num = f"√{b}"
    elif k == -1:
        num = f"-√{b}"
    else:
        num = f"{k}√{b}"
    return num if den == 1 else f"{num}/{den}"


def fmt_complex(re_v: int | Fraction, im_v: int | Fraction) -> str:
    re_f = Fraction(re_v)
    im_f = Fraction(im_v)
    if re_f == 0 and im_f == 0:
        return "0"
    if im_f == 0:
        return fmt_frac(re_f)
    abs_im = abs(im_f)
    im_body = "i" if abs_im == 1 else f"{fmt_frac(abs_im)}i"
    if re_f == 0:
        return f"-{im_body}" if im_f < 0 else im_body
    sign = " - " if im_f < 0 else " + "
    return f"{fmt_frac(re_f)}{sign}{im_body}"


def fmt_pi_frac(frac: Fraction) -> str:
    if frac == 0:
        return "0"
    neg = frac < 0
    f = abs(frac)
    num, den = f.numerator, f.denominator
    p = "π" if num == 1 else f"{num}π"
    s = p if den == 1 else f"{p}/{den}"
    return f"-{s}" if neg else s


def poly_alts(expr: str) -> list[str]:
    sup = expr.replace("^2", "²").replace("^3", "³").replace("^4", "⁴")
    return [sup] if sup != expr else []


def sqrt_alts(expr: str) -> list[str]:
    if "√" not in expr:
        return []
    alt = re.sub(r"√(\d+)", r"sqrt(\1)", expr)
    return [alt] if alt != expr else []


def fmt_line_eq(a: int, b: int, c: int) -> str:
    """ax + by + c = 0 を整数係数で綺麗に整形。"""
    g = math.gcd(math.gcd(abs(a), abs(b)), abs(c))
    if g > 1:
        a, b, c = a // g, b // g, c // g
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c
    return f"{fmt_poly([(a, 'x'), (b, 'y'), (c, '')])} = 0"


def fmt_circle_std(cx: int, cy: int, r2: int) -> str:
    xpart = "x^2" if cx == 0 else (f"(x - {cx})^2" if cx > 0 else f"(x + {-cx})^2")
    ypart = "y^2" if cy == 0 else (f"(y - {cy})^2" if cy > 0 else f"(y + {-cy})^2")
    return f"{xpart} + {ypart} = {r2}"


class BankBuilder:
    """単元×難易度ごとのクォータ管理と重複・選択肢バランス管理を行うビルダー。"""

    def __init__(self, subject_id: str, seed: int) -> None:
        self.subject_id = subject_id
        self.rng = random.Random(seed)
        self.existing_norms, self.legacy_items = load_existing_questions(subject_id)
        self.seen_norms: set[str] = set()
        self.pools: dict[tuple[str, int], list[dict]] = defaultdict(list)

    def _register(self, unit_id: str, difficulty: int, q_type: str, question: str, answer: str, explanation: str, distractors: list[str] | None = None, alt: list[str] | None = None) -> bool:
        nq = norm_q_text(question)
        if nq in self.existing_norms or nq in self.seen_norms:
            return False
        ans_str = str(answer)
        for old_q, old_nq, old_ans in self.legacy_items:
            if ans_str == old_ans:
                if SequenceMatcher(None, question, old_q).ratio() >= 0.78 or SequenceMatcher(None, nq, old_nq).ratio() >= 0.78:
                    return False
        if not question.strip() or not str(answer).strip() or not explanation.strip():
            return False
        item: dict = {
            "id": "",
            "subjectId": self.subject_id,
            "unitId": unit_id,
            "type": q_type,
            "difficulty": difficulty,
            "question": question,
            "answer": str(answer),
            "explanation": explanation,
        }
        if q_type == "選択":
            if not distractors:
                return False
            seen_c = {str(answer)}
            picks: list[str] = []
            for d in distractors:
                ds = str(d)
                if ds not in seen_c:
                    seen_c.add(ds)
                    picks.append(ds)
                    if len(picks) == 3:
                        break
            if len(picks) < 3:
                return False
            item["_picks"] = picks
        elif q_type == "○×":
            if str(answer) not in {"○", "×"}:
                return False
        else:
            if alt:
                cleaned = []
                seen_a = {str(answer).replace(" ", "").lower()}
                for a in alt:
                    astr = str(a)
                    an = astr.replace(" ", "").lower()
                    if an and an not in seen_a:
                        seen_a.add(an)
                        cleaned.append(astr)
                if cleaned:
                    item["alternativeAnswers"] = cleaned

        self.seen_norms.add(nq)
        self.pools[(unit_id, difficulty)].append(item)
        return True

    def add_write(self, unit_id: str, d: int, q: str, ans: str, exp: str, alt: list[str] | None = None) -> bool:
        return self._register(unit_id, d, "記述", q, ans, exp, alt=alt)

    def add_mc(self, unit_id: str, d: int, q: str, ans: str, dist: list[str], exp: str) -> bool:
        return self._register(unit_id, d, "選択", q, ans, exp, distractors=dist)

    def add_ox(self, unit_id: str, d: int, q: str, is_true: bool, exp: str) -> bool:
        return self._register(unit_id, d, "○×", q, "○" if is_true else "×", exp)

    def finalize(self, targets: dict[str, tuple[int, int, int]], prefix: str) -> list[dict]:
        """各単元・難易度の必要数を満たすように抽出し、選択肢位置と○×バランスを整えてID採番する。"""
        selected: list[dict] = []
        for uid, (n1, n2, n3) in targets.items():
            for d, need in [(1, n1), (2, n2), (3, n3)]:
                pool = self.pools[(uid, d)]
                if len(pool) < need:
                    raise RuntimeError(f"問題数不足: {uid} d={d} need={need} got={len(pool)}")
                # タイプバランス（○×が極端に偏らないよう先に○/×ペアを均等に取る）
                ox_true = [x for x in pool if x["type"] == "○×" and x["answer"] == "○"]
                ox_false = [x for x in pool if x["type"] == "○×" and x["answer"] == "×"]
                others = [x for x in pool if x["type"] != "○×"]
                self.rng.shuffle(ox_true)
                self.rng.shuffle(ox_false)
                self.rng.shuffle(others)

                # ○×は最大でも need の 16% 程度、かつ ○ と × を同数近くに保つ
                max_ox_pair = min(len(ox_true), len(ox_false), max(2, need // 14))
                chosen = ox_true[:max_ox_pair] + ox_false[:max_ox_pair]
                rem_need = need - len(chosen)

                mc_pool = [x for x in others if x["type"] == "選択"]
                wr_pool = [x for x in others if x["type"] == "記述"]
                self.rng.shuffle(mc_pool)
                self.rng.shuffle(wr_pool)

                # 選択と記述をバランス良く抽出（目安: 選択 40〜48%）
                target_mc = min(len(mc_pool), max(0, (rem_need * 45) // 100))
                chosen_mc = mc_pool[:target_mc]
                rem_wr = rem_need - len(chosen_mc)
                if len(wr_pool) >= rem_wr:
                    chosen_wr = wr_pool[:rem_wr]
                else:
                    chosen_wr = wr_pool
                    extra_mc = mc_pool[target_mc: target_mc + (rem_wr - len(chosen_wr))]
                    chosen_mc.extend(extra_mc)
                chosen.extend(chosen_mc)
                chosen.extend(chosen_wr)

                if len(chosen) < need:
                    leftover_ox = ox_true[max_ox_pair:] + ox_false[max_ox_pair:]
                    self.rng.shuffle(leftover_ox)
                    chosen.extend(leftover_ox[: need - len(chosen)])

                if len(chosen) != need:
                    raise RuntimeError(f"抽出数不一致: {uid} d={d} need={need} got={len(chosen)}")
                selected.extend(chosen)

        # 選択問題の正解位置を 0,1,2,3 で完全均等割り当て
        mc_items = [q for q in selected if q["type"] == "選択"]
        positions = [i % 4 for i in range(len(mc_items))]
        self.rng.shuffle(positions)
        for q, pos in zip(mc_items, positions):
            picks = q.pop("_picks")
            self.rng.shuffle(picks)
            choices = picks[:pos] + [q["answer"]] + picks[pos:]
            q["choices"] = choices

        # ○×で万一片方に大きく偏っている場合は先頭からチェック（ペア抽出なのでほぼ同数のはず）
        self.rng.shuffle(selected)
        # 単元→難易度順に安定ソートしてID付与
        selected.sort(key=lambda x: (x["unitId"], x["difficulty"], x["type"]))
        for idx, item in enumerate(selected, start=1):
            item["id"] = f"{prefix}-{idx:04d}"
        return selected


# ============================================================
# math2-u1: 式と証明
# ============================================================

def gen_u1(bb: BankBuilder) -> None:
    uid = "math2-u1"

    # 1) (ax + b)^3 の展開・特定項係数 (d1/d2)
    for a in [1, 2, 3]:
        for b in [-4, -3, -2, -1, 1, 2, 3, 4]:
            if a == 1 and abs(b) == 2:
                continue  # 既存回避
            expr = f"({fmt_lin_expr(a, b)})^3"
            c3, c2, c1, c0 = a**3, 3 * (a**2) * b, 3 * a * (b**2), b**3
            # d1: x^2 または x の係数
            bb.add_write(uid, 1, f"{expr} を展開したときの x^2 の係数を求めよ。", str(c2),
                         f"3乗の公式 (A+B)^3 = A^3 + 3A^2B + 3AB^2 + B^3 より、x^2 の係数は 3×({a})^2×({b}) = {c2}。")
            bb.add_mc(uid, 1, f"{expr} を展開したときの x の係数はどれか。", str(c1),
                      [str(c1 + 3), str(c1 - 3), str(-c1), str(3 * a * abs(b))],
                      f"x の項は 3×({a}x)×({b})^2 = {c1}x なので係数は {c1}。")
            if a >= 2:
                full = fmt_cubic_expr(c3, c2, c1, c0)
                d1 = fmt_cubic_expr(c3, -c2, c1, c0)
                d2 = fmt_cubic_expr(c3, c2 // 3, c1 // 3, c0)
                d3 = fmt_cubic_expr(c3, c2, -c1, -c0)
                bb.add_mc(uid, 2, f"{expr} を展開した式として正しいものはどれか。", full, [d1, d2, d3],
                          f"(ax+b)^3 = a^3x^3 + 3a^2bx^2 + 3ab^2x + b^3 に a={a}, b={b} を代入すると {full}。")

    # 2) 3乗の因数分解 (a^3 ± b^3)
    for a in [1, 2, 3]:
        for b in [1, 2, 3, 4, 5]:
            if a == b and a > 1:
                continue
            for sign in [1, -1]:
                a3 = a**3
                b3 = b**3
                lhs = fmt_poly([(a3, "x^3"), (sign * b3, "")])
                f1 = fmt_lin_expr(a, sign * b)
                f2 = fmt_quad_expr(a**2, -sign * a * b, b**2)
                ans = f"({f1})({f2})"
                w1 = f"({f1})({fmt_quad_expr(a**2, sign * a * b, b**2)})"
                w2 = f"({fmt_lin_expr(a, -sign * b)})({f2})"
                w3 = f"({f1})({fmt_quad_expr(a**2, -sign * 2 * a * b, b**2)})"
                bb.add_mc(uid, 1, f"多項式 {lhs} を実数の範囲で因数分解したものはどれか。", ans, [w1, w2, w3],
                          f"3乗の公式 A^3 ± B^3 = (A ± B)(A^2 ∓ AB + B^2) を A={a}x, B={b} で適用すると {ans}。")

    # 3) 二項定理・多項定理
    for n in [5, 6, 7, 8]:
        for a in [1, 2, -1, -2]:
            for b in [1, 2, 3, -1, -2, -3]:
                if abs(a) == abs(b) == 1 and n == 5:
                    continue
                for r in [2, 3]:
                    if r >= n:
                        continue
                    coef = math.comb(n, r) * (a ** (n - r)) * (b ** r)
                    expr = f"({fmt_lin_expr(a, b)})^{n}"
                    if a == 1 and abs(b) in (1, 2, 3):
                        diff = 1
                    else:
                        diff = 2
                    bb.add_write(uid, diff, f"二項定理より {expr} を展開したとき、x^{n-r} の係数を求めよ。", str(coef),
                                 f"一般項は _{n}C_{r} ({a}x)^{n-r} ({b})^{r} = {math.comb(n, r)}×{a**(n-r)}×{b**r} x^{n-r} = {coef}x^{n-r}。")

    # 分数項を含む二項展開の定数項 (d2/d3)
    for k in [1, 2]:
        for p in [1, 2]:
            for a in [1, 2, 3]:
                for b in [-2, -1, 1, 2, 3]:
                    # (a x^p + b / x^k)^n で定数項が出る n = (p + k) * m
                    n = (p + k) * 2
                    r = p * 2  # p*(n-r) - k*r = 0 => n = (p+k)r/p -> r = 2p
                    if n > 9:
                        continue
                    coef = math.comb(n, r) * (a ** (n - r)) * (b ** r)
                    xp = "x" if p == 1 else f"x^{p}"
                    xk = "x" if k == 1 else f"x^{k}"
                    bs = f"+ {b}/{xk}" if b > 0 else f"- {-b}/{xk}"
                    axp = xp if a == 1 else f"{a}{xp}"
                    bb.add_write(uid, 3, f"({axp} {bs})^{n} を展開したときの定数項を求めよ。", str(coef),
                                 f"一般項の x の指数は {p}({n}-r) - {k}r = {p*n} - {p+k}r。これが 0 となる r = {r} より、_{n}C_{r}×{a}^{n-r}×({b})^{r} = {coef}。")

    # 多項定理 (x + ay + bz)^n (d3)
    for n, p, q, r in [(5, 2, 2, 1), (5, 3, 1, 1), (6, 2, 2, 2), (6, 3, 2, 1), (7, 3, 2, 2)]:
        for a, b in [(2, -1), (-2, 3), (3, -2), (-1, 2)]:
            mult = math.factorial(n) // (math.factorial(p) * math.factorial(q) * math.factorial(r))
            ans = mult * (a ** q) * (b ** r)
            expr = f"(x {'+' if a > 0 else '-'} {abs(a) if abs(a)>1 else ''}y {'+' if b > 0 else '-'} {abs(b) if abs(b)>1 else ''}z)^{n}"
            bb.add_write(uid, 3, f"{expr} を展開したとき、x^{p} y^{q} z^{r} の係数を求めよ。", str(ans),
                         f"多項定理より係数は {n}!/({p}!{q}!{r}!) × 1^{p} × ({a})^{q} × ({b})^{r} = {mult}×{a**q}×{b**r} = {ans}。")

    # 二項係数の和・11^n の余り (d2/d3)
    for n in [4, 5, 6, 7, 8, 9]:
        bb.add_write(uid, 1, f"二項係数の和 _{n}C_0 + _{n}C_1 + … + _{n}C_{n} の値を求めよ。", str(2**n),
                     f"(1 + 1)^{n} の二項展開より、すべての二項係数の和は 2^{n} = {2**n}。")
    for n in [10, 12, 15, 20, 25]:
        rem = (11**n) % 100
        bb.add_write(uid, 3, f"二項定理を用いて 11^{n} を 100 で割った余りを求めよ。", str(rem),
                     f"11^{n} = (10 + 1)^{n} において 10^2 以上の項は 100 で割り切れるため、余りは _{n}C_1×10 + 1 = {10*n+1} を 100 で割った余り {rem}。")

    # 4) 対称式と3次式の値 (d2/d3)
    for s in [-3, -2, 2, 3, 4, 5]:
        for p in [-2, -1, 1, 2, 3]:
            if s**2 - 4*p < 0:
                continue
            val3 = s**3 - 3 * s * p
            bb.add_write(uid, 2, f"x + y = {s}, xy = {p} のとき、x^3 + y^3 の値を求めよ。", str(val3),
                         f"x^3 + y^3 = (x+y)^3 - 3xy(x+y) = ({s})^3 - 3×({p})×({s}) = {val3}。")
    for k in [3, 4, 5, 6]:
        v2 = k**2 - 2
        v3 = k**3 - 3*k
        v5 = v2 * v3 - k
        bb.add_write(uid, 2, f"x + 1/x = {k} のとき、x^3 + 1/x^3 の値を求めよ。", str(v3),
                     f"x^3 + 1/x^3 = (x + 1/x)^3 - 3(x + 1/x) = {k}^3 - 3×{k} = {v3}。")
        bb.add_write(uid, 3, f"x + 1/x = {k} のとき、x^5 + 1/x^5 の値を求めよ。", str(v5),
                     f"x^2 + 1/x^2 = {k}^2 - 2 = {v2}、x^3 + 1/x^3 = {v3}。よって x^5 + 1/x^5 = ({v2})({v3}) - {k} = {v5}。")

    # a^3 + b^3 + c^3 - 3abc (d3)
    for s, ab_sum, abc in [(3, 2, -1), (4, 3, 2), (2, -1, -2), (5, 6, 1), (0, -5, 4)]:
        ans = s * (s**2 - 3 * ab_sum) + 3 * abc
        bb.add_write(uid, 3, f"a + b + c = {s}, ab + bc + ca = {ab_sum}, abc = {abc} のとき、a^3 + b^3 + c^3 の値を求めよ。", str(ans),
                     f"a^3+b^3+c^3-3abc = (a+b+c){{(a+b+c)^2 - 3(ab+bc+ca)}} = {s}×({s**2} - {3*ab_sum}) = {ans - 3*abc}。よって {ans}。")

    # 5) 整式の除法・分数式・恒等式
    for q1 in [1, 2]:
        for q0 in [-3, -1, 2, 4]:
            for r1 in [-2, 1, 3]:
                for r0 in [-5, 2, 7]:
                    # A = (x^2 - x + 2)(q1*x + q0) + (r1*x + r0)
                    a3 = q1
                    a2 = q0 - q1
                    a1 = 2 * q1 - q0 + r1
                    a0 = 2 * q0 + r0
                    polyA = fmt_cubic_expr(a3, a2, a1, a0)
                    polyB = "x^2 - x + 2"
                    ans_q = fmt_lin_expr(q1, q0)
                    ans_r = fmt_lin_expr(r1, r0)
                    bb.add_mc(uid, 1, f"整式 {polyA} を {polyB} で割ったときの商と余りの組はどれか。",
                              f"商 {ans_q}、余り {ans_r}",
                              [f"商 {ans_q}、余り {fmt_lin_expr(r1, -r0)}",
                               f"商 {fmt_lin_expr(q1, -q0)}、余り {ans_r}",
                               f"商 {fmt_lin_expr(q1, q0 + 1)}、余り {fmt_lin_expr(r1 - 1, r0)}"],
                              f"筆算より ({polyB})({ans_q}) + ({ans_r}) = {polyA} となる。",)

    # 恒等式・部分分数分解 (d1/d2/d3)
    for a in [-3, -2, 2, 3, 4, 5]:
        for b in [-4, -1, 1, 2, 3]:
            if a == b:
                continue
            # a/(x-1) + b/(x+2) = ((a+b)x + (2a - b)) / ((x-1)(x+2))
            p = a + b
            q = 2 * a - b
            rhs = fmt_lin_expr(p, q)
            bb.add_write(uid, 1, f"a(x + 2) + b(x - 1) = {rhs} が x についての恒等式となるとき、定数 a の値を求めよ。", str(a),
                         f"x = 1 を代入すると 3a = {p + q} より a = {a}（または x = -2 で b = {b}）。")
            bb.add_write(uid, 2, f"A/(x - 1) + B/(x + 2) = ({rhs})/((x - 1)(x + 2)) が x についての恒等式となるとき、A - B の値を求めよ。", str(a - b),
                         f"通分して分子を比較すると A(x+2) + B(x-1) = {rhs}。A = {a}, B = {b} より A - B = {a - b}。")

    # 部分分数分解の和 (d2/d3)
    for n in [6, 8, 9, 10, 12]:
        # sum_{k=1}^{n} 1/(k(k+1)) = n/(n+1)
        f_ans = Fraction(n, n + 1)
        bb.add_write(uid, 2, f"1/(1×2) + 1/(2×3) + 1/(3×4) + … + 1/({n}×{n+1}) の値を既約分数で答えよ。", fmt_frac(f_ans),
                     f"1/(k(k+1)) = 1/k - 1/(k+1) と分解して順に消去すると 1 - 1/{n+1} = {fmt_frac(f_ans)}。")
    for n in [5, 7, 9, 11]:
        # sum_{k=1}^{n} 1/((2k-1)(2k+1)) = n/(2n+1)
        f_ans = Fraction(n, 2 * n + 1)
        bb.add_write(uid, 3, f"1/(1×3) + 1/(3×5) + 1/(5×7) + … + 1/({2*n-1}×{2*n+1}) の値を既約分数で答えよ。", fmt_frac(f_ans),
                     f"1/((2k-1)(2k+1)) = (1/2)(1/(2k-1) - 1/(2k+1)) より (1/2)(1 - 1/{2*n+1}) = {fmt_frac(f_ans)}。")

    # 比例式 a:b:c = p:q:r (d1/d2)
    for p, q, r in [(2, 3, 4), (1, 2, 5), (3, 4, 5), (2, 5, 3)]:
        num = p**2 + q**2 + r**2
        den = p * q + q * r + r * p
        ans = Fraction(num, den)
        bb.add_write(uid, 2, f"a : b : c = {p} : {q} : {r}（すべて 0 でない）のとき、(a^2 + b^2 + c^2) / (ab + bc + ca) の値を既約分数で答えよ。", fmt_frac(ans),
                     f"a={p}k, b={q}k, c={r}k (k≠0) とおくと ({num}k^2)/({den}k^2) = {fmt_frac(ans)}。")

    # 6) 相加相乗・コーシーシュワルツ・不等式 (d1/d2/d3)
    for a in [1, 2, 3, 4, 5]:
        for b in [1, 4, 9, 16]:
            # a*x + b/(a*x) -> prod = b -> min = 2*sqrt(b)
            sb = math.isqrt(b)
            if sb * sb != b:
                continue
            minv = 2 * sb
            ax_str = "x" if a == 1 else f"{a}x"
            den_str = "x" if a == 1 else f"({a}x)"
            bb.add_write(uid, 1, f"x > 0 のとき、{ax_str} + {b}/{den_str} の最小値を求めよ。", str(minv),
                         f"相加平均と相乗平均の関係より {ax_str} + {b}/{den_str} >= 2√({ax_str} × {b}/{den_str}) = 2√{b} = {minv}（等号は {ax_str} = {sb} のとき成立）。")

    # (a x + b/y)(c y + d/x) 型 (d2/d3)
    for a, b, c, d in [(1, 2, 1, 8), (2, 3, 3, 8), (1, 3, 3, 4), (4, 1, 1, 9), (2, 9, 2, 1), (3, 2, 6, 4)]:
        # (ax + b/y)(cy + d/x) = ac xy + ad + bc + bd/(xy) >= ad + bc + 2*sqrt(abcd)
        prod = a * b * c * d
        sp = math.isqrt(prod)
        if sp * sp != prod:
            continue
        ans = a * d + b * c + 2 * sp
        bb.add_write(uid, 3, f"x > 0, y > 0 のとき、({fmt_lin_expr(a, 0, 'x')} + {b}/y)({fmt_lin_expr(c, 0, 'x').replace('x', 'y')} + {d}/x) の最小値を求めよ。", str(ans),
                     f"展開すると {a*c}xy + {bd_s if (bd_s:=b*d) else 0}/(xy) + {a*d + b*c}。相加・相乗平均より >= 2√{prod} + {a*d+b*c} = {ans}。")

    # 平行移動型 相加相乗: x > k のとき ax + c/(x-k) (d3)
    for k in [1, 2, 3, 4]:
        for a in [1, 2, 3]:
            for m in [1, 2, 3, 4]:
                c = a * (m ** 2)
                minv = 2 * a * m + a * k
                bb.add_write(uid, 3, f"x > {k} のとき、{fmt_lin_expr(a, 0)} + {c}/(x - {k}) の最小値を求めよ。", str(minv),
                             f"{a}(x - {k}) + {c}/(x - {k}) + {a*k} と変形し、相加・相乗平均より 2√({a*c}) + {a*k} = {minv}（x = {k+m} で最小）。")

    # コーシー・シュワルツ (a^2+b^2)(x^2+y^2) >= (ax+by)^2 (d2/d3)
    for a, b, r2 in [(3, 4, 25), (1, 2, 20), (2, 3, 13), (5, 12, 169), (1, 3, 10), (3, 1, 40)]:
        val2 = (a**2 + b**2) * r2
        sv = math.isqrt(val2)
        if sv * sv != val2:
            continue
        bb.add_write(uid, 2, f"実数 x, y が x^2 + y^2 = {r2} を満たすとき、{a}x + {b}y の最大値を求めよ。", str(sv),
                     f"コーシー・シュワルツの不等式 ({a}^2+{b}^2)(x^2+y^2) >= ({a}x+{b}y)^2 より ({a}x+{b}y)^2 <= {val2}、最大値は {sv}。")

    # 概念・性質 ○× (d1/d2/d3)
    u1_ox = [
        (1, "すべての実数 a, b に対して (a + b)^3 = a^3 + b^3 が成り立つ。", False, "反例: a=1, b=1 のとき左辺 8、右辺 2。正しくは a^3 + 3a^2b + 3ab^2 + b^3。"),
        (1, "等式 (x + 1)^2 - (x - 1)^2 = 4x は x についての恒等式である。", True, "左辺を展開して整理すると (x^2+2x+1)-(x^2-2x+1) = 4x となり常に等しい。"),
        (1, "二項定理において (a + b)^n を展開すると、一般には (n + 1) 個の項が現れる。", True, "k = 0, 1, ..., n の (n + 1) 個の項が現れる。"),
        (1, "a > 0, b > 0 のとき、常に √(a + b) = √a + √b が成り立つ。", False, "反例: a=1, b=1 で √2 ≠ 2。正しくは √(a+b) < √a + √b。"),
        (1, "分数式の分母と分子に 0 でない同じ整式を掛けても、式の値は変わらない。", True, "分数式の基本性質である（ただし分母が 0 になる値は除く）。"),
        (1, "a > b かつ c < 0 のとき、ac < bc が成り立つ。", True, "負の数を両辺に掛けると不等号の向きが反転する。"),
        (1, "実数 x に対して |x|^2 = x^2 が常に成り立つ。", True, "x >= 0 でも x < 0 でも平方すると非負になり x^2 と一致する。"),
        (1, "パスカルの三角形において、_{n+1}C_r = _nC_{r-1} + _nC_r (1 <= r <= n) が成り立つ。", True, "二項係数の漸化式（パスカルの法則）そのものである。"),
        (2, "x > 0 のとき、相加平均と相乗平均の関係 (x + 4/x)/2 >= 2 における等号は x = 4 のとき成り立つ。", False, "等号成立は x = 4/x すなわち x = 2 のとき。"),
        (2, "すべての実数 a, b に対して |a + b| <= |a| + |b|（三角不等式）が成り立つ。", True, "両辺を平方して比較すると 2ab <= 2|ab| となり常に成立する。"),
        (2, "a > 0, b > 0 のとき、相加平均 (a+b)/2、相乗平均 √(ab)、調和平均 2ab/(a+b) のうち最小は相乗平均である。", False, "正しくは 調和平均 <= 相乗平均 <= 相加平均 であり、最小は調和平均。"),
        (2, "実数 a, b, c に対して a^2 + b^2 + c^2 - ab - bc - ca >= 0 の等号は a = b = c のときに限って成り立つ。", True, "1/2{(a-b)^2 + (b-c)^2 + (c-a)^2} >= 0 より a = b = c が必要十分条件。"),
        (3, "3つの実数 a, b, c に対して、a + b + c >= 0 かつ ab + bc + ca >= 0 かつ abc >= 0 ならば、必ず a >= 0, b >= 0, c >= 0 である。", True, "(x-a)(x-b)(x-c) = 0 において x < 0 を代入すると負になることから背理法で示される。"),
        (3, "すべての実数 x, y, z に対して x^3 + y^3 + z^3 >= 3xyz が成り立つ。", False, "負の実数を含む場合（例: x=y=z=-1 なら -3 = -3 だが x=-2, y=1, z=0 なら -7 < 0）は成り立たない。x, y, z >= 0 のとき成立。"),
        (3, "整式 P(x) を (x - α)^2 で割った余りは、必ず定数になる。", False, "2次式で割った余りは1次以下の整式（ax + b）となる。"),
        (3, "任意の実数 x, y に対して |x| - |y| <= |x - y| が常に成り立つ。", True, "三角不等式 |(x-y)+y| <= |x-y| + |y| より直ちに従う。"),
    ]
    for d, st, ok, ex in u1_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # 追加の d1 基本計算 (目標 d1=52 を余裕で満たすため)
    for k in range(2, 18):
        # 簡単な余り・恒等式係数・分数式・不等式
        bb.add_write(uid, 1, f"a(x + 1) + b(x - 2) = {3*k}x + {0} が x の恒等式となるとき、定数 b の値を求めよ。", str(k),
                     f"x = -1 を代入すると -3b = {-3*k} より b = {k}。")
        val = (k + 1)**3 - k**3
        bb.add_write(uid, 1, f"展開公式を用いて {k+1}^3 - {k}^3 の値を計算せよ。", str(val),
                     f"a^3 - b^3 = (a-b)(a^2 + ab + b^2) = 1×({(k+1)**2} + {k*(k+1)} + {k**2}) = {val}。")

    # d3 選択充実: 条件付き等式・コーシーシュワルツ・因数分解
    for a, b, c in [(2, 3, -5), (1, -4, 3), (3, -2, -1), (4, -1, -3), (2, -5, 3)]:
        # a + b + c = 0 -> (a^3 + b^3 + c^3) / (abc) = 3, または a^2+b^2+c^2 = -2(ab+bc+ca)
        pass
    for k in range(2, 14):
        # (x + k/x) の展開ではなく、(x + y)^2 / (x^2 + y^2) や 対称式選択
        ans = fmt_cubic_expr(1, 0, -3*k, 2*k**3)
        # (a+b)^3 = ...
        s3 = k**3 - 3*k*2
        bb.add_mc(uid, 3, f"x + 1/x = {k} のとき、x^4 + 1/x^4 の値として正しいものはどれか。", str((k*k - 2)**2 - 2),
                  [str((k*k - 2)**2), str((k*k - 2)**2 + 2), str(k**4 - 4)],
                  f"x^2 + 1/x^2 = {k}^2 - 2 = {k*k-2}。さらに平方して 2 を引くと {(k*k-2)**2 - 2}。")
    for p, q in [(1, 2), (2, 3), (3, 4), (1, 3), (2, 5), (3, 5)]:
        # a > 0, b > 0 で p*a + q*b = 12 のとき ab の最大値 = (12/2)^2 / (pq)
        s = 2 * p * q
        max_ab = Fraction((s // 2)**2, p * q)
        bb.add_mc(uid, 3, f"a > 0, b > 0 が {p}a + {q}b = {s} を満たすとき、ab の最大値はどれか。", fmt_frac(max_ab),
                  [fmt_frac(max_ab * 2), fmt_frac(Fraction(s * s, p * q)), fmt_frac(max_ab + 1)],
                  f"相加・相乗平均より {s} = {p}a+{q}b >= 2√({p*q}ab) なので ab <= {fmt_frac(max_ab)}。")
    for n in [5, 6, 7, 8, 9, 10]:
        # (-1)^k * nCk の交互和の応用: nC1 + nC3 + ... = 2^(n-1)
        ans = str(2 ** (n - 1))
        bb.add_mc(uid, 3, f"二項係数の奇数番目の和 _{n}C_1 + _{n}C_3 + _{n}C_5 + … の値はどれか。", ans,
                  [str(2**n), str(2**(n-1) - 1), str(2**(n-2))],
                  f"(1+1)^{n} - (1-1)^{n} = 2×(奇数番目の和) より 2^{n}/2 = 2^{n-1} = {ans}。")


# ============================================================
# math2-u2: 複素数と方程式
# ============================================================

def gen_u2(bb: BankBuilder) -> None:
    uid = "math2-u2"

    # 1) 複素数の四則・共役・i^n (d1/d2)
    for a, b, c, d in [(2, 3, 1, -4), (3, -2, -1, 5), (4, 1, 2, -3), (-2, 5, 3, 2), (5, -3, -2, -1), (1, 4, -3, 2), (-3, -2, 4, -5), (2, -7, 3, 4)]:
        z1 = fmt_complex(a, b)
        z2 = fmt_complex(c, d)
        prod = fmt_complex(a * c - b * d, a * d + b * c)
        bb.add_write(uid, 1, f"({z1})({z2}) を計算し、a + bi の形で表せ。", prod,
                     f"i^2 = -1 を用いて展開すると ({a*c} - ({b*d})) + ({a*d} + ({b*c}))i = {prod}。")
        # 商 (a+bi)/(c+di) (d2) - 分母が綺麗な整数または分数になるよう確認
        den = c * c + d * d
        re_f = Fraction(a * c + b * d, den)
        im_f = Fraction(b * c - a * d, den)
        q_ans = fmt_complex(re_f, im_f)
        bb.add_mc(uid, 2, f"({z1}) / ({z2}) を a + bi の形で表したものはどれか。", q_ans,
                  [fmt_complex(-re_f, im_f), fmt_complex(re_f, -im_f), fmt_complex(Fraction(a * c - b * d, den), Fraction(b * c + a * d, den))],
                  f"分母と分子に共役複素数 {fmt_complex(c, -d)} を掛けると、分母 {den} より {q_ans}。")

    for exp in [15, 22, 37, 48, 53, 66, 79, 91, 102, 125]:
        r = exp % 4
        ans = ["1", "i", "-1", "-i"][r]
        bb.add_write(uid, 1, f"虚数単位 i に対して i^{exp} の値を求めよ。", ans,
                     f"i^4 = 1 であり {exp} = 4×{exp//4} + {r} なので i^{exp} = i^{r} = {ans}。")

    # 負数の平方根の計算 (d1/d2)
    for a, b in [(3, 12), (2, 18), (5, 20), (6, 24), (2, 8), (3, 27), (7, 28)]:
        p = math.isqrt(a * b)
        bb.add_write(uid, 1, f"√(-{a}) × √(-{b}) の値を求めよ（実数または bi の形で答えよ）。", str(-p),
                     f"√(-{a}) = √{a}i, √(-{b}) = √{b}i なので積は √{a*b} i^2 = -{p}。")
        bb.add_mc(uid, 2, f"√(-{b}) / √{a} を簡単にするとどれか。", f"{math.isqrt(b//a)}i",
                  [f"-{math.isqrt(b//a)}i", str(math.isqrt(b // a)), str(-math.isqrt(b // a))],
                  f"√(-{b}) = √{b}i より √{b}i / √{a} = √{b//a}i = {math.isqrt(b//a)}i。")

    # 2) 解と係数の関係 (d1/d2/d3)
    for b in [-5, -3, -2, 2, 3, 4, 6]:
        for c in [-4, -3, -1, 2, 5, 7]:
            if b * b - 4 * c == 0:
                continue
            s = -b
            p = c
            eq = fmt_quad_expr(1, b, c) + " = 0"
            v2 = s * s - 2 * p
            v3 = s * s * s - 3 * s * p
            bb.add_write(uid, 1, f"2次方程式 {eq} の2つの解を α, β とするとき、α^2 + β^2 の値を求めよ。", str(v2),
                         f"解と係数の関係より α+β = {s}, αβ = {p}。α^2+β^2 = (α+β)^2 - 2αβ = {s}^2 - 2×({p}) = {v2}。")
            bb.add_write(uid, 2, f"2次方程式 {eq} の2つの解を α, β とするとき、α^3 + β^3 の値を求めよ。", str(v3),
                         f"α+β = {s}, αβ = {p} より α^3+β^3 = (α+β)^3 - 3αβ(α+β) = {v3}。")
            if p != 0:
                # 1/α + 1/β = s/p
                f_inv = Fraction(s, p)
                bb.add_write(uid, 1, f"2次方程式 {eq} の2つの解を α, β とするとき、1/α + 1/β の値を求めよ（既約分数または整数）。", fmt_frac(f_inv),
                             f"1/α + 1/β = (α+β)/(αβ) = {s}/{p} = {fmt_frac(f_inv)}。")

    # 2解が α+1, β+1 や α^2, β^2 となる2次方程式の作成 (d2)
    for b, c in [(-3, 4), (2, 5), (-4, 1), (5, -2), (-1, 3), (3, -5)]:
        s, p = -b, c
        eq = fmt_quad_expr(1, b, c) + " = 0"
        s2 = s * s - 2 * p
        p2 = p * p
        ans_eq = fmt_quad_expr(1, -s2, p2) + " = 0"
        bb.add_mc(uid, 2, f"2次方程式 {eq} の2つの解を α, β とするとき、α^2, β^2 を2解とする x^2 の係数が 1 の2次方程式はどれか。", ans_eq,
                  [fmt_quad_expr(1, s2, p2) + " = 0", fmt_quad_expr(1, -s2, -p2) + " = 0", fmt_quad_expr(1, -(s*s), p2) + " = 0"],
                  f"α+β={s}, αβ={p} より α^2+β^2={s2}, α^2β^2={p2}。よって {ans_eq}。")

    # 剰余の定理・因数定理 (d1/d2/d3)
    for a in [-3, -2, -1, 1, 2, 3, 4]:
        for c2, c1, c0 in [(1, -2, 3), (2, 1, -4), (1, 3, -5), (-1, 4, 2)]:
            # P(x) = x^3 + c2*x^2 + c1*x + c0
            rem = a**3 + c2 * a**2 + c1 * a + c0
            px = fmt_cubic_expr(1, c2, c1, c0)
            div = fmt_lin_expr(1, -a)
            bb.add_write(uid, 1, f"整式 P(x) = {px} を {div} で割った余りを求めよ。", str(rem),
                         f"剰余の定理より余りは P({a}) = {rem}。")

    # (x - a)(x - b) で割った余り (d2)
    for a, b in [(1, -1), (1, 2), (-1, 2), (2, -2), (1, 3), (-2, 3)]:
        for p, q in [(2, -1), (-3, 4), (1, 5), (-2, 3)]:
            va = p * a + q
            vb = p * b + q
            ans = fmt_lin_expr(p, q)
            da = fmt_lin_expr(1, -a)
            db = fmt_lin_expr(1, -b)
            bb.add_mc(uid, 2, f"整式 P(x) を {da} で割ると {va} 余り、{db} で割ると {vb} 余るとき、P(x) を ({da})({db}) で割った余りはどれか。",
                      ans,
                      [fmt_lin_expr(-p, q), fmt_lin_expr(p, -q), fmt_lin_expr(p + 1, q - 1)],
                      f"余りを px + q とおくと ({a})p+q={va}, ({b})p+q={vb}。連立して p={p}, q={q} より {ans}。")

    # (x - a)^2 と (x - b) で割った余り -> (x-a)^2(x-b) で割った余り (d3)
    for a, b in [(1, -1), (1, 2), (2, -1), (-1, 2), (1, 3)]:
        for k in [-2, -1, 1, 2, 3]:
            for m, n in [(2, 1), (-1, 3), (3, -2)]:
                # R(x) = k(x - a)^2 + mx + n
                # R(b) = k(b-a)^2 + mb + n
                rb = k * (b - a) ** 2 + m * b + n
                # R(x) = k x^2 + (m - 2ka)x + (n + ka^2)
                c2, c1, c0 = k, m - 2 * k * a, n + k * a * a
                rem_ans = fmt_quad_expr(c2, c1, c0)
                lin_rem = fmt_lin_expr(m, n)
                da = fmt_lin_expr(1, -a)
                db = fmt_lin_expr(1, -b)
                lin_rem_tail = f" + {lin_rem}" if not lin_rem.startswith("-") else f" - {lin_rem[1:]}"
                bb.add_mc(uid, 3, f"整式 P(x) を ({da})^2 で割ると余りが {lin_rem} となり、{db} で割ると余りが {rb} であるとき、P(x) を ({da})^2({db}) で割った余りはどれか。",
                          rem_ans,
                          [fmt_quad_expr(k + 1, c1, c0), fmt_quad_expr(-k, c1, c0), fmt_quad_expr(c2, c1 + 1, c0 - 1)],
                          f"余りは k({da})^2{lin_rem_tail} と表せ、x={b} を代入すると {k*(b-a)**2} + ({m*b+n}) = {rb} より k={k}。展開して {rem_ans}。")

    # 実数係数3次方程式が p + qi を解にもつ問題 (d2/d3)
    for r_real in [-2, -1, 1, 2, 3, 4]:
        for p, q in [(1, 1), (1, 2), (2, 1), (-1, 2), (-2, 1), (1, 3)]:
            # (x - r)(x^2 - 2px + p^2+q^2) = x^3 - (r+2p)x^2 + (2pr + p^2+q^2)x - r(p^2+q^2)
            a2 = -(r_real + 2 * p)
            a1 = 2 * p * r_real + p * p + q * q
            a0 = -r_real * (p * p + q * q)
            eq_str = fmt_poly([(1, "x^3"), (a2, "x^2"), (1, "ax"), (1, "b")])
            x2_term = "" if a2 == 0 else (f" + {fmt_poly([(a2, 'x^2')])}" if a2 > 0 else f" - {fmt_poly([(-a2, 'x^2')])}")
            bb.add_write(uid, 3, f"実数係数の3次方程式 x^3{x2_term} + ax + b = 0 が {fmt_complex(p, q)} を解にもつとき、a + b の値を求めよ。", str(a1 + a0),
                         f"実数係数より共役な {fmt_complex(p, -q)} も解。2数を解とする2次式は {fmt_quad_expr(1, -2*p, p*p+q*q)} であり、残りの実数解は {r_real}。展開より a={a1}, b={a0} で a+b={a1+a0}。")

    # 3次方程式の解と係数の関係 (d2/d3)
    for s1, s2, s3 in [(3, 2, -1), (4, 5, 2), (-2, -3, 1), (5, 6, -2), (1, -4, 3), (2, -1, -4)]:
        # x^3 - s1 x^2 + s2 x - s3 = 0
        eq = fmt_cubic_expr(1, -s1, s2, -s3) + " = 0"
        sq_sum = s1**2 - 2 * s2
        cube_sum = s1 * (s1**2 - 3 * s2) + 3 * s3
        bb.add_write(uid, 2, f"3次方程式 {eq} の3つの解を α, β, γ とするとき、α^2 + β^2 + γ^2 の値を求めよ。", str(sq_sum),
                     f"α+β+γ={s1}, αβ+βγ+γα={s2} より (α+β+γ)^2 - 2(αβ+βγ+γα) = {sq_sum}。")
        bb.add_write(uid, 3, f"3次方程式 {eq} の3つの解を α, β, γ とするとき、α^3 + β^3 + γ^3 の値を求めよ。", str(cube_sum),
                     f"α^3+β^3+γ^3 - 3αβγ = (α+β+γ)(α^2+β^2+γ^2 - αβ-βγ-γα) より {cube_sum}。")

    # ω (1の虚数3乗根) の計算 (d2/d3)
    for k in range(4, 18):
        val = 1 if k % 3 == 0 else 0  # 1 + ω^k + ω^(2k): if 3|k -> 3; else 0!
        ans = 3 if k % 3 == 0 else 0
        bb.add_write(uid, 3, f"1の虚数3乗根の1つを ω とするとき、1 + ω^{k} + ω^{2*k} の値を求めよ。", str(ans),
                     f"ω^3 = 1, ω^2 + ω + 1 = 0 より、{k} が3の倍数なら 1+1+1=3、そうでなければ 1+ω+ω^2=0。よって {ans}。")

    # 相反方程式 / 複2次式 (d2/d3)
    for u, v in [(1, 2), (2, 3), (-1, 3), (1, 4), (-2, 4)]:
        # (x + 1/x)^2 - (u+v)(x + 1/x) + uv = 0 => t^2 - (u+v)t + uv = 0
        # x^2 + 1/x^2 - (u+v)(x + 1/x) + uv = 0 -> x^4 - (u+v)x^3 + (uv+2)x^2 - (u+v)x + 1 = 0
        a = -(u + v)
        b = u * v + 2
        eq = fmt_poly([(1, "x^4"), (a, "x^3"), (b, "x^2"), (a, "x"), (1, "")]) + " = 0"
        bb.add_mc(uid, 3, f"相反方程式 {eq} において t = x + 1/x とおいたとき、t が満たす2次方程式はどれか。",
                  fmt_quad_expr(1, a, b - 2, "t") + " = 0",
                  [fmt_quad_expr(1, a, b, "t") + " = 0", fmt_quad_expr(1, -a, b - 2, "t") + " = 0", fmt_quad_expr(1, a, b + 2, "t") + " = 0"],
                  f"両辺を x^2 で割り x^2 + 1/x^2 = t^2 - 2 を用いると {fmt_quad_expr(1, a, b - 2, 't')} = 0。")

    # 2次方程式が共通解・符号条件・高次式の値 (d3)
    for r in [2, 3, -2, -3, 4]:
        for k in [1, -1, 2, -2]:
            # x^2 + k x - r(r+k) = 0 と x^2 + (k+2)x - r(r+k+2) = 0 -> 共通解 x = r
            c1 = -r * (r + k)
            c2 = -r * (r + k + 2)
            eq1 = fmt_quad_expr(1, k, c1) + " = 0"
            eq2 = fmt_quad_expr(1, k + 2, c2) + " = 0"
            bb.add_write(uid, 3, f"2つの2次方程式 {eq1} と {eq2} が共通解をもつとき、その共通解の値を求めよ。", str(r),
                         f"2式を引くと -2x + ({c1 - c2}) = 0 より x = {r}。実際に両方の式を満たす。")

    # 2数を解にもつ・判別式 d1 基本問題充実
    for b in [-7, -5, -4, -1, 1, 3, 5, 7]:
        for c in [-3, -2, 2, 4, 6]:
            D = b * b - 4 * c
            cnt = 2 if D > 0 else (1 if D == 0 else 0)
            eq = fmt_quad_expr(1, b, c) + " = 0"
            bb.add_mc(uid, 1, f"2次方程式 {eq} の異なる実数解の個数はいくつあるか。", f"{cnt}個",
                      [f"{k}個" for k in [0, 1, 2, 3] if k != cnt],
                      f"判別式 D = ({b})^2 - 4×1×({c}) = {D}。よって実数解は {cnt} 個。")

    for r1, r2, r3 in [(1, 2, -1), (1, -2, 3), (2, -1, -2), (1, 3, -2), (-1, 2, 4)]:
        # (x-r1)(x-r2)(x-r3) = 0
        c2 = -(r1 + r2 + r3)
        c1 = r1*r2 + r2*r3 + r3*r1
        c0 = -r1*r2*r3
        eq = fmt_cubic_expr(1, c2, c1, c0) + " = 0"
        max_r = max(r1, r2, r3)
        bb.add_write(uid, 1, f"3次方程式 {eq} の解のうち、最大のものを求めよ。", str(max_r),
                     f"左辺を因数分解すると (x - {r1})(x - {r2})(x - {r3}) = 0。解は {r1}, {r2}, {r3} で最大は {max_r}。")

    # ○× (d1/d2/d3)
    u2_ox = [
        (1, "複素数 z = 3 - 4i の共役複素数は 3 + 4i である。", True, "虚部の符号を変えたものが共役複素数である。"),
        (1, "2つの複素数 2 + 3i と 3 + 2i は大小比較で 2 + 3i < 3 + 2i と表せる。", False, "虚数に大小関係（順序）は定義されない。"),
        (1, "i^2 = -1 より、i^4 = 1 である。", True, "i^4 = (i^2)^2 = (-1)^2 = 1。"),
        (1, "2次方程式 ax^2 + bx + c = 0（a, b, c は実数、a ≠ 0）の判別式 D < 0 のとき、この方程式は実数解をもたない。", True, "D < 0 のときは互いに共役な2つの虚数解をもつ。"),
        (1, "実数 a, b に対して a + bi = 0 ならば、必ず a = 0 かつ b = 0 である。", True, "複素数の相等条件による。"),
        (1, "整式 P(x) が x - 2 で割り切れるための必要十分条件は P(-2) = 0 である。", False, "x - 2 で割り切れる条件は P(2) = 0。"),
        (2, "虚数係数をもつ2次方程式でも、判別式 D < 0 ならば必ず2つの虚数解をもつ。", False, "虚数係数の場合、判別式 D の正負で解の種類は判定できない。"),
        (2, "実数係数の3次方程式は、少なくとも1つの実数解を必ずもつ。", True, "奇数次の実数係数方程式は必ず少なくとも1つの実数解をもつ。"),
        (2, "a < 0, b < 0 のとき、√a × √b = √(ab) が成り立つ。", False, "a < 0, b < 0 のときは √a × √b = -√(ab) となる。"),
        (3, "3次方程式 x^3 + ax^2 + bx + c = 0（a, b, c は実数）が 1 + i を解にもつとき、1 - i も必ず解になる。", True, "実数係数なので共役複素数も解となる。"),
        (3, "2次方程式 ax^2 + bx + c = 0（a > 0）が2つの負の解をもつための必要十分条件は D >= 0 かつ α + β < 0 である。", False, "αβ > 0（積が正）の条件も必要である。"),
    ]
    for d, st, ok, ex in u2_ox:
        bb.add_ox(uid, d, st, ok, ex)


# ============================================================
# math2-u3: 図形と方程式
# ============================================================

def gen_u3(bb: BankBuilder) -> None:
    uid = "math2-u3"

    # 1) 2点間距離・内分・外分・重心 (d1)
    triples = [(3, 4, 5), (5, 12, 13), (6, 8, 10), (8, 15, 17), (9, 12, 15)]
    for dx, dy, dist in triples:
        for sx in [-1, 1]:
            for sy in [-1, 1]:
                x1, y1 = sx * 2, sy * 1
                x2, y2 = x1 + sx * dx, y1 + sy * dy
                bb.add_write(uid, 1, f"座標平面上の2点 A({x1}, {y1}), B({x2}, {y2}) 間の距離を求めよ。", str(dist),
                             f"AB = √(({x2}-({x1}))^2 + ({y2}-({y1}))^2) = √({dx**2}+{dy**2}) = {dist}。")

    # 内分点・外分点・重心 (d1/d2)
    for m, n in [(1, 2), (2, 3), (3, 1), (1, 4), (3, 2)]:
        for k in [1, -1, 2]:
            x1, y1 = -2 * k, 3 * k
            x2, y2 = x1 + (m + n) * 2, y1 - (m + n) * 1
            ix = (n * x1 + m * x2) // (m + n)
            iy = (n * y1 + m * y2) // (m + n)
            bb.add_write(uid, 1, f"2点 A({x1}, {y1}), B({x2}, {y2}) を結ぶ線分 AB を {m} : {n} に内分する点の座標を (x, y) の形で答えよ。", f"({ix}, {iy})",
                         f"(({n}×{x1}+{m}×{x2})/{m+n}, ({n}×{y1}+{m}×{y2})/{m+n}) = ({ix}, {iy})。")
            # 外分点
            if m != n:
                x2o = x1 + (m - n) * 2
                y2o = y1 + (m - n) * (-1)
                ox = (-n * x1 + m * x2o) // (m - n)
                oy = (-n * y1 + m * y2o) // (m - n)
                bb.add_write(uid, 2, f"2点 A({x1}, {y1}), B({x2o}, {y2o}) を結ぶ線分 AB を {m} : {n} に外分する点の座標を (x, y) の形で答えよ。", f"({ox}, {oy})",
                             f"外分公式より (({-n}×{x1}+{m}×{x2o})/{m-n}, ({-n}×{y1}+{m}×{y2o})/{m-n}) = ({ox}, {oy})。")

    # 重心・平行四辺形の第4頂点 (d1/d2)
    for ax, ay, bx, by, cx, cy in [(1, 2, 4, -1, 7, 5), (-2, 3, 5, 1, 0, 8), (3, -4, -1, 2, 7, 5), (0, 6, 4, -2, -1, 5), (2, 1, 6, 4, 1, 7)]:
        gx, gy = Fraction(ax + bx + cx, 3), Fraction(ay + by + cy, 3)
        bb.add_write(uid, 1, f"3点 A({ax}, {ay}), B({bx}, {by}), C({cx}, {cy}) を頂点とする三角形 ABC の重心の座標を (x, y) の形で答えよ。", f"({fmt_frac(gx)}, {fmt_frac(gy)})",
                     f"重心は (({ax}+{bx}+{cx})/3, ({ay}+{by}+{cy})/3) = ({fmt_frac(gx)}, {fmt_frac(gy)})。")
        dx, dy = ax + cx - bx, ay + cy - by
        bb.add_write(uid, 2, f"3点 A({ax}, {ay}), B({bx}, {by}), C({cx}, {cy}) と点 D を頂点とする平行四辺形 ABCD があるとき、点 D の座標を (x, y) の形で答えよ。", f"({dx}, {dy})",
                     f"対角線 AC と BD の中点が一致するので D = A + C - B = ({dx}, {dy})。")

    # 2) 直線の方程式・垂直条件・点と直線の距離 (d1/d2/d3)
    for a, b, den in [(3, 4, 5), (5, 12, 13), (8, 15, 17), (4, -3, 5), (12, -5, 13)]:
        for x0, y0, k in [(1, 2, 2), (-2, 1, 3), (3, -1, -2), (0, 4, 1)]:
            # |a x0 + b y0 + c| = k * den => c = k*den - (a*x0 + b*y0)
            c = k * den - (a * x0 + b * y0)
            dist = abs(k)
            leq = fmt_line_eq(a, b, c)
            bb.add_write(uid, 1, f"点 ({x0}, {y0}) と直線 {leq} の距離を求めよ。", str(dist),
                         f"点と直線の距離公式より |{a}×({x0}) + ({b})×({y0}) + ({c})| / √(({a})^2+({b})^2) = {abs(k*den)}/{den} = {dist}。")

    # 平行線間の距離 (d2)
    for a, b, den in [(3, 4, 5), (5, 12, 13), (1, 1, 0), (1, 2, 0)]:
        for c1, dc in [(1, 10), (-3, 15), (2, 13), (-4, 26)]:
            if den == 0:
                # x + y -> sqrt(2)
                c2 = c1 + dc * 2
                # |c1 - c2| / sqrt(2) = dc * sqrt(2)
                ans = fmt_sqrt(dc, 2) if a == 1 and b == 1 else fmt_sqrt_frac(abs(c1 - c2), 5, 5)
                if a == 1 and b == 2:
                    c2 = c1 + 5
                    ans = "√5"
                l1 = fmt_line_eq(a, b, c1)
                l2 = fmt_line_eq(a, b, c2)
                bb.add_write(uid, 2, f"平行な2直線 {l1} と {l2} の間の距離を求めよ。", ans,
                             f"平行な2直線間の距離 |c1 - c2| / √(a^2+b^2) より {ans}。", alt=sqrt_alts(ans))
            else:
                c2 = c1 + den * (dc % 4 + 1)
                d_val = abs(c2 - c1) // den
                l1 = fmt_line_eq(a, b, c1)
                l2 = fmt_line_eq(a, b, c2)
                bb.add_write(uid, 2, f"平行な2直線 {l1} と {l2} の間の距離を求めよ。", str(d_val),
                             f"|({c1}) - ({c2})| / {den} = {d_val}。")

    # 直線に関する対称点 (d2/d3)
    for a, b, c in [(1, -1, 0), (1, 1, -2), (2, -1, 1), (1, 2, -5), (3, 1, -4)]:
        for x0, y0 in [(1, 4), (3, 0), (-1, 2), (4, -2), (2, 5)]:
            # 対称点 (x', y') = (x0 - 2a(ax0+by0+c)/(a^2+b^2), ...)
            val = a * x0 + b * y0 + c
            den = a * a + b * b
            if val == 0 or (2 * val) % den != 0:
                continue
            t = (2 * val) // den
            sx, sy = x0 - a * t, y0 - b * t
            leq = fmt_line_eq(a, b, c)
            bb.add_write(uid, 3, f"直線 {leq} に関して点 ({x0}, {y0}) と対称な点の座標を (x, y) の形で答えよ。", f"({sx}, {sy})",
                         f"中点が直線上にあり、結ぶ線分が直線と垂直になる条件から求めると ({sx}, {sy})。")

    # 3) 円の方程式・接線・2つの円 (d1/d2/d3)
    for cx, cy in [(0, 0), (1, -2), (-2, 3), (3, 1), (-1, -4), (4, -3)]:
        for r in [2, 3, 4, 5]:
            # 一般形 x^2 + y^2 - 2cx x - 2cy y + (cx^2 + cy^2 - r^2) = 0
            c_const = cx*cx + cy*cy - r*r
            gen_eq = fmt_poly([(1, "x^2"), (1, "y^2"), (-2*cx, "x"), (-2*cy, "y"), (c_const, "")]) + " = 0"
            bb.add_mc(uid, 1, f"円 {gen_eq} の中心の座標と半径の組合せはどれか。",
                      f"中心 ({cx}, {cy})、半径 {r}",
                      [f"中心 ({-cx}, {-cy})、半径 {r}", f"中心 ({cx}, {cy})、半径 {r*r}", f"中心 ({2*cx}, {2*cy})、半径 {r}"],
                      f"平方完成すると {fmt_circle_std(cx, cy, r*r)} となるため、中心 ({cx}, {cy})、半径 {r}。")

    # 中心 (0, 0) の円上の点における接線 (d1/d2)
    for px, py in [(3, 4), (-3, 4), (5, -12), (2, 1), (-1, 3), (4, -2), (1, -2)]:
        r2 = px*px + py*py
        ans = fmt_line_eq(px, py, -r2)
        bb.add_mc(uid, 1, f"円 x^2 + y^2 = {r2} 上の点 ({px}, {py}) における接線の方程式はどれか。", ans,
                  [fmt_line_eq(px, -py, -r2), fmt_line_eq(px, py, r2), fmt_line_eq(py, -px, 0)],
                  f"円 x^2 + y^2 = r^2 上の点 (x1, y1) における接線は x1 x + y1 y = r^2 より {ans}。")

    # 円外の点から引いた2本の接線の接点を通る直線（極線）や接線の長さ (d2/d3)
    for r in [2, 3, 4, 5]:
        for px, py in [(5, 5), (6, 2), (-4, 5), (3, 7), (-6, -2)]:
            d2 = px*px + py*py
            if d2 <= r*r:
                continue
            tlen2 = d2 - r*r
            tlen = fmt_sqrt(1, tlen2)
            bb.add_write(uid, 2, f"点 P({px}, {py}) から円 x^2 + y^2 = {r*r} に接線を引くとき、点 P から接点までの距離を求めよ。", tlen,
                         f"中心 O(0,0) との距離の2乗 OP^2 = {d2} と半径の2乗 r^2 = {r*r} より、三平方の定理から √({d2}-{r*r}) = {tlen}。", alt=sqrt_alts(tlen))

    # 円が直線から切り取る弦の長さ (d2/d3)
    for r in [5, 10, 13]:
        for a, b, den in [(3, 4, 5), (5, 12, 13)]:
            if r <= 5 and den == 13:
                continue
            for dist in [3, 4, 5]:
                if dist >= r:
                    continue
                half_c = math.isqrt(r*r - dist*dist)
                if half_c * half_c == r*r - dist*dist:
                    chord = 2 * half_c
                    c = dist * den
                    leq = fmt_line_eq(a, b, -c)
                    bb.add_write(uid, 3, f"円 x^2 + y^2 = {r*r} が直線 {leq} から切り取る弦の長さを求めよ。", str(chord),
                                 f"円の中心 (0,0) と直線の距離 d = {c}/{den} = {dist}。弦の長さは 2√({r}^2 - {dist}^2) = 2×{half_c} = {chord}。")

    # 2つの円の位置関係・共通接線の本数 (d2/d3)
    for r1, r2, cx2, cy2 in [(3, 2, 5, 0), (5, 2, 3, 0), (4, 3, 6, 8), (6, 2, 3, 4), (4, 2, 1, 0), (5, 3, 0, 2)]:
        d2 = cx2*cx2 + cy2*cy2
        d_val = math.isqrt(d2)
        if d_val * d_val != d2:
            continue
        if d_val > r1 + r2:
            rel, n_tan = "互いに外部にある", 4
        elif d_val == r1 + r2:
            rel, n_tan = "外接する", 3
        elif abs(r1 - r2) < d_val < r1 + r2:
            rel, n_tan = "2点で交わる", 2
        elif d_val == abs(r1 - r2):
            rel, n_tan = "内接する", 1
        else:
            rel, n_tan = "一方が他方の内部にある", 0
        bb.add_write(uid, 2, f"2つの円 x^2 + y^2 = {r1*r1} と {fmt_circle_std(cx2, cy2, r2*r2)} の共通接線は何本あるか（数字のみ答えよ）。", str(n_tan),
                     f"中心間距離 d = {d_val}、半径の和 {r1+r2}、差 {abs(r1-r2)} より「{rel}」ため共通接線は {n_tan} 本。")

    # 線形計画法 (d2/d3)
    # x >= 0, y >= 0, x + 2y <= a, 2x + y <= b で px + qy の最大値
    for m in [2, 3, 4]:
        a = 3 * m  # x + 2y <= 3m
        b = 3 * m  # 2x + y <= 3m -> 交点 (m, m)
        for p, q in [(1, 1), (3, 2), (2, 5), (4, 1), (3, 4)]:
            # 頂点 (0,0), (3m/2, 0), (0, 3m/2), (m, m)
            candidates = [Fraction(0), Fraction(p * b, 2), Fraction(q * a, 2), Fraction((p + q) * m)]
            max_v = max(candidates)
            bb.add_write(uid, 3, f"x >= 0, y >= 0, x + 2y <= {a}, 2x + y <= {b} を満たすとき、{fmt_poly([(p, 'x'), (q, 'y')])} の最大値を求めよ（分数可）。", fmt_frac(max_v),
                         f"領域の頂点は (0,0), ({fmt_frac(Fraction(b,2))}, 0), (0, {fmt_frac(Fraction(a,2))}), ({m}, {m})。各頂点での値から最大値は {fmt_frac(max_v)}。")

    # アポロニウスの円 (d2/d3)
    for k in [1, 2, 3]:
        # A(-k, 0), B(k, 0) で AP : BP = 2 : 1 -> x^2 + y^2 - (10/3)kx + k^2 = 0 (m=2,n=1)
        # 整数中心: A(-3k, 0), B(3k, 0) で AP : BP = 2 : 1 -> 内分(k, 0), 外分(9k, 0) -> 中心(5k, 0), 半径 4k
        cx, rad = 5 * k, 4 * k
        bb.add_write(uid, 3, f"2点 A({-3*k}, 0), B({3*k}, 0) に対して AP : BP = 2 : 1 を満たす点 P の軌跡は円となる。この円の半径を求めよ。", str(rad),
                     f"線分 AB を 2:1 に内分する点 ({k}, 0) と外分する点 ({9*k}, 0) を直径の両端とするアポロニウスの円になり、半径は ({9*k}-{k})/2 = {rad}。")

    # ○× (d1/d2/d3)
    u3_ox = [
        (1, "2直線 y = 2x + 1 と y = 2x - 5 は平行である。", True, "傾きがともに 2 で y 切片が異なるため平行である。"),
        (1, "2直線 y = 3x + 1 と y = -3x + 2 は互いに垂直である。", False, "傾きの積が 3×(-3) = -9 ≠ -1 なので垂直ではない（垂直なら傾き -1/3）。"),
        (1, "直線 x = 3 は傾き 0 の直線である。", False, "x = 3 は y 軸に平行な直線であり、傾きは定義されない（傾き 0 は y = 定数）。"),
        (1, "点 (1, 2) は不等式 x + 2y - 6 > 0 の表す領域に含まれる。", False, "1 + 2(2) - 6 = -1 < 0 より含まれない。"),
        (2, "方程式 x^2 + y^2 + 2x - 4y + 5 = 0 は半径 0 より大きい円を表す。", False, "(x+1)^2 + (y-2)^2 = 0 となり、1点 (-1, 2) のみを表す。"),
        (2, "2つの直線 a1 x + b1 y + c1 = 0 と a2 x + b2 y + c2 = 0 が垂直であるための必要十分条件は a1 a2 + b1 b2 = 0 である。", True, "法線ベクトル (a1, b1) と (a2, b2) の内積が 0 であることと同値。"),
        (2, "円 (x - 1)^2 + (y + 2)^2 = 9 と直線 x = 4 は接する。", True, "中心 (1, -2) と直線 x = 4 の距離は |4 - 1| = 3 で半径 3 と等しいため接する。"),
        (3, "直線 (x + y - 2) + k(2x - y - 1) = 0（k は実数）は、2直線の交点 (1, 1) を通るすべての直線を表すことができる。", False, "k にどんな実数を代入しても直線 2x - y - 1 = 0 だけは表せない。"),
        (3, "中心間距離が d、半径が r1, r2（r1 > r2）の2円が内接するとき、d = r1 - r2 が成り立つ。", True, "内接の必要十分条件は d = |r1 - r2| である。"),
        (3, "領域 (x - y)(x + y - 2) > 0 は、2直線 x - y = 0 と x + y - 2 = 0 で分けられる4つの領域のうち向かい合う2つを表す。", True, "積が正の領域は符号が同符号（正×正 または 負×負）の対頂領域になる。"),
    ]
    for d, st, ok, ex in u3_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # 追加の直線傾き・垂直直線 (d1)
    for a, b in [(2, 3), (-3, 4), (5, 2), (-1, 3), (4, 5), (3, -5)]:
        for px, py in [(1, 2), (-2, 3), (3, -1)]:
            c = a * py - b * px
            ans = fmt_line_eq(b, -a, c)
            bb.add_mc(uid, 1, f"直線 {fmt_line_eq(a, b, 1)} に垂直で、点 ({px}, {py}) を通る直線の方程式はどれか。", ans,
                      [fmt_line_eq(a, b, -(a*px+b*py)), fmt_line_eq(b, a, -(b*px+a*py)), fmt_line_eq(b, -a, -c if c != 0 else 1)],
                      f"垂直な直線の法線は ({b}, {-a})。点 ({px}, {py}) を通ることから {ans}。")

    # d2/d3 充実: 円と直線の交点/接線条件、根軸、領域内最大最小、軌跡、3直線が三角形を作らない条件
    for cx, cy, r in [(1, 2, 3), (-2, 1, 4), (3, -2, 5), (0, 3, 2), (-1, -3, 4)]:
        for a, b, den in [(3, 4, 5), (5, 12, 13), (4, -3, 5)]:
            # 点 (x0, y0) と円 (x-cx)^2 + (y-cy)^2 = r^2 上の点の距離の最大値・最小値
            # x0 = cx + k*a, y0 = cy + k*b (k=2 => dist = 2*den)
            for k in [2, 3]:
                x0, y0 = cx + k * a, cy + k * b
                d_cen = k * den
                dmax = d_cen + r
                dmin = d_cen - r
                if dmin <= 0:
                    continue
                bb.add_write(uid, 2, f"点 P({x0}, {y0}) と円 {fmt_circle_std(cx, cy, r*r)} 上を動く点 Q の距離 PQ の最大値を求めよ。", str(dmax),
                             f"中心 ({cx}, {cy}) と P の距離 d = {d_cen}。最大値は d + r = {d_cen} + {r} = {dmax}。")
                bb.add_mc(uid, 2, f"点 P({x0}, {y0}) と円 {fmt_circle_std(cx, cy, r*r)} 上の点 Q との距離の最小値はどれか。", str(dmin),
                          [str(dmax), str(d_cen), str(dmin + 2)],
                          f"中心と点 P の距離は {d_cen}、円の半径は {r} なので最小値は {d_cen} - {r} = {dmin}。")

    # 領域 x^2 + y^2 <= r^2 上の線形関数の最大値・最小値 (d3 記述 & 選択)
    for r in [2, 3, 4, 5]:
        for a, b, den in [(3, 4, 5), (5, 12, 13), (8, 15, 17)]:
            # ax + by = k が円と共有点をもつ <=> |k|/den <= r <=> -r*den <= k <= r*den
            max_k = r * den
            bb.add_write(uid, 3, f"実数 x, y が x^2 + y^2 <= {r*r} を満たすとき、{fmt_poly([(a,'x'), (b,'y')])} の最大値を求めよ。", str(max_k),
                         f"直線 {a}x + {b}y = k と原点中心・半径 {r} の円が共有点をもつ条件 |k|/{den} <= {r} より最大値は {max_k}。")
            bb.add_mc(uid, 3, f"実数 x, y が x^2 + y^2 <= {r*r} を満たすとき、{fmt_poly([(a,'x'), (b,'y')])} の最小値はどれか。", str(-max_k),
                      [str(max_k), str(-r), str(-den)],
                      f"|k|/{den} <= {r} より最小値は -{r}×{den} = {-max_k}。")

    # 2円の交点を通る直線（根軸） (d3 選択)
    for cx, cy in [(2, 4), (-2, 6), (4, -2), (6, 2), (-4, -2)]:
        for r1, r2 in [(3, 2), (4, 3), (5, 2)]:
            # C1: x^2 + y^2 = r1^2
            # C2: (x-cx)^2 + (y-cy)^2 = r2^2 -> x^2+y^2 - 2cx x - 2cy y + cx^2+cy^2-r2^2 = 0
            # C1 - C2: 2cx x + 2cy y + (r2^2 - r1^2 - cx^2 - cy^2) = 0
            d2 = cx*cx + cy*cy
            if not (abs(r1 - r2) < math.sqrt(d2) < r1 + r2):
                continue
            ans = fmt_line_eq(2 * cx, 2 * cy, r2*r2 - r1*r1 - d2)
            bb.add_mc(uid, 3, f"2つの円 x^2 + y^2 = {r1*r1} と {fmt_circle_std(cx, cy, r2*r2)} の2つの交点を通る直線の方程式はどれか。", ans,
                      [fmt_line_eq(2 * cx, -2 * cy, r2*r2 - r1*r1 - d2),
                       fmt_line_eq(2 * cx, 2 * cy, r1*r1 - r2*r2 - d2),
                       fmt_line_eq(cx, cy, 0)],
                      f"2式から x^2 + y^2 を消去して整理すると交点を通る直線 {ans} が得られる。")

    # 放物線の頂点の軌跡 (d3 選択)
    for a in [1, 2, -1]:
        for b in [2, -2, 4, -4]:
            # y = x^2 - 2tx + a t^2 + b t => 頂点 X = t, Y = (a-1)t^2 + bt => y = (a-1)x^2 + bx
            # ただし a != 1 に限定
            if a == 1:
                continue
            ans = "y = " + fmt_quad_expr(a - 1, b, 0)
            p_str = f"y = x^2 - 2tx {'+' if a>0 else '-'} {abs(a) if abs(a)!=1 else ''}t^2 {'+' if b>0 else '-'} {abs(b)}t".replace(" 1t^2", " t^2")
            bb.add_mc(uid, 3, f"t がすべての実数を動くとき、放物線 {p_str} の頂点の軌跡の方程式はどれか。", ans,
                      ["y = " + fmt_quad_expr(a, b, 0), "y = " + fmt_quad_expr(a - 1, -b, 0), "y = " + fmt_quad_expr(1 - a, b, 0)],
                      f"平方完成すると頂点は (t, ({a-1})t^2 + ({b})t)。x = t を代入して {ans}。")

    # 3直線が三角形を作らない定数 k の和 (d3 記述)
    for m1, b1, m2, b2 in [(1, 1, -1, 3), (2, -1, -1, 5), (1, 2, -2, 5), (3, -2, 1, 2)]:
        # 交点: m1 x + b1 = m2 x + b2
        x_int = Fraction(b2 - b1, m1 - m2)
        y_int = m1 * x_int + b1
        if x_int == 0:
            continue
        # 3本目: y = k x => 平行(k=m1, m2) または 交点を通る(k = y_int / x_int)
        k_pass = y_int / x_int
        if k_pass in (m1, m2):
            continue
        k_sum = m1 + m2 + k_pass
        bb.add_write(uid, 3, f"3直線 y = {fmt_lin_expr(m1, b1)}, y = {fmt_lin_expr(m2, b2)}, y = kx が三角形を作らないような定数 k の値の総和を求めよ（既約分数または整数）。", fmt_frac(k_sum),
                     f"平行条件 k = {m1}, {m2} または2直線の交点 ({fmt_frac(x_int)}, {fmt_frac(y_int)}) を通る k = {fmt_frac(k_pass)}。和は {fmt_frac(k_sum)}。")

    # 点 (p, q) を通り円 x^2 + y^2 = r^2 に接する接線の傾き積など (d3)
    for r in [2, 3, 4]:
        for px, py in [(5, 4), (4, 5), (6, 5), (-5, 4)]:
            if px*px <= r*r or py*py <= r*r:
                continue
            prod_m = Fraction(py*py - r*r, px*px - r*r)
            sum_m = Fraction(2*px*py, px*px - r*r)
            bb.add_write(uid, 3, f"点 ({px}, {py}) から円 x^2 + y^2 = {r*r} に2本の接線を引くとき、2本の接線の傾きの積を既約分数または整数で求めよ。", fmt_frac(prod_m),
                         f"接線を {fmt_lin_expr(1, -py, 'y')}=m({fmt_lin_expr(1, -px)}) とおくと点と直線の距離条件より {fmt_quad_expr(px*px-r*r, -2*px*py, py*py-r*r, 'm')} = 0。解と係数の関係より積は {fmt_frac(prod_m)}。")


# ============================================================
# math2-u4: 三角関数
# ============================================================

def gen_u4(bb: BankBuilder) -> None:
    uid = "math2-u4"

    # 1) 度数法 <-> 弧度法・扇形 (d1/d2)
    deg_map = [
        (15, Fraction(1, 12)), (36, Fraction(1, 5)), (72, Fraction(2, 5)), (75, Fraction(5, 12)),
        (105, Fraction(7, 12)), (108, Fraction(3, 5)), (135, Fraction(3, 4)), (144, Fraction(4, 5)),
        (165, Fraction(11, 12)), (210, Fraction(7, 6)), (225, Fraction(5, 4)), (240, Fraction(4, 3)),
        (300, Fraction(5, 3)), (315, Fraction(7, 4)), (330, Fraction(11, 6)), (-120, Fraction(-2, 3)),
    ]
    for deg, radf in deg_map:
        rad_s = fmt_pi_frac(radf)
        bb.add_write(uid, 1, f"{deg}° を弧度法（π を用いた既約分数）で表せ。", rad_s,
                     f"{deg}° × π / 180° = {rad_s}。")
        bb.add_write(uid, 1, f"弧度法で表された角 {rad_s}（ラジアン）を度数法で表せ（数値のみ答えよ）。", str(deg),
                     f"{rad_s} × (180° / π) = {deg}°。")

    for r in [3, 4, 6, 8, 9, 12]:
        for num, den in [(1, 3), (1, 4), (1, 6), (2, 3), (3, 4), (5, 6)]:
            theta = Fraction(num, den)
            arc = fmt_pi_frac(r * theta)
            area = fmt_pi_frac(Fraction(r * r, 2) * theta)
            bb.add_write(uid, 1, f"半径 {r}、中心角 {fmt_pi_frac(theta)} の扇形の弧の長さを求めよ（π を用いて表せ）。", arc,
                         f"弧の長さ l = rθ = {r} × {fmt_pi_frac(theta)} = {arc}。")
            bb.add_write(uid, 2, f"半径 {r}、中心角 {fmt_pi_frac(theta)} の扇形の面積を求めよ（π を用いて表せ）。", area,
                         f"面積 S = (1/2)r^2θ = (1/2)×{r}^2×{fmt_pi_frac(theta)} = {area}。")

    # 周の長さ L 一定の扇形の面積最大 (d2/d3)
    for L in [8, 12, 16, 20, 24, 28]:
        max_s = (L * L) // 16
        bb.add_write(uid, 3, f"周の長さが {L} である扇形の面積の最大値を求めよ。", str(max_s),
                     f"半径を r、弧の長さを l とすると 2r + l = {L}。面積 S = (1/2)rl = r({L//2} - r) は r = {L//4}（中心角 2 ラジアン）のとき最大値 {max_s}。")

    # 2) sin^2 + cos^2 = 1 相互関係 (d1/d2)
    pyth = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)]
    for a, b, c in pyth:
        for quad, sgn_cos, sgn_tan in [("第1象限", 1, 1), ("第2象限", -1, -1)]:
            sin_f = Fraction(a, c)
            cos_f = Fraction(sgn_cos * b, c)
            tan_f = Fraction(sgn_tan * a, b)
            bb.add_write(uid, 1, f"θ が{quad}の角で sinθ = {fmt_frac(sin_f)} のとき、cosθ の値を既約分数で求めよ。", fmt_frac(cos_f),
                         f"cos^2θ = 1 - sin^2θ = {b*b}/{c*c}。{quad}では cosθ {' > 0' if sgn_cos>0 else ' < 0'} より {fmt_frac(cos_f)}。")
            bb.add_write(uid, 2, f"θ が{quad}の角で sinθ = {fmt_frac(sin_f)} のとき、tanθ の値を既約分数で求めよ。", fmt_frac(tan_f),
                         f"cosθ = {fmt_frac(cos_f)} より tanθ = sinθ/cosθ = {fmt_frac(tan_f)}。")

    # sinθ + cosθ から sinθ cosθ, sin^3 + cos^3 (d2/d3)
    for num, den in [(1, 2), (1, 3), (-1, 3), (2, 3), (-2, 3), (1, 4), (3, 4), (-1, 4)]:
        s = Fraction(num, den)
        prod = (s * s - 1) / 2
        c3 = s * (1 - prod)
        bb.add_write(uid, 2, f"sinθ + cosθ = {fmt_frac(s)} のとき、sinθ cosθ の値を既約分数で求めよ。", fmt_frac(prod),
                     f"両辺を平方すると 1 + 2sinθcosθ = {fmt_frac(s*s)} より sinθcosθ = {fmt_frac(prod)}。")
        bb.add_write(uid, 3, f"sinθ + cosθ = {fmt_frac(s)} のとき、sin^3θ + cos^3θ の値を既約分数で答えよ。", fmt_frac(c3),
                     f"sinθcosθ = {fmt_frac(prod)} を用い、sin^3θ+cos^3θ = (sinθ+cosθ)(1 - sinθcosθ) = {fmt_frac(c3)}。")

    # 3) 加法定理・2倍角・半角・2直線のなす角 (d1/d2/d3)
    # tan(α ± β) -> 鋭角のなす角 (d2/d3)
    for m1, m2 in [(2, Fraction(1, 3)), (3, Fraction(1, 2)), (Fraction(1, 2), Fraction(-1, 3)), (3, -2), (4, Fraction(-3, 5))]:
        # |m1 - m2| / |1 + m1*m2| = 1 -> 45度 (π/4) などになる組を設計!
        # Check: m1=2, m2=1/3 -> (5/3)/(5/3)=1 -> π/4!
        # Check: m1=3, m2=1/2 -> (5/2)/(5/2)=1 -> π/4!
        # Check: m1=1/2, m2=-1/3 -> (5/6)/(5/6)=1 -> π/4!
        # Check: m1=3, m2=-2 -> 5/|-5| = 1 -> π/4!
        tan_th = abs((m1 - m2) / (1 + m1 * m2))
        if tan_th == 1:
            bb.add_write(uid, 2, f"2直線 y = {fmt_frac(m1)}x + 1 と y = {fmt_frac(m2)}x - 2 のなす鋭角を弧度法（π を用いて）で答えよ。", "π/4",
                         f"tanθ = |({fmt_frac(m1)} - ({fmt_frac(m2)})) / (1 + ({fmt_frac(m1)})({fmt_frac(m2)}))| = 1 より θ = π/4。")

    # tan(α + β) の整数・分数計算 (d2)
    for a_num, a_den in [(1, 2), (1, 3), (1, 4), (2, 3), (3, 4)]:
        for b_num, b_den in [(1, 5), (1, 7), (2, 5), (1, 2), (3, 5)]:
            ta = Fraction(a_num, a_den)
            tb = Fraction(b_num, b_den)
            if ta * tb == 1:
                continue
            t_sum = (ta + tb) / (1 - ta * tb)
            t_diff = (ta - tb) / (1 + ta * tb)
            bb.add_write(uid, 2, f"tanα = {fmt_frac(ta)}, tanβ = {fmt_frac(tb)} のとき、tan(α + β) の値を既約分数または整数で答えよ。", fmt_frac(t_sum),
                         f"加法定理より tan(α+β) = (tanα + tanβ)/(1 - tanαtanβ) = {fmt_frac(t_sum)}。")
            if t_diff != 0:
                bb.add_write(uid, 3, f"tanα = {fmt_frac(ta)}, tanβ = {fmt_frac(tb)} のとき、tan(α - β) の値を既約分数または整数で答えよ。", fmt_frac(t_diff),
                             f"加法定理より tan(α-β) = (tanα - tanβ)/(1 + tanαtanβ) = {fmt_frac(t_diff)}。")

    # 2倍角 cos 2α, sin 2α (d2/d3)
    for a, b, c in pyth:
        sin_a = Fraction(a, c)
        cos_a = Fraction(b, c)
        cos2 = 1 - 2 * sin_a * sin_a
        sin2 = 2 * sin_a * cos_a
        bb.add_write(uid, 2, f"0 < α < π/2 で sinα = {fmt_frac(sin_a)} のとき、cos2α の値を既約分数で求めよ。", fmt_frac(cos2),
                     f"2倍角の公式 cos2α = 1 - 2sin^2α = 1 - 2×({fmt_frac(sin_a)})^2 = {fmt_frac(cos2)}。")
        bb.add_write(uid, 2, f"0 < α < π/2 で sinα = {fmt_frac(sin_a)} のとき、sin2α の値を既約分数で求めよ。", fmt_frac(sin2),
                     f"cosα = {fmt_frac(cos_a)} より sin2α = 2sinαcosα = {fmt_frac(sin2)}。")

    # 半角公式 (d2/d3)
    for deg, cos_str, sin2_ans, cos2_ans in [
        (15, "√3/2", "(2 - √3)/4", "(2 + √3)/4"),
        (22.5, "√2/2", "(2 - √2)/4", "(2 + √2)/4"),
    ]:
        bb.add_mc(uid, 2, f"半角の公式を用いて sin^2({deg}°) を計算した値として正しいものはどれか。", sin2_ans,
                  [cos2_ans, "(2 - √3)/2" if deg == 15 else "(2 - √2)/2", "(√3 - 1)/4" if deg == 15 else "(√2 - 1)/4"],
                  f"sin^2(α/2) = (1 - cosα)/2 に cos({2*deg:g}°) = {cos_str} を代入すると {sin2_ans}。")

    # 三角関数の合成 a sinθ + b cosθ の最大値 (d2/d3)
    for a, b, r in [(1, 1, "√2"), (1, -1, "√2"), (3, 4, "5"), (5, -12, "13"), (1, 0, "1"), (4, 3, "5"), (8, 15, "17")]:
        if b == 0:
            continue
        expr = fmt_poly([(a, "sinθ"), (b, "cosθ")])
        for k in [-3, -2, 1, 4]:
            max_str = f"{r} + {k}" if not r.isdigit() and k > 0 else (f"{r} - {-k}" if not r.isdigit() else str(int(r) + k))
            if r.isdigit():
                bb.add_write(uid, 2, f"関数 y = {expr} {'+' if k>0 else '-'} {abs(k)} の最大値を求めよ。", str(int(r) + k),
                             f"{expr} = {r}sin(θ + α) と合成できるため、最大値は {r} + ({k}) = {int(r)+k}。")
            else:
                bb.add_mc(uid, 3, f"関数 y = {expr} {'+' if k>0 else '-'} {abs(k)} の最大値として正しいものはどれか。", max_str,
                          [f"{r} {'-' if k>0 else '+'} {abs(k)}", f"2 + ({k})" if k > 0 else f"2 - {-k}", f"2{r}"],
                          f"合成すると {r}sin(θ + α) {'+' if k>0 else '-'} {abs(k)} となるので最大値は {max_str}。")

    # t = sinθ + cosθ による2次関数最大・最小 (d3)
    for a in [1, 2, -1]:
        for b in [2, -2, 4, -4]:
            # y = a sin 2θ + b(sinθ + cosθ) = a(t^2 - 1) + bt, t in [-√2, √2]
            # 頂点 t = -b/(2a) が [-1.414, 1.414] に入るのは |b/(2a)| <= 1 など
            if abs(b) > 2 * abs(a):
                continue
            # t = -b/(2a) で極値: a*(b^2/(4a^2) - 1) - b^2/(2a) = -b^2/(4a) - a
            ext = Fraction(-b * b, 4 * a) - a
            ends = [a * (2 - 1) + b * 0]  # 境界は無理数になるので a が正なら最小値・負なら最大値が頂点（整数/分数）になる！
            target_kind = "最小値" if a > 0 else "最大値"
            expr = fmt_poly([(a, "sin2θ"), (b, "(sinθ + cosθ)")])
            bb.add_write(uid, 3, f"θ がすべての実数を動くとき、関数 y = {expr} の{target_kind}を求めよ。", fmt_frac(ext),
                         f"t = sinθ + cosθ とおくと -√2 <= t <= √2 かつ sin2θ = t^2 - 1。y = {fmt_quad_expr(a, b, -a, 't')} より頂点 t = {fmt_frac(Fraction(-b, 2*a))} で{target_kind} {fmt_frac(ext)}。")

    # 三角方程式の解の個数・周期 (d1/d2)
    for k in [2, 3, 4, 5, 6]:
        p_frac = Fraction(2, k)
        ans = fmt_pi_frac(p_frac)
        bb.add_write(uid, 1, f"関数 y = sin({k}x - π/3) の周期を弧度法（π を用いて）で答えよ。", ans,
                     f"y = sin(kx + α) の周期は 2π/|k| なので 2π/{k} = {ans}。")
        bb.add_write(uid, 1, f"関数 y = tan({k}x) の周期を弧度法（π を用いて）で答えよ。", fmt_pi_frac(Fraction(1, k)),
                     f"y = tan(kx) の周期は π/|k| なので π/{k} = {fmt_pi_frac(Fraction(1, k))}。")

    # 三角方程式 0 <= θ < 2π での解の個数・和 (d2/d3)
    for rhs_str, n_sol, s_sum in [("1/2", 2, "π"), ("-1/2", 2, "3π"), ("√3/2", 2, "π"), ("-√2/2", 2, "3π")]:
        bb.add_write(uid, 2, f"0 <= θ < 2π のとき、方程式 sinθ = {rhs_str} のすべての解の和を π を用いて表せ。", s_sum,
                     f"sinθ = {rhs_str} の2つの解は単位円上で y 軸に関して対称（または π/2 対称・3π/2 対称）であり、和は {s_sum}。")
    for rhs_str, s_sum in [("1/2", "2π"), ("-1/2", "2π"), ("√3/2", "2π"), ("-√2/2", "2π")]:
        bb.add_write(uid, 2, f"0 <= θ < 2π のとき、方程式 cosθ = {rhs_str} のすべての解の和を π を用いて表せ。", s_sum,
                     f"cosθ = {rhs_str} の2つの解 α と 2π - α は x 軸に関して対称なので和は 2π。")

    # 積和・和積 (d3)
    bb.add_write(uid, 3, "積和の公式を用いて cos20° cos40° cos80° の値を既約分数で求めよ。", "1/8",
                 "sin20° を掛けて 2倍角を順に使うと sin20° cos20° cos40° cos80° = (1/8)sin160° = (1/8)sin20° より 1/8。")
    for a_deg, b_deg in [(75, 15), (105, 15), (75, 45), (105, 75)]:
        # sin a cos b = 1/2 (sin(a+b) + sin(a-b))
        # cos a cos b = 1/2 (cos(a+b) + cos(a-b))
        s_val = Fraction(round((math.sin(math.radians(a_deg + b_deg)) + math.sin(math.radians(a_deg - b_deg))) * 4), 8)
        # 厳密特殊角のみ使うため (a+b, a-b) が 0, 30, 90, 120, 150, 180 になるものを確認
        if (a_deg + b_deg) % 30 == 0 and (a_deg - b_deg) % 30 == 0:
            # sin(90)=1, sin(60)=√3/2, sin(30)=1/2, sin(120)=√3/2, sin(150)=1/2, sin(180)=0
            exact_sin = {30: Fraction(1, 2), 90: Fraction(1), 150: Fraction(1, 2), 180: Fraction(0)}
            if (a_deg + b_deg) in exact_sin and (a_deg - b_deg) in exact_sin:
                ans = (exact_sin[a_deg + b_deg] + exact_sin[a_deg - b_deg]) / 2
                bb.add_write(uid, 3, f"積和の公式を用いて sin{a_deg}° cos{b_deg}° の値を既約分数で求めよ。", fmt_frac(ans),
                             f"sinα cosβ = (1/2)(sin(α+β)+sin(α-β)) = (1/2)(sin{a_deg+b_deg}°+sin{a_deg-b_deg}°) = {fmt_frac(ans)}。")

    # ○× (d1/d2/d3)
    u4_ox = [
        (1, "1ラジアンはおよそ 57° であり、60° より小さい。", True, "180°/π ≈ 57.3° なので 60° より小さい。"),
        (1, "角 θ が第3象限の角であるとき、sinθ < 0 かつ cosθ < 0 である。", True, "第3象限では x 座標・y 座標ともに負なので sinθ < 0, cosθ < 0（tanθ > 0）。"),
        (1, "関数 y = sinθ は偶関数であり、sin(-θ) = sinθ が成り立つ。", False, "sin(-θ) = -sinθ であり、y = sinθ は奇関数である（偶関数は cosθ）。"),
        (1, "すべての実数 θ に対して cos(π - θ) = cosθ が成り立つ。", False, "正しくは cos(π - θ) = -cosθ。"),
        (1, "関数 y = 2sinθ の値域は -2 <= y <= 2 である。", True, "-1 <= sinθ <= 1 を 2 倍した範囲になる。"),
        (2, "すべての実数 α に対して cos2α = 2cos^2α - 1 が成り立つ。", True, "cos2α = cos^2α - sin^2α と sin^2α = 1 - cos^2α から直ちに導かれる。"),
        (2, "tan(π/2 + θ) はすべての θ について -tanθ に等しい。", False, "正しくは tan(π/2 + θ) = -1/tanθ である（θ ≠ nπ/2）。"),
        (2, "関数 y = sin(2x) のグラフは、y = sin x のグラフを x 軸方向に 2 倍に拡大したものである。", False, "x 軸方向に 1/2 倍に縮小したグラフである（周期が π になる）。"),
        (3, "3次方程式や三角方程式において、0 <= θ < 2π で sin2θ = 1/2 はちょうど 4 個の解をもつ。", True, "0 <= 2θ < 4π で 2 周するため、各周に 2 個ずつ計 4 個の解をもつ。"),
        (3, "任意の実数 θ に対して |sinθ| + |cosθ| の最小値は 1、最大値は √2 である。", True, "(|sinθ|+|cosθ|)^2 = 1 + |sin2θ| は 1 から 2 の値をとるため最小 1、最大 √2。"),
        (3, "sinα = sinβ ならば、α と β の差は必ず 2π の整数倍である。", False, "β = π - α の場合も sinα = sinβ が成り立つ。"),
    ]
    for d, st, ok, ex in u4_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # 追加の d1 特殊角値（選択/記述で充実）
    specials = [
        ("5π/6", "sin", "1/2"), ("5π/6", "cos", "-√3/2"), ("5π/6", "tan", "-1/√3"),
        ("3π/4", "sin", "√2/2"), ("3π/4", "cos", "-√2/2"), ("3π/4", "tan", "-1"),
        ("2π/3", "sin", "√3/2"), ("2π/3", "cos", "-1/2"), ("2π/3", "tan", "-√3"),
        ("4π/3", "sin", "-√3/2"), ("4π/3", "cos", "-1/2"), ("4π/3", "tan", "√3"),
        ("7π/6", "sin", "-1/2"), ("7π/6", "cos", "-√3/2"), ("7π/6", "tan", "1/√3"),
        ("7π/4", "sin", "-√2/2"), ("7π/4", "cos", "√2/2"), ("7π/4", "tan", "-1"),
        ("11π/6", "sin", "-1/2"), ("11π/6", "cos", "√3/2"), ("5π/3", "sin", "-√3/2"),
    ]
    pool_vals = ["1/2", "-1/2", "√2/2", "-√2/2", "√3/2", "-√3/2", "1", "-1", "√3", "-√3", "1/√3", "-1/√3"]
    for ang, fn_name, ans in specials:
        distr = [v for v in pool_vals if v != ans]
        bb.add_mc(uid, 1, f"{fn_name}({ang}) の値として正しいものはどれか。", ans, distr,
                  f"単位円上の角 {ang} の位置から {fn_name}({ang}) = {ans}。")

    # d2/d3 選択充実: 加法定理・2倍角・三角方程式・合成
    for deg_a, deg_b, op, ans in [
        (75, 0, "sin", "(√6 + √2)/4"),
        (75, 0, "cos", "(√6 - √2)/4"),
        (15, 0, "sin", "(√6 - √2)/4"),
        (15, 0, "cos", "(√6 + √2)/4"),
        (105, 0, "sin", "(√6 + √2)/4"),
        (105, 0, "cos", "(√2 - √6)/4"),
    ]:
        opts = ["(√6 + √2)/4", "(√6 - √2)/4", "(√2 - √6)/4", "(√6 + √3)/4", "-(√6 + √2)/4"]
        bb.add_mc(uid, 2, f"加法定理を用いて {op}({deg_a}°) を求めた値として正しいものはどれか。", ans, [o for o in opts if o != ans],
                  f"45° と 30°（または 60° と 45°）の和・差に加法定理を適用すると {ans}。")

    for a, b, c in [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)]:
        # tan 2α = 2 tanα / (1 - tan^2α) (0 < α < π/4 の鋭角: a < b)
        ta = Fraction(a, b)
        t2a = (2 * ta) / (1 - ta * ta)
        bb.add_mc(uid, 2, f"0 < α < π/4 で tanα = {fmt_frac(ta)} のとき、tan2α の値はどれか。", fmt_frac(t2a),
                  [fmt_frac(2 * ta), fmt_frac(-t2a), fmt_frac((2 * ta) / (1 + ta * ta))],
                  f"2倍角の公式 tan2α = 2tanα/(1 - tan^2α) = {fmt_frac(t2a)}。")

    for k in [2, 3, 4, 5, 6]:
        # 0 <= θ < 2π で sin(kθ) = 1/2 の解の個数 = 2k, cos(kθ) = -1 の解の個数 = k
        bb.add_mc(uid, 3, f"0 <= θ < 2π の範囲で、方程式 sin({k}θ) = 1/2 の実数解の個数はいくつか。", f"{2*k}個",
                  [f"{k}個", f"{k+1}個", f"{2*k-1}個"],
                  f"0 <= {k}θ < {2*k}π は {k} 周にあたり、1周ごとに2個ずつ解があるので合計 {2*k} 個。")
        bb.add_mc(uid, 3, f"0 <= θ < 2π の範囲で、方程式 cos({k}θ) = 1 の実数解の個数はいくつか。", f"{k}個",
                  [f"{2*k}個", f"{k+1}個", f"{k-1}個"],
                  f"{k}θ = 0, 2π, ..., {2*(k-1)}π に対応し、0 <= θ < 2π の範囲ではちょうど {k} 個。")

    for p, q, amp in [(1, "√3", "2"), ("√3", 1, "2"), (1, -1, "√2"), ("√3", -1, "2")]:
        expr = f"{p if p!=1 else ''}sinθ {'+' if not str(q).startswith('-') else '-'} {str(q).lstrip('-') if str(q).lstrip('-')!='1' else ''}cosθ"
        bb.add_mc(uid, 3, f"0 <= θ < 2π において、{expr} の最大値と最小値の組合せはどれか。", f"最大値 {amp}、最小値 -{amp}",
                  [f"最大値 {amp}、最小値 0", f"最大値 2、最小値 -2" if amp != "2" else "最大値 √2、最小値 -√2", f"最大値 {amp}+1、最小値 -{amp}-1"],
                  f"三角関数の合成により振幅が {amp} となるため、最大値 {amp}、最小値 -{amp}。")


# ============================================================
# math2-u5: 指数関数と対数関数
# ============================================================

def gen_u5(bb: BankBuilder) -> None:
    uid = "math2-u5"

    # 1) 指数計算・累乗根・指数方程式 (d1/d2/d3)
    for base in [2, 3, 5]:
        for e1, e2, e3 in [(3, -2, 4), (-1, 5, -2), (4, -3, 1), (2, 3, -4), (-2, 4, 1)]:
            tot = e1 + e2 - e3
            if abs(tot) > 4:
                continue
            val = Fraction(base**tot) if tot >= 0 else Fraction(1, base**(-tot))
            bb.add_write(uid, 1, f"{base}^({e1}) × {base}^({e2}) ÷ {base}^({e3}) の値を求めよ（分数可）。", fmt_frac(val),
                         f"指数法則より {base}^({e1} + ({e2}) - ({e3})) = {base}^({tot}) = {fmt_frac(val)}。")

    for base in [4, 8, 9, 16, 27, 32, 64, 81, 125]:
        for num, den in [(1, 2), (3, 2), (-1, 2), (1, 3), (2, 3), (-2, 3), (3, 4), (2, 5)]:
            # base^(num/den) が有理数になる組のみ
            r_int = round(base ** (1.0 / den))
            if r_int ** den != base:
                continue
            val = Fraction(r_int ** num) if num >= 0 else Fraction(1, r_int ** (-num))
            bb.add_write(uid, 1, f"{base}^({num}/{den}) の値を求めよ（分数可）。", fmt_frac(val),
                         f"{base} = {r_int}^{den} なので ({r_int}^{den})^({num}/{den}) = {r_int}^({num}) = {fmt_frac(val)}。")

    # a^x + a^(-x) 対称式 (d2)
    for k in [3, 4, 5, 6, 7]:
        v1 = k * k - 2
        v2 = k * k * k - 3 * k
        bb.add_write(uid, 2, f"2^x + 2^(-x) = {k} のとき、4^x + 4^(-x) の値を求めよ。", str(v1),
                     f"4^x + 4^(-x) = (2^x + 2^(-x))^2 - 2 = {k}^2 - 2 = {v1}。")
        bb.add_write(uid, 2, f"3^x + 3^(-x) = {k} のとき、27^x + 27^(-x) の値を求めよ。", str(v2),
                     f"27^x + 27^(-x) = (3^x + 3^(-x))^3 - 3(3^x + 3^(-x)) = {k}^3 - 3×{k} = {v2}。")

    # 指数方程式 a^(2x) - s a^x + p = 0 の解の和・積 (d2/d3)
    for base in [2, 3, 5]:
        for e1, e2 in [(0, 2), (1, 2), (1, 3), (-1, 2), (0, 3), (-1, 1)]:
            r1 = Fraction(base**e1) if e1 >= 0 else Fraction(1, base**(-e1))
            r2 = Fraction(base**e2) if e2 >= 0 else Fraction(1, base**(-e2))
            s = r1 + r2
            p = r1 * r2
            # 分母を払った表示にも対応、あるいは r1, r2 が整数のときは係数整数
            if s.denominator == 1 and p.denominator == 1:
                bb.add_write(uid, 2, f"指数方程式 {base}^(2x) - {s.numerator}×{base}^x + {p.numerator} = 0 の解の和を求めよ。", str(e1 + e2),
                             f"t = {base}^x (>0) とおくと (t - {r1.numerator})(t - {r2.numerator}) = 0 より x = {e1}, {e2}。和は {e1+e2}。")
            # 解を直接問う
            bb.add_write(uid, 3, f"指数方程式 {base}^(2x) - ({fmt_frac(s)})×{base}^x + ({fmt_frac(p)}) = 0 の2つの解のうち大きい方を求めよ。", str(max(e1, e2)),
                         f"{base}^x = {fmt_frac(r1)}, {fmt_frac(r2)} より x = {e1}, {e2}。大きい方は {max(e1, e2)}。")

    # 2) 対数の計算・底の変換・対数方程式/不等式 (d1/d2/d3)
    for base in [2, 3, 5, 10]:
        for e in [-3, -2, -1, 0, 1, 2, 3, 4]:
            arg = Fraction(base**e) if e >= 0 else Fraction(1, base**(-e))
            bb.add_write(uid, 1, f"log_{base}({fmt_frac(arg)}) の値を求めよ。", str(e),
                         f"{base}^({e}) = {fmt_frac(arg)} なので log_{base}({fmt_frac(arg)}) = {e}。")

    # 対数の加減計算 (d1/d2)
    for b in [2, 3, 5]:
        for p, q, k in [(3, 4, 6), (2, 9, 3), (6, 4, 3), (5, 8, 10), (12, 3, 9)]:
            # log_b(p) + log_b(q) - log_b(k) where p*q/k = b^m
            # Let's construct directly: m in [1, 2, 3]
            pass
    for b in [2, 3, 5]:
        for m in [1, 2, 3]:
            for k in [3, 5, 7, 6]:
                if k == b:
                    continue
                target = b ** m
                p = target * k
                bb.add_write(uid, 1, f"log_{b}({p}) - log_{b}({k}) の値を求めよ。", str(m),
                             f"log_{b}({p}/{k}) = log_{b}({target}) = {m}。")
                bb.add_write(uid, 2, f"2log_{b}({b*k}) - log_{b}({k*k}) の値を求めよ。", str(2),
                             f"log_{b}(({b*k})^2 / {k*k}) = log_{b}({b*b}) = 2。")

    # 底の変換公式による積 (d2/d3)
    for a, b, c, m in [(2, 3, 5, 3), (3, 5, 2, 4), (2, 7, 3, 2), (5, 2, 7, 3), (3, 2, 5, 5)]:
        # log_a(b) * log_b(c) * log_c(a^m) = m
        bb.add_write(uid, 2, f"log_{a}({b}) × log_{b}({c}) × log_{c}({a**m}) の値を求めよ。", str(m),
                     f"底の変換公式で底を揃えると (log {b}/log {a})×(log {c}/log {b})×({m} log {a}/log {c}) = {m}。")

    # 真数条件罠を含む対数方程式 (d2/d3)
    for a, b in [(1, 2), (2, 3), (3, 4), (1, 4), (2, 5)]:
        # log_2(x - a) + log_2(x - b) = k => (x-a)(x-b) = 2^k
        # 簡単な整数解 x = r > max(a, b) を選ぶ
        for r in [max(a, b) + 1, max(a, b) + 2, max(a, b) + 4]:
            prod = (r - a) * (r - b)
            # prod が 2^k か 3^k なら採用
            for base, kmax in [(2, 6), (3, 4)]:
                for k in range(1, kmax + 1):
                    if prod == base ** k:
                        bb.add_write(uid, 3, f"対数方程式 log_{base}(x - {a}) + log_{base}(x - {b}) = {k} を解け（解の数値のみ答えよ）。", str(r),
                                     f"真数条件 x > {max(a,b)} のもと (x-{a})(x-{b}) = {base}^{k} = {prod}。2次方程式の解のうち x > {max(a,b)} を満たすのは x = {r}。")

    # x^(log_a x) = ... 対数方程式 (d3)
    for a in [2, 3]:
        for e1, e2 in [(1, 2), (1, 3), (-1, 2), (2, 3)]:
            # (log_a x)^2 - (e1+e2)(log_a x) + e1*e2 = 0 -> x = a^e1, a^e2
            s = e1 + e2
            p = e1 * e2
            # a^((log_a x)^2) ... 即ち x^(log_a x) = a^(-p) * x^s
            rhs = f"{a}^({-p}) × x^{s}" if p != 0 else f"x^{s}"
            ans_prod = Fraction(a ** s)
            bb.add_write(uid, 3, f"方程式 x^(log_{a} x) = {rhs} のすべての解の積を求めよ。", fmt_frac(ans_prod),
                         f"両辺の底 {a} の対数をとると (log_{a} x)^2 - {s}log_{a} x + ({p}) = 0。log_{a} x = {e1}, {e2} より解の積は {a}^{s} = {fmt_frac(ans_prod)}。")

    # 3) 常用対数（桁数・小数第何位・最高位）(d2/d3)
    # log10(2) = 0.3010, log10(3) = 0.4771, log10(7) = 0.8451
    for base, logv in [(2, 0.3010), (3, 0.4771), (5, 0.6990), (6, 0.7781), (7, 0.8451)]:
        for n in [10, 15, 20, 25, 30, 40, 50]:
            val = n * logv
            digits = math.floor(val) + 1
            bb.add_write(uid, 2, f"log_10(2) = 0.3010, log_10(3) = 0.4771, log_10(7) = 0.8451 とするとき、{base}^{n} は何桁の整数か（数字のみ答えよ）。", str(digits),
                         f"log_10({base}^{n}) = {n}×{logv:.4f} = {val:.4f}。{digits-1} <= {val:.4f} < {digits} より {digits} 桁。")
            # 最高位の数字 (d3)
            frac_part = val - math.floor(val)
            # 10^frac_part の整数部分
            # 境界付近で誤差が出ないよう厳密チェック
            lead = int(10 ** frac_part)
            if abs(frac_part - math.log10(lead)) > 0.005 and abs(frac_part - math.log10(lead + 1)) > 0.005:
                bb.add_write(uid, 3, f"log_10(2) = 0.3010, log_10(3) = 0.4771, log_10(7) = 0.8451 とするとき、{base}^{n} の最高位の数字を求めよ。", str(lead),
                             f"log_10({base}^{n}) = {val:.4f} の小数部は {frac_part:.4f}。log_10({lead}) < {frac_part:.4f} < log_10({lead+1}) より最高位は {lead}。")

    for num, den, logv in [(1, 2, 0.3010), (1, 3, 0.4771), (2, 3, 0.3010 - 0.4771), (3, 5, 0.4771 - 0.6990)]:
        for n in [12, 18, 25, 35]:
            val = n * logv if num == 1 else n * logv
            if num == 1:
                val = -n * logv
            place = -math.floor(val)
            bb.add_write(uid, 3, f"log_10(2) = 0.3010, log_10(3) = 0.4771 とするとき、({num}/{den})^{n} は小数第何位に初めて 0 でない数字が現れるか（数字のみ答えよ）。", str(place),
                         f"log_10(({num}/{den})^{n}) = {val:.4f}。{-place} <= {val:.4f} < {-place+1} より小数第 {place} 位。")

    # 4) 対数関数の2次関数型最大最小 (d2/d3)
    for b in [2, 3]:
        for e1, e2 in [(0, 4), (0, 6), (1, 5), (-1, 3)]:
            # f(x) = (log_b x)^2 - (e1+e2) log_b x + c -> min at t = (e1+e2)/2
            t_mid = (e1 + e2) // 2
            c = t_mid * t_mid + 3
            min_v = 3
            max_v = max((e1 - t_mid)**2, (e2 - t_mid)**2) + 3
            lo_x = Fraction(b**e1) if e1 >= 0 else Fraction(1, b**(-e1))
            hi_x = b**e2
            bb.add_write(uid, 3, f"{fmt_frac(lo_x)} <= x <= {hi_x} のとき、関数 y = (log_{b} x)^2 - {e1+e2}log_{b} x + {c} の最小値を求めよ。", str(min_v),
                         f"t = log_{b} x とおくと {e1} <= t <= {e2}。y = (t - {t_mid})^2 + {min_v} より t = {t_mid}（x = {b**t_mid}）で最小値 {min_v}。")

    # 大小比較 (d2)
    comp_sets = [
        ("2^(1/2)", "3^(1/3)", "5^(1/6)", ["3^(1/3) < 5^(1/6) < 2^(1/2)", "5^(1/6) < 3^(1/3) < 2^(1/2)", "5^(1/6) < 2^(1/2) < 3^(1/3)", "2^(1/2) < 5^(1/6) < 3^(1/3)"], 2, "6乗して比較すると 2^3=8, 3^2=9, 5^1=5 より 5^(1/6) < 2^(1/2) < 3^(1/3)。"),
        ("log_2(5)", "log_4(20)", "2", ["2 < log_4(20) < log_2(5)", "log_4(20) < 2 < log_2(5)", "2 < log_2(5) < log_4(20)", "log_2(5) < log_4(20) < 2"], 0, "底を2に揃えると log_2(5), log_2(√20), log_2(4)。4 < √20 < 5 より 2 < log_4(20) < log_2(5)。"),
        ("log_{1/2}(3)", "log_{1/2}(5)", "-2", ["log_{1/2}(5) < -2 < log_{1/2}(3)", "-2 < log_{1/2}(5) < log_{1/2}(3)", "log_{1/2}(3) < log_{1/2}(5) < -2", "-2 < log_{1/2}(3) < log_{1/2}(5)"], 0, "-2 = log_{1/2}(4) で底 1/2 < 1 より真数が大きいほど小さい。よって log_{1/2}(5) < -2 < log_{1/2}(3)。"),
    ]
    for a, b, c, opts, idx, ex in comp_sets:
        bb.add_mc(uid, 2, f"3つの数 {a}, {b}, {c} を小さい順に並べたものはどれか。", opts[idx], [o for i, o in enumerate(opts) if i != idx], ex)

    # ○× (d1/d2/d3)
    u5_ox = [
        (1, "指数関数 y = (1/2)^x は x の値が増加すると y の値も増加する。", False, "底 1/2 が 0 < a < 1 なので単調減少関数である。"),
        (1, "指数関数 y = a^x（a > 0, a ≠ 1）において、任意の x に対して常に a^x > 0 が成り立つ。", True, "指数関数の値域は正の実数全体であり、x 軸より上側にある。"),
        (1, "対数 log_a M が定義されるためには、底について a > 0 かつ a ≠ 1、真数について M > 0 が必要である。", True, "底の条件と真数条件そのものである。"),
        (1, "log_2(x) + log_2(y) = log_2(x + y) が常に成り立つ。", False, "正しくは log_2(x) + log_2(y) = log_2(xy) である。"),
        (1, "対数関数 y = log_3 x のグラフは直線 x = 0（y 軸）を漸近線にもつ。", True, "x -> +0 のとき y -> -∞ となり、y 軸が漸近線になる。"),
        (1, "log_5(1) の値は 5 である。", False, "5^0 = 1 より log_5(1) = 0 である（一般に log_a(1) = 0）。"),
        (2, "対数不等式 log_{1/3} x > 2 を解くと、x > 1/9 である。", False, "底 1/3 < 1 なので不等号が逆転し、真数条件と合わせて 0 < x < 1/9 となる。"),
        (2, "すべての正の数 a, b（a ≠ 1, b ≠ 1）に対して、log_a b × log_b a = 1 が成り立つ。", True, "底の変換公式より (log b / log a)(log a / log b) = 1。"),
        (2, "関数 y = 3^x の逆関数は y = log_3 x であり、x = 1 のとき対数の値は 0 になる。", True, "底 3 の指数関数と対数関数は互いに逆関数で、log_3(1) = 0 を通る。"),
        (2, "すべての実数 x に対して 4^x = 2^(2x) が成り立つ。", True, "指数法則 (2^2)^x = 2^(2x) による。"),
        (3, "方程式 log_2(x^2) = 2 と方程式 2log_2 x = 2 は、実数の範囲でまったく同じ解をもつ。", False, "log_2(x^2) = 2 は x = ±2 が解だが、2log_2 x = 2 は真数条件 x > 0 より x = 2 のみが解。"),
        (3, "底が 0 < a < 1 のとき、指数関数 y = a^x は下に凸な減少関数である。", True, "a > 0, a ≠ 1 のどの底でも y = a^x は常に下に凸である。"),
        (3, "a > 1 のとき、すべての正の実数 x に対して a^x > x が成り立つとは限らない。", True, "例えば a = 1.1, x = 2 のとき 1.1^2 = 1.21 < 2 となる。"),
    ]
    for d, st, ok, ex in u5_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # 追加の指数・対数 d1 基本問題
    for a, b, c in [(2, 3, 6), (2, 5, 10), (3, 5, 15), (2, 7, 14), (3, 7, 21)]:
        # log_c a + log_c b = 1
        bb.add_write(uid, 1, f"log_{c}({a}) + log_{c}({b}) の値を求めよ。", "1",
                     f"log_{c}({a}×{b}) = log_{c}({c}) = 1。")
        bb.add_write(uid, 1, f"log_{c}({a*a}) + log_{c}({b*b}) の値を求めよ。", "2",
                     f"log_{c}({a*a*b*b}) = log_{c}({c}^2) = 2。")

    # d1/d2/d3 選択充実: 指数・対数のグラフ・変換・不等式・方程式
    for base, x_val in [(2, 3), (3, 2), (5, 2), (2, 5), (3, 4), (4, 3), (2, -2), (3, -1), (5, -1), (2, -3)]:
        y_val = Fraction(base**x_val) if x_val >= 0 else Fraction(1, base**(-x_val))
        bb.add_mc(uid, 1, f"log_{base}({fmt_frac(y_val)}) の値として正しいものはどれか。", str(x_val),
                  [str(-x_val) if x_val != 0 else "1", str(x_val + 1), str(x_val - 1)],
                  f"{base}^({x_val}) = {fmt_frac(y_val)} なので値は {x_val}。")

    for p, q in [(2, 3), (3, 5), (2, 5), (2, 7), (3, 7)]:
        # log_10(p) = a, log_10(q) = b のとき log_10(p^2 * q) = 2a + b
        bb.add_mc(uid, 2, f"log_10({p}) = a, log_10({q}) = b とするとき、log_10({p*p*q}) を a, b で表したものはどれか。", "2a + b",
                  ["a^2 + b", "a + 2b", "2ab"],
                  f"log_10({p}^2 × {q}) = 2log_10({p}) + log_10({q}) = 2a + b。")
        # log_p(p*q) = 1 + b/a
        bb.add_mc(uid, 2, f"log_10({p}) = a, log_10({q}) = b とするとき、log_{p}({p*q}) を a, b で表したものはどれか。", "(a + b)/a",
                  ["a + b", "b/a", "a/(a + b)"],
                  f"底の変換公式より log_10({p*q})/log_10({p}) = (a + b)/a。")

    for base_num, base_den in [(1, 2), (1, 3), (1, 5)]:
        for k in [1, 2, 3]:
            rhs = base_den ** k
            ans = f"0 < x < 1/{rhs}"
            bb.add_mc(uid, 3, f"対数不等式 log_{{1/{base_den}}}(x) > {k} の解として正しいものはどれか。", ans,
                      [f"x > 1/{rhs}", f"x > {rhs}", f"0 < x < {rhs}"],
                      f"底 1/{base_den} < 1 より不等号の向きが変わり x < (1/{base_den})^{k} = 1/{rhs}。真数条件 x > 0 と合わせて {ans}。")
            ans2 = f"x >= 1/{rhs}"
            bb.add_mc(uid, 3, f"対数不等式 log_{{1/{base_den}}}(x) <= {k} の解として正しいものはどれか。", ans2,
                      [f"0 < x <= 1/{rhs}", f"x <= {rhs}", f"0 < x <= {rhs}"],
                      f"底 1/{base_den} < 1 より x >= (1/{base_den})^{k} = 1/{rhs}（自動的に x > 0 も満たす）。")
    for k in [2, 3, 4, 5, 6]:
        # a^x + a^(-x) ではなく、log_2(x) + log_x(2) の最小値 (x > 1) = 2
        bb.add_mc(uid, 3, f"x > 1 のとき、{k}log_2(x) + {k}log_x(2) の最小値はどれか。", str(2 * k),
                  [str(k), str(k * k), str(4 * k)],
                  f"t = log_2(x) (> 0) とおくと log_x(2) = 1/t。相加・相乗平均より {k}(t + 1/t) >= {2*k}。")


# ============================================================
# math2-u6: 微分法と積分法
# ============================================================

def gen_u6(bb: BankBuilder) -> None:
    uid = "math2-u6"

    # 1) 微分係数・極限・接線 (d1/d2/d3)
    for a in [-2, -1, 1, 2, 3]:
        for c2, c1, c0 in [(1, -2, 3), (2, 1, -1), (1, 3, 2), (-1, 4, 1), (3, -2, 5)]:
            # f(x) = x^3 + c2 x^2 + c1 x + c0
            deriv = 3 * a * a + 2 * c2 * a + c1
            fx = fmt_cubic_expr(1, c2, c1, c0)
            bb.add_write(uid, 1, f"関数 f(x) = {fx} について、微分係数 f'({a}) を求めよ。", str(deriv),
                         f"f'(x) = {fmt_quad_expr(3, 2*c2, c1)} に x = {a} を代入すると f'({a}) = {deriv}。")
            # 接線の方程式 (d1/d2)
            fa = a**3 + c2 * a**2 + c1 * a + c0
            b_line = fa - deriv * a
            tan_eq = "y = " + fmt_lin_expr(deriv, b_line)
            bb.add_mc(uid, 2, f"曲線 y = {fx} 上の点 ({a}, {fa}) における接線の方程式はどれか。", tan_eq,
                      ["y = " + fmt_lin_expr(deriv, -b_line if b_line != 0 else 1),
                       "y = " + fmt_lin_expr(-deriv, fa + deriv * a),
                       "y = " + fmt_lin_expr(deriv + 1, fa - (deriv + 1) * a)],
                      f"傾きは f'({a}) = {deriv} なので y - ({fa}) = {deriv}(x - ({a})) すなわち {tan_eq}。")

    # 極限値 lim_{h->0} (f(a+ph) - f(a+qh)) / h = (p - q) f'(a) (d2)
    for p, q in [(2, -1), (3, 1), (1, -2), (4, -1), (2, -3)]:
        for fpa in [-3, -2, 2, 3, 4, 5]:
            ans = (p - q) * fpa
            bb.add_write(uid, 2, f"微分可能な関数 f(x) が f'(a) = {fpa} を満たすとき、極限 lim_{{h->0}} (f(a + {p}h) - f(a {'+' if q>0 else '-'} {abs(q)}h)) / h の値を求めよ。", str(ans),
                         f"分子を (f(a+{p}h)-f(a)) - (f(a{'+' if q>0 else '-'}{abs(q)}h)-f(a)) に分けて微分係数の定義を使うと ({p} - ({q}))f'(a) = {p-q}×{fpa} = {ans}。")

    # 2) 3次関数の極大・極小・区間最大最小 (d1/d2/d3)
    # f'(x) = 3a(x - p)(x - q) で p, q 同偶奇なら係数が整数
    for a in [1, -1, 2]:
        for p, q in [(-2, 0), (-1, 1), (0, 2), (-1, 3), (1, 3), (-2, 2), (0, 4)]:
            for c0 in [-3, 1, 5]:
                # f'(x) = 3a x^2 - 3a(p+q) x + 3apq
                # f(x) = a x^3 - (3a(p+q)/2) x^2 + 3apq x + c0
                if (3 * a * (p + q)) % 2 != 0:
                    continue
                c3 = a
                c2 = -(3 * a * (p + q)) // 2
                c1 = 3 * a * p * q
                fx = fmt_cubic_expr(c3, c2, c1, c0)
                fp = c3 * p**3 + c2 * p**2 + c1 * p + c0
                fq = c3 * q**3 + c2 * q**2 + c1 * q + c0
                if a > 0:
                    lmax, lmin = fp, fq
                    xmax, xmin = p, q
                else:
                    lmax, lmin = fq, fp
                    xmax, xmin = q, p
                bb.add_write(uid, 1, f"関数 f(x) = {fx} が極大となる x の値を求めよ。", str(xmax),
                             f"f'(x) = {fmt_quad_expr(3*c3, 2*c2, c1)} = 0 より x = {p}, {q}。増減表より x = {xmax} で極大。")
                bb.add_write(uid, 2, f"関数 f(x) = {fx} の極大値と極小値の和を求めよ。", str(lmax + lmin),
                             f"極大値は f({xmax}) = {lmax}、極小値は f({xmin}) = {lmin}。和は {lmax + lmin}。")
                bb.add_write(uid, 3, f"3次方程式 {fx} = k が異なる3つの実数解をもつとき、定数 k の値の範囲（a < k < b）における b - a の値を求めよ。", str(lmax - lmin),
                             f"極小値 {lmin} < k < 極大値 {lmax} のとき異なる3実数解をもつため、幅は {lmax} - ({lmin}) = {lmax - lmin}。")

    # 3) 不定積分・定積分 (d1/d2/d3)
    for a, b, c in [(3, -2, 1), (6, 4, -3), (3, 2, -5), (-3, 6, 2), (6, -2, 4)]:
        for lo, hi in [(0, 2), (-1, 1), (1, 3), (-2, 0), (-1, 2)]:
            # ∫(ax^2 + bx + c)dx = (a/3)x^3 + (b/2)x^2 + cx
            def F(x: int) -> Fraction:
                return Fraction(a, 3) * x**3 + Fraction(b, 2) * x**2 + c * x
            ans = F(hi) - F(lo)
            if ans.denominator == 1:
                expr = fmt_quad_expr(a, b, c)
                bb.add_write(uid, 1, f"定積分 ∫_{{{lo}}}^{{{hi}}} ({expr}) dx の値を求めよ。", str(ans.numerator),
                             f"原始関数 [{fmt_cubic_expr(Fraction(a,3), Fraction(b,2), c, 0)}]_{{{lo}}}^{{{hi}}} = {ans.numerator}。")

    # 偶関数・奇関数の対称区間積分 (d2)
    for k in range(2, 10):
        for a, c in [(3, 2), (6, -1), (3, 5), (-3, 4)]:
            # ∫_{-k}^{k} (5x^3 + a x^2 - 7x + c) dx = 2 ∫_0^k (a x^2 + c) dx
            val = 2 * (Fraction(a, 3) * k**3 + c * k)
            if val.denominator == 1:
                bb.add_write(uid, 2, f"定積分 ∫_{{-{k}}}^{{{k}}} (5x^3 {'+' if a>0 else '-'} {abs(a)}x^2 - 7x {'+' if c>0 else '-'} {abs(c)}) dx の値を求めよ。", str(val.numerator),
                             f"奇関数 5x^3 - 7x の [-{k}, {k}] 積分は 0。偶関数部分のみ 2∫_0^{k} ({fmt_quad_expr(a, 0, c)})dx = {val.numerator}。")

    # 積分方程式 f(x) = g(x) + ∫_0^1 f(t)dt (d2/d3)
    for p, q in [(3, 1), (6, -2), (3, 4), (-3, 5), (6, 1), (9, -3)]:
        # f(x) = px^2 + qx + A where A = ∫_0^1 (pt^2 + qt + A)dt = p/3 + q/2 + A -> 計算不可 (Aが消える)!
        # 係数を 2∫_0^1 f(t)dt にして A = 2(p/3 + q/2 + A) => -A = 2(p/3 + q/2) => A = -(2p/3 + q)
        A = -(Fraction(2 * p, 3) + q)
        if A.denominator == 1:
            bb.add_write(uid, 3, f"関数 f(x) が f(x) = {fmt_quad_expr(p, q, 0)} + 2∫_0^1 f(t)dt を満たすとき、定数項 ∫_0^1 f(t)dt の値を求めよ。", str(A.numerator // 2) if A.numerator % 2 == 0 else fmt_frac(A / 2),
                         f"A = ∫_0^1 f(t)dt とおくと f(x) = {fmt_quad_expr(p, q, 0)} + 2A。よって A = {fmt_frac(Fraction(p,3))} {'+' if q>=0 else '-'} {fmt_frac(Fraction(abs(q),2))} + 2A より A = {fmt_frac(-Fraction(p,3)-Fraction(q,2))}。")

    # 絶対値を含む定積分 ∫_0^b |x^2 - ax| dx (d3)
    for a, b in [(2, 3), (2, 4), (3, 4), (1, 3), (3, 5)]:
        # [0, a] では -(x^2 - ax) -> a^3 / 6
        # [a, b] では x^2 - ax -> (b^3/3 - a*b^2/2) - (a^3/3 - a^3/2) = b^3/3 - a*b^2/2 + a^3/6
        part1 = Fraction(a**3, 6)
        part2 = Fraction(b**3, 3) - Fraction(a * b**2, 2) + Fraction(a**3, 6)
        ans = part1 + part2
        bb.add_write(uid, 3, f"定積分 ∫_0^{b} |x^2 - {a}x| dx の値を求めよ（既約分数または整数）。", fmt_frac(ans),
                     f"0 <= x <= {a} で -(x^2-{a}x)、{a} <= x <= {b} で x^2-{a}x となるため、区間を分けて積分すると {fmt_frac(part1)} + {fmt_frac(part2)} = {fmt_frac(ans)}。")

    # 4) 面積公式 (1/6, 1/12) (d1/d2/d3)
    for alpha, beta in [(-1, 2), (-2, 3), (1, 4), (0, 3), (-3, 1), (-1, 5), (2, 5)]:
        for a in [1, 2, 3]:
            area = Fraction(a * (beta - alpha)**3, 6)
            # a(x-alpha)(x-beta) = ax^2 - a(alpha+beta)x + a*alpha*beta
            quad = fmt_quad_expr(a, -a * (alpha + beta), a * alpha * beta)
            bb.add_write(uid, 1, f"放物線 y = {quad} と x 軸で囲まれた図形の面積を求めよ（既約分数または整数）。", fmt_frac(area),
                         f"交点は x = {alpha}, {beta}。1/6 公式より S = {a}×({beta}-({alpha}))^3 / 6 = {fmt_frac(area)}。")

    # 2放物線間の面積 (d2)
    for alpha, beta in [(-1, 3), (0, 4), (-2, 2), (1, 3), (-1, 5)]:
        # y = x^2 + px + q と y = -x^2 + rx + s で差が 2(x-alpha)(x-beta)
        area = Fraction(2 * (beta - alpha)**3, 6)
        b1, c1 = -(alpha + beta), alpha * beta
        p1 = fmt_quad_expr(1, b1, c1)
        p2 = fmt_quad_expr(-1, -b1, -c1)
        bb.add_write(uid, 2, f"2つの放物線 y = {p1} と y = {p2} で囲まれた図形の面積を求めよ（既約分数または整数）。", fmt_frac(area),
                     f"交点は x = {alpha}, {beta}。差が 2(x-{alpha})(x-{beta}) なので 1/6 公式より S = 2({beta}-({alpha}))^3/6 = {fmt_frac(area)}。")

    # 3次曲線と接線で囲まれた面積 (1/12公式) (d3)
    for a in [1, 2]:
        for t in [-1, 1, 2, -2]:
            # y = ax^3 の x = t における接線: 接点 t, 他交点 -2t => |t - (-2t)| = 3|t|
            area = Fraction(a * (3 * abs(t))**4, 12)
            m = 3 * a * t * t
            c = -2 * a * t * t * t
            bb.add_write(uid, 3, f"3次曲線 y = {a if a>1 else ''}x^3 とその上の点 ({t}, {a*t**3}) における接線とで囲まれた図形の面積を求めよ（既約分数または整数）。", fmt_frac(area),
                         f"接線との他の交点は x = {-2*t}。1/12 公式 S = |{a}|/12 × ({t} - ({-2*t}))^4 = {fmt_frac(area)}。")

    # 放物線と2接線の面積 (a/12 (β-α)^3) (d3)
    for a in [1, 2, 3]:
        for alpha, beta in [(0, 2), (-1, 3), (1, 5), (-2, 4), (0, 4)]:
            area = Fraction(a * (beta - alpha)**3, 12)
            bb.add_write(uid, 3, f"放物線 y = {a if a>1 else ''}x^2 上の2点 x = {alpha}, x = {beta} における2本の接線と放物線で囲まれた図形の面積を求めよ（既約分数または整数）。", fmt_frac(area),
                         f"放物線と2本の接線で囲まれた面積は |a|/12 × (β - α)^3 = {a}/12 × ({beta}-({alpha}))^3 = {fmt_frac(area)}。")

    # ○× (d1/d2/d3)
    u6_ox = [
        (1, "定数関数の導関数は 0 である。", True, "f(x) = c の変化率は常に 0 なので f'(x) = 0。"),
        (1, "関数 f(x) が x = a で極値をとるとき、f'(a) = 0 ならば必ず x = a で極値をとる。", False, "逆は成り立たない。例: f(x) = x^3 は f'(0) = 0 だが x = 0 で極値をとらない。"),
        (1, "∫ (3x^2 + 2) dx = x^3 + 2x + C（C は積分定数）である。", True, "右辺を微分すると 3x^2 + 2 になる。"),
        (1, "定積分 ∫_a^b f(x) dx は、積分の上端と下端を入れ替えると符号が反転する。", True, "∫_a^b f(x)dx = -∫_b^a f(x)dx が成り立つ。"),
        (1, "∫_a^a f(x) dx の値は、f(x) に関わらず常に 0 である。", True, "F(a) - F(a) = 0 となる。"),
        (2, "3次関数 y = ax^3 + bx^2 + cx + d（a ≠ 0）が極値をもたないための必要十分条件は b^2 - 3ac <= 0 である。", True, "導関数 3ax^2 + 2bx + c の判別式 D/4 = b^2 - 3ac <= 0 なら符号変化しない。"),
        (2, "f(x) が奇関数のとき、定積分 ∫_{-a}^a f(x) dx = 0 である。", True, "原点対称なグラフの [-a, a] の定積分は正負が打ち消し合い 0 になる。"),
        (2, "d/dx ∫_1^x (t^2 + 3t) dt = x^2 + 3x である。", True, "微分積分の基本定理より被積分関数の変数 t を x に置き換えた式になる。"),
        (3, "3次関数のグラフは、極値をもつとき、極大点と極小点の中点（変曲点）に関して対称である。", True, "3次関数は常に変曲点に関して点対称である。"),
        (3, "4次関数 y = x^4 + ax^3 + bx^2 + cx + d は必ず極大値と極小値の両方をもつ。", False, "例えば y = x^4 は極小値のみをもち、極大値をもたない。"),
        (3, "曲線 y = f(x) と x 軸の間の面積は、区間 [a, b] で常に ∫_a^b f(x) dx で表される。", False, "f(x) < 0 となる部分を含む場合は ∫_a^b |f(x)| dx とする必要がある。"),
    ]
    for d, st, ok, ex in u6_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # 追加の d1 導関数・不定積分選択問題（充実）
    for a, b, c in [(2, -3, 1), (4, 5, -2), (3, -1, 7), (5, 2, -4), (-2, 3, 6), (1, -5, 8), (6, -4, 3), (-3, -2, 1)]:
        fx = fmt_quad_expr(a, b, c)
        dfx = fmt_lin_expr(2 * a, b)
        bb.add_mc(uid, 1, f"関数 f(x) = {fx} の導関数 f'(x) はどれか。", dfx,
                  [fmt_lin_expr(a, b), fmt_lin_expr(2 * a, -b if b != 0 else 1), fmt_quad_expr(a, b, 0)],
                  f"(x^n)' = nx^(n-1) より f'(x) = {dfx}。")
        if a % 3 == 0 or b % 2 == 0:
            pass
    for c3, c2, c1 in [(3, 2, -1), (6, -4, 3), (9, 6, -5), (12, -2, 4), (-3, 8, 2), (6, 2, 7)]:
        # 不定積分 ∫(c3 x^2 + c2 x + c1) dx
        fx = fmt_quad_expr(c3, c2, c1)
        ans = fmt_cubic_expr(c3 // 3, c2 // 2, c1, 0) + " + C"
        bb.add_mc(uid, 1, f"不定積分 ∫ ({fx}) dx を求めたものはどれか（C は積分定数）。", ans,
                  [fmt_cubic_expr(c3, c2, c1, 0) + " + C",
                   fmt_cubic_expr(c3 // 3, c2, c1, 0) + " + C",
                   fmt_cubic_expr(c3 // 3, c2 // 2, -c1, 0) + " + C"],
                  f"各項を積分して {ans}。")

    # d3 選択充実: 極値条件、接線本数、共通接線、面積比
    for a in [1, 2, 3]:
        for c in [1, 2, 3, 4]:
            # f(x) = a x^3 + k x^2 + 3a c^2 x が極値をもたない k の範囲: D/4 = k^2 - 9 a^2 c^2 <= 0 => |k| <= 3ac
            bound = 3 * a * c
            ans = f"-{bound} <= k <= {bound}"
            bb.add_mc(uid, 3, f"3次関数 f(x) = {a if a>1 else ''}x^3 + kx^2 + {3*a*c*c}x が極値をもたないための定数 k の範囲はどれか。", ans,
                      [f"k < -{bound} または {bound} < k", f"-{bound} < k < {bound}", f"-{bound*2} <= k <= {bound*2}"],
                      f"f'(x) = {3*a}x^2 + 2kx + {3*a*c*c} の判別式 D/4 = k^2 - {bound*bound} <= 0 より {ans}。")

    for p in [1, 2, 3, 4]:
        # y = x^2 と y = -x^2 + 2px - 2p^2 の共通接線等、あるいは面積2等分 y = mx
        # y = x(2p - x) と x 軸の面積 S = 4p^3/3. 直線 y = mx (0<m<2p) が面積を2等分する -> (2p-m)^3 = (2p)^3 / 2 => 2p - m = 2p / 2^(1/3)
        # または y = 4x - x^2 と y = kx が面積2等分 -> (4-k)^3 = 4^3 / 2 = 32
        pass
    for k in [2, 4, 6, 8, 10]:
        # 放物線 y = x^2 と直線 y = k で囲まれた面積 S = 2 * ∫_0^{√k} (k - x^2)dx = 4 k^(3/2) / 3
        # y = c が面積を2等分 => c^(3/2) = k^(3/2)/2 => c = k / 2^(2/3) = k / 4^(1/3)
        ans = f"{k} / 4^(1/3)"
        bb.add_mc(uid, 3, f"放物線 y = x^2 と直線 y = {k} で囲まれた図形の面積を、直線 y = c (0 < c < {k}) が2等分するとき、c の値はどれか。", ans,
                  [f"{k}/2", f"{k} / 2^(1/3)", f"{k}/√2"],
                  f"面積が y^(3/2) に比例するため c^(3/2) = (1/2)×{k}^(3/2)。両辺を 2/3 乗すると c = {ans}。")

    for a in [1, 2, 3, 4]:
        # 曲線 y = x^3 - a x^2 上の点 (0, 0) 以外の点から引ける接線の本数や極値差
        # 放物線 y = a x^2 とその上の2点 x=0, x=2 での接線交点の x 座標 = 1、y 座標 = 0
        # 3次曲線 y = x^3 - 3a x の極大値・極小値の積など
        pass
    for m in [1, 2, 3, 4, 5]:
        # 3次曲線 y = x^3 - 3 m^2 x の極大値 = 2 m^3, 極小値 = -2 m^3
        # 極大点 (-m, 2m^3) と極小点 (m, -2m^3) を結ぶ直線が必ず通る点 (0, 0) ではなく傾き -2m^2
        slope = -2 * m * m
        bb.add_mc(uid, 3, f"3次関数 f(x) = x^3 - {3*m*m}x の極大点と極小点を結ぶ直線の傾きはどれか。", str(slope),
                  [str(-slope), str(-3 * m * m), str(-m * m)],
                  f"極大点 ({-m}, {2*m**3})、極小点 ({m}, {-2*m**3}) より傾きは ({-2*m**3} - {2*m**3})/({m} - ({-m})) = {slope}。")


def generate_bank_math2() -> list[dict]:
    bb = BankBuilder("math2", seed=202612062)
    gen_u1(bb)
    gen_u2(bb)
    gen_u3(bb)
    gen_u4(bb)
    gen_u5(bb)
    gen_u6(bb)
    return bb.finalize(UNIT_TARGETS, "bk-math2")


def main() -> None:
    questions = generate_bank_math2()
    out_path = ROOT / "data" / "questions_bank_math2.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump({"questions": questions}, f, ensure_ascii=False, indent=2)
    diff_cnt = Counter(q["difficulty"] for q in questions)
    unit_cnt = Counter(q["unitId"] for q in questions)
    type_cnt = Counter(q["type"] for q in questions)
    print(f"wrote {len(questions)} questions to {out_path}")
    print("  diff:", dict(sorted(diff_cnt.items())))
    print("  unit:", dict(sorted(unit_cnt.items())))
    print("  type:", dict(sorted(type_cnt.items())))


if __name__ == "__main__":
    main()
