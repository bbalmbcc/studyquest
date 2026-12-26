#!/usr/bin/env python3
"""
Manabits Reference Tab Existing 4-Subject Expansion (`generators/ref_existing_expand.py`)

既存4教科（数学ⅠAⅡBC・英語・現代文/古典・化学）の既存85項目とID・タイトル・内容が
一切重複しない12件（各分野3件）の拡充データと、5件の高コントラストSVG図解紐づけを定義し、
表記安全性・非重複・数Ⅲ除外・実在問題リンク整合性を `--check` で検証する。

Usage:
    python generators/ref_existing_expand.py --check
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

from generators import build_references as br  # noqa: E402

DATA_DIR = REPO_ROOT / "data"
REFERENCES_PATH = DATA_DIR / "references.json"
EXTRA_DIAGRAMS_JS_PATH = REPO_ROOT / "modules" / "ref_diagrams_extra.js"

EXISTING_EXTRA_DIAGRAM_IDS: tuple[str, ...] = (
    "exp2-diag-math-linear-prog",
    "exp2-diag-eng-tense-timeline",
    "exp2-diag-jp-keigo-map",
    "exp2-diag-chem-electrolysis",
    "exp2-diag-chem-equilibrium",
)

EXPECTED_CATEGORY_PREFIXES: dict[str, str] = {
    "math": "exp2-math-",
    "english": "exp2-eng-",
    "japanese": "exp2-jp-",
    "chemistry": "exp2-chem-",
}

FORBIDDEN_UNICODE_CHARS: tuple[tuple[str, str], ...] = (
    ("U+20D7 (COMBINING RIGHT ARROW ABOVE)", "\u20d7"),
    ("U+22C5 (DOT OPERATOR)", "\u22c5"),
    ("UTF-8 BOM (U+FEFF)", "\ufeff"),
    ("check/cross/star symbol", "✓"),
    ("cross symbol", "✕"),
    ("star symbol", "★"),
    ("hollow star symbol", "☆"),
)

FORBIDDEN_EMOJI_RE = re.compile(
    r"[\u2600-\u27BF\uFE00-\uFE0F\U0001F300-\U0001FAFF]"
)
FORBIDDEN_MATH3_RE = re.compile(r"数学\s*Ⅲ|数\s*Ⅲ|math-exp-iii-")


def get_existing_expansion_specs() -> list[dict[str, Any]]:
    """既存85項目と重複しない4教科×3件（計12件）の拡充まとめ仕様リストを返す。"""
    return [
        # =====================================================================
        # 数学ⅠAⅡBC (3件: exp2-math-*) ※ 数学Ⅲは絶対に含めない
        # =====================================================================
        {
            "id": "exp2-math-locus-linear-prog",
            "category": "math",
            "diagramId": "exp2-diag-math-linear-prog",
            "subjectName": "数学Ⅱ",
            "unitName": "図形と方程式",
            "title": "軌跡・不等式の領域と線形計画法",
            "subtitle": "逆の確認・アポロニウスの円と目的関数 k の最大最小",
            "summary": "軌跡では動点 P(x, y) の座標で条件式を立てて整理し、最後に「逆に図形上のすべての点が条件を満たすか（除外点の有無）」を必ず確認する。線形計画法は連立不等式の実行可能領域を図示し、目的関数 x + ay = k を y = (−1/a)x + k/a と見て傾き比較から切片の最大・最小を決める。",
            "formulas": [
                {
                    "label": "軌跡の基本手順",
                    "expr": "求める動点を P(x, y) とおき、条件から x, y の関係式 f(x, y) = 0 を導く（媒介変数 t があるときは t を消去し、t の変域から x, y の範囲を限定）",
                },
                {
                    "label": "アポロニウスの円",
                    "expr": "2定点 A, B からの距離の比が AP : BP = m : n (m ≠ n) の軌跡は、線分 AB を m : n に内分する点と外分する点を直径の両端とする円",
                },
                {
                    "label": "不等式の表す領域",
                    "expr": "y > f(x) は境界線より上側、y < f(x) は下側 ／ (x − a)² + (y − b)² < r² は円の内部、積 A·B > 0 は「A > 0 かつ B > 0」または「A < 0 かつ B < 0」の市松領域",
                },
                {
                    "label": "線形計画法の定型",
                    "expr": "領域内の点 (x, y) で ax + by = k (b > 0) を最大・最小にするとき、直線 y = −(a/b)x + k/b の y切片 k/b が最大・最小となる頂点（または接点）を傾き比較で特定する",
                },
            ],
            "steps": [
                "軌跡問題で別の点 Q(X, Y) が動くときは、条件式から X, Y を x, y で表し、Q が満たす方程式へ代入して x, y の関係式を得る（分母=0 や実数解条件による除外点に注意）。",
                "線形計画法では境界線同士の交点座標を連立方程式で先に求め、領域の頂点リストを作る。",
                "目的直線と領域の境界直線の傾きを比較し、直線が最も上・下（または接する位置）を通る頂点を代入して最大値・最小値を確定する。",
            ],
            "example": {
                "problem": "x ≧ 0, y ≧ 0, x + y ≦ 4, 2x + y ≦ 6 を満たすとき、x + 2y の最大値を求めよ。",
                "solution": "領域の頂点は (0, 0), (3, 0), (2, 2), (0, 4)。x + 2y = k とおくと y = −½x + k/2（傾き −½）。境界直線 y = −x + 4（傾き −1）および y = −2x + 6（傾き −2）より傾きが緩やかなため、切片 k/2 が最大になるのは頂点 (0, 4) を通るとき。よって最大値 k = 0 + 2×4 = 8。",
            },
            "tips": "線形計画法で領域が円 x² + y² ≦ r² を含む場合は、頂点だけでなく「円の接線になる点（点と直線の距離 d = r）」で最大・最小をとるパターンに注意する。",
            "keywords": ["軌跡", "アポロニウスの円", "不等式の領域", "線形計画法", "逆の確認", "最大値", "最小値"],
            "match": {
                "subjectIds": ["math2"],
                "unitIds": ["math2-u3"],
                "include": r"軌跡|領域|連立不等式|線形計画|アポロニウス|最大値|最小値",
                "limit": 12,
            },
        },
        {
            "id": "exp2-math-group-seq-induction",
            "category": "math",
            "subjectName": "数学B",
            "unitName": "数列",
            "title": "群数列・数学的帰納法と和の工夫",
            "subtitle": "第 k 群の境界公式と等式・不等式・整数の帰納法テンプレート",
            "summary": "群数列は「第 n 群の最初の項が全体の何番目か」を、第 1 群から第 (n − 1) 群までの項数の和 + 1 で求めるのが鉄則。数学的帰納法は n = 1 の確認と n = k → k + 1 の仮定の使い方を、等式・不等式・倍数証明の3型で定型化する。",
            "formulas": [
                {
                    "label": "群数列の境界番号",
                    "expr": "第 m 群の項数を Lₘ とすると、第 n 群の末項は全体の Σ(m=1→n) Lₘ 番目、第 n 群の先頭は全体の {Σ(m=1→n−1) Lₘ} + 1 番目（n ≧ 2）",
                },
                {
                    "label": "等差×等比の和（S − rS 法）",
                    "expr": "S = Σ(k=1→n) k·rᵏ⁻¹ の両辺に公比 r を掛けた rS を縦にずらして引くと、(1 − r)S = 1 + r + r² + ⋯ + rⁿ⁻¹ − n·rⁿ となり等比数列の和へ帰着",
                },
                {
                    "label": "数学的帰納法の基本型",
                    "expr": "[I] n = 1 で成立を示す → [II] n = k で成立を仮定し、その式を代入して n = k + 1 でも成立することを示す",
                },
                {
                    "label": "2段階仮定（隣接3項間など）",
                    "expr": "[I] n = 1, 2 の両方で成立を示す → [II] n = k, k + 1 で成立を仮定し、n = k + 2 の成立を示す",
                },
            ],
            "steps": [
                "群数列で「第 N 項が第何群の何番目か」を求めるには、累積項数 S(n − 1) < N ≦ S(n) を満たす整数 n を特定し、群内位置は N − S(n − 1) で計算する。",
                "数学的帰納法で不等式 A(k + 1) > B(k + 1) を示すときは、仮定を用いて A(k + 1) を下から評価し、中間式 C > B(k + 1)（差 C − B(k + 1) > 0）へつなぐ。",
                "倍数証明（例: f(n) が 3 の倍数）では、f(k + 1) − f(k) または f(k + 1) − m·f(k) を作り、仮定 f(k) = 3M を代入して 3×(整数) に括る。",
            ],
            "example": {
                "problem": "自然数の列を {1}, {2, 3}, {4, 5, 6}, {7, 8, 9, 10}, ... と第 n 群に n 個ずつ分けるとき、第 10 群の最初の数を求めよ。",
                "solution": "第 1 群から第 9 群までの総項数は Σ(k=1→9) k = 9×10/2 = 45 個。よって第 10 群の最初の数は全体の 45 + 1 = 46 番目の項であり、もとの数列は aₙ = n なので 46。",
            },
            "tips": "群数列で第 1 群から第 (n − 1) 群までの和を使う公式は n ≧ 2 が前提だが、求まった式に n = 1 を代入して一致するか確認すると記述減点を防げる。",
            "keywords": ["群数列", "数学的帰納法", "S-rS法", "等差×等比", "階差数列", "漸化式"],
            "match": {
                "subjectIds": ["mathB"],
                "unitIds": ["mathB-u1"],
                "include": r"群数列|数学的帰納法|帰納法|階差数列|漸化式|等比数列の和|和 S",
                "limit": 12,
            },
        },
        {
            "id": "exp2-math-polyhedron-space",
            "category": "math",
            "subjectName": "数学A",
            "unitName": "図形の性質",
            "title": "オイラーの多面体定理・正多面体と空間図形",
            "subtitle": "5種類の正多面体・三垂線の定理と四面体の体積・内接球",
            "summary": "空間図形では、正多面体が正四・正六・正八・正十二・正二十面体の5種類に限られる理由と、オイラーの多面体定理 V − E + F = 2 を押さえる。また、三垂線の定理で垂線の足を下ろし、四面体の体積 V = ⅓rS（S は表面積の和）で内接球の半径 r を求めるのが頻出解法。",
            "formulas": [
                {
                    "label": "オイラーの多面体定理",
                    "expr": "任意の凸多面体で 頂点の数 V − 辺の数 E + 面の数 F = 2 が常に成り立つ",
                },
                {
                    "label": "正多面体の辺・頂点数カウント",
                    "expr": "1つの面が正 p 角形で1頂点に q 面が集まるとき、pF = 2E、qV = 2E（正5種類: 正四・正六・正八・正十二・正二十面体）",
                },
                {
                    "label": "三垂線の定理",
                    "expr": "平面 α 上にない点 P と α 上の直線 l について、PO ⊥ α のとき「OH ⊥ l ⇔ PH ⊥ l」（ただし H は l 上の点）",
                },
                {
                    "label": "四面体の内接球・体積",
                    "expr": "1辺 a の正四面体の高さ h = (√6/3)a、体積 V = (√2/12)a³ ／ 一般の四面体の内接球半径 r は 3V = r(S₁ + S₂ + S₃ + S₄)",
                },
            ],
            "steps": [
                "多面体の頂点 V や辺 E を問われたら、1面あたりの辺数 p と共有回数 2 から E = pF/2、1頂点あたりの面数 q から V = 2E/q を立て、V − E + F = 2 で検算する。",
                "空間の垂線・二面角の問題では、頂点から底面へ下ろした垂線の足 O と辺の中点・垂線の足 H を結び、平面上の直角三角形（三垂線の定理）を切り出す。",
                "内接球の半径 r は球の中心から4つの面へ下ろした垂線の長さがすべて r であることを使い、4つの三角錐の体積和＝全体の体積で立式する。",
            ],
            "example": {
                "problem": "正二十面体（各面が正三角形、F = 20）の辺の数 E と頂点の数 V を求めよ。",
                "solution": "1つの正三角形は3辺をもち、1辺は2つの面で共有されるため E = (3×20)/2 = 30。オイラーの多面体定理 V − E + F = 2 より V = 2 + 30 − 20 = 12。",
            },
            "tips": "正八面体（V=6, E=12, F=8）と正六面体（V=8, E=12, F=6）、正二十面体（V=12, E=30, F=20）と正十二面体（V=20, E=30, F=12）は V と F が入れ替わる双対の関係にあると覚えると忘れにくい。",
            "keywords": ["オイラーの多面体定理", "正多面体", "三垂線の定理", "正四面体", "内接球", "空間図形"],
            "match": {
                "subjectIds": ["mathA"],
                "unitIds": ["mathA-u2"],
                "include": r"多面体|オイラー|正四面体|正八面体|正十二面体|正二十面体|空間|内接球|外接球|三垂線|円錐|角錐",
                "limit": 12,
            },
        },
        # =====================================================================
        # 英語 (3件: exp2-eng-*) ※ `／` のベタ打ち禁止・ref_english_ui.js 構造化設計
        # =====================================================================
        {
            "id": "exp2-eng-essay-template",
            "category": "english",
            "subjectName": "論理表現Ⅱ",
            "unitName": "自由英作文・論理構成",
            "title": "自由英作文・意見論述の論理構成テンプレート",
            "subtitle": "OREO 4段落構成・理由展開フレーズと減点回避チェック",
            "summary": "大学入試の自由英作文は「独創的な意見」より「論理の一貫性・明快な構成・文法ミスゼロ」で決まる。立場を明確にする Opinion、理由を2つ並べる Reason、具体例で支える Example、まとめ直す Conclusion の4部構成（OREO）に定型つなぎ語を組み合わせて書く。",
            "formulas": [
                {
                    "label": "① 立場提示（Opinion）",
                    "expr": "I strongly believe that 〜（私は〜と強く考える）",
                },
                {
                    "label": "② 理由の並列（Reason）",
                    "expr": "First, 〜（第1に〜） vs Second, 〜（第2に〜）",
                },
                {
                    "label": "③ 譲歩と反論（Concession）",
                    "expr": "It is true that A, but B（確かにAだが、Bである）",
                },
                {
                    "label": "④ 具体例と結論（Example & Conclusion）",
                    "expr": "For example, 〜（例えば〜） → Therefore, 〜（したがって〜）",
                },
                {
                    "label": "和文英訳の言い換え鉄則",
                    "expr": "難しい日本語は中学生でも書ける英語へ分解する（例：少子高齢化 → fewer children and more elderly people）",
                },
            ],
            "steps": [
                "設問の賛否・選択肢に対し、書きやすい立場（例や理由が2つ浮かぶ側）を10秒で決める。",
                "主張 → 理由1＋具体例 → 理由2（または譲歩＋反論）→ 結論の4ブロックの骨子を日本語で短くメモする。",
                "書き終えたら「主語と動詞の単複一致」「時制」「可算名詞の冠詞・複数形」「スペル」の4点を見直して減点を防ぐ。",
            ],
            "example": {
                "problem": "「高校生が放課後にスマートフォンを学校で使うことに賛成か反対か」を40〜60語程度で書く構成を作れ。",
                "solution": "I agree that high school students should be allowed to use smartphones after school. First, they are useful for studying, such as looking up words quickly. Second, students can contact their parents in an emergency. Therefore, permitting smartphone use after school is beneficial.",
            },
            "tips": "文頭で「In my opinion, 〜」と「I think that 〜」を同じ文に重ねる二重表現や、理由の並列で First と Secondly を混在させるミス（First, Second か Firstly, Secondly で統一）に注意しよう。",
            "keywords": ["自由英作文", "OREO", "意見論述", "譲歩", "パラグラフ構成", "言い換え", "論理表現"],
            "match": {
                "subjectIds": ["eigo_c1", "eigo_c2", "ronri_e1", "ronri_e2"],
                "unitIds": None,
                "include": r"opinion|reason|therefore|however|moreover|conclude|in addition|for example|賛成|反対|主張|理由|結論",
                "limit": 12,
            },
        },
        {
            "id": "exp2-eng-dialogue-listening",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "会話表現・リスニング攻略",
            "title": "会話表現・リスニング言い換え＆応答パターン",
            "subtitle": "依頼・提案・同意/反論の定型応答と音声言い換えトラップ",
            "summary": "共通テストや私大の会話・リスニング問題では、同じ単語をそのまま繰り返す選択肢ほど誤答の罠になりやすく、品詞変換や同義表現への言い換えが正解になる。また Do you mind 〜? の Yes/No の向きなど、定番の応答ペアを正確に押さえることが得点に直結する。",
            "formulas": [
                {
                    "label": "許可・依頼の応答ペア",
                    "expr": "Do you mind if I 〜?（〜しても嫌ではありませんか） → Not at all.（どうぞ＝Noが許可）",
                },
                {
                    "label": "依頼 vs 提案の切り分け",
                    "expr": "Could you 〜?（〜していただけますか） vs Why don't we 〜?（〜しませんか）",
                },
                {
                    "label": "部分的同意・やわらかい反論",
                    "expr": "I see your point, but 〜（言いたいことは分かりますが、〜）",
                },
                {
                    "label": "リスニング頻出の言い換え（Paraphrase）",
                    "expr": "① cancel ＝ call off（中止する） ② free ＝ no charge（無料） ③ postpone ＝ put off（延期する） ④ run out of ＝ have no 〜 left（〜を切らす）",
                },
                {
                    "label": "店・電話・案内の定番定型句",
                    "expr": "May I help you?（いらっしゃいませ） vs I'm just looking.（見ているだけです）",
                },
            ],
            "steps": [
                "設問を先読みし、誰の立場・どの条件（日時・価格・変更点）を聞き取るべきか焦点を絞る。",
                "会話では「最初に提案したこと」が直後の but / actually / instead で覆ることが多いため、逆接の後の最終決定に印をつける。",
                "Do you mind 〜? は「気にする（嫌がる）か」を尋ねるため、許可するときは No / Not at all / Go ahead を選ぶ。",
            ],
            "example": {
                "problem": "A: Do you mind if I open the window? / B: (   ) It's a bit stuffy in here.",
                "solution": "「少し蒸し暑いですね」と開けることに賛成しているため、許可を表す Not at all.（もちろん構いません）が正解。Yes だと「開けないでほしい」の意味になってしまう。",
            },
            "tips": "リスニングで \"I'll take a rain check.\"（また今度にします＝断り）や \"You can say that again.\"（まったくその通り＝強い同意）など直訳すると逆になる慣用句も最頻出。",
            "keywords": ["会話表現", "リスニング", "言い換え", "Do you mind", "応答", "call off", "put off"],
            "match": {
                "subjectIds": ["eigo_c1", "eigo_c2"],
                "unitIds": None,
                "include": r"A:\s|B:\s|会話|応答|Could you|Would you|How about|Shall we|Why don't|Thank you|Sorry",
                "limit": 12,
            },
        },
        {
            "id": "exp2-eng-tense-voice-compare",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "時制12形と受動態",
            "title": "時制12形と受動態・態の入試頻出比較",
            "subtitle": "完了形・未来を表す現在形・第4/5文型受動態と by 以外の前置詞",
            "summary": "時制は「過去・現在・未来」の基準点と「単純・進行・完了・完了進行」の視点の組み合わせで整理すると全体像が一気に明確になる。受動態では第4文型（SVOO）・第5文型（SVOC）の書き換え、群動詞のまとまり、by 以外の前置詞をとる受動表現を正確に識別する。",
            "diagramId": "exp2-diag-eng-tense-timeline",
            "formulas": [
                {
                    "label": "現在完了 vs 過去形",
                    "expr": "have + p.p.（現在とのつながり） vs V-ed（yesterday・ago など過去の1点）",
                },
                {
                    "label": "未来完了 vs 未来形",
                    "expr": "will have p.p.（未来の時点までに完了・継続） vs will V（単純な未来）",
                },
                {
                    "label": "時・条件の副詞節の制約",
                    "expr": "when / if / until の副詞節では未来も現在形・現在完了（名詞節「〜かどうか」は will 可）",
                },
                {
                    "label": "第4文型・第5文型の受動態",
                    "expr": "① make O C → be made to V（知覚・使役は to が復活） ② 群動詞 laugh at → be laughed at（前置詞を落とさない）",
                },
                {
                    "label": "by 以外の前置詞をとる受動態",
                    "expr": "be known to（〜に知られている） vs be known for（〜で有名だ） vs be known as（〜として知られている）",
                },
            ],
            "steps": [
                "時間の目印（yesterday / ago なら過去形、since / for / by the time なら完了形）を先に探す。",
                "when / if 節の中が空所なら、節全体が「副詞節（〜するとき/もし〜なら）」か「名詞節（いつ〜するか/〜かどうか）」かを文構造で判定する。",
                "受動態では元の能動文 SVO / SVOO / SVOC に戻し、前置詞や不定詞の to の抜け漏れがないか確認する。",
            ],
            "example": {
                "problem": "I will call you as soon as I (   ) at the station. / He was seen (   ) the building.",
                "solution": "1文目は時を表す副詞節（as soon as）の中なので未来のことでも現在形 arrive。2文目は知覚動詞 see O V の受動態なので原形不定詞に to が復活して to enter（または分詞 entering）。",
            },
            "tips": "進行形の受動態「be being p.p.（〜されている最中だ）」と完了形の受動態「have been p.p.（ずっと〜されている）」は語順を混同しやすいため、be動詞の位置で切り分ける。また be surprised at / be covered with / be interested in / be filled with など by 以外の前置詞も定番。",
            "keywords": ["時制", "完了形", "未来完了", "受動態", "時・条件の副詞節", "by以外の前置詞", "群動詞"],
            "match": {
                "subjectIds": ["ronri_e1", "eigo_c1", "eigo_c2"],
                "unitIds": None,
                "include": r"受動態|受身|過去完了|現在完了|未来完了|by the time|have been|was made|be known|is known",
                "limit": 12,
            },
        },
        # =====================================================================
        # 現代文・古典 (3件: exp2-jp-*)
        # =====================================================================
        {
            "id": "exp2-jp-choice-elimination",
            "category": "japanese",
            "subjectName": "現代の国語・文学国語",
            "unitName": "設問解法・選択肢精査",
            "title": "評論・小説の選択肢消去法チェック手順",
            "subtitle": "傍線部要素分解と設問型別・パーツ照合の機械的プロトコル",
            "summary": "現代文のマーク試験で2択から外す原因は「全体の雰囲気で読む」ことにある。傍線部を「主語・動作・理由・限定」のパーツに分解し、選択肢を前半・中盤・後半の節ごとに区切って、評論（理由・比喩・内容合致）と小説（心情語・行動根拠）それぞれの誤答ポイントを機械的に消去する。",
            "formulas": [
                {
                    "label": "手順① 傍線部4パーツ分解",
                    "expr": "傍線部内の「①主語（誰が）②指示語（何を）③述語・比喩（どうした）④モダリティ（否定・推量・強調）」を先に補う",
                },
                {
                    "label": "手順② 評論の3大照合軸",
                    "expr": "理由説明＝「だから（因果）」の向き一致 ／ 言い換え＝「AではなくB」の対比維持 ／ 内容合致＝極端語（すべて・唯一・常に）の排除",
                },
                {
                    "label": "手順③ 小説の心情2段チェック",
                    "expr": "心情説明の選択肢は「きっかけの出来事（前段）」と「感情ラベル（後段）」の両方が本文の描写・比喩・会話と整合しているか検証する",
                },
                {
                    "label": "手順④ 2択最終決着ルール",
                    "expr": "残った2択は「共通部分」を消し、異なる1語・1フレーズだけを取り出して本文の根拠文と直接対決させる",
                },
            ],
            "steps": [
                "選択肢を読む前に、傍線部の直前・直後から「必須要素（キーワード2〜3個）」をメモしてから選択肢に当たる。",
                "各選択肢をスラッシュ感覚で「状況／理由／結論」のブロックに区切り、1ブロックでも本文と逆・無根拠・言い過ぎがあれば即バツを付ける。",
                "「本文に書いてある事実を並べているが、問い（なぜ〜か／どういうことか）の答えになっていない選択肢（ピント外れ）」を最後に必ず落とす。",
            ],
            "example": {
                "problem": "小説で「彼は黙って窓の外に目をそらした」の心情説明として、「怒りを抑えきれず相手を軽蔑している」「後ろめたさから視線を合わせられずにいる」の2択が残った場合どう絞るか。",
                "solution": "直前の会話やト書き・身体描写（例：声が震える、弁解を避ける、視線が泳ぐ等）に戻り、「軽蔑」か「後ろめたさ」かを裏付ける具体的記述がある方だけを残す。",
            },
            "tips": "「本文の重要語句がそのまま多く入っている選択肢」ほど部分的なすり替え（主語や因果の逆転）を仕込みやすい。単語の見た目の一致ではなく「係り受けと論理関係の一致」で判定すること。",
            "keywords": ["選択肢消去法", "傍線部", "現代文", "評論", "小説", "二項対立", "比喩", "心情"],
            "match": {
                "subjectIds": ["gendai", "ronri_kokugo", "bungaku"],
                "unitIds": None,
                "include": r"二項対立|比喩|暗喩|直喩|逆説|対比|主張|根拠|心情|表現|象徴|推論",
                "limit": 12,
            },
        },
        {
            "id": "exp2-jp-particles-literary-history",
            "category": "japanese",
            "subjectName": "言語文化・古典探求",
            "unitName": "古文助詞・敬意方向・古典文学史",
            "title": "古文重要助詞の識別・敬意方向と古典文学史",
            "subtitle": "「に・を・ば・ど・なむ・こそ」判別と上代〜近世の代表作整理",
            "summary": "古文読解では助動詞だけでなく「助詞（特に格・接続の『に・を・が』、未然＋ば vs 已然＋ば、強意の係助詞と願望の終助詞『なむ』）」が文脈の接続と主語転換を決める。加えて敬意の方向マップと上代〜近世の文学史を一括整理し、知識問題の取りこぼしをゼロにする。",
            "diagramId": "exp2-diag-jp-keigo-map",
            "formulas": [
                {
                    "label": "「ば」「ど・ども」の接続識別",
                    "expr": "未然形＋ば＝仮定条件（もし〜ならば） ／ 已然形＋ば＝確定条件（〜ので・〜ところ・〜といつも） ／ 已然形＋ど・ども＝逆接確定（〜けれども）",
                },
                {
                    "label": "「に・を・が」主語転換のサイン",
                    "expr": "体言＋「を」「に」＋文節（逆接・添加・原因・単純接続）は主語が変わることが多い ／ 連体形＋「に」「を」も前後の主語交替を疑う",
                },
                {
                    "label": "「なむ」4種の識別",
                    "expr": "①係助詞（強意：文中にあり結びが連体形） ②終助詞（他への願望：未然形＋なむ「〜てほしい」） ③完了「ぬ」未然形＋推量「む」 ④ナ変動詞語尾＋推量「む」",
                },
                {
                    "label": "古典文学史 時代別代表作",
                    "expr": "上代（古事記・日本書紀・万葉集）／ 中古（竹取物語・伊勢物語・土佐日記・古今和歌集・枕草子・源氏物語・更級日記）／ 中世（新古今和歌集・方丈記・平家物語・徒然草）／ 近世（奥の細道・雨月物語・好色五代男）",
                },
            ],
            "steps": [
                "「ば」を見たら直前の活用形を判定し、未然形（ア段音・〜せば・〜ましかば等）なら「もし〜なら」、已然形（エ段音・〜れば・〜ぬれば等）なら「〜ので／〜すると」と訳し分ける。",
                "「に」「を」が体言の後か連体形の後かを確認し、前後の述語に付いた敬語の有無（敬意方向マップ）と合わせて主語が誰から誰へ移ったか確定する。",
                "文学史では「時代・ジャンル・作者・特徴（歌集は勅撰か私撰か、軍記物語か説話集か）」の4点セットで混同しやすい組（古今 vs 新古今、枕草子 vs 徒然草）を対比する。",
            ],
            "example": {
                "problem": "「雨降らば行かじ」と「雨降れば行かず」、および「花咲かなむ」の文法・訳を区別せよ。",
                "solution": "「降らば」は未然形＋ば（仮定）で「雨が降るなら行くまい」。「降れば」は已然形＋ば（確定）で「雨が降るので行かない」。「咲かなむ」は未然形＋なむ（他への願望）で「花が咲いてほしい」。",
            },
            "tips": "係助詞「ぞ・なむ・や・か（連体形結び）」「こそ（已然形結び）」が文末の省略や接続助詞の直前で「結びの流れ（消滅）」を起こす点、および「こそ〜已然形、…」が「〜けれど（逆接）」を作る「こそ已然形逆接」も入試頻出。",
            "keywords": ["古文助詞", "未然形＋ば", "已然形＋ば", "なむの識別", "敬意の方向", "古典文学史", "係り結び"],
            "match": {
                "subjectIds": ["gengo", "koten"],
                "unitIds": None,
                "include": r"物語|日記|随筆|和歌|万葉|古今|新古今|枕草子|源氏|徒然|平家|助詞|係り結び|敬語|尊敬|謙譲",
                "limit": 12,
            },
        },
        {
            "id": "exp2-jp-kanbun-kanji-compare",
            "category": "japanese",
            "subjectName": "言語文化・古典探求",
            "unitName": "漢文重要漢字・句法比較",
            "title": "漢文の一字多義・同訓異字と疑問/反語比較",
            "subtitle": "「為・以・於・使・見・所・安・悪・豈」の文脈判別と返り点確認",
            "summary": "漢文の読解・白文訓読で差がつくのは、助動詞や前置詞の働きをする「一字多義の重要漢字（為・以・於・与・使・見・所）」と、形が似た「疑問と反語」の判別である。文字直後の語順（目的語か主語か、受身・使役の目印があるか）で読みと意味を一意に決定する。",
            "formulas": [
                {
                    "label": "為・以・於 の主要用法",
                    "expr": "為（なす・たり・ために・〜る＝受身「為 A 所 V」） ／ 以（もちゐる・もって＝手段/理由・おもへらく） ／ 於（おいて・より＝比較・に＝受身）",
                },
                {
                    "label": "使・令・見・被・所 の構文比較",
                    "expr": "使役「使 A V（AヲシテVセシム）」 vs 受身「見 V（Vラル）・為 A 所 V（AノVスルトコロトナル）」 ／ 「所 V（Vスルトコロ＝〜するもの/こと）」",
                },
                {
                    "label": "疑問 vs 反語・詠嘆の判別",
                    "expr": "疑問（文末「乎・哉・歟」で「〜カ」） vs 反語（豈・何・安・悪 ＋ 文末「乎・哉」で「〜ンヤ＝いや〜ない」） ／ 詠嘆（何〜也＝なんと〜なことよ）",
                },
                {
                    "label": "最重要比較句法",
                    "expr": "「A 不如 B（AハBニシカズ＝AはBに及ばない）」 ／ 「与 A 寧 B（AヨリハムシロB＝AするよりはむしろB）」 ／ 「況 A 乎（イワンヤAヲヤ＝ましてAはなおさらだ）」",
                },
            ],
            "steps": [
                "「為」を見たら後ろに「所＋動詞」が続いていないか先に見る（あれば受身「AにVられる」、名詞なら「ために」または「Aとなる」）。",
                "疑問・反語の文では「誰・何・安・悪（いづくんぞ）・豈（あに）」の読みを確認し、肯定文に直して文脈が通るなら反語、相手への質問なら疑問と判定する。",
                "返り点は「レ点（1字下から上）」「一二点（2字以上隔てる）」「上下点（一二点をまたぐ）」の原則に照らし、動詞→目的語/補語の語順から構造を逆算する。",
            ],
            "example": {
                "problem": "「豈可不学乎」と「何以知之」の訓読（書き下し）と意味の違いを示せ。",
                "solution": "前者は「豈（あに）学ばざるべけんや」で反語（どうして学ばずにいられようか＝必ず学ぶべきだ）。後者は「何を以（もっ）てか之を知らん」で疑問・手段（何によってこれを知るのだろうか）。",
            },
            "tips": "「安（いづくんぞ＝どこに/どうして）」「悪（いづくんぞ＝どうして）」「孰（いづれ＝どちら/だれ）」「蓋（けだし＝おそらく）」など訓読み自体が問われる重要漢字は、句法だけでなく送り仮名込みで音読して定着させる。",
            "keywords": ["漢文", "一字多義", "為", "以", "於", "反語", "疑問", "受身", "使役", "返り点"],
            "match": {
                "subjectIds": ["gengo", "koten"],
                "unitIds": ["gengo-u2", "koten-u2"],
                "include": r"漢文|返り点|レ点|一二点|再読|反語|疑問|詠嘆|置き字|使役|受身|故事",
                "limit": 12,
            },
        },
        # =====================================================================
        # 化学 (3件: exp2-chem-*) ※ H₂O, Cu²⁺, SO₄²⁻, →, ⇄ を徹底
        # =====================================================================
        {
            "id": "exp2-chem-crystal-lattice",
            "category": "chemistry",
            "subjectName": "化学基礎・化学",
            "unitName": "物質の構成・結晶格子",
            "title": "結晶格子・配位数と密度計算の定型手順",
            "subtitle": "体心・面心・NaCl型の原子数とアボガドロ定数 Nₐ を用いた密度立式",
            "summary": "結晶格子では単位格子（1辺の長さ a [cm]）の中に含まれる正味の粒子数 Z と、最近接粒子数（配位数）、および粒子半径 r と格子定数 a の幾何関係をセットで押さえる。密度 d [g/cm³] は「単位格子の質量 ÷ 単位格子の体積 a³」で確実に立式できる。",
            "formulas": [
                {
                    "label": "単位格子の粒子数カウント則",
                    "expr": "頂点 ＝ ⅛ 個、辺上 ＝ ¼ 個、面上 ＝ ½ 個、内部 ＝ 1 個（すべての格子に共通）",
                },
                {
                    "label": "金属結晶の3代表格子",
                    "expr": "体心立方格子（Z = 2, 配位数 8, √3 a = 4r, 充填率 68%） ／ 面心立方格子（Z = 4, 配位数 12, √2 a = 4r, 充填率 74%） ／ 六方最密構造（Z = 2 または 6, 配位数 12, 充填率 74%）",
                },
                {
                    "label": "イオン結晶と共有結合結晶",
                    "expr": "NaCl 型（Na⁺ 4個 + Cl⁻ 4個＝4組, 配位数 6, r₊ + r₋ = a/2） ／ CsCl 型（Cs⁺ 1個 + Cl⁻ 1個＝1組, 配位数 8） ／ ダイヤモンド型（C 原子 Z = 8 個, 配位数 4, √3 a = 8r）",
                },
                {
                    "label": "結晶の密度 d の公式",
                    "expr": "d = (M · Z) / (Nₐ · a³) [g/cm³]（M: モル質量 [g/mol]、Z: 単位格子中の粒子数、Nₐ: アボガドロ定数 [/mol]、a: 1辺の長さ [cm]）",
                },
            ],
            "steps": [
                "格子の種類から単位格子中の原子数 Z と配位数、そして a と r の関係式（体心＝体対角線 √3 a = 4r、面心＝面対角線 √2 a = 4r）を確定する。",
                "密度計算では1辺の長さ a の単位を必ず [cm] に換算する（1 nm = 10⁻⁷ cm、1 Å = 10⁻⁸ cm）。",
                "単位格子1個の質量 (M / Nₐ) × Z を体積 a³ で割り、d = (M · Z)/(Nₐ · a³) に数値を代入して求める。",
            ],
            "example": {
                "problem": "面心立方格子をとる金属（モル質量 M、アボガドロ定数 Nₐ、1辺の長さ a [cm]）の単位格子中の原子数・配位数・密度 d の表式を求めよ。",
                "solution": "頂点 8×(⅛) + 面心 6×(½) = 4 個（Z = 4）、配位数は 12。単位格子1個の質量は 4M / Nₐ [g]、体積は a³ [cm³] より、密度 d = 4M / (Nₐ · a³) [g/cm³]。",
            },
            "tips": "イオン結晶の限界半径比（NaCl 型では陽イオンと陰イオンが接しつつ陰イオン同士が接しない条件 r₊/r₋ ≧ √2 − 1 ≈ 0.414）や、黒鉛が層状構造で層内は共有結合・層間は分子間力である点も狙われやすい。",
            "keywords": ["結晶格子", "体心立方格子", "面心立方格子", "配位数", "充填率", "NaCl型", "密度", "単位格子"],
            "match": {
                "subjectIds": ["kagaku"],
                "unitIds": ["kagaku-u1", "kagaku-u3"],
                "include": r"結晶|共有結合|ダイヤモンド|黒鉛|同素体|金属|イオン結合|配位|格子|NaCl|密度",
                "exclude": r"蒸留|ろ過|再結晶|昇華法",
                "limit": 12,
            },
        },
        {
            "id": "exp2-chem-battery-electrolysis",
            "category": "chemistry",
            "subjectName": "化学基礎・化学",
            "unitName": "酸化還元・電池と電気分解",
            "title": "電池・電気分解の電極反応とファラデー計算",
            "subtitle": "鉛蓄電池・燃料電池・電極優先則と e⁻ の物質量換算",
            "summary": "電池では負極（イオン化傾向大）で酸化・正極で還元が起こるのに対し、電気分解では電源の (+) 極につないだ陽極で酸化（陰イオンや電極が e⁻ を放出）、(−) 極につないだ陰極で還元（陽イオンや H₂O が e⁻ を受け取る）が起こる。量的関係はすべて「流れた電子 e⁻ の物質量 n(e⁻) = I·t / F」を軸に計算する。",
            "diagramId": "exp2-diag-chem-electrolysis",
            "formulas": [
                {
                    "label": "ファラデーの法則（電気量と e⁻）",
                    "expr": "Q = I · t [C]、n(e⁻) = Q / F [mol]（F ≈ 9.65 × 10⁴ C/mol、電流 I [A]、時間 t [s]）",
                },
                {
                    "label": "電気分解の優先順位（陽極＝酸化）",
                    "expr": "① Pt・C 以外の電極（Cu, Ag など）なら電極が溶出（Cu → Cu²⁺ + 2e⁻） ／ ② ハロゲン化物イオン（2Cl⁻ → Cl₂ + 2e⁻） ／ ③ H₂O が酸化（2H₂O → O₂ + 4H⁺ + 4e⁻）",
                },
                {
                    "label": "電気分解の優先順位（陰極＝還元）",
                    "expr": "① Ag⁺, Cu²⁺ など H₂ よりイオン化傾向小の金属イオンが析出（Cu²⁺ + 2e⁻ → Cu） ／ ② なければ H⁺（酸性）または H₂O が還元（2H₂O + 2e⁻ → H₂ + 2OH⁻）",
                },
                {
                    "label": "鉛蓄電池と燃料電池の半反応式",
                    "expr": "鉛蓄電池 負極: Pb + SO₄²⁻ → PbSO₄ + 2e⁻ ／ 正極: PbO₂ + 4H⁺ + SO₄²⁻ + 2e⁻ → PbSO₄ + 2H₂O（両極とも PbSO₄ が付着し質量増加）",
                },
            ],
            "steps": [
                "まず電流 I [A] と時間 t [s]（分・時間は秒に換算）から電気量 Q = I·t と電子の物質量 n(e⁻) = I·t / F を求める。",
                "電気分解なら「陽極の材質が Pt/C かどうか」「溶液中のハロゲン化物イオン・貴金属イオンの有無」の順にチェックし、各極の半反応式を確定する。",
                "半反応式の e⁻ の係数と生成物質（Cu, Ag, H₂, O₂, Cl₂）の係数比から物質量 [mol]・質量 [g]・気体体積 [L] を求める（直列回路では全極で n(e⁻) が共通）。",
            ],
            "example": {
                "problem": "硫酸銅(Ⅱ) CuSO₄ 水溶液を白金電極で 9.65 A の電流を 1000 秒流して電気分解するとき、陰極に析出する Cu [g] と陽極に発生する O₂（標準状態）は何 L か。（Cu = 64, F = 9.65 × 10⁴ C/mol）",
                "solution": "流れた電子は n(e⁻) = (9.65 × 1000) / (9.65 × 10⁴) = 0.10 mol。陰極 Cu²⁺ + 2e⁻ → Cu より Cu は 0.10 / 2 = 0.050 mol（質量 0.050 × 64 = 3.2 g）。陽極 2H₂O → O₂ + 4H⁺ + 4e⁻ より O₂ は 0.10 / 4 = 0.025 mol（体積 0.025 × 22.4 = 0.56 L）。",
            },
            "tips": "鉛蓄電池の放電では e⁻ が 2 mol 流れるごとに、負極板は SO₄²⁻（96 g/mol）が付着して +96 g、正極板は O₂（32 g）を失い SO₄²⁻（96 g）が付着して +64 g 増加する（液中の H₂SO₄ は 2 mol 消費され 2 mol の H₂O が生じるため希硫酸の密度は低下する）。",
            "keywords": ["電気分解", "ファラデー定数", "陽極", "陰極", "鉛蓄電池", "燃料電池", "Cu²⁺", "SO₄²⁻"],
            "match": {
                "subjectIds": ["kagaku"],
                "unitIds": ["kagaku-u2"],
                "include": r"電池|ダニエル|トタン|ブリキ|イオン化傾向|不動態|半反応式|電子|e⁻|酸化還元",
                "limit": 12,
            },
        },
        {
            "id": "exp2-chem-rate-equilibrium",
            "category": "chemistry",
            "subjectName": "化学基礎・化学",
            "unitName": "化学変化・反応速度と化学平衡",
            "title": "反応速度・化学平衡とルシャトリエの原理",
            "subtitle": "活性化エネルギー・平衡定数 K と温度/圧力/濃度変化の平衡移動",
            "summary": "化学反応は反応物が活性化エネルギー Eₐ の山を越えることで進行し、触媒は Eₐ を下げて正・逆両反応の速度を同じ倍率で速める（反応エンタルピー ΔH や平衡位置は変えない）。可逆反応が平衡に達した状態に外部から変化を加えると、その影響を和らげる向きへ平衡が移動する（ルシャトリエの原理）。",
            "diagramId": "exp2-diag-chem-equilibrium",
            "formulas": [
                {
                    "label": "反応速度と速度定数",
                    "expr": "平均の反応速度 v = −Δ[A]/Δt = Δ[B]/Δt ／ 1次・2次反応 v = k[A]ᵐ[B]ⁿ（速度定数 k は温度上昇・触媒で増大）",
                },
                {
                    "label": "平衡定数 K と温度依存",
                    "expr": "可逆反応 aA + bB ⇄ cC + dD で K = ([C]ᶜ[D]ᵈ) / ([A]ᵃ[B]ᵇ)（純固体・溶媒 H₂O の濃度は式に含めない。K は温度のみで決まる定数）",
                },
                {
                    "label": "ルシャトリエの原理（3変化）",
                    "expr": "① 濃度増 → 減らす向きへ移動 ／ ② 圧力増（体積減）→ 気体分子の係数和が小さい向きへ移動 ／ ③ 温度上昇 → 吸熱反応の向きへ移動",
                },
                {
                    "label": "気液平衡と状態変化",
                    "expr": "密閉容器内で蒸発速度 ＝ 凝縮速度となった状態が気液平衡（このときの気体の圧力が飽和蒸気圧、温度のみで決まる）",
                },
            ],
            "steps": [
                "平衡移動の問題では、まず反応式の「左辺・右辺の気体分子数の和」と「正反応が発熱（ΔH < 0）か吸熱（ΔH > 0）か」を書き出す。",
                "温度・圧力・濃度・触媒のどれが変化したかを確認する（体積一定の容器へ不活性気体 Ar を加えても各気体の分圧・濃度は変わらないため平衡は移動しない）。",
                "定量的には反応前・変化量・平衡時の3段表を作り、平衡定数 K = ([C]ᶜ[D]ᵈ)/([A]ᵃ[B]ᵇ) にモル濃度（物質量 ÷ 体積）を代入して解く。",
            ],
            "example": {
                "problem": "アンモニア合成反応 N₂(気) + 3H₂(気) ⇄ 2NH₃(気)（ΔH < 0、発熱反応）の平衡を右（NH₃ 生成側）へ移動させる条件を挙げよ。",
                "solution": "正反応は気体分子数が 4 → 2 へと減少し、かつ発熱反応である。よって「N₂ や H₂ を加える（または NH₃ を除く）」「圧力を高くする（体積を小さくする）」「温度を低くする」と平衡は右へ移動する。なお Fe₃O₄ 触媒を加えても平衡は移動しない（到達が速くなるのみ）。",
            },
            "tips": "「触媒を加えると平衡が移動する」「圧力を変えると平衡定数 K が変わる」は定番のひっかけ誤文。平衡定数 K の値を変える要因は『温度』だけである。",
            "keywords": ["反応速度", "活性化エネルギー", "触媒", "化学平衡", "平衡定数", "ルシャトリエの原理", "気液平衡"],
            "match": {
                "subjectIds": ["kagaku"],
                "unitIds": ["kagaku-u1", "kagaku-u2"],
                "include": r"平衡|状態変化|融解|蒸発|凝縮|昇華|熱運動|発熱|吸熱|蒸気圧|反応|触媒",
                "limit": 12,
            },
        },
    ]


def build_existing_expansion_items(
    all_questions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """`exp2-*` 拡張仕様リストから questionIds を解決済みの項目リストを構築する。"""
    if all_questions is None:
        all_questions, _ = br.load_all_questions()

    items: list[dict[str, Any]] = []
    for spec in get_existing_expansion_specs():
        item = {k: v for k, v in spec.items() if k not in ("match", "query", "question_ids", "diagramId")}
        if spec.get("diagramId"):
            item["diagramId"] = spec["diagramId"]
        if "question_ids" in spec and spec["question_ids"] is not None:
            item["questionIds"] = list(spec["question_ids"])
        else:
            m = spec.get("match") or spec.get("query") or {}
            subject_ids = set(m.get("subjectIds") or m.get("subject_ids") or ())
            raw_units = m.get("unitIds") or m.get("unit_ids")
            unit_ids = set(raw_units) if raw_units else None
            item["questionIds"] = br.select_matching_question_ids(
                all_questions,
                subject_ids=subject_ids,
                unit_ids=unit_ids,
                include_regex=m.get("include") or m.get("include_regex") or "",
                exclude_regex=m.get("exclude") or m.get("exclude_regex"),
                limit=int(m.get("limit", 12)),
            )
        items.append(item)
    return items


def _check_text_safety(context: str, text: str, errors: list[str]) -> None:
    """表記禁止パターン・絵文字・数Ⅲ混入・[[vec:...]] 構文を検証する。"""
    for label, uch in FORBIDDEN_UNICODE_CHARS:
        if uch in text:
            errors.append(f"{context}: forbidden {label} ({uch!r})")
    em = FORBIDDEN_EMOJI_RE.search(text)
    if em:
        errors.append(f"{context}: forbidden emoji/variation selector U+{ord(em.group(0)):04X}")
    m3 = FORBIDDEN_MATH3_RE.search(text)
    if m3:
        errors.append(f"{context}: forbidden Math III reference matched {m3.group(0)!r}")
    if "[[vec:" in text:
        stripped = br.VEC_TOKEN_RE.sub("V", text)
        if "[[vec:" in stripped or "[[" in stripped:
            errors.append(f"{context}: malformed [[vec:...]] token in {text!r}")
    for label, pat in br.RAW_NOTATION_PATTERNS:
        m = pat.search(text)
        if m:
            errors.append(f"{context}: forbidden {label} matched {m.group(0)!r} in {text!r}")


def _collect_existing_ids_and_titles() -> tuple[set[str], set[str]]:
    """既存 data/references.json（85件）および既存ジェネレータ仕様からID・タイトル集合を収集する。"""
    existing_ids: set[str] = set()
    existing_titles: set[str] = set()

    if REFERENCES_PATH.exists():
        ref_data = json.loads(REFERENCES_PATH.read_text(encoding="utf-8"))
        for it in ref_data.get("items") or []:
            if isinstance(it, dict) and not str(it.get("id", "")).startswith("exp2-"):
                if it.get("id"):
                    existing_ids.add(it["id"])
                if it.get("title"):
                    existing_titles.add(it["title"])

    for spec in br.build_reference_specs():
        if spec.get("id"):
            existing_ids.add(spec["id"])
        if spec.get("title"):
            existing_titles.add(spec["title"])

    return existing_ids, existing_titles


def validate_existing_expansion() -> tuple[list[str], list[dict[str, Any]]]:
    """既存4教科拡充データ・図解ID・問題リンク・表記ルールの全検証を実行する。"""
    errors: list[str] = []

    raw_bytes = Path(__file__).read_bytes()
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append("generators/ref_existing_expand.py must not contain UTF-8 BOM")

    all_questions, valid_ids = br.load_all_questions()
    items = build_existing_expansion_items(all_questions)

    if not (10 <= len(items) <= 12):
        errors.append(f"expected 10..12 expansion items, got {len(items)}")

    existing_ids, existing_titles = _collect_existing_ids_and_titles()

    # modules/ref_diagrams_extra.js 側の登録ID存在チェック
    extra_js_text = ""
    if not EXTRA_DIAGRAMS_JS_PATH.exists():
        errors.append("modules/ref_diagrams_extra.js does not exist")
    else:
        extra_js_bytes = EXTRA_DIAGRAMS_JS_PATH.read_bytes()
        if extra_js_bytes.startswith(b"\xef\xbb\xbf"):
            errors.append("modules/ref_diagrams_extra.js must not contain UTF-8 BOM")
        extra_js_text = extra_js_bytes.decode("utf-8")
        for diag_id in EXISTING_EXTRA_DIAGRAM_IDS:
            if f"'{diag_id}'" not in extra_js_text and f'"{diag_id}"' not in extra_js_text:
                errors.append(f"diagramId {diag_id!r} missing in modules/ref_diagrams_extra.js")

    cat_counts: dict[str, int] = {c: 0 for c in EXPECTED_CATEGORY_PREFIXES}
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    used_diagram_ids: list[str] = []

    for idx, item in enumerate(items):
        iid = item.get("id", f"<idx:{idx}>")
        cat = item.get("category")
        if cat not in EXPECTED_CATEGORY_PREFIXES:
            errors.append(f"{iid}: invalid category {cat!r}")
        else:
            cat_counts[cat] += 1
            prefix = EXPECTED_CATEGORY_PREFIXES[cat]
            if not isinstance(iid, str) or not iid.startswith(prefix):
                errors.append(f"{iid}: id for category={cat} must start with {prefix!r}")

        if iid in existing_ids:
            errors.append(f"{iid}: collides with existing reference id")
        if iid in seen_ids:
            errors.append(f"{iid}: duplicate id inside expansion specs")
        seen_ids.add(iid)

        title = item.get("title", "")
        if title in existing_titles:
            errors.append(f"{iid}: title {title!r} duplicates existing reference title")
        if title in seen_titles:
            errors.append(f"{iid}: duplicate title inside expansion specs: {title!r}")
        seen_titles.add(title)

        for req_str in ("subjectName", "unitName", "title", "subtitle", "summary", "tips"):
            if not isinstance(item.get(req_str), str) or not item[req_str].strip():
                errors.append(f"{iid}: missing required non-empty string field {req_str}")

        if not isinstance(item.get("formulas"), list) or not item["formulas"]:
            errors.append(f"{iid}: formulas must be non-empty")
        else:
            for fidx, f in enumerate(item["formulas"]):
                if not isinstance(f, dict) or not f.get("label") or not f.get("expr"):
                    errors.append(f"{iid}: formulas[{fidx}] must have label and expr")
                elif cat == "english" and "／" in f["expr"]:
                    errors.append(f"{iid}.formulas[{fidx}].expr: English items must not use raw '／' delimiter")

        if not isinstance(item.get("steps"), list) or len(item["steps"]) < 2:
            errors.append(f"{iid}: steps must have at least 2 entries")
        ex = item.get("example")
        if not isinstance(ex, dict) or not ex.get("problem") or not ex.get("solution"):
            errors.append(f"{iid}: example must have problem and solution")
        if not isinstance(item.get("keywords"), list) or not item["keywords"]:
            errors.append(f"{iid}: keywords must be non-empty")

        diag_id = item.get("diagramId")
        if diag_id is not None:
            if diag_id not in EXISTING_EXTRA_DIAGRAM_IDS:
                errors.append(f"{iid}: unknown extra diagramId {diag_id!r}")
            else:
                used_diagram_ids.append(diag_id)

        for fname, text in br._iter_text_fields(item):
            _check_text_safety(f"{iid}.{fname}", text, errors)
        _check_text_safety(f"{iid}.id", str(iid), errors)

        qids = item.get("questionIds")
        if not isinstance(qids, list):
            errors.append(f"{iid}: questionIds must be a list")
        else:
            if len(qids) < br.MIN_QUESTION_IDS_PER_ITEM:
                errors.append(f"{iid}: questionIds has {len(qids)} (< {br.MIN_QUESTION_IDS_PER_ITEM})")
            if len(qids) != len(set(qids)):
                errors.append(f"{iid}: duplicate entries in questionIds")
            dead = [qid for qid in qids if qid not in valid_ids]
            if dead:
                errors.append(f"{iid}: dead questionIds {dead}")

    for cat, cnt in cat_counts.items():
        if not (2 <= cnt <= 3):
            errors.append(f"category {cat}: expected 2..3 items, got {cnt}")

    for diag_id in EXISTING_EXTRA_DIAGRAM_IDS:
        if diag_id not in used_diagram_ids:
            errors.append(f"diagramId {diag_id!r} in EXISTING_EXTRA_DIAGRAM_IDS is not linked by any item")

    if REFERENCES_PATH.exists():
        ref_data = json.loads(REFERENCES_PATH.read_text(encoding="utf-8"))
        for it in ref_data.get("items") or []:
            if isinstance(it, dict):
                if str(it.get("id", "")).startswith("math-exp-iii-") or it.get("subjectName") == "数学Ⅲ":
                    errors.append(f"data/references.json contains forbidden Math III item: {it.get('id')}")
        errors.extend(br.validate_references(ref_data))

    return errors, items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate existing 4-subject reference expansion specs")
    parser.add_argument("--check", action="store_true", help="Validate specs, diagrams, and question links")
    args = parser.parse_args(argv)

    if not args.check:
        parser.print_help()
        return 0

    errors, items = validate_existing_expansion()
    if errors:
        print(f"[FAIL] existing reference expansion validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    by_cat: dict[str, int] = {}
    for it in items:
        c = it.get("category", "?")
        by_cat[c] = by_cat.get(c, 0) + 1
    total_links = sum(len(it.get("questionIds", [])) for it in items)
    print(
        f"[PASS] [CHECK] generators/ref_existing_expand.py valid: "
        f"{len(items)} items ({by_cat}), {len(EXISTING_EXTRA_DIAGRAM_IDS)} extra diagrams, "
        f"{total_links} verified question links"
    )
    for it in items:
        diag = f" [diagram={it['diagramId']}]" if it.get("diagramId") else ""
        print(f"  - {it['id']}: {len(it['questionIds'])} links ({it['subjectName']} / {it['unitName']}){diag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
