"""全20,000問（24ファイル）に対して解答リークのない学習ヒントを生成・付与するスクリプト。

使用方法:
  python generators/add_hints.py          # 全24ファイルの全問題へ hint フィールドを付与・検証
  python generators/add_hints.py --check  # 既存データに対して付与・リーク検証のみ実行（書き込みなし）
"""

from __future__ import annotations

import argparse
from collections import Counter
import glob
import json
from pathlib import Path
import re
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SUBJECTS_PATH = DATA_DIR / "subjects.json"

# ○×問題で絶対に含めてはいけない判定・結論語
TF_FORBIDDEN_EXACT = (
    "○",
    "×",
    "正しい",
    "誤り",
    "間違い",
    "成り立つ",
    "成り立たない",
    "正解",
    "不正解",
    "その通り",
    "逆である",
    "正しくは",
    "反例",
    "不適",
)

# ○×問題の解説から抽出した文にこれらが含まれる場合は、真偽を推測させない中立表現へフォールバックする
TF_NEGATION_OR_VERDICT_PATTERNS = (
    r"ため[真偽]",
    r"[真偽](?:であ|だ|な|と|の)",
    r"(?:^|[、。\s])(?:真|偽)(?:$|[、。\s])",
    r"成り立",
    r"反例",
    r"不適",
    r"逆であ",
    r"混同",
    r"ではない",
    r"ではなく",
    r"とは限らない",
    r"にすぎない",
    r"だけではない",
    r"一致しない",
    r"含まれない",
    r"存在しない",
    r"できない",
    r"不要である",
    r"必要はない",
    r"同じである",
    r"等しい",
)

# 選択問題で選択肢記号を漏らす表現
CHOICE_LETTER_LEAK_RE = re.compile(
    r"(?:選択肢\s*[A-Da-dア-エ①-④]|[A-Da-dア-エ①-④]\s*が(?:正解|正しい)|答えは\s*[A-Da-dア-エ①-④])"
)

# 上付き・下付き・全角数字記号の正規化マップ
SUP_SUB_MAP = str.maketrans(
    {
        "⁰": "^0",
        "¹": "^1",
        "²": "^2",
        "³": "^3",
        "⁴": "^4",
        "⁵": "^5",
        "⁶": "^6",
        "⁷": "^7",
        "⁸": "^8",
        "⁹": "^9",
        "⁺": "+",
        "⁻": "-",
        "₀": "0",
        "₁": "1",
        "₂": "2",
        "₃": "3",
        "₄": "4",
        "₅": "5",
        "₆": "6",
        "₇": "7",
        "₈": "8",
        "₉": "9",
        "√": "sqrt",
        "×": "*",
        "÷": "/",
        "−": "-",
        "‐": "-",
        "–": "-",
        "—": "-",
        "―": "-",
        "〜": "~",
        "～": "~",
        "\u3000": " ",
    }
)

GENERIC_SUFFIX_TOKENS = frozenset(
    {
        "個",
        "年",
        "月",
        "日",
        "通り",
        "回",
        "倍",
        "点",
        "人",
        "つ",
        "本",
        "枚",
        "文字",
        "字",
        "語",
        "種類",
        "もの",
        "こと",
        "ため",
        "など",
        "以上",
        "以下",
        "未満",
        "係数",
        "次数",
        "定数項",
    }
)


def normalize_math_text(text: str) -> str:
    """全角ASCII・上付き/下付き・演算記号・空白を正規化してリーク比較に使う。"""
    if not text:
        return ""
    chars = []
    for ch in str(text):
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            chars.append(chr(code - 0xFEE0))
        else:
            chars.append(ch)
    s = "".join(chars).translate(SUP_SUB_MAP)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def load_subject_unit_map() -> tuple[dict[str, dict], dict[str, dict]]:
    """subjects.json から教科・単元メタデータを読み込む。"""
    raw = json.loads(SUBJECTS_PATH.read_text(encoding="utf-8"))
    subjects_by_id: dict[str, dict] = {}
    units_by_id: dict[str, dict] = {}
    for s in raw.get("subjects", []):
        subjects_by_id[s["id"]] = s
        for u in s.get("units", []):
            units_by_id[u["id"]] = {
                "subjectId": s["id"],
                "subjectName": s["name"],
                "category": s.get("category", ""),
                "unitName": u["name"],
            }
    return subjects_by_id, units_by_id


