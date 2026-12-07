"""英語コミュニケーションⅡ (eigo_c2) 拡張問題バンク生成・監査スクリプト。

`data/questions_bank_eigo_c2.json`（797問、ID: `bk-eigo_c2-0001`〜`bk-eigo_c2-0797`）を生成し、
既存4ファイル（`questions.json`, `questions_common_test.json`, `questions_highschool.json`,
`questions_science_past.json`）との合算で `eigo_c2` がちょうど 1,000 問
（difficulty 1: 334, 2: 333, 3: 333）となることを検証する。
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SUBJECTS_PATH = ROOT_DIR / "data" / "subjects.json"
EXISTING_FILES = (
    ROOT_DIR / "data" / "questions.json",
    ROOT_DIR / "data" / "questions_common_test.json",
    ROOT_DIR / "data" / "questions_highschool.json",
    ROOT_DIR / "data" / "questions_science_past.json",
)
SIBLING_BANK_C1 = ROOT_DIR / "data" / "questions_bank_eigo_c1.json"
OUTPUT_PATH = ROOT_DIR / "data" / "questions_bank_eigo_c2.json"

SUBJECT_ID = "eigo_c2"
ID_PREFIX = "bk-eigo_c2-"
TARGET_ADD_COUNT = 797
TARGET_COMBINED_TOTAL = 1000
TARGET_COMBINED_DIFFS = {1: 334, 2: 333, 3: 333}

FORBIDDEN_CONTEXT_REFS: tuple[str, ...] = (
    "次の文章",
    "次の文の",
    "傍線部",
    "下線部",
    "右の図",
    "左の図",
    "上の図",
    "下の図",
    "次の表",
    "上記の表",
    "図1",
    "図2",
    "空欄ア",
    "空欄イ",
    "解答群",
)


def _stable_shuffle(items: list[str], seed_key: str) -> list[str]:
    """設問文のSHA-256に基づく決定論的シードで選択肢順序をシャッフルする。"""
    digest = hashlib.sha256(seed_key.encode("utf-8")).hexdigest()
    copied = list(items)
    for i in range(len(copied) - 1, 0, -1):
        byte_val = int(digest[(i * 4) % 60:(i * 4) % 60 + 4], 16)
        j = byte_val % (i + 1)
        copied[i], copied[j] = copied[j], copied[i]
    return copied


def mc(
    unit_id: str,
    difficulty: int,
    question: str,
    answer: str,
    distractors: tuple[str, str, str] | list[str],
    explanation: str,
) -> dict:
    """4択問題（選択）エントリを生成する。"""
    raw = [answer, *distractors]
    if len(raw) != 4 or len(set(raw)) != 4:
        raise ValueError(f"選択肢が4つ一意ではありません: {question[:60]} -> {raw}")
    if any(not isinstance(c, str) or not c.strip() for c in raw):
        raise ValueError(f"空の選択肢があります: {question[:60]}")
    return {
        "subjectId": SUBJECT_ID,
        "unitId": unit_id,
        "type": "選択",
        "difficulty": difficulty,
        "question": question,
        "answer": answer,
        "choices": _stable_shuffle(raw, question),
        "explanation": explanation,
    }


def wr(
    unit_id: str,
    difficulty: int,
    question: str,
    answer: str,
    explanation: str,
    alts: list[str] | None = None,
) -> dict:
    """記述問題エントリを生成する。"""
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError(f"記述のanswerが空です: {question[:60]}")
    item: dict = {
        "subjectId": SUBJECT_ID,
        "unitId": unit_id,
        "type": "記述",
        "difficulty": difficulty,
        "question": question,
        "answer": answer,
        "explanation": explanation,
    }
    if alts:
        clean_alts = [a for a in dict.fromkeys(alts) if isinstance(a, str) and a.strip() and a != answer]
        if clean_alts:
            item["alternativeAnswers"] = clean_alts
    return item


def tf(
    unit_id: str,
    difficulty: int,
    question: str,
    is_true: bool,
    explanation: str,
) -> dict:
    """○×問題エントリを生成する。"""
    return {
        "subjectId": SUBJECT_ID,
        "unitId": unit_id,
        "type": "○×",
        "difficulty": difficulty,
        "question": question,
        "answer": "○" if is_true else "×",
        "explanation": explanation,
    }


def _build_u1() -> list[dict]:
    """eigo_c2-u1（Lesson 1-3: アカデミック語彙・句動詞・イディオム・コロケーション・語法）265問。
    目標内訳: d1=93, d2=84, d3=88 / 選択=155 (52/52/51), 記述=56 (21/16/19), ○×=54 (20/16/18)
    """
    u = "eigo_c2-u1"
    items: list[dict] = [
        # --- 選択 d1 (52問) ---
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe university will (   ) new scholarships for students from low-income families.", "offer", ("refuse", "prevent", "delay"), "offer scholarships で「奨学金を提供する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your essay to make sure there are no spelling errors.", "review", ("ignore", "conceal", "abandon"), "review は「〜を見直す・再検討する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe was (   ) to move to Tokyo because she wanted to stay near her family.", "reluctant", ("eager", "delighted", "curious"), "be reluctant to V で「Vするのを渋る・気が進まない」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe must (   ) the exact cause of the software error before updating the system.", "identify", ("ignore", "avoid", "forbid"), "identify は「（原因や正体）を特定する・見抜く」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe speaker gave a clear (   ) of how the new library system works.", "overview", ("obstacle", "outcome", "outbreak"), "give an overview of 〜 で「〜の概要を説明する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nRegular reading can gradually (   ) your vocabulary and comprehension.", "expand", ("shrink", "reduce", "restrict"), "expand は「（語彙・知識・規模など）を広げる・拡大する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe author (   ) that early childhood education shapes lifelong curiosity.", "argues", ("denies", "avoids", "hesitates"), "argue that 〜 で「〜と主張する・論じる」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nOur class will (   ) a debate on whether school uniforms should be optional.", "hold", ("make", "do", "put"), "hold a debate / meeting で「討論会・会議を開く」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe felt a strong (   ) of relief after receiving the passing grade.", "sense", ("price", "grade", "noise"), "a sense of relief で「安堵感」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe report highlights the (   ) between daily exercise and mental health.", "link", ("gap", "fault", "risk"), "a link between A and B で「AとBの結びつき・関連」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt is important to (   ) your claims with reliable evidence.", "support", ("defeat", "abandon", "interrupt"), "support a claim with evidence で「証拠によって主張を裏付ける」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe museum's main (   ) is a collection of ceramics from the Edo period.", "attraction", ("instruction", "attention", "condition"), "main attraction で「主な見どころ・呼び物」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe tried to (   ) the complex rule using a simple diagram.", "clarify", ("complicate", "confuse", "conceal"), "clarify は「〜を明確にする・分かりやすく説明する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMany graduates chose to (   ) careers in environmental engineering.", "pursue", ("refuse", "abandon", "escape"), "pursue a career in 〜 で「〜の分野のキャリアを追求する・目指す」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe survey results (   ) that teenagers value flexible study spaces.", "indicate", ("pretend", "forbid", "neglect"), "indicate that 〜 で「〜を示している・示唆する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou need to (   ) your study schedule to balance club activities and exams.", "adjust", ("reject", "destroy", "scatter"), "adjust は「〜を調整する・適合させる」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nGood teamwork requires mutual (   ) among all members.", "trust", ("doubt", "blame", "anger"), "mutual trust で「相互の信頼」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe committee will (   ) the proposals and announce the winner next week.", "evaluate", ("eliminate", "evade", "exaggerate"), "evaluate は「〜を評価する・査定する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHer positive (   ) toward challenges inspired the entire debate team.", "attitude", ("altitude", "incident", "obstacle"), "attitude toward 〜 で「〜に対する姿勢・態度」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe principal made a brief (   ) regarding the upcoming cultural festival.", "announcement", ("entertainment", "appointment", "achievement"), "make an announcement で「発表・告知を行う」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nStudents are encouraged to (   ) questions whenever they feel confused.", "raise", ("rise", "arise", "arouse"), "raise a question で「質問・疑問を提起する」（他動詞 raise）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe can (   ) valuable insights by interviewing elderly residents.", "gain", ("lose", "waste", "spend"), "gain insights で「洞察・知見を得る」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe novel explores the (   ) between personal freedom and social duty.", "conflict", ("comfort", "concert", "contract"), "conflict between A and B で「AとBの対立・葛藤」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your essay to 500 words or fewer.", "limit", ("exceed", "expand", "double"), "limit A to B で「AをB（の範囲）に制限する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHis explanation was so (   ) that even beginners understood it immediately.", "clear", ("vague", "obscure", "complex"), "文脈の「初心者でもすぐ理解できた」から clear（明快な）が最適。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe organization works to (   ) international cooperation among young researchers.", "promote", ("prohibit", "prevent", "postpone"), "promote は「〜を促進する・推進する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe cannot (   ) on a single test score to judge a student's overall ability.", "rely", ("trust", "believe", "expect"), "rely on 〜 で「〜に頼る・依存する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe new policy aims to (   ) the gap between urban and rural schools.", "narrow", ("widen", "deepen", "stretch"), "narrow the gap で「格差を縮める」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nEvery participant must (   ) a valid ID card at the reception desk.", "present", ("pretend", "preserve", "predict"), "present は動詞で「（書類・身分証など）を提示する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe scientist spent ten years trying to (   ) his hypothesis.", "prove", ("disprove away", "hesitate", "avoid"), "prove a hypothesis で「仮説を証明する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nA balanced (   ) of theory and practice makes lessons more engaging.", "combination", ("separation", "isolation", "elimination"), "a combination of A and B で「AとBの組み合わせ」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe quickly (   ) to life in a foreign dormitory.", "adapted", ("adopted", "adored", "afforded"), "adapt to 〜 で「〜に順応する・適応する」。adopt は「採用する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe library plans to (   ) its collection of digital audiobooks.", "extend", ("attend", "pretend", "defend"), "extend は「〜を拡大する・延長する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe always (   ) high standards for himself in every competition.", "sets", ("puts", "lays", "gives"), "set high standards で「高い基準を設定する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe journalist checked multiple sources to ensure the story was (   ).", "reliable", ("doubtful", "careless", "arbitrary"), "reliable は「信頼できる・確かな」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nThe new club rules will (   ) into effect at the start of next semester.", "come", ("bring", "make", "give"), "come into effect で「（規則・法律などが）発効する・実施される」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nWe must (   ) out the cause of the power failure before restarting the server.", "figure", ("take", "put", "give"), "figure out 〜 で「〜を突き止める・理解する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nShe (   ) across an interesting diary from the 1920s in her grandfather's attic.", "came", ("went", "ran", "looked"), "come across 〜 で「〜に偶然出会う・見つける」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nThe committee decided to (   ) off the final vote until next Tuesday.", "put", ("call", "take", "cut"), "put off 〜 until ... で「〜を…まで延期する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nIt is hard to (   ) up with rapid changes in digital tools without regular practice.", "keep", ("put", "make", "turn"), "keep up with 〜 で「〜に遅れずについていく」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nHis careless speech (   ) about strong criticism from the audience.", "brought", ("turned", "went", "looked"), "bring about 〜 で「〜を引き起こす・もたらす」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nGood dictionaries help learners (   ) between words with similar meanings.", "distinguish", ("extinguish", "distribute", "contribute"), "distinguish between A and B で「AとBを区別する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nLet's (   ) out a detailed schedule before booking the flights.", "map", ("make", "keep", "hold"), "map out 〜 で「（計画・予定）を綿密に立てる・設計する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nShe promised to (   ) by her friend no matter what happened.", "stand", ("pass", "drop", "break"), "stand by 〜 で「〜を支える・味方する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nPlease (   ) in mind that all library computers shut down at 7:45 p.m.", "bear", ("carry", "wear", "hold"), "bear in mind that 〜 で「〜を心に留めておく」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nThe volunteers worked hard to (   ) out the survey across three neighborhoods.", "carry", ("bring", "take", "turn"), "carry out a survey で「調査を実行する・実施する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nOnline forums allow students to (   ) ideas with peers overseas.", "exchange", ("charge", "escape", "exclude"), "exchange ideas with 〜 で「〜と意見を交換する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe gave a (   ) answer rather than wasting time on long excuses.", "concise", ("lengthy", "vague", "endless"), "concise は「簡潔な・要領を得た」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe old bridge could no longer (   ) the weight of modern heavy trucks.", "bear", ("wear", "tear", "fear"), "bear the weight で「重みに耐える・支える」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe observed a gradual (   ) in reading scores over the five-year period.", "decline", ("incline", "recline", "outline"), "a gradual decline in 〜 で「〜における緩やかな減少・低下」。"),
        mc(u, 1, "次の英文の意味に最も近いものはどれか。\n\"The speaker's main point boiled down to one simple idea.\"", "The speaker's main point could be summarized as one simple idea.", ("The speaker completely forgot her main point.", "The speaker spoke angrily about one simple idea.", "The speaker added many complex ideas at the end."), "boil down to 〜 は「結局〜に要約される・帰着する」。"),
        mc(u, 1, "次の英文における \"address\" の意味として最も適切なものはどれか。\n\"Dr. Lin delivered a keynote address on ocean conservation at the summit.\"", "公式の講演・スピーチ", ("自宅の住所", "問題に取り組むこと", "封筒の宛名書き"), "deliver a keynote address（基調講演を行う）では名詞で「公式演説・講演」。"),

        # --- 選択 d2 (52問) ---
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe researchers tried to (   ) the hidden causes of sleep disorders.", "uncover", ("cover", "recover", "conquer"), "uncover は「（隠れていた事実や原因）を暴く・解明する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nStrict safety rules are necessary to (   ) accidents in chemistry laboratories.", "minimize", ("maximize", "magnify", "multiply"), "minimize は「〜を最小限に抑える」。反対は maximize。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHis polite tone helped (   ) the tension during the heated negotiation.", "ease", ("raise", "spark", "worsen"), "ease tension で「緊張を和らげる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe documentary aims to (   ) viewers' assumptions about rural life.", "challenge", ("surrender", "obey", "imitate"), "challenge assumptions で「思い込み・前提に疑問を投げかける・挑む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nGood note-taking skills can significantly (   ) your understanding of lectures.", "enhance", ("hinder", "diminish", "weaken"), "enhance は「（質・能力・理解など）を高める・向上させる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe witness's second statement seemed to (   ) what she had said earlier.", "contradict", ("confirm", "cooperate", "correspond"), "contradict は「〜と矛盾する・食い違う」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe company offered flexible hours as an (   ) to attract skilled workers.", "incentive", ("obstacle", "injury", "insult"), "incentive は「動機づけ・奨励策・インセンティブ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe must (   ) enough funds before launching the community youth center.", "secure", ("abandon", "forfeit", "exhaust"), "secure funds で「資金を確保する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHer argument was backed by (   ) data collected over three winters.", "empirical", ("fictional", "arbitrary", "superficial"), "empirical data で「実証データ・経験的データ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe instructions were so (   ) that two students interpreted them in opposite ways.", "ambiguous", ("precise", "explicit", "transparent"), "ambiguous は「曖昧な・多義に解釈できる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCity planners should (   ) long-term safety over short-term convenience.", "prioritize", ("neglect", "postpone", "criticize"), "prioritize A over B で「BよりAを優先する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe sudden drop in temperature may (   ) the growth of spring crops.", "hinder", ("foster", "accelerate", "nurture"), "hinder は「〜を妨げる・阻害する」（= hamper / impede）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe managed to (   ) her fear of public speaking through steady practice.", "overcome", ("undergo", "overlook", "undertake"), "overcome fear で「恐怖心を克服する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe new museum wing is designed to (   ) the historic main building.", "complement", ("compliment", "complain", "compile"), "complement は「〜を補完する・引き立てる」。compliment は「褒める・賛辞」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nTeachers often (   ) students with clear rubrics before assigning essays.", "provide", ("supply to", "offer with", "present to with"), "provide + 人 + with + 物 で「人に物を提供する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe refused to (   ) his principles even when pressured by the committee.", "compromise", ("comprehend", "compensate", "compile"), "compromise one's principles で「信念・原則を曲げる（妥協する）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe article seeks to (   ) the myth that multitasking improves productivity.", "dispel", ("compel", "expel", "propel"), "dispel a myth で「誤解・神話を払拭する・打ち消す」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nA small mistake in calculation can (   ) the reliability of the whole experiment.", "undermine", ("underline", "undertake", "underlie"), "undermine は「（信頼・基盤など）を徐々に損なう・弱体化させる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe two nations agreed to (   ) on joint research into earthquake prediction.", "collaborate", ("collide", "collapse", "collect"), "collaborate on 〜 で「〜について共同研究・協力する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe should not (   ) our judgment on rumors without verifying the facts.", "base", ("lean", "place on", "derive"), "base A on B で「AをBに基づかせる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe speaker tried to (   ) the complex topic by comparing it to a game.", "simplify", ("complicate", "intensify", "amplify"), "simplify は「〜を簡略化する・分かりやすくする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMany young volunteers are eager to (   ) meaningfully to disaster relief.", "contribute", ("attribute", "distribute", "substitute"), "contribute to 〜 で「〜に貢献する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe editor asked the writer to (   ) the unnecessary details from the draft.", "omit", ("emit", "submit", "admit"), "omit は「〜を省く・省略する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe coach's strict training schedule (   ) discipline and teamwork among players.", "cultivated", ("eliminated", "exhausted", "hesitated"), "cultivate は「（能力・規律・関係など）を培う・育む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe had to (   ) her vacation plans after breaking her ankle.", "modify", ("verify", "clarify", "justify"), "modify は「〜を部分的に修正する・変更する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe report gives a (   ) account of both the benefits and drawbacks of remote work.", "balanced", ("biased", "partial", "one-sided"), "both the benefits and drawbacks（利点と欠点の両方）を扱うので balanced（バランスの取れた）が最適。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHis steady progress (   ) well for his upcoming university entrance exams.", "bodes", ("boasts", "bolts", "bothers"), "bode well for 〜 で「〜にとって良い前兆である」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nWe had to (   ) down the candidate list from twenty applicants to three.", "narrow", ("turn", "break", "shut"), "narrow down 〜 で「〜を絞り込む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe safety committee plans to (   ) out outdated equipment next month.", "phase", ("catch", "wear", "hold"), "phase out 〜 で「〜を段階的に廃止する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nWhen her savings ran low, she had to (   ) back on her emergency fund.", "fall", ("call", "take", "look"), "fall back on 〜 で「（困ったときに）〜に頼る・頼みの綱にする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe actual turnout (   ) short of the organizer's goal of five hundred guests.", "fell", ("came", "went", "kept"), "fall short of 〜 で「（目標・期待など）に届かない・達しない」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nDon't (   ) away from difficult questions during the Q&A session.", "shy", ("run", "put", "take"), "shy away from 〜 で「〜を避ける・尻込みする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe professor (   ) out the main steps of the lab procedure on the board.", "spelled", ("called", "turned", "handed"), "spell out 〜 で「〜を詳しく明確に説明する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nRecent findings (   ) light on how migratory birds navigate across oceans.", "shed", ("shut", "shot", "shook"), "shed light on 〜 で「〜に光を当てる・解明の手がかりを与える」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nGood leaders are willing to (   ) up to criticism rather than hiding mistakes.", "face", ("look", "come", "keep"), "face up to 〜 で「（困難や批判）に真正面から向き合う」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nYou should (   ) aside thirty minutes every day for reviewing vocabulary.", "set", ("put", "turn", "give"), "set aside 〜 で「（時間やお金）を確保する・取っておく」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe city decided to (   ) down on illegal parking near school zones.", "crack", ("break", "turn", "cut"), "crack down on 〜 で「〜を厳しく取り締まる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nHis story didn't (   ) up; several dates contradicted the official records.", "add", ("make", "take", "put"), "add up は否定文などで「つじつまが合う・納得できる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nPlease (   ) from using mobile phones during the symphony performance.", "refrain", ("prevent", "avoid", "prohibit"), "refrain from -ing で「〜するのを控える・慎む」（avoid は前置詞 from をとらない）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe new textbook is designed to (   ) up to the expectations of advanced learners.", "live", ("keep", "catch", "stand"), "live up to 〜 で「（期待・評判など）に応える・添う」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nWhen negotiation failed, the union felt forced to (   ) to a one-day strike.", "resort", ("result", "respond", "restore"), "resort to 〜 で「（最後の手段として）〜に訴える・頼る」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nEvery member must (   ) by the safety guidelines set by the expedition leader.", "abide", ("agree", "comply", "conform"), "abide by 〜 で「（規則・約束）を守る・従う」（comply は with、conform は to を伴う）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe speaker briefly (   ) upon the history of printing before discussing e-books.", "touched", ("caught", "looked", "stepped"), "touch upon / on 〜 で「〜に軽く触れる・言及する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nA genuine leader never tries to (   ) blame onto junior staff.", "shift", ("lift", "drift", "swift"), "shift blame onto 〜 で「〜に責任・非難を転嫁する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe museum's rare manuscripts are (   ) in a climate-controlled vault.", "housed", ("hosted", "hoisted", "hunted"), "be housed in 〜 で「（建物・施設など）に収蔵・収容されている」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe journalist's investigation helped (   ) out corruption at the local agency.", "root", ("shoot", "boot", "loot"), "root out 〜 で「〜を根絶する・根こそぎ取り除く」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWait until the excitement (   ) off before making a major purchase.", "wears", ("puts", "takes", "turns"), "wear off で「（効果・感情・興奮などが）薄れる・徐々に消える」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) it as a privilege to represent our school at the national forum.", "view", ("think", "believe", "hope"), "view A as B で「AをBとみなす・考える」（= regard A as B）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe new manager will (   ) over daily operations starting next Monday.", "take", ("make", "keep", "hold"), "take over 〜 で「（仕事・経営など）を引き継ぐ」。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"The committee ruled out the possibility of raising tuition fees.\"", "The committee decided that raising tuition fees was not an option.", ("The committee immediately approved higher tuition fees.", "The committee delayed deciding on tuition fees until next year.", "The committee forced students to pay extra tuition fees."), "rule out 〜 ＝ 「〜の可能性を排除する・除外する」。"),
        mc(u, 2, "次の英文における \"credit\" の意味として最も適切なものはどれか。\n\"She deserves full credit for organizing the charity concert on such short notice.\"", "功績・評価", ("銀行のローン枠", "大学の単位", "クレジットカードの残高"), "deserve credit for 〜 で「〜に対する功績・称賛に値する」。"),
        mc(u, 2, "次の英文における \"yield\" の意味として最も適切なものはどれか。\n\"Repeated experiments failed to yield any conclusive evidence.\"", "（結果・証拠などを）生み出す・もたらす", ("交通で道を譲る", "圧力に屈する", "農作物の収穫量"), "yield evidence / results で「証拠・結果をもたらす・生み出す」。"),

        # --- 選択 d3 (51問) ---
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe researcher sought to (   ) the claim with independent laboratory measurements.", "substantiate", ("subordinate", "substitute", "suppress"), "substantiate は「（主張・仮説など）を証拠によって実証する・裏付ける」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNew safety regulations were enacted to (   ) the risk of chemical spills.", "curtail", ("escalate", "provoke", "perpetuate"), "curtail は「〜を削減する・抑制する・短縮する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nCritics argue that superficial headlines often (   ) complex social issues.", "distort", ("restore", "verify", "illuminate"), "distort は「（事実・情報など）を歪める・曲解する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe panel's conclusions (   ) closely with those of earlier European studies.", "correspond", ("contradict", "collide", "contrast"), "correspond with 〜 で「〜と一致する・合致する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe was careful not to (   ) sensitive personal data during the public talk.", "disclose", ("conceal", "withhold", "suppress"), "disclose は「（秘密・情報）を開示する・公表する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nCareless borrowing can (   ) a family's long-term financial stability.", "jeopardize", ("stabilize", "fortify", "safeguard"), "jeopardize は「〜を危険にさらす・損なう」（= endanger）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe mayor tried to (   ) opposing groups through open town-hall meetings.", "reconcile", ("polarize", "alienate", "provoke"), "reconcile は「（対立する人や意見を）和解させる・調和させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nStrong reading habits help students (   ) subtle nuances in literary texts.", "discern", ("neglect", "overlook", "obscure"), "discern は「（違いや本質など）を識別する・見抜く」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe author's tone remained remarkably (   ) despite the controversial topic.", "impartial", ("prejudiced", "hostile", "impulsive"), "impartial は「公平な・偏見のない・中立の」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nDelaying repairs will only (   ) the structural damage to the old library.", "exacerbate", ("alleviate", "remedy", "mitigate"), "exacerbate は「（問題・症状・悪条件）をさらに悪化させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe must (   ) the accuracy of online statistics before quoting them.", "verify", ("falsify", "fabricate", "speculate"), "verify は「（事実・正確性）を検証する・確かめる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe museum plans to (   ) the ancient mural using gentle laser cleaning.", "renovate", ("demolish", "abandon", "discard"), "renovate は「〜を修復する・刷新する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe policy aims to (   ) equal access to high-speed internet across all regions.", "ensure", ("endure", "deprive", "exclude"), "ensure は「〜を確実にする・保証する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nSeveral small startups have begun to (   ) in the field of clean battery tech.", "proliferate", ("stagnate", "dwindle", "vanish"), "proliferate は「急増する・拡散する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe mentor encouraged young scientists to (   ) conventional boundaries.", "transcend", ("succumb", "surrender", "conform"), "transcend は「（限界・境界など）を超越する・超える」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nLong hours of screen exposure may (   ) a child's sleep cycle.", "disrupt", ("sustain", "preserve", "foster"), "disrupt は「〜を混乱させる・中断させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe refused to (   ) his right to speak freely at the council hearing.", "relinquish", ("assert", "retain", "uphold"), "relinquish は「（権利・地位・計画など）を放棄する・手放す」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe essay offers a (   ) critique of consumer culture without sounding bitter.", "cogent", ("trivial", "erratic", "flawed"), "cogent は「説得力のある・理路整然とした」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nUnchecked rumors can rapidly (   ) distrust within an organization.", "breed", ("soothe", "heal", "quell"), "breed distrust / resentment で「不信感・反感を生む・助長する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new evidence forced historians to (   ) long-held beliefs about trade routes.", "revise", ("preserve", "perpetuate", "ratify"), "revise は「（考え・計画・原稿など）を改訂する・見直す」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nLocal governments must (   ) scarce resources carefully during droughts.", "allocate", ("squander", "deplete", "exhaust"), "allocate resources で「資源を配分する・割り当てる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe study sought to (   ) how bilingualism shapes early problem-solving.", "elucidate", ("obscure", "complicate", "conceal"), "elucidate は「〜を解明する・明快に説明する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe was able to (   ) the main theme from the fragmented historical records.", "deduce", ("induce away", "seduce", "reduce"), "deduce A from B で「BからAを推論・演繹する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe team's success does not (   ) luck; it reflects months of disciplined testing.", "stem from", ("lead to", "result in", "give rise to"), "stem from 〜 で「〜に由来する・〜から生じる」（後ろに原因）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nHer latest article runs (   ) to the popular view that cities are always noisier.", "counter", ("parallel", "handy", "close"), "run counter to 〜 で「〜に逆行する・反する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWhen all is said and done, the whole debate comes (   ) to trust.", "down", ("up", "out", "over"), "come down to 〜 で「結局〜に帰着する・要約される」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nYou cannot simply (   ) away with decades of tradition overnight.", "do", ("make", "put", "take"), "do away with 〜 で「〜を廃止する・なくす」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe new findings (   ) out what Professor Sato predicted five years ago.", "bear", ("wear", "tear", "swear"), "bear out 〜 で「（証言・予測・説など）を裏付ける・証明する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWe should (   ) clear of unverified websites when writing research papers.", "steer", ("drive", "sail", "walk"), "steer clear of 〜 で「〜を避ける・近づかないようにする」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nNo single factor can (   ) for the sudden shift in consumer preferences.", "account", ("explain", "describe", "reason"), "account for 〜 で「〜を説明する・〜の原因となる」（explain は for 不要）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe two theories are not mutually exclusive; they actually (   ) into one another.", "tie", ("cut", "break", "slip"), "tie into 〜 / tie in with 〜 で「〜と結びつく・関連する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nA good translation must (   ) justice to both the literal meaning and the rhythm of the original.", "do", ("make", "pay", "give"), "do justice to 〜 で「〜の真価を十分に引き出す・正当に評価する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe success of the expedition will (   ) on clear communication among the crew.", "hinge", ("hangs", "lean on to", "wait"), "hinge on 〜 で「〜次第である・〜にかかっている」（= depend on）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nIt never (   ) on him that his brief comment might be misunderstood.", "dawned", ("woke", "rose", "shone"), "It dawns on 人 that 〜 で「人に〜ということがふと分かる・気づく」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nPublic support for the project began to (   ) out after repeated delays.", "peter", ("water", "break", "burn"), "peter out で「次第に消滅する・先細りになる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nCareful editors (   ) out vague phrases to make every sentence sharper.", "weed", ("seed", "feed", "heed"), "weed out 〜 で「不要なものを取り除く・選り分ける」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe tried to (   ) down the severity of the delay so guests wouldn't panic.", "play", ("put", "turn", "cut"), "play down 〜 で「〜を軽視する・控えめに言う」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe author (   ) on her childhood memories in rural Kyushu for this novel.", "drew", ("blew", "threw", "flew"), "draw on 〜 で「（経験・知識・資源など）を活用する・頼る」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe committee decided to (   ) out the most promising proposals for funding.", "single", ("double", "triple", "simple"), "single out 〜 で「〜だけを特別に選び出す」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe contract explicitly (   ) that all research data remain confidential.", "stipulates", ("speculates", "simulates", "stimulates"), "stipulate that 〜 で「（契約や規則が）〜と明記する・規定する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHis generous scholarship (   ) him of having to work two night jobs.", "relieved", ("deprived", "robbed", "accused"), "relieve A of B で「AからB（負担・苦痛など）を取り除く・免除する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe report (   ) all residents to conserve water during the dry spell.", "urged", ("insisted", "suggested", "explained"), "urge + 人 + to V で「人にVするよう強く促す」。insist/suggest/explain は「人 + to V」をとらない。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe island's unique ecosystem is (   ) to harsh winter winds.", "subject", ("object", "project", "reject"), "be subject to 〜 で「〜を受けやすい・〜の影響下にある」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new rules apply to every member, (   ) of rank or seniority.", "irrespective", ("respective", "respectful", "respectable"), "irrespective of 〜 で「〜にかかわらず」（= regardless of）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHer essay is (   ) of any emotional bias, relying purely on verified records.", "devoid", ("full", "capable", "aware"), "be devoid of 〜 で「〜がまったくない・欠けている」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe university's library (   ) over two million volumes across four buildings.", "houses", ("consists", "belongs", "resides"), "他動詞 house で「〜を収蔵・収容している」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"The new regulation leaves little room for arbitrary decisions.\"", "The new regulation strictly limits personal, unsystematic choices.", ("The new regulation offers a huge room for holding meetings.", "The new regulation encourages managers to decide freely.", "The new regulation removes all rules from the office."), "leave little room for 〜 ＝ 「〜の余地をほとんど残さない」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"His latest book falls short of the high expectations set by his debut novel.\"", "His latest book is not as impressive as readers hoped after his first novel.", ("His latest book sold twice as many copies as his debut novel.", "His latest book is much shorter in page length than his first novel.", "His latest book exceeded everyone's expectations."), "fall short of expectations ＝ 「期待に添わない・期待を下回る」。"),
        mc(u, 3, "次の英文における \"harbor\" の意味として最も適切なものはどれか。\n\"Even after apologizing, some team members continued to harbor doubts about the plan.\"", "（疑念や感情などを）心に抱く", ("船を港に停泊させる", "港湾を建設する", "避難場所を提供する"), "harbor doubts / suspicions で「疑念を心に抱き続ける」。"),
        mc(u, 3, "次の英文における \"compromise\" の意味として最も適切なものはどれか。\n\"Sharing unencrypted passwords can compromise the security of the entire network.\"", "（安全性や評判を）損なう・危険にさらす", ("双方の意見を歩み寄らせる", "新しい規約に合意する", "通信速度を高速化する"), "compromise security で「安全性を損なう・危うくする」。"),
        mc(u, 3, "次の英文における \"sanction\" の意味として最も適切なものはどれか。\n\"The board refused to sanction the proposed budget without clearer cost estimates.\"", "認可する・承認する", ("罰則を科す", "資金を横領する", "会議を延期する"), "動詞 sanction には「公式に認可・承認する」と「制裁を科す」の対義的用法があり、ここでは budget を「承認する」の意味。"),

        # --- 記述 (56問: d1=21, d2=16, d3=19) ---
        # 記述 d1 (21問)
        wr(u, 1, "「（誤りや仮説など）を特定する・見極める」を意味する i で始まる英語の動詞（原形）を答えよ。", "identify", "identify は「〜を特定する・見分ける」。"),
        wr(u, 1, "「（意見・主張）を明確にする・分かりやすくする」を意味する c で始まる英語の動詞（原形）を答えよ。", "clarify", "clarify は「〜を明確にする・明らかにする」。"),
        wr(u, 1, "「（価値・能力・業績）を評価する」を意味する e で始まる英語の動詞（原形）を答えよ。", "evaluate", "evaluate は「〜を評価する・査定する」。", ["assess"]),
        wr(u, 1, "「（キャリア・目標など）を追求する・追い求める」を意味する p で始まる英語の動詞（原形）を答えよ。", "pursue", "pursue は「〜を追求する・追いかける」。"),
        wr(u, 1, "「（証拠やデータで主張）を裏付ける・支える」を意味する s で始まる英語の動詞（原形）を答えよ。", "support", "support a claim / argument で「主張を裏付ける・支持する」。"),
        wr(u, 1, "「（語彙や範囲）を広げる・拡大する」を意味する e で始まる英語の動詞（原形）を答えよ。", "expand", "expand は「〜を拡大する・広げる」。"),
        wr(u, 1, "「〜するのを渋る・気が進まない」を表す形容詞になるよう、空所に r で始まる1語を入れよ。\nMany shoppers were (   ) to pay extra for paper bags at first.", "reluctant", "be reluctant to V で「Vするのを渋る・気が進まない」。"),
        wr(u, 1, "「（調査やデータなど）を示す・指し示す」を意味する i で始まる英語の動詞（原形）を答えよ。", "indicate", "indicate は「〜を示す・示唆する」。"),
        wr(u, 1, "「（新しい環境など）に適応する・順応する」を表す表現になるよう、空所に a で始まる動詞（原形）1語を入れよ。\nInternational students quickly (   ) to the campus culture.", "adapt", "adapt to 〜 で「〜に順応する・適応する」。", ["adjust"]),
        wr(u, 1, "「（方針や方法など）を採用する」を意味する a で始まる5文字の動詞（原形）を答えよ。", "adopt", "adopt は「（計画・方法・方針など）を採用する」「養子にする」。"),
        wr(u, 1, "「（能力・知識・言語など）を習得する・獲得する」を意味する a で始まる英語の動詞（原形）を答えよ。", "acquire", "acquire は「〜を習得する・獲得する」。"),
        wr(u, 1, "「信頼できる・確かな」を意味する r で始まる英語の形容詞を答えよ。", "reliable", "reliable は「信頼できる」。動詞 rely から派生。"),
        wr(u, 1, "「（数量や範囲）が次第に減る・衰退する」を表す動詞・名詞になるよう、空所に d で始まる1語を入れよ。\nThere has been a sharp (   ) in newspaper subscriptions among youth.", "decline", "decline in 〜 で「〜の減少・低下」。"),
        wr(u, 1, "「（計画や予定など）を延期する」を意味する p で始まる英語の動詞（原形）を答えよ。", "postpone", "postpone は「〜を延期する」（= put off）。"),
        wr(u, 1, "「（見解や計画）に反対する・異議を唱える」を表す表現になるよう、空所に o で始まる動詞（原形）1語を入れよ。\nSeveral residents strongly (   ) to the construction of a noisy highway.", "object", "object to 〜 で「〜に反対する」（to は前置詞）。"),
        wr(u, 1, "「（会議・討論・行事など）を開催する」を表す動詞になるよう、空所に h で始まる動詞（原形）1語を入れよ。\nOur high school will (   ) an international science fair in October.", "hold", "hold an event / conference で「行事・会議を開く」。"),
        wr(u, 1, "「（知識・洞察など）を得る・獲得する」を表す動詞になるよう、空所に g で始まる4文字の動詞（原形）を入れよ。\nStudents can (   ) practical experience through summer internships.", "gain", "gain experience / insight で「経験・洞察を得る」。"),
        wr(u, 1, "「相互の・お互いの」を意味する m で始まる英語の形容詞を答えよ。", "mutual", "mutual respect / trust（相互の尊敬・信頼）などで使う。"),
        wr(u, 1, "「簡潔な・要領を得た」を意味する c で始まる英語の形容詞を答えよ。", "concise", "concise は「簡潔な・手短な」。brief と類義。"),
        wr(u, 1, "「（証拠なしに）〜と思い込む・仮定する」を意味する a で始まる英語の動詞（原形）を答えよ。", "assume", "assume は「〜と思い込む・仮定する・引き受ける」。"),
        wr(u, 1, "「（規則・習慣）に従う・順応する」を表す表現になるよう、空所に f で始まる動詞（原形）1語を入れよ。\nAll visitors must (   ) the safety rules posted near the entrance.", "follow", "follow the rules で「規則に従う」。", ["obey"]),

        # 記述 d2 (16問)
        wr(u, 2, "「（質や価値）を高める・向上させる」を意味する e で始まる英語の動詞（原形）を答えよ。", "enhance", "enhance は「〜を高める・強化する」。"),
        wr(u, 2, "「〜と矛盾する・反論する」を意味する c で始まる英語の動詞（原形）を答えよ。", "contradict", "contradict は「〜と矛盾する・反論する」。"),
        wr(u, 2, "「曖昧な・多義に取れる」を意味する a で始まる英語の形容詞を答えよ。", "ambiguous", "ambiguous は「曖昧な・はっきりしない」。対義語は unambiguous / explicit。"),
        wr(u, 2, "「〜を妨げる・阻害する」を意味する h で始まる6文字の動詞（原形）を答えよ。", "hinder", "hinder は「〜を妨げる・遅らせる」。"),
        wr(u, 2, "「〜を補完する・引き立てる」を意味する c で始まる英語の動詞（原形）を答えよ。", "complement", "complement は「〜を補完する」（compliment「褒める」と綴りを区別）。"),
        wr(u, 2, "「（信頼・土台など）を徐々に損なう・弱める」を意味する u で始まる英語の動詞（原形）を答えよ。", "undermine", "undermine は「（基盤・信用など）をむしばむ・弱体化させる」。"),
        wr(u, 2, "「協力する・共同で取り組む」を意味する c で始まる英語の動詞（原形）を答えよ。", "collaborate", "collaborate with A on B で「AとBについて協働する」。"),
        wr(u, 2, "「〜を省略する・省く」を意味する o で始まる4文字の動詞（原形）を答えよ。", "omit", "omit は「〜を省く・抜かす」。名詞形は omission。"),
        wr(u, 2, "「〜を部分的に修正する・変更する」を意味する m で始まる英語の動詞（原形）を答えよ。", "modify", "modify は「〜を修正する・改変する」。"),
        wr(u, 2, "「（期待・基準など）に応える・添う」を表す3語の熟語になるよう、空所に l で始まる動詞（原形）1語を入れよ。\nThe sequel failed to (   ) up to fans' expectations.", "live", "live up to 〜 で「〜（期待など）に応える」。"),
        wr(u, 2, "「（〜の目標・基準）に達しない・届かない」を表す表現になるよう、空所に s で始まる形容詞/副詞1語を入れよ。\nOur fundraising total fell (   ) of the target by ten percent.", "short", "fall short of 〜 で「〜に届かない・不足する」。"),
        wr(u, 2, "「〜するのを控える・慎む」を表す表現になるよう、空所に r で始まる動詞（原形）1語を入れよ。\nPlease (   ) from taking flash photographs inside the gallery.", "refrain", "refrain from -ing で「〜するのを控える」。", ["abstain"]),
        wr(u, 2, "「（解明の手がかり・光）を当てる」を表す慣用句になるよう、空所に s で始まる動詞（原形）1語を入れよ。\nNew fossils may (   ) light on how early birds learned to fly.", "shed", "shed light on 〜 で「〜に光を当てる・解明の手がかりを与える」。", ["cast", "throw"]),
        wr(u, 2, "「〜を優先する」を意味する p で始まる英語の動詞（原形）を答えよ。", "prioritize", "prioritize（英綴り prioritise）は「〜を優先する」。", ["prioritise"]),
        wr(u, 2, "「（動機づけとなる）奨励策・誘因」を意味する i で始まる英語の名詞（単数形）を答えよ。", "incentive", "incentive は「動機・奨励策・インセンティブ」。"),
        wr(u, 2, "「（困難や最後の手段に）訴える・頼る」を表す表現になるよう、空所に r で始まる動詞（原形）1語を入れよ。\nWhen polite warnings failed, the school had to (   ) to stricter rules.", "resort", "resort to 〜 で「（最後の手段として）〜に訴える」。"),

        # 記述 d3 (19問)
        wr(u, 3, "「（主張など）を証拠で実証する・裏付ける」を意味する s で始まる英語の動詞（原形）を答えよ。", "substantiate", "substantiate は「〜を実証する・裏付ける」。"),
        wr(u, 3, "「（費用や活動など）を削減する・抑制する」を意味する c で始まる英語の動詞（原形）を答えよ。", "curtail", "curtail は「〜を削減する・制限する」。"),
        wr(u, 3, "「（事実や情報）を歪める・ゆがめる」を意味する d で始まる英語の動詞（原形）を答えよ。", "distort", "distort は「〜を歪める・曲解する」。"),
        wr(u, 3, "「〜を危険にさらす・損なう」を意味する j で始まる英語の動詞（原形）を答えよ。", "jeopardize", "jeopardize（英綴り jeopardise）は「〜を危険にさらす」。", ["jeopardise"]),
        wr(u, 3, "「（対立するもの）を和解させる・調和させる」を意味する r で始まる英語の動詞（原形）を答えよ。", "reconcile", "reconcile は「〜を和解させる・両立させる」。"),
        wr(u, 3, "「（違いや本質）を見分ける・識別する」を意味する d で始まる7文字の動詞（原形）を答えよ。", "discern", "discern は「〜を識別する・見抜く」。"),
        wr(u, 3, "「公平な・偏りのない」を意味する i で始まる英語の形容詞を答えよ。", "impartial", "impartial は「公平な・偏見のない」。"),
        wr(u, 3, "「（問題や状況）をさらに悪化させる」を意味する e で始まる英語の動詞（原形）を答えよ。", "exacerbate", "exacerbate は「〜を悪化させる」。"),
        wr(u, 3, "「（事実や正確性）を検証する・立証する」を意味する v で始まる英語の動詞（原形）を答えよ。", "verify", "verify は「〜を検証する・裏付ける」。"),
        wr(u, 3, "「（限界や境界）を超越する」を意味する t で始まる英語の動詞（原形）を答えよ。", "transcend", "transcend は「〜を超える・超越する」。"),
        wr(u, 3, "「（権利・地位など）を放棄する・手放す」を意味する r で始まる英語の動詞（原形）を答えよ。", "relinquish", "relinquish は「〜を放棄する・明け渡す」。"),
        wr(u, 3, "「（資金や資源など）を割り当てる・配分する」を意味する a で始まる英語の動詞（原形）を答えよ。", "allocate", "allocate は「〜を配分する・割り当てる」。"),
        wr(u, 3, "「〜を解明する・明快に説明する」を意味する e で始まる英語の動詞（原形）を答えよ。", "elucidate", "elucidate は「〜を解明する・詳述する」。"),
        wr(u, 3, "「〜に逆行する・反する」を表す表現になるよう、空所に c で始まる1語を入れよ。\nThe new evidence runs (   ) to what earlier historians assumed.", "counter", "run counter to 〜 で「〜に反する・逆行する」。"),
        wr(u, 3, "「〜を避ける・近づかない」を表す3語の慣用句になるよう、空所に s で始まる動詞（原形）1語を入れよ。\nExperienced sailors (   ) clear of shallow rocky waters.", "steer", "steer clear of 〜 で「〜を避ける・近づかない」。"),
        wr(u, 3, "「〜の真価を正当に評価する・十分に発揮する」を表す表現になるよう、空所に j で始まる名詞1語を入れよ。\nA short summary cannot do (   ) to such a rich historical novel.", "justice", "do justice to 〜 で「〜を正当に扱う・真価を十分に引き出す」。"),
        wr(u, 3, "「〜にかかわらず」を表す表現になるよう、空所に i で始まる形容詞1語を入れよ。\nAll applicants are evaluated fairly, (   ) of their background.", "irrespective", "irrespective of 〜 で「〜にかかわらず」（= regardless of）。"),
        wr(u, 3, "「（悪いもの）がまったくない・欠如している」を表す表現になるよう、空所に d で始まる形容詞1語を入れよ。\nHis speech was (   ) of concrete data, leaving listeners unconvinced.", "devoid", "be devoid of 〜 で「〜をまったく欠いている」。"),
        wr(u, 3, "「（契約・規則などが）〜と明記する・規定する」を意味する s で始まる英語の動詞（原形）を答えよ。", "stipulate", "stipulate は「（条件・規則）を規定する・明記する」。"),

        # --- ○× (54問: d1=20, d2=16, d3=18 / ○=26, ×=28) ---
        # ○× d1 (20問: ○=10, ×=10)
        tf(u, 1, "「reluctant to V」は「喜んでVしたがっている」という意味である。", False, "誤り。reluctant は「気が進まない・渋っている」。「喜んで」は eager や willing。"),
        tf(u, 1, "「come across 〜」は「〜に偶然出会う・見つける」という意味である。", True, "その通り。run into 〜 と近い意味で人や物事に出くわす際に使う。"),
        tf(u, 1, "「object to 〜」の to は前置詞であるため、後ろには名詞や動名詞（-ing）を置く。", True, "その通り。Many citizens objected to raising the fare. のように使う。"),
        tf(u, 1, "「adopt」は「新しい環境や気候に順応する」という意味で、「adapt」が「方針や計画を採用する」という意味である。", False, "誤り。逆である。adopt が「採用する・養子にする」、adapt が「順応する・適応させる」。"),
        tf(u, 1, "「boil down to 〜」は「結局〜に要約される・帰着する」という意味の句動詞である。", True, "その通り。The issue boils down to cost.（その問題は結局コストに帰着する）のように使う。"),
        tf(u, 1, "「concise」は「非常に長く回りくどい」という意味の形容詞である。", False, "誤り。concise は「簡潔な・要領を得た」という意味である。"),
        tf(u, 1, "「bear in mind that 〜」は「〜を心に留めておく」という意味である。", True, "その通り。keep in mind that 〜 と同義である。"),
        tf(u, 1, "「discuss about the problem」のように、他動詞 discuss の後ろには前置詞 about を置くのが正しい。", False, "誤り。discuss は他動詞なので about を置かずに discuss the problem とする。"),
        tf(u, 1, "「clarify」は「（曖昧な点などを）明確にする・はっきり説明する」という意味の動詞である。", True, "その通り。形容詞 clear（明確な）と同じ語源をもつ。"),
        tf(u, 1, "「mutual」は「一方的な・片思いの」という意味の形容詞である。", False, "誤り。mutual は「相互の・お互いの」（mutual understanding「相互理解」）。"),
        tf(u, 1, "「evaluate」は「（品質・成果・価値などを）評価する」という意味の動詞である。", True, "その通り。名詞形は evaluation である。"),
        tf(u, 1, "「A gradual decline in sales」は「売上の急激な増加」という意味である。", False, "誤り。gradual は「緩やかな」、decline は「減少・低下」なので「売上の緩やかな減少」を意味する。"),
        tf(u, 1, "「come into effect」は「（規則や法律などが）施行される・有効になる」という意味である。", True, "その通り。take effect と同様に使える。"),
        tf(u, 1, "「raise」は自動詞なので目的語をとらず、「Problems raised suddenly.」のように使う。", False, "誤り。raise は他動詞（raise a question など）。自動詞「生じる」は arise（Problems arose suddenly.）である。"),
        tf(u, 1, "「pursue」は「（目標や職業・研究などを）追求する・追い求める」という意味である。", True, "その通り。pursue a dream / career のように使う。"),
        tf(u, 1, "「postpone」は「予定を前倒しして早める」という意味である。", False, "誤り。postpone は「〜を延期する・先送りにする」（= put off）。"),
        tf(u, 1, "「reliable」は「頼りになる・信頼できる」という意味の形容詞である。", True, "その通り。a reliable source（信頼できる情報源）などで頻出。"),
        tf(u, 1, "「stand by a friend」は「友達を見捨てて立ち去る」という意味である。", False, "誤り。stand by 〜 は「〜のそばに立って支える・味方する」という意味。"),
        tf(u, 1, "「map out a plan」は「計画を詳しく立てる・練り上げる」という意味である。", True, "その通り。地図を描くように見通しを立てるイメージ。"),
        tf(u, 1, "「explain」は「explain me the rule」のように人の直後に物を置く第4文型で使える。", False, "誤り。explain は第4文型をとれないため、explain the rule to me とする。"),

        # ○× d2 (16問: ○=8, ×=8)
        tf(u, 2, "「compliment」は「〜を補完して完全にする」、一方「complement」は「〜に賛辞を贈る・褒める」という意味である。", False, "誤り。逆である。complement が「補完する」、compliment が「褒める・賛辞」。"),
        tf(u, 2, "「ambiguous」は「意味が複数に解釈でき、曖昧である」という意味の形容詞である。", True, "その通り。unambiguous が「明確な・曖昧さのない」となる。"),
        tf(u, 2, "「fall short of 〜」は「（期待や目標など）を大きく上回る」という意味である。", False, "誤り。fall short of 〜 は「（目標・期待などに）届かない・不足する」という意味。"),
        tf(u, 2, "「shed light on 〜」は「（謎や問題に）光を当てて解明の手がかりを与える」という意味である。", True, "その通り。cast / throw light on 〜 とも言う。"),
        tf(u, 2, "「refrain from」の後ろには常に不定詞（to V）を続ける。", False, "誤り。from は前置詞なので動名詞（-ing）や名詞を続ける（refrain from smoking）。"),
        tf(u, 2, "「phase out」は「（古い制度や製品などを）段階的に廃止する」という意味である。", True, "その通り。反対は phase in（段階的に導入する）。"),
        tf(u, 2, "「undermine」は「基盤や信頼を力強く支えて強化する」という意味の動詞である。", False, "誤り。undermine は下を掘って崩すイメージで「（信頼・基盤など）を徐々に損なう・弱める」という意味。"),
        tf(u, 2, "「live up to expectations」は「期待に応える」という意味である。", True, "その通り。expectations, standards, reputation などとよく共起する。"),
        tf(u, 2, "「empirical evidence」は「実証・観察ではなく空想だけに基づく証拠」という意味である。", False, "誤り。empirical は「経験的・観察や実験に基づく（実証的な）」という意味。"),
        tf(u, 2, "「shy away from 〜」は「〜を避ける・尻込みする」という意味の表現である。", True, "その通り。困難や責任などから身を引く際に使う。"),
        tf(u, 2, "「His alibi didn't add up.」の add up は「つじつまが合う・納得できる」という意味で使われている。", True, "その通り。否定文で「計算・話のつじつまが合わない」とよく用いる。"),
        tf(u, 2, "「bode well for 〜」は「〜にとって不吉な前兆である」という意味である。", False, "誤り。bode well for 〜 は「〜にとって吉兆・良い前兆である」（「悪い前兆」は bode ill for 〜）。"),
        tf(u, 2, "「omit」は「〜を省く・省略する」という意味の動詞である。", True, "その通り。過去形・過去分詞は t を重ねて omitted となる。"),
        tf(u, 2, "「avoid to make mistakes」は動名詞・不定詞の用法として正しい。", False, "誤り。avoid は目的語に動名詞のみをとるため avoid making mistakes とする。"),
        tf(u, 2, "「crack down on 〜」は「〜に対して厳しく取り締まる」という意味である。", True, "その通り。違法行為や違反を取り締まる文脈でよく使われる。"),
        tf(u, 2, "「dispel a myth」は「根拠のない神話や誤解を広く広める」という意味である。", False, "誤り。dispel は「（疑念・恐れ・誤解などを）追い払う・払拭する」という意味である。"),

        # ○× d3 (18問: ○=8, ×=10)
        tf(u, 3, "「exacerbate」は「（悪条件や問題などを）和らげて改善する」という意味である。", False, "誤り。exacerbate は「（問題・痛み・対立など）をさらに悪化させる」という意味である。"),
        tf(u, 3, "「run counter to 〜」は「〜に逆行する・〜と矛盾する」という意味である。", True, "その通り。run counter to common sense（常識に反する）のように使う。"),
        tf(u, 3, "「be devoid of 〜」は「〜に満ちあふれている」という意味である。", False, "誤り。be devoid of 〜 は「〜がまったくない・欠けている」という意味。"),
        tf(u, 3, "「steer clear of 〜」は「〜を避ける・関わらないようにする」という意味の慣用表現である。", True, "その通り。危険やトラブルから舵を切って避けるイメージ。"),
        tf(u, 3, "「relinquish」は「（権利や地位などを）強く主張して手放さない」という意味である。", False, "誤り。relinquish は「（権力・権利・習慣など）を放棄する・手放す」という意味。"),
        tf(u, 3, "「substantiate a claim」は「主張を具体的な証拠で裏付ける・実証する」という意味である。", True, "その通り。substance（実体・実質）を与えるイメージ。"),
        tf(u, 3, "「It dawned on me that 〜」は「私には〜がまったく理解できなかった」という意味である。", False, "誤り。dawn on 人 は「（夜が明けるように）人にふと分かり始める・気づく」という意味。"),
        tf(u, 3, "「impartial」は「特定の立場に偏らない公平な」という意味の形容詞である。", True, "その通り。neutral や unbiased に近い意味である。"),
        tf(u, 3, "「peter out」は「勢いがどんどん増して最高潮に達する」という意味である。", False, "誤り。peter out は「（熱意・資源・効果などが）次第に薄れて消える・先細りになる」という意味。"),
        tf(u, 3, "「bear out 〜」には「（証言やデータなどが予測・説を）裏付ける・支持する」という意味がある。", True, "その通り。The figures bear out his theory. のように使う。"),
        tf(u, 3, "「deprive A of B」は「AにBを親切に分け与える」という意味である。", False, "誤り。deprive A of B は「AからBを奪う・剥奪する」という意味。"),
        tf(u, 3, "「do justice to 〜」は「〜の真価を十分に伝える・正当に評価する」という意味である。", True, "その通り。Photos cannot do justice to the view.（写真ではその景色の良さを伝えきれない）のように使う。"),
        tf(u, 3, "「cogent」は「筋道が通っておらず説得力のない」という意味である。", False, "誤り。cogent は「説得力のある・明確で論理的な」という意味である。"),
        tf(u, 3, "「correspond with 〜」には「〜と一致する」「〜と文通する」という意味がある。", True, "その通り。結果や記述が一致する文脈でも頻出する。"),
        tf(u, 3, "「curtail」は「（支出・権限・時間などを）大幅に拡大する」という意味である。", False, "誤り。curtail は「〜を削減する・切り詰める・制限する」という意味。"),
        tf(u, 3, "「allocate」は「（予算や時間・人員などを）割り当てる・配分する」という意味の動詞である。", True, "その通り。名詞形は allocation である。"),
        tf(u, 3, "「irrespective of 〜」は「〜を最優先に考慮して」という意味である。", False, "誤り。irrespective of 〜 は「〜に関係なく・〜にかかわらず」（= regardless of）という意味。"),
        tf(u, 3, "「jeopardize」は「〜を危険にさらす・損なう」という意味で、endanger の類義語である。", True, "その通り。名詞 jeopardy（危険）から派生した動詞である。"),
    ]
    return items


def _build_u2() -> list[dict]:
    """eigo_c2-u2（Lesson 4-6: 環境・科学技術・AI・医療・経済・社会・異文化トピックの文脈語彙と読解）266問。
    目標内訳: d1=92, d2=85, d3=89 / 選択=156 (52/52/52), 記述=56 (20/17/19), ○×=54 (20/16/18)
    """
    u = "eigo_c2-u2"
    items: list[dict] = [
        # --- 選択 d1 (52問) ---
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWind turbines convert natural air currents into clean (   ) power.", "electrical", ("chemical", "nuclear", "fossil"), "electrical power で「電力」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCities are planting rooftop gardens to (   ) summer heat.", "absorb", ("reflect away", "multiply", "ignite"), "absorb heat で「熱を吸収する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe hospital uses advanced scanners for early cancer (   ).", "detection", ("destruction", "distraction", "reduction"), "early detection で「早期発見」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nExcessive use of chemical fertilizers can (   ) nearby lakes.", "pollute", ("purify", "protect", "preserve"), "pollute は「〜を汚染する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMany rural towns face a shrinking (   ) as young people move away.", "workforce", ("landscape", "atmosphere", "heritage"), "shrinking workforce で「縮小する労働人口」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPublic libraries give all residents equal (   ) to books and digital media.", "access", ("excess", "process", "success"), "access to 〜 で「〜へのアクセス・利用の機会」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe study compares spending (   ) between teenagers and retirees.", "patterns", ("patents", "patients", "parents"), "spending patterns で「支出傾向・消費パターン」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nRising sea levels pose a serious (   ) to low-lying coastal towns.", "threat", ("treat", "thread", "theme"), "pose a threat to 〜 で「〜に脅威をもたらす」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nAutomated factories rely on robotic arms to perform (   ) tasks.", "repetitive", ("creative", "emotional", "spontaneous"), "repetitive tasks で「反復作業・単純作業」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nGood journalism requires checking facts before publishing any (   ).", "article", ("particle", "obstacle", "vehicle"), "publish an article で「記事を公開・掲載する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe vaccine program sharply lowered the (   ) of infectious diseases.", "rate", ("rank", "role", "route"), "the rate of infectious diseases で「感染症の発生率」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nConsumers are demanding clearer labels on (   ) food packages.", "processed", ("protected", "provided", "promoted"), "processed food で「加工食品」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nOnline banking offers convenience, yet users must guard against cyber (   ).", "crime", ("climate", "crisis", "crop"), "cyber crime で「サイバー犯罪」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe city introduced electric buses to cut greenhouse gas (   ).", "emissions", ("missions", "permissions", "omissions"), "greenhouse gas emissions で「温室効果ガス排出」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCoral reefs provide shelter for a rich (   ) of marine creatures.", "variety", ("scarcity", "anxiety", "severity"), "a rich variety of 〜 で「多種多様な〜」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe museum uses virtual reality to (   ) ancient Roman streets.", "recreate", ("destroy", "neglect", "postpone"), "recreate は「（過去の風景などを）再現する・再構築する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nParents worry about the (   ) of violent video games on young children.", "impact", ("income", "input", "index"), "impact on 〜 で「〜への影響」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nFarmers rely on predictable rainfall to ensure a stable (   ).", "harvest", ("horizon", "hazard", "harbor"), "stable harvest で「安定した収穫」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nInternational aid agencies delivered clean water after the severe (   ).", "earthquake", ("landmark", "headache", "homework"), "災害後の緊急援助の文脈で earthquake（地震）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nSmall local businesses are the backbone of the regional (   ).", "economy", ("ecology", "astronomy", "anatomy"), "regional economy で「地域経済」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nTranslation software has improved, but it still struggles with cultural (   ).", "nuances", ("nutrients", "numbers", "nurses"), "cultural nuances で「文化的なニュアンス（微妙な意味合い）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe town council approved a (   ) to build a new recycling plant.", "budget", ("bucket", "blanket", "bracket"), "approve a budget で「予算を承認する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nA balanced diet supplies the body with essential vitamins and (   ).", "minerals", ("miracles", "mirrors", "missiles"), "vitamins and minerals で「ビタミンとミネラル（無機質）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nSolar energy is abundant in sunny deserts, where sunlight is rarely (   ).", "scarce", ("steady", "strong", "severe"), "scarce は「乏しい・不足している」。abundant（豊富な）の反意語。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nEngineers tested the bridge design using a computer (   ).", "model", ("medal", "metal", "moral"), "computer model で「コンピュータ上の模型・シミュレーションモデル」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe city offers tax breaks to companies that invest in (   ) technology.", "green", ("gray", "brown", "pale"), "green technology で「環境配慮型技術（クリーン技術）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nA lack of affordable housing has become an urgent urban (   ).", "issue", ("tissue", "statue", "rescue"), "urban issue で「都市問題」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nDoctors emphasize that regular handwashing reduces the (   ) of infection.", "spread", ("speed", "space", "spare"), "reduce the spread of infection で「感染の拡大を抑える」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nTraditional crafts help preserve a region's cultural (   ).", "identity", ("density", "capacity", "velocity"), "cultural identity で「文化的アイデンティティ（独自性）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe report warns that plastic debris can harm ocean (   ) for centuries.", "wildlife", ("wilderness", "welfare", "wealth"), "ocean wildlife で「海洋野生生物」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nRemote learning allows students in distant areas to (   ) live lectures.", "attend", ("absent", "avoid", "assist at"), "attend lectures で「講義に出席する・受講する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nSmart meters help households (   ) their daily electricity consumption.", "monitor", ("murder", "mirror", "minor"), "monitor consumption で「消費量を監視・記録する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe new high-speed rail line will (   ) regional tourism.", "stimulate", ("simulate", "suffocate", "separate"), "stimulate tourism で「観光を活性化する・刺激する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nScientists must share raw data openly so others can (   ) their results.", "check", ("cheat", "chase", "cheer"), "check results で「結果を検証・確認する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nOverfishing has caused a sharp drop in several ocean fish (   ).", "populations", ("pollutions", "promotions", "proportions"), "fish populations で「魚の個体数」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPublic transit helps lower traffic (   ) in busy city centers.", "congestion", ("digestion", "suggestion", "connection"), "traffic congestion で「交通渋滞」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWearing seat belts dramatically improves survival (   ) in road accidents.", "odds", ("ends", "adds", "ages"), "survival odds / chances で「生存確率・見込み」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMany consumers now prefer products made with (   ) packaging.", "minimal", ("maximum", "massive", "medical"), "minimal packaging で「最小限の包装（簡易包装）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe charity provides job training to help unemployed adults become (   ).", "independent", ("indifferent", "incomplete", "inaccurate"), "become independent で「自立する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nAstronomers discovered a distant planet orbiting a faint (   ).", "star", ("moon", "comet", "meteor"), "orbit a star で「恒星の周りを公転する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe government set strict (   ) on factory waste water.", "limits", ("habits", "credits", "profits"), "set limits on 〜 で「〜に制限・上限を設ける」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nVolunteers built temporary (   ) for families displaced by the flood.", "shelters", ("shields", "shelves", "shadows"), "temporary shelters で「仮設避難所」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMedia literacy teaches young readers how to spot (   ) news stories.", "false", ("frank", "fresh", "fluent"), "false news stories で「偽ニュース記事」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nClean drinking water is a basic human (   ) around the globe.", "right", ("flight", "sight", "height"), "human right で「人権」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe museum allows visitors to touch (   ) of ancient tools.", "replicas", ("recipes", "receipts", "refuses"), "replicas は「レプリカ・複製品」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nGeothermal plants use underground (   ) to produce electricity.", "heat", ("ice", "wind", "tide"), "geothermal（地熱の）は underground heat（地下の熱）を利用する。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nGood sleep hygiene helps regulate mood and (   ) daytime fatigue.", "prevent", ("produce", "promote", "persuade"), "prevent daytime fatigue で「日中の疲労を防ぐ」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe survey asked citizens to (   ) public parks on a five-point scale.", "rate", ("race", "raise", "reach"), "rate A on a scale で「尺度でAを評価する」。"),
        mc(u, 1, "次の短い科学コラムの内容と一致するものはどれか。\n\"Honey never spoils when sealed in a dry jar. Archaeologists have even found 3,000-year-old honey in Egyptian tombs that is still safe to eat because its low moisture prevents bacteria from growing.\"", "密閉乾燥状態のはちみつは水分が少なく細菌が繁殖しないため腐らない", ("エジプトの遺跡から見つかった3000年前のはちみつは腐っていた", "はちみつは水分が多いため細菌が増えやすい", "はちみつは冷蔵庫に入れないと数日で傷む"), "low moisture prevents bacteria from growing（低水分が細菌の増殖を防ぐ）と説明されている。"),
        mc(u, 1, "次の短い社会記事から読み取れる正しい内容はどれか。\n\"Several European cities now offer free public buses on weekends. Officials report fewer private cars downtown and higher customer visits to local shops.\"", "週末の無料バス導入により中心街の自家用車が減り、地元店舗の来客が増えた", ("無料バスを始めたことで中心街の渋滞が悪化した", "地元商店は客足が減ったと苦情を言っている", "平日のすべての電車が無料になった"), "fewer private cars downtown and higher customer visits to local shops と報告されている。"),
        mc(u, 1, "次の短いテクノロジー紹介文の要点として最も適切なものはどれか。\n\"Modern hearing aids do more than make sounds louder. Using small chips, they separate human speech from background restaurant noise so conversations sound clearer.\"", "現代の補聴器は音量を上げるだけでなく周囲の雑音から人の声を分離できる", ("補聴器はレストランの雑音を大きくするために作られた", "補聴器を使うと人の話し声が聞こえにくくなる", "最新の補聴器は音を大きくする機能を持たない"), "separate human speech from background restaurant noise so conversations sound clearer とある。"),
        mc(u, 1, "次の環境メモの内容に合うものはどれか。\n\"Composting food scraps turns kitchen waste into rich garden soil while keeping organic trash out of landfills, where it would otherwise produce methane gas.\"", "生ごみの堆肥化は肥沃な土を作り、埋立地でのメタンガス発生を減らす", ("生ごみを堆肥にすると埋立地のメタンガスが増加する", "生ごみは庭の土には使えず焼却するしかない", "コンポストはプラスチックごみを分解するための装置である"), "turns kitchen waste into rich garden soil while keeping organic trash out of landfills と述べられている。"),

        # --- 選択 d2 (52問) ---
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nRapid glacier melting could (   ) freshwater supplies for millions of mountain residents.", "disrupt", ("construct", "instruct", "restore"), "disrupt freshwater supplies で「淡水供給を混乱させる・途絶えさせる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nAI algorithms can detect subtle patterns that human doctors might (   ).", "overlook", ("overtake", "overhear", "overflow"), "overlook は「〜を見落とす」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nRising energy prices have created an economic (   ) for small manufacturers.", "burden", ("bargain", "beacon", "blossom"), "economic burden で「経済的負担」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nUrban parks help (   ) the urban heat island effect during summer.", "alleviate", ("aggravate", "accelerate", "allocate"), "alleviate は「（苦痛・問題・熱など）を和らげる・軽減する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMany consumers are skeptical of companies that make vague environmental (   ).", "claims", ("chains", "charms", "chances"), "make environmental claims で「環境配慮に関する主張（宣伝）を行う」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nLong-term exposure to loud traffic noise can (   ) blood pressure.", "elevate", ("eliminate", "evaluate", "evaporate"), "elevate blood pressure で「血圧を上昇させる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe study highlights the (   ) of early screening in preventing heart disease.", "efficacy", ("deficiency", "reluctance", "ignorance"), "efficacy は「（薬や対策などの）有効性・効力」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nStrict privacy laws aim to stop firms from (   ) user location data.", "exploiting", ("exploring", "explaining", "exporting"), "exploit は「（資源やデータ・労働力）を不当に利用・搾取する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCross-cultural exchange programs foster (   ) among students from different backgrounds.", "tolerance", ("arrogance", "resistance", "ignorance"), "foster tolerance で「寛容さを育む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nA sharp drop in bee populations threatens global crop (   ).", "pollination", ("pollution", "population", "prohibition"), "crop pollination で「作物の受粉」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nScientists warn that deep-sea mining could destroy fragile marine (   ).", "ecosystems", ("economies", "equations", "episodes"), "fragile marine ecosystems で「脆弱な海洋生態系」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe university offers scholarships to (   ) financial barriers for talented applicants.", "dismantle", ("assemble", "resemble", "multiply"), "dismantle barriers で「障壁を取り除く・解体する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nRemote work has blurred the (   ) between office hours and personal rest.", "boundary", ("bounty", "budget", "burden"), "blur the boundary between A and B で「AとBの境界をあいまいにする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nNew batteries must undergo (   ) safety testing before entering the market.", "rigorous", ("reckless", "reluctant", "random"), "rigorous safety testing で「厳格な安全性試験」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nExcessive fertilizer runoff can trigger harmful algae (   ) in coastal bays.", "blooms", ("brooms", "glooms", "looms"), "algae blooms で「藻類の大量発生（赤潮など）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPublic trust in news outlets depends on transparent (   ) of sources.", "disclosure", ("enclosure", "closure", "exposure"), "disclosure of sources で「情報源の開示」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCoastal wetlands act as natural (   ) against storm surges and flooding.", "buffers", ("bunkers", "burners", "builders"), "natural buffers against 〜 で「〜に対する自然の緩衝地帯」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMedical researchers are testing a new (   ) to deliver medicine directly to tumors.", "mechanism", ("monument", "manuscript", "metaphor"), "a mechanism to V で「〜するための仕組み・機構」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nSocial media algorithms can unintentionally (   ) existing political divisions.", "amplify", ("pacify", "simplify", "purify"), "amplify divisions で「対立や分断を増幅させる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nSoil erosion can slowly (   ) farmland fertility over decades.", "degrade", ("upgrade", "invade", "persuade"), "degrade fertility で「（土壌の）肥沃度・質を劣化させる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nSubsidies for solar panels helped (   ) the transition to clean electricity.", "expedite", ("impede", "prohibit", "postpone"), "expedite は「〜を促進する・早める」（= accelerate）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nTo avoid burnout, workers need (   ) time away from digital notifications.", "uninterrupted", ("unlimited", "unintended", "uninformed"), "uninterrupted time で「途切れない（邪魔されない）時間」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe city plans to (   ) single-use cups at public sports stadiums next year.", "ban", ("beg", "bid", "bow"), "ban 〜 で「〜を禁止する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nClimate scientists collect ice cores to (   ) atmospheric carbon levels from centuries ago.", "reconstruct", ("reject", "restrict", "relocate"), "reconstruct は「（過去のデータや姿）を再構成・復元する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nRising rents are forcing many artists to (   ) to smaller neighboring cities.", "relocate", ("allocate", "advocate", "hesitate"), "relocate to 〜 で「〜へ移転・移住する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe report urges factories to adopt (   ) water systems that reuse every drop.", "closed-loop", ("open-ended", "short-sighted", "part-time"), "closed-loop system で「循環型（クローズドループ）システム」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nClear data charts help readers (   ) complex economic trends at a glance.", "grasp", ("gasp", "graze", "glare"), "grasp trends で「傾向を把握・理解する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nAntibiotic resistance emerges when bacteria (   ) to survive common drugs.", "evolve", ("revolve", "dissolve", "involve"), "bacteria evolve to survive で「細菌が生き残るように進化する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCommunity gardens turn vacant lots into productive spaces and (   ) neighborly ties.", "nurture", ("fracture", "capture", "torture"), "nurture ties で「絆を育む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nAirlines are testing biofuels to reduce their (   ) on conventional jet fuel.", "dependence", ("independence", "confidence", "intelligence"), "dependence on 〜 で「〜への依存」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe sensor can detect tiny leaks before they cause (   ) pipe damage.", "extensive", ("expensive", "exclusive", "expressive"), "extensive damage で「広範囲に及ぶ大きな被害」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe museum's digital archive preserves fragile manuscripts for (   ).", "posterity", ("prosperity", "poverty", "priority"), "for posterity で「後世のために」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nEconomists debate whether higher minimum wages might reduce job (   ) for teens.", "availability", ("credibility", "stability", "visibility"), "job availability で「雇用の機会・求人の有無」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMany bilingual children act as language (   ) for their immigrant grandparents.", "brokers", ("breakers", "bakers", "bankers"), "language brokers で「（家族間の）言語の仲介役・通訳役」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBefore signing an app agreement, users rarely read the privacy (   ) in full.", "clauses", ("causes", "pauses", "applauses"), "privacy clauses で「プライバシー条項」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nScientists warn that light pollution can (   ) migratory birds flying at night.", "disorient", ("decorate", "dedicate", "demonstrate"), "disorient は「〜の方向感覚を失わせる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nA (   ) diet rich in fiber supports healthy gut bacteria.", "diverse", ("reverse", "adverse", "converse"), "a diverse diet で「多様な食品を含む食事」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe hospital expanded telehealth services to reach patients in (   ) areas.", "underserved", ("overcrowded", "overpriced", "understated"), "underserved areas で「サービスが行き届いていない地域（医療過疎地など）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCareful peer review helps (   ) out weak studies before publication.", "filter", ("falter", "flatter", "flutter"), "filter out 〜 で「（不要・不適切なもの）をろ過して取り除く」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe startup designed biodegradable packaging that (   ) safely in backyard soil.", "decomposes", ("composes", "imposes", "proposes"), "decompose は「（有機物などが）分解する・腐敗する」。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Automation rarely wipes out entire professions overnight; rather, it reshapes the mix of tasks workers do.\"", "Automation usually changes what tasks people perform instead of suddenly ending whole jobs.", ("Automation immediately destroys all human jobs in every industry.", "Automation never affects the kinds of tasks workers perform.", "Automation makes workers repeat the exact same tasks forever."), "rarely wipes out ... rather, it reshapes（一夜で職業全体を消すことはまれで、業務の組み合わせを作り変える）。"),
        mc(u, 2, "次の英文における \"screen\" の意味として最も適切なものはどれか。\n\"Doctors screen donated blood carefully to prevent transmitting infections.\"", "（問題がないか）検査・選別する", ("映画を上映する", "パソコンの画面を表示する", "太陽光を遮る"), "screen donated blood で「献血された血液を（感染症などがないか）検査・スクリーニングする」。"),
        mc(u, 2, "次の英文における \"currency\" の意味として最も適切なものはどれか。\n\"The theory gained wide currency among educators after the 2020 study.\"", "普及・通用性", ("外国通貨", "最新のニュース", "電流の流れ"), "gain currency で「（考えや言葉などが）広く通用する・普及する」。"),
        mc(u, 2, "次の英文における \"yield\" の意味として最も適切なものはどれか。\n\"Drought-tolerant rice varieties can maintain steady yields even during dry summers.\"", "収穫高・産出量", ("投資の利回り", "道路の譲り合い", "圧力への降伏"), "steady yields（安定した収穫量）を表す名詞の用法。"),
        mc(u, 2, "次の短い科学記事から読み取れる正しい内容はどれか。\n\"Unlike incandescent bulbs, which release up to 90% of their energy as heat, LEDs convert most electricity directly into visible light, lasting up to 25 times longer.\"", "LED電球は熱として失われるエネルギーが少なく、白熱電球より長寿命である", ("白熱電球は電気のほとんどを直接可視光に変える", "LED電球は白熱電球の25倍の熱を放出する", "LED電球と白熱電球の寿命はほぼ同じである"), "incandescent bulbs release up to 90% as heat に対し、LEDs convert most electricity directly into light, lasting up to 25 times longer と対比されている。"),
        mc(u, 2, "次の社会研究の要約として最も適切なものはどれか。\n\"A study of 400 commuters found that people who walked or biked to work reported higher morning energy than car drivers, even when travel time was identical.\"", "通勤時間が同じでも、徒歩や自転車通勤の人の方が車通勤の人より朝の活力を高く感じた", ("車通勤の人は徒歩通勤の人より必ず通勤時間が短い", "自転車通勤の人は朝のエネルギーが最も低いと報告された", "通勤手段と朝の気分には何の相関もなかった"), "even when travel time was identical（移動時間が同じであっても）徒歩・自転車の方が higher morning energy を報告した。"),
        mc(u, 2, "次の環境記事から推測できることはどれか。\n\"When supermarkets placed 'ugly' crooked carrots next to perfect ones at the same price, shoppers ignored them. When priced 30% lower with a sign reading 'Naturally Grown, Less Waste,' sales matched normal carrots.\"", "価格割引と環境への意義を伝える表示の併用が規格外野菜の購入を促した", ("消費者は形が曲がったニンジンを通常価格でも喜んで買う", "30%値上げすれば規格外ニンジンの方がよく売れる", "看板を出すとニンジンの売上がゼロになる"), "30%値下げと 'Less Waste' の表示によって通常品と同等に売れたことから、両者の組み合わせが有効とわかる。"),
        mc(u, 2, "次の医療ニュースの内容と一致するものはどれか。\n\"Wearable fitness watches can remind users to stand up hourly, yet researchers note that short alerts alone rarely build lasting habits unless paired with social support.\"", "端末の通知だけでは運動習慣が定着しにくく、周囲の支援と組み合わせることが重要である", ("スマートウォッチの通知さえあれば誰でも一生運動を続けられる", "1時間ごとに立つことは健康に悪影響を与える", "研究者はスマートウォッチの使用を全面禁止すべきだと主張している"), "short alerts alone rarely build lasting habits unless paired with social support と述べられている。"),
        mc(u, 2, "次のメディア記事の要旨として最も適切なものはどれか。\n\"Fact-checking websites work best when readers pause before sharing sensational posts. Even a ten-second check of the original source sharply cuts the spread of false rumors.\"", "扇情的な投稿を共有する前に10秒でも元情報源を確認すると誤情報の拡散を大きく防げる", ("ファクトチェックサイトは誤情報の拡散をまったく減らせない", "元の情報源を調べるには最低でも10時間かかる", "話題の投稿は確認せずすぐに拡散するのが正しい"), "Even a ten-second check of the original source sharply cuts the spread of false rumors が中心主張。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCities are installing permeable pavements so rainwater can (   ) into the soil naturally.", "seep", ("leap", "weep", "sweep"), "seep into 〜 で「〜にじわじわ染み込む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe study warns against drawing broad conclusions from a (   ) sample size.", "tiny", ("vast", "broad", "dense"), "tiny sample size で「ごく小さな標本サイズ（サンプル数）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nTransparent labeling empowers shoppers to make (   ) choices at the supermarket.", "informed", ("ignored", "inferior", "infinite"), "make informed choices で「十分な情報に基づいた賢明な選択をする」。"),

        # --- 選択 d3 (52問) ---
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nUnregulated extraction of groundwater can rapidly (   ) aquifers faster than rain replenishes them.", "deplete", ("replenish", "preserve", "augment"), "deplete は「（資源・貯蔵など）を枯渇させる・激減させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nAlgorithmic curation can trap users in echo chambers, (   ) preexisting biases.", "reinforcing", ("dismantling", "alleviating", "refuting"), "reinforce biases で「偏見を強化する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new antibiotic showed remarkable potency while leaving beneficial gut microbes (   ).", "intact", ("infected", "impaired", "extinct"), "intact は「損なわれていない・無傷の」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nPolicy makers must weigh short-term industrial output against long-term ecological (   ).", "viability", ("vulnerability", "volatility", "hostility"), "ecological viability で「生態学的な存続可能性・持続可能性」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe study noted a stark (   ) between wealthy districts with parks and poorer ones lacking shade.", "disparity", ("harmony", "similarity", "proximity"), "a stark disparity between A and B で「AとBの顕著な格差」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nScientists caution against (   ) causation from a mere statistical correlation.", "inferring", ("referring", "deferring", "conferring"), "infer A from B で「BからAを推論する」。相関関係と因果関係の混同を戒める頻出文脈。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nMicroplastics are now so (   ) in marine food webs that traces appear even in Arctic ice.", "ubiquitous", ("scarce", "obsolete", "transient"), "ubiquitous は「至る所に存在する・遍在する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTo ensure fairness, AI hiring tools must be audited to (   ) hidden demographic bias.", "mitigate", ("perpetuate", "escalate", "aggravate"), "mitigate bias で「偏見を軽減・緩和する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe treaty aims to (   ) cross-border trade in endangered wildlife.", "curb", ("spur", "foster", "fuel"), "curb は「〜を抑制する・歯止めをかける」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nChronic sleep deprivation can (   ) cognitive performance as severely as alcohol.", "impair", ("enhance", "restore", "bolster"), "impair cognitive performance で「認知能力を損なう・低下させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nResearchers stressed that preliminary lab success does not automatically (   ) clinical safety.", "warrant", ("weaken", "withhold", "waver"), "warrant は「〜を正当化する・保証する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIn an era of information overload, critical reading is an indispensable (   ).", "safeguard", ("hazard", "liability", "setback"), "safeguard は「保護手段・安全装置・防波堤」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nRising temperatures have forced several alpine plant species to (   ) toward higher peaks.", "migrate", ("stagnate", "shrivel", "submerge"), "migrate は「移動する・移住する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nEarly warnings about soil erosion went largely (   ) until severe dust storms hit.", "unheeded", ("unleashed", "unraveled", "unveiled"), "go unheeded で「無視される・聞き入れられない」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe firm promised to (   ) its supply chain so every supplier met labor standards.", "overhaul", ("overlook", "overthrow", "overhear"), "overhaul は「〜を全面的に見直す・徹底的に点検改修する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWhile digital archives preserve texts, rapid format changes can render old files (   ).", "obsolete", ("abundant", "resilient", "lucrative"), "render A obsolete で「Aを時代遅れで使い物にならなくする」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe committee praised the engineer's (   ) approach, which solved two problems with one device.", "ingenious", ("ingenuous", "indigenous", "indignant"), "ingenious は「独創的な・巧妙な」。ingenuous（無邪気な）、indigenous（固有の）と区別。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nPublic health campaigns are most effective when messages are tailored to (   ) communities.", "specific", ("generic", "indifferent", "hostile"), "be tailored to specific communities で「特定の地域社会に合わせて調整される」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe economist argued that short-term subsidies only mask deeper (   ) flaws.", "structural", ("superficial", "seasonal", "accidental"), "structural flaws で「構造的な欠陥」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHeavy reliance on a single export crop leaves small economies (   ) to price shocks.", "vulnerable", ("immune", "resistant", "indifferent"), "be vulnerable to 〜 で「〜に対して脆弱である・影響を受けやすい」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nAstronomers use infrared telescopes to peer through dense dust clouds that (   ) visible light.", "obscure", ("illuminate", "emit", "amplify"), "obscure は「〜を遮る・覆い隠す・分かりにくくする」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe report warns that unchecked coastal development will (   ) natural flood defenses.", "erode", ("fortify", "bolster", "cultivate"), "erode defenses で「防御基盤を侵食する・弱める」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTo prevent conflicts of interest, reviewers must remain strictly (   ) from funding firms.", "detached", ("attached", "devoted", "indebted"), "be detached from 〜 で「〜から距離を置いている・切り離されて中立である」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nSolar microgrids allow island villages to generate power locally, increasing energy (   ).", "resilience", ("reluctance", "negligence", "ignorance"), "energy resilience で「エネルギーの回復力・強靭性」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe archaeologist warned that looting can permanently (   ) priceless historical context.", "obliterate", ("preserve", "document", "illuminate"), "obliterate は「〜を完全に消し去る・抹消する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nScientists must (   ) between random weather variations and long-term climate shifts.", "differentiate", ("integrate", "assimilate", "collaborate"), "differentiate between A and B で「AとBを区別する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWhen medical resources are scarce, hospitals must establish transparent criteria for (   ).", "allocation", ("allegation", "alienation", "alteration"), "allocation of resources で「資源の配分」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe documentary captures the quiet (   ) of craftsmen preserving wooden boatbuilding.", "dedication", ("hesitation", "indifference", "hostility"), "dedication は「献身・ひたむきな取り組み」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nAlthough the drug reduced symptoms quickly, researchers monitored patients for (   ) side effects.", "adverse", ("diverse", "converse", "reverse"), "adverse side effects で「有害な副作用」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new satellite network aims to bridge connectivity gaps in (   ) mountainous regions.", "isolated", ("integrated", "crowded", "adjacent"), "isolated mountainous regions で「孤立した山岳地域」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nOpen-source software allows programmers worldwide to inspect code and (   ) bugs swiftly.", "rectify", ("ratify", "magnify", "falsify"), "rectify bugs / errors で「バグや誤りを修正・是正する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nOver decades, industrial runoff led to the gradual (   ) of the once-thriving estuary.", "deterioration", ("restoration", "preservation", "celebration"), "deterioration は「悪化・劣化」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nA balanced media ecosystem requires diverse voices rather than a handful of firms (   ) news.", "monopolizing", ("diversifying", "decentralizing", "democratizing"), "monopolize は「〜を独占する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe study found that green schoolyards (   ) students' stress levels after math tests.", "attenuated", ("escalated", "intensified", "aggravated"), "attenuate は「（強さ・ストレス・影響など）を弱める・軽減する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTo keep clinical trials unbiased, neither doctors nor patients know who receives the (   ).", "placebo", ("panacea", "paradox", "penalty"), "二重盲検試験で偽薬を表す placebo（プラセボ）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nCultural preservation does not mean freezing traditions in time; living crafts naturally (   ).", "adapt", ("fossilize", "stagnate", "perish"), "文脈の「伝統を時間の中に凍結させるのではなく、生きた工芸は自然に変化・適応する」から adapt が適切。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"The convenience of one-click shopping often masks its hidden environmental toll.\"", "Easy online ordering can hide the serious ecological damage it causes.", ("One-click shopping is always better for the environment than local stores.", "Shoppers clearly see the environmental cost of every online order.", "Online stores charge an extra toll to protect the environment."), "masks its hidden environmental toll ＝ 「隠れた環境への負荷・代償を覆い隠す」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Correlation alone does not establish that one variable triggers the other.\"", "Two trends moving together do not prove that one causes the other.", ("Whenever two data sets correlate, one definitely causes the other.", "Statistical correlation is useless in scientific research.", "Variables that correlate can never be studied scientifically."), "Correlation does not establish causation（相関関係は因果関係を証明しない）。"),
        mc(u, 3, "次の英文における \"harbor\" の意味として最も適切なものはどれか。\n\"Warm ocean currents harbor extraordinarily rich coral biodiversity.\"", "（生き物などを）宿す・育む", ("船を港に避難させる", "疑念を抱く", "港湾税を課す"), "環境・生態系が主語の harbor は「（生物・生態など）を宿す・生息場所とする」。"),
        mc(u, 3, "次の英文における \"exhaust\" の意味として最も適切なものはどれか。\n\"Without sustainable planning, rapid mining could exhaust regional groundwater within twenty years.\"", "〜を使い果たす・枯渇させる", ("自動車の排気ガス", "人を疲れ果てさせる", "詳細に調査し尽くす"), "exhaust groundwater で「地下水を枯渇させる・使い果たす」。"),
        mc(u, 3, "次の英文における \"arrest\" の意味として最も適切なものはどれか。\n\"Prompt reforestation helped arrest soil erosion along the steep riverbanks.\"", "〜を食い止める・阻止する", ("容疑者を逮捕する", "注意を引きつける", "心停止を起こす"), "arrest erosion / spread で「（悪化・侵食など）を食い止める・進行を止める」。"),
        mc(u, 3, "次の短文読解を読んで、筆者の結論として最も適切なものを選べ。\n\"When researchers gave households real-time displays of electricity use, energy consumption initially fell by 12%. Six months later, however, savings shrank to 3% as families stopped checking the screen—showing that feedback works best when paired with automated controls.\"", "電力表示だけの節電効果は時間とともに薄れるため、自動制御との併用が効果的である", ("リアルタイム表示を導入すれば半年後も12%以上の節電がずっと続く", "家庭の電力消費は自動制御を使ってもまったく減らない", "家族は半年後には電力を一切使わなくなった"), "savings shrank to 3% ... showing that feedback works best when paired with automated controls と結論づけている。"),
        mc(u, 3, "次の短文読解から読み取れる正しい内容はどれか。\n\"Critics once feared that public bike-share systems would hurt local bicycle shops. Yet data from twelve cities showed repair revenues actually rose, as casual riders gradually bought their own bikes.\"", "シェアサイクルの普及は自転車店の修理売上を増やし、新車購入にもつながった", ("シェアサイクルの導入により12都市すべての自転車店が閉店した", "シェアサイクルの利用者は自分の自転車を決して買わない", "自転車店の売上はシェアサイクル開始前の半分に減った"), "repair revenues actually rose, as casual riders gradually bought their own bikes と述べられている。"),
        mc(u, 3, "次の短文読解から推測できる正しい内容はどれか。\n\"In many languages, words for new technologies start as metaphors from older tools—we 'scroll' a screen like parchment and store files in 'folders.' These familiar terms lower the mental barrier for first-time users.\"", "古い道具に由来する比喩的なIT用語は、初心者が新技術を理解する心理的ハードルを下げる", ("古い言葉を使うとユーザーは画面操作をまったく理解できなくなる", "パピルスや羊皮紙は現代のスマートフォンより後に発明された", "IT用語には比喩表現が一切含まれていない"), "These familiar terms lower the mental barrier for first-time users と述べられている。"),
        mc(u, 3, "次の短文読解の内容と一致するものはどれか。\n\"While planting a single tree species quickly creates timber, mixed-species forests withstand droughts and insect outbreaks far better, because different trees support diverse soil fungi and predators.\"", "多様な樹種を混ぜた森林は、単一樹種の林よりも干ばつや害虫被害に強い", ("単一樹種だけの森の方が干ばつと害虫に圧倒的に強い", "混合林は土壌の菌類を減らすために作られる", "多様な樹種を植えると木材生産が完全に不可能になる"), "mixed-species forests withstand droughts and insect outbreaks far better と説明されている。"),
        mc(u, 3, "次の短文読解の空所に入る最も適切な文を選べ。\n\"Antibiotics save millions of lives, yet they are powerless against viral infections like the common cold. (   ) Public education is therefore vital to help patients understand when antibiotics are actually needed.\"", "Overusing them for viral colds only speeds up the rise of resistant bacteria.", ("Consequently, doctors recommend taking antibiotics for every mild headache.", "Therefore, all viruses can be cured within one day using standard antibiotics.", "In contrast, bacteria never develop resistance regardless of how drugs are used."), "ウイルス性の風邪には抗生物質が効かないという前文と、適正使用の啓発が必要だという後文をつなぐ「ウイルス性風邪への乱用が耐性菌を増やす」が最適。"),
        mc(u, 3, "次の短文読解から読み取れる筆者の見解はどれか。\n\"Citizen science apps let hikers upload photos of rare butterflies, creating massive datasets impossible for small university teams to gather alone. Still, experts must verify submissions so misidentifications do not skew migration maps.\"", "市民科学アプリは膨大なデータ収集に役立つが、専門家による検証が不可欠である", ("市民が撮った写真は専門家より常に正確なので確認は不要である", "大学の研究チームだけで世界中の蝶のデータを完全に集められる", "誤同定があっても移動地図の正確さにはまったく影響しない"), "creating massive datasets ... Still, experts must verify submissions と述べられている。"),
        mc(u, 3, "次の短文読解における \"that\" が指す内容として最も適切なものはどれか。\n\"Some architects cover office glass with subtle dot patterns visible to birds but nearly invisible to humans. Field counts show that cuts fatal bird-window collisions by over 70%.\"", "オフィスの窓ガラスに鳥に見える微細なドット模様を施すこと", ("オフィスビルの窓ガラスをすべてレンガ壁に交換すること", "野鳥を都市部から別の地域へすべて移送すること", "人間が窓の外を見られないようにブラインドを閉めること"), "前の文の施策（cover office glass with subtle dot patterns ...）を主語の that が受けている。"),
        mc(u, 3, "次の短文読解の内容と一致するものはどれか。\n\"Although AI translation apps handle routine travel phrases smoothly, human translators remain essential for legal contracts and poetry, where subtle ambiguity or tone carries decisive weight.\"", "定型的な旅行表現はAI翻訳で対応できても、契約書や詩では人間の翻訳者が不可欠である", ("AI翻訳アプリは詩の微妙な韻やニュアンスも人間より完璧に訳せる", "法律契約書では言葉の曖昧さや語調はまったく重要ではない", "旅行で使う簡単なフレーズでさえAI翻訳は一切処理できない"), "routine travel phrases は得意でも legal contracts and poetry では human translators remain essential と述べている。"),
        mc(u, 3, "次の短い経済解説から読み取れる正しい内容はどれか。\n\"Raising interest rates makes borrowing costlier, which tends to cool inflation by slowing consumer spending. However, if rates rise too sharply, small businesses may delay hiring or investing in new equipment.\"", "利上げはインフレ抑制に役立つ一方、急激すぎると中小企業の雇用や投資を冷え込ませる恐れがある", ("金利を上げると借入コストが下がり消費が急激に過熱する", "金利が急上昇すると中小企業は必ず新規採用を増やす", "利上げは物価上昇に対して何の影響も与えない"), "cool inflation と if rates rise too sharply, small businesses may delay hiring or investing の両面を述べている。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nStrict transparency standards help deter companies from (   ) financial losses.", "concealing", ("revealing", "disclosing", "publishing"), "deter A from -ing で「Aが〜するのを抑止する」。losses を「隠蔽する（concealing）」が文脈に合う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nUrban planners now favor walkable neighborhoods that reduce car (   ).", "dependency", ("independency", "deficiency", "proficiency"), "car dependency で「車への依存」。"),

        # --- 記述 (56問: d1=20, d2=17, d3=19) ---
        # 記述 d1 (20問)
        wr(u, 1, "「（熱や水・知識など）を吸収する」を意味する a で始まる英語の動詞（原形）を答えよ。", "absorb", "absorb は「〜を吸収する・（熱・知識など）を取り込む」。"),
        wr(u, 1, "「（公害・水・空気など）を汚染する」を意味する p で始まる英語の動詞（原形）を答えよ。", "pollute", "pollute は「〜を汚染する」。名詞形は pollution。"),
        wr(u, 1, "「（利用や接近の）権利・機会・アクセス」を意味する a で始まる英語の名詞を答えよ。", "access", "access to 〜 で「〜へのアクセス・利用の機会」。"),
        wr(u, 1, "「（健康や環境などへの）脅威」を意味する t で始まる英語の名詞（単数形）を答えよ。", "threat", "pose a threat to 〜 で「〜への脅威となる」。"),
        wr(u, 1, "「（ガスなどの）排出（物）」を意味する e で始まる英語の名詞（単数形）を答えよ。", "emission", "emission は「排出・放出」。動詞は emit。"),
        wr(u, 1, "「（問題・論点・雑誌の号）など」を意味する i で始まる5文字の英語の名詞（単数形）を答えよ。", "issue", "issue は「問題・課題・発行号」。"),
        wr(u, 1, "「（地域の）経済」を意味する e で始まる英語の名詞を答えよ。", "economy", "economy は「経済」。形容詞は economic / economical。"),
        wr(u, 1, "「（影響・衝撃）」を意味する i で始まる英語の名詞（単数形）を答えよ。", "impact", "have an impact on 〜 で「〜に影響を与える」。"),
        wr(u, 1, "「（資源・時間・水など）が乏しい・不足している」を意味する s で始まる英語の形容詞を答えよ。", "scarce", "scarce は「乏しい・希少な」。名詞形は scarcity。"),
        wr(u, 1, "「（調査などの）予算」を意味する b で始まる英語の名詞（単数形）を答えよ。", "budget", "budget は「予算」。"),
        wr(u, 1, "「（経済や観光など）を刺激する・活気づける」を意味する s で始まる英語の動詞（原形）を答えよ。", "stimulate", "stimulate は「〜を刺激する・活性化する」。"),
        wr(u, 1, "「（交通）渋滞」を表す traffic (   ) を完成させるよう、c で始まる名詞1語を答えよ。", "congestion", "traffic congestion で「交通渋滞」。"),
        wr(u, 1, "「（講義・会議など）に出席する」を意味する a で始まる英語の動詞（原形）を答えよ。", "attend", "attend は「〜に出席する」を表す他動詞。"),
        wr(u, 1, "「（消費や活動など）を監視・記録する」を意味する m で始まる英語の動詞（原形）を答えよ。", "monitor", "monitor は「〜を監視する・経過観察する」。"),
        wr(u, 1, "「（地震）」を意味する e で始まる英語の名詞（単数形）を答えよ。", "earthquake", "earthquake は「地震」。"),
        wr(u, 1, "「（野生動物・野生生物）」を意味する w で始まる不可算名詞を答えよ。", "wildlife", "wildlife は「野生生物」（集合的に不可算名詞として扱う）。"),
        wr(u, 1, "「（犯罪）」を意味する c で始まる5文字の英語の名詞（単数形）を答えよ。", "crime", "crime は「犯罪」。cyber crime（サイバー犯罪）など。"),
        wr(u, 1, "「（避難所・保護施設）」を意味する s で始まる英語の名詞（単数形）を答えよ。", "shelter", "shelter は「避難所・シェルター・保護」。"),
        wr(u, 1, "「（農作物の）収穫・収穫期」を意味する h で始まる英語の名詞（単数形）を答えよ。", "harvest", "harvest は「収穫・収穫物」。"),
        wr(u, 1, "「（経済的・精神的に）自立した・独立した」を意味する i で始まる英語の形容詞を答えよ。", "independent", "independent は「自立した・独立した」。"),

        # 記述 d2 (17問)
        wr(u, 2, "「（苦痛・熱・問題など）を和らげる・軽減する」を意味する a で始まる英語の動詞（原形）を答えよ。", "alleviate", "alleviate は「〜を和らげる・軽減する」。", ["mitigate"]),
        wr(u, 2, "「（重要な点など）を見落とす・見過ごす」を意味する o で始まる英語の動詞（原形）を答えよ。", "overlook", "overlook は「〜を見落とす・軽視する」。"),
        wr(u, 2, "「（経済的・精神的な）負担・重荷」を意味する b で始まる6文字の英語の名詞（単数形）を答えよ。", "burden", "burden は「負担・重荷」。"),
        wr(u, 2, "「（薬・対策などの）有効性・効能」を意味する e で始まる英語の名詞を答えよ。", "efficacy", "efficacy は「有効性・効力」。"),
        wr(u, 2, "「（資源・労働力など）を不当に利用する・活用する」を意味する e で始まる英語の動詞（原形）を答えよ。", "exploit", "exploit は「〜を搾取する・不当に利用する・（資源を）開発利用する」。"),
        wr(u, 2, "「（他人の意見・多様性への）寛容さ」を意味する t で始まる英語の名詞を答えよ。", "tolerance", "tolerance は「寛容・耐性」。形容詞は tolerant。"),
        wr(u, 2, "「（植物の）受粉」を意味する p で始まる英語の名詞を答えよ。", "pollination", "pollination は「受粉」。動詞は pollinate。"),
        wr(u, 2, "「（2つのものの間の）境界（線）」を意味する b で始まる英語の名詞（単数形）を答えよ。", "boundary", "boundary は「境界・境界線」。"),
        wr(u, 2, "「厳格な・厳密な・徹底した」を意味する r で始まる英語の形容詞を答えよ。", "rigorous", "rigorous は「厳格な・厳しい・緻密な」。"),
        wr(u, 2, "「（情報・秘密の）開示・公表」を意味する d で始まる英語の名詞を答えよ。", "disclosure", "disclosure は「開示・暴露」。動詞は disclose。"),
        wr(u, 2, "「（音・信号・影響など）を増幅させる・強める」を意味する a で始まる英語の動詞（原形）を答えよ。", "amplify", "amplify は「〜を増幅する・拡大する」。"),
        wr(u, 2, "「（土地・質など）を劣化させる・低下させる」を意味する d で始まる英語の動詞（原形）を答えよ。", "degrade", "degrade は「〜の質を下げる・劣化させる・品位を落とす」。"),
        wr(u, 2, "「（手続き・処理など）を早める・促進する」を意味する e で始まる英語の動詞（原形）を答えよ。", "expedite", "expedite は「〜を迅速に進める・促進する」。"),
        wr(u, 2, "「〜を禁止する」を意味する b で始まる3文字の英語の動詞（原形）を答えよ。", "ban", "ban は「〜を禁止する」。"),
        wr(u, 2, "「（会社・人などが）別の場所へ移転する・移住する」を意味する r で始まる英語の動詞（原形）を答えよ。", "relocate", "relocate は「移転する・配置し直す」。"),
        wr(u, 2, "「（状態や傾向など）を把握する・しっかり理解する」を意味する g で始まる5文字の英語の動詞（原形）を答えよ。", "grasp", "grasp は「〜をしっかりと握る・理解する」。"),
        wr(u, 2, "「（有機物・ゴミなどが）分解する・腐敗する」を意味する d で始まる英語の動詞（原形）を答えよ。", "decompose", "decompose は「分解する・腐敗する」。"),

        # 記述 d3 (19問)
        wr(u, 3, "「（資源・エネルギーなど）を枯渇させる・使い果たす」を意味する d で始まる英語の動詞（原形）を答えよ。", "deplete", "deplete は「〜を激減させる・枯渇させる」。", ["exhaust"]),
        wr(u, 3, "「（偏見・制度など）を強化する・補強する」を意味する r で始まる英語の動詞（原形）を答えよ。", "reinforce", "reinforce は「〜を補強する・強化する」。"),
        wr(u, 3, "「無傷の・損なわれていない・完全なままの」を意味する i で始まる6文字の英語の形容詞を答えよ。", "intact", "intact は「無傷の・損なわれていない」。"),
        wr(u, 3, "「（格差・不均衡・違い）」を意味する d で始まる英語の名詞（単数形）を答えよ。", "disparity", "disparity は「格差・不均衡・相違」。"),
        wr(u, 3, "「（データや事実から）推論する・推測する」を意味する i で始まる5文字の英語の動詞（原形）を答えよ。", "infer", "infer A from B で「BからAを推論する」。"),
        wr(u, 3, "「至る所に存在する・遍在する」を意味する u で始まる英語の形容詞を答えよ。", "ubiquitous", "ubiquitous は「至る所にある・遍在する」。"),
        wr(u, 3, "「（問題や傾向など）を抑制する・歯止めをかける」を意味する c で始まる4文字の英語の動詞（原形）を答えよ。", "curb", "curb は「〜を抑える・抑制する」。"),
        wr(u, 3, "「（能力・機能など）を損なう・低下させる」を意味する i で始まる6文字の英語の動詞（原形）を答えよ。", "impair", "impair は「〜を損なう・悪化させる」。"),
        wr(u, 3, "「〜を正当化する・保証する」を意味する w で始まる7文字の英語の動詞（原形）を答えよ。", "warrant", "warrant は「〜を正当化する・保証する」。"),
        wr(u, 3, "「（鳥や人などが）移動する・移住する」を意味する m で始まる英語の動詞（原形）を答えよ。", "migrate", "migrate は「移住する・（渡り鳥などが）移動する」。"),
        wr(u, 3, "「時代遅れの・廃れた」を意味する o で始まる英語の形容詞を答えよ。", "obsolete", "obsolete は「時代遅れの・使われなくなった」。"),
        wr(u, 3, "「〜に対して脆弱である・傷つきやすい」を表す形容詞になるよう、空所に v で始まる1語を入れよ。\nCoastal towns are especially (   ) to rising sea levels.", "vulnerable", "be vulnerable to 〜 で「〜に脆弱である・影響を受けやすい」。"),
        wr(u, 3, "「（視界や意味など）を覆い隠す・分かりにくくする」を意味する o で始まる英語の動詞（原形）を答えよ。", "obscure", "obscure は「〜を不明瞭にする・覆い隠す」（形容詞「曖昧な・無名の」）。"),
        wr(u, 3, "「（海岸や土・信頼など）を侵食する・徐々にむしばむ」を意味する e で始まる5文字の英語の動詞（原形）を答えよ。", "erode", "erode は「〜を侵食する・むしばむ」。名詞形は erosion。"),
        wr(u, 3, "「（災害や変化からの）回復力・強靭性」を意味する r で始まる英語の名詞を答えよ。", "resilience", "resilience は「回復力・弾力性・レジリエンス」。"),
        wr(u, 3, "「（跡形もなく）消し去る・抹消する」を意味する o で始まる英語の動詞（原形）を答えよ。", "obliterate", "obliterate は「〜を完全に消し去る・跡形もなく破壊する」。"),
        wr(u, 3, "「有害な・逆の・不利な」を意味する a で始まる7文字の英語の形容詞を答えよ。", "adverse", "adverse effects / conditions（悪影響・悪条件）などで使う。"),
        wr(u, 3, "「（市場や情報などを）独占する」を意味する m で始まる英語の動詞（原形）を答えよ。", "monopolize", "monopolize（英綴り monopolise）は「〜を独占する」。", ["monopolise"]),
        wr(u, 3, "「（誤りや欠陥を）是正する・修正する」を意味する r で始まる7文字の英語の動詞（原形）を答えよ。", "rectify", "rectify は「（誤り・不備）を正す・是正する」。"),

        # --- ○× (54問: d1=20, d2=16, d3=18 / ○=26, ×=28) ---
        # ○× d1 (20問: ○=10, ×=10)
        tf(u, 1, "「greenhouse gas emissions」は「温室効果ガスの排出」という意味である。", True, "その通り。環境問題の英文で最もよく使われる表現の一つ。"),
        tf(u, 1, "「scarce」は「至る所に大量にあり余っている」という意味の形容詞である。", False, "誤り。scarce は「乏しい・不足している・希少な」という意味である。"),
        tf(u, 1, "「pose a threat to 〜」は「〜に脅威をもたらす・脅威となる」という意味である。", True, "その通り。Climate change poses a threat to island nations. のように使う。"),
        tf(u, 1, "「processed food」は「一切手を加えていない生の天然食材」という意味である。", False, "誤り。processed food は「加工食品」を指す。"),
        tf(u, 1, "「traffic congestion」は「交通渋滞」を表す英語表現である。", True, "その通り。traffic jam と同様に使えるやや硬めの表現。"),
        tf(u, 1, "「attend to the class」が「授業に出席する」という意味の標準的な表現である。", False, "誤り。授業や会議に「出席する」ときは他動詞 attend を直接目的語と結び、attend the class とする。"),
        tf(u, 1, "「repetitive tasks」は「同じ動作を何度も繰り返す反復作業」という意味である。", True, "その通り。repeat（繰り返す）から派生した形容詞 repetitive を用いる。"),
        tf(u, 1, "「shrinking workforce」は「急速に増え続ける労働人口」という意味である。", False, "誤り。shrink は「縮む・減少する」なので「縮小する労働力（人口）」を意味する。"),
        tf(u, 1, "「regional economy」は「地域経済」という意味である。", True, "その通り。region（地域）の形容詞 regional を用いる。"),
        tf(u, 1, "「early detection」は「病気などを手遅れになってから発見すること」という意味である。", False, "誤り。early detection は「早期発見」を意味する。"),
        tf(u, 1, "「preserve cultural identity」は「文化的な独自性・アイデンティティを守る」という意味である。", True, "その通り。文化保護のトピックでよく使われる。"),
        tf(u, 1, "「minimal packaging」は「何重にも厳重に施された過剰包装」という意味である。", False, "誤り。minimal は「最小限の」なので「簡易包装・最小限の包装」を指す。"),
        tf(u, 1, "「spot false news」の spot は「（誤りや偽ニュースなどを）見抜く・見つける」という意味である。", True, "その通り。動詞 spot は「見つけ出す・気づく」の意でよく使われる。"),
        tf(u, 1, "「recreate」は「すでに存在するものを完全に破壊する」という意味である。", False, "誤り。recreate は「再現する・再創造する」という意味である。"),
        tf(u, 1, "「geothermal energy」は地下の熱を利用する「地熱エネルギー」を指す。", True, "その通り。geo-（地球・地面）＋ thermal（熱の）から成る語。"),
        tf(u, 1, "「access to education」は「教育を受ける機会をすべて奪うこと」という意味である。", False, "誤り。access to 〜 は「〜へのアクセス・利用する権利や機会」を意味する。"),
        tf(u, 1, "「wildlife」は通常、単数・複数の区別なく不可算名詞として扱われる。", True, "その通り。protect local wildlife のように無冠詞単数形で使う。"),
        tf(u, 1, "「temporary shelters」は「何百年も住み続ける恒久的な宮殿」という意味である。", False, "誤り。temporary は「一時的な・仮設の」なので「仮設避難所」を意味する。"),
        tf(u, 1, "「a rich variety of species」は「多種多様な生物種」という意味である。", True, "その通り。biodiversity の言い換えとしてもよく登場する。"),
        tf(u, 1, "「cut emissions」は「排出量を大幅に増やす」という意味である。", False, "誤り。この文脈の cut は「削減する・減らす」という意味である。"),

        # ○× d2 (16問: ○=8, ×=8)
        tf(u, 2, "「alleviate」は「（問題や苦痛など）を和らげる・軽減する」という意味である。", True, "その通り。ease や relieve と類義である。"),
        tf(u, 2, "「exploit」は常に「人々を助けて無償で奉仕する」という良い意味だけで使われる。", False, "誤り。exploit には「（労働者や立場を）不当に利用・搾取する」という否定的な意味と「（資源などを）開発利用する」という意味がある。"),
        tf(u, 2, "「rigorous testing」は「厳格で徹底的な試験」という意味である。", True, "その通り。医薬品やソフトウェアの安全検査などで頻出する。"),
        tf(u, 2, "「for posterity」は「自分一人の今の楽しみのためだけに」という意味である。", False, "誤り。for posterity は「後世の人々のために・将来の世代のために」という意味である。"),
        tf(u, 2, "「decompose」は微生物などによって有機物が「分解する・腐敗する」という意味を持つ。", True, "その通り。biodegradable（生分解性の）と関連して環境記事でよく出る。"),
        tf(u, 2, "「disorient」は「迷子になった人に正しい方角をはっきり教える」という意味である。", False, "誤り。disorient は「方向感覚・見当識を失わせる・混乱させる」という意味。"),
        tf(u, 2, "「make informed choices」は「十分な情報に基づいて賢明な判断・選択をする」という意味である。", True, "その通り。消費者教育や医療インフォームド・コンセントの文脈でよく使う。"),
        tf(u, 2, "「expedite」は「物事の進行をわざと遅らせて妨害する」という意味である。", False, "誤り。expedite は「（処理や移行を）迅速に進める・促進する」という意味である。"),
        tf(u, 2, "「closed-loop system」は資源や水を循環させて再利用する仕組みを指す。", True, "その通り。循環型経済（circular economy）の文脈で重要。"),
        tf(u, 2, "「degrade farmland」は「農地をより豊かで肥沃な土地に改良する」という意味である。", False, "誤り。degrade は「質を劣化させる・低下させる」という意味である。"),
        tf(u, 2, "「screen donated blood」は、献血された血液に病原体などがないか検査することを指す。", True, "その通り。医療文脈での動詞 screen は「検査・選別する」を意味する。"),
        tf(u, 2, "「blur the boundary」は「二つの領域の境界線をより鮮明に引き直す」という意味である。", False, "誤り。blur は「ぼやかす・曖昧にする」なので「境界を曖昧にする」という意味。"),
        tf(u, 2, "「extensive damage」は「広範囲に及ぶ大きな被害」という意味である。", True, "その通り。extensive（広範な）と expensive（高価な）の混同に注意。"),
        tf(u, 2, "「gain currency」は「新しい紙幣を銀行で両替する」という意味だけを表す。", False, "誤り。ideas や theories について gain currency と言う場合は「広く通用する・普及する」という意味になる。"),
        tf(u, 2, "「uninterrupted rest」は「邪魔されることのない連続した休息」という意味である。", True, "その通り。interrupt（中断する）の否定形容詞形である。"),
        tf(u, 2, "「underserved communities」は「過剰なほど十分な公共サービスを受けている地域」のことである。", False, "誤り。underserved は「十分なサービスが行き届いていない（恵まれない）」という意味。"),

        # ○× d3 (18問: ○=8, ×=10)
        tf(u, 3, "「Correlation proves causation.」は科学的方法論として常に成り立つ原則である。", False, "誤り。統計学や科学読解の定番命題は「Correlation does not imply causation.（相関関係は因果関係を意味しない）」である。"),
        tf(u, 3, "「ubiquitous」は「至る所に存在する・どこにでも見られる」という意味の形容詞である。", True, "その通り。ユビキタス（ubiquitous computing）の語源でもある。"),
        tf(u, 3, "「intact」は「粉々に砕けて修復不能な状態」という意味である。", False, "誤り。intact は「無傷の・損なわれていない・そのまま残っている」という意味。"),
        tf(u, 3, "「vulnerable to 〜」は「〜に対して脆弱である・影響を受けやすい」という意味である。", True, "その通り。opposite は immune to 〜 / resilient to 〜 など。"),
        tf(u, 3, "「obsolete」は「最先端で将来性のある」という意味の形容詞である。", False, "誤り。obsolete は「時代遅れの・廃れて使われなくなった」という意味。"),
        tf(u, 3, "「reinforce biases」は「既存の偏見や先入観をさらに強める」という意味である。", True, "その通り。SNSのアルゴリズム問題などで頻出の表現。"),
        tf(u, 3, "「adverse side effects」は「期待された以上の素晴らしい治癒効果」という意味である。", False, "誤り。adverse は「不利な・有害な・逆の」という意味なので「有害な副作用」を指す。"),
        tf(u, 3, "「arrest the spread of erosion」の arrest は「進行を食い止める・阻止する」という意味である。", True, "その通り。「逮捕する」以外に「（動き・進行を）止める」という意味がある。"),
        tf(u, 3, "「go unheeded」は「すべての人から熱心に聞き入れられて実行される」という意味である。", False, "誤り。unheeded は heed（注意を払う）の否定なので「無視される・聞き流される」という意味。"),
        tf(u, 3, "「rectify errors」は「誤りや欠陥を正して是正する」という意味である。", True, "その通り。correct や fix のフォーマルな類義語である。"),
        tf(u, 3, "「deplete aquifers」は「地下水層を新しい雨水で満杯にする」という意味である。", False, "誤り。deplete は「使い果たす・枯渇させる」という意味。「補充する」は replenish。"),
        tf(u, 3, "「impair cognitive ability」は「認知能力を損なう・低下させる」という意味である。", True, "その通り。sleep deprivation（睡眠不足）などの文脈でよく使われる。"),
        tf(u, 3, "「monopolize the market」は「多くの小規模事業者が市場を公平に分け合うこと」を意味する。", False, "誤り。monopolize は「市場などを独占する」という意味である。"),
        tf(u, 3, "「obliterate historical records」は「歴史的記録を跡形もなく消し去る」という意味である。", True, "その通り。完全に消滅させる強い動詞である。"),
        tf(u, 3, "「stark disparity」は「ほとんど気づかないほどわずかな違い」という意味である。", False, "誤り。stark（きわだった・あからさまな）と disparity（格差）で「顕著な格差」を意味する。"),
        tf(u, 3, "「attenuate stress」は「ストレスを和らげる・弱める」という意味である。", True, "その通り。reduce や weaken の学術的な言い換えとして使われる。"),
        tf(u, 3, "「ingenuous」と「ingenious」はどちらも「独創的で発明の才がある」という意味の同一単語である。", False, "誤り。ingenious が「独創的な・巧妙な」、ingenuous が「無邪気な・率直な」という別の語である。"),
        tf(u, 3, "「placebo」は有効成分を含まない偽薬であり、比較臨床試験の対照群に用いられる。", True, "その通り。placebo effect（プラセボ効果）としても知られる。"),
    ]
    return items


def _build_u3() -> list[dict]:
    """eigo_c2-u3（Lesson 7-10: 論理接続・修辞/倒置/譲歩構文・パラフレーズ・共通テスト/難関大長文読解）266問。
    目標内訳: d1=92, d2=84, d3=90 / 選択=157 (52/52/53), 記述=56 (20/17/19), ○×=53 (20/15/18)
    """
    u = "eigo_c2-u3"
    items: list[dict] = [
        # --- 選択 d1 (52問) ---
        mc(u, 1, "次の英文の空所に入る最も適切な接続副詞を選べ。\nThe museum's entrance hall was crowded; (   ), the upper galleries were peaceful.", "meanwhile", ("therefore", "consequently", "moreover"), "meanwhile は「一方で・その間に」（状況の対比や同時進行）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な接続副詞を選べ。\nShe checked every calculation twice; (   ), her final report contained zero errors.", "accordingly", ("however", "otherwise", "nevertheless"), "accordingly は「それに応じて・したがって」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nPublic buses save fuel; (   ), they reduce parking shortages downtown.", "in addition", ("in contrast", "by contrast", "on the contrary"), "in addition は「さらに・加えて」（追加）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nHe claims to hate classical music; (   ), he listens to Mozart every morning.", "yet", ("thus", "hence", "so"), "yet は「それにもかかわらず・しかし」（逆接）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) he lacked formal training, he built an award-winning solar car.", "Although", ("Because", "Unless", "Since"), "「正式な訓練を受けていなかったけれども」という譲歩を表す Although。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe train was delayed; (   ), we arrived at the conference just before the keynote.", "nonetheless", ("therefore", "furthermore", "similarly"), "nonetheless は「それにもかかわらず」（= nevertheless）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou can gain fluency in English; (   ), it requires daily exposure and practice.", "however", ("moreover", "consequently", "besides"), "主張に条件や留意点を対置する逆接の however。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nWe brought extra batteries; (   ), the camera would have died halfway up the mountain.", "otherwise", ("moreover", "similarly", "therefore"), "otherwise は「そうでなければ（もし予備を持ってきていなかったら）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nNorthern regions experience long winters, (   ) southern islands enjoy mild weather year-round.", "whereas", ("because", "unless", "until"), "whereas は「〜であるのに対して（対比）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe recipe calls for fresh basil; (   ), dried herbs work well in winter.", "alternatively", ("consequently", "therefore", "moreover"), "alternatively は「あるいは別の方法として」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe forgot to attach the PDF file; (   ), he had to send a second email.", "hence", ("nevertheless", "however", "meanwhile"), "hence は「それゆえに・したがって」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nSome learners memorize lists; (   ), others learn words through short stories.", "on the other hand", ("as a result", "in fact", "for example"), "on the other hand は「他方では・一方で」（対比）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe experiment failed three times. (   ), the fourth trial produced clear results.", "Eventually", ("Initially", "Previously", "Formerly"), "eventually は「最終的に・ついに」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nHe speaks three languages fluently—(   ), Japanese, English, and Korean.", "namely", ("otherwise", "nonetheless", "however"), "namely は「すなわち・具体的には」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nShe dislikes noisy malls; (   ), she prefers small neighborhood bookshops.", "instead", ("moreover", "besides", "meanwhile"), "instead は「その代わりに」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) you follow every safety instruction, the lab procedure is completely safe.", "As long as", ("Even though", "Unless", "In spite of"), "As long as 〜 で「〜する限り（条件）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) its compact size, the portable speaker produces remarkably rich bass.", "Despite", ("Although", "Because", "Unless"), "its compact size は名詞句なので前置詞 Despite（〜にもかかわらず）を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease read the guidelines carefully (   ) signing the volunteer agreement.", "before", ("while", "during", "until"), "前置詞 before + -ing で「〜する前に」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) arriving at the summit, the climbers took a group photo.", "Upon", ("During", "While", "Until"), "Upon -ing で「〜するとすぐに・〜するやいなや」（= On -ing）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe workshop was cancelled (   ) low registration numbers.", "due to", ("because", "since", "although"), "low registration numbers は名詞句なので前置詞句 due to を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe worked tirelessly, (   ) earning the respect of every colleague.", "thus", ("yet", "nor", "but"), "thus -ing で「それによって〜しながら／こうして〜し」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe museum allows photography; (   ), flash use is strictly prohibited.", "however", ("therefore", "furthermore", "likewise"), "許可しつつ制限を加える逆接の however。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nExercise strengthens the heart; (   ), it improves sleep quality at night.", "likewise", ("however", "otherwise", "conversely"), "likewise は「同様に」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe didn't complain about the delay; (   ), she offered to help organize luggage.", "rather", ("therefore", "consequently", "likewise"), "rather は「むしろ（それどころか）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe survey covered 2,000 adults (   ) ages ranged from twenty to sixty.", "whose", ("who", "whom", "which"), "先行詞 adults の「年齢（ages）」を受ける所有格の関係代名詞 whose。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe library offers quiet study rooms, (   ) makes exam preparation easier.", "which", ("that", "what", "who"), "カンマの後ろで前の節全体を受ける非制限用法の関係代名詞 which。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt is vital that every participant (   ) the briefing before entering the lab.", "attend", ("attends", "attended", "to attend"), "It is vital that S (should) + 原形（仮定法現在）なので attend。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe wishes she (   ) joined the school orchestra in her first year.", "had", ("has", "have", "would"), "過去の事実に反する願望なので I wish S + 過去完了（had joined）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIf we (   ) left ten minutes earlier, we would have caught the express train.", "had", ("have", "were", "did"), "仮定法過去完了の条件節 If S + had + 過去分詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) from the wet footprints on the floor, someone entered just moments ago.", "Judging", ("Judged", "To judge", "Judge"), "Judging from 〜 で「〜から判断すると」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) speaking, urban apartments are smaller than suburban houses.", "Broadly", ("Broad", "Widely", "Narrow"), "Broadly speaking で「大まかに言えば・概して」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe puzzle was (   ) easier than the students had expected.", "far", ("very", "too", "so"), "比較級 easier を強調する副詞は far / much / even。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nNo sooner had the lights dimmed (   ) the curtain rose.", "than", ("when", "until", "before"), "No sooner ... than 〜 で「〜するやいなや」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nScarcely had he sat down (   ) his phone began to ring.", "when", ("than", "then", "that"), "Scarcely ... when 〜 で「〜するとすぐに」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nNot only (   ) she speak Mandarin, but she also writes poetry in it.", "does", ("is", "has", "did be"), "Not only が文頭にあるため、現在形の疑問文語順 does she speak に倒置される。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI would rather walk in the rain (   ) wait an hour for a crowded bus.", "than", ("to", "from", "over"), "would rather A than B で「BするよりはむしろAしたい」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe prefers silent reading (   ) watching late-night television.", "to", ("than", "over", "for"), "prefer A to B で「BよりAを好む」（前置詞 to を使う）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe is (   ) a gifted pianist that audiences travel hours to hear her.", "such", ("so", "very", "quite too"), "such + a/an + 形容詞 + 名詞 + that 〜 の構文。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt goes without (   ) that regular sleep supports memory.", "saying", ("telling", "talking", "speaking"), "It goes without saying that 〜 で「〜は言うまでもない」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe couldn't help (   ) proud when his students won the science prize.", "feeling", ("to feel", "felt", "feel"), "cannot help -ing で「〜せずにはいられない」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWith the deadline (   ) near, the team worked late into the evening.", "drawing", ("drawn", "drew", "to draw"), "付帯状況 with + O + C。deadline が「近づいている」能動関係なので drawing。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe sat quietly with his legs (   ), waiting for the interview.", "crossed", ("crossing", "cross", "to cross"), "脚は「組まれる」受動関係なので過去分詞 crossed。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) in 1928, the historic theater has hosted thousands of concerts.", "Built", ("Building", "To build", "Build"), "分詞構文。the historic theater は「建てられた」側なので過去分詞 Built。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) finished her presentation, Maya answered questions from the floor.", "Having", ("Being", "Have", "To have"), "完了形の分詞構文 Having + 過去分詞（主節より前の動作完了）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) it difficult to concentrate while loud music is playing.", "find", ("think to", "feel as", "say"), "find + it + 形容詞 + to V（形式目的語 it）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe must keep our promise, (   ) happens during the event.", "whatever", ("however", "whichever", "whenever"), "whatever happens で「何が起ころうとも」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) hard the exam is, staying calm helps you avoid silly errors.", "However", ("Whatever", "Whichever", "Whoever"), "However + 形容詞 + S + V で「どれほど〜でも」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt was my biology teacher (   ) inspired me to study marine ecosystems.", "who", ("which", "what", "whom"), "強調構文 It is/was ... that/who 〜 で強調対象が人（主格）なので who（または that）。"),
        mc(u, 1, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Were I in your position, I would accept the internship offer.\"", "If I were in your position, I would accept the internship offer.", ("Because I was in your position, I accepted the internship offer.", "Even though I am in your position, I will reject the offer.", "I used to be in your position when I took the internship."), "If を省略して Were が文頭に出た仮定法過去の倒置構文。"),
        mc(u, 1, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"She had no alternative but to cancel the outdoor concert.\"", "She was forced to cancel the outdoor concert because no other option existed.", ("She had several great alternatives to canceling the concert.", "She gladly chose to hold the outdoor concert as planned.", "She canceled the concert even though better options were available."), "have no alternative but to V ＝ 「Vするほか選択肢がない」。"),
        mc(u, 1, "次の短い論説文の要旨として最も適切なものはどれか。\n\"Short afternoon naps of 15 to 20 minutes can sharpen alertness without causing grogginess. However, sleeping longer than 40 minutes often pushes the brain into deep sleep, making waking up harder.\"", "15〜20分の短い昼寝は集中力を高めるが、40分を超えると目覚めがつらくなる", ("昼寝は長ければ長いほど目覚めがすっきりする", "15分の昼寝をすると必ず深い睡眠に入って起きられなくなる", "昼寝はどんな長さであっても日中の注意力には効果がない"), "15 to 20 minutes sharpen alertness に対し、longer than 40 minutes makes waking up harder と対比されている。"),
        mc(u, 1, "次の短い説明文から読み取れる正しい内容はどれか。\n\"Before paper money appeared, societies used items like salt or shells as currency because they were durable and easy to divide. Later, metal coins offered standardized weight and value.\"", "紙幣が登場する以前は、耐久性や分割しやすさから塩や貝殻が通貨として使われていた", ("金属硬貨は塩や貝殻よりも前の時代に作られた", "紙幣が最初に発明され、その後で貝殻が通貨になった", "塩や貝殻は重さを標準化できないため通貨としてまったく使われなかった"), "Before paper money appeared ... used items like salt or shells ... Later, metal coins と時系列で説明されている。"),

        # --- 選択 d2 (52問) ---
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCities are widening bike lanes; (   ), car commutes are slowly declining in central areas.", "consequently", ("nevertheless", "conversely", "nonetheless"), "consequently は「その結果として」（因果関係）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOlder readers prefer printed newspapers; (   ), younger adults check headlines on mobile apps.", "conversely", ("therefore", "accordingly", "furthermore"), "conversely は「それとは逆に」（対比）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe study relied on self-reported diaries; (   ), memory bias may affect the accuracy.", "therefore", ("however", "conversely", "meanwhile"), "「自己申告の日記に頼った→したがって記憶の偏りが影響し得る」で therefore。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) its initial high cost, geothermal heating saves substantial money over twenty years.", "Notwithstanding", ("Because of", "Owing to", "Provided"), "Notwithstanding 〜（＝ Despite 〜）で「〜にもかかわらず」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe new software is powerful, (   ) somewhat difficult for beginners to navigate.", "albeit", ("unless", "because", "whereas"), "albeit + 形容詞/句 で「〜ではあるけれども（とはいえ）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe treaty applies (   ) all member states commit to regular emissions reporting.", "insofar as", ("even though", "lest", "whereas"), "insofar as 〜 で「〜である限りにおいて・〜の程度まで」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) that the sample size is small, the researchers called for wider follow-up studies.", "Given", ("Granting to", "Despite that", "Suppose"), "Given that 〜 で「〜であることを考慮すると」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) that translation apps have improved, idioms still puzzle automated systems.", "Granted", ("Provided", "Unless", "Supposing"), "Granted that 〜 で「確かに〜ではあるが（譲歩）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe museum stayed open late; (   ) that, visitor numbers doubled on Friday nights.", "beyond", ("despite", "without", "within"), "beyond that で「それに加えて・さらに」（= besides that）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe must invest in flood barriers; (   ), coastal towns face repeated damage.", "otherwise", ("likewise", "meanwhile", "furthermore"), "otherwise は「さもなければ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe two studies used different methods; (   ), both reached remarkably similar conclusions.", "nonetheless", ("consequently", "therefore", "hence"), "方法が異なるのに結論が似ていた、という譲歩・逆接の nonetheless。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) had the speaker finished her first slide than the projector went dark.", "No sooner", ("Hardly", "Scarcely", "Only after"), "後ろに than があるので No sooner had ... than 〜。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOnly after checking every sensor (   ) the engineers restart the turbine.", "did", ("were", "had", "was"), "Only after ... が文頭に出たため主節が過去形の疑問文語順 did the engineers restart になる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nLittle (   ) the hikers know that the mountain weather would change so suddenly.", "did", ("had", "were", "have"), "否定語 Little が文頭に出て後ろに原形 know があるので倒置の did。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nSeldom (   ) we witnessed such widespread cooperation across rival companies.", "have", ("did", "are", "were"), "否定語 Seldom が文頭に出て後ろに過去分詞 witnessed があるので have we witnessed。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nTry (   ) he might, he could not open the rusted iron gate.", "as", ("though if", "although", "even"), "動詞の原形 + as/though + S + may/might で「どれほど〜しようとしても（譲歩）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHero (   ) she is, the explorer remains modest about her polar expedition.", "as", ("although", "even", "while"), "無冠詞の名詞 + as + S + V で「〜ではあるが（譲歩）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) it not been for the lighthouse, the ship would have struck the reef.", "Had", ("If", "Were", "Should"), "If it had not been for 〜 の倒置表現 Had it not been for 〜。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) you encounter any errors, please contact the IT help desk immediately.", "Should", ("Were", "Had", "Would"), "万一の仮定法未来 If you should encounter ... の倒置 Should you encounter ...。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIf he had listened to his coach then, he (   ) be competing in the finals today.", "would", ("will", "had", "has"), "混合仮定法（条件節＝過去の事実に反する仮定、帰結節＝現在の結果 would + 原形 today）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe behaves as if he (   ) lived in Paris for decades, though he only visited once.", "had", ("has", "have", "would"), "主節（現在）より前の事実に反する仮定なので as if S + 過去完了（had lived）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI am (   ) convinced that open dialogue resolves most workplace disputes.", "firmly", ("hardly", "barely", "scarcely"), "firmly convinced で「固く確信している」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nA smartphone is no more a substitute for real friendship (   ) a photo is for a meal.", "than", ("as", "that", "like"), "no more A than B で「Bでないのと同様にAではない」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe is not so much shy (   ) cautious about speaking before gathering all facts.", "as", ("than", "like", "but"), "not so much A as B で「AというよりはむしろB」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe hotel wasn't luxury—far (   ) it—yet the staff's warmth made our stay memorable.", "from", ("off", "away", "out"), "far from it で「それどころかまったくそうではない」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe rarely has time to read novels, (   ) alone write book reviews.", "let", ("leave", "much", "still"), "let alone 〜 で「〜は言うまでもなく」（= much less / still less）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nReading is to the intellect (   ) exercise is to physical stamina.", "what", ("which", "that", "as"), "A is to B what C is to D で「CとDの関係はAとBの関係と同じだ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) what may, our team will present the finished prototype on Friday.", "Come", ("Go", "Be", "Do"), "Come what may で「何が起こっても（仮定法現在の慣用表現）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBe that as it (   ), we still need clear rules before launching the forum.", "may", ("can", "will", "must"), "Be that as it may で「それはそうとしても・たとえそうであっても」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe bought two dictionaries, neither of (   ) listed that rare idiom.", "which", ("them", "that", "what"), "カンマで接続詞なしに2節をつなぐため、関係代名詞の非制限用法 neither of which を使う（them だと接続詞が必要）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe committee interviewed five applicants, all of (   ) had volunteer experience.", "whom", ("who", "they", "which"), "人を受ける前置詞 of の目的格関係代名詞 whom（all of whom）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThat is the village (   ) ancient pottery kiln was recently restored.", "whose", ("where", "which", "that"), "後ろに名詞句 ancient pottery kiln が無冠詞で続いているので「その村の窯」を表す所有格 whose。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt was not until midnight (   ) the rescue team reached the mountain cabin.", "that", ("when", "which", "until"), "It was not until A that B の強調構文（「Aになって初めてBした」）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) all its convenience, instant messaging cannot fully replace face-to-face tone.", "For", ("With", "By", "In"), "For all 〜（＝ In spite of 〜）で「〜にもかかわらず」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe delayed the outdoor play, (   ) the weather report warned of lightning.", "as", ("despite", "due to", "regardless of"), "後ろに節（S + V）が続くので理由の接続詞 as（= since / because）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe left the room without (   ) a word to anyone.", "saying", ("to say", "said", "say"), "without -ing で「〜せずに」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) having practiced for months, the choir felt nervous before the competition.", "Despite", ("Although", "Even if", "Whereas"), "having practiced（動名詞句）の前に置くので前置詞 Despite。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe has nothing to do (   ) the rumor circulating online.", "with", ("for", "about", "of"), "have nothing to do with 〜 で「〜と何の関係もない」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe two brothers have little in (   ) except their love for jazz.", "common", ("general", "particular", "public"), "have ... in common で「共通点がある」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe old bridge is on the (   ) of collapsing unless repaired soon.", "verge", ("edge", "border", "margin"), "on the verge of -ing で「まさに〜しようとしている（寸前である）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThey discussed the proposal at (   ) before taking a final vote.", "length", ("height", "width", "depth"), "at length で「長々と・詳しく・詳細に」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBy and (   ), public feedback on the new bus routes has been favorable.", "large", ("wide", "broad", "great"), "By and large で「概して・全体として」。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Not until she read the letter twice did she grasp its hidden warning.\"", "She did not notice the hidden warning until she read the letter a second time.", ("She understood the hidden warning before reading the letter at all.", "Even after reading the letter twice, she failed to notice any warning.", "She read the letter once and immediately grasped its warning."), "Not until A did S V ＝ 「Aして初めて〜した」。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"He is anything but indifferent to environmental protection.\"", "He cares deeply about protecting the environment.", ("He does not care about environmental protection at all.", "He cares only about things other than the environment.", "He pretends to be interested in environmental issues."), "anything but indifferent（決して無関心ではない）＝ cares deeply。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"All things considered, the community festival was a remarkable success.\"", "Taking every factor into account, the community festival succeeded impressively.", ("Nobody considered attending the community festival this year.", "Only one aspect of the community festival was considered successful.", "Despite ignoring all feedback, the festival succeeded."), "All things considered ＝ 「あらゆることを考慮に入れると」。"),
        mc(u, 2, "次の短い論説文の空所に入る最も適切な論理接続詞を選べ。\n\"Online courses offer unmatched flexibility for working adults. (   ), completion rates often lag behind in-person classes because students lack face-to-face encouragement.\"", "Conversely", ("Consequently", "Furthermore", "Accordingly"), "利点（柔軟性）と欠点（修了率の低さ）を対比させているため Conversely（反対に・一方で）が最適。"),
        mc(u, 2, "次の短文読解から読み取れる筆者の結論はどれか。\n\"In a famous psychology test, people rated a cup of coffee higher when told it was expensive, even though both cups held the exact same brew. Expectations clearly shape how we experience everyday tastes.\"", "事前情報による期待が、実際の味覚や体験の評価を大きく左右する", ("高価なコーヒー豆は安価な豆と化学的にまったく同じである", "被験者は高価だと言われたコーヒーを最も低く評価した", "人は価格情報に一切影響されずに味だけを正確に判断する"), "Expectations clearly shape how we experience everyday tastes が結論。"),
        mc(u, 2, "次の短文読解の内容と一致するものはどれか。\n\"While early robots replaced mainly physical factory tasks, modern AI tools increasingly assist with drafting reports and analyzing images—pushing schools to emphasize critical evaluation over rote memorization.\"", "AIの発展に伴い、学校教育では単純暗記より批判的評価力が重視されるようになっている", ("現代のAIは工場の肉体労働しか支援できない", "学校では批判的思考を廃止して丸暗記だけを増やすべきだ", "初期のロボットは主に報告書の作成や画像分析を行っていた"), "pushing schools to emphasize critical evaluation over rote memorization と述べられている。"),
        mc(u, 2, "次の短文読解から推測できる正しい内容はどれか。\n\"When a city redesigned intersections with brighter paint and shorter crossing distances, pedestrian accidents dropped by 40%. Yet drivers complained that turning felt slightly slower—an acceptable trade-off for saving lives.\"", "筆者は運転手のわずかな時間的負担よりも歩行者の命を守る安全性を優先すべきだと考えている", ("筆者は運転手の苦情を受けて交差点を元の危険な設計に戻すべきだと言っている", "横断距離を短くしたことで歩行者の事故が40%増加した", "交差点の塗装を明るくしても事故件数には変化がなかった"), "an acceptable trade-off for saving lives（命を救うための受け入れられるトレードオフ）という評価表現から推測できる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe larger the sample size grows, the (   ) evident it becomes that early action matters.", "more", ("most", "much", "many"), "the + 比較級 (more evident), the + 比較級。evident の前なので more。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe spoke softly (   ) fear of waking the patients in the recovery room.", "for", ("in", "on", "with"), "for fear of -ing で「〜することを恐れて」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou had better leave early, (   ) you get stuck in rush-hour traffic.", "lest", ("unless", "provided", "whether"), "lest S + 現在形/should 原形 で「〜しないように・〜するといけないから」。"),

        # --- 選択 d3 (53問) ---
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nEconomic growth helps reduce poverty; (   ), rising living costs can still strain low-income families.", "that said", ("by the same token", "in essence", "to conclude"), "前文の肯定点を認めつつ逆の側面に転じる「とはいえ・そうは言っても」＝ that said。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nStrict hygiene protects hospital patients; (   ), careful data security shields online users from harm.", "by the same token", ("on the contrary", "nevertheless", "conversely"), "by the same token で「同じ理由で・同様に」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe study didn't prove that music raises IQ; (   ), it showed that practice builds focus.", "rather", ("therefore", "accordingly", "similarly"), "前の否定文を受けて「そうではなく・むしろ」と補足・訂正する接続副詞 rather。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe two essays disagree on tax rates; (   ), both argue that public schools need steady funding.", "still", ("therefore", "consequently", "namely"), "still は文頭で「それでもやはり・とはいえ」（逆接・譲歩の接続副詞）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWe must cut emissions across factories, transport, and homes. (   ), every sector has a role to play.", "Put simply", ("On the contrary", "Conversely", "Nevertheless"), "Put simply で「簡単に言えば・要するに」（要約・言い換え）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nHe showed remarkable resilience; (   ), he bounced back stronger after every setback.", "in other words", ("on the contrary", "nevertheless", "conversely"), "restate/paraphrase（言い換え）の in other words「言い換えれば」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nCritics predicted the museum would lose visitors after raising fees; (   ), attendance hit a record high.", "on the contrary", ("for instance", "by the same token", "similarly"), "on the contrary で「それどころか（予測とは正反対に）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) that the climate models differ slightly, all project warmer summers ahead.", "Notwithstanding", ("Provided", "Unless", "Because"), "Notwithstanding that 〜 で「〜であるにもかかわらず」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) as the old castle may appear, it has withstood three major earthquakes.", "Fragile", ("Fragilely", "To fragile", "Being fragile"), "形容詞 + as + S + may + V で「どれほど〜に見えようとも（譲歩）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nSo (   ) was the speaker's logic that not a single skeptic raised an objection.", "compelling", ("compelled", "compel", "to compel"), "So + 形容詞 + V + S + that 〜 の倒置構文。logic（論理）が「説得力のある」なので compelling。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nSuch (   ) the force of the typhoon that ancient cedar trees were uprooted.", "was", ("were", "did", "had"), "Such + be動詞 + 主語 + that 〜 の倒置構文。主語 the force が単数なので was。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNot a single detail (   ) the detective overlook while inspecting the study.", "did", ("was", "had", "has"), "目的語 Not a single detail が文頭に出た倒置構文。overlook が原形なので did。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nOnly by verifying primary sources (   ) journalists avoid spreading false rumors.", "can", ("are", "do be", "have"), "Only by -ing が文頭に出て主節が倒置（can journalists avoid）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNowhere (   ) you find a richer collection of medieval maps than in this archive.", "will", ("did not", "are", "have"), "否定語 Nowhere が文頭に出て後ろが原形 find なので will you find。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nUnder no circumstances (   ) personal medical records be shared without consent.", "should", ("are", "do", "have"), "Under no circumstances（いかなる状況でも〜ない）が文頭に出た倒置（should ... be shared）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nAt no time (   ) the research team compromise on participant safety.", "did", ("was", "had", "has"), "At no time（一度も〜ない）が文頭に出た倒置（did the team compromise）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) it to rain throughout the weekend, the outdoor concert would move indoors.", "Were", ("Should", "Had", "If"), "Were S to V ...（仮定法未来の倒置「万一〜すれば」）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe spoke with such clarity as (   ) leave no room for misunderstanding.", "to", ("that", "for", "of"), "such A as to V で「VするほどのA（〜なほど…）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe is no (   ) talented a sculptor than her famous mentor.", "less", ("more", "better", "rather"), "no less + 形容詞 + a + 名詞 + than 〜 で「〜に劣らず…な（どちらも同様に〜）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe old clock is not so much broken (   ) badly in need of oiling.", "as", ("than", "like", "for"), "not so much A as B で「AというよりむしろB」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTo say (   ) of its artistic value, the painting serves as a rare historical record.", "nothing", ("none", "neither", "nobody"), "to say nothing of 〜 で「〜は言うまでもなく」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) that he were here right now, what advice would he offer us?", "Suppose", ("Provided", "Unless", "Despite"), "Suppose (that) 〜 で「もし〜と仮定したら」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWhat with the power failure and the snowstorm, it is a (   ) we arrived safely.", "wonder", ("mystery", "doubt", "chance"), "it is a wonder (that) 〜 で「〜なのは不思議・奇跡的だ」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is the very last person (   ) would betray a friend's confidence.", "who", ("which", "whom", "what"), "先行詞 the very last person（人・主格）を受ける関係代名詞 who（または that）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe adopted a rescue dog, (   ) turned out to be the smartest decision she ever made.", "which", ("that", "what", "who"), "カンマの後ろで前の節全体を受ける非制限用法の which。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe visited the observatory, from (   ) roof you can see the entire bay.", "whose", ("which", "where", "that"), "前置詞 from の後ろに「その天文台の屋根」を表す所有格 whose + roof。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe extent (   ) which screen habits affect sleep depends on bedtime timing.", "to", ("in", "on", "by"), "the extent to which 〜 で「〜する程度」（to an extent と呼応）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThis is the precise mechanism by (   ) plants convert sunlight into chemical energy.", "which", ("what", "that", "how"), "前置詞 by の直後に置く関係代名詞は which（that は不可）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) all his apparent confidence, he quietly doubted his own readiness.", "For", ("In", "By", "To"), "For all 〜（＝ In spite of 〜）で「〜にもかかわらず」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nMany novices tend to overthink minor errors, (   ) is common at early stages.", "as", ("what", "that", "who"), "カンマの後ろで前文全体を受ける疑似関係代名詞 as（as is common ...）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) from the museum's roof, the surrounding autumn hills looked like a tapestry.", "Viewed", ("Viewing", "To view", "View"), "主節の主語 the surrounding autumn hills は「見られる」側なので過去分詞 Viewed。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) having been warned about steep cliffs, some hikers ignored the barrier.", "In spite of", ("Although", "Even though", "Unless"), "後ろが having been warned（動名詞句）なので前置詞句 In spite of。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"The discovery is noteworthy not least because it challenges centuries of consensus.\"", "The discovery is important, especially since it questions a long-held agreement.", ("The discovery is unimportant because it ignores centuries of agreement.", "The discovery only matters because scientists have always agreed on it.", "The discovery is the least interesting finding in recent centuries."), "not least because 〜 ＝ 「とりわけ〜という理由で（特に〜なので）」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Little did anyone foresee that a tiny startup would transform global shipping.\"", "Almost nobody predicted that a small new firm would reshape worldwide transport.", ("Everyone clearly expected the tiny startup to dominate global shipping.", "A few experts accurately foresaw the startup's tiny impact on shipping.", "The startup failed to change global shipping despite high expectations."), "Little did S + 原形 ＝ 「Sはほとんど〜しなかった（誰も予測しなかった）」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"He is far from being satisfied with merely passing the preliminary round.\"", "He is definitely not content with just getting through the first stage.", ("He has traveled far after passing the preliminary round happily.", "He is completely satisfied with barely passing the preliminary round.", "He refused to enter the preliminary round because it was too far."), "far from -ing ＝ 「〜するどころか決して〜ない」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"It is one thing to praise diversity in speeches; it is quite another to practice it daily.\"", "Talking positively about diversity is very different from actually living it out each day.", ("Praising diversity in speeches automatically guarantees daily practice.", "Speaking about diversity and practicing it are essentially identical.", "People who praise diversity rarely bother giving speeches about it."), "A is one thing; B is quite another ＝ 「AとBはまったく別物だ」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Scarcely had the peace treaty been signed when new disputes emerged.\"", "New disputes appeared almost immediately after the peace treaty was signed.", ("New disputes ended permanently once the peace treaty was signed.", "The treaty could not be signed because new disputes emerged beforehand.", "Both sides waited many years after signing the treaty before disagreeing."), "Scarcely had ... when 〜 ＝ 「〜するやいなや」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"She would be the last to claim that her model predicts every storm flawlessly.\"", "She would never boast that her model forecasts every storm with zero errors.", ("She was the final scientist to announce that her model is flawless.", "She always insists that her storm model is completely error-free.", "She waited until the end to claim her model never fails."), "would be the last to V ＝ 「決してVしない人だ」。"),
        mc(u, 3, "次の短文読解を読んで、空所に入る最も適切な文を選べ。\n\"For decades, urban planners assumed wider roads ease congestion. (   ) Known as 'induced demand,' wider highways simply encourage more people to drive, quickly filling the new lanes.\"", "Yet traffic studies repeatedly reveal the exact opposite outcome.", ("Consequently, adding two extra lanes permanently eliminates every traffic jam.", "Therefore, drivers immediately switch to trains whenever highways expand.", "Similarly, narrower sidewalks always force residents to buy larger vehicles."), "直前の仮定（広い道路が渋滞を緩和する）と直後の誘発需要（結局また渋滞する）を逆接 Yet でつなぐ文が最適。"),
        mc(u, 3, "次の短文読解の筆者の態度として最も適切なものはどれか。\n\"While flashy AI apps grab headlines, quiet breakthroughs in grid batteries may shape our daily lives far more deeply. Without reliable energy storage, wind and solar power cannot steadily light cities on calm nights.\"", "派手なAIアプリよりも、蓄電池技術の着実な進歩の方が生活基盤にとって極めて重要だと見ている", ("蓄電池技術は風の強い昼間しか役に立たないので不要だと見ている", "AIアプリだけが社会を変え、エネルギー貯蔵は重要でないと主張している", "太陽光や風力発電は蓄電池なしでも24時間安定して都市に電力を供給できると信じている"), "quiet breakthroughs in grid batteries may shape our daily lives far more deeply と評価している。"),
        mc(u, 3, "次の短文読解の内容と一致するものはどれか。\n\"Translating humor is notoriously difficult because jokes often hinge on double meanings or shared cultural memories. A literal word-for-word rendering may preserve vocabulary while completely erasing the punchline.\"", "冗談は二重の意味や文化的背景に依存するため、逐語訳すると面白さが失われやすい", ("ユーモアの翻訳は単語をそのまま置き換えるだけで完全に成功する", "ジョークには文化的な知識が一切関係していない", "逐語訳すれば文化背景が異なっても必ずオチが伝わる"), "hinge on double meanings or shared cultural memories ... literal rendering may erase the punchline と述べられている。"),
        mc(u, 3, "次の短文読解から推測できる正しい内容はどれか。\n\"Historians studying medieval cookbooks noticed that spices like black pepper appeared even in modest recipes, yet quantities were tiny. Expensive imports functioned less as bulk ingredients than as status symbols for hosts.\"", "中世の宴で香辛料は大量に味を調えるためというより、主人の地位を示す象徴として珍重された", ("中世では黒コショウは安価すぎて誰も使いたがらなかった", "当時のレシピでは1皿につき何キロものコショウを使うのが普通だった", "歴史家は中世に香辛料貿易が存在しなかったと結論づけた"), "functioned less as bulk ingredients than as status symbols（大量の食材というより地位の象徴として機能した）とある。"),
        mc(u, 3, "次の短文読解において、段落の統一性から外れて取り除くべき文はどれか。\n\"[1] Public libraries have evolved far beyond quiet book warehouses. [2] Many now lend musical instruments, sewing machines, and 3D printers alongside novels. [3] Meanwhile, some rare medieval manuscripts require special humidity vaults. [4] By offering shared tools, libraries reduce household waste and widen access to creative hobbies.\"", "第3文", ("第1文", "第2文", "第4文"), "段落全体の主題は「現代の公共図書館が本以外の道具を貸し出す地域の共有拠点へ進化していること」であり、第3文 [3] の希少な中世写本の保管環境の話は主題から外れる。"),
        mc(u, 3, "次の短文読解から読み取れる正しい内容はどれか。\n\"When a museum removed explanatory plaques for one special exhibition, visitors spent twice as long looking at each painting and asked docents more original questions. Free from pre-packaged summaries, viewers engaged with the art directly.\"", "解説パネルを外した展示では、来館者が作品をじっくり観察して独自の疑問を持つようになった", ("解説パネルを外したため、来館者は絵をほとんど見ずにすぐ帰ってしまった", "事前要約を読むと来館者は必ず2倍長く絵を鑑賞する", "学芸員への質問は解説パネルがあるときより減少した"), "spent twice as long looking at each painting and asked more original questions と述べている。"),
        mc(u, 3, "次の短文読解の空所に入る最も適切な文を選べ。\n\"Many consumers assume glass bottles are always greener than aluminum cans. (   ) Recycling aluminum uses 95% less energy than making new metal, whereas heavy glass requires far more fuel to transport.\"", "However, life-cycle comparisons often favor lightweight aluminum cans.", ("Therefore, glass bottles weigh almost nothing during long-distance shipping.", "In addition, recycling aluminum consumes far more energy than mining ore.", "Consequently, every beverage company is replacing aluminum cans with thick glass."), "前文の「ガラス瓶の方が常に環境に優しいという思い込み」を覆し、次のデータ（アルミのリサイクル効率・ガラスの輸送燃料）へつなぐ文が最適。"),
        mc(u, 3, "次の短文読解の筆者の主張として最も適切なものはどれか。\n\"A single striking anecdote—like a neighbor winning the lottery—often sways our judgment more than dry statistics covering ten thousand people. Learning to weigh broad data alongside vivid stories is essential for sound public decisions.\"", "鮮烈な逸話に流されず、広範な統計データとあわせて判断する力が健全な意思決定に不可欠である", ("1人の体験談だけに基づいて重要な公共政策を決めるべきだ", "統計データは常に退屈で意思決定の邪魔にしかならない", "宝くじに当たった隣人の話は1万人分の調査より常に正確である"), "weigh broad data alongside vivid stories is essential for sound public decisions が中心主張。"),
        mc(u, 3, "次の短文読解の内容と一致するものはどれか。\n\"Waiters who repeat customers' exact orders often receive larger tips than those who simply say 'Okay.' Psychologists call this the chameleon effect: subtle verbal mirroring builds subconscious rapport and trust.\"", "客の注文を復唱する店員は、心理的な親近感と信頼を生むためより多くのチップを受け取る傾向がある", ("客の言葉を復唱すると相手を怒らせてチップが減る", "カメレオン効果とは店員が客の注文をわざと間違える現象である", "心理学的には「Okay」と短く答える方が信頼を深めやすい"), "subtle verbal mirroring builds subconscious rapport and trust と説明されている。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nAs is often the (   ) with ambitious reforms, early results fell behind schedule.", "case", ("fact", "truth", "point"), "As is often the case with 〜 で「〜によくあることだが」（関係代名詞 as の慣用表現）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe arrived at the harbor, (   ) to discover that the ferry had been canceled.", "only", ("just", "merely", "even"), "only to V で「〜したが結局…した（残念な結果）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is second to (   ) in designing earthquake-resistant wooden structures.", "none", ("no", "any", "nothing"), "second to none で「誰にも劣らない・随一の」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTime (   ), we will visit the historic botanical garden before catching our flight.", "permitting", ("permitted", "permits", "to permit"), "独立分詞構文 Time permitting（時間が許せば）（= Weather permitting と同型）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe researcher's theory holds (   ) across both urban and rural populations.", "true", ("truth", "truly", "real"), "hold true で「（法則・説などが）当てはまる・真実である」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe deserves praise, not (   ) for her patience than for her technical skill.", "less", ("more", "little", "least"), "not less for A than for B / no less ... than 〜 の比較表現で「Bに劣らずAの点でも」。"),

        # --- 記述 (56問: d1=20, d2=17, d3=19) ---
        # 記述 d1 (20問)
        wr(u, 1, "「一方で・その間に」を表す m で始まる論理接続副詞1語を空所に入れよ。\nThe library expanded its digital archive; (   ), printed book loans remained steady.", "meanwhile", "meanwhile は「一方で・その間に」。"),
        wr(u, 1, "「それにもかかわらず」を表す n で始まる接続副詞1語を空所に入れよ。\nThe trail was steep and muddy; (   ), every student reached the ridge.", "nonetheless", "nonetheless は「それにもかかわらず」（= nevertheless）。", ["nevertheless"]),
        wr(u, 1, "「それゆえに・したがって」を表す h で始まる5文字の論理接続副詞1語を空所に入れよ。\nDemand surged overnight; (   ), prices climbed sharply.", "hence", "hence は「それゆえに・したがって」。", ["thus", "therefore"]),
        wr(u, 1, "「〜であるのに対して（対比）」を表す w で始まる接続詞1語を空所に入れよ。\nCoal emits heavy carbon, (   ) solar panels produce zero exhaust.", "whereas", "whereas は「〜であるのに対して（対比）」。", ["while"]),
        wr(u, 1, "「さもなければ」を表す o で始まる接続副詞1語を空所に入れよ。\nBack up your essay daily; (   ), a crash could erase your work.", "otherwise", "otherwise は「さもなければ」。"),
        wr(u, 1, "「すなわち・具体的には」を表す n で始まる副詞1語を空所に入れよ。\nTwo Nordic nations—(   ), Norway and Finland—topped the reading survey.", "namely", "namely は「すなわち・具体的には」。"),
        wr(u, 1, "「代わりに」を表す i で始まる副詞1語を空所に入れよ。\nHe skipped the crowded highway; (   ), he took the scenic coastal road.", "instead", "instead は「その代わりに」。"),
        wr(u, 1, "「〜にもかかわらず（前置詞1語）」を表す d で始まる1語を空所に入れよ。\n(   ) fierce competition, the small bakery thrived for thirty years.", "Despite", "Despite + 名詞 で「〜にもかかわらず」。文頭なので大文字 Despite。"),
        wr(u, 1, "「〜するとすぐに」を表す u で始まる4文字の前置詞1語を空所に入れよ。\n(   ) hearing the alarm, everyone walked calmly toward the exit.", "Upon", "Upon -ing（= On -ing）で「〜するとすぐに」。文頭なので大文字 Upon。"),
        wr(u, 1, "「（比較級を強めて）はるかに・ずっと」を表す f で始まる3文字の副詞を空所に入れよ。\nDigital maps are (   ) more accurate than sketches drawn by hand.", "far", "far + 比較級 で「はるかに〜」。", ["much", "even"]),
        wr(u, 1, "「〜するやいなや」を表す No sooner ... の相関語になるよう、空所に t で始まる1語を入れよ。\nNo sooner had the bell rung (   ) students hurried into the hall.", "than", "No sooner ... than 〜 で「〜するとすぐに」。"),
        wr(u, 1, "「〜するとすぐに」を表す Scarcely ... の相関語になるよう、空所に w で始まる1語を入れよ。\nScarcely had we pitched the tent (   ) dark clouds rolled in.", "when", "Scarcely ... when 〜 で「〜するとすぐに」。", ["before"]),
        wr(u, 1, "「大まかに言えば」を表す独立分詞構文になるよう、空所に b で始まる副詞1語を入れよ。\n(   ) speaking, coastal regions enjoy milder winters than inland valleys.", "Broadly", "Broadly speaking で「大まかに言えば・概して」。", ["Generally"]),
        wr(u, 1, "「〜から判断すると」を表す独立分詞構文になるよう、空所に j で始まる分詞1語を入れよ。\n(   ) from the museum's long queue, the special exhibit is very popular.", "Judging", "Judging from 〜 で「〜から判断すると」。"),
        wr(u, 1, "「〜は言うまでもない」を表す定型表現になるよう、空所に s で始まる動名詞1語を入れよ。\nIt goes without (   ) that clean air benefits every citizen.", "saying", "It goes without saying that 〜 で「〜は言うまでもない」。"),
        wr(u, 1, "「（仮定法過去・倒置）もし私が〜なら」を表す w で始まる1語を空所に入れよ。\n(   ) I in charge of the budget, I would fund more school libraries.", "Were", "Were I ... ＝ If I were ...（倒置）。文頭なので大文字 Were。"),
        wr(u, 1, "「（条件・期間）〜する限り」を表す表現になるよう、空所に l で始まる1語を入れよ。\nAs (   ) as you verify your sources, your essay will remain persuasive.", "long", "as long as 〜 で「〜する限り」。"),
        wr(u, 1, "「〜する選択肢がない（〜するほかない）」を表す表現になるよう、空所に a で始まる名詞1語を入れよ。\nThe ferry was canceled, leaving us no (   ) but to take the night bus.", "alternative", "have/leave no alternative but to V で「Vするほかない」。", ["choice", "option"]),
        wr(u, 1, "「〜と関連がある」ではなく「同様に」を表す l で始まる接続副詞1語を空所に入れよ。\nRegular sleep boosts memory; (   ), short walks refresh concentration.", "likewise", "likewise は「同様に」。", ["similarly"]),
        wr(u, 1, "「（所有格の関係代名詞）その人の・そのものの」を表す w で始まる1語を空所に入れよ。\nWe interviewed citizens (   ) homes were powered by rooftop solar panels.", "whose", "citizens の homes を受ける所有格の関係代名詞 whose。"),

        # 記述 d2 (17問)
        wr(u, 2, "「その結果として」を意味する c で始まる論理接続副詞1語を空所に入れよ。\nRoad lanes were widened for buses; (   ), commute times fell by twenty percent.", "consequently", "consequently は「その結果・したがって」。", ["therefore", "accordingly"]),
        wr(u, 2, "「それとは逆に・反対に」を意味する c で始まる論理接続副詞1語を空所に入れよ。\nSummer rainfall rose in the north; (   ), southern farms faced severe drought.", "conversely", "conversely は「それとは逆に・反対に」。"),
        wr(u, 2, "「〜であるとはいえ・〜ではあるが」を意味する a で始まる6文字の接続詞1語を空所に入れよ。\nThe smartphone's camera is impressive, (   ) slightly bulky in small pockets.", "albeit", "albeit は「〜ではあるが・〜とはいえ」。"),
        wr(u, 2, "「〜であることを考慮すると」を表す分詞由来の表現になるよう、空所に g で始まる1語を入れよ。\n(   ) that battery prices have plunged, electric scooters are booming.", "Given", "Given that 〜 で「〜を考慮すると・〜だとすると」。文頭なので大文字 Given。"),
        wr(u, 2, "「確かに〜だとしても（譲歩）」を表す分詞由来の表現になるよう、空所に g で始まる1語を入れよ。\n(   ) that AI drafts fast summaries, human editors must still check accuracy.", "Granted", "Granted (that) 〜 で「確かに〜だとしても」。文頭なので大文字 Granted。"),
        wr(u, 2, "「（仮定法過去完了の倒置）もし〜がなかったら」を表す h で始まる1語を空所に入れよ。\n(   ) it not been for the storm shelter, hikers would have frozen.", "Had", "Had it not been for 〜 ＝ If it had not been for 〜。文頭なので大文字 Had。"),
        wr(u, 2, "「（仮定法未来の倒置）万一〜すれば」を表す s で始まる1語を空所に入れよ。\n(   ) the power grid fail, backup generators start within three seconds.", "Should", "Should S + 原形 ＝ If S should + 原形。文頭なので大文字 Should。"),
        wr(u, 2, "「めったに〜ない（文頭否定語の倒置）」を表す s で始まる副詞1語を空所に入れよ。\n(   ) have meteorologists recorded such warm ocean currents in January.", "Seldom", "Seldom が文頭に出て倒置（Seldom have meteorologists recorded ...）。", ["Rarely"]),
        wr(u, 2, "「（倒置）彼は少しも〜しなかった（まったく予期しなかった）」を表す l で始まる副詞1語を空所に入れよ。\n(   ) did she realize that her small blog would inspire thousands of teachers.", "Little", "Little did S + 原形 で「Sはほとんど・まったく〜しなかった」。"),
        wr(u, 2, "「〜は言うまでもなく」を表す3語の表現になるよう、空所に s で始まる副詞1語を入れよ。\nHe cannot afford a used bicycle, (   ) less a new electric car.", "still", "still less 〜（＝ much less 〜）で「まして〜などなおさら…ない」。", ["much"]),
        wr(u, 2, "「それどころかまったく違う」を表す3語の表現になるよう、空所に f で始まる1語を入れよ。\nThe exam was not easy—(   ) from it; half the class struggled.", "far", "far from it で「それどころかまったく違う」。"),
        wr(u, 2, "「〜であるのは当然だ／〜なのは不思議だ」の文脈ではなく「何が起こっても」を表す慣用句になるよう、空所に c で始まる動詞1語を入れよ。\n(   ) what may, our research team will publish the full dataset openly.", "Come", "Come what may で「何があろうとも」。文頭なので大文字 Come。"),
        wr(u, 2, "「〜と関係がある・関係がない」を表す表現になるよう、空所に d で始まる動詞1語を入れよ。\nSuccess has more to (   ) with steady habits than sudden luck.", "do", "have ... to do with 〜 で「〜と関係がある」。"),
        wr(u, 2, "「まさに〜しようとしている（寸前）」を表す表現になるよう、空所に v で始まる名詞1語を入れよ。\nThe rare bird species was on the (   ) of extinction twenty years ago.", "verge", "on the verge of 〜 で「まさに〜する寸前で」。", ["brink", "edge"]),
        wr(u, 2, "「概して・全体として」を表す3語の表現になるよう、空所に l で始まる語を入れよ。\nBy and (   ), students welcomed the extended library hours.", "large", "by and large で「概して・全体として」。"),
        wr(u, 2, "「〜するのを恐れて」を表す3語の表現になるよう、空所に f で始まる前置詞1語を入れよ。\nShe spoke quietly (   ) fear of disturbing people in the reading room.", "for", "for fear of -ing で「〜することを恐れて」。"),
        wr(u, 2, "「〜を固く確信している」を表すコロケーションになるよう、空所に f で始まる副詞1語を入れよ。\nThe researchers are (   ) convinced that early reading boosts empathy.", "firmly", "be firmly convinced that 〜 で「〜を固く確信している」。", ["strongly"]),

        # 記述 d3 (19問)
        wr(u, 3, "「同じ理由で・同様に」を表す3語の論理表現になるよう、空所に t で始まる名詞1語を入れよ。\nStrict labeling builds trust in food; by the same (   ), clear privacy notices help apps.", "token", "by the same token で「同じ理由で・同様に」。"),
        wr(u, 3, "「それどころか・反対に」を表す3語の論理接続句になるよう、空所に c で始まる名詞1語を入れよ。\nCritics thought the park would stay empty; on the (   ), families packed it daily.", "contrary", "on the contrary で「それどころか・反対に」。"),
        wr(u, 3, "「いかなる状況でも決して〜ない」を表す文頭倒置句になるよう、空所に c で始まる複数名詞1語を入れよ。\nUnder no (   ) should password lists be stored in plain text.", "circumstances", "Under no circumstances + 助動詞 + S + V で「いかなる場合も〜ない」。"),
        wr(u, 3, "「一度も〜ない」を表す文頭倒置句になるよう、空所に t で始まる名詞1語を入れよ。\nAt no (   ) did the committee ignore the safety warning from engineers.", "time", "At no time + 助動詞 + S + V で「いかなるときも〜なかった」。"),
        wr(u, 3, "「どの場所にも〜ない（どこにも〜ない）」を表す文頭倒置の副詞になるよう、空所に n で始まる1語を入れよ。\n(   ) else can you see such clear night skies as in this highland observatory.", "Nowhere", "Nowhere else + 助動詞 + S + V で「他ではどこにも〜ない」。文頭なので大文字 Nowhere。"),
        wr(u, 3, "「（倒置）万一〜するならば」を表す仮定法未来になるよう、空所に w で始まるbe動詞1語を入れよ。\n(   ) the city to install solar roofs on all schools, power bills would plunge.", "Were", "Were S to V ...（もし仮にSがVするならば）。文頭なので大文字 Were。"),
        wr(u, 3, "「〜に劣らず…だ（AはBと同じくらい…だ）」を表す表現になるよう、空所に l で始まる4文字の副詞を入れよ。\nThis compact guide is no (   ) informative than the thicker reference volume.", "less", "no less + 形容詞 + than 〜 で「〜に劣らず…だ」。"),
        wr(u, 3, "「〜は言うまでもなく」を表す4語の不定詞句になるよう、空所に n で始まる代名詞1語を入れよ。\nThe storm damaged power lines, to say (   ) of coastal roads.", "nothing", "to say nothing of 〜 で「〜は言うまでもなく」。"),
        wr(u, 3, "「〜するのは驚くべきこと・不思議だ」を表す構文になるよう、空所に w で始まる名詞1語を入れよ。\nWith traffic moving smoothly today, it is a (   ) we arrived ten minutes early.", "wonder", "it is a wonder (that) 〜 で「〜なのは驚きだ・奇跡的だ」。"),
        wr(u, 3, "「〜する程度」を表す関係詞表現になるよう、空所に e で始まる名詞1語を入れよ。\nThe (   ) to which sleep shapes memory continues to surprise neuroscientists.", "extent", "the extent to which 〜 で「〜する程度」。", ["degree"]),
        wr(u, 3, "「〜によくあることだが」を表す関係代名詞 as の慣用表現になるよう、空所に c で始まる名詞1語を入れよ。\nAs is often the (   ) with new inventions, early prototypes looked clumsy.", "case", "As is often the case with 〜 で「〜によくあることだが」。"),
        wr(u, 3, "「誰にも劣らない（随一の）」を表す表現になるよう、空所に s で始まる語を入れよ。\nHer clarity as a science communicator is (   ) to none.", "second", "second to none で「誰にも劣らない・最高の」。"),
        wr(u, 3, "「時間が許せば」を表す独立分詞構文になるよう、空所に p で始まる現在分詞1語を入れよ。\nTime (   ), we will also tour the observatory's historic telescope dome.", "permitting", "Time permitting で「時間が許せば」。"),
        wr(u, 3, "「（法則や主張などが）当てはまる・真実である」を表す表現になるよう、空所に h で始まる動詞1語を入れよ。\nThis principle continues to (   ) true across diverse cultural contexts.", "hold", "hold true で「当てはまる・成り立つ」。"),
        wr(u, 3, "「〜と仮定すると・〜だとすると（仮定法の命令形風接続詞）」を表す s で始まる7文字の動詞（原形）を答えよ。", "Suppose", "Suppose (that) 〜 で「もし〜と仮定したら」。文頭では Suppose が多い。", ["suppose"]),
        wr(u, 3, "「〜にもかかわらず（前置詞・1語）」を意味する n で始まる15文字のフォーマルな前置詞を答えよ。", "notwithstanding", "notwithstanding は「〜にもかかわらず」（= despite / in spite of）。"),
        wr(u, 3, "「（主張・提案）を前提として認めるとしても」の文脈で「それはそうとしても」を表す Be that as it (   ). を完成させる m で始まる助動詞1語を答えよ。", "may", "Be that as it may で「それはそうとしても・たとえそうでも」。"),
        wr(u, 3, "「とりわけ〜という理由で」を表す表現になるよう、空所に l で始まる語を入れよ。\nThe film won praise, not (   ) because its dialogue felt genuinely natural.", "least", "not least because 〜 で「とりわけ〜という理由で」。"),
        wr(u, 3, "「〜にもかかわらず（3語・前置詞句）」を表す表現になるよう、空所に s で始まる名詞1語を入れよ。\nIn (   ) of heavy fog, every ferry crossed the bay safely.", "spite", "in spite of 〜 で「〜にもかかわらず」。"),

        # --- ○× (53問: d1=20, d2=15, d3=18 / ○=25, ×=28) ---
        # ○× d1 (20問: ○=9, ×=11)
        tf(u, 1, "「whereas」は二つの事柄を対比させて「〜であるのに対して・一方で」を表す接続詞である。", True, "その通り。Wheat grows in dry soil, whereas rice needs flooded fields. のように使う。"),
        tf(u, 1, "「otherwise」は「同じ理由で・同様に」という意味を表す接続副詞である。", False, "誤り。otherwise は「さもなければ・もしそうでなければ」「別の点では」という意味である。"),
        tf(u, 1, "「nonetheless」は「それにもかかわらず」という意味で、nevertheless とほぼ同義である。", True, "その通り。逆接・譲歩の接続副詞として文頭やセミコロンの後ろでよく使う。"),
        tf(u, 1, "「Despite it rained heavily, we went hiking.」は文法的に正しい英文である。", False, "誤り。despite は前置詞なので後ろに節（S+V）を直接置けず、Despite the heavy rain または Although it rained heavily とする。"),
        tf(u, 1, "「Upon arriving at the station」は「駅に到着するとすぐに」という意味になる。", True, "その通り。Upon / On + -ing で「〜するとすぐに」を表す。"),
        tf(u, 1, "「Broadly speaking」は「一言も残さず極めて厳密に言うと」という意味である。", False, "誤り。broadly speaking は「大まかに言って・概して」。「厳密に言うと」は strictly speaking。"),
        tf(u, 1, "「No sooner had I arrived when it started to snow.」は正しい相関接続詞のペアである。", False, "誤り。No sooner ... の相棒は than（No sooner ... than 〜）。when を伴うのは Hardly / Scarcely。"),
        tf(u, 1, "「prefer A to B」は「BよりもAを好む」という意味で、比較対象の間に than ではなく to を置く。", True, "その通り。I prefer tea to coffee. のように前置詞 to を用いる。"),
        tf(u, 1, "「It goes without saying that 〜」は「〜は言葉ではとても言い表せない」という意味である。", False, "誤り。It goes without saying that 〜 は「〜は言うまでもない（当然だ）」という意味である。"),
        tf(u, 1, "「With his arms folded」は「腕を組んだ状態で」を表す正しい英語表現である。", True, "その通り。腕は「組まれる」受動関係なので過去分詞 folded を使う。"),
        tf(u, 1, "「have no alternative but to V」は「Vする以外の素晴らしい方法がいくつもある」という意味である。", False, "誤り。have no alternative but to V は「Vするしか選択肢がない（Vせざるを得ない）」という意味。"),
        tf(u, 1, "「accordingly」は前の文を受けて「それに応じて・したがって」という意味を表す。", True, "その通り。The rules changed; accordingly, we updated our plan. のように使う。"),
        tf(u, 1, "「namely」は「反対の立場から反論すると」という意味の副詞である。", False, "誤り。namely は「すなわち・言い換えると・具体的には」という意味である。"),
        tf(u, 1, "「I wish I had studied harder yesterday.」は過去の事実に反する後悔・願望を表している。", True, "その通り。I wish S + had + 過去分詞 で過去に対する「〜だったらなあ」を表す。"),
        tf(u, 1, "「Not only he plays tennis, but he also swims.」は正しい倒置語順である。", False, "誤り。Not only が文頭に出たら Not only does he play tennis, ... のように疑問文語順の倒置になる。"),
        tf(u, 1, "「It is important that everyone attends the safety briefing.」と仮定法現在では常に -s をつけるのが唯一の規則である。", False, "誤り。important, essential, suggest などの that 節内では (should) + 動詞の原形（attend）を用いるのがフォーマルな標準（仮定法現在）である。"),
        tf(u, 1, "「likewise」は「同様に・同じように」という意味の接続副詞である。", True, "その通り。similarly と近い働きをする。"),
        tf(u, 1, "「due to」は接続詞なので、後ろには常に「主語＋動詞」の完全な節を置く。", False, "誤り。due to は前置詞句なので後ろには名詞（句）を置く。"),
        tf(u, 1, "「Were I in your shoes」は「If I were in your shoes」の仮定法倒置表現である。", True, "その通り。if を省略し were を主語の前に出して仮定を表す。"),
        tf(u, 1, "「That is the town whose I was born.」は場所の関係詞の使い方として正しい。", False, "誤り。whose は所有格（「〜の＋名詞」）であり、場所「〜で生まれた」には関係副詞 where（または in which）を使う。"),

        # ○× d2 (15問: ○=7, ×=8)
        tf(u, 2, "「albeit」は「〜であるとはいえ」という譲歩を表す接続詞で、後ろに形容詞や副詞句などを続けられる。", True, "その通り。a useful, albeit costly, method のように挿入的にも使う。"),
        tf(u, 2, "「conversely」は前の文と「同じ方向の結論」を追加するときに使う語である。", False, "誤り。conversely は「それとは逆に・反対に」という対比を示す副詞である。"),
        tf(u, 2, "「Had it not been for your advice」は「もしあなたの助言がなかったら」という仮定法過去完了の倒置である。", True, "その通り。If it had not been for 〜 と同じ意味になる。"),
        tf(u, 2, "「Seldom I have seen such a clear diagram.」は否定語文頭倒置として正しい語順である。", False, "誤り。Seldom が文頭にあるので倒置が起き、Seldom have I seen ... とするのが正しい。"),
        tf(u, 2, "「A is no more B than C is D」は「CがDでないのと同様にAもBではない」という両者否定の構文である。", True, "その通り。いわゆるクジラ構文（no more ... than 〜）である。"),
        tf(u, 2, "「He is no less intelligent than his sister.」は「彼は姉より頭が悪い」という意味である。", False, "誤り。no less + 形容詞 + than 〜 は「〜に劣らず…である（同等）」という意味である。"),
        tf(u, 2, "「Two books were on the desk, neither of them was mine.」のように、接続詞なしで代名詞 them を使って2文をカンマでつなぐのが標準である。", False, "誤り。接続詞がないため関係代名詞を使い、neither of which was mine とする（them を使う場合はセミコロンや and neither of them とする）。"),
        tf(u, 2, "「By and large」は「概して・全体として」という意味の慣用表現である。", True, "その通り。on the whole や generally speaking と類義である。"),
        tf(u, 2, "「on the verge of -ing」は「〜することから完全に遠ざかっている」という意味である。", False, "誤り。on the verge of -ing は「まさに〜する寸前・瀬戸際である」という意味である。"),
        tf(u, 2, "「Art is to culture what roots are to a tree.」は、関係代名詞 what を用いてAとB・CとDの比喩的な対応関係を表している。", True, "その通り。A is to B what C is to D の典型例である。"),
        tf(u, 2, "「far from it」は「それとまったく同じだ」という強い賛成を表す。", False, "誤り。far from it は「それどころか・まったくそうではない」という強い否定を表す。"),
        tf(u, 2, "「insofar as 〜」は「〜である限りにおいて・〜の程度まで」という意味を表す。", True, "その通り。範囲や条件を限定する論説文でよく使われる。"),
        tf(u, 2, "「Not until I met her I understood the problem.」は正しい語順である。", False, "誤り。Not until ... が文頭に出たら主節で倒置が起き、Not until I met her did I understand ... とする。"),
        tf(u, 2, "「Come what may」は「何が起こっても」という意味の慣用的な仮定法現在表現である。", True, "その通り。No matter what happens と同義である。"),
        tf(u, 2, "「Be that as it may」は「前の主張を完全に否定するので議論を終わらせる」という意味である。", False, "誤り。Be that as it may は「それはそうとしても（一応認めた上で）」と話題や議論を次へ進める譲歩表現。"),

        # ○× d3 (18問: ○=9, ×=9)
        tf(u, 3, "「by the same token」は「同じ理由で・同様に」という意味の論理表現である。", True, "その通り。前の論理と同じ理屈が次の事柄にも当てはまることを示す。"),
        tf(u, 3, "「not least because 〜」は「〜という理由ではまったくなく」という意味である。", False, "誤り。not least because 〜 は「とりわけ〜という理由で（特に〜なので）」という意味である。"),
        tf(u, 3, "「Under no circumstances should this door be locked.」のように、否定副詞句が文頭に出ると助動詞が主語の前に出る。", True, "その通り。Under no circumstances や At no time などの文頭否定句は倒置を引き起こす。"),
        tf(u, 3, "「no less important than A」は「Aよりもはるかに重要性が低い」という意味である。", False, "誤り。no less + 形容詞 + than A は「Aに劣らず〜（Aと同じくらい重要）」という意味である。"),
        tf(u, 3, "「As is often the case with 〜」は「〜によくあることだが」という意味である。", True, "その通り。先行する内容全体または後続の節を受ける関係代名詞 as の慣用句。"),
        tf(u, 3, "「second to none」は「2番目に劣っている（最高ではない）」という意味である。", False, "誤り。second to none は「誰に対しても2番目ではない＝誰にも劣らない・随一の」という意味である。"),
        tf(u, 3, "「Time permitting」は「もし時間が許せば」という意味の独立分詞構文である。", True, "その通り。Weather permitting（天気が良ければ）と同じ構文である。"),
        tf(u, 3, "「to say nothing of 〜」は「〜については何も秘密を明かさずに隠して」という意味である。", False, "誤り。to say nothing of 〜 は「〜は言うまでもなく」（= not to mention 〜）という意味である。"),
        tf(u, 3, "「notwithstanding」は「〜にもかかわらず」という意味の前置詞として使える。", True, "その通り。Notwithstanding the delay, the event succeeded. のように使う。"),
        tf(u, 3, "「The extent which AI affects jobs」のように、extent の後ろには前置詞 to を入れずに which だけ置くのが正しい。", False, "誤り。to an extent と呼応するため the extent to which 〜 と前置詞 to が必要である。"),
        tf(u, 3, "「For all his wealth, he lived simply.」の For all は「〜にもかかわらず」という意味である。", True, "その通り。In spite of all his wealth と同義である。"),
        tf(u, 3, "「A is one thing, and B is another.」は「AとBは本質的にまったく同じものだ」という意味である。", False, "誤り。A is one thing, and B is another. は「AとBはまったく別物だ」という意味である。"),
        tf(u, 3, "「So compelling was her argument that everyone agreed.」では、So + 形容詞が文頭に出て倒置が起きている。", True, "その通り。So + 形容詞/副詞が文頭に出ると V + S の倒置語順になる。"),
        tf(u, 3, "「only to find the shop closed」は「店が閉まっているのを確認するためだけに（喜んで行った）」という意味である。", False, "誤り。only to V は「〜したが（期待に反して）結局…という結果になった」という残念・意外な結果を表す。"),
        tf(u, 3, "「hold true」は「（法則・説・主張などが）当てはまる・成り立つ」という意味である。", True, "その通り。The same rule holds true for both groups. のように使う。"),
        tf(u, 3, "「Were the train to be delayed, we would miss the flight.」は「すでに電車が遅れてしまった」という過去の事実を述べている。", False, "誤り。Were S to V は仮定法未来の倒置であり、「万一今後遅れるようなことがあれば」という仮定を表す。"),
        tf(u, 3, "「it is a wonder that 〜」は「〜なのは驚くべきことだ（奇跡のようだ）」という意味を表す。", True, "その通り。no wonder that 〜（〜なのも当然だ）と対比して覚えるとよい。"),
        tf(u, 3, "「Try as he might」は「彼がどれほど力強く成功しても」という結果だけを表す。", False, "誤り。動詞の原形 + as + S + may/might は「どれほど〜しようとも」という譲歩を表す倒置構文。"),
    ]
    return items


def build_all_questions() -> list[dict]:
    """全797問を構築し、連番ID `bk-eigo_c2-0001`〜`bk-eigo_c2-0797` を付与する。"""
    raw_items = _build_u1() + _build_u2() + _build_u3()
    if len(raw_items) != TARGET_ADD_COUNT:
        raise ValueError(f"問題数不一致: expected {TARGET_ADD_COUNT}, got {len(raw_items)}")

    result: list[dict] = []
    for idx, item in enumerate(raw_items, 1):
        ordered = {
            "id": f"{ID_PREFIX}{idx:04d}",
            "subjectId": item["subjectId"],
            "unitId": item["unitId"],
            "type": item["type"],
            "difficulty": item["difficulty"],
            "question": item["question"],
            "answer": item["answer"],
            "explanation": item["explanation"],
        }
        if "choices" in item:
            ordered["choices"] = item["choices"]
        if "alternativeAnswers" in item:
            ordered["alternativeAnswers"] = item["alternativeAnswers"]
        result.append(ordered)
    return result


def _norm_text(s: str) -> str:
    """空白除去・小文字化による正規化。"""
    return re.sub(r"\s+", "", s).lower()


def _extract_en_body(qtext: str) -> str:
    """設問文から英語本文（2行目以降または引用部分）を抽出して正規化する。"""
    lines = [ln.strip() for ln in qtext.splitlines() if ln.strip()]
    if len(lines) >= 2:
        body = " ".join(lines[1:])
    else:
        m = re.findall(r'"([^"]{15,})"', qtext)
        body = " ".join(m) if m else qtext
    return re.sub(r"[^a-z0-9]+", " ", body.lower()).strip()


def validate_and_write() -> None:
    """厳格なスキーマ・重複・解答リーク・合算難易度監査を行い、JSONを出力する。"""
    subjects_payload = json.loads(SUBJECTS_PATH.read_text(encoding="utf-8"))
    valid_units = {
        u["id"]
        for s in subjects_payload["subjects"]
        if s["id"] == SUBJECT_ID
        for u in s["units"]
    }

    existing_ids: set[str] = set()
    existing_q_norm: dict[str, str] = {}
    existing_en_bodies: dict[str, str] = {}
    existing_subject_items: list[dict] = []

    check_files = list(EXISTING_FILES)
    if SIBLING_BANK_C1.exists():
        check_files.append(SIBLING_BANK_C1)

    for path in check_files:
        qs = json.loads(path.read_text(encoding="utf-8"))["questions"]
        for q in qs:
            existing_ids.add(q["id"])
            existing_q_norm[_norm_text(q["question"])] = q["id"]
            if q.get("subjectId") in ("eigo_c1", "eigo_c2"):
                eb = _extract_en_body(q["question"])
                if len(eb) >= 20:
                    existing_en_bodies[eb] = q["id"]
            if path in EXISTING_FILES and q.get("subjectId") == SUBJECT_ID:
                existing_subject_items.append(q)

    questions = build_all_questions()

    seen_ids: set[str] = set()
    seen_q_norm: dict[str, str] = {}
    seen_en_bodies: dict[str, str] = {}
    id_re = re.compile(r"^bk-eigo_c2-\d{4}$")

    for q in questions:
        qid = q["id"]
        if not id_re.match(qid):
            raise ValueError(f"ID形式不正: {qid}")
        if qid in seen_ids or qid in existing_ids:
            raise ValueError(f"ID重複: {qid}")
        seen_ids.add(qid)

        if q["subjectId"] != SUBJECT_ID:
            raise ValueError(f"subjectId不正 ({qid}): {q['subjectId']}")
        if q["unitId"] not in valid_units:
            raise ValueError(f"unitId不正 ({qid}): {q['unitId']}")
        if q["type"] not in ("選択", "記述", "○×"):
            raise ValueError(f"type不正 ({qid}): {q['type']}")
        if q["difficulty"] not in (1, 2, 3):
            raise ValueError(f"difficulty不正 ({qid}): {q['difficulty']}")

        qtext = q["question"]
        ans = q["answer"]
        exp = q["explanation"]
        if not qtext.strip() or not ans.strip() or not exp.strip():
            raise ValueError(f"空フィールド検出 ({qid})")

        for phrase in FORBIDDEN_CONTEXT_REFS:
            if phrase in qtext:
                raise ValueError(f"自己完結違反 ({qid}): '{phrase}' in {qtext[:80]}")

        qn = _norm_text(qtext)
        if qn in seen_q_norm:
            raise ValueError(f"内部重複 ({qid} vs {seen_q_norm[qn]}): {qtext[:60]}")
        if qn in existing_q_norm:
            raise ValueError(f"既存重複 ({qid} vs {existing_q_norm[qn]}): {qtext[:60]}")
        seen_q_norm[qn] = qid

        eb = _extract_en_body(qtext)
        if len(eb) >= 20:
            if eb in seen_en_bodies:
                raise ValueError(f"英文本文の重複 ({qid} vs {seen_en_bodies[eb]}): {eb}")
            if eb in existing_en_bodies:
                raise ValueError(f"既存英文との重複 ({qid} vs {existing_en_bodies[eb]}): {eb}")
            seen_en_bodies[eb] = qid

        if q["type"] == "選択":
            choices = q.get("choices")
            if not isinstance(choices, list) or len(choices) != 4 or len(set(choices)) != 4:
                raise ValueError(f"choices不正 ({qid}): {choices}")
            if ans not in choices:
                raise ValueError(f"answerがchoicesに含まれない ({qid}): {ans}")
            if "alternativeAnswers" in q:
                raise ValueError(f"選択問題にalternativeAnswersは不要 ({qid})")
            if len(ans) >= 2 and ans.lower() in qtext.lower():
                raise ValueError(f"選択問題の解答リーク ({qid}): '{ans}' in {qtext}")
        else:
            if "choices" in q:
                raise ValueError(f"選択以外にchoicesあり ({qid})")
            if q["type"] == "○×":
                if ans not in ("○", "×"):
                    raise ValueError(f"○×のanswer不正 ({qid}): {ans}")
                if "alternativeAnswers" in q:
                    raise ValueError(f"○×にalternativeAnswersは不要 ({qid})")
            elif q["type"] == "記述":
                targets = [ans] + list(q.get("alternativeAnswers") or [])
                for t in targets:
                    if len(t) >= 2 and t.lower() in qtext.lower():
                        raise ValueError(f"記述解答リーク ({qid}): '{t}' in {qtext}")

    node_script = r"""
