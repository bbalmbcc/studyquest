#!/usr/bin/env python3
"""
Manabits Reference Tab Chemistry Extension (`generators/ref_chemistry_ext.py`)

大学受験「化学基礎」完全攻略ガイドをもとに、既存の化学6項目（`chem-*`）と重複しない
12個の拡張まとめ項目（`chem-ext-*`）の仕様および検証機能（`--check`）を提供する。

Usage:
    python -m py_compile generators/ref_chemistry_ext.py
    python generators/ref_chemistry_ext.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from generators.build_references import (  # noqa: E402
    CATEGORIES,
    DATA_DIR,
    MIN_QUESTION_IDS_PER_ITEM,
    OUTPUT_PATH,
    RAW_NOTATION_PATTERNS,
    _iter_text_fields,
    build_reference_specs,
    load_all_questions,
    select_matching_question_ids,
    validate_references,
)

SUPP_CHEM_PATH = DATA_DIR / "ref_supp_chemistry.json"

EXPECTED_SPEC_KEYS = (
    "id",
    "category",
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


def get_chemistry_extension_specs() -> list[dict[str, Any]]:
    """既存の `chem-*` 6項目と重複しない化学基礎拡張まとめ項目仕様リストを返す。"""
    return [
        # 1. 物質の分類・7分離法と蒸留装置の5ルール
        {
            "id": "chem-ext-separation",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の構成・分離と精製",
            "title": "物質の分類・7つの分離法と蒸留装置の5ルール",
            "subtitle": "純物質と混合物の区別、分離原理、実験操作の注意点（新課程「凝華」対応）",
            "summary": "物質は1種類の成分からなる純物質（単体・化合物）と2種類以上が混ざった混合物に分けられる。混合物から目的成分を取り出す7つの分離法は「利用する性質の違い（原理）と具体例」をセットで覚え、入試最頻出の蒸留装置は5つの操作ルールの理由まで押さえる。",
            "formulas": [
                {
                    "label": "ろ過・蒸留・分留",
                    "expr": "ろ過＝液体と不溶固体の分離（砂と食塩水）／ 蒸留＝溶液から液体だけ気化・冷却（海水から純水）／ 分留＝沸点の差で複数液体を分離（原油・液体空気）",
                },
                {
                    "label": "再結晶・抽出・昇華・クロマト",
                    "expr": "再結晶＝溶解度の温度差（KNO₃の精製）／ 抽出＝特定溶媒への溶けやすさ（茶葉の色素・ヨウ素のヘキサン抽出）／ 昇華法＝昇華と凝華（I₂・ナフタレン）／ クロマトグラフィー＝吸着力の差",
                },
                {
                    "label": "蒸留装置の5ルール",
                    "expr": "①液量はフラスコ半分以下（ふきこぼれ防止） ②沸騰石は加熱前の冷液（突沸防止） ③温度計球部は枝の付け根 ④冷却水は下から上へ満水 ⑤受け器を密閉しない",
                },
                {
                    "label": "新課程用語・法則名の併記",
                    "expr": "固体→気体のみ「昇華」、気体→固体は「凝華」／ 定比例(一定組成)・倍数比例(倍数組成)・気体反応(反応体積比)の法則",
                },
            ],
            "steps": [
                "「単体か化合物か（元素が1種か2種以上か）」を問う問題では、金属の合金（黄銅・青銅）や空気・塩酸が「混合物」である点に注意する。",
                "分離法を選ぶ際は、粒子の大きさ（ろ過）、沸点の差（蒸留・分留）、溶解度の温度差（再結晶）、溶媒への溶けやすさ（抽出）、吸着力の差（クロマトグラフィー）を瞬時に照合する。",
                "蒸留装置図の正誤問題では、温度計の球部が液面に浸っていないか、冷却水が上から下へ逆流していないか、受け器にゴム栓で密閉していないかの3点を真っ先に点検する。",
            ],
            "example": {
                "problem": "海水から純粋な水を得る蒸留実験で、①加熱途中に沸騰石の入れ忘れに気づいたときの対処と、②冷却水を下口から上口へ流す理由を答えよ。",
                "solution": "①高温の液体に沸騰石を入れると急激に突沸して危険なため、一度火を止めて十分冷ましてから沸騰石を加える。②下から上へ流すことで冷却器内を常に冷却水で満たし、気体を効率よく冷却できるため。",
            },
            "tips": "沸騰石は「沸点を下げる薬品」ではなく、細孔から気泡の核を出して突沸を防ぐ道具。また単蒸留では揮発しやすい成分が先に多く出るが、完全に1成分だけに分かれるわけではない。",
            "keywords": ["純物質", "混合物", "ろ過", "蒸留", "分留", "再結晶", "抽出", "昇華法", "凝華", "クロマトグラフィー", "沸騰石"],
            "question_ids": [
                "kagaku-001",
                "kagaku-003",
                "kagaku-004",
                "kagaku-005",
                "kagaku-006",
                "kagaku-007",
                "bk-kagaku-0025",
                "bk-kagaku-0026",
                "bk-kagaku-0027",
                "bk-kagaku-0030",
                "sc-kagaku-004",
                "sc-kagaku-015",
            ],
        },
        # 2. 成分元素の検出（炎色反応と非金属元素）
        {
            "id": "chem-ext-element-detection",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の構成・成分元素の検出",
            "title": "元素の検出（炎色反応7色・白金線の扱いと C・H・Cl 検出）",
            "subtitle": "語呂「リアカー無きK村…」と塩素・炭素・水素の確認反応",
            "summary": "物質に含まれる金属元素は「炎色反応」の色で見分け、非金属元素の Cl・C・H は沈殿や変色反応で確認する。実験操作では、白金線を濃塩酸で洗って外炎で空焼きする理由や、Na の黄色が K の赤紫色を隠す点も頻出。",
            "formulas": [
                {
                    "label": "炎色反応の語呂と色",
                    "expr": "Li（赤・リアカー）・Na（黄・無き）・K（赤紫・K村）・Cu（青緑・動力）・Ca（橙赤・借ると）・Sr（紅・するもくれない）・Ba（黄緑・馬力）",
                },
                {
                    "label": "塩素（Cl）の検出",
                    "expr": "水溶液に硝酸銀（AgNO₃）水溶液を加える → 塩化銀（AgCl）の白色沈殿が生じる",
                },
                {
                    "label": "炭素（C）の検出",
                    "expr": "燃焼気体を石灰水（Ca(OH)₂ aq）に通じる → CO₂ により炭酸カルシウム（CaCO₃）の白色沈殿で白濁",
                },
                {
                    "label": "水素（H）の検出",
                    "expr": "燃焼で生じた液体を硫酸銅(II)無水塩（白色）に加える → 青色の硫酸銅(II)五水和物（CuSO₄·5H₂O）に変化",
                },
            ],
            "steps": [
                "炎色反応では、Cu の「青緑色」と Ba の「黄緑色」、Ca の「橙赤色」と Sr の「紅色」を対比して正確に区別する。",
                "K の赤紫色を観察する際に微量の Na の強い黄色が邪魔をするときは、青いコバルトガラスを通して Na の黄色を遮蔽する。",
                "白金線を濃塩酸で洗ってガスバーナーの外炎で空焼きするのは、付着金属を揮発しやすい塩化物にして飛ばし、塩酸自体も揮発して残らないためである（銅線は自身の青緑色が出るため不可）。",
            ],
            "example": {
                "problem": "未知の白色固体 X を炎に入れると黄緑色を示し、水溶液に希硫酸を加えると白色沈殿を生じた。また別の有機物を燃焼させたところ、白色の硫酸銅(II)無水塩が青変し、気体を石灰水に通すと白濁した。X の金属元素と有機物に含まれる元素を答えよ。",
                "solution": "炎色反応の黄緑色＋硫酸塩の白色沈殿（BaSO₄）より、X の金属元素はバリウム（Ba）。燃焼で水（CuSO₄ 無水塩が青変）と CO₂（石灰水が白濁）が生じたため、有機物には少なくとも水素（H）と炭素（C）が含まれる。",
            },
            "tips": "炎色反応で使う「外炎」は温度が高く、炎自体にほとんど色がないため微弱な炎色も観察しやすい。ストロンチウムの元素記号を St と誤記しないよう注意（正しくは Sr）。",
            "keywords": ["炎色反応", "白金線", "コバルトガラス", "外炎", "硝酸銀", "AgCl", "石灰水", "硫酸銅(II)無水塩", "元素検出"],
            "question_ids": [
                "kagaku-011",
                "kagaku-012",
                "kagaku-015",
                "kagaku-033",
                "bk-kagaku-0078",
                "bk-kagaku-0079",
                "bk-kagaku-0082",
                "bk-kagaku-0083",
                "bk-kagaku-0085",
                "bk-kagaku-0089",
                "bk-kagaku-0092",
                "bk-kagaku-0095",
            ],
        },
        # 3. 同素体（SCOP）・同位体・電子配置と周期律
        {
            "id": "chem-ext-allotrope-periodic",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の構成・原子と周期表",
            "title": "同素体（SCOP）・同位体・周期表と3つの周期律（新課程対応）",
            "subtitle": "新課程の族定義とイオン化エネルギー・電子親和力・電気陰性度の例外",
            "summary": "「同素体」は同じ元素の単体で配列が異なるため化学的性質が異なり、「同位体」は中性子数が異なるだけで化学的性質はほぼ同じである。新課程の周期表定義（2族すべてアルカリ土類金属・3〜12族遷移元素・18族貴ガス）とともに、3つの周期性と18族の例外を整理する。",
            "formulas": [
                {
                    "label": "同素体 SCOP の4元素",
                    "expr": "S（斜方・単斜 S₈、ゴム状）／ C（ダイヤモンド・黒鉛・フラーレン C₆₀）／ O（O₂・オゾン O₃）／ P（黄リン P₄・赤リン P）",
                },
                {
                    "label": "新課程の周期表分類",
                    "expr": "1族(H除く)＝アルカリ金属 ／ 2族すべて(Be・Mg含む)＝アルカリ土類金属 ／ 3〜12族(Zn含む)＝遷移元素 ／ 17族＝ハロゲン ／ 18族＝貴ガス（価電子 0）",
                },
                {
                    "label": "第一イオン化エネルギー",
                    "expr": "最外殻電子を1個奪う最小エネルギー → 右上ほど大（18族が同周期で最大）、左下ほど小（例外：Be > B、N > O）",
                },
                {
                    "label": "電子親和力と電気陰性度",
                    "expr": "電子親和力＝電子1個受取時の放出エネルギー（17族極大、18族≒0、例外：第2周期 < 第3周期）／ 電気陰性度＝F > O > Cl ≒ N（18族は空欄・Hは例外）",
                },
            ],
            "steps": [
                "同素体の保存・性質問題では、常温最安定の「斜方硫黄（塊状）」、非金属単体で唯一電気を通す「黒鉛」、猛毒・自然発火のため水中保存の「黄リン（P₄、正四面体）」を即答できるようにする。",
                "原子番号 1〜20（水兵リーベ…）と縦4族の語呂から電子配置（K殻 2・L殻 8・M殻 8・N殻 2…）を描き、第1〜第3以降のイオン化エネルギーの急増箇所から価電子数を読み取る。",
                "周期律の正誤問題では、必ず「18族（貴ガス）を含むか除くか」を確認する（第一イオン化エネルギーは18族最大、電子親和力は18族ほぼ0、電気陰性度は18族対象外）。",
            ],
            "example": {
                "problem": "次の3つの記述の正誤を判定せよ。① 2族元素のうち Be と Mg はアルカリ土類金属に含まれない。② 第2周期では原子番号が増えると第一イオン化エネルギーが常に大きくなる。③ 電子親和力は 18族の貴ガスで最大となる。",
                "solution": "① 誤（新課程では Be・Mg を含む2族すべてがアルカリ土類金属）。② 誤（Be > B、N > O のように一部逆転する例外がある）。③ 誤（18族は閉殻で極めて安定なため電子親和力はほぼ0、最大になるのは17族ハロゲン）。",
            },
            "tips": "電気陰性度の語呂「フッ、酸っぱい塩で窒息（F・O・Cl・N）」を覚えておくと、極性の向きや水素結合の判定にそのまま使える。遷移元素は最外殻電子数が1〜2個で価電子の振る舞いが似るため横にも性質が似る。",
            "keywords": ["同素体", "SCOP", "同位体", "周期表", "貴ガス", "アルカリ土類金属", "遷移元素", "イオン化エネルギー", "電子親和力", "電気陰性度"],
            "question_ids": [
                "kagaku-008",
                "kagaku-009",
                "kagaku-010",
                "kagaku-018",
                "kagaku-021",
                "kagaku-026",
                "kagaku-050",
                "kagaku-051",
                "bk-kagaku-0076",
                "bk-kagaku-0077",
                "bk-kagaku-0165",
                "bk-kagaku-0178",
            ],
        },
        # 4. 多原子イオン・組成式・配位結合と分子の形・極性
        {
            "id": "chem-ext-bonding-polarity",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の構成・化学結合と分子",
            "title": "多原子イオン・組成式・配位結合と分子の形・極性",
            "subtitle": "電気的中性の組成式、NH₄⁺/H₃O⁺の配位結合、対称性による極性判定",
            "summary": "組成式は陽イオンと陰イオンの電荷の和が0になるように組み合わせる。共有結合の一種である配位結合は、形成後は通常の共有結合と区別できない。分子の極性は「結合の極性」と「分子全体の対称性」の2段階で判断する。",
            "formulas": [
                {
                    "label": "必須の遷移金属・多原子イオン",
                    "expr": "陽：Ag⁺, Cu⁺, Zn²⁺, Cu²⁺, Fe²⁺, Fe³⁺, NH₄⁺ ／ 陰：OH⁻, NO₃⁻, HCO₃⁻, HSO₄⁻, CH₃COO⁻, CO₃²⁻, SO₄²⁻, PO₄³⁻",
                },
                {
                    "label": "電気的中性と組成式",
                    "expr": "例：Al³⁺（+3）と SO₄²⁻（−2）→ 最小公倍数 6 より Al₂(SO₄)₃（多原子イオンは括弧でくくる）",
                },
                {
                    "label": "配位結合の代表例",
                    "expr": "NH₃ + H⁺ → NH₄⁺（正四面体形）、H₂O + H⁺ → H₃O⁺（オキソニウムイオン）。形成後は全結合が等価",
                },
                {
                    "label": "分子の形と極性",
                    "expr": "無極性：直線形(CO₂, H₂, Cl₂)・正三角形(BF₃)・正四面体形(CH₄, CCl₄) ／ 極性：直線形非対称(HCl)・折れ線形(H₂O)・三角錐形(NH₃)",
                },
            ],
            "steps": [
                "典型元素の単原子イオン価数は族番号から決め（1族+1、2族+2、Al+3、16族−2、17族−1）、遷移元素と多原子イオンは価数ごと暗記して電気的中性で組成式を組む。",
                "電子式を描いて中心原子の周りに非共有電子対があるかを確認し、折れ線形（H₂O：非共有2対）や三角錐形（NH₃：非共有1対）を見抜く。",
                "C=O 結合や C−Cl 結合のように結合自体に極性があっても、CO₂（直線形）や CH₄・CCl₄（正四面体形）のように周囲の原子がすべて同じで対称なら打ち消し合って無極性分子になる。",
            ],
            "example": {
                "problem": "アンモニウムイオン NH₄⁺ に含まれる結合の性質、および CO₂ と H₂O の分子の形と極性の違いを説明せよ。",
                "solution": "NH₄⁺ は NH₃ の N の非共有電子対が H⁺ に提供される配位結合で生じるが、いったん形成されると4本の N−H 結合はすべて等価になる。CO₂ は直線形で2つの C=O 結合の極性が打ち消し合うため無極性分子、H₂O は O に非共有電子対が2組ある折れ線形のため極性が打ち消されず極性分子となる。",
            },
            "tips": "「NH₄⁺ の4本の N−H 結合のうち1本だけ配位結合なので他より長くて弱い」は典型的な誤り！結合形成後は完全に等価になる。また NH₄Cl のようにイオン結合と共有結合・配位結合の両方を含む化合物も頻出。",
            "keywords": ["多原子イオン", "組成式", "電気的中性", "配位結合", "オキソニウムイオン", "非共有電子対", "極性分子", "無極性分子", "分子の形"],
            "question_ids": [
                "kagaku-115",
                "kagaku-119",
                "kagaku-120",
                "kagaku-121",
                "kagaku-122",
                "kagaku-123",
                "kagaku-138",
                "kagaku-145",
                "kagaku-147",
                "kagaku-148",
                "kagaku-149",
                "kagaku-161",
            ],
        },
        # 5. 4種類の結晶の性質比較と例外
        {
            "id": "chem-ext-crystals",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "物質の構成・結晶の分類",
            "title": "4種類の結晶の性質比較と入試頻出の3大例外",
            "subtitle": "共有結合結晶・イオン結晶・金属結晶・分子結晶（黒鉛・Hg・BaSO₄・ショ糖）",
            "summary": "結晶は「共有結合結晶・イオン結晶・金属結晶・分子結晶」の4種類に分類され、構成粒子と結合の強さから融点・硬さ・電気伝導性・水溶性が決まる。原則表に加えて、黒鉛・水銀・硫酸バリウム・分子性物質の水溶液などの典型例外を押さえることが得点源になる。",
            "formulas": [
                {
                    "label": "共有結合結晶（新課程名称）",
                    "expr": "語呂「塩にシクシク」＝ C(ダイヤ・黒鉛), Si, SiO₂, SiC ／ 融点非常に高い・硬い・不溶・電気伝導なし（※黒鉛のみ電気伝導あり）",
                },
                {
                    "label": "イオン結晶",
                    "expr": "陽＋陰イオン（NaCl, CaSO₄, NaHCO₃）／ 融点やや高い・硬いが叩くと割れる（へき開）・固体は電気なし／融解液と水溶液は電気あり（※BaSO₄等は難溶）",
                },
                {
                    "label": "金属結晶",
                    "expr": "陽イオン＋自由電子（Fe, Cu, Al）／ 展性・延性・金属光沢・固体も液体も電気あり（※Hgは常温で液体）／ 組成式で表す",
                },
                {
                    "label": "分子結晶",
                    "expr": "分子＋分子間力（ドライアイス CO₂, I₂, ナフタレン, 氷）／ 融点低い・軟らかい・昇華しやすいものあり・電気なし／ 分子式で表す",
                },
            ],
            "steps": [
                "融点が極めて高く硬い非金属物質なら共有結合結晶（「塩にシクシク」の4種＋SiC）、室温で昇華する・融点が低いなら分子結晶を第一候補にする。",
                "電気伝導性の判定は「固体で通すか（金属結晶と黒鉛だけ）」「融解液や水溶液で通すか（イオン結晶、および HCl 等の極性分子で電離するもの）」の2段階で切り分ける。",
                "ドライアイス（CO₂）や氷（H₂O）の融解・昇華では「分子間の弱い引力（分子間力・水素結合）」が切れるだけで、分子内の強い共有結合（C=O・O−H）は切れない点を確認する。",
            ],
            "example": {
                "problem": "次の物質 A〜D の結晶分類と特徴を判定せよ。A：極めて硬く融点が高く水・電気を通さない。B：水溶液は電気を通すが固体は通さず叩くと割れる。C：水に溶けるが水溶液は電気を通さない。D：共有結合結晶だが電気伝導性をもつ。",
                "solution": "A＝ダイヤモンド等の共有結合結晶、B＝NaCl 等のイオン結晶（へき開あり）、C＝スクロース（ショ糖）等の極性基をもつ分子結晶（非電解質）、D＝黒鉛（グラファイト）。",
            },
            "tips": "「イオン結晶はすべて水に溶ける」は誤りで、硫酸バリウム（BaSO₄）や塩化銀（AgCl）は水に難溶。「黒鉛は非金属単体なのに電気を通す」「スクロースは水に溶けるが電離しないので電気を通さない」も2026年共通テスト頻出論点。",
            "keywords": ["共有結合結晶", "イオン結晶", "金属結晶", "分子結晶", "自由電子", "へき開", "展性", "延性", "黒鉛", "硫酸バリウム"],
            "question_ids": [
                "kagaku-114",
                "kagaku-116",
                "kagaku-128",
                "kagaku-129",
                "kagaku-130",
                "kagaku-139",
                "kagaku-154",
                "kagaku-158",
                "kagaku-159",
                "kagaku-160",
                "kagaku-162",
                "kagaku-163",
            ],
        },
        # 6. 酸・塩基の定義と強弱・塩の液性
        {
            "id": "chem-ext-acid-base-salts",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸と塩基・塩の性質",
            "title": "酸・塩基の2つの定義、強弱と価数、塩の水溶液の液性",
            "subtitle": "ブレンステッド・ローリーの両性水、強酸・強塩基少数暗記、酸性塩 NaHCO₃ の罠",
            "summary": "酸・塩基にはアレニウスの定義（水中で H⁺/OH⁻ を出す）とブレンステッド・ローリーの定義（H⁺ の授受）があり、水 H₂O は相手によって酸にも塩基にもなる。強酸・強塩基は少数だけを覚え、塩の液性は「正塩は強い方の勝ち・酸性塩は頻出例の電離 vs 加水分解」で判定する。",
            "formulas": [
                {
                    "label": "ブレンステッド・ローリーと水",
                    "expr": "NH₃ + H₂O ⇄ NH₄⁺ + OH⁻（水は H⁺ を渡すので酸）／ HCl + H₂O → H₃O⁺ + Cl⁻（水は H⁺ を受けるので塩基）",
                },
                {
                    "label": "覚えるべき強酸・強塩基",
                    "expr": "強酸：HCl, HNO₃, HBr, HI（1価）、H₂SO₄（2価）／ 強塩基：NaOH, KOH（1価）、Ca(OH)₂, Ba(OH)₂（2価、語呂「理科ばっかりするな」）",
                },
                {
                    "label": "正塩の液性（強い方が勝つ）",
                    "expr": "強酸＋強塩基(NaCl)→中性 ／ 強酸＋弱塩基(NH₄Cl, (NH₄)₂SO₄)→酸性 ／ 弱酸＋強塩基(CH₃COONa, Na₂CO₃)→塩基性",
                },
                {
                    "label": "酸性塩の液性（最重要区別）",
                    "expr": "NaHSO₄→強酸性（HSO₄⁻ が電離）／ NaHCO₃→弱塩基性（HCO₃⁻ が加水分解で OH⁻ 生成）／ NaH₂PO₄→弱酸性（Na₂HPO₄ は弱塩基性）",
                },
            ],
            "steps": [
                "酸・塩基の強弱（電離度 α ≒ 1 か小か）と価数（出せる H⁺/OH⁻ の数）を混同しない（例：3価の H₃PO₄ は弱酸、1価の HCl は強酸）。",
                "塩の化学式を見たら、まず H や OH が残っていない「正塩」か、H が残る「酸性塩」かを分類する。",
                "正塩なら元の酸と塩基を復元して強い方の液性を選び、酸性塩なら「NaHSO₄ は酸性、NaHCO₃ は酸性塩なのに弱塩基性」と即断する。",
            ],
            "example": {
                "problem": "次の4つの塩の水溶液の液性（酸性・中性・塩基性）を答えよ。① NH₄Cl、② CH₃COONa、③ NaHSO₄、④ NaHCO₃。",
                "solution": "① 強酸 HCl ＋ 弱塩基 NH₃ の正塩 → 酸性。② 弱酸 CH₃COOH ＋ 強塩基 NaOH の正塩 → 塩基性。③ 強酸 H₂SO₄ 由来で HSO₄⁻ が電離して H⁺ を出す → 酸性。④ 酸性塩だが HCO₃⁻ は電離より加水分解が勝つため → 弱塩基性。",
            },
            "tips": "「酸性塩＝水溶液も酸性」という思い込みが最大の失点源。重曹（炭酸水素ナトリウム NaHCO₃）の胃薬やベーキングパウダーが弱塩基性であることをイメージしておくと絶対忘れない。",
            "keywords": ["アレニウス", "ブレンステッド・ローリー", "強酸", "強塩基", "価数", "正塩", "酸性塩", "加水分解", "NaHCO₃", "NaHSO₄"],
            "question_ids": [
                "kagaku-075",
                "kagaku-076",
                "kagaku-079",
                "kagaku-089",
                "kagaku-090",
                "kagaku-097",
                "kagaku-099",
                "bk-kagaku-0346",
                "bk-kagaku-0347",
                "bk-kagaku-0348",
                "bk-kagaku-0362",
                "bk-kagaku-0368",
            ],
        },
        # 7. 中和滴定の器具「ト」の法則・誤差方向と滴定曲線・指示薬
        {
            "id": "chem-ext-titration-apparatus",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸と塩基・中和滴定の実験操作",
            "title": "中和滴定の器具「ト」の法則、誤差の向きと指示薬ルール",
            "subtitle": "共洗い vs 純水濡れOK、加熱乾燥の可否、共洗い忘れ誤差、滴定4曲線",
            "summary": "中和滴定の4大ガラス器具は「濃度を守りたい器具（名前に『ト』がつくホールピペット・ビュレット）＝共洗い必須」と「溶質の mol を守りたい器具（メスフラスコ・コニカルビーカー）＝純水濡れOK・共洗い厳禁」に分かれる。この区別から共洗い忘れの誤差の向きも論理的に導ける。",
            "formulas": [
                {
                    "label": "共洗い必須（「ト」の2器具）",
                    "expr": "ホールピペット・ビュレット → 使う液で共洗い（水滴で濃度が薄まるのを防ぐ）／ 加熱乾燥：不可（熱膨張で体積精度が狂う）",
                },
                {
                    "label": "共洗い厳禁（純水で濡れたままOK）",
                    "expr": "メスフラスコ（加熱乾燥不可・後から標線まで水を足す）／ コニカルビーカー（加熱乾燥可・中の溶質 mol が変わらなければよい）",
                },
                {
                    "label": "共洗い忘れの誤差の向き",
                    "expr": "ビュレット忘れ→標準液が薄まり滴下量増→未知濃度が実際より大きく算出 ／ ホールピペット忘れ→移す溶質mol減→滴下量減→実際より小さく算出",
                },
                {
                    "label": "滴定曲線と指示薬",
                    "expr": "強酸＋強塩基→両方可(無色→赤紫が見やすいフェノールフタレイン優先)／ 弱酸＋強塩基→フェノールフタレイン(8.0〜9.8)／ 強酸＋弱塩基→メチルオレンジ(3.1〜4.4)",
                },
            ],
            "steps": [
                "滴定前に、ビュレット先端の空気を追い出し、目盛りはメニスカス（液面のくぼみ）の最下端を目線と水平にして最小目盛りの 1/10 まで読む（NaOH aq は CO₂ 吸収防止でビュレット側に入れる）。",
                "コニカルビーカー内の試料に純水を加えて薄めても、中にある溶質の mol は変わらないため中和に必要な滴下量は変化しない。",
                "複数回の滴定値から平均を出すとき、1回だけ大きく外れた測定値は除外し、残りの有効データの平均をとる（最初の1回は目安として除外することが多い）。",
            ],
            "example": {
                "problem": "未知濃度の酢酸水溶液をホールピペットでコニカルビーカーに量り取り、ビュレットに入れた既知濃度の NaOH 水溶液で滴定する際、①適切な指示薬と②ビュレットを純水で洗ったまま共洗いせずに使った場合の計算濃度の誤差（大・小・変化なし）を答えよ。",
                "solution": "① 弱酸（酢酸）＋強塩基（NaOH）なので中和点は塩基性側となり、フェノールフタレイン（変色域 8.0〜9.8）を選ぶ。② ビュレット内の NaOH 水溶液が水で薄まって滴下量が増加するため、計算される酢酸濃度は実際の値より大きくなる。",
            },
            "tips": "「弱酸＋弱塩基」は中和点付近で急激な pH ジャンプが起きないため、一般的な指示薬では終点を判定できない（滴定に不向き）。またフェノールフタレインは酸性・中性で無色、塩基性で赤色（赤紫色）。",
            "keywords": ["共洗い", "ホールピペット", "ビュレット", "メスフラスコ", "コニカルビーカー", "メニスカス", "フェノールフタレイン", "メチルオレンジ", "実験誤差"],
            "question_ids": [
                "kagaku-080",
                "kagaku-081",
                "kagaku-107",
                "kagaku-108",
                "kagaku-109",
                "bk-kagaku-0353",
                "bk-kagaku-0354",
                "bk-kagaku-0359",
                "bk-kagaku-0366",
                "bk-kagaku-0370",
                "bk-kagaku-0378",
                "sc-kagaku-064",
            ],
        },
        # 8. 酸化数の2大例外・4ステップ半反応式と硫酸酸性の理由
        {
            "id": "chem-ext-redox-equations",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸化還元反応・半反応式",
            "title": "酸化数の2大例外、4ステップ半反応式と「硫酸酸性」の理由",
            "subtitle": "変化前後だけ覚えて機械的に式を作る手順、両性物質 H₂O₂/SO₂、酸化還元滴定の酸選び",
            "summary": "酸化数には H₂O₂ の O＝−1、金属水素化物（NaH 等）の H＝−1 という2大例外がある。長い半反応式は丸暗記せず「反応前後の物質」だけ覚えて4ステップで組み立てる。過マンガン酸カリウム滴定では塩酸や硝酸ではなく非酸化性の希硫酸を使う理由も記述頻出。",
            "formulas": [
                {
                    "label": "酸化数の2大例外",
                    "expr": "①過酸化水素 H₂O₂ 中の O は −1（H は +1）／ ②金属の水素化物（NaH, CaH₂）中の H は −1（金属は +1, +2）※ OF₂ の O は +2",
                },
                {
                    "label": "半反応式4ステップ",
                    "expr": "① O・H 以外の原子数を合わせる → ② O を H₂O で合わせる → ③ H を H⁺ で合わせる → ④ 左右の電荷を e⁻ で合わせる",
                },
                {
                    "label": "主要酸化剤・還元剤の前後",
                    "expr": "酸化剤：MnO₄⁻→Mn²⁺(5e⁻), Cr₂O₇²⁻→2Cr³⁺(6e⁻), 濃HNO₃→NO₂(1e⁻), 希HNO₃→NO(3e⁻), 熱濃H₂SO₄→SO₂(2e⁻) ／ 還元剤：(COOH)₂→2CO₂(2e⁻), Fe²⁺→Fe³⁺(1e⁻), 2I⁻→I₂(2e⁻), 2S₂O₃²⁻→S₄O₆²⁻(2e⁻)",
                },
                {
                    "label": "両性物質 H₂O₂ と SO₂",
                    "expr": "H₂O₂：酸化剤→2H₂O(2e⁻) / 還元剤(KMnO₄相手)→O₂(2e⁻) ／ SO₂：還元剤→SO₄²⁻(2e⁻) / 酸化剤(H₂S相手)→S(4e⁻)",
                },
            ],
            "steps": [
                "半反応式を作ったら、酸化剤なら左辺に e⁻、還元剤なら右辺に e⁻ があること、さらに e⁻ の係数が「変化した酸化数の合計」と一致することを検算する（例：Cr₂O₇²⁻→2Cr³⁺ は +6→+3 が2個なので 6e⁻）。",
                "KMnO₄ 滴定で「なぜ塩酸や硝酸ではなく希硫酸で酸性にするか」が問われたら、①中性・弱塩基性だと褐色沈殿 MnO₂ が生じる、②HCl は Cl⁻ が酸化されて Cl₂ を生じ滴定液を余分に消費する、③HNO₃ は自身が酸化剤として試料を酸化する、と答える。",
                "化学反応式が酸化還元反応かどうか迷ったら、各原子の酸化数を書き出し、変化が1つもなければ中和や沈殿など非酸化還元反応と判定する。",
            ],
            "example": {
                "problem": "酸性条件下で二クロム酸イオン Cr₂O₇²⁻ がクロム(III)イオン Cr³⁺ に変化する半反応式を4ステップで導き、さらに KMnO₄ 滴定で塩酸（HCl）が使えない理由を説明せよ。",
                "solution": "① Cr の数を合わせて Cr₂O₇²⁻ → 2Cr³⁺。② O を H₂O で合わせ右辺に +7H₂O。③ H を H⁺ で合わせ左辺に +14H⁺。④ 電荷は左辺 +12・右辺 +6 なので左辺に +6e⁻ を加え Cr₂O₇²⁻ + 14H⁺ + 6e⁻ → 2Cr³⁺ + 7H₂O。また KMnO₄ 滴定で HCl を使うと、Cl⁻ が MnO₄⁻ に酸化されて Cl₂ になり滴定誤差が出るため使用できない。",
            },
            "tips": "KMnO₄ は赤紫色の MnO₄⁻ がほぼ無色の Mn²⁺（極薄い淡桃色）に変わるため、終点は赤紫色が消えずに残る瞬間で分かり、指示薬が不要になる。またシュウ酸との滴定では生成する Mn²⁺ が触媒となる自触媒反応のため、60℃程度に温めると反応が速くなる。",
            "keywords": ["酸化数", "過酸化水素", "水素化ナトリウム", "半反応式", "硫酸酸性", "KMnO₄", "Cr₂O₇²⁻", "二酸化硫黄", "指示薬不要"],
            "question_ids": [
                "kagaku-082",
                "kagaku-083",
                "kagaku-084",
                "kagaku-085",
                "kagaku-086",
                "kagaku-093",
                "kagaku-100",
                "bk-kagaku-0424",
                "bk-kagaku-0428",
                "bk-kagaku-0433",
                "bk-kagaku-0439",
                "sc-kagaku-072",
            ],
        },
        # 9. 金属のイオン化傾向・不動態・王水とダニエル電池
        {
            "id": "chem-ext-ionization-daniell",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "酸化還元反応・電池と金属",
            "title": "金属のイオン化傾向・不動態・王水とダニエル電池",
            "subtitle": "イオン化列17元素の反応境界、3大例外、新課程明示のダニエル電池5チェック",
            "summary": "金属のイオン化傾向は「陽イオンへのなりやすさ（酸化されやすさ）」を表し、水・酸との反応や金属樹の析出、トタン・ブリキの防食、さらに新課程で明示されたダニエル電池の仕組みを統一的に支配する。Pb の難溶被膜・不動態・王水の3大例外も必出。",
            "formulas": [
                {
                    "label": "イオン化列17元素（語呂）",
                    "expr": "K > Ca > Na > Mg > Al > Zn > Fe > Ni > Sn > Pb > (H₂) > Cu > Hg > Ag > Pt > Au（「リッチに貸そうかな…」Li は最左、K→Ca・Al→Zn の順に注意）",
                },
                {
                    "label": "水・酸との反応の切れ目",
                    "expr": "K〜Na＝冷水と反応 ／ Mg＝熱水・水蒸気 ／ Al〜Fe＝高温水蒸気 ／ (H₂)より左＝希酸で H₂ 発生（※Pb は除く）／ Cu〜Ag＝酸化力ある酸のみ溶ける",
                },
                {
                    "label": "3大例外（Pb・不動態・王水）",
                    "expr": "① Pb＋HCl/希H₂SO₄＝表面に難溶性 PbCl₂/PbSO₄ 被膜で停止 ②不動態(濃硝酸)＝Fe, Ni, Al, Cr, Co（「手にある黒いコーラ」）③王水＝濃硝酸：濃塩酸＝1：3 で Au, Pt を溶解",
                },
                {
                    "label": "ダニエル電池（起電力 1.1 V）",
                    "expr": "(−)Zn | ZnSO₄ aq | 素焼き板 | CuSO₄ aq | Cu(+) ／ 負極(酸化)：Zn → Zn²⁺ + 2e⁻（質量減）／ 正極(還元)：Cu²⁺ + 2e⁻ → Cu（質量増）",
                },
            ],
            "steps": [
                "2種の金属を比較する問題では「単体として溶けやすい＝イオン化傾向が大きい＝電池の負極になる＝相手の陽イオンを還元して析出させる」とつなげて判定する。",
                "ダニエル電池のイオン移動は電荷の偏りを解消する向きで覚える：負極では Zn²⁺ が増えるため素焼き板を Zn²⁺ が負極→正極へ、SO₄²⁻ が正極→負極へ移動する。",
                "電池を長持ちさせ起電力をわずかに高めるには、負極側（ZnSO₄）を低濃度、正極側（CuSO₄）を高濃度にする。",
            ],
            "example": {
                "problem": "ダニエル電池を長時間放電させたとき、①負極と正極の質量変化、②導線中の電子の流れの向き、③素焼き板を通る Zn²⁺ と SO₄²⁻ の移動方向をそれぞれ答えよ。",
                "solution": "① 負極は Zn が溶けて質量が減少し、正極は Cu が析出して質量が増加する。② 電子は負極（Zn）から導線を通って正極（Cu）へ流れる。③ 素焼き板を通して Zn²⁺ は負極→正極へ、SO₄²⁻ は正極→負極へ移動する。",
            },
            "tips": "「トタン（鉄に Zn めっき）」は傷つくとイオン化傾向の大きい Zn が先に溶けて鉄を守る。「ブリキ（鉄に Sn めっき）」は傷つくと鉄の方が先に溶けてさびが速く進む。両性金属（Al, Zn, Sn, Pb）は酸だけでなく強塩基にも溶けて H₂ を発生する。",
            "keywords": ["イオン化傾向", "イオン化列", "不動態", "王水", "両性金属", "ダニエル電池", "素焼き板", "負極", "正極", "トタン", "ブリキ"],
            "question_ids": [
                "kagaku-091",
                "kagaku-092",
                "kagaku-094",
                "kagaku-101",
                "kagaku-102",
                "kagaku-105",
                "kagaku-112",
                "bk-kagaku-0416",
                "bk-kagaku-0417",
                "bk-kagaku-0420",
                "bk-kagaku-0442",
                "sc-kagaku-076",
            ],
        },
        # 10. 5大計算①②：mol単位約分（次元解析）と「溶液1 L仮定」濃度換算・混合保存則
        {
            "id": "chem-ext-calc-mol-conc",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "5大計算テクニック①②",
            "title": "mol 単位約分（次元解析）と「溶液 1 L 仮定」の濃度換算・混合",
            "subtitle": "22.4 L/mol の条件罠を回避し、質量%⇔mol/L を公式暗記なしで3ステップ変換",
            "summary": "mol 計算で掛け算か割り算か迷わないコツは、数値の横に単位を書いて約分する次元解析である。また、質量パーセント濃度と密度からモル濃度を求める変換は「溶液がちょうど 1 L（= 1000 cm³）あると仮定する」だけで、100 や 1000 の掛け間違いを完全に防げる。",
            "formulas": [
                {
                    "label": "単位約分（次元解析）",
                    "expr": "g ÷ (g/mol) = mol ／ mol × (個/mol) = 個 ／ mol × (L/mol) = L（欲しい単位だけが残るように組む）",
                },
                {
                    "label": "22.4 L/mol の適用条件",
                    "expr": "0℃・1.013×10⁵ Pa の「気体」限定（水 H₂O や固体・液体には絶対に使えない！）",
                },
                {
                    "label": "「溶液 1 L 仮定」の3ステップ",
                    "expr": "① 溶液 1 L(= 1000 cm³) の質量 = 1000 × 密度 d [g] → ② 溶質質量 = (1000d) × (w/100) [g] → ③ 溶質 mol = 溶質質量 ÷ M ＝そのまま mol/L",
                },
                {
                    "label": "希釈・混合の保存則",
                    "expr": "希釈：c₁V₁ = c₂V₂ ／ 混合：溶質 mol の和 (c₁V₁ + c₂V₂) ÷ 混合後の全体積 (V₁ + V₂)",
                },
            ],
            "steps": [
                "体積が 22.4 L/mol で変換できるか判断する前に、問題文の温度・圧力（0℃・1.013×10⁵ Pa）と状態（気体かどうか）を必ず確認する。",
                "質量パーセント濃度の問題では「水 100 g（溶媒）」か「水溶液 100 g（溶液全体）」かに下線を引き、分母は必ず溶液全体（溶質＋溶媒）にする。",
                "mol/L から質量%へ逆変換するときも「溶液 1 L」と仮定し、①溶液質量 (1000d) と ②溶質質量 (c×M) を求めて (②÷①)×100 で一発計算する。",
            ],
            "example": {
                "problem": "密度 1.20 g/cm³、質量パーセント濃度 36.5% の濃塩酸（HCl 分子量 36.5）のモル濃度を「溶液 1 L 仮定法」で求め、さらにこれを薄めて 0.60 mol/L の希塩酸 500 mL を作るのに必要な濃塩酸の体積を求めよ。",
                "solution": "溶液 1 L (= 1000 cm³) の質量 = 1000 × 1.20 = 1200 g。中の HCl 質量 = 1200 × 0.365 = 438 g。HCl の物質量 = 438 ÷ 36.5 = 12.0 mol なので濃度は 12.0 mol/L。希釈保存則より 12.0 × V = 0.60 × 500 ⇒ V = 25 mL。",
            },
            "tips": "「1 mol とは 6.0×10²³ 個をまとめた 1 ダース（1パック）」と捉えると直感的に迷わない。また水和物（CuSO₄·5H₂O 式量 250）を溶かしたときは結晶水分の質量も式量に含めて溶質 mol を出すが、水溶液中の CuSO₄ 濃度は無水物換算で同じ mol になる。",
            "keywords": ["次元解析", "単位約分", "22.4 L/mol", "溶液1L仮定", "質量パーセント濃度", "モル濃度", "密度", "希釈", "混合"],
            "question_ids": [
                "kagaku-059",
                "kagaku-060",
                "kagaku-061",
                "kagaku-063",
                "kagaku-064",
                "kagaku-072",
                "bk-kagaku-0256",
                "bk-kagaku-0257",
                "bk-kagaku-0260",
                "bk-kagaku-0261",
                "sc-kagaku-042",
                "sc-kagaku-045",
            ],
        },
        # 11. 5大計算③④：量的関係応用4パターンと過不足「組数判定・3行表」
        {
            "id": "chem-ext-calc-stoich-excess",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "5大計算テクニック③④",
            "title": "量的関係4パターンと過不足「組数判定（mol ÷ 係数）・3行表」",
            "subtitle": "混合物連立・2段階中間体帳簿・限界反応物の見抜き方と質量保存検算",
            "summary": "化学反応式の応用計算は「①ビーカー図で全数値を mol 化」「②混合物の x, y 連立」「③2段階反応の中間体帳簿」「④酸化還元の e⁻ 保存」の4パターンに整理できる。2物質の両方の量が決まっている過不足問題では、「手持ち mol ÷ 係数（組数）」が最小のものが限界反応物になる。",
            "formulas": [
                {
                    "label": "量的関係応用4パターン",
                    "expr": "①図示＆全 mol 変換 ／ ②混合物は各成分を x, y で置き連立 ／ ③連続反応は中間体「生成総量 − 第2段階消費量」／ ④酸化還元は a·c·V = b·c'·V'",
                },
                {
                    "label": "過不足の限界反応物判定",
                    "expr": "各反応物の「組数 ＝ 手持ち mol ÷ 化学反応式の係数」を計算 → 組数が最小の物質が先に完全に尽きる",
                },
                {
                    "label": "3行表の絶対ルール",
                    "expr": "反応前 / 変化量 / 反応後 の3行を書き、「反応式の係数比」を使うのは真ん中の行（変化量）だけ！",
                },
                {
                    "label": "燃焼後の常温・吸収の罠",
                    "expr": "常温（25℃等）へ戻すと H₂O は液体になり気体体積から除外 ／ NaOH aq に通すと酸性の CO₂ だけが吸収される",
                },
            ],
            "steps": [
                "係数が合わせにくい反応式は、最も複雑な式の係数を 1 とする目算法か、係数 a, b, c… を置いて原子数の連立方程式を解く未定係数法を使う。",
                "2つの反応物の量が与えられたら「最初の質量や mol が小さい方」ではなく、必ず「手持ち mol ÷ 係数」の組数が小さい方を限界反応物と判定する。",
                "閉じた系での反応前後では総質量（反応前の合計 g ＝ 反応後の合計 g）が必ず保存されるため、3行表完成後に質量保存で検算する。",
            ],
            "example": {
                "problem": "メタン CH₄ とプロパン C₃H₈ の混合気体 1.0 L を完全燃焼させたところ CO₂ が 2.2 L 生成した（同温・同圧）。また別実験で N₂ 2.0 mol と H₂ 4.5 mol を反応させると NH₃ は何 mol でき、何が何 mol 余るか。",
                "solution": "前半：CH₄ を x L、C₃H₈ を y L とすると x + y = 1.0、生成 CO₂ より x + 3y = 2.2 ⇒ y = 0.60 L (C₃H₈)、x = 0.40 L (CH₄)。後半：N₂ + 3H₂ → 2NH₃ で組数は N₂ が 2.0÷1=2.0 組、H₂ が 4.5÷3=1.5 組なので H₂ が限界反応物。変化量は N₂ −1.5、H₂ −4.5、NH₃ +3.0 より、NH₃ が 3.0 mol 生成し N₂ が 0.5 mol 余る。",
            },
            "tips": "「反応式の係数比 ＝ 質量の比」と勘違いさせる正誤問題が定番のひっかけ（正しくは mol 比・同温同圧気体の体積比）。また連続反応では第1段階でできた生成物をそのまま最終残量にしないよう注意。",
            "keywords": ["量的関係", "未定係数法", "混合気体", "連立方程式", "2段階反応", "過不足", "限界反応物", "組数", "3行表"],
            "question_ids": [
                "kagaku-065",
                "kagaku-074",
                "bk-kagaku-0266",
                "bk-kagaku-0270",
                "bk-kagaku-0293",
                "bk-kagaku-0305",
                "bk-kagaku-0306",
                "bk-kagaku-0311",
                "bk-kagaku-0314",
                "bk-kagaku-0321",
                "bk-kagaku-0323",
                "bk-kagaku-0331",
            ],
        },
        # 12. 5大計算⑤：中和応用（10倍希釈・過不足pH・逆滴定）と10大ミス撲滅チェック
        {
            "id": "chem-ext-calc-neutralization-app",
            "category": "chemistry",
            "subjectName": "化学基礎",
            "unitName": "5大計算テクニック⑤",
            "title": "中和応用（食酢10倍希釈・過不足 pH・逆滴定）とミス撲滅10チェック",
            "subtitle": "倍率換算の掛け忘れ防止、混合後全体積での除算、NH₃/CO₂ 逆滴定の1本立式",
            "summary": "中和の応用問題は「酸が出す H⁺ の mol ＝ 塩基が出す OH⁻ の mol」の1本に集約される。食酢滴定では希釈倍率（10倍）と上澄み倍率の掛け忘れ、過不足のある中和後の pH 計算では「混合後の全体積」で割り忘れるミスを防ぐことが高得点の決め手になる。",
            "formulas": [
                {
                    "label": "食酢の10倍希釈滴定",
                    "expr": "①薄めた食酢の濃度 c_薄 を ac_薄V = bc'V' で算出 → ②元の食酢の濃度 c_元 = c_薄 × 10 → ③溶液 1 L 仮定で質量%変換",
                },
                {
                    "label": "過不足のある中和後の pH",
                    "expr": "残存イオン mol = |H⁺ mol − OH⁻ mol| → 混合後の「全体積(L)」で割る → 塩基余りは K_w = [H⁺][OH⁻] = 1.0×10⁻¹⁴ で [H⁺] へ変換",
                },
                {
                    "label": "逆滴定の1本イコール立式",
                    "expr": "NH₃ 吸収：硫酸の H⁺ mol = NH₃ の OH⁻(1価) + NaOH の OH⁻ ／ CO₂ 吸収：CO₂(2価)の H⁺ + 塩酸の H⁺ = Ba(OH)₂(2価)の OH⁻",
                },
                {
                    "label": "逆滴定の指示薬と上澄み倍率",
                    "expr": "NH₃＋H₂SO₄ の余りを NaOH で滴定 → 塩 (NH₄)₂SO₄ が弱酸性のため指示薬はメチルオレンジ ／ 100 mL 中 20 mL 滴定なら ×5 倍で全量へ換算",
                },
            ],
            "steps": [
                "過不足のある混合後の pH では、まず L 変換して H⁺ と OH⁻ の mol をそれぞれ出し、差の mol を必ず「V₁ + V₂（混合後の全体積）」で割る。",
                "弱酸 HA の電離度 α を pH から求めるときは、10⁻ⁿ = [H⁺] = a·c·α に代入して逆算する（pH 3.0・c = 0.10 mol/L の1価弱酸なら α = 0.010）。",
                "解答直前に「ミス撲滅チェック」：①22.4を液体に使っていないか ②mL→L変換 ③価数(H₂SO₄, Ba(OH)₂, CO₂は2価) ④希釈・分取倍率 ⑤混合後全体積 ⑥NaHCO₃は弱塩基性 を必ず見直す。",
            ],
            "example": {
                "problem": "発生させた NH₃ を 0.10 mol/L の H₂SO₄ 50 mL にすべて吸収させ、残った硫酸を 0.10 mol/L の NaOH 水溶液で滴定したところ 30 mL 要した。NH₃ の物質量とこの滴定で選ぶべき指示薬を答えよ。",
                "solution": "「H₂SO₄ の H⁺ ＝ NH₃ の受け取る H⁺ ＋ NaOH の OH⁻」より、2 × 0.10 × (50/1000) = 1 × n(NH₃) + 1 × 0.10 × (30/1000) ⇒ 0.010 = n(NH₃) + 0.0030 ⇒ n(NH₃) = 0.0070 mol。中和点には (NH₄)₂SO₄ が存在して弱酸性になるため、指示薬はメチルオレンジを選ぶ。",
            },
            "tips": "市販の食酢（約 0.7〜0.8 mol/L）を原液のまま滴定すると 50 mL ビュレットに入りきらないため10倍に薄める。また逆滴定で CO₂ を Ba(OH)₂ に吸収させる問題では、CO₂ が水に溶けて2価の炭酸 H₂CO₃ として働くため「価数 2」を掛け忘れないこと。",
            "keywords": ["食酢滴定", "希釈倍率", "過不足pH", "混合後の全体積", "電離度", "逆滴定", "上澄み液", "メチルオレンジ", "計算ミス対策"],
            "question_ids": [
                "bk-kagaku-0375",
                "bk-kagaku-0382",
                "bk-kagaku-0384",
                "bk-kagaku-0388",
                "bk-kagaku-0389",
                "bk-kagaku-0392",
                "bk-kagaku-0395",
                "bk-kagaku-0402",
                "bk-kagaku-0404",
                "bk-kagaku-0405",
                "sc-kagaku-058",
                "sc-kagaku-063",
            ],
        },
    ]


def _load_extra_questions() -> tuple[list[dict[str, Any]], set[str]]:
    """必要時のみ存在する補足化学問題ファイル (`data/ref_supp_chemistry.json`) を読み込む。"""
    if not SUPP_CHEM_PATH.exists():
        return [], set()
    data = json.loads(SUPP_CHEM_PATH.read_text(encoding="utf-8"))
    qs = data.get("questions", [])
    ids = {q["id"] for q in qs if isinstance(q, dict) and isinstance(q.get("id"), str) and q["id"]}
    return qs, ids


def build_chemistry_extension_items(
    all_questions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """仕様リストから questionIds を解決済みの化学基礎拡張まとめ項目辞書リストを生成する。"""
    if all_questions is None:
        base_qs, _ = load_all_questions()
        extra_qs, _ = _load_extra_questions()
        all_questions = base_qs + extra_qs

    items: list[dict[str, Any]] = []
    for spec in get_chemistry_extension_specs():
        item = {k: v for k, v in spec.items() if k not in ("match", "query", "question_ids")}
        if "question_ids" in spec and spec["question_ids"] is not None:
            item["questionIds"] = list(spec["question_ids"])
        else:
            m = spec.get("match") or spec.get("query") or {}
            subject_ids = set(m.get("subjectIds") or m.get("subject_ids") or ())
            raw_units = m.get("unitIds") or m.get("unit_ids")
            unit_ids = set(raw_units) if raw_units else None
            item["questionIds"] = select_matching_question_ids(
                all_questions,
                subject_ids=subject_ids,
                unit_ids=unit_ids,
                include_regex=m.get("include") or m.get("include_regex") or "",
                exclude_regex=m.get("exclude") or m.get("exclude_regex"),
                limit=int(m.get("limit", 12)),
            )
        items.append(item)
    return items


def _check_font_safety(iid: str, field_name: str, text: str) -> list[str]:
    """豆腐（□）や表示崩れの原因となる禁止文字・結合文字を検出する。"""
    errs: list[str] = []
    for ch, label in FORBIDDEN_FONT_CHARS:
        if ch in text:
            errs.append(f"{iid}.{field_name}: forbidden font char {label}")
    for pos, ch in enumerate(text):
        cp = ord(ch)
        if unicodedata.combining(ch) != 0 or 0xFE00 <= cp <= 0xFE0F:
            errs.append(f"{iid}.{field_name}: combining/variation char U+{cp:04X} at pos {pos}")
    return errs


def validate_chemistry_extension() -> tuple[list[str], list[dict[str, Any]], int]:
    """スキーマ・禁止記法・フォント安全性・非重複・問題ID実在性・結合検証を実施する。"""
    errors: list[str] = []

    # ソースファイル自身の UTF-8 BOM 無し・禁止文字チェック
    raw_bytes = Path(__file__).read_bytes()
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append("generators/ref_chemistry_ext.py must not contain UTF-8 BOM")

    specs = get_chemistry_extension_specs()
    if not specs:
        return ["get_chemistry_extension_specs() returned empty list"], [], 0

    for idx, spec in enumerate(specs):
        sid = spec.get("id", f"<index:{idx}>")
        if not isinstance(sid, str) or not sid.startswith("chem-ext-"):
            errors.append(f"spec[{idx}]: id must start with 'chem-ext-' (got {sid!r})")
        if spec.get("category") != "chemistry":
            errors.append(f"{sid}: category must be 'chemistry' (got {spec.get('category')!r})")
        for key in EXPECTED_SPEC_KEYS:
            if key not in spec:
                errors.append(f"{sid}: missing spec key {key}")
        if not ("question_ids" in spec or "query" in spec or "match" in spec):
            errors.append(f"{sid}: must specify 'question_ids' or 'query'/'match'")

    base_qs, base_valid_ids = load_all_questions()
    extra_qs, extra_valid_ids = _load_extra_questions()
    all_questions = base_qs + extra_qs
    valid_ids = base_valid_ids | extra_valid_ids
    kagaku_ids = {q["id"] for q in all_questions if q.get("subjectId") == "kagaku"}

    items = build_chemistry_extension_items(all_questions)

    # ベース仕様（build_reference_specs）との ID・タイトル非重複チェック
    base_specs = build_reference_specs()
    base_ids = {s.get("id") for s in base_specs if s.get("id")}
    base_titles = {str(s.get("title", "")).strip() for s in base_specs if s.get("title")}

    # 既存 data/references.json（chem-ext-* 除く）との非重複チェック
    existing_items: list[dict[str, Any]] = []
    existing_ids: set[str] = set()
    existing_titles: set[str] = set()
    if OUTPUT_PATH.exists():
        existing_data = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        existing_items = [
            it for it in (existing_data.get("items") or [])
            if isinstance(it, dict) and not str(it.get("id", "")).startswith("chem-ext-")
        ]
        existing_ids = {it.get("id") for it in existing_items if it.get("id")}
        existing_titles = {str(it.get("title", "")).strip() for it in existing_items if it.get("title")}

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()

    for item in items:
        iid = item.get("id", "")
        title = str(item.get("title", "")).strip()

        if iid in base_ids or iid in existing_ids:
            errors.append(f"{iid}: collides with existing reference item id")
        if iid in seen_ids:
            errors.append(f"{iid}: duplicate id in chemistry extension")
        seen_ids.add(iid)

        if title in base_titles or title in existing_titles:
            errors.append(f"{iid}: title {title!r} duplicates existing reference item")
        if title in seen_titles:
            errors.append(f"{iid}: duplicate title {title!r} in chemistry extension")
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
        if not isinstance(item.get("steps"), list) or len(item["steps"]) < 2:
            errors.append(f"{iid}: steps must have at least 2 entries")
        ex = item.get("example")
        if not isinstance(ex, dict) or not ex.get("problem") or not ex.get("solution"):
            errors.append(f"{iid}: example must have problem and solution")
        if not isinstance(item.get("keywords"), list) or not item["keywords"]:
            errors.append(f"{iid}: keywords must be non-empty")

        for field_name, text in _iter_text_fields(item):
            errors.extend(_check_font_safety(iid, field_name, text))
            for label, pat in RAW_NOTATION_PATTERNS:
                m = pat.search(text)
                if m:
                    errors.append(f"{iid}.{field_name}: forbidden {label} matched {m.group(0)!r} in {text!r}")

        qids = item.get("questionIds")
        if not isinstance(qids, list):
            errors.append(f"{iid}: questionIds must be a list")
        else:
            if len(qids) < MIN_QUESTION_IDS_PER_ITEM:
                errors.append(f"{iid}: questionIds has {len(qids)} (< {MIN_QUESTION_IDS_PER_ITEM})")
            if len(qids) != len(set(qids)):
                errors.append(f"{iid}: duplicate entries in questionIds")
            dead = [qid for qid in qids if qid not in valid_ids]
            if dead:
                errors.append(f"{iid}: dead questionIds {dead}")
            non_chem = [qid for qid in qids if qid not in kagaku_ids]
            if non_chem:
                errors.append(f"{iid}: non-kagaku questionIds {non_chem}")

    # メモリ上で既存項目と結合し build_references.validate_references() を実行（ファイルは書き換えない）
    if not extra_qs:
        if existing_items:
            combined_items = existing_items + items
        else:
            # existing data/references.json が無い場合は base_specs を解決して結合検証
            resolved_base: list[dict[str, Any]] = []
            for spec in base_specs:
                it = {k: v for k, v in spec.items() if k not in ("match", "query", "question_ids")}
                m = spec.get("match") or {}
                it["questionIds"] = select_matching_question_ids(
                    all_questions,
                    subject_ids=set(m.get("subjectIds") or ()),
                    unit_ids=set(m["unitIds"]) if m.get("unitIds") else None,
                    include_regex=m.get("include") or "",
                    exclude_regex=m.get("exclude"),
                    limit=int(m.get("limit", 12)),
                )
                resolved_base.append(it)
            combined_items = resolved_base + items

        combined_payload = {
            "version": 1,
            "categories": CATEGORIES,
            "items": combined_items,
        }
        errors.extend(validate_references(combined_payload))

    return errors, items, len(extra_qs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Chemistry Reference Tab extension specs")
    parser.add_argument("--check", action="store_true", help="Validate specs, font safety, and questionIds")
    args = parser.parse_args(argv)

    if not args.check:
        parser.print_help()
        return 0

    errors, items, supp_count = validate_chemistry_extension()
    if errors:
        print(f"[FAIL] ref_chemistry_ext validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    total_links = sum(len(it.get("questionIds", [])) for it in items)
    min_links = min((len(it.get("questionIds", [])) for it in items), default=0)
    print(
        f"[PASS] [CHECK] generators/ref_chemistry_ext.py valid: "
        f"{len(items)} items, {total_links} verified question links "
        f"(min {min_links}/item, supplemental={supp_count}, 0 dead/dup IDs, 0 raw notation/tofu hits)"
    )
    for it in items:
        print(f"  - {it['id']}: {it['title']} ({len(it['questionIds'])} links)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