def extract_answer_tokens(q: dict) -> tuple[list[str], list[str]]:
    """解答・別解・サブフレーズからリーク禁止トークン（通常用とスタンドアロン用）を抽出する。"""
    q_text = q.get("question") or ""
    q_norm = normalize_math_text(q_text)
    raw_answers: list[str] = []
    if q.get("answer") is not None:
        raw_answers.append(str(q["answer"]))
    for key in ("alternativeAnswers", "acceptableAnswers"):
        val = q.get(key)
        if isinstance(val, list):
            raw_answers.extend(str(x) for x in val if x is not None)

    multi_char_tokens: list[str] = []
    standalone_tokens: list[str] = []

    for ans in raw_answers:
        a = ans.strip()
        if not a:
            continue
        if len(a) > 1:
            multi_char_tokens.append(a)
            # 数式表現の空白違い・累乗違いもチェック対象にする
            a_compact = re.sub(r"\s+", "", normalize_math_text(a))
            if len(a_compact) > 1:
                multi_char_tokens.append(a_compact)
        else:
            standalone_tokens.append(a)

        # 複合解答の分割（例: 「純物質：氷（純粋な水）／ 混合物：青銅」）
        # ただし分数や座標を壊さないよう、括弧・全角区切り中心に分割する
        parts = re.split(r"[／、，：（）()]+", a)
        for p in parts:
            seg = p.strip()
            if not seg or seg == a:
                continue
            if seg in GENERIC_SUFFIX_TOKENS:
                continue
            # 問題文にそのまま登場する見出し語は除外（例: 「純物質」「混合物」）
            if seg in q_text or normalize_math_text(seg) in q_norm:
                continue
            if len(seg) >= 2:
                # 「個」「年」など単位だけの末尾付き数値（例: "2個"）を数値部のみに分解しない
                multi_char_tokens.append(seg)
            elif len(seg) == 1 and re.match(r"[\u4E00-\u9FFF]", seg):
                standalone_tokens.append(seg)

        # 選択問題かつ "/" や "," で複数概念が列挙されている場合（非数式）
        if q.get("type") == "選択" and not re.match(r"^[+-]?\d+(?:/\d+)?$", a):
            for p in re.split(r"[/,・]+", a):
                seg = p.strip()
                if (
                    len(seg) >= 2
                    and seg not in GENERIC_SUFFIX_TOKENS
                    and seg not in q_text
                    and normalize_math_text(seg) not in q_norm
                ):
                    if re.search(r"[\u3040-\u9FFF]|[A-Za-z]{3,}", seg):
                        multi_char_tokens.append(seg)

    # 重複除去（長い順）
    multi_unique = sorted(set(multi_char_tokens), key=len, reverse=True)
    standalone_unique = sorted(set(standalone_tokens), key=len, reverse=True)
    return multi_unique, standalone_unique


def has_answer_leak(q: dict, hint: str) -> str | None:
    """ヒント文に解答リークがあれば理由文字列を返し、なければ None を返す。"""
    if not hint or not hint.strip():
        return "empty"
    h = hint.strip()
    q_text = (q.get("question") or "").strip()
    if h == q_text:
        return "copies_question_verbatim"

    q_type = q.get("type")
    if q_type == "○×":
        for tok in TF_FORBIDDEN_EXACT:
            if tok in h:
                return f"tf_forbidden_token:{tok}"
        for pat in TF_NEGATION_OR_VERDICT_PATTERNS:
            if re.search(pat, h):
                return f"tf_verdict_pattern:{pat}"
        return None

    if q_type == "選択" and CHOICE_LETTER_LEAK_RE.search(h):
        return "choice_letter_leak"

    h_lower = h.lower()
    h_norm = normalize_math_text(h)
    h_compact = re.sub(r"\s+", "", h_norm)

    multi_tokens, standalone_tokens = extract_answer_tokens(q)
    for tok in multi_tokens:
        t_lower = tok.lower()
        t_norm = normalize_math_text(tok)
        t_compact = re.sub(r"\s+", "", t_norm)
        # 英単語や数式は境界も考慮する
        if re.fullmatch(r"[a-z0-9_.\-+*/^()]+", t_lower):
            if re.fullmatch(r"[+-]?\d+", t_lower):
                # 整数解答（例: 40, -35, 13, 111）は 40x^3, 13.0, 111_(3), 80x³ も漏洩として検知する
                pat = r"(?<![0-9.])" + re.escape(t_lower) + r"(?![0-9])"
                if re.search(pat, h_lower) or re.search(pat, h_norm):
                    return f"numeric_leak:{tok}"
                continue
            if re.fullmatch(r"[a-z]+", t_lower) and len(t_lower) <= 3:
                # 短い英字・単位（例: GHz, in, on）は 1GHz のように数字直後でも検知する
                pat = r"(?<![a-z])" + re.escape(t_lower) + r"(?![a-z])"
                if re.search(pat, h_lower) or re.search(pat, h_norm):
                    return f"short_alpha_leak:{tok}"
                continue
            # 短い混合数式（2-3文字、例: 1/2, x^2）は境界付きで判定
            if len(t_lower) <= 3:
                pat = r"(?<![a-z0-9_.])" + re.escape(t_lower) + r"(?![a-z0-9_.])"
                if re.search(pat, h_lower) or re.search(
                    r"(?<![a-z0-9_.])" + re.escape(t_norm) + r"(?![a-z0-9_.])",
                    h_norm,
                ):
                    return f"short_alnum_leak:{tok}"
                continue
        if t_lower in h_lower or t_norm in h_norm or (len(t_compact) > 2 and t_compact in h_compact):
            return f"answer_substring_leak:{tok}"

    for tok in standalone_tokens:
        if re.match(r"[\u3040-\u9FFF]", tok):
            if tok in h:
                return f"single_jp_char_leak:{tok}"
        else:
            pat = r"(?<![A-Za-z0-9_.])" + re.escape(tok) + r"(?![A-Za-z0-9_.])"
            if re.search(pat, h, flags=re.IGNORECASE):
                return f"single_token_leak:{tok}"

    return None


