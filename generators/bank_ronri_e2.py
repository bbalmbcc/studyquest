"""論理表現Ⅱ（ronri_e2）拡張バンク問題生成スクリプト（797問: d1=273, d2=258, d3=266）。"""

from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SUBJECTS_PATH = ROOT_DIR / "data" / "subjects.json"
EXISTING_FILES = [
    ROOT_DIR / "data" / "questions.json",
    ROOT_DIR / "data" / "questions_common_test.json",
    ROOT_DIR / "data" / "questions_science_past.json",
    ROOT_DIR / "data" / "questions_highschool.json",
]
OUTPUT_PATH = ROOT_DIR / "data" / "questions_bank_ronri_e2.json"

SUBJECT_ID = "ronri_e2"
TARGET_TOTAL = 797
TARGET_DIFFS = {1: 273, 2: 258, 3: 266}
TARGET_UNIT_DIFFS = {
    "ronri_e2-u1": {1: 92, 2: 85, 3: 89},
    "ronri_e2-u2": {1: 91, 2: 86, 3: 88},
    "ronri_e2-u3": {1: 90, 2: 87, 3: 89},
}

FORBIDDEN_CONTEXT_REFS = (
    "次の文章",
    "次の文の",
    "次の表",
    "下の図",
    "右の図",
    "左の図",
    "傍線部",
    "下線部",
    "図1",
    "図2",
    "上記の表",
)


def _stable_shuffle(items: list[str], key: str) -> list[str]:
    """問題文のSHA-256ハッシュをシードとして選択肢を決定論的にシャッフルする。"""
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    rng = random.Random(int(digest[:16], 16))
    copied = list(items)
    rng.shuffle(copied)
    return copied


