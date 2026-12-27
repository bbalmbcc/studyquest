#!/usr/bin/env python3
"""
Manabits Reference Data Builder & Validator (`data/references.json`)

数学・英語・現代文・古典・化学の「公式・解法・暗記まとめ」データを生成し、
実在する問題ID（`data/questions*.json` / `data/vocab_*.json`）と紐づけて検証する。

Usage:
    python generators/build_references.py          # data/references.json を生成・検証
    python generators/build_references.py --check  # 既存 data/references.json を検証のみ
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
DATA_DIR = REPO_ROOT / "data"
OUTPUT_PATH = DATA_DIR / "references.json"

REQUIRED_CATEGORIES = (
    "math",
    "english",
    "japanese",
    "chemistry",
    "biology",
    "info",
    "rekishi",
    "sekaishi",
    "koukyou",
)
MIN_QUESTION_IDS_PER_ITEM = 5

# 生の未整形表記（x^2, Al^3+, sqrt(...), H2O, 結合文字矢印・ドット演算子 等）を検出する禁止パターン
RAW_NOTATION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("raw caret exponent/charge (^)", re.compile(r"[A-Za-z0-9\)\]\}⁰-⁹]\^[A-Za-z0-9\+\-\(\{]")),
    ("raw sqrt(...)", re.compile(r"\bsqrt\s*\(", re.IGNORECASE)),
    ("raw log10", re.compile(r"\blog10\b")),
    ("raw <= / >=", re.compile(r"(?<!<)<=|>=|(?<!-)->")),
    ("raw H2O/CO2/H2SO4/O2/N2/NH3/CH4/SO4/NO3/MnO4", re.compile(
        r"\b(?:H2O|CO2|H2SO4|HNO3|C3H8|C2H4|C2H6|NH3|CH4|O2|H2|N2|Cl2|SO2|SO4\^?2-|NO3\^?-|MnO4\^?-|Al3\+|Fe2\+|Fe3\+|Cu2\+|Ca2\+|Mg2\+|Zn2\+|NH4\+|OH-)\b"
    )),
    ("combining vector arrow (U+20D7)", re.compile(r"\u20d7")),
    ("dot operator (U+22C5)", re.compile(r"\u22c5")),
    ("unsafe combining symbol (U+20D0-U+20FF)", re.compile(r"[\u20d0-\u20d6\u20d8-\u20ff]")),
]

# 許可された図解 diagramId のホワイトリスト（JP/Chem 拡張時もここに追加）
ALLOWED_DIAGRAM_IDS: frozenset[str] = frozenset({
    "math-quad-vertex",
    "math-quad-discriminant",
    "math-trig-triangle",
    "math-trig-unit-circle",
    "math-calculus-integral",
    "math-vector-inner-product",
    "math-quad-placement",
    "math-circle-power",
    "math-fig-distance",
    "math-cubic-8box",
    "math-normal-dist",
    "math-vector-lever",
    "math-conics-overview",
    "math-complex-rotation",
    # 歴史総合・世界史探究・公共
    "soc-rekishi-modern-flow",
    "soc-rekishi-versailles-washington",
    "soc-rekishi-cold-war-timeline",
    "soc-sekaishi-ancient-axes",
    "soc-sekaishi-trade-networks",
    "soc-sekaishi-religion-compare",
    "soc-koukyou-ethics-map",
    "soc-koukyou-separation-powers",
    "soc-koukyou-supply-demand",
    # 生物基礎・情報Ⅰ
    "bio-atp-metabolism",
    "bio-central-dogma",
    "bio-glucose-feedback",
    "bio-immune-pathway",
    "info-logic-half-adder",
    "info-tcpip-layers",
    "info-binary-search",
    "info-correlation-regression",
    # 既存4教科拡充
    "exp2-diag-math-linear-prog",
    "exp2-diag-eng-tense-timeline",
    "exp2-diag-jp-keigo-map",
    "exp2-diag-chem-electrolysis",
    "exp2-diag-chem-equilibrium",
    # 歴史総合・世界史探究 拡充（勢力図・陸海路マップ）
    "hist2-map-ancient-silkroad",
    "hist2-map-islam-mongol",
    "hist2-map-age-of-sail",
    "hist2-map-imperialism-routes",
    "hist2-map-world-wars",
    "hist2-map-coldwar-blocs",
    "hist2-map-eurasia-comparison",
    "hist2-map-east-asia-modern",
    # 公共・生物基礎・情報Ⅰ 拡充
    "cbi-diag-fx-trade-flow",
    "cbi-diag-lorenz-gini",
    "cbi-diag-un-organs",
    "cbi-diag-cell-cycle-dna",
    "cbi-diag-oxygen-dissociation",
    "cbi-diag-biome-climate-map",
    "cbi-diag-crypto-signature",
    "cbi-diag-huffman-parity",
    "cbi-diag-monte-carlo",
    # 数学ⅠAⅡBC 完全網羅＆図解セット
    "math-comp-diag-geom-tricks",
    "math-comp-diag-polyhedron-space",
    "math-comp-diag-exp-log-graphs",
    "math-comp-diag-boxplot-outlier",
    "math-comp-diag-regression",
    "math-comp-diag-venn-logic",
    "math-comp-diag-two-circles",
    "math-comp-diag-trig-graphs",
    "math-comp-diag-exp-log-ineq",
    "math-comp-diag-hypothesis-test",
    "math-comp-diag-space-sphere",
    "math-comp-diag-polar-curves",
})

VEC_TOKEN_RE = re.compile(r"\[\[vec:([A-Za-z0-9_′'+-]+)\]\]")

CATEGORIES = [
    {"id": "math", "label": "数学", "icon": "∑", "color": "var(--math)"},
    {"id": "english", "label": "英語", "icon": "A", "color": "var(--eigo)"},
    {"id": "japanese", "label": "現代文・古典", "icon": "文", "color": "var(--kokugo)"},
    {"id": "chemistry", "label": "化学", "icon": "化", "color": "var(--rika)"},
    {"id": "biology", "label": "生物基礎", "icon": "生", "color": "var(--rika)"},
    {"id": "info", "label": "情報Ⅰ", "icon": "情", "color": "var(--joho)"},
    {"id": "rekishi", "label": "歴史総合", "icon": "歴", "color": "var(--shakai)"},
    {"id": "sekaishi", "label": "世界史探究", "icon": "世", "color": "var(--shakai)"},
    {"id": "koukyou", "label": "公共", "icon": "公", "color": "var(--shakai)"},
]


def load_all_questions() -> tuple[list[dict[str, Any]], set[str]]:
    """data/questions*.json および data/vocab_*.json から全問題および有効ID集合を読み込む。"""
    questions: list[dict[str, Any]] = []
    valid_ids: set[str] = set()

    q_files = [Path(p) for p in sorted(glob.glob(str(DATA_DIR / "questions*.json")))]

    for p in q_files:
        data = json.loads(p.read_text(encoding="utf-8"))
        for q in data.get("questions", []):
            qid = q.get("id")
            if isinstance(qid, str) and qid:
                questions.append(q)
                valid_ids.add(qid)

    vocab_files = [
        ("target1900", DATA_DIR / "vocab_target1900.json"),
        ("eiken_pre1_ex", DATA_DIR / "vocab_eiken_pre1_ex.json"),
        ("kobun330", DATA_DIR / "vocab_kobun330.json"),
    ]
    for sid, vpath in vocab_files:
        if not vpath.exists():
            continue
        vdata = json.loads(vpath.read_text(encoding="utf-8"))
        for list_items in (vdata.get("units") or {}).values():
            for item in list_items:
                num = item.get("num")
                if num is None:
                    continue
                for suffix in ("ej-c", "ej-w", "ej-tf", "je-c", "je-w", "je-tf"):
                    valid_ids.add(f"{sid}-{num}-{suffix}")

    return questions, valid_ids


def select_matching_question_ids(
    all_questions: list[dict[str, Any]],
    subject_ids: set[str],
    unit_ids: set[str] | None,
    include_regex: str,
    exclude_regex: str | None = None,
    limit: int = 12,
) -> list[str]:
    """指定教科・単元・正規表現に一致する実在問題IDを重複なく抽出する。"""
    inc = re.compile(include_regex, re.IGNORECASE)
    exc = re.compile(exclude_regex, re.IGNORECASE) if exclude_regex else None
    matched: list[str] = []
    seen: set[str] = set()

    for q in all_questions:
        if q.get("subjectId") not in subject_ids:
            continue
        if unit_ids and q.get("unitId") not in unit_ids:
            continue
        qid = q.get("id")
        if not qid or qid in seen:
            continue
        text = f"{q.get('question', '')} {q.get('explanation', '')}"
        if not inc.search(text):
            continue
        if exc and exc.search(text):
            continue
        seen.add(qid)
        matched.append(qid)
        if len(matched) >= limit:
            break

    return matched


def build_reference_specs() -> list[dict[str, Any]]:
    """全4分野（数学・英語・現代文・古典・化学）のまとめ項目仕様を定義する。"""
    return [
        # ===== 数学 (math) =====
        {
            "id": "math-quad-func",
            "category": "math",
            "diagramId": "math-quad-vertex",
            "subjectName": "数学Ⅰ",
            "unitName": "二次関数",
            "title": "2次関数の平方完成と最大・最小",
            "subtitle": "軸の位置による場合分けと頂点座標の決定",
            "summary": "2次関数 y = ax² + bx + c は平方完成して標準形 y = a(x − p)² + q に直すことで、頂点 (p, q) と軸 x = p が直ちに求まる。定義域が制限される最大・最小問題では、軸と定義域の中央との位置関係で場合分けを行う。",
            "formulas": [
                {"label": "平方完成", "expr": "y = ax² + bx + c = a(x + b/2a)² − (b² − 4ac)/4a"},
                {"label": "頂点と軸", "expr": "頂点 (−b/2a, −(b² − 4ac)/4a)、軸 x = −b/2a"},
                {"label": "平行移動", "expr": "x軸方向に p、y軸方向に q 平行移動 → y − q = f(x − p)"},
            ],
            "steps": [
                "x² の係数 a で x² と x の項を括り、x の係数の半分の2乗を足し引きして平方完成する。",
                "a > 0（下に凸）か a < 0（上に凸）かを確認し、軸 x = p と定義域 [α, β] の位置関係を図示する。",
                "最小値（a > 0）は「軸が定義域の左外・内部・右外」の3通り、最大値は「軸が定義域の中央 (α + β)/2 より左か右か」の2通りで場合分けする。",
            ],
            "example": {
                "problem": "y = x² − 6x + 11 (1 ≦ x ≦ 4) の最大値・最小値と頂点を求めよ。",
                "solution": "平方完成すると y = (x − 3)² + 2 なので頂点は (3, 2)、軸は x = 3（下に凸）。軸 x = 3 は定義域 1 ≦ x ≦ 4 内にあり、中央 2.5 より右にあるため、x = 3 で最小値 2、x = 1 で最大値 (1 − 3)² + 2 = 6。",
            },
            "tips": "定義域に文字を含む場合も、まず放物線の概形と定義域の中央 (α + β)/2 を書き出すと場合分けの境界ミスを防げる。",
            "keywords": ["平方完成", "頂点", "軸", "最大値", "最小値", "定義域", "平行移動", "2次関数"],
            "match": {
                "subjectIds": {"math1"},
                "unitIds": {"math1-u3"},
                "include": r"頂点|平方完成|最大|最小|平行移動|対称移動|軸",
                "exclude": r"判別式|解の公式",
            },
        },
        {
            "id": "math-quad-eq",
            "category": "math",
            "diagramId": "math-quad-discriminant",
            "subjectName": "数学Ⅰ",
            "unitName": "二次関数・2次不等式",
            "title": "解の公式・判別式 D と2次不等式",
            "subtitle": "x軸との共有点の個数と不等式の解の範囲",
            "summary": "2次方程式 ax² + bx + c = 0 (a ≠ 0) の実数解の個数は、判別式 D = b² − 4ac の符号で決まる。2次不等式は放物線 y = ax² + bx + c と x軸の位置関係から視覚的に解くのが基本。",
            "formulas": [
                {"label": "解の公式", "expr": "x = (−b ± √(b² − 4ac)) / 2a"},
                {"label": "偶数公式 (b = 2b')", "expr": "x = (−b' ± √(b'² − ac)) / a"},
                {"label": "判別式 D", "expr": "D = b² − 4ac（D > 0: 2個、D = 0: 重解1個、D < 0: 0個）"},
            ],
            "steps": [
                "右辺を 0 に整理し、x² の係数が負なら全体に −1 を掛けて正にする（不等号の向き反転に注意）。",
                "左辺が因数分解できるか確認し、できなければ解の公式で境界 α, β (α < β) を求める。",
                "ax² + bx + c > 0 なら「外側 x < α, β < x」、< 0 なら「内側 α < x < β」とグラフで確定する。",
            ],
            "example": {
                "problem": "2次方程式 2x² − 5x + k = 0 が異なる2つの実数解をもつときの定数 k の値の範囲を求めよ。",
                "solution": "判別式 D = (−5)² − 4×2×k = 25 − 8k > 0 より、8k < 25 すなわち k < 25/8。",
            },
            "tips": "「共有点をもつ（接する場合も含む）」なら D ≧ 0、「異なる2つの〜」なら D > 0 と等号の有無を必ず確認する。",
            "keywords": ["判別式", "解の公式", "重解", "2次不等式", "共有点", "実数解"],
            "match": {
                "subjectIds": {"math1"},
                "unitIds": {"math1-u3"},
                "include": r"判別式|解の公式|2次方程式|二次方程式|2次不等式|共有点|実数解",
            },
        },
        {
            "id": "math-trig-ratio",
            "category": "math",
            "diagramId": "math-trig-triangle",
            "subjectName": "数学Ⅰ",
            "unitName": "図形と計量",
            "title": "三角比・正弦定理・余弦定理と面積",
            "subtitle": "三角形の辺・角・外接円半径・面積の総合解法",
            "summary": "鈍角 (90° < θ ≦ 180°) では cos θ < 0、tan θ < 0 となることに注意する。与えられた辺と角の条件に応じて、正弦定理・余弦定理・面積公式を使い分ける。",
            "formulas": [
                {"label": "相互関係", "expr": "sin²θ + cos²θ = 1、tan θ = sin θ / cos θ、1 + tan²θ = 1 / cos²θ"},
                {"label": "正弦定理", "expr": "a / sin A = b / sin B = c / sin C = 2R（R: 外接円の半径）"},
                {"label": "余弦定理", "expr": "a² = b² + c² − 2bc cos A、cos A = (b² + c² − a²) / 2bc"},
                {"label": "三角形の面積", "expr": "S = ½bc sin A = ½r(a + b + c)（r: 内接円の半径）"},
            ],
            "steps": [
                "三角形の図を描き、分かっている辺・角・半径をすべて書き込む。",
                "「向かい合う辺と角のペア」または「外接円の半径 R」があれば正弦定理、「2辺とその間の角」または「3辺」が分かれば余弦定理を使う。",
                "面積 S を求めた後、内接円の半径 r が問われたら S = ½r(a + b + c) へ代入する。",
            ],
            "example": {
                "problem": "△ABC で b = 5, c = 8, A = 60° のとき、a と面積 S を求めよ。",
                "solution": "余弦定理より a² = 5² + 8² − 2×5×8×cos 60° = 25 + 64 − 40 = 49、a > 0 より a = 7。面積 S = ½×5×8×sin 60° = 20×(√3/2) = 10√3。",
            },
            "tips": "cos A が負になったら A は鈍角。sin θ の値から角 θ を求めるときは、鋭角と鈍角の2通りの可能性を必ず検証する。",
            "keywords": ["三角比", "正弦定理", "余弦定理", "外接円", "内接円", "面積", "sin", "cos", "tan"],
            "match": {
                "subjectIds": {"math1"},
                "unitIds": {"math1-u4"},
                "include": r"sin|cos|tan|正弦定理|余弦定理|面積|外接円|内接円",
            },
        },
        {
            "id": "math-trig-func",
            "category": "math",
            "diagramId": "math-trig-unit-circle",
            "subjectName": "数学Ⅱ",
            "unitName": "三角関数",
            "title": "弧度法・加法定理・2倍角・三角関数の合成",
            "subtitle": "一般角の拡張と式変形の定型ルート",
            "summary": "180° = π [rad] の弧度法を用い、加法定理を起点に2倍角・半角の公式を導く。a sin θ + b cos θ の形は、合成によって単一の sin にまとめて最大・最小や方程式を解く。",
            "formulas": [
                {"label": "弧度法と扇形", "expr": "180° = π [rad]、弧の長さ l = rθ、面積 S = ½r²θ = ½rl"},
                {"label": "加法定理", "expr": "sin(α ± β) = sin α cos β ± cos α sin β、cos(α ± β) = cos α cos β ∓ sin α sin β"},
                {"label": "2倍角の公式", "expr": "sin 2α = 2 sin α cos α、cos 2α = cos²α − sin²α = 1 − 2sin²α = 2cos²α − 1"},
                {"label": "三角関数の合成", "expr": "a sin θ + b cos θ = √(a² + b²) sin(θ + α)（cos α = a/√(a²+b²), sin α = b/√(a²+b²)）"},
            ],
            "steps": [
                "角が混在している場合は、加法定理や2倍角・半角の公式で角を θ または 2θ に揃える。",
                "sin θ と cos θ の2次式は sin²θ + cos²θ = 1 で1種類に統一するか、2倍角で次数下げを行う。",
                "a sin θ + b cos θ の1次式は、点 (a, b) を座標平面に取って √(a² + b²) sin(θ + α) に合成し、θ + α の範囲から最大・最小を求める。",
            ],
            "example": {
                "problem": "√3 sin θ + cos θ (0 ≦ θ < 2π) を合成し、最大値と最小値を求めよ。",
                "solution": "点 (√3, 1) は原点からの距離 √(3 + 1) = 2、偏角 π/6 なので、2 sin(θ + π/6) となる。0 ≦ θ < 2π より π/6 ≦ θ + π/6 < 13π/6 なので最大値 2、最小値 −2。",
            },
            "tips": "cos(α + β) の符号は「コス・コス − シン・シン」と逆符号になる点、合成では sin の係数 a が x座標・cos の係数 b が y座標である点に注意。",
            "keywords": ["弧度法", "ラジアン", "加法定理", "2倍角", "半角", "三角関数の合成", "扇形"],
            "match": {
                "subjectIds": {"math2"},
                "unitIds": {"math2-u4"},
                "include": r"弧度法|ラジアン|加法定理|倍角|半角|合成|sin|cos|tan|扇形",
            },
        },
        {
            "id": "math-calculus",
            "category": "math",
            "diagramId": "math-calculus-integral",
            "subjectName": "数学Ⅱ",
            "unitName": "微分法と積分法",
            "title": "微分法（接線・極値）と定積分・1/6公式",
            "subtitle": "増減表の作成から放物線と直線の面積まで",
            "summary": "導関数 f'(x) の符号で関数の増減・極値が分かり、f'(a) は x = a における接線の傾きを表す。定積分では上下関係を押さえた上で、交点 α, β を用いる 1/6公式を積極活用する。",
            "formulas": [
                {"label": "微分の基本", "expr": "(xⁿ)' = nxⁿ⁻¹、定数の微分 = 0"},
                {"label": "接線の方程式", "expr": "点 (a, f(a)) における接線: y − f(a) = f'(a)(x − a)"},
                {"label": "積分の基本", "expr": "∫xⁿ dx = xⁿ⁺¹/(n + 1) + C、∫[a→b] f(x) dx = F(b) − F(a)"},
                {"label": "1/6公式", "expr": "∫[α→β] (x − α)(x − β) dx = −(β − α)³/6（面積なら |a|(β − α)³/6）"},
            ],
            "steps": [
                "極値・最大最小では f'(x) を計算し、f'(x) = 0 の解を求めて増減表を作成する。",
                "極大・極小は f'(x) の符号が「＋→−」なら極大、「−→＋」なら極小と判定する（f'(a) = 0 だけでは確定しない）。",
                "面積を求める際は、まず交点の x座標 α, β (α < β) と上下関係（上 − 下）を特定し、2次式なら 1/6公式で計算量を減らす。",
            ],
            "example": {
                "problem": "放物線 y = x² − 4x + 3 と直線 y = x − 1 で囲まれた図形の面積 S を求めよ。",
                "solution": "交点は x² − 4x + 3 = x − 1 ⇒ x² − 5x + 4 = (x − 1)(x − 4) = 0 より x = 1, 4。直線が上にあるので S = ∫[1→4] −(x − 1)(x − 4) dx = (4 − 1)³/6 = 27/6 = 9/2。",
            },
            "tips": "「点 (p, q) から引いた接線」は (p, q) が接点とは限らないため、接点を (t, f(t)) とおいて接線の方程式を作り、後から (p, q) を代入する。",
            "keywords": ["微分", "導関数", "接線", "増減表", "極大", "極小", "定積分", "面積", "1/6公式"],
            "match": {
                "subjectIds": {"math2"},
                "unitIds": {"math2-u6"},
                "include": r"微分|導関数|接線|極大|極小|極値|増減|積分|面積|極限",
            },
        },
        {
            "id": "math-sequence",
            "category": "math",
            "subjectName": "数学B",
            "unitName": "数列",
            "title": "数列（等差・等比・Σ公式・漸化式）",
            "subtitle": "一般項と和の公式・特性方程式による解法",
            "summary": "等差数列・等比数列の一般項と和の公式に加え、Σ計算・階差数列・漸化式を体系的に整理する。aₙ₊₁ = paₙ + q 型は特性方程式 α = pα + q で等比数列へ帰着させる。",
            "formulas": [
                {"label": "等差数列", "expr": "aₙ = a₁ + (n − 1)d、Sₙ = ½n(a₁ + aₙ) = ½n{2a₁ + (n − 1)d}"},
                {"label": "等比数列", "expr": "aₙ = a₁rⁿ⁻¹、Sₙ = a₁(1 − rⁿ)/(1 − r) = a₁(rⁿ − 1)/(r − 1) (r ≠ 1)"},
                {"label": "Σの公式", "expr": "Σk = n(n + 1)/2、Σk² = n(n + 1)(2n + 1)/6、Σk³ = {n(n + 1)/2}²"},
                {"label": "階差数列 (n ≧ 2)", "expr": "bₙ = aₙ₊₁ − aₙ のとき aₙ = a₁ + Σ[k=1→n−1] bₖ（n ≧ 2）"},
            ],
            "steps": [
                "隣り合う項の差が一定なら等差、比が一定なら等比、差が数列になるなら階差数列を疑う。",
                "和 Sₙ から一般項 aₙ を求める際は、a₁ = S₁ と aₙ = Sₙ − Sₙ₋₁ (n ≧ 2) を分け、最後に n = 1 で一致するか確認する。",
                "漸化式 aₙ₊₁ = paₙ + q は特性方程式 α = pα + q を解き、aₙ₊₁ − α = p(aₙ − α) として公比 p の等比数列で解く。",
            ],
            "example": {
                "problem": "a₁ = 3、aₙ₊₁ = 2aₙ − 1 で定められる数列 {aₙ} の一般項を求めよ。",
                "solution": "特性方程式 α = 2α − 1 より α = 1。aₙ₊₁ − 1 = 2(aₙ − 1) となり、数列 {aₙ − 1} は初項 a₁ − 1 = 2、公比 2 の等比数列。よって aₙ − 1 = 2×2ⁿ⁻¹ = 2ⁿ ⇒ aₙ = 2ⁿ + 1。",
            },
            "tips": "階差数列の和は上限が n − 1 であり n ≧ 2 が条件。さらに等比数列の和では公比 r = 1 の場合分けを忘れないこと。",
            "keywords": ["等差数列", "等比数列", "Σ", "シグマ", "階差数列", "漸化式", "特性方程式"],
            "match": {
                "subjectIds": {"mathB"},
                "unitIds": {"mathB-u1"},
                "include": r"等差|等比|Σ|階差|漸化式|初項|公差|公比|一般項",
            },
        },
        {
            "id": "math-vector",
            "category": "math",
            "diagramId": "math-vector-inner-product",
            "subjectName": "数学C",
            "unitName": "ベクトル",
            "title": "ベクトル（成分演算・内積・垂直条件・位置ベクトル）",
            "subtitle": "図形問題をベクトルの計算へ翻訳する定型手順",
            "summary": "ベクトルの大きさ・角度・垂直関係は内積 [[vec:a]] · [[vec:b]] を軸に処理する。図形の位置関係はすべて「1つの始点」からの位置ベクトルで表し、係数和 = 1（共線条件）などの定型条件に持ち込む。",
            "formulas": [
                {"label": "成分と大きさ", "expr": "[[vec:a]] = (a₁, a₂) のとき |[[vec:a]]| = √(a₁² + a₂²)"},
                {"label": "内積の定義と成分", "expr": "[[vec:a]] · [[vec:b]] = |[[vec:a]]||[[vec:b]]| cos θ = a₁b₁ + a₂b₂"},
                {"label": "平行・垂直条件", "expr": "平行: [[vec:a]] = k[[vec:b]]（a₁b₂ − a₂b₁ = 0）／ 垂直: [[vec:a]] · [[vec:b]] = 0"},
                {"label": "内分・重心", "expr": "m:n 内分 [[vec:p]] = (n[[vec:a]] + m[[vec:b]])/(m + n)、重心 [[vec:g]] = ([[vec:a]] + [[vec:b]] + [[vec:c]])/3"},
            ],
            "steps": [
                "問題の条件に現れるベクトルを、1つの始点（O または頂点 A）からの基本ベクトル [[vec:a]], [[vec:b]] に統一する。",
                "大きさ |[[vec:a]] + t[[vec:b]]| を扱うときは2乗して |[[vec:a]] + t[[vec:b]]|² = |[[vec:a]]|² + 2t([[vec:a]] · [[vec:b]]) + t²|[[vec:b]]|² と展開する。",
                "交点 P の位置ベクトルは、2本の直線上にそれぞれ乗る条件（[[vec:OP]] = s[[vec:OA]] + t[[vec:OB]] など）を立てて係数比較で求める。",
            ],
            "example": {
                "problem": "[[vec:a]] = (2, 1), [[vec:b]] = (−1, 3) について、[[vec:a]] + t[[vec:b]] と [[vec:a]] − [[vec:b]] が垂直になる実数 t を求めよ。",
                "solution": "[[vec:a]] + t[[vec:b]] = (2 − t, 1 + 3t)、[[vec:a]] − [[vec:b]] = (3, −2)。垂直条件より内積 (2 − t)×3 + (1 + 3t)×(−2) = 6 − 3t − 2 − 6t = 4 − 9t = 0 ⇒ t = 4/9。",
            },
            "tips": "直線上にある条件（A, B, P が一直線上）は「[[vec:OP]] = s[[vec:OA]] + t[[vec:OB]] かつ s + t = 1」。平面上の3点と交わる条件も同様に「係数の和 = 1」が最強の武器になる。",
            "keywords": ["ベクトル", "内積", "垂直条件", "平行条件", "位置ベクトル", "共線条件", "成分"],
            "match": {
                "subjectIds": {"mathC"},
                "unitIds": {"mathC-u1"},
                "include": r"ベクトル|内積|垂直|平行|成分|単位ベクトル|位置ベクトル|なす角",
            },
        },
        {
            "id": "math-probability",
            "category": "math",
            "subjectName": "数学A",
            "unitName": "場合の数と確率",
            "title": "順列・組合せ・反復試行と条件付き確率",
            "subtitle": "数え上げの分類と余事象・条件付き確率の公式",
            "summary": "順序を考慮して並べるのが順列 ₙPᵣ、順序を問わず選ぶのが組合せ ₙCᵣ。「少なくとも1つ〜」は余事象 1 − P(Ā) で求め、事象 A が起きた前提での事象 B の確率が条件付き確率 P_A(B) である。",
            "formulas": [
                {"label": "順列・円順列", "expr": "ₙPᵣ = n! / (n − r)!、n人の円順列 = (n − 1)!"},
                {"label": "組合せ", "expr": "ₙCᵣ = n! / {r!(n − r)!}、ₙCᵣ = ₙCₙ₋ᵣ"},
                {"label": "反復試行の確率", "expr": "n回中 r回成功する確率: ₙCᵣ pʳ(1 − p)ⁿ⁻ʳ"},
                {"label": "余事象と条件付き確率", "expr": "P(Ā) = 1 − P(A)、P_A(B) = P(A ∩ B) / P(A)"},
            ],
            "steps": [
                "「並べる（区別あり）」か「選ぶ（区別なし）」か、また「同じものを含む順列（n!/(p!q!)）」かを判断する。",
                "確率の計算では、同じものでもすべて区別して根元事象を同様に確からしく揃える。",
                "「少なくとも〜」「〜でない」が見えたら余事象を使い、条件付き確率は P(A) と P(A ∩ B) を別々に計算して割る。",
            ],
            "example": {
                "problem": "赤玉3個、白玉4個が入った袋から同時に3個取り出すとき、少なくとも1個は赤玉である確率を求めよ。",
                "solution": "すべて白玉になる余事象の確率は ₄C₃ / ₇C₃ = 4 / 35。よって求める確率は 1 − 4/35 = 31/35。",
            },
            "tips": "確率の分母・分子で「玉を区別する・しない」が混在すると誤答する。確率計算では常にすべての玉を区別して数えるのが鉄則。",
            "keywords": ["順列", "組合せ", "円順列", "反復試行", "余事象", "条件付き確率", "期待値"],
            "match": {
                "subjectIds": {"mathA"},
                "unitIds": {"mathA-u1"},
                "include": r"順列|組合せ|確率|反復試行|余事象|条件付き|円順列",
            },
        },
        # ===== 英語 (english) =====
        {
            "id": "eng-relative",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "比較と関係詞",
            "title": "関係代名詞・関係副詞・複合関係詞の選択",
            "subtitle": "先行詞の種類と後続節の「完全・不完全」による見分け方",
            "summary": "関係詞の選択は「先行詞が何か」だけでなく「関係詞の後ろの節が名詞の欠け（不完全文）を含むか、欠けのない完全文か」で決まる。先行詞を含む関係代名詞 what やカンマ付きの非制限用法も頻出。",
            "formulas": [
                {"label": "関係代名詞（後ろが不完全）", "expr": "人: who / whose / whom、物・動物: which / whose、汎用: that（非制限・前置詞直後は不可）"},
                {"label": "先行詞を含む what", "expr": "what = the thing(s) which 〜（〜すること・もの）"},
                {"label": "関係副詞（後ろが完全）", "expr": "場所: where、時: when、理由: why、方法: how（先行詞 the way と共起不可）"},
                {"label": "前置詞 + 関係代名詞", "expr": "in which / at which / on which = where / when（後ろは完全文）"},
            ],
            "steps": [
                "空所の直前に先行詞があるか確認する（無ければ what や複合関係詞 whoever / whatever を疑う）。",
                "空所の後ろの文に主語(S)・目的語(O)・前置詞の目的語の欠けがあるかチェックする：欠けあり→関係代名詞、完全文→関係副詞（または前置詞＋関係代名詞）。",
                "カンマ（,）がある非制限用法では that は使えず、前文全体を受ける場合は which を使う。",
            ],
            "example": {
                "problem": "This is the city (   ) I was born and raised. / Show me (   ) you bought.",
                "solution": "1問目は I was born and raised が受動態で完全文（in the city の副詞要素が欠けている）なので where（＝ in which）。2問目は先行詞がなく bought の目的語が欠けているので what。",
            },
            "tips": "「場所の先行詞＝無条件で where」は最大の落とし穴！ `This is the city (which) I visited.` のように後ろで visited の目的語が欠けていれば関係代名詞 which/that を選ぶ。",
            "keywords": ["関係代名詞", "関係副詞", "what", "which", "where", "whose", "非制限用法", "複合関係詞"],
            "match": {
                "subjectIds": {"ronri_e1"},
                "unitIds": {"ronri_e1-u4"},
                "include": r"関係代名詞|関係副詞|複合関係詞|\b(?:who|whose|whom|which|where|what|whatever|however)\b",
            },
        },
        {
            "id": "eng-subjunctive",
            "category": "english",
            "subjectName": "論理表現Ⅱ",
            "unitName": "仮定法",
            "title": "仮定法（過去・過去完了・混合・If省略の倒置）",
            "subtitle": "現実との時制のズレと慣用表現の整理",
            "summary": "仮定法は「現在の事実に反する仮定」を1つ過去へずらして過去形（be動詞は were）で、「過去の事実に反する仮定」を大過去 had p.p. で表す。If の省略による倒置や without / wish / as if も定番。",
            "formulas": [
                {"label": "仮定法過去（現在の反事実）", "expr": "If S + 過去形 (were), S + would/could/might + 動詞の原形"},
                {"label": "仮定法過去完了（過去の反事実）", "expr": "If S + had p.p., S + would/could/might + have p.p."},
                {"label": "混合仮定法", "expr": "If S + had p.p. (過去), S + would + 原形 + now (現在)"},
                {"label": "If 省略と慣用", "expr": "Were I 〜 / Had S p.p. 〜、Without A = But for A = If it were not for A / had not been for A"},
            ],
            "steps": [
                "文脈から「今の話（now / today）」か「昔の話（yesterday / back then）」かを見抜く。",
                "主節が `would + 原形` なら仮定法過去、`would + have p.p.` なら仮定法過去完了を選ぶ（混合時は now 等の副詞に注意）。",
                "If が無いのに文頭が空所なら、`Were / Had / Should` による倒置構文を当てはめる。",
            ],
            "example": {
                "problem": "If I (   ) a bird, I could fly to you. / (   ) he known the danger, he would not have gone.",
                "solution": "1問目は現在の反事実（could fly）なので仮定法過去の were。2問目は主節が would not have gone（仮定法過去完了）で If が省略された倒置なので Had。",
            },
            "tips": "「It is high time S + 過去形（もう〜する時間だ）」「I wish S + 過去形 / had p.p.」では、時制が直説法の現在形にならない点に注意。",
            "keywords": ["仮定法", "仮定法過去", "仮定法過去完了", "I wish", "as if", "without", "but for", "倒置"],
            "match": {
                "subjectIds": {"ronri_e2"},
                "unitIds": {"ronri_e2-u1"},
                "include": r"仮定|If |were|had |wish|as if|without|but for|high time|Would",
            },
        },
        {
            "id": "eng-participle",
            "category": "english",
            "subjectName": "論理表現Ⅱ",
            "unitName": "分詞構文",
            "title": "分詞構文（能動・受動・完了・独立分詞構文）",
            "subtitle": "意味上の主語との関係から V-ing と p.p. を決める手順",
            "summary": "分詞構文は副詞節（時・理由・条件・譲歩・付帯状況）を簡潔にした表現。分詞の意味上の主語（通常は主節の主語）が「する」なら現在分詞 V-ing、「される」なら過去分詞 p.p. を用いる。",
            "formulas": [
                {"label": "基本形（能動 / 受動）", "expr": "V-ing 〜, S + V ... ／ (Being) p.p. 〜, S + V ..."},
                {"label": "完了分詞構文（時制のズレ）", "expr": "Having p.p. 〜, S + V ...（受動: Having been p.p.）"},
                {"label": "否定・独立分詞構文", "expr": "Not V-ing 〜 ／ 名詞(主語) + V-ing / p.p. 〜（主語が異なる場合）"},
                {"label": "慣用表現", "expr": "Generally speaking（一般的に言うと）、Judging from 〜（〜から判断すると）"},
            ],
            "steps": [
                "空所の分詞と「主節の主語 S」を並べて、「S が〜する（能動）」なら V-ing、「S が〜される（受動）」なら p.p. を選ぶ。",
                "分詞の出来事が主節の動詞より前の時制なら、Having p.p.（受動は Having been p.p.）にする。",
                "with + O + C（付帯状況の with）では O と C の関係が能動なら V-ing、受動なら p.p. を入れる。",
            ],
            "example": {
                "problem": "(   ) from the mountain top, the town looks very small.",
                "solution": "主節の主語 the town は「見られる」側（受動）なので、Seen（＝ When it is seen）を選ぶ。",
            },
            "tips": "文頭に `Seeing` を置くと「見る」の主語が後続の主節主語と一致しなければならない（懸垂分詞の禁止）。`with his arms folded（腕を組んで）` のような O と C の受動関係も定番。",
            "keywords": ["分詞構文", "現在分詞", "過去分詞", "完了分詞構文", "独立分詞構文", "付帯状況"],
            "match": {
                "subjectIds": {"ronri_e2"},
                "unitIds": {"ronri_e2-u2"},
                "include": r"分詞|Having|Being|Judging|Speaking|Seen|Written|Walking|with",
            },
        },
        {
            "id": "eng-inversion",
            "category": "english",
            "subjectName": "論理表現Ⅱ",
            "unitName": "倒置と強調",
            "title": "倒置・強調構文・否定語の前置",
            "subtitle": "疑問文の語順になるトリガーと It is 〜 that の見分け方",
            "summary": "否定の意味を含む副詞句（Never, Seldom, Little, Not only, Only 〜 等）が文頭に出ると、主語と動詞が「助動詞 / be動詞 + S + V」の疑問文語順に倒置される。強調構文は It is A that B で A を際立たせる。",
            "formulas": [
                {"label": "否定語の前置による倒置", "expr": "Never / Seldom / Little / Not only + 助動詞(do/did/have/can等) / be + S + V"},
                {"label": "Only + 副詞句の前置", "expr": "Only then / Only by V-ing / Only when 〜 + 助動詞 + S + V"},
                {"label": "So / Neither の同意倒置", "expr": "So + 助動詞/be + S（Sもそうだ）／ Neither/Nor + 助動詞/be + S（Sもそうでない）"},
                {"label": "強調構文", "expr": "It is [was] 〜 that [who] ...（It is と that を消しても文が成り立つ）"},
            ],
            "steps": [
                "文頭に Never / Hardly / Not until / Only 〜 があるか確認し、あれば直後を「疑問文の語順（助動詞/be + S + V）」にする。",
                "場所を表す副詞句（On the hill など）が文頭に出た場合は、完全自動詞（stand / lie / sit / come）がそのまま `場所 + V + S` と倒置される（代名詞主語は倒置しない）。",
                "It is A that B は、It is と that を取り除いて A + B で意味の通る1文になるなら強調構文、ならなければ形式主語 it（that＝名詞節）と判別する。",
            ],
            "example": {
                "problem": "Never (   ) such a beautiful sunset. / Not only (   ) smart, but he is also kind.",
                "solution": "1問目は否定語 Never が文頭にあるため現在完了を倒置し `have I seen`。2問目は Not only が文頭にあるため `is he` と倒置する。",
            },
            "tips": "「Not until A + 助動詞 + S + V」では、until 節の中ではなく後ろの「主節」が倒置される点に要注意！",
            "keywords": ["倒置", "強調構文", "否定語", "Never", "Not only", "Only", "It is that"],
            "match": {
                "subjectIds": {"ronri_e2"},
                "unitIds": {"ronri_e2-u3"},
                "include": r"倒置|強調|Never|Seldom|Little|Not only|Only|So |Neither|Nor|It is|It was",
            },
        },
        {
            "id": "eng-tense-inf",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "時制・助動詞・不定詞・動名詞",
            "title": "時制の一致例外・不定詞と動名詞の重要区別",
            "subtitle": "副詞節の現在形と to V / V-ing の動詞グループ",
            "summary": "「時・条件を表す副詞節」では未来のことも現在形にする。また動詞の目的語に不定詞 to V をとるか動名詞 V-ing をとるか、さらに両方とって意味が変わる動詞（remember / forget / try / stop）を明確に区別する。",
            "formulas": [
                {"label": "時・条件の副詞節", "expr": "When / If / Until / As soon as + S + 現在形, S + will ..."},
                {"label": "動名詞のみ (MEGAFEPS)", "expr": "mind, enjoy, give up, avoid, finish, escape, practice, stop (+ put off, suggest, admit)"},
                {"label": "不定詞のみ (未来志向)", "expr": "want, hope, wish, decide, promise, plan, refuse, expect + to V"},
                {"label": "意味が変わる重要動詞", "expr": "remember/forget + to V（これから〜する）/ + V-ing（過去に〜した）、used to V（昔〜した）vs be used to V-ing（〜に慣れている）"},
            ],
            "steps": [
                "when / if 節の中は、それが「〜するとき／もし〜なら（副詞節）」なら未来も現在形、「いつ〜するか／〜かどうか（名詞節）」なら will を使う。",
                "空所の直前の動詞を見て、動名詞のみ（enjoy / avoid / finish 等）か不定詞のみ（decide / hope 等）かを判定する。",
                "remember / forget / regret の後ろは「未来の動作なら to V、過去の出来事なら V-ing」で切り分ける。",
            ],
            "example": {
                "problem": "The earth (   ) around the sun. / She decided (   ) abroad next year.",
                "solution": "1問目は普遍の真理なので常に現在形 `goes`（moves）。2問目は decide が不定詞のみを目的語にとるため `to study`。`Wait here until I come back.` は時の副詞節なので現在形。",
            },
            "tips": "stop + V-ing は「〜するのをやめる」、stop + to V は「〜するために立ち止まる（副詞的用法）」。同じ stop でも文法機能が異なる。",
            "keywords": ["時制", "普遍の真理", "副詞節", "不定詞", "動名詞", "MEGAFEPS", "used to"],
            "match": {
                "subjectIds": {"ronri_e1", "eigo_c1"},
                "unitIds": {"ronri_e1-u2", "ronri_e1-u3", "eigo_c1-u3"},
                "include": r"時制|助動詞|不定詞|動名詞|Wait here|earth|decided|enjoy|finish|avoid",
            },
        },
        {
            "id": "eng-idioms",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "重要熟語・構文",
            "title": "頻出重要イディオム・群動詞パターン",
            "subtitle": "前置詞 to を伴う表現と動詞・前置詞のコアイメージ",
            "summary": "入試・定期試験で頻出の群動詞（take care of, take part in, get rid of, make the most of 等）と、前置詞 to の後ろに名詞・動名詞 V-ing を置く表現（look forward to V-ing 等）を整理する。",
            "formulas": [
                {"label": "前置詞 to + V-ing", "expr": "look forward to 〜ing（楽しみに待つ）、be used to 〜ing（慣れている）、object to 〜ing（反対する）"},
                {"label": "prevent / keep / stop", "expr": "prevent [keep / stop] A from 〜ing（Aが〜するのを妨げる）"},
                {"label": "take / make / get 系", "expr": "take care of（世話をする）、take part in（参加する）、get rid of（取り除く）、make the most of（最大限に活用する）"},
                {"label": "重要慣用構文", "expr": "It goes without saying that 〜（〜は言うまでもない）、give rise to 〜（〜を引き起こす）"},
            ],
            "steps": [
                "to の後ろに動詞を置くときは「不定詞 to + 原形」か「前置詞 to + V-ing」かを必ず確認する。",
                "prevent / keep / stop の目的語 A の後ろには「分離」を表す前置詞 from + V-ing を続ける。",
                "群動詞は基本動詞（take / make / give / put / get）と前置詞（of / in / to / from）のセットで暗記する。",
            ],
            "example": {
                "problem": "I am looking (   ) to seeing you. / It goes without (   ) that health is important.",
                "solution": "1問目は `look forward to V-ing` より `forward`。2問目は `It goes without saying that 〜` より `saying`。",
            },
            "tips": "「prevent A from -ing」を「Aが〜するのを助ける」と取り違える誤答問題に注意。from は「引き離す・防ぐ」イメージ。",
            "keywords": ["イディオム", "熟語", "群動詞", "look forward to", "prevent", "take part in", "get rid of"],
            "match": {
                "subjectIds": {"eigo_c1", "eigo_c2"},
                "unitIds": None,
                "include": r"イディオム|熟語|look forward|takes? good care|took part|goes without|make the most|get \(   \) of|gave \(   \) to|prevent A from|stop A from",
            },
        },
        # ===== 現代文・古典 (japanese) =====
        {
            "id": "jp-modern-keywords",
            "category": "japanese",
            "subjectName": "現代の国語・論理国語",
            "unitName": "評論・重要語句",
            "title": "現代文（評論）頻出キーワードと対比概念",
            "subtitle": "近代・言語・認識・社会を読み解く評論文の必須語彙",
            "summary": "評論文では抽象的なカタカナ語や対比概念（二項対立）を軸に論理が展開される。キーワードの正確な定義を知ることで、筆者の主張と対立する一般的見解の境界を素早く把握できる。",
            "formulas": [
                {"label": "アイデンティティ", "expr": "自己同一性。他者や社会との関係の中で「自分が何者であるか」という一貫した意識"},
                {"label": "パラダイム", "expr": "ある時代・分野の人々の思考や認識を支配する支配的な枠組み（パラダイムシフト＝枠組みの転換）"},
                {"label": "二項対立と止揚", "expr": "「主観と客観」「自然と文化」のように2つの概念を対比させ、より高次の統合（止揚）へ導く思考法"},
                {"label": "演繹（えんえき）と帰納（きのう）", "expr": "演繹: 一般的原理 → 個別事例の結論 ／ 帰納: 複数の個別事例 → 一般的法則の導出"},
            ],
            "steps": [
                "「〜ではなく、むしろ…」「一方〜、他方…」の接続表現から、筆者が立てている二項対立の軸を抜き出す。",
                "カタカナ語・抽象語（相対主義、普遍性、メタファー、捨象など）に出会ったら、直後の「つまり」「たとえば」で具体化・言い換えを探す。",
                "論証が「一般法則からの演繹」か「具体例の積み上げによる帰納」かを意識して段落の役割を捉える。",
            ],
            "example": {
                "problem": "評論文における「パラダイム」と「二項対立」の役割を説明せよ。",
                "solution": "パラダイムは「時代や集団に共有された思考の枠組み」を指し、二項対立は「相対する2つの概念を対置して論点を鮮明にする枠組み」を指す。",
            },
            "tips": "「捨象（しゃしょう）」は本質以外の細かい要素を切り捨てて抽象化すること、「恣意（しい）的」は論理的必然性がなく気まま・勝手であることを意味する。選択肢の言い換え問題で頻出。",
            "keywords": ["アイデンティティ", "パラダイム", "二項対立", "演繹", "帰納", "メタファー", "相対", "普遍", "捨象"],
            "match": {
                "subjectIds": {"gendai", "ronri_kokugo"},
                "unitIds": {"gendai-u1", "ronri_kokugo-u1"},
                "include": r"アイデンティティ|パラダイム|二項対立|メタファー|相対|普遍|演繹|帰納|捨象|パラドックス|恣意|還元",
            },
        },
        {
            "id": "jp-modern-logic",
            "category": "japanese",
            "subjectName": "現代の国語・論理国語",
            "unitName": "論理的文章・実用文",
            "title": "論理構造の把握・トゥールミンモデル・要約手順",
            "subtitle": "接続語・指示語・議論分析と誤謬の見抜き方",
            "summary": "論理的な文章では「主張（Claim）・根拠（Data）・論拠（Warrant）」のつながり（トゥールミンモデル）と接続語の働きを押さえる。譲歩（「確かに〜。しかし…」）では逆接の後ろに筆者の本音が来る。",
            "formulas": [
                {"label": "トゥールミン・モデル", "expr": "主張（Claim）＋ 根拠・データ（Data）＋ 論拠・理由づけ（Warrant）"},
                {"label": "譲歩と逆接の型", "expr": "確かに A である（譲歩）。しかし B だ（筆者の主張）→ B が最重要"},
                {"label": "要約の基本原則", "expr": "具体例・比喩・重複表現を削ぎ落とし、「中心主張 ＋ 理由」の骨格に再構成する"},
                {"label": "論理的誤謬", "expr": "ストローマン論法（相手の主張を歪めて攻撃）、早まった一般化、循環論法"},
            ],
            "steps": [
                "「しかし・だが（逆接）」「つまり・要するに（換言）」「なぜなら（理由）」に印をつけ、段落ごとの主張を特定する。",
                "指示語（これ・それ・そうした〜）は直前の文〜段落から対象を抜き出し、空所に代入して文意が通るか検証する。",
                "記述・要約では、文中のキーワードを落とさずに因果関係（「〜なので…」「〜によって…」）が明快になるようまとめる。",
            ],
            "example": {
                "problem": "批判的読解における「ストローマン論法（藁人形論法）」とは何か。",
                "solution": "相手の実際の主張を単純化・誇張・歪曲して攻撃しやすい形（藁人形）にすり替え、それを論破したかのように見せる誤謬。",
            },
            "tips": "選択肢の正誤判定では「本文に書いてある要素の逆転（因果の入れ替え）」「言い過ぎ（すべて・常に・絶対に）」「本文の2か所の不適切なつぎはぎ」を最優先で疑う。",
            "keywords": ["トゥールミン", "ストローマン", "要約", "譲歩", "逆接", "指示語", "論理的誤謬", "論拠"],
            "match": {
                "subjectIds": {"gendai", "ronri_kokugo"},
                "unitIds": {"gendai-u3", "ronri_kokugo-u1", "ronri_kokugo-u2"},
                "include": r"トゥールミン|ストローマン|要約|誤謬|批判的読解|反論|論拠|妥当|推論",
            },
        },
        {
            "id": "jp-kobun-kana-vocab",
            "category": "japanese",
            "subjectName": "言語文化",
            "unitName": "古文入門",
            "title": "歴史的仮名遣いの規則と必須古語",
            "subtitle": "現代仮名遣いへの変換ルールと重要古語の多義性",
            "summary": "古文読解の第一歩は、歴史的仮名遣いを正確に現代仮名遣いへ直し発音できるようになること。特にハ行転呼音と拗音・長音の規則を押さえ、頻出古語（あはれ・をかし・ゆかし等）の核となる意味を掴む。",
            "formulas": [
                {"label": "ハ行転呼音", "expr": "語中・語尾の「は・ひ・ふ・へ・ほ」→「わ・い・う・え・お」（例: おもふ → おもう）"},
                {"label": "ワ行の文字", "expr": "「ゐ → い」「ゑ → え」「を → お」（助詞の「を」はそのまま）"},
                {"label": "拗音・長音の変換", "expr": "「あ段 + う/ふ → お段長音（やう → よう）」「い段 + う/ふ → ゆ段長音（いふ → ゆう）」「え段 + う/ふ → よ段長音（けふ → きょう）」"},
                {"label": "係り結びの基本", "expr": "ぞ・なむ・や・か → 連体形結び ／ こそ → 已然形結び"},
            ],
            "steps": [
                "まず語頭か語中・語尾かを確認し、語中・語尾のハ行（はひふへほ）をワ行（わいうえお）に変換する。",
                "「あう・かう・さう」などの「ア段＋う／ふ」は「おう・こう・そう」のようにオ段長音へ、「えう・けふ」は「よう・きょう」と読む。",
                "係助詞（ぞ・なむ・や・か・こそ）を見つけたら文末の結びの活用形を確認し、文末が切れているか（結びの省略・流れ）を見極める。",
            ],
            "example": {
                "problem": "歴史的仮名遣い「おもふ」「けふ」「をかし」を現代仮名遣いに直せ。",
                "solution": "「おもふ」→「おもう」（語尾のふ→う）、「けふ」→「きょう」（え段＋ふ→拗長音）、「をかし」→「おかし」（を→お）。",
            },
            "tips": "「あはれ」は「悲哀」だけでなく「しみじみとした趣・感動・かわいそうだ」など文脈でプラスにもマイナスにもなる点に注意。",
            "keywords": ["歴史的仮名遣い", "ハ行転呼", "現代仮名遣い", "係り結び", "古語", "あはれ", "をかし"],
            "match": {
                "subjectIds": {"gengo"},
                "unitIds": {"gengo-u1"},
                "include": r"歴史的仮名遣い|仮名遣い|係り結び|あはれ|をかし|いと|ゆかし|おぼゆ",
            },
        },
        {
            "id": "jp-kobun-keigo",
            "category": "japanese",
            "subjectName": "古典探求",
            "unitName": "古典文法・敬語",
            "title": "古典敬語（尊敬・謙譲・丁寧）と敬意の方向",
            "subtitle": "主語・目的語を補うための敬語3分類と「給ふ」の識別",
            "summary": "主語が省略されやすい古文では、敬語が「誰が誰に」を特定する最大のヒントになる。尊敬語は動作主（主語）を、謙譲語は動作の受け手（目的語）を、丁寧語は話し手から聞き手への敬意を表す。",
            "formulas": [
                {"label": "尊敬語（〜なさる）", "expr": "給ふ(四段)・おはす・のたまふ・ご覧ず・聞こし召す（主語を高める）"},
                {"label": "謙譲語（〜申し上げる）", "expr": "奉る・申す・参る・聞こゆ・給ふ(下二段：〜させていただく)（受け手を高める）"},
                {"label": "丁寧語（〜ます・ございます）", "expr": "侍り・候ふ（会話文・手紙で話し手→聞き手への敬意）"},
                {"label": "二方面敬語・最高敬語", "expr": "二方面: 奉る・参る等、最高敬語: せ給ふ・させ給ふ（帝・皇族が主語）"},
            ],
            "steps": [
                "敬語の種類（尊敬・謙譲・丁寧）と、本動詞か補助動詞かを見分ける。",
                "「給ふ」は直前の活用と後ろの活用形で判別する：四段（〜たまは・ひ・ふ・へ）は尊敬、下二段（〜たまへ・ふ・ふる・ふれ）は「見る・聞く・思ふ」などに付く謙譲（＝わたくしは〜いたします）。",
                "敬意の矢印（誰→誰）を描き、省略された主語や目的語を人物関係図から確定する。",
            ],
            "example": {
                "problem": "本動詞・補助動詞「たまふ」について、四段活用と下二段活用の違いを説明せよ。",
                "solution": "四段活用の「たまふ」は尊敬語（「お〜になる・くださる」）、下二段活用の「たまふ」は謙譲語（「〜させていただく」、常に「見る・聞く・思ふ」等の下に付き話し手の自卑）。",
            },
            "tips": "「せ給ふ・させ給ふ」は、直後に別の人物への動作や使役の対象（「〜をして…させなさる」）が無ければ二重尊敬（最高敬語）と読むのが基本。",
            "keywords": ["敬語", "尊敬語", "謙譲語", "丁寧語", "給ふ", "たまふ", "侍り", "候ふ", "奉る", "最高敬語"],
            "match": {
                "subjectIds": {"koten"},
                "unitIds": {"koten-u3"},
                "include": r"敬語|尊敬語|謙譲語|丁寧語|たまふ|給ふ|侍り|はべり|候ふ|さぶらふ|聞こし召す|ご覧ず|奏す|啓す",
                "exclude": r"助動詞「る・らる|助動詞「す・さす|ラ行変格活用",
            },
        },
        {
            "id": "jp-kobun-jodoshi",
            "category": "japanese",
            "subjectName": "古典探求",
            "unitName": "古典文法・助動詞",
            "title": "古典助動詞の接続・意味・識別",
            "subtitle": "接続（未然・連用・終止・体言）を軸とした意味と識別法",
            "summary": "古典助動詞は「何形に接続するか」「どう活用するか」「どんな意味をもつか」の3点セットで覚える。特に『る・らる』『む』『き・けり』『つ・ぬ』『なり』は識別問題として最頻出。",
            "formulas": [
                {"label": "未然形接続", "expr": "る・らる（受身・尊敬・自発・可能）、す・さす・しむ（使役・尊敬）、ず（打消）、む（推量・意志・勧誘・仮定・婉曲）"},
                {"label": "連用形接続", "expr": "き・けり（過去・詠嘆）、つ・ぬ・たり（完了・強意）、けむ（過去推量）"},
                {"label": "終止形接続", "expr": "らむ（現在推量）、らし（推定）、めり（推定・婉曲）、べし（推量・意志・可能・当然・命令・適当）、なり（伝聞・推定）"},
                {"label": "体言・連体形接続", "expr": "なり（断定・所在）、たり（断定）／ 比況「ごとし」"},
            ],
            "steps": [
                "助動詞の直前の語が「何形」になっているかを見極める（例：「なり」の前が体言・連体形なら断定、終止形・ラ変連体形なら伝聞・推定）。",
                "「む」は文中の位置（文中＋体言＝婉曲・仮定、文末＝主語が一人称なら意志・三人称なら推量・二人称なら適当/勧誘）で意味を選ぶ。",
                "紛らわしい「なむ」（係助詞／願望の終助詞「ばや・なむ」／完了「ぬ」未然＋推量「む」／ナ変語尾）は直前の活用形と文末の結びで識別する。",
            ],
            "example": {
                "problem": "助動詞「なり」の2種類の接続と意味の識別方法を述べよ。",
                "solution": "体言・連体形に接続すれば断定・存在の「なり」（ナリ活用、「〜である」）。終止形（ラ変は連体形）に接続すれば伝聞・推定の「なり」（ラ変型、「〜そうだ・〜という音/声がする」）。",
            },
            "tips": "「る・らる」の識別は「直後に『給ふ』がなければ文脈で受身/自発/尊敬/可能を見分ける（心情語＋る・らる＝自発、打消を伴う＝可能が有力）」。",
            "keywords": ["助動詞", "未然形接続", "連用形接続", "終止形接続", "る・らる", "む", "べし", "なり", "識別"],
            "match": {
                "subjectIds": {"koten"},
                "unitIds": {"koten-u3"},
                "include": r"助動詞|る・らる|す・さす|まじ|まし|けむ|らむ|めり|まほし|べし|なり|たり",
                "exclude": r"敬語の本動詞",
            },
        },
        {
            "id": "jp-kanbun-kukei",
            "category": "japanese",
            "subjectName": "言語文化・古典探求",
            "unitName": "漢文・故事成語",
            "title": "漢文基本句形（返り点・再読文字・否定・反語）",
            "subtitle": "訓読の規則と入試頻出の句法・故事成語",
            "summary": "漢文は日本語の語順（SOV）と中国語の語順（SVO）の違いを返り点（レ点・一二点・上下点）で補って読む。再読文字、部分否定と全部否定、疑問・反語の区別が読解の鍵となる。",
            "formulas": [
                {"label": "再読文字", "expr": "未（いまダ〜ず）、将・且（まさニ〜んとす）、当・宜（まさニ〜べし）、須（すべからク〜べし）、猶（なホ〜ごとし）"},
                {"label": "部分否定 vs 全部否定", "expr": "不常・不必・不皆（常ニハ〜ず＝部分否定） vs 常不・必不・皆不（常ニ〜ず＝全部否定）"},
                {"label": "反語の定番", "expr": "豈〜乎 / 敢〜乎（あに〜んや＝どうして〜か、いや〜ない）、何〜為（なんぞ〜をなさん）"},
                {"label": "使役・受身", "expr": "使 A V（AをしてVしむ＝AにVさせる）／ 為 A 所 V（AのVする所となる＝AにVされる）"},
            ],
            "steps": [
                "返り点（レ点は直後の1字から返る、一二点は「一」を読んでから「二」へ返る）に従い、訓読の語順を正確にたどる。",
                "否定語「不・非・無・莫」を見たら、副詞との前後関係（不＋副詞＝部分否定、副詞＋不＝全部否定）を確認する。",
                "文頭に疑問詞（豈・何・誰・安）があり、文末が「〜んや（乎・哉）」で結ばれていれば「反語（〜ない）」を第一候補とする。",
            ],
            "example": {
                "problem": "「五十歩百歩」「矛盾」の出典と意味、および「豈〜乎」の読み方を答えよ。",
                "solution": "「五十歩百歩」は『孟子』（程度に差はあるが本質は同じ）、「矛盾」は『韓非子』（前後で言行が食い違うこと）。「豈〜乎」は「あに〜んや（どうして〜か、いや〜ない）」と反語で読む。",
            },
            "tips": "二重否定「無不〜（〜せざるはなし＝すべて〜する）」「非不〜（〜にあらざるはなし）」は強い肯定を表す重要句形。",
            "keywords": ["漢文", "返り点", "再読文字", "反語", "部分否定", "使役", "受身", "故事成語", "論語"],
            "match": {
                "subjectIds": {"gengo", "koten"},
                "unitIds": {"gengo-u2", "koten-u2"},
                "include": r"漢文|故事成語|再読|反語|返り点|孔子|孟子|老子|韓非子|論語|使役|受身|否定",
            },
        },
        # ===== 化学 (chemistry) =====
        {
            "id": "chem-mol",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の変化・物質量",
            "title": "物質量（mol）と質量・粒子数・気体体積の換算",
            "subtitle": "すべての化学計算の出発点「まず mol を求める」",
            "summary": "化学計算では、質量 [g]・粒子の数 [個]・気体の体積 [L] を直接変換しようとせず、必ず一度「物質量 n [mol]」を経由して計算するのが鉄則である。",
            "formulas": [
                {"label": "質量との換算", "expr": "n [mol] = 質量 m [g] ÷ モル質量 M [g/mol]"},
                {"label": "粒子数との換算", "expr": "n [mol] = 粒子数 N [個] ÷ アボガドロ定数 N_A (6.0×10²³ /mol)"},
                {"label": "気体体積（標準状態）", "expr": "n [mol] = 気体の体積 V [L] ÷ 22.4 [L/mol]（0℃, 1.013×10⁵ Pa）"},
                {"label": "分子量の求め方", "expr": "各構成原子の原子量 × 個数の総和（例: CO₂ = 12 + 16×2 = 44）"},
            ],
            "steps": [
                "問題文で与えられた量（g・個・L）を確認し、対応する換算値（M・N_A・22.4）で割って物質量 n [mol] を求める。",
                "求める物理量（g・個・L）の単位に合わせて、得られた n [mol] に M・N_A・22.4 を掛ける。",
                "「原子の物質量」や「原子の数」が問われた場合は、1分子中の原子数を最後に掛ける（例: H₂O 1 mol 中の原子総数は 3 mol）。",
            ],
            "example": {
                "problem": "水 H₂O 36 g は何 mol か。また標準状態でメタン CH₄ 0.50 mol の体積は何 L か（H=1, O=16）。",
                "solution": "H₂O の分子量 = 1×2 + 16 = 18 より、36 g ÷ 18 g/mol = 2.0 mol。メタン CH₄ 0.50 mol の標準状態での体積 = 0.50 × 22.4 = 11.2 L。",
            },
            "tips": "22.4 L/mol が使えるのは「標準状態の気体」のみ！水 (H₂O) や固体・液体に 22.4 L/mol を使ってしまうのが典型ミス。",
            "keywords": ["物質量", "mol", "モル", "モル質量", "アボガドロ定数", "22.4", "標準状態", "分子量"],
            "match": {
                "subjectIds": {"kagaku"},
                "unitIds": {"kagaku-u2"},
                "include": r"物質量|分子量|式量|アボガドロ|22\.4|標準状態|モル質量|何 mol か",
                "exclude": r"モル濃度|滴定|中和|pH",
            },
        },
        {
            "id": "chem-concentration",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の変化・濃度計算",
            "title": "モル濃度・質量パーセント濃度と希釈・換算",
            "subtitle": "c = n/V、希釈保存 c₁V₁ = c₂V₂、密度 d を含む変換式",
            "summary": "モル濃度 c [mol/L] は「溶液 1 L あたりの溶質の物質量」、質量パーセント濃度 w [%] は「溶液 100 g あたりの溶質の質量」を表す。希釈や混合でも「溶質の物質量 n = cV の和」が保存される。",
            "formulas": [
                {"label": "モル濃度", "expr": "c [mol/L] = 溶質の物質量 n [mol] ÷ 溶液の体積 V [L]"},
                {"label": "質量パーセント濃度", "expr": "w [%] = {溶質 [g] ÷ (溶質 [g] + 溶媒 [g])} × 100"},
                {"label": "希釈・混合の保存式", "expr": "希釈: c₁V₁ = c₂V₂ ／ 混合: c₁V₁ + c₂V₂ = c(V₁ + V₂)"},
                {"label": "% と mol/L の変換", "expr": "c = (1000 × d × w/100) / M = 10dw / M（d: 密度 [g/cm³], M: モル質量）"},
            ],
            "steps": [
                "体積が mL で与えられていたら、1000 で割って L に直す（例: 250 mL = 0.25 L）。",
                "溶質質量 g が与えられたらモル質量 M で割って n [mol] を出し、V [L] で割ってモル濃度 c を求める。",
                "密度 d と質量パーセント濃度 w% からモル濃度を求めるときは、「溶液 1 L (= 1000 cm³) の質量が 1000d [g]」と考えて段階的に溶質の mol を計算する。",
            ],
            "example": {
                "problem": "水酸化ナトリウム NaOH (式量 40) 8.0 g を水に溶かして全体を 500 mL にした水溶液のモル濃度は何 mol/L か。",
                "solution": "NaOH の物質量 n = 8.0 / 40 = 0.20 mol。体積 V = 500 mL = 0.50 L。よって c = 0.20 / 0.50 = 0.40 mol/L。",
            },
            "tips": "モル濃度の分母は「溶媒（水）の体積」ではなく「溶液全体の体積」。希釈計算では両辺の体積単位が同じ（mL と mL）なら L に直さなくても c₁V₁ = c₂V₂ が成立する。",
            "keywords": ["モル濃度", "質量パーセント濃度", "希釈", "密度", "mol/L", "c₁V₁"],
            "match": {
                "subjectIds": {"kagaku"},
                "unitIds": {"kagaku-u2"},
                "include": r"モル濃度|質量パーセント|mol/L|希釈|密度.*濃度|溶液.*濃度",
                "exclude": r"過マンガン酸|中和|滴定|pH",
            },
        },
        {
            "id": "chem-stoichiometry",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の変化・化学反応式",
            "title": "化学反応式と量的関係（過不足計算・3段表）",
            "subtitle": "係数比＝物質量(mol)比・気体体積比と限界反応物の見抜き方",
            "summary": "化学反応式の係数比は、反応に関与する物質の「物質量 (mol) の比」および同温・同圧での「気体の体積比」に等しい（質量 g の比ではない！）。2種類の反応物が与えられたら過不足を必ず確認する。",
            "formulas": [
                {"label": "係数比と物質量比", "expr": "aA + bB → cC + dD のとき Δn(A) : Δn(B) : Δn(C) : Δn(D) = a : b : c : d"},
                {"label": "燃焼反応の代表例", "expr": "C₃H₈ + 5O₂ → 3CO₂ + 4H₂O、CH₄ + 2O₂ → CO₂ + 2H₂O"},
                {"label": "気体の体積比", "expr": "同温・同圧下では ΔV(A) : ΔV(B) : ΔV(C) = a : b : c（液体・固体は除く）"},
            ],
            "steps": [
                "化学反応式の左右で原子の数が一致するよう係数を合わせる（複雑な式は文字を置く未定係数法を使う）。",
                "与えられた質量や体積をすべて mol に直し、「反応前 / 変化量 / 反応後」の3段表を作る。",
                "反応物が2つとも量が決まっている場合は「mol ÷ 係数」が小さい方が完全に使い切られる（限界反応物）。それを基準に変化量を埋める。",
            ],
            "example": {
                "problem": "窒素 N₂ 0.50 mol と水素 H₂ 1.2 mol を反応させてアンモニア NH₃ を合成するとき、最大何 mol の NH₃ が生成するか。",
                "solution": "反応式 N₂ + 3H₂ → 2NH₃。N₂ がすべて反応すると H₂ が 1.5 mol 必要で不足するため、H₂ 1.2 mol がすべて反応する。よって生成する NH₃ = 1.2 × (2/3) = 0.80 mol。",
            },
            "tips": "「係数の比 ＝ 質量の比」と勘違いさせる正誤問題が定番のひっかけ。反応式の係数比は必ず mol 比（と気体の体積比）で使う。",
            "keywords": ["化学反応式", "量的関係", "係数比", "過不足", "完全燃焼", "未定係数法"],
            "match": {
                "subjectIds": {"kagaku"},
                "unitIds": {"kagaku-u2"},
                "include": r"化学反応式|係数|完全燃焼|アンモニア.*生成|反応させて|過不足",
                "exclude": r"過マンガン酸|酸化剤|還元剤|半反応式|中和|滴定",
            },
        },
        {
            "id": "chem-ph-ionization",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸と塩基・電離とpH",
            "title": "電離度・水素イオン濃度と pH 計算",
            "subtitle": "強酸・弱酸・塩基の [H⁺] と水のイオン積 K_w の使い方",
            "summary": "酸の水素イオン濃度 [H⁺] は「モル濃度 c × 価数 × 電離度 α」で求まる。塩基の場合はまず [OH⁻] を求め、25℃の水のイオン積 K_w = [H⁺][OH⁻] = 1.0×10⁻¹⁴ から [H⁺] へ変換して pH = −log₁₀[H⁺] を計算する。",
            "formulas": [
                {"label": "酸の [H⁺]", "expr": "[H⁺] = c × a × α（c: モル濃度, a: 価数, α: 電離度、強酸は α ≒ 1）"},
                {"label": "塩基の [OH⁻]", "expr": "[OH⁻] = c × b × α（b: 価数、強塩基は α ≒ 1）"},
                {"label": "水のイオン積 (25℃)", "expr": "K_w = [H⁺][OH⁻] = 1.0 × 10⁻¹⁴ (mol/L)²"},
                {"label": "pH の定義", "expr": "pH = −log₁₀[H⁺]（[H⁺] = 1.0 × 10⁻ⁿ mol/L なら pH = n）"},
            ],
            "steps": [
                "酸か塩基か、そして価数（HCl・CH₃COOH・NaOH は1価、H₂SO₄・Ca(OH)₂ は2価）と強弱（電離度 α）を確認する。",
                "酸なら [H⁺] = caα、塩基ならまず [OH⁻] = cbα を求めてから [H⁺] = 1.0×10⁻¹⁴ ÷ [OH⁻] を計算する。",
                "[H⁺] を 10⁻ⁿ の形（または a × 10⁻ⁿ）に整理して pH = n − log₁₀ a を求める（10倍希釈すると強酸の pH は 1 増える）。",
            ],
            "example": {
                "problem": "0.050 mol/L の硫酸 H₂SO₄（完全電離）の pH と、0.010 mol/L の NaOH 水溶液の pH を求めよ。",
                "solution": "硫酸は2価の強酸なので [H⁺] = 0.050 × 2 × 1 = 0.10 = 1.0×10⁻¹ mol/L ⇒ pH = 1。NaOH は1価の強塩基なので [OH⁻] = 1.0×10⁻² mol/L ⇒ [H⁺] = 10⁻¹⁴ / 10⁻² = 10⁻¹² mol/L ⇒ pH = 12。",
            },
            "tips": "「強酸を水で 100万倍に薄めたら pH = 8 になる」は誤り！水自身の電離 ([H⁺] = 10⁻⁷) があるため、酸を薄めても pH 7 を超えて塩基性になることはない。",
            "keywords": ["pH", "電離度", "水素イオン濃度", "水のイオン積", "強酸", "弱酸", "強塩基"],
            "match": {
                "subjectIds": {"kagaku"},
                "unitIds": {"kagaku-u2"},
                "include": r"\bpH\b|電離度|水素イオン|水のイオン積|強酸|弱酸",
                "exclude": r"滴定|指示薬|共洗い",
            },
        },
        {
            "id": "chem-neutralization",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸と塩基・中和滴定",
            "title": "中和反応の量的関係・滴定曲線・実験器具",
            "subtitle": "ac_aV_a = bc_bV_b と指示薬・共洗いの完全整理",
            "summary": "中和反応の本質は H⁺ + OH⁻ → H₂O であり、「酸が出す H⁺ の mol ＝ 塩基が出す OH⁻ の mol」が成り立つ。実験操作（共洗いする器具・しない器具）と指示薬の選び方も入試必出。",
            "formulas": [
                {"label": "中和の公式", "expr": "a × c_a × V_a = b × c_b × V_b（a, b: 価数、c: モル濃度、V: 体積）"},
                {"label": "強酸 × 弱塩基（塩は酸性）", "expr": "中和点は pH < 7 → 指示薬はメチルオレンジ（変色域 pH 3.1〜4.4）"},
                {"label": "弱酸 × 強塩基（塩は塩基性）", "expr": "中和点は pH > 7 → 指示薬はフェノールフタレイン（変色域 pH 8.0〜9.8）"},
                {"label": "共洗いする器具", "expr": "ホールピペット・ビュレット（濃度が変わると困る器具）／ 純水OK: メスフラスコ・コニカルビーカー"},
            ],
            "steps": [
                "酸と塩基の価数 a, b を確認し、弱酸・弱塩基であっても電離度 α は関係なく ac_aV_a = bc_bV_b を立てる。",
                "体積 V_a, V_b は両辺とも mL 同士（または L 同士）に揃え、未知の濃度または体積を解く。",
                "指示薬は「強者の方へ中和点の液性が傾く（強塩基相手なら塩基性→フェノールフタレイン、強酸相手なら酸性→メチルオレンジ）」で選ぶ。",
            ],
            "example": {
                "problem": "0.10 mol/L のシュウ酸 (COOH)₂ 水溶液 10 mL を中和するのに、0.20 mol/L の NaOH 水溶液は何 mL 必要か。",
                "solution": "シュウ酸は2価の酸、NaOH は1価の塩基。公式より 2 × 0.10 × 10 = 1 × 0.20 × V_b ⇒ V_b = 10 mL。",
            },
            "tips": "コニカルビーカーを共洗いしてしまうと中の溶液の溶質が増えるため大厳禁！ビーカーは純水で濡れていても中の溶質 mol が変わらないので問題ない。",
            "keywords": ["中和", "中和滴定", "フェノールフタレイン", "メチルオレンジ", "共洗い", "ビュレット", "ホールピペット"],
            "match": {
                "subjectIds": {"kagaku"},
                "unitIds": {"kagaku-u2"},
                "include": r"中和|滴定|フェノールフタレイン|メチルオレンジ|共洗い|ビュレット|ホールピペット|指示薬",
                "exclude": r"過マンガン酸|酸化還元",
            },
        },
        {
            "id": "chem-redox",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸化還元反応",
            "title": "酸化数・半反応式と酸化還元滴定の計算",
            "subtitle": "酸化剤・還元剤の判定と e⁻ の物質量保存",
            "summary": "酸化還元反応は電子 e⁻ のやりとりで理解する。酸化数の増加＝酸化（相手を還元する還元剤）、酸化数の減少＝還元（相手を酸化する酸化剤）。量的計算は「受け取る e⁻ の mol ＝ 放出する e⁻ の mol」で一発で解ける。",
            "formulas": [
                {"label": "酸化数の原則", "expr": "単体は 0、化合物中の H は +1、O は −2、全体の和はイオン価数に等しい"},
                {"label": "代表的な半反応式", "expr": "MnO₄⁻ + 8H⁺ + 5e⁻ → Mn²⁺ + 4H₂O ／ H₂O₂ → O₂ + 2H⁺ + 2e⁻（還元剤時）"},
                {"label": "酸化還元滴定の保存式", "expr": "(酸化剤 1 mol あたりの e⁻ 数) × n_ox = (還元剤 1 mol あたりの e⁻ 数) × n_red"},
                {"label": "シュウ酸の半反応式", "expr": "(COOH)₂ → 2CO₂ + 2H⁺ + 2e⁻（1 mol あたり 2e⁻ 放出）"},
            ],
            "steps": [
                "反応前後の原子の酸化数を求め、酸化数が増えた物質を「酸化された（還元剤）」、減った物質を「還元された（酸化剤）」と判定する。",
                "半反応式の作り方：① O を H₂O で合わせる → ② H を H⁺ で合わせる → ③ 電荷を e⁻ で合わせる。",
                "滴定計算では「MnO₄⁻ は 5e⁻、H₂O₂ や (COOH)₂ は 2e⁻」を使い、5 × c_oxV_ox = 2 × c_redV_red のように e⁻ の物質量イコールで立式する。",
            ],
            "example": {
                "problem": "0.10 mol/L の過マンガン酸カリウム水溶液 10 mL が、酸性条件下で 0.50 mol/L の過酸化水素水何 mL と過不足なく反応するか。",
                "solution": "MnO₄⁻ は 1 mol あたり 5e⁻ を受け取り、H₂O₂ は還元剤として 1 mol あたり 2e⁻ を放出する。よって 5 × 0.10 × 10 = 2 × 0.50 × V ⇒ V = 5.0 mL。",
            },
            "tips": "過酸化水素 H₂O₂ や二酸化硫黄 SO₂ は相手によって酸化剤にも還元剤にもなる両性物質。また濃硝酸に鉄 Fe を浸すと不動態になる知識も合わせて確認。",
            "keywords": ["酸化数", "酸化剤", "還元剤", "半反応式", "過マンガン酸カリウム", "酸化還元滴定", "不動態"],
            "match": {
                "subjectIds": {"kagaku"},
                "unitIds": {"kagaku-u2"},
                "include": r"酸化数|酸化剤|還元剤|半反応式|過マンガン酸|MnO|不動態|イオン化傾向|酸化還元",
            },
        },
    ]


def build_references() -> dict[str, Any]:
    """data/references.json の完全なデータ構造を生成する。"""
    from generators.ref_math_ext import get_math_extension_specs
    from generators.ref_math_expand import get_math_expansion_specs, get_math_proof_enrichments
    from generators.ref_english_ext import get_english_extension_specs
    from generators.ref_japanese_ext import get_japanese_extension_specs
    from generators.ref_chemistry_ext import get_chemistry_extension_specs
    from generators.ref_existing_expand import get_existing_expansion_specs
    from generators.ref_bio_info import get_bio_info_reference_specs
    from generators.ref_social import get_social_reference_specs
    from generators.ref_history_expand import get_history_expansion_specs
    from generators.ref_cbi_expand import get_cbi_expansion_specs
    from generators.ref_math_complete import get_math_complete_specs, get_math_complete_enrichments

    all_questions, _ = load_all_questions()
    enrichments = get_math_proof_enrichments()
    math_comp_enrichments = get_math_complete_enrichments()
    specs = (
        build_reference_specs()
        + get_math_extension_specs()
        + get_math_expansion_specs()
        + get_english_extension_specs()
        + get_japanese_extension_specs()
        + get_chemistry_extension_specs()
        + get_existing_expansion_specs()
        + get_bio_info_reference_specs()
        + get_social_reference_specs()
        + get_history_expansion_specs()
        + get_cbi_expansion_specs()
        + get_math_complete_specs()
    )
    items: list[dict[str, Any]] = []

    for spec in specs:
        item = {k: v for k, v in spec.items() if k not in ("match", "query", "question_ids", "diagramId", "proofs")}
        if spec.get("diagramId"):
            item["diagramId"] = spec["diagramId"]

        # 既存数学項目への追加公式・証明統合および新規数学項目の証明データ引き継ぎ
        base_formulas = [dict(f) for f in (spec.get("formulas") or [])]
        merged_proofs = [dict(p) for p in (spec.get("proofs") or [])]
        for enr in (enrichments.get(spec.get("id", "")), math_comp_enrichments.get(spec.get("id", ""))):
            if isinstance(enr, dict):
                if not item.get("diagramId") and enr.get("diagramId"):
                    item["diagramId"] = enr["diagramId"]
                seen_labels = {f.get("label") for f in base_formulas if isinstance(f, dict)}
                seen_exprs = {f.get("expr") for f in base_formulas if isinstance(f, dict)}
                for ef in enr.get("extraFormulas") or []:
                    if isinstance(ef, dict) and ef.get("label") not in seen_labels and ef.get("expr") not in seen_exprs:
                        base_formulas.append(dict(ef))
                        seen_labels.add(ef.get("label"))
                        seen_exprs.add(ef.get("expr"))
                if enr.get("proofs"):
                    seen_proof_titles = {p.get("title") for p in merged_proofs if isinstance(p, dict)}
                    for pr in enr["proofs"]:
                        if isinstance(pr, dict) and pr.get("title") not in seen_proof_titles:
                            merged_proofs.append(dict(pr))
                            seen_proof_titles.add(pr.get("title"))
        item["formulas"] = base_formulas
        if merged_proofs:
            item["proofs"] = merged_proofs

        if "question_ids" in spec and spec["question_ids"] is not None:
            qids = list(spec["question_ids"])
        else:
            m = spec.get("match") or spec.get("query") or {}
            subject_ids = set(m.get("subjectIds") or m.get("subject_ids") or ())
            raw_units = m.get("unitIds") or m.get("unit_ids")
            unit_ids = set(raw_units) if raw_units else None
            qids = select_matching_question_ids(
                all_questions,
                subject_ids=subject_ids,
                unit_ids=unit_ids,
                include_regex=m.get("include") or m.get("include_regex") or "",
                exclude_regex=m.get("exclude") or m.get("exclude_regex"),
                limit=int(m.get("limit", 12)),
            )
        item["questionIds"] = qids
        items.append(item)

    return {
        "version": 1,
        "categories": CATEGORIES,
        "items": items,
    }


def _iter_text_fields(item: dict[str, Any]) -> list[tuple[str, str]]:
    """表記チェック対象のテキストフィールドを (フィールド名, 文字列) で列挙する。"""
    fields: list[tuple[str, str]] = []
    for key in ("subjectName", "unitName", "title", "subtitle", "summary", "tips"):
        if isinstance(item.get(key), str):
            fields.append((key, item[key]))
    for idx, f in enumerate(item.get("formulas") or []):
        if isinstance(f, dict):
            if isinstance(f.get("label"), str):
                fields.append((f"formulas[{idx}].label", f["label"]))
            if isinstance(f.get("expr"), str):
                fields.append((f"formulas[{idx}].expr", f["expr"]))
    for idx, s in enumerate(item.get("steps") or []):
        if isinstance(s, str):
            fields.append((f"steps[{idx}]", s))
    ex = item.get("example")
    if isinstance(ex, dict):
        for key in ("problem", "solution"):
            if isinstance(ex.get(key), str):
                fields.append((f"example.{key}", ex[key]))
    for idx, kw in enumerate(item.get("keywords") or []):
        if isinstance(kw, str):
            fields.append((f"keywords[{idx}]", kw))
    for idx, pr in enumerate(item.get("proofs") or []):
        if isinstance(pr, dict):
            if isinstance(pr.get("title"), str):
                fields.append((f"proofs[{idx}].title", pr["title"]))
            if isinstance(pr.get("body"), str):
                fields.append((f"proofs[{idx}].body", pr["body"]))
    return fields


def validate_references(
    data: dict[str, Any],
    required_categories: tuple[str, ...] | None = None,
) -> list[str]:
    """生成済みまたは既存の references.json を厳格に検証し、エラー一覧を返す。"""
    errors: list[str] = []
    _, valid_ids = load_all_questions()

    cats = data.get("categories")
    req_cats = REQUIRED_CATEGORIES if required_categories is None else required_categories
    if not isinstance(cats, list) or not cats:
        errors.append("categories must be a non-empty list")
        cat_ids: set[str] = set()
    else:
        cat_ids = {c.get("id") for c in cats if isinstance(c, dict)}
        for req in req_cats:
            if req not in cat_ids:
                errors.append(f"missing required category: {req}")

    items = data.get("items")
    if not isinstance(items, list) or not items:
        errors.append("items must be a non-empty list")
        return errors

    seen_item_ids: set[str] = set()
    category_counts: dict[str, int] = {c: 0 for c in req_cats}

    for idx, item in enumerate(items):
        iid = item.get("id")
        if not isinstance(iid, str) or not iid:
            errors.append(f"item[{idx}] missing id")
            continue
        if iid in seen_item_ids:
            errors.append(f"duplicate item id: {iid}")
        seen_item_ids.add(iid)

        cat = item.get("category")
        if cat not in cat_ids:
            errors.append(f"{iid}: unknown category {cat!r}")
        if cat in category_counts:
            category_counts[cat] += 1

        for req_str in ("subjectName", "unitName", "title", "summary"):
            if not isinstance(item.get(req_str), str) or not item[req_str].strip():
                errors.append(f"{iid}: missing required field {req_str}")

        if not isinstance(item.get("formulas"), list) or not item["formulas"]:
            errors.append(f"{iid}: formulas must be non-empty")
        if not isinstance(item.get("steps"), list) or len(item["steps"]) < 2:
            errors.append(f"{iid}: steps must have at least 2 entries")
        ex = item.get("example")
        if not isinstance(ex, dict) or not ex.get("problem") or not ex.get("solution"):
            errors.append(f"{iid}: example must have problem and solution")

        # 図解 diagramId チェック（任意フィールド）
        diagram_id = item.get("diagramId")
        if diagram_id is not None:
            if not isinstance(diagram_id, str) or not diagram_id:
                errors.append(f"{iid}: diagramId must be a non-empty string")
            elif diagram_id not in ALLOWED_DIAGRAM_IDS:
                errors.append(f"{iid}: unknown diagramId {diagram_id!r}")

        # 表記チェック
        for field_name, text in _iter_text_fields(item):
            # [[vec:...]] トークンが不正な形式でないか検査し、検査時は安全なプレースホルダへ置換する
            if "[[vec:" in text:
                stripped_vec = VEC_TOKEN_RE.sub("V", text)
                if "[[vec:" in stripped_vec or "[[" in stripped_vec:
                    errors.append(f"{iid}.{field_name}: malformed [[vec:...]] token in {text!r}")
            for label, pat in RAW_NOTATION_PATTERNS:
                m = pat.search(text)
                if m:
                    errors.append(f"{iid}.{field_name}: forbidden {label} matched {m.group(0)!r} in {text!r}")

        # questionIds チェック
        qids = item.get("questionIds")
        if not isinstance(qids, list):
            errors.append(f"{iid}: questionIds must be a list")
            continue
        if len(qids) < MIN_QUESTION_IDS_PER_ITEM:
            errors.append(f"{iid}: questionIds has {len(qids)} (< {MIN_QUESTION_IDS_PER_ITEM})")
        if len(qids) != len(set(qids)):
            errors.append(f"{iid}: duplicate entries in questionIds")
        dead = [qid for qid in qids if qid not in valid_ids]
        if dead:
            errors.append(f"{iid}: dead questionIds {dead}")

    for req, count in category_counts.items():
        if count == 0:
            errors.append(f"category {req} has 0 items")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and validate data/references.json")
    parser.add_argument("--check", action="store_true", help="Validate existing data/references.json without overwriting")
    args = parser.parse_args(argv)

    if args.check:
        if not OUTPUT_PATH.exists():
            print(f"[FAIL] {OUTPUT_PATH} does not exist", file=sys.stderr)
            return 1
        data = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        errors = validate_references(data)
    else:
        data = build_references()
        errors = validate_references(data)
        if not errors:
            OUTPUT_PATH.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    if errors:
        print(f"[FAIL] references validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    items = data.get("items", [])
    total_qlinks = sum(len(it.get("questionIds", [])) for it in items)
    by_cat: dict[str, int] = {}
    for it in items:
        c = it.get("category", "?")
        by_cat[c] = by_cat.get(c, 0) + 1
    mode = "CHECK" if args.check else "BUILD"
    print(f"[PASS] [{mode}] data/references.json valid: {len(items)} items, {total_qlinks} verified question links ({by_cat})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