def strip_exam_prefix(exp: str) -> tuple[str, str]:
    """解説冒頭の【...】タグや「2025年度共通テスト〜」前置きを分離する。"""
    tag = ""
    s = (exp or "").strip()
    m = re.match(r"^【([^】]+)】\s*", s)
    if m:
        tag = m.group(1).strip()
        s = s[m.end() :].strip()
    s = re.sub(
        r"^20\d{2}年度?(?:共通テスト|センター試験)[^。]*?(?:より[。、]?|で確認された|で扱われた[、。]?|における[、。]?)\s*",
        "",
        s,
    ).strip()
    return tag, s


def mask_forbidden_in_text(q: dict, text: str) -> str:
    """テキスト中の解答トークンを安全なマスクまたは空欄に置換する。"""
    out = text
    multi_tokens, standalone_tokens = extract_answer_tokens(q)
    for tok in multi_tokens:
        if len(tok) >= 2:
            # 英単語が短い場合（2〜3文字）は単語境界のみ置換
            if re.fullmatch(r"[A-Za-z]{2,3}", tok):
                out = re.sub(rf"\b{re.escape(tok)}\b", "［？］", out, flags=re.IGNORECASE)
            elif re.fullmatch(r"[0-9.\-+*/^()]+", tok) and len(tok) <= 3:
                out = re.sub(
                    rf"(?<![A-Za-z0-9_.]){re.escape(tok)}(?![A-Za-z0-9_.])",
                    "［？］",
                    out,
                )
            else:
                out = re.sub(re.escape(tok), "［？］", out, flags=re.IGNORECASE)
    for tok in standalone_tokens:
        if re.match(r"[\u3040-\u9FFF]", tok):
            out = out.replace(tok, "［？］")
    return out


