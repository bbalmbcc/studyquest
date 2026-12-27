#!/usr/bin/env python3
"""
Manabits Reference Tab Math Complete Module (`generators/ref_math_complete.py`)

数学Ⅰ・数学A・数学Ⅱ・数学B・数学C の全単元・全重要公式を網羅し、
図形・グラフ系公式すべてに高コントラスト SVG 図解を紐づける補完・拡充モジュール。
（※ 数学Ⅲは絶対に含めない）

公開 API（@coordinator 統合用）:
- MATH_COMPLETE_DIAGRAM_IDS: frozenset[str]  （全 12 図解 ID）
- get_math_complete_specs() -> list[dict[str, Any]]  （新規 math-comp-* 7 項目）
- get_math_complete_enrichments() -> dict[str, dict[str, Any]]
    （既存項目への diagramId / extraFormulas / proofs 統合マップ）

Usage:
    python -m py_compile generators/ref_math_complete.py
    python generators/ref_math_complete.py --check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from generators.build_references import (  # noqa: E402
    DATA_DIR,
    MIN_QUESTION_IDS_PER_ITEM,
    OUTPUT_PATH,
    RAW_NOTATION_PATTERNS,
    VEC_TOKEN_RE,
    _iter_text_fields,
    load_all_questions,
    select_matching_question_ids,
)

DIAGRAMS_JS_PATH = REPO_ROOT / "modules" / "ref_diagrams_math_complete.js"

# 新規 7 項目用 + 既存図解未付与 5 項目用の計 12 図解 ID
MATH_COMPLETE_DIAGRAM_IDS: frozenset[str] = frozenset({
    # 既存項目（diagramId 未付与だった図形・グラフ系 5 件）へ付与
    "math-comp-diag-geom-tricks",
    "math-comp-diag-polyhedron-space",
    "math-comp-diag-exp-log-graphs",
    "math-comp-diag-boxplot-outlier",
    "math-comp-diag-regression",
    # 新規 math-comp-* 7 項目用
    "math-comp-diag-venn-logic",
    "math-comp-diag-two-circles",
    "math-comp-diag-trig-graphs",
    "math-comp-diag-exp-log-ineq",
    "math-comp-diag-hypothesis-test",
    "math-comp-diag-space-sphere",
    "math-comp-diag-polar-curves",
})

EXPECTED_SPEC_KEYS = (
    "id",
    "category",
    "diagramId",
    "subjectName",
    "unitName",
    "title",
    "subtitle",
    "summary",
    "formulas",
    "steps",
    "example",
    "tips",
    "keywords",
)

FORBIDDEN_FONT_CHARS: tuple[tuple[str, str], ...] = (
    ("\u20d7", "U+20D7 COMBINING RIGHT ARROW ABOVE"),
    ("\u22c5", "U+22C5 DOT OPERATOR"),
    ("\u200b", "U+200B ZERO WIDTH SPACE"),
    ("\ufeff", "U+FEFF UTF-8 BOM"),
)

EMOJI_AND_DECOR_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE00-\uFE0F\u2B50\u2713\u2715\u2605\u2606]"
)

# 数学Ⅲ固有の記述・ID を絶対排除するための検査パターン
FORBIDDEN_MATH3_RE = re.compile(
    r"数学\s*Ⅲ|数\s*Ⅲ|math-exp-iii-|ref_supp_math3|無限級数|はさみうち|置換積分|部分積分|回転体の体積|媒介変数微分"
)

TARGET_MIN_LINKS = 12


def get_math_complete_enrichments() -> dict[str, dict[str, Any]]:
    """既存数学項目（図解あり項目の diagramId は絶対上書き禁止）への図解・公式・証明補完を返す。"""
    return {
        # ----- 数学Ⅰ：数と式・集合と命題 -----
        "math-ext-num-sets": {
            "extraFormulas": [
                {
                    "label": "たすき掛け因数分解・有理化",
                    "expr": "acx² + (ad + bc)x + bd = (ax + b)(cx + d) ／ 1/(√a ± √b) = (√a ∓ √b)/(a − b)",
                },
                {
                    "label": "1次不等式・循環小数の分数化",
                    "expr": "負の数を掛ける・割ると不等号の向きが反転 ／ 0.3434⋯ は x = 0.3434⋯ から 100x − x = 34 より 34/99",
                },
                {
                    "label": "ガウス記号 [x]（x 以下の最大整数）",
                    "expr": "x − 1 < [x] ≦ x、または n ≦ x < n + 1 ⇔ [x] = n（n は整数）",
                },
            ],
            "proofs": [
                {
                    "title": "循環小数を分数に変換する根拠",
                    "body": "循環する桁数を k とし x とおくと、10ᵏx − x で小数点以下の循環部分が完全に打ち消し合うため、(10ᵏ − 1)x が有限小数（整数倍して整数）となり有理数 p/q の形で表せる。",
                },
            ],
        },
        # ----- 数学Ⅰ：二次関数 -----
        "math-quad-func": {
            "extraFormulas": [
                {
                    "label": "絶対値を含む2次関数のグラフ",
                    "expr": "y = |f(x)| は x軸より下側を x軸で上へ折り返す ／ y = f(|x|) は x ≧ 0 の部分を残して y軸で左へ折り返す",
                },
                {
                    "label": "2変数2次式の最大・最小（予選決勝法）",
                    "expr": "独立なら各変数で平方完成 ／ 等式条件 g(x, y) = 0 があるときは1文字消去し、残る文字の実数存在条件（変域）を必ず求める",
                },
            ],
        },
        "math-quad-eq": {
            "extraFormulas": [
                {
                    "label": "常に成り立つ2次不等式（絶対不等式）",
                    "expr": "すべての実数 x で ax² + bx + c > 0 ⇔ a > 0 かつ D < 0（≧ 0 なら a > 0 かつ D ≦ 0）／ < 0 なら a < 0 かつ D < 0",
                },
                {
                    "label": "放物線と直線の共有点・接する条件",
                    "expr": "y = ax² + bx + c と y = mx + n を連立した ax² + (b − m)x + (c − n) = 0 の判別式 D で判定（D > 0: 2交点、D = 0: 接する、D < 0: 共有点なし）",
                },
            ],
        },
        # ----- 数学Ⅰ：図形と計量（未付与図解を付与！）-----
        "math-ext-trig-geom-tricks": {
            "diagramId": "math-comp-diag-geom-tricks",
            "extraFormulas": [
                {
                    "label": "相似な平面・立体と球の計量",
                    "expr": "相似比 k ⇒ 面積比 k²、体積比 k³ ／ 半径 r の球：表面積 S = 4πr²、体積 V = (4/3)πr³",
                },
                {
                    "label": "三角形の辺の大小と余弦の符号",
                    "expr": "最大辺を c とすると c² < a² + b² ⇔ 鋭角三角形、c² = a² + b² ⇔ 直角三角形、c² > a² + b² ⇔ 鈍角三角形",
                },
            ],
        },
        # ----- 数学Ⅰ：データの分析（未付与図解を付与！）-----
        "math-ext-data-analysis": {
            "diagramId": "math-comp-diag-boxplot-outlier",
            "extraFormulas": [
                {
                    "label": "標準化（z 得点）と平均・分散",
                    "expr": "zᵢ = (xᵢ − x̄) / sₓ と変換すると、z の平均は 0、分散・標準偏差はともに 1（単位に依存せず比較可能）",
                },
                {
                    "label": "共分散の計算公式（積の平均 − 平均の積）",
                    "expr": "sₓᵧ = (1/n) Σ(xᵢ − x̄)(yᵢ − ȳ) = (xy の平均) − x̄ȳ",
                },
                {
                    "label": "ヒストグラム・箱ひげ図の対応",
                    "expr": "箱の中央の縦線が中央値 Q₂、箱の幅が IQR = Q₃ − Q₁。各区間（最小〜Q₁, Q₁〜Q₂, Q₂〜Q₃, Q₃〜最大）におおよそデータの 25% ずつが含まれる",
                },
            ],
            "proofs": [
                {
                    "title": "共分散の別公式 sₓᵧ = (xy の平均) − x̄ȳ の導出",
                    "body": "Σ(xᵢ − x̄)(yᵢ − ȳ) = Σ(xᵢyᵢ − xᵢȳ − x̄yᵢ + x̄ȳ) = Σxᵢyᵢ − n x̄ȳ − n x̄ȳ + n x̄ȳ = Σxᵢyᵢ − n x̄ȳ。両辺を n で割ると (1/n)Σxᵢyᵢ − x̄ȳ が得られる。",
                },
            ],
        },
        # ----- 数学A：場合の数と確率 -----
        "math-probability": {
            "extraFormulas": [
                {
                    "label": "組分け（グループの区別あり・なし）",
                    "expr": "異なる n 人を a, b, c 人に分けるとき、同じ人数が k 組あれば区別なしは k! で割る（例：6人を 2, 2, 2 人なら ₆C₂·₄C₂·₂C₂ ÷ 3!）",
                },
                {
                    "label": "隣り合う・隣り合わない配列の定型",
                    "expr": "隣り合う → 1塊にして並べ、塊の中の並びを掛ける ／ 隣り合わない → 他の要素を並べてから隙間（n + 1 箇所）へ入れる",
                },
                {
                    "label": "完全順列（攪乱順列）の漸化式",
                    "expr": "自分自身の番号に一致しない並べ方の総数 aₙ：a₁ = 0, a₂ = 1, a₃ = 2, a₄ = 9, a₅ = 44 ／ aₙ = (n − 1)(aₙ₋₁ + aₙ₋₂)",
                },
            ],
        },
        "math-ext-prob-tactics": {
            "extraFormulas": [
                {
                    "label": "独立事象の判定と排反事象との違い",
                    "expr": "A と B が独立 ⇔ P(A ∩ B) = P(A)P(B)（P(A), P(B) > 0 なら排反 P(A ∩ B) = 0 と独立は同時には起こらない）",
                },
                {
                    "label": "余事象「少なくとも1つ」の基本変形",
                    "expr": "P(少なくとも1つ起こる) = 1 − P(すべて起こらない)（複数回の試行で 1 − (余事象の確率)ⁿ が定番）",
                },
            ],
        },
        # ----- 数学A：図形の性質 -----
        "math-ext-plane-geometry": {
            "extraFormulas": [
                {
                    "label": "中線定理（パップスの定理）",
                    "expr": "△ABC で辺 BC の中点を M とすると、AB² + AC² = 2(AM² + BM²)",
                },
                {
                    "label": "三角形の成立条件と五心の整理",
                    "expr": "成立条件：|b − c| < a < b + c ／ 外心（垂直二等分線）、内心（角の二等分線）、重心（中線 2:1）、垂心（垂線）、傍心（1内角と2外角の二等分線）",
                },
            ],
        },
        # ----- 数学A：図形の性質（未付与図解を付与！＋証明追加）-----
        "exp2-math-polyhedron-space": {
            "diagramId": "math-comp-diag-polyhedron-space",
            "extraFormulas": [
                {
                    "label": "正多面体が5種類に限られる不等式条件",
                    "expr": "1頂点に集まる内角の和が 360° 未満：q × 180°(p − 2)/p < 360° ⇔ (p − 2)(q − 2) < 4（p ≧ 3, q ≧ 3 の整数解は 5 組のみ）",
                },
                {
                    "label": "空間における2直線・直線と平面の位置関係",
                    "expr": "2直線の関係：交わる・平行（同一平面上）、ねじれの位置（同一平面上にない）／ 直線と平面が垂直 ⇔ 平面上の交わる2直線と垂直",
                },
            ],
            "proofs": [
                {
                    "title": "正多面体が5種類しか存在しないことの証明",
                    "body": "正 p 角形の1つの内角は 180°(p − 2)/p。1頂点に q 個の面が集まって立体角を作るには q × 180°(p − 2)/p < 360° が必要。整理すると (p − 2)(q − 2) < 4。p ≧ 3, q ≧ 3 より (p, q) = (3, 3) 正四面体、(4, 3) 立方体、(3, 4) 正八面体、(5, 3) 正十二面体、(3, 5) 正二十面体の5組のみ。",
                },
                {
                    "title": "正四面体の高さ h と体積 V の導出",
                    "body": "1辺 a の正四面体 OABC で、O から底面 △ABC へ下ろした垂線の足 H は正三角形の外心（＝重心）になる。外接円半径 AH = (2/3)×(√3/2)a = a/√3。三平方の定理より h = √(a² − a²/3) = (√6/3)a。底面積 S = (√3/4)a² なので V = (1/3)Sh = (√2/12)a³。",
                },
                {
                    "title": "三垂線の定理（PO ⊥ α, OH ⊥ l ⇒ PH ⊥ l）の証明",
                    "body": "PO ⊥ α だから直線 PO は α 上の直線 l と垂直（l ⊥ PO）。仮定より l ⊥ OH。直線 l は交わる2直線 PO, OH にともに垂直なので、これらを含む平面 POH と垂直（l ⊥ 平面 POH）。したがって平面 POH 上の直線 PH とも垂直（PH ⊥ l）。",
                },
            ],
        },
        # ----- 数学A：整数の性質・数学と人間の活動 -----
        "math-ext-integers": {
            "extraFormulas": [
                {
                    "label": "1次不定方程式 ax + by = c の一般解手順",
                    "expr": "特殊解 (x₀, y₀) を1組見つけて辺々引き a(x − x₀) = −b(y − y₀)。a, b が互いに素なら x = x₀ + bk, y = y₀ − ak（k は整数）",
                },
                {
                    "label": "平方数の剰余と素数判定の目安",
                    "expr": "平方数 n² ≡ 0, 1 (mod 3)・n² ≡ 0, 1 (mod 4) ／ 合成数判定は √n 以下の素数で割り切れるかだけ調べれば十分",
                },
                {
                    "label": "連続整数の積と8・11の倍数判定",
                    "expr": "連続する k 個の整数の積は k! の倍数 ／ 8の倍数: 下3桁が8の倍数 ／ 11の倍数: 交互の桁和の差が11の倍数",
                },
            ],
        },
        "math-exp-a-number-euclid-mod": {
            "extraFormulas": [
                {
                    "label": "10進数 ↔ n進数の変換（すだれ算と小数）",
                    "expr": "整数は n で繰り返し割って余りを逆順に読む ／ 小数は n を繰り返し掛けて整数部分を順に読む（(0.a₁a₂)ₙ = a₁/n + a₂/n²）",
                },
                {
                    "label": "互いに素の重要性質（整除の切り出し）",
                    "expr": "a, b が互いに素で a が bc を割り切るなら a は c を割り切る（不定方程式の一般解導出の根拠）",
                },
            ],
        },
        # ----- 数学Ⅱ：式と証明・複素数と方程式 -----
        "math-ext-proof-complex-eq": {
            "extraFormulas": [
                {
                    "label": "恒等式・整式の除法・比例式（加比の理）",
                    "expr": "恒等式：係数比較法または数値代入法（逆確認必須）／ A = BQ + R（deg R < deg B）／ a/b = c/d = k ⇒ (pa + qc)/(pb + qd) = k",
                },
                {
                    "label": "共役複素数解・負の数の平方根・1の3乗根 ω",
                    "expr": "実数係数方程式で α が解なら共役 ᾱ も解 ／ a > 0, b > 0 で √(−a)√(−b) = −√(ab) ／ ω³ = 1, ω² + ω + 1 = 0",
                },
                {
                    "label": "絶対値の不等式・3変数相加相乗平均",
                    "expr": "|a| + |b| ≧ |a + b|（等号 ab ≧ 0）／ a, b, c > 0 で (a + b + c)/3 ≧ ∛(abc)（等号 a = b = c）",
                },
            ],
        },
        # ----- 数学Ⅱ：図形と方程式（証明追加）-----
        "exp2-math-locus-linear-prog": {
            "proofs": [
                {
                    "title": "アポロニウスの円の導出",
                    "body": "A(−c, 0), B(c, 0) とし AP : BP = m : n (m ≠ n) を2乗して整理すると、(m² − n²)(x² + y²) − 2c(m² + n²)x + (m² − n²)c² = 0。x² + y² − 2c{(m² + n²)/(m² − n²)}x + c² = 0 となり、AB の m:n 内分点と外分点を直径の両端とする円を表す。",
                },
                {
                    "title": "線形計画法で最大・最小が境界上で起こる理由",
                    "body": "目的関数 k = ax + by は直線族 y = −(a/b)x + k/b（b > 0）であり、領域の内点を通る場合は直線を上下にわずかに平行移動しても領域内の別の点を通れる。したがって k が最大・最小をとるのは必ず領域の境界（多角形なら頂点または辺、円なら接点）上になる。",
                },
            ],
        },
        # ----- 数学Ⅱ：三角関数・指数関数と対数関数（未付与図解を付与！）-----
        "math-ext-trig-exp-log": {
            "diagramId": "math-comp-diag-exp-log-graphs",
            "extraFormulas": [
                {
                    "label": "指数関数・対数関数の逆関数関係",
                    "expr": "y = aˣ と y = logₐ x（a > 0, a ≠ 1）は直線 y = x に関して対称（定義域と値域が入れ替わる）",
                },
            ],
        },
        # ----- 数学Ⅱ：微分法と積分法 -----
        "math-calculus": {
            "extraFormulas": [
                {
                    "label": "3次関数が極値をもつ条件",
                    "expr": "f(x) = ax³ + bx² + cx + d に対し f'(x) = 3ax² + 2bx + c の判別式 D/4 = b² − 3ac > 0 ⇔ 極大・極小をもつ（D ≦ 0 なら単調）",
                },
                {
                    "label": "曲線外の点から引く接線の本数と偶奇関数",
                    "expr": "接点 (t, f(t)) を仮定して通過点を代入した t の方程式の異なる実数解の個数が接線の本数 ／ 対称区間 [−a, a]：偶関数は 2∫[0→a]、奇関数は 0",
                },
                {
                    "label": "2曲線で囲まれる面積と共通接線",
                    "expr": "S = ∫[α→β] (上の関数 − 下の関数) dx ／ x = a で接する共通接線条件：f(a) = g(a) かつ f'(a) = g'(a)",
                },
            ],
        },
        # ----- 数学B：数列 -----
        "math-sequence": {
            "extraFormulas": [
                {
                    "label": "等差中項・等比中項・調和数列",
                    "expr": "等差：a, b, c ⇒ 2b = a + c ／ 等比：a, b, c ⇒ b² = ac ／ 調和数列：逆数 1/aₙ が等差数列",
                },
            ],
        },
        "exp2-math-group-seq-induction": {
            "proofs": [
                {
                    "title": "等差×等比の和（S − rS 法）の一般導出",
                    "body": "S = Σ(k=1→n) k·rᵏ⁻¹ = 1 + 2r + 3r² + ⋯ + nrⁿ⁻¹ の両辺に r を掛けると rS = r + 2r² + ⋯ + (n−1)rⁿ⁻¹ + nrⁿ。辺々引くと (1 − r)S = (1 + r + r² + ⋯ + rⁿ⁻¹) − nrⁿ = (1 − rⁿ)/(1 − r) − nrⁿ。r ≠ 1 のとき (1 − r) で割れば S が求まる。",
                },
                {
                    "title": "群数列の先頭番号が {Σ(m=1→n−1) Lₘ} + 1 になる理由",
                    "body": "第 1 群から第 (n − 1) 群までに並ぶ項の総数は、各項数の和 Tₙ₋₁ = Σ(m=1→n−1) Lₘ である。よって第 (n − 1) 群の末項は全体の Tₙ₋₁ 番目であり、その直後から始まる第 n 群の先頭は全体の Tₙ₋₁ + 1 番目、第 n 群の r 番目は Tₙ₋₁ + r 番目となる。",
                },
            ],
        },
        # ----- 数学B・C：回帰直線・行列（未付与図解を付与！）-----
        "math-exp-bc-regression-matrix": {
            "diagramId": "math-comp-diag-regression",
            "extraFormulas": [
                {
                    "label": "残差と決定係数 r² の意味",
                    "expr": "残差 eᵢ = yᵢ − (axᵢ + b) の2乗和 Σeᵢ² を最小化する直線が回帰直線。相関係数 r を用いた r² が大きいほど直線でよく説明できる",
                },
            ],
        },
        # ----- 数学C：複素数平面 -----
        "math-ext-complex-plane": {
            "extraFormulas": [
                {
                    "label": "共役複素数と絶対値の基本性質・三角不等式",
                    "expr": "|z|² = z z̄、|z₁z₂| = |z₁||z₂|、|z₁/z₂| = |z₁|/|z₂|、||z₁| − |z₂|| ≦ |z₁ + z₂| ≦ |z₁| + |z₂|",
                },
                {
                    "label": "n 乗根 zⁿ = r(cos φ + i sin φ) の一般解",
                    "expr": "zₖ = ⁿ√r {cos((φ + 2kπ)/n) + i sin((φ + 2kπ)/n)}（k = 0, 1, …, n − 1）で原点中心の正 n 角形の頂点をなす",
                },
            ],
        },
    }


def get_math_complete_specs() -> list[dict[str, Any]]:
    """既存数学 29 項目と非重複の新規 7 項目（math-comp-*）を返す。"""
    return [
        # 1. 数学Ⅰ：集合と命題
        {
            "id": "math-comp-logic-sets",
            "category": "math",
            "diagramId": "math-comp-diag-venn-logic",
            "subjectName": "数学Ⅰ",
            "unitName": "集合と命題",
            "title": "集合の包含・ド・モルガンと命題（逆・裏・対偶・背理法・量化子の否定）",
            "subtitle": "必要十分のベン図判定と「すべて・ある」の否定変換",
            "summary": "命題 p ⇒ q の真偽は真理集合の包含関係 P ⊂ Q で判定し、元の命題とその対偶 ¬q ⇒ ¬p の真偽は常に一致する。証明しにくい命題は「対偶を示す」か「結論を否定して矛盾を導く背理法」へ切り替えるのが鉄則。",
            "formulas": [
                {
                    "label": "逆・裏・対偶と真偽一致",
                    "expr": "元の命題：p ⇒ q ／ 逆：q ⇒ p ／ 裏：¬p ⇒ ¬q ／ 対偶：¬q ⇒ ¬p（元と対偶、逆と裏は真偽が一致）",
                },
                {
                    "label": "必要条件・十分条件の包含関係",
                    "expr": "P ⊂ Q のとき p は q の十分条件、q は p の必要条件（P = Q なら必要十分条件）。迷ったら「矢印の先が必要、元が十分」",
                },
                {
                    "label": "量化子「すべて・ある」と複合条件の否定",
                    "expr": "「すべての x で p(x)」の否定 →「ある x で ¬p(x)」／「p かつ q」の否定 →「¬p または ¬q」／「p または q」の否定 →「¬p かつ ¬q」",
                },
                {
                    "label": "2集合の個数定理とド・モルガン",
                    "expr": "n(A ∪ B) = n(A) + n(B) − n(A ∩ B)、n(Ā) = n(U) − n(A) ／ (A ∪ B)‾ = Ā ∩ B̄、(A ∩ B)‾ = Ā ∪ B̄",
                },
            ],
            "steps": [
                "必要・十分条件の判定は、まず「p ⇒ q」と「q ⇒ p」をそれぞれ独立に真偽判定し、偽のときは具体的な反例を1つ挙げる。",
                "命題が「少なくとも〜」「無理数である」「〜でない」を含むときは、対偶法または背理法を第一候補に選ぶ。",
                "背理法では「結論を否定した仮定」を正確に書き出し（特に「かつ・または」「すべて・ある」の反転に注意）、既知の定理や整数の偶奇・互いに素に矛盾させる。",
            ],
            "example": {
                "problem": "整数 n について「n² が 3 の倍数ならば、n は 3 の倍数である」を証明せよ。",
                "solution": "対偶「n が 3 の倍数でないならば、n² は 3 の倍数でない」を示す。n = 3k ± 1（k は整数）とおくと n² = 9k² ± 6k + 1 = 3(3k² ± 2k) + 1 となり、3 で割った余りが 1 で 3 の倍数ではない。対偶が真なので元の命題も真。",
            },
            "tips": "「x > 1 は x > 0 の何条件か？」のような不等式は、数直線に真理集合 P = {x | x > 1}, Q = {x | x > 0} を描き、小さい方が大きい方にすっぽり入る（P ⊂ Q → 十分条件）と確認するとミスゼロになる。",
            "keywords": ["集合", "命題", "対偶", "逆", "裏", "背理法", "ド・モルガン", "必要十分条件", "否定", "ベン図"],
            "proofs": [
                {
                    "title": "元の命題と対偶の真偽が一致する根拠",
                    "body": "真理集合で P ⊂ Q が成り立つとき、Q の外側（補集合 Q‾）に含まれるすべての元は必ず P の外側（補集合 P‾）にも含まれるため Q‾ ⊂ P‾ が成り立つ。逆も同様なので (P ⊂ Q) ⇔ (Q‾ ⊂ P‾)、すなわち p ⇒ q と ¬q ⇒ ¬p の真偽は完全に一致する。",
                },
            ],
            "match": {
                "subjectIds": {"math1"},
                "unitIds": {"math1-u2"},
                "include": r"対偶|逆|裏|背理法|否定|ド・モルガン|すべて|ある|必要条件|十分条件|必要十分",
                "limit": 12,
            },
        },
        # 2. 数学Ⅱ：図形と方程式
        {
            "id": "math-comp-circle-tangents",
            "category": "math",
            "diagramId": "math-comp-diag-two-circles",
            "subjectName": "数学Ⅱ",
            "unitName": "図形と方程式",
            "title": "円の接線・2円の位置関係・共通接線と弦の長さ",
            "subtitle": "接点公式・点と直線の距離 d = r・5パターンの位置分類",
            "summary": "円 x² + y² = r² 上の点 (x₁, y₁) での接線は x₁x + y₁y = r² と即座に立てられる。円外の点からの接線は「点と直線の距離 d = r」または接点 (x₁, y₁) をおく方法が最速。2円の位置関係は中心間距離 d と半径 r, r' (r ≧ r') の和・差の比較で全5通りに分類できる。",
            "formulas": [
                {
                    "label": "円上の点 (x₁, y₁) における接線",
                    "expr": "x² + y² = r² → x₁x + y₁y = r² ／ (x − a)² + (y − b)² = r² → (x₁ − a)(x − a) + (y₁ − b)(y − b) = r²",
                },
                {
                    "label": "円が直線から切り取る弦の長さ",
                    "expr": "中心から直線までの距離を d、半径を r (d < r) とすると、弦の長さ L = 2√(r² − d²)",
                },
                {
                    "label": "2円の位置関係と共通接線の本数 (r ≧ r')",
                    "expr": "離れる: d > r+r' (4本) ／ 外接: d = r+r' (3本) ／ 2交点: r−r' < d < r+r' (2本) ／ 内接: d = r−r' (1本) ／ 内部: d < r−r' (0本)",
                },
                {
                    "label": "共通外接線・共通内接線の長さ",
                    "expr": "共通外接線：√(d² − (r − r')²) ／ 共通内接線：√(d² − (r + r')²)（ただし d > r + r'）",
                },
            ],
            "steps": [
                "接線問題では最初に「与えられた点が円周上にあるか（代入して r² と一致）」か「円外にあるか」を確認する。",
                "円外の点 (p, q) からの接線は、傾き m の直線 y − q = m(x − p) を立てて d = r を解く（m の2次方程式が1次になったら y軸に平行な接線 x = p がもう1本あることに注意！）。",
                "2円の位置関係は中心 (a₁, b₁), (a₂, b₂) と半径 r, r' を平方完成で出し、d = √((a₂−a₁)²+(b₂−b₁)²) と r + r', |r − r'| を比べる。",
            ],
            "example": {
                "problem": "円 x² + y² = 25 が直線 3x + 4y − 20 = 0 から切り取る弦の長さを求めよ。",
                "solution": "円の中心 (0, 0)、半径 r = 5。中心と直線の距離 d = |0 + 0 − 20| / √(3² + 4²) = 20/5 = 4。よって弦の長さ L = 2√(r² − d²) = 2√(25 − 16) = 2×3 = 6。",
            },
            "tips": "円外の点 P から2本の接線を引いたとき、2つの接点を通る直線（極線）は接点公式と同じ形 px + qy = r² になる。検算の強力ツールとして覚えておこう。",
            "keywords": ["円の接線", "弦の長さ", "2円の位置関係", "共通接線", "外接", "内接", "アポロニウスの円", "極線"],
            "proofs": [
                {
                    "title": "円上の点 (x₁, y₁) での接線公式 x₁x + y₁y = r² の証明",
                    "body": "円の中心 O(0, 0) と接点 A(x₁, y₁) を結ぶ半径 OA に接線は垂直なので、接線上の点 P(x, y) について [[vec:OA]]·[[vec:AP]] = 0。成分で表すと x₁(x − x₁) + y₁(y − y₁) = 0 ⇔ x₁x + y₁y = x₁² + y₁²。接点 A は円周上なので x₁² + y₁² = r² より x₁x + y₁y = r²（A が軸上の点でも成立）。",
                },
            ],
            "match": {
                "subjectIds": {"math2"},
                "unitIds": {"math2-u3"},
                "include": r"円の接線|接線|2円|共通接線|アポロニウス|外接|内接|弦の長さ|中心間",
                "limit": 12,
            },
        },
        # 3. 数学Ⅱ：三角関数
        {
            "id": "math-comp-trig-graphs",
            "category": "math",
            "diagramId": "math-comp-diag-trig-graphs",
            "subjectName": "数学Ⅱ",
            "unitName": "三角関数",
            "title": "扇形の弧長・面積と三角関数のグラフ移動・方程式・不等式",
            "subtitle": "振幅・周期・位相スライドの読取りと単位円による解の確定",
            "summary": "一般形 y = A sin(ωx − φ) + q は y = A sin{ω(x − φ/ω)} + q とくくることで、振幅 |A|、周期 2π/|ω|、x軸方向の平行移動 φ/ω、y軸方向の平行移動 q が一目で読める。三角方程式・不等式はまず角の塊 t = ωx − φ の変域を出してから単位円上で範囲を読み取る。",
            "formulas": [
                {
                    "label": "弧度法と扇形の弧長・面積",
                    "expr": "π [rad] = 180° ／ 弧長 l = rθ ／ 面積 S = ½r²θ = ½rl（θ はラジアン）",
                },
                {
                    "label": "y = A sin(ωx − φ) + q のグラフ要素",
                    "expr": "振幅 |A|、周期 2π/|ω|、x軸方向 +φ/ω 移動、y軸方向 +q 移動（cos も同じ、tan は周期 π/|ω|・漸近線 ωx − φ = π/2 + nπ）",
                },
                {
                    "label": "y = sin x と y = cos x の位相関係",
                    "expr": "cos x = sin(x + π/2)（y = sin x を x軸方向に −π/2 平行移動したグラフ）",
                },
                {
                    "label": "三角方程式・不等式の変域変換",
                    "expr": "0 ≦ x < 2π で t = 2x − π/3 のときは −π/3 ≦ t < 11π/3 の範囲を単位円上で2周確認し、最後に x へ戻す",
                },
            ],
            "steps": [
                "グラフを描く・読む問題では、x の係数 ω で必ずカッコにくくって「y = A sin{ω(x − p)} + q」の形へ直してから平行移動 p を読む。",
                "三角方程式・不等式は、sin / cos が混在するなら 2倍角や sin²θ + cos²θ = 1 で1種類に揃え、合成形 a sin θ + b cos θ なら合成してから解く。",
                "置き換えた角 t = ωx − φ の端点が「含む（≦）か含まない（<）か」を単位円の白丸・黒丸で確認し、解の取りこぼしを防ぐ。",
            ],
            "example": {
                "problem": "半径 6、中心角 π/3 の扇形の弧長 l と面積 S、および関数 y = 2 sin(2x − π/2) の周期と x軸方向の平行移動量を求めよ。",
                "solution": "弧長 l = 6 × π/3 = 2π、面積 S = ½ × 6 × 2π = 6π。関数は y = 2 sin{2(x − π/4)} より、振幅 2、周期 2π/2 = π、y = 2 sin 2x を x軸方向に +π/4 平行移動したグラフ。",
            },
            "tips": "よくある最大のミスは y = sin(2x − π/3) を「+π/3 移動」と誤読すること。必ず 2 でくくって +π/6 移動と読む習慣を徹底する。",
            "keywords": ["弧度法", "扇形", "弧長", "三角関数のグラフ", "振幅", "周期", "平行移動", "三角方程式", "三角不等式", "漸近線"],
            "proofs": [
                {
                    "title": "y = A sin(ωx − φ) の周期が 2π/|ω| になる理由",
                    "body": "ω > 0 とし、x を x + T に置き換えたとき sin{ω(x + T) − φ} = sin(ωx − φ + ωT) がすべての x で元の値と一致するための最小の正の値 T は ωT = 2π より T = 2π/ω。ω < 0 でも sin(−u) = −sin u の対称性より最小正周期は 2π/|ω| となる。",
                },
            ],
            "match": {
                "subjectIds": {"math2"},
                "unitIds": {"math2-u4"},
                "include": r"弧度法|扇形|弧の長さ|周期|振幅|平行移動|グラフ|三角不等式|三角方程式|合成",
                "limit": 12,
            },
        },
        # 4. 数学Ⅱ：指数関数と対数関数
        {
            "id": "math-comp-exp-log-ineq",
            "category": "math",
            "diagramId": "math-comp-diag-exp-log-ineq",
            "subjectName": "数学Ⅱ",
            "unitName": "指数関数と対数関数",
            "title": "指数・対数方程式と不等式（真数条件・底の場合分け・置き換え）",
            "subtitle": "a > 1 での大小保持と 0 < a < 1 での不等号反転の完全攻略",
            "summary": "指数・対数不等式は「底 a が 1 より大きいか、0 と 1 の間か」で増減が逆転するため、不等号の向き反転が最重要ポイント。対数を含む方程式・不等式では、変形を始める前に必ず「真数 > 0」「底 > 0 かつ 底 ≠ 1」を書き出し、最後に解との共通部分をとる。",
            "formulas": [
                {
                    "label": "底の条件と真数条件（最優先チェック）",
                    "expr": "logₐ M が定義される条件：底 a > 0 かつ a ≠ 1、真数 M > 0（指数 aˣ は常に aˣ > 0）",
                },
                {
                    "label": "指数・対数不等式の同値変形",
                    "expr": "a > 1：aᵖ < aᵍ ⇔ p < q、logₐ M < logₐ N ⇔ 0 < M < N ／ 0 < a < 1：不等号の向きが反転（M > N > 0）",
                },
                {
                    "label": "底の変換公式と対数方程式",
                    "expr": "logₐ b = log_c b / log_c a（c > 0, c ≠ 1）／ logₐ M = k ⇔ M = aᵏ（k は任意の実数）",
                },
                {
                    "label": "置き換え型と常用対数の小数首位",
                    "expr": "t = aˣ とおくと常に t > 0（t = logₐ x なら全実数）／ 10⁻ᵏ ≦ x < 10⁻ᵏ⁺¹ ⇔ 小数第 k 位に初めて 0 でない数字",
                },
            ],
            "steps": [
                "問題を見た瞬間に「真数 > 0（と底の条件）」を連立して x の許容範囲を先に確定する。",
                "底が異なる項は底の変換公式で統一し、係数を log の真数の指数へ戻す（k logₐ M = logₐ Mᵏ。ただし真数条件は変形前の式でとること！）。",
                "a > 1 ならそのまま、0 < a < 1 なら不等号を反転して対数・指数を外し、ステップ1の条件との共通範囲を最終答えにする。",
            ],
            "example": {
                "problem": "不等式 log_{1/2}(x − 1) > log_{1/2}(5 − x) を解け。",
                "solution": "真数条件より x − 1 > 0 かつ 5 − x > 0 すなわち 1 < x < 5。底 1/2 は 0 < 1/2 < 1 なので不等号が反転し、x − 1 < 5 − x ⇒ 2x < 6 ⇒ x < 3。真数条件との共通部分より 1 < x < 3。",
            },
            "tips": "2 log₂ x = log₂ x² は x < 0 で真数条件が変わるため同値変形ではない！必ず変形前の式から x > 0 を取り出してからまとめること。",
            "keywords": ["指数不等式", "対数不等式", "対数方程式", "真数条件", "底の変換", "底の場合分け", "常用対数", "小数首位", "桁数"],
            "proofs": [
                {
                    "title": "底の変換公式 logₐ b = log_c b / log_c a の証明",
                    "body": "logₐ b = p とおくと対数の定義より aᵖ = b。両辺の底 c（c > 0, c ≠ 1）の対数をとると p log_c a = log_c b。a ≠ 1 より log_c a ≠ 0 なので両辺を log_c a で割ると p = log_c b / log_c a を得る。",
                },
            ],
            "match": {
                "subjectIds": {"math2"},
                "unitIds": {"math2-u5"},
                "include": r"不等式|方程式|真数|底の変換|常用対数|桁数|小数第|小数首位",
                "limit": 12,
            },
        },
        # 5. 数学B：統計的な推測
        {
            "id": "math-comp-binom-hypothesis",
            "category": "math",
            "diagramId": "math-comp-diag-hypothesis-test",
            "subjectName": "数学B",
            "unitName": "統計的な推測",
            "title": "二項分布・標本比率の区間推定と仮説検定の完全手順",
            "subtitle": "確率分布・正規近似・母比率の信頼区間と片側/両側棄却域",
            "summary": "反復試行の成功回数 X は二項分布 B(n, p) に従い、平均 np・分散 np(1 − p) をもつ。n が大きいとき X は正規分布 N(np, np(1 − p)) で近似でき、標本比率 R = X/n の信頼区間や、帰無仮説 H₀ を棄却するか判断する仮説検定（有意水準 5%・1%）へ直結する。",
            "formulas": [
                {
                    "label": "期待値・分散・標準偏差と独立な和",
                    "expr": "E(X) = Σxᵢpᵢ、V(X) = E(X²) − {E(X)}²、σ(X) = √V(X) ／ X, Y が独立なら V(X + Y) = V(X) + V(Y)",
                },
                {
                    "label": "二項分布 B(n, p) と正規近似",
                    "expr": "P(X = r) = ₙCᵣ pʳ(1 − p)ⁿ⁻ʳ、E(X) = np、V(X) = np(1 − p) ／ 標準化 Z = (X − np) / √(np(1 − p)) ≈ N(0, 1)",
                },
                {
                    "label": "標本比率 R = X/n と母比率 p の信頼区間",
                    "expr": "E(R) = p、V(R) = p(1 − p)/n ／ 95%信頼区間：[R − 1.96√(R(1 − R)/n), R + 1.96√(R(1 − R)/n)]（99% は 2.58）",
                },
                {
                    "label": "仮説検定の臨界値（標準正規分布）",
                    "expr": "有意水準 5%：片側 |Z| ≧ 1.64（または Z ≦ −1.64）・両側 |Z| ≧ 1.96 ／ 有意水準 1%：片側 2.33・両側 2.58",
                },
            ],
            "steps": [
                "仮説検定では最初に帰無仮説 H₀（変化なし・偏りなし p = p₀）と対立仮説 H₁（片側 p > p₀ / p < p₀ か、両側 p ≠ p₀ か）を明確に立てる。",
                "H₀ のもとでの統計量 Z = (X − np₀)/√(np₀(1 − p₀))（母平均なら (X̄ − m₀)/(σ/√n)）を算出し、棄却域の臨界値と大小比較する。",
                "観測値が棄却域に入れば「有意水準 α で H₀ を棄却し、H₁ を採択（判断する）」。入らなければ「棄却できない（H₀ が正しいと証明したわけではない）」と結論づける。",
            ],
            "example": {
                "problem": "硬貨を 400 回投げて表が 224 回出た。「表が出る確率 p = 1/2」は有意水準 5%（両側検定）で棄却されるか。",
                "solution": "H₀: p = 1/2、H₁: p ≠ 1/2。H₀ のもとで X ~ B(400, 1/2) より平均 200、標準偏差 √(400×½×½) = 10。Z = (224 − 200)/10 = 2.40。両側 5% の臨界値 1.96 より大きい（2.40 ≧ 1.96）ので H₀ は棄却され、表の出やすさに偏りがあると判断できる。",
            },
            "tips": "信頼区間の幅を半分（1/2）にしたいときは、分母に √n が入っているため標本サイズ n を 4 倍にする必要がある。また信頼区間の計算では未知の p の代わりに標本比率 R を√の中へ入れるのが定型。",
            "keywords": ["二項分布", "期待値", "分散", "正規近似", "標準化", "標本比率", "信頼区間", "仮説検定", "帰無仮説", "有意水準"],
            "proofs": [
                {
                    "title": "二項分布 B(n, p) の E(X) = np, V(X) = np(1 − p) の導出",
                    "body": "i 回目の試行で表なら 1、裏なら 0 をとる独立な確率変数 Xᵢ を考えると X = X₁ + X₂ + ⋯ + Xₙ。各 Xᵢ について E(Xᵢ) = p、V(Xᵢ) = p − p² = p(1 − p)。期待値の線形性より E(X) = np、独立な確率変数の和の分散の加法性より V(X) = np(1 − p)。",
                },
            ],
            "match": {
                "subjectIds": {"mathB"},
                "unitIds": {"mathB-u2"},
                "include": r"二項分布|標本比率|信頼区間|仮説検定|帰無仮説|有意水準|標準化|棄却",
                "limit": 12,
            },
        },
        # 6. 数学C：ベクトル
        {
            "id": "math-comp-space-vectors",
            "category": "math",
            "diagramId": "math-comp-diag-space-sphere",
            "subjectName": "数学C",
            "unitName": "ベクトル",
            "title": "空間ベクトル・球面の方程式・直線と平面の交点",
            "subtitle": "対称点・球面の切り口円 r' = √(r² − d²)・共面条件と垂線の足",
            "summary": "空間座標 (x, y, z) でもベクトルの加減・内積・垂直条件は平面と全く同じ形で拡張される。球面が平面で切り取られる円の半径は三平方の定理 r' = √(r² − d²)。直線と平面の交点や垂線の足は「直線上（媒介変数 t）＋平面上（s + t + u = 1 または法線内積 0）」の連立で一発で求まる。",
            "formulas": [
                {
                    "label": "空間座標の距離と対称点",
                    "expr": "2点距離 √((x₂−x₁)²+(y₂−y₁)²+(z₂−z₁)²) ／ xy平面対称 (a, b, −c)、z軸対称 (−a, −b, c)、原点対称 (−a, −b, −c)",
                },
                {
                    "label": "球面の方程式と平面による切り口円",
                    "expr": "中心 (a, b, c), 半径 r：(x − a)² + (y − b)² + (z − c)² = r² ／ 中心から平面までの距離 d (d < r) のとき切り口円の半径 r' = √(r² − d²)",
                },
                {
                    "label": "直線と平面の交点・垂線の足の定型",
                    "expr": "平面 ABC 上の点 P：[[vec:OP]] = s[[vec:OA]] + t[[vec:OB]] + u[[vec:OC]] (s + t + u = 1) ／ 垂線 PH ⊥ 平面 ⇒ [[vec:PH]]·[[vec:AB]] = 0 かつ [[vec:PH]]·[[vec:AC]] = 0",
                },
                {
                    "label": "空間ベクトルの成分内積と三角形面積",
                    "expr": "[[vec:a]]·[[vec:b]] = a₁b₁ + a₂b₂ + a₃b₃ ／ 空間の △ABC 面積 S = ½√(|[[vec:AB]]|²|[[vec:AC]]|² − ([[vec:AB]]·[[vec:AC]])²)",
                },
            ],
            "steps": [
                "対称点は「基準にする軸・平面の座標だけ符号をそのまま残し、それ以外の座標の符号を反転する」と瞬時に判定できる。",
                "球面の一般形 x² + y² + z² + lx + my + nz + d = 0 は x, y, z ごとに平方完成して中心と半径を出す。座標平面に接するなら「中心の残り座標の絶対値＝半径」。",
                "直線 OD と平面 ABC の交点 P は、[[vec:OP]] = k[[vec:OD]] を平面上の係数表示 s[[vec:OA]] + t[[vec:OB]] + u[[vec:OC]] と係数比較し、s + t + u = 1 から k を解く。",
            ],
            "example": {
                "problem": "球面 (x − 1)² + (y + 2)² + (z − 3)² = 25 が xy 平面（z = 0）と交わってできる円の中心と半径を求めよ。",
                "solution": "球面の中心は (1, −2, 3)、半径 r = 5。中心から xy 平面までの距離は d = |3| = 3。よって切り口円の中心は (1, −2, 0)、半径は r' = √(r² − d²) = √(25 − 9) = 4。",
            },
            "tips": "4点が同一平面上にあるか問われたら、[[vec:AD]] = s[[vec:AB]] + t[[vec:AC]] とおいて x, y 成分で s, t を解き、z 成分にも一致するかを確かめる（共面条件）。",
            "keywords": ["空間ベクトル", "球面の方程式", "空間座標", "対称点", "切り口円", "共面条件", "直線と平面の交点", "垂線の足"],
            "proofs": [
                {
                    "title": "球面と平面の切り口円半径 r' = √(r² − d²) の導出",
                    "body": "球面の中心 C から平面 α へ下ろした垂線の足を H とすると CH = d。平面 α 上で球面との交点 P をとると △CHP は ∠H = 90° の直角三角形になり、斜辺 CP = r。三平方の定理より HP = √(r² − d²) が P の選び方によらず一定なので、交線は H を中心・半径 √(r² − d²) の円。",
                },
            ],
            "match": {
                "subjectIds": {"mathC"},
                "unitIds": {"mathC-u1"},
                "include": r"球面|空間座標|空間.*距離|共面|平面の方程式|法線|交点",
                "limit": 12,
            },
        },
        # 7. 数学C：平面上の曲線と複素数平面
        {
            "id": "math-comp-parametric-polar",
            "category": "math",
            "diagramId": "math-comp-diag-polar-curves",
            "subjectName": "数学C",
            "unitName": "平面上の曲線と複素数平面",
            "title": "媒介変数表示・2次曲線の平行移動と離心率・極方程式",
            "subtitle": "楕円・双曲線・サイクロイドのパラメータと極座標 r = 2a cos θ",
            "summary": "曲線上の点をパラメータ t や θ で表すと、動点・最大最小・軌跡の計算が簡潔になる。2次曲線の平行移動は x → x − p, y → y − q と置き換えるだけで中心・焦点・準線・漸近線も同じだけ移動する。極方程式は r cos θ = x, r sin θ = y, r² = x² + y² の3式で直交座標と自在に行き来する。",
            "formulas": [
                {
                    "label": "主な曲線の媒介変数表示",
                    "expr": "円 (r cos θ, r sin θ) ／ 放物線 (pt², 2pt) ／ 楕円 (a cos θ, b sin θ) ／ 双曲線 (a/cos θ, b tan θ) ／ サイクロイド x = a(θ − sin θ), y = a(1 − cos θ)",
                },
                {
                    "label": "2次曲線の平行移動（中心 (p, q)）",
                    "expr": "楕円 (x − p)²/a² + (y − q)²/b² = 1 ／ 双曲線 (x − p)²/a² − (y − q)²/b² = 1（漸近線 y − q = ±(b/a)(x − p)）",
                },
                {
                    "label": "離心率 e = PF/PH による統一分類",
                    "expr": "0 < e < 1：楕円 ／ e = 1：放物線 ／ e > 1：双曲線（焦点・準線との距離比が一定になる点の軌跡）",
                },
                {
                    "label": "代表的な極方程式（極 O、始線 Ox）",
                    "expr": "円（原点中心）r = a ／ 円（(a, 0) 中心・半径 a）r = 2a cos θ ／ 直線 r cos(θ − α) = p ／ カージオイド r = a(1 + cos θ)",
                },
            ],
            "steps": [
                "媒介変数消去の基本は、sin θ, cos θ 型なら sin²θ + cos²θ = 1、1/cos θ と tan θ 型なら 1/cos²θ − tan²θ = 1、直線・放物線型なら t を代入消去する（消去後は必ず元の変域から x, y の範囲を確認！）。",
                "極方程式を直交座標に直すときは、両辺に r を掛けて r² = x² + y²、r cos θ = x、r sin θ = y の塊を作るのが最短。",
                "平行移動した2次曲線の焦点・準線・頂点を聞かれたら、まず移動前の標準形（中心 (0, 0)）で全て求め、最後に全座標へ (+p, +q) を足す。",
            ],
            "example": {
                "problem": "極方程式 r = 6 cos θ を直交座標の方程式に直し、どのような図形か答えよ。",
                "solution": "両辺に r を掛けると r² = 6r cos θ。r² = x² + y²、r cos θ = x を代入すると x² + y² = 6x ⇔ (x − 3)² + y² = 9。したがって中心 (3, 0)、半径 3 の円。",
            },
            "tips": "楕円 x = a cos θ, y = b sin θ 上の点と直線・関数の最大最小は、媒介変数表示を代入して三角関数の合成に持ち込むと微分なしで一瞬で解ける。",
            "keywords": ["媒介変数", "サイクロイド", "2次曲線", "平行移動", "離心率", "極座標", "極方程式", "カージオイド", "漸近線"],
            "proofs": [
                {
                    "title": "極方程式 r = 2a cos θ が円を表すことの証明",
                    "body": "極 O と点 A(2a, 0) を直径の両端とする円周上の点を P(r, θ) とすると、直径に対する円周角より ∠OPA = 90°。直角三角形 OPA において OP = OA cos θ となるから r = 2a cos θ。なお r = 0 となる θ = π/2 で極 O も含まれる。",
                },
            ],
            "match": {
                "subjectIds": {"mathC"},
                "unitIds": {"mathC-u2"},
                "include": r"媒介変数|極座標|極方程式|サイクロイド|離心率|平行移動|漸近線",
                "limit": 12,
            },
        },
    ]


def _check_clean_text(errors: list[str], label: str, text: str) -> None:
    if not isinstance(text, str):
        errors.append(f"{label}: expected str, got {type(text).__name__}")
        return
    if "[[vec:" in text:
        stripped = VEC_TOKEN_RE.sub("V", text)
        if "[[vec:" in stripped or "[[" in stripped:
            errors.append(f"{label}: malformed [[vec:...]] token in {text!r}")
    for pat_name, pat in RAW_NOTATION_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(f"{label}: forbidden {pat_name} matched {m.group(0)!r} in {text!r}")
    for ch, cname in FORBIDDEN_FONT_CHARS:
        if ch in text:
            errors.append(f"{label}: forbidden char {cname} in {text!r}")
    em = EMOJI_AND_DECOR_RE.search(text)
    if em:
        errors.append(f"{label}: forbidden emoji/decor {em.group(0)!r} (U+{ord(em.group(0)):04X}) in {text!r}")
    m3 = FORBIDDEN_MATH3_RE.search(text)
    if m3:
        errors.append(f"{label}: forbidden Math III reference {m3.group(0)!r} in {text!r}")


def _extract_js_diagram_ids(js_path: Path) -> set[str]:
    if not js_path.exists():
        return set()
    code = js_path.read_text(encoding="utf-8")
    # DIAGRAMS オブジェクト内のキー定義 `'math-comp-diag-...':` を抽出
    return set(re.findall(r"['\"](math-comp-diag-[a-z0-9-]+)['\"]\s*:\s*\{", code))


def validate_math_complete() -> tuple[list[str], dict[str, Any]]:
    """全仕様・enrichments・図解 JS・既存項目非重複・問題リンクを検証する。"""
    errors: list[str] = []
    specs = get_math_complete_specs()
    enrichments = get_math_complete_enrichments()
    all_questions, valid_ids = load_all_questions()

    from generators.build_references import build_reference_specs
    from generators.ref_math_ext import get_math_extension_specs
    from generators.ref_math_expand import get_math_expansion_specs, get_math_proof_enrichments
    from generators.ref_existing_expand import get_existing_expansion_specs

    # 統合前後いずれの状態でも検証できるよう、既存数学カードは math_complete 適用前スペックから構築する
    prev_proof_enr = get_math_proof_enrichments()
    base_items: list[dict[str, Any]] = []
    for sp in (
        build_reference_specs()
        + get_math_extension_specs()
        + get_math_expansion_specs()
        + get_existing_expansion_specs()
    ):
        if sp.get("category") != "math":
            continue
        it_copy = dict(sp)
        formulas = [dict(f) for f in (sp.get("formulas") or [])]
        proofs = [dict(p) for p in (sp.get("proofs") or [])]
        pe = prev_proof_enr.get(sp.get("id", ""))
        if isinstance(pe, dict):
            seen_l = {f.get("label") for f in formulas if isinstance(f, dict)}
            seen_e = {f.get("expr") for f in formulas if isinstance(f, dict)}
            for ef in pe.get("extraFormulas") or []:
                if isinstance(ef, dict) and ef.get("label") not in seen_l and ef.get("expr") not in seen_e:
                    formulas.append(dict(ef))
                    seen_l.add(ef.get("label"))
                    seen_e.add(ef.get("expr"))
            if pe.get("proofs"):
                proofs.extend(dict(p) for p in pe["proofs"])
        it_copy["formulas"] = formulas
        if proofs:
            it_copy["proofs"] = proofs
        base_items.append(it_copy)

    existing_by_id = {it["id"]: it for it in base_items if isinstance(it, dict) and it.get("id")}
    existing_titles = {it.get("title") for it in base_items if isinstance(it, dict)}
    if OUTPUT_PATH.exists():
        ref_data = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        for it in ref_data.get("items") or []:
            if isinstance(it, dict) and not str(it.get("id", "")).startswith("math-comp-"):
                if it.get("title"):
                    existing_titles.add(it["title"])

    # 1. JS モジュール側の図解 ID と整合チェック
    if not DIAGRAMS_JS_PATH.exists():
        errors.append(f"missing diagram module: {DIAGRAMS_JS_PATH}")
    else:
        js_bytes = DIAGRAMS_JS_PATH.read_bytes()
        if js_bytes.startswith(b"\xef\xbb\xbf"):
            errors.append("modules/ref_diagrams_math_complete.js must not contain UTF-8 BOM")
        js_text = js_bytes.decode("utf-8")
        for ch, cname in FORBIDDEN_FONT_CHARS:
            if ch in js_text:
                errors.append(f"ref_diagrams_math_complete.js: forbidden char {cname}")
        em = EMOJI_AND_DECOR_RE.search(js_text)
        if em:
            errors.append(f"ref_diagrams_math_complete.js: forbidden emoji/decor U+{ord(em.group(0)):04X}")
        m3 = FORBIDDEN_MATH3_RE.search(js_text)
        if m3:
            errors.append(f"ref_diagrams_math_complete.js: forbidden Math III term {m3.group(0)!r}")
        js_ids = _extract_js_diagram_ids(DIAGRAMS_JS_PATH)
        if js_ids != MATH_COMPLETE_DIAGRAM_IDS:
            missing = sorted(MATH_COMPLETE_DIAGRAM_IDS - js_ids)
            extra = sorted(js_ids - MATH_COMPLETE_DIAGRAM_IDS)
            errors.append(f"diagram ID mismatch between py & js: missing={missing}, extra={extra}")

    # 2. Enrichments 検証（既存 ID 実在、既存 diagramId 上書き禁止、公式/証明重複ゼロ）
    used_diag_ids: set[str] = set()
    enr_formula_count = 0
    enr_proof_count = 0
    enr_diag_count = 0

    for target_id, enr in enrichments.items():
        if target_id not in existing_by_id:
            errors.append(f"enrichment target id not found in references.json: {target_id}")
            continue
        base_item = existing_by_id[target_id]
        if base_item.get("category") != "math":
            errors.append(f"enrichment target {target_id} is not category='math'")

        if "diagramId" in enr:
            did = enr["diagramId"]
            if base_item.get("diagramId"):
                errors.append(
                    f"enrichment {target_id}: MUST NOT overwrite existing diagramId {base_item.get('diagramId')!r}"
                )
            if did not in MATH_COMPLETE_DIAGRAM_IDS:
                errors.append(f"enrichment {target_id}: unknown diagramId {did!r}")
            used_diag_ids.add(did)
            enr_diag_count += 1

        base_labels = {f.get("label") for f in base_item.get("formulas") or [] if isinstance(f, dict)}
        base_exprs = {f.get("expr") for f in base_item.get("formulas") or [] if isinstance(f, dict)}
        for idx, ef in enumerate(enr.get("extraFormulas") or []):
            if not isinstance(ef, dict) or not ef.get("label") or not ef.get("expr"):
                errors.append(f"enrichment {target_id}.extraFormulas[{idx}]: invalid formula object")
                continue
            if ef["label"] in base_labels:
                errors.append(f"enrichment {target_id}.extraFormulas[{idx}]: duplicate label {ef['label']!r}")
            if ef["expr"] in base_exprs:
                errors.append(f"enrichment {target_id}.extraFormulas[{idx}]: duplicate expr")
            _check_clean_text(errors, f"enr:{target_id}.extraFormulas[{idx}].label", ef["label"])
            _check_clean_text(errors, f"enr:{target_id}.extraFormulas[{idx}].expr", ef["expr"])
            base_labels.add(ef["label"])
            base_exprs.add(ef["expr"])
            enr_formula_count += 1

        base_ptitles = {p.get("title") for p in base_item.get("proofs") or [] if isinstance(p, dict)}
        for idx, pr in enumerate(enr.get("proofs") or []):
            if not isinstance(pr, dict) or not pr.get("title") or not pr.get("body"):
                errors.append(f"enrichment {target_id}.proofs[{idx}]: invalid proof object")
                continue
            if pr["title"] in base_ptitles:
                errors.append(f"enrichment {target_id}.proofs[{idx}]: duplicate proof title {pr['title']!r}")
            _check_clean_text(errors, f"enr:{target_id}.proofs[{idx}].title", pr["title"])
            _check_clean_text(errors, f"enr:{target_id}.proofs[{idx}].body", pr["body"])
            base_ptitles.add(pr["title"])
            enr_proof_count += 1

    # 3. 新規 specs（math-comp-*）検証
    seen_spec_ids: set[str] = set()
    link_summary: list[tuple[str, int, str]] = []
    for spec in specs:
        sid = spec.get("id", "")
        if not sid.startswith("math-comp-"):
            errors.append(f"spec id must start with 'math-comp-': {sid!r}")
        if sid in seen_spec_ids:
            errors.append(f"duplicate spec id: {sid}")
        seen_spec_ids.add(sid)
        if sid in existing_by_id:
            errors.append(f"spec id collides with existing references.json item: {sid}")
        if spec.get("category") != "math":
            errors.append(f"{sid}: category must be 'math'")
        if spec.get("title") in existing_titles:
            errors.append(f"{sid}: duplicate title with existing item: {spec.get('title')!r}")
        for key in EXPECTED_SPEC_KEYS:
            if key not in spec or not spec[key]:
                errors.append(f"{sid}: missing required key {key!r}")
        did = spec.get("diagramId")
        if did not in MATH_COMPLETE_DIAGRAM_IDS:
            errors.append(f"{sid}: unknown diagramId {did!r}")
        else:
            used_diag_ids.add(did)

        if not isinstance(spec.get("steps"), list) or len(spec["steps"]) < 2:
            errors.append(f"{sid}: steps must contain at least 2 entries")
        ex = spec.get("example")
        if not isinstance(ex, dict) or not ex.get("problem") or not ex.get("solution"):
            errors.append(f"{sid}: example must contain problem and solution")

        for field_name, text in _iter_text_fields(spec):
            _check_clean_text(errors, f"{sid}.{field_name}", text)

        m = spec.get("match") or {}
        qids = select_matching_question_ids(
            all_questions,
            subject_ids=set(m.get("subjectIds") or ()),
            unit_ids=set(m.get("unitIds") or ()) or None,
            include_regex=m.get("include") or "",
            exclude_regex=m.get("exclude"),
            limit=int(m.get("limit", 12)),
        )
        if len(qids) < MIN_QUESTION_IDS_PER_ITEM:
            errors.append(f"{sid}: matched only {len(qids)} questions (< {MIN_QUESTION_IDS_PER_ITEM})")
        if len(qids) < TARGET_MIN_LINKS:
            errors.append(f"{sid}: expected {TARGET_MIN_LINKS} matched questions, got {len(qids)}")
        dead = [qid for qid in qids if qid not in valid_ids]
        if dead:
            errors.append(f"{sid}: dead questionIds {dead}")
        link_summary.append((sid, len(qids), spec.get("diagramId", "")))

    # 全 12 図解が使用されているか確認
    unused_diags = sorted(MATH_COMPLETE_DIAGRAM_IDS - used_diag_ids)
    if unused_diags:
        errors.append(f"unused diagramIds in MATH_COMPLETE_DIAGRAM_IDS: {unused_diags}")

    stats = {
        "new_items": len(specs),
        "enriched_items": len(enrichments),
        "enr_diagrams": enr_diag_count,
        "enr_formulas": enr_formula_count,
        "enr_proofs": enr_proof_count,
        "total_diagrams": len(MATH_COMPLETE_DIAGRAM_IDS),
        "links": link_summary,
    }
    return errors, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate math complete reference specs & enrichments")
    parser.add_argument("--check", action="store_true", help="Run full validation checks")
    args = parser.parse_args(argv)
    if not args.check:
        parser.print_help()
        return 0

    errors, stats = validate_math_complete()
    if errors:
        print(f"[FAIL] ref_math_complete validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    total_links = sum(n for _, n, _ in stats["links"])
    print(
        f"[PASS] [CHECK] ref_math_complete valid: "
        f"{stats['new_items']} new items ({total_links} links), "
        f"{stats['enriched_items']} enriched items "
        f"(+{stats['enr_diagrams']} diagrams, +{stats['enr_formulas']} formulas, +{stats['enr_proofs']} proofs), "
        f"{stats['total_diagrams']} total diagrams"
    )
    for sid, n, did in stats["links"]:
        print(f"  - {sid}: {n} questions | diagram={did}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
