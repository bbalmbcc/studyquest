"""数学B（mathB）大規模問題バンクジェネレータ（801問）。

既存 199問（d1=43, d2=113, d3=43）と合算して
合計 1,000問（d1=334, d2=333, d3=333）となるように
801問（d1=291, d2=220, d3=290）を生成し、`data/questions_bank_mathB.json` に出力する。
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

# 単元ごとの追加問題数目標 (d1, d2, d3) -> 合計 (291, 220, 290) = 801
UNIT_TARGETS: dict[str, tuple[int, int, int]] = {
    "mathB-u1": (143, 113, 144),  # 400 (既存 100 -> 計 500)
    "mathB-u2": (148, 107, 146),  # 401 (既存 99 -> 計 500)
}


def norm_q_text(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def load_existing_questions(subject_id: str) -> tuple[set[str], list[tuple[str, str, str]]]:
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


def fmt_dec(val: Fraction, places: int = 4) -> str:
    """有限小数を末尾の余分な0を落として整形する。"""
    f = float(val)
    s = f"{f:.{places}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class BankBuilder:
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
        selected: list[dict] = []
        for uid, (n1, n2, n3) in targets.items():
            for d, need in [(1, n1), (2, n2), (3, n3)]:
                pool = self.pools[(uid, d)]
                if len(pool) < need:
                    raise RuntimeError(f"問題数不足: {uid} d={d} need={need} got={len(pool)}")
                ox_true = [x for x in pool if x["type"] == "○×" and x["answer"] == "○"]
                ox_false = [x for x in pool if x["type"] == "○×" and x["answer"] == "×"]
                others = [x for x in pool if x["type"] != "○×"]
                self.rng.shuffle(ox_true)
                self.rng.shuffle(ox_false)
                self.rng.shuffle(others)

                max_ox_pair = min(len(ox_true), len(ox_false), max(4, need // 12))
                chosen = ox_true[:max_ox_pair] + ox_false[:max_ox_pair]
                rem_need = need - len(chosen)

                mc_pool = [x for x in others if x["type"] == "選択"]
                wr_pool = [x for x in others if x["type"] == "記述"]
                self.rng.shuffle(mc_pool)
                self.rng.shuffle(wr_pool)

                target_mc = min(len(mc_pool), (rem_need * 44) // 100)
                chosen_mc = mc_pool[:target_mc]
                rem_wr = rem_need - len(chosen_mc)
                if len(wr_pool) >= rem_wr:
                    chosen_wr = wr_pool[:rem_wr]
                else:
                    chosen_wr = wr_pool
                    chosen_mc.extend(mc_pool[target_mc: target_mc + (rem_wr - len(chosen_wr))])
                chosen.extend(chosen_mc)
                chosen.extend(chosen_wr)

                if len(chosen) < need:
                    leftover_ox = ox_true[max_ox_pair:] + ox_false[max_ox_pair:]
                    self.rng.shuffle(leftover_ox)
                    chosen.extend(leftover_ox[: need - len(chosen)])

                if len(chosen) != need:
                    raise RuntimeError(f"抽出数不一致: {uid} d={d} need={need} got={len(chosen)}")
                selected.extend(chosen)

        mc_items = [q for q in selected if q["type"] == "選択"]
        positions = [i % 4 for i in range(len(mc_items))]
        self.rng.shuffle(positions)
        for q, pos in zip(mc_items, positions):
            picks = q.pop("_picks")
            self.rng.shuffle(picks)
            q["choices"] = picks[:pos] + [q["answer"]] + picks[pos:]

        selected.sort(key=lambda x: (x["unitId"], x["difficulty"], x["type"]))
        for idx, item in enumerate(selected, start=1):
            item["id"] = f"{prefix}-{idx:04d}"
        return selected


# ============================================================
# mathB-u1: 数列 (400問: d1=143, d2=113, d3=144)
# ============================================================

def gen_u1(bb: BankBuilder) -> None:
    uid = "mathB-u1"

    # 1) 等差数列: 2項から一般項・他の項・和を求める (d1)
    for p, q, t in [(3, 8, 12), (2, 7, 15), (4, 9, 14), (3, 10, 20), (5, 11, 18)]:
        for d in [-4, -3, 2, 3, 5, 6]:
            for a1 in [-7, -2, 1, 4, 9]:
                ap = a1 + (p - 1) * d
                aq = a1 + (q - 1) * d
                at = a1 + (t - 1) * d
                bb.add_write(uid, 1, f"等差数列 {{a_n}} において a_{p} = {ap}, a_{q} = {aq} のとき、第 {t} 項 a_{t} を求めよ。", str(at),
                             f"公差 d = ({aq} - ({ap}))/({q} - {p}) = {d}、初項 a_1 = {a1}。よって a_{t} = {a1} + {t-1}×({d}) = {at}。")
                if abs(a1) <= 4 and abs(d) <= 5:
                    gen_term = fmt_poly([(d, "n"), (a1 - d, "")])
                    bb.add_mc(uid, 1, f"a_{p} = {ap}, a_{q} = {aq} を満たす等差数列 {{a_n}} の一般項 a_n はどれか。", gen_term,
                              [fmt_poly([(d, "n"), (a1, "")]), fmt_poly([(-d, "n"), (a1 + d, "")]), fmt_poly([(d + 1, "n"), (a1 - d, "")])],
                              f"公差 {d}, 初項 {a1} より a_n = {a1} + (n - 1)({d}) = {gen_term}。")

    # 等差中項・等比中項 (d1)
    for a in [-8, -5, -2, 3, 6, 9, 12]:
        for b in [4, 7, 10, 13, 18]:
            if (a + b) % 2 == 0 and a != b:
                mid = (a + b) // 2
                bb.add_write(uid, 1, f"3つの数 {a}, x, {b} がこの順に等差数列をなすとき、x の値を求めよ。", str(mid),
                             f"等差中項の性質 2x = {a} + {b} より x = {mid}。")
    for a, r in [(2, 3), (3, 2), (2, -3), (4, 3), (3, 4), (5, 2), (2, 5), (-3, 2), (1, 6), (4, -2)]:
        c = a * r * r
        b = a * r
        bb.add_mc(uid, 1, f"3つの数 {a}, x, {c} がこの順に等比数列をなすとき、x の値として正しいものはどれか（2通りある場合は正負の組）。", f"±{abs(b)}",
                  [str(abs(b)), str(-abs(b)), f"±{abs(b) + 2}"],
                  f"等比中項の性質 x^2 = ({a})×({c}) = {b*b} より x = ±{abs(b)}。")

    # 倍数の和・奇数/偶数の和 (d1/d2)
    for m in [3, 4, 5, 6, 7]:
        for limit in [50, 80, 100, 120, 150]:
            cnt = limit // m
            s_val = cnt * (m + cnt * m) // 2
            bb.add_write(uid, 1, f"1 から {limit} までの自然数のうち、{m} の倍数の総和を求めよ。", str(s_val),
                         f"最小 {m}、最大 {cnt*m}、項数 {cnt} の等差数列の和より {cnt}×({m}+{cnt*m})/2 = {s_val}。")

    # 和が最大になる等差数列 (d2)
    for a1 in [35, 43, 50, 62, 74, 85]:
        for d in [-3, -4, -5, -6, -7]:
            if (a1 % abs(d)) == 0:
                continue  # 0 ちょうどの項を除外し一意にする
            k = a1 // (-d) + 1  # a_k > 0 かつ a_{k+1} < 0
            ak = a1 + (k - 1) * d
            smax = k * (a1 + ak) // 2
            bb.add_write(uid, 2, f"初項 {a1}、公差 {d} の等差数列 {{a_n}} について、初項から第 n 項までの和 S_n が最大となるときの n の値を求めよ。", str(k),
                         f"a_n = {a1} + (n-1)({d}) > 0 を解くと n < {Fraction(a1, -d) + 1:.2f}。最後の正の項は第 {k} 項なので n = {k} で最大。")
            bb.add_write(uid, 2, f"初項 {a1}、公差 {d} の等差数列 {{a_n}} について、初項から第 n 項までの和 S_n の最大値を求めよ。", str(smax),
                         f"第 {k} 項（a_{k} = {ak}）までが正であるため、S_{k} = {k}×({a1}+{ak})/2 = {smax}。")

    # 2つの等差数列の共通項 (d3)
    for d1, b1, d2, b2 in [(3, 2, 4, 1), (3, 1, 5, 4), (4, 3, 5, 2), (2, 1, 7, 3), (3, 2, 7, 5), (4, 1, 6, 3), (5, 3, 6, 2)]:
        # a_n = b1 + (n-1)*d1, c_m = b2 + (m-1)*d2 (lcm(d1, d2) の公差)
        lcm = math.lcm(d1, d2)
        first_c = None
        for x in range(max(b1, b2), max(b1, b2) + lcm + 1):
            if (x - b1) % d1 == 0 and (x - b2) % d2 == 0:
                first_c = x
                break
        if first_c is None:
            continue
        for k in [5, 8, 10, 12]:
            ans = first_c + (k - 1) * lcm
            bb.add_write(uid, 3, f"2つの等差数列 {{a_n}}: {b1}, {b1+d1}, {b1+2*d1}, … と {{b_n}}: {b2}, {b2+d2}, {b2+2*d2}, … に共通して現れる数を小さい順に並べた数列の第 {k} 項を求めよ。", str(ans),
                         f"最小の共通項は {first_c}、公差は lcm({d1}, {d2}) = {lcm}。よって第 {k} 項は {first_c} + {k-1}×{lcm} = {ans}。")

    # p でも q でも割り切れない数の和 (d3)
    for p, q in [(2, 3), (2, 5), (3, 5), (3, 4), (4, 5)]:
        for lo, hi in [(1, 100), (1, 120), (101, 200), (1, 150)]:
            ans = sum(x for x in range(lo, hi + 1) if x % p != 0 and x % q != 0)
            bb.add_write(uid, 3, f"{lo} から {hi} までの自然数のうち、{p} でも {q} でも割り切れない数の総和を求めよ。", str(ans),
                         f"全体の和から「{p} の倍数の和」と「{q} の倍数の和」を引き、「{math.lcm(p,q)} の倍数の和」を足すと {ans}。")

    # 2) 等比数列: 一般項・S_n, S_2n, S_3n・等比和の最小n (d1/d2/d3)
    for a in [1, 2, 3, -2]:
        for r in [2, 3, -2, -3]:
            for n in [4, 5, 6]:
                if abs(a * (r**n)) > 2000:
                    continue
                sn = a * (r**n - 1) // (r - 1)
                bb.add_write(uid, 1, f"初項 {a}、公比 {r} の等比数列の初項から第 {n} 項までの和を求めよ。", str(sn),
                             f"等比数列の和の公式 S_{n} = {a}(({r})^{n} - 1)/({r} - 1) = {sn}。")

    # S_n = A, S_{2n} = B のとき S_{3n} (d2/d3)
    for n in [4, 5, 6, 8, 10]:
        for rn in [2, 3, 4, -2]:
            # S_n = 1 とスケールするか S_n = s1 を与える
            for s1 in [3, 5, 6, 10, 12]:
                # S_{2n} - S_n = S_n * r^n, S_{3n} - S_{2n} = S_n * r^{2n}
                s2 = s1 * (1 + rn)
                s3 = s1 * (1 + rn + rn * rn)
                if s2 == s1 or s2 == 0:
                    continue
                bb.add_write(uid, 3, f"等比数列 {{a_n}} の初項から第 n 項までの和を S_n とする。S_{n} = {s1}, S_{2*n} = {s2} のとき、S_{3*n} の値を求めよ。", str(s3),
                             f"S_{n}, S_{2*n}-S_{n}, S_{3*n}-S_{2*n} は等比数列をなす。{s1}, {s2-s1} より公比 {rn}、次の差は {(s2-s1)*rn}。よって S_{3*n} = {s2} + {(s2-s1)*rn} = {s3}。")

    # 2項から公比を定める等比数列 (d1/d2)
    for p, q in [(2, 5), (3, 6), (2, 6), (1, 4), (3, 7)]:
        for r in [2, 3, -2, Fraction(1, 2)]:
            for a1 in [1, 2, 3, 4, 8, 16]:
                ap = a1 * (r ** (p - 1))
                aq = a1 * (r ** (q - 1))
                if isinstance(ap, Fraction) and ap.denominator != 1:
                    continue
                if isinstance(aq, Fraction) and aq.denominator != 1:
                    continue
                if r == -2 and (q - p) % 2 == 0:
                    continue
                t = q + 1
                at = a1 * (r ** (t - 1))
                if isinstance(at, Fraction) and at.denominator != 1:
                    continue
                bb.add_write(uid, 2, f"実数からなる等比数列 {{a_n}} において a_{p} = {ap}, a_{q} = {aq} のとき、第 {t} 項 a_{t} を求めよ。", str(at),
                             f"r^{q-p} = {aq}/{ap} = {r**(q-p)} より公比 r = {r}。よって a_{t} = a_{q}×r = {at}。")

    # 3) Σ計算・部分分数・有理化和・(等差)×(等比) (d1/d2/d3)
    for n in [4, 5, 6, 7, 8, 9, 10]:
        for a, b in [(2, 1), (3, -2), (-2, 5), (4, 3), (1, -3), (5, -4)]:
            s_val = sum(a * k + b for k in range(1, n + 1))
            expr = fmt_poly([(a, "k"), (b, "")])
            bb.add_write(uid, 1, f"Σ_{{k=1}}^{{{n}}} ({expr}) の値を求めよ。", str(s_val),
                         f"等差数列の和または Σ 公式を用いて {a}×{n}({n+1})/2 + ({b})×{n} = {s_val}。")
        for a, b in [(1, 1), (1, -1), (2, 1), (1, 2), (3, -2)]:
            s2 = sum(a * k * k + b * k for k in range(1, n + 1))
            expr = fmt_poly([(a, "k^2"), (b, "k")])
            bb.add_write(uid, 1, f"Σ_{{k=1}}^{{{n}}} ({expr}) の値を求めよ。", str(s2),
                         f"Σk^2 = {n}({n+1})({2*n+1})/6, Σk = {n}({n+1})/2 を代入すると {s2}。")

    # 下端が 1 でない Σ (d1/d2)
    for lo, hi in [(3, 10), (4, 12), (5, 15), (3, 12), (6, 14)]:
        for a, b in [(2, -1), (1, 3), (3, 1)]:
            val = sum(a * k + b for k in range(lo, hi + 1))
            expr = fmt_poly([(a, "k"), (b, "")])
            bb.add_write(uid, 1, f"Σ_{{k={lo}}}^{{{hi}}} ({expr}) の値を求めよ。", str(val),
                         f"k={lo} から {hi} までの和は Σ_{{k=1}}^{{{hi}}} - Σ_{{k=1}}^{{{lo-1}}} で求められ、値は {val}。")

    # Σ_{k=1}^n k(k+a) の一般式 (d2 選択)
    for a in [1, 2, 3, -1, -2]:
        # n(n+1)(2n+1+3a)/6
        c_lin = 1 + 3 * a
        if c_lin % 2 == 0:
            c_lin2 = c_lin // 2
            ans = f"n(n + 1)(n {'+' if c_lin2>=0 else '-'} {abs(c_lin2)}) / 3" if c_lin2 != 0 else "n^2(n + 1) / 3"
            w1 = f"n(n + 1)(n {'-' if c_lin2>=0 else '+'} {abs(c_lin2) if c_lin2!=0 else 1}) / 3"
            w2 = f"n(n + 1)(2n {'+' if c_lin>=0 else '-'} {abs(c_lin)}) / 3"
            w3 = f"n(n - 1)(n {'+' if c_lin2>=0 else '-'} {abs(c_lin2) if c_lin2!=0 else 1}) / 3"
        else:
            ans = f"n(n + 1)(2n {'+' if c_lin>=0 else '-'} {abs(c_lin)}) / 6"
            w1 = f"n(n + 1)(2n {'-' if c_lin>=0 else '+'} {abs(c_lin)}) / 6"
            w2 = f"n(n - 1)(2n {'+' if c_lin>=0 else '-'} {abs(c_lin)}) / 6"
            w3 = f"n(n + 1)(2n {'+' if c_lin>=0 else '-'} {abs(c_lin)}) / 3"
        expr = f"k(k {'+' if a>0 else '-'} {abs(a)})"
        bb.add_mc(uid, 2, f"和 Σ_{{k=1}}^n {expr} を n の式で表したものはどれか。", ans, [w1, w2, w3],
                  f"Σk^2 + ({a})Σk = n(n+1)(2n+1)/6 + ({a})n(n+1)/2 を因数分解すると {ans}。")

    # 有理化を用いる和 Σ_{k=1}^n 1/(√(k+1) + √k) = √(n+1) - 1 (d2/d3)
    for m in [3, 8, 15, 24, 35, 48, 63, 80, 99, 120]:
        ans = math.isqrt(m + 1) - 1
        bb.add_write(uid, 2, f"和 Σ_{{k=1}}^{{{m}}} 1 / (√(k + 1) + √k) の値を求めよ。", str(ans),
                     f"分母を有理化すると √(k+1) - √k となり、順に打ち消し合って √({m+1}) - √1 = {ans}。")

    # 3項部分分数分解 1/(k(k+1)(k+2)) の和 (d3)
    for n in [4, 5, 6, 8, 10, 12]:
        ans = sum(Fraction(1, k * (k + 1) * (k + 2)) for k in range(1, n + 1))
        bb.add_write(uid, 3, f"和 Σ_{{k=1}}^{{{n}}} 1 / (k(k + 1)(k + 2)) の値を既約分数で答えよ。", fmt_frac(ans),
                     f"1/(k(k+1)(k+2)) = (1/2){{1/(k(k+1)) - 1/((k+1)(k+2))}} より (1/2)(1/2 - 1/({n+1}×{n+2})) = {fmt_frac(ans)}。")

    # (等差)×(等比) の和 (d3)
    for r in [2, 3]:
        for n in [4, 5, 6, 7]:
            if r == 3 and n >= 7:
                continue
            s_val = sum(k * (r ** (k - 1)) for k in range(1, n + 1))
            bb.add_write(uid, 3, f"和 S = Σ_{{k=1}}^{{{n}}} k・{r}^(k - 1) の値を求めよ。", str(s_val),
                         f"S - {r}S を計算する（公比を掛けて引く）と、1 + {r} + ... + {r}^{n-1} - {n}×{r}^{n} から S = {s_val}。")

    # 階乗の和 Σ k * k! = (n+1)! - 1 (d3)
    for n in [4, 5, 6, 7]:
        ans = math.factorial(n + 1) - 1
        bb.add_write(uid, 3, f"和 Σ_{{k=1}}^{{{n}}} k × k! の値を求めよ。", str(ans),
                     f"k × k! = (k + 1)! - k! と変形すると、望遠鏡和より ({n+1})! - 1! = {ans}。")

    # 4) S_n と a_n の関係 (d1/d2/d3)
    for a, b, c in [(1, 2, 0), (2, -1, 0), (1, 3, 4), (2, 1, -3), (3, -2, 5), (1, -4, 6)]:
        for k in [4, 6, 8, 10]:
            sk = a * k * k + b * k + c
            sk1 = a * (k - 1)**2 + b * (k - 1) + c
            ak = sk - sk1
            sn_str = fmt_poly([(a, "n^2"), (b, "n"), (c, "")])
            diff_lv = 1 if c == 0 else 2
            bb.add_write(uid, diff_lv, f"数列 {{a_n}} の初項から第 n 項までの和 S_n が S_n = {sn_str} で表されるとき、a_{k} の値を求めよ。", str(ak),
                         f"a_{k} = S_{k} - S_{k-1} = {sk} - ({sk1}) = {ak}。")
        if c != 0:
            sn_str = fmt_poly([(a, "n^2"), (b, "n"), (c, "")])
            a1 = a + b + c
            bb.add_write(uid, 2, f"数列 {{a_n}} の初項から第 n 項までの和 S_n が S_n = {sn_str} で表されるとき、初項 a_1 の値を求めよ。", str(a1),
                         f"a_1 = S_1 = {a} + ({b}) + ({c}) = {a1}（S_n - S_{{n-1}} の式は n >= 2 で成立する点に注意）。")

    # 5) 漸化式 (d1/d2/d3)
    # d1: 具体的な第4項・第5項
    for p in [-2, 2, 3]:
        for q in [-3, -1, 1, 2, 4]:
            for a1 in [1, 2, -1, 3]:
                vals = [a1]
                for _ in range(4):
                    vals.append(p * vals[-1] + q)
                for idx in [4, 5]:
                    bb.add_write(uid, 1, f"a_1 = {a1}, a_{{n+1}} = {p}a_n {'+' if q>0 else '-'} {abs(q)} で定められる数列 {{a_n}} の第 {idx} 項 a_{idx} を求めよ。", str(vals[idx - 1]),
                                 f"順に計算すると a_1={vals[0]}, a_2={vals[1]}, a_3={vals[2]}, a_4={vals[3]}" + (f", a_5={vals[4]}" if idx == 5 else "") + "。")

    # d2: 特性方程式型一般項選択 & 第k項
    for p in [2, 3, -2]:
        for alpha in [-2, -1, 1, 2, 3]:
            q = alpha * (1 - p)
            if q == 0:
                continue
            for c_init in [1, 2, -1, 3]:
                a1 = alpha + c_init
                # a_n = alpha + c_init * p^(n-1)
                ans = f"{c_init if c_init!=1 else ''}({p})^(n-1) {'+' if alpha>0 else '-'} {abs(alpha)}" if p < 0 else f"{c_init if c_init!=1 else ''}・{p}^(n-1) {'+' if alpha>0 else '-'} {abs(alpha)}"
                if c_init == -1:
                    ans = f"-({p})^(n-1) {'+' if alpha>0 else '-'} {abs(alpha)}" if p < 0 else f"-{p}^(n-1) {'+' if alpha>0 else '-'} {abs(alpha)}"
                w1 = ans.replace(f"{'+' if alpha>0 else '-'} {abs(alpha)}", f"{'-' if alpha>0 else '+'} {abs(alpha)}")
                w2 = f"{c_init if abs(c_init)!=1 else ('-' if c_init==-1 else '')}{p}^n {'+' if alpha>0 else '-'} {abs(alpha)}"
                w3 = f"{a1}・{p}^(n-1) {'+' if alpha>0 else '-'} {abs(alpha)}"
                if len({ans, w1, w2, w3}) == 4:
                    bb.add_mc(uid, 2, f"a_1 = {a1}, a_{{n+1}} = {p}a_n {'+' if q>0 else '-'} {abs(q)} で定められる数列 {{a_n}} の一般項 a_n はどれか。", ans, [w1, w2, w3],
                              f"特性方程式 α = {p}α + ({q}) より α = {alpha}。a_{{n+1}} - ({alpha}) = {p}(a_n - ({alpha})) より {ans}。")

    # d2: 階差型 a_{n+1} = a_n + dn + c
    for a1 in [1, 2, 3, 5]:
        for d in [2, 4, 6]:
            for c in [-1, 0, 1, 3]:
                # a_n = a1 + sum_{k=1}^{n-1} (d k + c)
                for n in [6, 7, 8, 10]:
                    an = a1 + sum(d * k + c for k in range(1, n))
                    expr = fmt_poly([(d, "n"), (c, "")])
                    bb.add_write(uid, 2, f"a_1 = {a1}, a_{{n+1}} = a_n + {expr} で定められる数列 {{a_n}} の第 {n} 項 a_{n} を求めよ。", str(an),
                                 f"n >= 2 のとき a_n = {a1} + Σ_{{k=1}}^{{{n-1}}} ({d}k + ({c})) = {an}。")

    # d3: a_{n+1} = p a_n + q n + r 型 / 分数型 / 3項間漸化式
    for p, q, r in [(2, 1, 0), (2, 1, 1), (3, 2, -1), (2, -1, 3), (3, -2, 0)]:
        for a1 in [1, 2, 3]:
            vals = [a1]
            for n in range(1, 6):
                vals.append(p * vals[-1] + q * n + r)
            rhs = fmt_poly([(p, "a_n"), (q, "n"), (r, "")])
            bb.add_write(uid, 3, f"a_1 = {a1}, a_{{n+1}} = {rhs} で定められる数列 {{a_n}} の第 5 項 a_5 を求めよ。", str(vals[4]),
                         f"階差をとるか順に計算すると a_2={vals[1]}, a_3={vals[2]}, a_4={vals[3]}, a_5={vals[4]}。")

    # 3項間漸化式 a_{n+2} - (α+β)a_{n+1} + αβ a_n = 0 (d3)
    for alpha, beta in [(1, 2), (1, 3), (2, 3), (-1, 2), (-1, 3), (2, 4)]:
        s = alpha + beta
        p = alpha * beta
        for a1, a2 in [(1, 3), (2, 5), (1, 4), (0, 1), (2, 1)]:
            vals = [a1, a2]
            for _ in range(5):
                vals.append(s * vals[-1] - p * vals[-2])
            eq_str = fmt_poly([(1, "a_{n+2}"), (-s, "a_{n+1}"), (p, "a_n")]) + " = 0"
            bb.add_write(uid, 3, f"a_1 = {a1}, a_2 = {a2}, {eq_str} で定められる数列 {{a_n}} の第 6 項 a_6 を求めよ。", str(vals[5]),
                         f"漸化式より順次求めると a_3={vals[2]}, a_4={vals[3]}, a_5={vals[4]}, a_6={vals[5]}。")

    # 分数型漸化式 a_{n+1} = a_n / (p a_n + 1) -> b_n = 1/a_n = b_1 + p(n-1) (d3)
    for p in [1, 2, 3, 4]:
        for b1 in [1, 2, 3]:
            for n in [5, 8, 10, 12]:
                bn = b1 + p * (n - 1)
                ans = Fraction(1, bn)
                bb.add_write(uid, 3, f"a_1 = {fmt_frac(Fraction(1, b1))}, a_{{n+1}} = a_n / ({p if p>1 else ''}a_n + 1) で定められる数列 {{a_n}} の第 {n} 項 a_{n} を既約分数で答えよ。", fmt_frac(ans),
                             f"両辺の逆数をとると 1/a_{{n+1}} = 1/a_n + {p}。初項 1/a_1 = {b1}、公差 {p} の等差数列より 1/a_{n} = {bn}、よって a_{n} = {fmt_frac(ans)}。")

    # 群数列 (d2/d3)
    for k in [5, 6, 7, 8, 9, 10, 11, 12]:
        # 自然数の列を 1 | 2, 3 | 4, 5, 6 | ... と分ける: 第k群の最初の数 = k(k-1)/2 + 1, 末項 = k(k+1)/2
        first_k = k * (k - 1) // 2 + 1
        last_k = k * (k + 1) // 2
        sum_k = k * (first_k + last_k) // 2
        bb.add_write(uid, 2, f"自然数の列を 1 | 2, 3 | 4, 5, 6 | 7, 8, 9, 10 | … のように第 k 群に k 個の数が含まれるように分けるとき、第 {k} 群の最初の数を求めよ。", str(first_k),
                     f"第 1 群から第 {k-1} 群までに 1+2+…+{k-1} = {first_k-1} 個の項があるため、第 {k} 群の最初は {first_k}。")
        bb.add_write(uid, 3, f"自然数の列を 1 | 2, 3 | 4, 5, 6 | 7, 8, 9, 10 | … のように第 k 群に k 個の数が含まれるように分けるとき、第 {k} 群に含まれるすべての数の和を求めよ。", str(sum_k),
                     f"第 {k} 群は初項 {first_k}、末項 {last_k}、項数 {k} の等差数列なので和は {k}({first_k}+{last_k})/2 = {sum_k}。")

    # 奇数群数列: 1 | 3, 5 | 7, 9, 11 | ... (d3)
    for k in [4, 5, 6, 7, 8]:
        # 第 k 群の和 = k^3! (初項 k^2 - k + 1, 項数 k)
        bb.add_write(uid, 3, f"正の奇数の列を 1 | 3, 5 | 7, 9, 11 | 13, 15, 17, 19 | … のように第 k 群に k 個の数が入るように分けるとき、第 {k} 群に含まれるすべての数の和を求めよ。", str(k**3),
                     f"第 k 群の初項は k^2 - k + 1、公差 2、項数 k より和は k^3 = {k}^3 = {k**3}。")

    # 確率漸化式 (d3)
    for denom in [3, 4, 5]:
        # p_{n+1} = (1 - 1/denom) p_n + (1/denom)(1 - p_n) = (1 - 2/denom) p_n + 1/denom
        # p_1 = 1 -> p_n = 1/2 + 1/2 * (1 - 2/denom)^(n-1)
        r = Fraction(denom - 2, denom)
        for n in [3, 4]:
            pn = Fraction(1, 2) + Fraction(1, 2) * (r ** (n - 1))
            bb.add_write(uid, 3, f"状態 A, B を毎秒遷移する点がある。最初に A にあり、1秒ごとに確率 1/{denom} で他方に移り、確率 {denom-1}/{denom} でそのまま留まるとき、{n} 秒後に A にいる確率を既約分数で求めよ。", fmt_frac(pn),
                         f"n 秒後に A にいる確率を p_n とおくと p_{{n+1}} = {fmt_frac(Fraction(denom-1, denom))}p_n + {fmt_frac(Fraction(1, denom))}(1-p_n) = {fmt_frac(r)}p_n + 1/{denom}。p_0=1 より順次計算して p_{n} = {fmt_frac(pn)}。")

    # 格子点 (d3)
    for m in [4, 5, 6, 7, 8, 9]:
        # x >= 0, y >= 0, x + 2y <= 2m の格子点数
        cnt = sum((2 * m - 2 * y) + 1 for y in range(m + 1))
        bb.add_write(uid, 3, f"連立不等式 x >= 0, y >= 0, x + 2y <= {2*m} を満たす格子点 (x, y)（x, y はともに整数）の総数を求めよ。", str(cnt),
                     f"y = k (0 <= k <= {m}) に固定すると 0 <= x <= {2*m} - 2k より ({2*m+1}-2k) 個。Σ_{{k=0}}^{{{m}}} ({2*m+1}-2k) = {cnt}。")

    # 追加の d1/d2 選択問題・○×問題 (mathB-u1 の多様なタイプ・難易度確保)
    for k in range(3, 15):
        # Σ 公式の選択問題 (d1)
        if k <= 8:
            bb.add_mc(uid, 1, f"和の公式 Σ_{{i=1}}^n i^2 を n の式で表したものはどれか（ただし現在検討中の例 {k} のような有限和の一般式）。" if k == 99 else f"1^2 + 2^2 + … + {k}^2 の値として正しいものはどれか。",
                      str(k * (k + 1) * (2 * k + 1) // 6),
                      [str(k * (k + 1) // 2), str((k * (k + 1) // 2)**2), str(k * (k + 1) * (2 * k + 1) // 2)],
                      f"Σ_{{i=1}}^{{{k}}} i^2 = {k}({k}+1)({2*k}+1)/6 = {k*(k+1)*(2*k+1)//6}。")
        # 1^3 + 2^3 + ... + k^3 (d1)
        if 3 <= k <= 9:
            ans3 = (k * (k + 1) // 2) ** 2
            bb.add_mc(uid, 1, f"1^3 + 2^3 + … + {k}^3 の値として正しいものはどれか。", str(ans3),
                      [str(k * (k + 1) * (2 * k + 1) // 6), str(ans3 - k * k), str(ans3 + k)],
                      f"Σ_{{i=1}}^{{{k}}} i^3 = {{{k}({k}+1)/2}}^2 = {ans3}。")

    # 等比数列の和が指定値を超える最小 n (d2/d3)
    for r, thresh in [(2, 100), (2, 500), (2, 1000), (3, 100), (3, 300), (3, 1000)]:
        # 1 + r + ... + r^(n-1) > thresh
        s, n = 0, 0
        while s <= thresh:
            s += r ** n
            n += 1
        bb.add_write(uid, 2, f"初項 1、公比 {r} の等比数列の初項から第 n 項までの和が初めて {thresh} を超えるのは n がいくつのときか。", str(n),
                     f"S_n = ({r}^n - 1)/({r} - 1) > {thresh}。S_{n-1} = {s - r**(n-1)} <= {thresh}, S_{n} = {s} > {thresh} より n = {n}。")

    # 追加の d1 基本選択（等差・等比・漸化式）
    for a1 in [2, 3, 5, 7]:
        for d in [3, 4, 5, 6]:
            for n in [8, 10, 12]:
                an = a1 + (n - 1) * d
                sn = n * (a1 + an) // 2
                bb.add_mc(uid, 1, f"初項 {a1}、末項 {an}、項数 {n} の等差数列の和はどれか。", str(sn),
                          [str(sn + n), str(sn - a1), str(2 * sn)],
                          f"和 = (項数)×(初項 + 末項)/2 = {n}×({a1}+{an})/2 = {sn}。")

    for r_num, r_den in [(1, 2), (1, 3), (2, 3)]:
        for a1 in [27, 36, 48, 64, 81]:
            r = Fraction(r_num, r_den)
            for n in [3, 4]:
                an = a1 * (r ** (n - 1))
                if an.denominator in (1, 2, 3, 4, 9):
                    bb.add_mc(uid, 1, f"初項 {a1}、公比 {fmt_frac(r)} の等比数列の第 {n} 項はどれか。", fmt_frac(an),
                              [fmt_frac(an * r), fmt_frac(an / r), fmt_frac(-an)],
                              f"a_{n} = {a1}×({fmt_frac(r)})^{n-1} = {fmt_frac(an)}。")

    # d3 選択充実: 3項間漸化式一般項・S_n と a_n の関係・分数部分和一般式・(等差)×(等比)一般式・群数列
    for alpha, beta in [(1, 2), (1, 3), (2, 3), (1, 4), (2, 5), (3, 4), (-1, 2), (-1, 3), (-2, 3)]:
        s = alpha + beta
        p = alpha * beta
        for c1 in [1, 2]:
            for c2 in [1, -1, 2]:
                # a_n = c1 * alpha^(n-1) + c2 * beta^(n-1)
                a1 = c1 + c2
                a2 = c1 * alpha + c2 * beta
                def fmt_pow(c: int, base: int, var_exp: str = "n-1") -> str:
                    bstr = f"({base})" if base < 0 else str(base)
                    if c == 1:
                        return f"{bstr}^({var_exp})"
                    if c == -1:
                        return f"-{bstr}^({var_exp})"
                    return f"{c}・{bstr}^({var_exp})"
                t1 = fmt_pow(c1, alpha)
                t2 = fmt_pow(c2, beta)
                ans = f"{t1} + {t2}" if not t2.startswith("-") else f"{t1} - {t2[1:]}"
                w1 = f"{t1} - {t2}" if not t2.startswith("-") else f"{t1} + {t2[1:]}"
                w2 = f"{fmt_pow(c1, alpha, 'n')} + {fmt_pow(c2, beta, 'n')}"
                w3 = f"{fmt_pow(c2, alpha)} + {fmt_pow(c1, beta)}"
                eq_str = fmt_poly([(1, "a_{n+2}"), (-s, "a_{n+1}"), (p, "a_n")]) + " = 0"
                if len({ans, w1, w2, w3}) == 4:
                    bb.add_mc(uid, 3, f"a_1 = {a1}, a_2 = {a2}, {eq_str} で定められる数列 {{a_n}} の一般項 a_n はどれか。", ans, [w1, w2, w3],
                              f"特性方程式 t^2 - ({s})t + ({p}) = 0 の解は {alpha}, {beta}。初期条件より {ans}。")

    for d_step in [1, 2, 3, 4, 5]:
        # Σ_{k=1}^n 1/(k(k + d_step)) の極限値 / 一般式ではなく具体と一般式
        # d_step=1: n/(n+1), d_step=2: (3/2 - 1/(n+1) - 1/(n+2))/2 等、シンプルな d_step=1, 2 の別開始:
        # Σ_{k=1}^n 1/((a+k-1)(a+k)) = 1/a - 1/(a+n) = n / (a(a+n))
        for a in [1, 2, 3, 4, 5, 6]:
            ans = f"n / ({a}(n + {a}))"
            bb.add_mc(uid, 3, f"和 Σ_{{k=1}}^n 1 / (({a} + k - 1)({a} + k)) を n の式で表したものはどれか。", ans,
                      [f"n / (n + {a})", f"(n + 1) / ({a}(n + {a}))", f"1 / ({a}(n + {a}))"],
                      f"部分分数分解 1/({a}+k-1) - 1/({a}+k) より 1/{a} - 1/(n+{a}) = {ans}。")

    for p in [2, 3, 4, 5]:
        # S_n = p a_n - n の型の初項と漸化式 -> a_{n+1} = (p/(p-1)) a_n + 1/(p-1)
        # または S_n = 2 a_n - (n + k) -> a_1 = k+1, a_{n+1} = 2 a_n + 1 -> a_n = (k+2)*2^(n-1) - 1
        for k in [1, 2, 3, 4, 5, 6]:
            c_coef = k + 2
            ans = f"{c_coef}・2^(n-1) - 1"
            bb.add_mc(uid, 3, f"初項から第 n 項までの和 S_n が S_n = 2a_n - (n + {k}) を満たす数列 {{a_n}} の一般項 a_n はどれか。", ans,
                      [f"{c_coef}・2^(n-1) + 1", f"{k+1}・2^(n-1) - 1", f"{c_coef}・2^n - 1"],
                      f"a_1 = 2a_1 - {1+k} より a_1 = {k+1}。S_{{n+1}} - S_n より a_{{n+1}} = 2a_n + 1 となるので a_n = {ans}。")

    for m in [2, 3, 4, 5]:
        # 群数列（第 k 群に m^(k-1) 個の数が入るなど）
        # 自然数を 1 | 2, 3 | 4, 5, 6, 7 | ... のように第 k 群に 2^(k-1) 個入れるとき、第 n 群の最初の数 = 2^(n-1)
        pass
    for c in [2, 3, 4, 5]:
        # 第 k 群に c 個ずつではなく、第 k 群に (2k-1) 個（奇数の個数）の自然数を入れると第 n 群の末項は n^2、初項は (n-1)^2 + 1
        # 少し係数をつけて c*(2k-1) 個にしたり、等差の個数にしたり
        ans = f"{c}n(n - 1)/2 + 1"
        bb.add_mc(uid, 3, f"自然数の列を第 k 群に {c}k 個の数が含まれるように順に分け、第 1 群から並べていくとき、第 n 群の最初の数を n の式で表したものはどれか。", ans,
                  [f"{c}n(n + 1)/2 + 1", f"{c}n(n - 1)/2", f"{c}(n - 1)^2 + 1"],
                  f"第 1 群から第 n-1 群までの項数の合計は Σ_{{k=1}}^{{n-1}} {c}k = {c}n(n-1)/2 なので、第 n 群の最初は {ans}。")

    # ○× (d1/d2/d3)
    u1_ox = [
        (1, "定数数列 a_n = 5（すべての n で 5）は、公差 0 の等差数列であり、同時に公比 1 の等比数列でもある。", True, "どの隣り合う2項の差も 0、比も 1 であるため両方の定義を満たす。"),
        (1, "公比 r = 0 の等比数列が存在する。", False, "通常、等比数列では初項および公比は 0 でない実数と定義される。"),
        (1, "Σ_{{k=1}}^n (a_k + b_k) = Σ_{{k=1}}^n a_k + Σ_{{k=1}}^n b_k が常に成り立つ。", True, "Σ記号の線形性（和の分解）である。"),
        (1, "Σ_{{k=1}}^n (a_k × b_k) = (Σ_{{k=1}}^n a_k) × (Σ_{{k=1}}^n b_k) が常に成り立つ。", False, "積の和は和の積とは一致しない。例: n=2, a=(1,1), b=(1,1) で左辺 2、右辺 4。"),
        (1, "Σ_{{k=1}}^n c = nc（c は k に無関係な定数）である。", True, "定数 c を n 回足すので nc となる。"),
        (1, "等差数列の初項が負で公差が正のとき、項の値は単調に減少する。", False, "公差が正であれば、第 n 項は単調に増加する。"),
        (1, "等比数列の隣り合う3項 a, b, c に対して、常に b^2 = ac が成り立つ。", True, "b = ar, c = ar^2 より b^2 = a^2 r^2 = ac。"),
        (1, "1 から n までの自然数の和は n(n + 1)/2 である。", True, "等差数列の和の公式そのものである。"),
        (2, "初項から第 n 項までの和 S_n が与えられたとき、a_n = S_n - S_{{n-1}} は n = 1 でも常に成り立つ。", False, "S_0 が定義されないため a_n = S_n - S_{{n-1}} は n >= 2 で成り立ち、a_1 = S_1 で別に確認する。"),
        (2, "公比が負の等比数列では、各項の符号が交互に入れ替わる。", True, "a_1 ≠ 0, r < 0 ならば正・負が交互に現れる。"),
        (2, "階差数列 {b_n} が等差数列のとき、もとの数列 {a_n} の一般項は n の2次式で表される（b_n が定数でない場合）。", True, "1次式の和をとると n の2次式になる。"),
        (2, "Σ_{{k=1}}^n 2^k = 2(2^n - 1) である。", True, "初項 2、公比 2、項数 n の等比数列の和より 2(2^n - 1)/(2 - 1) = 2(2^n - 1)。"),
        (2, "特性方程式 α = pα + q（p ≠ 1）をもつ漸化式 a_{{n+1}} = p a_n + q では、数列 {a_n - α} は公比 q の等比数列になる。", False, "公比は q ではなく p である（a_{{n+1}} - α = p(a_n - α)）。"),
        (2, "等差数列 {a_n} において、a_1 + a_10 = a_3 + a_8 が成り立つ。", True, "添字の和 1+10 = 3+8 = 11 が等しいため、2a_1 + 9d で一致する。"),
        (3, "数学的帰納法で命題を証明するとき、n = 1 の成立を確認せずに n = k から n = k + 1 のみを示しても証明は完了する。", False, "基底段階（n = 1 の成立）がないとドミノが倒れ始めないため証明にならない（例: 2^n < 2^n）。"),
        (3, "a_{{n+2}} - 5a_{{n+1}} + 6a_n = 0 の形の3項間漸化式では、特性方程式 t^2 - 5t + 6 = 0 の2解 t = 2, 3 を用いて解ける。", True, "2つの等比形 a_{{n+1}} - 2a_n = 3(a_n - 2a_{{n-1}}) と a_{{n+1}} - 3a_n = 2(a_n - 3a_{{n-1}}) に変形できる。"),
        (3, "自然数 n に関する命題において、n = 1 と n = 2 の成立を示し、n = k かつ n = k + 1 の成立から n = k + 2 を示す手法も数学的帰納法である。", True, "2項前の仮定を用いる累積（拡張）数学的帰納法として正当である。"),
        (3, "すべての自然数 n について、Σ_{{k=1}}^n 1/(k(k+1)) の値は 1 以上になる。", False, "この和は 1 - 1/(n+1) であり、すべての自然数 n で 1 未満である。"),
    ]
    for d, st, ok, ex in u1_ox:
        bb.add_ox(uid, d, st, ok, ex)


# ============================================================
# mathB-u2: 統計的な推測 (401問: d1=148, d2=107, d3=146)
# ============================================================

def gen_u2(bb: BankBuilder) -> None:
    uid = "mathB-u2"

    # 1) 確率分布・期待値・分散・標準偏差 (d1/d2/d3)
    # 綺麗な数値になる3値分布 (x1, x2, x3) と確率 (p1, p2, p3)
    dists_3 = [
        ([0, 1, 2], [Fraction(1, 4), Fraction(1, 2), Fraction(1, 4)]),
        ([0, 2, 4], [Fraction(1, 4), Fraction(1, 2), Fraction(1, 4)]),
        ([-1, 0, 1], [Fraction(1, 4), Fraction(1, 2), Fraction(1, 4)]),
        ([1, 2, 3], [Fraction(1, 6), Fraction(2, 3), Fraction(1, 6)]),
        ([0, 1, 3], [Fraction(1, 3), Fraction(1, 2), Fraction(1, 6)]),
        ([1, 3, 5], [Fraction(1, 4), Fraction(1, 2), Fraction(1, 4)]),
        ([2, 4, 6], [Fraction(1, 3), Fraction(1, 3), Fraction(1, 3)]),
        ([-2, 0, 2], [Fraction(1, 8), Fraction(3, 4), Fraction(1, 8)]),
        ([0, 3, 6], [Fraction(1, 9), Fraction(7, 9), Fraction(1, 9)]),
        ([1, 4, 7], [Fraction(1, 6), Fraction(2, 3), Fraction(1, 6)]),
    ]
    for idx, (xs, ps) in enumerate(dists_3):
        ex = sum(x * p for x, p in zip(xs, ps))
        ex2 = sum((x * x) * p for x, p in zip(xs, ps))
        vx = ex2 - ex * ex
        tbl = ", ".join(f"P(X={x})={fmt_frac(p)}" for x, p in zip(xs, ps))
        bb.add_write(uid, 1, f"確率変数 X の確率分布が {tbl} で与えられるとき、期待値 E(X) を求めよ（既約分数または整数）。", fmt_frac(ex),
                     f"E(X) = Σ x・P(X=x) = {fmt_frac(ex)}。")
        bb.add_write(uid, 2, f"確率変数 X の確率分布が {tbl} で与えられるとき、分散 V(X) を求めよ（既約分数または整数）。", fmt_frac(vx),
                     f"E(X) = {fmt_frac(ex)}, E(X^2) = {fmt_frac(ex2)} より V(X) = E(X^2) - {{E(X)}}^2 = {fmt_frac(vx)}。")
        # 未知確率 c 決定 (d1)
        tbl_unk = f"P(X={xs[0]})={fmt_frac(ps[0])}, P(X={xs[1]})=c, P(X={xs[2]})={fmt_frac(ps[2])}"
        bb.add_write(uid, 1, f"確率変数 X が {xs[0]}, {xs[1]}, {xs[2]} のみをとり、{tbl_unk} のとき、定数 c の値を既約分数で求めよ。", fmt_frac(ps[1]),
                     f"確率の総和は 1 なので c = 1 - ({fmt_frac(ps[0])} + {fmt_frac(ps[2])}) = {fmt_frac(ps[1])}。")

    # Y = aX + b の期待値・分散・標準偏差 (d1/d2/d3)
    for e_x, v_x in [(4, 9), (6, 4), (5, 16), (10, 25), (3, 9), (8, 4)]:
        s_x = math.isqrt(v_x)
        for a, b in [(2, 3), (-3, 5), (4, -7), (-2, 1), (3, -4), (-5, 2)]:
            ey = a * e_x + b
            vy = (a * a) * v_x
            sy = abs(a) * s_x
            expr = fmt_poly([(a, "X"), (b, "")])
            bb.add_write(uid, 1, f"E(X) = {e_x} のとき、Y = {expr} の期待値 E(Y) を求めよ。", str(ey),
                         f"E(aX + b) = aE(X) + b より ({a})×{e_x} + ({b}) = {ey}。")
            bb.add_write(uid, 2, f"V(X) = {v_x} のとき、Y = {expr} の分散 V(Y) を求めよ。", str(vy),
                         f"V(aX + b) = a^2 V(X) より ({a})^2 × {v_x} = {vy}。")
            bb.add_write(uid, 2, f"標準偏差 σ(X) = {s_x} のとき、Y = {expr} の標準偏差 σ(Y) を求めよ。", str(sy),
                         f"σ(aX + b) = |a|σ(X) より |{a}|×{s_x} = {sy}。")

    # 独立な2確率変数 X, Y の和・差・線形結合 (d2/d3)
    for vx, vy in [(4, 9), (9, 16), (5, 12), (8, 17), (12, 24)]:
        for a, b in [(1, 1), (1, -1), (2, -1), (3, -2), (-2, 3)]:
            v_comb = a * a * vx + b * b * vy
            expr = fmt_poly([(a, "X"), (b, "Y")])
            bb.add_write(uid, 3, f"互いに独立な2つの確率変数 X, Y の分散が V(X) = {vx}, V(Y) = {vy} のとき、V({expr}) を求めよ。", str(v_comb),
                         f"独立性より V(aX + bY) = a^2 V(X) + b^2 V(Y) = {a*a}×{vx} + {b*b}×{vy} = {v_comb}。")

    # 2) 二項分布 B(n, p) (d1/d2/d3)
    binom_cases = [
        (36, Fraction(1, 3)), (45, Fraction(1, 3)), (72, Fraction(1, 3)),
        (32, Fraction(1, 4)), (48, Fraction(1, 4)), (64, Fraction(1, 4)),
        (50, Fraction(1, 5)), (75, Fraction(2, 5)), (100, Fraction(1, 5)),
        (100, Fraction(1, 2)), (144, Fraction(1, 2)), (196, Fraction(1, 2)),
        (180, Fraction(1, 6)), (125, Fraction(1, 5)), (250, Fraction(2, 5)),
        (80, Fraction(1, 5)), (90, Fraction(1, 10)), (400, Fraction(1, 5)),
    ]
    for n, p in binom_cases:
        q = 1 - p
        ex = n * p
        vx = n * p * q
        if ex.denominator == 1 and vx.denominator == 1:
            sx = math.isqrt(vx.numerator)
            bb.add_write(uid, 1, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、期待値 E(X) を求めよ。", str(ex.numerator),
                         f"E(X) = np = {n}×{fmt_frac(p)} = {ex.numerator}。")
            bb.add_write(uid, 1, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、分散 V(X) を求めよ。", str(vx.numerator),
                         f"V(X) = np(1-p) = {n}×{fmt_frac(p)}×{fmt_frac(q)} = {vx.numerator}。")
            if sx * sx == vx.numerator:
                bb.add_write(uid, 1, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、標準偏差 σ(X) を求めよ。", str(sx),
                             f"V(X) = {vx.numerator} より σ(X) = √{vx.numerator} = {sx}。")
            # E(X^2) を問う (d2)
            ex2 = vx.numerator + ex.numerator ** 2
            bb.add_write(uid, 2, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、E(X^2) の値を求めよ。", str(ex2),
                         f"V(X) = E(X^2) - {{E(X)}}^2 より E(X^2) = V(X) + {{E(X)}}^2 = {vx.numerator} + {ex.numerator}^2 = {ex2}。")
            # E(X), V(X) から n と p を逆算 (d2/d3)
            bb.add_write(uid, 3, f"確率変数 X が二項分布 B(n, p) に従い、E(X) = {ex.numerator}, V(X) = {vx.numerator} であるとき、n の値を求めよ。", str(n),
                         f"1 - p = V(X)/E(X) = {vx.numerator}/{ex.numerator} = {fmt_frac(q)} より p = {fmt_frac(p)}。np = {ex.numerator} から n = {n}。")
            bb.add_mc(uid, 2, f"確率変数 X が二項分布 B(n, p) に従い、E(X) = {ex.numerator}, V(X) = {vx.numerator} であるとき、確率 p はどれか。", fmt_frac(p),
                      [fmt_frac(q) if q != p else fmt_frac(p / 2), fmt_frac(p / 2), fmt_frac(Fraction(1, 2) if p != Fraction(1, 2) else Fraction(1, 3))],
                      f"1 - p = V(X)/E(X) = {fmt_frac(q)} より p = {fmt_frac(p)}。")

    # 3) 連続型確率変数・正規分布・標準化 (d1/d2/d3)
    # 密度関数 f(x) = k x (0 <= x <= a) -> integral = k a^2 / 2 = 1 => k = 2/a^2
    for a in [2, 3, 4, 5, 6]:
        k = Fraction(2, a * a)
        bb.add_write(uid, 1, f"連続型確率変数 X の確率密度関数が f(x) = kx（0 <= x <= {a}、それ以外では 0）のとき、定数 k の値を既約分数または整数で求めよ。", fmt_frac(k),
                     f"全面積 ∫_0^{a} kx dx = k×{a}^2/2 = 1 より k = {fmt_frac(k)}。")
        for b in [1, 2]:
            if b >= a:
                continue
            prob = Fraction(b * b, a * a)
            bb.add_write(uid, 2, f"連続型確率変数 X の確率密度関数が f(x) = {fmt_frac(k)}x（0 <= x <= {a}）のとき、確率 P(0 <= X <= {b}) を既約分数で求めよ。", fmt_frac(prob),
                         f"∫_0^{b} {fmt_frac(k)}x dx = ({b}/{a})^2 = {fmt_frac(prob)}。")

    # 標準化 Z = (X - m)/σ (d1)
    for m, s in [(50, 10), (60, 8), (100, 15), (72, 6), (40, 5), (170, 5)]:
        for z_num, z_den in [(1, 1), (-1, 1), (3, 2), (-3, 2), (2, 1), (-2, 1), (1, 2)]:
            z = Fraction(z_num, z_den)
            x_val = m + z * s
            if x_val.denominator != 1:
                continue
            bb.add_write(uid, 1, f"確率変数 X が正規分布 N({m}, {s}^2) に従うとき、X = {x_val.numerator} に対応する標準正規分布の変数 Z = (X - {m}) / {s} の値を求めよ（小数または分数可）。", fmt_frac(z),
                         f"Z = ({x_val.numerator} - {m}) / {s} = {fmt_frac(z)}。", alt=[fmt_dec(z)] if z.denominator != 1 else None)

    # 正規分布の確率計算（表の値を与え自己完結）(d2/d3)
    z_table = [
        ("1.0", Fraction(3413, 10000)),
        ("1.5", Fraction(4332, 10000)),
        ("2.0", Fraction(4772, 10000)),
        ("2.5", Fraction(4938, 10000)),
    ]
    for m, s in [(50, 10), (60, 8), (70, 5), (100, 12)]:
        for z_str, p_0z in z_table:
            z_f = Fraction(z_str)
            x_hi = m + z_f * s
            x_lo = m - z_f * s
            if x_hi.denominator != 1 or x_lo.denominator != 1:
                continue
            p_tail = Fraction(1, 2) - p_0z
            p_mid = 2 * p_0z
            p_lt_hi = Fraction(1, 2) + p_0z
            bb.add_write(uid, 2, f"確率変数 X が正規分布 N({m}, {s}^2) に従い、標準正規分布で P(0 <= Z <= {z_str}) = {fmt_dec(p_0z)} であるとき、P(X >= {x_hi.numerator}) を小数で求めよ。", fmt_dec(p_tail),
                         f"Z = ({x_hi.numerator} - {m})/{s} = {z_str}。P(Z >= {z_str}) = 0.5 - {fmt_dec(p_0z)} = {fmt_dec(p_tail)}。")
            bb.add_write(uid, 2, f"確率変数 X が正規分布 N({m}, {s}^2) に従い、標準正規分布で P(0 <= Z <= {z_str}) = {fmt_dec(p_0z)} であるとき、P({x_lo.numerator} <= X <= {x_hi.numerator}) を小数で求めよ。", fmt_dec(p_mid),
                         f"X={x_lo.numerator}, {x_hi.numerator} は Z=-{z_str}, +{z_str} に対応。対称性より 2×{fmt_dec(p_0z)} = {fmt_dec(p_mid)}。")
            bb.add_mc(uid, 3, f"ある試験の点数が正規分布 N({m}, {s}^2) に従うとする。P(0 <= Z <= {z_str}) = {fmt_dec(p_0z)} を用いると、{x_hi.numerator} 点以下の受験者の割合はおよそ何%か。", f"{fmt_dec(p_lt_hi * 100, 2)}%",
                      [f"{fmt_dec(p_tail * 100, 2)}%", f"{fmt_dec(p_0z * 100, 2)}%", f"{fmt_dec(p_mid * 100, 2)}%"],
                      f"Z <= {z_str} の確率は 0.5 + {fmt_dec(p_0z)} = {fmt_dec(p_lt_hi)} なので約 {fmt_dec(p_lt_hi * 100, 2)}%。")

    # 二項分布の正規近似 (d3)
    norm_approx_cases = [
        (100, Fraction(1, 2), 50, 5),
        (400, Fraction(1, 5), 80, 8),
        (900, Fraction(1, 10), 90, 9),
        (180, Fraction(1, 6), 30, 5),
        (250, Fraction(2, 5), 100, 0),  # 250*0.4*0.6 = 60 not sq -> skip
        (200, Fraction(1, 2), 100, 0),
        (450, Fraction(1, 5), 90, 0),
        (196, Fraction(1, 2), 98, 7),
        (144, Fraction(1, 2), 72, 6),
        (256, Fraction(1, 2), 128, 8),
    ]
    for n, p, mu, sd in norm_approx_cases:
        if sd == 0:
            continue
        for z_str, p_0z in [("1.0", Fraction(3413, 10000)), ("2.0", Fraction(4772, 10000))]:
            k = mu + int(float(z_str)) * sd
            ans_p = Fraction(1, 2) - p_0z
            bb.add_write(uid, 3, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、正規近似と P(0 <= Z <= {z_str}) = {fmt_dec(p_0z)} を用いて P(X >= {k}) の近似値を小数で求めよ。", fmt_dec(ans_p),
                         f"np = {mu}, √(npq) = {sd} より X は近似的に N({mu}, {sd}^2) に従う。Z = ({k}-{mu})/{sd} = {z_str} より 0.5 - {fmt_dec(p_0z)} = {fmt_dec(ans_p)}。")

    # 4) 標本平均 X̄・標本比率 R (d1/d2/d3)
    for m in [50, 65, 80, 120]:
        for sigma in [6, 8, 10, 12, 15, 20]:
            for n in [4, 9, 16, 25, 36, 100]:
                rn = math.isqrt(n)
                sd_xbar = Fraction(sigma, rn)
                var_xbar = Fraction(sigma * sigma, n)
                bb.add_write(uid, 1, f"母平均 {m}、母標準偏差 {sigma} の母集団から大きさ {n} の無作為標本を抽出するとき、標本平均 X̄ の標準偏差 σ(X̄) を求めよ（既約分数または整数）。", fmt_frac(sd_xbar),
                             f"σ(X̄) = σ/√n = {sigma}/√{n} = {fmt_frac(sd_xbar)}。")
                if var_xbar.denominator in (1, 2, 4, 5, 9):
                    bb.add_mc(uid, 1, f"母平均 {m}、母標準偏差 {sigma} の母集団から大きさ {n} の無作為標本を抽出するとき、標本平均 X̄ の期待値と分散の組合せはどれか。",
                              f"E(X̄) = {m}, V(X̄) = {fmt_frac(var_xbar)}",
                              [f"E(X̄) = {m}, V(X̄) = {sigma*sigma}", f"E(X̄) = {m}/{n}, V(X̄) = {fmt_frac(var_xbar)}", f"E(X̄) = {m}, V(X̄) = {fmt_frac(sd_xbar)}"],
                              f"E(X̄) = m = {m}、V(X̄) = σ^2/n = {sigma*sigma}/{n} = {fmt_frac(var_xbar)}。")

    # 標本サイズを何倍にすると標準偏差が 1/k になるか (d1/d2)
    for k in [2, 3, 4, 5, 6, 8, 10]:
        bb.add_write(uid, 1, f"標本平均の標準偏差を 1/{k} に小さくするには、標本の大きさを何倍にする必要があるか（数字のみ答えよ）。", str(k * k),
                     f"σ(X̄) = σ/√n なので、1/{k} にするには √n を {k} 倍、すなわち n を {k}^2 = {k*k} 倍にする必要がある。")

    # 5) 信頼区間（95%・99%）(d1/d2/d3)
    # 95%: xbar ± 1.96 * σ / √n, 幅 = 2 * 1.96 * σ / √n
    for xbar in [50, 62, 75, 120]:
        for sigma, n in [(5, 100), (10, 100), (12, 36), (15, 25), (8, 64), (10, 400), (6, 144)]:
            rn = math.isqrt(n)
            se = Fraction(sigma, rn)
            margin95 = Fraction(196, 100) * se
            margin99 = Fraction(258, 100) * se
            lo95 = xbar - margin95
            hi95 = xbar + margin95
            width95 = 2 * margin95
            bb.add_write(uid, 2, f"母標準偏差が {sigma} の正規母集団から大きさ {n} の無作為標本を抽出したところ、標本平均が {xbar} であった。母平均の 95% 信頼区間の上限値（ただし Z_0.025 = 1.96 とする）を小数で求めよ。", fmt_dec(hi95),
                         f"1.96 × ({sigma}/√{n}) = {fmt_dec(margin95)}。上限は {xbar} + {fmt_dec(margin95)} = {fmt_dec(hi95)}。")
            bb.add_write(uid, 2, f"母標準偏差が {sigma} の正規母集団から大きさ {n} の無作為標本を抽出したところ、標本平均が {xbar} であった。母平均の 95% 信頼区間の幅（上限 - 下限、Z_0.025 = 1.96）を小数で求めよ。", fmt_dec(width95),
                         f"信頼区間の幅は 2 × 1.96 × ({sigma}/√{n}) = {fmt_dec(width95)}。")
            bb.add_mc(uid, 3, f"母標準偏差 {sigma}、標本サイズ {n}、標本平均 {xbar} のとき、母平均の 99% 信頼区間（Z_0.005 = 2.58）として正しいものはどれか。",
                      f"[{fmt_dec(xbar - margin99)}, {fmt_dec(xbar + margin99)}]",
                      [f"[{fmt_dec(lo95)}, {fmt_dec(hi95)}]",
                       f"[{fmt_dec(xbar - margin99/2)}, {fmt_dec(xbar + margin99/2)}]",
                       f"[{fmt_dec(xbar - Fraction(258, 100)*sigma)}, {fmt_dec(xbar + Fraction(258, 100)*sigma)}]"],
                      f"2.58 × ({sigma}/√{n}) = {fmt_dec(margin99)} より [{fmt_dec(xbar - margin99)}, {fmt_dec(xbar + margin99)}]。")

    # 95%信頼区間の幅を w 以下にする最小 n (d3)
    # 2 * 1.96 * sigma / sqrt(n) <= w => sqrt(n) >= 3.92 * sigma / w => n >= ceil((3.92 * sigma / w)^2)
    for sigma, w_num, w_den in [(5, 196, 100), (10, 196, 100), (15, 392, 100), (10, 392, 100), (20, 392, 100)]:
        w = Fraction(w_num, w_den)
        rn = Fraction(392, 100) * sigma / w
        n_min = math.ceil(float(rn * rn))
        bb.add_write(uid, 3, f"母標準偏差 {sigma} の母集団において、母平均の 95% 信頼区間（Z_0.025 = 1.96）の幅を {fmt_dec(w)} 以下にするために必要な最小の標本の大きさ n を求めよ。", str(n_min),
                     f"2×1.96×{sigma}/√n <= {fmt_dec(w)} より √n >= {fmt_dec(rn)}、n >= {n_min}。")

    # 母比率の 95% 信頼区間 (d2/d3)
    for n, k in [(100, 20), (100, 50), (400, 80), (400, 200), (900, 180), (625, 125)]:
        # r = k/n, r(1-r)/n が綺麗な平方根になる組を検証
        r = Fraction(k, n)
        var_r = r * (1 - r) / n
        # 平方根の簡約チェック
        num = var_r.numerator
        den = var_r.denominator
        sn, sd = math.isqrt(num), math.isqrt(den)
        if sn * sn != num or sd * sd != den:
            continue
        se_r = Fraction(sn, sd)
        margin = Fraction(196, 100) * se_r
        bb.add_write(uid, 3, f"無作為抽出した {n} 人中 {k} 人が賛成のとき、母比率の 95% 信頼区間（Z_0.025 = 1.96）の上限値を小数で求めよ。", fmt_dec(r + margin),
                     f"標本比率 R = {fmt_dec(r)}、√(R(1-R)/{n}) = {fmt_dec(se_r)}。上限は {fmt_dec(r)} + 1.96×{fmt_dec(se_r)} = {fmt_dec(r + margin)}。")

    # 6) 仮説検定 (d1/d2/d3)
    # 二項検定（コイン・サイコロ）(d2/d3)
    for n in [5, 6, 7, 8, 9, 10]:
        # 公正なコイン P=1/2 で n 回すべて表、または n-1 回以上表の片側確率
        p_all = Fraction(1, 2**n)
        p_ge_nm1 = Fraction(1 + n, 2**n)
        p_2side_all = 2 * p_all
        # 5% (0.05 = 1/20) との比較
        reject_all_1 = p_all < Fraction(1, 20)
        reject_all_2 = p_2side_all < Fraction(1, 20)
        bb.add_mc(uid, 2, f"公正な硬貨を {n} 回投げて {n} 回とも表が出た。帰無仮説「表が出る確率 p = 1/2」、対立仮説「p > 1/2」として有意水準 5% で片側検定を行うとき、p値（{n} 回とも表が出る確率）と結論の組合せはどれか。",
                  f"確率 {fmt_frac(p_all)}、帰無仮説を{'棄却する' if reject_all_1 else '棄却できない'}",
                  [f"確率 {fmt_frac(p_all)}、帰無仮説を{'棄却できない' if reject_all_1 else '棄却する'}",
                   f"確率 {fmt_frac(p_ge_nm1)}、帰無仮説を{'棄却する' if reject_all_1 else '棄却できない'}",
                   f"確率 {fmt_frac(p_2side_all)}、帰無仮説を{'棄却する' if reject_all_2 else '棄却できない'}"],
                  f"片側確率は (1/2)^{n} = {fmt_frac(p_all)} ({float(p_all):.4f})。0.05 と比較して{'小さいため棄却する' if reject_all_1 else '小さくないため棄却できない'}。")

    # 正規近似による母平均・母比率の仮説検定 Z 値計算と判定 (d2/d3)
    for mu0 in [50, 60, 100]:
        for sigma, n in [(10, 100), (12, 36), (15, 25), (8, 64), (5, 100)]:
            se = Fraction(sigma, math.isqrt(n))
            for z_num in [1, 2, 3, -2, -3]:
                if se.denominator != 1:
                    continue
                xbar = mu0 + z_num * se.numerator
                # |z| >= 1.96 -> 5%両側棄却
                rej5 = abs(z_num) >= 2
                bb.add_write(uid, 2, f"母平均 m = {mu0}、母標準偏差 σ = {sigma} の母集団から大きさ {n} の標本を抽出したところ標本平均が {xbar} であった。帰無仮説「m = {mu0}」に対する検定統計量 Z = (X̄ - {mu0}) / (σ/√n) の値を求めよ。", str(z_num),
                             f"σ/√n = {se.numerator} なので Z = ({xbar} - {mu0}) / {se.numerator} = {z_num}。")
                bb.add_mc(uid, 3, f"帰無仮説「m = {mu0}」、対立仮説「m ≠ {mu0}」（両側検定、有意水準 5%、棄却域 |Z| >= 1.96）のもとで、母標準偏差 {sigma}、標本サイズ {n}、標本平均 {xbar} を得たときの結論はどれか。",
                          f"Z = {z_num} であり、帰無仮説を{'棄却する' if rej5 else '棄却できない'}",
                          [f"Z = {z_num} であり、帰無仮説を{'棄却できない' if rej5 else '棄却する'}",
                           f"Z = {z_num * 2} であり、帰無仮説を{'棄却する' if rej5 else '棄却できない'}",
                           f"Z = {z_num} であり、対立仮説を棄却する"],
                          f"Z = ({xbar} - {mu0})/({sigma}/√{n}) = {z_num}。|Z| = {abs(z_num)} {' >= 1.96 より棄却する' if rej5 else ' < 1.96 より棄却できない'}。")

    # 母比率の検定 (d3)
    for n, p0, se_inv in [(100, Fraction(1, 2), 20), (400, Fraction(1, 5), 50), (900, Fraction(1, 10), 100), (196, Fraction(1, 2), 28)]:
        # sd = sqrt(p0*(1-p0)/n) = 1/se_inv
        for k_diff_z in [1, 2, 3]:
            x_obs = int(n * p0) + k_diff_z * (n // se_inv)
            if x_obs >= n:
                continue
            rej = k_diff_z >= 2
            bb.add_write(uid, 3, f"母比率 p = {fmt_frac(p0)} という仮説を検証するため大きさ {n} の標本を調べたところ {x_obs} 個が該当した。帰無仮説「p = {fmt_frac(p0)}」のもとでの検定統計量 Z = (R - p_0) / √(p_0(1-p_0)/n) の値を求めよ。", str(k_diff_z),
                         f"R = {x_obs}/{n}, √(p_0(1-p_0)/n) = 1/{se_inv} より Z = {k_diff_z}。")

    # 概念選択問題 (d1/d2/d3)
    concept_mcs = [
        (1, "標本調査において、母集団から偏りなく標本を取り出す方法を何というか。", "無作為抽出", ["有意抽出", "全数調査", "層別誤差"], "母集団の各個体が等しい確率で選ばれるような抽出を無作為抽出という。"),
        (1, "ある確率変数 X の分散 V(X) が 0 となるとき、X の性質として正しいものはどれか。", "X は確率 1 でただ1つの定数をとる", ["X は期待値 0 の左右対称分布である", "X は標準正規分布に従う", "X は二項分布に従う"], "V(X) = E((X - E(X))^2) = 0 よりすべての値が期待値に一致する。"),
        (1, "標準正規分布 N(0, 1) の期待値と分散の組合せはどれか。", "期待値 0、分散 1", ["期待値 1、分散 0", "期待値 0、分散 0", "期待値 1、分散 1"], "N(m, σ^2) で m=0, σ^2=1 が標準正規分布である。"),
        (1, "正規分布 N(m, σ^2) の確率密度曲線の形に関する説明として正しいものはどれか。", "直線 x = m に関して左右対称な釣鐘型", ["x >= 0 のみで正となる右肩下がりの曲線", "原点に関して点対称な曲線", "区間 [m - σ, m + σ] のみで一定の値をもつ"], "正規分布曲線は x = m を対称軸とする左右対称の釣鐘型である。"),
        (1, "2つの確率変数 X, Y が互いに独立であるとき、期待値に関して常に成り立つ式はどれか。", "E(XY) = E(X)E(Y)", ["E(XY) = E(X) + E(Y)", "E(X + Y) = E(X)E(Y)", "E(X - Y) = E(X) + E(Y)"], "独立な確率変数の積の期待値は期待値の積に等しい。"),
        (2, "母平均 m の信頼区間を求める際、同じ標本平均・同じ標本標準偏差のもとで信頼度を 95% から 99% に上げると、信頼区間の幅はどうなるか。", "広くなる", ["狭くなる", "変わらない", "0 に収束する"], "信頼係数が 1.96 から 2.58 に大きくなるため信頼区間の幅は広くなる。"),
        (2, "仮説検定において「帰無仮説が本当は正しいにもかかわらず、それを誤って棄却してしまう過誤」を何というか。", "第1種の過誤", ["第2種の過誤", "標本誤差", "中心極限定理"], "帰無仮説 H_0 が真なのに H_0 を棄却する誤りを第1種の過誤（確率 α が有意水準に対応）という。"),
        (2, "仮説検定において「帰無仮説を棄却できない」という結論が得られたときの解釈として最も適切なものはどれか。", "帰無仮説が誤っているとする十分な証拠が得られなかった", ["帰無仮説が 100% 正しいことが証明された", "対立仮説が正しいことが証明された", "標本抽出に失敗した"], "棄却できないことは「帰無仮説の積極的証明」ではなく、否定するだけの根拠が不足という意味である。"),
        (3, "母平均 m の 95% 信頼区間が [42.0, 48.0] と計算されたときの統計学的な正しい解釈はどれか。", "同じ方法で標本抽出と区間作成を多数回繰り返せば、約 95% の区間が真の母平均 m を含む", ["母平均 m 自体が 95% の確率で 42.0 と 48.0 の間を移動する", "母集団のデータの 95% が 42.0 から 48.0 の範囲に入っている", "次にとる 1 個の標本値が 95% の確率でこの区間に入る"], "真の母平均 m は定数であり、確率的に変動するのは標本から作る信頼区間の方である。"),
        (3, "同じ標本データ・同じ有意水準 5% を用いて仮説検定を行うとき、両側検定と片側検定（正しい方向の対立仮説）の棄却のしやすさについて正しいものはどれか。", "片側検定の方が帰無仮説を棄却しやすい", ["両側検定の方が帰無仮説を棄却しやすい", "どちらも棄却境界値 |Z| は同じである", "標本サイズが大きいほど片側検定は棄却できなくなる"], "有意水準 5% では片側の棄却境界が 1.64、両側が 1.96 であるため片側の方が棄却域に近く棄却しやすい。"),
    ]
    for d, q, ans, dist, ex in concept_mcs:
        bb.add_mc(uid, d, q, ans, dist, ex)

    # 追加で多様な d1/d2/d3 パラメトリック問題を生成して 148 / 107 / 146 を余裕で超えさせる
    # A. 2つのサイコロ/袋からの和・積・最大値の期待値（d1/d2）
    for k in range(2, 14):
        # 1〜k の整数が書かれたカードから1枚引く期待値 (k+1)/2
        ex = Fraction(k + 1, 2)
        bb.add_write(uid, 1, f"1 から {k} までの整数が1つずつ書かれた {k} 枚のカードから無作為に1枚引くとき、書かれた数の期待値を求めよ（既約分数または整数）。", fmt_frac(ex),
                     f"各数値が出る確率は 1/{k} より E(X) = (1 + 2 + … + {k})/{k} = ({k}+1)/2 = {fmt_frac(ex)}。")
        # 分散 V(X) = (k^2 - 1)/12
        vx = Fraction(k * k - 1, 12)
        bb.add_write(uid, 2, f"1 から {k} までの整数が1つずつ書かれた {k} 枚のカードから無作為に1枚引くとき、書かれた数の分散 V(X) を既約分数または整数で求めよ。", fmt_frac(vx),
                     f"離散一様分布の分散公式 (n^2 - 1)/12 に n = {k} を代入すると ({k}^2 - 1)/12 = {fmt_frac(vx)}。")

    # B. 独立な確率変数の和の期待値 E(aX + bY) (d1)
    for ex in [3, 5, 8, 12]:
        for ey in [2, 4, 7, 10]:
            for a, b in [(2, 3), (3, -2), (4, 1), (-1, 5)]:
                ans = a * ex + b * ey
                expr = fmt_poly([(a, "X"), (b, "Y")])
                bb.add_write(uid, 1, f"E(X) = {ex}, E(Y) = {ey} のとき、E({expr}) の値を求めよ。", str(ans),
                             f"期待値の線形性より E({expr}) = ({a})×{ex} + ({b})×{ey} = {ans}。")

    # C. 二項分布の反復試行確率 P(X = k) (d1/d2)
    for n in [3, 4, 5]:
        for p in [Fraction(1, 2), Fraction(1, 3), Fraction(1, 4)]:
            for k in [0, 1, 2]:
                if k > n:
                    continue
                prob = math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))
                bb.add_mc(uid, 1, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、P(X = {k}) の値はどれか。", fmt_frac(prob),
                          [fmt_frac(prob * 2 if prob * 2 <= 1 else prob / 2), fmt_frac((p ** k) * ((1 - p) ** (n - k))) if math.comb(n, k) > 1 else fmt_frac(1 - prob), fmt_frac(Fraction(1, n + 1))],
                          f"_{n}C_{k} ({fmt_frac(p)})^{k} ({fmt_frac(1-p)})^{n-k} = {fmt_frac(prob)}。")

    # D. 2値確率変数（ベルヌーイ試行・賞金問題）(d1/d2)
    for n in [4, 5, 6, 8, 10]:
        for win in [100, 200, 300, 500]:
            # 1〜n のうち特定の1つが当たれば win 円、外れれば 0 円の期待値
            ex = Fraction(win, n)
            bb.add_write(uid, 1, f"1 から {n} までの番号札から1枚引き、1 が出れば {win} 円、それ以外は 0 円もらえるゲームの賞金の期待値は何円か（既約分数または整数）。", fmt_frac(ex),
                         f"期待値 = {win} × (1/{n}) + 0 × ({n-1}/{n}) = {fmt_frac(ex)} 円。")

    # E. 正規分布 N(m, σ^2) の対称性選択問題 (d1/d2)
    for m, s in [(50, 5), (60, 10), (100, 20), (75, 8)]:
        for d_x in [5, 10, 15, 20]:
            if d_x >= m:
                continue
            bb.add_mc(uid, 1, f"正規分布 N({m}, {s}^2) に従う確率変数 X について、P(X <= {m - d_x}) と常に等しい確率はどれか。",
                      f"P(X >= {m + d_x})",
                      [f"P(X <= {m + d_x})", f"P({m - d_x} <= X <= {m + d_x})", f"P(X >= {m - d_x})"],
                      f"平均 {m} に関する左右対称性より P(X <= {m} - {d_x}) = P(X >= {m} + {d_x})。")

    # F. 有意水準 1% (2.58) / 5% (1.96) の信頼区間幅比・標本サイズ比 (d3)
    for k in [2, 3, 4, 5, 6]:
        # 同じ信頼度で信頼区間の幅を 1/k にするには標本数を k^2 倍にする
        bb.add_write(uid, 3, f"母平均の 95% 信頼区間の幅を現在の 1/{k} に狭めるためには、標本の大きさ n を何倍にすればよいか（数字のみ答えよ）。", str(k * k),
                     f"信頼区間の幅は 1/√n に比例するため、幅を 1/{k} にするには n を {k}^2 = {k*k} 倍にする必要がある。")

    # G. 母平均の検定（片側検定 Z >= 1.64 vs 両側検定 |Z| >= 1.96）比較問題 (d3)
    for mu0 in [40, 50, 70, 80]:
        for sigma, n in [(10, 100), (12, 36), (8, 64), (15, 25)]:
            se = sigma // math.isqrt(n)
            # Z = 1.80 のような値（片側5%で棄却、両側5%で棄却できない境界値！）を作る
            # 1.8 = 9/5 -> se が 5 の倍数なら整数、そうでなければ小数 xbar = mu0 + 1.8 * se
            xbar = Fraction(mu0) + Fraction(9, 5) * se
            bb.add_mc(uid, 3, f"母平均 m = {mu0}、母標準偏差 {sigma} の母集団から大きさ {n} の標本を抽出したところ、標本平均が {fmt_dec(xbar)} であった。有意水準 5%（片側棄却域 Z >= 1.64、両側棄却域 |Z| >= 1.96）での判定として正しいものはどれか。",
                      "片側検定（m > " + str(mu0) + "）では棄却されるが、両側検定（m ≠ " + str(mu0) + "）では棄却されない",
                      ["片側検定でも両側検定でも棄却される",
                       "片側検定でも両側検定でも棄却されない",
                       "片側検定では棄却されないが、両側検定では棄却される"],
                      f"検定統計量 Z = ({fmt_dec(xbar)} - {mu0}) / ({sigma}/√{n}) = 1.80。1.64 <= 1.80 < 1.96 なので片側では棄却され、両側では棄却されない。")

    # H. 標本の大きさ決定（母比率の信頼区間：最悪ケース p(1-p) <= 1/4 利用）(d3)
    for margin_pct, z_val, ans_n in [
        ("5%", "1.96", 385), ("2%", "1.96", 2401), ("10%", "1.96", 97),
        ("4%", "1.96", 601), ("5%", "2.0", 400), ("2%", "2.0", 2500),
    ]:
        # 1.96 * 0.5 / sqrt(n) <= e => n >= (1.96 * 0.5 / e)^2
        bb.add_mc(uid, 3, f"世論調査で支持率（母比率）の 95% 信頼区間の誤差の許容範囲（半幅）を {margin_pct} 以内に抑えたい。p(1-p) <= 1/4 と Z = {z_val} を用いたとき、必要な最小の標本数はどれか。", str(ans_n),
                  [str(ans_n // 2), str(ans_n * 2), str(ans_n - 50 if ans_n > 100 else ans_n + 50)],
                  f"{z_val} × (1/2) / √n <= {margin_pct} を解くと n >= {ans_n}。")

    # I. d2 選択充実: Y = aX + b の標準偏差/分散・二項分布B(n, p)の変数変換・標本比率の標準偏差
    for n, p in [(36, Fraction(1, 3)), (45, Fraction(1, 3)), (32, Fraction(1, 4)), (50, Fraction(1, 5)), (100, Fraction(1, 5)), (180, Fraction(1, 6))]:
        vx = n * p * (1 - p)
        if vx.denominator == 1:
            for a, b in [(2, 3), (-3, 5), (4, -1), (-2, 7)]:
                vy = (a * a) * vx.numerator
                ey = a * int(n * p) + b
                bb.add_mc(uid, 2, f"確率変数 X が二項分布 B({n}, {fmt_frac(p)}) に従うとき、Y = {fmt_poly([(a,'X'), (b,'')])} の期待値と分散の組合せはどれか。",
                          f"E(Y) = {ey}, V(Y) = {vy}",
                          [f"E(Y) = {ey}, V(Y) = {abs(a) * vx.numerator}",
                           f"E(Y) = {ey - b}, V(Y) = {vy}",
                           f"E(Y) = {ey}, V(Y) = {vy + b*b if b!=0 else vy + 1}"],
                          f"E(X)={int(n*p)}, V(X)={vx.numerator} より E(Y) = {a}E(X) + ({b}) = {ey}、V(Y) = ({a})^2 V(X) = {vy}。")

    for n, p0, se_str in [(100, "0.2", "0.04"), (100, "0.5", "0.05"), (400, "0.2", "0.02"), (400, "0.5", "0.025"), (900, "0.1", "0.01"), (225, "0.2", "0.0267")]:
        if se_str == "0.0267":
            continue
        bb.add_mc(uid, 2, f"母比率 p = {p0} の母集団から大きさ {n} の無作為標本を抽出するとき、標本比率 R の標準偏差 σ(R) はどれか。", se_str,
                  [str(float(se_str) * 2).rstrip("0").rstrip("."), str(float(se_str) / 2).rstrip("0").rstrip("."), p0],
                  f"σ(R) = √(p(1-p)/n) = √({p0}×{1-float(p0):.1f}/{n}) = {se_str}。")

    # ○× (d1/d2/d3)
    u2_ox = [
        (1, "期待値 E(X) は、確率変数 X が実際に必ずとる値の1つである。", False, "例えばサイコロの目の期待値 3.5 のように、X がとり得ない値になることもある。"),
        (1, "分散 V(X) は常に 0 以上であり、負の値をとることはない。", True, "V(X) = E((X - E(X))^2) であり、2乗の平均なので常に V(X) >= 0。"),
        (1, "V(X + 5) = V(X) + 5 が常に成り立つ。", False, "定数を足しても散らばりは変わらないため、V(X + 5) = V(X) である。"),
        (1, "正規分布 N(m, σ^2) のグラフは、平均 m を大きくすると形を変えずに右へ平行移動する。", True, "m は位置母数であり、σ が一定なら形は変わらず平行移動する。"),
        (1, "確率変数 X がとり得る値すべてに 2 を掛けると、標準偏差 σ(2X) はもとの 2 倍になる。", True, "σ(aX) = |a|σ(X) より σ(2X) = 2σ(X)。"),
        (1, "母集団のすべての要素を調べる調査を「標本調査」という。", False, "すべて調べるのは「全数調査（悉皆調査）」であり、一部を調べるのが「標本調査」。"),
        (1, "二項分布 B(n, p) において、試行回数 n を大きくすると平均 np も大きくなる（p > 0）。", True, "E(X) = np なので p > 0 なら n に比例して増加する。"),
        (1, "2つの確率変数 X, Y について、E(X + Y) = E(X) + E(Y) は X と Y が独立でないときは成り立たない。", False, "期待値の加法性 E(X + Y) = E(X) + E(Y) は独立でなくても常に成り立つ。"),
        (2, "2つの独立な確率変数 X, Y に対して、V(X - Y) = V(X) - V(Y) が成り立つ。", False, "V(X - Y) = V(X) + (-1)^2 V(Y) = V(X) + V(Y) である。"),
        (2, "母平均 m、母分散 σ^2 の母集団から大きさ n の無作為標本を抽出するとき、標本平均 X̄ の分散は σ^2 / n である。", True, "V(X̄) = σ^2 / n が成り立つ。"),
        (2, "標準正規分布 N(0, 1) において、P(Z >= 1.96) は約 0.05 である。", False, "両側確率 P(|Z| >= 1.96) ≈ 0.05 であり、片側 P(Z >= 1.96) ≈ 0.025 である。"),
        (2, "大数の法則とは、試行回数（標本数）を十分大きくすると、標本平均が母平均に確率的に近づく法則である。", True, "n -> ∞ で任意の ε > 0 に対し P(|X̄ - m| < ε) -> 1 となる。"),
        (2, "仮説検定で有意水準を 5% から 1% に厳しくすると、帰無仮説はより棄却されやすくなる。", False, "棄却域が狭くなるため、帰無仮説は棄却されにくくなる（より強い証拠が必要）。"),
        (3, "母集団が正規分布に従わなくても、標本の大きさ n が十分大きければ標本平均 X̄ の分布は近似的に正規分布に従う（中心極限定理）。", True, "有限の分散をもつ母集団であれば中心極限定理により N(m, σ^2/n) に近づく。"),
        (3, "標本平均 X̄ から作った 95% 信頼区間 [a, b] について、「真の母平均 m がこの区間に入る確率が 95% である」という表現は厳密には正しい。", False, "m は定数であり確率変数ではない。「同じ手順で作る区間の 95% が m を含む」が厳密な意味。"),
        (3, "二項分布 B(n, p) において、n が大きくても p が非常に小さいとき（例: np = 1）、正規分布での近似精度は低い。", True, "np と n(1-p) の両方が十分大きい（目安として 5 以上）ことが正規近似の条件。"),
        (3, "標本分散 S^2 = (1/n)Σ(X_i - X̄)^2 の期待値 E(S^2) は母分散 σ^2 に厳密に一致する。", False, "E(S^2) = ((n-1)/n)σ^2 となり過小評価される（一致するのは n-1 で割った不偏分散）。"),
        (3, "対立仮説を「p ≠ p_0」とする検定は両側検定であり、「p > p_0」とする検定は片側検定である。", True, "大小の両方向を見るのが両側検定、一方向のみを見るのが片側検定である。"),
    ]
    for d, st, ok, ex in u2_ox:
        bb.add_ox(uid, d, st, ok, ex)


def generate_bank_mathB() -> list[dict]:
    bb = BankBuilder("mathB", seed=202612063)
    gen_u1(bb)
    gen_u2(bb)
    return bb.finalize(UNIT_TARGETS, "bk-mathB")


def main() -> None:
    questions = generate_bank_mathB()
    out_path = ROOT / "data" / "questions_bank_mathB.json"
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