# 数学パターンの知識ベース（解説が計算結果を直接含む場合の丁寧な方針ヒント）
MATH_PATTERN_RULES: list[tuple[str, str]] = [
    (r"単項式|多項式|同類項|次数.*係数|係数.*次数|定数項", "係数は文字以外の数の部分、次数は掛け合わされたすべての文字の指数（1乗の文字も含む）の合計で確認しよう。"),
    (r"展開|分配法則", "分配法則や乗法公式を使い、各項の掛け算を符号に注意して同類項ごとに整理しよう。"),
    (r"因数分解|たすき掛", "共通因数のくくり出しを確認し、乗法公式またはたすき掛けで積と和の組合せを探そう。"),
    (r"対称式|x\^2\s*\+\s*y\^2|x²\s*\+\s*y²|x\^3\s*\+\s*y\^3", "基本対称式（和 x+y と積 xy）を先に計算し、与式をそれらの組合せに変形しよう。"),
    (r"二重根号", "√(a ± 2√b) の形に整えてから、和が a・積が b になる2数の平方根の差・和に分解しよう。"),
    (r"絶対値|\|[^|]+\|", "絶対値の中身が 0 以上か負かで場合分けする（|A|=c なら A=±c、|A|<c なら -c<A<c）のが基本。"),
    (r"有理化", "分母の共役な無理数（a + √b なら a - √b）を分母・分子に掛けて整理しよう。"),
    (r"1次不等式|不等式.*満たす(?:最大|最小|整数)", "文字の項と定数項を移項して範囲を出し、数直線や境界の等号（含む・含まない）を確認しよう。"),
    (r"集合|A∩B|A∪B|補集合|ド・モルガン", "ベン図や要素の書き出しで、共通部分（∩）・和集合（∪）・補集合の関係を整理しよう。"),
    (r"必要条件|十分条件|命題|逆・裏・対偶", "「p ⇒ q」と「q ⇒ p」のそれぞれについて反例がないか個別に確かめよう。対偶も有効。"),
    (r"頂点|軸|平方完成|平行移動|最大値|最小値", "平方完成して軸と頂点を求め、定義域（端点と軸の位置関係）を簡単な図で確認しよう。"),
    (r"判別式|共有点|実数解の個数", "2次方程式の判別式 D = b² - 4ac（または D/4）の符号条件を立てて整理しよう。"),
    (r"正弦定理|余弦定理|sin|cos|tan|三角比|三角関数", "直角三角形・単位円・相互関係（sin²θ+cos²θ=1）や正弦・余弦定理のどれが条件に合うか確認しよう。"),
    (r"順列|重複組合せ|同じものを含む|何通り|通りあるか|二項定理|_nC_r|_nP_r", "順序を区別する（P）か選ばれた組だけか（C）を見極め、余事象や重複の扱いも確認しよう。"),
    (r"確率|期待値|独立|反復試行", "全事象と対象事象を数えるか、余事象（1 - 起こる確率）や独立試行の積で整理しよう。"),
    (r"メネラウス|チェバ|接弦定理|方べき|円周角|外心|内心|重心", "三角形と円の性質（接弦定理・方べきの定理・角の二等分線比など）を図に描き込んで追おう。"),
    (r"最大公約数|最小公倍数|ユークリッド|合同式|余り|n進法|不定方程式", "素因数分解やユークリッドの互除法、余りによる分類、または積の形（(ax+b)(cy+d)=定数）へ変形しよう。"),
    (r"恒等式|二項係数|相加.*相乗", "係数比較法・数値代入法の使い分け、または正の数に対する相加平均・相乗平均の関係を確認しよう。"),
    (r"複素数|i\^2|解と係数|因数定理|剰余の定理", "i² = -1 の計算、解と係数の関係（α+β, αβ）、または P(k)=0 となる因数探しを活用しよう。"),
    (r"点と直線|円の方程式|接線|軌跡|領域|直線.*方程式", "距離公式・傾きの積が -1（垂直）・平方完成による円の中心と半径、または動点の条件式を立てよう。"),
    (r"指数|対数|log", "底をそろえて指数法則や対数の性質（積→和・商→差・底の変換・真数条件 > 0）を適用しよう。"),
    (r"微分|導関数|極値|極大|極小|増減表", "導関数 f'(x) を求めて f'(x) = 0 となる点から増減表を作り、符号変化を確かめよう。"),
    (r"積分|定積分|面積|∫", "不定積分・定積分の基本公式を適用し、面積なら上下関係（積分範囲の交点）をグラフで確認しよう。"),
    (r"等差|等比|数列|階差|Σ|漸化式|a_\{?n", "初項と公差・公比を確認し、和の公式・Σの分解・特性方程式などの型に当てはめよう。"),
    (r"分散|標準偏差|相関係数|正規分布|仮説検定|標本平均", "期待値・分散の公式、標準化 Z = (X - m)/σ、または棄却域の境界値と検定統計量を比較しよう。"),
    (r"ベクトル|内積|単位ベクトル|位置ベクトル", "成分計算・ベクトルの大きさの2乗・内積の定義 |a||b|cosθ（垂直なら内積 0）を使おう。"),
    (r"楕円|双曲線|放物線|極座標|複素数平面|ド・モアブル", "2次曲線の標準形（焦点・準線・漸近線）や、複素数の極形式 r(cosθ + i sinθ) を整理しよう。"),
]


