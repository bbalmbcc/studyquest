"""数学C（mathC）大規模問題バンクジェネレータ（801問）。

既存 199問（d1=48, d2=102, d3=49）と合算して
合計 1,000問（d1=334, d2=333, d3=333）となるように
801問（d1=286, d2=231, d3=284）を生成し、`data/questions_bank_mathC.json` に出力する。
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

# 単元ごとの追加問題数目標 (d1, d2, d3) -> 合計 (286, 231, 284) = 801
UNIT_TARGETS: dict[str, tuple[int, int, int]] = {
    "mathC-u1": (143, 112, 145),  # 400 (既存 100 -> 計 500)
    "mathC-u2": (143, 119, 139),  # 401 (既存 99 -> 計 500)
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


def fmt_vec(*coords: int | Fraction) -> str:
    return "(" + ", ".join(fmt_frac(c) for c in coords) + ")"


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


def sqrt_alts(expr: str) -> list[str]:
    if "√" not in expr:
        return []
    alt = re.sub(r"√(\d+)", r"sqrt(\1)", expr)
    return [alt] if alt != expr else []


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
# mathC-u1: ベクトル (400問: d1=143, d2=112, d3=145)
# ============================================================

def gen_u1(bb: BankBuilder) -> None:
    uid = "mathC-u1"

    # 1) 2点からベクトル成分 AB、大きさ、平行・垂直条件、1次結合 (d1/d2)
    vecs = [(1, 2), (2, -3), (-3, 4), (4, 1), (-2, -5), (3, 5), (-4, 3), (5, -2), (1, -4), (-5, 1)]
    for i in range(len(vecs)):
        for j in range(i + 1, len(vecs)):
            ax, ay = vecs[i]
            bx, by = vecs[j]
            abx, aby = bx - ax, by - ay
            dot = ax * bx + ay * by
            bb.add_write(uid, 1, f"2点 A({ax}, {ay}), B({bx}, {by}) について、ベクトル AB の成分を (x, y) の形で表せ。", fmt_vec(abx, aby),
                         f"AB = B - A = ({bx}-({ax}), {by}-({ay})) = {fmt_vec(abx, aby)}。")
            bb.add_write(uid, 1, f"2つのベクトル a = {fmt_vec(ax, ay)}, b = {fmt_vec(bx, by)} の内積 a・b を求めよ。", str(dot),
                         f"a・b = ({ax})({bx}) + ({ay})({by}) = {dot}。")
            # 1次結合の選択
            ans_c = fmt_vec(2 * ax - bx, 2 * ay - by)
            bb.add_mc(uid, 1, f"a = {fmt_vec(ax, ay)}, b = {fmt_vec(bx, by)} のとき、2a - b を成分で表したものはどれか。", ans_c,
                      [fmt_vec(2 * ax + bx, 2 * ay + by), fmt_vec(ax - 2 * bx, ay - 2 * by), fmt_vec(2 * bx - ax, 2 * by - ay)],
                      f"成分ごとに 2({ax})-({bx}) = {2*ax-bx}, 2({ay})-({by}) = {2*ay-by} より {ans_c}。")

    # 垂直条件 (x1, y1) ⊥ (x2, k) (d1)
    for x1, y1 in [(2, 3), (3, -4), (-4, 5), (5, 2), (6, -3), (-3, 7), (4, 9), (-5, -2)]:
        for m in [-2, -1, 1, 2, 3]:
            x2 = m * y1
            if x2 == 0:
                continue
            k = -m * x1
            bb.add_write(uid, 1, f"2つのベクトル a = {fmt_vec(x1, y1)} と b = ({x2}, k) が垂直になるとき、実数 k の値を求めよ。", str(k),
                         f"垂直条件 a・b = 0 より {x1}×({x2}) + ({y1})k = 0、よって k = {k}。")

    # 同じ向きの単位ベクトル (d1/d2 選択)
    for x, y, r in [(3, 4, 5), (-3, 4, 5), (5, -12, 13), (-8, 15, 17), (7, 24, 25), (6, -8, 10), (-12, -5, 13)]:
        ux, uy = Fraction(x, r), Fraction(y, r)
        ans = fmt_vec(ux, uy)
        bb.add_mc(uid, 1, f"ベクトル a = {fmt_vec(x, y)} と同じ向きの単位ベクトルはどれか。", ans,
                  [fmt_vec(-ux, -uy), fmt_vec(uy, -ux), fmt_vec(Fraction(x, r * r), Fraction(y, r * r))],
                  f"|a| = √({x}^2+{y}^2) = {r} なので単位ベクトルは a/|a| = {ans}。")

    # 大きさ |a| と |b| となす角 θ から内積と |a + b|^2, |2a - b|^2 (d2/d3)
    ang_cases = [
        ("60°", Fraction(1, 2)), ("120°", Fraction(-1, 2)), ("45°", None), ("90°", Fraction(0))
    ]
    for la in [2, 3, 4, 6]:
        for lb in [2, 4, 5, 6]:
            for ang_s, cos_f in ang_cases:
                if cos_f is None:
                    continue
                dot = la * lb * cos_f
                if dot.denominator != 1:
                    continue
                d_val = dot.numerator
                bb.add_write(uid, 1, f"|a| = {la}, |b| = {lb} で、a と b のなす角が {ang_s} のとき、内積 a・b を求めよ。", str(d_val),
                             f"a・b = |a||b|cos{ang_s} = {la}×{lb}×({fmt_frac(cos_f)}) = {d_val}。")
                sq_sum = la * la + 2 * d_val + lb * lb
                bb.add_write(uid, 2, f"|a| = {la}, |b| = {lb} で、a と b のなす角が {ang_s} のとき、|a + b|^2 の値を求めよ。", str(sq_sum),
                             f"|a+b|^2 = |a|^2 + 2a・b + |b|^2 = {la}^2 + 2×({d_val}) + {lb}^2 = {sq_sum}。")
                sq_2m = 4 * la * la - 4 * d_val + lb * lb
                bb.add_write(uid, 3, f"|a| = {la}, |b| = {lb} で、a と b のなす角が {ang_s} のとき、|2a - b|^2 の値を求めよ。", str(sq_2m),
                             f"|2a-b|^2 = 4|a|^2 - 4a・b + |b|^2 = 4×{la}^2 - 4×({d_val}) + {lb}^2 = {sq_2m}。")

    # 1次結合の分解 c = s a + t b (d2)
    for ax, ay, bx, by in [(1, 2, 3, -1), (2, 1, -1, 3), (3, 2, 1, 4), (2, -1, 1, 2)]:
        for s in [-2, -1, 2, 3]:
            for t in [-2, 1, 2, 3]:
                if s == 0 or t == 0:
                    continue
                cx, cy = s * ax + t * bx, s * ay + t * by
                bb.add_write(uid, 2, f"a = {fmt_vec(ax, ay)}, b = {fmt_vec(bx, by)}, c = {fmt_vec(cx, cy)} について c = sa + tb と表すとき、s + t の値を求めよ。", str(s + t),
                             f"{fmt_poly([(ax, 's'), (bx, 't')])} = {cx}, {fmt_poly([(ay, 's'), (by, 't')])} = {cy} を解くと s = {s}, t = {t}。よって s + t = {s+t}。")
                bb.add_mc(uid, 2, f"a = {fmt_vec(ax, ay)}, b = {fmt_vec(bx, by)}, c = {fmt_vec(cx, cy)} について c = sa + tb と表すとき、(s, t) の組はどれか。",
                          f"({s}, {t})",
                          [f"({t}, {s})", f"({-s}, {t})", f"({s}, {-t})"],
                          f"成分を比較して連立方程式を解くと s = {s}, t = {t}。")

    # 2) ベクトルによる三角形の面積・|a + t b| の最小値・正射影 (d2/d3)
    for ax, ay, bx, by in [(3, 1, 1, 4), (4, -2, 1, 3), (-2, 5, 3, 1), (5, 2, -1, 4), (2, 3, 5, -1), (3, -4, 2, 5)]:
        area2 = abs(ax * by - ay * bx)
        area = Fraction(area2, 2)
        bb.add_write(uid, 2, f"2つのベクトル OA = {fmt_vec(ax, ay)}, OB = {fmt_vec(bx, by)} で作られる三角形 OAB の面積を求めよ（既約分数または整数）。", fmt_frac(area),
                     f"面積公式 S = (1/2)|x1 y2 - y1 x2| = (1/2)|({ax})({by}) - ({ay})({bx})| = {fmt_frac(area)}。")

    # |a + t b|^2 の最小値 (d2/d3)
    for ax, ay in [(3, 4), (-2, 5), (4, -1), (1, 6), (-3, 2)]:
        for bx, by in [(1, 0), (0, 1), (1, 1), (1, -1), (2, 1)]:
            # |a + tb|^2 = |b|^2 t^2 + 2(a・b)t + |a|^2
            b2 = bx*bx + by*by
            dot = ax*bx + ay*by
            a2 = ax*ax + ay*ay
            min_sq = Fraction(a2) - Fraction(dot * dot, b2)
            t_opt = Fraction(-dot, b2)
            if min_sq.denominator == 1:
                bb.add_write(uid, 3, f"a = {fmt_vec(ax, ay)}, b = {fmt_vec(bx, by)} で t が実数を動くとき、|a + tb|^2 の最小値を求めよ。", str(min_sq.numerator),
                             f"|a+tb|^2 = {fmt_poly([(b2, 't^2'), (2*dot, 't'), (a2, '')])}。平方完成により t = {fmt_frac(t_opt)} で最小値 {min_sq.numerator}。")
                bb.add_mc(uid, 2, f"a = {fmt_vec(ax, ay)}, b = {fmt_vec(bx, by)} のとき、|a + tb| を最小にする実数 t の値はどれか。", fmt_frac(t_opt),
                          [fmt_frac(-t_opt) if t_opt != 0 else "1", fmt_frac(t_opt + 1), fmt_frac(t_opt - 1)],
                          f"a + tb と b が垂直すなわち (a + tb)・b = 0 となるとき最小。t = -(a・b)/|b|^2 = {fmt_frac(t_opt)}。")

    # 三角形内部の点 P: p PA + q PB + r PC = 0 -> 面積比 (d3)
    for p, q, r in [(1, 2, 3), (2, 3, 4), (1, 3, 5), (2, 1, 5), (3, 4, 5), (1, 4, 3), (2, 5, 3)]:
        s = p + q + r
        ratio_bc = Fraction(p, s)
        bb.add_write(uid, 3, f"△ABC の内部に点 P があり、{p}PA + {q}PB + {r}PC = 0（ベクトル方程式）を満たしているとき、面積比 △PBC / △ABC を既約分数で答えよ。", fmt_frac(ratio_bc),
                     f"AP = ({q}AB + {r}AC)/{s} より P は辺 BC から頂点 A 側に比 {p}:{q+r} の位置にあり、△PBC : △PCA : △PAB = {p}:{q}:{r}。よって {fmt_frac(ratio_bc)}。")
        bb.add_mc(uid, 3, f"△ABC の内部の点 P が {p}PA + {q}PB + {r}PC = 0（ベクトル）を満たすとき、面積比 △PBC : △PCA : △PAB はどれか。",
                  f"{p} : {q} : {r}",
                  [f"{q} : {r} : {p}", f"{r} : {p} : {q}", f"{q+r} : {r+p} : {p+q}"],
                  f"P の重心座標の性質より面積比 △PBC : △PCA : △PAB は各係数の比 {p} : {q} : {r} に一致する。")

    # 交点の位置ベクトル s OA + t OB (d2/d3)
    # 辺 OA を m1:n1 に内分する点 D、辺 OB を m2:n2 に内分する点 E。AD と BE ではなく OD と AE? いや C = (m1/(m1+n1))a, D = (m2/(m2+n2))b で AD と BC の交点 P!
    # P on AD: OP = (1-u)a + u * r2 * b, P on BC: OP = v * r1 * a + (1-v)b
    for m1, n1 in [(1, 2), (2, 1), (1, 3), (3, 1), (2, 3)]:
        for m2, n2 in [(1, 2), (2, 1), (1, 3), (2, 3)]:
            r1 = Fraction(m1, m1 + n1)
            r2 = Fraction(m2, m2 + n2)
            # (1-u) = v * r1, u * r2 = 1 - v => 1 - u = r1(1 - u r2) => 1 - u = r1 - r1*r2*u => u(1 - r1*r2) = 1 - r1
            u = (1 - r1) / (1 - r1 * r2)
            s_coef = 1 - u
            t_coef = u * r2
            bb.add_write(uid, 3, f"△OAB において OA = a, OB = b とし、辺 OA を {m1}:{n1} に内分する点を C、辺 OB を {m2}:{n2} に内分する点を D とする。線分 AD と線分 BC の交点を P とし OP = sa + tb と表すとき、s + t の値を既約分数で答えよ。", fmt_frac(s_coef + t_coef),
                         f"OC = ({fmt_frac(r1)})a, OD = ({fmt_frac(r2)})b。P が AD 上・BC 上にある条件から連立すると s = {fmt_frac(s_coef)}, t = {fmt_frac(t_coef)}。和は {fmt_frac(s_coef+t_coef)}。")
            bb.add_mc(uid, 3, f"△OAB で辺 OA を {m1}:{n1} に内分する点を C、辺 OB を {m2}:{n2} に内分する点を D とするとき、線分 AD と BC の交点 P について OP を a=OA, b=OB で表したものはどれか。",
                      f"({fmt_frac(s_coef)})a + ({fmt_frac(t_coef)})b",
                      [f"({fmt_frac(t_coef)})a + ({fmt_frac(s_coef)})b",
                       f"({fmt_frac(r1)})a + ({fmt_frac(r2)})b",
                       f"({fmt_frac(s_coef/2)})a + ({fmt_frac(t_coef)})b"],
                      f"P が線分 AD 上と線分 BC 上にあることから s={fmt_frac(s_coef)}, t={fmt_frac(t_coef)}。")

    # 3) 空間ベクトル・空間座標・共面条件・球面・垂線の足 (d1/d2/d3)
    space_vecs = [(1, 2, 2), (2, -1, 2), (2, 3, 6), (1, 4, 8), (3, 4, 12), (-2, 6, 3), (4, 4, 7), (1, -2, 2)]
    for i, (x1, y1, z1) in enumerate(space_vecs):
        norm = math.isqrt(x1*x1 + y1*y1 + z1*z1)
        bb.add_write(uid, 1, f"空間ベクトル a = {fmt_vec(x1, y1, z1)} の大きさ |a| を求めよ。", str(norm),
                     f"|a| = √(({x1})^2 + ({y1})^2 + ({z1})^2) = √{norm*norm} = {norm}。")
        # 対称点 (d1 選択)
        bb.add_mc(uid, 1, f"空間座標における点 P{fmt_vec(x1, y1, z1)} と xy 平面に関して対称な点の座標はどれか。", fmt_vec(x1, y1, -z1),
                  [fmt_vec(-x1, -y1, z1), fmt_vec(-x1, -y1, -z1), fmt_vec(x1, -y1, z1)],
                  f"xy 平面に関する対称点は z 座標の符号のみ反転するため {fmt_vec(x1, y1, -z1)}。")
        for j in range(i + 1, len(space_vecs)):
            x2, y2, z2 = space_vecs[j]
            dot = x1*x2 + y1*y2 + z1*z2
            bb.add_write(uid, 1, f"2つの空間ベクトル a = {fmt_vec(x1, y1, z1)}, b = {fmt_vec(x2, y2, z2)} の内積 a・b を求めよ。", str(dot),
                         f"a・b = ({x1})({x2}) + ({y1})({y2}) + ({z1})({z2}) = {dot}。")

    # 球面と xy 平面との交円の半径 (d2)
    for cx, cy, cz in [(1, -2, 3), (2, 3, -4), (-1, 5, 5), (0, -3, 6), (3, 1, -8)]:
        for r, r_circle in [(5, 4), (5, 3), (13, 12), (13, 5), (10, 8), (10, 6)]:
            if abs(cz) >= r:
                continue
            if cz * cz + r_circle * r_circle == r * r:
                bb.add_write(uid, 2, f"中心 {fmt_vec(cx, cy, cz)}、半径 {r} の球面が xy 平面（z = 0）と交わってできる円の半径を求めよ。", str(r_circle),
                             f"中心と xy 平面の距離は |{cz}| = {abs(cz)}。三平方の定理より交円の半径は √({r}^2 - {abs(cz)}^2) = {r_circle}。")

    # 4点 A, B, C, D の共面条件 (d3)
    for s, t in [(1, 1), (2, -1), (-1, 2), (2, 1), (1, 2), (3, -2), (-2, 3)]:
        for ax, ay, az in [(1, 0, 1), (0, 1, 2), (1, 1, 0)]:
            ab = (1, 2, -1)
            ac = (2, -1, 3)
            bx, by, bz = ax + ab[0], ay + ab[1], az + ab[2]
            cx, cy, cz = ax + ac[0], ay + ac[1], az + ac[2]
            dx, dy, dz = ax + s * ab[0] + t * ac[0], ay + s * ab[1] + t * ac[1], az + s * ab[2] + t * ac[2]
            bb.add_write(uid, 3, f"空間の4点 A{fmt_vec(ax, ay, az)}, B{fmt_vec(bx, by, bz)}, C{fmt_vec(cx, cy, cz)}, D({dx}, {dy}, z) が同一平面上にあるとき、z の値を求めよ。", str(dz),
                         f"AD = s AB + t AC として x, y 成分を連立すると s = {s}, t = {t}。z 成分より z = {az} + ({s})({ab[2]}) + ({t})({ac[2]}) = {dz}。")

    # 3軸上の点 A(a,0,0), B(0,b,0), C(0,0,c) が作る平面 ABC に原点から下ろした垂線の長さ OH (d3)
    # 1/OH^2 = 1/a^2 + 1/b^2 + 1/c^2
    # 綺麗な有理数になる組: (a, b, c) = (2, 2, 1) -> 1/4+1/4+1 = 3/2 (no); (2, 3, 6) -> 1/4+1/9+1/36 = 14/36;
    # (1, 2, 2) -> 1 + 1/4 + 1/4 = 3/2; (2, 2, 1)?
    # ピタゴラス4つ組: 1/OH^2 = (b^2c^2 + c^2a^2 + a^2b^2)/(abc)^2 -> (a,b,c) = (2,3,6)? いや (3,4,12)? (2,3,6): (36+16+9)=61;
    # (1, 1, 1) -> OH = 1/√3 = √3/3; (2, 2, 2) -> 2/√3;
    # 1/a^2 + 1/b^2 + 1/c^2 = 平方数になる例: (3, 6, 2) -> 1/9+1/36+1/4 = (4+1+9)/36; (6, 6, 3) -> 1/36+1/36+1/9 = 6/36=1/6 -> √6
    # Wait: a=2, b=3, c=6 のとき S_ABC = 1/2 √(9*36 + 4*36 + 4*9) = 1/2 √484 = 1/2 * 22 = 11?? Check: 324+144+36=504 (not sq).
    # What about (a, b, c) = (2, 6, 3)? 4*36 + 36*9 + 9*4 = 144+324+36=504.
    # Let's search integer (a,b,c) where a^2 b^2 + b^2 c^2 + c^2 a^2 is a perfect square!
    # Example: (1, 2, 2) -> 4 + 16 + 4 = 24; (2, 3, 6)? Wait (1, 2, 2)? (a,b,c) = (1, 1, 1/2)...
    # Actually (2, 4, 4) -> 16+64+256... Wait: (a, b, c) = (2, 2, 1) => 16+4+4=24; (3, 4, 12)? Wait (3,4,0) is 2D.
    # Let's compute exact √(b^2c^2 + c^2a^2 + a^2b^2) / (abc) or just use clean fractions/sqrts!
    for a, b, c in [(2, 2, 1), (3, 3, 2), (4, 4, 2), (2, 4, 4), (3, 6, 6), (6, 6, 3)]:
        # 四面体 OABC の体積 V = abc/6, △ABC の面積 S = (1/2)√(a^2b^2 + b^2c^2 + c^2a^2)
        # 例: (2, 4, 4): 4^2*4^2 + 2^2*4^2 + 2^2*4^2 = 256+64+64 = 384; (3,6,6): 1296+324+324=1944
        # もし a=2, b=2, c=1 -> a^2b^2+b^2c^2+c^2a^2 = 16+4+4 = 24 -> S = √6, V = 2/3 -> OH = 2/√6 = √6/3
        # もっと綺麗なのは (a, b, c) = (2, 3, 6) でなく、1/a^2+1/b^2+1/c^2 の逆数平方根ではなく
        # 「四面体 OABC の体積 V」を問う（d2）か、「OH^2 の逆数」または 綺麗な平方根になる組 (a, b, c) = (1, 1, 1), (2, 2, 2), (3, 3, 3), (6, 6, 6), (2, 3, 2)...
        vol = Fraction(a * b * c, 6)
        bb.add_write(uid, 2, f"空間の4点 O(0,0,0), A({a},0,0), B(0,{b},0), C(0,0,{c}) を頂点とする四面体 OABC の体積を求めよ（既約分数または整数）。", fmt_frac(vol),
                     f"3辺 OA, OB, OC が互いに直交するため体積 V = (1/6)×{a}×{b}×{c} = {fmt_frac(vol)}。")

    # (3, 4, 12)? Let's check: (2, 3, 6) -> 1/OH^2 = 1/4+1/9+1/36 = 14/36.
    # What about (1, 2, 2)? Wait: if a=b=2, c=1: 1/4+1/4+1 = 3/2.
    # If a=2, b=2, c=2 -> OH = 2/√3 = 2√3/3.
    # If a=3, b=6, c=2 -> 1/9+1/36+1/4 = 14/36.
    # What about 1/2^2 + 1/3^2 + ... Actually 1/3^2 + 1/4^2 + 1/12^2? 1/9 + 1/16 + 1/144 = (16+9+1)/144 = 26/144.
    # What about 1/1^2 + 1/2^2 + 1/2^2 = 1 + 1/4 + 1/4 = 3/2.
    # What about 1/2^2 + 1/2^2 + 1/2^2 = 3/4.
    # What about 1/3^2 + 1/6^2 + 1/6^2 = 4/36 + 1/36 + 1/36 = 6/36 = 1/6.
    # What about 1/6^2 + 1/3^2 + 1/2^2 ... wait: 1/4 + 1/9 + 1/36 = 14/36.
    # What about (a,b,c) = (2, 3, 6)? Wait: 1/a^2+1/b^2+1/c^2 = 1/k^2:
    # (3, 6, 6)? No, (2, 3, 6)? No, (a,b,c) = (3, 4, 12)? No, (6, 10, 15)? 1/36 + 1/100 + 1/225 = (25+9+4)/900 = 38/900.
    # Wait: (3, 4, ...) -> 1/9 + 1/16 = 25/144 = (5/12)^2! So if c=12? No, 1/9+1/16 = (5/12)^2, and 5^2 + 12^2 = 13^2 -> we want (5/12)^2 + 1/c^2 = square:
    # Multiply by 144: 25 + (12/c)^2 -> if c = 1, 25+144 = 169 = 13^2!
    # CHECK THAT! (a, b, c) = (3, 4, 1) -> 1/9 + 1/16 + 1 = (16 + 9 + 144)/144 = 169/144 = (13/12)^2 => OH = 12/13!!
    # Brilliant! Also any scalar multiple k*(3, 4, 1) gives OH = 12k/13!
    # Similarly (5, 12, 1): 1/25 + 1/144 + 1 = (144+25+3600)/3600 = 3769/3600 (no, 5/12->13/60->13^2+60^2=3769). Wait: 1/a^2+1/b^2 = (p/q)^2 -> (3, 4, 12/5)? Or (15, 20, 5), (6, 8, 2), (9, 12, 3), (12, 16, 4), (15, 20, 5), (18, 24, 6)!
    # Also (2, 2, 1)? No. What about (6, 3, 2)? Wait: 1/36+1/9+1/4 = 14/36.
    # What about (4, 4, 2)? 1/16+1/16+1/4 = 6/16.
    # What about (a, b, c) = (6, 12, 4): 1/36+1/144+1/16 = (4+1+9)/144 = 14/144.
    # What about 1/12^2 + 1/15^2 + ... -> (12, 15, 20)? 1/144+1/225+1/400 = (25+16+9)/3600 = 50/3600.
    # Let's use k*(3, 4, 1) for k in [1, 2, 3, 4, 5, 6] AND general OH = 12k/13, plus another nice family:
    # Check 1/a^2 + 1/b^2 + 1/c^2 = (d/lcm)^2:
    # (12, 15, 4): wait 1/144+1/225 = (25+16)/3600 (41 not sq).
    # (5, 12, ...): 1/25+1/144 = 169/3600 = (13/60)^2! We need 13^2 + (60/c)^2 = sq! (13, 84, 85): if 60/c = 84? No. (13, ...)? Wait 60/c -> c divides 60? If 60/c = 84 no. What if (12, 35, 37) or (8, 15, 17): 1/64+1/225 = 289/(120)^2 = (17/120)^2! 17^2 + 144^2 = 145^2!
    # Wait: (3, 4, 1) gives OH = 12/13; (4, 4, 2) no; (2, 3, ...)? Wait: (1, 2, 2) gives OH = 2/√6 = √6/3.
    for k in [1, 2, 3, 4, 5]:
        a, b, c = 3 * k, 4 * k, k
        oh = Fraction(12 * k, 13)
        bb.add_write(uid, 3, f"空間の3点 A({a}, 0, 0), B(0, {b}, 0), C(0, 0, {c}) を通る平面 ABC に原点 O から下ろした垂線の長さ OH を既約分数で求めよ。", fmt_frac(oh),
                     f"四面体 OABC の体積と平面の法線（または 1/OH^2 = 1/{a}^2 + 1/{b}^2 + 1/{c}^2 = 169/{144*k*k}）より OH = {fmt_frac(oh)}。")

    # 2つのベクトルが張る平行四辺形/領域の面積・球面の方程式 (d1/d2/d3)
    for cx, cy, cz in [(1, -2, 3), (-2, 1, 4), (3, 0, -2), (-1, -3, 2), (2, 2, -5)]:
        for r in [2, 3, 4, 5]:
            # 中心 (cx, cy, cz), 半径 r の球面
            def sq_t(var: str, v: int) -> str:
                return f"{var}^2" if v == 0 else (f"({var} - {v})^2" if v > 0 else f"({var} + {-v})^2")
            eq = f"{sq_t('x', cx)} + {sq_t('y', cy)} + {sq_t('z', cz)} = {r*r}"
            bb.add_mc(uid, 1, f"球面の方程式 {eq} が表す球の中心と半径の組合せはどれか。",
                      f"中心 {fmt_vec(cx, cy, cz)}、半径 {r}",
                      [f"中心 {fmt_vec(-cx, -cy, -cz)}、半径 {r}",
                       f"中心 {fmt_vec(cx, cy, cz)}、半径 {r*r}",
                       f"中心 {fmt_vec(-cx, -cy, -cz)}、半径 {r*r}"],
                      f"標準形 (x-a)^2 + (y-b)^2 + (z-c)^2 = r^2 より中心 {fmt_vec(cx, cy, cz)}、半径 {r}。")

    # 球面の接平面の方程式 (d3)
    for px, py, pz, r in [(1, 2, 2, 3), (2, -1, 2, 3), (2, 3, 6, 7), (-2, 6, 3, 7), (1, 4, 8, 9)]:
        # x^2 + y^2 + z^2 = r^2 上の点 (px, py, pz) の接平面: px x + py y + pz z = r^2
        ans = f"{fmt_poly([(px, 'x'), (py, 'y'), (pz, 'z')])} = {r*r}"
        bb.add_mc(uid, 3, f"球面 x^2 + y^2 + z^2 = {r*r} 上の点 {fmt_vec(px, py, pz)} における接平面の方程式はどれか。", ans,
                  [f"{fmt_poly([(px, 'x'), (-py, 'y'), (pz, 'z')])} = {r*r}",
                   f"{fmt_poly([(px, 'x'), (py, 'y'), (pz, 'z')])} = {r}",
                   f"{fmt_poly([(px, 'x'), (py, 'y'), (-pz, 'z')])} = {r*r}"],
                  f"球面上の点 (x1, y1, z1) における接平面は x1 x + y1 y + z1 z = r^2 より {ans}。")

    # 空間内の平行六面体・重心・内分点 (d1/d2)
    for ax, ay, az, bx, by, bz, cx, cy, cz in [
        (1, 2, 3, 4, -1, 2, -2, 5, 1),
        (2, 0, -1, -1, 4, 3, 5, 2, 4),
        (-3, 2, 5, 6, 1, -2, 0, 3, 3),
        (4, -2, 1, 2, 5, 3, -3, 0, 5),
        (0, 3, 2, 3, -3, 4, 6, 3, -3),
    ]:
        gx, gy, gz = Fraction(ax + bx + cx, 3), Fraction(ay + by + cy, 3), Fraction(az + bz + cz, 3)
        bb.add_write(uid, 1, f"空間の3点 A{fmt_vec(ax, ay, az)}, B{fmt_vec(bx, by, bz)}, C{fmt_vec(cx, cy, cz)} を頂点とする三角形 ABC の重心の座標を (x, y, z) の形で答えよ。",
                     fmt_vec(gx, gy, gz),
                     f"3頂点の各座標の平均をとると {fmt_vec(gx, gy, gz)}。")
        # 四面体 OABC の重心 (0+a+b+c)/4 (d2)
        gx4, gy4, gz4 = Fraction(ax + bx + cx, 4), Fraction(ay + by + cy, 4), Fraction(az + bz + cz, 4)
        bb.add_write(uid, 2, f"原点 O(0,0,0) と3点 A{fmt_vec(ax, ay, az)}, B{fmt_vec(bx, by, bz)}, C{fmt_vec(cx, cy, cz)} を頂点とする四面体 OABC の重心の座標を (x, y, z) の形で答えよ。",
                     fmt_vec(gx4, gy4, gz4),
                     f"四面体の重心は 4 頂点の座標の平均 (OA+OB+OC)/4 = {fmt_vec(gx4, gy4, gz4)}。")

    # ベクトルのなす角 θ 選択 (d2)
    angle_pairs = [
        ((1, 0), (1, 1), "45°"), ((1, 1), (-1, 1), "90°"), ((1, 0), (-1, 1), "135°"),
        ((1, 0), (0, 1), "90°"), ((2, 0), (-1, 0), "180°"), ((1, 2), (2, 4), "0°"),
        ((1, 2), (-2, 1), "90°"), ((3, 4), (-4, 3), "90°"), ((2, 2), (0, 3), "45°"),
    ]
    for a, b, ans_deg in angle_pairs:
        bb.add_mc(uid, 2, f"2つのベクトル a = {fmt_vec(*a)}, b = {fmt_vec(*b)} のなす角はどれか。", ans_deg,
                  [o for o in ["0°", "30°", "45°", "60°", "90°", "120°", "135°", "180°"] if o != ans_deg],
                  f"cosθ = (a・b)/(|a||b|) を計算すると θ = {ans_deg}。")

    # ○× (d1/d2/d3)
    u1_ox = [
        (1, "ベクトルは「向き」と「大きさ」の2つの要素で決まり、位置は関係しない。", True, "平行移動して向きと大きさが同じであれば同じベクトルとみなす。"),
        (1, "2つの0でないベクトル a, b の内積 a・b が 0 のとき、a と b は平行である。", False, "内積が 0 のとき、a と b は「垂直（直交）」である。"),
        (1, "零ベクトル 0 の大きさ |0| は 0 であり、向きは定まっていない。", True, "零ベクトルは大きさ 0 で向きは任意（定めない）と約束する。"),
        (1, "同じ向きの2つのベクトル a, b の内積は |a||b| に等しい。", True, "なす角が 0° なので cos0° = 1 より a・b = |a||b|。"),
        (1, "空間内の点 (1, -2, 3) を z 軸に関して対称移動した点は (-1, 2, 3) である。", True, "z 軸対称では z 座標はそのままで x, y 座標の符号が反転する。"),
        (1, "ベクトル a と実数 k に対して、|ka| = k|a| が常に成り立つ。", False, "k < 0 のときは負になるため、正しくは |ka| = |k||a| である。"),
        (2, "2つのベクトル a, b が垂直で |a| = |b| が成り立つとき、|a + b| = |a - b| が成立する。", True, "|a+b|^2 = |a|^2+|b|^2+2a・b、|a-b|^2 = |a|^2+|b|^2-2a・b で内積 0 なら等しくなる。"),
        (2, "大きさが等しい2つのベクトル a, b（|a| = |b|）に対して、a + b と a - b は常に直交する。", True, "(a+b)・(a-b) = |a|^2 - |b|^2 = 0 より直交する。"),
        (2, "異なる3点 A, B, C について、位置ベクトルが OC = 0.4 OA + 0.6 OB を満たすとき、点 C は線分 AB 上にある。", True, "係数の和が 0.4 + 0.6 = 1 かつともに 0 以上なので、C は線分 AB を 3:2 に内分する点である。"),
        (2, "空間において、2直線が平行でなく交わらなければ、必ず同じ平面上にある。", False, "交わらず平行でもない2直線は「ねじれの位置」にあり、同一平面上にない。"),
        (2, "空間ベクトルにおいて、1つのベクトルに垂直な単位ベクトルはちょうど 2 個存在する。", False, "3次元空間では 1 つのベクトルに垂直な平面が存在するため、その平面上の単位ベクトルは無限個ある。"),
        (2, "ベクトル方程式 (p - a)・(p - b) = 0 は、線分 AB を直径とする円（または球面）を表す。", True, "AP ⊥ BP（または P=A, B）より円周角の定理から線分 AB を直径とする円/球面を表す。"),
        (3, "3つの空間ベクトル a, b, c が 1 次独立（同一平面上にない）のとき、空間の任意のベクトル p は p = sa + tb + uc とただ1通りに表せる。", True, "3次元空間の基底の分解の一意性そのものである。"),
        (3, "△ABC の外心 O について、OA + OB + OC = 0 が常に成り立つ。", False, "OA + OB + OC = 0 が成り立つのは外心ではなく「重心」G（ただし O が重心のとき）、すなわち重心基準の式である。"),
        (3, "空間内の4点 A, B, C, D について、OD = α OA + β OB + γ OC かつ α + β + γ = 1 が成り立つとき、D は平面 ABC 上にある。", True, "AD = β AB + γ AC と変形できるため共面条件を満たす。"),
        (3, "ベクトル方程式 |p - a| = |p - b| が表す図形は、2次元平面では線分 AB の垂直二等分線、3次元空間では線分 AB の垂直二等分面である。", True, "2点 A, B から等距離にある点の集合であるため。"),
    ]
    for d, st, ok, ex in u1_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # d3 追加充実: 正射影・空間内の点と球面の最大最小・平面との交点・領域面積比
    for ax, ay in [(3, 4), (5, 2), (-4, 3), (2, -5), (6, 1), (-3, -4)]:
        for bx, by in [(1, 2), (2, 1), (3, -1), (1, -2)]:
            # a の b への正射影ベクトル p = ((a・b)/|b|^2) b
            dot = ax * bx + ay * by
            b2 = bx * bx + by * by
            px = Fraction(dot * bx, b2)
            py = Fraction(dot * by, b2)
            ans = fmt_vec(px, py)
            bb.add_mc(uid, 3, f"ベクトル a = {fmt_vec(ax, ay)} の b = {fmt_vec(bx, by)} への正射影ベクトル p の成分はどれか。", ans,
                      [fmt_vec(Fraction(dot * ax, ax*ax+ay*ay), Fraction(dot * ay, ax*ax+ay*ay)),
                       fmt_vec(-px, -py) if ans != "(0, 0)" else "(1, 1)",
                       fmt_vec(Fraction(dot, b2), Fraction(dot, b2))],
                      f"正射影公式 p = ((a・b)/|b|^2) b = ({dot}/{b2}){fmt_vec(bx, by)} = {ans}。")

    for cx, cy, cz, c_norm in [(1, 2, 2, 3), (2, -1, 2, 3), (2, 3, 6, 7), (-2, 6, 3, 7), (3, 4, 12, 13)]:
        for r in [1, 2]:
            bb.add_write(uid, 3, f"中心 {fmt_vec(cx, cy, cz)}、半径 {r} の球面上の点 P と原点 O(0,0,0) の距離 OP の最大値を求めよ。", str(c_norm + r),
                         f"中心と原点の距離は {c_norm} なので、最大値は {c_norm} + {r} = {c_norm+r}。")
            bb.add_write(uid, 3, f"中心 {fmt_vec(cx, cy, cz)}、半径 {r} の球面上の点 P と原点 O(0,0,0) の距離 OP の最小値を求めよ。", str(c_norm - r),
                         f"中心と原点の距離は {c_norm} なので、最小値は {c_norm} - {r} = {c_norm-r}。")

    for k in [2, 3, 4, 5, 6]:
        # OP = s a + t b で 0 <= s <= 1, 0 <= t <= 1 の平行四辺形に対し、s >= 0, t >= 0, s + t <= k の三角形面積比 = k^2 / 2 (ただし基準△OABに対しては k^2 倍)
        # 1 <= s + t <= k (s >= 0, t >= 0) の面積は △OAB の (k^2 - 1) 倍！
        bb.add_mc(uid, 3, f"△OAB において OA = a, OB = b とし、OP = sa + tb が s >= 0, t >= 0, 1 <= s + t <= {k} を満たしながら動くとき、点 P が描く領域の面積は △OAB の面積の何倍か。",
                  f"{k*k - 1}倍",
                  [f"{k*k}倍", f"{k}倍", f"{2*k - 1}倍"],
                  f"0 <= s + t <= {k} の面積は △OAB の {k}^2 = {k*k} 倍、0 <= s + t <= 1 は 1 倍なので、その差は {k*k - 1} 倍。")

    # 空間直線と xy 平面との交点 (d3)
    for x1, y1, z1 in [(1, 2, 2), (2, -1, 3), (-1, 3, 4), (3, 1, -2)]:
        for vx, vy, vz in [(1, 1, -1), (2, -1, -1), (1, -2, 1)]:
            # P = (x1, y1, z1) + t(vx, vy, vz), z = 0 => t = -z1 / vz
            t = Fraction(-z1, vz)
            px = x1 + t * vx
            py = y1 + t * vy
            if px.denominator == 1 and py.denominator == 1:
                bb.add_write(uid, 3, f"空間内の点 A{fmt_vec(x1, y1, z1)} を通り、方向ベクトル d = {fmt_vec(vx, vy, vz)} に平行な直線が xy 平面（z = 0）と交わる点の座標を (x, y, z) の形で答えよ。",
                             fmt_vec(px, py, 0),
                             f"媒介変数表示 x={x1}+({vx})t, y={y1}+({vy})t, z={z1}+({vz})t に z = 0 を代入すると t = {fmt_frac(t)}。よって {fmt_vec(px, py, 0)}。")


# ============================================================
# mathC-u2: 平面上の曲線と複素数平面 (401問: d1=143, d2=119, d3=139)
# ============================================================

def gen_u2(bb: BankBuilder) -> None:
    uid = "mathC-u2"

    # 1) 放物線 y^2 = 4px, x^2 = 4py (d1/d2/d3)
    for p in [-5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6]:
        # y^2 = 4px -> 焦点 (p, 0), 準線 x = -p
        bb.add_write(uid, 1, f"放物線 y^2 = {4*p}x の焦点の座標を (x, y) の形で答えよ。", fmt_vec(p, 0),
                     f"y^2 = 4px と比較すると 4p = {4*p} より p = {p}。焦点は (p, 0) = {fmt_vec(p, 0)}。")
        bb.add_mc(uid, 1, f"放物線 y^2 = {4*p}x の準線の方程式はどれか。", f"x = {-p}",
                  [f"x = {p}", f"y = {-p}", f"y = {p}"],
                  f"p = {p} より準線は x = -p すなわち x = {-p}。")
        # x^2 = 4py -> 焦点 (0, p), 準線 y = -p
        bb.add_write(uid, 1, f"放物線 x^2 = {4*p}y の焦点の座標を (x, y) の形で答えよ。", fmt_vec(0, p),
                     f"x^2 = 4py より p = {p}。焦点は (0, p) = {fmt_vec(0, p)}。")

    # 放物線の平行移動・接線 (d2)
    for p in [1, 2, 3, -1, -2]:
        for x0, y0 in [(2, -1), (-3, 2), (1, 4), (-2, -3)]:
            # (y - y0)^2 = 4p(x - x0) -> 焦点 (x0 + p, y0)
            y_part = "y^2" if y0 == 0 else (f"(y - {y0})^2" if y0 > 0 else f"(y + {-y0})^2")
            x_part = "x" if x0 == 0 else (f"(x - {x0})" if x0 > 0 else f"(x + {-x0})")
            bb.add_write(uid, 2, f"放物線 {y_part} = {4*p}{x_part} の焦点の座標を (x, y) の形で答えよ。", fmt_vec(x0 + p, y0),
                         f"y^2 = {4*p}x を x 軸方向に {x0}, y 軸方向に {y0} 平行移動した放物線なので焦点は ({x0}+{p}, {y0}) = {fmt_vec(x0+p, y0)}。")

    # 放物線上の点における接線 (d2)
    for p in [1, 2, 3, 4]:
        for t in [-3, -2, -1, 1, 2, 3]:
            # x1 = p t^2, y1 = 2 p t on y^2 = 4px -> 接線 y1 y = 2p(x + x1)
            x1, y1 = p * t * t, 2 * p * t
            ans = f"{fmt_poly([(2*p, 'x'), (-y1, 'y'), (2*p*x1, '')])} = 0"
            # 約分版にするため g で割る
            a_l, b_l, c_l = 2 * p, -y1, 2 * p * x1
            g = math.gcd(math.gcd(abs(a_l), abs(b_l)), abs(c_l))
            a_l, b_l, c_l = a_l // g, b_l // g, c_l // g
            if a_l < 0:
                a_l, b_l, c_l = -a_l, -b_l, -c_l
            ans_s = f"{fmt_poly([(a_l, 'x'), (b_l, 'y'), (c_l, '')])} = 0"
            w1 = f"{fmt_poly([(a_l, 'x'), (-b_l, 'y'), (c_l, '')])} = 0"
            w2 = f"{fmt_poly([(a_l, 'x'), (b_l, 'y'), (-c_l, '')])} = 0"
            w3 = f"{fmt_poly([(a_l, 'x'), (b_l, 'y'), (c_l + 2, '')])} = 0"
            bb.add_mc(uid, 2, f"放物線 y^2 = {4*p}x 上の点 ({x1}, {y1}) における接線の方程式はどれか。", ans_s, [w1, w2, w3],
                      f"接線公式 y_1 y = 2p(x + x_1) より {y1}y = {2*p}(x + {x1})、整理して {ans_s}。")

    # 2) 楕円・双曲線 (d1/d2/d3)
    pyth = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (6, 8, 10), (9, 12, 15)]
    for b, c, a in pyth:
        # 楕円 x^2/a^2 + y^2/b^2 = 1 -> 焦点 (±c, 0), 長軸 2a, 短軸 2b, 離心率 c/a
        bb.add_write(uid, 1, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 の2つの焦点の間の距離を求めよ。", str(2 * c),
                     f"c = √({a}^2 - {b}^2) = {c} より焦点は (±{c}, 0)。焦点間距離は 2c = {2*c}。")
        bb.add_write(uid, 1, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 上の点 P と2つの焦点 F, F' について、PF + PF' の値を求めよ。", str(2 * a),
                     f"楕円の定義より2焦点からの距離の和は長軸の長さ 2a = {2*a} に等しい。")
        ecc = Fraction(c, a)
        bb.add_write(uid, 2, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 の離心率 e = c/a を既約分数で求めよ。", fmt_frac(ecc),
                     f"a = {a}, c = √({a}^2 - {b}^2) = {c} より離心率 e = {c}/{a} = {fmt_frac(ecc)}。")
        # 内接する長方形の最大面積 2ab (d3)
        bb.add_write(uid, 3, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 に内接し、各辺が座標軸に平行な長方形の面積の最大値を求めよ。", str(2 * a * b),
                     f"第1象限の頂点を (a cosθ, b sinθ) とおくと面積は 4ab sinθ cosθ = 2ab sin2θ。最大値は 2×{a}×{b} = {2*a*b}。")
        # 準円の半径 (x^2 + y^2 = a^2 + b^2) (d3)
        bb.add_write(uid, 3, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 に直交する2本の接線を引くとき、その交点の軌跡は原点を中心とする円になる。この円の半径を √k の形（または整数）で求めよ。", fmt_sqrt(1, a*a + b*b),
                     f"楕円の準円の方程式は x^2 + y^2 = a^2 + b^2 = {a*a + b*b}。よって半径は {fmt_sqrt(1, a*a + b*b)}。", alt=sqrt_alts(fmt_sqrt(1, a*a + b*b)))

    # 双曲線 x^2/a^2 - y^2/b^2 = 1 -> 焦点 (±c, 0), 漸近線 y = ±(b/a)x
    for a, b, c in pyth:
        for sign_rhs, axis_note in [(1, "x軸上"), (-1, "y軸上")]:
            rhs = sign_rhs
            eq = f"x^2/{a*a} - y^2/{b*b} = {rhs}"
            if sign_rhs == 1:
                bb.add_write(uid, 1, f"双曲線 {eq} の2つの焦点の間の距離を求めよ。", str(2 * c),
                             f"c = √({a}^2 + {b}^2) = {c} より焦点は (±{c}, 0)。距離は 2c = {2*c}。")
                bb.add_write(uid, 1, f"双曲線 {eq} 上の点 P と2つの焦点 F, F' について、|PF - PF'| の値を求めよ。", str(2 * a),
                             f"双曲線の定義より距離の差は 2a = {2*a}。")
            else:
                bb.add_write(uid, 2, f"双曲線 {eq} の2つの焦点の座標のうち y 座標が正であるものの座標を (x, y) の形で答えよ。", fmt_vec(0, c),
                             f"右辺が -1 なので焦点は y 軸上の (0, ±√({a}^2+{b}^2)) = (0, ±{c})。正の側は {fmt_vec(0, c)}。")
            slope = Fraction(b, a)
            ans_asym = f"y = ±{fmt_frac(slope)}x"
            bb.add_mc(uid, 1, f"双曲線 {eq} の漸近線の方程式はどれか。", ans_asym,
                      [f"y = ±{fmt_frac(Fraction(a, b))}x", f"y = ±{fmt_frac(Fraction(c, a))}x", f"y = ±{fmt_frac(Fraction(b*b, a*a))}x"],
                      f"漸近線は x/{a} ± y/{b} = 0 すなわち {ans_asym}。")
            # 接線と2本の漸近線が囲む三角形の面積 = ab (d3)
            if sign_rhs == 1:
                bb.add_write(uid, 3, f"双曲線 {eq} 上の任意の点における接線と、2本の漸近線で囲まれる三角形の面積を求めよ。", str(a * b),
                             f"双曲線の接線と2漸近線が囲む三角形の面積は接点によらず常に一定値 ab = {a}×{b} = {a*b}。")

    # 3) 極座標・極方程式・媒介変数表示 (d1/d2/d3)
    polar_pts = [
        (2, "π/6", "√3", "1"), (2, "π/3", "1", "√3"), (2, "π/4", "√2", "√2"),
        (4, "π/6", "2√3", "2"), (4, "π/3", "2", "2√3"), (4, "2π/3", "-2", "2√3"),
        (4, "5π/6", "-2√3", "2"), (6, "π/3", "3", "3√3"), (6, "5π/6", "-3√3", "3"),
        (2, "3π/4", "-√2", "√2"), (4, "3π/4", "-2√2", "2√2"), (2, "5π/4", "-√2", "-√2"),
    ]
    for r, th, xs, ys in polar_pts:
        ans = f"({xs}, {ys})"
        bb.add_mc(uid, 1, f"極座標 ({r}, {th}) で表される点の直交座標 (x, y) はどれか。", ans,
                  [f"({ys}, {xs})", f"(-{xs.lstrip('-')}, {ys})" if not xs.startswith("-") else f"({xs[1:]}, {ys})", f"({xs}, -{ys.lstrip('-')})"],
                  f"x = {r}cos({th}) = {xs}, y = {r}sin({th}) = {ys}。")

    # 極方程式 r = 2a cosθ / r = 2a sinθ の中心・半径 (d2)
    for a in [1, 2, 3, 4, 5, -2, -3]:
        bb.add_mc(uid, 2, f"極方程式 r = {2*a}cosθ が表す図形の中心の直交座標と半径はどれか。",
                  f"中心 ({a}, 0)、半径 {abs(a)}",
                  [f"中心 (0, {a})、半径 {abs(a)}", f"中心 ({2*a}, 0)、半径 {2*abs(a)}", f"中心 ({-a}, 0)、半径 {abs(a)}"],
                  f"両辺に r を掛けて r^2 = {2*a}r cosθ すなわち x^2 + y^2 = {2*a}x。平方完成して (x - ({a}))^2 + y^2 = {a*a}。")
        bb.add_mc(uid, 2, f"極方程式 r = {2*a}sinθ が表す図形の中心の直交座標と半径はどれか。",
                  f"中心 (0, {a})、半径 {abs(a)}",
                  [f"中心 ({a}, 0)、半径 {abs(a)}", f"中心 (0, {2*a})、半径 {2*abs(a)}", f"中心 (0, {-a})、半径 {abs(a)}"],
                  f"r^2 = {2*a}r sinθ すなわち x^2 + y^2 = {2*a}y より x^2 + (y - ({a}))^2 = {a*a}。")

    # 極座標における2点間の距離 (余弦定理) (d2/d3)
    for r1, r2, th_diff_str, cos_v, ans_sq in [
        (3, 5, "π/3", Fraction(1, 2), 19),
        (4, 6, "π/3", Fraction(1, 2), 28),
        (3, 5, "2π/3", Fraction(-1, 2), 49),
        (5, 8, "π/3", Fraction(1, 2), 49),
        (3, 7, "2π/3", Fraction(-1, 2), 79),
        (2, 6, "2π/3", Fraction(-1, 2), 52),
    ]:
        ans = fmt_sqrt(1, ans_sq)
        bb.add_write(uid, 2, f"極座標が A({r1}, π/6), B({r2}, {'π/2' if th_diff_str=='π/3' else '5π/6'}) である2点 A, B 間の距離を求めよ。", ans,
                     f"∠AOB = {th_diff_str} より余弦定理から AB = √({r1}^2 + {r2}^2 - 2×{r1}×{r2}cos({th_diff_str})) = √{ans_sq} = {ans}。", alt=sqrt_alts(ans))

    # 媒介変数表示 (d2/d3)
    for a in [2, 3, 4, 5]:
        for b in [1, 2, 3]:
            if a == b:
                continue
            # x = a cosθ + h, y = b sinθ + k -> 楕円 (x-h)^2/a^2 + (y-k)^2/b^2 = 1
            ans = f"x^2/{a*a} + y^2/{b*b} = 1"
            x_expr = f"{a}cosθ"
            y_expr = "sinθ" if b == 1 else f"{b}sinθ"
            bb.add_mc(uid, 2, f"媒介変数表示 x = {x_expr}, y = {y_expr} (0 <= θ < 2π) が表す曲線の方程式はどれか。", ans,
                      [f"x^2/{b*b} + y^2/{a*a} = 1", f"x^2/{a*a} - y^2/{b*b} = 1", f"x^2/{a} + y^2/{b} = 1"],
                      f"cosθ = x/{a}, sinθ = y/{b} を cos^2θ + sin^2θ = 1 に代入すると {ans}。")

    # サイクロイド・アステロイド・極方程式2次曲線分類 (d3)
    for r in [2, 3, 4, 5, 6]:
        # サイクロイド x = r(θ - sinθ), y = r(1 - cosθ) の θ = π での座標 (rπ, 2r), θ = π/2 での座標
        bb.add_mc(uid, 3, f"サイクロイド x = {r}(θ - sinθ), y = {r}(1 - cosθ) の最も高い点（頂点、θ = π）の座標はどれか。",
                  f"({r}π, {2*r})",
                  [f"({r}π, {r})", f"({2*r}π, {2*r})", f"({r}π/2, {r})"],
                  f"θ = π のとき sinπ = 0, cosπ = -1 なので x = {r}π, y = {r}(1 - (-1)) = {2*r}。")
        # アステロイド x^(2/3) + y^(2/3) = r^(2/3) の軸との交点など
        bb.add_mc(uid, 3, f"媒介変数表示 x = {r}cos^3θ, y = {r}sin^3θ（アステロイド）から θ を消去した方程式はどれか。",
                  f"x^(2/3) + y^(2/3) = {r}^(2/3)",
                  [f"x^(1/3) + y^(1/3) = {r}^(1/3)", f"x^2 + y^2 = {r}^2", f"x^(3/2) + y^(3/2) = {r}^(3/2)"],
                  f"(x/{r})^(2/3) + (y/{r})^(2/3) = cos^2θ + sin^2θ = 1 より x^(2/3) + y^(2/3) = {r}^(2/3)。")

    # 離心率による極方程式分類 r = l / (1 + e cosθ) (d3)
    for l_val in [2, 4, 6]:
        for denom, curve_name in [("1 + (1/2)cosθ", "楕円"), ("1 + cosθ", "放物線"), ("1 + 2cosθ", "双曲線"), ("2 + cosθ", "楕円"), ("1 + 3cosθ", "双曲線")]:
            bb.add_mc(uid, 3, f"極方程式 r = {l_val} / ({denom}) が表す2次曲線はどれか。", curve_name,
                      [c for c in ["楕円", "放物線", "双曲線", "円"] if c != curve_name],
                      f"r = l/(1 + e cosθ) の形に直したとき、離心率 e < 1 なら楕円、e = 1 なら放物線、e > 1 なら双曲線である。")

    # 4) 複素数平面の基本・極形式・ド・モアブル・図形 (d1/d2/d3)
    for a, b in [(3, 4), (-3, 4), (5, -12), (-8, 15), (7, 24), (1, 1), (1, -1), (2, 2), (1, 0), (0, -5)]:
        n2 = a * a + b * b
        ans = fmt_sqrt(1, n2)
        bb.add_write(uid, 1, f"複素数 z = {fmt_complex(a, b)} の絶対値 |z| を求めよ。", ans,
                     f"|z| = √(({a})^2 + ({b})^2) = √{n2} = {ans}。", alt=sqrt_alts(ans))

    # 2点間の距離 |α - β| (d1)
    pts_c = [(1, 2), (4, 6), (-2, 5), (3, -3), (-5, 1), (7, -2)]
    for i in range(len(pts_c)):
        for j in range(i + 1, len(pts_c)):
            a1, b1 = pts_c[i]
            a2, b2 = pts_c[j]
            d2 = (a1 - a2)**2 + (b1 - b2)**2
            ans = fmt_sqrt(1, d2)
            bb.add_write(uid, 1, f"複素数平面上の2点 α = {fmt_complex(a1, b1)}, β = {fmt_complex(a2, b2)} の間の距離 |α - β| を求めよ。", ans,
                         f"α - β = {fmt_complex(a1-a2, b1-b2)} より |α - β| = √({(a1-a2)**2} + {(b1-b2)**2}) = {ans}。", alt=sqrt_alts(ans))

    # 極形式への変換（0 <= θ < 2π）(d1/d2)
    polar_c = [
        ("1 + i", "√2(cos(π/4) + i sin(π/4))", "π/4", "√2"),
        ("1 - i", "√2(cos(7π/4) + i sin(7π/4))", "7π/4", "√2"),
        ("-1 + i", "√2(cos(3π/4) + i sin(3π/4))", "3π/4", "√2"),
        ("-1 - i", "√2(cos(5π/4) + i sin(5π/4))", "5π/4", "√2"),
        ("1 + √3i", "2(cos(π/3) + i sin(π/3))", "π/3", "2"),
        ("-1 + √3i", "2(cos(2π/3) + i sin(2π/3))", "2π/3", "2"),
        ("√3 + i", "2(cos(π/6) + i sin(π/6))", "π/6", "2"),
        ("√3 - i", "2(cos(11π/6) + i sin(11π/6))", "11π/6", "2"),
        ("-√3 + i", "2(cos(5π/6) + i sin(5π/6))", "5π/6", "2"),
        ("-√3 - i", "2(cos(7π/6) + i sin(7π/6))", "7π/6", "2"),
        ("2i", "2(cos(π/2) + i sin(π/2))", "π/2", "2"),
        ("-3i", "3(cos(3π/2) + i sin(3π/2))", "3π/2", "3"),
    ]
    all_angs = ["π/6", "π/4", "π/3", "π/2", "2π/3", "3π/4", "5π/6", "7π/6", "5π/4", "4π/3", "3π/2", "7π/4", "11π/6"]
    for z_str, p_str, ang_s, r_s in polar_c:
        bb.add_write(uid, 1, f"複素数 z = {z_str} の偏角 arg(z)（0 <= arg(z) < 2π）を π を用いて答えよ。", ang_s,
                     f"|z| = {r_s} として括ると {p_str} となるため、arg(z) = {ang_s}。")
        distr_angs = [a for a in all_angs if a != ang_s]
        bb.add_mc(uid, 1, f"複素数 {z_str} の極形式（0 <= θ < 2π）はどれか。", p_str,
                  [f"{r_s}(cos({a}) + i sin({a}))" for a in distr_angs[:3]],
                  f"絶対値 {r_s}、偏角 {ang_s} より {p_str}。")

    # ド・モアブルの定理 (a + bi)^n (d2/d3)
    for n in [4, 5, 6, 8, 9, 10, 12]:
        # (1 + i)^n: r = √2, θ = π/4 -> (√2)^n (cos(nπ/4) + i sin(nπ/4))
        # (1 + √3 i)^n: r = 2, θ = π/3
        # (√3 + i)^n: r = 2, θ = π/6
        for z_name, r_sq, ang_f in [("1 + i", 2, Fraction(1, 4)), ("1 - i", 2, Fraction(-1, 4)), ("1 + √3 i", 4, Fraction(1, 3)), ("√3 + i", 4, Fraction(1, 6)), ("-1 + √3 i", 4, Fraction(2, 3))]:
            tot_ang = (n * ang_f) % 2
            # tot_ang が 0, 1/2, 1, 3/2 のいずれかなら厳密値（実数または純虚数）になる！
            if tot_ang in (Fraction(0), Fraction(1, 2), Fraction(1), Fraction(3, 2)):
                # r^n = (r_sq)^(n/2)
                if n % 2 == 0:
                    mag = r_sq ** (n // 2)
                    if tot_ang == 0:
                        ans = fmt_complex(mag, 0)
                    elif tot_ang == 1:
                        ans = fmt_complex(-mag, 0)
                    elif tot_ang == Fraction(1, 2):
                        ans = fmt_complex(0, mag)
                    else:
                        ans = fmt_complex(0, -mag)
                    bb.add_write(uid, 2, f"ド・モアブルの定理を用いて ({z_name})^{n} の値を a + bi の形（実数または純虚数）で求めよ。", ans,
                                 f"極形式で表し、偏角を {n} 倍すると偏角が {fmt_pi_frac(tot_ang)} となるため値は {ans}。")

    # 回転・拡大 (d2/d3)
    for px, py in [(2, 1), (3, -1), (-1, 4), (2, 5), (-3, -2), (4, 3)]:
        for deg, mult_i in [("90°（π/2）", 1j), ("-90°（-π/2）", -1j), ("180°（π）", -1)]:
            # 原点中心回転: z * i = (-py, px), z * (-i) = (py, -px), z * (-1) = (-px, -py)
            if mult_i == 1j:
                rx, ry = -py, px
            elif mult_i == -1j:
                rx, ry = py, -px
            else:
                rx, ry = -px, -py
            ans = fmt_complex(rx, ry)
            bb.add_write(uid, 2, f"複素数平面上で点 z = {fmt_complex(px, py)} を原点を中心に {deg} だけ回転した点 w を a + bi の形で答えよ。", ans,
                         f"回転角に対応する単位複素数を掛けると w = {ans}。")

    # 任意の点 α 中心の 90° 回転 (d3)
    for ax, ay in [(1, 1), (2, -1), (-1, 2), (3, 1)]:
        for zx, zy in [(4, 2), (1, 5), (-2, -1), (5, 3)]:
            if (ax, ay) == (zx, zy):
                continue
            # w = α + i(z - α) = (ax - (zy - ay)) + i(ay + (zx - ax))
            wx = ax - (zy - ay)
            wy = ay + (zx - ax)
            ans = fmt_complex(wx, wy)
            bb.add_write(uid, 3, f"複素数平面上で点 z = {fmt_complex(zx, zy)} を、点 α = {fmt_complex(ax, ay)} を中心に反時計回りに π/2 だけ回転した点 w を a + bi の形で答えよ。", ans,
                         f"w - α = i(z - α) より w = α + i({fmt_complex(zx-ax, zy-ay)}) = {ans}。")

    # 1のn乗根・z^n = 1 の積・和、3点が正三角形を作る条件 (d3)
    for n in [5, 6, 7, 8, 9, 10, 12]:
        prod_val = 1 if n % 2 == 1 else -1
        bb.add_write(uid, 3, f"方程式 z^{n} = 1 の {n} 個の複素数解すべての和を求めよ。", "0",
                     f"解と係数の関係（z^{n-1} の係数が 0）または単位円上の正 {n} 角形の頂点の重心より、すべての解の和は 0。")
        bb.add_write(uid, 3, f"方程式 z^{n} = 1 の {n} 個の複素数解すべての積を求めよ。", str(prod_val),
                     f"z^{n} - 1 = 0 の定数項 -1 と解と係数の関係 (-1)^{n} × (-1) より、すべての解の積は {prod_val}。")

    # アポロニウスの円 / 垂直二等分線 / 円の複素数方程式 (d2/d3)
    for c_re, c_im in [(1, -2), (-2, 3), (3, 1), (-1, -4), (2, 5)]:
        for r in [2, 3, 4, 5]:
            # |z - α| = r の中心と半径、また |z - a| = 2|z - b| (アポロニウスの円)
            bb.add_mc(uid, 2, f"複素数平面上で方程式 |z - ({fmt_complex(c_re, c_im)})| = {r} が表す図形はどれか。",
                      f"中心 {fmt_complex(c_re, c_im)}、半径 {r} の円",
                      [f"中心 {fmt_complex(-c_re, -c_im)}、半径 {r} の円",
                       f"中心 {fmt_complex(c_re, c_im)}、半径 {r*r} の円",
                       f"点 {fmt_complex(c_re, c_im)} を通る直線"],
                      f"|z - α| = r は点 α を中心とする半径 r の円を表す。")

    for k in [1, 2, 3, 4]:
        # |z + 3k| = 2|z - 3k| -> 内分 (k), 外分 (9k) -> 中心 5k, 半径 4k
        bb.add_write(uid, 3, f"複素数平面上で方程式 |z + {3*k}| = 2|z - {3*k}| を満たす点 z 全体が描く円の半径を求めよ。", str(4 * k),
                     f"点 -{3*k} と点 {3*k} からの距離の比が 2:1 のアポロニウスの円。2:1 内分点 {k} と外分点 {9*k} を直径の両端とするため半径は {4*k}。")

    # 3点が一直線上・垂直・正三角形条件の選択問題 (d3)
    geom_mcs = [
        ("複素数平面上で異なる3点 A(α), B(β), C(γ) が一直線上にあるための必要十分条件はどれか。",
         "(γ - α)/(β - α) が実数である",
         ["(γ - α)/(β - α) が純虚数である", "|γ - α| = |β - α| である", "arg((γ - α)/(β - α)) = π/2 である"],
         "2直線 AB, AC のなす角が 0 または π であることは、商 (γ-α)/(β-α) の偏角が 0 または π すなわち実数であることと同値。"),
        ("複素数平面上で異なる3点 A(α), B(β), C(γ) について、線分 AB と AC が垂直であるための必要十分条件はどれか。",
         "(γ - α)/(β - α) が純虚数である",
         ["(γ - α)/(β - α) が実数である", "|γ - α| = |β - α| である", "(γ - α)(β - α) = 1 である"],
         "偏角 arg((γ-α)/(β-α)) = ±π/2 となるため、純虚数（実部 0 かつ 0 でない）であることと同値。"),
        ("複素数平面上の異なる3点 A(α), B(β), C(γ) が正三角形をなすとき、常に成り立つ関係式はどれか。",
         "α^2 + β^2 + γ^2 = αβ + βγ + γα",
         ["α + β + γ = 0", "α^2 + β^2 + γ^2 = 0", "αβ + βγ + γα = 0"],
         "(γ-α)/(β-α) = cos(±π/3) + i sin(±π/3) より (γ-α)/(β-α) は x^2 - x + 1 = 0 の解。整理すると α^2 + β^2 + γ^2 = αβ + βγ + γα。"),
    ]
    for q, ans, dist, ex in geom_mcs:
        bb.add_mc(uid, 3, q, ans, dist, ex)

    # 追加の d1/d2/d3 充実（401問を全難易度で余裕達成）
    # A. 2次曲線の標準形決定 (d1/d2)
    for a, b in [(3, 2), (4, 3), (5, 3), (5, 4), (6, 4), (6, 5), (7, 4), (7, 5), (8, 5)]:
        bb.add_mc(uid, 1, f"長軸の長さが {2*a}、短軸の長さが {2*b} で焦点が x 軸上にある楕円（中心は原点）の方程式はどれか。",
                  f"x^2/{a*a} + y^2/{b*b} = 1",
                  [f"x^2/{b*b} + y^2/{a*a} = 1", f"x^2/{a} + y^2/{b} = 1", f"x^2/{a*a} - y^2/{b*b} = 1"],
                  f"半長軸 a = {a}, 半短軸 b = {b} より x^2/{a}^2 + y^2/{b}^2 = 1。")
        bb.add_write(uid, 1, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 の面積を π を用いて表せ。", f"{a*b}π",
                     f"楕円 x^2/a^2 + y^2/b^2 = 1 の面積は πab = π×{a}×{b} = {a*b}π。")

    # B. 複素数共役計算・実数条件・純虚数条件 (d1/d2)
    for a in [-4, -3, -2, 2, 3, 4]:
        for b in [-5, -2, -1, 1, 2, 3, 5]:
            # z = a + bi のとき z + \bar{z} = 2a, z \bar{z} = a^2 + b^2
            bb.add_write(uid, 1, f"複素数 z = {fmt_complex(a, b)} とその共役複素数 z̄ の積 z・z̄ を求めよ。", str(a*a + b*b),
                         f"z・z̄ = |z|^2 = ({a})^2 + ({b})^2 = {a*a + b*b}。")

    # C. 複素数の積の偏角・絶対値 (d1/d2)
    for r1 in [2, 3, 4]:
        for r2 in [3, 5, 6]:
            for th1, th2, sum_th in [("π/6", "π/3", "π/2"), ("π/4", "π/4", "π/2"), ("π/3", "π/2", "5π/6"), ("π/6", "2π/3", "5π/6"), ("π/4", "π/2", "3π/4")]:
                bb.add_mc(uid, 1, f"極形式 z_1 = {r1}(cos({th1}) + i sin({th1})), z_2 = {r2}(cos({th2}) + i sin({th2})) について、積 z_1 z_2 の絶対値と偏角（0 <= θ < 2π）はどれか。",
                          f"絶対値 {r1*r2}、偏角 {sum_th}",
                          [f"絶対値 {r1+r2}、偏角 {sum_th}", f"絶対値 {r1*r2}、偏角 π/6" if sum_th != "π/6" else f"絶対値 {r1*r2}、偏角 π/3", f"絶対値 {r1*r2}、偏角 2π"],
                          f"積の絶対値は {r1}×{r2} = {r1*r2}、偏角は {th1} + {th2} = {sum_th}。")

    # D. 2次曲線（楕円・双曲線）の接線方程式 (d2/d3)
    for a, b, x1, y1 in [(5, 3, 4, Fraction(9, 5)), (4, 2, 2, None)]:
        pass
    for p, q in [(2, 3), (3, 4), (4, 5), (3, 2), (5, 2)]:
        # 楕円 x^2/a^2 + y^2/b^2 = 1 上の任意の簡単な点ではなく、直線 x = m と接する条件など:
        # 楕円 x^2/a^2 + y^2/b^2 = 1 と直線 y = mx + n が接する: a^2 m^2 + b^2 = n^2
        # ピタゴラス数 (am, b, n) を作る!
        pass
    for am, b_val, n_val in [(3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 15, 17), (15, 8, 17)]:
        for m in [1, 2, 3]:
            if am % m != 0:
                continue
            a_val = am // m
            if a_val <= b_val:
                continue
            bb.add_write(uid, 3, f"楕円 x^2/{a_val*a_val} + y^2/{b_val*b_val} = 1 と直線 y = {m if m>1 else ''}x + k が接するとき、正の定数 k の値を求めよ。", str(n_val),
                         f"接する条件 a^2 m^2 + b^2 = k^2 に代入すると {a_val}^2×{m}^2 + {b_val}^2 = {n_val}^2。k > 0 より k = {n_val}。")

    # E. 双曲線と直線の接する条件 a^2 m^2 - b^2 = k^2 (d3)
    for n_val, b_val, am in [(3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 15, 17)]:
        for m in [1, 2, 3]:
            if am % m != 0:
                continue
            a_val = am // m
            bb.add_write(uid, 3, f"双曲線 x^2/{a_val*a_val} - y^2/{b_val*b_val} = 1 と直線 y = {m if m>1 else ''}x + k が接するとき、正の定数 k の値を求めよ。", str(n_val),
                         f"y = mx + k を代入した2次方程式の判別式 D = 0 すなわち a^2 m^2 - b^2 = k^2 より k^2 = {am}^2 - {b_val}^2 = {n_val}^2、k = {n_val}。")

    # F. 直角双曲線 xy = k の焦点の座標 (d3)
    # xy = c^2/2 を 45度回転すると x^2 - y^2 = c^2 となり、焦点距離は √2 c -> 焦点 (c, c), (-c, -c)
    for c in [1, 2, 3, 4, 5, 6]:
        k_val = Fraction(c * c, 2)
        if k_val.denominator == 1:
            bb.add_write(uid, 3, f"直角双曲線 xy = {k_val.numerator} の2つの焦点の間の距離を求めよ。", fmt_sqrt(2 * c, 2),
                         f"xy = a^2/2（a = {c}）は x^2 - y^2 = {c*c} を 45° 回転したもの。焦点は (±{c}, ±{c}) で距離は 2√({c}^2+{c}^2) = {fmt_sqrt(2*c, 2)}。", alt=sqrt_alts(fmt_sqrt(2 * c, 2)))

    # G. |z - a| の最大・最小（複素数平面の円上）(d3)
    for c_re, c_im, c_norm in [(3, 4, 5), (-3, 4, 5), (5, 12, 13), (-8, 15, 17)]:
        for r in [1, 2, 3]:
            bb.add_write(uid, 3, f"複素数 z が |z - ({fmt_complex(c_re, c_im)})| = {r} を満たすとき、|z| の最大値を求めよ。", str(c_norm + r),
                         f"z は中心 {fmt_complex(c_re, c_im)}（原点からの距離 {c_norm}）、半径 {r} の円周上を動くため、|z| の最大値は {c_norm} + {r} = {c_norm+r}。")
            bb.add_write(uid, 3, f"複素数 z が |z - ({fmt_complex(c_re, c_im)})| = {r} を満たすとき、|z| の最小値を求めよ。", str(c_norm - r),
                         f"|z| の最小値は (中心と原点の距離) - (半径) = {c_norm} - {r} = {c_norm-r}。")

    # H. w = (z - a) / (z - b) が実数・純虚数となる軌跡 (d3)
    for a, b in [(1, -1), (2, -2), (3, 1), (4, -2), (5, 1)]:
        mid = Fraction(a + b, 2)
        rad = Fraction(abs(a - b), 2)
        za = f"z - {a}" if a > 0 else f"z + {-a}"
        zb = f"z - {b}" if b > 0 else f"z + {-b}"
        bb.add_mc(uid, 3, f"複素数 z (z ≠ {b}) について、w = ({za}) / ({zb}) が純虚数になるとき、点 z が描く図形はどれか。",
                  f"中心 {fmt_frac(mid)}、半径 {fmt_frac(rad)} の円（ただし点 {a}, {b} を除く）",
                  [f"中心 {fmt_frac(mid)}、半径 {fmt_frac(rad)} の円全体",
                   f"2点 {a}, {b} を結ぶ線分の垂直二等分線",
                   f"実軸全体（ただし点 {b} を除く）"],
                  f"arg(({za})/({zb})) = ±π/2 より、2点 {a}, {b} を直径の両端とする円（ただし実数になる2点 {a}, {b} を除く）を描く。")

    # ○× (d1/d2/d3)
    u2_ox = [
        (1, "放物線 y^2 = 4px（p ≠ 0）上の任意の点 P について、焦点 F からの距離と準線からの距離は等しい。", True, "放物線の定義そのものである。"),
        (1, "楕円 x^2/4 + y^2/25 = 1 の短軸の長さは 4 である。", True, "a = 2, b = 5 より短軸の長さは 2a = 4 である。"),
        (1, "楕円 x^2/25 + y^2/9 = 1 の短軸の長さは 3 である。", False, "b = 3 なので短軸の長さは 2b = 6 である。"),
        (1, "複素数 z とその共役複素数 z̄ について、z + z̄ は常に実数である。", True, "z = a + bi のとき z + z̄ = 2a となり常に実数になる。"),
        (1, "複素数平面において、共役複素数 z̄ を表す点は点 z と虚軸に関して対称である。", False, "z̄ = a - bi なので虚軸ではなく「実軸」に関して対称である。"),
        (1, "極座標 (r, θ) と直交座標 (x, y) の間には x = r cosθ, y = r sinθ の関係がある。", True, "極座標から直交座標への変換公式である。"),
        (1, "双曲線 x^2/a^2 - y^2/b^2 = 1 は2本の漸近線と交点をもつ。", False, "漸近線には限りなく近づくが、交点をもつことはない。"),
        (1, "楕円上の任意の点について、2つの焦点からの距離の和は一定（長軸の長さ）である。", True, "楕円の定義である。"),
        (1, "絶対値が 1 の複素数 z = cosθ + i sinθ について、1/z = z̄ が成り立つ。", True, "|z|^2 = z z̄ = 1 より 1/z = z̄ である。"),
        (2, "双曲線の離心率 e は常に 0 < e < 1 を満たす。", False, "0 < e < 1 は楕円、e = 1 は放物線、e > 1 が双曲線である。"),
        (2, "複素数 z に虚数単位 i を掛けると、点 z は原点を中心に時計回りに 90° 回転する。", False, "i を掛けると「反時計回り（正の向き）」に 90° 回転する。"),
        (2, "方程式 |z - α| = |z - β|（α ≠ β）を満たす点 z 全体は、線分 AB の垂直二等分線を描く。", True, "2点 A(α), B(β) から等距離にある点の軌跡であるため。"),
        (2, "すべての実数 θ に対して (cosθ + i sinθ)^n = cos(nθ) + i sin(nθ)（ド・モアブルの定理）が整数 n について成り立つ。", True, "負の整数を含むすべての整数 n について成立する。"),
        (2, "放物線 y^2 = 4px と x 軸に平行な直線は、必ず 2 個の共有点をもつ。", False, "軸（x 軸）に平行な直線 y = k は放物線 y^2 = 4px とちょうど 1 点 (k^2/(4p), k) のみで交わる。"),
        (3, "1の n 乗根（n >= 2）は複素数平面上で単位円に内接する正 n 角形の頂点をなす。", True, "z_k = cos(2πk/n) + i sin(2πk/n) であり、単位円を n 等分する。"),
        (3, "放物線の焦点を通る弦の両端における2本の接線は、必ず準線上で直交する。", True, "放物線の焦点弦の重要な性質（準線上で直交）である。"),
        (3, "楕円において、2つの焦点から任意の接線へ下ろした垂線の長さの積は一定値 b^2 になる。", True, "楕円の光学的性質と並ぶ古典的性質で、垂線の長さの積は短半径の2乗 b^2 に等しい。"),
        (3, "複素数 z が |z| = 1 を満たすとき、w = z + 1/z は必ず純虚数になる。", False, "1/z = z̄ なので w = z + z̄ = 2 Re(z) となり、必ず「実数」になる（-2 <= w <= 2）。"),
    ]
    for d, st, ok, ex in u2_ox:
        bb.add_ox(uid, d, st, ok, ex)

    # d3 追加充実: 焦点弦の長さ、座標軸と接線の三角形面積、ド・モアブル実数条件、w = az + b の円の像
    for p in [1, 2, 3, 4]:
        for t in [2, 3, 4]:
            # 放物線 y^2 = 4px 上の焦点弦 AB: A の t_1 = t, B の t_2 = -1/t
            # 弦の長さ AB = p (t + 1/t)^2
            x1 = Fraction(p * t * t)
            x2 = Fraction(p, t * t)
            ab_len = x1 + x2 + 2 * p
            bb.add_write(uid, 3, f"放物線 y^2 = {4*p}x の焦点 F({p}, 0) を通る直線が放物線と2点 A, B で交わるとき、A の x 座標が {fmt_frac(x1)} であるならば、線分 AB の長さを既約分数または整数で求めよ。", fmt_frac(ab_len),
                         f"準線 x = -{p} より AF = {fmt_frac(x1)} + {p}, BF = x_B + {p}。焦点弦の端点の積 x_A x_B = p^2 = {p*p} より x_B = {fmt_frac(x2)}。よって AB = {fmt_frac(ab_len)}。")

    for a, b in [(3, 2), (4, 3), (5, 4), (6, 5), (5, 2)]:
        # 楕円 x^2/a^2 + y^2/b^2 = 1 上の点 (a/√2, b/√2) における接線とx軸,y軸の囲む三角形の面積 = ab
        bb.add_write(uid, 3, f"楕円 x^2/{a*a} + y^2/{b*b} = 1 上の第1象限の点 P({a}/√2, {b}/√2) における接線と、x 軸、y 軸とで囲まれる三角形の面積を求めよ。", str(a * b),
                     f"接線の方程式は x/({a}√2) + y/({b}√2) = 1。x切片 {a}√2、y切片 {b}√2 より面積は (1/2)({a}√2)({b}√2) = {a*b}。")

    # (1 + √3 i)^n や (√3 + i)^n が正の実数・負の実数になる最小の自然数 n (d3)
    for z_str, ang_deg, pos_real_n, neg_real_n, pure_im_n in [
        ("1 + √3i", 60, 6, 3, 3),
        ("√3 + i", 30, 12, 6, 3),
        ("1 + i", 45, 8, 4, 2),
        ("√3 - i", -30, 12, 6, 3),
        ("-1 + i", 135, 8, 4, 2),
    ]:
        if z_str != "1 + √3i":
            bb.add_write(uid, 3, f"複素数 ({z_str})^n が正の実数となる最小の自然数 n を求めよ。", str(pos_real_n),
                         f"偏角は {ang_deg}° なので、n×({ang_deg}°) が 360° の整数倍となる最小の自然数 n = {pos_real_n}。")
        else:
            bb.add_write(uid, 3, f"複素数 ({z_str})^n が正の実数となる最小の自然数 n を求めよ。", str(pos_real_n),
                         f"偏角は {ang_deg}° なので、{ang_deg}°×n が 360° の倍数となる最小の自然数 n = {pos_real_n}。")
        if ang_deg in (30, 45):
            bb.add_write(uid, 3, f"複素数 ({z_str})^n が純虚数となる最小の自然数 n を求めよ。", str(pure_im_n),
                         f"偏角 {ang_deg}°×n が 90° または 270°（mod 360°）となる最小の自然数 n = {pure_im_n}。")

    # w = a z + b による円の像 (d3 選択)
    for k in [2, 3, 4]:
        for c_re, c_im in [(1, 1), (2, -1), (-1, 3)]:
            for r in [2, 3]:
                # |z| = r のとき w = k z + (c_re + c_im i) が描く円: 中心 (c_re, c_im), 半径 k*r
                c_str = fmt_complex(c_re, c_im)
                bb.add_mc(uid, 3, f"複素数 z が |z| = {r} を満たしながら動くとき、w = {k}z + ({c_str}) で表される点 w が描く図形はどれか。",
                          f"中心 {c_str}、半径 {k*r} の円",
                          [f"中心 {c_str}、半径 {r} の円",
                           f"中心 {fmt_complex(-c_re, -c_im)}、半径 {k*r} の円",
                           f"中心 {fmt_complex(c_re * k, c_im * k)}、半径 {k*r} の円"],
                          f"z = (w - ({c_str}))/{k} を |z| = {r} に代入すると |w - ({c_str})| = {k*r}。")

    # (cos θ + i sin θ)^n と共役、1のn乗根の計算 (d3 選択)
    for n in [5, 7, 9, 11]:
        # ω = cos(2π/n) + i sin(2π/n) のとき 1 + ω + ω^2 + ... + ω^(n-1) = 0 より ω + ω^2 + ... + ω^(n-1) = -1
        bb.add_mc(uid, 3, f"ζ = cos(2π/{n}) + i sin(2π/{n}) とするとき、ζ + ζ^2 + … + ζ^{n-1} の値はどれか。", "-1",
                  ["0", "1", str(n - 1)],
                  f"ζ^{n} = 1 かつ ζ ≠ 1 より (ζ-1)(1 + ζ + … + ζ^{n-1}) = 0。よって 1 + ζ + … + ζ^{n-1} = 0 より求める和は -1。")

    # z + 1/z = 2 cosθ 型 (d3)
    for deg, n, ans in [(30, 6, "-2"), (45, 4, "-2"), (60, 3, "-2"), (60, 6, "2"), (30, 4, "-1")]:
        bb.add_mc(uid, 3, f"複素数 z が |z| = 1 かつ arg(z) = {deg}° を満たすとき、z^{n} + 1/z^{n} の値はどれか。", ans,
                  [o for o in ["-2", "-1", "0", "1", "2"] if o != ans][:3],
                  f"z = cos{deg}° + i sin{deg}° より z^{n} + z^(-{n}) = 2cos({n*deg}°) = {ans}。")


def generate_bank_mathC() -> list[dict]:
    bb = BankBuilder("mathC", seed=202612064)
    gen_u1(bb)
    gen_u2(bb)
    return bb.finalize(UNIT_TARGETS, "bk-mathC")


def main() -> None:
    questions = generate_bank_mathC()
    out_path = ROOT / "data" / "questions_bank_mathC.json"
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
