#!/usr/bin/env python3
"""
Manabits Reference Tab English Extension (`generators/ref_english_ext.py`)

大学受験英語ガイドの内容をもとに、既存の英語6項目（`eng-*`）と重複しない
17個の拡張まとめ項目（`eng-ext-*`）の仕様および検証機能（`--check`）を提供する。

Usage:
    python -m py_compile generators/ref_english_ext.py
    python generators/ref_english_ext.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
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
    load_all_questions,
    select_matching_question_ids,
    validate_references,
)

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


def get_english_extension_specs() -> list[dict[str, Any]]:
    """既存の `eng-*` 6項目と重複しない英語拡張まとめ項目仕様リストを返す。"""
    return [
        {
            "id": "eng-ext-polysemy",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "語彙・多義語攻略",
            "title": "多義語のコアイメージ攻略（重要16語）",
            "subtitle": "文脈・品詞・後続語から訳語を絞り込むコア発想法",
            "summary": "「知っている単語なのに意味が通らない」原因の多くは多義語にある。単語帳の1番目の訳語を機械的に当てはめるのではなく、①コアイメージ（核となる意味）、②文章のジャンルや文脈、③品詞と後ろに続く目的語・前置詞の3点から意味を決定する。",
            "formulas": [
                {"label": "account / address / subject", "expr": "account（数える・説明）→ 口座・請求書・割合を占める ／ address（真っ直ぐ向き合う）→ 住所・問題に対処する・演説 ／ subject（下に投げる）→ 主題・被験者・be subject to（影響を受けやすい）"},
                {"label": "appreciate / mean / yield", "expr": "appreciate（価値を認める）→ 評価・鑑賞・感謝・値上がり ／ mean（意図・真ん中）→ 意味する・意地悪な・平均の・means（手段/財産） ／ yield（差し出す）→ 産出する・屈する"},
                {"label": "decline / content / do", "expr": "decline（下に傾く）→ 減少する・断る ／ content（中身が満たされる）→ 内容・contents（目次）・満足している ／ do → 【自】十分である（will do）・【他】害を与える"},
                {"label": "和訳要注意7語", "expr": "figure（数字・人物・姿・図）・order（注文・命令・順序・秩序）・observe（観察・気づく・遵守）・charge（料金・責任・告発）・term（用語・期間・条件・間柄）・measure（測る・措置）・hold（保つ・開催・見なす）"},
            ],
            "steps": [
                "直訳して意味が通らない語に出会ったら、まず品詞（名詞か動詞か形容詞か）を確認する。",
                "動詞なら後ろの名詞（address a problem＝問題に対処、yield results＝結果を生む）や前置詞（account for＝説明する/占める、be subject to＝受けやすい）から意味を絞る。",
                "実験（subject＝被験者）、経済・支払（account＝請求書/口座）、学術（figure＝数値、term＝専門用語）など文章ジャンルとコアイメージを結びつける。",
            ],
            "example": {
                "problem": "The city council promised to address the shortage. / Online sales account for 40% of total revenue.",
                "solution": "1文目は後ろに名詞 the shortage（不足）が続く動詞の address なので「対処する・取り組む」。2文目は割合が続く account for なので「〜の割合を占める」。",
            },
            "tips": "和訳問題で「住所」「感謝する」「主題」など第1義をそのまま当てると大きく減点される。名詞の contents（目次）と形容詞の content（満足して）、means（単複同形の手段）の形にも注意しよう。",
            "keywords": ["多義語", "コアイメージ", "account", "address", "subject", "appreciate", "yield", "decline", "figure", "charge"],
            "question_ids": [
                "eigo_c2-025",
                "bk-eigo_c1-0129",
                "bk-eigo_c1-0138",
                "bk-eigo_c1-0139",
                "bk-eigo_c1-0380",
                "bk-eigo_c1-0399",
                "bk-eigo_c1-0528",
                "bk-eigo_c1-0633",
                "bk-eigo_c2-0052",
                "bk-eigo_c2-0104",
                "bk-eigo_c2-0147",
                "target1900-136-ej-c",
            ],
        },
        {
            "id": "eng-ext-confusable-words",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "紛らわしい英単語ペア",
            "title": "つづりが似ていて紛らわしい英単語ペア",
            "subtitle": "1〜2文字違い・語尾違いを品詞とコロケーションで完全区別",
            "summary": "共通テストの選択肢や私大の空所補充・英作文で狙われる酷似ペアは、つづりの丸暗記ではなく「品詞」「語尾の意味（-able / -ive / -al）」「よく共起する名詞や前置詞」とセットで押さえることでミスを根絶できる。",
            "formulas": [
                {"label": "動詞/名詞・前置詞ペア", "expr": "affect【動】影響する vs effect【名】影響・効果 ／ accept【動】受け入れる vs except【前】〜を除いて ／ advice【名・不可算】助言 vs advise【動】助言する ／ complain【動】vs complaint【名】"},
                {"label": "接頭・スペル違いペア", "expr": "adapt（適応する）vs adopt（採用・養子）vs adept（熟練した） ／ complement（補う＝complete仲間）vs compliment（賛辞） ／ principal（主要な・校長）vs principle（原則） ／ adverse（有害な）vs averse（嫌って）"},
                {"label": "-ic / -ical / -able / -ive 語尾ペア", "expr": "economic（経済の）vs economical（経済的な・節約） ／ historic（歴史に残る重要な）vs historical（歴史上の） ／ sensible（賢明な）vs sensitive（敏感な） ／ effective（効果的）vs efficient（効率的）"},
                {"label": "性格・尊重・自他・想像ペア", "expr": "considerable（かなりの）vs considerate（思いやりのある） ／ industrious（勤勉な）vs industrial（産業の） ／ respectable（立派な）・respectful（敬意を表す）・respective（それぞれの） ／ rise【自】vs raise【他】・lie【自】vs lay【他】 ／ imaginary（架空）・imaginative（想像力豊かな）・imaginable（想像できる限りの）"},
            ],
            "steps": [
                "空所の前後を見て、必要な品詞が動詞（affect, advise, complain）か名詞（effect, advice, complaint）か前置詞（except）かを先に確定する。",
                "形容詞の語尾が -able なら「〜できる/価値がある」（respectable＝尊敬に値する、considerable＝考慮に値するほどかなりの）、-ive なら「〜な性質」（sensitive＝感じやすい）、-ful なら「〜に満ちた」（respectful＝敬意に満ちた）と分解する。",
                "セットで出る定番表現（adapt to 〜、adopt a policy、economic growth vs an economical car、rise in the east vs raise a hand）を音声ごと記憶する。",
            ],
            "example": {
                "problem": "Buying a monthly pass is more (   ) than paying daily. / It was (   ) of her to check the forecast.",
                "solution": "1文目は「節約になる・割安な」の意味なので economical（× economic＝経済学上の）。2文目は「賢明な・分別のある」なので sensible（× sensitive＝敏感な）。",
            },
            "tips": "complement（e＝complete の仲間で「補う」）と compliment（i＝ほめ言葉）、principal（a＝主要な）と principle（le＝ルール・原則）、lie-lay-lain（横になる）と lay-laid-laid（置く）は正誤問題の最頻出トラップ。",
            "keywords": ["紛らわしい単語", "affect", "effect", "adapt", "adopt", "economical", "sensible", "sensitive", "considerable", "complement"],
            "question_ids": [
                "eigo_c1-009",
                "eigo_c2-009",
                "eigo_c2-017",
                "bk-eigo_c1-0089",
                "bk-eigo_c1-0090",
                "bk-eigo_c1-0237",
                "bk-eigo_c1-0317",
                "bk-eigo_c1-0318",
                "bk-eigo_c1-0319",
                "bk-eigo_c1-0320",
                "bk-eigo_c1-0321",
                "bk-eigo_c2-0066",
            ],
        },
        {
            "id": "eng-ext-etymology",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "目標語彙・語源推測",
            "title": "目標語数（4,000〜6,000語）と語源3ステップ推測法",
            "subtitle": "接頭辞・語根・接尾辞による未知語の意味と品詞の割り出し",
            "summary": "共通テストは4,000〜5,000語（NGSL約2,800語＋NAWL 963語で学術英文の約92%をカバー）、難関大は6,000語が目安。長文中の未知語は「①接頭辞（向き・否定）→ ②接尾辞（品詞）→ ③語根（核の意味）」の3ステップで意味の方向性を推測できる。",
            "formulas": [
                {"label": "接頭辞①（否定・分離・下）", "expr": "un-, in-/im-/il-/ir-, dis-（反対・否定）／ ab-（離れる）／ de-（下・除く）／ anti-（対抗）／ mis-（誤り）／ sub-（下：substitute, suppress, submit）"},
                {"label": "接頭辞②（方向・時間・統合）", "expr": "pre-（前）／ post-（後）／ pro-（前へ・支持）／ re-（再び・後ろ）／ ex-/e-（外へ：expire, extract）／ con-/com-（一緒に）／ super-/sur-（上・超：surpass）／ inter-（間）・intra-（内）／ trans-（越える）／ per-（通す）／ en-/em-（〜にする）"},
                {"label": "頻出語根22選", "expr": "spect（見る: inspect）・port（運ぶ: export）・duc/duct（導く: induce）・tract（引く: extract）・cept（つかむ）・ject（投げる: inject）・mit/miss（送る: submit）・pos（置く）・press（押す: suppress, oppress）・tain（保つ: sustain）・tend（伸ばす: extend）・sist（立つ）・cede/ceed（進む: precede）・dict（言う: predict）・fact/fect（作る）・form（形: transform）・pel（駆り立てる: compel）・scribe（書く）・sequ（続く: consequence）・struct（組む）・ven（来る）・cur（走る: currency）"},
                {"label": "接尾辞（品詞判定）", "expr": "名詞: -tion/-sion, -ment, -ity, -ness, -ance/-ence ／ 動詞: -ize, -ate, -ify, -en（harden, hasten） ／ 形容詞: -able/-ible, -ous, -ive, -al, -ful, -less ／ 副詞: -ly"},
            ],
            "steps": [
                "① 頭の接頭辞を切り離し、プラス/マイナスや方向（ex- 外へ、sub- 下へ、pre- 前へ、trans- 越えて）をつかむ。",
                "② お尻の接尾辞で文中の品詞（名詞・動詞・形容詞・副詞）を確定させる（空所補充では語根に飛びつかず品詞確認を優先）。",
                "③ 真ん中の語根のコアイメージを足し合わせる（例: ex 外＋spire 息＝息が切れる→期限が切れる、im 中＋ple 満たす＋ment＝実行する）。",
            ],
            "example": {
                "problem": "未知語 surpass, extract, consequence の意味をパーツ分解で推測せよ。",
                "solution": "sur-（超える）＋pass（通る）→「上回る」。ex-（外へ）＋tract（引く）→「引き出す・抜粋する」。con-（共に）＋sequ（続く）＋-ence（名詞）→「（結果として）続いて起こること＝結果・重大性」。",
            },
            "tips": "語根だけ覚えても品詞を見落とすと空所補充で失点する。まず接尾辞（-tion なら名詞、-ize/-ify/-en なら動詞、-ive/-ous/-able なら形容詞）で品詞を絞ってから語根を読むクセをつけよう。",
            "keywords": ["語源", "接頭辞", "接尾辞", "語根", "NGSL", "NAWL", "推測", "品詞判定"],
            "question_ids": [
                "target1900-910-ej-c",
                "target1900-1308-ej-c",
                "target1900-928-ej-c",
                "target1900-630-ej-c",
                "target1900-1525-ej-c",
                "target1900-1238-ej-c",
                "target1900-1827-ej-c",
                "target1900-519-ej-c",
                "target1900-1739-ej-c",
                "target1900-1405-ej-c",
                "target1900-1138-ej-c",
                "eiken_pre1_ex-1197-ej-c",
            ],
        },
        {
            "id": "eng-ext-tense-aux",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "時制と助動詞",
            "title": "状態動詞の制約・時制の一致例外と助動詞の重要慣用",
            "subtitle": "進行形不可の動詞・need not have p.p.・may well / would rather",
            "summary": "状態動詞の進行形禁止、現在完了と過去副詞（last year, ago）の共起禁止、時制の一致の5例外を押さえたうえで、〈助動詞＋have＋p.p.〉と読解頻出の助動詞慣用表現（may well / may as well / would rather / cannot ... too）を正確に使い分ける。",
            "formulas": [
                {"label": "状態動詞・現在完了・時制の一致5例外", "expr": "状態動詞（belong, resemble, know, believe, contain, own）は進行形不可（一時的態度の He is being rude. は例外） ／ last year・ago とは現在完了不可 ／ 時制の一致例外：①不変の真理 ②現在の習慣・状態 ③ことわざ ④歴史上の事実（常に過去形） ⑤仮定法"},
                {"label": "need not have p.p. vs didn't need to V", "expr": "need not have p.p.＝「〜する必要はなかったのに（実際はしてしまった）」 ／ didn't need to V＝「〜する必要がなかったので（しなかった）」"},
                {"label": "may well vs may as well vs would rather", "expr": "may well V＝「〜するのももっともだ／十分〜し得る」 ／ may as well V（as B）＝「（Bするくらいなら）〜した方がましだ（消極的選択）」 ／ would rather A (than B)＝「（Bより）むしろAしたい（積極的希望）」"},
                {"label": "cannot ... too 〜 ／ used to vs would", "expr": "cannot ... too 〜＝「いくら〜してもすぎることはない」 ／ used to V＝「昔の習慣＋昔の状態（There used to be...）」 vs would V＝「昔の不規則な習慣のみ（状態不可）」"},
            ],
            "steps": [
                "動詞が belong / resemble / know などの「状態」を表すなら、現在進行形（is knowing 等）を選ばず現在形にする。",
                "〈助動詞＋have＋p.p.〉は「現在から過去を振り返る推量・後悔」であり、特に「実際にしたか（need not have p.p.）」と「しなかったか（didn't need to V）」を文脈で切り分ける。",
                "may well（もっともだ＝納得）と may as well（〜した方がまし＝消極選択）、would rather（〜したい＝積極希望）と used to（状態OK）のニュアンスを判別する。",
            ],
            "example": {
                "problem": "We brought lots of food, but there was plenty already. We (   ) so much. / Our teacher said that the sun (   ) in the east.",
                "solution": "1文目は「持ってくる必要はなかったのに（実際持ってきてしまった）」なので need not have brought。2文目は「不変の真理」なので時制の一致の例外となり現在形 rises。",
            },
            "tips": "「歴史上の事実（The Meiji Restoration took place in 1868.）」は主節が過去形でも大過去（had taken）にせず過去形のままにするのが定番の正誤ポイント。",
            "keywords": ["状態動詞", "時制の一致", "need not have", "may well", "may as well", "would rather", "cannot too", "used to"],
            "question_ids": [
                "eigo_c1-046",
                "eigo_c1-131",
                "ronri_e1-048",
                "ronri_e1-052",
                "ronri_e1-059",
                "ronri_e1-060",
                "ronri_e1-070",
                "ronri_e1-077",
                "ronri_e1-084",
                "ronri_e1-085",
                "bk-ronri_e1-0279",
                "bk-ronri_e1-0359",
            ],
        },
        {
            "id": "eng-ext-subjunctive-present",
            "category": "english",
            "subjectName": "論理表現Ⅱ",
            "unitName": "仮定法",
            "title": "仮定法現在の「2つの意味」と使い分け",
            "subtitle": "suggest・insist の提案/要求（原形）vs 示唆/主張（直説法）",
            "summary": "提案・要求・忠告を表す動詞（suggest, insist, demand, propose, recommend, ask）や必要性の形容詞（essential, important, necessary, vital, imperative）の後ろの that 節では「そうすべきだ」という仮定法現在〈(should)＋動詞の原形〉を使う。ただし同じ suggest / insist でも「事実の示唆・主張」のときは通常の時制になる。",
            "formulas": [
                {"label": "仮定法現在の基本形", "expr": "提案・要求の V ＋ that S (should) ＋ 動詞の原形（主語が he/she でも三単現 -s 不可、否定は not＋原形、受身は be＋p.p.）"},
                {"label": "必須の形容詞構文", "expr": "It is essential / important / necessary / vital / imperative that S (should) ＋ 原形"},
                {"label": "suggest の2意味（超頻出ワナ）", "expr": "①「〜すべきだと提案する」→ that S (should) ＋ 原形 ／ ②「（事実・データが）〜を示唆する・ほのめかす」→ 通常の直説法（時制の一致あり）"},
                {"label": "insist の2意味（超頻出ワナ）", "expr": "①「〜すべきだと強く要求する」→ that S (should) ＋ 原形 ／ ②「〜は事実だと言い張る・主張する」→ 通常の直説法（時制の一致あり）"},
            ],
            "steps": [
                "suggest / insist / demand / recommend や It is essential that の直後の that 節を見たら、中身が「これからすべき行為（提案・要求・必要性）」か「すでに起きた事実や推測（示唆・主張）」かを確認する。",
                "「提案・要求・必要性」なら、主語が三人称単数でも主節が過去形でも、that 節内の動詞は必ず原形（または should＋原形）を選ぶ。",
                "「データの示唆（The report suggests that...）」や「無実の主張（He insisted that he was innocent.）」なら、仮定法現在にせず通常の時制の一致に従う。",
            ],
            "example": {
                "problem": "The doctor suggested that he (   ) smoking. / The witness insisted that he (   ) the suspect at midnight.",
                "solution": "1文目は「禁煙すべきだと提案した」なので仮定法現在の原形 stop（× stops / stopped）。2文目は「深夜に容疑者を見たと主張した（事実の主張）」なので過去完了の直説法 had seen。",
            },
            "tips": "suggest や demand は「suggest me to go」「demand us to leave」のように〈動詞＋人＋to不定詞〉の形をとれない点も同時に狙われる。必ず that 節（または suggest＋doing）にしよう。",
            "keywords": ["仮定法現在", "suggest", "insist", "demand", "recommend", "essential", "should", "動詞の原形"],
            "question_ids": [
                "ronri_e1-058",
                "ronri_e1-062",
                "ronri_e1-073",
                "ronri_e1-088",
                "bk-eigo_c1-0080",
                "bk-eigo_c1-0608",
                "bk-eigo_c1-0662",
                "bk-eigo_c1-0770",
                "bk-eigo_c2-0558",
                "bk-ronri_e1-0138",
                "bk-ronri_e1-0332",
                "bk-ronri_e2-0235",
            ],
        },
        {
            "id": "eng-ext-verbals-nuance",
            "category": "english",
            "subjectName": "論理表現Ⅰ・Ⅱ",
            "unitName": "準動詞（不定詞・動名詞・分詞）",
            "title": "準動詞の精密識別（動名詞・不定詞・感情分詞・付帯状況）",
            "subtitle": "意味が変わる6大動詞・notの位置・感情分詞・with＋O＋Cの語順",
            "summary": "「これから（未来）」は to不定詞、「今・過去・やめる・避ける」は動名詞という時間軸を押さえたうえで、両方をとって意味が変わる6大動詞、準動詞の否定語の位置、人を主語にする感情分詞、そして並べ替えで失点しやすい with＋O＋C の語順ルールを整理する。",
            "formulas": [
                {"label": "動名詞のみの拡張リスト", "expr": "MEGAFEPSDA（mind, enjoy, give up, avoid, finish, escape, put off, stop, deny, admit）＋ consider, suggest, postpone, delay, quit, risk, mention, appreciate, miss, imagine, recall, resist, can't stand"},
                {"label": "意味が変わる6大動詞", "expr": "remember / forget / regret ＋ doing（過去にしたこと） vs ＋ to do（これからすること・残念ながら〜する） ／ try ＋ doing（試しに） vs ＋ to do（努力） ／ stop ＋ doing（やめる） vs ＋ to do（立ち止まる） ／ go on ＋ doing（同じことを続ける） vs ＋ to do（次の動作へ移る）"},
                {"label": "準動詞の否定 ＆ 感情分詞", "expr": "否定の not は準動詞の直前（not to do / not doing） ／ 感情動詞（excite, surprise, bore, interest）は、人＝過去分詞（I was excited）、原因・モノ＝現在分詞（exciting news）"},
                {"label": "付帯状況 with ＋ O ＋ C", "expr": "with の直後は必ず名詞 O（× with flying hair → ○ with her hair flying）。O が「する」なら V-ing、「される」なら p.p.（with his arms folded）、形容詞・前置詞句（with his mouth full / with the TV on）も可"},
            ],
            "steps": [
                "動詞の目的語が「過去の事実」なら -ing、「これからの行為」なら to V と判断する（regret to inform ＝ 残念ながら〜をお知らせする）。",
                "感情を表す分詞で空所が問われたら、主語や修飾される名詞が「感情を抱く人（→ p.p.）」か「感情を引き起こすモノ・コト（→ V-ing）」かを確かめる。",
                "with 構文の並べ替えでは「with ＋ 名詞(O) ＋ 分詞/形容詞(C)」の順に並べ、O と C の能動・受動関係を確認する。",
            ],
            "example": {
                "problem": "He was (   ) to hear the news. [excite] / He sat with his legs (   ). [cross]",
                "solution": "1文目は主語が「人（He）」で感情を受け取る側なので excited（× exciting）。2文目は legs が「組まれる」受動関係なので過去分詞 crossed（× crossing）。",
            },
            "tips": "「be worth V-ing（〜する価値がある）」は to不定詞をとれない超頻出の動名詞構文（× worth to visit → ○ worth visiting）。前置詞 to＋V-ing（look forward to / be committed to）も混同しないこと。",
            "keywords": ["準動詞", "動名詞", "不定詞", "regret", "try", "go on", "感情分詞", "付帯状況", "worth"],
            "question_ids": [
                "ronri_e1-095",
                "ronri_e1-096",
                "ronri_e1-097",
                "ronri_e1-118",
                "ronri_e1-125",
                "ronri_e1-127",
                "ronri_e2-063",
                "ronri_e2-064",
                "ronri_e2-104",
                "ronri_e2-111",
                "bk-eigo_c1-0479",
                "bk-ronri_e1-0559",
            ],
        },
        {
            "id": "eng-ext-relative-adv",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "比較と関係詞",
            "title": "関係詞の応用5ルール（前置詞＋関係詞・連鎖・疑似・複合関係詞）",
            "subtitle": "all of whom・連鎖関係代名詞・however語順・疑似関係代名詞 as/than/but",
            "summary": "基本的な関係代名詞・関係副詞に加えて大学入試で差がつく5つの応用ルール（前置詞＋which/whom の制限、whose と数量＋of whom/which、I think 等の連鎖関係代名詞、however＋形容詞/副詞＋SV の語順、疑似関係代名詞 as/than/but）を系統立てて整理する。",
            "formulas": [
                {"label": "① 前置詞＋関係代名詞の制約", "expr": "前置詞直後は which / whom のみ（× in that, × to who）。句動詞（look after, take advantage of）は前置詞を前に出さず文末残置。ただし「名詞＋前置詞＋which＋to V」では前置詞を前置き"},
                {"label": "② whose と 数量＋of which/whom", "expr": "whose＋名詞（無冠詞）＝ the＋名詞＋of which ／ 2文をカンマだけでつなぐときは「, all of whom / , most of which」（× , all of them、and があれば , and all of them）"},
                {"label": "③ 連鎖関係代名詞", "expr": "関係代名詞＋（I think / believe / suppose）＋ V の形では、挿入の S＋V を括弧で外して主格（who / which）か目的格か判定する"},
                {"label": "④ 複合関係詞 ＆ ⑤ 疑似関係代名詞", "expr": "however ＋ 形容詞/副詞 ＋ S ＋ V（語順注意！） ／ as（such A as〜, the same A as〜）、than（more money than is needed）、but（There is no rule but has... ＝ 二重否定）"},
            ],
            "steps": [
                "前置詞の後ろなら即 that / who を除外し、which / whom を選ぶ（句動詞なら前置詞は動詞の後ろに残す）。",
                "関係詞直後に I think / he believed / everyone assumed と動詞 V が続いていたら、その「思う・言う系 S＋V」を括弧で飛ばし、直後の V の主語が欠けているなら主格 who（× whom）を入れる。",
                "カンマ前後のつなぎでは接続詞（and / but）の有無を見て、無ければ関係代名詞（all of whom）、あれば人称代名詞（and all of them）を選ぶ。",
            ],
            "example": {
                "problem": "The candidate (   ) I believe will win is experienced. / (   ) busy she may be, she reads daily.",
                "solution": "1文目は I believe を外すと ___ will win となり主格が欠けているため who（× whom）。2文目は形容詞 busy を直後に従える譲歩の複合関係副詞 However。",
            },
            "tips": "「There are very few students but have read it.（それを読んだことがない学生はほとんどいない）」のように、否定語＋名詞＋but＋V は「〜しない…はない」という二重否定の疑似関係代名詞になる。",
            "keywords": ["前置詞＋関係代名詞", "all of whom", "連鎖関係代名詞", "however", "疑似関係代名詞", "such as", "no rule but"],
            "question_ids": [
                "ronri_e1-149",
                "ronri_e1-175",
                "bk-eigo_c1-0658",
                "bk-eigo_c1-0776",
                "bk-eigo_c2-0614",
                "bk-eigo_c2-0663",
                "bk-ronri_e1-0542",
                "bk-ronri_e1-0575",
                "bk-ronri_e1-0733",
                "bk-ronri_e1-0757",
                "bk-ronri_e1-0779",
                "ct-ronri_e1-014",
            ],
        },
        {
            "id": "eng-ext-comparison",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "比較と関係詞",
            "title": "比較の重要構文（対象一致・倍数・no/not構文・クジラ構文）",
            "subtitle": "than that of・not more/less vs no more/less・相関比較・not so much A as B",
            "summary": "比較問題の2大減点要因は「比較対象の不一致」と「no / not を含む比較構文の意味取り違え」にある。not＝客観的な上限・下限、no＝差がゼロという強い感情の強調、というコア原則で全構文を整理する。",
            "formulas": [
                {"label": "比較対象の統一 ＆ 倍数", "expr": "The climate of Japan is milder than that of England（単数 that / 複数 those） ／ 倍数（twice / three times）＋ as ＋ 原級 ＋ as（× twice as longer as）"},
                {"label": "数量の上限・下限（not vs no）", "expr": "not more than N（多くても・せいぜい N）／ no more than N（たった N しか ＝ only） ／ not less than N（少なくとも N ＝ at least）／ no less than N（N もの＝多さの強調）"},
                {"label": "クジラ構文 ＆ 同等比較", "expr": "A is no more B than C is D（CがDでないのと同様、AもBではない）／ A is no less B than C is D（CがDであるのに劣らずAもBだ）"},
                {"label": "相関比較 ＆ AよりむしろB", "expr": "The ＋ 比較級 S V, the ＋ 比較級 S V（〜すればするほどますます…、× The longer and longer）／ not so much A as B（AというよりむしろB）"},
            ],
            "steps": [
                "than / as の前後で「何と何を比べているか」を確認し、気候・人口・法律などの名詞の重複を避ける単数 that / 複数 those の抜けがないか調べる。",
                "more / less の前が not なら客観的上限・下限（多くても／少なくとも）、no なら主観的な驚き（たった／〜もの）と訳し分ける。",
                "クジラ構文 A is no more B than C is D は文脈も確認し、C is D が「あり得ない例」であれば両者否定で訳す。",
            ],
            "example": {
                "problem": "A whale is (   ) a fish than a horse is. / The population of Tokyo is larger than (   ) of Osaka.",
                "solution": "1文目は「馬が魚でないのと同様にクジラも魚ではない」のクジラ構文なので no more。2文目は単数名詞 population を受ける比較対象の代名詞 that。",
            },
            "tips": "「not so much A as B」は後ろの B を強調して「AというよりむしろB」。ラテン系比較（senior / junior / superior / prefer A to B）は than ではなく前置詞 to を使う点も頻出。",
            "keywords": ["比較", "倍数", "no more than", "not more than", "no less than", "クジラ構文", "than that of", "not so much A as B"],
            "question_ids": [
                "eigo_c2-123",
                "eigo_c2-167",
                "ronri_e1-133",
                "ronri_e1-146",
                "ronri_e1-147",
                "ronri_e1-162",
                "ronri_e1-174",
                "bk-eigo_c1-0410",
                "bk-eigo_c1-0602",
                "bk-eigo_c1-0649",
                "bk-eigo_c1-0767",
                "bk-eigo_c2-0606",
            ],
        },
        {
            "id": "eng-ext-negation-ellipsis",
            "category": "english",
            "subjectName": "論理表現Ⅱ",
            "unitName": "倒置と強調",
            "title": "否定の範囲・譲歩のas倒置と省略・挿入の処理",
            "subtitle": "部分否定 vs 全否定・not...becauseの2解釈・無冠詞名詞＋as＋SV",
            "summary": "和訳や内容一致で意味を正反対に取り違える最大の原因が「否定のかかり方（部分否定・not...because）」と「語順の崩れ（譲歩のas倒置・省略・挿入）」である。形ごとの目印と元の語順への戻し方を確立する。",
            "formulas": [
                {"label": "部分否定 vs 全否定 ／ not...because", "expr": "部分否定：not all / not every / not always / not necessarily（すべてが〜とは限らない） vs 全否定：no / none / never / not ... any ／ not ... because（①理由で〜しない ②〜だからといって…ではない）"},
                {"label": "譲歩の as / though 倒置", "expr": "形容詞・副詞・無冠詞の単数可算名詞 ＋ as [though] ＋ S ＋ V（〜だけれども。× A brave soldier as he was → ○ Brave soldier as he was）"},
                {"label": "Not until 倒置 ＆ 主語修飾の非倒置", "expr": "Not until A ＋ 助動詞/be ＋ S ＋ V（主節が倒置、until 節内は普通語順）。ただし No student answered. / Only Maya noticed. のように主語自体を修飾するときは倒置しない"},
                {"label": "省略と挿入の復元", "expr": "when / while / if / unless ＋ 分詞・形容詞（S＋be動詞の省略：If possible, While living in London）／ カンマ・ダッシュ・I think は括弧で抜いて主語と動詞を先につかむ"},
            ],
            "steps": [
                "not と all / every / always / necessarily が同じ文にあれば「部分否定（すべてが〜というわけではない）」として訳し、全否定と混同しない。",
                "文頭に「形容詞 / 副詞 / 冠詞のない単数名詞 ＋ as」が来たら譲歩（〜だけれども）と即断し、名詞の前に a/an を入れないよう注意する。",
                "when / while / if / unless の直後にいきなり形容詞や分詞（When young / Unless invited）があれば、主節の主語＋be動詞が省略されていると補って能動・受動を判断する。",
            ],
            "example": {
                "problem": "(   ) as he was, he didn't enter the cave. [a brave man] / While (   ) in London, she visited museums. [live]",
                "solution": "1文目は譲歩の倒置で先頭に出る可算単数名詞は無冠詞にするため Brave man（× A brave man）。2文目は While (she was) living in London の省略なので living。",
            },
            "tips": "not ... just because や後ろに but because ... が続くときは「〜だからといって…したわけではない（否定は because 節全体にかかる）」と確定できる。二重否定（There is no rule but has... / without）も必ず肯定へ換算する。",
            "keywords": ["部分否定", "二重否定", "not because", "譲歩のas", "無冠詞名詞", "Not until", "省略", "挿入"],
            "question_ids": [
                "ronri_e2-131",
                "ronri_e2-133",
                "ronri_e2-135",
                "ronri_e2-151",
                "ronri_e2-158",
                "ronri_e2-170",
                "bk-ronri_e1-0681",
                "bk-ronri_e1-0735",
                "bk-ronri_e1-0783",
                "bk-ronri_e1-0793",
                "bk-ronri_e2-0544",
                "bk-ronri_e2-0715",
            ],
        },
        {
            "id": "eng-ext-verb-patterns",
            "category": "english",
            "subjectName": "論理表現Ⅰ・Ⅱ",
            "unitName": "動詞の語法5大ワナ",
            "title": "動詞の語法5大ワナ（自他・SVOO不可・V＋人＋to不可・前置詞型）",
            "subtitle": "DMERR-AA・explain/provide型・rob/blame/regard/consider・使役知覚",
            "summary": "正誤問題・並べ替え・英作文で最も失点が多いのが日本語の感覚とズレる動詞の語法である。①自他混同、②SVOO不可動詞、③V＋人＋to V不可動詞、④奪取・非難・認識の前置詞、⑤使役・知覚動詞SVOCの5大ワナを型で暗記する。",
            "formulas": [
                {"label": "① 前置詞不要の他動詞 vs 必須の自動詞", "expr": "他動詞（前置詞×）：discuss, mention, enter, reach, resemble, approach, attend（DMERR-AA）＋ marry, answer, obey ／ 自動詞（前置詞○）：apologize to 人 for 事, complain about/of, graduate from, reply to, object to, participate in"},
                {"label": "② SVOO（動詞＋人＋物）不可の動詞", "expr": "to型（V＋物＋to＋人）：explain, suggest, introduce, announce, say, describe, propose, mention, report（× explain me the reason → ○ explain the reason to me） ／ with型：provide / present 人 with 物"},
                {"label": "③ 動詞＋人＋to V 不可の動詞", "expr": "× suggest / recommend / propose / demand / hope / prevent / prohibit / promote / ensure / explain ＋ 人 ＋ to V → that節（仮定法現在等）や prevent 人 from -ing を使う（want は逆で want that SV 不可）"},
                {"label": "④ 奪取・非難・通知・認識 ＆ ⑤ 使役知覚", "expr": "奪取：rob / deprive / rid A（人・場所）of B（物）（× rob 物 from 人） ／ 非難感謝：blame / thank / praise A for B、accuse A of B ／ 通知：inform / convince / remind A of/that ／ 認識：regard / view / see / think of A as B（consider は as 不要が基本） ／ 使役知覚：make / let / have / see / hear ＋ O ＋ 原形"},
            ],
            "steps": [
                "日本語で「〜について議論する」「〜と結婚する」「〜に似ている」と言う動詞（discuss, marry, resemble, attend）に about / with / to を付けていないかチェックする。",
                "「人＋モノ」や「人＋to V」を直後に置く動詞が explain / suggest / demand / hope / prevent なら誤り。to 人／that 節／from -ing に書き換える。",
                "「奪う系（rob, deprive）」と「責める系（accuse）」は前置詞 of、「理由（blame, thank）」は for、「みなす（regard, view）」は as を組み合わせる（steal は steal 物 from 人）。",
            ],
            "example": {
                "problem": "The thief (   ) the bank of a million yen. / Can you explain the rule (   ) me?",
                "solution": "1文目は「人・場所＋of＋金品」の形をとる rob の過去形 robbed（× stole）。2文目は SVOO を作れない explain なので to me。",
            },
            "tips": "make / let / have / see / hear の能動態では原形不定詞を使う（× made his son to apologize → ○ made his son apologize）。ただし受動態（be made to V）と get（get O to V / p.p.）では to が復活する点も要確認。",
            "keywords": ["動詞の語法", "自動詞", "他動詞", "SVOO", "explain", "suggest", "rob", "deprive", "regard", "使役動詞"],
            "question_ids": [
                "eigo_c1-052",
                "eigo_c1-054",
                "eigo_c2-036",
                "eigo_c2-126",
                "eigo_c2-139",
                "eigo_c2-144",
                "eigo_c2-163",
                "bk-eigo_c1-0240",
                "bk-eigo_c1-0252",
                "bk-ronri_e1-0064",
                "bk-ronri_e1-0129",
                "bk-ronri_e1-0161",
            ],
        },
        {
            "id": "eng-ext-noun-article",
            "category": "english",
            "subjectName": "論理表現Ⅰ",
            "unitName": "名詞・冠詞・主語と動詞の一致",
            "title": "名詞・冠詞の語法と主語・動詞の単複一致",
            "subtitle": "不可算名詞の鉄則・the/a number of・単複で意味が変わる名詞",
            "summary": "正誤問題の出題頻度トップクラスが「主語と動詞の単複一致」と「数えられない名詞（不可算名詞）の扱い」である。さらに単数と複数、可算と不可算で意味が大きく変わる名詞を知っておくと和訳・空所補充の精度が飛躍する。",
            "formulas": [
                {"label": "主語と動詞の単複一致", "expr": "One of the 複数名詞 ＋ 単数V（× One of the most famous mountain） ／ The number of 複数名詞（〜の数）＋ 単数V vs A number of 複数名詞（たくさんの〜）＋ 複数V ／ not only A but also B は B に一致"},
                {"label": "不可算名詞の鉄則", "expr": "information, advice, knowledge, homework, luggage, baggage, furniture, equipment, traffic, weather, wildlife, waste, news は a/an・複数 -s・many・fewer 不可（× two luggages, × fewer waste → ○ a piece of advice, less waste）"},
                {"label": "集合名詞の単複", "expr": "police, cattle, people（人々）は常に複数扱い（The police are...） ／ family, team, class は「1つのまとまり」なら単数、「メンバー1人ひとり」なら複数扱い"},
                {"label": "単複・可算不可算で意味が変わる名詞", "expr": "good（善・利益）vs goods（商品）／ custom（習慣）vs customs（税関・関税）／ manner（方法）vs manners（礼儀）／ arm（腕）vs arms（武器）／ authority（権力）vs authorities（当局）／ letter（文字）vs letters（文学）／ cloth（布）vs clothes（衣服）／ room（余地）vs a room（部屋）／ company（同席）vs a company（会社）"},
            ],
            "steps": [
                "主語に of 句がくっついているときは、「of の前の核となる名詞」に合わせて動詞の単複を決める（One of ... → 単数、The number of ... → 単数）。",
                "information / advice / luggage / wildlife / traffic などの不可算名詞に a や -s、many / fewer が付いていたら即座に誤りと見抜く（数えるときは a piece of 〜）。",
                "customs（税関）、authorities（当局）、manners（礼儀）、goods（商品）など複数形で別の意味になる語は、文脈に応じて訳を切り替える。",
            ],
            "example": {
                "problem": "The number of students (is / are) increasing. / Mount Fuji is one of the most famous (mountain / mountains) in Japan.",
                "solution": "1文目は「生徒の数（The number）」が主語なので単数扱い is。2文目は「最も有名な山々のうちの1つ（one of the ＋ 複数名詞）」なので mountains。",
            },
            "tips": "「news」「physics」「mathematics」「economics」など語尾が -s でも単数扱いになる名詞と、「police」「cattle」「people」のように -s がなくても複数扱いになる名詞の対比に注意しよう。",
            "keywords": ["不可算名詞", "単複一致", "One of the", "The number of", "A number of", "集合名詞", "advice", "luggage", "customs"],
            "question_ids": [
                "eigo_c1-006",
                "eigo_c1-056",
                "eigo_c1-171",
                "bk-eigo_c1-0221",
                "bk-eigo_c1-0226",
                "bk-eigo_c1-0236",
                "bk-eigo_c1-0416",
                "bk-eigo_c1-0491",
                "bk-eigo_c1-0493",
                "bk-eigo_c1-0521",
                "bk-eigo_c2-0494",
                "bk-ronri_e1-0648",
            ],
        },
        {
            "id": "eng-ext-adj-prep-conj",
            "category": "english",
            "subjectName": "論理表現Ⅰ・英語コミュニケーションⅠ",
            "unitName": "形容詞・前置詞・接続詞の語法",
            "title": "形容詞の語法（位置・人主語不可）と前置詞・接続詞の区別",
            "subtitle": "convenient型・a-形容詞・present/concernedの位置・during vs while",
            "summary": "「私は便利だ」「Almost students」など日本語直訳から生まれる形容詞・副詞ミスと、同じ意味でも後ろに名詞（句）を置く「前置詞」と S＋V（節）を置く「接続詞」の取り違えを一気に解消する。",
            "formulas": [
                {"label": "人を主語にできない形容詞 ＆ 位置制限", "expr": "convenient, necessary, dangerous, easy, difficult, hard, possible, comfortable は「It is 形容詞 for 人 to V」（タフ構文は例外） ／ 叙述専用（be動詞の後ろのみ）：afraid, alike, alive, alone, ashamed, asleep ／ 限定専用（名詞の前のみ）：former, latter, living, golden"},
                {"label": "前置 vs 後置で意味が変わる形容詞", "expr": "present（前：現在の ／ 後：出席している）／ concerned（前：心配している ／ 後：関係している）／ responsible（前：責任感のある ／ 後：責任がある）／ certain（前：ある〜 ／ 補語：確かな）／ late（前：故〜 ／ 補語：遅れている）"},
                {"label": "コロケーションと副詞 almost", "expr": "数・量の大小は large / small（× high population）、値段・給料の高低は high / low（× cheap salary） ／ almost は副詞のため名詞直前不可（× Almost students → ○ Most students / Almost all students）"},
                {"label": "前置詞（＋名詞）vs 接続詞（＋S＋V）", "expr": "間：during（特定の期間＋名詞）vs while（S＋V）／ 逆接：despite, in spite of（× despite of）vs although, though（× Although..., but...）／ 理由：because of, due to, owing to, on account of vs because, since, as, now that ／ 期限 vs 継続：by（までに）vs until（までずっと）"},
            ],
            "steps": [
                "空所や下線部の後ろが「名詞だけ（または動名詞）」なら前置詞（during, despite, because of, due to）、「主語＋動詞（S＋V）」なら接続詞（while, although, because）を選ぶ。",
                "convenient / possible / difficult の主語が人（I, He）になっていたら、タフ構文（This book is easy to read.）でない限り誤りと見抜く。",
                "afraid / alive / alone は名詞の直前に置かない（× an alive fish → ○ a living fish）。almost の直後に直接名詞が来ていれば most または almost all に直す。",
            ],
            "example": {
                "problem": "(During / While) my stay in Kyoto... / (Despite / Although) the strong wind, we went hiking.",
                "solution": "どちらも後ろが「名詞句（my stay / the strong wind）」で S＋V ではないため、前置詞の During と Despite（または In spite of）を選ぶ。",
            },
            "tips": "「Although it was raining, but we went out.」のように接続詞 although と but を1つの文に2つ重ねるミス、および「during three days（× → ○ for three days）」の区別は共通テスト・私大を問わず超頻出。",
            "keywords": ["形容詞の語法", "convenient", "alive", "almost", "during", "while", "despite", "although", "due to", "until"],
            "question_ids": [
                "eigo_c1-062",
                "eigo_c1-074",
                "eigo_c1-104",
                "eigo_c1-107",
                "eigo_c1-108",
                "eigo_c1-163",
                "eigo_c1-168",
                "eigo_c1-173",
                "eigo_c2-049",
                "bk-eigo_c1-0295",
                "bk-eigo_c1-0323",
                "bk-eigo_c1-0503",
            ],
        },
        {
            "id": "eng-ext-phrasal-paraphrase",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "句動詞と1語動詞言い換え",
            "title": "句動詞の空間イメージ・語順ルールと1語動詞言い換え",
            "subtitle": "put it off vs look after him・長文パラフレーズ頻出ペア15組",
            "summary": "句動詞は「基本動詞の動き×副詞・前置詞の空間矢印（off＝離す、up＝持ち上げる・完了、over＝乗り越える）」で記憶し、代名詞を挟める型と挟めない型の語順ルールを守る。さらにマーク長文の選択肢で直結する「句動詞 ⇔ 1語動詞」の言い換えペアを押さえる。",
            "formulas": [
                {"label": "語順ルール（代名詞の位置が決め手）", "expr": "動詞＋副詞（挟める型：put off, call off, turn down, carry out, give up）→ 名詞は前後OK、代名詞（it, them）は必ず間に挟む（○ put it off / × put off it） ／ 動詞＋前置詞（挟めない型：look after, look into, get over, run into, deal with, rely on）→ 代名詞でも必ず後ろ（○ look after him）"},
                {"label": "3語句動詞の必須セット", "expr": "put up with（我慢する＝tolerate）、look forward to（楽しみに待つ）、get away with（罰を免れる）、catch up with（追いつく）、get rid of（取り除く）"},
                {"label": "1語動詞言い換えペア①", "expr": "put off ⇔ postpone / delay（延期） ／ call off ⇔ cancel（中止） ／ account for ⇔ explain（説明・占める） ／ look into ⇔ investigate / examine（調査） ／ put up with ⇔ tolerate / endure（我慢） ／ take part in ⇔ participate in（参加） ／ bring about ⇔ cause / lead to / result in（引き起こす）"},
                {"label": "1語動詞言い換えペア②", "expr": "carry out ⇔ execute / conduct（実行） ／ come up with ⇔ devise / invent（思いつく） ／ turn down ⇔ reject / refuse（断る） ／ run into ⇔ encounter（偶然出会う） ／ get over ⇔ overcome（乗り越える） ／ take over ⇔ assume / succeed（引き継ぐ） ／ take advantage of ⇔ utilize / exploit（利用） ／ take A into account ⇔ consider（考慮）"},
            ],
            "steps": [
                "句動詞は「put（置く）＋off（予定から離す）＝延期する」「call（呼び出しを）＋off（取り消す）＝中止する」のように空間イメージで区別する。",
                "並べ替えで目的語が代名詞（it / them）のとき、後ろの語が副詞（off, down, out, up）なら動詞と副詞の間に挟み、前置詞（into, over, after, with）なら後ろに置く。",
                "長文読解では本文の句動詞（carry out / turn down / put off）が選択肢で硬い1語動詞（conduct / reject / postpone）に言い換えられる前提で読み進める。",
            ],
            "example": {
                "problem": "We had to (   ) the picnic because of the storm.（中止する） / Heavy rain (   ) the cancellation.（引き起こした）",
                "solution": "1文目は「中止する」なので call off（⇔ cancel、延期する put off と混同注意）。2文目は「引き起こす」なので brought about（⇔ caused / led to）。",
            },
            "tips": "「turn down」は音量を下げるだけでなく「申し出・提案を断る（reject / refuse）」の意味で長文に頻出。「get over（乗り越える）」と「run into（偶然出会う）」は動詞＋前置詞型なので it を間に挟めない。",
            "keywords": ["句動詞", "言い換え", "put off", "call off", "bring about", "carry out", "come up with", "turn down", "get over", "postpone"],
            "question_ids": [
                "eigo_c1-034",
                "eigo_c2-021",
                "eigo_c2-022",
                "eigo_c2-026",
                "bk-eigo_c1-0004",
                "bk-eigo_c1-0018",
                "bk-eigo_c1-0055",
                "bk-eigo_c1-0058",
                "bk-eigo_c1-0062",
                "bk-eigo_c1-0087",
                "bk-eigo_c1-0215",
                "bk-eigo_c1-0235",
            ],
        },
        {
            "id": "eng-ext-discourse-markers",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "論理接続・ディスコースマーカー",
            "title": "ディスコースマーカー8分類と群接続詞・what慣用表現",
            "subtitle": "長文の展開予測（逆接・対比・因果・要約等）と as long as / as far as",
            "summary": "ディスコースマーカー（論理のつなぎ言葉）を8分類で把握すると、1語ずつ訳さなくても「次に逆接・筆者の主張が来る」「ここは具体例・言い換えだ」と長文の展開を予測できる。あわせて誤訳しやすい群前置詞・群接続詞・what 慣用表現を整理する。",
            "formulas": [
                {"label": "論理展開①（逆接・対比・例示・因果）", "expr": "1.逆接：but, however, yet, conversely, on the contrary ／ 2.対比：while, whereas, by contrast, on the other hand, unlike ／ 3.例示：for example, for instance, such as ／ 4.因果：原因（because, since, now that, due to）→ 結果（so, therefore, hence, consequently, thus, that is why）／ A result in B（A→B）vs B result from A（B←A）"},
                {"label": "論理展開②（要約・類似・追加・譲歩）", "expr": "5.言い換え・要約：in other words, namely, that is to say, in short, in brief ／ 6.類似：similarly, likewise, equally, in the same way ／ 7.追加：in addition, besides, moreover, as well as, not only A but also B ／ 8.譲歩：although, though, even if, albeit, while"},
                {"label": "群前置詞 ＆ 群接続詞の重要対比", "expr": "群前置詞：as of（〜時点で）、regardless of（〜に関係なく）、in case of（〜の場合）、instead of、apart/aside from ／ 群接続詞：as long as（条件：〜する限り）vs as far as（範囲：〜する限り）、now that（今や〜なので）、unless（〜でない限り）、provided that（もし〜なら）、in case（〜する場合に備えて）"},
                {"label": "和訳で差がつく慣用表現", "expr": "if any（たとえあるとしても）vs if anything（どちらかといえば） ／ let alone / not to mention（〜は言うまでもなく） ／ what is called（いわゆる）・what is 比較級（さらに〜なことに）・what S is（今のS）・what with A and B（AやらBやらで）・A is to B what C is to D（A:B = C:Dの関係）"},
            ],
            "steps": [
                "長文では「逆接（however, yet）」の後ろに筆者の本論、「言い換え（in other words, that is to say）」の後ろに設問の根拠が来ると予測して印を付ける。",
                "因果関係（result in / bring about vs result from）では、原因と結果の矢印の向き（A→B か B←A か）を取り違えないよう本文と選択肢を照合する。",
                "as long as（条件・期間）と as far as（知識・視界の範囲）、if any（あるとしても）と if anything（どちらかと言えば）を文脈で使い分ける。",
            ],
            "example": {
                "problem": "He is a polyglot; (   ), he can speak five languages. / She can't even ride a bicycle, (   ) alone drive a sports car.",
                "solution": "1文目は前文の言い換えなので in other words（namely / that is to say の仲間）。2文目は「〜は言うまでもなく」の let alone。",
            },
            "tips": "「hence」「thus」「therefore」は順接の結果（したがって）であり、逆接（それにもかかわらず）ではない。「unless（＝if ... not）」や「in case（〜するといけないから）」の後ろの節には未来の will を使わない。",
            "keywords": ["ディスコースマーカー", "逆接", "対比", "因果", "言い換え", "as long as", "as far as", "let alone", "what with", "regardless of"],
            "question_ids": [
                "eigo_c1-044",
                "eigo_c1-076",
                "eigo_c1-120",
                "eigo_c1-128",
                "eigo_c1-132",
                "eigo_c1-137",
                "eigo_c1-140",
                "eigo_c2-028",
                "eigo_c2-140",
                "bk-eigo_c1-0647",
                "bk-eigo_c1-0669",
                "bk-eigo_c2-0547",
            ],
        },
        {
            "id": "eng-ext-reading-identifiers",
            "category": "english",
            "subjectName": "英語コミュニケーションⅡ・論理表現Ⅱ",
            "unitName": "英文解釈・精読構文",
            "title": "精読4手順・4大識別（it/that/as/what）と無生物主語・名詞構文",
            "subtitle": "動詞数−1＝接続詞関係詞数・同格vs関係詞・of句の主語/目的語判定",
            "summary": "長い1文を構造から読み解く4手順、入試頻出の「4大識別（it / that / as / what）」、そして直訳すると不自然になる「無生物主語構文」「名詞構文（動詞由来の名詞＋of）」「同格4パターン」の攻略法をまとめる。",
            "formulas": [
                {"label": "精読4手順", "expr": "①「述語動詞Vの数 − 1 ＝ 接続詞・関係詞の数（省略含む）」でメインのVを特定 ／ ② SVOC と M（修飾）・挿入を括弧で分離 ／ ③ and/but/or は後ろの形を見て前へ同じ品詞のペアを探す ／ ④ 修飾先（分詞・前置詞句）は直前だけでなく2候補以上比べる"},
                {"label": "4大識別（it / that / as / what）", "expr": "it：①代名詞 ②形式主語（It is 形 that 完全文/to V）③形式目的語（make/find/think it C to V/that）④強調構文（It is と that を消して文成立） ／ that：①指示語 ②名詞節（〜ということ）③同格（fact/news＋that＋完全文）④関係代名詞（不完全文）⑤強調・so...that ／ as：①前置詞（〜として）②接続詞（時/理由/比例/様態）③譲歩倒置 ④省略 ⑤疑似関係詞 ／ what：①関係代名詞（〜すること・もの）②間接疑問（何が/何を）③what＋名詞 ④慣用"},
                {"label": "無生物主語の訳出", "expr": "無生物 S ＋ make/allow/enable ＋ 人 ＋ to V →「Sのおかげで／によって、人は〜できる」 ／ S ＋ prevent/keep/stop 人 from -ing（rob/deprive 人 of A）→「Sのせいで、人は〜できない（Aを奪われる）」"},
                {"label": "名詞構文 ＆ 同格4パターン", "expr": "自動詞名詞（arrival/growth of X）→「Xが到着/成長すること（of以下が主語）」 ／ 他動詞名詞（city's repair of bridge / repair of bridge by city）→ 所有格・by句が主語、of以下が目的語（曖昧時は文脈で両方検討） ／ 同格4型：カンマ・of（A=B）・that（完全文）・ダッシュ/コロン"},
            ],
            "steps": [
                "長い文で迷ったら、まず述語動詞(V)の数を数え、等位接続詞 and/but/or は「後ろから前へ」同じ文法パーツのペアを特定する。",
                "名詞＋that の後ろに主語・目的語の欠けがなければ「同格（〜という名詞）」、欠けがあれば「関係代名詞」と即座に見分ける（× The rumor which he will resign）。",
                "無生物主語（Ten minutes earlier would have... / What brought you...?）は原因・きっかけ・手段（「〜のせいで／おかげで／何がきっかけで」）として副詞的に訳し、人を主語に据える。",
            ],
            "example": {
                "problem": "The news (   ) our team won surprised everyone. / Five minutes earlier (   ) have saved us from missing the flight.",
                "solution": "1文目は our team won が完全文（欠けなし）なので同格の接続詞 that（× which）。2文目は無生物主語 Five minutes earlier が仮定法条件を兼ねるため would。",
            },
            "tips": "形容詞が名詞を挟んで後ろにかかる場合（the changes in the lives of farmers brought about by the new railway）は、直前の名詞（farmers）に飛びつかず意味が通る先（changes）を2候補以上比べよう。",
            "keywords": ["英文解釈", "4大識別", "it", "that", "as", "what", "無生物主語", "名詞構文", "同格", "形式目的語"],
            "question_ids": [
                "eigo_c2-149",
                "eigo_c2-162",
                "ronri_e1-043",
                "ronri_e2-041",
                "ronri_e2-139",
                "ronri_e2-146",
                "ronri_e2-162",
                "ronri_e2-165",
                "ronri_e2-166",
                "ronri_e2-169",
                "bk-ronri_e2-0765",
                "bk-ronri_e2-0796",
            ],
        },
        {
            "id": "eng-ext-translation-deduction",
            "category": "english",
            "subjectName": "英語コミュニケーションⅡ",
            "unitName": "記述和訳・国公立二次攻略",
            "title": "記述和訳3ステップと減点10ポイント攻略",
            "subtitle": "構造直訳→多義語・指示語決定→自然化と国公立二次の要約・説明型",
            "summary": "国公立二次などの記述和訳は「部分点の積み上げ（減点方式）」で採点される。いきなり意訳せず「①構造直訳 → ②多義語と指示語の決定 → ③不自然な箇所の調整」の3ステップで書き、10の典型的な減点ポイントを潰すことで安定して得点できる。",
            "formulas": [
                {"label": "和訳3ステップ", "expr": "Step1：SVOC と修飾関係を崩さず直訳を作る → Step2：多義語・熟語・指示語の意味を文脈で確定する → Step3：無生物主語や名詞構文など意味が通りにくい場所だけ自然な日本語に調整する"},
                {"label": "大減点5項目（文の構造ミス）", "expr": "①主語と動詞の取り違え ②修飾のかかり先ミス ③部分否定・否定範囲の誤読 ④クジラ構文・The比較級, the比較級の崩壊 ⑤助動詞や仮定法（Without...would等）のニュアンス脱落"},
                {"label": "小減点5項目（語句・書き方ミス）", "expr": "⑥程度・限定語（largely, though not entirely, only, even, merely, rarely, at least）の訳抜け ⑦多義語を第1義のまま訳す ⑧指示語の勝手な改変・脱落 ⑨原文にない語の追加・勝手な要約（Few would deny→誰でも） ⑩訳の2つ並記・カッコ逃げ"},
                {"label": "指示語ルール ＆ 二次記述型", "expr": "指示語は「指示内容を明らかにして」の指定があれば直前文を名詞化して補い、指定なしなら勝手な推測で元構文を消さない ／ 要約：筆者の主張1文＋理由2つ ／ グラフ英作：増減説明(1)：原因と考察(2)"},
            ],
            "steps": [
                "下線部の主語(S)と述語動詞(V)に印を付け、修飾先は2候補以上比較し、否定・比較・仮定法のニュアンスを文末に確実に入れる。",
                "英語の単語を1つずつ指差し確認しながら、only / merely / rarely / largely / at least などの限定語・副詞の訳抜けがないか点検する。",
                "多義語や訳語は「独自性（個性）」のようにカッコ書きで逃げず、文脈に最も合う1つの日本語に決め切る。",
            ],
            "example": {
                "problem": "However hard you may try to predict the future, unexpected events will always occur. の和訳で注意すべき点は？",
                "solution": "譲歩（However＋副詞＋S may V＝どれほど〜しても）と頻度副詞 always（常に）を落とさず、「どれほど懸命に未来を予測しようとしても、予期せぬ出来事は常に起こるものだ」と忠実に訳す。",
            },
            "tips": "「Few would deny ...（否定する人はほとんどいないだろう）」を「誰でも認める」と言い換えすぎたり、Without 仮定法の「〜だろう」を「〜だ」と言い切ったりすると減点対象になる。原文の主張の強さを変えないのが鉄則。",
            "keywords": ["記述和訳", "減点ポイント", "直訳", "指示語", "程度副詞", "多義語", "要約", "国公立二次"],
            "question_ids": [
                "hs-eigo_c1-014",
                "hs-eigo_c2-006",
                "hs-eigo_c2-011",
                "ct-ronri_e2-006",
                "ct-ronri_e2-008",
                "bk-eigo_c1-0135",
                "bk-eigo_c1-0136",
                "bk-eigo_c1-0137",
                "bk-eigo_c1-0406",
                "bk-eigo_c1-0673",
                "bk-eigo_c2-0676",
                "bk-ronri_e2-0237",
            ],
        },
        {
            "id": "eng-ext-reading-error-strategy",
            "category": "english",
            "subjectName": "英語コミュニケーションⅠ・Ⅱ",
            "unitName": "長文言い換え・正誤・本番戦略",
            "title": "マーク長文の言い換え・正誤7項目チェックと本番戦略",
            "subtitle": "パラフレーズ4型・正誤問題チェック手順・共通テスト80分/5,600語攻略",
            "summary": "共通テスト（80分・約5,600語・目標140〜150 WPM）や私大マーク長文では「本文と同じ単語が並ぶ選択肢」を疑い、4つの言い換えパターンで根拠を照合する。正誤問題は感覚に頼らず毎回同じ7項目チェック順で検証する。",
            "formulas": [
                {"label": "マーク長文の言い換え4パターン", "expr": "①品詞変化（decide ⇔ decision） ②同義置換（put off ⇔ change schedule、buy ⇔ purchase） ③具体 ⇔ 抽象（金曜早閉め ⇔ change、全体要旨は狭すぎ/広すぎを消去） ④数字・否定・時制（not all ⇔ some、a quarter ⇔ 25%）"},
                {"label": "正誤問題3手順・7項目チェック", "expr": "手順1：下線部前に文のSとVを特定 → 手順2：①SV一致 → ②時制 → ③動詞の形・自他 → ④名詞の数 → ⑤関係詞 → ⑥比較 → ⑦形容詞・副詞・準動詞の7順で点検 → 手順3：「正しくはこう直す」を言語化"},
                {"label": "実用文書 ＆ WPM 3段階突破法", "expr": "実用文書：締切日・対象者・限定語（weekends only 等）・脚注に最初に印を付ける ／ WPM：75→100（単語即答 2〜3ヶ月）→ 100→120（チャンク読み＋設問先読み）→ 120→150（多読＋時間計測、音声シャドーイング活用）"},
                {"label": "共通テスト配点・時間配分戦略", "expr": "全8問44マーク（約5,600語、読む時間約38分＝140〜150 WPM目標）。第1〜3問（計27点）を素早く処理し、1マーク平均3.0点の第4問（12点）と後半第5〜8問（計61点・第8問17点）に時間と集中力を残す"},
            ],
            "steps": [
                "長文の設問が「何を聞いているか」を1行でつかんでから本文に戻り、意味の向き（＋/−、増/減）と強さが一致する言い換え選択肢を選ぶ。",
                "正誤問題では「なんとなく変」で選ばず、毎回「①SV一致→②時制→③動詞の型→④名詞の数→⑤関係詞→⑥比較→⑦準動詞・形容詞/副詞」の順に機械的に走査する。",
                "共通テストの第8問や資料比較問題では、先に設問を見て「誰の意見とどの資料・注意書きを見比べるか」を絞ってから読み始める。",
            ],
            "example": {
                "problem": "正誤判定：The fact which he passed the exam surprised nobody. / A brave soldier as he was, he felt nervous.",
                "solution": "7項目チェックを適用すると、1文目は⑤関係詞（完全文が続く同格なので which → that）、2文目は④名詞・冠詞（譲歩の倒置で先頭の単数可算名詞は無冠詞にするため A を削除）と明確に修正できる。",
            },
            "tips": "実用文書（チラシ・料金表・イベント案内）での失点のほとんどは「対象年齢・曜日限定・ただし書き（脚注）」の見落としによるもの。本文と選択肢で数字・条件を照合するときは必ず全条件に印を付けよう。",
            "keywords": ["パラフレーズ", "言い換え", "正誤問題", "7項目チェック", "共通テスト", "WPM", "実用文書", "時間配分"],
            "question_ids": [
                "ct-eigo_c1-001",
                "ct-eigo_c1-005",
                "ct-eigo_c2-013",
                "bk-eigo_c1-0097",
                "bk-eigo_c1-0142",
                "bk-eigo_c1-0314",
                "bk-eigo_c1-0403",
                "bk-eigo_c1-0672",
                "bk-eigo_c2-0678",
                "bk-ronri_e1-0160",
                "bk-ronri_e2-0220",
                "bk-ronri_e2-0750",
            ],
        },
    ]


def build_english_extension_items() -> list[dict[str, Any]]:
    """拡張仕様から `data/references.json` 互換の項目リストを構築する。"""
    specs = get_english_extension_specs()
    all_questions: list[dict[str, Any]] | None = None
    items: list[dict[str, Any]] = []

    for spec in specs:
        item = {k: v for k, v in spec.items() if k not in ("query", "match", "question_ids")}
        if "question_ids" in spec:
            item["questionIds"] = list(spec["question_ids"])
        else:
            if all_questions is None:
                all_questions, _ = load_all_questions()
            q = spec.get("query") or spec.get("match") or {}
            subject_ids = set(q.get("subject_ids") or q.get("subjectIds") or ())
            raw_units = q.get("unit_ids") or q.get("unitIds")
            unit_ids = set(raw_units) if raw_units else None
            item["questionIds"] = select_matching_question_ids(
                all_questions,
                subject_ids=subject_ids,
                unit_ids=unit_ids,
                include_regex=q.get("include_regex") or q.get("include") or "",
                exclude_regex=q.get("exclude_regex") or q.get("exclude"),
                limit=int(q.get("limit", 12)),
            )
        items.append(item)

    return items


def _load_vocab_word_index() -> dict[str, set[str]]:
    """単語帳 JSON から実在する単語問題 ID 集合を検証用に構築する。"""
    valid_vocab_ids: set[str] = set()
    for sid, fname in (("target1900", "vocab_target1900.json"), ("eiken_pre1_ex", "vocab_eiken_pre1_ex.json")):
        vpath = DATA_DIR / fname
        if not vpath.exists():
            continue
        vdata = json.loads(vpath.read_text(encoding="utf-8"))
        for items in (vdata.get("units") or {}).values():
            for entry in items:
                num = entry.get("num")
                word = entry.get("word")
                if num is not None and isinstance(word, str) and word.strip():
                    valid_vocab_ids.add(f"{sid}-{num}-ej-c")
    return {"vocab_ej_c": valid_vocab_ids}


def validate_english_extension() -> list[str]:
    """スキーマ・禁止記法・既存項目との非重複・問題ID解決を検証し、エラー一覧を返す。"""
    errors: list[str] = []
    specs = get_english_extension_specs()
    if not specs:
        return ["get_english_extension_specs() returned empty list"]

    for idx, spec in enumerate(specs):
        sid = spec.get("id", f"<index:{idx}>")
        if not isinstance(sid, str) or not sid.startswith("eng-ext-"):
            errors.append(f"spec[{idx}]: id must start with 'eng-ext-' (got {sid!r})")
        if spec.get("category") != "english":
            errors.append(f"{sid}: category must be 'english' (got {spec.get('category')!r})")
        for key in EXPECTED_SPEC_KEYS:
            if key not in spec:
                errors.append(f"{sid}: missing spec key {key}")
        if not ("question_ids" in spec or "query" in spec or "match" in spec):
            errors.append(f"{sid}: must specify 'question_ids' or 'query'")

    items = build_english_extension_items()

    # 既存の build_references.validate_references() で全カテゴリ統合後のスキーマ・RAW_NOTATION・実在IDを検証
    existing_items: list[dict[str, Any]] = []
    if OUTPUT_PATH.exists():
        existing_data = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        # 統合済みの eng-ext-* 自体は除外し、ベース項目との衝突のみ検査する
        existing_items = [
            it for it in (existing_data.get("items") or [])
            if isinstance(it, dict) and not str(it.get("id", "")).startswith("eng-ext-")
        ]

    payload = {
        "version": 1,
        "categories": CATEGORIES,
        "items": existing_items + items,
    }
    errors.extend(validate_references(payload))

    # 単語帳参照IDが対象単語帳の実在エントリと一致することを厳格チェック
    vocab_idx = _load_vocab_word_index()["vocab_ej_c"]
    for item in items:
        iid = item.get("id", "?")
        for qid in item.get("questionIds", []):
            if qid.startswith(("target1900-", "eiken_pre1_ex-")) and qid not in vocab_idx:
                errors.append(f"{iid}: vocab questionId {qid!r} does not match an actual entry")

    # 既存 data/references.json との非重複（タイトル衝突禁止、既存 eng-* 6件保持確認）
    if existing_items:
        existing_eng_titles = {
            str(it.get("title", "")).strip()
            for it in existing_items
            if it.get("category") == "english"
        }
        existing_eng_ids = [
            it.get("id") for it in existing_items if it.get("category") == "english"
        ]
        if len(existing_eng_ids) < 6:
            errors.append(f"expected >= 6 existing english items in data/references.json, found {len(existing_eng_ids)}")

        for item in items:
            iid = item.get("id")
            title = str(item.get("title", "")).strip()
            if title in existing_eng_titles:
                errors.append(f"{iid}: title {title!r} duplicates an existing english item in data/references.json")

    # 念のため RAW_NOTATION_PATTERNS 自体がインポート・適用されていることも明示確認
    if not RAW_NOTATION_PATTERNS:
        errors.append("RAW_NOTATION_PATTERNS is empty")
    for item in items:
        qids = item.get("questionIds", [])
        if len(qids) < MIN_QUESTION_IDS_PER_ITEM:
            errors.append(f"{item.get('id')}: resolved {len(qids)} (< {MIN_QUESTION_IDS_PER_ITEM})")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate English Reference Tab extensions")
    parser.add_argument("--check", action="store_true", help="Validate English extension specs and question links")
    args = parser.parse_args(argv)

    if not args.check:
        # 既定でもチェックを実行し、概要を表示する（data/references.json は変更しない）
        pass

    errors = validate_english_extension()
    if errors:
        print(f"[FAIL] ref_english_ext validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    items = build_english_extension_items()
    total_links = sum(len(it.get("questionIds", [])) for it in items)
    min_links = min((len(it.get("questionIds", [])) for it in items), default=0)
    print(
        f"[PASS] [CHECK] generators/ref_english_ext.py valid: "
        f"{len(items)} items, {total_links} verified question links "
        f"(min {min_links}/item, 0 dead/dup IDs, 0 raw notation hits)"
    )
    for it in items:
        print(f"  - {it['id']}: {it['title']} ({len(it['questionIds'])} links)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