def build_math_hint(q: dict, unit_name: str) -> str:
    """数学問題のヒントを生成する。計算途中の本質のみ残し、答えを漏らさない。"""
    _, body = strip_exam_prefix(q.get("explanation") or "")
    q_text = q.get("question") or ""

    # 結果・結論直前で打ち切ってアプローチ文を抽出
    prefix = re.split(
        r"(?:より[、\s]|よって|ゆえに|したがって|すなわち|なので|となるため|となり、|答えは|最小値は|最大値は|和は|個数は|確率は|値は|係数は|次数は|解は)",
        body,
        maxsplit=1,
    )[0].strip("、。 ")

    # 末尾の「= 答え」（「= 10 × ... = 40x^3」等の連続展開も含む）を除去
    prefix = re.sub(r"\s*[=＝]\s*[^=＝。]+$", "", prefix).strip("、。 ")
    if re.search(r"[=＝]", prefix) and len(prefix.split("=")[0].strip()) >= 12:
        prefix = prefix.split("=")[0].strip("、。 ")

    # 不完全な断片や「2数は〜である」のような答え直結ヒントを除外
    is_incomplete = bool(re.search(r"(?:^|[ぁ-んァ-ヶ一-龥A-Za-z0-9])(?:で|に|を|が|は|と|の|から|ため|も)$", prefix))
    leaks_intermediate = bool(re.search(r"(?:2数は|二数は|組は|となるため|である$)", prefix))

    if len(prefix) >= 12 and "［？］" not in prefix and not is_incomplete and not leaks_intermediate:
        cand = f"【{unit_name}】{prefix} に着目して式を整理・計算しよう。"
        if not has_answer_leak(q, cand):
            return cand

    # パターンベースで分かりやすい方針ヒントを生成
    combined = f"{q_text}\n{body}"
    for pat, advice in MATH_PATTERN_RULES:
        if re.search(pat, combined):
            cand = f"【{unit_name}】{advice}"
            if not has_answer_leak(q, cand):
                return cand

    fallback = f"【{unit_name}】問題文の条件を式や図に整理し、この単元の基本公式に当てはめて段階的に解こう。"
    if not has_answer_leak(q, fallback):
        return fallback
    return f"【{unit_name}】条件と求める対象を整理し、基本公式を手順にそって適用しよう。"


def build_english_hint(q: dict, unit_name: str) -> str:
    """英語系科目（英語コミュニケーション・論理表現）のヒントを生成する。"""
    q_text = q.get("question") or ""
    _, body = strip_exam_prefix(q.get("explanation") or "")
    ans = str(q.get("answer") or "").strip()

    # 文法用語の抽出
    grammar_terms = [
        "仮定法過去完了",
        "仮定法過去",
        "仮定法",
        "分詞構文",
        "関係代名詞",
        "関係副詞",
        "強調構文",
        "倒置構文",
        "倒置",
        "動名詞",
        "不定詞",
        "受動態",
        "現在完了",
        "過去完了",
        "比較級",
        "最上級",
        "第1文型",
        "第2文型",
        "第3文型",
        "第4文型",
        "第5文型",
        "知覚動詞",
        "使役動詞",
        "感覚動詞",
        "三人称単数現在",
        "助動詞",
        "前置詞",
        "接続詞",
        "他動詞",
        "自動詞",
        "形容詞",
        "副詞",
        "名詞",
        "原形",
        "過去分詞",
        "現在分詞",
        "譲歩",
        "無生物主語",
    ]
    found_grammar = [g for g in grammar_terms if g in body]

    # 日本語訳ヒント「...」を抽出（英語解答の空所補充などで有効）
    jp_quotes = re.findall(r"「([^」]+)」", body)
    safe_jp_quotes = [jq for jq in jp_quotes if not has_answer_leak(q, jq) and re.search(r"[\u3040-\u9FFF]", jq)]

    is_blank = bool(re.search(r"\(\s*\)|（\s*）|____", q_text))
    is_ascii_ans = bool(re.fullmatch(r"[A-Za-z0-9'’\-\s.,!?]+", ans))

    parts: list[str] = []
    if is_blank and is_ascii_ans:
        if safe_jp_quotes:
            parts.append(f"「{safe_jp_quotes[0]}」に相当する表現を考えよう")
        if found_grammar:
            parts.append(f"文法のポイントは「{'・'.join(found_grammar[:2])}」")
        # 記述式の英単語なら文字数・頭文字ヒントを追加（1文字なのでリーク基準外）
        if q.get("type") == "記述" and re.fullmatch(r"[A-Za-z\-]+", ans) and len(ans) >= 3:
            parts.append(f"（{len(ans)}文字・頭文字 {ans[0]}）")
        if parts:
            cand = f"【{unit_name}】" + "。".join(parts) + "。"
            if not has_answer_leak(q, cand):
                return cand

    # 英文の下線部・語義問題（日本語で意味を答える場合など）
    if not is_ascii_ans:
        if found_grammar:
            cand = f"【{unit_name}】英文中の品詞（{'・'.join(found_grammar[:2])}）と前後の語との結びつきから意味を推測しよう。"
            if not has_answer_leak(q, cand):
                return cand
        cand = f"【{unit_name}】英文全体の文脈と、直前・直後の語（目的語や前置詞など）のつながりから意味を判断しよう。"
        if not has_answer_leak(q, cand):
            return cand

    # その他の英語問題：解説文から英語解答や選択肢をマスクして利用
    masked = mask_forbidden_in_text(q, body)
    if found_grammar and ("［？］" in masked or len(masked) < 12):
        cand = f"【{unit_name}】「{'・'.join(found_grammar[:2])}」のルールと主語・時制の対応を確認しよう。"
        if not has_answer_leak(q, cand):
            return cand

    first_sent = re.split(r"。", masked)[0].strip()
    if len(first_sent) >= 12 and first_sent.count("［？］") <= 1:
        # マスク直後の「 で」「 を」などを整える
        clean_sent = re.sub(r"［？］\s*(?:で|を|が|は|と)?", "", first_sent).strip(" 、。")
        if len(clean_sent) >= 10:
            cand = f"【{unit_name}】{clean_sent}。"
            if not has_answer_leak(q, cand):
                return cand

    return f"【{unit_name}】文構造（主語・動詞・修飾関係）と時制・品詞の対応を確認して答えを絞ろう。"