const fs = require('fs');
const hw = require('./modules/handwriting.js');
const qs = JSON.parse(fs.readFileSync(0, 'utf8'));
for (const q of qs) {
  if (q.type !== '記述') continue;
  const na = hw.normalizeAnswer(q.answer);
  if (!na) throw new Error('Empty normalized answer: ' + q.id);
  const nq = hw.normalizeAnswer(q.question);
  if (na.length >= 2 && nq.includes(na)) {
    throw new Error('Normalized answer leak in ' + q.id + ': ' + q.answer);
  }
  for (const alt of (q.alternativeAnswers || [])) {
    const nalt = hw.normalizeAnswer(alt);
    if (!nalt) throw new Error('Empty normalized alt: ' + q.id);
    if (nalt.length >= 2 && nq.includes(nalt)) {
      throw new Error('Normalized alt leak in ' + q.id + ': ' + alt);
    }
  }
}
console.log('NODE_AUDIT_OK:' + qs.filter(q => q.type === '記述').length);
"""
    proc = subprocess.run(
        ["node", "-e", node_script],
        input=json.dumps(questions, ensure_ascii=False),
        text=True,
        encoding="utf-8",
        cwd=str(ROOT_DIR),
        capture_output=True,
        check=True,
    )

    added_diffs = Counter(q["difficulty"] for q in questions)
    added_units = Counter(q["unitId"] for q in questions)
    added_types = Counter(q["type"] for q in questions)
    added_tf = Counter(q["answer"] for q in questions if q["type"] == "○×")

    combined = existing_subject_items + questions
    comb_diffs = Counter(q["difficulty"] for q in combined)
    comb_units = Counter(q["unitId"] for q in combined)
    comb_tf = Counter(q["answer"] for q in combined if q["type"] == "○×")

    if len(combined) != TARGET_COMBINED_TOTAL:
        raise ValueError(f"合算問題数不一致: {len(combined)} != {TARGET_COMBINED_TOTAL}")
    if dict(comb_diffs) != TARGET_COMBINED_DIFFS:
        raise ValueError(f"合算難易度不一致: {dict(comb_diffs)} != {TARGET_COMBINED_DIFFS}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps({"questions": questions}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {OUTPUT_PATH} ({len(questions)} questions)")
    print(f"  {proc.stdout.strip()}")
    print(f"  Added diffs   : {dict(sorted(added_diffs.items()))}")
    print(f"  Added units   : {dict(sorted(added_units.items()))}")
    print(f"  Added types   : {dict(added_types)} | tf={dict(added_tf)}")
    print(f"  Combined total: {len(combined)} | diffs={dict(sorted(comb_diffs.items()))} | units={dict(sorted(comb_units.items()))} | tf={dict(comb_tf)}")


if __name__ == "__main__":
    validate_and_write()

