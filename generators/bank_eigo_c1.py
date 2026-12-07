"""英語コミュニケーションⅠ (eigo_c1) 拡張問題バンク生成・監査スクリプト。

`data/questions_bank_eigo_c1.json`（797問、ID: `bk-eigo_c1-0001`〜`bk-eigo_c1-0797`）を生成し、
既存4ファイル（`questions.json`, `questions_common_test.json`, `questions_highschool.json`,
`questions_science_past.json`）との合算で `eigo_c1` がちょうど 1,000 問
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
OUTPUT_PATH = ROOT_DIR / "data" / "questions_bank_eigo_c1.json"

SUBJECT_ID = "eigo_c1"
ID_PREFIX = "bk-eigo_c1-"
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
    # Fisher-Yates with deterministic hash bytes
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
    """eigo_c1-u1（Lesson 1-3: 日常・学校・基本語彙・句動詞・会話・実用案内）265問。
    目標内訳: d1=92, d2=83, d3=90 / 選択=155, 記述=55, ○×=55 (○=27, ×=28)
    """
    u = "eigo_c1-u1"
    items: list[dict] = [
        # --- 選択 d1 (52問) ---
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your seat belt before the airplane takes off.", "fasten", ("loose", "ignore", "cancel"), "fasten one's seat belt で「シートベルトを締める」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCould you (   ) me the salt on the table?", "pass", ("borrow", "steal", "drop"), "pass A B で「AにBを手渡す」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy alarm clock didn't (   ) off this morning, so I overslept.", "go", ("come", "put", "take"), "go off は目覚まし時計などが「鳴り響く」という意味の重要句動詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) an old classmate at the train station yesterday.", "ran into", ("looked up", "put out", "took over"), "run into 〜 で「〜に偶然出会う」（come across とも類義）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) this form with your name and address.", "fill out", ("turn off", "put away", "throw out"), "fill out 〜 で「（申込書など）に必要事項を記入する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt is (   ) to bring an umbrella because dark clouds are gathering.", "wise", ("lazy", "empty", "noisy"), "wise は「賢明な・思慮深い」。It is wise to V で「Vするのは賢明だ」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nOur school library is (   ) from 8:30 a.m. to 5:00 p.m. on weekdays.", "open", ("broken", "absent", "silent"), "be open from A to B で「AからBまで開館している」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nDon't (   ) to lock the front door when you leave home.", "forget", ("remember", "decide", "enjoy"), "forget to V で「Vし忘れる」。forget -ing は「Vしたことを忘れる」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her younger sister while their parents were out.", "looked after", ("gave up", "turned down", "took off"), "look after 〜 で「〜の世話をする」（take care of 〜 と同義）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe train will (   ) at Kyoto Station in ten minutes.", "arrive", ("reach", "enter", "leave"), "arrive at 〜 で「〜に到着する」。reach は他動詞で前置詞 at が不要。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThank you for (   ) me to your birthday party.", "inviting", ("refusing", "forgetting", "complaining"), "thank A for -ing で「Aが〜してくれたことに感謝する」。invite O to 〜 で「Oを〜に招待する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou should (   ) regular exercise to stay healthy.", "take", ("make", "speak", "watch"), "take regular exercise（または do exercise）で「定期的に運動する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe teacher asked the students to (   ) quiet during the test.", "keep", ("grow", "bring", "hold"), "keep quiet で「静かにしている」。stay quiet も同様。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nLet's (   ) a break after finishing this chapter.", "take", ("do", "give", "send"), "take a break で「休憩をとる」という定番コロケーション。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy grandfather has a (   ) of walking every morning.", "habit", ("mistake", "reason", "prize"), "have a habit of -ing で「〜する習慣がある」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI want to (   ) my English speaking skills before the trip.", "practice", ("avoid", "cancel", "borrow"), "practice は「〜を練習する」。目的語には名詞や動名詞をとる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) down the music; I am trying to study.", "turn", ("look", "grow", "stand"), "turn down 〜 で「（音量など）を下げる」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe had to (   ) the picnic because of the sudden storm.", "call off", ("put on", "take in", "carry on"), "call off 〜 で「（予定・試合など）を中止する」（= cancel）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe store gives a 20 percent (   ) to students with an ID card.", "discount", ("schedule", "traffic", "weather"), "discount は「割引」。give a discount で「割引をする」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCould you (   ) a message for Mr. Sato? He is not at his desk.", "take", ("build", "win", "break"), "take a message for 〜 で「〜への伝言を預かる」。leave a message は「伝言を残す」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe was very (   ) when she heard the good news.", "pleased", ("angry", "bored", "jealous"), "pleased は「喜んで・満足して」。be pleased to V / with 〜 で使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt took me two hours to (   ) the puzzle.", "solve", ("lose", "fail", "miss"), "solve a puzzle / problem で「パズル・問題を解く」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your coat; it is quite warm inside this room.", "take off", ("put up", "turn on", "give in"), "take off 〜 で「（服・靴など）を脱ぐ」。反対は put on。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nDo you know when the next bus will (   ) up?", "show", ("make", "keep", "give"), "show up で「現れる・姿を現す」（= appear）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe always (   ) his promises, so his friends trust him.", "keeps", ("breaks", "drops", "throws"), "keep one's promise で「約束を守る」。break one's promise は「約束を破る」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe need to (   ) up early tomorrow to catch the first train.", "wake", ("stay", "clean", "turn"), "wake up で「目を覚ます」。catch the first train は「始発列車に乗る」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCan I (   ) on these shoes to see if they fit?", "try", ("depend", "rely", "count"), "try on 〜 で「（服や靴など）を試着する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe works as a (   ) at a local animal shelter on weekends.", "volunteer", ("passenger", "customer", "stranger"), "volunteer は「ボランティア（奉仕活動員）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) for being late to the club meeting.", "apologized", ("promised", "believed", "wondered"), "apologize (to 人) for 〜 で「〜のことで（人に）謝罪する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe sign says you must not (   ) photos inside the museum.", "take", ("draw", "write", "speak"), "take photos / pictures で「写真を撮る」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWould you like to (   ) our basketball club this spring?", "join", ("attend", "participate", "belong"), "join は他動詞で「（クラブ・団体）に入る・参加する」。participate in / belong to との語法差に注意。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe (   ) a lot of time reading novels in the library.", "spends", ("takes", "costs", "pays"), "spend 時間 -ing で「〜して時間を過ごす」。主語が人の場合は spend。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI cannot (   ) my keys anywhere. Have you seen them?", "find", ("look", "watch", "listen"), "find は「見つける」。look は自動詞なので look for 〜（〜を探す）の形をとる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe is very (   ) at playing the violin and won first prize.", "good", ("poor", "afraid", "famous"), "be good at -ing で「〜が得意である」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) away your textbooks before the exam starts.", "put", ("give", "take", "bring"), "put away 〜 で「〜を片付ける・しまう」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe weather report says it will be (   ) and windy tomorrow.", "cloudy", ("heavy", "noisy", "busy"), "cloudy「曇りの」は天気を表す形容詞で windy と並列できる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy sister is looking for a part-time (   ) at a bakery.", "job", ("work", "homework", "advice"), "job は可算名詞で「仕事・職業」。a part-time job で「アルバイト」。work は不可算名詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nLet's (   ) out the garbage before the truck arrives.", "take", ("make", "do", "give"), "take out the garbage / trash で「ゴミを出す」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe movie was so (   ) that everyone in the theater laughed.", "funny", ("sad", "strict", "serious"), "funny は「おかしい・笑わせる」。文脈の laughed（笑った）と一致する。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCould you (   ) me how to get to the nearest post office?", "tell", ("say", "speak", "talk"), "tell + 人 + how to V で「人に〜のしかたを教える」。say や speak は「人 + 疑問詞節」を直接続けない。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe should (   ) the lights when nobody is in the classroom.", "turn off", ("turn on", "put on", "look for"), "turn off 〜 で「（電気・機器）を消す」。省エネの文脈。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) up a few Spanish words while traveling in Madrid.", "picked", ("caught", "held", "kept"), "pick up 〜 で「（言語・習慣など）を自然と身につける／（人・物）を拾う・迎えに行く」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe box was too heavy, so I asked my brother to (   ) me a hand.", "give", ("make", "take", "keep"), "give 人 a hand で「人に手を貸す・手伝う」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her parents by calling them every Sunday.", "keeps in touch with", ("runs out of", "looks down on", "gets rid of"), "keep in touch with 〜 で「〜と連絡を取り合う」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThis jacket is (   ) of wool, so it keeps you warm in winter.", "made", ("done", "built", "grown"), "be made of 〜 で「〜（材料）から作られている」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nDon't (   ) at people; it is considered rude in many cultures.", "point", ("smile", "wave", "nod"), "point at 〜 で「〜を指さす」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nA: Thank you so much for your help!\nB: (   )", "You're welcome.", ("Good luck!", "Never better.", "Excuse me."), "感謝に対する自然な返答は You're welcome.（どういたしまして）。"),
        mc(u, 1, "次の会話の空所に入る最も適切な表現を選べ。\nA: Do you mind if I sit here?\nB: (   ) Please go ahead.", "Not at all.", ("Yes, I do.", "I'm sorry I'm late.", "That's too bad."), "Do you mind if ...?（〜しても気になりますか）に対して許可するときは Not at all.（まったく構いません）と否定で答える。"),
        mc(u, 1, "次の会話の空所に入る最も適切な表現を選べ。\nA: I lost my favorite pen this morning.\nB: (   ) Let's look for it together.", "That's too bad.", ("Congratulations!", "Help yourself.", "Sounds delicious."), "相手が困ったことや残念なことを言ったときは That's too bad.（それはお気の毒に・残念ですね）と共感する。"),
        mc(u, 1, "次の会話の空所に入る最も適切な表現を選べ。\nA: How is your new school life going?\nB: (   ) I have already made several good friends.", "Pretty good!", ("No way!", "Watch out!", "Same to you."), "How is ... going?（調子はどうですか）に対して Pretty good!（とても順調です）が自然。"),
        mc(u, 1, "次の学校掲示の英文から読み取れる正しい内容はどれか。\n\"Notice: The cafeteria will close at 2:00 p.m. this Friday for floor cleaning. Bring a packed lunch if you stay late.\"", "金曜日の午後2時以降は食堂を利用できない", ("金曜日は終日食堂が休業する", "生徒は食堂で昼食を食べてはいけない", "清掃は来週の月曜日に行われる"), "close at 2:00 p.m. this Friday とあるため、今週金曜日の午後2時に閉まり、それ以降は利用できない。"),
        mc(u, 1, "次のメモの内容と一致するものはどれか。\n\"Hi Ken, I'm going to the dentist after school, so I can't join tennis practice today. Please tell Coach Mori. — Yuki\"", "ユキは放課後のテニス練習を休む", ("ケンは今日歯医者に行く予定だ", "森コーチは練習を中止にした", "ユキはすでに森コーチに連絡した"), "can't join tennis practice today とあり、ケンに森コーチへ伝えてほしいと頼んでいる。"),

        # --- 選択 d2 (51問) ---
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe need to (   ) out why the printer stopped working.", "find", ("bring", "carry", "come"), "find out 〜 で「〜を突き止める・調べて明らかにする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMy parents (   ) me from staying out past ten o'clock.", "discouraged", ("suggested", "encouraged", "allowed"), "discourage O from -ing で「Oが〜するのを思いとどまらせる」。allow/encourage は O to V の形をとる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her flight to London because of a sudden fever.", "postponed", ("celebrated", "recovered", "afforded"), "postpone は「〜を延期する」（= put off）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your voice down; people are reading nearby.", "keep", ("take", "put", "fall"), "keep one's voice down で「声を低く保つ・静かに話す」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe volunteers (   ) leaflets about traffic safety in front of the station.", "handed out", ("ran out", "broke out", "checked out"), "hand out 〜 で「〜を配布する」（= distribute）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt took me several days to (   ) the bad cold.", "get over", ("go over", "take over", "look over"), "get over 〜 で「（病気・ショックなど）から回復する・乗り越える」（= recover from）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou should (   ) your essay carefully before submitting it.", "go over", ("give up", "turn down", "put off"), "go over 〜 で「〜に目を通す・見直す・復習する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe tried to (   ) an excuse for arriving twenty minutes late.", "make up", ("take up", "look up", "show up"), "make up an excuse で「言い訳をでっち上げる・作る」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe old bridge (   ) during the heavy flood last summer.", "collapsed", ("established", "persuaded", "imagined"), "collapse は「崩壊する・崩れ落ちる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) the job offer because the office was too far from her home.", "turned down", ("carried out", "picked up", "set off"), "turn down 〜 で「（申し出・提案など）を断る」（= refuse / decline）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCan you (   ) a better way to organize our classroom lockers?", "think of", ("belong to", "suffer from", "wait for"), "think of 〜 で「〜を思いつく・考え出す」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe always (   ) on his parents when he has financial trouble.", "relies", ("trusts", "believes", "expects"), "rely on 〜 で「〜に頼る」。trust は他動詞で前置詞 on は不要。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe must (   ) down on food waste in our school cafeteria.", "cut", ("drop", "pass", "pull"), "cut down on 〜 で「〜（量・消費）を削減する・減らす」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe new subway line will (   ) travel time by thirty minutes.", "reduce", ("increase", "expand", "waste"), "reduce A by 〜 で「Aを〜だけ減らす・短縮する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMany students (   ) in the charity marathon every autumn.", "participate", ("attend", "enter", "join"), "participate in 〜 で「〜に参加する」（= take part in）。attend/enter/join は通常他動詞として使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe was (   ) to hear that her poem had won the national contest.", "delighted", ("disappointed", "frightened", "ashamed"), "be delighted to V で「Vしてとてもうれしい」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe hotel (   ) guests with free Wi-Fi and breakfast.", "provides", ("offers", "gives", "lends"), "provide 人 with 物 で「人に物を供給する・提供する」。offer/give/lend は with を用いない。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease let me know in (   ) if you cannot come to the rehearsal.", "advance", ("detail", "person", "general"), "in advance で「あらかじめ・事前に」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHis handwriting is so neat that it stands (   ) from the others.", "out", ("by", "for", "up"), "stand out で「際立つ・目立つ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) my dictionary at home, so may I borrow yours?", "left", ("forgot", "dropped", "missed"), "「〜を（場所）に置き忘れる」という場所を示す語句を伴う場合は forget ではなく leave を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe two brothers (   ) closely; they both have the same smile.", "resemble each other", ("look like same", "compare with", "agree together"), "resemble は「〜に似ている」を表す他動詞。resemble each other で「互いに似ている」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nAfter a long discussion, the club members finally (   ) on a theme.", "agreed", ("arranged", "argued", "achieved"), "agree on 〜 で「（計画・テーマなど）について合意する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou had better (   ) the teacher about the missing textbook.", "inform", ("explain", "suggest", "announce"), "inform 人 about/of 〜 で「人に〜を知らせる」。explain/suggest/announce は直接「人」を目的語にとれない。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe old castle (   ) on a hill overlooking the harbor.", "stands", ("raises", "lays", "seats"), "stand は「（建物などが）建っている・位置している」を表す自動詞。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe (   ) at dawn so that we could reach the mountain top by noon.", "set off", ("put off", "called off", "got off"), "set off で「出発する」（= set out）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her broken bicycle to the repair shop near the park.", "brought", ("carried on", "picked", "dropped"), "bring A to B で「AをBへ持っていく・連れていく」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nGood friends always (   ) each other through difficult times.", "stand by", ("look down on", "run out of", "give away"), "stand by 〜 で「（困難な時に）〜の味方をする・支える」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt is (   ) that everyone check the emergency exits before the event starts.", "recommended", ("refused", "complained", "wondered"), "It is recommended that S (should) V で「〜することが推奨されている」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe museum's entrance (   ) is free for high school students on Sundays.", "fee", ("fare", "salary", "fine"), "fee は「入場料・会費・授業料」など。fare は交通運賃、salary は給料、fine は罰金。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your seat number on the ticket before entering.", "check", ("confirm about", "look", "attend"), "check は他動詞で「〜を確認する」。confirm は about を伴わない。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe is (   ) of speaking three languages fluently.", "capable", ("able", "possible", "likely"), "be capable of -ing で「〜する能力がある」。able/likely は to V、possible は人を主語にしない。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI am (   ) to hearing your presentation next Tuesday.", "looking forward", ("expecting", "hoping", "waiting"), "look forward to -ing で「〜するのを楽しみに待つ」（to は前置詞なので動名詞が続く）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe apologized to her friend for breaking the vase by (   ).", "accident", ("purpose", "reason", "fault"), "by accident で「偶然に・うっかりして」（= by chance）。「わざと」は on purpose。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nCould you (   ) me a favor and hold this gate open?", "do", ("make", "take", "give"), "do 人 a favor で「人のお願いを聞く・親切にする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe had to (   ) up with the loud noise from the construction site.", "put", ("keep", "make", "give"), "put up with 〜 で「〜を我慢する・耐える」（= tolerate）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe bus (   ) is 220 yen for adults anywhere in the city.", "fare", ("price", "wage", "income"), "bus fare / train fare で「バス・電車の運賃」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe (   ) his jacket on the chair and went out to play soccer.", "laid", ("lay", "lied", "rose"), "lay (laid - laid) は「〜を横たえる・置く」という他動詞。lie (lay - lain) は自動詞。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her hand to ask a question during the lecture.", "raised", ("rose", "arose", "lifted up to"), "raise は「〜を上げる」の他動詞。rise は自動詞「上がる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nLet's (   ) our notes after class so we don't miss anything.", "compare", ("argue", "compete", "depend"), "compare notes で「ノートを照らし合わせる・意見交換をする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOur class will (   ) a survey on students' sleeping hours.", "conduct", ("invent", "expect", "belong"), "conduct a survey / experiment で「調査・実験を実施する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) a strange noise coming from the kitchen last night.", "noticed", ("watched", "listened", "reminded"), "notice O -ing で「Oが〜しているのに気づく」。watch/listen は音・視覚の使い分けや前置詞に注意。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe teacher (   ) the importance of checking sources online.", "emphasized", ("talked", "spoke", "agreed"), "emphasize は他動詞で「〜を強調する・重視する」。"),
        mc(u, 2, "次の会話の空所に入る最も適切な表現を選べ。\nA: Can I speak to Ms. Tanaka, please?\nB: (   ) I'll put you through.", "Hold on a moment, please.", ("Thank you for calling.", "She is out of order.", "Take care of yourself."), "電話で取り次ぐ際は Hold on a moment, please.（少々お待ちください）を使う。"),
        mc(u, 2, "次の会話の空所に入る最も適切な表現を選べ。\nA: I'm afraid I can't attend Saturday's meeting.\nB: (   ) I'll send you the notes later.", "No problem.", ("You bet!", "How dare you!", "By all means."), "欠席の連絡に対する配慮のある返答は No problem.（構いませんよ）。"),
        mc(u, 2, "次の案内文の意図に最も近いものはどれか。\n\"Library Notice: Return all borrowed items by March 15. Overdue books will prevent you from borrowing new ones during spring break.\"", "期限内に返却しないと春休みに本を借りられなくなる", ("春休み中は図書館が完全に閉館する", "3月15日以降は新しい本が入荷しない", "延滞料金を払えばいつでも何冊でも借りられる"), "Overdue books（延滞本）があると春休み中の新規貸出ができなくなる（prevent you from borrowing）と述べている。"),
        mc(u, 2, "次のメール文から判断して、メアリーがトムに求めていることはどれか。\n\"Hi Tom, The science club poster looks great, but the room number should be 304 instead of 302. Could you fix it before printing 50 copies? — Mary\"", "印刷前にポスターの部屋番号を修正すること", ("部活のポスターを50枚すでに印刷すること", "302号室で科学部のミーティングを開くこと", "ポスターのデザインを最初から作り直すこと"), "fix it before printing 50 copies とあり、印刷前の部屋番号修正を依頼している。"),
        mc(u, 2, "次の短文の意味に最も近い言い換えはどれか。\n\"Ken rarely misses a chance to practice English with exchange students.\"", "Ken almost always takes opportunities to speak English with exchange students.", ("Ken never talks with exchange students in English.", "Ken often avoids practicing English with exchange students.", "Ken hardly ever meets exchange students at school."), "rarely misses a chance（めったに機会を逃さない）＝ almost always takes opportunities（ほとんどいつも機会を活用する）。"),
        mc(u, 2, "次の英語の標識の意味として正しいものはどれか。\n\"Staff Only — Authorized Personnel Beyond This Point\"", "職員・関係者以外は立ち入り禁止である", ("誰でも自由に職員室を見学できる", "ここより先は撮影のみ禁止されている", "スタッフはここから先に入ってはいけない"), "Staff Only / Authorized Personnel（許可された職員のみ）は関係者以外立入禁止を意味する。"),
        mc(u, 2, "次の英文の内容と一致するものはどれか。\n\"Although the museum opens at 9:00 a.m., special ticket holders may enter 30 minutes earlier.\"", "特別チケットを持っていれば午前8時30分に入館できる", ("一般客も午前8時30分から入館できる", "特別チケットの有効期限は30分間である", "博物館の通常開館時刻は午前9時30分である"), "9:00 a.m. の 30 minutes earlier は 8:30 a.m. である。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her time between studying for exams and helping her family.", "divides", ("collects", "joins", "keeps"), "divide A between B and C で「A（時間など）をBとCに分ける・配分する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) this secret between just the two of us.", "keep", ("hold", "save", "hide"), "keep a secret で「秘密を守る」。between the two of us は「私たち二人だけの間で」。"),

        # --- 選択 d3 (52問) ---
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe old factory was (   ) into a community art center last year.", "converted", ("consisted", "combined", "compared"), "convert A into B で「AをBに改造する・転換する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe must (   ) up for the lost time by working more efficiently.", "make", ("catch", "keep", "put"), "make up for 〜 で「（遅れ・損失など）を取り戻す・埋め合わせる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHis careless remark (   ) about an unnecessary argument.", "brought", ("came", "went", "turned"), "bring about 〜 で「〜を引き起こす・もたらす」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe finally (   ) with a creative solution to the scheduling conflict.", "came up", ("put up", "caught up", "kept up"), "come up with 〜 で「（解決策・名案など）を思いつく」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe speaker's clear examples helped (   ) her main point to the audience.", "convey", ("convince", "contain", "confuse"), "convey A to B で「（意味・思い・要点）をBに伝える」。convince は「人に納得させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nStudents are expected to (   ) with the safety rules in the chemistry lab.", "comply", ("reply", "supply", "apply"), "comply with 〜 で「（規則・要求など）に従う・遵守する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nI tried to (   ) him into joining our volunteer team, and he finally agreed.", "talk", ("speak", "say", "tell"), "talk 人 into -ing で「人を説得して〜させる」。反対は talk 人 out of -ing。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe town (   ) its prosperity to the clean river and rich farmland.", "owes", ("attributes", "devotes", "contributes"), "owe A to B で「A（繁栄・成功など）はBのおかげだ」。attribute A to B も近いか、owe は恩恵・おかげに広く使う（なお文脈で「繁栄は〜のおかげ」として最も定番）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe committee decided to (   ) the outdated rule next semester.", "do away with", ("come down with", "get along with", "put up with"), "do away with 〜 で「〜を廃止する・なくす」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nEven after moving abroad, she managed to (   ) up with current news in Japan.", "keep", ("put", "make", "take"), "keep up with 〜 で「（変化・最新情報など）に遅れずについていく」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe sudden power failure (   ) us from saving the document.", "prevented", ("protected", "provided", "prepared"), "prevent O from -ing で「Oが〜するのを妨げる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe always looks (   ) to his grandfather, who worked as a doctor for 40 years.", "up", ("down", "out", "over"), "look up to 〜 で「〜を尊敬する」（= respect）。look down on は「見下す」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIf you don't know what \"photosynthesis\" means, (   ) it up in your dictionary.", "look", ("take", "make", "give"), "look up 〜 in a dictionary で「辞書で〜を引く」。代名詞 it は look と up の間に置く。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nOur team needs to (   ) out the minor mistakes before the presentation.", "iron", ("burn", "break", "blow"), "iron out 〜 で「（小さな問題・しわ・食い違い）を取り除く・解決する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe letters \"UN\" (   ) for the United Nations.", "stand", ("call", "make", "look"), "stand for 〜 で「（略語などが）〜を表す・象徴する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) her mother in both appearance and personality.", "takes after", ("looks after", "runs after", "goes after"), "take after 〜 で「（親・祖父母など）に気質や外見が似ている」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new policy will take (   ) on April 1 next year.", "effect", ("affect", "effort", "affair"), "take effect で「（法律・規則・薬などが）効力を発する・施行される」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) in mind that the deadline cannot be extended.", "bear", ("take", "make", "give"), "bear in mind that 〜（または keep in mind that 〜）で「〜を心に留めておく」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe had to (   ) with a small tent because the cabins were all booked.", "make do", ("do away", "get away", "go along"), "make do with 〜 で「〜で間に合わせる・やりくりする」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe sudden rain (   ) the outdoor concert, leaving fans disappointed.", "ruined", ("repaired", "rescued", "rewarded"), "ruin は「〜を台無しにする・駄目にする」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHis argument doesn't (   ) sense when you look at the actual data.", "make", ("take", "do", "give"), "make sense で「意味をなす・筋が通っている」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) advantage of the quiet library to finish her research paper.", "took", ("made", "gave", "had"), "take advantage of 〜 で「〜（機会や環境など）を活用する・利用する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nI can't (   ) out what is written on that distant signboard.", "make", ("find", "turn", "hold"), "make out 〜 で「（見えにくい文字や音など）を判別する・読み取る・理解する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe mayor (   ) the citizens for their cooperation during the storm.", "praised", ("blamed", "accused", "charged"), "praise 人 for 〜 で「〜のことで人を称賛する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nDon't (   ) conclusions before hearing both sides of the story.", "jump to", ("come across", "break into", "give in"), "jump to conclusions で「早合点する・拙速な結論を出す」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe heavy traffic (   ) for our arrival twenty minutes behind schedule.", "accounted", ("explained", "reasoned", "excused"), "account for 〜 で「〜の理由を説明する・原因となる」。explain/excuse は前置詞 for を伴わない。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe concert was postponed (   ) notice due to the singer's illness.", "until further", ("in total", "at all", "by far"), "until further notice で「追って通知があるまで（当面の間）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThis guidebook is (   ) date; many of the restaurants listed here have closed.", "out of", ("up to", "in for", "on with"), "out of date で「時代遅れの・情報が古い」。反対は up to date。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is very (   ) about his diet and reads every food label carefully.", "particular", ("ordinary", "careless", "general"), "be particular about 〜 で「〜についてこだわりが強い・やかましい」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new app is designed to be (   ) for elderly users as well as teenagers.", "accessible", ("expensive", "invisible", "harmful"), "accessible は「利用しやすい・接近しやすい」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"She couldn't help smiling when she saw the puppy.\"", "She smiled naturally because she could not stop herself.", ("She refused to smile at the puppy.", "She needed someone's help to smile.", "She decided not to smile in front of the puppy."), "cannot help -ing は「〜せずにはいられない」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"It is high time we started preparing for the school festival.\"", "We should start preparing for the school festival right now.", ("We have plenty of time left before we need to prepare.", "We already finished preparing for the school festival.", "It is too late to prepare for the school festival."), "It is high time S + 過去形 は「もうとっくに〜してよい頃だ（今すぐ始めるべきだ）」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Hardly anyone knew about the secret meeting.\"", "Almost nobody knew about the secret meeting.", ("Almost everyone knew about the secret meeting.", "Someone clearly announced the secret meeting.", "Many people attended the secret meeting."), "hardly anyone ＝ almost nobody（ほとんど誰も〜ない）。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"He is by no means an expert in computer programming.\"", "He is not an expert in computer programming at all.", ("He is the greatest expert in computer programming.", "He plans to become an expert in computer programming.", "He works exclusively as a computer programmer."), "by no means ＝ not ... at all（決して〜ない）。"),
        mc(u, 3, "次の英文における \"figure\" の意味として最も適切なものはどれか。\n\"According to the latest figures, more high school students are using public libraries.\"", "統計の数値・数字", ("人物像・姿", "図形・イラスト", "金額の合計"), "latest figures（最新の統計数値）の文脈では「数値・データ」を意味する。"),
        mc(u, 3, "次の英文における \"charge\" の意味として最も適切なものはどれか。\n\"Who is in charge of organizing the welcome party for the exchange students?\"", "責任・担当", ("料金・請求額", "電気の充電", "突撃・非難"), "be in charge of 〜 で「〜を担当している・責任者である」。"),
        mc(u, 3, "次の英文における \"save\" の意味として最も適切なものはどれか。\n\"Taking the express train will save you forty minutes on your commute.\"", "節約する・省く", ("救助する・救う", "データを保存する", "貯金する"), "save + 人 + 時間 で「人の時間を省く・浮かす」。"),
        mc(u, 3, "次の英文における \"miss\" の意味として最も適切なものはどれか。\n\"I really miss my grandmother's homemade curry now that I live alone.\"", "〜が恋しい・懐かしく思う", ("〜に乗り遅れる", "〜を見落とす", "〜に命中しそこなう"), "人・故郷・手料理などが目的語で「〜がいなくて寂しい・恋しい」の意味になる。"),
        mc(u, 3, "次の共通テスト風実用案内を読んで、正しい記述を選べ。\n\"City Bike Share: First 30 minutes are free! After 30 minutes, 100 yen per additional 30 minutes. Return bikes to any docking station before 10:00 p.m. Helmets are available at Station A and Station C.\"", "合計50分間利用した場合、利用料金は100円かかる", ("ヘルメットはすべての駐輪ステーションで借りられる", "返却は借りたステーションと同じ場所にしなければならない", "午後10時を過ぎても無料で延長利用できる"), "最初の30分が無料、次の30分（31〜60分）が100円なので、50分利用なら100円となる。"),
        mc(u, 3, "次の英語ブログ記事の要旨として最も適切なものはどれか。\n\"Last month I tried keeping a digital diary for ten minutes every night. At first it felt like homework, but after two weeks I noticed my writing speed improved and I remembered daily events much better.\"", "最初は大変だったが、続けるうちに書く速さと記憶力が向上した", ("デジタル日記は紙の日記より時間がかかりすぎて続かなかった", "毎晩1時間日記を書くことでテストの点数が上がった", "2週間後に日記を書く習慣をやめてしまった"), "At first it felt like homework（最初は宿題のように感じた）が、2週間後には書く速さと出来事の記憶が向上したと述べている。"),
        mc(u, 3, "次の英文の会話において、Bが最も伝えたい意図はどれか。\nA: Shall we take a taxi to the museum?\nB: Why don't we walk? It's only ten minutes away, and the weather is lovely.", "歩いても近いし天気も良いので歩いて行こうと提案している", ("タクシーに乗るお金がないので家に帰りたいと断っている", "美術館まで10時間かかるのでバスを使うべきだと言っている", "雨が降っているので歩くのは危険だと警告している"), "Why don't we walk? で徒歩移動を提案し、近いことと良い天気を理由に挙げている。"),
        mc(u, 3, "次の短いアナウンスから判断して、乗客が取るべき行動はどれか。\n\"Attention passengers on Flight 204 to Sapporo. Boarding has been moved from Gate 12 to Gate 18 due to aircraft maintenance. Departure time remains 3:15 p.m.\"", "出発時刻はそのままなので18番ゲートへ移動する", ("出発時刻が遅れたため12番ゲートで待機する", "機体整備のため別の日の便に予約を変更する", "18番ゲートで新しい搭乗券を受け取り直す"), "Boarding has been moved from Gate 12 to Gate 18（搭乗口が18番に変更）、Departure time remains 3:15 p.m.（出発時刻は変更なし）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe twins look so much alike that I often (   ) one for the other.", "mistake", ("confuse", "regard", "consider"), "mistake A for B で「AをBと間違える」。confuse は A with B を使う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe couldn't attend the ceremony in (   ), so she sent a video message.", "person", ("fact", "advance", "public"), "in person で「直接・本人が出向いて」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe old photos reminded me (   ) the happy summer we spent in Hokkaido.", "of", ("about", "for", "from"), "remind A of B で「AにBを思い出させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIt is (   ) worth visiting the local history museum while you are here.", "well", ("very", "much", "many"), "be well worth -ing で「〜する価値が十分にある」。worth を修飾するのは very ではなく well。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe train was delayed, so we arrived just in (   ) for the opening speech.", "time", ("order", "case", "turn"), "just in time for 〜 で「〜にぎりぎり間に合って」。on time は「定刻通りに」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe always takes (   ) in organizing the annual school sports festival.", "pride", ("proud", "praise", "prize"), "take pride in 〜 で「〜を誇りに思う」（= be proud of 〜）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) out laughing when she saw the dog wearing sunglasses.", "burst", ("broke", "blew", "brought"), "burst out -ing で「急に〜しだす」（burst into tears も頻出）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) sure that all windows are closed before locking up.", "make", ("take", "do", "keep"), "make sure that 〜 で「〜であることを確かめる・確認する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe coach (   ) on us to practice basic passes every single day.", "insisted", ("persisted", "consisted", "resisted"), "insist on 〜 で「〜を強く主張する・要求する」。persist は in を伴う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe should make (   ) use of natural sunlight to save electricity.", "effective", ("affective", "expensive", "helpless"), "make effective use of 〜 で「〜を有効に活用する」。"),

        # --- 記述 (55問: d1=20, d2=15, d3=20) ---
        # 記述 d1 (20問)
        wr(u, 1, "「（電気・テレビなど）をつける」という意味になるように、空所に適切な動詞1語を入れよ。\nCould you (   ) on the air conditioner? It's hot in here.", "turn", "turn on 〜 で「（電気・機器など）をつける」。", ["switch"]),
        wr(u, 1, "「（電車・バスなど）から降りる」という意味になるように、空所に o で始まる副詞1語を入れよ。\nBe careful not to leave your bag when you get (   ) the train.", "off", "get off 〜 で「（電車・バスなど）から降りる」。反対は get on。"),
        wr(u, 1, "「〜を楽しみにしている」を表す定型表現を完成させるよう、空所に f で始まる1語を入れよ。\nI am looking (   ) to visiting Osaka next month.", "forward", "look forward to -ing で「〜を楽しみに待つ」。"),
        wr(u, 1, "「（辞書などで言葉）を調べる」という意味になるように、空所に l で始まる動詞1語を入れよ。\nWhen you meet a new word, (   ) it up in a dictionary.", "look", "look up 〜 で「（言葉・情報など）を調べる」。"),
        wr(u, 1, "「急ぐ」という意味の表現になるように、空所に h で始まる動詞1語を入れよ。\nPlease (   ) up, or we will miss the 8:15 bus.", "hurry", "hurry up で「急ぐ」。"),
        wr(u, 1, "「静かにする・黙る」という意味になるように、空所に k で始まる動詞1語を入れよ。\nPlease (   ) quiet while the speaker is talking.", "keep", "keep quiet で「静かにする」。", ["stay", "be"]),
        wr(u, 1, "「（予定・試合など）を中止する」を意味する c で始まる英語の動詞（原形）1語を答えよ。", "cancel", "cancel は「〜を中止する・取り消す」。"),
        wr(u, 1, "「約束」を意味する p で始まる英語の名詞（単数形）を答えよ。", "promise", "promise は「約束」（名詞・動詞）。keep a promise で「約束を守る」。"),
        wr(u, 1, "「外国の・海外の」を意味する f で始まる英語の形容詞を答えよ。", "foreign", "foreign は「外国の」。foreign language（外国語）などで使う。"),
        wr(u, 1, "「便利な」を意味する c で始まる英語の形容詞を答えよ。", "convenient", "convenient は「便利な」。主語には人ではなく物事を置く。"),
        wr(u, 1, "「必要な」を意味する n で始まる英語の形容詞を答えよ。", "necessary", "necessary は「必要な」。綴り（cが1つ、sが2つ）に注意。"),
        wr(u, 1, "「人気の・大衆に好かれる」を意味する p で始まる英語の形容詞を答えよ。", "popular", "popular は「人気がある」。be popular with 〜 で「〜に人気がある」。"),
        wr(u, 1, "「理由・根拠」を意味する r で始まる英語の名詞（単数形）を答えよ。", "reason", "reason は「理由」。the reason why 〜 で「〜する理由」。"),
        wr(u, 1, "「文化」を意味する c で始まる英語の名詞（単数形）を答えよ。", "culture", "culture は「文化」。形容詞は cultural。"),
        wr(u, 1, "「言語・ことば」を意味する l で始まる英語の名詞（単数形）を答えよ。", "language", "language は「言語」。native language（母語）など。"),
        wr(u, 1, "「（旅行・仕事などの）準備をする」となるように、空所に p で始まる動詞（原形）1語を入れよ。\nWe need to (   ) for the science presentation.", "prepare", "prepare for 〜 で「〜の準備をする」。"),
        wr(u, 1, "「（質問など）に答える・返事をする」となるように、空所に r で始まる動詞（原形）1語を入れよ。\nPlease (   ) to my email as soon as you can.", "reply", "reply to 〜 で「〜に返事をする」。", ["respond"]),
        wr(u, 1, "「同じ」を意味する表現になるように、空所に s で始まる形容詞1語を入れよ。\nKen and I go to the (   ) high school.", "same", "the same + 名詞 で「同じ〜」。the を伴うのが基本。"),
        wr(u, 1, "「〜と異なる・違う」となるように、空所に d で始まる形容詞1語を入れよ。\nSchool uniforms here are (   ) from those in my hometown.", "different", "be different from 〜 で「〜と異なっている」。"),
        wr(u, 1, "「（時間やお金を）使う・過ごす」を意味する s で始まる英語の動詞（原形）を答えよ。", "spend", "spend は「（時間・お金を）使う・費やす」。過去・過去分詞は spent。"),

        # 記述 d2 (15問)
        wr(u, 2, "「〜に慣れている」を表す表現になるように、空所に u で始まる過去分詞1語を入れよ。\nAfter three months in Sapporo, she is (   ) to the cold weather.", "used", "be used to + 名詞/-ing で「〜に慣れている」（get used to で「〜に慣れる」）。", ["accustomed"]),
        wr(u, 2, "「（申し出や頼み）を断る」を意味する表現になるように、空所に r で始まる動詞（原形）1語を入れよ。\nIt was hard to (   ) his kind invitation, but I had another plan.", "refuse", "refuse は「〜を断る・拒む」。decline も同義。", ["decline", "reject"]),
        wr(u, 2, "「（結果や変化）に気づく」となるように、空所に r で始まる動詞（過去形）1語を入れよ。\nOnly after leaving home did he (   ) how much his parents helped him.", "realize", "realize は「〜に気づく・悟る」。did の後なので原形が入る。", ["realise"]),
        wr(u, 2, "「〜を誇りに思う」を take を用いた熟語で表すとき、空所に p で始まる名詞1語を入れよ。\nStudents take (   ) in keeping their classrooms clean.", "pride", "take pride in 〜 で「〜を誇りに思う」（= be proud of 〜）。"),
        wr(u, 2, "「前もって・事前に」を表す表現になるように、空所に a で始まる名詞1語を入れよ。\nPlease book your seats in (   ) because the theater is small.", "advance", "in advance で「あらかじめ・事前に」。"),
        wr(u, 2, "「〜のおかげで」を表す表現になるように、空所に t で始まる名詞（複数形）1語を入れよ。\n(   ) to the sunny weather, the outdoor festival was a great success.", "Thanks", "Thanks to 〜 で「〜のおかげで」。文頭なので大文字 Thanks。"),
        wr(u, 2, "「偶然に」を表す2語の表現になるように、空所に c で始まる名詞1語を入れよ。\nI met my elementary school teacher by (   ) at the airport.", "chance", "by chance で「偶然に」（= by accident）。", ["accident"]),
        wr(u, 2, "「〜を延期する」を put を用いた句動詞で表すとき、空所に o で始まる副詞1語を入れよ。\nThey had to put (   ) the baseball match until next Sunday.", "off", "put off 〜 で「〜を延期する」（= postpone）。"),
        wr(u, 2, "「〜を我慢する・耐える」を意味する3語の句動詞を完成させるよう、空所に w で始まる前置詞1語を入れよ。\nHow can you put up (   ) such noisy neighbors every night?", "with", "put up with 〜 で「〜を我慢する・耐える」。"),
        wr(u, 2, "「〜を取り戻す・埋め合わせる」を表す3語の熟語を完成させるよう、空所に m で始まる動詞（原形）1語を入れよ。\nI worked on Saturday to (   ) up for the day I missed.", "make", "make up for 〜 で「〜の埋め合わせをする・取り戻す」。"),
        wr(u, 2, "「〜を減らす・節約する」を表す句動詞を完成させるよう、空所に c で始まる動詞（原形）1語を入れよ。\nDoctors advised him to (   ) down on sweet snacks.", "cut", "cut down on 〜 で「〜（量・摂取など）を減らす」。"),
        wr(u, 2, "「共通点がある」を表す熟語になるように、空所に c で始まる名詞1語を入れよ。\nEven though they grew up far apart, they have a lot in (   ).", "common", "have ... in common で「共通点がある」。"),
        wr(u, 2, "「要するに・手短に言えば」を表す2語の表現になるように、空所に b で始まる語を入れよ。\nIn (   ), we need more volunteers for Saturday's cleanup.", "brief", "in brief で「要するに・手短に言えば」（= in short）。", ["short"]),
        wr(u, 2, "「（努力して）〜を成し遂げる・達成する」を意味する a で始まる英語の動詞（原形）を答えよ。", "achieve", "achieve は「〜を達成する・成し遂げる」。accomplish も類義。"),
        wr(u, 2, "「勧める・推薦する」を意味する r で始まる英語の動詞（原形）を答えよ。", "recommend", "recommend は「〜を勧める・推薦する」。cが1つ、mが2つの綴りに注意。"),

        # 記述 d3 (20問)
        wr(u, 3, "「〜を妨げる」を表す構文になるように、空所に p で始まる動詞（過去形）1語を入れよ。\nThick fog (   ) the ferry from leaving the port on schedule.", "prevented", "prevent A from -ing で「Aが〜するのを妨げる」。", ["prohibited", "stopped"]),
        wr(u, 3, "「〜とみなす」を表す表現になるように、空所に r で始まる動詞（原形）1語を入れよ。\nMany teachers (   ) reading aloud as a helpful way to learn English.", "regard", "regard A as B で「AをBとみなす」。"),
        wr(u, 3, "「〜のおかげである・〜のせいにする」を表す表現になるように、空所に o で始まる動詞1語を入れよ。\nShe (   ) her quick recovery to daily walks and good sleep.", "owes", "owe A to B で「AはBのおかげである」。主語が She なので三人称単数の owes。"),
        wr(u, 3, "「〜をからかう・〜の邪魔をする」ではなく「〜を廃止する・なくす」を表す3語の熟語を完成させるよう、空所に a で始まる語を入れよ。\nThe school decided to do (   ) with the outdated dress code.", "away", "do away with 〜 で「〜を廃止する・取り除く」。"),
        wr(u, 3, "「（困難や病気）を乗り越える・克服する」を表す動詞になるように、空所に o で始まる動詞（原形）1語を入れよ。\nWith patience and teamwork, we can (   ) this challenge.", "overcome", "overcome は「〜を克服する・打ち勝つ」。"),
        wr(u, 3, "「〜を説得する」を意味する p で始まる英語の動詞（原形）を答えよ。", "persuade", "persuade O to V で「Oを説得してVさせる」。convince も類義。"),
        wr(u, 3, "「〜を区別する・見分ける」を意味する d で始まる英語の動詞（原形）を答えよ。", "distinguish", "distinguish A from B で「AとBを見分ける・区別する」。"),
        wr(u, 3, "「〜に集中する」を表す表現になるように、空所に c で始まる動詞（原形）1語を入れよ。\nTurn off notifications so you can (   ) on your homework.", "concentrate", "concentrate on 〜 で「〜に集中する」（= focus on 〜）。"),
        wr(u, 3, "「〜に気づいている・〜を知っている」を表す形容詞表現になるように、空所に a で始まる語を入れよ。\nAre you (   ) of any good bookstores near this station?", "aware", "be aware of 〜 で「〜に気づいている・〜を知っている」。"),
        wr(u, 3, "「（物事）を強調する・重視する」を意味する e で始まる英語の動詞（原形）を答えよ。", "emphasize", "emphasize は「〜を強調する」。英綴り emphasise も可。", ["emphasise"]),
        wr(u, 3, "「〜に適応する・順応する」を表す表現になるように、空所に a で始まる動詞（原形）1語を入れよ。\nWild animals must (   ) to changes in their environment.", "adapt", "adapt to 〜 で「〜に適応する・順応する」（= adjust to）。", ["adjust"]),
        wr(u, 3, "「〜に似ている」を意味する他動詞になるように、空所に r で始まる動詞1語を入れよ。\nThis building strongly (   ) a traditional temple in Kyoto.", "resembles", "resemble は「〜に似ている」を表す他動詞。主語が単数なので resembles。"),
        wr(u, 3, "「（物事や状況）を維持する・保つ」を意味する m で始まる英語の動詞（原形）を答えよ。", "maintain", "maintain は「〜を維持する・主張する」。"),
        wr(u, 3, "「（情報・気持ちなど）を伝える」を意味する c で始まる英語の動詞（原形）を答えよ。", "convey", "convey は「（メッセージや感情など）を伝える・運ぶ」。"),
        wr(u, 3, "「〜を消費する」を意味する c で始まる英語の動詞（原形）を答えよ。", "consume", "consume は「〜を消費する・食べる」。名詞形は consumption。"),
        wr(u, 3, "「（権利や資源）を保護する・保存する」を意味する p で始まる英語の動詞（原形）を答えよ。", "preserve", "preserve は「〜を保護する・保存する」。"),
        wr(u, 3, "「〜を褒める・称賛する」を意味する p で始まる英語の動詞（原形）を答えよ。", "praise", "praise A for B で「BのことでAを褒める」。"),
        wr(u, 3, "「（機会など）を逃す・見逃す」ではなく「（計画など）を思いつく」を表す表現になるように、空所に u で始まる副詞1語を入れよ。\nThe students came (   ) with a clever idea for reducing paper waste.", "up", "come up with 〜 で「〜を思いつく・考え出す」。"),
        wr(u, 3, "「〜を心に留めておく」を表す熟語になるように、空所に m で始まる名詞1語を入れよ。\nPlease keep in (   ) that the museum is closed on Mondays.", "mind", "keep in mind that 〜 で「〜を心に留めておく」。"),
        wr(u, 3, "「（問題・課題など）を解決する」を意味する r で始まる英語の動詞（原形）を答えよ。", "resolve", "resolve は「（問題・対立）を解決する」「決心する」。"),

        # --- ○× (55問: d1=20, d2=17, d3=18 / ○=27, ×=28) ---
        # ○× d1 (20問: ○=10, ×=10)
        tf(u, 1, "「look after 〜」と「take care of 〜」はどちらも「〜の世話をする」という意味で使える。", True, "その通り。どちらも家族・ペット・体調などの世話をする際に用いる。"),
        tf(u, 1, "「turn down the volume」は「音量を上げる」という意味である。", False, "誤り。turn down は「音量を下げる・申し出を断る」。音量を上げるは turn up。"),
        tf(u, 1, "「borrow A from B」は「BからAを借りる」という意味である。", True, "その通り。borrow は「借りる」、lend は「貸す」を表す。"),
        tf(u, 1, "「arrive at the station」は「駅を出発する」という意味である。", False, "誤り。arrive at は「〜に到着する」。出発するは leave や depart from。"),
        tf(u, 1, "「call off the meeting」は「会議を延期する」ではなく「会議を中止する」という意味である。", True, "その通り。call off ＝ cancel（中止する）。延期するは put off である。"),
        tf(u, 1, "「Do you mind if I open the window?」に「はい、どうぞ（構いませんよ）」と許可するときは「Yes, I do.」と答える。", False, "誤り。mind は「気にする」なので、許可するときは「Not at all.（まったく気にしません）」や「No, go ahead.」と否定で答える。"),
        tf(u, 1, "「keep one's promise」は「約束を守る」という意味である。", True, "その通り。反対の「約束を破る」は break one's promise。"),
        tf(u, 1, "「try on a jacket」は「ジャケットを脱ぐ」という意味である。", False, "誤り。try on は「（服・靴など）を試着する」。脱ぐは take off。"),
        tf(u, 1, "「spend time reading」のように、動詞 spend の後ろに動詞を続けるときは動名詞（-ing）を使う。", True, "その通り。spend 時間/お金 (in) -ing の形で使う。"),
        tf(u, 1, "「take part in 〜」は「〜に参加する」という意味で、「join」や「participate in」と近い意味をもつ。", True, "その通り。いずれもイベントや活動への参加を表す。"),
        tf(u, 1, "「homework」は数えられる名詞なので、宿題が2つあるときは「two homeworks」と言うのが正しい。", False, "誤り。homework は不可算名詞なので複数形にしない。「two pieces of homework」のように数える。"),
        tf(u, 1, "「wake up」は「目を覚ます」という意味の句動詞である。", True, "その通り。get up（ベッドから起き上がる）と区別して使うこともある。"),
        tf(u, 1, "「tell」は「tell to me the truth」のように、人の前に必ず前置詞 to を置く必要がある。", False, "誤り。tell は「tell + 人 + 物/that節」と人の前に to を置かずに目的語をとる。"),
        tf(u, 1, "「be good at 〜」は「〜が得意である」という意味で、前置詞 at の後ろには名詞または動名詞を置く。", True, "その通り。She is good at drawing. のように使う。"),
        tf(u, 1, "「take a break」は「物を壊す」という意味の熟語である。", False, "誤り。take a break は「休憩をとる」という意味である。"),
        tf(u, 1, "「advice」は不可算名詞であり、「a piece of advice」や「some advice」のように表す。", True, "その通り。an advice や advices とはしない重要名詞である。"),
        tf(u, 1, "「look forward to」の to は不定詞の to なので、後ろには常に動詞の原形を置く。", False, "誤り。look forward to の to は前置詞なので、名詞または動名詞（-ing）を置く。"),
        tf(u, 1, "「hand out」は「（プリントなどを）配る」、一方「hand in」は「（課題などを）提出する」という意味である。", True, "その通り。out（外へ配る）と in（先生の手元へ出す）のイメージで区別できる。"),
        tf(u, 1, "「You're welcome.」は、自分が相手に謝罪するときに使う決まり文句である。", False, "誤り。You're welcome. は「ありがとう」と言われたときの「どういたしまして」という返答。"),
        tf(u, 1, "「fill out a form」は「用紙に必要事項を記入する」という意味である。", True, "その通り。申込書やアンケート用紙に書き込む場面で頻出。"),

        # ○× d2 (17問: ○=8, ×=9)
        tf(u, 2, "「resemble」は他動詞なので、「She resembles to her mother.」ではなく「She resembles her mother.」とするのが正しい。", True, "その通り。resemble は前置詞 to や with を伴わない。"),
        tf(u, 2, "「enter the room」を「enter into the room」と書くと、物理的に部屋に入る意味として最も自然である。", False, "誤り。物理的に「〜に入る」ときは他動詞 enter を直接目的語と結びつけ、into は不要（enter into は交渉や契約などを始める比喩的表現）。"),
        tf(u, 2, "「leave」には「〜を置き忘れる」という意味があり、「I left my umbrella on the train.」のように場所を伴って使える。", True, "その通り。場所を表す語句と一緒に「置き忘れる」と言うときは forget ではなく leave を使う。"),
        tf(u, 2, "「by accident」は「わざと・故意に」という意味を表す表現である。", False, "誤り。by accident は「偶然に・うっかりして」。「わざと」は on purpose である。"),
        tf(u, 2, "「put up with 〜」は「〜を我慢する・耐える」という意味の3語句動詞である。", True, "その通り。tolerate や bear と同義で、日常英語でも入試でも頻出する。"),
        tf(u, 2, "「The number of students is increasing.」の動詞は、students が複数なので常に are を使う。", False, "誤り。主語は the number（〜の数）なので単数扱い（is）になる。a number of 〜（たくさんの〜）は複数扱い。"),
        tf(u, 2, "「raise」は「〜を上げる」という他動詞であり、「rise」は「上がる」という自動詞である。", True, "その通り。raise + 目的語（raise your hand）、rise（The sun rises.）と区別する。"),
        tf(u, 2, "「get over a cold」は「新しい風邪をひく」という意味である。", False, "誤り。get over 〜 は「（病気や困難）を乗り越える・回復する」という意味。"),
        tf(u, 2, "「in advance」は「あらかじめ・前もって」という意味の表現である。", True, "その通り。book tickets in advance（事前にチケットを予約する）のように使う。"),
        tf(u, 2, "「attend」は「〜に出席する」という意味の自動詞なので、「attend to the meeting」と to を入れるのが正しい。", False, "誤り。会議や授業に「出席する」の意味では他動詞なので attend the meeting とする。attend to 〜 は「〜の世話をする・対応する」。"),
        tf(u, 2, "「stand out」は「目立つ・際立つ」という意味の句動詞である。", True, "その通り。他と比べて抜きん出て目立つ様子を表す。"),
        tf(u, 2, "「inform」は「inform that 〜 to me」のように人を直接目的語にとれない動詞である。", False, "誤り。inform は inform + 人 + of 〜 / that 〜 のように「人」を直接目的語にとる。"),
        tf(u, 2, "「cut down on sugar」は「砂糖の摂取量を減らす」という意味である。", True, "その通り。cut down on 〜 は「〜の消費量・使用量を削減する」。"),
        tf(u, 2, "「marry」を用いて「ケンはユミと結婚した」と言うときは「Ken married with Yumi.」とするのが正しい。", False, "誤り。marry は他動詞なので Ken married Yumi. とする。be married to Yumi の形なら前置詞 to を使う。"),
        tf(u, 2, "「make up an excuse」の make up は「（話や言い訳を）作り上げる・でっち上げる」という意味である。", True, "その通り。make up には「構成する」「仲直りする」「作り上げる」などの多義がある。"),
        tf(u, 2, "「bus fee」よりも「bus fare」の方が、バスや電車などの「運賃」を表す自然な英語である。", True, "その通り。交通機関の運賃には fare、入場料や授業料には fee を使う。"),
        tf(u, 2, "「be capable of」の後ろには動詞の原形（to V）を置くのが正しい。", False, "誤り。be capable of の後ろは前置詞 of の目的語となるため、名詞または動名詞（-ing）を置く。"),

        # ○× d3 (18問: ○=9, ×=9)
        tf(u, 3, "「take after one's father」は「父親の介護をする」という意味である。", False, "誤り。take after 〜 は「（親などに）似ている」。「世話をする」は look after 〜 である。"),
        tf(u, 3, "「do away with 〜」は「〜を廃止する・取り除く」という意味で、abolish や get rid of に近い。", True, "その通り。規則や制度を廃止する文脈でよく使われる。"),
        tf(u, 3, "「mistake A for B」は「AとBを取り違える（AをBと勘違いする）」という意味である。", True, "その通り。confuse A with B と同様の場面で使われる。"),
        tf(u, 3, "「out of date」は「最新の情報を取り入れた・現代的な」という意味の形容詞句である。", False, "誤り。out of date は「時代遅れの・古い・期限切れの」。「最新の」は up to date。"),
        tf(u, 3, "「explain me the reason」という語順は、「私にその理由を説明する」という正しい英語である。", False, "誤り。explain は第4文型（explain + 人 + 物）をとれないため、explain the reason to me とする。"),
        tf(u, 3, "「worth」を使って「その本は読む価値がある」と言うときは「The book is worth reading.」とする。", True, "その通り。be worth -ing で「〜する価値がある」（動名詞が能動形で受動的な意味を表す）。"),
        tf(u, 3, "「make out」には「（遠くの文字や人の意図などを）判別する・理解する」という意味がある。", True, "その通り。I couldn't make out what he was saying. のように使う。"),
        tf(u, 3, "「jump to conclusions」は「じっくり時間をかけて慎重に結論を出す」という意味である。", False, "誤り。十分考えずに「早合点する・拙速な結論に飛びつく」という意味である。"),
        tf(u, 3, "「stand for」は「（略語や記号が）〜を表す・象徴する」という意味で使われる。", True, "その通り。What does UNESCO stand for? のように使う。"),
        tf(u, 3, "「in person」は「代理人を立ててオンラインで」という意味の表現である。", False, "誤り。in person は「（代理人ではなく）本人が直接・対面で」という意味。"),
        tf(u, 3, "「keep up with 〜」は「〜に遅れずについていく」という意味の3語句動詞である。", True, "その通り。授業のペースや最新ニュースに追いつく・遅れない場面で使う。"),
        tf(u, 3, "「It is high time you go to bed.」のように、It is high time の後ろは常に現在形を使う。", False, "誤り。It is high time S + 過去形（仮定法過去）の形をとるのが基本である。"),
        tf(u, 3, "「take effect」は「（法律や薬などが）効力を発揮する・実施される」という意味である。", True, "その通り。come into effect とも言いかえられる。"),
        tf(u, 3, "「make do with 〜」は「〜を完全に拒否して新しいものを買う」という意味である。", False, "誤り。make do with 〜 は「（不十分でも手持ちの）〜で間に合わせる・やりくりする」という意味。"),
        tf(u, 3, "「by no means」は「決して〜ない」という強い否定を表す表現である。", True, "その通り。not ... at all と同様の意味で用いられる。"),
        tf(u, 3, "「be particular about 〜」は「〜についてまったく無関心である」という意味である。", False, "誤り。be particular about 〜 は「〜について好みがうるさい・こだわりが強い」という意味。"),
        tf(u, 3, "「owe A to B」は「AはBのおかげである（Bに負っている）」という意味である。", True, "その通り。We owe a great deal to modern medicine. のように使う。"),
        tf(u, 3, "「look up to 〜」は「〜を見下す・軽蔑する」という意味である。", False, "誤り。look up to 〜 は「〜を尊敬する」。見下すは look down on 〜 である。"),
    ]
    return items


def _build_u2() -> list[dict]:
    """eigo_c1-u2（Lesson 4-6: 文化・環境・健康・科学・社会の身近なトピック、紛らわしい語法・群前置詞・実用読解）266問。
    目標内訳: d1=91, d2=84, d3=91 / 選択=156, 記述=55, ○×=55 (○=27, ×=28)
    """
    u = "eigo_c1-u2"
    items: list[dict] = [
        # --- 選択 d1 (51問) ---
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe should (   ) plastic bottles instead of throwing them into regular trash.", "recycle", ("waste", "pollute", "damage"), "recycle は「〜をリサイクルする・再資源化する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nEating plenty of vegetables is good for your (   ).", "health", ("wealth", "truth", "noise"), "be good for one's health で「健康に良い」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe festival is held every October to celebrate the autumn (   ).", "harvest", ("traffic", "climate", "disease"), "autumn harvest で「秋の収穫」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your hands thoroughly with soap before meals.", "wash", ("touch", "catch", "shake"), "wash one's hands with soap で「石けんで手を洗う」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nSolar panels can generate clean (   ) from sunlight.", "electricity", ("garbage", "furniture", "plastic"), "generate electricity で「電気を発電する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIn Japan, bowing is a traditional way to (   ) someone politely.", "greet", ("ignore", "blame", "punish"), "greet は「〜に挨拶する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nToo much sugar in your diet can cause tooth (   ).", "decay", ("growth", "energy", "exercise"), "tooth decay で「虫歯」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe must (   ) water by turning off the tap while brushing our teeth.", "save", ("pour", "spill", "waste"), "save water で「節水する・水を節約する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMany tourists visit Nara to see its ancient temples and (   ) deer.", "wild", ("plastic", "electric", "modern"), "wild deer で「野生のシカ」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nA balanced (   ) and enough sleep help teenagers grow stronger.", "diet", ("weight", "fever", "cough"), "a balanced diet で「バランスの取れた食事」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe internet has changed the way people (   ) with friends around the world.", "communicate", ("compete", "escape", "hesitate"), "communicate with 〜 で「〜と意思疎通する・連絡を取り合う」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nVolunteers planted hundreds of young trees in the local (   ).", "forest", ("desert", "ocean", "factory"), "plant trees in the forest で「森に木を植える」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt is dangerous to walk on the street while looking at a smartphone (   ).", "screen", ("wheel", "bridge", "roof"), "smartphone screen で「スマートフォンの画面」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPeople in that village still follow the old (   ) of making rice cakes at New Year.", "custom", ("alarm", "traffic", "danger"), "follow a custom で「習慣・しきたりに従う」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nFresh air and sunlight are (   ) for green plants to grow.", "essential", ("harmful", "useless", "careless"), "be essential for 〜 で「〜にとって不可欠である」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease put empty cans into the recycling (   ) next to the vending machine.", "bin", ("desk", "drawer", "envelope"), "recycling bin で「リサイクル用のゴミ箱」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe cherry blossoms attract thousands of (   ) to the park every spring.", "visitors", ("patients", "inventors", "drivers"), "attract visitors で「観光客・来訪者をひきつける」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWearing a (   ) helps prevent the spread of viruses in crowded trains.", "mask", ("belt", "glove", "helmet"), "wear a mask で「マスクを着用する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nBicycles are an eco-friendly means of (   ) for short trips.", "transportation", ("education", "celebration", "decoration"), "means of transportation で「交通手段」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe museum holds a special (   ) of traditional Japanese pottery this month.", "exhibition", ("experiment", "invitation", "expression"), "hold an exhibition で「展覧会を開く」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI was very (   ) about the history of the Silk Road after watching the documentary.", "interested", ("interesting", "bored", "boring"), "人が主語で「興味がある」ときは過去分詞形の interested を使う（be interested in/about）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe lecture on space exploration was so (   ) that nobody looked at the clock.", "exciting", ("excited", "tired", "tiring"), "主語が The lecture（物事）で「わくわくさせるような」なので現在分詞形の exciting を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCan you (   ) me your bicycle for an hour? Mine has a flat tire.", "lend", ("borrow", "rent", "keep"), "lend + 人 + 物 で「人に物を貸す」。borrow は「借りる」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCould you (   ) these books to the library on your way home?", "take", ("bring", "fetch", "stay"), "話し手のいる場所から離れた場所（図書館）へ持っていくときは take を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) carefully to the safety instructions before the flight.", "listen", ("hear", "sound", "watch"), "listen to 〜 で「注意して〜に耳を傾ける」。hear は意識せず自然に聞こえること。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nLook at the dark sky! A heavy rainstorm is (   ) soon.", "coming", ("going", "bringing", "taking"), "話し手のいる場所へ近づいてくる動きには come を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe sun (   ) in the east and sets in the west.", "rises", ("raises", "lifts", "climbs"), "自動詞 rise「昇る」を使う。raise は「〜を上げる」の他動詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe felt (   ) after moving to a city where she knew nobody.", "lonely", ("alone", "single", "only"), "lonely は「孤独で寂しい（感情）」、alone は「一人で（状態）」を表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe works (   ) every day to achieve his goal of becoming a nurse.", "hard", ("hardly", "nearly", "mostly"), "work hard で「一生懸命働く」。hardly は「ほとんど〜ない」という否定の副詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy grandfather is still (   ) and enjoys gardening at eighty-five.", "alive", ("live", "living", "lively"), "叙述用法（補語の位置）で「生きている」を表すのは alive（live/living は通常名詞の前に置く）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHave you visited the new science center (   )?", "lately", ("late", "later", "latest"), "lately は「最近」（= recently）を表す副詞で、現在完了形とよく共起する。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nWe arrived at the theater ten minutes (   ) schedule.", "ahead of", ("in charge of", "in need of", "in memory of"), "ahead of schedule で「予定より早く」。behind schedule は「予定より遅れて」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nThe elevator is (   ) order, so please use the stairs.", "out of", ("in of", "on of", "at of"), "out of order で「故障して（動かない）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nEveryone in the room was (   ) by the magician's final trick.", "amazed", ("amazing", "confused", "confusing"), "人が「驚いた」なので amazed。文脈上マジックへの驚きを表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe children were fast (   ) in their beds by nine o'clock.", "asleep", ("sleepy", "sleeping", "slept"), "be fast asleep で「ぐっすり眠っている」。sleepy は「眠い」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nOur class collected used clothes for people in (   ) after the earthquake.", "need", ("order", "public", "vain"), "people in need で「困窮している人々・支援を必要としている人々」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI bought this reusable shopping bag (   ) my own expense.", "at", ("in", "on", "for"), "at one's own expense で「自費で・自己負担で」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe spoke (   ) English and Spanish during the international camp.", "both", ("either", "neither", "each"), "both A and B で「AとBの両方」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease keep this medicine out of (   ) of small children.", "reach", ("touch", "sight", "hand"), "out of reach of 〜 で「〜の手の届かないところに」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe train was full, so I had to (   ) all the way to Nagoya.", "stand", ("seat", "lay", "lie"), "電車が満員だったので「立っていなければならなかった」→ stand。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe planted flowers in (   ) of our school's fiftieth anniversary.", "honor", ("favor", "search", "charge"), "in honor of 〜 で「〜を祝して・記念して・敬意を表して」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThis guidebook gives (   ) tips on staying safe during typhoons.", "helpful", ("careless", "useless", "harmful"), "helpful tips で「役立つ助言・ヒント」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMore people are choosing electric cars to cut air (   ).", "pollution", ("population", "solution", "collection"), "air pollution で「大気汚染」。population（人口）との混同に注意。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nA smartphone can be a useful (   ) for learning foreign languages.", "tool", ("rule", "fuel", "fool"), "a useful tool for -ing で「〜するための便利な道具」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nPlease throw empty plastic wraps into the (   ) marked \"Burnable\".", "bin", ("pan", "pin", "pen"), "ゴミ箱を表す bin（burnable waste bin など）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nDoctors say drinking enough water keeps your skin (   ).", "healthy", ("wealthy", "noisy", "dirty"), "keep + O + 形容詞 で「Oを〜の状態に保つ」。healthy（健康な）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe team won the regional match (   ) the hard work of every member.", "thanks to", ("instead of", "except for", "apart from"), "thanks to 〜 で「〜のおかげで」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe had a long (   ) about how to save energy at school.", "discussion", ("decision", "direction", "discovery"), "have a discussion about 〜 で「〜について話し合いをする」。"),
        mc(u, 1, "次の案内文の内容として正しいものはどれか。\n\"Green Park Zoo: Free admission for children under 6. Adults: 800 yen. High school students: 400 yen (school ID required).\"", "高校生は生徒手帳などの学生証があれば400円で入園できる", ("6歳未満の子どもは400円かかる", "高校生は学生証がなくても無料で入園できる", "大人の入園料は500円である"), "High school students: 400 yen (school ID required) と明記されている。"),
        mc(u, 1, "次の健康アドバイスの英文から読み取れる正しい内容はどれか。\n\"To sleep well at night, avoid drinking coffee after 4:00 p.m. and keep your bedroom dark and cool.\"", "午後4時以降のコーヒーを避けるとよい睡眠につながる", ("寝る直前に熱いコーヒーを飲むことが勧められている", "寝室は明るく暖かく保つべきである", "睡眠の質とカフェインには関係がない"), "avoid drinking coffee after 4:00 p.m. と述べられている。"),
        mc(u, 1, "次のイベント告知の内容と一致するものはどれか。\n\"Beach Cleanup Day: Meet at Sunrise Pier at 8:00 a.m. Gloves and trash bags will be provided. Bring your own water bottle.\"", "参加者は自分の水筒を持参する必要がある", ("手袋とゴミ袋は各自で買って持ってくる必要がある", "集合時刻は午後8時である", "集合場所は市役所前である"), "Bring your own water bottle.（自分の水筒を持参すること）と案内されている。"),

        # --- 選択 d2 (52問) ---
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nLack of sleep can negatively (   ) your concentration in class.", "affect", ("effect", "effort", "afford"), "他動詞 affect で「〜に影響を及ぼす」。effect は主に名詞「影響・効果」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBuying a monthly train pass is more (   ) than paying for single tickets every day.", "economical", ("economic", "expensive", "electric"), "economical は「経済的な・節約になる」、economic は「経済の・経済学上の」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nKyoto is famous for its many (   ) temples built hundreds of years ago.", "historic", ("historical", "electric", "sensible"), "historic は「歴史的に重要な・由緒ある」、historical は「歴史上の・歴史に関する（事実・研究など）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt was very (   ) of her to check the weather forecast before climbing the mountain.", "sensible", ("sensitive", "careless", "nervous"), "sensible は「賢明な・分別のある」。sensitive は「敏感な・繊細な」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMy eyes are very (   ) to bright sunlight, so I always wear sunglasses.", "sensitive", ("sensible", "generous", "typical"), "be sensitive to 〜 で「〜に敏感である」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe professor's advice was (   ) to my research; I could not have finished without it.", "invaluable", ("valueless", "worthless", "helpless"), "invaluable は「非常に価値のある・計り知れないほど貴重な」（否定語ではなく強意の in-）。valueless/worthless は「無価値な」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) all students in the science class passed the safety quiz.", "Almost", ("Most", "Mostly", "Near"), "all の直前を修飾して「ほとんどすべての」を作るのは副詞 Almost（Almost all + 名詞 / Most + 名詞）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe participants were (   ) high school students from neighboring towns.", "mostly", ("almost", "most", "nearly"), "mostly は「主に・大部分は」を表す副詞。be動詞の後ろなどで使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nDr. Hayashi is (   ) respected for her work on renewable solar cells.", "highly", ("high", "tall", "deep"), "highly respected で「高く尊敬されている」。程度を表す副詞は highly。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease examine the contract (   ) before signing your name.", "closely", ("close", "nearly", "hardly"), "closely は「注意深く・綿密に」を表す副詞。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nA thief (   ) the tourists' backpacks while they were taking pictures.", "stole", ("robbed", "took place", "cheated"), "steal + 物（盗まれた物）の形をとる。rob は rob + 人/場所 + of 物。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe conference will (   ) place in Osaka next November.", "take", ("make", "hold", "open"), "take place で「開催される・行われる」（自動詞的表現なので受動態にしない）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe was so tired that he (   ) down on the sofa and fell asleep immediately.", "lay", ("laid", "lied", "seated"), "自動詞 lie（横になる）の過去形は lay（lie - lay - lain）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) herself near the window to enjoy the view of the garden.", "seated", ("sat", "lay", "stood"), "seat は他動詞「〜を座らせる」なので seat oneself で「座る」（= sit）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOur school banned plastic straws in (   ) to students' suggestions.", "response", ("charge", "search", "favor"), "in response to 〜 で「〜に応えて・対応して」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWith (   ) to your question about the schedule, please check page three.", "regard", ("opinion", "purpose", "interest"), "with regard to 〜 で「〜に関して」（= regarding）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\n(   ) from English, she also speaks Korean and German fluently.", "Apart", ("Except", "Without", "Instead"), "Apart from 〜 で「〜は別として・〜に加えて（だけでなく）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe museum is open every day (   ) Mondays and national holidays.", "except", ("besides", "in addition", "as well as"), "except 〜 で「〜を除いて」。besides は「〜に加えて」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMany marine animals suffer (   ) plastic waste floating in the ocean.", "from", ("with", "by", "of"), "suffer from 〜 で「（病気・被害など）に苦しむ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe speaker tried to (   ) the audience to support local farmers.", "persuade", ("insist", "suggest", "explain"), "persuade + 人 + to V で「人を説得してVさせる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOur neighborhood is (   ) up a community garden near the station.", "setting", ("putting", "making", "bringing"), "set up 〜 で「〜を設立する・設営する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe gave a (   ) explanation of how the recycling system works.", "detailed", ("empty", "narrow", "careless"), "a detailed explanation で「詳細な説明」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nReading newspapers helps broaden your (   ) on world events.", "perspective", ("furniture", "temperature", "entrance"), "broaden one's perspective で「視野・見方を広げる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe festival brings local people together and strengthens community (   ).", "bonds", ("borders", "burdens", "barriers"), "strengthen community bonds で「地域の絆を強める」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nScientists are searching for a new (   ) of clean energy.", "source", ("course", "force", "sauce"), "a source of energy で「エネルギー源」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThis traditional craft has been (   ) down from generation to generation.", "passed", ("turned", "brought", "put"), "pass down 〜 で「〜を後世に伝える・受け継ぐ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe decided to (   ) in an online workshop on graphic design.", "enroll", ("attend", "join", "enter"), "enroll in 〜 で「（講座・学校など）に登録する・入学する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe weather in this coastal city is quite (   ) all year round.", "mild", ("wild", "fierce", "bitter"), "mild weather / climate で「温暖で穏やかな気候」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) your trash before leaving the picnic area.", "sort", ("pour", "spill", "melt"), "sort trash / waste で「ゴミを分別する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe new bicycle lane was built for the (   ) of commuters.", "safety", ("danger", "trouble", "excuse"), "for the safety of 〜 で「〜の安全のために」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou can (   ) your carbon footprint by walking or cycling short distances.", "shrink", ("enlarge", "expand", "spread"), "shrink は「（サイズ・量など）を縮小する・減らす」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe documentary raised public (   ) of ocean plastic pollution.", "awareness", ("darkness", "laziness", "loneliness"), "raise public awareness of 〜 で「〜に対する人々の意識を高める」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMany old houses in this district have been carefully (   ).", "restored", ("destroyed", "abandoned", "ignored"), "restore は「〜を修復する・復元する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThis smartphone app helps users (   ) their daily water intake.", "track", ("trick", "trap", "treat"), "track は「〜を記録する・追跡する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe was (   ) with joy when she received the acceptance letter.", "filled", ("full", "fell", "felt"), "be filled with joy で「喜びで満たされる」。full は of を伴う（be full of）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe should respect cultural (   ) when visiting foreign countries.", "differences", ("difficulties", "diseases", "disasters"), "cultural differences で「文化的な違い」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe town offers free language classes to help newcomers (   ) in.", "fit", ("hit", "sit", "set"), "fit in で「（新しい環境や集団に）なじむ・溶け込む」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nRegular sleep is (   ) to memory and learning.", "vital", ("trivial", "fatal", "hostile"), "be vital to 〜 で「〜にとって極めて重要である」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe gave a brief (   ) of the article to the rest of the group.", "summary", ("scenery", "salary", "mystery"), "give a summary of 〜 で「〜の要約をする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe museum prohibits visitors from touching the fragile (   ).", "exhibits", ("habits", "profits", "rabbits"), "exhibits は「展示品」。fragile（壊れやすい）とよく共起する。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt takes patience to (   ) a vegetable garden from scratch.", "cultivate", ("pollute", "consume", "abolish"), "cultivate は「（土地を）耕す・（作物や能力を）育てる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe city plans to (   ) the old train station into a public library.", "transform", ("transfer", "translate", "transport"), "transform A into B で「AをBに変える・改造する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nGood leaders listen to different opinions before making a (   ).", "judgment", ("punishment", "movement", "instrument"), "make a judgment で「判断を下す」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOnline courses make education more (   ) to people in remote islands.", "accessible", ("invisible", "impossible", "responsible"), "be accessible to 〜 で「〜にとって利用しやすい・手に入りやすい」。"),
        mc(u, 2, "次の短文の内容と一致するものはどれか。\n\"A recent school survey shows that 70% of students bring their own reusable bottles. Those who do say they save money and produce less plastic trash.\"", "マイボトルを持参する生徒は節約とゴミ削減を実感している", ("生徒の30%しかマイボトルを持ってきていないわけではないが、大多数は反対している", "マイボトルを使うとプラスチックゴミが増える", "調査ではすべての生徒が水筒を買ったと答えた"), "70%が持参し、save money and produce less plastic trash（お金を節約できプラスチックゴミを減らせる）と述べている。"),
        mc(u, 2, "次の実用ガイドの内容として正しいものはどれか。\n\"How to Use the Campus Study Pods: Reserve a pod online up to 3 days ahead. Each session lasts 90 minutes. Food is not allowed inside, though drinks with lids are fine.\"", "ふた付きの飲み物なら学習ポッド内に持ち込める", ("予約は利用日の1か月前からできる", "1回の利用時間は3時間である", "食べ物もふたがあれば持ち込み可能である"), "Food is not allowed inside, though drinks with lids are fine.（食べ物は不可だが、ふた付きの飲み物は可）と記載されている。"),
        mc(u, 2, "次の文化紹介文から読み取れる正しい内容はどれか。\n\"In Sweden, 'fika' is more than just drinking coffee. It is a daily pause to slow down, enjoy a pastry, and talk with coworkers or friends.\"", "スウェーデンのフィーカは、飲食だけでなく会話や休息を大切にする習慣である", ("フィーカはコーヒーを急いで飲むための朝の儀式である", "フィーカでは人と話すことが禁止されている", "フィーカは年に一度の祝日だけに行われる"), "a daily pause to slow down, enjoy a pastry, and talk with coworkers or friends と説明されている。"),
        mc(u, 2, "次の短い科学ニュースの内容に合うものはどれか。\n\"Researchers found that urban trees not only provide shade but also lower street temperatures by up to 2 degrees Celsius during heat waves.\"", "都市の街路樹は日陰を作るだけでなく猛暑時の気温も下げる", ("都市の木は暑さを悪化させる原因になる", "木を植えても通りの気温には変化がない", "猛暑の日に街路樹は2度以上気温を上げる"), "provide shade（日陰を作る）だけでなく lower street temperatures by up to 2 degrees Celsius（通りの気温を最大2度下げる）と述べている。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe had a positive (   ) toward learning from her mistakes.", "attitude", ("altitude", "gratitude", "multitude"), "have a positive attitude toward 〜 で「〜に対して前向きな姿勢を持つ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe two recipes are quite (   ), though one uses honey instead of sugar.", "similar", ("familiar", "regular", "popular"), "be similar で「似ている」。familiar は「よく知っている・親しい」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe guide pointed (   ) several rare birds nesting in the tall trees.", "out", ("at", "to", "for"), "point out 〜 で「〜を指摘する・指し示す」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBefore buying new clothes, ask yourself whether you truly (   ) them.", "need", ("lack of", "want to", "hope"), "need は他動詞で直接目的語をとる。lack of は名詞句、want to は後ろに動詞が来る。"),

        # --- 選択 d3 (53問) ---
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nExcessive screen time before bed can (   ) with deep sleep.", "interfere", ("interact", "interpret", "interrupt"), "interfere with 〜 で「〜の邪魔をする・妨げる」。interrupt は他動詞で with をとらない。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nMany countries are working together to (   ) the effects of climate change.", "mitigate", ("irritate", "imitate", "hesitate"), "mitigate は「（被害や苦痛など）を和らげる・軽減する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe museum's audio guide is available in five languages, (   ) visitors from abroad.", "accommodating", ("accusing", "accompanying", "achieving"), "accommodate は「（要望や多様な人々）に対応する・配慮する・収容する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nPublic parks serve as vital green spaces, (   ) improving mental well-being.", "thereby", ("otherwise", "nevertheless", "meanwhile"), "thereby -ing で「それによって〜する」という結果の結びつきを表す副詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nDespite initial skepticism, the community recycling program soon (   ) on.", "caught", ("carried", "kept", "held"), "catch on で「（流行・アイデアなどが）定着する・人気を得る・理解される」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe coach's encouraging words (   ) the team's confidence before the final.", "boosted", ("boasted", "blocked", "borrowed"), "boost は「（自信・士気・売上など）を高める・押し上げる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nLocal shops are struggling to stay open in the (   ) of rising energy costs.", "face", ("hand", "eye", "foot"), "in the face of 〜 で「（困難・危機など）に直面して・にもかかわらず」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe town turned an abandoned railway into a scenic walking path—a win-win (   ) for residents and tourists.", "outcome", ("outbreak", "outline", "outlook"), "outcome は「結果・成果」。a win-win outcome で「双方に利益のある結果」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe is deeply (   ) to preserving traditional weaving techniques in her hometown.", "committed", ("submitted", "permitted", "admitted"), "be committed to -ing/名詞 で「〜に献身している・真剣に取り組んでいる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nScientists warn that rising ocean temperatures could (   ) coral reefs.", "endanger", ("enlarge", "enable", "enforce"), "endanger は「〜を危険にさらす」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nA balanced media diet helps readers tell reliable facts (   ) misleading rumors.", "apart", ("away", "off", "out"), "tell A apart from B（または tell A from B）で「AとBを見分ける・区別する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new bicycle-friendly streets have (   ) a noticeable drop in morning traffic jams.", "yielded", ("yelled", "yearned", "yawned"), "yield は「（結果・利益・収穫など）をもたらす・生み出す」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIt is unwise to (   ) the importance of preventive healthcare.", "overlook", ("overcome", "overtake", "overhear"), "overlook は「〜を見落とす・軽視する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nGood communication requires not just speaking clearly, but listening (   ).", "attentively", ("reluctantly", "randomly", "scarcely"), "listen attentively で「注意深く耳を傾ける」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe exhibit traces how everyday tools have (   ) over the past century.", "evolved", ("involved", "resolved", "revolved"), "evolve は「進化する・徐々に発展する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWhen traveling abroad, small gestures can sometimes be (   ) differently.", "interpreted", ("interrupted", "introduced", "invented"), "be interpreted differently で「異なって解釈される」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe organization aims to bridge the (   ) between rural clinics and city hospitals.", "gap", ("cap", "lap", "tap"), "bridge the gap between A and B で「AとBの間の隔たり・格差を埋める」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe author gives several concrete examples to (   ) her theory.", "illustrate", ("eliminate", "imitate", "hesitate"), "illustrate は「（例や図を用いて）〜を分かりやすく説明する・例証する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nA sudden cold snap can be (   ) to young fruit trees in early spring.", "detrimental", ("beneficial", "grateful", "faithful"), "be detrimental to 〜 で「〜に有害である・悪影響を及ぼす」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe need a (   ) plan rather than a temporary fix for the parking problem.", "long-term", ("short-lived", "part-time", "well-known"), "rather than a temporary fix（一時的な対処ではなく）との対比から long-term（長期的な）が適切。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe festival features local dishes made from (   ) grown vegetables.", "locally", ("globally", "rarely", "barely"), "locally grown vegetables で「地元で栽培された野菜」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe took great (   ) to make sure every guest felt welcome at the event.", "pains", ("gains", "trains", "chains"), "take pains to V で「労を惜しまずVする・骨を折ってVする」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe village survived the severe drought thanks to its (   ) irrigation system.", "ingenious", ("generous", "dangerous", "mysterious"), "ingenious は「独創的な・巧妙な」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nMany young artists draw (   ) from traditional folk patterns.", "inspiration", ("perspiration", "hesitation", "restriction"), "draw inspiration from 〜 で「〜から着想（インスピレーション）を得る」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe researchers noticed a strong (   ) between walking daily and lower stress.", "correlation", ("collection", "correction", "celebration"), "a correlation between A and B で「AとBの相関関係」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTo keep food fresh longer, store leafy greens in a (   ) container.", "sealed", ("melted", "broken", "leaked"), "a sealed container で「密閉容器」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe guide warned hikers not to (   ) off the marked trail in the fog.", "stray", ("stay", "spray", "sway"), "stray off the trail で「道から外れる・迷う」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nPublic libraries play an indispensable (   ) in lifelong learning.", "role", ("rule", "goal", "soul"), "play an indispensable role in 〜 で「〜において不可欠な役割を果たす」。"),
        mc(u, 3, "次の英文の意味に最も近い言い換えはどれか。\n\"People often take clean tap water for granted until a water pipe breaks.\"", "People rarely appreciate clean tap water until they suddenly lose access to it.", ("People always complain about the taste of clean tap water.", "People prefer buying bottled water even when tap water is available.", "People repair broken water pipes before using tap water."), "take A for granted（Aを当然のことと思う）は、失うまでありがたみに気づかない（rarely appreciate ... until ...）と言い換えられる。"),
        mc(u, 3, "次の英文の意味に最も近い言い換えはどれか。\n\"Far from solving the issue, the new fee only made traffic congestion worse.\"", "Instead of fixing the problem, the new fee increased traffic jams.", ("The new fee completely eliminated traffic congestion in the city.", "The new fee helped solve the traffic problem faster than expected.", "Drivers supported the new fee because it reduced traffic jams."), "Far from -ing（〜するどころか）＝ Instead of -ing / did the opposite。"),
        mc(u, 3, "次の英文における \"address\" の意味として最も適切なものはどれか。\n\"The city council promised to address the shortage of childcare centers next year.\"", "（問題などに）取り組む・対処する", ("住所を書き記す", "手紙を郵送する", "名前を呼びかける"), "address a shortage / problem で「不足・問題に取り組む・対処する」。"),
        mc(u, 3, "次の英文における \"ground\" の意味として最も適切なものはどれか。\n\"There are strong scientific grounds for reducing single-use plastics.\"", "根拠・理由", ("地面・運動場", "コーヒーの出し殻", "電気の接地"), "scientific grounds for 〜 で「〜するための科学的根拠」。"),
        mc(u, 3, "次の英文における \"run\" の意味として最も適切なものはどれか。\n\"Solar-powered streetlights can run all night even on cloudy days.\"", "作動する・稼働する", ("走る・駆け抜ける", "立候補する", "経営する"), "機械やシステムが主語の run は「動く・作動する・稼働する」。"),
        mc(u, 3, "次の英文における \"bridge\" の意味として最も適切なものはどれか。\n\"Community festivals help bridge the generation gap in small towns.\"", "（隔たりなどを）埋める・橋渡しする", ("川に橋を架ける", "橋の上を渡る", "トランプのゲームをする"), "bridge the generation gap で「世代間のギャップを埋める」。"),
        mc(u, 3, "次の短文読解を読んで、最も適切な結論を選べ。\n\"When a town replaced bright white streetlights with warmer amber LEDs, residents slept better and night-flying insects returned. Importantly, crime rates did not rise at all.\"", "暖色系LEDへの交換は睡眠と生態系を改善し、治安も悪化させなかった", ("明るい白色灯をやめたことで町全体の犯罪が急増した", "暖色系LEDは昆虫を減らすために導入された", "住民は新しい街灯が暗すぎて眠れなくなった"), "slept better（睡眠改善）、insects returned（昆虫が戻った）、crime rates did not rise（犯罪率は上がらなかった）の3点が述べられている。"),
        mc(u, 3, "次の短文読解から読み取れる筆者の主張はどれか。\n\"Learning a second language does more than help you order food abroad. Studies suggest bilingual speakers often switch between tasks more flexibly, as their brains regularly manage two systems.\"", "第二言語の学習は旅行での実用面だけでなく柔軟な思考力の向上にも役立つ", ("第二言語を学ぶ唯一の目的は海外旅行で食べ物を注文することである", "バイリンガルの人は二つの言語のせいで作業の切り替えが苦手になる", "外国語を話すと脳が混乱して集中力が低下する"), "does more than ...（〜以上の効果がある）に続き、task switching の柔軟性を挙げている。"),
        mc(u, 3, "次の短文読解の内容と一致するものはどれか。\n\"Although vertical farms use LEDs instead of sunlight, they require up to 95% less water than open-field farms because water is recycled inside closed rooms.\"", "垂直農場は閉鎖空間で水を循環させるため露天農場より大幅に節水できる", ("垂直農場は太陽光のみを使うためLED照明をまったく使わない", "垂直農場は通常の畑の95倍の水を必要とする", "閉鎖空間では水を再利用できないためコストが高くなる"), "require up to 95% less water than open-field farms because water is recycled と述べられている。"),
        mc(u, 3, "次の短文読解において、\"it\" が指す内容として最も適切なものはどれか。\n\"Many cities now lend umbrellas at subway stations for free. However, the program works only if borrowers return them quickly. Without such cooperation, it soon runs out of stock.\"", "地下鉄の駅で傘を無料で貸し出すプログラム", ("雨の日に地下鉄に乗る乗客", "駅に置いてある自動販売機", "傘を返却せずに持ち帰る習慣"), "the program が主語として直前の文にあり、次の文の it がそのプログラムを受けている。"),
        mc(u, 3, "次の短文読解から推測できる正しい内容はどれか。\n\"In our town, the average age of volunteer firefighters has risen to 52. To attract younger members, the department started offering weekend-only training sessions.\"", "平日の訓練が若い世代の参加の障壁になっていた可能性がある", ("消防団員の平均年齢を下げるために52歳以上の人を全員解雇した", "週末限定の訓練を始めてから平均年齢が60歳を超えた", "若い世代は消防活動にまったく興味がないと断定されている"), "若い世代を呼び込むために週末限定の訓練を開始したことから、平日参加の難しさが背景にあると推測できる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe old theater was saved from demolition (   ) the efforts of local citizens.", "owing to", ("regardless of", "contrary to", "in spite of"), "owing to 〜 で「〜のおかげで・〜のために」（= due to / thanks to）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe kept a small notebook handy (   ) she thought of a good phrase.", "in case", ("even though", "as though", "now that"), "in case S + V で「〜するといけないから・〜の場合に備えて」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe more plastic we reuse, the (   ) waste ends up in landfills.", "less", ("fewer", "little", "least"), "waste は不可算名詞なので「より少ない」は less を使う（fewer は可算複数名詞用）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe must act now; (   ), future generations will pay the price.", "otherwise", ("furthermore", "therefore", "meanwhile"), "otherwise は「さもなければ」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThis cloth is (   ) from recycled ocean plastics collected by volunteers.", "made", ("done", "built", "formed"), "be made from 〜 で「〜（見た目からわからない原料）から作られている」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe museum offers audio guides free of (   ) to all ticket holders.", "charge", ("price", "cost", "fare"), "free of charge で「無料で」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nYou should check the expiration (   ) before drinking that milk.", "date", ("time", "term", "span"), "expiration date で「消費期限・賞味期限・有効期限」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nRegular stretching can help prevent muscle (   ) during sports.", "injuries", ("inventions", "inspections", "instructions"), "prevent muscle injuries で「筋肉のけがを防ぐ」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe new train station has elevators for passengers with heavy (   ).", "luggage", ("luggages", "baggages", "packings"), "luggage / baggage は不可算名詞なので複数形にしない。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThis charity relies heavily on public (   ) to fund school lunches.", "donations", ("decorations", "destinations", "directions"), "public donations で「市民からの寄付」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nA sudden power outage left the entire neighborhood in total (   ).", "darkness", ("brightness", "awareness", "kindness"), "in total darkness で「真っ暗闇の中で」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe can (   ) both time and paper by submitting assignments online.", "conserve", ("observe", "deserve", "reserve"), "conserve は「（資源やエネルギー・時間）を節約する・保護する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe speaker used clear charts to back (   ) her argument about solar power.", "up", ("down", "out", "off"), "back up 〜 で「〜を裏付ける・支援する」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nEating locally produced food helps reduce the energy used to (   ) goods.", "transport", ("translate", "transfer", "transform"), "transport goods で「商品を輸送する」。"),

        # --- 記述 (55問: d1=20, d2=15, d3=20) ---
        # 記述 d1 (20問)
        wr(u, 1, "「（資源や自然）を守る・保護する」を意味する p で始まる英語の動詞（原形）を答えよ。", "protect", "protect は「〜を保護する・守る」。"),
        wr(u, 1, "「再利用する・リサイクルする」を意味する r で始まる英語の動詞（原形）を答えよ。", "recycle", "recycle は「〜を再資源化する・リサイクルする」。"),
        wr(u, 1, "「健康」を意味する h で始まる英語の名詞を答えよ。", "health", "health は「健康」。形容詞は healthy。"),
        wr(u, 1, "「エネルギー」を意味する e で始まる英語の名詞を答えよ。", "energy", "energy は「エネルギー・活力」。"),
        wr(u, 1, "「交通（量）」を意味する t で始まる不可算名詞を答えよ。", "traffic", "traffic は「交通・交通量」。不可算名詞である。"),
        wr(u, 1, "「伝統的な」を意味する t で始まる英語の形容詞を答えよ。", "traditional", "traditional は「伝統的な」。名詞は tradition。"),
        wr(u, 1, "「自然の・天然の」を意味する n で始まる英語の形容詞を答えよ。", "natural", "natural は「自然の・天然の」。対義語は artificial。"),
        wr(u, 1, "「電気」を意味する e で始まる英語の名詞を答えよ。", "electricity", "electricity は「電気」。形容詞は electric / electrical。"),
        wr(u, 1, "「社会」を意味する s で始まる英語の名詞を答えよ。", "society", "society は「社会・協会」。形容詞は social。"),
        wr(u, 1, "「天気・天候」を意味する w で始まる不可算名詞を答えよ。", "weather", "weather は「天気」を表す不可算名詞（a weather とはしない）。"),
        wr(u, 1, "「（ゴミ・時間など）を無駄にする」を意味する w で始まる英語の動詞（原形）を答えよ。", "waste", "waste は「〜を浪費する・無駄にする」（名詞で「廃棄物・ゴミ」）。"),
        wr(u, 1, "「地球・惑星」を意味する p で始まる英語の名詞（単数形）を答えよ。", "planet", "planet は「惑星・地球（the planet）」。"),
        wr(u, 1, "「地元の・地域の」を意味する l で始まる英語の形容詞を答えよ。", "local", "local は「地元の・地域の」。local food（地元の食べ物）など。"),
        wr(u, 1, "「気温・温度」を意味する t で始まる英語の名詞を答えよ。", "temperature", "temperature は「温度・気温・体温」。"),
        wr(u, 1, "「（電車・バスなどの）乗客」を意味する p で始まる英語の名詞（単数形）を答えよ。", "passenger", "passenger は「乗客」。"),
        wr(u, 1, "「〜を節約する・救う」を意味する s で始まる英語の動詞（原形）を答えよ。", "save", "save は「〜を節約する・貯める・救う」。"),
        wr(u, 1, "「（食事の）栄養バランス」などで使う「食事・食生活」を意味する d で始まる4文字の名詞を答えよ。", "diet", "diet は「普段の食事・食生活」。"),
        wr(u, 1, "「博物館・美術館」を意味する m で始まる英語の名詞（単数形）を答えよ。", "museum", "museum は「博物館・美術館」。"),
        wr(u, 1, "「科学者」を意味する s で始まる英語の名詞（単数形）を答えよ。", "scientist", "scientist は「科学者」。"),
        wr(u, 1, "「（町や国の）人口」を意味する p で始まる英語の名詞を答えよ。", "population", "population は「人口」。pollution（汚染）と区別する。"),

        # 記述 d2 (15問)
        wr(u, 2, "「大気汚染」などで使う「汚染・公害」を意味する p で始まる英語の名詞を答えよ。", "pollution", "pollution は「汚染・公害」。動詞は pollute。"),
        wr(u, 2, "「（悪影響などを）及ぼす」を意味する他動詞になるよう、空所に a で始まる動詞（原形）1語を入れよ。\nLack of water can severely (   ) farm crops.", "affect", "affect は「〜に影響を与える」を表す他動詞。"),
        wr(u, 2, "「〜を除く」を意味する前置詞になるよう、空所に e で始まる1語を入れよ。\nThe park is open daily (   ) on Tuesdays.", "except", "except 〜 で「〜を除いて」。"),
        wr(u, 2, "「〜に加えて」を意味する前置詞になるよう、空所に b で始まる1語を入れよ。\n(   ) painting, she enjoys playing the guitar.", "Besides", "Besides 〜 で「〜に加えて」。文頭なので大文字 Besides。"),
        wr(u, 2, "「故障して」を表す表現になるよう、空所に o で始まる名詞1語を入れよ。\nThe ticket machine is out of (   ), so please buy a ticket at the counter.", "order", "out of order で「故障して」。"),
        wr(u, 2, "「無料で」を表す3語の表現になるよう、空所に c で始まる名詞1語を入れよ。\nMuseum entry is free of (   ) for children under twelve.", "charge", "free of charge で「無料で」。"),
        wr(u, 2, "「（困難や病気）に苦しむ」を表す表現になるよう、空所に s で始まる動詞（原形）1語を入れよ。\nMany office workers (   ) from back pain due to sitting too long.", "suffer", "suffer from 〜 で「〜に苦しむ」。"),
        wr(u, 2, "「ほとんど〜ない」を表す否定の副詞になるよう、空所に h で始まる1語を入れよ。\nIt was so foggy that I could (   ) see the road ahead.", "hardly", "hardly は「ほとんど〜ない」（否定語）。", ["scarcely", "barely"]),
        wr(u, 2, "「（調査や実験）を実施する」を表す動詞になるよう、空所に c で始まる動詞（原形）1語を入れよ。\nOur science club will (   ) a survey on plastic bottle use.", "conduct", "conduct a survey で「調査を実施する」。", ["carry out"]),
        wr(u, 2, "「〜の意識・認識」を意味する a で始まる英語の名詞を答えよ。", "awareness", "awareness は「意識・自覚・認識」（形容詞 aware に対応）。"),
        wr(u, 2, "「節約になる・経済的な」を意味する e で始まる形容詞になるよう、空所に1語入れよ。\nLED bulbs are very (   ) because they use far less power.", "economical", "economical は「経済的な・節約になる」。"),
        wr(u, 2, "「非常に貴重な・計り知れない価値がある」を意味する i で始まる英語の形容詞を答えよ。", "invaluable", "invaluable は「極めて貴重な・非常に価値がある」。"),
        wr(u, 2, "「交通手段」を表す英語表現になるよう、空所に t で始まる名詞1語を入れよ。\nBuses and subways are common forms of public (   ).", "transportation", "public transportation で「公共交通機関」。", ["transport"]),
        wr(u, 2, "「（水や森林などの）資源」を意味する r で始まる英語の名詞（単数形）を答えよ。", "resource", "resource は「資源・資質」。natural resources（天然資源）でよく複数形で使う。"),
        wr(u, 2, "「（ゴミなど）を分別する・分類する」を意味する s で始まる英語の動詞（原形）を答えよ。", "sort", "sort は「〜を分類する・分別する」。"),

        # 記述 d3 (20問)
        wr(u, 3, "「〜の邪魔をする・妨げる」を表す表現になるよう、空所に i で始まる動詞（原形）1語を入れよ。\nLoud street noise can (   ) with students' ability to focus.", "interfere", "interfere with 〜 で「〜の邪魔をする・干渉する」。"),
        wr(u, 3, "「〜にもかかわらず（前置詞1語）」となるよう、空所に d で始まる1語を入れよ。\n(   ) the heavy snowfall, all trains ran on schedule.", "Despite", "Despite + 名詞 で「〜にもかかわらず」。文頭なので大文字 Despite。"),
        wr(u, 3, "「（困難など）に直面して」を表す表現になるよう、空所に f で始まる名詞1語を入れよ。\nShe stayed calm in the (   ) of unexpected trouble.", "face", "in the face of 〜 で「〜に直面して」。"),
        wr(u, 3, "「（何かをする）のに苦労する・骨を折る」を表す表現になるよう、空所に p で始まる複数名詞1語を入れよ。\nThe volunteers took great (   ) to protect the rare flowers.", "pains", "take pains to V で「骨を折ってVする」。"),
        wr(u, 3, "「〜を見落とす・軽視する」を意味する o で始まる英語の動詞（原形）を答えよ。", "overlook", "overlook は「〜を見落とす・見過ごす・大目に見る」。"),
        wr(u, 3, "「（被害や苦痛など）を和らげる・軽減する」を意味する m で始まる英語の動詞（原形）を答えよ。", "mitigate", "mitigate は「（悪影響や被害）を軽減する・和らげる」。", ["alleviate"]),
        wr(u, 3, "「〜を危険にさらす」を意味する e で始まる英語の動詞（原形）を答えよ。", "endanger", "endanger は「〜を危険にさらす」。endangered species（絶滅危惧種）の元となる動詞。"),
        wr(u, 3, "「〜を修復する・元に戻す」を意味する r で始まる英語の動詞（原形）を答えよ。", "restore", "restore は「〜を修復する・回復させる」。"),
        wr(u, 3, "「不可欠な・なくてはならない」を意味する i で始まる英語の形容詞を答えよ。", "indispensable", "indispensable は「不可欠な・必須の」。"),
        wr(u, 3, "「相関関係」を意味する c で始まる英語の名詞（単数形）を答えよ。", "correlation", "correlation は「相関関係・相互関係」。"),
        wr(u, 3, "「視野・見方・観点」を意味する p で始まる英語の名詞（単数形）を答えよ。", "perspective", "perspective は「観点・見方・遠近法」。"),
        wr(u, 3, "「（規則・法律など）を禁止する」を意味する p で始まる英語の動詞（原形）を答えよ。", "prohibit", "prohibit A from -ing で「Aが〜するのを禁止する」。", ["forbid", "ban"]),
        wr(u, 3, "「（問題・課題）に取り組む・対処する」を表す動詞になるよう、空所に a で始まる動詞（原形）1語を入れよ。\nNew policies are needed to (   ) the aging population.", "address", "address は「（課題など）に対処する・取り組む」。", ["tackle"]),
        wr(u, 3, "「（計画や目標）を成し遂げる・実現する」を意味する f で始まる英語の動詞（原形）を答えよ。", "fulfill", "fulfill（英綴り fulfil）は「（約束・夢・条件など）を果たす・実現する」。", ["fulfil"]),
        wr(u, 3, "「（製品など）を輸送する」を意味する t で始まる英語の動詞（原形）を答えよ。", "transport", "transport は「〜を輸送する」。"),
        wr(u, 3, "「それによって・そうすることで」を意味する t で始まる英語の副詞を答えよ。", "thereby", "thereby は「それによって（原因→結果をつなぐ副詞）」。"),
        wr(u, 3, "「（自信・士気・経済など）を高める・押し上げる」を意味する b で始まる5文字の動詞（原形）を答えよ。", "boost", "boost は「〜を高める・押し上げる・増進する」。"),
        wr(u, 3, "「（例を挙げて）説明する・例証する」を意味する i で始まる英語の動詞（原形）を答えよ。", "illustrate", "illustrate は「（具体例などで）〜を説明する・例証する」。"),
        wr(u, 3, "「（習慣や考えなどが）広まる・定着する」を表す句動詞になるよう、空所に c で始まる動詞（原形）1語を入れよ。\nCar-sharing services took a few years to (   ) on in small towns.", "catch", "catch on で「定着する・人気が出る・理解される」。"),
        wr(u, 3, "「有害な・悪影響を及ぼす」を意味する d で始まる英語の形容詞を答えよ。", "detrimental", "be detrimental to 〜 で「〜に有害である」。"),

        # --- ○× (55問: d1=20, d2=17, d3=18 / ○=27, ×=28) ---
        # ○× d1 (20問: ○=10, ×=10)
        tf(u, 1, "「a balanced diet」は「バランスの取れた食事」という意味である。", True, "その通り。diet には減量だけでなく「普段の食生活・食事」という意味がある。"),
        tf(u, 1, "「pollution」は「人口」、そして「population」は「汚染」という意味である。", False, "誤り。意味が逆である。pollution が「汚染・公害」、population が「人口」を表す。"),
        tf(u, 1, "「He was exciting to hear the news.」は、「彼はそのニュースを聞いてわくわくした」という正しい英文である。", False, "誤り。人が「わくわくした」場合は過去分詞の excited（He was excited）を使う。exciting は物事が人をわくわくさせる性質を表す。"),
        tf(u, 1, "「lend」は「（人に物を）貸す」、一方「borrow」は「（人から物を）借りる」という意味である。", True, "その通り。Can I borrow your pen? / Could you lend me your pen? のように使い分ける。"),
        tf(u, 1, "「out of order」は「正しく整頓されている」という意味である。", False, "誤り。out of order は機械などが「故障して動かない」という意味である。"),
        tf(u, 1, "「ahead of schedule」は「予定より早く（前倒しで）」という意味を表す。", True, "その通り。反対の「予定より遅れて」は behind schedule である。"),
        tf(u, 1, "「work hardly」は「とても一生懸命働く」という意味になる。", False, "誤り。hardly は「ほとんど〜ない」という否定の副詞。「一生懸命働く」は work hard である。"),
        tf(u, 1, "「means of transportation」は「交通手段・輸送手段」という意味である。", True, "その通り。means は単数・複数同形の名詞で「手段」を表す。"),
        tf(u, 1, "「take off」には飛行機が「離陸する」という意味もある。", True, "その通り。着陸するは land である。"),
        tf(u, 1, "「lately」は「時間に遅れて・遅刻して」という意味である。", False, "誤り。lately は「最近（recently）」。「遅れて」は late である。"),
        tf(u, 1, "「save water」は「水を無駄遣いする」という意味である。", False, "誤り。save water は「水を節約する・節水する」という意味。"),
        tf(u, 1, "「be essential for 〜」は「〜にとって不可欠である・なくてはならない」という意味である。", True, "その通り。Water is essential for all living things. のように使う。"),
        tf(u, 1, "「The sun raises in the east.」は文法的に正しい英文である。", False, "誤り。「昇る」という自動詞は rise なので The sun rises in the east. とするのが正しい。raise は他動詞。"),
        tf(u, 1, "「listen」を使って「音楽を聴く」と言うときは「listen to music」と前置詞 to が必要である。", True, "その通り。listen は自動詞なので目的語の前に to を置く。"),
        tf(u, 1, "「two luggages」のように、luggage は数えられる名詞として複数形にできる。", False, "誤り。luggage（手荷物）は不可算名詞なので複数形にしない。"),
        tf(u, 1, "「fast asleep」の fast は「ぐっすり（深く）」という意味で使われている。", True, "その通り。The baby is fast asleep.（赤ちゃんはぐっすり眠っている）のように使う。"),
        tf(u, 1, "「traffic」は「two traffics」のように複数形で使うのが一般的である。", False, "誤り。traffic（交通・通行量）は不可算名詞であり、複数形にしない。"),
        tf(u, 1, "「at one's own expense」は「自費で・自己負担で」という意味である。", True, "その通り。旅行や研修を自分の費用で行う場面などで使う。"),
        tf(u, 1, "「He was very boring during the movie.」は「彼は映画の間とても退屈していた」という意味の最も自然な表現である。", False, "誤り。人が「退屈していた」は bored を使う（He was bored）。boring は「退屈させるような・つまらない」。"),
        tf(u, 1, "「have a discussion about 〜」は「〜について話し合い・議論をする」という意味である。", True, "その通り。動詞 discuss は他動詞だが、名詞 discussion は about や on を伴う。"),

        # ○× d2 (17問: ○=8, ×=9)
        tf(u, 2, "「affect」は主に名詞として「効果・影響」を意味し、「effect」は主に動詞として「〜に影響を及ぼす」を意味する。", False, "誤り。逆である。affect が動詞「〜に影響を及ぼす」、effect が主に名詞「効果・影響」である。"),
        tf(u, 2, "「invaluable」は「無価値な・値打ちのない」という意味の形容詞である。", False, "誤り。invaluable は「お金に換えられないほど非常に貴重な」。無価値なは valueless / worthless。"),
        tf(u, 2, "「economical」は「（お金・資源を）節約できる・経済的な」という意味で、「economic」は「経済（学）上の」という意味である。", True, "その通り。an economical car（燃費の良い経済的な車）、economic growth（経済成長）と区別する。"),
        tf(u, 2, "「historic」には「歴史的に重要・由緒ある」という意味があり、a historic building のように使われる。", True, "その通り。historical（歴史に関する・歴史上の）と合わせて頻出の語法である。"),
        tf(u, 2, "「rob the bag from the tourist」は「観光客からバッグを奪う」という正しい語法である。", False, "誤り。rob は rob + 人 + of 物 の語順で使う（rob the tourist of the bag）。「物」を直後に置くのは steal（steal the bag from the tourist）。"),
        tf(u, 2, "「sensible」は「感情が繊細で傷つきやすい」という意味であり、「sensitive」は「思慮分別のある」という意味である。", False, "誤り。逆である。sensible が「賢明な・分別のある」、sensitive が「敏感な・繊細な」。"),
        tf(u, 2, "「Almost of the students passed the exam.」は文法的に正しい英文である。", False, "誤り。almost は副詞なので directly に of の前に置けない。Most of the students または Almost all of the students とする。"),
        tf(u, 2, "「take place」は「（イベントなどが）開催される・行われる」という意味で、受動態にはしない。", True, "その通り。The ceremony will take place tomorrow. のように能動態で使う。"),
        tf(u, 2, "「She laid down on the bed to rest.」は、「彼女は休むためにベッドに横になった」という正しい文である。", False, "誤り。自動詞「横になる」は lie（過去形 lay）なので、She lay down on the bed. とするのが正しい。laid は他動詞 lay の過去形。"),
        tf(u, 2, "「in response to 〜」は「〜に応えて・〜への対応として」という意味を表す。", True, "その通り。In response to requests, the library extended its hours. のように使う。"),
        tf(u, 2, "「raise public awareness of 〜」は「〜に対する社会・人々の意識を高める」という意味である。", True, "その通り。環境や福祉などの英文で非常によく登場するコロケーション。"),
        tf(u, 2, "「highly」は物理的な「高さ（高い位置）」だけを表し、「程度が高い（高く評価されるなど）」には使えない。", False, "誤り。物理的な高さには high、抽象的な程度（highly respected「高く尊敬されている」、highly likely など）には highly を使う。"),
        tf(u, 2, "「free of charge」は「無料で」という意味である。", True, "その通り。free と同じ意味のフォーマルな表現として案内文などでよく使われる。"),
        tf(u, 2, "「except」と「besides」はどちらも「〜を除いて」という意味なので、常に同じ意味になる。", False, "誤り。except は「〜を除いて（除外）」、besides は「〜に加えて（追加）」。"),
        tf(u, 2, "「alive」は原則として名詞の直前には置かず、be alive のように補語として使う。", True, "その通り。名詞を前から修飾するときは living や live を使う（living things）。"),
        tf(u, 2, "「pass down」は「（伝統や技術などを）後の世代に伝える」という意味で使われる。", True, "その通り。hand down と同様の文脈で用いられる。"),
        tf(u, 2, "「My mother is very convenient to help me.」のように、convenient は「人」を主語にして「親切で都合が良い人だ」と表せる。", False, "誤り。convenient は人を主語にせず、物事・時間・場所などを主語にする（It is convenient for me to ...）。"),

        # ○× d3 (18問: ○=9, ×=9)
        tf(u, 3, "「interfere with 〜」は「〜の邪魔をする・妨げる」という意味である。", True, "その通り。Don't let worry interfere with your sleep. のように使う。"),
        tf(u, 3, "「despite of the heavy rain」のように、despite の後ろには必ず of を置く。", False, "誤り。despite は単独で前置詞として働き、despite the heavy rain とする。of がつくのは in spite of である。"),
        tf(u, 3, "「in the face of 〜」は「〜に直面して・〜にもかかわらず」という意味の表現である。", True, "その通り。in the face of danger（危険に直面して）などで使う。"),
        tf(u, 3, "「be detrimental to 〜」は「〜にとって非常に有益である」という意味である。", False, "誤り。detrimental は「有害な・悪影響を及ぼす」という意味である。「有益な」は beneficial。"),
        tf(u, 3, "「tell A apart from B」は「AとBを見分ける・区別する」という意味である。", True, "その通り。distinguish A from B と言い換えられる。"),
        tf(u, 3, "「overlook」は「〜を注意深く見守って高く評価する」という意味の動詞である。", False, "誤り。overlook には「（重要な点を）見落とす・軽視する」「大目に見る」「見渡す」という意味がある。"),
        tf(u, 3, "「take pains to V」は「労を惜しまず苦労してVする」という意味の慣用表現である。", True, "その通り。pains は複数形で「骨折り・苦労」を表す。"),
        tf(u, 3, "「waste」が不可算名詞のとき、「より少ないゴミ」は「fewer waste」と表すのが正しい。", False, "誤り。waste は不可算名詞なので less waste とする。fewer は可算名詞の複数形に使う。"),
        tf(u, 3, "「mitigate」は「（被害や苦痛・悪影響など）を和らげる・軽減する」という意味である。", True, "その通り。mitigate climate change（気候変動の影響を緩和する）のように使う。"),
        tf(u, 3, "「catch on」は「（考えや流行などが）まったく理解されず消えていく」という意味である。", False, "誤り。catch on は「理解される・人気が出る・定着する」という意味である。"),
        tf(u, 3, "「indispensable」は「不可欠な・なくてはならない」という意味の形容詞である。", True, "その通り。essential や vital の類義語である。"),
        tf(u, 3, "「draw inspiration from 〜」は「〜から着想・刺激を得る」という意味である。", True, "その通り。芸術や研究などでアイデアを得る文脈でよく使われる。"),
        tf(u, 3, "「stray off the path」は「道に迷わずまっすぐ進む」という意味である。", False, "誤り。stray off 〜 は「（道や主題）から逸れる・迷い出る」という意味。"),
        tf(u, 3, "「Far from being angry, she smiled.」は「怒っているどころか、彼女は微笑んだ」という意味になる。", True, "その通り。far from -ing / 名詞 で「〜どころか（まったく〜ない）」。"),
        tf(u, 3, "「address an issue」は「その問題について手紙で住所を尋ねる」という意味である。", False, "誤り。issue や problem が目的語のときの address は「（問題）に取り組む・対処する」という意味。"),
        tf(u, 3, "「thereby」は前の動作の結果として「それによって・その結果」を導く副詞である。", True, "その通り。分詞構文（thereby reducing costs など）とともによく使われる。"),
        tf(u, 3, "「ingenious」は「素朴で不器用な・単純すぎる」という意味の形容詞である。", False, "誤り。ingenious は「独創的な・巧妙な・創意に富んだ」という意味。"),
        tf(u, 3, "「be committed to -ing」の to は前置詞であるため、後ろには動名詞または名詞を置く。", True, "その通り。She is committed to protecting wildlife. のように使う。"),
    ]
    return items


def _build_u3() -> list[dict]:
    """eigo_c1-u3（Lesson 7-10: 論理接続・構文・助動詞・比較・仮定・パラフレーズ・共通テスト型短文読解）266問。
    目標内訳: d1=91, d2=83, d3=92 / 選択=156, 記述=55, ○×=55 (○=26, ×=29)
    """
    u = "eigo_c1-u3"
    items: list[dict] = [
        # --- 選択 d1 (51問) ---
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe has studied French (   ) three years at this high school.", "for", ("since", "during", "while"), "three years のような「期間の長さ」を表す語句の前には for を使う。since は「〜以来（起点）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI have known Lisa (   ) we were elementary school students.", "since", ("for", "until", "during"), "since S + 過去形 で「〜して以来ずっと」という起点を示す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou must hand in the report (   ) Friday at the latest.", "by", ("until", "for", "since"), "動作の完了の期限「〜までに」を表すのは by。until は「〜までずっと（継続）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) it was snowing heavily, the train arrived on time.", "Though", ("Because", "Unless", "If"), "「激しく雪が降っていたけれども」という譲歩を表す接続詞 Though（または Although）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWe decided to stay indoors (   ) the strong wind.", "because of", ("because", "although", "while"), "the strong wind は名詞句なので前置詞句の because of を使う。because は接続詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou (   ) finish your lunch before the afternoon bell rings, or you'll be late.", "had better", ("would rather", "used to", "had to"), "had better + 原形 で「〜したほうがよい（忠告）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy brother is not as (   ) as my father, but he runs faster.", "tall", ("taller", "tallest", "more tall"), "as + 原級 + as で「〜と同じくらい…だ」。原級 tall を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMount Fuji is the (   ) mountain in Japan.", "highest", ("higher", "high", "most high"), "in Japan という範囲の中で最上級を表すので highest。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe bought a camera (   ) takes clear photos even in low light.", "that", ("what", "who", "whom"), "先行詞が a camera（物）なので主格の関係代名詞 that（または which）を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe girl (   ) is playing the piano on stage is my cousin.", "who", ("which", "whom", "whose"), "先行詞が The girl（人）で、直後に動詞 is が続くので主格の関係代名詞 who を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThis is the park (   ) we often played soccer after school.", "where", ("which", "who", "what"), "関係副詞 where（= in which）。後ろが完全な文 we often played soccer になっている点に注意。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI still remember the day (   ) I first met my best friend.", "when", ("where", "which", "whose"), "先行詞が the day（時）で後ろが完全な文なので関係副詞 when。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) you press this button, the machine will start automatically.", "If", ("Unless", "Though", "Until"), "「もしこのボタンを押せば」という条件を表す If。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nShe got up early (   ) catch the first express train.", "in order to", ("so that", "in case", "as soon as"), "in order to + 動詞の原形 で「〜するために（目的）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe stayed at home (   ) she had a slight fever.", "because", ("though", "unless", "whether"), "「微熱があったので」という理由を表す接続詞 because。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou don't (   ) to carry all those boxes by yourself; I'll help.", "have", ("must", "should", "can"), "don't have to V で「Vする必要はない」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThere (   ) to be a small bookstore on this corner ten years ago.", "used", ("use", "was", "would"), "There used to be 〜 で「以前は〜があった（今はもうない）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt is important (   ) students to get enough sleep on school nights.", "for", ("of", "to", "with"), "important（人の性質ではなく事柄の評価）の後ろなので、不定詞の意味上の主語は for + 人。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIt was very kind (   ) you to carry my heavy suitcase.", "of", ("for", "by", "from"), "kind（人の性質を表す形容詞）の後ろでは、意味上の主語を of + 人 で表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe enjoys (   ) watercolor landscapes on sunny weekends.", "painting", ("to paint", "painted", "paint"), "enjoy は目的語に動名詞（-ing）のみをとる動詞である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe decided (   ) study medicine after reading Dr. Noguchi's biography.", "to", ("for", "of", "at"), "decide to V で「Vすることを決心する」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe letter was (   ) by my pen pal in Australia.", "written", ("wrote", "writing", "write"), "受動態（be動詞 + 過去分詞）なので write の過去分詞 written。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nLook at the boy (   ) under the big oak tree.", "sleeping", ("slept", "sleep", "to sleep"), "「大きなカシの木の下で眠っている少年」→ 能動・進行の現在分詞 sleeping が後ろから修飾。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy parents let me (   ) a pet dog on my twelfth birthday.", "keep", ("to keep", "keeping", "kept"), "使役動詞 let + O + 動詞の原形 で「Oに〜させる・〜するのを許す」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI heard someone (   ) my name from across the street.", "calling", ("to call", "called", "calls"), "知覚動詞 hear + O + -ing で「Oが〜しているのを聞く」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe is the tallest (   ) the three basketball players.", "of", ("in", "than", "from"), "the three players のように具体的な数や複数を伴う最上級の範囲には of を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nTokyo is much (   ) than my hometown.", "larger", ("large", "largest", "more large"), "比較級（larger）を「ずっと」と強める副詞は much（very は原級用）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe can play (   ) the piano and the flute very well.", "both", ("either", "neither", "not"), "both A and B で「AもBも両方」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIf it (   ) tomorrow, we will hold the welcome party inside.", "rains", ("will rain", "rained", "is raining"), "条件を表す副詞節（if節）の中では、未来のことも現在形（rains）で表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI wish I (   ) speak French like a native speaker.", "could", ("can", "will", "may"), "I wish S + 仮定法過去（could/were/過去形）で「〜できたらなあ」という現在の願望を表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIf I (   ) you, I would apologize right away.", "were", ("am", "was been", "will be"), "現在の事実に反する仮定法過去では If I were you, I would V ... を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe movie was (   ) boring that I fell asleep halfway through.", "so", ("such", "too", "very"), "so + 形容詞 + that S V で「とても〜なので…」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe didn't study hard; (   ), he failed to pass the driving test.", "therefore", ("however", "besides", "instead"), "therefore は「それゆえに・したがって」（原因→結果）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe hotel room was small; (   ), it was very clean and comfortable.", "however", ("therefore", "so", "for example"), "however は「しかしながら」（逆接）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) example, walking twenty minutes a day improves your mood.", "For", ("In", "By", "On"), "For example で「例えば」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI finished my math homework. (   ), I started reviewing English grammar.", "Then", ("However", "Otherwise", "Instead"), "「それから・次に」と時間の流れを示す接続副詞 Then。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe is not only kind (   ) also very reliable.", "but", ("and", "or", "so"), "not only A but also B で「AだけでなくBも」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou can take (   ) the subway or the express bus to the airport.", "either", ("neither", "both", "whether"), "either A or B で「AかBのどちらか」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe tea was (   ) hot for me to drink right away.", "too", ("so", "very", "enough"), "too + 形容詞 + (for A) to V で「〜すぎてVできない」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nIs your backpack big (   ) to hold a laptop and three textbooks?", "enough", ("too", "so", "such"), "形容詞 + enough to V で「Vするのに十分〜だ」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) you know where the nearest post office is?", "Do", ("Are", "Have", "Did"), "現在形の一般動詞 know の疑問文なので Do。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nHe doesn't know (   ) she will join the trip next week.", "whether", ("that", "what", "which"), "「〜するかどうか」を表す名詞節の接続詞 whether（または if）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) my homework when the power went out.", "was doing", ("do", "have done", "will do"), "過去のある時点（停電したとき）に進行中だった動作なので過去進行形 was doing。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) just finished baking cookies when we arrived.", "had", ("has", "was", "is"), "過去の基準時点（arrived）より前の完了を表す過去完了形 had + 過去分詞。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nBy next March, we will have (   ) at this school for two years.", "studied", ("study", "studying", "studies"), "未来完了形 will have + 過去分詞 なので studied。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe smartphone (   ) I bought last month is already on sale.", "which", ("who", "where", "when"), "先行詞が The smartphone（物）で目的格なので関係代名詞 which（または that）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThat is the reason (   ) she decided to study architecture.", "why", ("which", "where", "how"), "先行詞 the reason に続く関係副詞は why。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou (   ) leave your wet umbrella outside the classroom.", "should", ("ought", "need", "have"), "should + 動詞の原形 で「〜すべきだ」。ought/have は to が必要。"),
        mc(u, 1, "次の英文の意味に最も近いものはどれか。\n\"She is too young to drive a car.\"", "She is so young that she cannot drive a car.", ("She is old enough to drive a car.", "She likes driving a car very much.", "She is too old to drive a car."), "too ... to V ＝ so ... that S cannot V（幼すぎて運転できない）。"),
        mc(u, 1, "次の英文の意味に最も近いものはどれか。\n\"Unless you hurry, you will miss the train.\"", "If you do not hurry, you will miss the train.", ("If you hurry, you will miss the train.", "Because you hurried, you caught the train.", "Even if you hurry, you will miss the train."), "unless ＝ if ... not（もし〜しなければ）。"),
        mc(u, 1, "次の短い英語日記から読み取れる正しい内容はどれか。\n\"Today I visited my aunt's farm for the first time in five years. The baby goat I used to feed is now huge, and I barely recognized it!\"", "筆者は5年ぶりに叔母の農場を訪れ、成長したヤギに驚いた", ("筆者は5年間ずっと叔母の農場で暮らしていた", "ヤギは5年前より小さくなっていた", "筆者は一度もヤギに餌をやったことがなかった"), "for the first time in five years（5年ぶりに）や huge / barely recognized（とても大きくなってほとんど見分けがつかなかった）と述べている。"),

        # --- 選択 d2 (52問) ---
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe ground is completely wet; it (   ) have rained heavily last night.", "must", ("should", "cannot", "need"), "must have + 過去分詞 で「（過去において）〜したに違いない」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou (   ) have told me earlier that you couldn't attend! Now it's too late.", "should", ("must", "might", "cannot"), "should have + 過去分詞 で「（過去において）〜すべきだったのに（しなかった）」という後悔・非難。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe (   ) have seen Ken at the station yesterday; Ken is in Hokkaido all week.", "cannot", ("must", "should", "would"), "cannot have + 過去分詞 で「〜したはずがない」（過去の強い否定推量）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou (   ) have brought an umbrella, because the forecast clearly said zero rain.", "needn't", ("mustn't", "shouldn't", "couldn't"), "needn't have + 過去分詞 で「〜する必要はなかったのに（してしまった）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe speaks to her little dog as if it (   ) understand every word.", "could", ("can", "will", "may"), "as if + S + 仮定法過去（could/were/過去形）で「まるで〜であるかのように」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI'm looking for a friend (   ) brother plays on the national soccer team.", "whose", ("who", "whom", "which"), "「その人の兄（弟）が〜である友人」を表す所有格の関係代名詞 whose。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThis is (   ) we have been waiting for all year.", "what", ("that", "which", "who"), "先行詞を含む関係代名詞 what（= the thing that）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) from a distance, the island looks like a sleeping turtle.", "Seen", ("Seeing", "To see", "Saw"), "分詞構文。主節の主語 the island は「見られる」側なので過去分詞 Seen。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) in Tokyo for ten years, he knows all the back streets well.", "Having lived", ("Living to", "Lived", "To live"), "主節より前の時間から住み続けていたことを表す完了形の分詞構文 Having lived。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWith the final exams (   ), the library is getting more crowded every day.", "approaching", ("approached", "approach", "to approach"), "付帯状況の with + O + C。exams が「近づいてきている」能動関係なので現在分詞 approaching。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe sat on the bench with her arms (   ), thinking deeply.", "folded", ("folding", "fold", "to fold"), "with + O + C で腕は「組まれる」受動関係なので過去分詞 folded。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe had his bicycle (   ) at the shop near the station yesterday.", "repaired", ("repair", "repairing", "to repair"), "have + 物 + 過去分詞 で「（物）を〜してもらう」。bicycle は「修理される」側。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) that the weather stays fine, we will hold the match outdoors.", "Provided", ("Unless", "Suppose to", "Despite"), "Provided (that) 〜 で「もし〜ならば・〜という条件で」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) that you have finished your chores, you may go out with your friends.", "Now", ("Even", "So", "Such"), "Now (that) 〜 で「今や〜なのだから」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe walked quietly so as (   ) to wake the sleeping child.", "not", ("no", "never", "without"), "so as not to V / in order not to V で「Vしないように」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) stay at home and read than go to a crowded shopping mall.", "would rather", ("had better", "ought to", "am used to"), "would rather A than B で「BするよりはむしろAしたい」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nNo other river in South America is as (   ) as the Amazon.", "long", ("longer", "longest", "more long"), "No other 単数名詞 ... as 原級 as A で最上級相当の「Aほど〜な…はない」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe climate of Sapporo is much cooler than (   ) of Okinawa.", "that", ("it", "this", "one"), "比較対象で単数名詞（the climate）を言い換える指示代名詞は that。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe streets of Kyoto are narrower than (   ) of modern Tokyo.", "those", ("that", "them", "ones"), "比較対象で複数名詞（the streets）を受ける代名詞は those。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThis smartphone costs twice as (   ) as the older model.", "much", ("many", "more", "most"), "値段（不可算）の倍数表現は twice as much as 〜。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe arrived late, (   ) surprised everyone at the meeting.", "which", ("that", "what", "who"), "カンマの後ろに置いて前の節全体を受ける非制限用法の関係代名詞は which（that は不可）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI met Dr. Mori, (   ) helped me design my science project.", "who", ("that", "whom", "which"), "カンマの後ろの非制限用法で人が先行詞・主格なので who（that は不可）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) you choose to study, do your best and stay curious.", "Whatever", ("Whoever", "However", "Whenever"), "「あなたが何を学ぶことを選んでも」と目的語となる複合関係代名詞 Whatever。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) busy he is, he always finds time to read bedtime stories to his son.", "However", ("Whatever", "Whichever", "Whenever"), "However + 形容詞/副詞 + S + V で「どれほど〜でも」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt was in Kyoto (   ) I first tried traditional matcha sweets.", "that", ("where", "which", "what"), "It is/was ... that 〜 の強調構文。強調対象が前置詞句 in Kyoto でも接続詞は that。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe doctor suggested that he (   ) more vegetables every day.", "eat", ("eats", "ate", "to eat"), "suggest that S (should) + 動詞の原形 で「〜するよう提案する」（仮定法現在）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe avoided (   ) directly to the reporter's sharp question.", "answering", ("to answer", "answer", "answered"), "avoid は動名詞（-ing）のみを目的語にとる動詞である。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI remember (   ) off the stove before leaving the kitchen.", "turning", ("to turn", "turned", "turn"), "remember -ing で「（過去に）〜したことを覚えている」。remember to V は「忘れずにこれから〜する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nDon't forget (   ) your library card when you go to borrow books.", "to bring", ("bringing", "brought", "bring"), "forget to V で「（これから）〜するのを忘れる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe stopped (   ) a cup of coffee on her way to the office.", "to buy", ("buying", "bought", "buy"), "stop to V で「Vするために立ち止まる」。stop -ing は「〜するのをやめる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nWe look forward to (   ) your feedback on the draft.", "receiving", ("receive", "received", "be receive"), "look forward to -ing で「〜するのを楽しみに待つ」（to は前置詞）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe is used to (   ) up at five in the morning for swimming practice.", "getting", ("get", "got", "gotten"), "be used to -ing で「〜することに慣れている」。used to V（以前はよく〜した）と区別。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) of the two applicants was chosen because both lacked experience.", "Neither", ("Either", "Both", "None"), "「2人のうちどちらも選ばれなかった」→ Neither（単数扱い was に呼応）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nYou may choose (   ) of the two seats by the window.", "either", ("neither", "both", "all"), "「2つのうちのどちらか一方」→ either（of the two seats）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nSome students like studying in silence, while (   ) prefer soft music.", "others", ("another", "the other", "other"), "Some ..., while others ... で「〜する人もいれば、他方〜する人もいる」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI bought two notebooks; one is blue, and (   ) is green.", "the other", ("another", "others", "the others"), "2つのうちの「もう一方」は the other。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThis tea is too bitter. Could you give me (   ) cup with honey?", "another", ("the other", "other", "others"), "「別のもう1杯（不特定の1つ）」は another。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe got up early (   ) she wouldn't miss the morning ferry.", "so that", ("in order", "because of", "in case of"), "so that S + 助動詞（wouldn't/can/could）で「〜するために・〜しないように」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI won't lend you my camera (   ) you promise to handle it carefully.", "unless", ("if", "since", "although"), "unless（もし〜しなければ）が文脈に合う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe ran as fast as he (   ) to catch the last train.", "could", ("can", "would", "may"), "主節の動詞 ran が過去形なので時制の一致で as ... as one could。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nIt was (   ) a fascinating documentary that I watched it twice.", "such", ("so", "very", "too"), "such + a/an + 形容詞 + 名詞 + that 〜 で「とても〜な名詞なので…」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nNeither my sister nor my parents (   ) been to Hokkaido yet.", "have", ("has", "is", "was"), "Neither A nor B が主語のとき、動詞は近い方の B（my parents：複数）に一致させるため have。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBoth Tom and Ken (   ) planning to enter the speech contest.", "are", ("is", "was", "has"), "Both A and B が主語のときは常に複数扱いなので are。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"If I had taken the earlier bus, I would have arrived on time.\"", "I didn't take the earlier bus, so I arrived late.", ("I took the earlier bus, so I arrived on time.", "I plan to take the earlier bus tomorrow.", "Even though I took the earlier bus, I was late."), "仮定法過去完了（If S had p.p., S would have p.p.）は過去の事実に反する仮定を表す。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"She made it a rule to review her notes every night.\"", "She always reviewed her notes every night as a habit.", ("She made a new rule for her classmates.", "She stopped reviewing her notes at night.", "She only reviewed her notes before exams."), "make it a rule to V ＝ 「Vするのを習慣・日課にしている」。"),
        mc(u, 2, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"He is the last person to tell a lie.\"", "He would never tell a lie.", ("He was the final speaker who told a lie.", "He always tells lies at the end of a story.", "He is waiting to tell a lie."), "the last person to V ＝ 「最もVしそうにない人・決してVしない人」。"),
        mc(u, 2, "次の短い英語メールの要点を最も正確に表しているものはどれか。\n\"Dear Club Members, Saturday's hiking trip is still on, even if light rain is forecast. Please bring a raincoat instead of an umbrella for safety on narrow trails.\"", "小雨の予報でもハイキングは実施されるので、傘ではなく雨合羽を持参すること", ("小雨が降ったら土曜のハイキングは中止になる", "狭い山道では傘をさして歩くように指示されている", "天気が良ければ雨具は一切不要だが今回は中止となった"), "still on（実施予定）、bring a raincoat instead of an umbrella（傘ではなくレインコートを持参）とある。"),
        mc(u, 2, "次の短文読解からわかる正しい内容はどれか。\n\"Although digital books are convenient for travel, a 2024 survey found that 68% of high school readers still prefer printed novels because turning pages helps them focus.\"", "調査対象の高校生の多くは集中しやすいという理由で紙の小説を好んでいる", ("紙の小説より電子書籍の方が旅行には不便だと思われている", "高校生の68%が電子書籍のみを読んでいる", "調査ではページをめくると集中力が落ちると回答された"), "68% of high school readers still prefer printed novels because turning pages helps them focus と述べられている。"),
        mc(u, 2, "次の対話文から判断して、2人が次に取る行動はどれか。\nA: The museum ticket line looks really long.\nB: Look at that QR code on the sign. It says we can buy tickets on our phones and enter through the side door right away.", "スマートフォンでチケットを購入し、横の入口からすぐに入る", ("長い列の最後尾に並んで1時間待つ", "美術館に入るのを諦めて別の場所へ行く", "看板のQRコードが故障しているので窓口を探す"), "buy tickets on our phones and enter through the side door right away と提案している。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe looks pale; she (   ) be feeling well today.", "cannot", ("must", "should", "need"), "cannot be 〜 で「〜であるはずがない」（否定の推量）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI would appreciate (   ) if you could reply by tomorrow noon.", "it", ("that", "this", "them"), "I would appreciate it if ... で「〜していただければ幸いです」（形式目的語 it）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) a student, you have the right to use the university sports gym.", "As", ("Like", "For", "With"), "As + 名詞 で「〜として（資格・立場）」。"),

        # --- 選択 d3 (53問) ---
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) for your timely advice, we would have made a costly mistake.", "But", ("If", "Except", "Unless"), "But for 〜（＝ Without 〜）で「もし〜がなかったら」（仮定法過去完了と共起）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) it not for gravity, everything on Earth would float into space.", "Were", ("Was", "If", "Had"), "Were it not for 〜 ＝ If it were not for 〜 の倒置表現。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) had I stepped outside than it began to pour.", "No sooner", ("Hardly", "Scarcely", "Not only"), "No sooner had S + p.p. than 〜 で「〜するとすぐに」。Hardly/Scarcely は when を伴う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHardly had the train left the platform (   ) I realized I had the wrong bag.", "when", ("than", "until", "since"), "Hardly had S + p.p. when 〜 で「〜するとすぐに」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNot only (   ) he play the violin, but he also composes his own music.", "does", ("is", "has", "was"), "否定・準否定語句 Not only が文頭に出ると疑問文語順の倒置（does he play）になる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNever (   ) I seen such a breathtaking sunset over the sea.", "have", ("did", "was", "am"), "Never が文頭に出た倒置構文。後ろが seen（過去分詞）なので have I seen。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) by practicing every day can you master a musical instrument.", "Only", ("Just", "Even", "Almost"), "Only + 副詞句（by -ing）が文頭に出ると主節が倒置（can you master）になる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNot (   ) he reached the summit did he realize how tired he was.", "until", ("since", "when", "after"), "Not until 〜 did S + 原形 で「〜して初めて…した」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nYoung (   ) she is, she leads the international debate with confidence.", "as", ("though", "although", "if"), "形容詞/名詞 + as/though + S + V で「〜だけれども（譲歩）」を表す倒置構文（although は不可）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nKen won't join the trip, nor (   ) his teammates.", "will", ("do", "are", "have"), "nor + 助動詞/be動詞 + S で「〜もまた…ない」。前が won't なので助動詞 will を用いる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) speaking, Japanese has far more honorific expressions than English.", "Generally", ("General", "Strict", "Broad"), "Generally speaking で「一般的に言って」（独立分詞構文）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) from his accent, he probably grew up in Kansai.", "Judging", ("Judged", "To judge", "Judge"), "Judging from 〜 で「〜から判断すると」（慣用的な独立分詞構文）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe can't even ride a bicycle, (   ) alone drive a sports car.", "let", ("leave", "keep", "make"), "let alone 〜 で「〜は言うまでもなく」（否定文の後ろで使う）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe concert was (   ) but exciting; half the audience fell asleep.", "anything", ("nothing", "everything", "something"), "anything but 〜 で「決して〜ではない」（= not at all）。nothing but は「〜にすぎない」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is not so much a scholar (   ) a gifted storyteller.", "as", ("than", "like", "for"), "not so much A as B で「AというよりはむしろB」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nA whale is no (   ) a fish than a horse is.", "more", ("less", "better", "rather"), "A is no more B than C is D で「CがDでないのと同様にAはBではない」（クジラ構文）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nTake a jacket with you (   ) case it gets chilly tonight.", "in", ("by", "on", "for"), "in case S + V で「〜するといけないから・〜の場合に備えて」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nWe spoke in whispers (   ) anyone should overhear our surprise plan.", "lest", ("unless", "provided", "whether"), "lest S (should) V で「〜しないように」（文語的）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) happens, stay calm and follow the evacuation guide.", "Whatever", ("However", "Whenever", "Wherever"), "Whatever happens で「何が起ころうとも」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThis painting is (   ) and away the finest work in the entire gallery.", "by far", ("far", "much", "well"), "by far（または far and away）が最上級を強調する「断然・はるかに」。後ろに and away があるので far and away となる文脈だが空所は1つ…注意！"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nReading good books is (   ) far the best way to build a rich vocabulary.", "by", ("in", "on", "at"), "by far + 最上級 で「断然・飛び抜けて」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe found (   ) difficult to express his thoughts clearly.", "it", ("that", "this", "what"), "find it + 形容詞 + to V（形式目的語 it）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe town (   ) we spent our childhood has changed beyond recognition.", "where", ("which", "that", "what"), "関係副詞 where（= in which）。後ろが we spent our childhood（完全な文）である。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThat is the exact method (   ) she solved the puzzle in under a minute.", "by which", ("which", "how", "what"), "method の後ろに「方法で」を意味する前置詞＋関係代名詞 by which を置く（method how は原則併用しない）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) all his wealth, he never seemed truly content with his life.", "For", ("In", "By", "To"), "For all 〜（＝ In spite of 〜）で「〜にもかかわらず」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe must have worked hard; (   ), she couldn't have passed such a tough exam.", "otherwise", ("moreover", "therefore", "consequently"), "otherwise は仮定法と結びついて「そうでなければ（もし一生懸命勉強していなかったら）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe acts as if he (   ) the entire story from start to finish.", "had seen", ("sees", "will see", "has seen"), "主節（現在）より前の事実に反する仮定「まるで（過去に）見たかのように」なので仮定法過去完了 had seen。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIt is essential that every passenger (   ) the safety belt sign.", "obey", ("obeys", "obeyed", "to obey"), "It is essential that S (should) + 動詞の原形 の仮定法現在。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nI cannot help (   ) whether we made the right decision.", "wondering", ("to wonder", "wonder", "wondered"), "cannot help -ing で「〜せずにはいられない」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe had no choice (   ) to accept the unexpected schedule change.", "but", ("except than", "rather", "besides"), "have no choice but to V で「Vするほかない・せざるを得ない」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"Scarcely had the lecture begun when the fire alarm went off.\"", "The fire alarm rang right after the lecture started.", ("The fire alarm rang long before the lecture started.", "The lecture could not start because of the fire alarm.", "The fire alarm rang at the very end of the lecture."), "Scarcely had ... when 〜 ＝ 「〜するやいなや（直後に）…した」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"He is nothing if not punctual.\"", "He is extremely punctual.", ("He is never punctual.", "He is punctual only if he wants to be.", "He is not punctual at all."), "nothing if not 〜 ＝ 「極めて〜だ・実に〜だ」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"I don't know much about astronomy, much less quantum physics.\"", "I know little about astronomy, and even less about quantum physics.", ("I know a lot more about quantum physics than astronomy.", "I am an expert in both astronomy and quantum physics.", "I prefer studying quantum physics to studying astronomy."), "much less 〜（否定文の後で）「まして〜などなおさら（知らない）」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"She cannot be too careful when handling fragile glass artifacts.\"", "She must be as careful as possible when handling fragile glass artifacts.", ("She is being unnecessarily careful with glass artifacts.", "She is not careful enough when handling glass artifacts.", "She cannot handle fragile glass artifacts carefully."), "cannot be too + 形容詞 ＝ 「どれほど〜してもしすぎることはない（最大限注意すべきだ）」。"),
        mc(u, 3, "次の英文の意味に最も近い英語の言い換えはどれか。\n\"What with the heavy rain and the flat tire, we arrived two hours late.\"", "Because of both the heavy rain and the flat tire, we arrived two hours late.", ("Despite the heavy rain and the flat tire, we arrived on time.", "Neither the heavy rain nor the flat tire delayed us.", "We arrived two hours early because of the rain."), "What with A and B ＝ 「AやらBやら（の理由）で」。"),
        mc(u, 3, "次の短文読解を読んで、空所に入る最も適切な文を選べ。\n\"Many students believe rereading a textbook five times is the best study method. (   ) Testing yourself with short practice questions forces your brain to recall facts, which strengthens memory far more effectively.\"", "However, research shows that active recall works much better.", ("Therefore, reading silently without taking notes is always fastest.", "For this reason, students should avoid taking any practice tests.", "In addition, memorizing whole pages word for word guarantees top grades."), "前文の「再読が最良だと信じられている」と次文の「テストによる想起が記憶を強める」を逆接 However でつなぐ文が最適。"),
        mc(u, 3, "次の短文読解から読み取れる正しい内容はどれか。\n\"When a popular coffee shop removed free Wi-Fi during lunch hours, regular customers initially complained. Within a month, however, table turnover improved, waiting lines vanished, and more diners stayed to chat with friends.\"", "ランチタイムの無料Wi-Fi停止は当初不評だったが、結果的に混雑解消と会話の増加をもたらした", ("無料Wi-Fiを止めた結果、店の売上が落ちて客が来なくなった", "客は1か月後も不満を持ち続け、行列がさらに長くなった", "店は朝食の時間帯だけ無料Wi-Fiを禁止した"), "initially complained（当初不満が出た）が、Within a month 以降に回転率改善・行列解消・会話増加という好結果が述べられている。"),
        mc(u, 3, "次の短文読解の筆者の主張として最も適切なものはどれか。\n\"Critics claim smartphones ruin face-to-face conversation. Yet when used intentionally—such as sharing travel photos or looking up a museum map together—a phone can serve as a bridge rather than a barrier.\"", "スマートフォンは使い方次第で対面コミュニケーションの妨げではなく橋渡しになり得る", ("スマートフォンはあらゆる対面会話をつねに破壊する", "旅行写真を見せるためだけにスマホを使うのは禁止すべきだ", "美術館では地図を見るためにスマホを使ってはいけない"), "rather than a barrier, serve as a bridge（障壁ではなく架け橋として機能し得る）が主張の中心。"),
        mc(u, 3, "次の短文読解における \"that\" が指すものとして最も適切なものはどれか。\n\"Some towns now paint crosswalks in bold 3D patterns so they appear raised to drivers. Early trials indicate that slows approaching cars without costly speed bumps.\"", "横断歩道を立体的に見える3D模様で塗ること", ("速度制限の標識をすべて撤去すること", "高額なスピードバンプをすべての道に設置すること", "歩行者が走って横断歩道を渡ること"), "前の文の「横断歩道を3D模様で塗ること」全体が指示語 that に対応している。"),
        mc(u, 3, "次の短文読解から推測できる正しい内容はどれか。\n\"Before the 19th century, blue pigment was so expensive that artists saved it mainly for important figures in paintings. The invention of synthetic ultramarine in 1826 suddenly made vibrant blue affordable for everyday landscapes.\"", "1826年の合成ウルトラマリン発明以前は、青色絵の具が一般の風景画に広く使われにくかった", ("19世紀以前は青色絵の具が最も安価でどこでも手に入った", "1826年以降、画家たちは風景画に青を使うことを禁止された", "合成ウルトラマリンの発明によって青い絵の具はさらに高価になった"), "saved it mainly for important figures（以前は高価で重要な人物用に取っておいた）→ 1826年に安価になり日常の風景画にも使えるようになった。"),
        mc(u, 3, "次の短文読解の内容と一致するものはどれか。\n\"Unlike honeybees, which sting once and die, bumblebees can sting repeatedly without losing their stinger. However, bumblebees are generally gentle and rarely sting unless their nest is threatened.\"", "マルハナバチは繰り返し刺すことができるが、巣が脅かされない限りめったに刺さない", ("ミツバチは何度でも刺すことができ、刺しても死なない", "マルハナバチは攻撃的で理由もなく頻繁に人を刺す", "マルハナバチとミツバチはどちらも1回刺すと死んでしまう"), "bumblebees can sting repeatedly ... However, bumblebees are generally gentle and rarely sting unless their nest is threatened とある。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIt is high time the city (   ) more shaded benches along walking paths.", "installed", ("installs", "will install", "has installed"), "It is high time S + 過去形 で「もう〜してよい頃だ」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWe delayed our trip (   ) the approaching typhoon.", "on account of", ("in spite of", "regardless of", "instead of"), "on account of 〜 で「〜が原因で・〜のために」（= because of）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe studied harder than ever (   ) that she might win the scholarship.", "in order", ("so as", "such", "as"), "in order that S + may/might V で「〜するために」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is (   ) more diligent than his classmates, always finishing first.", "far", ("very", "many", "so"), "far + 比較級 で「はるかに〜」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nYou can use my laptop as (   ) as you don't change the settings.", "long", ("far", "well", "soon"), "as long as 〜 で「〜する限り（条件）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe old diary gave us a glimpse (   ) daily life a hundred years ago.", "into", ("onto", "for", "with"), "give a glimpse into 〜 で「〜を垣間見させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) all the noise in the hall, the speaker remained calm.", "For", ("With", "By", "From"), "For all 〜（＝ In spite of 〜）で「〜にもかかわらず」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nCan you tell me (   ) time the museum opens on Sundays?", "what", ("which", "when", "how"), "what time S + V で「何時に〜するか」を表す間接疑問文。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nNot a single word (   ) she say during the entire meeting.", "did", ("was", "had", "has"), "目的語である否定語句 Not a single word が文頭に出て倒置（did she say）になっている。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe more carefully you proofread, the (   ) mistakes you will leave.", "fewer", ("less", "little", "fewest"), "mistakes は可算名詞の複数形なので「より少ない」は fewer。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThis dictionary is (   ) use to beginners learning English idioms.", "of", ("in", "at", "on"), "be of use (= be useful) で「役に立つ」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nShe went to the station only to (   ) that the last bus had already left.", "find", ("found", "finding", "finds"), "only to V で「〜したが結局…という結果になった」（結果の不定詞）。"),

        # --- 記述 (55問: d1=20, d2=15, d3=20) ---
        # 記述 d1 (20問)
        wr(u, 1, "「（期限の）〜までに」を表す2文字の前置詞を答えよ（例: 金曜日までに提出する）。", "by", "動作の期限「〜までに」は by。継続「〜までずっと」は until。"),
        wr(u, 1, "「〜だけれども」を表す a で始まる接続詞になるよう、空所に1語入れよ。\n(   ) it was cold outside, we enjoyed walking around the lake.", "Although", "Although S + V で「〜だけれども」。文頭なので大文字 Although。", ["Though"]),
        wr(u, 1, "「〜するやいなや・〜するとすぐに」を表す4語表現を完成させるよう、空所に s で始まる1語を入れよ。\nPlease text me as (   ) as you get home safely.", "soon", "as soon as S + V で「〜するとすぐに」。"),
        wr(u, 1, "「以前はよく〜したものだ」を表す表現になるよう、空所に u で始まる1語を入れよ。\nMy father (   ) to walk five kilometers to school every morning.", "used", "used to + 動詞の原形 で過去の習慣や状態を表す。"),
        wr(u, 1, "「〜する必要はない」を表す表現になるよう、空所に h で始まる動詞（原形）1語を入れよ。\nYou don't (   ) to bring your own lunch; snacks are provided.", "have", "don't have to V で「Vする必要はない」。", ["need"]),
        wr(u, 1, "「〜したほうがよい」を表す助動詞表現になるよう、空所に b で始まる1語を入れよ。\nYou had (   ) check the train schedule before leaving.", "better", "had better + 原形 で「〜したほうがよい」。"),
        wr(u, 1, "「それゆえに・したがって」を表す t で始まる接続副詞になるよう、空所に1語入れよ。\nThe museum is closed for repairs; (   ), our trip is rescheduled.", "therefore", "therefore は「したがって・それゆえに」。", ["thus"]),
        wr(u, 1, "「しかしながら」を表す h で始まる逆接の副詞になるよう、空所に1語入れよ。\nThe test was short; (   ), several questions were quite tricky.", "however", "however は「しかしながら」。"),
        wr(u, 1, "「〜なので・〜の理由で」を表す接続詞になるよう、空所に s で始まる1語を入れよ。\n(   ) everyone is here now, let's begin the meeting.", "Since", "Since S + V で「〜なので（既知の理由）」。文頭なので大文字 Since。", ["Because", "As"]),
        wr(u, 1, "「〜している間に」を表す接続詞になるよう、空所に w で始まる1語を入れよ。\nSomeone knocked on the door (   ) I was cooking dinner.", "while", "while S + V で「〜している間に」。", ["when"]),
        wr(u, 1, "「もし〜でなければ」を意味する u で始まる接続詞1語を答えよ。", "unless", "unless ＝ if ... not（もし〜しなければ）。"),
        wr(u, 1, "「〜するまでずっと」を表す接続詞になるよう、空所に u で始まる1語を入れよ。\nWait at the entrance (   ) the rain stops.", "until", "until S + V で「〜するまでずっと」。", ["till"]),
        wr(u, 1, "「〜するために（目的）」を表す3語の表現になるよう、空所に o で始まる名詞1語を入れよ。\nShe woke up at five in (   ) to see the sunrise.", "order", "in order to V で「Vするために」。"),
        wr(u, 1, "「（比較級を強めて）ずっと・はるかに」を表す m で始まる4文字の副詞を答えよ。", "much", "much + 比較級 で「ずっと〜」。far や even も使う。"),
        wr(u, 1, "「とても〜なので…」を表す構文になるよう、空所に t で始まる1語を入れよ。\nThe box was so heavy (   ) nobody could lift it alone.", "that", "so + 形容詞/副詞 + that S + V で「とても〜なので…」。"),
        wr(u, 1, "「〜すぎて…できない」を表す構文になるよう、空所に t で始まる3文字の副詞を入れよ。\nI was (   ) sleepy to finish reading the chapter last night.", "too", "too + 形容詞 + to V で「〜すぎてVできない」。"),
        wr(u, 1, "「Vするのに十分〜だ」を表す構文になるよう、空所に e で始まる副詞1語を入れよ。\nIs the water warm (   ) for swimming?", "enough", "形容詞 + enough で「十分〜だ」。"),
        wr(u, 1, "「（関係副詞）〜する場所」を表す w で始まる1語を空所に入れよ。\nDo you know the restaurant (   ) Ken works on weekends?", "where", "場所を先行詞とする関係副詞 where。"),
        wr(u, 1, "「（仮定法）もし私があなたなら」を表す表現になるよう、空所に w で始まるbe動詞1語を入れよ。\nIf I (   ) you, I would ask the teacher for extra help.", "were", "仮定法過去の If I were you, ...。"),
        wr(u, 1, "「〜したほうがよいのに／〜できたらなあ」という願望を表す w で始まる動詞1語を空所に入れよ。\nI (   ) I had more free time to practice the piano.", "wish", "I wish S + 過去形 で「〜ならよいのに」。"),

        # 記述 d2 (15問)
        wr(u, 2, "「〜したに違いない（過去の推量）」を表す助動詞になるよう、空所に m で始まる1語を入れよ。\nHer umbrella is dripping wet; she (   ) have walked through the rain.", "must", "must have + 過去分詞 で「〜したに違いない」。"),
        wr(u, 2, "「〜すべきだったのに（過去の後悔）」を表す助動詞になるよう、空所に s で始まる1語を入れよ。\nWe (   ) have booked the tickets earlier; now they are sold out.", "should", "should have + 過去分詞 で「〜すべきだったのに」。", ["ought to"]),
        wr(u, 2, "「〜したはずがない（過去の強い否定推量）」を表す表現になるよう、空所に c で始まる否定形1語（短縮可）を入れよ。\nHe (   ) have finished a 400-page novel in ten minutes.", "cannot", "cannot have + 過去分詞 で「〜したはずがない」。", ["can't", "couldn't"]),
        wr(u, 2, "「まるで〜であるかのように」を表す2語の接続表現になるよう、空所に t で始まる1語を入れよ。\nHe talks as (   ) he knew everything about ancient Egypt.", "though", "as though（= as if）で「まるで〜であるかのように」。", ["if"]),
        wr(u, 2, "「〜しないように」を表す否定の目的表現になるよう、空所に n で始まる1語を入れよ。\nWalk carefully on the ice so as (   ) to slip.", "not", "so as not to V で「Vしないように」。"),
        wr(u, 2, "「BするよりはむしろAしたい」を表す表現になるよう、空所に r で始まる1語を入れよ。\nI would (   ) cook at home than eat fast food tonight.", "rather", "would rather A than B で「BするよりむしろAしたい」。"),
        wr(u, 2, "「〜という条件ならば」を表す p で始まる分詞由来の接続詞1語を空所に入れよ。\n(   ) that everyone arrives early, we can start the tour at nine.", "Provided", "Provided (that) 〜 で「もし〜ならば」。文頭なので大文字 Provided。", ["Providing"]),
        wr(u, 2, "「今や〜なのだから」を表す2語の接続表現になるよう、空所に n で始まる1語を入れよ。\n(   ) that summer vacation has begun, I can read more novels.", "Now", "Now (that) 〜 で「今や〜なので」。文頭なので大文字 Now。"),
        wr(u, 2, "「どれほど〜でも」を表す h で始まる複合関係副詞1語を空所に入れよ。\n(   ) hard the puzzle looks, don't give up too quickly.", "However", "However + 形容詞/副詞 + S + V で「どれほど〜でも」。"),
        wr(u, 2, "「（所有格の関係代名詞）その人の〜が」を表す w で始まる1語を空所に入れよ。\nShe is an author (   ) books have been translated into twenty languages.", "whose", "先行詞 an author の「本」を受ける所有格の関係代名詞 whose。"),
        wr(u, 2, "「（先行詞を含む関係代名詞）〜すること・もの」を表す w で始まる1語を空所に入れよ。\nThank you for (   ) you did to help our team succeed.", "what", "what（= that which / the thing that）。"),
        wr(u, 2, "「〜するのを避ける」を表す動詞になるよう、空所に a で始まる動詞（原形）1語を入れよ。\nTry to (   ) eating heavy meals right before bedtime.", "avoid", "avoid -ing で「〜するのを避ける」。"),
        wr(u, 2, "「〜するほかはない（せざるを得ない）」を表す表現になるよう、空所に c で始まる名詞1語を入れよ。\nThe flight was canceled, so we had no (   ) but to stay overnight.", "choice", "have no choice but to V で「Vするほかはない」。", ["alternative"]),
        wr(u, 2, "「〜して当然だ・〜する価値がある」の文脈ではなく「〜するのを習慣にしている」を表す表現になるよう、空所に r で始まる名詞1語を入れよ。\nHe makes it a (   ) to stretch for ten minutes every morning.", "rule", "make it a rule to V で「Vすることにしている（習慣にしている）」。"),
        wr(u, 2, "「（2つのうちの）どちらも〜ない」を表す n で始まる代名詞を空所に入れよ。\n(   ) of the two answers is completely accurate.", "Neither", "Neither of the two 〜 で「2つのうちどちらも〜ない」（単数扱い）。"),

        # 記述 d3 (20問)
        wr(u, 3, "「もし〜がなかったら（2語の仮定法前置詞句）」になるよう、空所に b で始まる1語を入れよ。\n(   ) for the GPS map, we would have gotten lost in the mountains.", "But", "But for 〜（＝ Without 〜）で「もし〜がなかったら」。文頭なので大文字 But。"),
        wr(u, 3, "「〜するとすぐに」を表す No sooner ... の相関接続詞になるよう、空所に t で始まる1語を入れよ。\nNo sooner had I opened the window (   ) a cool breeze blew in.", "than", "No sooner ... than 〜 で「〜するとすぐに」。"),
        wr(u, 3, "「〜するとすぐに」を表す Hardly ... の相関接続詞になるよう、空所に w で始まる1語を入れよ。\nHardly had the concert ended (   ) the audience stood up to clap.", "when", "Hardly ... when 〜 で「〜するとすぐに」。", ["before"]),
        wr(u, 3, "「〜は言うまでもなく」を表す表現になるよう、空所に l で始まる3文字の動詞を入れよ。\nHe cannot jog one kilometer, (   ) alone run a full marathon.", "let", "let alone 〜 で「〜は言うまでもなく」。"),
        wr(u, 3, "「決して〜ない」を表す3語の表現になるよう、空所に a で始まる1語を入れよ。\nThe climb was (   ) but easy; it took us six hours.", "anything", "anything but 〜 で「決して〜ない」。"),
        wr(u, 3, "「AというよりはむしろB」を表す表現になるよう、空所に m で始まる副詞1語を入れよ。\nSuccess is not so (   ) luck as steady daily effort.", "much", "not so much A as B で「AというよりむしろB」。"),
        wr(u, 3, "「〜から判断すると」を表す独立分詞構文になるよう、空所に j で始まる現在分詞1語を入れよ。\n(   ) from her cheerful voice, the interview went very well.", "Judging", "Judging from 〜 で「〜から判断すると」。"),
        wr(u, 3, "「厳密に言えば」を表す独立分詞構文になるよう、空所に s で始まる副詞1語を入れよ。\n(   ) speaking, a peanut is not a nut; it belongs to the bean family.", "Strictly", "Strictly speaking で「厳密に言えば」。"),
        wr(u, 3, "「〜にもかかわらず」を表す表現になるよう、空所に f で始まる前置詞1語を入れよ。\n(   ) all his busy schedule, he always answers student emails promptly.", "For", "For all 〜（＝ In spite of 〜）で「〜にもかかわらず」。文頭なので大文字 For。"),
        wr(u, 3, "「さもなければ」を意味する o で始まる接続副詞1語を答えよ。", "otherwise", "otherwise は「さもなければ」。"),
        wr(u, 3, "「〜するといけないから（用心して）」を表す2語の接続表現になるよう、空所に c で始まる名詞1語を入れよ。\nBring a spare battery in (   ) your phone runs out of power.", "case", "in case S + V で「〜するといけないから」。"),
        wr(u, 3, "「〜が原因で・〜のために」を表す3語の前置詞句になるよう、空所に a で始まる名詞1語を入れよ。\nThe ferry was delayed on (   ) of rough waves.", "account", "on account of 〜 で「〜が原因で・〜のために」。"),
        wr(u, 3, "「最上級を強調する『断然・はるかに』」を表す2語の表現になるよう、空所に b で始まる前置詞1語を入れよ。\nThis is (   ) far the clearest explanation in the textbook.", "by", "by far + 最上級 で「断然・はるかに」。"),
        wr(u, 3, "「（条件）〜である限り」を表す表現になるよう、空所に l で始まる形容詞1語を入れよ。\nYou may borrow my notes as (   ) as you return them by Friday.", "long", "as long as 〜 で「〜である限り」。"),
        wr(u, 3, "「（理由）なぜ〜かというと」を表す関係副詞1語を空所に入れよ。\nDo you know the reason (   ) the library closes early today?", "why", "the reason why S + V で「〜する理由」。"),
        wr(u, 3, "「（仮定法現在・倒置）もし〜がなかったら」を表す w で始まる1語を空所に入れよ。\n(   ) it not for clean water, no living creature could survive.", "Were", "Were it not for 〜 ＝ If it were not for 〜。文頭なので大文字 Were。"),
        wr(u, 3, "「（文頭）〜しないように（文語的接続詞）」を意味する l で始まる4文字の接続詞を答えよ。", "lest", "lest S (should) V で「〜しないように・〜するといけないから」。"),
        wr(u, 3, "「（仮定法・願望）〜であってほしくない／〜しないように」ではなく「〜せざるを得ない」に近い意味で、cannot help の後ろに入る「〜せずにはいられない」の構文を完成させるよう、空所に w で始まる動名詞1語を入れよ。\nI couldn't help (   ) what caused the sudden power outage.", "wondering", "cannot help -ing で「〜せずにはいられない」。wonder「〜かなと思う」の動名詞。"),
        wr(u, 3, "「〜するたびに」を意味する w で始まる複合関係副詞を答えよ。", "whenever", "whenever は「〜するときはいつでも・〜するたびに」。"),
        wr(u, 3, "「〜が何であれ・たとえ何が〜でも」を意味する w で始まる複合関係代名詞を答えよ。", "whatever", "whatever は「〜するものは何でも・たとえ何が〜でも」。"),

        # --- ○× (55問: d1=19, d2=16, d3=20 / ○=26, ×=29) ---
        # ○× d1 (19問: ○=9, ×=10)
        tf(u, 1, "「since」は「3年間（three years）」のような期間の長さの前に置き、「for」は過去の起点の前に置く。", False, "誤り。逆である。for が期間の長さ（for three years）、since が起点（since 2020 / since I was ten）の前に置く。"),
        tf(u, 1, "「by Friday」は「金曜日までに（期限）」を表し、「until Friday」は「金曜日までずっと（継続）」を表す。", True, "その通り。動作の完了期限には by、状態の継続には until を使う。"),
        tf(u, 1, "「If it will be sunny tomorrow, we will go hiking.」は条件節の時制として正しい文である。", False, "誤り。時や条件を表す副詞節（if節など）では未来のことも現在形にするため、If it is sunny tomorrow とする。"),
        tf(u, 1, "「enjoy to read books」は「本を読むのを楽しむ」という正しい英語である。", False, "誤り。enjoy は目的語に不定詞（to V）をとれず、動名詞を使って enjoy reading books とする。"),
        tf(u, 1, "「It was kind of you to help me.」のように、人の性質を表す形容詞の後ろでは意味上の主語に of を使う。", True, "その通り。kind, nice, wise, foolish などの後ろは of + 人、important, easy, hard などの後ろは for + 人。"),
        tf(u, 1, "「much」や「far」は比較級の前に置いて「ずっと・はるかに」という意味を強めることができる。", True, "その通り。much taller, far better のように使う。very は比較級を強めない。"),
        tf(u, 1, "「There used to be a pond here.」は「今もここに池がある」という意味である。", False, "誤り。used to 〜 は「以前は〜だった（が今はそうではない）」という過去との対比を表す。"),
        tf(u, 1, "「Although it rained, we went out.」の Although を Because に変えても意味は同じである。", False, "誤り。Although は「〜だけれども（譲歩）」、Because は「〜なので（理由）」であり意味が異なる。"),
        tf(u, 1, "「had better」の否定形は「had better not + 動詞の原形」である。", True, "その通り。You had better not stay up late. のように not を better の直後に置く。"),
        tf(u, 1, "「make + O + to V」のように、使役動詞 make の能動態では目的語の後ろに必ず to をつける。", False, "誤り。使役動詞 make / let / have の能動態は原形不定詞（make + O + V）をとる。"),
        tf(u, 1, "「If I were a bird, I could fly to you.」の were は現在の事実に反する仮定法過去である。", True, "その通り。仮定法過去では主語が I や三人称単数でも be動詞に were を使うのが標準である。"),
        tf(u, 1, "「This is the town which I was born.」は関係詞の使い方として文法的に完全である。", False, "誤り。後ろの文 I was born は完全な文（in the town が欠けている）なので、関係副詞 where または in which とする必要がある。"),
        tf(u, 1, "「as soon as」は「〜するとすぐに」という意味の接続詞である。", True, "その通り。As soon as I get there, I'll call you. のように使う。"),
        tf(u, 1, "「It takes two hours to walk there.」の主語には「I」を置くのが英語の基本語順である。", False, "誤り。時間がかかることを表すときは形式主語の It を置き、It takes 人 + 時間 + to V とする。"),
        tf(u, 1, "「both A and B」が主語になるとき、動詞は常に複数扱いになる。", True, "その通り。Both Ken and Mai are in the library. のように複数形を使う。"),
        tf(u, 1, "「too heavy to carry」は「とても重いので簡単に運べる」という意味である。", False, "誤り。too ... to V は「〜すぎてVできない」（否定的な意味）である。"),
        tf(u, 1, "「in order to V」は「Vするために」という目的を表す表現である。", True, "その通り。so as to V とほぼ同義である。"),
        tf(u, 1, "「Either my parents or my sister is at home now.」のように、either A or B が主語のとき動詞は近い方の B に合わせる。", True, "その通り。B（my sister）が単数なので単数動詞 is を用いる。"),
        tf(u, 1, "「I wish I could play the guitar.」は「ギターが弾けたらいいのになあ（今は弾けない）」という意味である。", True, "その通り。I wish + 仮定法過去は現在の事実に反する願望を表す。"),

        # ○× d2 (16問: ○=8, ×=8)
        tf(u, 2, "「must have + 過去分詞」は「（過去に）〜したに違いない」という強い推量を表す。", True, "その通り。義務ではなく過去に対する確信度の高い推量である。"),
        tf(u, 2, "「should have + 過去分詞」は「〜したはずだ（確信）」のみを表し、後悔の意味にはならない。", False, "誤り。should have + 過去分詞は「（過去に）〜すべきだったのに（実際はしなかった）」という後悔・非難を表すことが多い。"),
        tf(u, 2, "「remember to lock the door」は「（過去に）ドアに鍵をかけたことを覚えている」という意味である。", False, "誤り。remember to V は「（これから）忘れずにVする」。過去の記憶は remember -ing（remember locking the door）。"),
        tf(u, 2, "「stop to smoke」と「stop smoking」はまったく同じ意味である。", False, "誤り。stop to smoke は「タバコを吸うために立ち止まる」、stop smoking は「喫煙をやめる」。"),
        tf(u, 2, "「He arrived late, that made us worried.」のように、非制限用法（カンマの後ろ）で that を使うことができる。", False, "誤り。カンマの直後の非制限用法では関係代名詞 that は使えず、which や who を使う。"),
        tf(u, 2, "「The population of Tokyo is larger than that of Osaka.」の that は population を指している。", True, "その通り。比較文で単数名詞を繰り返さないために that を使う。"),
        tf(u, 2, "「With his eyes closed」は「目を閉じた状態で」という付帯状況を表す正しい表現である。", True, "その通り。目は「閉じられる」受動の関係なので過去分詞 closed を使う。"),
        tf(u, 2, "「I am used to get up early.」は「私は早起きすることに慣れている」という正しい文である。", False, "誤り。be used to の to は前置詞なので、後ろは動名詞 getting up（I am used to getting up early.）とする。"),
        tf(u, 2, "「suggest that he goes home」のように、suggest の that節内の動詞には必ず三人称単数の -s をつける。", False, "誤り。提案・要求の suggest that S (should) + 原形 の節内では原形（go）または should go を使うのが標準。"),
        tf(u, 2, "「Neither A nor B」が主語のとき、動詞の単数・複数は B に一致させる。", True, "その通り。Neither you nor she is wrong. のように近い方の主語に合わせる。"),
        tf(u, 2, "「I have my hair cut once a month.」は「月に一度髪を切ってもらう」という意味になる。", True, "その通り。have + O（もの）+ 過去分詞 で「Oを〜してもらう（使役・受動関係）」。"),
        tf(u, 2, "「The last person to break a promise」は「最後に約束を破る人、つまり必ず約束を破る人」という意味である。", False, "誤り。the last person to V は「最もVしそうにない人・決してVしない人」という意味である。"),
        tf(u, 2, "「would rather stay than go」は「行くよりむしろ残りたい」という意味である。", True, "その通り。would rather A than B で「BするよりはむしろAしたい」。"),
        tf(u, 2, "「I bought two shirts; one is white, and another is black.」の another は2つのうちのもう1枚として適切である。", False, "誤り。2つのうちの「残りのもう1つ（特定）」には the other を使う。another は「（さらに）別の1つ」。"),
        tf(u, 2, "「However difficult it may be」は「どれほどそれが難しくても」という譲歩を表す。", True, "その通り。However + 形容詞/副詞 + S + (may) V の構文である。"),
        tf(u, 2, "「Provided that 〜」は「たとえ〜だとしても（逆接）」という意味でのみ使われる。", False, "誤り。Provided (that) 〜 は「もし〜ならば・〜という条件で」という条件を表す。"),

        # ○× d3 (20問: ○=9, ×=11)
        tf(u, 3, "「No sooner had I arrived than it started raining.」は「私が到着するやいなや雨が降り始めた」という意味である。", True, "その通り。No sooner ... than 〜 は Hardly ... when 〜 と同義の慣用表現。"),
        tf(u, 3, "「Not only he speaks English, but also French.」は文頭否定語の倒置ルールとして正しい語順である。", False, "誤り。Not only が文頭に出たら主節は疑問文と同じ倒置語順（Not only does he speak English, ...）になる。"),
        tf(u, 3, "「But for your help, I would have failed.」の But for は「もし〜がなかったら」という意味である。", True, "その通り。Without your help と同じ意味で仮定法とともによく使う。"),
        tf(u, 3, "「anything but easy」は「とても簡単だ」という意味である。", False, "誤り。anything but 〜 は「決して〜ではない」（= not easy at all）。「〜にすぎない」は nothing but。"),
        tf(u, 3, "「cannot be too careful」は「注意しすぎるということはない、つまりどれほど注意してもしすぎることはない」という意味である。", True, "その通り。最大限の注意が必要であることを表す定番構文。"),
        tf(u, 3, "「Much to my surprise」は「私の驚きがほとんどないことに（まったく驚かずに）」という意味である。", False, "誤り。much to one's + 感情名詞 で「大いに〜したことに」という意味（ここでは「大変驚いたことに」）になる。"),
        tf(u, 3, "「Young as he is, he knows a great deal.」の as は「〜だけれども（譲歩）」を意味する。", True, "その通り。形容詞/名詞 + as + S + V で譲歩を表す倒置構文である。"),
        tf(u, 3, "「She can't drive, let alone fly a plane.」は「彼女は車を運転できないが、飛行機なら操縦できる」という意味である。", False, "誤り。let alone 〜 は「〜は言うまでもなく（なおさらできない）」という意味。"),
        tf(u, 3, "「Judging from the dark clouds, it may rain soon.」のように、慣用的な独立分詞構文では主節の主語と一致しなくてもよい。", True, "その通り。Judging from 〜, Generally speaking, Strictly speaking などは慣用表現として独立して使う。"),
        tf(u, 3, "「not so much A as B」は「BというよりはむしろA」という意味である。", False, "誤り。逆である。not so much A as B は「AというよりはむしろB（＝ B rather than A）」。"),
        tf(u, 3, "「Only then did I understand the truth.」のように、Only を含む副詞句が文頭に出ると主節で倒置が起きる。", True, "その通り。Only then / Only by -ing / Only after ... が文頭に来ると疑問文語順になる。"),
        tf(u, 3, "「I went to the station, only to find the train had left.」は「電車が出発しているのを見つけるためだけに駅へ行った」という意味である。", False, "誤り。only to V は「〜したが（期待に反して）結局…に終わった」という結果の不定詞である。"),
        tf(u, 3, "「nothing if not honest」は「何よりもまず正直だ（極めて正直だ）」という意味である。", True, "その通り。強い肯定を表す英語特有の慣用表現。"),
        tf(u, 3, "「For all his efforts, he didn't succeed.」は「努力がまったく足りなかったため成功しなかった」という意味である。", False, "誤り。For all 〜 は「〜にもかかわらず」（= In spite of 〜）という意味である。"),
        tf(u, 3, "「on account of 〜」は「〜のために・〜が原因で」という意味で、because of と同義である。", True, "その通り。On account of heavy fog, the flight was delayed. のように使う。"),
        tf(u, 3, "「in case it rains」は「雨が降った場合だけ（雨が降らない限り行かない）」という意味である。", False, "誤り。in case 〜 は「〜するといけないから（万一〜の場合に備えて）」という意味である。"),
        tf(u, 3, "「lest S should V」は「〜しないように・〜するといけないから」という否定の目的を表す。", True, "その通り。for fear that S should V に近い文語的な表現である。"),
        tf(u, 3, "「the way how she solved it」のように、関係副詞において way と how は常に並べて使う。", False, "誤り。現代英語では the way S V または how S V のどちらか一方を使い、the way how とは並べない。"),
        tf(u, 3, "「She has no choice but to wait.」は「彼女は待つしかない」という意味である。", True, "その通り。have no choice but to V ＝ 「Vするほかない」。"),
        tf(u, 3, "「The more we learn, the less we know.」では、前半・後半とも必ず最上級を使う。", False, "誤り。the + 比較級, the + 比較級 構文なので、どちらも比較級（more, less）を使う。"),
    ]
    return items


def build_all_questions() -> list[dict]:
    """全797問を構築し、連番ID `bk-eigo_c1-0001`〜`bk-eigo_c1-0797` を付与する。"""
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

    for path in EXISTING_FILES:
        qs = json.loads(path.read_text(encoding="utf-8"))["questions"]
        for q in qs:
            existing_ids.add(q["id"])
            existing_q_norm[_norm_text(q["question"])] = q["id"]
            if q.get("subjectId") == SUBJECT_ID:
                existing_subject_items.append(q)
                eb = _extract_en_body(q["question"])
                if len(eb) >= 20:
                    existing_en_bodies[eb] = q["id"]

    questions = build_all_questions()

    seen_ids: set[str] = set()
    seen_q_norm: dict[str, str] = {}
    seen_en_bodies: dict[str, str] = {}
    id_re = re.compile(r"^bk-eigo_c1-\d{4}$")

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

    # Node.js Handwriting.normalizeAnswer() による記述チェック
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