def build_tf_hint(q: dict, unit_name: str) -> str:
    """○×問題向けの完全に中立でリークのないヒントを生成する。"""
    _, body = strip_exam_prefix(q.get("explanation") or "")
    q_text = q.get("question") or ""

    # 判定語を取り除いて、純粋な着眼点（トピック）だけを残す
    cleaned = body
    cleaned = re.sub(
        r"^(?:その通り|誤り|正しい|間違い|逆である|正しくは|正解|不正解)[。、:：\s]*",
        "",
        cleaned,
    )

    # 対立概念ペア（問題文と解説で結論を直示する分類語を含む場合は中立ヒントへ逃がす）
    contrast_pairs = [
        ("純物質", "混合物"),
        ("単体", "化合物"),
        ("有理数", "無理数"),
        ("必要条件", "十分条件"),
        ("尊敬語", "謙譲語"),
        ("真核", "原核"),
        ("体細胞分裂", "減数分裂"),
        ("入力装置", "出力装置"),
        ("演繹", "帰納"),
        ("太陽暦", "太陰暦"),
        ("陽イオン", "陰イオン"),
        ("酸化", "還元"),
        ("発熱", "吸熱"),
    ]

    # 文ごとに分解し、判定・否定を含まない中立な背景文または着眼点を拾う
    sentences = [s.strip() for s in re.split(r"。", cleaned) if s.strip()]
    neutral_clauses: list[str] = []
    for sent in sentences:
        if any(tok in sent for tok in TF_FORBIDDEN_EXACT):
            continue
        if any(re.search(pat, sent) for pat in TF_NEGATION_OR_VERDICT_PATTERNS):
            continue
        if sent in q_text or q_text in sent:
            continue
        # 対立概念の片方が問題文にあり、他方が解説文にある場合は結論のネタバレになり得るため除外
        if any((a in q_text and b in sent) or (b in q_text and a in sent) for a, b in contrast_pairs):
            continue
        # 「〜となるため〜」「〜のため〜」の断定結論形も除外
        if re.search(r"ため[^\s、。]+である$", sent) or re.search(r"^(?:[^。]{1,20})は(?:[^。]{1,20})である$", sent):
            continue
        if 8 <= len(sent) <= 95:
            neutral_clauses.append(sent)

    # 質問文中のキーワード（「...」や『...』）も参照しつつ確認ポイントを提示
    quoted_terms = re.findall(r"[「『]([^」』]{2,18})[」』]", q_text)
    safe_quotes = [t for t in quoted_terms if not any(tok in t for tok in TF_FORBIDDEN_EXACT)]

    if neutral_clauses:
        clue = neutral_clauses[0]
        # 途中切断はせず、長ければ読点で区切る
        if len(clue) > 80 and "、" in clue:
            parts = clue.split("、")
            clue = parts[0]
        if 8 <= len(clue) <= 95:
            cand = f"【{unit_name}】{clue}（この点と問題文の条件・表現が一致するか確認しよう）。"
            if not has_answer_leak(q, cand):
                return cand

    if safe_quotes:
        focus = "・".join(f"「{t}」" for t in safe_quotes[:2])
        cand = f"【{unit_name}】{focus}の正確な定義・適用条件・因果の向きが問題文と一致するかを確かめよう。"
        if not has_answer_leak(q, cand):
            return cand

    return f"【{unit_name}】用語の定義・数値や時代の前後関係・例外条件に誤認を誘う部分がないか確認しよう。"