def mc(
    unit_id: str,
    difficulty: int,
    question: str,
    answer: str,
    distractors: tuple[str, str, str] | list[str],
    explanation: str,
) -> dict:
    """4択問題（選択）の辞書を生成する。"""
    choices_raw = [answer, *distractors]
    if len(choices_raw) != 4 or len(set(choices_raw)) != 4:
        raise ValueError(f"選択肢が4つ一意ではありません: {question} -> {choices_raw}")
    if any(not c.strip() for c in choices_raw):
        raise ValueError(f"空の選択肢があります: {question}")
    return {
        "subjectId": SUBJECT_ID,
        "unitId": unit_id,
        "type": "選択",
        "difficulty": difficulty,
        "question": question,
        "answer": answer,
        "choices": _stable_shuffle(choices_raw, question),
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
    """記述問題の辞書を生成する。"""
    if not answer.strip():
        raise ValueError(f"空の正解があります: {question}")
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
        clean_alts = [a for a in dict.fromkeys(alts) if a.strip() and a != answer]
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
    """○×問題の辞書を生成する。"""
    return {
        "subjectId": SUBJECT_ID,
        "unitId": unit_id,
        "type": "○×",
        "difficulty": difficulty,
        "question": question,
        "answer": "○" if is_true else "×",
        "explanation": explanation,
    }


def _norm_text(s: str) -> str:
    """重複比較用に空白・大小文字を正規化した文字列を返す。"""
    s = s.lower()
    s = re.sub(r"\s+", "", s)
    return s


def _has_wr_leak(question_text: str, target: str) -> bool:
    """記述問題の正答・別解が問題文中にリークしていないか判定する。"""
    q_low = question_text.lower()
    t_low = target.strip().lower()
    if not t_low:
        return True
    if re.fullmatch(r"[a-z]+", t_low):
        if re.search(rf"(?<![a-z]){re.escape(t_low)}(?![a-z])", q_low):
            return True
    else:
        if t_low in q_low:
            return True
    if len(t_low) >= 3 and t_low in q_low:
        return True
    return False


def _build_u1() -> list[dict]:
    """ronri_e2-u1（仮定法）の問題266問（d1=92, d2=85, d3=89）を構築する。"""
    u = "ronri_e2-u1"
    items: list[dict] = [
        # === 難易度1: 92問 (選択44, 記述25, ○×23) ===
        # --- 選択 (44問) ---
        mc(u, 1, "空所に入る最も適切な語を選べ。\nIf I (   ) the mayor of this town, I would build more public libraries for students.", "were", ("am", "will be", "have been"), "現在の事実に反する仮定法過去なので、if節のbe動詞には主語を問わず were（口語では was も可）を用いる。"),
        mc(u, 1, "意味が通るように、空所に入る最も適切な表現を選べ。\nIf my sister lived closer to the university, she (   ) visit our grandparents every weekend.", "could", ("can", "will", "shall"), "現在の事実に反する仮定法過去の帰結節では「助動詞の過去形（would/could/might）+ 動詞の原形」を使う。"),
        mc(u, 1, "会話の文脈に合うように、空所を補う最も適切な語を選べ。\nIf Ken (   ) more free time on weekdays, he would join the astronomy club.", "had", ("has", "have", "having"), "帰結節が would join なので現在の仮定を表す仮定法過去であり、if節の動詞は過去形 had にする。"),
        mc(u, 1, "仮定法過去の文が完成するように、空所に入る適切な形を選べ。\nIf there (   ) no traffic jams on the highway, we could reach the harbor in an hour.", "were", ("are", "is", "will be"), "現在の事実に反する仮定法過去の there 構文では、If there were ~ の形をとる。"),
        mc(u, 1, "空所に当てはまる最も適切な動詞の形を選べ。\nIf I knew her email address, I (   ) her the updated concert schedule right now.", "would send", ("will send", "sent", "send"), "if節が過去形 knew なので仮定法過去。帰結節は would + 動詞の原形（would send）にする。"),
        mc(u, 1, "自然な英文になるように、空所に入る最も適切な語句を選べ。\nIf it (   ) raining so heavily right now, we could eat lunch on the wooden terrace.", "weren't", ("isn't", "wasn't being", "won't be"), "現在の事実に反する仮定法過去の進行形は If it weren't -ing で「もし今〜していなければ」を表す。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nI wish I (   ) play the cello as smoothly as my music teacher does.", "could", ("can", "may", "will"), "I wish + 仮定法過去 で「（今）〜できればいいのに」という現在の願望を表す。can の過去形 could を選ぶ。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な形を選べ。\nI wish our apartment (   ) a sunny balcony where we could grow fresh herbs.", "had", ("has", "have", "will have"), "「今ベランダがあればいいのに」という現在の事実に反する願望なので、I wish 節の動詞は過去形 had にする。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nMy younger brother wishes he (   ) tall enough to reach the top shelf in the kitchen.", "were", ("is", "will be", "has been"), "I wish の後ろで現在の状態についての願望を述べるときは仮定法過去（were）を用いる。"),
        mc(u, 1, "対話の流れに合うように、空所を補う最も適切な形を選べ。\nIf you (   ) to the workshop yesterday, you would have met the famous architect.", "had come", ("came", "come", "have come"), "yesterday と過去の時点が示されており、帰結節も would have met のため仮定法過去完了（If S had + 過去分詞）にする。"),
        mc(u, 1, "過去の事実に反する仮定を表すため、空所に入る最も適切な語句を選べ。\nIf the rescue helicopter had arrived ten minutes later, the climbers (   ) in serious danger.", "would have been", ("would be", "will have been", "had been"), "if節が had arrived（仮定法過去完了）なので、帰結節は would have + 過去分詞（would have been）となる。"),
        mc(u, 1, "空所に当てはまる最も適切な形を選べ。\nIf Maria had checked the weather forecast, she (   ) her folding umbrella at home.", "wouldn't have left", ("wouldn't leave", "didn't leave", "won't leave"), "過去の事実（傘を忘れた）と反対の仮定なので、仮定法過去完了の否定形 wouldn't have left を選ぶ。"),
        mc(u, 1, "文意に合うように、空所に入る最も適切な表現を選べ。\nIf he had saved part of his allowance last year, he (   ) that bicycle last month.", "could have bought", ("could buy", "bought", "can buy"), "last year / last month と過去のことなので、仮定法過去完了の帰結節 could have bought が正しい。"),
        mc(u, 1, "空所に入る最も適切な語句を選べ。\nI wish I (   ) harder for the biology quiz before the summer break.", "had studied", ("studied", "study", "would study"), "夏休み前の過去に対する後悔「〜しておけばよかったのに」は I wish + had + 過去分詞 で表す。"),
        mc(u, 1, "後悔の気持ちを表すように、空所に入る最も適切な表現を選べ。\nRina wishes she (   ) so much money on snacks at the amusement park yesterday.", "hadn't spent", ("didn't spend", "wouldn't spend", "hasn't spent"), "yesterday の出来事に対する後悔なので、I wish 節に仮定法過去完了の否定 hadn't spent を置く。"),
        mc(u, 1, "空所に入る最も適切な接続詞句を選べ。\nHe talks about ancient Rome (   ) he had actually walked through its streets.", "as if", ("even if", "only if", "what if"), "「まるで〜であるかのように」を表す仮定法表現は as if（または as though）である。"),
        mc(u, 1, "正しい仮定法の文になるように、空所に入る最も適切な語を選べ。\nThe old dog behaves as though it (   ) still a playful little puppy.", "were", ("is", "will be", "has been"), "主節が現在形 behaves で「まるで今も子犬であるかのように」と現在の事実に反する仮定なので were を選ぶ。"),
        mc(u, 1, "空所を補う最も適切な表現を選べ。\n(   ) your generous advice, I could not finish this science project on schedule.", "Without", ("Despite", "Instead of", "Because of"), "「もしあなたの助言がなければ」という仮定の条件を表す前置詞は Without（= If it were not for）である。"),
        mc(u, 1, "「もし太陽の光がなければ、地球上に植物は育たないだろう」という意味になる表現を選べ。\n(   ) sunlight, green plants could not grow anywhere on Earth.", "But for", ("Except for", "As for", "Owing to"), "But for + 名詞 で「もし〜がなければ」（= Without）という仮定法の条件節の代用になる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nIt is time we (   ) our classroom before the evening club meeting begins.", "cleaned", ("clean", "will clean", "have cleaned"), "It is time (that) S + 過去形 で「そろそろSが〜する時間だ」を表す。"),
        mc(u, 1, "仮定法過去の慣用表現として、空所に入る最も適切な語を選べ。\nLook at the clock! It is high time you (   ) ready for bed.", "got", ("get", "will get", "have got"), "It is high time + S + 動詞の過去形 で「とうに〜してよいころだ」。get の過去形 got を選ぶ。"),
        mc(u, 1, "仮定法現在をとる文として、空所に入る最も適切な形を選べ。\nThe coach suggested that every player (   ) plenty of water during the summer camp.", "drink", ("drinks", "drank", "to drink"), "suggest（提案する）+ that + S + (should) + 動詞の原形。主語が三人称単数でも原形 drink を使う。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な動詞の形を選べ。\nOur doctor recommended that my grandfather (   ) salt in his daily meals.", "reduce", ("reduces", "reduced", "reducing"), "recommend（勧める）の that 節内は仮定法現在となり、動詞の原形 reduce（should reduce）を置く。"),
        mc(u, 1, "空所に入る最も適切な語句を選べ。\nIf I (   ) a little more fluent in Spanish, I could ask the shopkeeper directly.", "were", ("am", "had been", "would be"), "帰結節が could ask（仮定法過去）であるため、if節の be 動詞は仮定法過去の were にする。"),
        mc(u, 1, "意味が通るように、空所に入る最も適切な表現を選べ。\nIf Sarah hadn't missed the morning ferry, she (   ) the opening ceremony in time.", "would have attended", ("would attend", "attended", "will attend"), "if節が hadn't missed なので仮定法過去完了。帰結節は would have attended になる。"),
        mc(u, 1, "空所に入る最も適切な助動詞を選べ。\nWithout clean drinking water, people (   ) not survive for more than a few days.", "could", ("can", "will", "shall"), "Without ~ が仮定の条件（「もし〜がなければ」）を表すため、帰結節には助動詞の過去形 could を用いる。"),
        mc(u, 1, "正しい仮定法表現になるように、空所に入る語を選べ。\nShe smiled warmly at the stranger as if she (   ) him for many years.", "had known", ("knows", "knew", "would know"), "主節が過去形 smiled で、それより前の時点から「ずっと知っているかのように」と表すときは仮定法過去完了 had known を使う。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nI wish my hometown (   ) a modern indoor swimming pool like this one.", "had", ("has", "having", "would have been"), "現在の事実に反する願望を表す I wish 節では、一般動詞は過去形 had を用いる。"),
        mc(u, 1, "空所を補う最も適切な動詞の形を選べ。\nIf the museum stayed open until nine at night, more workers (   ) visit after work.", "might", ("may", "will", "can"), "if節が過去形 stayed なので仮定法過去。帰結節には助動詞の過去形 might（〜かもしれない）を用いる。"),
        mc(u, 1, "仮定法過去完了が完成するように、空所に入る最も適切な語句を選べ。\nIf the driver (   ) the warning sign earlier, the delivery truck would not have skidded.", "had noticed", ("noticed", "notices", "would notice"), "帰結節が would not have skidded なので、過去の事実に反する仮定法過去完了の if節（had noticed）が必要。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nIt is about time the city council (   ) a safer bicycle lane along the river.", "built", ("builds", "build", "will build"), "It is about time S + 過去形 で「そろそろ〜してもよいころだ」。build の過去形 built を選ぶ。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な動詞の形を選べ。\nThe school nurse insisted that the injured student (   ) still on the bench.", "stay", ("stays", "stayed", "to stay"), "insist（〜するよう強く求める）+ that + S + (should) + 原形 の仮定法現在。stay を選ぶ。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nI would rather you (   ) the classroom windows open during the afternoon break.", "left", ("leave", "will leave", "to leave"), "would rather + S + 動詞の過去形 で「Sに〜してほしいのだが」という現在の願望を表す。"),
        mc(u, 1, "自然な英文になるように、空所に入る最も適切な語を選べ。\nIf we (   ) wings like swallows, we could fly across the blue ocean.", "had", ("have", "will have", "had had"), "現在の事実に反する仮定（「もし翼があれば〜できるのに」）なので、if節は過去形 had を用いる。"),
        mc(u, 1, "空所に入る最も適切な語句を選べ。\nIf my father (   ) the early flight, he would have arrived in Sapporo before noon.", "had caught", ("caught", "catches", "would catch"), "帰結節が would have arrived（仮定法過去完了）なので、if節も過去完了形 had caught にする。"),
        mc(u, 1, "文意に合うように、空所に入る最も適切な語を選べ。\nIf only I (   ) the answer to that difficult physics question right now!", "knew", ("know", "will know", "have known"), "If only + 仮定法過去 で「今〜でありさえすればなあ」という強い願望を表す。"),
        mc(u, 1, "空所に入る最も適切な語句を選べ。\nBut for the thick fog on the mountain road, we (   ) the summit before sunset.", "could have reached", ("could reach", "reached", "can reach"), "山頂に着けなかった過去の結果に対して「霧がなければ到達できただろうに」と述べるため、could have reached を選ぶ。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nYou look pale; you talk as if you (   ) a ghost in the hallway.", "had seen", ("see", "will see", "would see"), "「まるで幽霊を見たかのように」と現在の発話時点より前の経験に例えるため、仮定法過去完了 had seen が自然。"),
        mc(u, 1, "仮定法過去の基本文として、空所に入る最も適切な語を選べ。\nIf there were more benches in the park, elderly visitors (   ) rest comfortably.", "could", ("can", "will", "do"), "If there were ~ の仮定法過去に対応する帰結節の助動詞は過去形 could になる。"),
        mc(u, 1, "空所に入る最も適切な語句を選べ。\nI wish we (   ) the tickets for the jazz concert two weeks ago.", "had bought", ("bought", "buy", "would buy"), "two weeks ago という過去の時点に関する後悔なので、I wish 節は過去完了形 had bought を用いる。"),
        mc(u, 1, "正しい仮定法現在の文を作るため、空所に入る語を選べ。\nThe committee proposed that the annual festival (   ) held in early November.", "be", ("is", "was", "being"), "propose that S (should) be ~ の仮定法現在。受動態でも be 動詞の原形 be をそのまま用いる。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nIf you had watered the tomato plants regularly, they (   ) so quickly.", "wouldn't have withered", ("wouldn't wither", "didn't wither", "won't wither"), "過去の水やりを怠った結果（枯れてしまった）への仮定なので、仮定法過去完了 wouldn't have withered が適切。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な語を選べ。\nIf this old typewriter worked properly, I (   ) let you borrow it for your novel.", "would", ("will", "shall", "am"), "if節が過去形 worked なので仮定法過去。帰結節は would + 動詞の原形（let）にする。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nMy parents demanded that my brother (   ) home before nine every evening.", "return", ("returns", "returned", "to return"), "demand（要求する）+ that + S + (should) + 原形 の仮定法現在。return を選ぶ。"),

        # --- 記述 (25問) ---
        wr(u, 1, "「もし私が鳥なら、あの島へ飛んでいけるのに」となるように、仮定法のbe動詞1語を空所に入れよ。\nIf I (   ) a bird, I could fly to that distant island.", "were", "現在の事実に反する仮定法過去のif節では、主語が I でも be 動詞に were を用いるのが標準である。", ["was"]),
        wr(u, 1, "「もし十分な時間があれば、その美術館を訪れるだろうに」となるように、空所に助動詞1語を入れよ。\nIf I had enough time today, I (   ) visit the art museum.", "would", "仮定法過去の帰結節では助動詞の過去形 would（または could / might）+ 原形を用いる。"),
        wr(u, 1, "「もっと早く家を出発していれば、急行列車に乗れたのに」となるように、空所に2語を入れよ。\nIf we (   ) home earlier, we could have caught the express train.", "had left", "過去の事実に反する仮定法過去完了のif節は「had + 過去分詞（had left）」となる。"),
        wr(u, 1, "「今フランス語が流暢に話せたらなあ」という意味になるように、空所に助動詞の過去形1語を入れよ。\nI wish I (   ) speak French fluently right now.", "could", "I wish + S + could + 原形 で「今〜できればいいのに」という現在の能力への願望を表す。"),
        wr(u, 1, "「あのとき彼の忠告を聞いておけばよかったのに」となるように、空所に2語を入れよ。\nI wish I (   ) to his advice at that time.", "had listened", "過去の事実に反する後悔「〜しておけばよかった」は I wish + had + 過去分詞（had listened）で表す。"),
        wr(u, 1, "「もしあなたの助けがなければ、この課題を終えられなかっただろう」となるように、wで始まる前置詞1語を空所に入れよ。\n(   ) your kind help, I could not have finished this assignment.", "Without", "Without + 名詞 で「もし〜がなければ／なかったら」を表す仮定法の条件語句になる。"),
        wr(u, 1, "「もし水がなければ、地球上の生物は生きていけないだろう」となるように、空所に前置詞1語を入れよ。\nBut (   ) water, living things on Earth could not survive.", "for", "But for + 名詞 で「もし〜がなければ」（= Without）を表す重要表現である。"),
        wr(u, 1, "「もうそろそろ出発する時間だ」という意味になるように、[ ]内の動詞を適切な形にして1語入れよ。\nIt is high time that we (   ) for the airport. [leave]", "left", "It is high time (that) S + 動詞の過去形 で「とうに〜する時間だ」。leave の過去形は left。"),
        wr(u, 1, "「彼女はまるで昔からその町を知っているかのように話す」となるように、空所に2語を入れよ。\nShe talks (   ) she had known the town for a long time.", "as if", "「まるで〜であるかのように」を表す接続詞句は as if（または as though）である。", ["as though"]),
        wr(u, 1, "「医者は彼が毎日8時間眠るよう勧めた」となるように、sで始まる「眠る」を表す動詞の原形1語を空所に入れよ。\nThe doctor recommended that he (   ) eight hours every night.", "sleep", "recommend that S (should) + 動詞の原形 の仮定法現在なので、主語が he でも原形 sleep になる。", ["should sleep"]),
        wr(u, 1, "「もし私があなたの立場なら、その素晴らしい申し出を受け入れるだろう」となるように、空所に名詞1語を入れよ。\nIf I were in your (   ), I would accept that wonderful offer.", "shoes", "be in one's shoes（または place）で「人の立場にいる」を表す慣用表現。", ["place"]),
        wr(u, 1, "「もし昨日雨が降っていなければ、私たちは山へハイキングに行けただろうに」となるように、空所に2語を入れよ。\nIf it (   ) rained yesterday, we could have gone hiking in the mountains.", "hadn't", "yesterday の事実に反する否定の仮定法過去完了は If it hadn't + 過去分詞（または had not）となる。", ["had not"]),
        wr(u, 1, "「もし彼がもっと注意深ければ、そんなミスをしないだろうに」となるように、空所に助動詞の否定短縮形1語を入れよ。\nIf he were more careful, he (   ) make such a careless mistake.", "wouldn't", "仮定法過去の帰結節の否定形は「wouldn't（または couldn't）+ 原形」で表す。", ["would not"]),
        wr(u, 1, "「君が今ここにいてくれたらなあ」という強い願望を表すため、空所に英語1語を入れよ。\nIf (   ) you were here with us right now!", "only", "If only + 仮定法 で「〜でありさえすればなあ」という強い願望を表す。"),
        wr(u, 1, "「君には今日そこへ行かないでほしいのだが」となるように、[ ]内の動詞を適切な形にして1語入れよ。\nI would rather you (   ) go there today. [do]", "didn't", "would rather + S + 過去形 で「Sに〜してほしい（してほしくない）」。否定は didn't + 原形。", ["did not"]),
        wr(u, 1, "「彼はまるで自分が王様であるかのように振る舞う」となるように、空所に仮定法のbe動詞1語を入れよ。\nHe behaves as though he (   ) a king.", "were", "現在の事実に反する例えを表す as though 節の be 動詞は were を用いる。", ["was"]),
        wr(u, 1, "「もしその橋が去年壊れていなければ、今ごろここを通れたのに」となるように、空所に助動詞の過去形1語を入れよ。\nIf the bridge had not collapsed last year, we (   ) cross it right now.", "could", "帰結節が right now（現在）の内容なので仮定法過去の could + 原形 を用いる。"),
        wr(u, 1, "「先生は私たちが図書館で静かにするよう強く求めた」となるように、状態を表す動詞（am/is/are の原形）1語を空所に入れよ。\nThe teacher insisted that everyone (   ) quiet in the library.", "be", "insist that S (should) + 動詞の原形 の仮定法現在なので be を入れる。", ["should be"]),
        wr(u, 1, "「もし十分な資金があれば、この古い劇場を修理できるのに」となるように、[ ]内の動詞を適切な形にして1語入れよ。\nIf we (   ) enough funds, we could repair this historic theater. [have]", "had", "現在の事実に反する仮定法過去のif節は動詞の過去形 had にする。"),
        wr(u, 1, "「もし彼女の励ましがなかったら、私は決勝戦をあきらめていただろう」となるように、空所に2語を入れよ。\nIf it (   ) been for her encouragement, I would have given up the final match.", "hadn't", "If it hadn't been for ~（または had not）で「もし〜がなかったら」を表す。", ["had not"]),
        wr(u, 1, "「この古い地図を持っていなければ、森の中で道に迷っていたかもしれない」となるように、空所に助動詞1語を入れよ。\nWithout this old map, we (   ) have gotten lost in the forest.", "might", "「〜していたかもしれない」という過去の推量の仮定法過去完了では might（または could）+ have + 過去分詞を使う。", ["could", "would"]),
        wr(u, 1, "「もうそろそろ宿題を始めるころだ」となるように、空所に形容詞1語を入れよ。\nIt is (   ) time you started doing your homework.", "high", "It is high time (または about time) S + 過去形 で「とうに〜してよいころだ」。", ["about"]),
        wr(u, 1, "「あの列車に乗っていれば、今ごろ東京に着いているはずだ」となるように、空所に2語を入れよ。\nIf she (   ) that train, she would be in Tokyo by now.", "had taken", "「（過去に）乗っていれば」という条件なので、if節は仮定法過去完了 had taken（または had caught）を用いる。", ["had caught"]),
        wr(u, 1, "「その委員会は新しい規則が来月から実施されるよう提案した」となるように、空所に助動詞1語を入れよ。\nThe committee proposed that the new rule (   ) take effect next month.", "should", "propose that S should + 原形 の仮定法現在。ここでは空所に should を補う。"),
        wr(u, 1, "「もし明日の天気予報が晴れだったら、海辺でピクニックができるのに」となるように、空所に仮定法のbe動詞1語を入れよ。\nIf tomorrow (   ) sunny, we could enjoy a picnic by the sea.", "were", "現在の想像や実現しにくい仮定法過去のif節では be 動詞に were を用いる。", ["was"]),

        # --- ○× (23問) ---
        tf(u, 1, "「If I am rich, I would travel around the world.」は仮定法過去の正しい英文である。", False, "現在の事実に反する仮定法過去では、if節のbe動詞は現在形 am ではなく過去形 were（または was）にする必要がある。"),
        tf(u, 1, "「I wish I could speak Italian fluently.」は「今イタリア語を流暢に話せたらよいのに」という現在の事実に反する願望を表す正しい文である。", True, "I wish + S + 助動詞の過去形/動詞の過去形 で現在の事実に反する願望を表す。"),
        tf(u, 1, "「If he had left earlier, he would catch the first bus.」は「もっと早く出ていれば始発バスに乗れたのに」という過去の仮定として正しい。", False, "過去の事実に反する仮定法過去完了の帰結節は would catch ではなく would have caught にしなければならない。"),
        tf(u, 1, "「Without electricity, modern life would be unimaginable.」の Without は「もし電気がなければ」という仮定の条件を表している。", True, "Without + 名詞 は仮定法の条件節（If it were not for electricity）と同じ働きをする。"),
        tf(u, 1, "「It is high time we go home.」は「もうそろそろ家に帰る時間だ」を表す文法的に正しい文である。", False, "It is high time (that) S + 動詞の過去形（went）とするのが仮定法のルールであり、現在形 go は誤り。"),
        tf(u, 1, "「She talks as if she knew everything about the accident.」は「彼女はまるでその事故について何でも知っているかのように話す」という正しい仮定法の文である。", True, "主節の現在形 talks と同時点（現在）の事実に反する例えなので、as if 節には仮定法過去 knew を用いる。"),
        tf(u, 1, "「I wish I studied harder when I was in junior high school.」は「中学生のときもっと勉強しておけばよかった」を表す正しい文である。", False, "過去の事実（中学生のとき）に対する後悔なので、I wish 節は過去形 studied ではなく過去完了形 had studied にする。"),
        tf(u, 1, "「But for your timely warning, we would have fallen into the trap.」の But for は「もし〜がなかったら」という意味を表す。", True, "But for + 名詞 は「もし〜がなければ／なかったら」を表す仮定法の重要表現である。"),
        tf(u, 1, "「The doctor suggested that she takes the medicine twice a day.」は仮定法現在の正しい英文である。", False, "suggest（提案する）に続く that 節では仮定法現在を用いるため、takes ではなく原形 take（または should take）にする。"),
        tf(u, 1, "「If it had not rained yesterday, we could have played tennis.」は過去の事実に反する仮定法過去完了の正しい文である。", True, "if節が had not + 過去分詞、帰結節が could have + 過去分詞となっており、仮定法過去完了の正しい形である。"),
        tf(u, 1, "「I would rather you stay here until the storm passes.」は「嵐が過ぎるまでここにいてほしい」を表す正しい仮定法表現である。", False, "would rather + S + 過去形 の構文をとるため、stay ではなく過去形 stayed にしなければならない。"),
        tf(u, 1, "「He looked as if he had run a marathon.」は「彼はまるでマラソンを走ったかのような様子だった」という正しい文である。", True, "主節の過去形 looked より前の動作を表すため、as if 節には仮定法過去完了 had run を使う。"),
        tf(u, 1, "「If I had a car, I will drive you to the station.」は仮定法過去の文として正しい。", False, "if節が過去形 had なので仮定法過去であり、帰結節の助動詞は will ではなく過去形 would にする必要がある。"),
        tf(u, 1, "「It is essential that every applicant submit the form before Friday.」のように、essential などの that 節内には動詞の原形を置ける。", True, "essential / important / necessary などの形容詞がとる that 節では仮定法現在（動詞の原形または should + 原形）を用いる。"),
        tf(u, 1, "「If only I had brought my camera to the festival!」は「祭りにカメラを持ってきてさえいればなあ」という強い後悔を表す正しい英文である。", True, "If only + 仮定法過去完了 で「（あのとき）〜しさえしていればなあ」という強い願望・後悔を表す。"),
        tf(u, 1, "「If you would have asked me, I would have helped you.」は仮定法過去完了の正しい文である。", False, "仮定法過去完了の if 節内に would have は使えず、「If you had asked me」としなければならない。"),
        tf(u, 1, "「If I were a little younger, I might try climbing Mount Fuji again.」では、帰結節に might を使うことができる。", True, "仮定法過去の帰結節では would のほかに could（「〜できるのに」）や might（「〜かもしれないのに」）も用いられる。"),
        tf(u, 1, "「The coach demanded that the team practices harder for the finals.」は仮定法現在の規則に合致した正しい文である。", False, "demand + that + S + (should) + 動詞の原形 となるため、practices ではなく原形 practice とすべきである。"),
        tf(u, 1, "「If there were no wars in the world, everyone could live in peace.」は仮定法過去の正しい表現である。", True, "If there were ~, S could + 原形 で現在の事実に反する仮定を表している。"),
        tf(u, 1, "「I wish I would be taller so that I could join the basketball team.」は自分の身長についての自然な仮定法表現である。", False, "自分自身の状態（背が高いことなど）についての願望には would を使わず、I wish I were taller とする。"),
        tf(u, 1, "「Without your smartphone map, we could not find this hidden cafe.」は「スマホの地図がなければ見つけられないだろう」を表す正しい文である。", True, "Without + 名詞 が現在の仮定の条件を表し、帰結節が could not find（現在についての推量）で正しく対応している。"),
        tf(u, 1, "「He speaks English as though he is a native speaker.」が完全に事実に反する仮定を表す場合、is より were を使うのが標準文法である。", True, "事実に反する仮定を表す as though 節では、現在形 is ではなく仮定法過去 were を用いるのが規範文法である。"),
        tf(u, 1, "「If she knew the truth yesterday, she would not have been so angry.」は正しい仮定法過去完了の文である。", False, "yesterday という過去の時点に対する条件なので、if節も仮定法過去完了 had known にしなければならない。"),

        # === 難易度2: 85問 (選択40, 記述24, ○×21) ===
        # --- 選択 (40問) ---
        mc(u, 2, "時制のズレに注意し、空所に入る最も適切な表現を選べ。\nIf I had followed my mentor's advice five years ago, I (   ) a much easier life now.", "would be living", ("would have lived", "will live", "am living"), "条件節は過去（five years ago）の仮定法過去完了、帰結節は現在（now）の仮定法過去になる混合仮定法である。"),
        mc(u, 2, "混合仮定法の文として、空所に入る最も適切な語句を選べ。\nIf Kenji hadn't stayed up playing video games last night, he (   ) so sleepy during class today.", "wouldn't be", ("wouldn't have been", "isn't", "won't be"), "last night の条件（仮定法過去完了）の結果が today（現在）に及んでいるため、帰結節は仮定法過去の wouldn't be を使う。"),
        mc(u, 2, "実現可能性が極めて低い仮定法未来を表すとき、空所に入る最も適切な語を選べ。\nIf all the oceans on Earth (   ) to freeze overnight, global shipping would come to a complete halt.", "were", ("was", "should", "would"), "「万一世界中の海が一夜にして凍るようなことがあっても」という非現実的な仮定法未来は If S were to + 原形 で表す。"),
        mc(u, 2, "仮定法未来の表現として、空所に入る最も適切な語を選べ。\nIf the alarm (   ) ring during the night, please follow the green exit signs immediately.", "should", ("were", "had", "would"), "「万一〜するようなことがあれば」という可能性の低い仮定法未来で、帰結節が命令文（または現在・will）になるのは should である。"),
        mc(u, 2, "空所に当てはまる最も適切な表現を選べ。\nIf it (   ) for the safety net below, the circus acrobat would have been badly injured.", "had not been", ("were not", "was not", "has not been"), "帰結節が would have been injured（過去の事実と反対）なので、If it had not been for ~ を用いる。"),
        mc(u, 2, "条件節の代用表現として、空所に入る最も適切な接続副詞を選べ。\nWe left the cabin ten minutes before the avalanche; (   ), we would have been trapped inside.", "otherwise", ("therefore", "moreover", "however"), "「さもないと（もしそうでなかったら）」という意味で仮定法過去完了の帰結節を導くのは otherwise である。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な語を選べ。\n(   ) a little more patience, the young craftsman could finish this delicate wooden box.", "With", ("For", "In", "By"), "With + 名詞句 で「もし〜があれば」という仮定法条件の代用表現になる（= If he had a little more patience）。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nIt is urgent that the local hospital (   ) supplied with extra generators before the typhoon arrives.", "be", ("is", "was", "will be"), "urgent（緊急の）などの that 節内は仮定法現在をとるため、受動態でも原形 be を置く。"),
        mc(u, 2, "動詞の意味の違いに注意し、空所に入る最も適切な形を選べ。\nThe witness insisted that he (   ) the blue van parked near the bridge that evening.", "had seen", ("see", "should see", "sees"), "ここでの insist は「（過去の事実を）言い張る・主張する」という意味なので仮定法現在ではなく、時制の一致による直説法 had seen を使う。"),
        mc(u, 2, "「もしあなたが私の立場だったらどうしますか」と尋ねる仮定法未来の倒置以外の文を選べ。\nIf you (   ) to lose your passport while traveling abroad, what would you do first?", "were", ("should", "had", "did"), "If S were to + 原形 で「もし仮に〜することになったら」という仮定法未来を表す。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nI would rather you (   ) anyone about the surprise party until Friday afternoon.", "didn't tell", ("don't tell", "won't tell", "not to tell"), "would rather + S + 過去形 の否定文は didn't + 動詞の原形 で「Sに〜しないでほしい」を表す。"),
        mc(u, 2, "空所に当てはまる最も適切な接続詞を選べ。\n(   ) that you won a large scholarship, which foreign university would you apply to?", "Supposing", ("Unless", "Although", "Because"), "Supposing (that) ~ で「もし〜と仮定すると」（= If）という仮定の条件節を作ることができる。"),
        mc(u, 2, "文意に合うように、空所に入る最も適切な表現を選べ。\nA true friend (   ) never abandon you when you are facing a serious crisis.", "would", ("will", "shall", "must"), "「真の友人なら（仮にあなたが危機に直面しても）見捨てないだろう」と主語が条件を兼ねる仮定法（would）である。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nTo hear him talk about marine biology, you (   ) he were a university professor.", "would think", ("think", "thought", "will think"), "To hear ~（不定詞の条件代用：「もし彼の話を聞けば」）を受け、帰結節は仮定法過去の would think となる。"),
        mc(u, 2, "仮定法を使った表現として、空所に入る最も適切な語を選べ。\n(   ) the new subway line were completed next year, commuting time would be cut in half.", "Provided", ("Despite", "During", "Until"), "Provided (that) ~ は「もし〜ならば」という条件節を導く接続詞的表現である。"),
        mc(u, 2, "空所に入る最も適切な動詞の形を選べ。\nIf she had taken the medical entrance exam two years ago, she (   ) a medical student now.", "would be", ("would have been", "will be", "is"), "two years ago の仮定法過去完了から、now の仮定法過去 would be へつながる混合仮定法。"),
        mc(u, 2, "意味が通るように、空所に入る最も適切な語を選べ。\nIt is high time the government (   ) effective measures to support renewable energy.", "took", ("takes", "take", "will take"), "It is high time + S + 過去形 の構文。take の過去形 took を選ぶ。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nI wish you (   ) complaining about the rainy weather and help me pack the suitcases.", "would stop", ("stop", "stopped", "had stopped"), "相手や天候に対して「〜してくれればいいのに（そうしてくれたらなあ）」と変化を望むときは I wish S would + 原形 を用いる。"),
        mc(u, 2, "仮定法過去の比喩を表すため、空所に入る最も適切な形を選べ。\nThe old statue looks so lifelike that it seems as if it (   ) about to speak.", "were", ("is", "has been", "will be"), "「まるで今にも話し出しそうだ」という現在の事実に反する仮定を表すため、as if 節には were を用いる。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nIf you (   ) need any extra blankets during your stay, please call the front desk.", "should", ("were to", "had", "would"), "「万一必要になったら」と可能性が低いながら起こりうる未来を表す仮定法未来は If S should + 原形（帰結節は命令文可）で表す。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な語句を選べ。\nIf it (   ) for the lighthouse on the cape, ships could not sail safely at night.", "were not", ("had not been", "is not", "will not be"), "帰結節が could not sail（現在についての仮定）なので、If it were not for ~（もし今〜がなければ）を用いる。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nShe speaks about the ancient festival as if she (   ) part in it herself last autumn.", "had taken", ("took", "takes", "would take"), "last autumn という過去についての仮定の比喩なので、as if 節には仮定法過去完了 had taken を用いる。"),
        mc(u, 2, "仮定法現在の表現として、空所に入る最も適切な語を選べ。\nIt is vital that every team member (   ) the revised safety manual before Monday.", "read", ("reads", "reading", "to read"), "It is vital that S (should) + 原形 の仮定法現在。read（原形）を選ぶ。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThe firefighter grabbed my arm just in time; otherwise I (   ) down the steep stairs.", "would have fallen", ("would fall", "fell", "will fall"), "過去の出来事（grabbed）に続く「さもなければ落ちていただろう」は仮定法過去完了の would have fallen になる。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nIf our ancestors (   ) this cedar forest centuries ago, we wouldn't enjoy its shade today.", "had cut down", ("cut down", "would cut down", "have cut down"), "centuries ago（過去）の仮定と today（現在）の結果を組み合わせた混合仮定法なので、if節は had cut down。"),
        mc(u, 2, "文意に合うように、空所に入る最も適切な語を選べ。\nHe acted calmly during the earthquake as though nothing unusual (   ) at all.", "had happened", ("happens", "would happen", "is happening"), "主節が過去形 acted であり、直前に何かが起きたように見せない態度なので、仮定法過去完了 had happened が自然。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nI wish I (   ) to study programming when I was still in high school.", "had started", ("started", "start", "would start"), "高校時代（過去）に始めておけばよかったという後悔なので、仮定法過去完了 had started を用いる。"),
        mc(u, 2, "空所を補う最も適切な語を選べ。\n(   ) he to accept the transfer to the Osaka branch, his family would move with him.", "Were", ("Should", "Had", "Was"), "If he were to accept ~ から If を省略して倒置した形。be動詞 Were が文頭に出る。"),
        mc(u, 2, "仮定法の条件代用として、空所に入る最も適切な語を選べ。\nBorn in a small coastal town, she (   ) never have seen snow as a child.", "would", ("will", "can", "must"), "分詞構文 Born ~（「もし〜に生まれていたら」）が条件を表し、過去の推量の帰結節 would have seen につながる。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nIt is essential that the laboratory equipment (   ) thoroughly after every experiment.", "be cleaned", ("is cleaned", "was cleaned", "cleans"), "It is essential that S (should) + 原形 の受動態なので、be cleaned が正しい。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な語句を選べ。\nIf we had booked the mountain lodge earlier, we (   ) in this tiny room right now.", "wouldn't be staying", ("wouldn't have stayed", "aren't staying", "won't stay"), "過去の予約（had booked）の結果として「今この狭い部屋に泊まっていないだろうに」という混合仮定法。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nEven if the ticket (   ) half the price, I would still hesitate to attend that crowded show.", "were", ("is", "will be", "has been"), "Even if ~（たとえ〜だとしても）でも、現在の事実に反する仮定であれば仮定法過去（were）を用いる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) you change your mind about joining the choir, please let the conductor know by noon.", "Should", ("Were", "Had", "Would"), "If you should change ~ から If を省略した倒置文。「万一気が変わったら」を表す。"),
        mc(u, 2, "正しい意味になるように、空所に入る最も適切な語を選べ。\n(   ) they left ten minutes earlier, they would have boarded the ferry.", "Had", ("Were", "Should", "If"), "If they had left ~ の If を省略し、Had を文頭に出した仮定法過去完了の倒置。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nHis evidence strongly suggested that the suspect (   ) in another city at the time of the crime.", "had been", ("be", "should be", "is"), "主語が His evidence（物）で suggest が「（事実を）示唆する」の意味のときは仮定法現在をとらず、直説法（had been）を用いる。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nWe must leave for the station immediately, or else we (   ) the last bullet train.", "will miss", ("would have missed", "missed", "had missed"), "must leave（現在の現実的な警告）に続く or else は「さもなければ〜してしまう」という直説法の未来 will miss をとる。"),
        mc(u, 2, "仮定法過去完了の表現として、空所に入る最も適切な語句を選べ。\nIf it hadn't been for the quick response of the crew, the fire (   ) to the second floor.", "would have spread", ("would spread", "spreads", "had spread"), "If it hadn't been for ~ に対応する帰結節は would have + 過去分詞（spread の過去分詞は spread）。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nI wish my noisy neighbors (   ) turn down their television late at night.", "would", ("did", "had", "were"), "他人の習慣・行動に対して「〜してくれたらいいのに」と望むときは I wish S would + 原形 を使う。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な語句を選べ。\n(   ) to fly like an eagle, what kind of landscape would you look down on first?", "Were you", ("If you are", "Should you", "Had you"), "If you were to fly ~ の倒置形 Were you to fly ~ が適切。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nYou had better take a spare battery with you (   ) your camera runs out of power.", "in case", ("as if", "if only", "but for"), "in case + S + V（現在形）で「〜するといけないから／〜に備えて」という直説法の条件を表す。"),

        # --- 記述 (24問) ---
        wr(u, 2, "「あのときもっと練習していれば、今ごろもっと上手にピアノを弾けるのに」という混合仮定法になるように、空所に助動詞1語を入れよ。\nIf I had practiced harder back then, I (   ) play the piano much better now.", "could", "条件節は過去（had practiced）、帰結節は現在（now）なので仮定法過去の助動詞 could（または would）を入れる。", ["would"]),
        wr(u, 2, "「仮に世界中の海が一夜で干上がることがあっても、私たちの友好は揺るがないだろう」という仮定法未来になるように、空所にbe動詞1語を入れよ。\nIf all the seas (   ) to dry up overnight, our friendship would remain unshaken.", "were", "If S were to + 原形 で実現可能性の極めて低い仮定法未来を表す。主語を問わず were を用いる。"),
        wr(u, 2, "「もしインターネットがなければ、現代のリモートワークは不可能だろう」となるように、空所にbe動詞1語を入れよ。\nIf it (   ) not for the internet, modern remote work would be impossible.", "were", "If it were not for ~ で「もし今〜がなければ」という現在の事実に反する仮定を表す。"),
        wr(u, 2, "「万一嵐で停電になったら、この懐中電灯を使ってください」となるように、仮定法未来を表す助動詞1語を空所に入れよ。\nIf the storm (   ) cause a blackout, please use this flashlight.", "should", "万一の未来を仮定する If S should + 原形 の構文。帰結節には命令文や will/can などを置ける。"),
        wr(u, 2, "「私たちは急いで傘を差した。さもなければずぶ濡れになっていただろう」となるように、oで始まる接続副詞1語を空所に入れよ。\nWe opened our umbrellas quickly; (   ), we would have gotten soaked.", "otherwise", "otherwise は「さもなければ（もしそうでなかったら）」という意味で仮定法の帰結節を導く。"),
        wr(u, 2, "「少しの勇気さえあれば、彼女は舞台で堂々と歌えただろう」となるように、空所に前置詞1語を入れよ。\n(   ) a little more courage, she could have sung confidently on stage.", "With", "With + 名詞句 で「もし〜があれば（あったなら）」という仮定の条件を表すことができる。"),
        wr(u, 2, "「すべての乗客がシートベルトを締めることが不可欠である」となるように、wで始まる「着用する」を表す動詞の原形1語を空所に入れよ。\nIt is essential that every passenger (   ) a seat belt during takeoff.", "wear", "It is essential that S (should) + 動詞の原形 の仮定法現在なので、三人称単数主語でも原形 wear を使う。", ["should wear"]),
        wr(u, 2, "「その目撃者は昨夜駅の近くで赤い車を見たと主張した（言い張った）」となるように、[ ]内の動詞を適切な形にして2語入れよ。\nThe witness insisted that he (   ) a red car near the station last night. [see]", "had seen", "「すでに起きた事実を言い張る」という意味の insist の後は仮定法現在ではなく直説法（時制の一致で過去完了 had seen）になる。", ["saw"]),
        wr(u, 2, "「もし昨日あの薬を飲んでいなければ、今ごろまだ熱があるだろうに」となるように、空所に状態を表す動詞（am/is/are の原形）1語を入れよ。\nIf I hadn't taken that medicine yesterday, I would still (   ) in bed with a fever now.", "be", "過去の仮定（hadn't taken）の結果が現在（now）に及ぶ混合仮定法の帰結節は「would + 原形（be）」となる。"),
        wr(u, 2, "「仮に彼らがここにいたら、きっと正しい道を知っているだろうに」となるように、Ifを省略した倒置の1語目を空所に入れよ。\n(   ) they here with us today, they would certainly know the right path.", "Were", "If they were here ~ から If を省略すると、be動詞 Were を文頭に出した倒置になる。"),
        wr(u, 2, "「もしあなたがもっと早く出発していたら、渋滞に巻き込まれなかったのに」となるように、Ifを省略した倒置の1語目を空所に入れよ。\n(   ) you started earlier, you wouldn't have been caught in the traffic jam.", "Had", "If you had started ~ の If を省略し、Had を主語の前に出す仮定法過去完了の倒置。"),
        wr(u, 2, "「万一書類に不備が見つかった場合は、すぐにご連絡ください」となるように、Ifを省略した倒置の1語目を空所に入れよ。\n(   ) you find any errors in the document, please contact our office right away.", "Should", "If you should find ~ から If を省略し、Should を文頭に出した仮定法未来の倒置。"),
        wr(u, 2, "「もし君が宝くじに当たったと仮定したら、まず何を買いますか」となるように、Sで始まる分詞形の接続詞1語を空所に入れよ。\n(   ) that you won a big prize, what would you buy first?", "Supposing", "Supposing (that) ~ で「もし〜と仮定すると」という仮定の条件節を作ることができる。", ["Suppose"]),
        wr(u, 2, "「もしあなたが私の頼みを聞いてくれるなら、お礼に昼食をごちそうします」となるように、Pで始まる条件の接続詞1語を空所に入れよ。\n(   ) that you help me move these desks, I will treat you to lunch.", "Provided", "Provided (that) ~（または Providing）は「もし〜という条件ならば」を表す接続詞的表現である。", ["Providing"]),
        wr(u, 2, "「良識ある市民なら、公共の公園にごみをポイ捨てしないだろう」となるように、空所に助動詞の過去形1語を入れよ。\nA sensible citizen (   ) never throw litter in a public park.", "would", "主語（A sensible citizen）が仮定の条件を含み、「良識ある市民であれば〜しないだろう」と述べる仮定法（would）。"),
        wr(u, 2, "「彼女がバイオリンを弾くのを聞けば、プロの音楽家だと思うだろう」となるように、空所に助動詞1語を入れよ。\nTo hear her play the violin, you (   ) take her for a professional musician.", "would", "不定詞句 To hear ~ が「もし〜を聞けば」という条件節の代用となり、帰結節に仮定法過去の would を用いる。"),
        wr(u, 2, "「もし昨日十分に睡眠をとっていれば、今この会議に集中できるのに」となるように、空所に助動詞の過去形1語を入れよ。\nIf he had slept well last night, he (   ) focus on this meeting now.", "could", "昨夜の睡眠不足という過去の仮定と今集中できない現在の帰結を結ぶ混合仮定法。could（または would）が入る。", ["would"]),
        wr(u, 2, "「もうそろそろ市議会が古い体育館を建て直すべきころだ」となるように、[ ]内の動詞を適切な形にして1語入れよ。\nIt is about time the city council (   ) the old gymnasium. [rebuild]", "rebuilt", "It is about time + S + 過去形 の構文。rebuild の過去形・過去分詞は rebuilt。"),
        wr(u, 2, "「雨が止んでくれたらいいのになあ」と天候の変化を願う表現になるように、空所に助動詞1語を入れよ。\nI wish it (   ) stop raining soon so we could go cycling.", "would", "天候や他人の行為が変わることを望むときは I wish S would + 原形 を用いる。"),
        wr(u, 2, "「この報告書を提出する前に、あなたが確認してくれるといいのですが」となるように、[ ]内の動詞を適切な形にして1語入れよ。\nI would rather you (   ) this report before I hand it in. [check]", "checked", "would rather + S + 過去形 で「Sに〜してほしい」。check の過去形 checked を入れる。"),
        wr(u, 2, "「まるで自分の目でその古代遺跡を見たことがあるかのように彼は話す」となるように、空所に2語を入れよ。\nHe describes the ancient ruins as though he (   ) them in person.", "had seen", "主節現在（describes）より前の経験についての比喩なので、仮定法過去完了 had seen（または had visited）を用いる。", ["had visited"]),
        wr(u, 2, "「もしその選手団が先週到着していなかったら、今日の練習試合は中止になっていただろう」となるように、空所に2語を入れよ。\nIf the team (   ) arrived last week, today's practice match would be canceled.", "had not", "last week の事実に反する否定の仮定なので had not（または hadn't）を入れる。", ["hadn't"]),
        wr(u, 2, "「すべての志願者が金曜日までに申込書を提出することが重要である」となるように、空所に仮定法現在の助動詞1語を入れよ。\nIt is important that every applicant (   ) submit the form by Friday.", "should", "It is important that S should + 原形 の仮定法現在。空所には should を補う。"),
        wr(u, 2, "「もし消防隊の迅速な行動がなければ、その歴史的な木造寺院は焼け落ちていただろう」となるように、空所に3語を入れよ。\nIf it (   ) for the firefighters' swift action, the historic wooden temple would have burned down.", "had not been", "過去の事実に反する条件「もし〜がなかったら」は If it had not been for ~（または hadn't been）を用いる。", ["hadn't been"]),

        # --- ○× (21問) ---
        tf(u, 2, "「If I had taken your advice then, I would be much happier now.」は、過去の仮定と現在の結果を結ぶ正しい混合仮定法である。", True, "then（過去）については仮定法過去完了 had taken、now（現在）については仮定法過去 would be を使っており正しい。"),
        tf(u, 2, "「If I were to be born again, I would become a marine biologist.」は仮定法未来の正しい英文である。", True, "If S were to + 原形 は、実現可能性の低い未来や想像上の仮定を表す正しい仮定法未来である。"),
        tf(u, 2, "「If it should rain tomorrow, we will hold the ceremony in the gym.」は文法的に誤りである。", False, "仮定法未来の If S should + 原形 では、帰結節に直説法の will / can / 命令文を置くことができ、正しい文である。"),
        tf(u, 2, "「It is high time you should apologize to your sister.」は「もう妹に謝るべき時間だ」を表す正しい仮定法表現である。", False, "It is high/about time that S + 動詞の過去形 では助動詞 should を使わず、過去形 apologized を用いるのが規則である。"),
        tf(u, 2, "「Were I in your position, I would accept the scholarship right away.」は、If を省略して倒置した正しい仮定法過去の文である。", True, "If I were ~ から If を省くと Were I ~ という倒置になり、仮定法過去の意味を保てる。"),
        tf(u, 2, "「Had I not missed the bus, I would have arrived at the venue on time.」は「もしバスに乗り遅れていなければ」を表す正しい倒置文である。", True, "否定の仮定法過去完了を倒置するときは Hadn't I ~ ではなく Had I not ~ の語順にするのが正しい。"),
        tf(u, 2, "「Hadn't you helped me yesterday, I would have failed the presentation.」は正しい仮定法の倒置文である。", False, "If を省略した倒置で否定語 not を用いる場合、短縮形 Hadn't を文頭に置くことはできず、Had you not helped me ~ とする。"),
        tf(u, 2, "「His pale face suggested that he be ill.」は「彼の青ざめた顔は彼が病気であることを示唆していた」の正しい英文である。", False, "suggest が「（事実を）示唆する」の意味のときは仮定法現在をとらず、時制を一致させて was ill（直説法）とする。"),
        tf(u, 2, "「We ran to the platform; otherwise, we would have missed the last express train.」は仮定法の正しい文である。", True, "otherwise が「さもなければ（走っていなければ）」という仮定の条件を受け、仮定法過去完了 would have missed につながっている。"),
        tf(u, 2, "「With a bit more effort, you could have solved the final puzzle easily.」の With は条件節の代用である。", True, "With + 名詞句 は「もし〜があれば／あったなら」という仮定法の条件として機能する。"),
        tf(u, 2, "「If it were not for your umbrella yesterday, I would have gotten completely wet.」は過去の事実に反する仮定として正しい。", False, "yesterday の出来事（過去の仮定）なので If it were not for ではなく If it had not been for を使う必要がある。"),
        tf(u, 2, "「I wish my roommate wouldn't play loud music after midnight.」は、他人の行動への不満・願望を表す正しい文である。", True, "相手の習慣や行動が変わってほしいと望むときは I wish S wouldn't / would + 原形 を用いることができる。"),
        tf(u, 2, "「Supposing that you lost your wallet abroad, whom would you contact first?」は仮定の条件を表す正しい文である。", True, "Supposing (that) ~ は If の代わりに「もし〜と仮定すると」という意味で仮定法過去を導ける。"),
        tf(u, 2, "「To see him walk on the tightrope, you will think he were fearless.」は正しい仮定法の文である。", False, "To see ~ が仮定の条件を表す場合、帰結節は will think ではなく仮定法過去の would think にしなければならない。"),
        tf(u, 2, "「She insisted that she had never met the man before.」は「以前その男に会ったことは一度もないと言い張った」を表す正しい文である。", True, "事実についての主張（「〜であると言い張る」）を表す insist 節内は仮定法現在ではなく直説法（ここでは過去完了 had never met）を用いる。"),
        tf(u, 2, "「It is necessary that every visitor signs the guestbook at the entrance.」は仮定法現在の規則に従った正しい文である。", False, "It is necessary that S (should) + 原形 の仮定法現在では、signs ではなく原形 sign を用いるのが規範文法である。"),
        tf(u, 2, "「A generous neighbor would never refuse to lend a helping hand.」は主語が仮定の条件を含んだ正しい英文である。", True, "「寛大な隣人ならば（もしそういう状況になったら）決して断らないだろう」と、主語が条件節を兼ねる仮定法である。"),
        tf(u, 2, "「Should the bridge closes due to strong winds, use the northern route.」は倒置された仮定法未来として正しい。", False, "助動詞 Should が文頭に出ているため、本動詞は原形 close にしなければならず、closes は誤り。"),
        tf(u, 2, "「If you had listened to the weather warning, you wouldn't be stuck here now.」は混合仮定法の正しい文である。", True, "過去の条件（had listened）と現在の状態（wouldn't be stuck now）が論理的に正しく結びついている。"),
        tf(u, 2, "「I would rather you didn't open that window right now.」は「今その窓を開けないでほしい」を表す正しい表現である。", True, "would rather + S + 過去形 の否定 didn't + 原形 で「Sに〜しないでほしい」を正しく表している。"),
        tf(u, 2, "「If I had a million dollars now, I would have bought that island last year.」は現在と過去の条件・帰結として正しい。", False, "現在（now）の仮定から過去（last year）の帰結を作ることは通常あり得ず、時制の対応が不自然で誤りである（過去→現在は可）。"),

        # === 難易度3: 89問 (選択43, 記述24, ○×22) ===
        # --- 選択 (43問) ---
        mc(u, 3, "倒置された仮定法の文として、空所に入る最も適切な語順を選べ。\n(   ) for the timely arrival of the coast guard, the small fishing boat would have capsized.", "Had it not been", ("Hadn't it been", "If it were not", "Were it not"), "If it had not been for ~ を倒置すると、短縮形 Hadn't を文頭に出さず Had it not been for ~ の語順になる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\n(   ) for the heavy snow blocking the mountain pass, the rescue team would be at the village now.", "Were it not", ("If it weren't been", "Had it not been", "Weren't it"), "帰結節が would be ~ now（現在の帰結）なので「もし今〜がなければ」の倒置形 Were it not for ~ を使う。"),
        mc(u, 3, "無生物主語による条件代用として、空所に入る最も適切な表現を選べ。\nTen more minutes on the oven timer (   ) the whole batch of chocolate cookies.", "would have burned", ("would burn", "had burned", "burned"), "「あと10分オーブンに入っていたら、クッキーを丸焦げにしていただろう」という過去の仮定。無生物主語 + would have + 過去分詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語句を選べ。\nI would rather you (   ) that confidential email to anyone outside our department yesterday.", "had not forwarded", ("did not forward", "would not forward", "have not forwarded"), "yesterday の出来事に対して「（昨日）転送してほしくなかったのに」と過去の不満を述べるときは would rather S + 過去完了（had not forwarded）を使う。"),
        mc(u, 3, "仮定法の文脈に合うように、空所に入る最も適切な語を選べ。\nWe packed extra emergency rations lest we (   ) run out of food during the mountain trek.", "should", ("would", "could", "will"), "lest S (should) + 原形 で「〜しないように／〜するといけないから」を表す文語的な仮定法表現である。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThey spoke in whispers for fear that the sleeping baby (   ) wake up.", "might", ("will", "shall", "can"), "for fear (that) S should / might + 原形 で「〜するといけないので・〜を恐れて」を表す。主節が過去形なので might が適切。"),
        mc(u, 3, "動詞の意味による法の使い分けに注意し、空所に入る最も適切な形を選べ。\nThe eyewitness firmly insisted that the driver (   ) through the red light two seconds before the crash.", "had driven", ("drive", "should drive", "drives"), "ここでの insist は「（過去の事実を）強く主張する」であり行為の提案ではないため、直説法（時制の一致で had driven）を用いる。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe chairperson insisted that every committee member (   ) the updated budget sheet before voting.", "review", ("reviewed", "reviews", "had reviewed"), "ここでの insist は「（今後の行為を）強く要求する」なので、that 節内は仮定法現在（should + 原形、または原形 review）になる。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語句を選べ。\n(   ) to ask me which city inspired my architecture most, I would answer Kyoto without hesitation.", "Were you", ("Should you", "Had you", "If you are"), "If you were to ask me ~ から If を省略して倒置した Were you to ask me ~ が正しい。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) the weather cleared up an hour earlier, we could have photographed the solar eclipse.", "Had", ("Were", "Should", "Could"), "If the weather had cleared up ~ の If 省略倒置形。過去完了の Had が文頭に出る。"),
        mc(u, 3, "混合仮定法の複合文として、空所に入る最も適切な表現を選べ。\nHad the ancient manuscript been preserved in a dry cave, scholars (   ) able to read every line today.", "would be", ("would have been", "will be", "are"), "Had ~ been preserved（過去の仮定：保存されていたら）と today（現在の帰結）の混合仮定法なので would be を使う。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nIt is imperative that the newly discovered fossil (   ) moved to a climate-controlled vault immediately.", "be", ("is", "was", "would be"), "imperative（必須の・緊急の）に続く that 節では仮定法現在（(should) + 原形）を使うため、受動態でも be を選ぶ。"),
        mc(u, 3, "空所を補う最も適切な表現を選べ。\nWhat if the main ferry (   ) canceled due to high waves tomorrow? Do we have a backup route?", "were", ("is being", "had been", "would be"), "「もし明日〜だったらどうしよう」と仮定的に尋ねる What if ~? の疑問文。現実性の低い仮定として were（または直説法 is）を用いるが選択肢中正しい仮定法は were。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) the truth earlier, she wouldn't be feeling so guilty toward her colleague right now.", "Had she known", ("If she knew", "Were she to know", "Did she know"), "earlier（過去）に真実を知っていれば、right now（現在）罪悪感を抱いていないだろうに、という倒置を含む混合仮定法。"),
        mc(u, 3, "意味が通るように、空所に入る最も適切な表現を選べ。\nA little more attention to the small print (   ) you from signing that unfair contract last month.", "would have saved", ("would save", "saved", "will save"), "無生物主語（A little more attention ~）が仮定の条件を兼ね、last month の事実と反するため would have saved を使う。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nHe looks completely exhausted, as if he (   ) a wink of sleep for three straight days.", "hadn't had", ("didn't have", "hasn't had", "wouldn't have"), "現在の状態（looks exhausted）より前にずっと眠れていないかのようなので、as if 節には仮定法過去完了 hadn't had を用いる。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nShe talks as though she (   ) never seen a mountain covered in snow before, though she grew up in Nagano.", "had", ("has", "would have", "did"), "現在の発話（talks）に対して「それまで一度も見たことがないかのように」と経験の欠如を表すため、仮定法過去完了 had never seen となる。"),
        mc(u, 3, "「もうそろそろ改装されてよい時期だ」を表すため、空所に入る最も適切な語句を選べ。\nIt is high time that the old railway station (   ) renovated to improve wheelchair access.", "were", ("is", "be", "will be"), "It is high time that S + 過去形 の受動態。仮定法過去なので be 動詞には were（または was）を使う。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\n(   ) any passenger fail to present a valid boarding pass, boarding will be denied at the gate.", "Should", ("Were", "Had", "Would"), "If any passenger should fail ~ の If 省略倒置。「万一〜しない場合は」を表す公式表現。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nI wish my parents (   ) me choose my own university major instead of deciding for me last spring.", "had let", ("let", "would let", "were letting"), "last spring の出来事に対する後悔なので、I wish 節は過去完了形 had let（let の過去分詞も let）を用いる。"),
        mc(u, 3, "仮定法の文脈に合うように、空所に入る最も適切な語句を選べ。\nWere the city (   ) an underground tunnel here, traffic congestion would drop dramatically.", "to build", ("building", "built", "build"), "If the city were to build ~ の倒置文 Were the city to build ~。不定詞 to build が続く。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nWithout the volunteers who worked overnight, the flooded gymnasium (   ) ready for classes this morning.", "wouldn't have been", ("wouldn't be", "wasn't", "isn't"), "「今朝（this morning = 過去）授業に間に合わなかっただろう」という今朝時点での完了の仮定なので wouldn't have been が適切。"),
        mc(u, 3, "文意に合うように、空所に入る最も適切な語句を選べ。\nThe researcher's lab notes clearly indicate that the chemical reaction (   ) under low pressure.", "occurred", ("occur", "should occur", "be occurring"), "indicate は「（事実を）示す」という報告動詞なので仮定法現在をとらず、直説法過去 occurred を使う。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nI would rather you (   ) me the honest truth yesterday instead of hiding the mistake.", "had told", ("told", "tell", "would tell"), "yesterday のことについて「本当のことを言ってほしかったのに」と述べる場合は would rather S + had + 過去分詞 を使う。"),
        mc(u, 3, "仮定法未来の倒置として、空所に入る最も適切な語順を選べ。\n(   ) to apologize sincerely tomorrow, I might reconsider working with him again.", "Were he", ("Should he", "Had he", "If he were"), "後ろに to apologize（to 不定詞）があるため、If he were to apologize ~ の倒置形 Were he が正しい（Should he の後ろは原形）。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nHad the goalkeeper (   ) just half a second sooner, he would have tipped the ball over the bar.", "dived", ("dive", "to dive", "diving"), "Had S + 過去分詞 の仮定法過去完了の倒置。dive の過去分詞 dived（または dove）が入る。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nIf you had not lent me your winter coat, I (   ) from the freezing wind right now.", "would be suffering", ("would have suffered", "am suffering", "suffered"), "過去の仮定（had not lent）と現在の進行状態（right now）を結ぶ混合仮定法のため、would be suffering が適切。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe treats the stray kitten as if it (   ) her own precious child.", "were", ("is", "has been", "will be"), "現在の事実に反する扱い方を表す as if 節なので仮定法過去 were を用いる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) to accept our invitation, the orchestra would perform a special encore for the students.", "Were they", ("Had they", "Should they", "If they are"), "直後に to accept（to 不定詞）が続くため、If they were to accept ~ の倒置形 Were they が正解。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe regulations require that no hazardous materials (   ) stored near the school entrance.", "be", ("are", "were", "will be"), "require that S (should) + 原形 の仮定法現在。否定語 no が主語につく場合も動詞は原形 be となる。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語句を選べ。\n(   ) they not underestimated the steepness of the cliff, they wouldn't have needed a rescue.", "Had", ("Were", "Should", "Did"), "If they had not underestimated ~ の If を省略し、Had を文頭に出した否定の倒置（not は主語 they の後ろ）。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nIf only my grandmother (   ) alive today to see my graduation ceremony!", "were", ("is", "had been", "will be"), "today（現在）の事実に反する強い願望を表すため、If only + 仮定法過去（were）を用いる。"),
        mc(u, 3, "仮定法の文として、空所に入る最も適切な語句を選べ。\nIt is crucial that the software update (   ) installed before the server restarts tonight.", "be", ("is", "was", "has been"), "crucial that S (should) + 原形 の受動態なので原形 be を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThat single careless remark (   ) the entire negotiation, had the mediator not stepped in.", "would have ruined", ("would ruin", "ruined", "will ruin"), "後ろの条件節 had the mediator not stepped in（仮定法過去完了の倒置）に対応する帰結節は would have ruined である。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nSuppose we (   ) without electricity for a week; how would we keep fresh food cold?", "had to live", ("have to live", "will have to live", "had lived"), "Suppose S + 過去形 で「もし（今）〜しなければならないとしたら」という仮定法過去を表す。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語句を選べ。\n(   ) for the lighthouse keeper's sharp eyesight, the cargo ship would have hit the rocks.", "Had it not been", ("Were it not", "Hadn't it been", "If it wasn't"), "帰結節が would have hit（過去）なので、If it had not been for ~ の倒置形 Had it not been を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nWe could easily imagine how chaotic the airport (   ) if all flights had been grounded simultaneously.", "would have been", ("would be", "was", "had been"), "間接疑問節の中にあっても if 節が had been grounded（仮定法過去完了）なので、帰結節は would have been となる。"),
        mc(u, 3, "文意に合うように、空所に入る最も適切な語を選べ。\nIf you (   ) to ask anyone in this neighborhood, they would all praise the local bakery.", "were", ("should", "had", "did"), "後ろに to ask（to 不定詞）があるため、仮定法未来の If S were to + 原形 になる。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe architect requested that the south wall (   ) painted bright white to reflect natural sunlight.", "be", ("is", "was", "will be"), "request that S (should) + 原形 の仮定法現在。受動態なので be を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) you encounter any technical trouble during the online exam, press the help button immediately.", "Should", ("Were", "Had", "If"), "If you should encounter ~ の倒置形 Should you encounter ~（万一トラブルに遭ったら）。"),
        mc(u, 3, "仮定法過去のニュアンスに合うように、空所に入る最も適切な表現を選べ。\nTo see the smile on her face, you (   ) never guess how nervous she actually felt inside.", "would", ("will", "shall", "can"), "To see ~（「見たら」）を条件とする仮定法過去の帰結節なので would を用いる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nI wish you (   ) me know earlier that the train schedule had changed.", "had let", ("let", "would let", "were letting"), "earlier（過去）の出来事に対する後悔「もっと早く知らせてくれていたらなあ」なので had let を使う。"),
        mc(u, 3, "次の4つの英文のうち、仮定法および倒置の文法規則に照らして誤りを含むものを1つ選べ。", "Hadn't she practiced so diligently, she wouldn't have won first prize.", ("Had she not practiced so diligently, she wouldn't have won first prize.", "Were it not for your guidance, I wouldn't know where to begin.", "Should anything unexpected happen, please notify the security desk."), "If を省略した仮定法の倒置文で否定語 not を置く場合、短縮形 Hadn't を文頭に置くことはできず、Had she not ~ としなければならない。"),

        # --- 記述 (24問) ---
        wr(u, 3, "「もし彼の迅速な判断がなかったら、登山者たちは道に迷っていただろう」をIfを使わない倒置表現で表すとき、空所に3語を入れよ。\n(   ) been for his quick judgment, the hikers would have lost their way.", "Had it not", "If it had not been for ~ の If を省略して倒置すると Had it not been for ~ となる。"),
        wr(u, 3, "「もし今この橋がなければ、住民は遠回りしなければならないだろう」をIfを使わない倒置で表すとき、空所に3語を入れよ。\n(   ) for this suspension bridge, local residents would have to take a long detour.", "Were it not", "If it were not for ~ の If を省略して倒置すると Were it not for ~ となる。"),
        wr(u, 3, "「もっと早く知らせてくれていれば、昨日あなたを迎えに行けたのに」をIfを使わない倒置で表すとき、空所に2語を入れよ。\n(   ) let me know earlier, I could have picked you up at the airport yesterday.", "Had you", "If you had let me know ~ から If を省略して倒置すると Had you let me know ~ となる。"),
        wr(u, 3, "「万一スケジュールに変更があれば、メールでお知らせします」をIfを使わない倒置で表すとき、空所に2語を入れよ。\n(   ) be any change in the schedule, we will notify you by email.", "Should there", "If there should be ~ の If を省略して倒置すると Should there be ~ となる。"),
        wr(u, 3, "「仮に私がもう一度大学生活を送ることになったら、外国語を2つ学ぶだろう」をIfを使わない倒置で表すとき、空所に2語を入れよ。\n(   ) to experience university life again, I would study two foreign languages.", "Were I", "If I were to experience ~ の If を省略した倒置形は Were I to experience ~ である。"),
        wr(u, 3, "「彼女は昨日、私が秘密を誰にも話さなければよかったのにと思っている」となるように、空所に3語を入れよ。\nShe would rather I (   ) that secret to anyone yesterday.", "had not told", "過去の出来事（yesterday）について「Sに〜してほしくなかった」を表すときは would rather S + had not + 過去分詞を用いる。", ["hadn't told", "had not mentioned"]),
        wr(u, 3, "「あと5分待っていれば、伝説のピアニストに会えただろうに」となるように、空所に助動詞を含む2語を入れよ。\nFive more minutes (   ) enabled us to meet the legendary pianist.", "would have", "無生物主語（Five more minutes）が仮定の条件を表し、「〜できただろうに」という過去の帰結は would have + 過去分詞（could have も可）となる。", ["could have"]),
        wr(u, 3, "「生徒たちが道に迷わないように、先生は詳しい地図を渡した」となるように、lで始まる接続詞1語を空所に入れよ。\nThe teacher handed out detailed maps (   ) the students should get lost in the woods.", "lest", "lest S (should) + 原形 で「Sが〜しないように」を表す文語的な仮定法表現である。"),
        wr(u, 3, "「赤ちゃんを起こさないように、私たちはそっとドアを閉めた」となるように、for fear that節内の助動詞1語を空所に入れよ。\nWe closed the door quietly for fear that we (   ) wake up the sleeping baby.", "might", "for fear that S might / should + 原形 で「Sが〜するといけないから」を表す。過去形主節なので might（または should）が適切。", ["should"]),
        wr(u, 3, "「もし昨日あのチケットを買っていなければ、今夜この舞台を楽しめていないだろう」を倒置で始めるとき、空所に3語を入れよ。\n(   ) bought those tickets yesterday, we wouldn't be enjoying this stage tonight.", "Had we not", "If we had not bought ~ を倒置すると、短縮形 Hadn't を前に出さず Had we not bought ~ の語順になる。"),
        wr(u, 3, "「議長はすべての投票が正午までに集計されることが不可欠だと述べた」となるように、仮定法現在の動詞1語を空所に入れよ。\nThe chairperson stated it is imperative that every ballot (   ) counted before noon.", "be", "It is imperative that S (should) + 原形 の仮定法現在。受動態のため原形 be が入る。", ["should be"]),
        wr(u, 3, "「もうそろそろ市が老朽化した水道管を交換すべき時期だ」となるように、[ ]内の動詞を適切な形にして1語入れよ。\nIt is high time the municipality (   ) the aging water pipes. [replace]", "replaced", "It is high time S + 過去形 の構文。replace の過去形 replaced を入れる。"),
        wr(u, 3, "「彼はまるで何年間もその港町に住んでいたかのように語る」となるように、空所に2語を入れよ。\nHe speaks of the port town as if he (   ) there for years.", "had lived", "現在の発話（speaks）より前の経験についての例えなので、仮定法過去完了 had lived（または had stayed）を使う。", ["had stayed"]),
        wr(u, 3, "「もし太陽エネルギーへの投資を増やしていれば、その工場は今もっと少ない費用で稼働しているだろうに」となるように、空所に2語を入れよ。\nIf the company had invested in solar panels earlier, the factory (   ) operating at lower cost today.", "would be", "過去の仮定（had invested）と現在の進行状態（operating ~ today）を結ぶ混合仮定法のため、would be が入る。"),
        wr(u, 3, "「その調査報告は、問題の化学物質が先月川に流れ込んだことを示唆している」となるように、[ ]内の動詞を適切な直説法の形にして1語入れよ。\nThe survey report suggests that the chemical (   ) into the river last month. [flow]", "flowed", "無生物主語（The survey report）で suggest が「（事実を）示唆する」の意味のときは仮定法現在にならず、直説法過去 flowed を用いる。"),
        wr(u, 3, "「委員会はその新しい規則が来週から発効することを要求した」となるように、[ ]内の動詞を仮定法現在の適切な形にして2語入れよ。\nThe committee required that the new rule (   ) effect next week. [take]", "should take", "require that S should + 原形 の仮定法現在。2語指定なので should take を入れる。"),
        wr(u, 3, "「あと少し注意を払っていれば、彼はあの試験で満点を取れただろうに」を無生物主語で始めるとき、空所に2語を入れよ。\nA little more care (   ) earned him a perfect score on that test.", "would have", "無生物主語（A little more care）が仮定の条件を表し、「〜できただろうに」という過去の帰結は would have + 過去分詞となる。", ["could have"]),
        wr(u, 3, "「もし私がもう少し背が高かったら、昨日のバスケットボールの試合でもっと活躍できただろうに」となるように、空所に2語を入れよ。\nIf I were a bit taller, I (   ) played much better in yesterday's basketball game.", "could have", "一般的な状態（背が高いこと：仮定法過去 were）を条件に、昨日の試合（過去）の結果を述べる混合仮定法なので could have（または would have）が入る。", ["would have"]),
        wr(u, 3, "「万一その電車が雪で止まったらどうしようか」という意味を表す疑問文の冒頭2語を空所に入れよ。\n(   ) the train stops because of heavy snow?", "What if", "What if ~? で「もし〜だったらどうしよう／〜ならどうなるだろうか」を表す。"),
        wr(u, 3, "「真の科学者なら、証拠なしにそのような結論を受け入れはしないだろう」となるように、空所に助動詞1語を入れよ。\nA genuine scientist (   ) never accept such a conclusion without solid proof.", "would", "主語 A genuine scientist が条件節の役割を果たす仮定法の would。"),
        wr(u, 3, "「万一明日の午後にお時間がありましたら、ぜひ私のスタジオにお立ち寄りください」をIfなしの倒置で始めるとき、空所に2語を入れよ。\n(   ) have some free time tomorrow afternoon, please stop by my studio.", "Should you", "If you should have ~ を倒置すると Should you have ~ となる。"),
        wr(u, 3, "「もしあなたが先週そのメールに返信してくれていたら、契約は昨日成立していただろう」を倒置で始めるとき、空所に2語を入れよ。\n(   ) replied to that email last week, the contract would have been finalized yesterday.", "Had you", "If you had replied ~ の倒置形 Had you replied ~ が入る。"),
        wr(u, 3, "「その古い時計はまるで魔法にかけられたかのように正確に動き続けている」となるように、空所にbe動詞の過去分詞を含む2語を入れよ。\nThe antique clock keeps ticking accurately as though it (   ) enchanted by magic.", "had been", "「（以前に）魔法にかけられたかのように」という受け身の仮定法過去完了なので had been を補う。", ["were"]),
        wr(u, 3, "「もう少し早起きしていたら、今ごろ富士山の頂上から日の出を見ているだろうに」となるように、空所に2語を入れよ。\nHad we woken up an hour earlier, we (   ) watching the sunrise from Mount Fuji now.", "would be", "過去の倒置条件（Had we woken up ~）から現在の進行（now）へと続く混合仮定法なので would be を使う。"),

        # --- ○× (22問) ---
        tf(u, 3, "「Had it not been for the doctor's quick treatment, the patient would not have recovered.」は正しい仮定法の倒置文である。", True, "If it had not been for ~ を倒置すると Had it not been for ~ となり、文法的にも時制の対応も完全に正しい。"),
        tf(u, 3, "「Were it not for clean air, no human being can live on this planet.」は仮定法過去の倒置文として正しい。", False, "Were it not for ~ は仮定法過去なので、帰結節の助動詞は can ではなく過去形 could にしなければならない。"),
        tf(u, 3, "「I would rather you hadn't spent all your savings on that old car last summer.」は過去の行為への後悔を表す正しい文である。", True, "last summer という過去の事柄について「〜してほしくなかったのに」と言うときは would rather S + had not + 過去分詞 を使う。"),
        tf(u, 3, "「She walks softly lest the floor boards should creak.」は「床板がきしまないように彼女はそっと歩く」を表す正しい英文である。", True, "lest S (should) + 原形 は「〜しないように」を表す文語的な仮定法表現として正しい。"),
        tf(u, 3, "「The witness insisted that he see the thief leave the building at midnight.」は「真夜中に泥棒が出るのを見たと主張した」の正しい英文である。", False, "「（過去の事実を）言い張る」という意味の insist の後は仮定法現在（原形 see）ではなく直説法（saw または had seen）を使うべきである。"),
        tf(u, 3, "「His confident smile suggested that he knew the secret already.」は仮定法を使わず直説法を用いた正しい英文である。", True, "無生物主語（His confident smile）をとり「〜であることをほのめかす・示唆する」を意味する suggest の後ろは直説法を用いる。"),
        tf(u, 3, "「Were the volcano to erupt suddenly, nearby towns would be evacuated immediately.」は仮定法未来の正しい倒置文である。", True, "If the volcano were to erupt ~ の If を省略して倒置すると Were the volcano to erupt ~ となる。"),
        tf(u, 3, "「Should he were to visit Japan next year, I would show him around Kyoto.」は正しい仮定法未来の倒置文である。", False, "Should と were to を同時に重ねて使うことはできず、「Should he visit ~」または「Were he to visit ~」のいずれかにする。"),
        tf(u, 3, "「Ten minutes earlier would have prevented the whole traffic accident.」は、無生物主語が仮定の条件を兼ねる正しい英文である。", True, "「あと10分早ければ〜を防げたのに」という意味で、無生物主語（Ten minutes earlier）+ would have + 過去分詞 が成立する。"),
        tf(u, 3, "「Had I been born fifty years earlier, I wouldn't be able to use smartphones today.」は混合仮定法の正しい文である。", True, "過去の仮定（Had I been born ~）と現在の結果（wouldn't be able to ~ today）が正しく組み合わさっている。"),
        tf(u, 3, "「If she hadn't hurt her ankle yesterday, she would be playing in tonight's final match.」は、過去の仮定と現在の結果を結ぶ正しい混合仮定法である。", True, "昨日（yesterday）の仮定法過去完了と今夜（tonight）の進行状態（would be playing）が論理的に正しく結びついている。"),
        tf(u, 3, "「It is vital that the emergency exit remains unlocked during business hours.」は仮定法現在の規則に沿った正しい文である。", False, "It is vital that S (should) + 原形 の仮定法現在をとるため、remains ではなく原形 remain にすべきである。"),
        tf(u, 3, "「Hadn't it been for your prompt email, I would have missed the application deadline.」は正しい仮定法の倒置である。", False, "If を省略した倒置文では短縮形 Hadn't を文頭に出すことはできず、Had it not been for ~ とする必要がある。"),
        tf(u, 3, "「He looked as if he hadn't eaten anything for several days.」の hadn't eaten は、主節の looked より前の状態を表す正しい仮定法過去完了である。", True, "主節が過去形 looked で、それ以前から食べていないかのような様子を表すため仮定法過去完了を使う。"),
        tf(u, 3, "「If only I can turn back the clock to last September!」は「昨年の9月に時計を戻せさえすればなあ」を表す正しい仮定法である。", False, "過去の時点に戻したいという事実に反する強い願望なので、can ではなく could（または could have turned）にする必要がある。"),
        tf(u, 3, "「They hid behind the stone wall for fear that the guards might spot them.」は「見張りに見つかるといけないので隠れた」を表す正しい文である。", True, "for fear (that) S might / should + 原形 で「〜するといけないから」を表す。"),
        tf(u, 3, "「Provided that everyone agrees, we will start the clean-up campaign next Sunday.」のように、Provided that は現実の条件（直説法）にも使える。", True, "Provided (that) ~ は仮定法だけでなく「もし〜という条件なら」という通常の条件節（直説法）にも用いられる。"),
        tf(u, 3, "「If I were a bird, I would have flown to your house yesterday.」のように、現在の一般的な状態（仮定法過去）を条件にして過去の帰結を述べることは絶対に不可能である。", False, "「もし（もともと）鳥だったら、昨日君の家へ飛んで行けただろうに」のように、恒常的な事実に反する仮定法過去から過去の帰結へつなぐ文も成り立つ。"),
        tf(u, 3, "「The committee recommended that the budget is revised before the end of March.」は仮定法現在の正しい英文である。", False, "recommend that S (should) + 原形 の仮定法現在をとるため、is revised ではなく be revised としなければならない。"),
        tf(u, 3, "「Were you not to attend the seminar tomorrow, who would take notes for our group?」は否定を含む仮定法未来の正しい倒置文である。", True, "If you were not to attend ~ を倒置すると Were you not to attend ~ となり、not は主語の後ろに置く。"),
        tf(u, 3, "「I wish I would have known about the scholarship program before graduation.」は標準的な英語の規範文法として正しい。", False, "I wish 節内で仮定法過去完了に would have を重ねるのは誤り（非標準）であり、I wish I had known ~ とするのが正しい。"),
        tf(u, 3, "「Should any problem arise during the software installation, contact our support center.」は正しい仮定法未来の倒置である。", True, "If any problem should arise ~ の倒置形 Should any problem arise ~ に命令文が続いた正しい表現である。"),
    ]
    return items


def _build_u2() -> list[dict]:
    """ronri_e2-u2（分詞構文）の問題265問（d1=91, d2=86, d3=88）を構築する。"""
    u = "ronri_e2-u2"
    items: list[dict] = [
        # === 難易度1: 91問 (選択44, 記述24, ○×23) ===
        # --- 選択 (44問) ---
        mc(u, 1, "空所に入る最も適切な分詞の形を選べ。\nLook at the little boy (   ) cheerfully after the colorful butterflies in the meadow.", "running", ("run", "ran", "to run"), "boy（少年）が「走っている」という能動・進行の関係なので現在分詞 running で後置修飾する。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な形を選べ。\nThe old wooden bridge (   ) over a century ago is still used by local farmers.", "built", ("building", "build", "to build"), "bridge（橋）は「建てられた」という受動関係なので過去分詞 built が後ろから修飾する。"),
        mc(u, 1, "感情を表す分詞として、空所に入る最も適切な語を選べ。\nAll the students were deeply (   ) by the astronaut's speech about space exploration.", "inspired", ("inspiring", "inspire", "inspires"), "主語 All the students（人）が「感動させられた」という受動的な感情なので過去分詞 inspired を選ぶ。"),
        mc(u, 1, "空所に当てはまる最も適切な語を選べ。\nThe documentary about deep-sea creatures was so (   ) that I watched it twice.", "fascinating", ("fascinated", "fascinate", "fascinates"), "主語 The documentary（番組）が「人を引きつける・魅了する」性質なので現在分詞 fascinating を用いる。"),
        mc(u, 1, "自然な英文になるように、空所に入る最も適切な分詞を選べ。\n(   ) down the quiet alley, I noticed a small bookstore with warm yellow lights.", "Walking", ("Walked", "Walk", "To walk"), "「静かな路地を歩いていたとき」という能動の分詞構文。主語 I が歩く側なので現在分詞 Walking で始める。"),
        mc(u, 1, "理由を表す分詞構文として、空所に入る最も適切な形を選べ。\n(   ) very tired after the long hike, we decided to take a taxi back to the hotel.", "Feeling", ("Felt", "To feel", "Feel"), "主語 we が「とても疲れていると感じたので」という能動関係なので現在分詞 Feeling を使う。"),
        mc(u, 1, "付帯状況を表す分詞構文として、空所に入る最も適切な語を選べ。\nThe children sat around the campfire, (   ) folk songs together happily.", "singing", ("sang", "sung", "to sing"), "「キャンプファイヤーの周りに座って、楽しく民謡を歌っていた」という同時動作の付帯状況なので singing が適切。"),
        mc(u, 1, "否定の分詞構文になるように、空所に入る正しい語順を選べ。\n(   ) what the French menu said, he politely asked the waiter for recommendations.", "Not knowing", ("Knowing not", "Don't knowing", "Not to know"), "分詞構文を否定形にするときは、分詞の直前に Not（または Never）を置いて Not knowing ~ とする。"),
        mc(u, 1, "受動の分詞構文として、空所に入る最も適切な語を選べ。\n(   ) from the observation deck, the harbor looks like a painting at sunset.", "Seen", ("Seeing", "To see", "Saw"), "主語 the harbor（港）は「見られる」側なので、(Being) が省略された過去分詞 Seen で始める。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\n(   ) in a thick blanket, the newborn puppy slept peacefully beside the fireplace.", "Wrapped", ("Wrapping", "Wrap", "To wrap"), "主語 the newborn puppy は「毛布にくるまれて」という受動関係のため、過去分詞 Wrapped を用いる。"),
        mc(u, 1, "感情動詞の分詞として、空所に入る最も適切な語を選べ。\nThe sudden cancellation of the outdoor concert was very (   ) for all the fans.", "disappointing", ("disappointed", "disappoint", "disappoints"), "主語が The sudden cancellation（事柄）で「（人を）がっかりさせるような」という意味なので disappointing が正しい。"),
        mc(u, 1, "空所を補う最も適切な語を選べ。\nEveryone at the science fair looked (   ) at the robot that could fold paper cranes.", "amazed", ("amazing", "amaze", "to amaze"), "主語 Everyone（人）が「驚かされた（驚いた）」という感情なので過去分詞 amazed を使う。"),
        mc(u, 1, "with + O + C の構文として、空所に入る最も適切な語を選べ。\nMy grandfather was reading the morning newspaper with his glasses (   ) on his nose.", "resting", ("rested", "rest", "to rest"), "his glasses（眼鏡）が鼻の上に「載っている（能動・状態）」なので現在分詞 resting を選ぶ。"),
        mc(u, 1, "付帯状況の with の形として、空所に入る最も適切な語を選べ。\nShe stood silently on the stage with her eyes (   ) before starting the piano solo.", "closed", ("closing", "close", "to close"), "her eyes（目）は本人によって「閉じられた」という受動関係になるため、過去分詞 closed を置く。"),
        mc(u, 1, "空所に入る最も適切な分詞を選べ。\nPlease sweep up the (   ) leaves on the front path before our guests arrive.", "fallen", ("falling", "fall", "fell"), "「（すでに地面に）落ちた葉＝落ち葉」という完了・状態を表すため、過去分詞の形容詞的用法 fallen を使う。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe firefighters rescued a family from the (   ) apartment building just in time.", "burning", ("burned", "burn", "to burn"), "「今まさに燃えている建物」という進行中の能動関係を表すため、現在分詞 burning を前置修飾に用いる。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な語を選べ。\n(   ) near the station, that bakery attracts hundreds of commuters every morning.", "Located", ("Locating", "Locate", "To locate"), "that bakery は「（駅の近くに）位置している＝be located」という受動関係なので過去分詞 Located を用いる。"),
        mc(u, 1, "分詞構文の主語との一致を確認し、空所に入る最も適切な形を選べ。\n(   ) a loud knock at the front door, Ken put down his coffee cup and stood up.", "Hearing", ("Heard", "To hear", "Hear"), "主節の主語 Ken がノックを「聞いた」側（能動）なので現在分詞 Hearing を選ぶ。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\n(   ) left at the traffic light, you will soon see the tall brick clock tower.", "Turning", ("Turned", "Turn", "To turn"), "主語 you が「左に曲がれば」という条件を表す能動の分詞構文（= If you turn left）。現在分詞 Turning が正解。"),
        mc(u, 1, "感情を表す分詞の使い分けとして、空所に入る最も適切な語を選べ。\nThe instructions for assembling this bookshelf are rather (   ) for beginners.", "confusing", ("confused", "confuse", "to confuse"), "主語 The instructions（説明書）が「（人を）混乱させるような」なので現在分詞 confusing を選ぶ。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nI felt completely (   ) after trying to read three chapters of advanced economics in one night.", "exhausted", ("exhausting", "exhaust", "exhausts"), "主語 I（人）が「疲れ切っていた」ので過去分詞 exhausted を選ぶ。"),
        mc(u, 1, "分詞の後置修飾として、空所に入る最も適切な形を選べ。\nThe letter (   ) in neat cursive handwriting belonged to my great-grandmother.", "written", ("writing", "wrote", "write"), "The letter（手紙）は「書かれた」ものなので過去分詞 written で後ろから修飾する。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nWho is that tall woman (   ) to the principal near the library entrance?", "talking", ("talked", "talk", "talks"), "that tall woman が「話している（能動・進行）」ので現在分詞 talking を置く。"),
        mc(u, 1, "with + O + C の構文として、空所に入る最も適切な語を選べ。\nTom listened carefully to the lecture with his arms (   ) across his chest.", "folded", ("folding", "fold", "to fold"), "腕（arms）は人によって「組まれる」側なので過去分詞 folded を使う（with one's arms folded）。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe train pulled away from the platform, (   ) a few late passengers behind.", "leaving", ("left", "leave", "to leave"), "「プラットフォームを発車し、結果として遅れた乗客を残していった」という付帯状況（結果）なので現在分詞 leaving。"),
        mc(u, 1, "否定の分詞構文として、空所に入る最も適切な語順を選べ。\n(   ) any spare change in his pocket, he walked forty minutes back to his dorm.", "Not having", ("Having not", "Not had", "Without having not"), "分詞構文の否定は「Not + 現在分詞」の語順になるため Not having が正しい。"),
        mc(u, 1, "受動の分詞構文として、空所に入る最も適切な形を選べ。\n(   ) in simple everyday English, this guidebook is very easy for tourists to follow.", "Written", ("Writing", "Write", "To write"), "主語 this guidebook が「平易な英語で書かれているので」という受動関係のため、過去分詞 Written で始める。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nHe sat on the park bench with his friendly golden retriever (   ) quietly beside him.", "sleeping", ("slept", "sleep", "to sleep"), "his golden retriever（犬）が「眠っている」という能動・進行の関係なので現在分詞 sleeping を用いる。"),
        mc(u, 1, "感情を表す分詞として、空所に入る最も適切な語を選べ。\nThe audience became deeply (   ) as the violinist played the final sad melody.", "moved", ("moving", "move", "to move"), "The audience（聴衆＝人々）が「感動させられた」ので過去分詞 moved が適切。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\n(   ) in Kyoto, my aunt often sends us boxes of traditional green tea sweets.", "Living", ("Lived", "Live", "To live"), "主語 my aunt が「京都に住んでいるので」という能動関係のため現在分詞 Living を使う。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な語を選べ。\nDo you know the percentage of students (   ) bicycles to school every morning?", "riding", ("ridden", "ride", "rode"), "students が自転車に「乗っている」能動関係なので、現在分詞 riding が students を修飾する。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nWe found a (   ) vase on the floor when we returned from our afternoon walk.", "broken", ("breaking", "break", "broke"), "「（すでに）壊れた花瓶」という受動・完了の状態を表すため過去分詞 broken を前置修飾に使う。"),
        mc(u, 1, "譲歩の分詞構文として、空所に入る最も適切な語を選べ。\n(   ) next door to each other, the two families rarely have time to chat.", "Living", ("Lived", "Live", "To live"), "「隣同士に住んでいるにもかかわらず（= Though they live next door）」という譲歩の分詞構文。能動なので Living。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe bright stars (   ) above the quiet lake made our camping night unforgettable.", "shining", ("shone", "shine", "to shine"), "stars（星）が「輝いている」という能動関係なので現在分詞 shining で後置修飾する。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\n(   ) by heavy snow last winter, the mountain road remained closed until April.", "Covered", ("Covering", "Cover", "To cover"), "主語 the mountain road が「雪に覆われていたので」という受動関係なので過去分詞 Covered を使う。"),
        mc(u, 1, "感情動詞の分詞として、空所に入る最も適切な語を選べ。\nWhy did you look so (   ) when the teacher announced the pop quiz?", "surprised", ("surprising", "surprise", "to surprise"), "主語 you（人）が「驚かされた（驚いた）」状態を表すため、過去分詞 surprised を補語にとる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe old man walked slowly along the river with a wooden cane (   ) in his right hand.", "held", ("holding", "hold", "to hold"), "a wooden cane（木の杖）は「手に握られた」側なので過去分詞 held を使う（または with a wooden cane in his hand）。"),
        mc(u, 1, "分詞構文の意味に合うように、接続詞節へ書き換えたときの空所に入る語を選べ。\n\"Opening the envelope, she found a concert ticket.\" ＝ \"(   ) she opened the envelope, she found a concert ticket.\"", "When", ("Though", "Unless", "Before"), "「封筒を開けると（開けたとき）」という時を表す分詞構文なので接続詞 When が最も自然。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe students (   ) in the school play rehearsed their lines every afternoon.", "performing", ("performed", "perform", "performs"), "students（生徒たち）が劇で「演じる（能動）」ので現在分詞 performing で修飾する。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nMost of the bicycles (   ) in front of the station belong to high school students.", "parked", ("parking", "park", "to park"), "bicycles（自転車）は「駐輪された」側（受動）なので過去分詞 parked が後ろから修飾する。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\n(   ) enough money for the train fare, the traveler had to wait until his friend arrived.", "Not having", ("Having not", "Not had", "Not have"), "否定の分詞構文は Not を分詞の前に置き Not having ~ とする。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nI was really (   ) with the long delay at the international airport yesterday.", "bored", ("boring", "bore", "bores"), "be bored with ~ で「〜にうんざりしている・退屈している」。主語が人（I）なので過去分詞 bored。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe coach watched the final inning carefully with his notebook (   ) on his knee.", "lying", ("lain", "laid", "lay"), "his notebook（ノート）が膝の上に「置かれている（横たわっている）」自動詞 lie の現在分詞は lying。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\n(   ) to the music through her headphones, Yuki didn't notice the doorbell ringing.", "Listening", ("Listened", "Listen", "To listen"), "主語 Yuki が「音楽を聴いていたので」という能動関係のため、現在分詞 Listening を使う。"),

        # --- 記述 (24問) ---
        wr(u, 1, "「森を歩いていて、私たちは珍しい青い鳥を見つけた」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\n(   ) through the forest, we spotted a rare blue bird. [walk]", "Walking", "主語 we が歩く側（能動）なので現在分詞 Walking を文頭に置く。"),
        wr(u, 1, "「遠くから見ると、その大きな岩は眠っているライオンのように見える」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\n(   ) from a distance, the huge rock looks like a sleeping lion. [see]", "Seen", "主語 the huge rock は「見られる」側（受動）なので過去分詞 Seen を用いる。"),
        wr(u, 1, "「何と言ってよいか分からなかったので、彼はただ静かに微笑んだ」となるように、空所に2語を入れよ。\n(   ) what to say, he just smiled quietly.", "Not knowing", "否定の分詞構文は Not + 現在分詞 の語順になるため Not knowing が正解。"),
        wr(u, 1, "「その映画は本当に退屈だったので、私たちは途中で眠ってしまった」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nThe movie was so (   ) that we fell asleep halfway through. [bore]", "boring", "主語 The movie（物）が「人を退屈させる」側なので現在分詞 boring を用いる。"),
        wr(u, 1, "「彼は腕を組んだまま、黙って先生の説明を聞いていた」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nHe listened quietly to the teacher's explanation with his arms (   ). [fold]", "folded", "with + O + C で、腕（his arms）は「組まれる」受動関係なので過去分詞 folded を入れる。"),
        wr(u, 1, "「彼女は犬が後ろについてくる状態で、小川沿いをジョギングした」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nShe jogged along the stream with her dog (   ) behind her. [follow]", "following", "犬（her dog）は「ついてくる」能動関係なので現在分詞 following を入れる。"),
        wr(u, 1, "「この手紙がいつ書かれたのか知っていますか」という受け身の修飾になるように、[ ]内の動詞を過去分詞1語にせよ。\nDo you know the exact date of the letter (   ) by our founder? [write]", "written", "letter（手紙）は「書かれた」側なので過去分詞 written で修飾する。"),
        wr(u, 1, "「その科学者の発見を聞いて、観客全員が深く感動した」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nEveryone in the audience was deeply (   ) by the scientist's discovery. [move]", "moved", "人（Everyone）が「感動させられた」受動の感情を表すため過去分詞 moved を入れる。"),
        wr(u, 1, "「右に曲がると、すぐ右手に郵便局が見えます」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\n(   ) to the right, you will immediately see the post office on your right. [turn]", "Turning", "主語 you が「曲がる（能動）」条件を表す分詞構文なので現在分詞 Turning を入れる。"),
        wr(u, 1, "「彼女はピアノを弾きながら、明るい歌を口ずさんだ」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nShe hummed a cheerful song, (   ) the piano softly. [play]", "playing", "付帯状況（「〜しながら」）を表す能動の分詞構文なので現在分詞 playing を入れる。"),
        wr(u, 1, "「緑豊かな木々に囲まれて、その古い図書館はとても静かに見える」となるように、[ ]内の動詞を過去分詞1語にせよ。\n(   ) by lush green trees, the old library looks very peaceful. [surround]", "Surrounded", "主語 the old library は「囲まれている」受動関係なので過去分詞 Surrounded を置く。"),
        wr(u, 1, "「この町で育ったので、私はあらゆる路地を知り尽くしている」となるように、空所に現在分詞1語を入れよ。\n(   ) up in this town, I know every narrow alley by heart.", "Growing", "「この町で育ったので」は grow up（自動詞）の能動関係なので現在分詞 Growing を使う。"),
        wr(u, 1, "「窓を開けたまま寝てしまったので、今朝は少し寒気がする」となるように、with 構文の空所に適切な形容詞1語を入れよ。\nI fell asleep with the bedroom window (   ), so I feel a bit chilly this morning.", "open", "with + O + 形容詞 の付帯状況。「窓が開いた状態で」は形容詞 open を用いる。"),
        wr(u, 1, "「次の駅に着いたら、必ず荷物を全部持ってください」を意味する分詞構文 \"Arriving at the next station, ...\" の Arriving を接続詞節に書き換えると、冒頭3語はどうなるか。\n(   ) at the next station, please make sure to take all your luggage.", "When you arrive", "主節の命令文の主語 you を補い、「次の駅に着いたら」の時を表す When you arrive と書き換える。", ["If you arrive"]),
        wr(u, 1, "「そのニュースはとても衝撃的だったので、誰もが言葉を失った」となるように、[ ]内の動詞を現在分詞1語にせよ。\nThe news was so (   ) that everyone became speechless. [shock]", "shocking", "主語 The news（事柄）が「人に衝撃を与える」側なので現在分詞 shocking を使う。"),
        wr(u, 1, "「彼女は目を閉じたまま、クラシック音楽に耳を傾けていた」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nShe was listening to classical music with her eyes (   ). [close]", "closed", "目（her eyes）は「閉じられる」受動関係なので過去分詞 closed を入れる。"),
        wr(u, 1, "「十分な時間がなかったので、彼は簡単なメモだけ残した」となるように、空所に2語を入れよ。\n(   ) enough time, he only left a brief note on the desk.", "Not having", "否定の分詞構文は Not を分詞の前に置き Not having ~ とする。"),
        wr(u, 1, "「イタリア製の革靴は世界中で人気がある」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nLeather shoes (   ) in Italy are popular all over the world. [make]", "made", "shoes（靴）は「作られる」側なので過去分詞 made で後置修飾する。"),
        wr(u, 1, "「長いフライトのあと、乗客たちは皆すっかり疲れ切っていた」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nAfter the long flight, all the passengers felt completely (   ). [tire]", "tired", "主語 all the passengers（人）が「疲れさせられた」状態なので過去分詞 tired を用いる。"),
        wr(u, 1, "「彼は口いっぱいに食べ物をほおばったまま話そうとした」となるように、with 構文の空所に形容詞1語を入れよ。\nHe tried to speak with his mouth (   ) of delicious food.", "full", "with + O + 形容詞 の構文。「口がいっぱいの状態で」は形容詞 full（of ~）を用いる。"),
        wr(u, 1, "「公園のベンチに座っている男性は私の歴史の先生です」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nThe man (   ) on the park bench is my history teacher. [sit]", "sitting", "man（男性）が「座っている」能動・進行の関係なので現在分詞 sitting（t を重ねる）を入れる。"),
        wr(u, 1, "「大雨に降られて、私たちは山の小屋に避難しなければならなかった」となるように、[ ]内の動詞を過去分詞1語にせよ。\n(   ) in a heavy downpour, we had to take shelter in a mountain hut. [catch]", "Caught", "be caught in ~（〜に降られる・巻き込まれる）の受動の分詞構文なので過去分詞 Caught を文頭に置く。"),
        wr(u, 1, "「彼女は温かい笑顔を浮かべながら、転校生を教室へ迎え入れた」となるように、[ ]内の動詞を現在分詞1語にせよ。\n(   ) warmly, she welcomed the transfer student into the classroom. [smile]", "Smiling", "主語 she が「微笑みながら」という能動の付帯状況なので現在分詞 Smiling（末尾の e を取る）を使う。"),
        wr(u, 1, "「川で泳いでいる子どもたちの声が遠くから聞こえた」となるように、[ ]内の動詞を現在分詞1語にせよ。\nWe could hear the voices of the children (   ) in the river from afar. [swim]", "swimming", "children が「泳いでいる」能動関係なので現在分詞 swimming（m を重ねる）を使う。"),

        # --- ○× (23問) ---
        tf(u, 1, "「Walking along the beach, a beautiful seashell caught my eye.」は分詞の意味上の主語が一致した正しい文である。", False, "Walking の意味上の主語は「私（I）」だが、主節の主語が a beautiful seashell になっており、貝殻が歩いたという意味になってしまう（懸垂分詞の誤り）。"),
        tf(u, 1, "「Seen from the airplane window, the islands looked like green jewels.」は受動の分詞構文として正しい。", True, "主節の主語 the islands は「見られる」側なので、(Being) が省かれた過去分詞 Seen で始めるのは正しい。"),
        tf(u, 1, "「Knowing not how to use the new ticket machine, he asked a station clerk.」は否定の分詞構文の正しい語順である。", False, "分詞構文の否定では not を分詞の後ろではなく前に置き、「Not knowing how to ~」としなければならない。"),
        tf(u, 1, "「The soccer match was so excited that nobody left the stadium early.」は感情動詞の分詞を正しく使った文である。", False, "主語が The soccer match（試合＝事柄）なので「人を興奮させる」という意味の現在分詞 exciting を使うべきであり、excited は誤り。"),
        tf(u, 1, "「He was reading a magazine with his legs crossed on the sofa.」は正しい付帯状況の with 構文である。", True, "legs（脚）は人によって「組まれる」受動関係にあるため、過去分詞 crossed を使うのが正しい。"),
        tf(u, 1, "「The girl stood at the gate with tears running down her cheeks.」は正しい with 構文である。", True, "tears（涙）が頬を「伝い落ちている」能動・進行の関係なので現在分詞 running が正しい。"),
        tf(u, 1, "「Written in easy English, children can enjoy reading this story.」は正しい分詞構文である。", False, "Written の意味上の主語は「この物語（this story）」であるべきだが、主節の主語が children になっており主語が一致していない。"),
        tf(u, 1, "「Feeling hungry, I made a quick vegetable sandwich for lunch.」を接続詞節に直すと「Because I felt hungry, I made ~」となる。", True, "「お腹が空いたので」という理由を表す分詞構文であり、主節の過去形に合わせて Because I felt ~ と書き換えられる。"),
        tf(u, 1, "「Who is the boy played tennis with your brother over there?」は現在分詞で後置修飾した正しい文である。", False, "the boy はテニスを「している（能動）」側なので、過去分詞 played ではなく現在分詞 playing にしなければならない。"),
        tf(u, 1, "「Many buildings damaged by the typhoon are now being repaired.」は過去分詞の後置修飾として正しい。", True, "buildings は台風によって「被害を受けた（受動）」側なので過去分詞 damaged で修飾できる。"),
        tf(u, 1, "「I was very disappointing when the museum closed earlier than usual.」は文法的に正しい英文である。", False, "主語が I（人）で「がっかりさせられた（がっかりした）」を表すときは過去分詞 disappointed を使う。"),
        tf(u, 1, "「Turning to the left at the corner, you will find the library on your left.」は条件を表す分詞構文として正しい。", True, "「もし角を左に曲がれば」という意味の条件の分詞構文であり、主節の主語 you と一致している。"),
        tf(u, 1, "「Do not wake the slept baby in the cradle.」は「眠っている赤ちゃん」を表す正しい表現である。", False, "「（今）眠っている赤ちゃん」という進行中の状態には現在分詞 sleeping（the sleeping baby）を用いる。"),
        tf(u, 1, "「Look at the broken window near the schoolyard.」は過去分詞の形容詞的用法として正しい。", True, "「（すでに）割られた・壊れた窓」という受動・完了の状態を表す過去分詞 broken が名詞 window を修飾している。"),
        tf(u, 1, "「She left the room with the lights turning on.」は「明かりをつけたまま部屋を出た」を表す正しい英文である。", False, "明かりは「つけられる」または「ついている状態（副詞 on）」であり、「with the lights on」または「turned on」とするのが自然。"),
        tf(u, 1, "「Living near the sea, my uncle enjoys fishing every Sunday morning.」は能動の分詞構文として正しい。", True, "主節の主語 my uncle が「海の近くに住んでいる（能動）」ため、現在分詞 Living で始めるのは正しい。"),
        tf(u, 1, "「Surprising by the sudden thunder, the cat jumped onto the bookshelf.」は正しい受動の分詞構文である。", False, "the cat が「驚かされた（受動）」なので現在分詞 Surprising ではなく過去分詞 Surprised にすべきである。"),
        tf(u, 1, "「The train left the station at noon, arriving in Nagoya two hours later.」のように、付帯状況（連続動作・結果）を文末の分詞構文で表せる。", True, "「正午に駅を出発し、そして2時間後に名古屋に到着した」という連続する結果を表す分詞構文として正しい。"),
        tf(u, 1, "「The lecture about quantum physics was quite confused for high school students.」は正しい英文である。", False, "主語が The lecture（講義）で「（生徒を）混乱させるような」という意味なので現在分詞 confusing を使う。"),
        tf(u, 1, "「Not wanting to disturb anyone, she tiptoed out of the quiet hall.」は否定の分詞構文として正しい。", True, "分詞 wanting の前に Not を置き、主語 she が「邪魔をしたくなかったので」を表す正しい文である。"),
        tf(u, 1, "「The leaves fallen from the maple tree are bright red.」のように、自動詞の過去分詞は単独でも「すでに〜した」という意味を表せる。", True, "fall（落ちる）などの自動詞の過去分詞 fallen は「すでに落ちた（完了）」の意味を表す。"),
        tf(u, 1, "「He kept me waiting for thirty minutes with his phone turning off.」は「スマホの電源を切ったまま」を表す正しい文である。", False, "スマホは「電源を切られた」側なので turning off ではなく過去分詞 turned off（または off）にする必要がある。"),
        tf(u, 1, "「Exhausted from the long journey, the travelers went straight to sleep.」は理由を表す受動の分詞構文として正しい。", True, "travelers が「疲れさせられた（疲れ切った）」側なので、(Being) Exhausted ~ の分詞構文は正しい。"),

        # === 難易度2: 86問 (選択41, 記述24, ○×21) ===
        # --- 選択 (41問) ---
        mc(u, 2, "主節との時制のズレに注意し、空所に入る最も適切な語句を選べ。\n(   ) all her homework before dinner, Aya can now relax and watch her favorite drama.", "Having finished", ("Finishing", "Finished", "To finish"), "「夕食前に宿題をすべて終えてしまったので（完了）、今（現在）くつろげる」という時間差があるため、完了分詞構文 Having finished を使う。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) his ankle in last month's tournament, Daichi is still unable to join team practice.", "Having injured", ("Injuring", "Being injured", "To injure"), "「先月の大会で足首を痛めたので（過去）、今も練習に参加できない（現在）」という時間差を表す完了分詞構文 Having injured が適切。"),
        mc(u, 2, "否定の完了分詞構文として、空所に入る正しい語順を選べ。\n(   ) to London before, my sister felt both nervous and excited at Heathrow Airport.", "Never having been", ("Having never been", "Not being", "Been never having"), "否定語（Never / Not）を含む完了分詞構文では、Never/Not を先頭に置いて Never having + 過去分詞 の語順にする。"),
        mc(u, 2, "接続詞を残した分詞構文として、空所に入る最も適切な形を選べ。\nWhile (   ) for the night bus, I reviewed my English vocabulary cards under the streetlamp.", "waiting", ("waited", "wait", "to wait"), "「待っている間に」という能動関係なので、接続詞 While を残した分詞構文 While waiting ~ が正しい。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nOnce (   ) in an airtight glass jar, these roasted coffee beans stay fresh for weeks.", "stored", ("storing", "store", "to store"), "「ひとたび密閉瓶に保存されると」と beans が「保存される」受動関係なので、Once stored ~ とする。"),
        mc(u, 2, "独立分詞構文の慣用表現として、空所に入る最も適切な語を選べ。\n(   ) speaking, Japanese trains are among the most punctual public transport systems in the world.", "Generally", ("General", "Generalize", "Generality"), "Generally speaking で「一般的に言って」という独立分詞構文の慣用表現になる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) from the dark clouds gathering over the ridge, a thunderstorm will arrive soon.", "Judging", ("Judged", "To judge", "Judge"), "Judging from ~ で「〜から判断すると」を表す慣用的な独立分詞構文である。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な表現を選べ。\n(   ) our limited budget, this community center renovation turned out remarkably well.", "Considering", ("Considered", "Consider", "To consider"), "Considering ~ で「〜を考慮すると」を表す慣用分詞構文（前置詞的用法）。"),
        mc(u, 2, "独立分詞構文として、空所に入る最も適切な語を選べ。\nWeather (   ), the astronomy club will set up telescopes on the rooftop tonight.", "permitting", ("permitted", "permits", "to permit"), "Weather permitting で「天気が許せば（晴れたら）」という独立分詞構文。Weather が「許す」能動関係なので permitting。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThere (   ) no direct flights to that island, travelers must transfer at the regional hub.", "being", ("is", "was", "having"), "There is 構文を分詞構文にすると主語 There を残した独立分詞構文 There being ~（〜がないので）になる。"),
        mc(u, 2, "with + O + C の構文として、空所に入る最も適切な語を選べ。\nThe nervous speaker stood behind the microphone with both hands (   ) slightly.", "shaking", ("shaken", "shake", "to shake"), "both hands（両手）が「震えている（能動・進行）」状態なので現在分詞 shaking を用いる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nShe sat quietly by the window with an open sketchbook (   ) her lap.", "on", ("at", "of", "for"), "with + O（an open sketchbook）+ 前置詞句（on her lap）で「膝の上にスケッチブックを置いたまま」を表す。"),
        mc(u, 2, "完了受動の分詞構文として、空所に入る最も適切な語句を選べ。\n(   ) to wait for nearly two hours, the customers started asking for an explanation.", "Having been kept", ("Having kept", "Keeping", "To be kept"), "主語 the customers は「待たされた」側（受動）であり、かつ質問し始めるより前の動作なので、完了受動の分詞構文 Having been kept が正しい。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nAlthough (   ) as a comedy, the play also contains several deeply moving scenes.", "written", ("writing", "wrote", "to write"), "主語 the play が「喜劇として書かれているけれども」という受動関係なので、Although (it is) written ~ の形になる。"),
        mc(u, 2, "慣用的分詞構文として、空所に入る最も適切な語を選べ。\n(   ) of traditional crafts, did you visit the pottery studio in Mashiko last month?", "Speaking", ("Spoken", "Speak", "To speak"), "Speaking of ~ で「〜と言えば」という話題転換の慣用表現になる。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\n(   ) with last year's record, the number of foreign tourists this spring has doubled.", "Compared", ("Comparing", "Compare", "To compare"), "Compared with ~ で「〜と比較すると」（主語 the number は比較される側）を表す定型表現。"),
        mc(u, 2, "独立分詞構文の形式主語構文として、空所に入る最も適切な語を選べ。\nIt (   ) a national holiday, all the municipal offices and banks were closed.", "being", ("was", "is", "to be"), "接続詞節 Because it was a national holiday の主語が主節と異なるため、形式主語 It を残した独立分詞構文 It being ~ にする。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) speaking, I haven't finished reading that long historical novel yet.", "Frankly", ("Frank", "Frankness", "Franked"), "Frankly speaking で「率直に言って」を表す慣用的な独立分詞構文である。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\n(   ) by the sudden hailstorm, the farmers hurried to protect their greenhouse roofs.", "Alarmed", ("Alarming", "Alarm", "To alarm"), "farmers が「驚かされた（警戒した）」という受動関係なので過去分詞 Alarmed（= Being alarmed）を用いる。"),
        mc(u, 2, "接続詞を残した分詞構文として、空所に入る最も適切な語を選べ。\nUnless (   ) promptly, a minor toothache can turn into a much bigger problem.", "treated", ("treating", "treat", "to treat"), "「迅速に治療されなければ（Unless it is treated ~）」という受動関係なので過去分詞 treated を選ぶ。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) the instructions twice, Maya still wasn't sure which button started the machine.", "Having read", ("Reading", "Read", "To read"), "「2回読み終えたのに（過去の完了）」なお分からなかった、という時間の前後関係を示すため Having read が適切。"),
        mc(u, 2, "with + O + C の構文として、空所に入る最も適切な語を選べ。\nThe young violinist stood on stage with her heart (   ) loudly before the performance.", "beating", ("beaten", "beat", "to beat"), "her heart（心臓）が「どきどき打っている」という能動関係なので現在分詞 beating を用いる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) speaking, this new smartphone model is an upgraded version, not a total redesign.", "Strictly", ("Strict", "Strictness", "Strictly to"), "Strictly speaking で「厳密に言えば」を表す慣用的な分詞構文。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) by the heavy snowstorm, all flights from the northern airport were canceled.", "Being delayed", ("Delaying", "Have delayed", "To delay"), "「猛吹雪によって遅らされたので」という受動の理由を表す分詞構文 Being delayed（または Delayed）。選択肢の中で正しいのは Being delayed。"),
        mc(u, 2, "否定の完了分詞構文として、空所に入る最も適切な語順を選べ。\n(   ) any reply to his first letter, he decided to call the company directly.", "Not having received", ("Having not received", "Not received", "Having received not"), "分詞構文の否定語 Not は完了分詞 Having のさらに前に置くため Not having received が正しい。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nIf (   ) properly, these solar-powered lanterns can last for over ten years.", "maintained", ("maintaining", "maintain", "to maintain"), "「適切に手入れされれば（If they are maintained ~）」という受動関係なので過去分詞 maintained を使う。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) everything into account, moving the conference online was the smartest choice.", "Taking", ("Taken", "Take", "To take"), "Taking everything into account で「あらゆる点を考慮に入れると」を表す慣用分詞構文。"),
        mc(u, 2, "with + O + C の構文として、空所に入る最も適切な語を選べ。\nNever talk to your classmates with your headphones still (   ) during group work.", "on", ("putting", "wore", "to wear"), "with + O（your headphones）+ 副詞（on）で「ヘッドホンをつけたまま」という状態を表す。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\nThe marathon runner collapsed right after crossing the finish line, completely (   ) out.", "worn", ("wearing", "wear", "to wear"), "wear out（疲れ果てさせる）の受動の意味で「すっかり疲れ果てて」なので過去分詞 worn out を使う。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) his wallet on the kitchen table, Ken couldn't pay for the bus fare.", "Having left", ("Leaving", "Left", "To leave"), "「財布を食卓に置き忘れたので、バス代を払えなかった」と時間的前後関係が明確なため、完了分詞構文 Having left が適切。"),
        mc(u, 2, "独立分詞構文として、空所に入る最も適切な語を選べ。\nTime (   ), I would love to show you around the old castle museum after lunch.", "permitting", ("permitted", "permits", "permit"), "Time permitting で「時間が許せば」という独立分詞構文の決まり文句。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nWhen (   ) across a busy intersection, pedestrians should always watch for turning trucks.", "walking", ("walked", "walk", "to walk"), "主語 pedestrians が「歩いているとき（能動）」なので、When walking ~ とする。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) her first novel at age twenty-two, she soon became famous across the country.", "Having published", ("Published", "Publish", "To publish"), "「22歳で処女作を出版したあと、間もなく有名になった」という時間的前後関係を示す完了分詞構文 Having published。"),
        mc(u, 2, "感情や状態を表す分詞として、空所に入る最も適切な語を選べ。\nThough (   ) at first, the exchange student quickly made friends in our homeroom.", "embarrassed", ("embarrassing", "embarrass", "to embarrass"), "the exchange student（人）が「気恥ずかしく思っていた」という感情の状態なので過去分詞 embarrassed。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nHe leaned back in his wooden chair with a thick dictionary (   ) wide open on his desk.", "lying", ("laying", "laid", "lain"), "辞書が机の上に「開いた状態で横たわっている（置いてある）」自動詞 lie の現在分詞は lying。"),
        mc(u, 2, "慣用分詞構文として、空所に入る最も適切な語を選べ。\n(   ) his age, my eighty-year-old grandfather climbs hills remarkably quickly.", "Considering", ("Considered", "Consider", "To consider"), "Considering ~ で「〜を考えると・〜の割には」を表す慣用表現。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) to speak at the international summit, the mayor prepared an English speech carefully.", "Having been invited", ("Inviting", "Having invited", "To invite"), "「国際サミットに招かれたので」という過去の受動を表す完了受動分詞構文 Having been invited を用いる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nThe puppy waited eagerly by the front door with its tail (   ) from side to side.", "wagging", ("wagged", "wag", "to wag"), "尻尾（its tail）が「左右に振れている（能動）」状態なので現在分詞 wagging を用いる。"),
        mc(u, 2, "空所に入る最も適切な語句を選べ。\n(   ) the final bus by just two minutes, we had no choice but to walk home.", "Having missed", ("Missing", "Missed", "To miss"), "「たった2分差で最終バスに乗り遅れてしまったので、歩いて帰るしかなかった」という完了分詞構文 Having missed。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nThough (   ) in a small town, the museum houses a world-famous collection of ceramics.", "located", ("locating", "locate", "to locate"), "主語 the museum が「位置している（be located）」という受動の形なので、Though located ~ となる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) roughly from the Latin word for 'library,' this term is still used in modern French.", "Derived", ("Deriving", "Drive", "To derive"), "be derived from ~（〜に由来する）の受動の分詞構文なので過去分詞 Derived を文頭に置く。"),

        # --- 記述 (24問) ---
        wr(u, 2, "「宿題をすべて終えたので、健太は散歩に出かけた」となるように、完了分詞構文を作る2語を空所に入れよ。\n(   ) all his homework, Kenta went out for a pleasant walk.", "Having finished", "主節（went out）より前の完了した動作を表すため、完了分詞構文 Having + 過去分詞（Having finished / Having done / Having completed）を用いる。", ["Having done", "Having completed"]),
        wr(u, 2, "「一度も海外へ行ったことがないので、私は初フライトに胸が高鳴っている」となるように、空所に3語を入れよ。\n(   ) abroad before, I am very excited about my first international flight.", "Never having been", "経験の欠如を表す完了分詞構文の否定では、Never を先頭に置いて Never having been ~ とする。", ["Not having been"]),
        wr(u, 2, "「天気が許せば、来週の日曜日に植物園を訪れる予定です」となるように、独立分詞構文の空所に1語を入れよ。\nWeather (   ), we plan to visit the botanical garden next Sunday.", "permitting", "Weather permitting で「天気が許せば」を表す慣用的な独立分詞構文である。"),
        wr(u, 2, "「他に方法がないので、私たちは翌朝まで駅で待つことにした」となるように、独立分詞構文の空所に1語を入れよ。\nThere (   ) no other choice, we decided to wait at the station until morning.", "being", "There is 構文を独立分詞構文にすると、主語 There を残して There being ~ となる。"),
        wr(u, 2, "「彼女の表情から判断すると、面接はとてもうまくいったに違いない」となるように、Jで始まる分詞1語を空所に入れよ。\n(   ) from her cheerful expression, the job interview must have gone very well.", "Judging", "Judging from ~ で「〜から判断すると」を表す慣用分詞構文である。"),
        wr(u, 2, "「一般的に言って、春と秋は京都を訪れるのに最適な季節だ」となるように、Gで始まる副詞1語を空所に入れよ。\n(   ) speaking, spring and autumn are the best seasons to visit Kyoto.", "Generally", "Generally speaking で「一般的に言って」を表す慣用表現である。"),
        wr(u, 2, "「率直に言って、君の新しいデザインのほうが以前のものよりずっと良いと思う」となるように、Fで始まる副詞1語を空所に入れよ。\n(   ) speaking, I think your new design is much better than the previous one.", "Frankly", "Frankly speaking で「率直に言って」を表す慣用分詞構文である。"),
        wr(u, 2, "「ひとたび開けられたら、この牛乳パックは冷蔵庫で保管すべきです」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nOnce (   ), this carton of milk should be kept in the refrigerator. [open]", "opened", "milk carton は「開けられる」受動関係なので、接続詞 Once を残した受動の分詞構文 Once opened ~ とする。"),
        wr(u, 2, "「図書館で勉強している間に、私は古い同級生にばったり会った」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nWhile (   ) in the public library, I ran into an old classmate. [study]", "studying", "主語 I が「勉強している」能動・進行の関係なので、While studying ~ となる。"),
        wr(u, 2, "「彼はポケットに両手を入れたまま、駅のホームをぶらぶら歩いていた」となるように、with 構文の空所に前置詞1語を入れよ。\nHe strolled along the station platform with both hands (   ) his pockets.", "in", "with + O + 前置詞句（in his pockets）で「両手をポケットに入れたまま」を表す。"),
        wr(u, 2, "「明かりをつけたまま寝てしまったので、部屋がとても明るかった」となるように、with 構文の空所に副詞1語を入れよ。\nI fell asleep with the room lights (   ), so the bedroom felt very bright.", "on", "with + O + 副詞（on）で「明かりをつけたままで」という付帯状況を表す。"),
        wr(u, 2, "「その通知を受け取ってから、彼女は急いで新幹線の手配をした」となるように、完了受動の分詞構文になるよう空所に3語を入れよ。\n(   ) of the sudden change, she quickly booked a bullet train ticket.", "Having been informed", "「通知された（受動）あとで（時間差）」を表すため、Having been informed（または Having been notified / told）を用いる。", ["Having been notified", "Having been told"]),
        wr(u, 2, "「去年の記録と比べると、今年の参加者は大幅に増えている」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\n(   ) with last year's record, the number of participants has grown sharply this year. [compare]", "Compared", "Compared with ~ で「〜と比較すると」という受動の慣用分詞構文になる。"),
        wr(u, 2, "「時間が許せば、午後のシンポジウムにも参加したいと思っています」となるように、独立分詞構文の空所に1語を入れよ。\nTime (   ), I would also like to attend the afternoon symposium.", "permitting", "Time permitting で「時間が許せば」を表す定型の独立分詞構文。"),
        wr(u, 2, "「厳密に言えば、トマトは植物学的には果実に分類される」となるように、Sで始まる副詞1語を空所に入れよ。\n(   ) speaking, a tomato is classified as a fruit in botany.", "Strictly", "Strictly speaking で「厳密に言えば」を表す慣用表現。"),
        wr(u, 2, "「日曜日だったので、美術館の前の通りは家族連れでにぎわっていた」となるように、形式主語を使った独立分詞構文の空所に1語を入れよ。\nIt (   ) Sunday, the street in front of the museum was crowded with families.", "being", "主節の主語（the street）と異なるため形式主語 It を残した独立分詞構文 It being Sunday とする。"),
        wr(u, 2, "「その町について言えば、来月新しい文化ホールが開館する予定だ」となるように、Sで始まる分詞1語を空所に入れよ。\n(   ) of that town, a new cultural hall is scheduled to open there next month.", "Speaking", "Speaking of ~ で「〜と言えば」を表す慣用分詞構文である。"),
        wr(u, 2, "「その年の経験を考慮すると、彼はよくやったと思う」となるように、Cで始まる前置詞的用法の分詞1語を空所に入れよ。\n(   ) his limited experience, I think he handled the crisis very well.", "Considering", "Considering ~ で「〜を考慮すると」を表す独立分詞構文由来の表現。"),
        wr(u, 2, "「彼は疲れてはいたけれども、夜遅くまで翻訳の作業を続けた」となるように、接続詞を残した受動の分詞構文の空所に1語を入れよ。\nThough (   ), he continued working on the translation late into the night.", "exhausted", "Though (he was) exhausted（または tired）で「疲れていたけれども」を表す。", ["tired"]),
        wr(u, 2, "「以前その曲を聴いたことがなかったので、私はそのメロディに夢中になった」となるように、否定の完了分詞構文の空所に3語を入れよ。\n(   ) that song before, I immediately fell in love with its melody.", "Never having heard", "「それまで一度も聴いたことがなかったので」は Never having heard（または Not having heard）で表す。", ["Not having heard"]),
        wr(u, 2, "「母は帽子をかぶったまま、台所で買い物リストを確認していた」となるように、with 構文の空所に副詞1語を入れよ。\nMy mother checked the shopping list in the kitchen with her hat (   ).", "on", "with + O + on で「（帽子や眼鏡などを）身につけたままで」という状態を表す。"),
        wr(u, 2, "「その小説を二度読み終えてから、私は詳しい書評を書き始めた」となるように、完了分詞構文の空所に2語を入れよ。\n(   ) the novel twice, I began writing a detailed book review.", "Having read", "「二度読み終えてから（完了）」書き始めた、という時間差を示す完了分詞構文 Having read が適切。"),
        wr(u, 2, "「注意深く使われれば、このガラス製の実験器具は何年も持ちます」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nIf (   ) with care, this glass laboratory tool will last for many years. [use]", "used", "主語 this glass laboratory tool は「使われる」側なので、If (it is) used ~ と過去分詞を用いる。"),
        wr(u, 2, "「あらゆる要素を考慮すると、電車で移動するほうがバスより安全だ」となるように、Tで始まる分詞1語を空所に入れよ。\n(   ) everything into account, traveling by train is safer than riding a bus.", "Taking", "Taking everything into account で「あらゆる点を考慮に入れると」を表す慣用表現。"),

        # --- ○× (21問) ---
        tf(u, 2, "「Having never visited Hokkaido before, I was amazed by the vast snowfields.」は否定の完了分詞構文の正しい語順である。", False, "否定語（Not / Never）は分詞構文の先頭に置くのが規則であり、「Never having visited ~」とするのが正しい。"),
        tf(u, 2, "「There being no bus at that late hour, we shared a taxi back to the dorm.」は独立分詞構文として正しい。", True, "There is 構文を分詞構文にする場合、形式上の主語 There を残して There being ~ とする。"),
        tf(u, 2, "「Weather permitted, the outdoor music festival will start at two o'clock.」は独立分詞構文として正しい。", False, "Weather が「許す（能動）」という意味なので、過去分詞 permitted ではなく現在分詞 permitting（Weather permitting）にする。"),
        tf(u, 2, "「Generally speaking, mornings are quieter than afternoons in this library.」のように、慣用的な独立分詞構文では主節と主語が一致しなくてよい。", True, "Generally speaking / Judging from ~ / Speaking of ~ などの慣用分詞構文（懸垂分詞の例外）では、一般の人（we/you）が意味上の主語となる。"),
        tf(u, 2, "「While waited for the train, I read two chapters of my textbook.」は接続詞を残した正しい分詞構文である。", False, "主語 I が電車を「待っていた（能動）」ので、While waiting for ~ にしなければならない。"),
        tf(u, 2, "「Once opened, the canned soup must be consumed within two days.」は接続詞を残した受動の分詞構文として正しい。", True, "the canned soup が「開けられた（受動）」側なので、Once (it is) opened ~ は文法的に正しい。"),
        tf(u, 2, "「He entered the study with a cup of hot tea in his hand.」のように、with + O + C の C には前置詞句を置ける。", True, "with + 名詞 + 前置詞句（in his hand）で「手に〜を持ったまま」を表すことができる。"),
        tf(u, 2, "「Having lost my keys yesterday, I couldn't enter my apartment last night.」は時間差を表す完了分詞構文として正しい。", True, "鍵を失くした動作（Having lost）が部屋に入れなかった時点より前に起きているため、完了分詞構文が適切である。"),
        tf(u, 2, "「Judged from his accent, he must have grown up in southern England.」は「彼の訛りから判断すると」を表す正しい表現である。", False, "「〜から判断すると」という慣用的な独立分詞構文は常に現在分詞の Judging from ~ を使う。"),
        tf(u, 2, "「Comparing with ten years ago, summer temperatures in this city have risen noticeably.」は正しい英文である。", False, "主語 summer temperatures は「比較される」側なので、Comparing ではなく過去分詞の Compared with ~ を使う。"),
        tf(u, 2, "「Not having received any confirmation email, she contacted the airline customer desk.」は正しい完了分詞構文である。", True, "Not が Having の前に置かれており、確認メールを受け取っていないことが連絡する前の事実として正しく表されている。"),
        tf(u, 2, "「It was Sunday, all the shops on the main street were closed.」は独立分詞構文として正しい英文である。", False, "接続詞なしで2つの節をカンマだけでつなぐことはできず、独立分詞構文「It being Sunday, ~」にする必要がある。"),
        tf(u, 2, "「Strictly speaking, whales are mammals rather than fish.」は「厳密に言えば」を表す正しい慣用分詞構文である。", True, "Strictly speaking は意味上の主語を一般の人とする正しい慣用的独立分詞構文である。"),
        tf(u, 2, "「He fell asleep on the sofa with the television leave on.」は正しい with 構文である。", False, "テレビは「つけられたままにされる」受動関係なので、原形 leave ではなく過去分詞 left（with the television left on または on）とする。"),
        tf(u, 2, "「Having been praised by the strict coach, the rookie felt much more confident.」は完了受動の分詞構文として正しい。", True, "「褒められた（受動）あとで（完了）」自信がついたという時間差と態の両方を正しく表している。"),
        tf(u, 2, "「Unless inviting, guests are not allowed to enter the private lounge.」は接続詞を残した分詞構文として正しい。", False, "guests は「招待される」側なので、Unless inviting ではなく過去分詞の Unless invited にすべきである。"),
        tf(u, 2, "「Considering how young he is, his violin technique is astonishing.」は正しい分詞構文の表現である。", True, "Considering ~ は「〜を考慮すると」という意味で、節や名詞を後ろにとることができる慣用表現である。"),
        tf(u, 2, "「She sat near the fireplace with her wet boots drying beside the hearth.」は正しい with 構文である。", True, "boots が暖炉のそばで「乾きつつある（能動・進行）」状態を表すため現在分詞 drying を用いるのは自然で正しい。"),
        tf(u, 2, "「Spoken of famous bridges in Japan, have you ever seen the Kintaikyo Bridge?」は「〜と言えば」を表す正しい表現である。", False, "「〜と言えば」を表す慣用表現は Spoken of ではなく現在分詞の Speaking of ~（または Talking of ~）である。"),
        tf(u, 2, "「Being written in 1920, the diary provides valuable insights into daily life back then.」と「Written in 1920, ...」では、後者のほうが「〜されたので」として自然によく使われる。", True, "受動の分詞構文では通常 Being を省略して過去分詞（Written ~）から始めるのが自然である。"),
        tf(u, 2, "「Not having slept well for two nights, Tom drank a strong cup of espresso.」は正しい完了分詞構文である。", True, "Not が先頭にあり、主節（drank）より前に眠れなかった状態が続いていたことを表す正しい完了分詞構文である。"),

        # === 難易度3: 88問 (選択42, 記述24, ○×22) ===
        # --- 選択 (42問) ---
        mc(u, 3, "懸垂分詞（Dangling participle）を避けるため、空所に続く主節として最も適切なものを選べ。\nWalking through the quiet botanical garden, (   ).", "I spotted several rare orchids.", ("several rare orchids caught my eye.", "the fragrance of rare orchids filled the air.", "many colorful butterflies flew around the fountain."), "分詞 Walking の意味上の主語は人間（I）でなければならないため、主節の主語も I に一致させる必要がある。"),
        mc(u, 3, "主節と分詞の意味上の主語が正しく一致するように、空所に入る最も適切な文を選べ。\nHaving completed the rigorous safety inspection, (   ).", "the engineers cleared the bridge for traffic.", ("the bridge was opened to traffic immediately.", "cars were allowed to cross the river again.", "a green flag was raised by the supervisor."), "Having completed（検査を完了した）の主語は「技術者たち（the engineers）」なので、主節の主語も the engineers にする。"),
        mc(u, 3, "独立分詞構文の慣用表現として、空所に入る最も適切な語を選べ。\nAll things (   ), the municipal renovation project stayed remarkably close to its original budget.", "considered", ("considering", "to consider", "consider"), "All things considered で「すべての事情を考慮すると」という受動型の独立分詞構文の決まり文句になる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nOther things (   ) equal, customers generally prefer products with clearer warranty terms.", "being", ("are", "were", "having been"), "Other things being equal で「他の条件が同じであれば」という独立分詞構文の定型表現になる。"),
        mc(u, 3, "独立分詞構文として、空所に入る最も適切な語を選べ。\nThe final signal (   ), all eight rowing teams dipped their oars into the river simultaneously.", "given", ("giving", "gave", "to give"), "主語 The final signal（合図）は「与えられる」受動関係なので、独立分詞構文 The signal (being) given が正しい。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) of the schedule change in advance, the guest speaker arrived at the empty auditorium.", "Not having been notified", ("Having not notified", "Not notifying", "Not having notified"), "「前もって知らされていなかったため（過去の受動の否定）」という意味なので、Not having been notified が正解。"),
        mc(u, 3, "独立分詞構文として、空所に入る最も適切な表現を選べ。\nNobody (   ) any further questions, the chairperson declared the meeting adjourned.", "having", ("had", "to have", "has"), "主節の主語（the chairperson）と異なる主語 Nobody を残した独立分詞構文「誰にも質問がなかったので」は Nobody having ~。"),
        mc(u, 3, "分詞由来の前置詞・接続詞的用法として、空所に入る最も適切な語を選べ。\n(   ) the severe shortage of trained pilots, the airline had to reduce domestic flights.", "Given", ("Giving", "Give", "To give"), "Given + 名詞（または Given that ~）で「〜を考慮すると／〜を前提とすれば」を表す慣用表現である。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) that the ferry arrives on schedule, we will reach the island before noon.", "Assuming", ("Assumed", "Assume", "To assume"), "Assuming (that) ~ で「もし〜だと仮定すると」（= Supposing that）を表す分詞構文由来の接続詞的表現。"),
        mc(u, 3, "without + O + C の構文として、空所に入る最も適切な形を選べ。\nThe old factory operated for months without any safety checks (   ) properly.", "conducted", ("conducting", "conduct", "to conduct"), "safety checks（安全点検）は「実施される」受動関係なので、without + O + 過去分詞（conducted）を用いる。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nShe managed to climb out of the narrow cave without anyone (   ) her in the dark.", "noticing", ("noticed", "notice", "to notice"), "anyone（誰か）が彼女に「気づく（能動）」ことなく、なので without + O + 現在分詞（noticing）を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nPlease remain (   ) until the seatbelt sign above your head turns off completely.", "seated", ("seating", "seat", "to seat"), "remain seated で「座ったままでいる」（seat は他動詞「座らせる」なので人が「座っている」状態は過去分詞 seated）。"),
        mc(u, 3, "分詞の叙述的用法として、空所に入る最も適切な語を選べ。\nWhen the fire alarm sounded, a rescue dog came (   ) down the corridor toward us.", "running", ("ran", "run", "to run"), "come / go + 現在分詞 で「〜しながらやって来る／行く」を表す（come running「走って来る」）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) that he is only fourteen, his understanding of classical harmony is extraordinary.", "Granted", ("Granting", "Grant", "To grant"), "Granted (that) ~ で「たとえ〜だとしても／〜は認めるとしても」という譲歩を表す分詞構文由来の表現。"),
        mc(u, 3, "独立分詞構文として、空所に入る最も適切な語を選べ。\nNight (   ) on rapidly, the mountaineers pitched their emergency tent before dark.", "coming", ("came", "come", "to come"), "主語 Night が「迫ってくる（能動）」ので、独立分詞構文 Night coming on ~ となる。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nWe received an official letter (   ) the new scholarship requirements for next spring.", "regarding", ("regarded", "regard", "to regard"), "regarding（＝concerning）は現在分詞が前置詞化した語で「〜に関して」を意味する。"),
        mc(u, 3, "懸垂分詞を含まない正しい文になるように、空所に入る最も適切な主節を選べ。\nHaving been carefully restored by local artisans, (   ).", "the wooden shrine regained its original splendor.", ("visitors admired the wooden shrine's original splendor.", "photographs of the wooden shrine appeared in newspapers.", "the town mayor praised the artisans' delicate skill."), "Having been restored（修復された）の主語は「その木造の神社（the wooden shrine）」でなければならない。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) twice before signing the lease, Ken noticed a hidden clause about extra fees.", "Reading", ("Having been read", "Read", "Being read"), "Ken が「2回読んだ（能動）」動作なので、能動の分詞 Reading（または Having read）を使う。"),
        mc(u, 3, "with + O + C の構文として、空所に入る最も適切な語を選べ。\nThe old fisherman stood on the wooden pier with the salt wind (   ) his gray hair.", "tousling", ("tousled", "tousle", "to tousle"), "the salt wind（潮風）が彼の白髪を「乱している（能動）」なので現在分詞 tousling を用いる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) a single word of Portuguese, she still managed to navigate the Lisbon subway easily.", "Not speaking", ("Speaking not", "Not spoken", "Having not spoken"), "主語 she がポルトガル語を「話さない（能動）」ので否定の分詞構文 Not speaking が適切。"),
        mc(u, 3, "分詞構文の時制と態を見極め、空所に入る最も適切な表現を選べ。\n(   ) from the main highway for over three hours, the village had no cell phone signal.", "Cut off", ("Cutting off", "Having cut off", "To cut off"), "the village（村）は幹線道路から「遮断されていた（be cut off from ~）」受動関係なので、過去分詞 Cut off で始める。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe hikers stood (   ) in amazement as the morning mist lifted over the canyon.", "frozen", ("freezing", "freeze", "to freeze"), "「驚嘆して凍りついた（立ちすくんだ）ように立っていた」という受動的な状態を表すため、過去分詞 frozen を用いる。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) to catch the morning ferry, we skipped breakfast and rushed down to the pier.", "Determined", ("Determining", "Determine", "To determine"), "be determined to V（〜しようと決心している）の受動形を用いた分詞構文なので、過去分詞 Determined を文頭に置く。"),
        mc(u, 3, "独立分詞構文として、空所に入る最も適切な語句を選べ。\nThe storm (   ), the coastal ferries resumed normal service before dusk.", "having passed", ("passing", "was passed", "to pass"), "「嵐が過ぎ去ったあとで（完了）」フェリーが運航を再開した、という独立分詞構文 The storm having passed が最も的確。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) in the center of the historic square, the bronze fountain dates back to 1840.", "Standing", ("Stood", "Being stood", "To stand"), "stand（立っている・位置している）は自動詞なので、噴水が主語でも過去分詞 Stood にはならず現在分詞 Standing を使う。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) to working late hours, the magazine editor finished the layout well before dawn.", "Accustomed", ("Accustoming", "Accustom", "To accustom"), "be accustomed to -ing（〜することに慣れている）の受動の分詞構文なので過去分詞 Accustomed で始める。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nHe spent the entire afternoon sitting on the porch, (   ) the migrating geese fly south.", "watching", ("watched", "watch", "to watch"), "He が渡り鳥を「見ながら（能動）」過ごしたという付帯状況なので現在分詞 watching を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) by his previous failure, the young inventor approached the second prototype much more carefully.", "Humbled", ("Humbling", "Humble", "To humble"), "be humbled by ~（〜によって謙虚にさせられる）の受動の分詞構文。主語 the young inventor が受け手なので Humbled。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) what may, our neighborhood volunteer group will hold the charity bazaar this Saturday.", "Come", ("Coming", "Came", "To come"), "Come what may は仮定法現在・倒置に由来する慣用句「何があろうとも」（= Whatever may come）である。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nWith the final exam (   ) closer every day, the study room stayed full until closing time.", "drawing", ("drawn", "drew", "to draw"), "draw closer（近づく）は自動詞的用法なので、the final exam が「近づいている」能動関係として現在分詞 drawing を使う。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) how steeply the trail climbed, the guide reminded everyone to pace themselves.", "Knowing", ("Known", "Knew", "To know"), "主節の主語 the guide が「知っていたので（能動）」という理由を表す分詞構文。know は状態動詞でも分詞構文で Knowing ~ とできる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) his ankle slightly during warm-up, the sprinter decided to withdraw as a precaution.", "Having twisted", ("Twisting", "Twisted", "To twist"), "「ウォーミングアップ中に足首を軽くひねったので（主節より前の出来事）」棄権を決めたため、完了分詞構文 Having twisted が適切。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThere (   ) little hope of repairing the antique clock, the owner displayed it as art.", "being", ("was", "is", "having"), "独立分詞構文 There being ~（〜がほとんどないので）の形をとる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) in a thick wool coat, she felt warm even as the icy wind blew across the plaza.", "Dressed", ("Dressing", "Dress", "To dress"), "be dressed in ~（〜を着ている）の受動構文から Being が省かれた分詞構文 Dressed in ~。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe old lighthouse stood proudly on the cliff, (   ) ships safely through the fog for decades.", "guiding", ("guided", "guide", "to guide"), "lighthouse（灯台）が船を「導いてきた（能動）」という付帯状況なので現在分詞 guiding を用いる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) by a lack of funding, the community orchestra had to postpone its winter concert.", "Faced", ("Facing", "Face", "To face"), "be faced with / by ~（〜に直面している）の受動表現を用いるとき（前置詞 by/with があるとき）は過去分詞 Faced が正しい（Facing なら前置詞なし）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe committee published a detailed report (   ) the environmental impact of the new dam.", "concerning", ("concerned", "concern", "to concern"), "concerning（＝about / regarding）は「〜に関する」を表す分詞由来の前置詞である。"),
        mc(u, 3, "条件を表す受動の分詞構文として、空所に入る最も適切な語を選べ。\n(   ) from the northern ridge, this volcanic peak would look almost completely symmetrical.", "Viewed", ("Viewing", "View", "To view"), "主語 this volcanic peak は「見られる」側（受動）なので、条件を表す受動の分詞構文 Viewed ~ を用いる。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) to the loud applause of the crowd, the retiring captain waved one last time.", "Listening", ("Listened", "Listen", "To listen"), "listen to ~ は自動詞＋前置詞なので、主語 the retiring captain が「耳を傾けながら（能動）」として Listening to ~ となる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nThe toddler went (   ) across the living room rug as soon as he heard his mother's voice.", "crawling", ("crawled", "crawl", "to crawl"), "go + 現在分詞 で「〜しながら行く」。ここでは「ハイハイしながら行った」なので crawling。"),
        mc(u, 3, "次の4つの英文のうち、分詞の意味上の主語（懸垂分詞）に関する誤りを含むものを1つ選べ。", "Driving down the mountain road, the snowy peaks came into view.", ("Driving down the mountain road, we saw the snowy peaks come into view.", "Viewed from the hilltop, the harbor town looked remarkably peaceful.", "Weather permitting, the rowing competition will begin at nine o'clock."), "「Driving down ~」の意味上の主語は運転している人であるべきだが、主節の主語が the snowy peaks（雪山が運転していること）になっており懸垂分詞の誤り。"),
        mc(u, 3, "次の4つの英文のうち、分詞構文および独立分詞構文の用法として文法的に誤りを含むものを1つ選べ。", "Not having been telling about the detour, the driver entered the closed road.", ("Not having been told about the detour, the driver entered the closed road.", "All things considered, the outdoor festival was a great success.", "Given the tight schedule, we had better start the rehearsal immediately."), "driver は迂回路について「知らされなかった（受動）」側なので、telling ではなく過去分詞 told（Not having been told）にする必要がある。"),

        # --- 記述 (24問) ---
        wr(u, 3, "「あらゆる事情を考慮すると、その計画は成功だったと言える」となるように、独立分詞構文の空所に過去分詞1語を入れよ。\nAll things (   ), we can say that the community project was a success.", "considered", "All things considered で「すべての事情を考慮すると」を表す定型の独立分詞構文である。"),
        wr(u, 3, "「他の条件が同じであれば、より軽い素材を使った設計が選ばれる」となるように、独立分詞構文の空所に1語を入れよ。\nOther things (   ) equal, the design using lighter materials will be chosen.", "being", "Other things being equal で「他の条件が同じであれば」を表す慣用的な独立分詞構文である。"),
        wr(u, 3, "「事前にその変更を知らされていなかったので、彼女は古い会場へ行ってしまった」となるように、空所に4語を入れよ。\n(   ) of the venue change beforehand, she went to the old hall.", "Not having been informed", "「知らされていなかった（過去の完了受動の否定）」は Not having been informed（または notified / told）で表す。", ["Not having been notified", "Not having been told"]),
        wr(u, 3, "「嵐が過ぎ去ったので、漁船は次々と港を出発した」となるように、独立分詞構文の空所に2語を入れよ。\nThe storm (   ), the fishing boats left the harbor one after another.", "having passed", "主語 The storm を残した完了の独立分詞構文「嵐が過ぎ去ったので」は The storm having passed とする。", ["having ended", "having stopped"]),
        wr(u, 3, "「彼女の年齢を考えると、そのピアニストの技術は驚くべきものだ」となるように、Gで始まる分詞由来の前置詞1語を空所に入れよ。\n(   ) her young age, the pianist's technical skill is astonishing.", "Given", "Given + 名詞 で「〜を考慮すると／〜を前提とすれば」を表す分詞由来の前置詞的表現である。"),
        wr(u, 3, "「誰もそれ以上質問がなかったので、議長は会議を閉会した」となるように、独立分詞構文の空所に1語を入れよ。\nNobody (   ) any further questions, the chairperson closed the meeting.", "having", "独立分詞構文「誰も〜がなかったので」は Nobody having ~ となる。"),
        wr(u, 3, "「一つも明かりがつけられないまま、子どもたちはそっと台所へ忍び込んだ」となるように、without 構文の空所に過去分詞1語を入れよ。\nThe children crept into the kitchen without a single light (   ) on.", "turned", "without + O（a single light）+ 過去分詞（turned on）で「一つの明かりもつけられない状態で」を表す。", ["switched"]),
        wr(u, 3, "「この合図が与えられるとすぐに、すべての選手が一斉に走り出した」となるように、独立分詞構文の空所に過去分詞1語を入れよ。\nThe signal (   ), all the runners dashed forward at the same instant.", "given", "主語 The signal は「与えられる」受動関係なので、独立分詞構文 The signal (being) given とする。"),
        wr(u, 3, "「飛行機が離陸するまで、どうぞお座りのままでお待ちください」となるように、sで始まる過去分詞1語を空所に入れよ。\nPlease remain (   ) until the airplane has safely taken off.", "seated", "remain seated で「座ったままでいる」（seat は他動詞のため、人が座っている状態は過去分詞 seated）。"),
        wr(u, 3, "「たとえ経験が浅いとしても、その新人の分析力は非常に優れている」となるように、Gで始まる分詞由来の語1語を空所に入れよ。\n(   ) that he lacks experience, the newcomer's analytical skill is impressive.", "Granted", "Granted (that) ~ で「たとえ〜だとしても／〜は認めるとしても」を表す分詞構文由来の表現である。"),
        wr(u, 3, "「もし電車が時間通りに着くと仮定すれば、私たちは開演に間に合う」となるように、Aで始まる分詞由来の語1語を空所に入れよ。\n(   ) that the train arrives on time, we will reach the theater before the curtain rises.", "Assuming", "Assuming (that) ~ で「〜と仮定すると」を表す分詞構文由来の表現である。"),
        wr(u, 3, "「太陽が沈みつつある状態で、釣り人たちは岸辺に向かって漕ぎ始めた」となるように、[ ]内の動詞を適切な分詞にして1語入れよ。\nWith the sun (   ) behind the hills, the fishermen began rowing toward the shore. [sink]", "sinking", "太陽（the sun）が「沈みつつある」能動・進行の関係なので現在分詞 sinking を入れる。", ["setting"]),
        wr(u, 3, "「誰にも気づかれることなく、その猫は裏庭から台所へ滑り込んだ」となるように、without 構文の空所に現在分詞1語を入れよ。\nThe stray cat slipped from the backyard into the kitchen without anyone (   ) it.", "noticing", "without + O（anyone）+ 現在分詞（noticing / seeing）で「誰にも気づかれずに（＝誰もそれに気づかずに）」を表す。", ["seeing"]),
        wr(u, 3, "「夜が迫ってきたので、探検隊は川辺にキャンプを設営することにした」となるように、独立分詞構文の空所に現在分詞1語を入れよ。\nNight (   ) on, the expedition team decided to pitch camp beside the river.", "coming", "Night coming on で「夜が迫ってきたので」を表す定型的な独立分詞構文である。"),
        wr(u, 3, "「あなたの問い合わせに関して、担当者から明日までに返信いたします」となるように、rで始まる分詞由来の前置詞1語を空所に入れよ。\n(   ) your recent inquiry, our manager will send you a reply by tomorrow.", "Regarding", "Regarding（または Concerning）は現在分詞が前置詞化した語で「〜に関して」を意味する。"),
        wr(u, 3, "「激しい雨に打たれて、その古いテントはついに破れてしまった」となるように、[ ]内の動詞を過去分詞1語にせよ。\n(   ) by the relentless rain, the old canvas tent finally tore open. [beat]", "Beaten", "テントは雨に「打ちつけられる」受動関係なので、過去分詞 Beaten（または Struck / Hit）を文頭に置く。"),
        wr(u, 3, "「何が起こっても、私たちは地域の清掃活動を続けるつもりだ」となるように、慣用表現の冒頭1語を空所に入れよ。\n(   ) what may, we intend to continue our neighborhood clean-up project.", "Come", "Come what may で「何があろうとも」を表す慣用句である。"),
        wr(u, 3, "「子どもたちが笑いながら駆け寄ってくるのを見て、祖父母は相好を崩した」となるように、come + 現在分詞の空所に1語を入れよ。\nSeeing their grandchildren come (   ) toward them, the grandparents smiled brightly.", "running", "come running で「走ってやって来る」を表す（come / go + 現在分詞の用法）。"),
        wr(u, 3, "「新しい制度に関する詳細な資料が全社員に配布された」となるように、cで始まる分詞由来の前置詞1語を空所に入れよ。\nDetailed handouts (   ) the new policy were distributed to all employees.", "concerning", "concerning（＝regarding）は「〜に関する」を意味する分詞由来の前置詞である。"),
        wr(u, 3, "「一度もスキーをしたことがないので、彼は雪山でバランスを保つのに苦労した」となるように、否定の完了分詞構文の空所に3語を入れよ。\n(   ) skied before, he had trouble keeping his balance on the snowy slope.", "Never having", "経験の欠如を表す否定の完了分詞構文では Never having + 過去分詞 の語順にする。", ["Not having"]),
        wr(u, 3, "「危険を十分に承知していたので、消防士たちは慎重に建物へ入った」となるように、空所に現在分詞1語を入れよ。\n(   ) fully aware of the danger, the firefighters entered the building cautiously.", "Being", "補語が形容詞句（aware of ~）の分詞構文で、意味を明確にするため Being を残して Being aware of ~ とする。"),
        wr(u, 3, "「彼女は風になびくスカーフを首に巻いたまま自転車をこいでいた」となるように、with 構文の空所に現在分詞1語を入れよ。\nShe rode her bicycle along the coast with her silk scarf (   ) in the breeze.", "fluttering", "scarf が風の中で「ひらひらなびいている（能動・進行）」なので、現在分詞 fluttering（または blowing / waving）を用いる。", ["blowing", "waving"]),
        wr(u, 3, "「その古い時計は100年以上前に作られたもので、今も正確に時を刻んでいる」となるように、完了受動の分詞構文の空所に3語を入れよ。\n(   ) over a century ago, the antique clock still keeps accurate time.", "Having been made", "100年以上前（過去）に「作られた（受動）」ことと今も動いている（現在）ことの時間差を示す完了受動分詞構文 Having been made（または built / crafted）が適切。", ["Having been built", "Having been crafted"]),
        wr(u, 3, "「必要な書類がすべてそろっていなければ、申請は受理されません」となるように、接続詞を残した受動の分詞構文の空所に過去分詞1語を入れよ。\nUnless (   ) with all required documents, your application will not be accepted.", "submitted", "主語 your application は「提出される」側なので、Unless (it is) submitted ~ とする。"),

        # --- ○× (22問) ---
        tf(u, 3, "「Entering the dark auditorium, the stage lights suddenly turned on.」は懸垂分詞（Dangling participle）の誤りを含む文である。", True, "Entering の意味上の主語は人間であるはずだが、主節の主語が the stage lights になっており、意味上の主語が一致していない。"),
        tf(u, 3, "「All things considering, the municipal budget plan is quite reasonable.」は正しい独立分詞構文である。", False, "「あらゆる事情を考慮すると」の慣用的な独立分詞構文は All things considered（受動の過去分詞）でなければならない。"),
        tf(u, 3, "「Other things being equal, shorter commuting time leads to higher job satisfaction.」は正しい独立分詞構文である。", True, "Other things being equal で「他の条件が同じであれば」を表す正しい独立分詞構文である。"),
        tf(u, 3, "「Not having been told about the road closure, we drove straight toward the bridge.」は完了受動の分詞構文として正しい。", True, "Not が先頭に来て、主節より前に「知らされていなかった（受動）」ことを正しく表している。"),
        tf(u, 3, "「The conference ended without a single agreement reached.」は without + O + 過去分詞 を正しく使った英文である。", True, "agreement（合意）は「達せられる（reach an agreement の受動）」側なので、過去分詞 reached を置くのが正しい。"),
        tf(u, 3, "「Please remain seating until the museum staff guides you to the exit.」は「お座りのままでお待ちください」の正しい英文である。", False, "seat は「〜を座らせる」という他動詞なので、人が座ったままでいることは受動状態の過去分詞 seated（remain seated）で表す。"),
        tf(u, 3, "「Given the limited time available, our team produced an impressive prototype.」は分詞由来の表現を正しく使っている。", True, "Given + 名詞句 で「〜を考慮すると／〜を前提とすれば」を表す正しい表現である。"),
        tf(u, 3, "「The signal giving, all the sailboats started racing across the bay.」は正しい独立分詞構文である。", False, "signal（合図）は「与えられる」受動関係なので、giving ではなく過去分詞 given（The signal given）とする必要がある。"),
        tf(u, 3, "「Stood on the hilltop, the medieval castle overlooks the entire valley.」は正しい分詞構文である。", False, "stand（建っている・立っている）は自動詞で受け身にできないため、Stood ではなく現在分詞 Standing にすべきである。"),
        tf(u, 3, "「Come what may, we must protect the coastal wetlands for future generations.」は「何があろうとも」を表す正しい表現である。", True, "Come what may は仮定法現在・倒置に由来する確立された慣用表現として正しい。"),
        tf(u, 3, "「Looking out of the train window, Mount Fuji appeared clearly above the clouds.」は懸垂分詞の誤りがない正しい文である。", False, "富士山が電車の窓の外を見ていることになってしまうため、主節を「we saw Mount Fuji appear ~」のように修正する必要がある。"),
        tf(u, 3, "「With winter approaching rapidly, the migratory birds began flying south.」は正しい with 構文である。", True, "winter が「近づいてくる（能動）」状態なので現在分詞 approaching を用いるのは正しい。"),
        tf(u, 3, "「Granted that the cost is slightly higher, this solar panel lasts twice as long.」は譲歩を表す正しい表現である。", True, "Granted (that) ~ で「たとえ〜だとしても」という譲歩を表す正しい接続詞的用法である。"),
        tf(u, 3, "「He left the studio without nobody noticing his early departure.」は正しい without 構文である。", False, "without の後ろに否定語 nobody を置くと二重否定になるため、without anyone noticing ~ にしなければならない。"),
        tf(u, 3, "「Nobody having any objections, the proposed schedule was approved unanimously.」は独立分詞構文として正しい。", True, "主節の主語（the proposed schedule）と異なる意味上の主語 Nobody を残した正しい独立分詞構文である。"),
        tf(u, 3, "「Accustoming to cold northern winters, the hikers walked easily through the snow.」は正しい分詞構文である。", False, "be accustomed to ~（〜に慣れている）の受動形から Being が省かれた形なので、過去分詞 Accustomed to ~ にしなければならない。"),
        tf(u, 3, "「We received several inquiries concerning the updated admission guidelines.」の concerning は「〜に関する」を表す正しい用法である。", True, "concerning は現在分詞から前置詞化した語で「〜に関して・〜についての」を正しく表している。"),
        tf(u, 3, "「The excited children came ran into the living room on Christmas morning.」は正しい分詞の用法である。", False, "come の後ろに別の過去形動詞 ran を並べることはできず、現在分詞 running（came running）としなければならない。"),
        tf(u, 3, "「Weather permitting, the rowing regatta will be held tomorrow morning.」で、permitting は Weather が「許す（能動）」ことを表している。", True, "Weather permits（天気が許す）の能動関係に基づくため、現在分詞 permitting を使う。"),
        tf(u, 3, "「Not having been read the instructions, he assembled the desk incorrectly.」は正しい分詞構文である。", False, "主語 he が説明書を「読んだ（能動）」かどうかの話なので、受動の been を入れず Not having read ~ とすべきである。"),
        tf(u, 3, "「Night coming on, the travelers looked for an inn along the country road.」は独立分詞構文として正しい。", True, "Night（夜）が主節の travelers と異なるため主語を残し、come on（迫る）は自動詞なので現在分詞 coming on を使う。"),
        tf(u, 3, "「Faced a serious financial crisis, the company decided to sell its unused warehouse.」は正しい分詞構文である。", False, "前置詞（with / by）なしで「〜に直面している」を表すなら能動の Facing ~ とし、Faced を使うなら Faced with ~ とする必要がある。"),
    ]
    return items


def _build_u3() -> list[dict]:
    """ronri_e2-u3（倒置と強調）の問題266問（d1=90, d2=87, d3=89）を構築する。"""
    u = "ronri_e2-u3"
    items: list[dict] = [
        # === 難易度1: 90問 (選択43, 記述24, ○×23) ===
        # --- 選択 (43問) ---
        mc(u, 1, "強調構文になるように、空所に入る最も適切な語を選べ。\nIt was my younger sister (   ) baked this delicious apple pie this morning.", "who", ("which", "whom", "where"), "「このアップルパイを焼いたのは私の妹だ」と主語（人）を強調する It was ~ that/who の強調構文。人なので who（または that）が適切。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nIt was in Kyoto (   ) my grandparents first met during a spring festival.", "that", ("which", "who", "what"), "場所を表す前置詞句（in Kyoto）を強調する強調構文は It is/was ~ that ... を用いる（where ではなく that が標準）。"),
        mc(u, 1, "動詞の強調表現になるように、空所に入る最も適切な語を選べ。\nShe really (   ) enjoy classical violin music, even though she rarely goes to concerts.", "does", ("is", "has", "do"), "現在形の一般動詞（enjoy）を強調するときは、主語が三人称単数なら does + 動詞の原形 を使う。"),
        mc(u, 1, "過去の行為を強調する表現として、空所に入る最も適切な語を選べ。\nI (   ) lock the back gate before going to bed last night, I promise!", "did", ("do", "was", "had"), "過去の動詞（lock）を強調して「本当に鍵をかけたのだ」と言うときは did + 動詞の原形 を使う。"),
        mc(u, 1, "肯定文に同意する倒置表現として、空所に入る最も適切な表現を選べ。\nA: Ken can play the trumpet very well. / B: (   )", "So can Yuki.", ("Neither can Yuki.", "So Yuki can.", "Can Yuki so."), "「〜もまたそうだ」を表すときは「So + 助動詞/be動詞/do + 主語」の倒置語順にする。"),
        mc(u, 1, "否定文に同意する倒置表現として、空所に入る最も適切な表現を選べ。\nA: I haven't read the latest science magazine yet. / B: (   )", "Neither have I.", ("So have I.", "Neither I have.", "Nor I haven't."), "否定文を受けて「私もまだ〜ない」と言うときは「Neither/Nor + 助動詞 + 主語」の語順にする。"),
        mc(u, 1, "否定語の倒置として、空所に入る最も適切な語順を選べ。\nNever (   ) seen such a colorful sunset over the Pacific Ocean.", "have I", ("I have", "did I", "I had"), "否定語 Never が文頭に出ると「疑問文と同じ倒置語順（助動詞 have + 主語 I）」になる。"),
        mc(u, 1, "空所に入る最も適切な語順を選べ。\nSeldom (   ) outside on stormy winter evenings when the wind blows fiercely.", "does he go", ("he goes", "goes he", "he does go"), "準否定語 Seldom（めったに〜ない）が文頭に置かれると、一般動詞現在形なら does + 主語 + 動詞の原形 の倒置になる。"),
        mc(u, 1, "場所の副詞句を文頭に置いた全倒置として、空所に入る最も適切な語順を選べ。\nOn the top of the steep hill (   ) an ancient stone watchtower.", "stood", ("did stand", "standing", "was stand"), "場所を表す前置詞句（On the top ~）が文頭に出ると、主語が名詞（an ancient stone watchtower）なら「動詞 + 主語」の全倒置（did は不要）になる。"),
        mc(u, 1, "空所に入る最も適切な語順を選べ。\nLook down the street! Here (   ) the bright yellow school bus.", "comes", ("is coming", "come", "does come"), "Here / There が文頭で主語が名詞（the bright yellow school bus）のときは「Here + 自動詞（comes）+ 名詞主語」の倒置になる。"),
        mc(u, 1, "主語が代名詞のときの語順に注意し、空所に入る最も適切なものを選べ。\nWait a moment—I heard a whistle! Yes, here (   )!", "it comes", ("comes it", "does it come", "coming it"), "Here / There が文頭でも主語が代名詞（it / he / you など）の場合は倒置せず「Here + 代名詞 + 動詞」の語順になる。"),
        mc(u, 1, "疑問詞を強調する慣用表現として、空所に入る最も適切な語句を選べ。\nWhat (   ) are you trying to build with those cardboard boxes in the garage?", "on earth", ("in earth", "on world", "at the earth"), "疑問詞を強める「いったい全体」の表現は What on earth ~? または What in the world ~? を用いる。"),
        mc(u, 1, "接続詞節内の省略として、空所に入る最も適切な表現を選べ。\nWhen (   ) in Kyoto, my father used to walk along the Kamo River every morning.", "young", ("was young", "he young", "youngly"), "When (he was) young のように、時間や条件の接続詞節内で主節と同じ主語＋be動詞が省略されることがある。"),
        mc(u, 1, "空所に入る最も適切な省略表現を選べ。\nPlease bring extra drinking water if (   ) for the afternoon mountain hike.", "necessary", ("is necessary", "necessity", "necessarily"), "if (it is) necessary で「もし必要ならば」を表す慣用的な省略表現。"),
        mc(u, 1, "強調構文の語順として正しいものを選べ。\nIt was (   ) that our school basketball team won the prefectural championship.", "last autumn", ("in last autumn", "when last autumn", "during last autumn"), "last autumn（副詞句）の前に前置詞 in は不要。強調構文 It was last autumn that ~ が正しい。"),
        mc(u, 1, "空所に入る最も適切な動詞の形を選べ。\nPlease (   ) sit down and make yourself comfortable while I brew some green tea.", "do", ("does", "did", "are"), "命令文を強調して「ぜひ〜してください」と言うときは、動詞の原形の前に Do（ここでは文中のため do）を置く。"),
        mc(u, 1, "肯定文に同意する倒置表現として、空所に入る最も適切な表現を選べ。\nA: My older brother enjoys baking sourdough bread. / B: (   )", "So does my sister.", ("So is my sister.", "Neither does my sister.", "So my sister does."), "一般動詞 enjoys を受けているため、So + does + 主語 の倒置形を使う。"),
        mc(u, 1, "否定文に同意する倒置表現として、空所に入る最も適切な表現を選べ。\nA: I wasn't able to solve the last geometry problem. / B: (   )", "Nor was I.", ("Nor did I.", "So was I.", "Nor I was."), "be動詞の否定文（wasn't）を受けているため、Nor（または Neither）+ was + I の倒置形が正しい。"),
        mc(u, 1, "準否定語の倒置として、空所に入る最も適切な語順を選べ。\nLittle (   ) that the small café would soon become famous across the country.", "did we know", ("we knew", "knew we", "had we know"), "Little（ほとんど〜ない）が文頭に出ると倒置が起き、過去形なら「did + 主語 + 動詞の原形」となる。"),
        mc(u, 1, "空所に入る最も適切な語順を選べ。\nRarely (   ) such a clear view of Mount Fuji from our classroom window.", "do we get", ("we get", "get we", "are we get"), "準否定語 Rarely が文頭に出ると「助動詞 do + 主語 + 動詞の原形」の倒置になる。"),
        mc(u, 1, "場所を表す副詞句の倒置として、空所に入る最も適切な語順を選べ。\nUnder the huge oak tree (   ) two wooden benches painted dark green.", "were", ("was", "did be", "being"), "全倒置では後ろの名詞主語（two wooden benches = 複数）に動詞の数を一致させるため were を使う。"),
        mc(u, 1, "空所に入る最も適切な語句を選べ。\nIt was an antique wooden clock (   ) my grandfather bought in Vienna fifty years ago.", "that", ("who", "what", "when"), "強調されている要素が物（an antique wooden clock）なので、強調構文では that（または which）を使う。"),
        mc(u, 1, "疑問詞の強調表現として、空所に入る最も適切な語句を選べ。\nWhere (   ) did you find this antique brass compass?", "in the world", ("on the world", "in earth", "by the world"), "「いったいどこで」を意味する強調表現は Where in the world ~?（または Where on earth ~?）である。"),
        mc(u, 1, "空所に入る最も適切な省略表現を選べ。\nCall me anytime before nine o'clock if (   ); I will be happy to help you review.", "possible", ("it possible", "possibly", "to possible"), "if (it is) possible で「もし可能なら」を表す慣用的な省略表現。"),
        mc(u, 1, "動詞の強調として、空所に入る最も適切な語を選べ。\nThe museum looks small from outside, yet it (   ) hold an impressive collection inside.", "does", ("is", "has", "do"), "単数主語 it に対する現在形の一般動詞 hold を強調するため does を補う。"),
        mc(u, 1, "否定語の倒置として、空所に入る最も適切な語順を選べ。\nNever (   ) forget the kindness shown by our host family in Melbourne.", "will I", ("I will", "shall not I", "do I will"), "助動詞 will を含む文で Never が文頭に置かれると、助動詞 will と主語 I が倒置して Never will I ~ となる。"),
        mc(u, 1, "強調構文の語として、空所に入る最も適切なものを選べ。\nIt is regular daily practice (   ) turns a beginner into a confident speaker.", "that", ("what", "who", "whom"), "物事（regular daily practice）を強調する強調構文なので that を使う。"),
        mc(u, 1, "空所に入る最も適切な語順を選べ。\nThere (   ) the final ferry of the evening across the calm bay.", "goes", ("going", "is go", "go"), "There が文頭で主語が単数名詞（the final ferry）なので「There + goes + 名詞主語」の全倒置となる。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nA: My parents lived in Sapporo for five years. / B: (   )", "So did mine.", ("So were mine.", "Neither did mine.", "So mine did."), "一般動詞の過去形 lived を受けているため、So + did + 主語（mine）で「私の両親もそうでした」を表す。"),
        mc(u, 1, "省略表現として、空所に入る最も適切な語を選べ。\nThough (   ) after the long cycling tour, Ken helped unload all the camping gear.", "tired", ("was tired", "he tired", "tiring"), "Though (he was) tired のように、譲歩の接続詞節で主語＋be動詞が省略された形。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nIt was because of the heavy rain (   ) the baseball match was postponed.", "that", ("why", "which", "so"), "理由を表す前置詞句（because of the heavy rain）を強調する強調構文でも後ろは that（why は不可）を用いる。"),
        mc(u, 1, "方向を表す副詞の倒置として、空所に入る最も適切な語順を選べ。\nIn (   ) the cheerful coach holding a box of fresh oranges.", "walked", ("did walk", "walking", "was walked"), "方向の副詞 In が文頭で主語が名詞（the cheerful coach）なので「In + 自動詞（walked）+ 名詞主語」の全倒置になる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nWait here for a moment—if (   ), I will bring you a larger chair from the hall.", "needed", ("need", "needing", "to need"), "if (it is) needed で「もし必要とされれば」という接続詞節内の S+be 省略表現。"),
        mc(u, 1, "否定表現の倒置として、空所に入る最も適切な語順を選べ。\nSeldom (   ) seen the northern sky shine so brightly with winter stars.", "have we", ("we have", "did we", "are we"), "Seldom が文頭に置かれた現在完了の文なので、助動詞 have と主語 we が倒置し Seldom have we seen ~ となる。"),
        mc(u, 1, "強調構文として、空所に入る最も適切な表現を選べ。\nIt was Ms. Sato (   ) taught our class how to write clear English essays.", "who", ("which", "whose", "where"), "人（Ms. Sato）を主格として強調しているため、who（または that）を選ぶ。"),
        mc(u, 1, "動詞を強調する表現として、空所に入る最も適切な語を選べ。\n(   ) be careful when you carry those fragile glass beakers up the stairs.", "Do", ("Are", "Did", "Does"), "be動詞の命令文（Be careful）を強調するときも Do を文頭に置いて Do be careful ~ とする。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nA: Tom doesn't drink coffee late at night. / B: (   )", "Neither do I.", ("Neither am I.", "So do I.", "Neither I do."), "一般動詞の否定文（doesn't drink）を受けているため、Neither + do + I が正しい。"),
        mc(u, 1, "場所の副詞句による全倒置として、空所に入る最も適切な動詞を選べ。\nBehind the old stone church (   ) a peaceful garden full of white roses.", "lies", ("lie", "are", "were"), "後ろの主語 a peaceful garden が単数名詞なので、単数動詞 lies（横たわっている・ある）が一致する。"),
        mc(u, 1, "代名詞主語の語順に注意し、空所に入る最も適切な語順を選べ。\n\"Where is my library card?\" \"Oh, look on your desk—there (   )!\"", "it is", ("is it", "does it be", "be it"), "There が文頭でも主語が代名詞（it）のときは倒置せず there it is の語順にする。"),
        mc(u, 1, "強調構文として、空所に入る最も適切な語を選べ。\nIt was during our summer trip (   ) we first heard the traditional folk song.", "that", ("when", "which", "where"), "時の前置詞句（during our summer trip）を強調する場合も、後ろを導く語は that を用いる。"),
        mc(u, 1, "準否定語が文頭に置かれたときの語順に注意し、空所に入る最も適切なものを選べ。\nLittle (   ) that the quiet coastal café would soon win a national architectural prize.", "did the young owner expect", ("the young owner expected", "expected the young owner", "was the young owner expect"), "否定語 Little が文頭に出ているため「did + 主語（the young owner）+ 動詞の原形（expect）」の倒置になる。"),
        mc(u, 1, "省略表現として、空所に入る最も適切な語を選べ。\nWhile (   ) in Tokyo, my cousin visited three different science museums.", "staying", ("stayed", "he staying", "to stay"), "While (he was) staying ~ で、接続詞 While の後ろの S + be が省略された形。"),
        mc(u, 1, "疑問詞強調として、空所に入る最も適切な語句を選べ。\nHow (   ) did you manage to fix that broken clock without any instructions?", "on earth", ("on the earth", "in earth", "at world"), "「いったいどうやって」と疑問詞 How を強調する慣用表現は How on earth ~? である。"),

        # --- 記述 (24問) ---
        wr(u, 1, "「その色あせた手紙を見つけたのはまさに私の妹だった」となるように、強調構文の空所に1語を入れよ。\nIt was my younger sister (   ) found the faded letter in the attic.", "who", "人（my younger sister）を強調する強調構文では who（または that）を用いる。", ["that"]),
        wr(u, 1, "「彼は昨日本当に君に電話したのだ」と動詞を強調するとき、空所に助動詞1語を入れよ。\nHe (   ) call you yesterday afternoon, though your phone was turned off.", "did", "過去の一般動詞（call）を強調するときは did + 動詞の原形 を用いる。"),
        wr(u, 1, "「彼女は本当に毎日ピアノを練習している」と動詞を強調するとき、空所に助動詞1語を入れよ。\nShe (   ) practice the piano every single day after school.", "does", "三人称単数現在形の一般動詞（practice）を強調するときは does + 動詞の原形 を用いる。"),
        wr(u, 1, "「私も同じです（私もスペイン語を話せます）」という意味になるように、倒置の空所に3語を入れよ。\nA: I can speak a little Spanish. / B: (   )", "So can I", "肯定文を受けて「〜もまたそうだ」と言うときは「So + 助動詞 + 主語」とする。"),
        wr(u, 1, "「私もまだその博物館を訪れていません」という意味になるように、倒置の空所に3語を入れよ。\nA: I haven't visited the new science museum yet. / B: (   )", "Neither have I", "否定文を受けて「〜もまたそうでない」と言うときは「Neither（または Nor）+ 助動詞 + 主語」とする。", ["Nor have I"]),
        wr(u, 1, "「あのような素晴らしいオーロラは今まで一度も見たことがない」となるように、倒置の空所に2語を入れよ。\nNever (   ) seen such a magnificent aurora in the night sky.", "have I", "否定語 Never が文頭にあるため、現在完了の助動詞 have と主語 I が倒置する。"),
        wr(u, 1, "「彼はめったに学校に遅刻しない」となるように、倒置の空所に2語を入れよ。\nSeldom (   ) late for morning homeroom.", "is he", "準否定語 Seldom が文頭に出ると、be動詞 is と主語 he が倒置して Seldom is he ~ となる。"),
        wr(u, 1, "「丘の上に白い灯台が建っていた」となるように、全倒置の空所に[ ]内の動詞の適切な過去形1語を入れよ。\nOn top of the hill (   ) a white lighthouse. [stand]", "stood", "場所の副詞句が文頭で主語が名詞（a white lighthouse）のため、全倒置「動詞（stood）+ 主語」となる。"),
        wr(u, 1, "「ほら、私たちのバスが来たよ」となるように、Here を文頭に置いた倒置の空所に動詞1語を入れよ。\nLook down the street! Here (   ) our bus.", "comes", "Here が文頭で主語が名詞（our bus）のときは「Here + 動詞（comes）+ 名詞主語」となる。"),
        wr(u, 1, "「ほら、彼らがやって来たよ」となるように、代名詞主語の語順に気をつけて空所に2語を入れよ。\nLook toward the gate! Here (   )!", "they come", "Here が文頭でも主語が代名詞（they）のときは倒置せず「Here + 代名詞 + 動詞」の語順にする。"),
        wr(u, 1, "「いったい全体何が起こっているのですか」と疑問詞を強めるとき、空所に2語を入れよ。\nWhat (   ) is happening outside in the hallway?", "on earth", "疑問詞を強調する表現は What on earth ~? または What in the world ~? である。", ["in the world"]),
        wr(u, 1, "「もし可能なら、明日午前10時に会議を始めましょう」となるように、接続詞節内の省略を使った空所に1語を入れよ。\nIf (   ), let's start the meeting at ten tomorrow morning.", "possible", "If (it is) possible で「もし可能なら」を表す慣用的な省略表現。"),
        wr(u, 1, "「彼女はほとんど知らなかったのだが、その小さな町は翌年有名になった」となるように、倒置の空所に2語を入れよ。\nLittle (   ) know that the quiet town would become famous the following year.", "did she", "準否定語 Little が文頭に置かれた過去形の文なので、did + 主語 she + 原形 know となる。"),
        wr(u, 1, "「ぜひ静かにしてください」と命令文を強調するとき、空所に1語を入れよ。\n(   ) be quiet while the musicians are tuning their instruments.", "Do", "be動詞で始まる命令文を強調するときも、文頭に Do を置いて Do be ~ とする。"),
        wr(u, 1, "「私たちが初めて出会ったのはまさに10月の大阪だった」となるように、強調構文の空所に1語を入れよ。\nIt was in Osaka in October (   ) we first met each other.", "that", "場所や時の前置詞句を強調する強調構文でも、後ろを導く語は that を用いる。"),
        wr(u, 1, "「姉も昨日は図書館に行きませんでした」という意味になるように、倒置の空所に3語を入れよ。\nTom didn't go to the library yesterday, and (   ) my sister.", "neither did", "否定の節を受けて「〜もまたそうでない」と言うときは neither（または nor）+ did + 主語 とする。", ["nor did"]),
        wr(u, 1, "「若いころは、祖母は毎日山道を歩いて学校へ通っていた」となるように、接続詞節内の省略を使った空所に形容詞1語を入れよ。\nWhen (   ), my grandmother walked along a mountain path to school every day.", "young", "When (she was) young で主語＋be動詞が省略されている。"),
        wr(u, 1, "「彼女はその小説を本当に楽しんで読んでいる」となるように、動詞を強調する助動詞1語を空所に入れよ。\nAlthough the book is thick, she (   ) enjoy reading every chapter.", "does", "主語 she（三人称単数現在）の動詞 enjoy を強調するため does を補う。"),
        wr(u, 1, "「必要であれば、いつでもオンラインで追加資料をダウンロードできます」となるように、省略表現の空所に形容詞1語を入れよ。\nIf (   ), you can download additional materials online anytime.", "necessary", "If (it is) necessary で「もし必要ならば」を表す省略表現。", ["needed"]),
        wr(u, 1, "「庭の奥に古い石の井戸がある」となるように、場所の副詞句が文頭に出た全倒置の空所にbe動詞1語を入れよ。\nAt the back of the garden (   ) an old stone well.", "is", "後ろの主語 an old stone well が単数名詞なので単数動詞 is（または stands / lies）を用いる。", ["stands", "lies"]),
        wr(u, 1, "「いったいどこでそんな珍しい切手を見つけたのですか」と疑問詞を強めるとき、空所に3語を入れよ。\nWhere (   ) did you find such a rare postage stamp?", "in the world", "疑問詞を強調する慣用表現は in the world（または on earth）である。", ["on earth"]),
        wr(u, 1, "「めったにそんな激しいひょうを見ることはない」となるように、倒置の空所に2語を入れよ。\nRarely (   ) see such a heavy hailstorm in early May.", "do we", "Rarely が文頭に出ると疑問文の語順になり、do we + 原形 see（または can we 等）となる。", ["can we", "will you"]),
        wr(u, 1, "「私の兄もそのコンサートを楽しみました」という意味になるように、倒置の空所に3語を入れよ。\nI really enjoyed the jazz concert last night, and (   ) my brother.", "so did", "肯定文を受けて「〜もまたそうだ」と続けるときは so + did + 主語（my brother）の倒置になる。"),
        wr(u, 1, "「この橋の設計を手がけたのはその有名な建築家だった」となるように、強調構文の冒頭2語を空所に入れよ。\n(   ) the famous architect who designed this suspension bridge.", "It was", "過去の事柄を強調する強調構文は「It was + 強調語句 + who/that ...」で始める。"),

        # --- ○× (23問) ---
        tf(u, 1, "「It was Ken that broke the window by accident.」は人（Ken）を強調する正しい強調構文である。", True, "強調構文 It is/was ~ that ... では、強調される語句が人であっても who の代わりに that を使うことができる。"),
        tf(u, 1, "「It was in 2020 when the new stadium opened.」は正しい強調構文である。", False, "時を表す語句を強調する場合でも、強調構文では原則として when ではなく that を使う（It was in 2020 that ~）。"),
        tf(u, 1, "「She does likes chocolate cake very much.」は動詞を強調した正しい英文である。", False, "動詞を強調する do / does / did の後ろには動詞の原形を置くため、likes ではなく like（She does like ~）にする。"),
        tf(u, 1, "「Never I have heard such a moving violin performance.」は否定語を文頭に出した正しい倒置文である。", False, "否定語 Never が文頭に出ると助動詞と主語が倒置するため、「Never have I heard ~」としなければならない。"),
        tf(u, 1, "「A: I don't like bitter coffee. / B: Neither do I.」は否定文への同意として正しい表現である。", True, "一般動詞の否定文に対して「私もそうではない」と同意するときは「Neither/Nor + do + 主語」を使う。"),
        tf(u, 1, "「Here comes it around the corner.」は「ほら、それが角を曲がって来たよ」を表す正しい語順である。", False, "Here / There が文頭でも主語が代名詞（it）のときは倒置せず、「Here it comes」の語順にする。"),
        tf(u, 1, "「On the desk lay three thick dictionaries.」は場所の副詞句を文頭に置いた正しい全倒置の文である。", True, "場所の前置詞句が文頭で主語が名詞（three thick dictionaries）のため、「動詞 lay（lieの過去形）+ 主語」の全倒置が正しい。"),
        tf(u, 1, "「Seldom does she complain about working overtime.」は準否定語を文頭に置いた正しい倒置文である。", True, "Seldom が文頭に出たため、一般動詞現在形の疑問文と同じ「does + 主語 + 原形（complain）」の倒置になっている。"),
        tf(u, 1, "「What on the earth are you doing in the attic?」は疑問詞を強調する正しい慣用表現である。", False, "慣用句では the を付けずに「on earth」または「in the world」とするのが正しい。"),
        tf(u, 1, "「Please contact me if necessary before Friday.」は「必要であれば」を表す正しい省略表現である。", True, "if (it is) necessary のように、接続詞節内の形式主語 it + be動詞 を省略した正しい表現である。"),
        tf(u, 1, "「Do comes to visit our booth at the school festival!」は命令文を強調した正しい文である。", False, "命令文の強調の Do の後ろは動詞の原形にするため、Do come ~ としなければならない。"),
        tf(u, 1, "「A: Kenji is going to join the choir. / B: So am I.」は肯定文への同意を表す正しい表現である。", True, "be動詞（is going）を受けて「私もそうだ」と返すときは「So + am + I」の形をとる。"),
        tf(u, 1, "「Little did she know that her letter had already arrived.」は「彼女はその手紙がすでに届いていたことをほとんど知らなかった」を表す正しい倒置文である。", True, "Little（ほとんど〜ない）が文頭に出ることで「did + 主語 + 原形（know）」の倒置が正しく行われている。"),
        tf(u, 1, "「It is Kyoto where I want to visit next spring.」は正しい強調構文である。", False, "visit は他動詞で目的語をとるため Kyoto に前置詞 in は不要であり、かつ強調構文のつなぎには where ではなく that（または which）を使う。"),
        tf(u, 1, "「When young, my father used to swim across that wide lake.」は接続詞節内の S + be を省略した正しい英文である。", True, "接続詞 When の後ろに主節の主語と同じ主語＋be動詞（he was）が省略されており、文法的に正しい。"),
        tf(u, 1, "「Under the wooden bridge was two small fishing boats.」は場所の副詞句による正しい倒置文である。", False, "全倒置では後ろに置かれた主語（two small fishing boats = 複数）に動詞を合わせるため、was ではなく were にしなければならない。"),
        tf(u, 1, "「He did finished his science report before midnight.」は過去の行為を強調した正しい英文である。", False, "強調の助動詞 did の後ろには動詞の原形（finish）を置くため、finished は誤りである。"),
        tf(u, 1, "「A: I didn't understand the last math question. / B: So didn't I.」は否定文への同意として正しい。", False, "否定文に対して「私も〜ない」と同意するときは So ではなく Neither / Nor（Neither did I.）を用いる。"),
        tf(u, 1, "「There goes the school bell for the afternoon classes.」は「ほら、午後の授業のチャイムが鳴った」を表す正しい倒置文である。", True, "There が文頭で主語が名詞（the school bell）のため、「There + goes + 名詞主語」の全倒置となる。"),
        tf(u, 1, "「Who in the world left the refrigerator door open all night?」は疑問詞を強調した正しい文である。", True, "疑問詞 Who の直後に in the world を置いて「いったい誰が」と強調する正しい表現である。"),
        tf(u, 1, "「Rarely do tourists visit this remote mountain village during winter.」は正しい倒置文である。", True, "準否定語 Rarely が文頭に出たため「do + 主語（tourists）+ 原形（visit）」の倒置語順になっている。"),
        tf(u, 1, "「It was because it snowed heavily why the concert was canceled.」は正しい強調構文である。", False, "理由の副詞節（because ~）を強調するときも、後ろを導く語は why ではなく that にしなければならない。"),
        tf(u, 1, "「Though tired, she smiled warmly at every guest at the reception.」は接続詞節の省略を使った正しい英文である。", True, "Though (she was) tired で「疲れていたけれども」を表す正しい省略表現である。"),

        # === 難易度2: 87問 (選択41, 記述25, ○×21) ===
        # --- 選択 (41問) ---
        mc(u, 2, "準否定語の倒置構文として、空所に入る最も適切な語順を選べ。\nHardly (   ) the station platform when the sudden evening shower began.", "had we reached", ("we had reached", "did we reached", "reached we"), "Hardly had S + 過去分詞 when ~（Sが〜するかしないかのうちに…）の構文。Hardly が文頭に出ると had we reached と倒置する。"),
        mc(u, 2, "相関接続詞を含む倒置として、空所に入る最も適切な語を選べ。\nNo sooner had the violin solo ended (   ) the audience burst into thunderous applause.", "than", ("when", "before", "that"), "No sooner had S + 過去分詞 than ~ で「〜するやいなや」。比較級 sooner に呼応するため than を選ぶ。"),
        mc(u, 2, "Not only ~ but also の倒置として、空所に入る最も適切な語順を選べ。\nNot only (   ) three foreign languages fluently, but he also plays the cello.", "does he speak", ("he speaks", "speaks he", "is he speak"), "Not only が文頭に出ると前半の節だけ疑問文の語順（does he speak）に倒置する。"),
        mc(u, 2, "Only を含む倒置のルールに注意し、空所に入る最も適切な語順を選べ。\nOnly after checking all the figures twice (   ) the crucial calculation error.", "did she notice", ("she noticed", "noticed she", "was she notice"), "「Only + 副詞句/節」が文頭に出ると、主節が倒置して「did + 主語 + 動詞の原形」となる。"),
        mc(u, 2, "Not until の倒置として、空所に入る最も適切な語順を選べ。\nNot until I read her letter a second time (   ) the hidden message.", "did I understand", ("I understood", "understood I", "was I understand"), "「Not until + 副詞節」が文頭に出るときは、until 節内ではなく後ろの主節が倒置する（did I understand）。"),
        mc(u, 2, "強調構文を用いた書き換えとして、空所に入る最も適切な表現を選べ。\nIt was not until the sun rose over the ridge (   ) the hikers saw the valley below.", "that", ("when", "than", "which"), "It was not until A that B で「Aして初めてBした」という強調構文（until 節を強調する that）になる。"),
        mc(u, 2, "So + V + S と So + S + V の意味の違いに注意し、空所に入る最も適切な応答を選べ。\nA: Ken looks much healthier after taking up swimming. / B: Yes, (   ).", "so he does", ("so does he", "neither does he", "so is he"), "相手の言葉に「なるほど本当にそうだね」と相槌を打つときは倒置させず「so + 主語 + 動詞（so he does）」の語順にする。"),
        mc(u, 2, "疑問詞を含む強調構文の語順として正しいものを選べ。\n(   ) left these wet footprints all across the newly waxed hallway?", "Who was it that", ("Who it was that", "Who was that it", "It was who that"), "疑問詞を強調構文にするときは「疑問詞 + is/was it that ~?」の語順にする（Who was it that ~?）。"),
        mc(u, 2, "擬似分裂文（「〜すること」を表す関係代名詞節）として、空所に入る最も適切な語を選べ。\n(   ) we really need right now is a clear map of the underground passages.", "What", ("That", "Which", "It"), "「私たちが今本当に必要としているものは〜だ」を表す擬似分裂文（What S V is ~）の冒頭は What である。"),
        mc(u, 2, "代不定詞の省略として、空所に入る最も適切な語を選べ。\nI had hoped I could visit the botanical garden yesterday, but I didn't have time (   ).", "to", ("to do", "for", "it"), "前の動詞句（visit the botanical garden）を繰り返さず、to だけを残す代不定詞（have time to）である。"),
        mc(u, 2, "空所に入る最も適切な省略・代用表現を選べ。\n\"Will the outdoor art fair be held this Sunday?\" \"I hope (   ), because I made ten ceramic bowls.\"", "so", ("it", "that", "yes"), "hope / think / suppose / believe などの目的語となる節の内容を肯定で受けるときは so（I hope so.）を用いる。"),
        mc(u, 2, "否定の代用表現として、空所に入る最も適切な語を選べ。\n\"Is it going to rain heavily during our graduation ceremony?\" \"I'm afraid (   ).\"", "not", ("no", "so not", "neither"), "be afraid / hope などの後ろで「〜でないと思う／〜でないとよいのだが」と否定の内容を受けるときは not（I'm afraid not.）を使う。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nOnly by working together closely (   ) overcome this unexpected technical obstacle.", "can we", ("we can", "do we can", "will can we"), "「Only + by -ing」が文頭に出たため、助動詞 can と主語 we が倒置して can we ~ となる。"),
        mc(u, 2, "空所に入る最も適切な語選べ。\nScarcely had the train pulled out of the station (   ) I realized I had left my suitcase on the bench.", "when", ("than", "while", "as"), "Scarcely had S + 過去分詞 when（または before）~ で「〜するやいなや」を表す。than は No sooner のみ。"),
        mc(u, 2, "強調構文と形式主語構文の識別の知識を活かし、空所に入る最も適切な語を選べ。\nIt is only through constant practice (   ) you can master complex musical rhythms.", "that", ("which", "how", "what"), "It is ~ that ... から It is と that を取り除くと「You can master complex musical rhythms only through constant practice.」と文が成立するため強調構文であり、that を使う。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nAll you have to do to register for the workshop (   ) fill out this short online form.", "is", ("are", "to be", "being"), "All (that) S have to do is (to) V で「Sがすべきことはただ〜することだ」。All が単数内容を受けるため is を用いる。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nOnly in recent years (   ) begun to understand the true value of coastal wetlands.", "have scientists", ("scientists have", "did scientists", "are scientists"), "Only in recent years が文頭に出た現在完了文なので、have + 主語（scientists）の倒置になる。"),
        mc(u, 2, "否定語の倒置として、空所に入る最も適切な語順を選べ。\nNot a single word (   ) during the entire two-hour train ride home.", "did he say", ("he said", "said he", "was he say"), "目的語 Not a single word（一言も〜ない）が文頭に置かれると倒置が起き、did he say となる。"),
        mc(u, 2, "疑問詞を強調した疑問文の語順として正しいものを選べ。\n(   ) you decided to study marine architecture instead of civil engineering?", "Why was it that", ("Why it was that", "Was it why that", "Why was that it"), "疑問詞 Why を強調構文で尋ねるときは「Why is/was it that + S + V?」の語順にする。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\n\"My daughter has improved her English pronunciation remarkably.\" \"Yes, (   )!\"", "she certainly has", ("has she certainly", "so has she", "neither has she"), "相手の意見に「まったくその通りだ」と同意するときは倒置せず「主語 + 副詞 + 助動詞（she certainly has）」とする。"),
        mc(u, 2, "空所に入る最も適切な語選べ。\nNot only did the typhoon damage the harbor, (   ) it also flooded several coastal roads.", "but", ("and", "yet", "or"), "Not only ~ but (also) ... の相関構文。後半は倒置せず通常の語順で but it also flooded ~ と続ける。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nOnly when the fog finally lifted (   ) how close we were to the cliff edge.", "did we see", ("we saw", "saw we", "had we seen"), "Only when + 副詞節 が文頭にあるため、後ろの主節が倒置して did we see となる。"),
        mc(u, 2, "擬似分裂文として、空所に入る最も適切な表現を選べ。\nWhat impressed the judges most about her essay (   ) the clarity of her examples.", "was", ("were", "being", "to be"), "主語が What 節（単数扱い）であり、文脈が過去（impressed）なので動詞は was になる。"),
        mc(u, 2, "代不定詞の省略として、空所に入る最も適切な語を選べ。\n\"Did you turn off the laboratory heater?\" \"No, I meant (   ), but I got distracted.\"", "to", ("to do", "so", "it"), "meant to (turn it off) のように、前の動詞句の繰り返しを避けて to だけを残す代不定詞の用法。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\n(   ) did I realize how much preparation goes into organizing a school festival.", "Not until I joined the committee", ("Until I joined the committee", "Not when I joined the committee", "Before I joined the committee"), "主節が did I realize と倒置しているため、文頭には否定の意味を含む Not until ~ が置かれていると判断できる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n\"Do you think the ferry will sail tomorrow morning?\" \"I don't think (   ), given the strong wind warning.\"", "so", ("not", "that", "it"), "think の否定は通常 I don't think so.（I think not. より標準的）の形をとる。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nNo sooner (   ) the door than the telephone started ringing loudly.", "had I unlocked", ("I had unlocked", "did I unlocked", "unlocked I"), "No sooner が文頭に出ると「had + 主語 + 過去分詞（had I unlocked）」の倒置語順になる。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\n(   ) that you left your silver watch yesterday afternoon?", "Where was it", ("Where it was", "It was where", "Where did it"), "疑問詞 Where を強調構文にするときは「Where was it that ~?」の語順にする。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nShe doesn't play tennis as often as she used (   ) when she was in high school.", "to", ("do", "so", "did"), "used to (play tennis) の繰り返しを避けた代不定詞 to（as she used to）である。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nIt was not until midnight (   ) the rescue team finally reached the snowbound cabin.", "that", ("when", "until", "before"), "It was not until ~ that ... の強調構文。時の表現でも that を用いる。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nOnly then (   ) how difficult it is to translate poetry accurately.", "did I understand", ("I understood", "understood I", "was I understand"), "Only then が文頭に出ると主節が疑問文と同じ倒置語順（did I understand）になる。"),
        mc(u, 2, "代動詞による省略として、空所に入る最も適切な語を選べ。\nHe promised to help me carry the heavy bookshelves upstairs, and he really (   ).", "did", ("does", "was", "so"), "前の動詞句（helped me carry ~）の繰り返しを避けるため、過去の代動詞 did を用いる。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nHardly (   ) asleep when a loud siren woke the whole neighborhood.", "had she fallen", ("she had fallen", "did she fallen", "fell she"), "Hardly had S + 過去分詞 when ~ の構文なので had she fallen が正しい。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) makes this town truly special is the warmth of its local shopkeepers.", "What", ("That", "Which", "It"), "「この町を本当に特別なものにしているのは〜だ」を表す擬似分裂文 What ~ is ...。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\n\"Will our flight be delayed by the fog?\" \"I hope (   ), because we have a tight connection.\"", "not", ("no", "don't", "neither"), "hope の否定の内容を受ける代用表現は I hope not.（I don't hope so. とは言わない）である。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nOnly in this quiet mountain valley (   ) hear the songs of so many wild birds.", "can you", ("you can", "do you can", "are you can"), "Only + 前置詞句（in this quiet mountain valley）が文頭に出たため、助動詞 can と主語 you が倒置する。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\n(   ) that inspired you to become an environmental engineer?", "What was it", ("What it was", "It was what", "Which was it"), "疑問詞 What を強調する強調構文は「What was it that ~?」の語順にする。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nMy younger brother loves spicy curry, and so (   ) all of his classmates.", "do", ("does", "are", "is"), "後ろの主語 all of his classmates が複数なので、受ける代動詞は do（so do all of his classmates）にする。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\nNot only (   ) the missing bracelet, but she also refused any reward.", "did she return", ("she returned", "returned she", "was she return"), "Not only が文頭に出ているため、前半の節が did she return と倒置する。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThe museum lets visitors take photos without flash, though few people choose (   ).", "to", ("so", "it", "do"), "choose to (take photos) の不定詞以下の繰り返しを省いた代不定詞 to である。"),
        mc(u, 2, "空所に入る最も適切な語順を選べ。\n\"That street musician plays the accordion wonderfully!\" \"(   )!\"", "So he does", ("So does he", "Neither does he", "Does he so"), "相手の言葉を聞いて「本当にそうだね」と納得・同意するときは倒置せず So he does! とする。"),

        # --- 記述 (25問) ---
        wr(u, 2, "「私たちが駅に着くか着かないかのうちに、大雨が降り始めた」となるように、倒置の空所に3語を入れよ。\nHardly (   ) the station when it began to rain heavily.", "had we reached", "Hardly had S + 過去分詞 when ~（〜するかしないかのうちに）。Hardly が文頭にあるため had we reached（または had we arrived at）と倒置する。", ["had we arrived at"]),
        wr(u, 2, "「ベルが鳴るやいなや、生徒たちは一斉に教室を飛び出した」となるように、比較級を含む相関表現の接続詞1語を空所に入れよ。\nNo sooner had the school bell rung (   ) the students rushed out of the classroom.", "than", "No sooner had S + 過去分詞 than ~ で「〜するやいなや」を表す。sooner に対応するため than を入れる。"),
        wr(u, 2, "「彼は英語だけでなくフランス語も流暢に話す」となるように、否定語文頭の倒置の空所に2語を入れよ。\nNot only (   ) speak English fluently, but he also speaks French.", "does he", "Not only が文頭に出ると前半の節が疑問文の語順（does he + 原形 speak）に倒置する。"),
        wr(u, 2, "「その手紙を2回読んで初めて、私は彼女の本当の意図に気づいた」となるように、Onlyを含む倒置の空所に2語を入れよ。\nOnly after reading the letter twice (   ) realize her true intention.", "did I", "Only + 副詞句 が文頭に出ると、主節が疑問文と同じ倒置語順（did I realize）になる。"),
        wr(u, 2, "「真夜中を過ぎて初めて、激しい吹雪が弱まり始めた」となるように、強調構文の空所に1語を入れよ。\nIt was not until past midnight (   ) the fierce snowstorm began to weaken.", "that", "It was not until A that B で「Aして初めてBした」という強調構文。時の要素でも that を用いる。"),
        wr(u, 2, "「真夜中を過ぎて初めて、彼は自分の鍵を電車に忘れたことに気づいた」となるように、Not until を文頭に置いた倒置の空所に2語を入れよ。\nNot until past midnight (   ) notice that he had left his keys on the train.", "did he", "Not until + 副詞句 が文頭に置かれると、後ろの主節が倒置して did he + 原形 notice となる。"),
        wr(u, 2, "「『翔太は最近本当に背が伸びたね』『なるほど、本当にそうだね』」と同意を表すとき、倒置しない語順で空所に3語を入れよ。\nA: Shota has grown much taller recently. / B: Yes, (   ).", "so he has", "「なるほどその通りだ」と相手の言葉に相槌を打つときは倒置させず「so + 主語 + 助動詞（so he has）」とする。"),
        wr(u, 2, "「いったい誰がその貴重な花瓶を割ったのですか」という疑問詞強調の疑問文になるように、空所に3語を入れよ。\n(   ) that broke that precious porcelain vase?", "Who was it", "疑問詞を強調構文にするときは「疑問詞 + is/was it that ~?」の語順にする。"),
        wr(u, 2, "「私たちが今最も必要としているのは、冷静な話し合いである」という擬似分裂文になるように、空所に疑問詞1語を入れよ。\n(   ) we need most right now is a calm discussion.", "What", "「〜するものは…だ」という擬似分裂文（What S V is ~）の冒頭は What である。"),
        wr(u, 2, "「昨日は美術館を訪れたかったのだが、時間がなかった」となるように、繰り返しを避けた代不定詞1語を空所に入れよ。\nI had really hoped I could visit the art museum yesterday, but I didn't have time (   ).", "to", "前の動詞句（visit the art museum）の繰り返しを省き、to のみを残す代不定詞の用法である。"),
        wr(u, 2, "「明日の遠足は晴れるでしょうか」「そう願っています」となるように、肯定の代用表現1語を空所に入れよ。\n\"Will it be sunny for tomorrow's excursion?\" \"I hope (   ).\"", "so", "hope の後ろで前の節を肯定で受けるときは I hope so. とする。"),
        wr(u, 2, "「会議は午後6時を過ぎそうですか」「残念ながらそうなりそうです（＝いや、そうでないと思います）」ではなく「いや、過ぎないと思います／そうではないとよいのですが」として：\n「明日の朝、雨が降るでしょうか」「降らないとよいのですが」となるように、否定の代用表現1語を空所に入れよ。\n\"Will it rain tomorrow morning?\" \"I hope (   ).\"", "not", "hope の後ろで前の節を否定で受けるときは I hope not. を用いる。"),
        wr(u, 2, "「協力することによってのみ、私たちはこの難題を解決できる」となるように、Onlyを含む倒置の空所に2語を入れよ。\nOnly by working together (   ) solve this difficult problem.", "can we", "Only + by -ing が文頭にあるため、助動詞 can と主語 we が倒置する。"),
        wr(u, 2, "「私が目を閉じたか閉じないかのうちに、電話が鳴り始めた」となるように、Scarcely の倒置と組になる接続詞1語を空所に入れよ。\nScarcely had I closed my eyes (   ) the telephone started ringing.", "when", "Scarcely had S + 過去分詞 when（または before）~ で「〜するかしないかのうちに」を表す。", ["before"]),
        wr(u, 2, "「私たちがすべきことは、ただ辛抱強く結果を待つことだけだ」となるように、擬似分裂文の空所にbe動詞1語を入れよ。\nAll we have to do now (   ) wait patiently for the final results.", "is", "All (that) S have to do is (to) V の構文。主語 All が単数の内容を受けるため is を用いる。"),
        wr(u, 2, "「この町で彼は一言も文句を言わなかった」となるように、否定目的語が文頭に出た倒置の空所に2語を入れよ。\nNot a single complaint (   ) make during his entire stay in this town.", "did he", "否定語を含む目的語 Not a single complaint が文頭に出ると倒置が起き、did he + 原形 make となる。"),
        wr(u, 2, "「いったいなぜ彼女はその素晴らしい奨学金を辞退したのですか」という疑問詞強調の空所に3語を入れよ。\n(   ) that she turned down that wonderful scholarship?", "Why was it", "疑問詞 Why を強調構文で尋ねる語順は「Why was it that ~?」である。"),
        wr(u, 2, "「彼がコンクールで優勝したのは、まさに毎日の地道な努力のおかげだった」となるように、強調構文の接続詞1語を空所に入れよ。\nIt was through daily steady effort (   ) he finally won first prize in the contest.", "that", "前置詞句（through daily steady effort）を強調する強調構文なので、後ろは that でつなぐ。"),
        wr(u, 2, "「その時になって初めて、私は自分の鍵を家に忘れたことに気づいた」となるように、Only then に続く2語を入れよ。\nOnly then (   ) realize that I had left my house keys indoors.", "did I", "Only then が文頭に出ると、主節が疑問文と同じ倒置語順（did I + 原形 realize）になる。"),
        wr(u, 2, "「高校時代ほど頻繁にはもうピアノを弾いていない」となるように、代不定詞1語を空所に入れよ。\nI don't play the piano as often as I used (   ) in high school.", "to", "used to (play the piano) の繰り返しを避ける代不定詞 to である。"),
        wr(u, 2, "「私を最も驚かせたのは、彼女の冷静な判断力だった」となるように、擬似分裂文の冒頭1語を空所に入れよ。\n(   ) surprised me the most was her calm judgment during the emergency.", "What", "「私を最も驚かせたものは〜だった」を表す擬似分裂文 What ~ was ... の冒頭は What である。"),
        wr(u, 2, "「母は甘いものを好まないが、父も同様だ」となるように、否定を受ける倒置の空所に2語を入れよ。\nMy mother doesn't care for sweet desserts, and (   ) my father.", "neither does", "否定節に続けて「〜もまたそうでない」を表すときは neither（または nor）+ does + 主語（my father）の倒置を用いる。", ["nor does"]),
        wr(u, 2, "「彼は図書館で貴重な資料を借りたかったが、許可されなかった」となるように、代不定詞1語を空所に入れよ。\nHe had hoped he could borrow those rare archives, but he wasn't allowed (   ).", "to", "allowed to (borrow them) のように、繰り返される動詞句を省略して to のみを残す代不定詞の用法。"),
        wr(u, 2, "「この町で私たちが楽しめるのは、春に川沿いで見る桜並木だ」となるように、擬似分裂文の冒頭1語を空所に入れよ。\n(   ) we enjoy most in this town is watching the cherry blossoms along the river in spring.", "What", "「私たちが最も楽しむものは〜だ」を表す擬似分裂文 What ~ is ... の冒頭は What。"),
        wr(u, 2, "「雨が止んで初めて、私たちはテントの撤収を始めた」となるように、Not until を文頭に置いた倒置の空所に2語を入れよ。\nNot until the rain stopped (   ) begin packing up our wet tents.", "did we", "Not until + 副詞節 が文頭に出ると後ろの主節が倒置し、did we + 原形 begin となる。"),

        # --- ○× (21問) ---
        tf(u, 2, "「Hardly had I left the house when it started to pour.」は「家を出るか出ないかのうちに土砂降りになった」を表す正しい倒置文である。", True, "Hardly had S + 過去分詞 when ~ の構文で、Hardly が文頭に出たため had I left と正しく倒置している。"),
        tf(u, 2, "「No sooner had he arrived at the airport when the boarding call began.」は正しい相関表現の倒置文である。", False, "No sooner ~ には比較級が含まれるため、接続詞は when ではなく than（No sooner ~ than）を使わなければならない。"),
        tf(u, 2, "「Not only did she win the speech contest, but she also received a special award.」は正しい倒置文である。", True, "Not only が文頭に出た前半の節が did she win と倒置し、but also 以下の後半は通常の語順になっており正しい。"),
        tf(u, 2, "「Only after did he finish the marathon he realized how exhausted he was.」は正しい倒置文である。", False, "Only + 副詞節が文頭に出た場合、倒置するのは従属節（after ~）の中ではなく後ろの主節（did he realize）である。"),
        tf(u, 2, "「It was not until last week that we learned about the museum's renovation.」は正しい強調構文である。", True, "It was not until A that B で「Aして初めてBした」を表す正しい強調構文である。"),
        tf(u, 2, "「A: Your sister speaks French very clearly. / B: Yes, so does she.」は「なるほど本当にそうだね」と同意する正しい応答である。", False, "相手の言葉に「本当にそうだね」と相槌を打つときは倒置させず「so she does」とする（so does she は「彼女もまたそうだ」という別人の話になる）。"),
        tf(u, 2, "「Who was it that invented the first mechanical printing press in Europe?」は疑問詞を強調した正しい疑問文である。", True, "疑問詞を強調構文に組み込むときは「疑問詞 + is/was it that ~?」の語順になる。"),
        tf(u, 2, "「What makes this documentary worth watching is the rare underwater footage.」は擬似分裂文として正しい英文である。", True, "What で始まる名詞節を主語にとり、be動詞（is）で補語と結ぶ擬似分裂文として正しい。"),
        tf(u, 2, "「I wanted to attend the lecture, but I wasn't able to do.」は代不定詞を用いた正しい省略文である。", False, "代不定詞では to の後ろの動詞（do 等）は省き、「wasn't able to.」と to だけで止めるのが正しい。"),
        tf(u, 2, "「\"Will the train arrive on time?\" \"I hope not.\"」は否定の内容を受ける正しい省略表現である。", True, "hope / be afraid などの後ろで「〜でないとよいのだが」と否定内容を受けるときは I hope not. を使う。"),
        tf(u, 2, "「\"Is the library open on national holidays?\" \"I think not so.\"」は標準的な正しい英語の応答である。", False, "think の否定の応答は I don't think so.（または形式的に I think not.）とし、not so とはしない。"),
        tf(u, 2, "「Scarcely had the curtain risen than a mobile phone rang in the front row.」は正しい文である。", False, "Scarcely ~ の後ろに続く接続詞は than ではなく when（または before）である。"),
        tf(u, 2, "「Only by checking the manual carefully can you avoid making this mistake.」は正しい倒置文である。", True, "Only + 前置詞句が文頭に出たため、助動詞 can と主語 you が倒置している。"),
        tf(u, 2, "「Not a single word he spoke during the long walk back to the village.」は正しい倒置文である。", False, "否定の目的語 Not a single word が文頭に置かれたときは主語と動詞を倒置させ、「did he speak」とする必要がある。"),
        tf(u, 2, "「All you have to do is pressing the green button on the right.」は正しい擬似分裂文である。", False, "All S have to do is ~ の後ろには（to）不定詞（(to) press）を置き、動名詞 pressing は用いないのが標準。"),
        tf(u, 2, "「It is essential that we protect this habitat.」の It ~ that ... は強調構文ではなく形式主語構文である。", True, "It is と that を取り除いても「Essential we protect this habitat.」となり文が成立しないため、形式主語 it の構文である。"),
        tf(u, 2, "「Not until I opened the package did I notice the handwritten thank-you card.」は正しい倒置文である。", True, "Not until + 副詞節 が文頭に出たため、後ろの主節が did I notice と正しく倒置している。"),
        tf(u, 2, "「She doesn't hike as much as she used to.」は代不定詞 to で文を正しく終えている。", True, "used to (hike) の繰り返しを避けるため、to のみを残して文を終えることができる。"),
        tf(u, 2, "「Why it was that the meeting was rescheduled at the last minute?」は疑問詞強調の正しい疑問文である。", False, "疑問文なので it と was を倒置させ、「Why was it that ~?」の語順にしなければならない。"),
        tf(u, 2, "「My brother promised to clean his desk today, and he actually did.」は代動詞を使った正しい文である。", True, "前の動詞句（cleaned his desk）の繰り返しを過去の代動詞 did で正しく置き換えている。"),
        tf(u, 2, "「Only in this small coastal museum you can see wooden boats from that era.」は正しい倒置文である。", False, "Only + 前置詞句が文頭に出ているため、you can ではなく「can you」と倒置させる必要がある。"),

        # === 難易度3: 89問 (選択43, 記述24, ○×22) ===
        # --- 選択 (43問) ---
        mc(u, 3, "強い否定表現が文頭に出た倒置として、空所に入る最も適切な語順を選べ。\nUnder no circumstances (   ) disclose confidential student records to outside parties.", "should you", ("you should", "do you should", "mustn't you"), "Under no circumstances（いかなる状況でも〜ない）が文頭に出ると、助動詞 should と主語 you が倒置する（二重否定の mustn't は不可）。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nOn no account (   ) enter the chemical storage room without wearing safety goggles.", "must anyone", ("anyone must", "must no one", "does anyone must"), "On no account（決して〜ない）が文頭に置かれると倒置が起き、助動詞 must と主語 anyone が入れ替わる。"),
        mc(u, 3, "否定表現の倒置として、空所に入る最も適切な語順を選べ。\nIn no way (   ) be held responsible for delays caused by severe winter storms.", "can the airline", ("the airline can", "does the airline can", "will not the airline"), "In no way（決して〜ない）が文頭に出ると、助動詞 can と主語 the airline が倒置する。"),
        mc(u, 3, "So ~ that 構文の倒置として、空所に入る最も適切な語順を選べ。\nSo (   ) that the referee could barely hear the whistle.", "loud was the crowd", ("was loud the crowd", "the crowd was loud", "loud the crowd was"), "「So + 形容詞/副詞」を強調して文頭に出すと「So + 形容詞 + be動詞 + 主語 + that ...」の倒置語順になる。"),
        mc(u, 3, "Such ~ that 構文の倒置として、空所に入る最も適切な語順を選べ。\nSuch (   ) of the sudden gale that several old oak trees were uprooted.", "was the force", ("the force was", "did the force", "is being the force"), "「Such + be動詞 + 主語 + that ...」で「〜の力はそれほど大きかったので…」という強調の倒置文になる。"),
        mc(u, 3, "譲歩を表す倒置構文として、空所に入る最も適切な語順を選べ。\n(   ) he was, the young violinist performed the demanding concerto without a single flaw.", "Nervous as", ("As nervous", "Though nervous", "Nervously as"), "譲歩の as/though 構文では「形容詞/副詞 + as/though + S + V」の語順になり「〜だけれども」を表す。"),
        mc(u, 3, "無冠詞名詞を文頭に置く譲歩の倒置として、空所に入る最も適切な語順を選べ。\n(   ) she was, the rookie firefighter calmly guided everyone out of the smoky hallway.", "Beginner though", ("A beginner though", "Though beginner", "As beginner"), "可算名詞を文頭に出す譲歩の as/though 倒置では、原則として冠詞を省き「無冠詞名詞 + as/though + S + V」とする。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\n(   ) he might, Ken could not lift the heavy marble statue onto the pedestal by himself.", "Try as", ("As try", "Trying as", "Though try"), "動詞を文頭に出す譲歩の倒置は「動詞の原形 + as/though + S + may/might/will/would」の語順になる。"),
        mc(u, 3, "場所・方向を表す副詞による全倒置として、空所に入る最も適切な語順を選べ。\nThe starting gun fired, and out (   ) from behind the wooden barrier.", "rushed the dogs", ("the dogs rushed", "did the dogs rush", "rushing the dogs"), "副詞 out が文頭で主語が名詞（the dogs）のときは「out + 自動詞（rushed）+ 名詞主語」の全倒置となる。"),
        mc(u, 3, "主語と動詞の数一致に注意し、空所に入る最も適切な語を選べ。\nAmong those present at the charity gala (   ) several Nobel Prize-winning physicists.", "were", ("was", "is", "has been"), "前置詞句 Among those present が文頭に出た全倒置であり、後ろの主語 several ~ physicists が複数なので were を使う。"),
        mc(u, 3, "補語を文頭に置いた倒置として、空所に入る最も適切な語順を選べ。\nHappy (   ) who can find quiet joy in ordinary everyday moments.", "are those", ("those are", "is who", "those is"), "補語（形容詞 Happy）を文頭に置いた強調の倒置「Happy are those who ~（〜する人々は幸いである）」。"),
        mc(u, 3, "否定語の倒置として、空所に入る最も適切な語順を選べ。\nNowhere else in the world (   ) find such an extraordinary variety of alpine wildflowers.", "will you", ("you will", "do you will", "are you"), "否定の副詞句 Nowhere else ~ が文頭に置かれると助動詞 will と主語 you が倒置する。"),
        mc(u, 3, "Neither ~ nor の節が並んだ倒置として、空所に入る最も適切な語順を選べ。\nHe didn't apologize for breaking the promise, nor (   ) any intention of returning the key.", "did he show", ("he showed", "showed he", "did he showed"), "接続詞 nor が節を導くときは疑問文と同じ倒置語順（did he show）になる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nAt no time during the entire expedition (   ) lose hope of finding the hidden waterfall.", "did the explorers", ("the explorers did", "had the explorers", "were the explorers"), "At no time（一度も〜ない）が文頭に出たため、「did + 主語（the explorers）+ 動詞の原形（lose）」の倒置になる。"),
        mc(u, 3, "同格節と関係代名詞の識別に注意し、空所に入る最も適切な語を選べ。\nWe heard the encouraging news (   ) our community library will stay open on Sundays.", "that", ("which", "what", "where"), "後ろの節（our community library will stay open on Sundays）が完全な文であり、news の具体的内容を説明する同格の that 節である（which は不可）。"),
        mc(u, 3, "関係詞節内の挿入構造として、空所に入る最も適切な語を選べ。\nDr. Hayashi, (   ) I believe is the leading authority on volcanic rocks, will speak tonight.", "who", ("whom", "which", "whose"), "I believe が関係詞節内に挿入されているため、関係代名詞は後ろの動詞 is の主格となり who を選ぶ（whom ではない）。"),
        mc(u, 3, "関係詞節と全倒置が組み合わさった文として、空所に入る最も適切な語を選べ。\nThey entered an underground vault, in which (   ) hundreds of rare medieval manuscripts.", "were stored", ("was stored", "stored", "had stored"), "前置詞＋関係代名詞（in which）に続く節で全倒置が起き、後ろの主語 hundreds of ~ manuscripts（複数）に合わせて were stored となる。"),
        mc(u, 3, "比較構文における倒置として、空所に入る最も適切な語順を選べ。\nDo not bring more luggage than (   ) for a three-day hiking trip.", "is necessary", ("necessary is", "it necessary", "do you necessary"), "比較表現 than / as の後ろでは、主語が関係詞的な働きをして「than + 動詞 + 補語（than is necessary）」の倒置・省略がよく使われる。"),
        mc(u, 3, "無生物主語構文として、空所に入る最も適切な動詞を選べ。\nWhat (   ) you to our quiet mountain village so late in the autumn season?", "brought", ("came", "arrived", "went"), "What brought you here?（何があなたをここへ連れてきたのか＝どういうご用でここへ？）は代表的な無生物主語構文である。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nBy no means (   ) to suggest that your diligent preparation was a waste of time.", "am I trying", ("I am trying", "do I trying", "trying am I"), "By no means（決して〜ない）が文頭に出ると進行形の助動詞 am と主語 I が倒置して am I trying ~ となる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nSo (   ) that the elderly villagers could scarcely recognize the old station plaza.", "rapidly had the town changed", ("had the town changed rapidly", "the town had changed rapidly", "rapidly the town had changed"), "「So + 副詞（rapidly）+ 助動詞（had）+ 主語（the town）+ 過去分詞（changed）+ that ...」の語順になる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nDown (   ) in heavy sheets, turning the dusty country road into a muddy stream.", "came the rain", ("the rain came", "did the rain come", "coming the rain"), "方向を表す副詞 Down が文頭で主語が名詞（the rain）のときは「Down + 動詞（came）+ 名詞主語」の全倒置となる。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe rumor (   ) the historic theater would be demolished turned out to be completely false.", "that", ("which", "what", "whether"), "後ろの節（the historic theater would be demolished）が欠落のない完全な文なので、rumor の内容を説明する同格の that を選ぶ。"),
        mc(u, 3, "挿入句の慣用表現として、空所に入る最も適切な語句を選べ。\n(   ) the truth, I had never heard of that composer until I attended tonight's recital.", "To tell", ("Telling", "Tell", "To be told"), "To tell (you) the truth で「実を言うと」を表す独立不定詞の挿入表現。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nNot only (   ) to fix the leaking roof, but he also repainted the entire wooden porch.", "did he manage", ("he managed", "managed he", "was he manage"), "Not only が文頭に置かれたため前半の節が倒置し、did he manage となる。"),
        mc(u, 3, "無生物主語構文として、空所に入る最も適切な表現を選べ。\nThe warm herbal tea will (   ) a calm night's sleep after a stressful workday.", "ensure you", ("make you to have", "let you having", "cause you have"), "無生物主語（The warm herbal tea）が「あなたに〜を保証する・もたらす」とする ensure + 人 + 名詞（SVOO）が文法的に自然で正しい。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\n(   ) as the challenge may seem at first, steady teamwork will lead us to a solution.", "Daunting", ("Although daunting", "As daunting", "Dauntingly"), "譲歩の倒置「形容詞（Daunting）+ as + S + may seem」で「最初は気が遠くなるように思えるかもしれないが」を表す。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nLittle (   ) how deeply her simple words of encouragement had moved the new student.", "did she suspect", ("she suspected", "suspected she", "was she suspect"), "準否定語 Little が文頭に出たため、疑問文と同じ「did + 主語 + 原形」の倒置になる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nAttached to the back of the wooden frame (   ) an old letter signed by the painter himself.", "was", ("were", "did", "had"), "過去分詞句 Attached ~ が文頭に出た倒置（SVCの補語前置）。後ろの主語 an old letter が単数なので was を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThere is a strong possibility (   ) the high-speed ferry will resume service before noon.", "that", ("which", "what", "of"), "possibility（可能性）の内容を完全な文で説明する同格の that 節（which は不可）。"),
        mc(u, 3, "比較・様態の倒置として、空所に入る最も適切な語順を選べ。\nThe coastal road was closed due to high waves, (   ) by the local weather bureau.", "as had been predicted", ("as it had predicted", "than had predicted", "which had been predicted by it"), "様態の疑似関係代名詞 as の後ろでは主語が省略・倒置された受動態（as had been predicted）が標準的である。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\n(   ) from the rooftop observatory did the astronomers spot the faint comet near the horizon.", "Only when looking", ("When looking only", "Only they looked", "Not when looking"), "主節が did the astronomers spot と倒置しているため、文頭には Only + 副詞句/節（Only when looking ~）が来る。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe student (   ) everyone assumed would win the debate unexpectedly forgot his notes.", "who", ("whom", "which", "whose"), "everyone assumed が挿入されているため、関係代名詞は would win の主語（主格）となる who が正しい（whom は不可）。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nIn the center of the quiet courtyard (   ) two ancient stone lanterns covered in moss.", "stood", ("standing", "did stand", "was standing"), "場所の副詞句 In the center ~ が文頭で主語が名詞（two ancient stone lanterns）のため、動詞 stood が前に出る全倒置になる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nSuch (   ) of the speaker's storytelling that the auditorium stayed completely silent for an hour.", "was the charm", ("the charm was", "did the charm", "is charming"), "Such + be動詞 + 主語 + that ... の倒置構文。the charm（魅力）が単数で文脈が過去なので was the charm。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\nThis new bicycle helmet is designed to (   ) serious head injuries in case of a fall.", "prevent", ("keep you", "stop you", "protect you"), "「（無生物主語が）重大な頭部外傷を防ぐ」は prevent + 名詞（他動詞）を用いる（keep/stop は from -ing が必要）。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\n(   ) might, the exhausted swimmer could not reach the distant buoy against the strong tide.", "Swim as he", ("As he swim", "Though swim he", "Swimming as he"), "動詞原形前置の譲歩構文「Swim as he might（どれほど泳いでも）」の語順になる。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nShe rejected the belief (   ) talent alone is enough to become a concert pianist.", "that", ("which", "what", "who"), "belief（信念）の具体的な内容を完全な文で説明する同格の that 節。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nSeldom (   ) seen such genuine teamwork among students from different grade levels.", "have I", ("I have", "did I", "am I"), "Seldom が文頭に出た現在完了の倒置文。have + 主語 I + 過去分詞 seen となる。"),
        mc(u, 3, "空所に入る最も適切な語順を選べ。\nOut of the dark forest (   ) a narrow footpath leading toward the wooden suspension bridge.", "emerged", ("did emerge", "emerging", "was emerged"), "前置詞句 Out of the dark forest が文頭に置かれた全倒置文で、自動詞 emerged + 名詞主語 a narrow footpath の語順になる。"),
        mc(u, 3, "空所に入る最も適切な語句を選べ。\n(   ) to say, everyone cheered loudly when the school orchestra finished the encore.", "Needless", ("Needlessly", "Without", "Beyond"), "Needless to say（言うまでもなく）は独立不定詞を用いた慣用的な挿入句。"),
        mc(u, 3, "英文法総合判定：同格・倒置・強調構文のルールに基づき誤りを含む文を1つ選べ。", "The fact which he passed the difficult exam surprised nobody.", ("The fact that he passed the difficult exam surprised nobody.", "Under no circumstances should this emergency door be locked.", "So intense was the summer heat that outdoor practices were shortened."), "the fact に続く節（he passed the difficult exam）は欠落のない完全な文なので、関係代名詞 which ではなく同格の接続詞 that を使わなければならない。"),
        mc(u, 3, "次の4つの英文のうち、譲歩の倒置・挿入・否定倒置に関して文法的に誤りを含むものを1つ選べ。", "A brave soldier as he was, he admitted feeling nervous before the mission.", ("Brave soldier as he was, he admitted feeling nervous before the mission.", "Hardly had the train departed when the snow began falling heavily.", "Dr. Tanaka, who I think will chair the session, has just arrived."), "可算名詞を文頭に出す譲歩の as/though 倒置では不定冠詞を省き「Brave soldier as he was」とするのが規則である。"),

        # --- 記述 (24問) ---
        wr(u, 3, "「いかなる状況でも、パスワードを他人に教えてはならない」となるように、Under no circumstances に続く2語を空所に入れよ。\nUnder no circumstances (   ) share your password with anyone else.", "should you", "否定表現 Under no circumstances が文頭に出ると倒置が起き、should you（または must you）の語順になる。", ["must you"]),
        wr(u, 3, "「その嵐の勢いはとても強かったので、港の大型船も出航できなかった」となるように、倒置の空所に3語を入れよ。\nSuch (   ) of the storm that even large ships could not leave the harbor.", "was the force", "Such + be動詞 + 主語 + that ... の倒置構文で「〜の勢いはそれほど大きかったので…」を表す。", ["was the strength", "was the power"]),
        wr(u, 3, "「彼女はどれほど疲れていても、患者の前では決して笑顔を絶やさなかった」となるように、譲歩の倒置の空所に2語を入れよ。\n(   ) she was, she never stopped smiling in front of her patients.", "Tired as", "「形容詞 + as/though + S + V」の譲歩の倒置で「〜だけれども」を表す。", ["Tired though", "Exhausted as", "Exhausted though"]),
        wr(u, 3, "「彼はまだ子どもだけれども、自分の行動の結果を十分に理解していた」となるように、無冠詞名詞を先頭に置く譲歩の倒置の空所に2語を入れよ。\n(   ) he was, he clearly understood the consequences of his actions.", "Child as", "可算名詞を文頭に出す譲歩の倒置では無冠詞にして「Child as/though he was」とする。", ["Child though"]),
        wr(u, 3, "「どれほど懸命に努力しても、彼は時間内にその錠を開けられなかった」となるように、動詞原形を先頭に置く譲歩の倒置の空所に3語を入れよ。\n(   ) might, he could not unlock the rusty gate in time.", "Try as he", "「動詞の原形 + as/though + S + may/might」で「どれほど〜しても」を表す。", ["Try though he"]),
        wr(u, 3, "「その実験の成功はそれほど大きかったので、研究チーム全員が喜びを分かち合った」となるように、So を文頭に置いた倒置の空所に3語を入れよ。\nSo great (   ) of the experiment that the whole research team celebrated together.", "was the success", "So + 形容詞 + be動詞 + 主語 + that ... の倒置構文である。"),
        wr(u, 3, "「決して保護メガネなしで実験室に入ってはいけません」となるように、On no account に続く2語を空所に入れよ。\nOn no account (   ) enter the chemistry lab without safety glasses.", "must you", "On no account（決して〜ない）が文頭に出ると倒置が起き、must you（または should you）となる。", ["should you"]),
        wr(u, 3, "「彼らが再びこの静かな島を訪れるとは、まったく予想もしていなかった」となるように、At no time に続く2語を空所に入れよ。\nAt no time (   ) expect to revisit this quiet island so soon.", "did we", "At no time（一度も〜ない）が文頭に出ると疑問文と同じ倒置語順（did we + 原形）になる。", ["did I"]),
        wr(u, 3, "「会議に出席していた人々の中に、有名な宇宙飛行士もいた」となるように、全倒置の空所にbe動詞の過去形1語を入れよ。\nAmong those attending the symposium (   ) a famous astronaut.", "was", "後ろの主語 a famous astronaut が単数名詞なので、単数の過去形 was を用いる。"),
        wr(u, 3, "「実を言うと、私は昨日までその作家について何も知らなかった」となるように、独立不定詞の挿入句の空所に2語を入れよ。\n(   ) the truth, I knew nothing about that author until yesterday.", "To tell", "To tell (you) the truth で「実を言うと」を表す独立不定詞の挿入表現である。"),
        wr(u, 3, "「言うまでもなく、十分な睡眠は試験での集中力を高める」となるように、Nで始まる慣用挿入句の1語目を空所に入れよ。\n(   ) to say, getting enough sleep improves concentration during exams.", "Needless", "Needless to say で「言うまでもなく」を表す独立不定詞の慣用句である。"),
        wr(u, 3, "「古い橋が来月閉鎖されるという知らせに住民たちは驚いた」となるように、同格の節を導く接続詞1語を空所に入れよ。\nThe residents were surprised by the news (   ) the old bridge will close next month.", "that", "news の具体的内容を後ろの完全な文で説明する同格の接続詞 that である。"),
        wr(u, 3, "「私が思うに一番誠実なその候補者は、投票で1位になった」となるように、挿入を含む関係詞節の空所に主格の関係代名詞1語を入れよ。\nThe candidate, (   ) I think is the most sincere, came in first in the election.", "who", "I think が挿入されているため、関係代名詞は is の主語となる主格の who を用いる。"),
        wr(u, 3, "「何がきっかけで君は古文書を研究するようになったのですか」という無生物主語構文の空所に動詞の過去形1語を入れよ。\nWhat (   ) you to study ancient historical documents in college?", "led", "What led you to V?（何があなたに〜させることになったのか＝どうして〜するようになったのか）という無生物主語構文。", ["inspired", "motivated"]),
        wr(u, 3, "「この薬を飲めば、数時間以内に気分がよくなるでしょう」という無生物主語構文の空所に動詞1語を入れよ。\nThis mild medicine will (   ) you feel much better within a few hours.", "make", "This medicine will make you feel ~（この薬のおかげで気分がよくなるだろう）という無生物主語の使役表現。", ["help"]),
        wr(u, 3, "「他のどこにも、これほど多様な野鳥を見ることはできないだろう」となるように、Nowhere else に続く2語を空所に入れよ。\nNowhere else (   ) see such a wide variety of wild birds.", "will you", "Nowhere else が文頭に出ると助動詞と主語が倒置し、will you（または can you）+ 原形となる。", ["can you"]),
        wr(u, 3, "「玄関のドアを開けると、中から一匹の小さな子犬が飛び出してきた」となるように、全倒置の空所に動詞の過去形1語を入れよ。\nWhen I opened the front door, out (   ) a tiny puppy.", "jumped", "方向を表す副詞 out が文頭で主語が名詞（a tiny puppy）のため、動詞（jumped / ran / rushed）+ 名詞主語 の全倒置になる。", ["ran", "rushed"]),
        wr(u, 3, "「必要以上に多くの荷物を詰め込むべきではない」となるように、比較構文の倒置を使った空所に2語を入れよ。\nYou should not pack more clothes than (   ) for a weekend trip.", "is necessary", "比較構文 than の後ろで主語が省略・倒置された表現「than is necessary（必要な以上に）」を用いる。", ["are needed"]),
        wr(u, 3, "「その城壁の近くに建つ人々のなんと幸せなことか」という補語前置の倒置になるように、空所にbe動詞1語を入れよ。\nBlessed (   ) those who work patiently for peace in their community.", "are", "補語 Blessed を文頭に出した倒置文「Blessed are those who ~」は主語 those（複数）に合わせて are をとる。"),
        wr(u, 3, "「彼は会議の予定を知らなかっただけでなく、資料も読んでいなかった」となるように、nor に続く倒置の空所に2語を入れよ。\nHe didn't check the meeting time, nor (   ) read the handouts in advance.", "did he", "否定文に続く接続詞 nor の後ろは疑問文と同じ倒置語順（did he + 動詞の原形）になる。", ["had he"]),
        wr(u, 3, "「その地下室の中には、何十年も前の珍しい楽器が保管されていた」となるように、前置詞＋関係代名詞に続く倒置の空所に2語を入れよ。\nWe visited the basement, in which (   ) dozens of rare musical instruments.", "were kept", "in which 節内で全倒置が起き、後ろの主語 dozens of ~ instruments（複数）に合わせて were kept（または were stored）となる。", ["were stored"]),
        wr(u, 3, "「どれほど難しくても、私たちはこの暗号を解読してみせる」となるように、譲歩の倒置の空所に2語を入れよ。\n(   ) it may be, we are determined to decode this mysterious message.", "Hard as", "「形容詞 + as/though + S + may be」の譲歩の倒置で「どれほど〜でも」を表す。", ["Difficult as", "Hard though", "Difficult though"]),
        wr(u, 3, "「その工場の閉鎖は絶対に避けられないわけではない」となるように、By no means に続く倒置の空所に2語を入れよ。\nBy no means (   ) inevitable that the old factory must shut down.", "is it", "By no means が文頭に出たため形式主語 it と be動詞 is が倒置して is it ~ となる。"),
        wr(u, 3, "「彼の突然の辞任は、私たちが当初予想していた通り、大きな議論を巻き起こした」となるように、as に続く受動の倒置の空所に2語を入れよ。\nHis sudden resignation sparked intense debate, as (   ) expected by many observers.", "had been", "様態の擬似関係代名詞 as に続く節で主語が省略・倒置された受動表現「as had been expected（または as was expected）」。", ["was"]),

        # --- ○× (22問) ---
        tf(u, 3, "「Under no circumstances you should reveal the confidential code to strangers.」は正しい倒置文である。", False, "否定表現 Under no circumstances が文頭に出ているため、you should ではなく「should you」と倒置させなければならない。"),
        tf(u, 3, "「Such was the enthusiasm of the audience that the orchestra played three encores.」は正しい倒置文である。", True, "Such + be動詞 + 主語 + that ... の倒置構文として文法的に完全に正しい。"),
        tf(u, 3, "「A young girl as she was, she showed remarkable courage during the emergency.」は譲歩の倒置として正しい英文である。", False, "可算名詞を文頭に出す譲歩の as/though 倒置では不定冠詞を省き、「Young girl as she was」としなければならない。"),
        tf(u, 3, "「Try though he might, he could not solve the ancient riddle before sunset.」は動詞原形前置の譲歩構文として正しい。", True, "「動詞の原形 + as/though + S + may/might」は「どれほど〜しても」を表す正しい譲歩の倒置構文である。"),
        tf(u, 3, "「So loudly did the thunder roar that all the windowpanes rattled.」は正しい倒置文である。", True, "「So + 副詞 + 助動詞（did）+ 主語 + 動詞の原形 + that ...」の正しい倒置構文である。"),
        tf(u, 3, "「Among those invited to the ceremony was the mayor and two novelists.」は主語と動詞の数一致が正しい倒置文である。", False, "全倒置では後ろの主語「the mayor and two novelists（複数）」に動詞を合わせるため、was ではなく were にする必要がある。"),
        tf(u, 3, "「Nowhere else in the region will you find cleaner spring water than here.」は否定副詞句による正しい倒置文である。", True, "Nowhere else ~ が文頭に出たため、助動詞 will と主語 you が正しく倒置している。"),
        tf(u, 3, "「He didn't reply to my letter, nor he returned the borrowed notebook.」は接続詞 nor を使った正しい文である。", False, "節を導く接続詞 nor の後ろでは疑問文と同じ倒置語順（nor did he return ~）にしなければならない。"),
        tf(u, 3, "「The belief which hard work always pays off is shared by many athletes.」の which は同格の節を導く正しい用法である。", False, "後ろの節（hard work always pays off）が完全な文であり belief の内容を表す同格節なので、which ではなく接続詞 that を使う。"),
        tf(u, 3, "「Mr. Kobayashi, whom I believe is a skilled carpenter, repaired our wooden roof.」は関係代名詞の格が正しい英文である。", False, "I believe は挿入句であり、関係代名詞は後ろの動詞 is の主語になるため、目的格 whom ではなく主格 who を使うべきである。"),
        tf(u, 3, "「At no time during the flight did the passengers feel any severe turbulence.」は正しい否定倒置文である。", True, "At no time が文頭に出たため「did + 主語 + 原形（feel）」の倒置語順になっている。"),
        tf(u, 3, "「Do not spend more money than is necessary on temporary decorations.」の than is necessary は正しい比較の倒置・省略表現である。", True, "比較の than の後ろでは主語が省かれ「than + 動詞 + 補語」の形をとることが標準的である。"),
        tf(u, 3, "「Out rushed the excited children into the snow-covered playground.」は正しい全倒置の文である。", True, "方向の副詞 Out が文頭で主語が名詞（the excited children）のため、「Out + 自動詞（rushed）+ 名詞主語」の全倒置が成立する。"),
        tf(u, 3, "「What brought you to our small seaside town in the middle of winter?」は自然な無生物主語構文である。", True, "「どういう用事でここへ来たのか」を意味する What brought you ~? は慣用的な無生物主語構文として正しい。"),
        tf(u, 3, "「Happy are those who appreciate the simple beauty of nature.」は補語前置による正しい倒置文である。", True, "形容詞（補語）Happy を文頭に出し「Happy + are + 主語（those who ~）」と倒置した正しい文である。"),
        tf(u, 3, "「In the glass display case was kept several antique silver pocket watches.」は関係詞や場所前置の倒置として正しい。", False, "後ろの主語 several antique silver pocket watches が複数なので、was kept ではなく were kept にすべきである。"),
        tf(u, 3, "「On no account must you open this valve while the machine is running.」は正しい否定倒置文である。", True, "On no account（決して〜ない）が文頭に出たため、助動詞 must と主語 you が正しく倒置している。"),
        tf(u, 3, "「As cold as the morning air was, the marathon runners kept a steady pace.」は譲歩の倒置の正しい語順である。", False, "譲歩の倒置では最初の As を置かず、「Cold as the morning air was」の語順にしなければならない（As ~ as は比較・程度）。"),
        tf(u, 3, "「Needlessly to say, regular backups protect important research data.」は正しい独立不定詞の挿入表現である。", False, "「言うまでもなく」を表す慣用句では副詞 Needlessly ではなく形容詞 Needless（Needless to say）を用いる。"),
        tf(u, 3, "「There is little doubt that this renewable energy project will benefit the island.」の that は同格の接続詞である。", True, "doubt（疑い）の内容を完全な節で説明しており、関係代名詞ではなく同格の接続詞 that である。"),
        tf(u, 3, "「The heavy snowfall made us cancel the mountain excursion.」のように、無生物主語＋使役動詞 make＋O＋原形 は英語らしい自然な構文である。", True, "無生物主語（The heavy snowfall）を原因として make + 人 + 原形不定詞 を使うのは典型的な無生物主語構文である。"),
        tf(u, 3, "「By no means this new rule applies to part-time library assistants.」は正しい倒置文である。", False, "By no means が文頭に出ているため倒置が必要であり、「By no means does this new rule apply ~」としなければならない。"),
    ]
    return items


def build_all() -> list[dict]:
    """全単元の問題を結合し、連番ID（bk-ronri_e2-0001..0797）を付与する。"""
    raw = _build_u1() + _build_u2() + _build_u3()
    questions: list[dict] = []
    for idx, q in enumerate(raw, start=1):
        entry = {
            "id": f"bk-{SUBJECT_ID}-{idx:04d}",
            **q,
        }
        questions.append(entry)
    return questions


def validate(questions: list[dict], check_target_totals: bool = True) -> None:
    """スキーマ・単元/難易度配分・既存データとの重複・記述リーク（Handwriting.normalizeAnswer含む）を検証する。"""
    subjects = json.loads(SUBJECTS_PATH.read_text(encoding="utf-8"))["subjects"]
    valid_units: set[str] = set()
    for s in subjects:
        if s["id"] == SUBJECT_ID:
            valid_units = {u["id"] for u in s.get("units", [])}
            break
    if not valid_units:
        raise ValueError(f"{SUBJECT_ID} の単元定義が subjects.json に見つかりません")

    existing_ids: set[str] = set()
    existing_norm_q: dict[str, str] = {}
    existing_ronri_prompts: list[tuple[str, str]] = []
    for fpath in EXISTING_FILES:
        data = json.loads(fpath.read_text(encoding="utf-8"))["questions"]
        for q in data:
            existing_ids.add(q["id"])
            existing_norm_q[_norm_text(q["question"])] = q["id"]
            if q["subjectId"] == SUBJECT_ID:
                existing_ronri_prompts.append((q["id"], q["question"]))

    seen_ids: set[str] = set()
    seen_norm_q: set[str] = set()
    diff_counts: Counter[int] = Counter()
    unit_counts: Counter[str] = Counter()
    unit_diff_counts: Counter[tuple[str, int]] = Counter()
    type_counts: Counter[str] = Counter()
    tf_counts: Counter[str] = Counter()
    choice_pos: Counter[int] = Counter()

    for q in questions:
        qid = q["id"]
        if qid in seen_ids or qid in existing_ids:
            raise ValueError(f"ID重複: {qid}")
        seen_ids.add(qid)
        if q["subjectId"] != SUBJECT_ID:
            raise ValueError(f"subjectId不正: {qid}")
        if q["unitId"] not in valid_units:
            raise ValueError(f"unitId不正: {qid} -> {q['unitId']}")
        if q["type"] not in ("選択", "記述", "○×"):
            raise ValueError(f"type不正: {qid}")
        if q["difficulty"] not in (1, 2, 3):
            raise ValueError(f"difficulty不正: {qid}")
        for field in ("question", "answer", "explanation"):
            if not isinstance(q[field], str) or not q[field].strip():
                raise ValueError(f"必須フィールド空: {qid}.{field}")
        for phrase in FORBIDDEN_CONTEXT_REFS:
            if phrase in q["question"]:
                raise ValueError(f"禁止コンテキスト参照 '{phrase}': {qid}")

        nq = _norm_text(q["question"])
        if nq in seen_norm_q:
            raise ValueError(f"自己重複問題: {qid} -> {q['question'][:60]}")
        if nq in existing_norm_q:
            raise ValueError(f"既存重複問題 ({existing_norm_q[nq]}): {qid}")
        seen_norm_q.add(nq)

        if q["type"] == "選択":
            choices = q.get("choices")
            if not isinstance(choices, list) or len(choices) != 4 or len(set(choices)) != 4:
                raise ValueError(f"選択 choices 不正: {qid} -> {choices}")
            if q["answer"] not in choices:
                raise ValueError(f"answer が choices にない: {qid}")
            if "alternativeAnswers" in q:
                raise ValueError(f"選択に alternativeAnswers は不要: {qid}")
            choice_pos[choices.index(q["answer"])] += 1
            if "(   )" in q["question"] and re.fullmatch(r"[A-Za-z]+", q["answer"].strip()):
                if re.search(rf"(?<![a-z]){re.escape(q['answer'].strip().lower())}(?![a-z])", q["question"].lower()):
                    raise ValueError(f"選択問題の解答リーク: {qid} ans={q['answer']!r}")
        elif q["type"] == "記述":
            if "choices" in q:
                raise ValueError(f"記述に choices は不要: {qid}")
            targets = [q["answer"]] + list(q.get("alternativeAnswers") or [])
            for t in targets:
                if _has_wr_leak(q["question"], t):
                    raise ValueError(f"記述解答リーク ({qid}): '{t}' in {q['question']}")
        else:
            if "choices" in q or "alternativeAnswers" in q:
                raise ValueError(f"○×に choices/alternativeAnswers は不要: {qid}")
            if q["answer"] not in ("○", "×"):
                raise ValueError(f"○× answer 不正: {qid}")
            tf_counts[q["answer"]] += 1

        diff_counts[q["difficulty"]] += 1
        unit_counts[q["unitId"]] += 1
        unit_diff_counts[(q["unitId"], q["difficulty"])] += 1
        type_counts[q["type"]] += 1

    # 類似度チェック（既存および自己）
    for i, q in enumerate(questions):
        qt = q["question"]
        for eid, eq in existing_ronri_prompts:
            if abs(len(qt) - len(eq)) < 40:
                sm = SequenceMatcher(None, qt, eq)
                if sm.quick_ratio() >= 0.78 and sm.ratio() >= 0.78:
                    raise ValueError(f"既存近接重複 ({eid} vs {q['id']}): {qt[:60]}")
        for j in range(i + 1, len(questions)):
            qt2 = questions[j]["question"]
            if abs(len(qt) - len(qt2)) < 40:
                sm = SequenceMatcher(None, qt, qt2)
                if sm.quick_ratio() >= 0.78 and sm.ratio() >= 0.78:
                    raise ValueError(f"自己近接重複 ({q['id']} vs {questions[j]['id']}): {qt[:60]}")

    # Node.js Handwriting.normalizeAnswer() 検証
    node_script = r"""
const fs = require('fs');
const hw = require('./modules/handwriting.js');
const qs = JSON.parse(fs.readFileSync(0, 'utf8'));
for (const q of qs) {
  if (q.type !== '記述') continue;
  const na = hw.normalizeAnswer(q.answer);
  if (!na) throw new Error('Empty normalized answer: ' + q.id);
  const nq = hw.normalizeAnswer(q.question);
  if (na.length >= 3 && nq.includes(na)) {
    throw new Error('Normalized answer leak in ' + q.id + ': ' + q.answer);
  }
  for (const alt of (q.alternativeAnswers || [])) {
    const nalt = hw.normalizeAnswer(alt);
    if (!nalt) throw new Error('Empty normalized alt: ' + q.id);
    if (nalt.length >= 3 && nq.includes(nalt)) {
      throw new Error('Normalized alt leak in ' + q.id + ': ' + alt);
    }
  }
}
console.log('NODE_HANDWRITING_OK:' + qs.filter(q => q.type === '記述').length);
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

    if check_target_totals:
        if len(questions) != TARGET_TOTAL:
            raise ValueError(f"総数不一致: expected={TARGET_TOTAL}, actual={len(questions)}")
        for d, expected in TARGET_DIFFS.items():
            if diff_counts[d] != expected:
                raise ValueError(f"難易度{d}不一致: expected={expected}, actual={diff_counts[d]}")
        for uid, dmap in TARGET_UNIT_DIFFS.items():
            for d, expected in dmap.items():
                actual = unit_diff_counts[(uid, d)]
                if actual != expected:
                    raise ValueError(f"単元×難易度不一致 ({uid} d{d}): expected={expected}, actual={actual}")

    print(
        f"Validated {len(questions)} questions | units={dict(sorted(unit_counts.items()))} "
        f"| diffs={dict(sorted(diff_counts.items()))} | types={dict(type_counts)} "
        f"| tf={dict(tf_counts)} | choice_pos={dict(sorted(choice_pos.items()))} | {proc.stdout.strip()}"
    )


if __name__ == "__main__":
    qs = build_all()
    validate(qs, check_target_totals=True)
    OUTPUT_PATH.write_text(
        json.dumps({"questions": qs}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT_PATH}")









