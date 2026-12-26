#!/usr/bin/env python3
"""
Manabits Reference Tab Biology & Info Module (`generators/ref_bio_info.py`)

「生物基礎」（6項目：`bio-*`）および「情報Ⅰ」（6項目：`info-*`）の
定期試験対策・大学受験／共通テスト対策向けまとめデータ仕様と検証（`--check`）を提供する。

Usage:
    python -m py_compile generators/ref_bio_info.py
    python generators/ref_bio_info.py --check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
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
    _iter_text_fields,
    build_reference_specs,
    load_all_questions,
    select_matching_question_ids,
)

DIAGRAMS_JS_PATH = REPO_ROOT / "modules" / "ref_diagrams_bio_info.js"

BIO_INFO_CATEGORIES: list[dict[str, str]] = [
    {"id": "biology", "label": "生物基礎", "icon": "生", "color": "var(--rika)"},
    {"id": "info", "label": "情報Ⅰ", "icon": "情", "color": "var(--joho)"},
]

BIO_INFO_DIAGRAM_IDS: frozenset[str] = frozenset({
    "bio-atp-metabolism",
    "bio-central-dogma",
    "bio-glucose-feedback",
    "bio-immune-pathway",
    "info-logic-half-adder",
    "info-tcpip-layers",
    "info-binary-search",
    "info-correlation-regression",
})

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

EMOJI_AND_DECOR_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2713\u2715\u2605\u2606]"
)


def get_bio_info_reference_specs() -> list[dict[str, Any]]:
    """「生物基礎」6項目（bio-*）と「情報Ⅰ」6項目（info-*）の計12項目仕様を返す。"""
    return [
        # ===================================================================
        # 生物基礎 (biology) 6項目
        # ===================================================================
        {
            "id": "bio-cell-atp",
            "category": "biology",
            "diagramId": "bio-atp-metabolism",
            "subjectName": "生物基礎",
            "unitName": "生物の特徴・エネルギーと代謝",
            "title": "細胞構造と ATP・エネルギー代謝（呼吸・光合成）",
            "subtitle": "原核・真核細胞の比較、細胞内共生説、同化・異化と ATP の仲介",
            "summary": "すべての生物は細胞を基本単位とし、原核細胞は核膜やミトコンドリア・葉緑体をもたない一方、リボソームと細胞膜は原核・真核に共通する。代謝はエネルギーを吸収して有機物を合成する同化（光合成）と、分解して放出する異化（呼吸）に分かれ、高エネルギーリン酸結合をもつ ATP がエネルギーの通貨として両者を仲介する。",
            "formulas": [
                {
                    "label": "原核細胞と真核細胞の共通点・相違点",
                    "expr": "共通：DNA・細胞膜・リボソーム・細胞質基質 ｜ 真核のみ：核膜・ミトコンドリア・葉緑体（植物）・ゴルジ体・小胞体",
                },
                {
                    "label": "細胞内共生説の根拠",
                    "expr": "ミトコンドリア（好気性細菌由来）・葉緑体（シアノバクテリア由来）は、二重膜・独自の環状 DNA・独自のリボソームを持ち分裂増殖する",
                },
                {
                    "label": "ATP の構造とエネルギー受渡し",
                    "expr": "ATP（アデニン + リボース + リン酸3個） ⇄ ADP + Pᵢ + エネルギー（高エネルギーリン酸結合の加水分解と再合成）",
                },
                {
                    "label": "光合成（同化）と呼吸（異化）",
                    "expr": "光合成（葉緑体）：6CO₂ + 12H₂O + 光エネルギー → C₆H₁₂O₆ + 6O₂ + 6H₂O ｜ 呼吸（細胞質基質・ミトコンドリア）：C₆H₁₂O₆ + 6O₂ + 6H₂O → 6CO₂ + 12H₂O + ATP",
                },
                {
                    "label": "酵素の性質（タンパク質性触媒）",
                    "expr": "基質特異性・最適温度（約40℃前後で失活に注意）・最適 pH をもち、反応前後で酵素自身は変化せず活性化エネルギーを下げる",
                },
            ],
            "steps": [
                "細胞構造の分類問題では、まず「核膜の有無（原核か真核か）」と「葉緑体・細胞壁・発達した液胞の有無（植物か動物か）」の2段階で判定する。",
                "ATP の消費・生成は、異化（呼吸）のエネルギーで ADP + Pᵢ → ATP を合成し、ATP → ADP + Pᵢ で放出したエネルギーを筋収縮・能動輸送・物質合成に使う流れで整理する。",
                "酵素反応グラフでは、温度上昇で反応速度が急落する「熱変性（失活・不可逆）」と、低温で活性が止まるだけの「一時的停止（加温で回復）」を明確に区別する。",
            ],
            "example": {
                "problem": "大腸菌・酵母菌・オオカナダモの細胞を比較したとき、①核膜をもつもの、②細胞壁をもつもの、③ミトコンドリアをもつものをそれぞれすべて選べ。",
                "solution": "大腸菌は原核生物（細菌）、酵母菌は真核の菌類、オオカナダモは真核の植物である。①核膜：酵母菌・オオカナダモ。②細胞壁：大腸菌（ペプチドグリカン）・酵母菌（キチン等）・オオカナダモ（セルロース）の3種すべて。③ミトコンドリア：酵母菌・オオカナダモ。",
            },
            "tips": "「原核細胞には細胞壁もリボソームもない」という誤文選択肢が頻出。細菌などの原核細胞も細胞壁とリボソームは持つ（無いのは核膜と膜で囲まれたミトコンドリア・葉緑体などの細胞小器官）。",
            "keywords": ["原核細胞", "真核細胞", "ミトコンドリア", "葉緑体", "細胞内共生説", "ATP", "呼吸", "光合成", "酵素", "失活"],
            "match": {
                "subjectIds": {"seibutsu"},
                "unitIds": {"seibutsu-u1"},
                "include": r"ATP|ミトコンドリア|葉緑体|呼吸|光合成|原核|真核|細胞内共生|酵素",
                "limit": 12,
            },
        },
        {
            "id": "bio-central-dogma",
            "category": "biology",
            "diagramId": "bio-central-dogma",
            "subjectName": "生物基礎",
            "unitName": "遺伝子とそのはたらき",
            "title": "DNA 複製・転写・翻訳と遺伝情報の発現（セントラルドグマ）",
            "subtitle": "塩基の相補性・半保存的複製・コドン計算・細胞周期と組織分化",
            "summary": "遺伝情報は DNA → mRNA → タンパク質 へと一方向に伝達される（セントラルドグマ）。DNA はアデニン（A）とチミン（T）、グアニン（G）とシトシン（C）が相補的に結合した二重らせん構造をとり、S期に半保存的複製される。転写では T の代わりにウラシル（U）が使われ、mRNA の3塩基（コドン）が1つのアミノ酸を指定する。",
            "formulas": [
                {
                    "label": "ヌクレオチドとシャルガフの規則",
                    "expr": "DNA 構成単位＝リン酸 + デオキシリボース + 塩基（A, T, G, C） ｜ 二本鎖では A = T, G = C（A + G = T + C = 50%）",
                },
                {
                    "label": "半保存的複製と細胞周期",
                    "expr": "間期（G₁期 → S期でDNA複製 → G₂期）→ 分裂期（M期：前期・中期・後期・終期） ｜ DNA 量 2c → 4c → 2c",
                },
                {
                    "label": "転写（核内）のルール",
                    "expr": "RNAポリメラーゼが DNA の片側（鋳型鎖）を読み取り、A→U、T→A、G→C、C→G として1本鎖 mRNA を合成（糖はリボース）",
                },
                {
                    "label": "翻訳（リボソーム）とコドン計算",
                    "expr": "mRNA の 3塩基（コドン）に tRNA のアンチコドンが結合し 1個のアミノ酸を連結 ｜ 例：アミノ酸 100個 ＝ mRNA 300塩基（終止コドン除く）",
                },
                {
                    "label": "分化と遺伝子の選択的発現",
                    "expr": "同一の受精卵に由来する体細胞はすべて同じゲノム（全遺伝情報）を持つが、細胞ごとに発現する遺伝子が異なるため形態と機能が分化する",
                },
            ],
            "steps": [
                "塩基割合の計算では、2本鎖 DNA か 1本鎖 mRNA かを先に確認する。2本鎖なら A=T・G=C が成り立つが、1本鎖 mRNA や転写鋳型鎖1本だけでは A=U とは限らない。",
                "タンパク質のアミノ酸数から DNA 塩基数を逆算するときは、「アミノ酸数 × 3 ＝ mRNA 塩基数（1本鎖）」と「DNA 二本鎖ならさらに × 2」の2段階を混同しない。",
                "細胞周期の所要時間問題では、「M期にある細胞数の割合 ＝ M期の時間 ÷ 細胞周期全体の時間」の比例式を立てる。",
            ],
            "example": {
                "problem": "ある2本鎖 DNA の全塩基のうちグアニン（G）が 22% を占めるとき、アデニン（A）の割合は何%か。また、DNA の塩基配列 3'-TACGGT-5' を鋳型として転写される mRNA の配列（5'→3'）を答えよ。",
                "solution": "2本鎖 DNA では G = C = 22% なので、A + T = 100 − (22 + 22) = 56%。A = T より A = 28%。鋳型鎖 3'-TACGGT-5' に相補的な mRNA（T の代わりに U）は 5'-AUGCCA-3' となる。",
            },
            "tips": "「皮膚細胞と筋肉細胞では持っている遺伝子セット（DNA）自体が異なる」は定番の誤り。同じ個体の体細胞は原則として同一のゲノムを持ち、転写・翻訳される遺伝子（選択的発現）だけが違う。",
            "keywords": ["DNA", "半保存的複製", "セントラルドグマ", "転写", "翻訳", "mRNA", "tRNA", "コドン", "細胞周期", "選択的発現"],
            "match": {
                "subjectIds": {"seibutsu"},
                "unitIds": {"seibutsu-u2"},
                "include": r"複製|転写|翻訳|セントラルドグマ|mRNA|tRNA|コドン|アミノ酸|塩基対|DNA",
                "limit": 12,
            },
        },
        {
            "id": "bio-homeostasis",
            "category": "biology",
            "diagramId": "bio-glucose-feedback",
            "subjectName": "生物基礎",
            "unitName": "生物の体内環境",
            "title": "自律神経・ホルモンと体内環境調節（血糖・体温・浸透圧）",
            "subtitle": "間脳視床下部・脳下垂体・負のフィードバックと酸素解離曲線・腎臓の働き",
            "summary": "体液（血漿・組織液・リンパ液）の量や成分を一定に保つ仕組みを恒常性（ホメオスタシス）という。間脳の視床下部が中枢となり、自律神経（交感神経・副交感神経）と内分泌腺からのホルモンが協調し、結果が原因を抑制する負のフィードバックによって血糖値・体温・体液浸透圧を精密に維持する。",
            "formulas": [
                {
                    "label": "自律神経の拮抗作用",
                    "expr": "交感神経（活動・緊張）：心拍数増加・気管支拡張・瞳孔拡大・消化抑制 ｜ 副交感神経（休息）：心拍数減少・消化促進",
                },
                {
                    "label": "血糖量調節（上昇 vs 低下）",
                    "expr": "低下：インスリン（すい臓 B細胞）のみ ｜ 上昇：グルカゴン（すい臓 A細胞）・アドレナリン（副腎髄質）・糖質コルチコイド（副腎皮質）・成長ホルモン",
                },
                {
                    "label": "体温調節とチロキシンのフィードバック",
                    "expr": "寒冷時：視床下部 → 脳下垂体前葉（TSH）→ 甲状腺（チロキシン）で代謝促進 ｜ 過剰なチロキシンは視床下部・脳下垂体前葉を抑制（負のFB）",
                },
                {
                    "label": "体液浸透圧調節（腎臓とホルモン）",
                    "expr": "浸透圧上昇時：脳下垂体後葉のバソプレシンが集合管で水の再吸収を促進 ｜ ナトリウム不足時：鉱質コルチコイドが Na⁺ 再吸収を促進",
                },
                {
                    "label": "腎臓の濃縮率と酸素解離曲線",
                    "expr": "濃縮率 ＝ 尿中濃度 ÷ 血漿中濃度（イヌリンは再吸収 0 なので原尿量の指標） ｜ 組織では CO₂ 分圧が高く（温度高・pH低）ヘモグロビンが O₂ を離しやすい",
                },
            ],
            "steps": [
                "ホルモン問題では「内分泌腺・分泌ホルモン名・標的器官・作用」を4点セットで対応づける（例：すい臓ランゲルハンス島 B細胞 → インスリン → 肝臓・骨格筋 → 血糖低下）。",
                "負のフィードバックの実験考察（甲状腺摘出やチロキシン投与）では、標的ホルモンの増減が脳下垂体前葉や視床下部の分泌量を逆向きに動かす矢印を描いて判定する。",
                "腎臓の再吸収率計算は「原尿量 ＝ 尿量 × イヌリン濃縮率」を最初に求め、各物質の「ろ過量 − 尿中排出量 ＝ 再吸収量」で解く。",
            ],
            "example": {
                "problem": "イヌリンの血漿中濃度が 0.10 mg/mL、尿中濃度が 12.0 mg/mL、1日の尿量が 1.5 L のとき、1日に作られる原尿量は何 L か。",
                "solution": "イヌリンは糸球体でろ過されるが細尿管で一切再吸収されないため、濃縮率 ＝ 12.0 ÷ 0.10 ＝ 120倍。したがって 1日の原尿量 ＝ 尿量 × 濃縮率 ＝ 1.5 × 120 ＝ 180 L。",
            },
            "tips": "「すい臓はランゲルハンス島が内分泌（インスリン等）、すい液を十二指腸へ出す部分が外分泌」「バソプレシンは視床下部で合成され脳下垂体後葉から分泌される」という細部の引っかけに注意。",
            "keywords": ["恒常性", "自律神経", "交感神経", "副交感神経", "インスリン", "グルカゴン", "負のフィードバック", "バソプレシン", "濃縮率", "酸素解離曲線"],
            "match": {
                "subjectIds": {"seibutsu"},
                "unitIds": {"seibutsu-u3"},
                "include": r"自律神経|交感神経|副交感神経|ホルモン|血糖|インスリン|グルカゴン|フィードバック|バソプレシン|チロキシン|濃縮率|恒常性",
                "limit": 12,
            },
        },
        {
            "id": "bio-immunity",
            "category": "biology",
            "diagramId": "bio-immune-pathway",
            "subjectName": "生物基礎",
            "unitName": "生物の体内環境（免疫）",
            "title": "自然免疫・獲得免疫（体液性・細胞性）と免疫記憶",
            "subtitle": "食作用・抗原提示・抗体産生・拒絶反応・予防接種とアレルギーの整理",
            "summary": "生体防御はまず非特異的な自然免疫（皮膚・粘膜・リゾチームや好中球・マクロファージ・樹状細胞の食作用）が働き、続いて樹状細胞などの抗原提示により特異的な獲得免疫（適応免疫）が作動する。ヘルパーT細胞が司令塔となり、B細胞を介する体液性免疫と、キラーT細胞が感染細胞を直接破壊する細胞性免疫に分かれる。",
            "formulas": [
                {
                    "label": "自然免疫（生まれつき・非特異的）",
                    "expr": "物理的防御（皮膚・粘膜）・化学的防御（リゾチーム・胃酸）・食細胞（好中球・マクロファージ・樹状細胞）による食作用",
                },
                {
                    "label": "体液性免疫（抗体による排除）",
                    "expr": "樹状細胞の抗原提示 → ヘルパーT細胞 → B細胞が活性化・増殖 → 抗体産生細胞（形質細胞）が抗体（免疫グロブリン）を産生し抗原抗体反応",
                },
                {
                    "label": "細胞性免疫（細胞ごとの破壊）",
                    "expr": "樹状細胞の抗原提示 → ヘルパーT細胞 → キラーT細胞が活性化 → ウイルス感染細胞やがん細胞・他人の移植組織を直接破壊（拒絶反応）",
                },
                {
                    "label": "一次応答と二次応答（免疫記憶）",
                    "expr": "一部の B細胞・T細胞が記憶細胞として残り、同一抗原の再侵入時には短時間で大量の抗体を産生（二次応答）",
                },
                {
                    "label": "予防接種・血清療法と免疫疾患",
                    "expr": "予防接種（ワクチン＝能動免疫・持続長い） vs 血清療法（抗体を直接注射＝受動免疫・即効性） ｜ アレルギー・自己免疫疾患・エイズ（HIV はヘルパーT細胞に感染）",
                },
            ],
            "steps": [
                "免疫反応の主役を問われたら、「液中の異物や細菌毒素を抗体で無毒化する＝体液性免疫（B細胞）」「ウイルス感染細胞や移植片を丸ごと壊す＝細胞性免疫（キラーT細胞）」で切り分ける。",
                "皮膚移植の拒絶反応実験では、同じ系統の2回目移植（二次応答）が1回目より著しく短期間で脱落するグラフから「記憶細胞の存在」を読み取る。",
                "アレルギー（花粉症・アナフィラキシー）や自己免疫疾患（1型糖尿病・関節リウマチ）と、後天性免疫不全症候群（HIV によるヘルパーT細胞減少）の違いを整理する。",
            ],
            "example": {
                "problem": "同じ抗原が2回目に体内に侵入したとき、1回目に比べて抗体産生量が急増し、産生までの時間が短縮する理由と、この仕組みを利用した医療処置を答えよ。",
                "solution": "1回目の侵入時に分化・保存された記憶細胞（記憶B細胞・記憶ヘルパーT細胞）が、2回目の侵入を認識して速やかに増殖し大量の抗体産生細胞へ分化するため（二次応答）。これを利用したのがワクチンによる予防接種である。",
            },
            "tips": "ツベルクリン反応は細胞性免疫、ABO式血液型不適合の凝集や血清療法は抗体による抗原抗体反応（体液性免疫）。またリンパ球はすべて骨髄で作られるが、T細胞は胸腺で成熟する。",
            "keywords": ["免疫", "自然免疫", "獲得免疫", "食作用", "抗原提示", "ヘルパーT細胞", "キラーT細胞", "B細胞", "抗体", "二次応答", "ワクチン", "血清療法"],
            "match": {
                "subjectIds": {"seibutsu"},
                "unitIds": {"seibutsu-u3"},
                "include": r"免疫|自然免疫|獲得免疫|マクロファージ|樹状細胞|ヘルパーT|キラーT|B細胞|抗体|体液性|細胞性|ワクチン|免疫記憶",
                "limit": 12,
            },
        },
        {
            "id": "bio-ecosystem",
            "category": "biology",
            "subjectName": "生物基礎",
            "unitName": "生態系とその保全",
            "title": "植生遷移・バイオーム・生態系と物質循環",
            "subtitle": "一次・二次遷移、陽樹・陰樹の光-光合成曲線、日本のバイオームと窒素循環",
            "summary": "土壌のない裸地から始まる一次遷移は、地衣類・コケ植物 → 草本 → 陽樹林 → 混交林 → 陰樹林（極相林）へと進む。陽生植物は光飽和点・光補償点が高く明るい環境で成長が速い一方、陰樹の幼木は光補償点が低いため暗い林床でも生育できる。生態系ではエネルギーが一方向に流れて熱として散逸するのに対し、炭素や窒素は生物群集と無機的環境の間を循環する。",
            "formulas": [
                {
                    "label": "光-光合成曲線と生産量",
                    "expr": "見かけの光合成速度 ＝ 真の光合成速度 − 呼吸速度 ｜ 光補償点（見かけ = 0） ｜ 光飽和点（光合成速度が最大に達する光の強さ）",
                },
                {
                    "label": "一次遷移の順序（乾性遷移）",
                    "expr": "裸地 → 先駆植物（地衣類・コケ） → 一年生・多年生草本 → 低木林 → 陽樹林（アカマツ・クロマツ） → 混交林 → 極相林（陰樹林：シイ・カシ・ブナ）",
                },
                {
                    "label": "日本の垂直・水平バイオーム（気温順）",
                    "expr": "亜熱帯多雨林（ガジュマル） → 照葉樹林（暖温帯：シイ・カシ・タブノキ） → 夏緑樹林（冷温帯：ブナ・ミズナラ） → 針葉樹林（亜寒帯・高山：エゾマツ・トドマツ・シラビソ）",
                },
                {
                    "label": "炭素循環とエネルギーの流れ",
                    "expr": "炭素は光合成（生産者）で有機物となり食物連鎖と呼吸・分解者を経て CO₂ へ循環 ｜ エネルギーは太陽 → 化学エネルギー → 熱として散逸し循環しない",
                },
                {
                    "label": "窒素循環（根粒菌・硝化菌・脱窒菌）",
                    "expr": "窒素固定（N₂ → NH₄⁺：根粒菌・アゾトバクター・ネンジュモ） ｜ 硝化（NH₄⁺ → NO₂⁻ → NO₃⁻：亜硝酸菌・硝酸菌） ｜ 窒素同化（植物が NO₃⁻・NH₄⁺ からアミノ酸合成） ｜ 脱窒（NO₃⁻ → N₂：脱窒菌）",
                },
            ],
            "steps": [
                "光-光合成曲線の問題では、光の強さ 0 のときの縦軸切片（マイナス値）の絶対値が「呼吸速度」、グラフが横軸と交わる点が「光補償点」、水平になる手前の屈曲点が「光飽和点」と読み取る。",
                "日本のバイオーム判定は「暖温帯（常緑広葉樹＝照葉樹林：シイ・カシ）」「冷温帯（落葉広葉樹＝夏緑樹林：ブナ・ミズナラ）」「亜寒帯（常緑針葉樹：エゾマツ・トドマツ）」の優占種セットで即決する。",
                "窒素循環の矢印問題は「大気中の N₂ を取り込む（窒素固定）」「土中の NH₄⁺ を NO₃⁻ に酸化（硝化）」「NO₃⁻ を N₂ に戻す（脱窒）」の3方向を化学式の変化で確認する。",
            ],
            "example": {
                "problem": "ある植物で呼吸速度が 2 mg CO₂/(100cm²·h)、ある光の強さでの見かけの光合成速度が 8 mg CO₂/(100cm²·h) であった。このときの真の光合成速度はいくらか。",
                "solution": "見かけの光合成速度 ＝ 真の光合成速度 − 呼吸速度 より、真の光合成速度 ＝ 8 + 2 ＝ 10 mg CO₂/(100cm²·h)。",
            },
            "tips": "「極相林では種間競争や環境変化が止まり、個体の入れ替わりがない」は誤り。ギャップ（倒木による明るい空間）ができると陽生植物や先駆種が一時的に侵入し、パッチ状の更新が続く。",
            "keywords": ["一次遷移", "二次遷移", "極相", "陽樹", "陰樹", "光補償点", "光飽和点", "照葉樹林", "夏緑樹林", "針葉樹林", "窒素固定", "硝化", "脱窒"],
            "match": {
                "subjectIds": {"seibutsu"},
                "unitIds": {"seibutsu-u4"},
                "include": r"遷移|バイオーム|生態系|物質循環|窒素固定|根粒菌|光補償点|光飽和点|照葉樹|夏緑樹|極相|陽樹|陰樹",
                "limit": 12,
            },
        },
        {
            "id": "bio-experiment",
            "category": "biology",
            "subjectName": "生物基礎",
            "unitName": "共通テスト・記述対策",
            "title": "実験考察問題の定型解法パターン（対照実験・グラフ読解）",
            "subtitle": "単一変数比較の原則、仮説検証、酸素解離曲線・酵素・免疫実験の読み解き",
            "summary": "大学受験・共通テストの生物基礎では、初見の実験やグラフから論理的に結論を導く考察問題が配点の中核を占める。基本鉄則は「調べたい要因（独立変数）だけを1つ変え、他の条件（温度・pH・体積・時間など）を完全に揃えた対照実験を見つけること」と「グラフの横軸・縦軸・単位・切片・交点を最初に言語化すること」である。",
            "formulas": [
                {
                    "label": "対照実験の鉄則（1変数原則）",
                    "expr": "実験区と対照区（コントロール）で異なる条件をただ1つに絞る（例：熱処理あり vs なし、抽出液あり vs 緩衝液のみ）",
                },
                {
                    "label": "グラフ読解 4点チェック",
                    "expr": "①横軸（独立変数）と縦軸（従属変数）の単位 ②初期値・切片の意味 ③傾きの変化点（飽和・失活・飽和曲線） ④複数曲線の交点やシフト方向",
                },
                {
                    "label": "カタラーゼ・無機触媒の比較実験",
                    "expr": "MnO₂（無機触媒）は高温や強酸・強塩基でも失活しないが、カタラーゼ（酵素）は煮沸や極端な pH で立体構造が変性し O₂ 発生が止まる",
                },
                {
                    "label": "酸素解離曲線（ボーア効果）の計算",
                    "expr": "酸素を運んだ割合 ＝ (肺胞での酸素ヘモグロビン% − 組織での酸素ヘモグロビン%) ÷ 肺胞での酸素ヘモグロビン% × 100",
                },
                {
                    "label": "皮膚移植・ホルモン摘出移植実験",
                    "expr": "「器官を摘出して欠落症状が出る」かつ「抽出液や同器官の移植で回復する」の両方を示して初めてその器官の機能を証明できる",
                },
            ],
            "steps": [
                "実験表が与えられたら、まず各実験区の違いを表の右端に1語ずつメモし、「A と B を比べれば X の効果がわかる」とペアを確定する。",
                "仮説の正誤判定では、仮説が正しければ「どの実験区で反応が起き、どの実験区で起きないか（予測）」を先に立ててから結果と照合する。",
                "酸素解離曲線で「全ヘモグロビンのうち何%が酸素を放したか（差そのまま）」と「肺胞で結合した酸素のうち何%を放したか（差 ÷ 肺胞値 × 100）」の問い方の違いを必ず確認する。",
            ],
            "example": {
                "problem": "肺胞（O₂分圧 100 mmHg, CO₂分圧 40 mmHg）で酸素ヘモグロビンの割合が 95%、組織（O₂分圧 30 mmHg, CO₂分圧 70 mmHg）で 38% のとき、肺胞で酸素と結合したヘモグロビンのうち何%が組織で酸素を放したか。",
                "solution": "全ヘモグロビンに対する放出割合は 95 − 38 ＝ 57%。質問は「肺胞で結合した分（95%）のうちの割合」なので、57 ÷ 95 × 100 ＝ 60%。",
            },
            "tips": "「相関があるから原因である」や「条件を2つ同時に変えた2群の比較から一方を原因と断定する」誤文選択肢は定番のひっかけ。必ず1条件だけ違うペアが存在するか点検しよう。",
            "keywords": ["対照実験", "仮説", "独立変数", "グラフ読解", "酸素解離曲線", "カタラーゼ", "光補償点", "移植実験", "失活"],
            "match": {
                "subjectIds": {"seibutsu"},
                "include": r"対照実験|仮説|酸素解離曲線|光補償点|光飽和点|実験結果|カタラーゼ|最適pH|グラフ|移植",
                "limit": 12,
            },
        },

        # ===================================================================
        # 情報Ⅰ (info) 6項目
        # ===================================================================
        {
            "id": "info-digital",
            "category": "info",
            "subjectName": "情報Ⅰ",
            "unitName": "情報のデジタル化と基数変換",
            "title": "2進数・16進数・情報量・音と画像のデジタル化計算公式",
            "subtitle": "基数変換、2の補数、標本化・量子化・符号化、PCM音声・画像データ量計算",
            "summary": "コンピュータはすべての情報を 0 と 1 のビット列で扱う。n ビットで 2ⁿ 通りの状態を表現でき、負の整数は「全ビット反転 + 1」の2の補数で表す。アナログの音や画像は「標本化（時間・空間の区切り）→ 量子化（段階値への丸め）→ 符号化（2進数化）」の3段階でデジタル化され、データ量計算ではビット（bit）とバイト（1 B = 8 bit）の単位換算が最頻出。",
            "formulas": [
                {
                    "label": "ビットと情報量・単位換算",
                    "expr": "1バイト（B）＝ 8ビット（bit） ｜ n ビットで表せる状態数 ＝ 2ⁿ 通り ｜ 1 KB ＝ 1,000 B（または 1,024 B：問題文の定義に必ず従う）",
                },
                {
                    "label": "基数変換（10進・2進・16進）",
                    "expr": "10進 → 2進：2で割り続け余りを下から読む ｜ 2進 ↔ 16進：4桁ずつ区切る（例：1101₂ ＝ 13₁₀ ＝ D₁₆）",
                },
                {
                    "label": "負の数（2の補数・8ビット）",
                    "expr": "手順：絶対値を2進表現 → 全ビット反転（1の補数） → + 1（例：−5 は 00000101 → 11111010 → 11111011）",
                },
                {
                    "label": "非圧縮画像のデータ量 [bit]",
                    "expr": "データ量 ＝ 横画素数 × 縦画素数 × 1画素あたりのビット数（色深度：24 bit で約1,677万色 ＝ 2²⁴ 色）",
                },
                {
                    "label": "非圧縮音声（PCM）のデータ量 [bit]",
                    "expr": "データ量 ＝ サンプリング周波数 [Hz] × 量子化ビット数 [bit] × チャンネル数 × 秒数 [s]（標本化定理：元音の最高周波数の 2倍超が必要）",
                },
            ],
            "steps": [
                "データ量計算では最初に単位を統一する：まず総ビット数 [bit] を積で求め、8 で割って [B] に直し、さらに 1,000（または 1,024）で割って KB・MB へ換算する。",
                "「N 通りの状態を区別するのに必要な最小ビット数 n」は、2ⁿ⁻¹ < N ≦ 2ⁿ を満たす最小の整数 n を選ぶ（例：N=1,280 → 2¹⁰=1,024 < 1,280 ≦ 2¹¹=2,048 より 11 bit）。",
                "16進数変換は 10→A, 11→B, 12→C, 13→D, 14→E, 15→F の対応を書き出し、2進数は4桁区切りで暗算するとミスが激減する。",
            ],
            "example": {
                "problem": "サンプリング周波数 40 kHz、量子化ビット数 16 bit、ステレオ（2チャンネル）で 10秒間録音した非圧縮音声のデータ量は何 MB か（1 B = 8 bit、1 KB = 1,000 B、1 MB = 1,000 KB とする）。",
                "solution": "総ビット数 ＝ 40,000 × 16 × 2 × 10 ＝ 12,800,000 bit。バイト換算すると 12,800,000 ÷ 8 ＝ 1,600,000 B ＝ 1,600 KB ＝ 1.6 MB。",
            },
            "tips": "「1 KB = 1,000 B か 1,024 B か」および「通信速度 bps（ビット毎秒）か容量 B（バイト）か」は必ず問題文の注記を確認すること。8倍・1/8倍の取り違えが最大の失点源。",
            "keywords": ["2進数", "16進数", "ビット", "バイト", "2の補数", "標本化", "量子化", "符号化", "標本化定理", "解像度", "PCM"],
            "match": {
                "subjectIds": {"joho"},
                "unitIds": {"joho-u2", "joho-u3"},
                "include": r"2進数|16進数|ビット|バイト|情報量|標本化|量子化|符号化|サンプリング|データ量|補数",
                "limit": 12,
            },
        },
        {
            "id": "info-logic-circuit",
            "category": "info",
            "diagramId": "info-logic-half-adder",
            "subjectName": "情報Ⅰ",
            "unitName": "コンピュータと論理回路",
            "title": "論理回路（AND・OR・NOT・XOR・半加算器）と真理値表",
            "subtitle": "基本論理演算、ド・モルガンの法則、半加算器・全加算器による2進数加算",
            "summary": "CPU 内部の演算はすべて「真（1）」と「偽（0）」を扱う論理回路（ゲート）の組合せで構成される。基本3ゲート（AND・OR・NOT）と排他的論理和（XOR）の真理値表を押さえれば、2進数の1桁加算を行う半加算器（和 S = XOR、桁上がり C = AND）と、下位桁からの桁上がり入力 Cᵢₙ も扱う全加算器の仕組みが理解できる。",
            "formulas": [
                {
                    "label": "基本3ゲート（入力 A, B）",
                    "expr": "AND（論理積 A·B）：両方 1 のとき 1 ｜ OR（論理和 A+B）：少なくとも一方が 1 のとき 1 ｜ NOT（否定 Ā）：0 と 1 を反転",
                },
                {
                    "label": "XOR・NAND・NOR",
                    "expr": "XOR（排他的論理和 A⊕B）：A と B が異なるとき 1（同じなら 0） ｜ NAND ＝ NOT(A·B) ｜ NOR ＝ NOT(A+B)",
                },
                {
                    "label": "半加算器（Half Adder）",
                    "expr": "1桁の加算 A + B → 和（1の位）S = A ⊕ B（XOR） ｜ 桁上がり（2の位）C = A · B（AND）",
                },
                {
                    "label": "全加算器（Full Adder：Cᵢₙ 含む）",
                    "expr": "半加算器 2個 + OR ゲート 1個で構成 → 和 S = A ⊕ B ⊕ Cᵢₙ ｜ 桁上がり Cₒᵤₜ = (A·B) + ((A⊕B)·Cᵢₙ)",
                },
                {
                    "label": "ド・モルガンの法則",
                    "expr": "NOT(A AND B) ＝ (NOT A) OR (NOT B) ｜ NOT(A OR B) ＝ (NOT A) AND (NOT B)（否定を分配すると AND と OR が入れ替わる）",
                },
            ],
            "steps": [
                "未知の論理回路図が出題されたら、入力 (A, B) = (0, 0), (0, 1), (1, 0), (1, 1) の4通りを回路の左から右へ順番に書き込んで真理値表を完成させる。",
                "半加算器では「(1, 1) のときだけ桁上がり C = 1, 和 S = 0 になる」点に注目し、上側の出力が S か C かをゲート形状（XOR か AND か）で特定する。",
                "論理式を簡単化する際は、ド・モルガンの法則で否定のバーを分解し、二重否定（NOT(NOT A) = A）を消去する。",
            ],
            "example": {
                "problem": "半加算器に入力 A = 1, B = 1 を与えたとき、和 S と桁上がり C の出力値、およびそのときの 2進数表記の結果を答えよ。",
                "solution": "XOR ゲートは同じ入力（1, 1）で 0 を出力するため S = 0。AND ゲートは両方 1 で 1 を出力するため C = 1。合わせて 2進数で 10₂（10進数の 2）となる。",
            },
            "tips": "MIL 記号の見分け方：AND は直線＋半円（D形）、OR は入力側が湾曲し先端が尖る、XOR は OR の入力側にもう1本弧がある、NOT は三角の先端に丸（○）が付く。",
            "keywords": ["論理回路", "AND", "OR", "NOT", "XOR", "NAND", "真理値表", "半加算器", "全加算器", "ド・モルガンの法則"],
            "match": {
                "subjectIds": {"joho"},
                "unitIds": {"joho-u3"},
                "include": r"論理回路|AND|OR|NOT|XOR|NAND|真理値表|半加算器|全加算器|論理積|論理和|排他的論理和",
                "limit": 12,
            },
        },
        {
            "id": "info-network",
            "category": "info",
            "diagramId": "info-tcpip-layers",
            "subjectName": "情報Ⅰ",
            "unitName": "情報通信ネットワーク",
            "title": "ネットワーク（IP・サブネット・TCP/IP 4層・プロトコル）",
            "subtitle": "階層モデルの役割分担、IPv4/IPv6、DNS・DHCP・HTTP/HTTPS と暗号化",
            "summary": "インターネット通信は役割を4層に分けた TCP/IP モデルで動く。下位からネットワークインタフェース層（MAC アドレス）、インターネット層（IP アドレスとルータによる経路選択）、トランスポート層（TCP・UDP とポート番号）、アプリケーション層（HTTP・HTTPS・DNS・SMTP）の順に積み上がり、送信時は各層のヘッダを付けてカプセル化する。",
            "formulas": [
                {
                    "label": "IPv4 と IPv6 の構造",
                    "expr": "IPv4 ＝ 32 bit（8 bit × 4区切りの10進表記：約43億個） ｜ IPv6 ＝ 128 bit（16進表記：枯渇対策）",
                },
                {
                    "label": "ネットワーク部とホスト部（サブネット）",
                    "expr": "IP アドレスとサブネットマスクのビットごとの論理積（AND）がネットワークアドレス ｜ ホスト部ビット数 h なら利用可能台数 ＝ 2ʰ − 2 台",
                },
                {
                    "label": "TCP と UDP の使い分け",
                    "expr": "TCP：3ウェイハンドシェイク・再送制御・順序保証で確実（Web・メール） ｜ UDP：接続確認なしで高速・低遅延（動画配信・音声通話・DNS）",
                },
                {
                    "label": "主要アプリケーションプロトコル",
                    "expr": "HTTP/HTTPS（Web 閲覧・ポート 80/443）・DNS（ドメイン名 ↔ IP 変換）・DHCP（IP 自動割当て）・SMTP（メール送信）・POP3/IMAP（メール受信）",
                },
                {
                    "label": "伝送時間計算と公開鍵暗号",
                    "expr": "伝送時間 [s] ＝ データ量 [bit] ÷ (回線速度 [bps] × 伝送効率) ｜ HTTPS は鍵配送に公開鍵暗号、データ暗号化に共通鍵暗号を組み合わせる（ハイブリッド暗号）",
                },
            ],
            "steps": [
                "TCP/IP 4層の問題では、「MAC アドレス（同一 LAN 内・スイッチ）」「IP アドレス（ネットワーク間・ルータ）」「ポート番号（アプリ識別：TCP/UDP）」の対応を表で結びつける。",
                "サブネットの計算では、マスク `255.255.255.0`（/24）ならホスト部は残り 32 − 24 = 8 bit。すべて 0（ネットワークアドレス）とすべて 1（ブロードキャストアドレス）の 2個を除いた 2⁸ − 2 = 254 台が割り当て可能と求める。",
                "伝送時間の計算では、ファイルサイズ（MB・KB）を必ず 8倍してビット [bit] に直してから、実効伝送速度 [bps] で割る。",
            ],
            "example": {
                "problem": "データ量 12 MB のファイルを、回線速度 20 Mbps、伝送効率 80% の回線で送信するとき、送信完了まで何秒かかるか（1 B = 8 bit, 1 MB = 1,000,000 B とする）。",
                "solution": "データ量 ＝ 12 × 1,000,000 × 8 ＝ 96,000,000 bit（96 Mbit）。実効速度 ＝ 20 × 0.80 ＝ 16 Mbps。よって 96 ÷ 16 ＝ 6秒。",
            },
            "tips": "「共通鍵暗号は暗号化と復号が同じ鍵（高速だが鍵配送が課題）」「公開鍵暗号は相手の公開鍵で暗号化し本人の秘密鍵で復号（秘密保持）」「デジタル署名では送信者の秘密鍵で署名し公開鍵で検証」と目的ごとの鍵の向きを区別する。",
            "keywords": ["TCP/IP", "IPv4", "IPv6", "サブネットマスク", "MACアドレス", "ポート番号", "TCP", "UDP", "DNS", "DHCP", "HTTPS", "公開鍵暗号"],
            "match": {
                "subjectIds": {"joho"},
                "unitIds": {"joho-u4"},
                "include": r"IPアドレス|IPv4|サブネット|TCP|UDP|HTTP|HTTPS|DNS|DHCP|パケット|プロトコル|MACアドレス|ルータ|伝送",
                "limit": 12,
            },
        },
        {
            "id": "info-algorithm",
            "category": "info",
            "diagramId": "info-binary-search",
            "subjectName": "情報Ⅰ",
            "unitName": "アルゴリズムとプログラミング",
            "title": "アルゴリズムと疑似言語トレース（探索・ソート・配列）",
            "subtitle": "基本3制御構造、線形探索・二分探索の比較回数、単純ソート3種、変数トレース術",
            "summary": "アルゴリズムは「順次・分岐（選択）・反復（繰り返し）」の3つの基本構造で記述される。共通テストの疑似言語（DNCL）では配列の添字（0始まりか 1始まりか）と境界条件（≦ か < か）を正確に追い、トレース表に変数値を書き出して変化を追跡することが攻略の鍵となる。",
            "formulas": [
                {
                    "label": "探索アルゴリズムの計算量",
                    "expr": "線形探索（リニアサーチ）：先頭から順に照合・未整列OK・最悪 N回 O(N) ｜ 二分探索（バイナリサーチ）：昇順/降順ソート必須・毎回半減・最大約 ⌈log₂ N⌉ 回 O(log N)",
                },
                {
                    "label": "基本ソート 3種類（最悪計算量 O(N²)）",
                    "expr": "バブルソート（隣接要素を比較交換） ｜ 選択ソート（未整列部分の最小値を探し先頭と交換） ｜ 挿入ソート（整列済み列の適切な位置へ挿入・ほぼ整列済みなら高速）",
                },
                {
                    "label": "高速ソート（分割統治 O(N log N)）",
                    "expr": "クイックソート（基準値ピボットで大小2分割を再帰処理） ｜ マージソート（半分ずつ分割して整列しながら併合）",
                },
                {
                    "label": "配列の添字とループ境界",
                    "expr": "0始まり（要素数 N → 添字 0 〜 N − 1） vs 1始まり（添字 1 〜 N） ｜ 交換（swap）は一時変数 tmp ← a, a ← b, b ← tmp の3行が必須",
                },
            ],
            "steps": [
                "疑似言語を読み始めたら、最初に配列の開始添字（`0` か `1` か）と `←`（代入）の意味、ループの終了条件（≦ か < か）に丸印をつける。",
                "変数が 2つ以上あるループは、頭の中で追わずに「反復回数・i・left・right・mid・判定結果」を列にしたトレース表を余白に書いて1周ずつ埋める。",
                "二分探索の更新式は `a[mid] < key` なら `left ← mid + 1`、`a[mid] > key` なら `right ← mid − 1` と必ず `mid` 自身を除外しないと無限ループになる点を確認する。",
            ],
            "example": {
                "problem": "昇順に並んだ 1,000 個のデータに対して、①線形探索と②二分探索を行うとき、目的のデータが見つからない（または最後に確定する）までの最大比較回数はそれぞれ約何回か。",
                "solution": "①線形探索は全要素を調べるため 1,000回。②二分探索は 2⁹ = 512 < 1,000 ≦ 2¹⁰ = 1,024 なので、最大でも約 10回（厳密には比較10回程度）で探索が完了する。",
            },
            "tips": "選択ソートとバブルソートは「1パス終了ごとに末尾または先頭の1要素が必ず確定する」のに対し、挿入ソートは「先頭 k 要素の相対順序が整列済みになる（全体の最小値とは限らない）」のが見分けるポイント。",
            "keywords": ["アルゴリズム", "疑似言語", "トレース", "線形探索", "二分探索", "バブルソート", "選択ソート", "挿入ソート", "配列", "計算量"],
            "match": {
                "subjectIds": {"joho"},
                "unitIds": {"joho-u3"},
                "include": r"アルゴリズム|疑似言語|擬似言語|二分探索|線形探索|バブルソート|選択ソート|挿入ソート|配列|トレース|計算量",
                "limit": 12,
            },
        },
        {
            "id": "info-database",
            "category": "info",
            "subjectName": "情報Ⅰ",
            "unitName": "データの活用・データベース",
            "title": "データベース設計・正規化と SQL 基礎",
            "subtitle": "関係データベース（RDB）、主キー・外部キー、第1〜第3正規化と SELECT 文の実行順序",
            "summary": "関係データベース（RDB）はデータを2次元の表（テーブル：行＝レコード、列＝フィールド）で管理し、更新時の矛盾や重複を防ぐために「正規化（第1〜第3）」を行って表を分割する。分割された表は主キーと外部キーで関連づけ、関係演算（選択・射影・結合）や SQL の SELECT 文で必要なデータを取り出す。",
            "formulas": [
                {
                    "label": "RDB の基本用語とキー",
                    "expr": "表（テーブル）・行（レコード/タプル）・列（フィールド/属性） ｜ 主キー（行を一意に識別・NULL/重複不可） ｜ 外部キー（他表の主キーを参照し結合）",
                },
                {
                    "label": "正規化 3ステップ",
                    "expr": "第1正規化：繰り返し・1セル複数値を解消（1セル1データ） ｜ 第2正規化：主キーの一部だけに従属する列を分離（部分関数従属の解消） ｜ 第3正規化：主キー以外の列に従属する列を分離（推移的関数従属の解消）",
                },
                {
                    "label": "関係代数（3大演算）",
                    "expr": "選択（Selection）：条件に合う「行」の抽出 ｜ 射影（Projection）：必要な「列」の抽出 ｜ 結合（Join）：共通列（外部キー＝主キー）で2表を連結",
                },
                {
                    "label": "SQL SELECT 文の基本構文",
                    "expr": "SELECT 列名 FROM 表名 WHERE 条件 ORDER BY 列名 DESC（昇順 ASC / 降順 DESC） ｜ 集計：GROUP BY 列名 HAVING 集計条件",
                },
                {
                    "label": "主な集計関数",
                    "expr": "COUNT(*)（行数）・SUM(列)（合計）・AVG(列)（平均）・MAX(列)・MIN(列)",
                },
            ],
            "steps": [
                "正規化の問題では、①1マスに複数の値（例：「英語, 数学」）が入っていないか（第1正規化）、②複合主キー（例：注文番号＋商品ID）のうち片方だけで決まる項目（例：商品名）がないか（第2正規化）、③「社員ID → 部署ID → 部署名」のように非キー項目から決まる項目がないか（第3正規化）を順に確認する。",
                "SQL の読解では記述順ではなく「FROM（結合）→ WHERE（行の絞り込み）→ GROUP BY → HAVING → SELECT（列の選択）→ ORDER BY（並び替え）」の実行順で頭の中で表を変換する。",
                "主キーの条件「重複禁止（一意性）・空値（NULL）禁止」と、外部キーの参照整合性を必ず確認する。",
            ],
            "example": {
                "problem": "社員表 `Scores(id, dept, score)` から、点数が 80 以上のレコードを抽出し、点数が高い順に `id` と `score` を表示する SQL 文の空白を埋めよ：`SELECT id, score FROM Scores ( ① ) score ≧ 80 ( ② ) score ( ③ )`（ただし実際の SQL では ≧ を半角不等号で記述する）。",
                "solution": "①条件指定は `WHERE`、②並び替えは `ORDER BY`、③降順（高い順）は `DESC`。よって `SELECT id, score FROM Scores WHERE score ≧ 80 ORDER BY score DESC` となる。",
            },
            "tips": "「選択＝行（横）を抜く」「射影＝列（縦）を抜く」の区別が頻出。また WHERE はグループ化前の各行への条件、HAVING は GROUP BY 後の集計結果への条件という違いも押さえよう。",
            "keywords": ["データベース", "関係データベース", "正規化", "主キー", "外部キー", "SQL", "SELECT", "WHERE", "ORDER BY", "選択", "射影", "結合"],
            "match": {
                "subjectIds": {"joho"},
                "unitIds": {"joho-u4"},
                "include": r"データベース|正規化|第1正規|第2正規|第3正規|主キー|外部キー|SQL|SELECT|関係データベース|RDB|射影|選択|結合",
                "exclude": r"TCP/IP|ルーティング|SaaS|パケット",
                "limit": 12,
            },
        },
        {
            "id": "info-statistics",
            "category": "info",
            "diagramId": "info-correlation-regression",
            "subjectName": "情報Ⅰ",
            "unitName": "データの活用と統計分析",
            "title": "統計・データ分析・散布図・相関係数・回帰直線",
            "subtitle": "代表値と外れ値、箱ひげ図・四分位範囲、相関係数と擬似相関の見抜き方",
            "summary": "データ分析では、平均値だけでなく外れ値の影響を受けにくい中央値や四分位範囲（箱ひげ図）を併用して分布の全体像を掴む。2変数の関係は散布図と相関係数 r（−1 ≦ r ≦ 1）および最小二乗法による回帰直線で定量化するが、「相関関係があっても因果関係とは限らない（擬似相関・交絡因子の存在）」に常に注意する。",
            "formulas": [
                {
                    "label": "代表値と散らばりの指標",
                    "expr": "平均値 ＝ Σxᵢ ÷ n ｜ 中央値（メジアン：昇順の中央・偶数個は中央2数の平均） ｜ 四分位範囲 IQR ＝ Q₃ − Q₁（外れ値に強い）",
                },
                {
                    "label": "分散と標準偏差",
                    "expr": "分散 s² ＝ (1/n) Σ(xᵢ − 平均)² ＝ (2乗の平均) − (平均の2乗) ｜ 標準偏差 s ＝ √(s²)",
                },
                {
                    "label": "共分散・相関係数 r",
                    "expr": "共分散 s_xy ＝ (1/n) Σ(xᵢ − xの平均)(yᵢ − yの平均) ｜ 相関係数 r ＝ s_xy ÷ (s_x · s_y)（−1 ≦ r ≦ 1、単位に依存しない）",
                },
                {
                    "label": "回帰直線（最小二乗法）",
                    "expr": "ŷ ＝ ax + b ｜ 傾き a ＝ s_xy ÷ s_x² ＝ r · (s_y ÷ s_x) ｜ 切片 b ＝ (yの平均) − a · (xの平均)（必ず平均の点を通る）",
                },
                {
                    "label": "箱ひげ図の読み方",
                    "expr": "左ひげ端：最小値 ｜ 箱左端：第1四分位数 Q₁（下位25%） ｜ 箱内線：中央値 Q₂ ｜ 箱右端：第3四分位数 Q₃（上位25%） ｜ 右ひげ端：最大値",
                },
            ],
            "steps": [
                "極端に大きい（または小さい）外れ値が1つあるデータでは、「平均値・分散・標準偏差・相関係数」は大きく引っ張られる一方、「中央値・四分位範囲（IQR）」は影響を受けにくいと判定する。",
                "箱ひげ図の比較では、①箱の長さ（Q₃ − Q₁）＝ 中央 50% の散らばり、②各区間に全体の約 25% ずつデータが入ることを使い、度数の多寡と横幅の狭さを混同しない。",
                "2変数間に強い正の相関（r ≈ +0.9）が見られても、第3の要因（交絡因子：気温・人口・学年など）による擬似相関でないか、実験や時間順序で因果関係を吟味する。",
            ],
            "example": {
                "problem": "5人の得点データ [12, 15, 18, 20, 85] について、中央値と平均値を求め、外れ値 85 の影響を受けにくい指標はどちらか答えよ。",
                "solution": "昇順に並んだ 5個の中央（3番目）なので中央値は 18点。平均値は (12 + 15 + 18 + 20 + 85) ÷ 5 ＝ 150 ÷ 5 ＝ 30点。外れ値 85 に引っ張られていない中央値（18点）のほうがデータの典型値を表すのに適している。",
            },
            "tips": "相関係数 r = 0 に近くても「U字型などの非線形な関係」が存在する場合がある。必ず数値計算だけでなく散布図を視覚的に確認するのがデータ分析の基本。",
            "keywords": ["散布図", "相関係数", "共分散", "回帰直線", "最小二乗法", "標準偏差", "分散", "中央値", "四分位範囲", "箱ひげ図", "外れ値", "擬似相関"],
            "match": {
                "subjectIds": {"joho"},
                "unitIds": {"joho-u4"},
                "include": r"散布図|相関係数|回帰直線|最小二乗|標準偏差|分散|中央値|四分位|箱ひげ図|外れ値|相関|統計",
                "limit": 12,
            },
        },
    ]


def build_bio_info_items(all_questions: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """12項目のまとめ仕様を既存問題 ID と紐づけてビルドする。"""
    if all_questions is None:
        all_questions, _ = load_all_questions()

    items: list[dict[str, Any]] = []
    for spec in get_bio_info_reference_specs():
        item = {k: v for k, v in spec.items() if k not in ("match", "query", "question_ids")}
        m = spec.get("match") or {}
        qids = select_matching_question_ids(
            all_questions,
            subject_ids=set(m.get("subjectIds") or ()),
            unit_ids=set(m["unitIds"]) if m.get("unitIds") else None,
            include_regex=m.get("include") or "",
            exclude_regex=m.get("exclude"),
            limit=int(m.get("limit", 12)),
        )
        item["questionIds"] = qids
        items.append(item)
    return items


def _check_text_safety(iid: str, field_name: str, text: str) -> list[str]:
    errs: list[str] = []
    for ch, label in FORBIDDEN_FONT_CHARS:
        if ch in text:
            errs.append(f"{iid}.{field_name}: forbidden char {label}")
    m_em = EMOJI_AND_DECOR_RE.search(text)
    if m_em:
        errs.append(f"{iid}.{field_name}: forbidden emoji/symbol {m_em.group(0)!r}")
    if "／" in text:
        errs.append(f"{iid}.{field_name}: raw '／' concatenation is disallowed; structure entries instead")
    for pos, ch in enumerate(text):
        cp = ord(ch)
        if unicodedata.combining(ch) != 0 or 0xFE00 <= cp <= 0xFE0F:
            errs.append(f"{iid}.{field_name}: combining/variation char U+{cp:04X} at pos {pos}")
    for label, pat in RAW_NOTATION_PATTERNS:
        m = pat.search(text)
        if m:
            errs.append(f"{iid}.{field_name}: forbidden {label} matched {m.group(0)!r} in {text!r}")
    return errs


def validate_bio_info_references() -> tuple[list[str], list[dict[str, Any]]]:
    """スキーマ・禁止記法・フォント安全性・図解ID整合性・非重複・問題ID実在性を検証する。"""
    errors: list[str] = []

    raw_bytes = Path(__file__).read_bytes()
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append("generators/ref_bio_info.py must not contain UTF-8 BOM")

    specs = get_bio_info_reference_specs()
    if len(specs) != 12:
        errors.append(f"expected 12 specs (6 bio + 6 info), got {len(specs)}")

    # modules/ref_diagrams_bio_info.js に定義された diagramId との一致検証
    if not DIAGRAMS_JS_PATH.exists():
        errors.append(f"missing diagram module: {DIAGRAMS_JS_PATH}")
    else:
        js_src = DIAGRAMS_JS_PATH.read_text(encoding="utf-8")
        defined_ids = set(re.findall(r"['\"]((?:bio|info)-[a-z0-9-]+)['\"]\s*:\s*\{", js_src))
        if defined_ids != set(BIO_INFO_DIAGRAM_IDS):
            errors.append(
                f"BIO_INFO_DIAGRAM_IDS mismatch with ref_diagrams_bio_info.js: "
                f"missing_in_js={sorted(BIO_INFO_DIAGRAM_IDS - defined_ids)}, "
                f"missing_in_py={sorted(defined_ids - BIO_INFO_DIAGRAM_IDS)}"
            )

    bio_count = 0
    info_count = 0
    for idx, spec in enumerate(specs):
        sid = spec.get("id", f"<index:{idx}>")
        cat = spec.get("category")
        if cat == "biology":
            bio_count += 1
            if not str(sid).startswith("bio-"):
                errors.append(f"{sid}: biology item id must start with 'bio-'")
            if spec.get("subjectName") != "生物基礎":
                errors.append(f"{sid}: subjectName must be '生物基礎'")
        elif cat == "info":
            info_count += 1
            if not str(sid).startswith("info-"):
                errors.append(f"{sid}: info item id must start with 'info-'")
            if spec.get("subjectName") != "情報Ⅰ":
                errors.append(f"{sid}: subjectName must be '情報Ⅰ'")
        else:
            errors.append(f"{sid}: unexpected category {cat!r}")

        for key in EXPECTED_SPEC_KEYS:
            if key not in spec:
                errors.append(f"{sid}: missing spec key {key}")
        if "match" not in spec:
            errors.append(f"{sid}: missing 'match' specification")

        diag_id = spec.get("diagramId")
        if diag_id is not None and diag_id not in BIO_INFO_DIAGRAM_IDS:
            errors.append(f"{sid}: unknown diagramId {diag_id!r}")

    if bio_count != 6 or info_count != 6:
        errors.append(f"category counts must be biology=6, info=6 (got biology={bio_count}, info={info_count})")

    all_questions, valid_ids = load_all_questions()
    seibutsu_ids = {q["id"] for q in all_questions if q.get("subjectId") == "seibutsu"}
    joho_ids = {q["id"] for q in all_questions if q.get("subjectId") == "joho"}

    items = build_bio_info_items(all_questions)

    # 既存ベース項目および既存 data/references.json との非重複チェック
    existing_ids: set[str] = {s.get("id") for s in build_reference_specs() if s.get("id")}
    existing_titles: set[str] = {str(s.get("title", "")).strip() for s in build_reference_specs() if s.get("title")}
    if OUTPUT_PATH.exists():
        ref_data = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        for it in ref_data.get("items") or []:
            if isinstance(it, dict) and not str(it.get("id", "")).startswith(("bio-", "info-")):
                if it.get("id"):
                    existing_ids.add(it["id"])
                if it.get("title"):
                    existing_titles.add(str(it["title"]).strip())

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    diagram_count_by_cat = {"biology": 0, "info": 0}

    for item in items:
        iid = item.get("id", "")
        cat = item.get("category", "")
        title = str(item.get("title", "")).strip()

        if iid in existing_ids:
            errors.append(f"{iid}: collides with existing reference id")
        if iid in seen_ids:
            errors.append(f"{iid}: duplicate id")
        seen_ids.add(iid)

        if title in existing_titles or title in seen_titles:
            errors.append(f"{iid}: duplicate title {title!r}")
        seen_titles.add(title)

        for req_str in ("subjectName", "unitName", "title", "subtitle", "summary", "tips"):
            if not isinstance(item.get(req_str), str) or not item[req_str].strip():
                errors.append(f"{iid}: missing non-empty field {req_str}")
        if not isinstance(item.get("formulas"), list) or not item["formulas"]:
            errors.append(f"{iid}: formulas must be non-empty")
        if not isinstance(item.get("steps"), list) or len(item["steps"]) < 2:
            errors.append(f"{iid}: steps must have at least 2 entries")
        ex = item.get("example")
        if not isinstance(ex, dict) or not ex.get("problem") or not ex.get("solution"):
            errors.append(f"{iid}: example must have problem and solution")
        if not isinstance(item.get("keywords"), list) or not item["keywords"]:
            errors.append(f"{iid}: keywords must be non-empty")

        if item.get("diagramId"):
            diagram_count_by_cat[cat] = diagram_count_by_cat.get(cat, 0) + 1

        for field_name, text in _iter_text_fields(item):
            errors.extend(_check_text_safety(iid, field_name, text))

        qids = item.get("questionIds")
        if not isinstance(qids, list):
            errors.append(f"{iid}: questionIds must be a list")
            continue
        if len(qids) < MIN_QUESTION_IDS_PER_ITEM:
            errors.append(f"{iid}: questionIds has {len(qids)} (< {MIN_QUESTION_IDS_PER_ITEM})")
        if len(qids) != 12:
            errors.append(f"{iid}: expected 12 matched questionIds, got {len(qids)}")
        if len(qids) != len(set(qids)):
            errors.append(f"{iid}: duplicate entries in questionIds")
        dead = [qid for qid in qids if qid not in valid_ids]
        if dead:
            errors.append(f"{iid}: dead questionIds {dead}")

        expected_pool = seibutsu_ids if cat == "biology" else joho_ids
        wrong_subj = [qid for qid in qids if qid not in expected_pool]
        if wrong_subj:
            errors.append(f"{iid}: questionIds from wrong subject {wrong_subj}")

    if sum(diagram_count_by_cat.values()) < 6:
        errors.append(f"total diagram count must be >= 6 (got {diagram_count_by_cat})")

    return errors, items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Biology & Info Reference Tab specs")
    parser.add_argument("--check", action="store_true", help="Validate specs, notation, diagrams, and questionIds")
    args = parser.parse_args(argv)

    if not args.check:
        parser.print_help()
        return 0

    errors, items = validate_bio_info_references()
    if errors:
        print(f"[FAIL] ref_bio_info validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    total_links = sum(len(it.get("questionIds", [])) for it in items)
    min_links = min((len(it.get("questionIds", [])) for it in items), default=0)
    diag_ids = [it["diagramId"] for it in items if it.get("diagramId")]
    print(
        f"[PASS] [CHECK] generators/ref_bio_info.py valid: "
        f"{len(items)} items (biology=6, info=6), {total_links} verified question links "
        f"(min {min_links}/item), {len(diag_ids)} diagrams, 0 raw notation/emoji/tofu hits"
    )
    for it in items:
        d = f" [diagram={it['diagramId']}]" if it.get("diagramId") else ""
        print(f"  - {it['id']}: {it['title']} ({len(it['questionIds'])} links){d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