def build_general_hint(q: dict, unit_name: str, subject_name: str) -> str:
    """国語・理科・情報・社会の選択・記述問題向けにヒントを生成する。"""
    _, body = strip_exam_prefix(q.get("explanation") or "")
    q_text = q.get("question") or ""

    # 文に分割し、解答トークンを一切含まない補足文・背景文を最優先で採用
    sentences = [s.strip() for s in re.split(r"。", body) if s.strip()]
    safe_sents: list[str] = []
    for s in sentences:
        if re.search(r"の(?:漢字|表記|読み|綴り)に注意", s):
            continue
        if has_answer_leak(q, s) is None:
            # 「〜を〜という」等の定義丸ごと文は除外済み、背景・特徴文を残す
            if s != q_text and s not in q_text:
                safe_sents.append(s)

    if safe_sents:
        joined = "。".join(safe_sents[:2])
        if len(joined) > 95:
            joined = safe_sents[0][:95].rstrip("、 ")
        cand = f"【{unit_name}】{joined}。"
        if not has_answer_leak(q, cand):
            return cand

    # 安全な文がそのまま残らない場合、解答をマスクして特徴記述だけ抽出を試みる
    for s in sentences:
        masked = mask_forbidden_in_text(q, s)
        # 「…は［？］である」「…を［？］という」型なら前段の特徴部分だけをヒントにする
        m = re.match(r"^(.{10,}?)(?:は|を|が)［？］(?:と(?:いう|呼ばれる|される)|である|となる|にあたる)$", masked)
        if m:
            clue_part = m.group(1).strip(" 、。")
            if len(clue_part) >= 10 and "［？］" not in clue_part and clue_part not in q_text:
                cand = f"【{unit_name}】{clue_part} にあたるものを思い出そう。"
                if not has_answer_leak(q, cand):
                    return cand

    # 化学・生物の計算系や古文・漢字など問題文の構造に応じた具体ヒント
    q_type = q.get("type")
    ans = str(q.get("answer") or "").strip()
    extra_cl = ""
    if q_type == "記述":
        if re.fullmatch(r"[ぁ-んー]+", ans) and len(ans) >= 2:
            extra_cl = f"（ひらがな{len(ans)}文字）"
        elif re.fullmatch(r"[\u4E00-\u9FFF]+", ans) and len(ans) >= 2:
            extra_cl = f"（漢字{len(ans)}字）"
        elif re.fullmatch(r"[+-]?\d+(?:\.\d+)?", ans):
            extra_cl = "（数値・単位や計算過程を順に確認しよう）"

    # 問題文中の「...」『...』から論点を抽出（空欄用の空白括弧は除外）
    quoted = [
        t.strip()
        for t in re.findall(r"[「『]([^」』]{2,20})[」』]", q_text)
        if not re.fullmatch(r"[\s（）()\u3000_＿・]+", t.strip())
    ]
    if quoted:
        focus = "・".join(f"「{t}」" for t in quoted[:2])
        cand = f"【{unit_name}】{focus}の性質・背景・関連語句を手がかりに整理しよう{extra_cl}。"
        if not has_answer_leak(q, cand):
            return cand

    # 解説内に残っている安全な括弧注記や対比キーワードを拾う
    cand = f"【{unit_name}】{subject_name}の基本概念と問題文中の条件（時代・対象・働き）を結びつけて考えよう{extra_cl}。"
    if not has_answer_leak(q, cand):
        return cand

    return f"【{unit_name}】{subject_name}の基本事項から、問題文の条件に合うものを選ぼう。"


def safe_prefix(q: dict, unit_name: str, subject_name: str) -> str:
    """単元名や教科名自体が解答と重複しない場合のみ【...】プレフィックスを付与する。"""
    if unit_name and has_answer_leak(q, unit_name) is None:
        return f"【{unit_name}】"
    if subject_name and has_answer_leak(q, subject_name) is None:
        return f"【{subject_name}】"
    return ""


def generate_hint_for_question(q: dict, units_by_id: dict[str, dict]) -> str:
    """1問分のヒントを生成し、リークチェックに合格した文字列を返す。"""
    uid = q.get("unitId", "")
    sid = q.get("subjectId", "")
    u_info = units_by_id.get(uid, {})
    unit_name = u_info.get("unitName") or uid or "基本"
    subject_name = u_info.get("subjectName") or sid or "教科"
    category = u_info.get("category") or ""
    prefix = safe_prefix(q, unit_name, subject_name)

    q_type = q.get("type")
    if q_type == "○×":
        hint = build_tf_hint(q, unit_name)
    elif category == "数学" or sid.startswith("math"):
        hint = build_math_hint(q, unit_name)
    elif category == "英語" or sid in ("eigo_c1", "eigo_c2", "ronri_e1", "ronri_e2"):
        hint = build_english_hint(q, unit_name)
    else:
        hint = build_general_hint(q, unit_name, subject_name)

    # 単元名プレフィックスがリーク源になっている場合は安全なプレフィックスへ差し替える
    if has_answer_leak(q, hint) is not None and hint.startswith(f"【{unit_name}】"):
        hint = prefix + hint[len(f"【{unit_name}】"):]

    # 最終セーフティネット：万一リークが検出された場合は単元/教科レベルの安全なヒントへフォールバック
    leak = has_answer_leak(q, hint)
    if leak is not None:
        if q_type == "○×":
            hint = f"{prefix}定義・条件・例外事項に照らし合わせて文意の整合性を確認しよう。"
        else:
            hint = f"{prefix}重要事項を思い出し、問題文の条件に合う答えを導こう。"
        leak2 = has_answer_leak(q, hint)
        if leak2 is not None:
            hint = "問題文の条件を整理し、基本事項を手がかりに考えよう。"
            assert has_answer_leak(q, hint) is None, f"Unresolved leak for {q.get('id')}: {leak2}"

    return hint


def process_all_question_files(write: bool = True) -> dict:
    """全24個の data/questions*.json ファイルを処理してヒントを付与・監査する。"""
    _, units_by_id = load_subject_unit_map()
    files = sorted(DATA_DIR.glob("questions*.json"))
    if len(files) != 24:
        raise RuntimeError(f"Expected 24 questions*.json files, found {len(files)}")

    total_questions = 0
    leaks: list[tuple[str, str, str]] = []
    mutations: list[str] = []
    type_counts: Counter = Counter()

    for path in files:
        raw_bytes = path.read_bytes()
        if raw_bytes.startswith(b"\xef\xbb\xbf"):
            raise RuntimeError(f"BOM detected in {path.name}")
        data = json.loads(raw_bytes.decode("utf-8"))
        questions = data.get("questions", [])

        for q in questions:
            # 既存フィールドの不変性検証用にスナップショット保持
            before_non_hint = {k: v for k, v in q.items() if k != "hint"}
            hint = generate_hint_for_question(q, units_by_id)
            leak = has_answer_leak(q, hint)
            if leak is not None:
                leaks.append((path.name, q.get("id", "?"), leak))

            q["hint"] = hint
            after_non_hint = {k: v for k, v in q.items() if k != "hint"}
            if before_non_hint != after_non_hint:
                mutations.append(q.get("id", "?"))

            total_questions += 1
            type_counts[q.get("type", "?")] += 1

        if write:
            out_text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
            path.write_text(out_text, encoding="utf-8")
            # 書き込み後UTF-8 BOM無しを再確認
            if path.read_bytes().startswith(b"\xef\xbb\xbf"):
                raise RuntimeError(f"BOM written to {path.name}")

    return {
        "files": len(files),
        "total_questions": total_questions,
        "type_counts": dict(type_counts),
        "leaks": leaks,
        "mutations": mutations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="全問題JSONへのヒント付与・監査")
    parser.add_argument("--check", action="store_true", help="ファイルを書き換えずに生成・監査のみ実行")
    args = parser.parse_args()

    result = process_all_question_files(write=not args.check)
    print(f"Files processed: {result['files']}")
    print(f"Total questions: {result['total_questions']}")
    print(f"Type breakdown : {result['type_counts']}")
    print(f"Leaks detected : {len(result['leaks'])}")
    print(f"Field mutations: {len(result['mutations'])}")

    if result["leaks"]:
        for fname, qid, reason in result["leaks"][:20]:
            print(f"  LEAK {fname} [{qid}]: {reason}", file=sys.stderr)
        return 1
    if result["mutations"]:
        print(f"  MUTATIONS: {result['mutations'][:10]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
