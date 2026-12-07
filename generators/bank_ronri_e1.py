"""論理表現Ⅰ（ronri_e1）拡張バンク問題生成スクリプト（794問: d1=273, d2=249, d3=272）。"""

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
OUTPUT_PATH = ROOT_DIR / "data" / "questions_bank_ronri_e1.json"

SUBJECT_ID = "ronri_e1"
TARGET_TOTAL = 794
TARGET_DIFFS = {1: 273, 2: 249, 3: 272}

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
    """問題文に紐づく決定論的シードを用いて選択肢をシャッフルする。"""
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
    """重複比較用に空白・記号を正規化した文字列を返す。"""
    s = s.lower()
    s = re.sub(r"\s+", "", s)
    return s


def _has_wr_leak(question_text: str, target: str) -> bool:
    """記述問題の正答・別解が問題文中にリークしていないか厳格に判定する。"""
    q_low = question_text.lower()
    t_low = target.strip().lower()
    if not t_low:
        return True
    if re.fullmatch(r"[a-z]+", t_low):
        if re.search(rf"\b{re.escape(t_low)}\b", q_low):
            return True
    else:
        if t_low in q_low:
            return True
    if len(t_low) >= 3 and t_low in q_low:
        return True
    return False


def _build_u1() -> list[dict]:
    """ronri_e1-u1（文の種類と文型）の問題198問（d1=69, d2=60, d3=69）を構築する。"""
    u = "ronri_e1-u1"
    items: list[dict] = [
        # === 難易度1: 69問 (選択33, 記述19, ○×17) ===
        # --- 選択 (33問) ---
        mc(u, 1, "空所に当てはまる最も適切な語を選べ。\nThe fresh bread from the corner bakery smells (   ) every morning.", "wonderful", ("wonderfully", "well", "nicely"), "smell（〜のにおいがする）は第2文型（SVC）をとる感覚動詞のため、補語には副詞ではなく形容詞 wonderful を置く。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形容詞を選べ。\nAfter a long walk in the autumn forest, everyone felt (   ) and relaxed.", "calm", ("calmly", "quietly", "peacefully"), "feel は第2文型（SVC）を作る動詞であり、主語 everyone の状態を表す補語には形容詞 calm を用いる。"),
        mc(u, 1, "会話の流れに合うように、空所に入る最も適切な語を選べ。\nYour plan for the school festival sounds (   ) to all of us.", "great", ("greatly", "happily", "strongly"), "sound（〜のように聞こえる・思われる）は補語に形容詞をとるため、副詞ではなく great が正しい。"),
        mc(u, 1, "空所を補う正しい前置詞を選べ。\nMy grandmother knitted a warm wool sweater (   ) my younger sister.", "for", ("to", "of", "with"), "knit O1 O2（編んであげる）は相手がいなくてもできる行為のため、第3文型に書き換えるときは前置詞 for を使う。"),
        mc(u, 1, "次の英文の意味が通るように、空所に入る適切な前置詞を選べ。\nPlease lend your dictionary (   ) Ken during the writing class.", "to", ("for", "of", "at"), "lend（貸す）は受け取る相手が必須の動詞なので、第3文型では lend A to B の形をとる。"),
        mc(u, 1, "文脈に合うように、空所に入る正しい前置詞を選べ。\nOur homeroom teacher sent a clear message (   ) all parents yesterday.", "to", ("for", "of", "by"), "send A to B（BにAを送る）は相手が必要な行為のため前置詞 to を用いる。"),
        mc(u, 1, "空所に入る最も適切な前置詞を選べ。\nCould you choose a nice birthday gift (   ) your cousin?", "for", ("to", "of", "on"), "choose（選ぶ）は第4文型から第3文型へ書き換えるとき for を使う動詞の代表例である。"),
        mc(u, 1, "感嘆文が完成するように、空所に入る最も適切な語を選べ。\n(   ) a peaceful village we visited during our summer trip!", "What", ("How", "So", "Which"), "「a + 形容詞 + 単数名詞」の名詞句を強調する感嘆文は What で始める（What a peaceful village S V!）。"),
        mc(u, 1, "次の感嘆文の空所に入る最も適切な語を選べ。\n(   ) carefully the young pianist played the classical piece!", "How", ("What", "Very", "Such"), "副詞 carefully のみを強調する感嘆文なので How + 副詞 + S + V! の語順になる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\n(   ) kind doctors and nurses work at this community hospital!", "What", ("How", "So", "Too"), "名詞句（形容詞 + 複数名詞 doctors and nurses）を強調する感嘆文では What を用いる（冠詞 a は不要）。"),
        mc(u, 1, "感嘆文として正しい形になるように、空所に入る語を選べ。\n(   ) cold the morning air feels at the top of the mountain!", "How", ("What", "Such", "Quite"), "形容詞 cold を強調する感嘆文は How + 形容詞 + S + V! となる。"),
        mc(u, 1, "次の英文の付加疑問文として最も適切なものを選べ。\nYour brother plays basketball on the school team, (   )?", "doesn't he", ("isn't he", "does he", "didn't he"), "肯定文で一般動詞現在形 plays（三人称単数）が使われているため、付加疑問は否定形の doesn't he? になる。"),
        mc(u, 1, "空所に入る正しい付加疑問を選べ。\nYou weren't late for the morning assembly yesterday, (   )?", "were you", ("weren't you", "did you", "aren't you"), "前半が be動詞過去形の否定文（weren't）なので、付加疑問は肯定形の were you? になる。"),
        mc(u, 1, "次の会話の空所に入る最も自然な付加疑問を選べ。\nLet's take a short break under that big oak tree, (   )?", "shall we", ("will you", "don't we", "aren't we"), "Let's + 動詞の原形 で誘う命令文の付加疑問は、慣用的に shall we? を用いる。"),
        mc(u, 1, "命令文に続く付加疑問として最も適切なものを選べ。\nPlease close the classroom window before you leave, (   )?", "will you", ("shall we", "do you", "don't we"), "通常の命令文に対する付加疑問（丁寧な依頼）では will you?（または won't you?）を用いる。"),
        mc(u, 1, "否定疑問文に対する返答として、文脈に合う正しい組合せを選べ。\nA: Aren't you hungry after soccer practice? / B: (   ), I'm starving!", "Yes", ("No", "Not", "Never"), "「お腹が空いていないのですか」という否定疑問に対しても、事実が「空いている」なら Yes（はい、ペコペコです）で答える。"),
        mc(u, 1, "次の対話の空所に入る最も適切な返答を選べ。\nA: Didn't Yuka finish the science report yet? / B: (   ), she is still working on it.", "No", ("Yes", "Sure", "Indeed"), "事実が「まだ終えていない（否定）」なので、相手の疑問が否定形であっても No（いいえ、まだ取り組んでいます）と答える。"),
        mc(u, 1, "文型を完成させるために、空所に入る最も適切な動詞を選べ。\nThe autumn leaves gradually (   ) bright red in October.", "turned", ("looked", "kept", "remained"), "「（色や状態が）〜に変わる」を表す第2文型（SVC）の動詞は turn（bright red に変わる）が適切。"),
        mc(u, 1, "「静かにしていてください」という意味になるように、空所に入る語を選べ。\nPlease (   ) quiet while the guest speaker is talking.", "keep", ("make", "let", "give"), "keep + 形容詞（quiet）で「〜のままでいる」という第2文型（SVC）を作る。"),
        mc(u, 1, "空所に入る最も適切な語順を選べ。\nCan you tell me (   ) from the central station?", "where the museum is", ("where is the museum", "is where the museum", "the museum where is"), "tell me の目的語になる間接疑問文は「疑問詞 + S + V」の平叙文の語順（where the museum is）にする。"),
        mc(u, 1, "間接疑問文の語順として正しいものを選べ。\nNobody knows (   ) at this late hour.", "who is knocking at the door", ("who knocking is at the door", "is who knocking at the door", "whom is knocking at the door"), "疑問詞 who 自体が主語の働きをしているため、who + 動詞（is knocking）の語順になる。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な接続詞を選べ。\nI am not sure (   ) the outdoor concert will be held tomorrow.", "whether", ("that", "what", "which"), "「〜かどうか分からない」という不確実な内容を表す名詞節を導くのは whether（または if）である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWear a warm coat tonight, (   ) you will catch a cold.", "or", ("and", "but", "so"), "「命令文, or S + will ~」で「〜しなさい、さもなければ…する」という意味を表す。"),
        mc(u, 1, "文意に合うように、空所に入る最も適切な語を選べ。\nPractice speaking English every day, (   ) you will become more confident.", "and", ("or", "yet", "nor"), "「命令文, and S + will ~」で「〜しなさい、そうすれば…する」という順接の条件を表す。"),
        mc(u, 1, "次の英文の文型として正しいものを選べ。\nMy grandfather gave me an old silver pocket watch.", "SVOO（第4文型）", ("SVOC（第5文型）", "SVO（第3文型）", "SVC（第2文型）"), "動詞 gave の後ろに人（me = IO）と物（an old silver pocket watch = DO）が並び、me ≠ watch なので第4文型（SVOO）。"),
        mc(u, 1, "次の英文の文型として正しいものを選べ。\nThe warm sunlight kept the small greenhouse comfortable all winter.", "SVOC（第5文型）", ("SVOO（第4文型）", "SVC（第2文型）", "SVO（第3文型）"), "the small greenhouse（O）が comfortable（C）な状態になるという O = C の関係が成り立つため第5文型（SVOC）。"),
        mc(u, 1, "次の英文の文型として正しいものを選べ。\nAll the students in our class remained silent during the speech.", "SVC（第2文型）", ("SV（第1文型）", "SVO（第3文型）", "SVOC（第5文型）"), "remain + 形容詞 silent で「〜のままである」を表し、S = C の関係が成り立つ第2文型（SVC）。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nPlease do not leave the front door (   ) when you go outside.", "open", ("openly", "to open", "opening"), "leave + O + 形容詞（open）で「Oを〜のままにしておく」。open は形容詞で「開いた状態の」を意味する。"),
        mc(u, 1, "次の英文の空所に入る最も適切な前置詞を選べ。\nThis herbal tea tastes (   ) fresh peppermint leaves.", "like", ("as", "to", "for"), "taste の後ろに名詞句（fresh peppermint leaves）を置くときは前置詞 like を補い「〜のような味がする」とする。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThe loud thunder made the little puppy (   ) under the sofa.", "hide", ("to hide", "hiding", "hid"), "使役動詞 make + O + 動詞の原形（hide）で「Oに〜させる」。to不定詞や過去形はとれない。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy parents do not let me (   ) video games past ten o'clock.", "play", ("to play", "playing", "played"), "使役動詞 let + O + 動詞の原形（play）で「Oに〜させてあげる（許可する）」。"),
        mc(u, 1, "There構文として正しい形になるように、空所に入る動詞を選べ。\nThere (   ) several interesting articles about space in today's newspaper.", "are", ("is", "has", "have"), "There is/are 構文の動詞の単複は後ろの名詞句（several interesting articles = 複数）に一致するため are を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な動詞を選べ。\nWait a minute—someone left a blue umbrella on the train, and we should (   ) it to the lost-and-found.", "bring", ("say", "explain", "arrive"), "他動詞 bring + O + to ~ で「Oを〜へ持っていく」。explain/arrive はこの構造をとれない。"),

        # --- 記述 (19問) ---
        wr(u, 1, "「この古いピアノはまだ美しい音がする」となるように、空所に動詞を適切な形にして1語入れよ。\nThis old piano still (   ) beautiful. [sound]", "sounds", "主語 This old piano が三人称単数現在なので sounds。sound + 形容詞で第2文型（SVC）。"),
        wr(u, 1, "「母は私たちのために温かい昼食を作ってくれた」を第3文型で表すとき、空所に前置詞1語を入れよ。\nMy mother cooked a warm lunch (   ) us.", "for", "cook O1 O2 を第3文型に書き換えるときは前置詞 for を使う（相手がいなくてもできる行為）。"),
        wr(u, 1, "「兄は私に駅への地図を見せてくれた」を第3文型で表すとき、空所に前置詞1語を入れよ。\nMy brother showed the map of the station (   ) me.", "to", "show A to B で「BにAを見せる」。相手が必要な行為なので前置詞 to を用いる。"),
        wr(u, 1, "「なんて素晴らしい景色なのだろう」という感嘆文になるように、空所に英語1語を入れよ。\n(   ) a magnificent view this is from the tower!", "What", "a + 形容詞 + 単数名詞（a magnificent view）を強調する感嘆文なので What を補う。"),
        wr(u, 1, "「彼女のプレゼンテーションはなんて分かりやすいのだろう」という感嘆文の空所に英語1語を入れよ。\n(   ) clear her presentation is!", "How", "形容詞 clear のみを強調する感嘆文は How + 形容詞 + S + V! の形になる。"),
        wr(u, 1, "「あなたは今日少し疲れているようですね」の付加疑問文を完成させるため、空所に短縮形の2語（英語）を入れよ。\nYou look a little tired today, (   )?", "don't you", "一般動詞現在形 look の肯定文なので、付加疑問は don't you? となる。", ["do not you"]),
        wr(u, 1, "「一緒に図書館で勉強しましょう」と誘う付加疑問文の空所に2語（英語）を入れよ。\nLet's study together in the library, (   )?", "shall we", "Let's ~ で始まる勧誘文の付加疑問は shall we? を使う。"),
        wr(u, 1, "「早く出発しなさい、そうすれば始発電車に間に合います」の空所に等位接続詞1語を入れよ。\nLeave early, (   ) you will catch the first train.", "and", "「命令文, and S + will ~」で「〜しなさい、そうすれば…する」を表す。"),
        wr(u, 1, "「メモを取りなさい、さもないと重要な詳細を忘れてしまいますよ」の空所に等位接続詞1語を入れよ。\nTake notes, (   ) you will forget the important details.", "or", "「命令文, or S + will ~」で「〜しなさい、さもないと…する」を表す。"),
        wr(u, 1, "「彼女がなぜ怒っているのか教えてくれますか」の間接疑問文になるように、空所に主語となる代名詞1語を入れよ。\nCould you tell me why (   ) is angry?", "she", "間接疑問文は「疑問詞 + S + V」の語順。is angry の前に主語 she を置く。"),
        wr(u, 1, "「あなたの励ましが私をとても幸せにしてくれました」となるように、空所に動詞の過去形1語を入れよ。\nYour encouraging words (   ) me very happy.", "made", "make + O + 形容詞（C）で「OをCにする」という第5文型（SVOC）を作る。過去形は made。"),
        wr(u, 1, "「私たちは飼い猫をミケと名付けた」となるように、空所に n で始まる動詞の過去形1語を入れよ。\nWe (   ) our pet cat Mike.", "named", "name + O + C（名付ける）の第5文型（SVOC）。過去形なので named。"),
        wr(u, 1, "「母は夕食前に私に自分の部屋を掃除させた」となるように、空所に m で始まる使役動詞の過去形1語を入れよ。\nMy mother (   ) me clean my room before dinner.", "made", "make + O + 動詞の原形 で「Oに〜させる」。過去形なので made。"),
        wr(u, 1, "「兄は私に自分のカメラを使わせてくれた」となるように、空所に l で始まる使役動詞の過去形1語を入れよ。\nMy brother (   ) me use his camera during the trip.", "let", "let + O + 動詞の原形 で「Oに〜させてあげる」。let の過去形も let である。"),
        wr(u, 1, "「私は庭で子どもたちが遊んでいるのを見た」となるように、[ ] 内の動詞を適切な形（現在分詞）にして1語入れよ。\nI saw the children (   ) in the garden. [play]", "playing", "知覚動詞 see + O + -ing で「Oが〜しているのを見る」。現在分詞 playing を入れる。"),
        wr(u, 1, "「机の上に英語の辞書が1冊あります」となるように、空所に動詞1語を入れよ。\nThere (   ) an English dictionary on the desk.", "is", "後ろの名詞句 an English dictionary が単数なので There is ~ を用いる。"),
        wr(u, 1, "「彼らは毎週金曜日に環境問題について議論する」となるように、空所に d で始まる他動詞1語を入れよ。\nThey (   ) environmental issues every Friday.", "discuss", "discuss は他動詞なので前置詞 about を置かずに目的語 environmental issues を直接続ける。"),
        wr(u, 1, "「私たちは午後5時前に山頂に到着した」となるように、空所に r で始まる他動詞の過去形1語を入れよ。\nWe (   ) the top of the mountain before five o'clock.", "reached", "reach は他動詞で「〜に到着する」を意味し、前置詞 at/to は不要（arrive at と区別）。"),
        wr(u, 1, "「昨日、私は駅で友人に会った」という否定疑問文の返答：「いいえ、会いませんでした」となるように、空所に英語1語を入れよ。\nA: Didn't you meet your friend at the station yesterday? / B: (   ), I didn't.", "No", "事実が「会わなかった（I didn't）」なので、相手の否定疑問に対して No で答える。"),

        # --- ○× (17問) ---
        tf(u, 1, "「The soup smells well.」は「そのスープはよいにおいがする」を表す正しい第2文型（SVC）の英文である。", False, "smell などの感覚動詞は第2文型（SVC）をとり、補語には副詞 well（「健康である」という意味の形容詞は別）ではなく形容詞 good を用いるべきである。"),
        tf(u, 1, "「Please give me a glass of water.」は動詞の後ろに間接目的語 me と直接目的語 a glass of water が並ぶ第4文型（SVOO）である。", True, "give + 人（IO）+ 物（DO）の語順であり、me ≠ a glass of water なので第4文型（SVOO）である。"),
        tf(u, 1, "「My aunt bought a nice scarf to me.」は、第4文型を第3文型に正しく書き換えた英文である。", False, "buy（買ってあげる）は相手がいなくてもできる行為のため、第3文型に書き換えるときは前置詞 to ではなく for を用いる（bought a nice scarf for me）。"),
        tf(u, 1, "感嘆文「How fast the bullet train runs!」は、副詞 fast を強調しているため How で始めるのが正しい。", True, "形容詞または副詞のみを強調する感嘆文は How + 形容詞/副詞 + S + V! の形をとる。"),
        tf(u, 1, "「What a kind person your teacher is!」のように、a + 形容詞 + 単数名詞 を強調する感嘆文は What で始める。", True, "名詞句を強調する感嘆文は What (a/an) + 形容詞 + 名詞 + S + V! の語順になる。"),
        tf(u, 1, "肯定の平叙文「You live near the park, do you?」は、正しい付加疑問文である。", False, "前半が肯定文の場合、付加疑問は原則として否定形（don't you?）にしなければならない。"),
        tf(u, 1, "「Let's clean the classroom together, shall we?」のように、Let's ~ で始まる文の付加疑問には shall we? を使う。", True, "Let's ~（〜しましょう）に対する付加疑問は慣用的に shall we? を用いる。"),
        tf(u, 1, "否定疑問文「Didn't you enjoy the movie?」に対し、「いいえ、楽しみました」と答えるときは「No, I did.」とするのが正しい。", False, "英語の Yes / No は事実が肯定（I did）なら「Yes, I did.」、否定（I didn't）なら「No, I didn't.」を用いる。"),
        tf(u, 1, "間接疑問の語順チェック：「Could you tell me when will the next express train depart?」は正しい語順の英文である。", False, "間接疑問文は「疑問詞 + 主語 + 動詞」の語順にするため、will を the next express train の後ろへ移動し「when the next express train will depart」とするのが正しい。"),
        tf(u, 1, "「We elected Ken captain of the soccer club.」は、Ken = captain という関係が成り立つ第5文型（SVOC）である。", True, "elect + O + C（役職名などは無冠詞にするのが通例）で「OをCに選ぶ」という第5文型（SVOC）を作る。"),
        tf(u, 1, "他動詞 enter は「〜に入る」という意味であり、部屋に入るときは「enter into the room」と前置詞 into を必ず入れる。", False, "「（場所・部屋など）に入る」の enter は他動詞なので前置詞不要（enter the room）。enter into は「（議論・契約など）を始める」の意味で使う。"),
        tf(u, 1, "「Please discuss about this plan with your partner.」は文法的に正しい英文である。", False, "discuss は他動詞のため前置詞 about は不要で、「discuss this plan」とするのが正しい。"),
        tf(u, 1, "「Hurry up, and you will catch the bus.」は「急ぎなさい、そうすればバスに間に合います」という意味の正しい英文である。", True, "「命令文, and S + will ~」で「〜しなさい、そうすれば…する」を表す。"),
        tf(u, 1, "「There is many books on the shelf.」は、There で始まる文なので常に単数動詞 is を使うのが正しい。", False, "There is/are 構文では後ろに続く名詞（many books = 複数）に動詞を一致させるため、There are many books ~ が正しい。"),
        tf(u, 1, "「She married with a famous violinist last spring.」の with は不要であり、「She married a famous violinist」とするのが正しい。", True, "marry（〜と結婚する）は他動詞なので、直接目的語をとる（ただし be married to ~ は受動態の表現として可）。"),
        tf(u, 1, "「This story sounds like interesting.」は、形容詞 interesting の前に前置詞 like を置いた正しい表現である。", False, "補語が形容詞（interesting）のときは like を入れず「sounds interesting」とする。like は後ろに名詞が来るときに使う。"),
        tf(u, 1, "「The heavy rain made us to stay indoors all afternoon.」は使役動詞 make の正しい使い方である。", False, "能動態の使役動詞 make + O の後ろは to不定詞ではなく原形不定詞（stay）を用いる。"),

        # === 難易度2: 60問 (選択28, 記述16, ○×16) ===
        # --- 選択 (28問) ---
        mc(u, 2, "空所に当てはまる最も適切な形を選べ。\nThe strict coach made all the players (   ) around the track five times.", "run", ("to run", "running", "ran"), "使役動詞 make + O + 原形不定詞（run）で「Oに〜させる」。能動態では to を付けない。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nBefore going on a trip, my father always has his car (   ) at the garage.", "checked", ("check", "to check", "checking"), "「have + 物（O）+ 過去分詞」で「Oを〜してもらう」。車は点検される側なので過去分詞 checked を選ぶ。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nI finally got my younger brother (   ) help me carry the heavy boxes upstairs.", "to", ("for", "of", "with"), "get + 人（O）+ to不定詞 で「Oに〜してもらう」。make/let/have と異なり to が必要。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な語順を選べ。\n(   ) will win the national speech contest next month?", "Who do you think", ("Do you think who", "Whom do you think", "Who you think"), "think / believe / suppose / imagine などが間接疑問の主節に入るとき、疑問詞（主格 Who）は文頭へ移動する。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語順を選べ。\n(   ) she chose that university over all the others?", "Why do you suppose", ("Do you suppose why", "Why suppose do you", "Why you do suppose"), "suppose を含む間接疑問文でも疑問詞 Why は文頭に出し、後ろは平叙文語順（she chose ...）になる。"),
        mc(u, 2, "空所に入る最も適切な前置詞を選べ。\nMay I ask a small favor (   ) you before you leave the office?", "of", ("to", "for", "from"), "ask + 物 + of + 人（ask a favor of you）で「あなたにお願いをする」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOur manager carefully explained the new schedule (   ) the entire staff.", "to", ("for", "of", "with"), "explain は SVOO をとれない動詞であり、「explain A（物事）to B（人）」の語順のみが正しい。"),
        mc(u, 2, "空所を補う最も適切な語を選べ。\nThe city government will provide the local schools (   ) modern computers.", "with", ("to", "for", "of"), "provide + 人・組織（A）+ with + 物（B）で「AにBを提供する」（＝ provide B for/to A）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な前置詞を選べ。\nRegular exercise and enough sleep will prevent you (   ) getting sick easily.", "from", ("of", "to", "against"), "prevent + O + from -ing で「Oが〜するのを妨げる・防ぐ」。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nThe sudden storm forced the hikers (   ) their mountain climb immediately.", "to cancel", ("cancel", "canceling", "canceled"), "force + O + to不定詞 で「Oに無理やり〜させる」。make と違い to が必要。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nShe felt someone (   ) her gently on the shoulder in the crowded train.", "tap", ("to tap", "tapped", "taps"), "知覚動詞 feel + O + 原形（tap）または現在分詞（tapping）で「Oが〜するのを感じる」。to不定詞や過去形は不可。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nWhen I opened the front door, I noticed a neighbor (   ) flowers in the yard.", "watering", ("to water", "watered", "waters"), "知覚動詞 notice + O + 現在分詞（watering）で「Oが〜しているのに気づく」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI find (   ) very challenging to balance part-time work and club activities.", "it", ("this", "that", "what"), "第5文型（SVOC）の形式目的語には it のみを用いる（find it + 形容詞 + to V）。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nModern technology has made (   ) possible for researchers to analyze huge data sets quickly.", "it", ("that", "there", "them"), "make it + 形容詞 + for A + to V で「Aが〜することを可能にする」。形式目的語は it。"),
        mc(u, 2, "次の英文の空所に入る最も適切な付加疑問を選べ。\nEveryone in the auditorium enjoyed the guest lecture, (   )?", "didn't they", ("didn't he", "wasn't it", "did they"), "everyone / everybody が主語のとき、付加疑問の代名詞には複数扱いとして they を用いる。"),
        mc(u, 2, "空所に入る最も適切な付加疑問を選べ。\nI am supposed to submit the application form by Friday, (   )?", "aren't I", ("amn't I", "isn't it", "don't I"), "I am ~ の否定付加疑問には慣用的に aren't I? を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe mystery surrounding the ancient ruins still remains (   ) even today.", "unsolved", ("unsolving", "to unsolve", "unsolve"), "問題や謎は「未解決のままである」と受動的な状態を表すため、補語に過去分詞形容詞 unsolved を置く。"),
        mc(u, 2, "空所に入る最も適切な接続詞を選べ。\nThe committee has not yet decided (   ) or not to extend the exhibition.", "whether", ("if", "that", "what"), "or not が直後に続く場合や不定詞を導く場合は if ではなく whether のみを使う（whether or not to V）。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な動詞を選べ。\nThe professor (   ) us that the deadline for the term paper had been moved.", "informed", ("explained", "suggested", "mentioned"), "inform + 人（O）+ that節 で「人に〜を知らせる」。explain/suggest/mention は後ろに直で「人 + that節」をとれない。"),
        mc(u, 2, "空所に入る最も適切な前置詞を選べ。\nThe heavy traffic in the city center robbed him (   ) a chance to catch the flight.", "of", ("from", "with", "for"), "rob + A（人）+ of + B（物）で「AからBを奪う」。steal B from A と混同しないこと。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nPlease (   ) me know as soon as your flight arrives at Narita Airport.", "let", ("make", "get", "tell"), "let + 人 + know で「人に知らせる」を表す慣用的な第5文型表現。"),
        mc(u, 2, "空所に入る最も適切な前置詞を選べ。\nThis classic novel has been translated (   ) more than thirty languages.", "into", ("to", "for", "with"), "translate A into B で「AをB（言語）に翻訳する」。受動態でも前置詞 into を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な動詞の形を選べ。\nThe witness heard the suspect (   ) loudly before running out of the building.", "shout", ("to shout", "shouted", "shouts"), "知覚動詞 hear + O + 原形不定詞（shout）または現在分詞で「Oが〜するのを聞く」。"),
        mc(u, 2, "文意に合うように、空所に入る最も適切な語を選べ。\nHis long explanation did not (   ) sense to anyone in the conference room.", "make", ("take", "do", "give"), "make sense (to ~) で「（〜にとって）意味をなす・筋が通る」を表す。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\n(   ) a lot of patience it takes to train a guide dog properly!", "What", ("How", "Such", "So"), "「a lot of + 不可算名詞 patience」という名詞句を強調しているため、感嘆文は What で始める。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nShe (   ) the museum director that the painting needed immediate restoration.", "convinced", ("explained", "proposed", "said"), "convince + 人 + that節 で「人に〜を確信させる・納得させる」。explain/propose/say は直後に「人 + that節」をとれない。"),
        mc(u, 2, "空所に入る最も適切な前置詞を選べ。\nThe police accused the driver (   ) ignoring the red traffic signal.", "of", ("for", "with", "from"), "accuse A of B（または -ing）で「AをBの罪で非難する・告訴する」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な動詞を選べ。\nThe unexpected news (   ) the whole town shocked and speechless.", "left", ("kept", "remained", "stayed"), "leave + O + 形容詞/分詞（shocked and speechless）で「Oを〜の状態のままにする・残す」という第5文型になる。remain/stay は自動詞。"),

        # --- 記述 (16問) ---
        wr(u, 2, "「私は自分の靴を磨いてもらった」となるように、[ ] 内の動詞を適切な形に直して1語入れよ。\nI had my shoes (   ) before the job interview. [polish]", "polished", "have + 物（my shoes）+ 過去分詞 で「Oを〜してもらう」。靴は磨かれる側なので polished。"),
        wr(u, 2, "「医者は彼に毎日30分歩くように言った（助言した）」となるように、空所に動詞 advise を用いた適切な形（1語）を入れよ。\nThe doctor advised him (   ) walk thirty minutes every day.", "to", "advise + O + to不定詞 で「Oに〜するよう助言する」。空所には to を補う。"),
        wr(u, 2, "「あなたは誰が次の生徒会長に選ばれると思いますか」となるように、空所に疑問詞1語を入れよ。\n(   ) do you think will be elected the next student council president?", "Who", "think を含む間接疑問で、主語を尋ねる疑問詞は文頭に出すため Who が入る。"),
        wr(u, 2, "「私は毎日英語の日記をつけることを習慣にしている」となるように、形式目的語1語を入れよ。\nI make (   ) a rule to keep an English diary every day.", "it", "make it a rule to V で「〜することを規則（習慣）にしている」。形式目的語は it。"),
        wr(u, 2, "「彼女はその複雑な問題の本質を私たちに説明してくれた」となるように、空所に前置詞1語を入れよ。\nShe explained the core of the complex problem (   ) us.", "to", "explain は SVOO をとれず、explain A（事柄）to B（人）の形をとる。"),
        wr(u, 2, "「彼はその老婦人に席を譲った」という意味の英文 \"He offered his seat (   ) the elderly lady.\" の空所に前置詞1語を入れよ。", "to", "offer A to B で「BにAを申し出る・譲る」。"),
        wr(u, 2, "「私はその計画が実現可能かどうか分からない」となるように、空所に w で始まる接続詞1語を入れよ。\nI do not know (   ) or not the plan is feasible.", "whether", "直後に or not が続く場合、「〜かどうか」は if ではなく whether を用いる。"),
        wr(u, 2, "「この箱を運ぶのを手伝ってください」と同じ意味を表す依頼の表現を完成させるため、空所に動詞の原形1語を入れよ。\nWould you (   ) me carry this heavy box?", "help", "help + O + (to) + 動詞の原形 で「Oが〜するのを手伝う」。"),
        wr(u, 2, "「先生は私たちに静かに待つように言った」を tell を使って表すとき、空所に適切な1語を入れよ。\nThe teacher told us (   ) wait quietly in the hallway.", "to", "tell + 人 + to不定詞 で「人に〜するように言う」。"),
        wr(u, 2, "「誰もその重要な会議に遅れなかったですよね」の付加疑問文を完成させるため、空所に英語2語を入れよ。\nNobody was late for the important meeting, (   )?", "were they", "Nobody（否定語）が主語のとき、付加疑問は肯定形で代名詞 they・複数動詞 were を用いる。"),
        wr(u, 2, "「私は兄が隣の部屋でギターを弾いているのを聞いた」となるように、[ ] 内の動詞を現在分詞にして1語入れよ。\nI heard my brother (   ) the guitar in the next room. [play]", "playing", "知覚動詞 hear + O + -ing で「Oが〜しているのを聞く」。現在分詞 playing を入れる。"),
        wr(u, 2, "「私たちの学校は生徒たちに無料のオンライン教材を提供している」となるように、空所に前置詞1語を入れよ。\nOur school provides students (   ) free online study materials.", "with", "provide A（人）with B（物）で「AにBを提供する」。"),
        wr(u, 2, "「そのけがのせいで彼女は大会に参加することができなかった」となるように、空所に前置詞1語を入れよ。\nThe injury prevented her (   ) participating in the tournament.", "from", "prevent O from -ing で「Oが〜するのを妨げる」。"),
        wr(u, 2, "「なんて親切な看護師さんたちなのだろう」という感嘆文になるように、空所に英語1語を入れよ。\n(   ) kind nurses they are!", "What", "複数名詞（kind nurses）を含む名詞句を強調するため What を用いる。"),
        wr(u, 2, "「私たちは冬の間じゅうこの部屋を暖かく保った」となるように、空所に k で始まる動詞の過去形1語を入れよ。\nWe (   ) this room warm throughout the winter.", "kept", "keep + O + 形容詞（warm）で「Oを〜の状態に保つ」。過去形は kept。"),
        wr(u, 2, "「私はあなたが明日時間通りに来ることを期待している」となるように、空所に e で始まる動詞1語を入れよ。\nI (   ) you to arrive on time tomorrow morning.", "expect", "expect + O + to不定詞 で「Oが〜することを期待する・予期する」。"),

        # --- ○× (16問) ---
        tf(u, 2, "文型判定：「The tour guide explained us the history of this medieval castle in detail.」は正しい第4文型（SVOO）の英文である。", False, "explain は SVOO をとれない動詞であり、「explained the history of this medieval castle to us」とする必要がある。"),
        tf(u, 2, "「Do you think who will become the next captain?」は正しい間接疑問文の語順である。", False, "think / believe / suppose などを含む間接疑問では、疑問詞を文頭に出して「Who do you think will become the next captain?」とする。"),
        tf(u, 2, "「I got my hair cut at a new salon yesterday.」は「昨日新しい美容院で髪を切ってもらった」を表す正しい英文である。", True, "get + 物（my hair）+ 過去分詞（cut）で「Oを〜してもらう」という使役の受け身の意味を表す。"),
        tf(u, 2, "「She got her brother repair her broken laptop.」は文法的に正しい英文である。", False, "使役動詞 get が「人に〜してもらう」の意味で後ろに動詞を続けるときは、原形ではなく to不定詞（to repair）が必要である。"),
        tf(u, 2, "「Nobody came to the party, did they?」は否定語 Nobody を主語にした正しい付加疑問文である。", True, "nobody / no one などの否定語を含む文の付加疑問は肯定形になり、主語は複数代名詞 they で受ける。"),
        tf(u, 2, "「I am right about this calculation, amn't I?」は正しい付加疑問文である。", False, "I am ~ に対する否定の付加疑問は amn't I? ではなく慣用的に aren't I? を使う。"),
        tf(u, 2, "「I think it important to read newspapers every morning.」のように、形式目的語 it の後ろに補語と真の目的語を置くことができる。", True, "think / make / find / consider + it + 補語 + to V の語順は第5文型の形式目的語構文として正しい。"),
        tf(u, 2, "「We cannot decide if or not to accept the invitation.」は文法的に正しい英文である。", False, "直後に or not が続く場合や不定詞を続ける場合は if を使えず、whether or not to accept ~ としなければならない。"),
        tf(u, 2, "「The teacher suggested us to read two novels during the break.」は文法的に正しい英文である。", False, "suggest は「suggest + 人 + to V」の形をとれない。suggest (that) we (should) read ~ または suggest our reading ~ とする。"),
        tf(u, 2, "「I watched the sun rise slowly over the calm ocean.」のように、知覚動詞 watch の後ろに「目的語 + 動詞の原形」を置くことができる。", True, "知覚動詞（see / watch / hear / feel など）+ O + 原形不定詞 で「Oが（一部始終）〜するのを見る・聞く」を表す。"),
        tf(u, 2, "「What a fast runner Ken is!」を How で始まる感嘆文に書き換えると「How fast runner Ken is!」となる。", False, "How の直後に「形容詞 + 単数名詞」をそのまま置くことはできず、「How fast Ken runs!」のように動詞で受けるか、名詞なら What を使う。"),
        tf(u, 2, "「Please remind me of the meeting tomorrow morning.」は「明日の朝の会議を私に思い出させてください」を表す正しい英文である。", True, "remind + A（人）+ of + B（事柄）で「AにBを思い出させる」という意味になる。"),
        tf(u, 2, "「The thief stole the traveler of his passport.」は「泥棒はその旅行者からパスポートを盗んだ」を表す正しい表現である。", False, "「人 + of + 物」をとるのは rob（rob A of B）。steal を使う場合は「steal + 物 + from + 人」の語順にする。"),
        tf(u, 2, "「There seems to be a misunderstanding between the two teams.」のように、There 構文は seem to を挟むことができる。", True, "There seems to be ~ で「〜があるようだ」を表す正しい表現である。"),
        tf(u, 2, "「My parents persuaded me to join the volunteer program.」は第5文型（SVOC）の正しい語順である。", True, "persuade + O + to不定詞 で「Oを説得して〜させる」を表す正しい構文である。"),
        tf(u, 2, "「He made his son to apologize for breaking the window.」は正しい英文である。", False, "使役動詞 make + O の能動態では to不定詞は使えず、原形不定詞 apologize を用いる。"),

        # === 難易度3: 69問 (選択32, 記述19, ○×18) ===
        # --- 選択 (32問) ---
        mc(u, 3, "空所に当てはまる最も適切な形を選べ。\nAll employees were made (   ) the new safety guidelines carefully.", "to read", ("read", "reading", "reads"), "使役動詞 make が受動態（be made）になると、能動態で省かれていた to が復活し「be made to + 原形」となる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nThe burglar was seen (   ) over the back fence by a neighbor.", "climbing", ("climb", "climbed", "have climbed"), "知覚動詞 see の受動態では「be seen to V」または「be seen -ing」を用いる。原形 climb は不可。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語を選べ。\nAlthough my Japanese was limited, I managed to make myself (   ) at the market.", "understood", ("understand", "understanding", "to understand"), "make oneself understood で「自分の言いたいことを相手に理解させる」。myself が「理解される」受動関係なので過去分詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nSpeaking through a microphone helped the guide make her voice (   ) in the noisy hall.", "heard", ("hear", "hearing", "to hear"), "make one's voice heard で「自分の声を聞かせる（届かせる）」。voice は「聞かれる」側なので過去分詞 heard を選ぶ。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nYou had better (   ) the flight reservation before all seats sell out.", "not cancel", ("don't cancel", "not to cancel", "cancel not"), "had better の否定形は had better not + 動詞の原形 である（not の位置と to 不要に注意）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語順を選べ。\n(   ) is the most effective way to reduce plastic waste in our city?", "What do you believe", ("Do you believe what", "Which believe do you", "What you believe"), "believe を含む間接疑問文では疑問詞 What を文頭に出す。What が後ろの節の主語を兼ねている。"),
        mc(u, 3, "空所に入る最も適切な付加疑問を選べ。\nScarcely anyone noticed the tiny mistake in the printed brochure, (   )?", "did they", ("didn't they", "did he", "was it"), "scarcely（ほとんど〜ない）は準否定語なので付加疑問は肯定形にする。anyone は代名詞 they で受ける。"),
        mc(u, 3, "次の英文の空所に入る最も適切な付加疑問を選べ。\nLet us know your final decision by Thursday evening, (   )?", "will you", ("shall we", "don't we", "shall you"), "Let's（= Let us の誘い）ではなく「私たちに知らせてください」という意味の Let us ~ は通常の命令文扱いとなり、付加疑問は will you? となる。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe manager demanded (   ) the sales report by five o'clock.", "that we submit", ("us to submit", "us submitting", "to us submit"), "demand は「demand + O + to V」の形をとらず、「demand (that) S (should) + 動詞の原形」を用いる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nCould you (   ) me the favor of proofreading my English essay?", "do", ("make", "give", "ask"), "do + 人 + the favor of -ing（＝ do + 人 + a favor）で「人のために〜の親切をする・お願いを聞く」。ask a favor of ~ との混同に注意。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語を選べ。\nWe must (   ) the public of the danger of spreading unverified rumors online.", "warn", ("suggest", "explain", "propose"), "warn + 人（O）+ of + 事柄（または that節）で「人に〜を警告する・注意を促す」。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe museum curator (   ) the visitors not to touch any of the fragile sculptures.", "instructed", ("suggested", "hoped", "explained"), "instruct + O + (not) to V で「Oに〜する（しない）よう指示する」。suggest / hope / explain はこの構文をとれない。"),
        mc(u, 3, "次の英文の空所に入る最も適切な前置詞を選べ。\nMany critics attributed the film's global success (   ) its brilliant musical score.", "to", ("for", "with", "on"), "attribute A to B で「A（結果）をB（原因）に帰する・Bのおかげだと思う」。"),
        mc(u, 3, "空所に入る最も適切な前置詞を選べ。\nThe rescue team spared no effort to save the passengers (   ) the sinking ship.", "from", ("of", "with", "out"), "save + A + from + B で「AをB（危険など）から救う」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nI (   ) it very strange that nobody answered the phone at noon.", "found", ("felt", "looked", "seemed"), "形式目的語 it をとって「it + 形容詞 + that節」を作れるのは find / think / consider / make 等で、look / seem は不可、feel は通常 this 構文より find が標準。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\n(   ) hard the volunteers worked to clear the blocked mountain trail!", "How", ("What", "So", "Such"), "副詞 hard のみを強調しているため、How + 副詞 + S + V! の感嘆文になる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) a lot of courage it must have taken for him to speak before thousands of people!", "What", ("How", "So", "Such"), "「a lot of courage（名詞句）」を強調する感嘆文は What を用いる。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な動詞の形を選べ。\nThe sudden power failure left half of the district (   ) in complete darkness.", "plunged", ("plunging", "to plunge", "plunge"), "地域が闇に「陥れられた・包まれた」という受動関係のため、leave + O + 過去分詞（plunged）を用いる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な前置詞を選べ。\nThey blamed the delay in construction (   ) the unusually long rainy season.", "on", ("for", "to", "with"), "blame + 問題・結果（A）+ on + 原因（B）で「AをBのせいにする」（blame B for A との対比に注意）。"),
        mc(u, 3, "空所に入る最も適切な前置詞を選べ。\nThe coach blamed the defending players (   ) losing concentration in the final minutes.", "for", ("on", "of", "by"), "blame + 人（A）+ for + 理由（B）で「BのことでAを責める」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な前置詞を選べ。\nThe doctor cured the patient (   ) that rare tropical disease after intensive care.", "of", ("from", "with", "for"), "cure + 人（A）+ of + 病気（B）で「AのBを治す」。recover from と混同しないこと。"),
        mc(u, 3, "空所に入る最も適切な前置詞を選べ。\nThe new regulation will deprive local farmers (   ) their traditional water rights.", "of", ("from", "with", "off"), "deprive + 人（A）+ of + 物（B）で「AからBを奪う」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe speaker tried to (   ) the audience that renewable energy is economically viable.", "convince", ("explain", "suggest", "say"), "convince + 人 + that節 で「人に〜を確信させる」。explain/suggest/say は直後に人をとれない。"),
        mc(u, 3, "空所に入る最も適切な前置詞を選べ。\nSeeing snow-capped Mount Fuji reminded the traveler (   ) an old woodblock print.", "of", ("to", "for", "with"), "remind + 人（A）+ of + B で「AにBを思い出させる・連想させる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nIt never (   ) to me that my childhood friend would become an astronaut.", "occurred", ("happened", "remembered", "thought"), "It occurs to + 人 + that節 で「（人に）〜という考えが浮かぶ」。"),
        mc(u, 3, "空所に入る最も適切な動詞の形を選べ。\nI could hear my heart (   ) rapidly as I waited for the exam results to be posted.", "beating", ("to beat", "beat to", "beaten"), "知覚動詞 hear + O + -ing（beating）で「鼓動が速く打っているのが聞こえる」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nDon't let yourself be (   ) by the negative comments on social media.", "discouraged", ("discourage", "discouraging", "to discourage"), "let + O + be + 過去分詞 で「Oが〜されるままにする（受動使役）」。"),
        mc(u, 3, "空所に入る最も適切な動詞を選べ。\nShe (   ) it clear during the meeting that she would not accept any compromise.", "made", ("took", "kept", "gave"), "make it clear that ~ で「〜ということを明確にする」。形式目的語 it の重要連語。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) a surprise that our small town team won the regional championship!", "What", ("How", "So", "Such"), "主語と動詞（it is）が省略された感嘆文 What a surprise!。a surprise が名詞句なので What を使う。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nNothing could be more rewarding than seeing your students succeed, (   )?", "could it", ("couldn't it", "could they", "was it"), "主語が Nothing（否定の代名詞）なので付加疑問は肯定形になり、代名詞 it で受ける（could it?）。"),
        mc(u, 3, "動詞の語法（recommend / suggest / explain）：次の4つの英文のうち、文法的に正しいものを1つ選べ。", "My sister recommended that I read that historical novel.", ("My sister recommended me to read that historical novel.", "My sister explained me how to solve the math problem.", "My sister suggested me going to the art museum together."), "recommend / suggest / explain は「動詞 + 人 + to V / -ing」の形を原則とらず、recommend that S (should) V などの形をとる。"),
        mc(u, 3, "SVOCをとる動詞（hope / expect / encourage / want）：次の4つの英文のうち、文法的に誤りを含むものを1つ選べ。", "The teacher hoped us to pass the entrance examination.", ("The teacher expected us to pass the entrance examination.", "The teacher encouraged us to pass the entrance examination.", "The teacher wanted us to pass the entrance examination."), "hope は「hope + O + to V」の形をとれない（hope that S will V を使う）。expect / encourage / want は O + to V をとれる。"),

        # --- 記述 (19問) ---
        wr(u, 3, "「生徒たちは先生に毎日英単語を暗記させられた」を受動態で表すとき、空所に適切な2語を入れよ。\nThe students were made (   ) fifty English words every day by their teacher.", "to memorize", "be made to + 動詞の原形 で「〜させられる」。記憶する（memorize）と to を補う。", ["to learn", "to remember"]),
        wr(u, 3, "「私は自分の英語を現地の人たちに理解してもらうことができなかった」となるように、空所に過去分詞1語を入れよ。\nI couldn't make myself (   ) by the local people.", "understood", "make oneself understood で「自分の言いたいことを相手に理解させる」。"),
        wr(u, 3, "「私は玄関のドアが大きくノックされるのを聞いた」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nI heard the front door (   ) on loudly. [knock]", "knocked", "ドアは「ノックされる」側（受動関係）なので過去分詞 knocked を入れる。"),
        wr(u, 3, "「その研究者は失敗の原因をデータの不足に帰した」となるように、空所に前置詞1語を入れよ。\nThe researcher attributed the failure (   ) a lack of accurate data.", "to", "attribute A to B で「AをBのせいにする（Bに帰する）」。"),
        wr(u, 3, "「その警備員が誰に鍵を渡したと思いますか」の間接疑問文になるように、空所に疑問詞（目的格または主格で用いられる語）1語を入れよ。\n(   ) do you think the security guard gave the key to?", "Who", "think を挟んだ間接疑問文で、to の目的語となる疑問詞を文頭に出す。口語・標準入試では Who（または Whom）が正解。", ["Whom"]),
        wr(u, 3, "「この町は昔ほど静かではない、そうですね」のように、準否定語 seldom を含む文の付加疑問の空所に英語2語を入れよ。\nHe seldom misses an early morning train, (   )?", "does he", "seldom（めったに〜ない）は準否定語のため、付加疑問は肯定形 does he? とする。"),
        wr(u, 3, "「私たちにその素晴らしい結果を見せてください」と頼む命令文 Let us ~ の付加疑問を完成させるため、空所に英語2語を入れよ。\nLet us see the results of your experiment, (   )?", "will you", "Let's（勧誘）ではなく Let us（許可・依頼）の命令文なので、付加疑問は will you?（または won't you?）とする。", ["won't you"]),
        wr(u, 3, "「私は明日までにその報告書を提出する義務がある（予定だ）、そうでしょう？」の I am ~ に対する付加疑問の空所に英語2語を入れよ。\nI am responsible for organizing the files, (   )?", "aren't I", "I am ~ の否定の付加疑問は慣用的に aren't I? を用いる。"),
        wr(u, 3, "「その薬は私の激しい頭痛を完全に治してくれた」となるように、空所に前置詞1語を入れよ。\nThe medicine completely cured me (   ) my severe headache.", "of", "cure + 人 + of + 病気・症状 で「人の病気を治す」。"),
        wr(u, 3, "「誰もその夜、不審な物音を聞かなかったですよね」の付加疑問を完成させるため、空所に英語2語を入れよ。\nNo one heard any strange noise that night, (   )?", "did they", "No one（否定語）が主語なので付加疑問は肯定形にし、代名詞は they を用いる。"),
        wr(u, 3, "「彼女は自分の声をはっきり届かせるためにマイクに向かって話した」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nShe spoke into the microphone to make her voice (   ) clearly. [hear]", "heard", "make one's voice heard で「自分の声を聞かせる・通らせる」。"),
        wr(u, 3, "「警察はその男性に車から降りるように命じた」となるように、空所に o で始まる動詞の過去形1語を入れよ。\nThe police officer (   ) the driver to get out of the car.", "ordered", "order + O + to不定詞 で「Oに〜するよう命じる」。過去形は ordered。"),
        wr(u, 3, "「彼はメンバー全員に自分の無実を納得させた」となるように、空所に前置詞1語を入れよ。\nHe convinced all the members (   ) his innocence.", "of", "convince + 人 + of + 名詞 で「人に〜を確信させる・納得させる」。"),
        wr(u, 3, "「入念な準備のおかげで、私たちは正午までにその作業を終えることができた」となるように、形式目的語1語を入れよ。\nCareful preparation made (   ) possible for us to finish the task by noon.", "it", "make it possible for A to V で「Aが〜することを可能にする」。形式目的語は it。"),
        wr(u, 3, "「君がその申し出を断るかもしれないとは思いもよらなかった」となるように、空所に o で始まる動詞の過去形1語を入れよ。\nIt never (   ) to me that you might decline the offer.", "occurred", "It occurs to + 人 + that節 で「人に〜という考えが浮かぶ」。過去形は occurred（r を重ねる）。"),
        wr(u, 3, "「彼はそのような不注意なミスをしたことで自分自身を責めた」となるように、空所に前置詞1語を入れよ。\nHe blamed himself (   ) making such a careless mistake.", "for", "blame + 人 + for + 事柄 で「〜のことで人を責める」。"),
        wr(u, 3, "「母は私に重い荷物を階段の上まで運ばせた（get を使用）」となるように、空所に g で始まる動詞の過去形1語を入れよ。\nMy mother (   ) me to carry the heavy luggage up the stairs.", "got", "後ろに to不定詞（to carry）があるため、使役を表す動詞は got（get + 人 + to V）である。"),
        wr(u, 3, "「その厳しい法律は市民から基本的な権利を奪った」となるように、空所に前置詞1語を入れよ。\nThe harsh law deprived citizens (   ) their basic civil rights.", "of", "deprive + 人 + of + 権利・物 で「人から〜を奪う」。"),
        wr(u, 3, "「その知らせを聞いた後、彼女はほっとして落ち着いた様子に見えた」となるように、空所に a で始まる動詞の過去形1語を入れよ。\nAfter hearing the news, she (   ) relieved and calm.", "appeared", "appear + 形容詞（relieved and calm）で「〜のように見える・思われる」。過去形は appeared。"),

        # --- ○× (18問) ---
        tf(u, 3, "「The students were made write a summary of the chapter.」は使役動詞 make の正しい受動態である。", False, "make の受動態（be made）では、能動態で省略されていた to が復活し「were made to write」としなければならない。"),
        tf(u, 3, "「I couldn't make myself understand when I spoke in Spanish.」は「自分のスペイン語を理解してもらえなかった」を表す正しい文である。", False, "myself は「理解される」側なので、原形 understand ではなく過去分詞 understood を用いる（make myself understood）。"),
        tf(u, 3, "「Hardly anyone attended the late-night session, did they?」は準否定語を含む文の正しい付加疑問文である。", True, "hardly（ほとんど〜ない）は準否定語なので付加疑問は肯定形になり、anyone は they で受ける。"),
        tf(u, 3, "「Let us have a look at your new painting, shall we?」は「あなたの新しい絵を見せてください」を表す正しい付加疑問文である。", False, "相手への依頼（私たちに見させてください）の Let us ~ は命令文扱いとなり、付加疑問は shall we? ではなく will you? を用いる。"),
        tf(u, 3, "「The witness was seen to enter the building around midnight.」は知覚動詞 see の受動態として文法的に正しい。", True, "知覚動詞 see の受動態では原形不定詞ではなく to不定詞（to enter）または現在分詞（entering）を使う。"),
        tf(u, 3, "「She suggested me to take the express train instead of the local one.」は正しい第5文型風の表現である。", False, "suggest は「suggest + 人 + to V」をとれない動詞である。suggest that I (should) take ~ とすべきである。"),
        tf(u, 3, "「The manager reminded the staff of the upcoming safety inspection.」は文法的に正しい英文である。", True, "remind + 人 + of + 事柄 で「人に事柄を思い出させる」を表す正しい表現。"),
        tf(u, 3, "「It occurred me that I had forgotten to lock the back door.」は「裏口に鍵をかけ忘れたことに気がついた」を表す正しい英文である。", False, "occur は自動詞であり、「人に思いつく」を表すには前置詞 to が必要（It occurred to me that ~）。"),
        tf(u, 3, "「They blamed the traffic accident on the icy road conditions.」は「事故を凍結した道路状況のせいにした」を表す正しい英文である。", True, "blame + 結果（A）+ on + 原因（B）で「AをBのせいにする」という正しい表現である。"),
        tf(u, 3, "「The clinic cured the marathon runner from his knee pain.」は正しい英文である。", False, "「〜の病気を治す」は cure + 人 + of + 病気 であり、from ではなく of を用いる。"),
        tf(u, 3, "「What do you suppose caused the computer system to crash?」は正しい間接疑問文の語順である。", True, "suppose を含む間接疑問文で疑問詞 What が文頭に出ている正しい語順である。"),
        tf(u, 3, "「The doctor hoped the patient to recover within two weeks.」は文法的に正しい英文である。", False, "hope は「hope + O + to V」の語順をとれない。hope (that) the patient will recover ~ とする。"),
        tf(u, 3, "「Nothing matters more than your health and safety, does it?」は正しい付加疑問文である。", True, "Nothing（否定語）が主語のときは肯定の付加疑問 does it? を用いる。"),
        tf(u, 3, "「I think that important to listen carefully to other people's opinions.」は形式目的語を使った正しい文である。", False, "形式目的語には that ではなく it のみを使う（I think it important to listen ...）。"),
        tf(u, 3, "「The coach persuaded the injured player not to force himself too hard.」は正しい英文である。", True, "persuade + O + not to V で「Oを説得して〜しないようにさせる」を表す正しい文である。"),
        tf(u, 3, "「I have never heard my little sister spoken in such a loud voice.」は正しい英文である。", False, "sister は「話す（能動）」側なので、過去分詞 spoken ではなく原形 speak または現在分詞 speaking を用いる。"),
        tf(u, 3, "「How beautifully she sang at the school concert last night!」は正しい感嘆文である。", True, "副詞 beautifully を強調する感嘆文は How + 副詞 + S + V! となる。"),
        tf(u, 3, "「The thief robbed a large sum of money from the bank vault.」は文法的に正しい英文である。", False, "rob は「rob + 場所/人 + of + 金品」の形をとる。rob + 金品 + from + 場所 にする場合は steal を用いる。"),
    ]
    return items


def _build_u2() -> list[dict]:
    """ronri_e1-u2（時制と助動詞）の問題198問（d1=69, d2=62, d3=67）を構築する。"""
    u = "ronri_e1-u2"
    items: list[dict] = [
        # === 難易度1: 69問 (選択33, 記述19, ○×17) ===
        # --- 選択 (33問) ---
        mc(u, 1, "空所に当てはまる最も適切な動詞の形を選べ。\nOur earth science teacher told us that water (   ) at 100 degrees Celsius under normal pressure.", "boils", ("boiled", "is boiling", "has boiled"), "「水は100度で沸騰する」という普遍の真理（科学的事実）は、主節が過去形でも従属節を現在形にする（時制の一致の例外）。"),
        mc(u, 1, "次の英文の意味が通るように、空所に入る最も適切な語を選べ。\nAccording to the railway timetable, the express train for Kyoto (   ) at 8:15 tomorrow morning.", "departs", ("is going to departing", "departed", "will have departed"), "時刻表・ダイヤなどで確定している未来の予定は、現在形（departs）で表すことができる。"),
        mc(u, 1, "時制のルールに合うように、空所に入る最も適切な形を選べ。\nI will call you as soon as I (   ) at the airport tomorrow afternoon.", "arrive", ("will arrive", "arrived", "am arriving"), "「as soon as 〜（〜するとすぐに）」という時を表す副詞節の中では、未来のことも現在形（arrive）で表す。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nWe won't start the outdoor barbecue if it (   ) heavily tomorrow morning.", "rains", ("will rain", "rained", "is going to rain"), "条件を表す副詞節（if 〜）の中では、未来のことであっても will を使わず現在形を用いる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な時制を選べ。\nMy grandfather (   ) in this seaside town since he retired fifteen years ago.", "has lived", ("lived", "is living", "lives"), "「15年前に退職して以来（since ... ago）ずっと住んでいる」という現在までの継続を表すため、現在完了形 has lived を使う。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nHave you ever (   ) to Hokkaido during the winter snow festival?", "been", ("gone", "went", "going"), "「（これまでに）〜へ行ったことがある」という経験は have been to ~ で表す。have gone to ~ は「行ってしまって今ここにいない」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nMy older sister isn't at home right now because she has (   ) to London to study design.", "gone", ("been", "went", "going"), "「今ここにいない（ロンドンへ行ってしまった）」という完了・結果を表すには has gone to ~ を使う。"),
        mc(u, 1, "空所に入る最も適切な時制を選べ。\nWe (   ) an old friend from junior high school at the bookstore yesterday afternoon.", "met", ("have met", "meet", "had met"), "yesterday afternoon のように過去の特定の時点を表す語句があるときは現在完了形は使えず、過去形 met を用いる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nWhen (   ) you first visit the Peace Memorial Museum in Hiroshima?", "did", ("have", "were", "do"), "疑問詞 When は過去の特定の時点を尋ねる語であり、現在完了形（Have you ...?）とは原則として一緒に使えない。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nLook at those black clouds! It looks like it (   ) very soon.", "is going to rain", ("rains", "rained", "has rained"), "目の前の兆候（「黒い雲を見て」）から「今にも雨が降りそうだ」と判断するときは be going to を用いる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nWait a second—I (   ) this heavy box up to the second floor for you.", "will carry", ("am carrying", "carried", "have carried"), "その場でのとっさの申し出・意志（「今運びますよ」）を表すときは単純未来の will を使う。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な語を選べ。\nI've been standing at the bus stop (   ) more than twenty minutes in the freezing wind.", "for", ("since", "during", "from"), "more than twenty minutes のように「期間の長さ」を表す語句の前には前置詞 for を置く。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nMr. Sato has taught mathematics at this high school (   ) 2016.", "since", ("for", "during", "from"), "2016（特定の起点）から現在までずっと、を表すには前置詞 since を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な助動詞を選べ。\nYou (   ) wear a helmet when riding a motorcycle; it is required by law.", "must", ("may", "can", "might"), "法律上の義務（「〜しなければならない」）を表す助動詞は must である。"),
        mc(u, 1, "文意に合うように、空所に入る最も適切な表現を選べ。\nTomorrow is a national holiday, so we (   ) wake up at six o'clock.", "don't have to", ("must not", "cannot", "shouldn't"), "「〜する必要はない（不必要）」は don't have to を使う。must not は「〜してはいけない（禁止）」。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nVisitors (   ) take flash photographs inside the art gallery because light damages old paintings.", "must not", ("don't have to", "need not to", "didn't have to"), "館内の規則としての強い禁止（「〜してはいけない」）は must not で表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な助動詞を選べ。\nThat tall building over there (   ) be the city library, because I can see the signboard clearly.", "must", ("can", "should not", "need"), "明確な根拠に基づく強い確信（「〜に違いない」）を表す助動詞は must である。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な助動詞を選べ。\nThat rumor (   ) be true! I saw Mika in Osaka just an hour ago.", "cannot", ("must not", "may not", "need not"), "否定の強い推量（「〜であるはずがない」）は cannot（can't）を使う。must not は禁止なので不可。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nI'm sorry I'm late. I (   ) finish an urgent task before leaving the office.", "had to", ("musted", "have to", "must"), "助動詞 must には過去形がないため、過去の義務（「〜しなければならなかった」）には had to を用いる。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nAfter three weeks of practice, Ken (   ) play that difficult guitar solo smoothly yesterday.", "was able to", ("could to", "can", "must"), "過去のある特定の場面で「実際に〜することができた」を表すときは could よりも was able to が適切。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\n(   ) I borrow your red pen for a moment to sign this receipt?", "May", ("Must", "Should", "Will"), "相手への丁寧な許可を求める表現は May I ~?（または Could I ~?）を用いる。"),
        mc(u, 1, "会話の文脈に合うように、空所に入る最も適切な語を選べ。\nA: Must I return this library book today? / B: No, you (   ). You can keep it until Friday.", "needn't", ("mustn't", "can't", "shouldn't"), "Must I ~? に対する「いいえ、その必要はありません」という返答には No, you don't have to. または No, you needn't. を使う。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nWe (   ) hurry if we want to get good seats before the concert hall opens.", "had better", ("have better", "would better", "had best to"), "「〜したほうがよい（忠告・警告）」は had better + 動詞の原形 で表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nYou (   ) better take an umbrella with you; the weather forecast predicted rain this evening.", "had", ("would", "should", "did"), "had better + 動詞の原形 の固定表現である（短縮形は 'd better）。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な形を選べ。\nThere (   ) be an old wooden bridge across this river, though a steel one stands there now.", "used to", ("would", "was used to", "use to"), "過去の状態（「以前は〜があったが今はない」）を表すには used to を使う。would は状態動詞には使えない。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nMy younger brother (   ) every morning before breakfast when he was in elementary school.", "used to jog", ("used to jogging", "was used to jog", "is used to jogging"), "「以前はよく〜したものだ（過去の習慣）」は used to + 動詞の原形 を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な動詞の形を選べ。\nI (   ) this detective novel since last weekend, and I only have twenty pages left.", "have been reading", ("am reading", "read", "will read"), "過去から現在まで「ずっと読み続けている」という動作の継続を表すには現在完了進行形 have been -ing を使う。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nI didn't answer the doorbell immediately because I (   ) a shower at that time.", "was taking", ("took", "have taken", "take"), "過去のある時点（チャイムが鳴ったとき）に進行中だった動作を表すため、過去進行形 was taking を使う。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nMy uncle (   ) his own small bookstore in Tokyo, though he moved to Nagano two years ago.", "used to run", ("is used to running", "would running", "had been run"), "過去の状態・習慣（「以前は経営していた」）は used to + 動詞の原形。be used to -ing は「〜に慣れている」。"),
        mc(u, 1, "空所に入る最も適切な助動詞を選べ。\n(   ) you mind opening the classroom window a little? It's rather warm in here.", "Would", ("Must", "Should", "May"), "Would you mind -ing? で「〜していただけませんか（〜してもかまいませんか）」という丁寧な依頼になる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な動詞の形を選べ。\nShe (   ) her smartphone at home, so she can't check the train schedule right now.", "has left", ("leaves", "was leaving", "will leave"), "「家に忘れてきた（そして今持っていない）」という過去の結果が現在に影響しているため、現在完了形 has left が適切。"),
        mc(u, 1, "文意に合うように、空所に入る最も適切な形を選べ。\nMy cousin has (   ) Japanese calligraphy for eight years and recently won a prize.", "been practicing", ("practice", "to practice", "practiced to"), "8年間ずっと練習し続けている（現在完了進行形）ため、has been practicing が正しい。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nDon't worry—your lost wallet (   ) turn up somewhere in the classroom soon.", "might", ("mustn't", "had", "ought"), "「ひょっとしたら〜かもしれない」という推量を表す助動詞 might + 原形。ought は後ろに to が必要。"),

        # --- 記述 (19問) ---
        wr(u, 1, "「地球は太陽の周りを回っている」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nOur teacher explained that the earth (   ) around the sun. [move]", "moves", "「地球が太陽の周りを回る」という不変の真理は、主節が過去形でも現在形 moves を使う。"),
        wr(u, 1, "「彼が到着したらすぐに出発しましょう」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nLet's leave as soon as he (   ) here. [get]", "gets", "時を表す副詞節（as soon as ~）の中では、未来のことでも現在形（主語 he に合わせて gets）を用いる。"),
        wr(u, 1, "「もし明日晴れれば、私たちは植物園へ行くつもりだ」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nIf it (   ) sunny tomorrow, we will visit the botanical garden. [be]", "is", "条件を表す副詞節（if ~）の中では未来のことも現在形にするため、it に合わせて is を入れる。"),
        wr(u, 1, "「私は3年前からずっとこのピアノを弾いている」となるように、空所に現在完了形の助動詞1語を入れよ。\nI (   ) played this upright piano for three years.", "have", "継続を表す現在完了形（have + 過去分詞）。主語が I なので have を補う。"),
        wr(u, 1, "「彼女は先週、新しいスニーカーを一足買った」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nShe (   ) a new pair of sneakers last week. [buy]", "bought", "last week（明確な過去の時を表す語句）があるため、現在完了ではなく過去形 bought を使う。"),
        wr(u, 1, "「彼は図書館へ行ってしまったので、今ここにはいない」となるように、空所に適切な過去分詞1語を入れよ。\nHe has (   ) to the city library, so he isn't here right now.", "gone", "「（行ってしまって）今ここにいない」は has gone to ~ を用いる。"),
        wr(u, 1, "「私は一度も北海道に行ったことがない」となるように、空所に適切な過去分詞1語を入れよ。\nI have never (   ) to Hokkaido.", "been", "「〜へ行ったことがある／ない」という経験は have (never) been to ~ で表す。"),
        wr(u, 1, "「私は2020年以来、彼女に会っていない」となるように、空所に前置詞（接続詞にもなる語）1語を入れよ。\nI haven't seen her (   ) 2020.", "since", "「〜以来ずっと」という起点を示す語は since である。"),
        wr(u, 1, "「ここで大声を出してはいけません」という禁止を表すため、空所に助動詞1語を入れよ。\nYou (   ) not speak loudly inside the reading room.", "must", "must not + 動詞の原形 で「〜してはいけない（禁止）」を表す。"),
        wr(u, 1, "「明日は日曜日なので、早起きする必要はありません」となるように、空所に英語1語を入れよ。\nTomorrow is Sunday, so you don't (   ) to get up early.", "have", "don't have to + 動詞の原形 で「〜する必要はない」を表す。"),
        wr(u, 1, "「あの男性は医者に違いない」という強い確信を表すため、空所に助動詞1語を入れよ。\nThat gentleman wearing a white coat (   ) be a doctor.", "must", "根拠のある強い推量（「〜に違いない」）は助動詞 must を使う。"),
        wr(u, 1, "「そんなはずがない！彼は昨日東京にいたのだから」という否定の推量を表すため、空所に短縮形の英語1語を入れよ。\nThat (   ) be true! I saw him in Tokyo yesterday.", "can't", "「〜のはずがない」という否定の強い推量は cannot（短縮形 can't）を用いる。", ["cannot"]),
        wr(u, 1, "「私は昨夜、夜遅くまで英語の宿題をしなければならなかった」となるように、空所に英語2語を入れよ。\nI (   ) finish my English homework late last night.", "had to", "must に過去形はないため、過去の義務「〜しなければならなかった」は had to を使う。"),
        wr(u, 1, "「あなたは今すぐ駅へ急いだほうがよい」という忠告を表すため、空所に英語2語を入れよ。\nYou (   ) hurry to the station right now.", "had better", "had better + 動詞の原形 で「〜したほうがよい」を表す。"),
        wr(u, 1, "「以前はここに大きな公園があった」となるように、空所に英語2語を入れよ。\nThere (   ) be a large park around here.", "used to", "過去の状態（「以前は〜があった」）を表すには used to を使う。"),
        wr(u, 1, "「雨が降りそうなので傘を持っていくべきだ」となるように、「〜すべきだ」を表す s で始まる助動詞1語を入れよ。\nIt looks like rain, so you (   ) take an umbrella with you.", "should", "「〜すべきだ」という助言・義務を表す助動詞は should である。"),
        wr(u, 1, "「お名前をお伺いしてもよろしいですか」と丁寧に尋ねるため、空所に M で始まる助動詞1語を入れよ。\n(   ) I ask your name, please?", "May", "丁寧な許可を求める疑問文には May I ~? を用いる。"),
        wr(u, 1, "「ドアを開けていただけますか」と丁寧に依頼するため、空所に W で始まる助動詞1語を入れよ。\n(   ) you please open the window for some fresh air?", "Would", "Would you please ~?（または Will you ~?）で丁寧な依頼を表す。", ["Will", "Could"]),
        wr(u, 1, "「その時、私は机で手紙を書いていたところだった」となるように、[ ] 内の動詞を過去進行形の一部（1語）に直せ。\nAt eight last night, I was (   ) a letter to my aunt. [write]", "writing", "過去進行形（was + -ing）。write の -ing 形は語尾の e を落として writing。"),

        # --- ○× (17問) ---
        tf(u, 1, "「My teacher told me that light travels faster than sound.」のように、不変の真理は主節が過去形でも現在形を用いる。", True, "科学的真理や普遍的な事実は、時制の一致を受けず現在形（travels）で表すのが正しい。"),
        tf(u, 1, "「I will text you when I will get home tonight.」は、未来の予定を表す正しい英文である。", False, "時を表す副詞節（when ~）の中では未来のことでも will を使わず現在形（when I get home）にしなければならない。"),
        tf(u, 1, "「She has bought a new laptop three days ago.」は現在完了形の正しい使い方である。", False, "three days ago のような明確な過去の時点を表す語句と現在完了形は一緒に使えない（過去形 bought にすべき）。"),
        tf(u, 1, "「Where is Ken? — He has been to the post office and isn't back yet.」は文意が通る正しい会話である。", False, "「行ってしまって今ここに戻っていない」を表すときは has been to ではなく has gone to を使う。"),
        tf(u, 1, "「You mustn't bring your own lunch; free sandwiches are provided here.」は「昼食を持参する必要はない」という意味の正しい文である。", False, "mustn't は「〜してはいけない（禁止）」という意味になる。「持参する必要はない」は don't have to または needn't を使う。"),
        tf(u, 1, "「That story mustn't be true, because nobody saw him there.」は「その話が本当であるはずがない」を表す正しい英文である。", False, "否定の推量（「〜のはずがない」）には mustn't ではなく cannot（can't）を使う。"),
        tf(u, 1, "「I have lived in Yokohama for ten years.」は、現在も横浜に住んでいることを含意する正しい英文である。", True, "現在完了形の継続用法（have lived ... for ten years）は、10年前から現在までずっと住み続けていることを表す。"),
        tf(u, 1, "「There would be a tall cherry tree in this schoolyard long ago.」は、過去の状態を表す自然な英文である。", False, "過去の反復的習慣には would も使えるが、「昔そこに木があった」のような過去の状態を表すときは used to を使わなければならない。"),
        tf(u, 1, "「The train for Nagoya leaves at 9:30 tomorrow morning.」のように、確定した時刻表に基づく未来の事実は現在形で表せる。", True, "時刻表・日程表・スケジュールなど公的に確定した未来の予定は現在形（leaves）で表すことができる。"),
        tf(u, 1, "「You had better not to go outside late at night.」は忠告の正しい否定形である。", False, "had better の後ろには原形不定詞が来るため to は不要であり、「You had better not go ~」とするのが正しい。"),
        tf(u, 1, "「I know him since we were elementary school students.」は継続を表す正しい英文である。", False, "since ~（〜以来ずっと）とともに継続を表すときは現在形（know）ではなく現在完了形（have known）にする。"),
        tf(u, 1, "「Must I submit the essay today? — No, you don't have to.」は正しい受け答えである。", True, "Must I ~?（〜しなければなりませんか）に対して「いいえ、その必要はありません」と答えるときは No, you don't have to.（または needn't）を用いる。"),
        tf(u, 1, "「Look at the schedule: we are having a history quiz next Monday.」のように、近い未来の予定に現在進行形を使うことができる。", True, "すでに手配や予定が決まっている近い未来の事柄は現在進行形（be + -ing）で表すことができる。"),
        tf(u, 1, "「He has been knowing my older brother for five years.」は正しい現在完了進行形である。", False, "know（知っている）のような状態動詞は原則として進行形にできないため、has known とする。"),
        tf(u, 1, "「When have you graduated from high school?」は過去の経験を尋ねる正しい疑問文である。", False, "具体的な過去の時点を尋ねる疑問詞 When と現在完了形は原則として共起できないため、「When did you graduate ~?」とする。"),
        tf(u, 1, "「She must be exhausted after running the full marathon today.」は「疲れているに違いない」を表す正しい文である。", True, "根拠に基づいた現在の強い推量には「must + 動詞の原形（must be）」を用いる。"),
        tf(u, 1, "「I didn't have to study all night because the test was postponed.」は「徹夜で勉強する必要がなかった」を表す正しい文である。", True, "didn't have to + 原形 は「〜する必要がなかった」という過去の不必要を表す正しい表現である。"),

        # === 難易度2: 62問 (選択29, 記述17, ○×16) ===
        # --- 選択 (29問) ---
        mc(u, 2, "空所に当てはまる最も適切な時制を選べ。\nWhen I reached the movie theater, the main film (   ) ten minutes earlier.", "had already started", ("already started", "has already started", "would already start"), "「映画館に着いた（過去）」時点よりも「さらに前に映画が始まっていた（大過去）」ため、過去完了形 had already started を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nBy the time you return from your study abroad next July, I (   ) from university.", "will have graduated", ("graduated", "am graduating", "have graduated"), "未来のある時点（来年7月）までに動作が完了していることを表すため、未来完了形 will have + 過去分詞 を用いる。"),
        mc(u, 2, "時制の使い分けとして、空所に入る最も適切な形を選べ。\nI don't know when the guest speaker (   ) at our school next week.", "will arrive", ("arrives", "arrived", "has arrived"), "ここでの when 節は I don't know の目的語になる「名詞節（いつ到着するか）」であるため、未来のことには素直に will arrive を使う。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nAsk the receptionist if there (   ) any vacant rooms available for tonight.", "are", ("will be", "were", "have been"), "今夜の空室状況（現在の状態）を尋ねる間接疑問の名詞節（〜かどうか）なので、現在形 are が自然。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe old stone bridge collapsed overnight; a massive mudslide (   ) it during the storm.", "must have struck", ("must strike", "should have struck", "cannot have struck"), "「今朝橋が崩れていた」という結果から「嵐の間に土砂崩れが直撃したに違いない（過去の推量）」を導くため、must have + 過去分詞 を使う。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な表現を選べ。\nHe (   ) the museum yesterday because it was closed for annual maintenance.", "cannot have visited", ("must have visited", "may not visit", "should have visited"), "「昨日休館日だったのだから訪れたはずがない（過去の否定推量）」は cannot / couldn't have + 過去分詞 で表す。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nI forgot to bring a warm jacket to the ski resort; I (   ) the weather forecast beforehand.", "should have checked", ("must have checked", "may have checked", "needn't have checked"), "「事前に天気予報を確認すべきだった（のにしなかった）」という過去への後悔・非難は should have + 過去分詞 を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nYou (   ) so much food for the picnic; half of it was left untouched.", "needn't have bought", ("didn't have to buying", "mustn't have bought", "cannot have bought"), "「そんなにたくさん買う必要はなかったのに（実際は買ってしまった）」を表すには needn't have + 過去分詞 を使う。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nMy grandfather (   ) early every morning and walk through the pine forest before breakfast.", "would get up", ("used to getting up", "is used to get up", "would be getting up"), "過去の反復的な動作・習慣（「よく〜したものだ」）を表す助動詞は would + 動詞の原形 である。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nHaving lived in Sapporo for five years, she is quite used to (   ) in heavy snow.", "driving", ("drive", "drove", "have driven"), "be used to -ing で「〜することに慣れている」。ここでの to は前置詞なので後ろに動名詞 driving が来る。"),
        mc(u, 2, "文意に合うように、空所に入る最も適切な表現を選べ。\nWhen I heard the funny announcement on the train, I could not help (   ).", "laughing", ("to laugh", "laugh", "laughed"), "cannot help -ing で「〜せずにはいられない」。cannot (help) but + 動詞の原形 と区別すること。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nWith such clear evidence in our hands, we may (   ) say that his theory is accurate.", "well", ("as well", "better", "rather"), "may well + 動詞の原形 で「〜するのももっともだ・おそらく〜だろう」。may as well は「〜したほうがましだ」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nSince the last bus has already left, we might (   ) walk back to the hotel.", "as well", ("well", "rather", "sooner"), "may / might as well + 動詞の原形 で「（ほかに方法がないので）〜したほうがよい・〜するのも同然だ」。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nIt (   ) ten years since my older cousin moved to Vancouver for work.", "has been", ("was", "had been", "is being"), "「（過去のある出来事）から〜年が経った」を表す構文は It has been + 期間 + since S + 過去形（口語では It is ~ since ... も可）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nWait until the traffic light (   ) green before crossing the busy intersection.", "turns", ("will turn", "turned", "is turning"), "until（〜するまで）で始まる時を表す副詞節の中では、未来のことも現在形（turns）を用いる。"),
        mc(u, 2, "空所に入る最も適切な動詞の形を選べ。\nShe (   ) her lost notebook for two hours before she finally found it under the sofa.", "had been looking for", ("has been looking for", "is looking for", "will be looking for"), "過去のある時点（見つけたとき）までずっと動作が続いていたことを表すため、過去完了進行形 had been looking for を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nI'd rather (   ) quietly at home tonight than go out to a noisy restaurant.", "stay", ("to stay", "staying", "stayed"), "would rather + 動詞の原形 + (than + 動詞の原形) で「〜するよりはむしろ…したい」。to は不要。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nWhen it comes to personal safety, you (   ) be too careful while traveling alone.", "cannot", ("must not", "need not", "may not"), "cannot ~ too ... で「いくら〜してもしすぎることはない（どれだけ注意してもしすぎることはない）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な助動詞を選べ。\nIt is quite natural that students (   ) feel nervous before an important entrance exam.", "should", ("must", "would", "might not"), "It is natural / strange / surprising that S + (should) + 動詞の原形 で「Sが〜するのは当然だ／不思議だ」（感情・判断の should）。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nWe had no sooner stepped out of the museum (   ) it started to pour.", "than", ("when", "before", "until"), "no sooner + 過去完了 ~ than + 過去形 で「〜するとすぐに…」。hardly / scarcely ~ when / before と混同しないこと。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nBy next Friday, our science club will have (   ) on this solar car project for three months.", "been working", ("worked to", "work", "working"), "「来週の金曜日で3か月間ずっと取り組んでいることになる」という未来完了進行形（will have been -ing）の文。"),
        mc(u, 2, "文意に合うように、空所に入る最も適切な表現を選べ。\nHe looks very pale this morning; he (   ) enough sleep last night.", "may not have had", ("must not have", "cannot have", "shouldn't have"), "「顔色が悪いので、昨夜十分な睡眠をとれなかったかもしれない」という過去についての控えめな推量は may not have + 過去分詞。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThe concert tickets sold out immediately, so I (   ) get even a single seat.", "couldn't", ("needn't", "shouldn't", "mustn't"), "過去の能力・可能性の否定（「1席も手に入れることができなかった」）には couldn't が適切。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nI (   ) to study French in high school, so I still remember a few basic phrases.", "used", ("would", "was used", "have used"), "過去の一定期間の習慣・状態（「以前はフランス語を勉強していた」）は used to + 原形。study のような一時的でない習慣にも used to が自然。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nDon't disturb the chef right now; he (   ) the special sauce for tonight's dinner.", "is tasting", ("tastes", "tasted", "has been tasted"), "「味見をする」という意図的な動作を表す場合の taste は進行形（is tasting）にすることができる（状態動詞「〜の味がする」とは区別）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nI am (   ) to waking up at five in the morning because of my newspaper delivery job.", "accustomed", ("usedly", "familiar", "adapted to"), "be accustomed to -ing（＝ be used to -ing）で「〜することに慣れている」。familiar は with をとる。"),
        mc(u, 2, "空所に入る最も適切な動詞の形を選べ。\nShe told me that she (   ) her grandparents in Kyushu the following week.", "would visit", ("will visit", "visits", "has visited"), "主節の動詞が過去形（told）のとき、従属節中の「来週訪れるつもりだ（will visit）」は時制の一致を受けて would visit になる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThere's plenty of time before the train departs, so you (   ) rush to the platform.", "don't need to", ("mustn't", "needn't to", "had better not to"), "「急ぐ必要はない」は don't need to + 原形（または needn't + 原形）。needn't の後ろには to を置かない。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nBy the time we finished cleaning the gym, the sun had already (   ).", "set", ("sat", "setted", "setting"), "太陽が沈む（set - set - set）の過去分詞は set。sit - sat - sat と混同しないこと。"),

        # --- 記述 (17問) ---
        wr(u, 2, "「駅に着いたとき、最終電車はすでに出発してしまっていた」となるように、空所に過去完了形の助動詞1語を入れよ。\nWhen we arrived at the station, the last train (   ) already left.", "had", "過去の時点（駅に着いた）よりさらに前の出来事（出発していた）を表す大過去（過去完了）なので had を入れる。"),
        wr(u, 2, "「来年の4月で、私はこの町に10年間住んでいることになる」となるように、空所に英語2語を入れよ。\nBy next April, I (   ) lived in this town for ten years.", "will have", "未来の時点（来年の4月）までの継続・完了を表す未来完了形 will have + 過去分詞。"),
        wr(u, 2, "「地面が濡れているから、昨夜雨が降ったに違いない」となるように、空所に英語2語を入れよ。\nThe ground is wet; it (   ) rained last night.", "must have", "「〜したに違いない（過去の推量）」は must have + 過去分詞 で表す。"),
        wr(u, 2, "「彼は昨日学校を休んだはずがない。私は体育館で彼を見たから」となるように、空所に英語2語（cannot または couldn't を使用）を入れよ。\nHe (   ) been absent from school yesterday; I saw him in the gym.", "cannot have", "「〜したはずがない（過去の否定推量）」は cannot have + 過去分詞（または couldn't have）。", ["couldn't have", "can't have"]),
        wr(u, 2, "「もっと早く家を出るべきだったのに（出発しなかった）」となるように、空所に英語2語を入れよ。\nWe (   ) left home earlier to catch the morning ferry.", "should have", "「〜すべきだったのに（しなかった）」という過去の後悔は should have + 過去分詞（または ought to have）。", ["ought to have"]),
        wr(u, 2, "「彼はそんな失礼なことを言うべきではなかったのに（言ってしまった）」となるように、空所に英語2語を入れよ。\nHe (   ) said such a rude thing to his teammate.", "shouldn't have", "「〜すべきではなかったのに（してしまった）」は shouldn't have + 過去分詞（または should not have）。", ["should not have"]),
        wr(u, 2, "「私は辛い食べ物を食べることに慣れている」となるように、空所に u で始まる過去分詞形1語を入れよ。\nI am (   ) to eating spicy food because I grew up in Sichuan.", "used", "be used to -ing で「〜することに慣れている」。"),
        wr(u, 2, "「その古い写真を見て、私は笑わずにはいられなかった」となるように、空所に h で始まる動詞1語を入れよ。\nLooking at the funny old photo, I couldn't (   ) laughing.", "help", "cannot / couldn't help -ing で「〜せずにはいられない」。"),
        wr(u, 2, "「私たちは安全に関して、どれほど注意してもしすぎることはない」となるように、空所に副詞1語を入れよ。\nWe cannot be (   ) careful when handling chemical materials in the lab.", "too", "cannot ~ too ... で「いくら〜してもしすぎることはない」。"),
        wr(u, 2, "「彼らがいつ出発するかは私には分からない」の間接疑問文になるように、空所に未来の助動詞1語を入れよ。\nI have no idea when they (   ) leave for the airport.", "will", "ここでの when 節は I have no idea の同格節（名詞節）であり副詞節ではないため、未来のことは素直に will を使う。"),
        wr(u, 2, "「駅を出るとすぐに雨が激しく降り始めた」となるように、空所に接続詞1語を入れよ。\nWe had no sooner left the station (   ) it began to rain heavily.", "than", "no sooner ~ than ... で「〜するとすぐに…」。"),
        wr(u, 2, "「私がスピーチを終えるやいなや、聴衆は立ち上がって拍手した」となるように、空所に接続詞1語を入れよ。\nI had hardly finished my speech (   ) the audience stood up and applauded.", "when", "hardly / scarcely + 過去完了 ~ when / before で「〜するとすぐに…」。", ["before"]),
        wr(u, 2, "「傘を持っていく必要はなかったのに（持ってきてしまった）」となるように、空所に英語2語を入れよ。\nYou (   ) brought your heavy raincoat; the sky is completely clear today.", "needn't have", "「〜する必要はなかったのに（した）」は needn't have + 過去分詞（または need not have）。", ["need not have"]),
        wr(u, 2, "「父がシンガポールへ引っ越してから5年が経った」となるように、空所に接続詞1語を入れよ。\nIt has been five years (   ) my father moved to Singapore.", "since", "It has been + 期間 + since S + 過去形 で「〜してから…の期間が経つ」。"),
        wr(u, 2, "「彼は外出するよりはむしろ家で本を読みたいと思っている」となるように、空所に r で始まる副詞1語を入れよ。\nHe would (   ) read a book at home than go out in the rain.", "rather", "would rather A than B で「BするよりはむしろAしたい」。"),
        wr(u, 2, "「彼女が息子の輝かしい功績を誇りに思うのももっともだ」となるように、空所に w で始まる副詞1語を入れよ。\nShe may (   ) be proud of her son's remarkable achievement.", "well", "may well + 動詞の原形 で「〜するのももっともだ・当然だ」。"),
        wr(u, 2, "「私たちは明日の朝までにはこの報告書を書き終えているだろう」となるように、未来完了形の空所に英語2語を入れよ。\nWe (   ) finished writing this annual report by tomorrow morning.", "will have", "by tomorrow morning（未来の期限）までに完了しているため未来完了形 will have + 過去分詞。"),

        # --- ○× (16問) ---
        tf(u, 2, "「I don't know when she will arrive at Narita Airport.」の when 節は名詞節なので、未来を表す will を使うのが正しい。", True, "動詞 know の目的語になる when 節は名詞節（「いつ到着するか」）であり、時を表す副詞節ではないため will を用いる。"),
        tf(u, 2, "「When I got to the platform, the express train already left.」は、先に電車が出ていたことを表す正しい文である。", False, "「着いた（過去）」より「さらに前に出発していた（大過去）」を表すには過去完了形（had already left）を使うべきである。"),
        tf(u, 2, "「She must have forgotten about our appointment, because she hasn't arrived yet.」は過去の推量として正しい英文である。", True, "「忘れてしまったに違いない」という過去の事実への強い推量は must have + 過去分詞 で表す。"),
        tf(u, 2, "「He must not have seen the warning sign in the dark.」は「暗い中で警告標識を見たはずがない」という意味の正しい英文である。", False, "過去の否定推量（「〜したはずがない」）には must not have ではなく cannot / couldn't have + 過去分詞 を用いる。"),
        tf(u, 2, "「I am used to get up at six every morning now.」は「今は毎朝6時に起きることに慣れている」を表す正しい英文である。", False, "be used to ~（〜に慣れている）の to は前置詞なので、後ろは原形 get up ではなく動名詞 getting up にしなければならない。"),
        tf(u, 2, "「You shouldn't have told him the secret before the surprise party.」は「秘密を話すべきではなかったのに（話してしまった）」を意味する。", True, "should not (shouldn't) have + 過去分詞 で「〜すべきではなかったのに（してしまった）」という後悔・非難を表す。"),
        tf(u, 2, "「I could not help to smile when I saw the puppy chasing its own tail.」は文法的に正しい英文である。", False, "「〜せずにはいられない」は cannot help -ing（smiling）または cannot (help) but + 原形（smile）とする。to不定詞は不可。"),
        tf(u, 2, "「We had no sooner arrived at the campsite when a heavy thunderstorm broke out.」は正しい英文である。", False, "no sooner ~ には when ではなく比較の than を組み合わせる（no sooner ~ than ...）。when/before を使うのは hardly / scarcely。"),
        tf(u, 2, "「By the end of next month, my sister will have worked at this hospital for five years.」は未来完了形の正しい文である。", True, "未来の特定時点（来月末）における継続の達成を表すため、未来完了形 will have worked が正しい。"),
        tf(u, 2, "「You needn't have brought an umbrella because the weather turned out sunny.」は「傘を持ってくる必要はなかったのに（持ってきた）」を意味する。", True, "needn't have + 過去分詞 は「〜する必要はなかったのに実際にしてしまった」というニュアンスを表す。"),
        tf(u, 2, "「It is natural that everyone wants to protect their own privacy.」の wants を should want にしても文法的に正しい。", True, "It is natural / strange / surprising that ~ の節では感情・判断の should + 原形（または直説法現在）の両方が用いられる。"),
        tf(u, 2, "「I would rather to stay here than wait outside in the cold rain.」は文法的に正しい英文である。", False, "would rather の後ろには to不定詞ではなく動詞の原形（stay）を直接置く。"),
        tf(u, 2, "「You cannot be too careful when crossing a street without traffic lights.」は「いくら注意してもしすぎることはない」を意味する正しい英文である。", True, "cannot ~ too ... で「どれだけ〜してもしすぎることはない（いくら〜しても十分すぎることはない）」を表す。"),
        tf(u, 2, "「She is having a blue bicycle in front of her house right now.」は「青い自転車を持っている」を表す正しい現在進行形である。", False, "「所有している（状態）」を表す have は原則として進行形にできない（She has a blue bicycle とする）。"),
        tf(u, 2, "「We might as well start cleaning the room now since nobody else is coming.」は「今掃除を始めたほうがよさそうだ」を意味する正しい文である。", True, "may / might as well + 動詞の原形 で「（ほかに選択肢もないので）〜したほうがよい」を表す。"),
        tf(u, 2, "「He told me that he has finished reading the long biography the day before.」は時制の一致を正しく守った英文である。", False, "主節が過去形 told で「その前日（the day before）」の完了を表すため、従属節は現在完了ではなく過去完了（had finished）にする。"),

        # === 難易度3: 67問 (選択31, 記述18, ○×18) ===
        # --- 選択 (31問) ---
        mc(u, 3, "空所に当てはまる最も適切な表現を選べ。\nSince we received the delay alert before leaving home, we (   ) to the airport at all.", "didn't need to rush", ("needn't have rushed", "mustn't have rushed", "cannot have rushed"), "「出発前に遅延を知っていたので急ぐ必要がなかった（そして実際に急がなかった）」という過去の不必要には didn't need to + 原形 を用いる。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な表現を選べ。\nI (   ) the museum ticket online beforehand; when I arrived, the entrance was completely empty.", "needn't have bought", ("didn't need to buy", "should have bought", "must have bought"), "「事前に買ってしまったが、着いてみたら空いていたので買う必要はなかったのに」という「実際にはしてしまった」後悔には needn't have + 過去分詞 を使う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な動詞の形を選べ。\nThe doctor strongly insisted that the patient (   ) at least two weeks in bed to recover fully.", "spend", ("spent", "would spend", "spending"), "insist / demand / suggest / recommend などが「〜すべきだ」という要求・提案を表すとき、that節内は「(should) + 動詞の原形」となる。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nIt is imperative that every member of the laboratory (   ) the safety protocol without exception.", "follow", ("follows", "followed", "will follow"), "It is imperative / essential / vital / necessary that S + (should) + 動詞の原形 の仮定法現在構文のため、主語が単数でも原形 follow を用いる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe witness insisted that he (   ) the suspect near the bridge at midnight, even though the police doubted him.", "had seen", ("see", "should see", "sees"), "ここでの insist は「〜すべきだと主張する」ではなく「（過去の事実として）〜したと強く言い張る」という意味なので、should + 原形ではなく通常の時制の一致（had seen）を用いる！"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nHe locked the garden gate securely lest the little dog (   ) out onto the busy road.", "should run", ("runs", "ran", "will run"), "lest S (should) + 動詞の原形 で「Sが〜しないように（〜するといけないから）」。否定語 not を入れない点に注意。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe spoke in a low voice for fear that she (   ) wake the sleeping baby.", "might", ("should not", "will", "did not"), "for fear (that) S (should / might) + 原形 で「Sが〜するといけないので」。lest と同様、否定語を入れない。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nI would rather you (   ) anyone about our plan until the contract is officially signed.", "didn't tell", ("don't tell", "not tell", "haven't told"), "would rather S + 過去形 で「Sが〜してくれればよいのだが（今の願望）」。否定は didn't + 原形。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nYou cannot praise the rescue volunteers (   ) highly for their bravery during the flood.", "too", ("so", "very", "enough"), "cannot ~ too highly で「いくら高く評価してもしすぎることはない（どんなに称賛しても足りない）」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nIt won't be long (   ) cherry blossoms start blooming all across the park.", "before", ("since", "after", "when"), "It won't be long before S + 現在形 で「まもなく〜するだろう」。before 節内は未来でも現在形。"),
        mc(u, 3, "次の英文の空所に入る最も適切な時制を選べ。\nIt was not long (   ) the newly opened café became the most popular spot in the neighborhood.", "before", ("since", "while", "until"), "It was not long before S + 過去形 で「まもなく〜した（ほどなくして〜となった）」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nWe (   ) the summit before sunset, if only the fog hadn't rolled in so suddenly.", "could have reached", ("can reach", "would reach", "must have reached"), "「もし霧が急に出なければ頂上に着けたのに（実際は着けなかった）」という過去の可能性・推量は could have + 過去分詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nYou (   ) better not have said that in front of the client—it sounded quite unprofessional.", "had", ("would", "should", "might"), "had better not have + 過去分詞 で「〜しないほうがよかったのに（してしまった）」。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語を選べ。\nShe (   ) be thinking of quitting her job, though she hasn't mentioned anything officially yet.", "may", ("must", "need", "dare"), "「（今まさに）仕事を辞めようと考えているのかもしれない」という現在の進行中の動作に対する推量（may be -ing）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWith all that noise in the street, I couldn't sleep; I might (   ) at the library all night.", "just as well have stayed", ("as well to stay", "well have stayed", "as well staying"), "might (just) as well have + 過去分詞 で「いっそのこと〜したほうがましだっただろう（過去の現実に対する諦め・比較）」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe teacher (   ) us a pop quiz every Friday morning when I was a freshman.", "would give", ("was used to give", "had better give", "used to giving"), "過去の反復的習慣（「毎週金曜によく小テストを出したものだ」）を表す would + 原形。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nI can't stand my roommate—he (   ) his dirty dishes in the kitchen sink for days!", "is always leaving", ("always left", "has always left to", "will always leaving"), "「いつも〜ばかりしている」という話者の苛立ち・非難を表すときは「be + always + -ing（現在進行形）」を用いる。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nOnce you (   ) all the required safety checks, you may start operating the machine.", "have completed", ("will complete", "will have completed", "had completed"), "時・条件の副詞節（Once 〜: いったん〜すれば）の中で「未来の完了」を表すときは will have p.p. ではなく現在完了形（have completed）を使う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe told us that World War II (   ) in 1945.", "ended", ("had ended", "ends", "has ended"), "「1945年に終わった」のような歴史的事実は、時制の一致を受けず常に過去形（ended）で表す（大過去 had ended にはしない）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe old man (   ) not cross the narrow suspension bridge alone, as it swayed in the wind.", "dared", ("needed", "ought", "used"), "「あえて〜する勇気がある」を表す助動詞 dare（疑問・否定文で助動詞扱い：dare not + 原形、過去形 dared not + 原形）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nIt is high time that the local government (   ) effective measures against plastic pollution.", "took", ("takes", "will take", "has taken"), "It is (high / about) time (that) S + 過去形（仮定法過去）で「もうとっくに〜してもよいころだ」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nGiven his thirty years of diplomatic experience, he (   ) know how to handle this delicate issue.", "ought to", ("ought", "had better to", "is able"), "「（経験から考えて）〜のはずだ・〜できるはずだ」という当然の推量を表す ought to + 動詞の原形。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHow (   ) you speak to your grandmother in such a disrespectful tone!", "dare", ("need", "ought", "must"), "How dare you + 動詞の原形! で「よくもまあ〜できるものだ（なんという図々しさだ）」という憤慨の慣用表現。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nIf you happen to see Ken at the seminar, tell him that I (   ) for his reply since Monday.", "have been waiting", ("waited", "am waiting", "will wait"), "since Monday（月曜日から現在までずっと）が伴うため、現在完了進行形 have been waiting が適切。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nBy the time the firefighters arrived at the scene, the blaze (   ) for nearly an hour.", "had been burning", ("has been burning", "was burning", "burned"), "過去のある時点（到着した時）まで「ずっと燃え続けていた」という継続の強調には過去完了進行形 had been burning を使う。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nIf you don't mind my saying so, you (   ) a little more polite when turning down her invitation.", "could have been", ("can be", "must have been", "needn't have been"), "「もう少し丁寧になれただろうに（実際は冷たかった）」という過去の可能性に対する指摘・批判は could have + 過去分詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nI cannot (   ) admire her determination to master three foreign languages before turning twenty.", "but", ("help to", "without", "except"), "cannot but + 動詞の原形（＝ cannot help -ing）で「〜せずにはいられない」。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThat painting (   ) be an original Picasso; the style and signature were only invented decades after his death.", "couldn't", ("mustn't", "shouldn't", "needn't"), "明確な根拠に基づく否定の推量（「ピカソの本物であるはずがない」）は cannot / couldn't を使う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWe didn't have a map, so we (   ) lost if a local resident hadn't guided us.", "would have got", ("will get", "had got", "got"), "過去の事実に反する帰結（「もし案内してくれなければ迷っていただろうに」）は would have + 過去分詞。"),
        mc(u, 3, "歴史的事実と時制の一致：次の4つの英文のうち、時制の用法が誤っているものを1つ選べ。", "My history teacher said that the Meiji Restoration had taken place in 1868.", ("My history teacher said that the Meiji Restoration took place in 1868.", "My physics teacher told us that the speed of light is constant in a vacuum.", "My friend said that she always drinks green tea after dinner."), "1868年の明治維新のような歴史的事実は、時制の一致を受けず常に過去形（took place）で表すため、had taken place とするのは誤り。"),
        mc(u, 3, "仮定法現在・助動詞の語法：次の4つの英文のうち、文法的に正しいものを1つ選べ。", "The committee recommended that the new policy be implemented immediately.", ("The committee recommended that the new policy is implemented immediately.", "You had better not to mention this mistake during the presentation.", "I haven't seen my cousin since he has graduated from college."), "recommend that S + (should) + 動詞の原形（受動態なので be implemented）は仮定法現在の正しい用法である。"),

        # --- 記述 (18問) ---
        wr(u, 3, "「議長はその委員会が予算案をただちに見直す（r で始まる動詞の原形1語）べきだと提案した」となるように、空所に適切な1語を入れよ。\nThe chairperson proposed that the committee (   ) the budget plan immediately.", "revise", "propose / suggest / demand などの that節内では、主語に関わらず (should) + 動詞の原形 を用いる。"),
        wr(u, 3, "「すべての乗客が離陸時にシートベルトを着用する（w で始まる動詞の原形1語）ことが不可欠である」となるように、空所に適切な1語を入れよ。\nIt is essential that every passenger (   ) a seatbelt during takeoff.", "wear", "It is essential / necessary / vital that S + (should) + 原形 の構文。主語が単数でも原形 wear となる。"),
        wr(u, 3, "「風邪をひかないように暖かいセーターを着ていきなさい」となるように、接続詞 l で始まる1語（否定語は含めない）を入れよ。\nWear a warm sweater (   ) you should catch a cold in the mountains.", "lest", "lest S (should) + 原形 で「Sが〜しないように」。lest 自体に否定の意味が含まれるため not は入れない。"),
        wr(u, 3, "「もうあなたが自分の将来の進路について真剣に考えるころだ」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nIt is high time that you (   ) seriously about your future career. [think]", "thought", "It is high time that S + 過去形 で「もう〜してもよいころだ」。think の過去形は thought。"),
        wr(u, 3, "「明日の今ごろは、私たちは沖縄の青い海の上を飛んでいるだろう」となるように、未来進行形の空所に英語2語を入れよ。\nThis time tomorrow, we (   ) flying over the blue ocean toward Okinawa.", "will be", "未来のある一時点に進行中の動作は未来進行形 will be + -ing で表す。"),
        wr(u, 3, "「アパートの中ではたばこを吸わないでほしいのですが」と控えめな願望を表すとき、would rather の後ろの空所に助動詞の過去形1語を入れよ。\nI would rather you (   ) not smoke inside the apartment.", "did", "would rather S + 過去形（否定は did not / didn't + 原形）で「Sに〜しないでほしい」。"),
        wr(u, 3, "「私の妹はいつも自分の鍵をどこに置いたか忘れてばかりいる（苛立ちを表す現在進行形）」となるように、空所に副詞1語を入れよ。\nMy younger sister is (   ) losing her house keys!", "always", "be always -ing（現在進行形 + always / constantly）で「いつも〜ばかりしている（非難・苛立ち）」を表す。"),
        wr(u, 3, "「あなたがその書類を提出し終わったらすぐに、次の段階に進みましょう」となるように、時を表す副詞節で完了を表す現在完了形の空所に2語を入れよ。\nOnce you (   ) the application form, we can move on to the next step. [submit]", "have submitted", "時・条件の副詞節（Once ~）の中で未来の完了を表すときは、will have p.p. ではなく現在完了形 have submitted を使う。"),
        wr(u, 3, "「彼女はその深紅の夕日の美しさに感嘆せずにはいられなかった」となるように、空所に英語1語（cannot help ではなく動詞の原形を続ける表現）を入れよ。\nShe could not (   ) marvel at the beauty of the crimson sunset.", "but", "cannot / could not but + 動詞の原形 で「〜せずにはいられない」。"),
        wr(u, 3, "「予定の変更を事前に私に知らせておいたほうがよかったのに（実際は知らせなかった）」となるように、空所に英語2語を入れよ。\nYou had (   ) informed me of the schedule change in advance.", "better have", "had better have + 過去分詞 で「〜しておいたほうがよかったのに」という過去に対する忠告・遺憾を表す。"),
        wr(u, 3, "「まもなく桜が咲き始めるだろう」となるように、It will not be long ~ の空所に接続詞1語を入れよ。\nIt will not be long (   ) the cherry trees begin to blossom.", "before", "It will not be long before S + 現在形 で「まもなく〜するだろう」。"),
        wr(u, 3, "「健康を害する恐れがあるので（しないように）、彼女は夜更かしを避けている」となるように、空所に英語2語を入れよ。\nShe avoids staying up late (   ) that it might harm her health.", "for fear", "for fear (that) S might/should + 原形 で「〜するといけないので」。"),
        wr(u, 3, "「よくもまあ私の机の上のノートを無断で読めたものだ！」と憤慨を表すため、空所に d で始まる助動詞1語を入れよ。\nHow (   ) you read my personal notebook without asking permission!", "dare", "How dare you + 原形! で「よくもまあ〜できるものだ」。"),
        wr(u, 3, "「1969年にアポロ11号が月面着陸したと先生が話していた」となるように、[ ] 内の動詞を歴史的事実として適切な形（1語）に直せ。\nOur teacher told us that Apollo 11 (   ) on the moon in 1969. [land]", "landed", "歴史的事実（1969年の月面着陸）は時制の一致を受けず、常に過去形 landed を用いる。"),
        wr(u, 3, "「その選手は昨日の試合で足首を痛めたはずがない。今朝ジョギングしていたのを見たから」となるように、空所に英語2語を入れよ。\nHe (   ) injured his ankle in yesterday's match; I saw him jogging this morning.", "cannot have", "「〜したはずがない（過去の否定推量）」は cannot have + 過去分詞（または couldn't have / can't have）。", ["couldn't have", "can't have"]),
        wr(u, 3, "「その目撃者は、犯人が白いバンに乗って逃げ去ったと強く言い張った」となるように、[ ] 内の動詞を適切な形（過去完了の2語）にして入れよ。\nThe witness insisted that the thief (   ) in a white van. [escape]", "had escaped", "ここでの insist は「（過去の事実を）言い張る」という意味なので、仮定法現在ではなく通常の時制の一致（had escaped）を用いる。"),
        wr(u, 3, "「彼はそのコンサートを聴きに行かなくてもよかった（実際に行かなかった）」となるように、不必要の過去を表す英語3語を入れよ。\nThe concert was canceled due to the typhoon, so we (   ) go there after all.", "didn't need to", "「〜する必要がなかった（そして実際にしなかった）」は didn't need to（または didn't have to）+ 原形。", ["did not need to", "didn't have to", "did not have to"]),
        wr(u, 3, "「そんな些細なことで腹を立てる必要はなかったのに（実際は怒ってしまった）」となるように、空所に英語2語を入れよ。\nYou (   ) got so angry over such a trivial misunderstanding.", "needn't have", "「〜する必要はなかったのに（実際にしてしまった）」は needn't have + 過去分詞。", ["need not have"]),

        # --- ○× (18問) ---
        tf(u, 3, "「The doctor recommended that the patient avoids fatty foods for a month.」は仮定法現在の正しい文である。", False, "recommend that ~ の節では（should）+ 動詞の原形を用いるため、avoids ではなく原形 avoid にしなければならない。"),
        tf(u, 3, "「It is vital that every citizen be aware of the importance of disaster prevention.」は文法的に正しい英文である。", True, "It is vital / essential / important that S + (should) + 動詞の原形 という仮定法現在の正しい語法である。"),
        tf(u, 3, "「He hurried to the station lest he should not miss the last express train.」は正しい英文である。", False, "lest 自体に「〜しないように」という否定の意味が含まれているため、should の後ろに not を入れてはならない（lest he should miss ~）。"),
        tf(u, 3, "「The witness insisted that he had seen the car leave the parking lot at 10 p.m.」は正しい時制の英文である。", True, "insist が「（過去の事実を）強く主張する」意味で使われるときは、仮定法現在ではなく通常の時制の一致（had seen）をとる。"),
        tf(u, 3, "「I would rather you don't open the window right now because of the pollen.」は正しい英文である。", False, "would rather S + 動詞 は仮定法の一種であり、現在の願望を表すときは過去形「didn't open」を使う。"),
        tf(u, 3, "「My neighbor is always complaining about the noise from the nearby highway.」は話者の苛立ちを表す正しい現在進行形である。", True, "always / constantly などを伴う現在進行形は「いつも〜ばかりしている」という非難や苛立ちの感情を表すことができる。"),
        tf(u, 3, "「Our teacher told us that World War I had broken out in 1914.」は歴史的事実の正しい表現である。", False, "1914年の第一次世界大戦勃発のような歴史的事実は、時制の一致を受けず常に過去形（broke out）で表す。"),
        tf(u, 3, "「We didn't need to buy extra tickets because our friends couldn't come.」は「買う必要がなかった（そして買わなかった）」という意味になる。", True, "didn't need to + 原形 は単に過去に必要がなかった（通常はしなかった）ことを表し、needn't have p.p. は「する必要がなかったのにした」を表す。"),
        tf(u, 3, "「When you will have finished reading this chapter, please hand in your summary.」は正しい英文である。", False, "時を表す副詞節（When ~）の中で「未来の完了」を表すときは will have p.p. ではなく現在完了形（have finished）を用いる。"),
        tf(u, 3, "「It will not be long before the new subway line opens to the public.」は「まもなく開通するだろう」を表す正しい文である。", True, "It won't be long before S + 現在形 で「まもなく〜するだろう」を表す正しい構文である。"),
        tf(u, 3, "「I cannot but admire the patience of the researchers who worked for twenty years.」は文法的に正しい英文である。", True, "cannot but + 動詞の原形（admire）で「〜せずにはいられない」を表す正しい表現である。"),
        tf(u, 3, "「She dared not to speak a single word in front of the strict judge.」は助動詞 dare の正しい使い方である。", False, "dare が助動詞として否定文（dared not / dare not）で使われるときは後ろに原形不定詞をとるため to は不要（dared not speak）。"),
        tf(u, 3, "「It is about time the city council starts repairing the damaged bridge.」は文法的に正しい英文である。", False, "It is (high / about) time (that) S + 過去形 の構文では、動詞は現在形 starts ではなく仮定法過去の過去形 started にする。"),
        tf(u, 3, "「He could have won the gold medal if he hadn't stumbled near the finish line.」は「金メダルを取れたはずなのに」を表す正しい文である。", True, "過去の事実に反する可能性の帰結には「could have + 過去分詞」を用いる。"),
        tf(u, 3, "「You ought to not ignore the advice given by your senior colleagues.」は正しい否定文である。", False, "ought to の否定形は「ought not to + 原形」の語順にしなければならない（not の位置は ought の直後）。"),
        tf(u, 3, "「They may well have missed the connecting flight due to the heavy fog.」は「乗り継ぎ便に乗り遅れたのも無理はない」を意味する。", True, "may well have + 過去分詞 で「〜したのももっともだ・おそらく〜しただろう」を表す正しい表現。"),
        tf(u, 3, "「She wrote down the phone number for fear that she shouldn't forget it.」は正しい英文である。", False, "for fear (that) S should ~ にはすでに「〜するといけないので」という否定の含意があるため、shouldn't ではなく肯定の should（または might）を使う。"),
        tf(u, 3, "「By the time the ambulance reached the clinic, the fever had already gone down.」は過去完了形の正しい使い方である。", True, "過去の基準時（救急車が着いた時）よりも前にすでに熱が下がっていた（完了・大過去）ことを表す正しい文である。"),
    ]
    return items


def _build_u3() -> list[dict]:
    """ronri_e1-u3（不定詞と動名詞）の問題199問（d1=67, d2=64, d3=68）を構築する。"""
    u = "ronri_e1-u3"
    items: list[dict] = [
        # === 難易度1: 67問 (選択32, 記述18, ○×17) ===
        # --- 選択 (32問) ---
        mc(u, 1, "空所に当てはまる最も適切な形を選べ。\nMy younger sister truly enjoys (   ) classical music on Sunday afternoons.", "listening to", ("to listen to", "listen to", "listened to"), "enjoy は目的語に動名詞（-ing）のみをとる動詞である（MEGAFEPS の代表）。to不定詞はとれない。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nAfter three hours of rehearsal, the orchestra finally finished (   ) the symphony.", "practicing", ("to practice", "practice", "practiced"), "finish は動名詞のみを目的語にとる動詞のため、practicing を選ぶ。"),
        mc(u, 1, "文法的に正しい文にするため、空所に入る最も適切な形を選べ。\nOur class decided (   ) a small vegetable garden behind the science building.", "to create", ("creating", "create", "created"), "decide は目的語に to不定詞のみをとる動詞である（decide to V）。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nKen promised (   ) his grandmother every weekend during the summer vacation.", "to visit", ("visiting", "visit", "visited"), "promise は後ろに to不定詞のみを目的語としてとる動詞である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nI have nothing cold (   ) in the refrigerator, so let's stop by a convenience store.", "to drink", ("drinking", "drink", "drank"), "「飲むための冷たいもの」という不定詞の形容詞的用法（代名詞 + 形容詞 + to V の語順）。"),
        mc(u, 1, "空所に入る最も適切な前置詞を選べ。\nIt is very thoughtful (   ) you to bring warm soup for your sick neighbor.", "of", ("for", "to", "with"), "thoughtful / kind / polite / careless など「人の性質」を表す形容詞が来るとき、不定詞の意味上の主語は of + 人 で表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な前置詞を選べ。\nIt is quite difficult (   ) beginners to master all the kanji characters in one year.", "for", ("of", "to", "with"), "difficult / easy / important / necessary など客観的性質を表す形容詞の後ろでは、意味上の主語に for + 人 を使う。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nPlease give me a sharp pencil to write (   ) during the sketching session.", "with", ("on", "in", "by"), "名詞 a sharp pencil を修飾する不定詞の形容詞的用法。write with a pencil の前置詞 with が後ろに残る。"),
        mc(u, 1, "次の英文の空所に入る最も適切な前置詞を選べ。\nCould you recommend a quiet café to study (   ) near the central library?", "in", ("with", "on", "to"), "study in a café の関係が成り立つため、不定詞の後ろに前置詞 in（または at）を残す。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な語を選べ。\nThe coffee was (   ) hot to drink right away, so I waited five minutes.", "too", ("so", "very", "enough"), "too + 形容詞 + to V で「あまりに〜すぎて…できない」という否定の意味を表す。"),
        mc(u, 1, "空所に入る最も適切な語順を選べ。\nIs this wooden shelf (   ) to hold twenty heavy encyclopedias?", "strong enough", ("enough strong", "too strong", "so strong"), "形容詞・副詞を修飾する enough は「形容詞/副詞 + enough + to V」のように後ろに置く。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nMy parents plan (   ) to Hokkaido by ferry during the Golden Week holidays.", "to travel", ("traveling", "travel", "traveled"), "plan（〜する計画を立てる）は目的語に to不定詞をとる動詞である。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nWould you mind (   ) the music down a little while I make a phone call?", "turning", ("to turn", "turn", "turned"), "mind（〜するのを気にする・嫌がる）は動名詞のみを目的語にとる動詞である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nHe gave up (   ) the marathon because of a sudden pain in his left knee.", "running", ("to run", "run", "ran"), "give up（〜するのを諦める）の後ろには動名詞（-ing）を置く。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nThank you very much for (   ) such useful reference books to our study group.", "lending", ("lend", "to lend", "lent"), "前置詞 for の後ろには動詞の原形や to不定詞は置けず、動名詞（lending）を置く。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nShe left the house without (   ) goodbye to anyone because she was in a hurry.", "saying", ("say", "to say", "said"), "without -ing で「〜せずに」。前置詞 without の目的語なので動名詞 saying が正しい。"),
        mc(u, 1, "文脈に合うように、空所に入る最も適切な形を選べ。\nI am looking forward to (   ) all my classmates again at the summer reunion.", "seeing", ("see", "saw", "seen"), "look forward to -ing で「〜するのを楽しみに待つ」。ここでの to は前置詞なので動名詞をとる。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nHe told me not (   ) my wet umbrella near the electrical outlets.", "to put", ("putting", "put", "puts"), "不定詞の否定形は「not + to + 動詞の原形」の語順になる（tell O not to V）。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI don't know (   ) to use this new espresso machine properly.", "how", ("what", "which", "who"), "「疑問詞 + to V」の用法で、「どのように使うべきか（使い方）」は how to use で表す。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nCan you advise me (   ) to buy for my host family as a souvenir from Japan?", "what", ("how", "when", "where"), "他動詞 buy の目的語が欠けているため、名詞の働きをする疑問詞 what（what to buy: 何を買うべきか）が適切。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nHow about (   ) a picnic by the riverside if the weather stays mild?", "having", ("to have", "have", "had"), "How about -ing? で「〜してはどうですか」。前置詞 about の後ろなので動名詞を使う。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nI feel like (   ) a warm bowl of ramen after walking in the chilly wind.", "eating", ("to eat", "eat", "ate"), "feel like -ing で「〜したい気分である」。like は前置詞なので動名詞が続く。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nThis historical documentary is well worth (   ) before you write your term paper.", "watching", ("to watch", "watch", "watched"), "be worth -ing で「〜する価値がある」。受動的な意味でも動名詞の能動形（watching）を用いる。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nThe clever student avoided (   ) a direct answer to the reporter's tricky question.", "giving", ("to give", "give", "gave"), "avoid（〜を避ける）は動名詞のみを目的語にとる代表的な動詞である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nLet's keep (   ) until the volunteer team finishes cleaning the entire beach.", "working", ("to work", "work", "worked"), "keep -ing で「〜し続ける」。目的語には動名詞のみをとる。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nShe hopes (   ) an environmental architect after graduating from university.", "to become", ("becoming", "become", "became"), "hope（〜することを望む）は目的語に to不定詞のみをとる動詞である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nThe bakery opens at six in the morning (   ) fresh croissants for commuters.", "to bake", ("baking", "bake", "baked"), "「通勤客のために焼くために」という目的を表す不定詞の副詞的用法（to bake）。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nWe were very happy (   ) that our school choir won the regional gold medal.", "to hear", ("hearing", "hear", "heard"), "感情を表す形容詞（happy / glad / surprised など）の後ろに to不定詞を置いて感情の原因を表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nYou must be careful (   ) your passport while traveling through crowded airports.", "not to lose", ("to not lose", "not losing", "don't lose"), "be careful not to V で「〜しないように気をつける」。否定語 not は to の直前に置く。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nMy grandfather stopped (   ) twenty years ago for the sake of his health.", "smoking", ("to smoke", "smoke", "smoked"), "stop -ing で「〜するのをやめる（喫煙をやめた）」。stop to V は「〜するために立ち止まる」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nOn our way home, we stopped (   ) some fresh fruit at the roadside stand.", "to buy", ("buying", "buy", "bought"), "「新鮮な果物を買うために（途中で）立ち止まった」という意味なので、目的を表す不定詞 to buy が適切。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\n(   ) a foreign language fluently requires daily listening and speaking practice.", "Mastering", ("Master", "Mastered", "To mastered"), "文の主語の位置に置けるのは動名詞（Mastering）または to不定詞（To master）。動詞の原形は主語になれない。"),

        # --- 記述 (18問) ---
        wr(u, 1, "「私たちが英語の新聞を定期的に読むことは役に立つ」となるように、空所に不定詞の意味上の主語を表す前置詞1語を入れよ。\nIt is useful (   ) us to read English newspapers regularly.", "for", "useful のように客観的な評価を表す形容詞が来るときは for + 人 + to V を用いる。"),
        wr(u, 1, "「席を譲ってくださるとは、あなたはとても親切ですね」となるように、空所に不定詞の意味上の主語を表す前置詞1語を入れよ。\nIt was very kind (   ) you to offer your seat to the elderly passenger.", "of", "kind（親切な）のように人の性格・性質を表す形容詞の後ろでは、意味上の主語に of + 人 を置く。"),
        wr(u, 1, "「彼女は新しいカメラの使い方が分からなかった」となるように、空所に疑問詞1語を入れよ。\nShe did not know (   ) to operate the new digital camera.", "how", "how to V で「〜の仕方・どうやって〜すべきか」を表す。"),
        wr(u, 1, "「私はこの夏、祖母の家に滞在することを楽しみにしている」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nI am looking forward to (   ) at my grandmother's house this summer. [stay]", "staying", "look forward to の to は前置詞なので、後ろには動名詞 staying を置く。"),
        wr(u, 1, "「窓を開けてもよろしいでしょうか（気にされますか）」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nWould you mind (   ) the classroom window a little? [open]", "opening", "mind は動名詞のみを目的語にとる動詞のため opening とする。"),
        wr(u, 1, "「私たちは明日、植物園へ遠足に行くことに決めた」となるように、空所に英語2語を入れよ。\nWe decided (   ) to the botanical garden on a field trip tomorrow.", "to go", "decide は後ろに to不定詞のみをとる動詞である（decided to go）。"),
        wr(u, 1, "「その箱は重すぎて、私一人では持ち上げられなかった」となるように、空所に副詞1語を入れよ。\nThe wooden box was (   ) heavy for me to lift by myself.", "too", "too + 形容詞 + (for A) + to V で「Aにとって〜すぎて…できない」を表す。"),
        wr(u, 1, "「彼は一人で海外旅行ができるほど十分に大人（年上）だ」となるように、空所に副詞1語を入れよ。\nHe is old (   ) to travel abroad by himself.", "enough", "形容詞 + enough + to V で「〜するのに十分…である」。"),
        wr(u, 1, "「座るための椅子を持ってきていただけますか」となるように、空所に前置詞1語を入れよ。\nCould you bring me a comfortable chair to sit (   )?", "on", "sit on a chair の関係があるため、不定詞の後ろに前置詞 on（または in）が必要。", ["in"]),
        wr(u, 1, "「朝食を食べずに学校へ行くのは健康によくない」となるように、空所に前置詞1語を入れよ。\nGoing to school (   ) eating breakfast is not good for your health.", "without", "without -ing で「〜せずに・〜しないで」を表す。"),
        wr(u, 1, "「私の兄はギターを弾くことを楽しんでいる」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nMy older brother enjoys (   ) the acoustic guitar in his free time. [play]", "playing", "enjoy は動名詞のみを目的語にとる動詞なので playing。"),
        wr(u, 1, "「この古い寺は一度訪れる価値がある」となるように、空所に形容詞 w で始まる1語を入れよ。\nThis historic temple in Nara is well (   ) visiting at least once.", "worth", "be worth -ing で「〜する価値がある」。"),
        wr(u, 1, "「彼女は夜遅くまで働くのをやめた」となるように、[ ] 内の動詞を動名詞にして1語入れよ。\nShe stopped (   ) late at night after changing her job. [work]", "working", "stop -ing で「〜するのをやめる」。"),
        wr(u, 1, "「先生は私たちに試験中にカンニングをしないように注意した」となるように、不定詞の否定の空所に英語2語を入れよ。\nThe teacher warned us (   ) talk during the exam.", "not to", "不定詞の否定形は not to + 原形（warn O not to V）。"),
        wr(u, 1, "「何か温かい飲み物をいただけますか（飲むための何か）」となるように、空所に英語2語を入れよ。\nCould I have something warm (   ), please?", "to drink", "something + 形容詞 + to不定詞（to drink）の語順になる。"),
        wr(u, 1, "「彼女は傘を持たずに外出した」ではなく「彼は宿題を終えた後、テレビを見始めた」と同じ動名詞の表現：「宿題を終えた（完了した）」（[ ] 内の動詞を適切な形にせよ）。\nHave you finished (   ) your chemistry report yet? [write]", "writing", "finish は動名詞のみを目的語にとる動詞なので writing（e を取る）。"),
        wr(u, 1, "「駅へ行く道を教えていただけますか（どこへ行くべきか／どちらへ曲がるべきか）」のように、「いつ出発すべきか」を尋ねる間接疑問風不定詞の空所に疑問詞1語を入れよ。\nHave they decided (   ) to leave for the airport tomorrow?", "when", "when to V で「いつ〜すべきか」を表す。"),
        wr(u, 1, "「音楽を聴くことは、試験勉強の後のストレス解消に役立つ」となるように、[ ] 内の動詞を動名詞にして1語入れよ。\n(   ) to relaxing music helps reduce stress after studying for exams. [listen]", "Listening", "文の主語の位置にあるため動名詞 Listening（文頭なので大文字）にする。"),

        # --- ○× (17問) ---
        tf(u, 1, "「I enjoy to play tennis with my friends every Saturday.」は正しい英文である。", False, "enjoy は目的語に to不定詞ではなく動名詞のみをとる動詞のため、「enjoy playing tennis」とするのが正しい。"),
        tf(u, 1, "「It is very careless for you to leave your umbrella on the train again.」は正しい英文である。", False, "careless（不注意な）のように人の性質を表す形容詞が補語になるときは、意味上の主語には for ではなく of を用いる（careless of you）。"),
        tf(u, 1, "「I am looking forward to seeing you at the welcome ceremony next month.」は文法的に正しい英文である。", True, "look forward to ~ の to は前置詞であるため、後ろに動名詞 seeing を置くのが正しい。"),
        tf(u, 1, "「He is enough tall to reach the top shelf without using a chair.」は正しい語順の英文である。", False, "形容詞を修飾する副詞 enough は形容詞の後ろに置く決まりがあるため、「tall enough to reach」とするのが正しい。"),
        tf(u, 1, "「My father gave up to smoke three years ago.」は「父は3年前に喫煙をやめた」を表す正しい英文である。", False, "give up（諦める・やめる）の後ろには前置詞 up に続けて動名詞（smoking）を置かなければならない。"),
        tf(u, 1, "「This textbook is too difficult for elementary school students to read.」は正しい語順・意味の英文である。", True, "too + 形容詞 + for A + to V で「Aにとって〜すぎて…できない」を表す正しい構文である。"),
        tf(u, 1, "「She left the conference room without to say anything to the manager.」は文法的に正しい英文である。", False, "前置詞 without の後ろに to不定詞は置けない。動名詞を用いて「without saying anything」とする。"),
        tf(u, 1, "「I have no pen to write with, so could you lend me yours?」は正しい不定詞の形容詞的用法である。", True, "write with a pen（ペンで書く）の関係があるため、不定詞の最後に前置詞 with を残すのが正しい。"),
        tf(u, 1, "「We stopped to talk when the principal entered the auditorium.」は「校長が入ってきたとき、私たちは話すのをやめた」を表す。", False, "「〜するのをやめる」は stop talking。stop to talk は「話すために立ち止まる」という意味になる。"),
        tf(u, 1, "「This museum is well worth visiting if you are interested in modern sculpture.」は正しい英文である。", True, "be worth -ing で「〜する価値がある」を表す正しい表現である。"),
        tf(u, 1, "「My mother told me to not forget to lock the front door before leaving.」は否定の不定詞の正しい語順である。", False, "不定詞の否定では原則として not を to の前に置き、「told me not to forget」とする。"),
        tf(u, 1, "「Thank you for inviting me to your sister's graduation concert.」は動名詞を用いた正しい英文である。", True, "前置詞 for の目的語として動名詞 inviting を用いている正しい文である。"),
        tf(u, 1, "「I decided not attending the extra workshop this afternoon.」は文法的に正しい英文である。", False, "decide は目的語に to不定詞のみをとる動詞であるため、「decided not to attend」とする必要がある。"),
        tf(u, 1, "「How about taking a walk along the river after dinner?」は提案を表す正しい英文である。", True, "How about -ing? で「〜してはどうですか」を表す正しい表現である。"),
        tf(u, 1, "「Please tell me what to do next if the printer stops working.」は正しい疑問詞 + 不定詞の文である。", True, "what to do（何をすべきか）は名詞句として tell me の直接目的語になる正しい用法である。"),
        tf(u, 1, "「I feel like to drink a cold glass of orange juice right now.」は文法的に正しい英文である。", False, "feel like の like は前置詞なので、後ろには動名詞 drinking を置かなければならない。"),
        tf(u, 1, "「Smoking in public indoor areas is strictly prohibited in this city.」のように、動名詞を文の主語にすることができる。", True, "動名詞（Smoking ...）は名詞と同じ働きをするため、文の主語として用いることができる。"),

        # === 難易度2: 64問 (選択30, 記述17, ○×17) ===
        # --- 選択 (30問) ---
        mc(u, 2, "文脈に合うように、空所に入る最も適切な形を選べ。\nPlease remember (   ) the gas stove off before you go to bed tonight.", "to turn", ("turning", "turn", "turned"), "remember to V は「（これから）〜することを忘れないでいる・覚えておく」、remember -ing は「（過去に）〜したことを覚えている」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nI clearly remember (   ) that famous actor at a café in Kyoto five years ago.", "seeing", ("to see", "see", "saw"), "「5年前に会ったのを覚えている」という過去の記憶を表すため、remember -ing（seeing）を用いる。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nI regret (   ) you that your application for the scholarship has not been accepted.", "to inform", ("informing", "inform", "informed"), "regret to say / tell / inform は「残念ながら（これから）〜とお知らせする」、regret -ing は「（過去に）〜したことを後悔する」。"),
        mc(u, 2, "文意に合うように、空所に入る最も適切な形を選べ。\nShe deeply regrets (   ) out of university without talking to her parents first.", "dropping", ("to drop", "drop", "dropped"), "「大学を中退したことを後悔している」という過去の行為への後悔には regret -ing（dropping）を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nIf the printer keeps jamming, try (   ) the power cable and restarting it.", "unplugging", ("to unplug", "unplug", "unplugged"), "try -ing は「試しに〜してみる」、try to V は「〜しようと努力する」。解決策を試す文脈なので unplugging。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nThe old wooden fence around the garden needs (   ) before the typhoon season arrives.", "repairing", ("to repair", "repair", "repaired to"), "need / want / require + -ing は「〜される必要がある（＝ to be + 過去分詞）」という受動の意味を表す。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nIt is no use (   ) over spilt milk; let's focus on how to solve the problem now.", "crying", ("to cry", "cry", "cried"), "It is no use -ing で「〜しても無駄だ」という動名詞の慣用表現。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThere is no (   ) what the weather will be like in the high mountains next week.", "telling", ("to tell", "tell", "told"), "There is no -ing（特に There is no telling / knowing ~）で「〜することはできない（〜を知る由もない）」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nThe young writer is proud of (   ) three bestselling novels before turning thirty.", "having written", ("writing to", "write", "be writing"), "「30歳になる前に（以前に）書いたことを誇りに思っている」と主節の動詞 is より前の時を表すため、完了動名詞 having + 過去分詞 を使う。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nThe famous violinist seems (   ) very hard when she was a conservatory student.", "to have practiced", ("to practice", "practicing to", "have practiced"), "「（現在〜のように見える）より前に（学生時代に）猛練習したようだ」を表すため、完了不定詞 to have + 過去分詞 を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nNobody likes (   ) at in public when they make a minor pronunciation mistake.", "being laughed", ("laughing", "to laugh", "be laughed"), "「みんなの前で笑われること（受動）」を嫌うため、動名詞の受動態 being + 過去分詞（being laughed at）を使う。"),
        mc(u, 2, "文脈に合うように、空所に入る最も適切な形を選べ。\nThe shy kitten ran behind the curtain to avoid (   ) by the noisy guests.", "being seen", ("seeing", "to see", "to be seen"), "avoid の後ろは動名詞のみ。さらに「見られるのを避ける」と受動の意味なので being seen を選ぶ。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nDo you object to (   ) the meeting from Tuesday morning to Wednesday afternoon?", "moving", ("move", "moved", "be move"), "object to -ing で「〜することに反対する」。to は前置詞のため後ろに動名詞 moving を置く。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nShe devoted all her energy to (   ) endangered sea turtles along the southern coast.", "protecting", ("protect", "protected", "be protect"), "devote A to -ing で「Aを〜することに捧げる」。ここでの to も前置詞なので動名詞をとる。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nI had great difficulty (   ) a quiet apartment near the university campus.", "finding", ("to find", "find", "found"), "have difficulty / trouble (in) -ing で「〜するのに苦労する・困難を覚える」。to不定詞ではなく動名詞を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nHe spent nearly three hours (   ) the complicated grammar rules for the class.", "explaining", ("to explain", "explain", "explained"), "spend + 時間/お金 + (in) -ing で「〜するのに時間/お金を費やす」。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nOn (   ) at the village square, the travelers were warmly welcomed by the residents.", "arriving", ("arrive", "to arrive", "arrived"), "On -ing（＝ As soon as S + V）で「〜するとすぐに」。前置詞 On の後ろなので動名詞をとる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な前置詞を選べ。\n(   ) hearing the encouraging news, everyone in the office cheered with joy.", "On", ("In", "By", "To"), "On -ing で「〜するとすぐに・〜するやいなや」。In -ing は「〜するとき・〜する際」。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nHis grandmother lived (   ) ninety-five and remained sharp and cheerful until the end.", "to be", ("being", "for being", "be"), "「（生き続けた結果）95歳まで生きた」という結果を表す不定詞の副詞的用法（live to be + 年齢）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nI hurried to the harbor, only (   ) that the last ferry had already departed.", "to find", ("finding", "found", "find"), "only to V で「〜したが結局（残念なことに）…しただけだった」という結果を表す不定詞の慣用用法。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nThe principal is to (   ) an important announcement at the assembly tomorrow morning.", "make", ("making", "made", "makes"), "be + to不定詞（be to 用法）の「予定（〜することになっている）」を表すため、動詞の原形 make を置く。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nTo (   ) the truth, I wasn't fully prepared for the unexpected oral interview.", "tell", ("say", "speak", "talk"), "独立不定詞の慣用表現 To tell the truth（実を言うと・本当のことを言うと）。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThe flight was delayed by fog, and (   ), my suitcase was sent to the wrong city.", "to make matters worse", ("to begin with", "so to speak", "strange to say"), "独立不定詞 to make matters worse で「さらに悪いことには」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nWe must leave now (   ) miss the beginning of the graduation ceremony.", "so as not to", ("in order to not", "so as to not", "not in order to"), "「〜しないように（目的の否定）」は so as not to + 原形 または in order not to + 原形。not は to の直前。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nWhen it comes to (   ) traditional dishes, nobody in town can beat my aunt.", "cooking", ("cook", "cooked", "be cook"), "when it comes to -ing で「〜ということになると・〜に関しては」。to は前置詞なので動名詞をとる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nDo you mind (   ) the air conditioner up a couple of degrees?", "my turning", ("me to turn", "I turn", "to turning"), "動名詞の意味上の主語には所有格（my）または目的格（me）を用いる（mind my turning ~）。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nHe denied (   ) any confidential files from the company's database.", "having taken", ("to take", "take", "took"), "deny（〜したことを否定する）は動名詞（または完了動名詞 having p.p.）のみを目的語にとる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な形を選べ。\nI expected the committee (   ) the final decision by the end of the week.", "to announce", ("announcing", "announce", "announced"), "expect + O + to不定詞 で「Oが〜することを期待する・予想する」。"),
        mc(u, 2, "空所に入る最も適切な形を選べ。\nThe patient seems to (   ) carefully by the medical staff around the clock.", "be looked after", ("look after", "looking after", "have looked after"), "主語 The patient は「世話をされる」側なので、不定詞の受動態（to be + 過去分詞）を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nYou had better avoid (   ) in heavy traffic if you aren't familiar with city roads.", "driving", ("to drive", "drive", "drove"), "avoid の目的語には動名詞のみが来る（avoid driving）。"),

        # --- 記述 (17問) ---
        wr(u, 2, "「こぼれたミルクを嘆いても無駄だ（覆水盆に返らず）」となるように、空所に u で始まる名詞1語を入れよ。\nIt is no (   ) crying over spilt milk.", "use", "It is no use -ing で「〜しても無駄だ」。"),
        wr(u, 2, "「明日の朝、郵便物を出すのを忘れないでね」となるように、空所に英語2語を入れよ。\nPlease remember (   ) that urgent letter tomorrow morning. [mail]", "to mail", "「（これから）〜するのを忘れないで覚えている」は remember + to不定詞（to mail）。", ["to post", "to send"]),
        wr(u, 2, "「私は子どものころ、祖母と一緒にパンを焼いたのを覚えている」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nI remember (   ) bread with my grandmother when I was a child. [bake]", "baking", "「（過去に）〜したことを覚えている」は remember + 動名詞（baking）。"),
        wr(u, 2, "「彼は一生懸命に駅へ走ったが、結局最終電車に乗り遅れただけだった」となるように、空所に英語1語を入れよ。\nHe ran all the way to the station, (   ) to miss the last train.", "only", "only to V で「〜したが結局（残念なことに）…しただけだった」という結果を表す。"),
        wr(u, 2, "「この庭の芝生は今週末に刈られる必要がある」となるように、[ ] 内の動詞を動名詞（1語）にして入れよ。\nThe grass in this front yard needs (   ) this weekend. [cut]", "cutting", "need + -ing（cutting）で「〜される必要がある（= to be cut）」という受動の意味を表す。"),
        wr(u, 2, "「彼は会議に遅れたことを恥ずかしく思っている（より前の出来事）」となるように、完了動名詞の空所に英語2語を入れよ。\nHe is ashamed of (   ) late for the morning meeting yesterday.", "having been", "主節（is ashamed）より前の過去の事柄を表すには完了動名詞 having + 過去分詞（having been）を用いる。"),
        wr(u, 2, "「実を言うと、私はまだその長い小説を読み終えていません」となるように、空所に英語4語を入れよ。\n(   ), I haven't finished reading that long novel yet.", "To tell the truth", "独立不定詞 To tell the truth（実を言うと）を用いる。", ["To be honest"]),
        wr(u, 2, "「言うまでもなく、十分な睡眠は健康を維持するために不可欠だ」となるように、空所に英語2語を入れよ。\n(   ) say, getting enough sleep is essential for staying healthy.", "Needless to", "Needless to say（言うまでもなく）の独立不定詞表現。"),
        wr(u, 2, "「私はその狭い路地にある静かなレストランを見つけるのにかなり苦労した」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nI had a lot of trouble (   ) the quiet restaurant in that narrow alley. [find]", "finding", "have trouble (in) -ing で「〜するのに苦労する」。"),
        wr(u, 2, "「次に大きな地震がいつ起きるかについては、知る由もない」となるように、空所に t で始まる動名詞1語を入れよ。\nThere is no (   ) when the next major earthquake will strike.", "telling", "There is no telling ~（または knowing）で「〜を知ることはできない」。", ["knowing"]),
        wr(u, 2, "「彼はクラスメートに笑われるのを恐れていた」となるように、空所に英語1語を入れよ。\nHe was afraid of (   ) laughed at by his classmates.", "being", "前置詞 of の後ろは動名詞。さらに「笑われる」という受動なので being を補う。"),
        wr(u, 2, "「彼女はテストに落ちないように一生懸命勉強した」となるように、so as の後ろの空所に英語2語を入れよ。\nShe studied hard so as (   ) fail the entrance examination.", "not to", "so as not to + 動詞の原形 で「〜しないように」。"),
        wr(u, 2, "「その突然のニュースを聞くやいなや、彼女は病院へ駆けつけた」となるように、空所に前置詞1語を入れよ。\n(   ) hearing the sudden news, she rushed straight to the hospital.", "On", "On -ing で「〜するとすぐに・〜するやいなや」。", ["Upon"]),
        wr(u, 2, "「料理の話になると、母にかなう人は誰もいない」となるように、空所に動名詞の直前の前置詞1語を入れよ。\nWhen it comes (   ) baking apple pies, nobody can beat my mother.", "to", "when it comes to -ing で「〜ということになると」。ここでの to は前置詞。"),
        wr(u, 2, "「私は週末に3時間かけて部屋の片付けをした」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nI spent three hours (   ) my messy study room on Sunday. [clean]", "cleaning", "spend + 時間 + (in) -ing で「〜するのに時間を費やす」。"),
        wr(u, 2, "「彼は10年前にその古い時計を壊したことを否定した」となるように、deny の後ろに [ ] 内の動詞を動名詞にして1語入れよ。\nHe denied (   ) the antique clock by accident. [break]", "breaking", "deny は動名詞（breaking / having broken）を目的語にとる。", ["having broken"]),
        wr(u, 2, "「私が窓を開けてもかまいませんか」となるように、意味上の主語（所有格）を含む空所に英語2語を入れよ。\nWould you mind (   ) the window for a little fresh air? [open]", "my opening", "動名詞の意味上の主語を置いた表現 mind my (または me) opening ~。", ["me opening"]),

        # --- ○× (17問) ---
        tf(u, 2, "「I regret to tell you that the flight has been canceled.」は「残念ながら〜とお知らせします」という意味の正しい英文である。", True, "regret to tell / inform / say で「残念ながら（これから）〜と伝える」を表す正しい表現である。"),
        tf(u, 2, "「This old bicycle needs to repair before we ride it down the hill.」は正しい英文である。", False, "自転車は「修理される」側なので、「needs repairing」または「needs to be repaired」としなければならない。"),
        tf(u, 2, "「It is no use to complain about the result after the game is over.」は「文句を言っても無駄だ」を表す正しい文である。", False, "「〜しても無駄だ」は「It is no use -ing（complaining）」であり、to不定詞は原則用いない。"),
        tf(u, 2, "「She seems to have lived in Paris when she was a child.」は「子どものころパリに住んでいたようだ」を表す正しい文である。", True, "主節の現在（seems）よりも前の過去のことを表すため、完了不定詞 to have + 過去分詞（to have lived）を使うのが正しい。"),
        tf(u, 2, "「Many local residents objected to build a large shopping mall near the park.」は正しい英文である。", False, "object to の to は前置詞であるため、後ろには動名詞 building を置かなければならない。"),
        tf(u, 2, "「He hurried to the airport, only to find that his flight had left.」は結果を表す不定詞の正しい使い方である。", True, "only to V で「〜したが、結局（残念なことに）…しただけだった」を表す正しい構文である。"),
        tf(u, 2, "「We had a lot of difficulty to locate the hidden entrance to the cave.」は文法的に正しい英文である。", False, "have difficulty (in) -ing を使うため、to locate ではなく動名詞 locating にしなければならない。"),
        tf(u, 2, "「Nobody enjoys being treated like a child at the workplace.」は動名詞の受動態を用いた正しい英文である。", True, "enjoy の後ろは動名詞が必要で、「扱われる（受動）」を表すため being treated とするのが正しい。"),
        tf(u, 2, "「She went to the library in order to not be disturbed by the street noise.」は正しい語順である。", False, "不定詞の否定は to の直前に not を置くため、「in order not to be disturbed」の語順にしなければならない。"),
        tf(u, 2, "「Remember locking the back door before you leave the house tomorrow morning.」は「明朝出る前に施錠するのを忘れないで」を表す。", False, "これから先のことについて「〜するのを覚えている・忘れないでいる」を表すときは remember to lock を使う。locking は過去の記憶。"),
        tf(u, 2, "「When it comes to solving complex math puzzles, Ken is the fastest in our class.」は正しい英文である。", True, "when it comes to -ing（〜ということになると）は to が前置詞なので動名詞 solving を続けるのが正しい。"),
        tf(u, 2, "「There is no knowing how long the mountain road will remain closed.」は「いつまで閉鎖されるか知る由もない」を表す正しい表現である。", True, "There is no -ing（knowing / telling）で「〜することはできない」を表す慣用表現として正しい。"),
        tf(u, 2, "「Do you mind me to borrow your laptop for ten minutes?」は文法的に正しい英文である。", False, "mind の目的語は動名詞であり、意味上の主語を置いても「mind my / me borrowing」としなければならない。"),
        tf(u, 2, "「He spent the whole afternoon to repair his broken wooden desk.」は正しい英文である。", False, "spend + 時間 + (in) -ing をとるため、to repair ではなく動名詞 repairing にする。"),
        tf(u, 2, "「Upon arriving at the hotel, we immediately checked in and rested.」は「ホテルに着くとすぐに」を表す正しい文である。", True, "On / Upon -ing で「〜するとすぐに」を表す正しい表現である。"),
        tf(u, 2, "「She devoted her entire life to help orphaned animals in the countryside.」は正しい英文である。", False, "devote A to B の to は前置詞であるため、原形 help ではなく動名詞 helping を用いる。"),
        tf(u, 2, "「The young athlete is proud of having won two gold medals at last year's games.」は完了動名詞の正しい使い方である。", True, "主節の現在（is proud of）より前の過去の出来事を表すため、完了動名詞 having won を使うのが正しい。"),

        # === 難易度3: 68問 (選択32, 記述18, ○×18) ===
        # --- 選択 (32問) ---
        mc(u, 3, "空所に当てはまる最も適切な形を選べ。\nShe apologized for (   ) to respond to the client's urgent message on time.", "having failed", ("to fail", "fail", "to have failed"), "前置詞 for の後ろは動名詞が必要。また謝罪している時点より前の出来事なので完了動名詞 having failed（または failing）が適切。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nHis carelessness while driving came close to (   ) a serious traffic accident.", "causing", ("cause", "to cause", "caused"), "come close to -ing で「あやうく〜するところだった」。ここでの to は前置詞なので動名詞 causing をとる。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語を選べ。\nI am (   ) to accept the job offer, though the salary is slightly lower than expected.", "inclined", ("used", "devoted", "accustomed"), "be inclined to V（〜する気がある・〜しがちだ）は to不定詞をとる表現。used / devoted / accustomed は前置詞 to + -ing。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nIf we are (   ) achieve carbon neutrality by 2050, every sector must cooperate.", "to", ("about", "going", "supposed to"), "条件節の If S be to V で「もし〜するつもりなら／〜しようとするなら（意図・目的の be to 用法）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nThe ancient manuscript is believed (   ) by a traveling monk in the twelfth century.", "to have been copied", ("to be copied", "copying", "having been copied"), "「現在〜と信じられている」のに対し「12世紀に（過去に）写本された（受動）」を表すため、完了受動不定詞 to have been + 過去分詞 を使う。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nHe went to the concert with a view to (   ) the world-famous cellist perform live.", "hearing", ("hear", "heard", "have heard"), "with a view to -ing で「〜する目的で」。to は前置詞のため動名詞 hearing をとる。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\n(   ) goes without saying that regular physical exercise improves mental well-being.", "It", ("That", "There", "What"), "It goes without saying that ~ で「〜は言うまでもない」。形式主語には It を用いる。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nShe wanted to join the expedition, but her parents wouldn't hear of her (   ) alone.", "going", ("to go", "go", "went"), "hear of + A（意味上の主語）+ -ing で「Aが〜するのを聞き入れる（否定文で：決して許さない）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nWhy didn't you join our hiking trip? — I wanted (   ), but I caught a sudden fever.", "to", ("so", "it", "to do"), "前に出た動詞句（join your hiking trip）の繰り返しを避けて不定詞の to だけを残す「代不定詞」の用法。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nHe is the last person (   ) a rumor about his colleagues behind their backs.", "to spread", ("spreading", "spread", "who spreading"), "the last person / man to V で「最も〜しそうにない人（決して〜しない人）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe complicated tax rules are very difficult (   ) without professional guidance.", "to understand", ("to be understood", "understanding", "understand"), "主語が「理解される」対象であっても、easy / difficult / hard / pleasant などの後ろの不定詞は能動態（to understand）で表す（目的語を取らない）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nNo matter how busy you are, there is no point in (   ) over mistakes you cannot undo.", "brooding", ("to brood", "brood", "brooded"), "there is no point (in) -ing で「〜しても意味がない（無駄だ）」。前置詞 in の後ろは動名詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nThe suspect insisted on (   ) to speak with a lawyer before answering any questions.", "being allowed", ("allowing", "to allow", "to be allowed"), "insist on（〜を強く主張する）の後ろには動名詞。さらに「話させてもらう（許可される）」という受動の意味なので being allowed。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nShe left her hometown at eighteen, never (   ) there again for the rest of her life.", "to return", ("returning", "returned", "return"), "never to V で「〜して二度と…しなかった」という結果を表す不定詞の副詞的用法。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nHe is (   ) generous as to donate half of his annual bonus to local animal shelters.", "so", ("too", "very", "such"), "so + 形容詞 + as to V で「〜するほどとても…である」。such は名詞を伴う（such a generous person as to V）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nShe is not (   ) a foolish person as to believe everything she reads on anonymous blogs.", "such", ("so", "too", "very"), "名詞（a foolish person）を挟んで「〜するほどの…」を表すときは such + (a/an) + 形容詞 + 名詞 + as to V を使う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nHis latest novel was (   ), and readers around the world praised its vivid imagery.", "a great success, so to speak", ("to tell the truth, failed", "make matters worse", "needless to say"), "挿入的に用いる独立不定詞 so to speak（いわば）が文脈に自然。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nI appreciate your (   ) the time to review my draft despite your tight schedule.", "taking", ("to take", "take", "took"), "appreciate（〜に感謝する）は動名詞（your taking）のみを目的語にとり、to不定詞はとらない。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nThe old stone bridge was closed to traffic for fear of its (   ) during the heavy flood.", "collapsing", ("to collapse", "collapse", "collapsed"), "for fear of + 意味上の主語（its）+ 動名詞（collapsing）で「崩れる恐れがあるため」。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nIt is no good (   ) him to change his mind once he has made a firm decision.", "asking", ("to ask", "ask", "asked"), "It is no good -ing で「〜しても無駄だ（役に立たない）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nI can't stand (   ) in line for over an hour just to buy a cup of trendy coffee.", "waiting", ("wait", "waited", "to be waited"), "can't stand -ing / to V だが、選択肢の中で文法的に正しい能動形は waiting（to wait はなく to be waited は受動で誤り）。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\n(   ) be frank with you, I think our team needs more realistic deadlines.", "To", ("For", "In order", "By"), "To be frank with you（率直に言うと）は独立不定詞の慣用表現。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe happened (   ) standing near the entrance when the famous director walked past.", "to be", ("being", "be", "having been"), "happen to V（たまたま〜する）の進行形不定詞 happen to be -ing で「たまたま〜していた」。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nThe broken traffic light led to several cars (   ) blocked at the intersection.", "getting", ("get", "to get", "got"), "lead to + 名詞（意味上の主語）+ 動名詞（getting）で「…が〜する結果につながる」。to は前置詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe pretended (   ) the message, although she had actually read it twice.", "not to have seen", ("to not have seen", "not seeing", "having not seen"), "pretend は to不定詞のみをとる。過去の否定を表すため「否定 + 完了不定詞（not to have + 過去分詞）」を用いる。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nWhat do you say to (   ) out for dinner at that new Thai restaurant tonight?", "going", ("go", "went", "gone"), "What do you say to -ing? で「〜するのはどうですか（提案）」。to は前置詞。"),
        mc(u, 3, "次の英文の空所に入る最も適切な形を選べ。\nThe city council is considering (   ) a dedicated bicycle lane along the main avenue.", "building", ("to build", "build", "built"), "consider（〜することを検討する）は動名詞のみを目的語にとる動詞である。"),
        mc(u, 3, "空所に入る最も適切な形を選べ。\nThat tiny wooden boat looks fragile, so it is risky (   ) out into the open sea in it.", "to sail", ("sail", "sailing to", "sailed"), "It is + 形容詞 + to不定詞 の形式主語構文（It is risky to sail ...）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nAll the contestants are required to refrain from (   ) their smartphones during the exam.", "using", ("use", "to use", "used"), "refrain from -ing で「〜するのを控える」。前置詞 from の後ろは動名詞。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nMake sure not to miss the ferry; it is essential that you arrive on time (   ) catch it.", "in order to", ("so that", "in order that", "for"), "動詞の原形 catch の前に置いて目的を表すのは in order to（または so as to）。so that / in order that の後ろは S + V が必要。"),
        mc(u, 3, "次の4つの英文のうち、不定詞・動名詞の用法が正しいものを1つ選べ。", "This complex math problem is quite easy to solve if you draw a diagram.", ("This complex math problem is quite easy to be solved if you draw a diagram.", "I appreciate to receive your prompt reply regarding the seminar.", "He came close to hit the guardrail on the icy mountain road."), "easy / difficult / hard などの形容詞を修飾する不定詞は目的語を取らず能動形（easy to solve）にするのが正しい。"),
        mc(u, 3, "動名詞・不定詞の構文ルールに照らし、次の4つの英文のうち誤りを含むものを1つ選べ。", "The museum is worth to visit even if you only have an hour in the city.", ("The museum is worth visiting even if you only have an hour in the city.", "The new novel is worthy of being read by high school students.", "It is worthwhile to visit the museum while the special exhibition is open."), "be worth の後ろには to不定詞は置けず動名詞（visiting）をとる（be worthy of -ing / be worthwhile to V との区別）。"),

        # --- 記述 (18問) ---
        wr(u, 3, "「彼は2度と故郷へ戻ることはなかった」となるように、結果を表す不定詞の空所に英語2語を入れよ。\nHe left his small village at the age of eighteen, never (   ) back again.", "to come", "never to V で「〜して二度と…しなかった」という結果を表す。後ろの back に合わせて to come（または to go）。", ["to go"]),
        wr(u, 3, "「彼女はあやうく最終の新幹線に乗り遅れるところだった」となるように、come close to -ing の構文で [ ] 内の動詞を適切な形にして1語入れよ。\nShe came close to (   ) the last bullet train because of the traffic jam. [miss]", "missing", "come close to の to は前置詞なので、後ろに動名詞 missing を置く。"),
        wr(u, 3, "「彼は15世紀に建てられたと信じられている（その城は）」となるように、完了受動不定詞を使って空所に英語3語を入れよ。\nThis hilltop castle is believed (   ) built in the fifteenth century.", "to have been", "現在の認識（is believed）より前の過去における受動（建てられた）を表すため、完了不定詞の受動態 to have been built を用いる。"),
        wr(u, 3, "「健康を維持するためには、毎日の運動が不可欠であることは言うまでもない」となるように、空所に英語3語を入れよ。\nIt goes (   ) that daily exercise is essential for maintaining good health.", "without saying", "It goes without saying that ~ で「〜は言うまでもない」。"),
        wr(u, 3, "「彼は親切にも重たいスーツケースを階段の上まで運んでくれた」となるように、空所に接続詞1語を入れよ。\nHe was so kind (   ) to carry my heavy suitcase up the stairs.", "as", "so + 形容詞 + as to V で「〜するほど…である」。"),
        wr(u, 3, "「彼は親しい友人に嘘をつくような人では決してない」となるように、空所に英語2語を入れよ。\nHe is the last person (   ) a lie to his close friends.", "to tell", "the last person to V で「最も〜しそうにない人（決して〜しない人）」。"),
        wr(u, 3, "「今夜、駅近くの新しいイタリア料理店に行ってみませんか」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nWhat do you say to (   ) a new Italian restaurant near the station tonight? [try]", "trying", "What do you say to -ing? で「〜するのはどうですか」。to は前置詞なので動名詞 trying。"),
        wr(u, 3, "「私はこの調査を実施する目的で京都を訪れた」となるように、with a view to -ing の空所に [ ] 内の動詞を適切な形にして1語入れよ。\nI visited Kyoto with a view to (   ) interviews with traditional craftsmen. [conduct]", "conducting", "with a view to の to は前置詞のため、動名詞 conducting を置く。"),
        wr(u, 3, "「この英語の記事は高校生にとって読むのがとても難しい」となるように、空所に不定詞の2語を入れよ（受動態にはしない）。\nThis academic article is quite hard (   ) without a technical dictionary. [read]", "to read", "hard / difficult / easy などの後ろの不定詞は、主語が目的語の意味であっても能動形（to read）を用いる。"),
        wr(u, 3, "「彼女はお別れ会に出席できなかったことを謝罪した」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nShe apologized for not (   ) able to attend the farewell party. [be]", "being", "前置詞 for の後ろで動名詞の否定（not -ing）を表すため、be の動名詞形 being を入れる。"),
        wr(u, 3, "「彼女はすぐ隣に立っていたのに、私の警告を聞いていなかったふりをした」となるように、空所に英語3語を入れよ。\nShe pretended (   ) heard my warning, though she was standing right next to me.", "not to have", "「〜しなかったふりをした（過去の否定）」は pretend not to have + 過去分詞。"),
        wr(u, 3, "「お問い合わせに迅速にお返事いただき感謝いたします」となるように、[ ] 内の動詞を適切な形にして1語入れよ。\nI truly appreciate your (   ) so promptly to my inquiry. [reply]", "replying", "appreciate は動名詞のみを目的語にとるため replying。"),
        wr(u, 3, "「彼女は自分の話を他人に遮られるのを嫌がっている」となるように、[ ] 内の動詞を動名詞の受動態（2語）にして入れよ。\nShe dislikes (   ) by others while speaking. [interrupt]", "being interrupted", "dislike は動名詞を目的語にとり、意味が受動（「遮られる」）なので being interrupted とする。"),
        wr(u, 3, "「電車の中で携帯電話での通話を控えてください」となるように、refrain from -ing の空所に [ ] 内の動詞を適切な形にして1語入れよ。\nPlease refrain from (   ) on your mobile phone inside the train. [talk]", "talking", "refrain from -ing で「〜するのを控える」。前置詞 from の後ろなので動名詞 talking。"),
        wr(u, 3, "「もし私たちがこの危機を乗り越えようとするなら、互いに協力しなければならない」となるように、be to 用法の空所に1語を入れよ。\nIf we (   ) to overcome this economic crisis, we must work together.", "are", "条件節 If S + be + to V で「もしSが〜するつもりなら」。主語 we に合わせて are を入れる。"),
        wr(u, 3, "「彼は自分の責任から逃げ出すような臆病者ではなかった」となるように、空所に英語1語を入れよ。\nHe was not such a coward (   ) to run away from his own responsibility.", "as", "such + 名詞 + as to V で「〜するほどの…」。"),
        wr(u, 3, "「率直に言って、その予算案はあまり現実的ではないように思われる」となるように、空所に英語2語を入れよ。\n(   ) frank with you, the budget proposal doesn't seem realistic.", "To be", "To be frank with you（率直に言って）の独立不定詞。"),
        wr(u, 3, "「大雪のため飛行機は欠航になり、さらに悪いことには私たちのホテルも停電していた」となるように、独立不定詞の空所に英語4語を入れよ。\nOur flight was canceled due to snow, and (   ), our hotel lost electricity.", "to make matters worse", "to make matters worse で「さらに悪いことには」。"),

        # --- ○× (18問) ---
        tf(u, 3, "「This antique desk is too heavy to be moved by one person, and this book is easy to be read.」の easy to be read は自然で正しい表現である。", False, "easy / difficult / hard などの形容詞を修飾する不定詞は、意味上受動であっても「easy to read」のように能動形にするのが規則である。"),
        tf(u, 3, "「The painting is thought to have been created in the late seventeenth century.」は完了受動不定詞の正しい使い方である。", True, "現在の思考（is thought）より前の過去（17世紀後半）に「制作された（受動）」ことを表すため、to have been created とするのが正しい。"),
        tf(u, 3, "「With a view to improve her public speaking skills, she joined a debate club.」は文法的に正しい英文である。", False, "with a view to（〜する目的で）の to は前置詞なので、原形 improve ではなく動名詞 improving を用いなければならない。"),
        tf(u, 3, "「He came close to winning the championship in his final high school tournament.」は正しい英文である。", True, "come close to -ing（あやうく〜するところだった／あと一歩で〜するところだった）は to が前置詞なので動名詞 winning が正しい。"),
        tf(u, 3, "「It goes without to say that clean drinking water is essential for human survival.」は正しい英文である。", False, "「〜は言うまでもない」の慣用表現は「It goes without saying that ~」であり、without の後ろは動名詞 saying にする。"),
        tf(u, 3, "「She wanted to visit the art exhibition, but she wasn't able to.」のように、重複を避けて to だけを残す代不定詞の用法は正しい。", True, "前に出た動詞句（visit the art exhibition）を繰り返さず to だけで受ける「代不定詞」の正しい用法である。"),
        tf(u, 3, "「He is the last person to break a promise he made to his students.」は「決して約束を破らない人だ」を表す正しい文である。", True, "the last person to V で「最も〜しそうにない人（決して〜しない人）」を表す正しい表現である。"),
        tf(u, 3, "「She pretended to not have noticed the mistake on the invoice.」は「請求書の誤りに気づかなかったふりをした」の正しい語順である。", False, "不定詞の否定では not を to の直前に置くのが原則であり、「pretended not to have noticed」とするのが正しい。"),
        tf(u, 3, "「I really appreciate you to help me move these heavy boxes into the new apartment.」は文法的に正しい英文である。", False, "appreciate は目的語に to不定詞をとれず動名詞をとる動詞のため、「appreciate your / you helping me」とする必要がある。"),
        tf(u, 3, "「What do you say to going for a bike ride along the coastal path this afternoon?」は提案を表す正しい文である。", True, "What do you say to -ing?（〜しませんか）の to は前置詞であるため、動名詞 going を続けるのが正しい。"),
        tf(u, 3, "「If we are to finish this project before the deadline, we need two more engineers.」は「期限前に終えるつもりなら」を表す正しい文である。", True, "条件節中の If S + be + to V は「もし〜するつもりなら（意図）」を表す be to 用法の正しい使い方である。"),
        tf(u, 3, "「He left his homeland in 1995, never returning to see his family again.」は「二度と戻らなかった」を表す定型表現として一般的である。", False, "「〜して二度と…しなかった」という結果の定型表現には現在分詞ではなく不定詞（never to return）を用いるのが標準である。"),
        tf(u, 3, "「She is so kind as helping strangers whenever they look lost in the station.」は文法的に正しい英文である。", False, "「〜するほど親切だ」を表す構文は「so + 形容詞 + as to + 動詞の原形（as to help）」であり、as helping にはならない。"),
        tf(u, 3, "「All passengers are requested to refrain from smoking anywhere inside the terminal.」は文法的に正しい英文である。", True, "refrain from -ing（〜を控える）は前置詞 from の後ろに動名詞をとる正しい表現である。"),
        tf(u, 3, "「He is such a stubborn man that to refuse every helpful suggestion.」は正しい英文である。", False, "that の後ろは S + V の節が来る。不定詞と組み合わせる場合は「such a stubborn man as to refuse ~」とする。"),
        tf(u, 3, "「I am looking forward to hearing from you soon, and I am inclined to accept your invitation.」は文法的に正しい英文である。", True, "look forward to は前置詞 to + 動名詞（hearing）、be inclined to は不定詞 to + 原形（accept）をとる正しい組み合わせである。"),
        tf(u, 3, "「There is no point to argue with someone who refuses to listen to evidence.」は正しい英文である。", False, "「〜しても意味がない」は「There is no point (in) -ing（arguing）」であり、to不定詞にはしない。"),
        tf(u, 3, "「The young researcher apologized for having kept the committee waiting for half an hour.」は完了動名詞の正しい用法である。", True, "謝罪している時点より前に「待たせてしまった」ことを表すため、前置詞 for の後ろに完了動名詞 having kept を用いるのが正しい。"),
    ]
    return items


def _build_u4() -> list[dict]:
    """ronri_e1-u4（比較と関係詞）の問題199問（d1=68, d2=63, d3=68）を構築する。"""
    u = "ronri_e1-u4"
    items: list[dict] = [
        # === 難易度1: 68問 (選択32, 記述19, ○×17) ===
        # --- 選択 (32問) ---
        mc(u, 1, "空所に当てはまる最も適切な表現を選べ。\nThis new smartphone battery lasts (   ) the older model.", "as long as", ("so longer as", "as longer as", "more long than"), "肯定文の原級比較「〜と同じくらい長く」は as + 原級 + as で表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThe northern hiking trail is not (   ) steep as the southern route.", "so", ("than", "more", "most"), "否定文の原級比較では「not as / so + 原級 + as」を使うことができる。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nMy younger brother can solve arithmetic puzzles much (   ) than I can.", "faster", ("fast", "fastest", "more fast"), "後ろに than があるため比較級を用いる。1音節語 fast の比較級は faster。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nThis historical library is (   ) larger than the old one near the station.", "much", ("very", "more", "so"), "比較級（larger）を強調する副詞は much / far / even / still / a lot である。very や more は使えない。"),
        mc(u, 1, "空所に入る最も適切な形を選べ。\nHealth and happiness are far (   ) than wealth or social status.", "more valuable", ("valuabler", "most valuable", "valuable"), "3音節以上の長い形容詞 valuable の比較級は more valuable とする。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nMount Fuji is (   ) mountain in Japan, standing at 3,776 meters.", "the highest", ("higher", "a highest", "highest"), "「日本で一番高い（範囲 in Japan）」という最上級では原則として the + 最上級 の形をとる。"),
        mc(u, 1, "空所に入る最も適切な前置詞を選べ。\nKen is the fastest sprinter (   ) all the runners here.", "of", ("in", "at", "on"), "最上級の後ろに「〜の中で」を表す際、all the runners（複数名詞・集合）が続くときは前置詞 of を用いる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な前置詞を選べ。\nThis coastal town has the oldest wooden lighthouse (   ) the entire country.", "in", ("of", "among", "between"), "最上級の後ろに「場所・地域・組織を表す単数名詞（the entire country）」が続くときは前置詞 in を用いる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nTokyo is one of the largest (   ) in East Asia.", "cities", ("city", "a city", "city's"), "one of the + 最上級 + 複数名詞 で「最も〜な…のうちの1つ」。必ず複数名詞（cities）にする。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nThe woman (   ) runs the organic bakery on Main Street grew up in France.", "who", ("which", "whose", "whom"), "先行詞が人（The woman）で、関係節内で主語の働きをするため主格の関係代名詞 who（または that）を使う。"),
        mc(u, 1, "空所に入る最も適切な関係代名詞を選べ。\nThe documentary (   ) we watched in sociology class yesterday was very informative.", "which", ("who", "whom", "whose"), "先行詞が物（The documentary）で、watched の目的語になるため目的格の which（または that）を選ぶ。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nI met a violinist (   ) grandmother used to perform in a famous Vienna orchestra.", "whose", ("who", "whom", "which"), "「その人の祖母が〜」という所有の関係を表すため、所有格の関係代名詞 whose を用いる。"),
        mc(u, 1, "空所に入る最も適切な関係代名詞を選べ。\nPlease tell me (   ) you bought at the antique market in Kyoto last Sunday.", "what", ("which", "that", "who"), "先行詞を含んで「〜すること・もの」を表す関係代名詞は what（＝ the thing which）である。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係副詞を選べ。\nDo you remember the small café (   ) we first talked about our travel plans?", "where", ("which", "when", "why"), "先行詞が場所（the small café）で、後ろが完全な文（we talked ... in the café）になっているため関係副詞 where を使う。"),
        mc(u, 1, "空所に入る最も適切な関係副詞を選べ。\nSummer is the season (   ) thousands of tourists visit this quiet mountain lake.", "when", ("where", "which", "why"), "先行詞が時（the season）で、後ろに完全な文が続くため関係副詞 when が適切。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係副詞を選べ。\nNobody knows the exact reason (   ) she suddenly decided to move abroad.", "why", ("which", "when", "where"), "先行詞が理由（the exact reason）で後ろが完全な文のときは、関係副詞 why（または for which / that）を用いる。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nThe faster you finish your morning chores, (   ) we can head outside.", "the sooner", ("a sooner", "sooner", "the soonest"), "「the + 比較級 ~, the + 比較級 ...」で「〜すればするほど、ますます…」を表す。"),
        mc(u, 1, "次の英文の空所に入る最も適切な表現を選べ。\nAs autumn approaches, the evenings are becoming (   ).", "cooler and cooler", ("cool and cool", "more and more cool", "coolest and coolest"), "「比較級 + and + 比較級」で「ますます〜になる（だんだん涼しくなる）」。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nPlease send us your application form (   ) possible.", "as soon as", ("so soon as", "as sooner as", "more soon as"), "as + 原級 + as possible（＝ as ~ as S can）で「できるだけ〜」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nI prefer drinking roasted green tea (   ) sweet soda with my meals.", "to", ("than", "from", "over"), "prefer A to B で「BよりAを好む」。比較の接続詞 than ではなく前置詞 to を使う。"),
        mc(u, 1, "空所に入る最も適切な関係代名詞を選べ。\nLook at the boy and his golden retriever (   ) are running along the sandy shore.", "that", ("who", "which", "whom"), "先行詞が「人と動物（または人と物）」の組合せになるとき、関係代名詞には that を用いるのが原則。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nThis is the best classical guitar concert (   ) I have ever attended.", "that", ("which", "what", "who"), "先行詞に最上級（the best）が付いているときは、関係代名詞 that を用いるのが最も自然で標準的。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nMy new laptop is twice (   ) the old desktop computer in our living room.", "as fast as", ("so fast as", "as faster as", "faster as"), "倍数表現の語順は「倍数詞（twice / three times）+ as + 原級 + as」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nWhich subject do you find (   ), world history or modern economics?", "more interesting", ("most interesting", "interesting", "interestinger"), "2つのもの（world history と modern economics）を比べるときは最上級ではなく比較級を用いる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nThis quiet lakeside cabin is the very place (   ) I spent my childhood summers.", "where", ("which", "what", "who"), "先行詞が場所（the very place）で、後ろの節に前置詞のない完全な文（I spent my childhood summers there）が続くため where。"),
        mc(u, 1, "次の英文の空所に入る最も適切な語を選べ。\nEverything (   ) happened during this stormy week felt like a scene from a movie.", "that", ("which", "what", "whom"), "先行詞が everything / nothing / all / anything などの不定代名詞のときは、関係代名詞 that を好んで用いる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nShe is (   ) taller than her twin sister, though most strangers cannot tell them apart.", "slightly", ("very", "too", "quite"), "比較級（taller）の程度を弱めに強調・修飾できる副詞は slightly / a little / a bit。very や too は原則不可。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nThe architect (   ) designed our new school gymnasium won an international award.", "who", ("whom", "whose", "which"), "先行詞が人（The architect）で設計した主体（主格）を表すため who（または that）を選ぶ。"),
        mc(u, 1, "空所に入る最も適切な表現を選べ。\nNo other river in South America is (   ) the Amazon River.", "as long as", ("longer as", "the longest than", "so longer as"), "否定語 No other ~ as + 原級 + as ... で「…ほど〜なものは他にない（＝最上級の意味）」。"),
        mc(u, 1, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nThe bicycle (   ) front tire went flat belongs to my neighbor's son.", "whose", ("which", "that", "who"), "物（The bicycle）が先行詞であっても、「その自転車の前輪」という所有の関係は whose を使うことができる。"),
        mc(u, 1, "空所に入る最も適切な語を選べ。\nI liked the way (   ) the coach motivated the young players after their defeat.", "that", ("how", "what", "which"), "「〜する方法」を表すとき、the way と関係副詞 how は並べて使えず、the way (that / in which) の形をとる。"),
        mc(u, 1, "次の英文の空所に入る最も適切な形を選べ。\nThis autumn has been (   ) warmer than usual across the northern region.", "even", ("very", "many", "such"), "比較級（warmer）を強調する副詞は even / much / far / still / a lot。many や very は使えない。"),

        # --- 記述 (19問) ---
        wr(u, 1, "「この新しい橋は、以前の古い橋よりずっと広い」となるように、比較級を強調する m で始まる副詞1語を入れよ。\nThis new bridge is (   ) wider than the old one.", "much", "比較級 wider を強調する副詞は much / far / even / still / a lot などがある（m で始まるので much）。"),
        wr(u, 1, "「彼女はクラスの他のどの生徒よりも英語を流暢に話す」となるように、比較級を使って空所に英語1語を入れよ。\nShe speaks English more fluently (   ) any other student in her class.", "than", "比較級 + than any other + 単数名詞 で「他のどの〜よりも…だ（最上級相当）」。"),
        wr(u, 1, "「これは私が今まで読んだ中で最も感動的な小説だ」となるように、最上級に続く関係代名詞1語を入れよ。\nThis is the most moving novel (   ) I have ever read.", "that", "先行詞に最上級（the most moving）が付いているときは関係代名詞 that を使う。"),
        wr(u, 1, "「京都は日本で最も人気のある観光地の1つだ」となるように、[ ] 内の名詞を適切な形にして1語入れよ。\nKyoto is one of the most popular tourist (   ) in Japan. [destination]", "destinations", "one of the + 最上級 + 複数名詞 の構文なので、destination を複数形 destinations にする。"),
        wr(u, 1, "「彼はコーヒーより紅茶のほうが好きだ」となるように、空所に前置詞1語を入れよ。\nHe prefers hot black tea (   ) iced coffee.", "to", "prefer A to B で「BよりAを好む」。比較の接続詞 than ではなく前置詞 to を用いる。"),
        wr(u, 1, "「その公園でジョギングをしている男性は私の叔父です」となるように、主格の関係代名詞 w で始まる1語を入れよ。\nThe man (   ) is jogging in the park over there is my uncle.", "who", "先行詞が人（The man）で主格なので w で始まる関係代名詞 who を入れる。"),
        wr(u, 1, "「私が昨日図書館で借りた本はとてもおもしろい」となるように、主語が物であるときに関係節を導く w で始まる関係代名詞1語を入れよ。\nThe book (   ) I borrowed from the library yesterday is very interesting.", "which", "先行詞が物（The book）で目的格なので w で始まる関係代名詞 which を入れる。"),
        wr(u, 1, "「屋根が緑色の家は私の友達のものです」となるように、所有格の関係代名詞1語を入れよ。\nThe house (   ) roof is painted bright green belongs to my friend.", "whose", "「その屋根（the house's roof）」という所有を表す関係代名詞は、先行詞が物でも whose を使う。"),
        wr(u, 1, "「あなたの言ったことは全く正しいと思う」となるように、先行詞を含む関係代名詞1語を入れよ。\nI think (   ) you just said is completely true.", "what", "先行詞を含んで「〜すること・もの」を表す関係代名詞は what である。"),
        wr(u, 1, "「ここが私が子ども時代に夏を過ごした村です」となるように、関係副詞1語を入れよ。\nThis is the quiet village (   ) I spent my childhood summers.", "where", "先行詞が場所（the quiet village）で後ろが完全な文なので関係副詞 where を補う。"),
        wr(u, 1, "「私は私たちが初めて出会った日のことを決して忘れないだろう」となるように、関係副詞1語を入れよ。\nI will never forget the sunny day (   ) we first met.", "when", "先行詞が時（the sunny day）で後ろが完全な文なので関係副詞 when を入れる。"),
        wr(u, 1, "「彼が早退した理由をあなたは知っていますか」となるように、関係副詞1語を入れよ。\nDo you know the reason (   ) he left the office early today?", "why", "先行詞が理由（the reason）で後ろが完全な文なので関係副詞 why を用いる。"),
        wr(u, 1, "「私たちが早く出発すればするほど、混雑を避けられる」となるように、空所に s で始まる副詞の比較級1語を入れよ。\nThe earlier we depart, the (   ) we can avoid heavy traffic.", "sooner", "「the + 比較級 ~, the + 比較級 ...」で「早ければ早いほど、ますます早く〜できる」。"),
        wr(u, 1, "「その会議室は私の部屋の約2倍の広さだ」となるように、空所に英語3語を入れよ。\nThat conference room is roughly twice (   ) my studio.", "as large as", "「倍数 + as + 原級 + as」の構文。"),
        wr(u, 1, "「その書類にできるだけ早く返信してください」となるように、空所に英語3語を入れよ。\nPlease reply to that urgent email (   ) possible.", "as soon as", "as soon as possible（できるだけ早く）の原級比較表現。"),
        wr(u, 1, "「冬の天気は日ごとにますます寒くなっている」となるように、[ ] 内の形容詞を使って空所に英語3語を入れよ。\nThe winter weather is getting (   ) every day. [cold]", "colder and colder", "「比較級 + and + 比較級（colder and colder）」で「ますます寒くなっている」。"),
        wr(u, 1, "「世界で2番目に長い川はアマゾン川（またはナイル川に次ぐ川）だ」のように、最上級の前に「2番目に」を表す序数1語を入れよ。\nThe Amazon is the (   ) longest river in the world.", "second", "the + 序数（second）+ 最上級 で「〜番目に…な」を表す。"),
        wr(u, 1, "「彼女がピアノを弾く方法はとても表現力豊かだ」となるように、関係代名詞や how を使わずに空所に the way の後ろを省略可能だが接続詞1語を入れるとき、t で始まる1語を入れよ。\nThe way (   ) she plays the grand piano is deeply expressive.", "that", "the way how は誤りで、the way (that / in which) の形を使う（t で始まるので that）。"),
        wr(u, 1, "「東京の人口は大阪の人口より多い」となるように、比較級を使った空所に代名詞 t で始まる1語を入れよ。\nThe population of Tokyo is larger than (   ) of Osaka.", "that", "単数名詞（the population）の繰り返しを避けて比較対象にするときは代名詞 that を用いる（複数名詞なら those）。"),

        # --- ○× (17問) ---
        tf(u, 1, "「This laptop is very lighter than the old desktop model.」は正しい比較級の文である。", False, "比較級を修飾・強調するときに very を使うことはできない。much / far / even / still / a lot などを使う（much lighter）。"),
        tf(u, 1, "「Mount Fuji is one of the most famous mountain in Japan.」は最上級の正しい文である。", False, "one of the + 最上級 の後ろの名詞は必ず複数形にしなければならない（one of the most famous mountains）。"),
        tf(u, 1, "「I prefer walking in the quiet park to running on a crowded street.」は文法的に正しい英文である。", True, "prefer A to B（BよりAを好む）では A と B に同じ品詞の形（動名詞）を並べ、前置詞 to でつなぐのが正しい。"),
        tf(u, 1, "「The more carefully you read the instructions, the fewer mistakes you will make.」は正しい英文である。", True, "「the + 比較級 ~, the + 比較級 ...」で「注意深く読めば読むほど、ミスは減る」を表す正しい文である。"),
        tf(u, 1, "「I don't know the way how he solved that difficult puzzle so quickly.」は関係副詞の正しい使い方である。", False, "先行詞 the way と関係副詞 how を同時に並べて使うことはできない。「the way he solved」または「how he solved」のどちらかにする。"),
        tf(u, 1, "「Look at the old man and his dog that are resting under the big cherry tree.」は関係代名詞の正しい文である。", True, "先行詞が「人 + 動物（the old man and his dog）」のときは関係代名詞 that を用いるのが正しい。"),
        tf(u, 1, "「The climate of Hokkaido is cooler than Tokyo.」は正しい比較の文である。", False, "比較対象を揃える必要があり、「北海道の気候（The climate）」と比べるのは「東京（Tokyo）」ではなく「東京の気候（that of Tokyo）」にしなければならない。"),
        tf(u, 1, "「Tokyo is larger than any other city in Japan.」は「東京は日本の他のどの都市よりも大きい」を表す正しい表現である。", True, "比較級 + than any other + 単数名詞 で「他のどの〜よりも…」という最上級相当の意味を表す正しい構文である。"),
        tf(u, 1, "「This is the hospital where my younger sister was born five years ago.」は関係副詞を用いた正しい英文である。", True, "先行詞が場所（the hospital）で、後ろの節（my younger sister was born there）が副詞的要素だけを欠いているため where が正しい。"),
        tf(u, 1, "「That is the town which I lived for ten years when I was a child.」は正しい関係代名詞の使い方である。", False, "live は自動詞であるため「lived in that town」となり、which を使うなら「in which」または「which I lived in」、あるいは関係副詞「where」にする必要がある。"),
        tf(u, 1, "「He is the tallest among the three brothers.」のように、範囲が3つ以上のときは of（または among）＋複数名詞 と最上級を用いる。", True, "3人以上の間での最上級には of / among + 複数名詞 を使うのが正しい（2人なら比較級）。"),
        tf(u, 1, "「My bag is three times as heavier as yours because of these thick dictionaries.」は正しい倍数表現である。", False, "倍数表現は「倍数 + as + 原級 + as」の形をとるため、heavier ではなく原級 heavy にしなければならない。"),
        tf(u, 1, "「She showed me everything what she had bought at the museum gift shop.」は正しい関係代名詞の使い方である。", False, "what は先行詞を含む関係代名詞なので、直前に先行詞 everything を置くことはできない（everything that とする）。"),
        tf(u, 1, "「The girl whose father is an airline pilot speaks three languages fluently.」は所有格の関係代名詞の正しい文である。", True, "「その少女の父親（the girl's father）」という所有関係を表す whose を用いた正しい文である。"),
        tf(u, 1, "「What I need right now is a few days of complete rest away from screens.」は関係代名詞 what の正しい使い方である。", True, "What I need right now（今私が必要としていること）が名詞節となって主語を務める正しい文である。"),
        tf(u, 1, "「Which is the tallest, Ken or his older brother Taro?」は2人を比較する正しい疑問文である。", False, "2者（Ken と Taro）を比較するときは最上級ではなく比較級（Which is taller, ...?）を用いなければならない。"),
        tf(u, 1, "「Summer is the season when many festivals take place across the country.」は関係副詞 when の正しい使い方である。", True, "先行詞が時（the season）で後ろが完全な文（many festivals take place ...）になっているため when が正しい。"),

        # === 難易度2: 63問 (選択30, 記述16, ○×17) ===
        # --- 選択 (30問) ---
        mc(u, 2, "空所に当てはまる最も適切な表現を選べ。\nOf these two smartphones on display, silver is definitely (   ).", "the thinner", ("a thinner", "thinnest", "the thinnest"), "「2つのうちのより〜な方」を表すときは「the + 比較級 + of the two」のように比較級に定冠詞 the を付ける。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThis classic model of fountain pen is far superior (   ) modern plastic ones in durability.", "to", ("than", "from", "over"), "ラテン語由来の比較表現 superior / inferior / senior / junior / prior には than ではなく前置詞 to を用いる。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nThe northern region's average winter temperatures are much lower than (   ) of the south.", "those", ("that", "it", "them"), "比較される複数名詞 temperatures（複数）を受ける指示代名詞は those を使う（単数名詞なら that）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な前置詞を選べ。\nThe old stone bench (   ) which we sat watching the sunset was over a century old.", "on", ("in", "at", "by"), "前置詞 + 関係代名詞の構文。sit on a bench（ベンチに座る）の関係なので on which とする。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nWe attended a charity concert last Friday, (   ) raised over two million yen for flood relief.", "which", ("that", "what", "who"), "カンマ（,）の後に続く非制限用法（継続用法）では that や what は使えず、先行詞が文全体・事柄の場合は which を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nMy grandfather, (   ) worked as a marine biologist for forty years, still loves diving.", "who", ("that", "whom", "which"), "カンマの後ろの非制限用法では that は使えない。先行詞が人（My grandfather）で主格なので who を使う。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThirty applicants attended the orientation, most of (   ) were university juniors.", "whom", ("who", "that", "them"), "前置詞 of の後ろには主格 who や that は置けず、人を先行詞とする目的格 whom を用いる（カンマで2文をつなぐため them は不可）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThere are no fewer (   ) five hundred rare botanical specimens preserved in this greenhouse.", "than", ("as", "to", "from"), "no fewer than + 数詞 で「（驚くほど）〜もの（多数の）」を表す。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nShe has saved (   ) ten thousand yen, which isn't nearly enough to buy the laptop.", "no more than", ("no less than", "not less than", "more than"), "「たった〜しか（思っていたより少ない）」と少なさを強調する表現は no more than（＝ only）である。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nHe arrived at the harbor ten minutes later than expected, and (   ) was worse, the ferry had left.", "what", ("which", "that", "it"), "what is / was worse で「さらに悪いことには」（挿入節を導く関係代名詞 what の慣用表現）。"),
        mc(u, 2, "空所に入る最も適切な関係代名詞を選べ。\n(   ) is often the case with young children, my little nephew loves asking endless questions.", "As", ("What", "Which", "That"), "As is often the case (with ~) で「（〜には）よくあることだが」を表す疑似関係代名詞 as の慣用表現。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nHe isn't wearing (   ) shoes as he wore at the graduation ceremony last March.", "the same", ("such", "as", "similar"), "the same + 名詞 + as ~ で「〜と同じ（種類の）…」。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nYou can choose (   ) book interests you most from this shelf of science fiction.", "whichever", ("whatever", "whoever", "however"), "「（限られた選択肢＝この棚の中から）どちらの本でも好きな方を」と選択を表す複合関係形容詞 whichever。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\n(   ) hard you may try to memorize all the dates, understanding historical flow matters more.", "However", ("Whatever", "Whichever", "Whenever"), "「どんなに一生懸命〜しようとも」と形容詞・副詞（hard）を修飾する譲歩の複合関係副詞は However + 形容詞/副詞 + S + V。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nWe will welcome (   ) volunteers to join our beach cleanup project this Saturday.", "whoever", ("whomever", "whichever", "whatever"), "verb（welcome）の後ろでありながら、後ろの節（~ volunteers to join）の主語になるため主格の whoever を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\n(   ) people think, the new public library design actually saves a lot of electricity.", "Whatever", ("However", "Whichever", "Whoever"), "think の目的語（「何を考えようとも」）になる名詞的働きをする複合関係代名詞は Whatever。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nMy elder brother is three years senior (   ) me, so he already graduated from college.", "to", ("than", "from", "of"), "senior to ~（〜より年上の）には than ではなく前置詞 to を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nThe weather in October was (   ) as pleasant as we had hoped for our school trip.", "by no means", ("not only", "as much", "much more"), "by no means as ~ as で「決して〜ほど…ではない」（部分否定ではなく強い否定）。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThe old stone lighthouse is (   ) a tourist attraction; it still guides ships every night.", "more than", ("less than", "no more than", "not more than"), "more than + 名詞 で「〜以上のもの（単なる〜にとどまらない）」を表す。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nThe young artist's style is similar to (   ) of her mentor, yet more colorful.", "that", ("those", "which", "what"), "単数名詞 style の繰り返しを避けて比較対象にする代名詞は that。"),
        mc(u, 2, "空所に入る最も適切な関係詞を選べ。\nThe mountain village, (   ) the famous poet spent his final years, now attracts many visitors.", "where", ("that", "which", "what"), "非制限用法（カンマの後）で場所（The mountain village）を先行詞とし、後ろが完全な文なので関係副詞 where を使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な関係詞を選べ。\nWe waited until five o'clock, (   ) the museum announced that it was closing early.", "when", ("that", "what", "which"), "非制限用法（カンマの後ろ）で時（five o'clock）を受け「そしてその時に」を表す関係副詞 when。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThere are (   ) thirty thousand species of fish living in the Earth's oceans and rivers.", "no fewer than", ("no less than", "not less than", "as few as"), "可算名詞（species は複数扱い）の数の多さ（「〜もの」）を強調するには fewer を使った no fewer than を用いる。"),
        mc(u, 2, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nDo you know the professor (   ) the university president just shook hands with?", "whom", ("whose", "which", "what"), "前置詞 with の目的語であり、先行詞が人（the professor）なので目的格の whom（または who / that）が正しい。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nHe read the entire novel in two days, (   ) surprised everyone in our literature club.", "which", ("that", "what", "who"), "前の節全体（「2日で読破したこと」）を先行詞とする非制限用法の関係代名詞には which のみを使う。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\nShe bought a house (   ) belongs to a historic district, so she cannot paint the exterior blue.", "that", ("what", "where", "whose"), "先行詞 a house の後ろで主語の働きをする関係代名詞は that（または which）。where は主語になれない。"),
        mc(u, 2, "空所に入る最も適切な語を選べ。\nThe final exam wasn't quite (   ) hard as the practice test we took last month.", "so", ("more", "too", "very"), "否定文における原級比較「not (quite) as / so + 原級 + as」。"),
        mc(u, 2, "次の英文の空所に入る最も適切な語を選べ。\nOur school's library holds at (   ) ten thousand English books for students to borrow.", "least", ("less", "fewer", "more"), "at least で「少なくとも」（at most は「せいぜい・多くとも」）。"),
        mc(u, 2, "空所に入る最も適切な表現を選べ。\nThe faster a computer processor runs, (   ) heat it usually generates.", "the more", ("more", "the most", "so much"), "「the + 比較級 ~, the + 比較級 + 名詞 ...」の構文（the more heat）。"),
        mc(u, 2, "次の英文の空所に入る最も適切な表現を選べ。\n(   ) you go in this friendly port town, you will find small seafood restaurants.", "Wherever", ("Whoever", "Whichever", "However"), "「どこへ行っても」と場所の譲歩を表す複合関係副詞 Wherever（＝ No matter where）。"),

        # --- 記述 (16問) ---
        wr(u, 2, "「ケンは2人の兄弟のうち背が高いほうだ」となるように、[ ] 内の形容詞を使って空所に英語2語を入れよ。\nKen is (   ) of two brothers. [tall]", "the taller", "「2つのうちでより〜な方」を表す「the + 比較級 + of the two」の構文。"),
        wr(u, 2, "「この製品は性能の面で他社のどの製品よりも優れている」となるように、superior に続く前置詞1語を入れよ。\nThis model is far superior (   ) any competing product in performance.", "to", "superior / inferior / senior / junior などの後ろには than ではなく前置詞 to を用いる。"),
        wr(u, 2, "「新幹線の平均速度は普通列車のそれ（速度）より速い」となるように、複数名詞の繰り返しを避ける代名詞1語を入れよ。\nThe average speeds of bullet trains are much higher than (   ) of local trains.", "those", "比較対象となる複数名詞 speeds を受ける代名詞には those を用いる（単数名詞なら that）。"),
        wr(u, 2, "「その部屋には50人もの聴衆が集まっていた（数の多さを強調）」となるように、空所に英語3語を入れよ。\nThere were (   ) fifty audience members gathered in the small hall.", "no fewer than", "可算名詞（audience members）の多さ「〜もの」を強調するときは no fewer than を使う。", ["no less than"]),
        wr(u, 2, "「彼は財布にたった500円しか持っていなかった（少なさを強調）」となるように、空所に英語3語を入れよ。\nHe had (   ) five hundred yen left in his leather wallet.", "no more than", "「たった〜しか（＝ only）」と少なさを強調する表現は no more than である。"),
        wr(u, 2, "「彼女は30分遅刻し、さらに悪いことにはプレゼンの資料も忘れてきた」となるように、空所に英語3語を入れよ。\nShe arrived thirty minutes late, and (   ), she forgot her presentation slides.", "what was worse", "what is / was worse で「さらに悪いことには」を表す慣用表現。"),
        wr(u, 2, "「若い人にはよくあることだが、彼は自分の将来について少し焦っていた」となるように、疑似関係代名詞の空所に1語入れよ。\n(   ) is often the case with young people, he felt impatient about his future.", "As", "As is often the case with ~ で「〜にはよくあることだが」を表す。"),
        wr(u, 2, "「どんなに忙しくても、彼女は毎日30分は読書する時間を確保している」となるように、複合関係副詞 h で始まる1語を入れよ。\n(   ) busy she may be, she always sets aside thirty minutes for reading.", "However", "However + 形容詞/副詞 + S + may V で「どれほど〜であっても」。"),
        wr(u, 2, "「この質問に正しく答えられる人は誰でも、特別な賞品をもらえます」となるように、複合関係代名詞 w で始まる1語を入れよ。\n(   ) can answer this riddle correctly will receive a special prize.", "Whoever", "「〜する人は誰でも（＝ Anyone who）」という主語になる複合関係代名詞は Whoever。"),
        wr(u, 2, "「私たちは3日間の京都旅行を楽しみ、それは私にとって一生の思い出になった（前の節全体を先行詞にする非制限用法）」となるように、空所に関係代名詞1語を入れよ。\nWe enjoyed a three-day trip to Kyoto, (   ) became an unforgettable memory for me.", "which", "前の文や節全体を先行詞とする非制限用法の関係代名詞には which を用いる（that は不可）。"),
        wr(u, 2, "「その研究チームには20人のメンバーがおり、そのうちの半分が大学院生だった」となるように、前置詞 + 関係代名詞の空所に英語2語を入れよ。\nThe research team has twenty members, half (   ) are graduate students.", "of whom", "先行詞が人（members）で非制限用法の前置詞の後ろなので half of whom を用いる。"),
        wr(u, 2, "「これは私が雑誌で見たのと全く同じデザインのリュックだ」となるように、空所に s で始まる形容詞1語を入れよ。\nThis backpack has the (   ) design as the one I saw in the magazine.", "same", "the same + 名詞 + as ~ で「〜と同じ…」。"),
        wr(u, 2, "「どの道を選んでも、山頂まで約2時間かかります」となるように、限られた選択肢から選ぶ複合関係形容詞 w で始まる1語を入れよ。\n(   ) trail you take, it takes about two hours to reach the mountain peak.", "Whichever", "「どちらの道を選んでも」と選択を表す複合関係形容詞は Whichever。"),
        wr(u, 2, "「彼は2年前に生まれ故郷の島を離れ、そこでは誰もが互いに顔見知りだった」となるように、非制限用法の関係副詞1語を入れよ。\nTwo years ago he left his home island, (   ) everyone knew each other by name.", "where", "カンマの後に続く場所の非制限用法なので関係副詞 where を使う。"),
        wr(u, 2, "「少なくともあと1時間はここで待たなければならない」となるように、空所に英語2語を入れよ。\nWe will have to wait here for (   ) one more hour.", "at least", "at least で「少なくとも」を表す。"),
        wr(u, 2, "「私にとって、この問題はその試験の中で他のどの問題よりも難しかった」となるように、最上級に書き換え可能な比較表現の空所に英語2語を入れよ。\nFor me, this question was harder than (   ) question in the entire exam.", "any other", "比較級 + than any other + 単数名詞 で「他のどの〜よりも…」。"),

        # --- ○× (17問) ---
        tf(u, 2, "「He is the taller of the two brothers.」は「2人の兄弟のうち背が高いほうだ」を表す正しい英文である。", True, "「2つのうちでより〜な方」を表すときは「the + 比較級 + of the two」のように比較級に the を付けるのが正しい。"),
        tf(u, 2, "「This old camera is much inferior than the latest digital model.」は正しい英文である。", False, "inferior（〜より劣っている）には比較の than ではなく前置詞 to を用いる（inferior to ~）。"),
        tf(u, 2, "「He visited Kyoto last month, that made his parents very happy.」は非制限用法として正しい文である。", False, "カンマの後ろの非制限用法（継続用法）では関係代名詞 that は使えず、which を用いなければならない。"),
        tf(u, 2, "「Twenty students joined the workshop, most of whom were from neighboring schools.」は正しい英文である。", True, "カンマの後ろで前の複数名詞を受ける「数量表現 + of + 関係代名詞（人は whom / 物は which）」の正しい構文である。"),
        tf(u, 2, "「She has no more than five hundred yen in her pocket, which means she has only a small amount.」は正しい解釈である。", True, "no more than ~ は「たった〜しか（= only）」という少なさの強調を表す正しい表現である。"),
        tf(u, 2, "「Whatever hard he may study, he finds memorizing historical dates challenging.」は譲歩を表す正しい文である。", False, "形容詞・副詞（hard）を修飾して「どんなに〜でも」を表す複合関係副詞は Whatever ではなく However である。"),
        tf(u, 2, "「As is often the case with big cities, traffic congestion gets worse during rush hour.」は正しい英文である。", True, "As is often the case with ~ で「〜にはよくあることだが」を表す疑似関係代名詞 as の正しい慣用表現。"),
        tf(u, 2, "「The wages in this region are higher than that in neighboring towns.」は正しい比較の文である。", False, "比較対象の主語 The wages が複数形なので、受ける指示代名詞も that ではなく those にしなければならない。"),
        tf(u, 2, "「We spent two weeks in Lisbon, where we enjoyed historic trams and coastal views.」は正しい非制限用法の文である。", True, "カンマの後ろで場所（Lisbon）を説明する非制限用法の関係副詞 where の正しい使い方である。"),
        tf(u, 2, "「Give this spare ticket to whomever arrives at the stadium gate first.」は文法的に正しい英文である。", False, "関係節「~ arrives at the stadium gate first」の中で主語の働きをしているため、to の後ろであっても主格の whoever を使わなければならない。"),
        tf(u, 2, "「This dictionary is the exact same as the one our English teacher uses in class.」は正しい表現である。", True, "the same + 名詞 / 代名詞 + as ~ で「〜と同じ…」（exact で強調可）を表す正しい表現である。"),
        tf(u, 2, "「There were no less than twelve broken windows, meaning only a few were broken.」は正しい解釈である。", False, "no less than ~ は「〜もの（多さ）」を表す（少なさの「たった〜しか」は no more than）。また可算名詞には通常 no fewer than を使う。"),
        tf(u, 2, "「What was worse, the heavy rain started pouring just as we reached the campsite.」は正しい挿入表現である。", True, "what is / was worse で「さらに悪いことには」を表す関係代名詞 what の慣用表現として正しい。"),
        tf(u, 2, "「The house in that my grandparents lived for fifty years was renovated last spring.」は正しい英文である。", False, "前置詞の直後（in ~）に関係代名詞 that を置くことはできない。in which とするか、that を使うなら in を節末へ回す。"),
        tf(u, 2, "「You may invite whoever you like to our annual autumn barbecue party.」の whoever は目的格の意味でも口語で広く容認される。", True, "目的格の位置（you like の目的語）では本来 whomever だが、現代英語では whoever も広く正しく用いられる。"),
        tf(u, 2, "「Whichever path you choose, remember to stay hydrated along the climb.」は正しい複合関係形容詞の文である。", True, "Whichever + 名詞（path）で「どの道を選ぼうとも」を表す正しい表現である。"),
        tf(u, 2, "「He is senior than all the other engineers in the software development department.」は正しい英文である。", False, "senior はラテン比較級なので than ではなく前置詞 to を用いる（senior to ~）。"),

        # === 難易度3: 68問 (選択32, 記述18, ○×18) ===
        # --- 選択 (32問) ---
        mc(u, 3, "空所に当てはまる最も適切な語を選べ。\nA dolphin is (   ) a fish than a bat is a bird.", "no more", ("not more", "no less", "not less"), "「A is no more B than C is D」（鯨の構文）：「CがDでないのと同様、AもBではない」を表す。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is not (   ) a strict critic as a patient mentor who encourages young writers.", "so much", ("as much", "so many", "no more"), "not so much A as B で「AというよりはむしろB」。"),
        mc(u, 3, "文脈に合うように、空所に入る最も適切な語を選べ。\nReading good literature is to the mind (   ) healthy exercise is to the body.", "what", ("which", "that", "as"), "A is to B what C is to D で「AのBに対する関係は、CのDに対する関係と同じだ」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nShe knew (   ) to trust an anonymous message asking for her bank password.", "better than", ("more than", "rather than", "sooner than"), "know better than to V で「〜するほど愚かではない（〜しないだけの分別がある）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nI like this quiet mountain town (   ) because it has preserved its historic wooden streets.", "all the more", ("none the more", "all the less", "not the less"), "all the + 比較級 + (for / because ~) で「〜なのでなおさら・いっそう…だ」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nHe is (   ) happy for having failed the first audition; he keeps practicing cheerfully.", "none the less", ("all the more", "no more", "not the less"), "none the + 比較級 + for ~ で「〜にもかかわらず少しも…が減らない（それでもやはり…だ）」。none the less happy = 少しも不幸せになっていない（相変わらず前向きだ）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThe old professor, (   ) I thought had already retired, gave a brilliant guest lecture yesterday.", "who", ("whom", "which", "that"), "I thought が関係節内に挿入された「連鎖関係詞節」。後ろの動詞 had retired の主語となるため目的格 whom ではなく主格 who を使う。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe museum holds over five hundred ancient ceramics, the majority (   ) date back to the Edo period.", "of which", ("of them", "whose", "which of"), "カンマでつなぐ非制限用法であり先行詞が物（ceramics）なので、the majority of which を用いる（of them にするなら接続詞 and が必要）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nThere are very few students in this seminar (   ) have read that thick philosophy book.", "but", ("who", "which", "whom"), "否定語（few / no / not）を含む先行詞の後ろで「〜しない…はない（二重否定）」を表す疑似関係代名詞 but（＝ who ~ not）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nNever lend your personal laptop to strangers, (   ) carefully they promise to handle it.", "however", ("whatever", "whichever", "whenever"), "副詞 carefully を修飾して「どんなに注意深く〜しても」を表す複合関係副詞 however。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe gave me (   ) useful advice as helped me avoid making costly mistakes.", "such", ("so", "very", "the same"), "such + 名詞（不可算名詞 useful advice）+ as + 動詞 で「〜するような（それほど役に立つ）…」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nHe is (   ) a genius; rather, his success comes purely from years of steady effort.", "nothing like", ("nothing more than", "nothing less than", "more than"), "nothing like ~ で「決して〜ではない（〜とは似ても似つかない）」。nothing more than は「〜にすぎない」、nothing less than は「まさに〜」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThat tiny gesture of kindness from a stranger was (   ) a miracle to the lost traveler.", "nothing less than", ("nothing more than", "no less than", "not more than"), "nothing less than ~ で「まさに〜（〜にほかならない）」と強調を表す。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nOur team scored (   ) fewer goals this season than we did last year, despite losing two strikers.", "no", ("not", "any", "much"), "no + 比較級 は「どちらも〜でない（同様の差がない）」、あるいはここでは「昨年より少しも少なくない（＝同じくらい多い）」の強調。"),
        mc(u, 3, "次の英文の空所に入る最も適切な関係代名詞を選べ。\nWe visited an old observatory, from the roof (   ) we could see the entire city skyline.", "of which", ("whose", "of that", "which of"), "from the roof of which（＝ from whose roof）で「その屋上から」を表す所有格相当の前置詞 + 関係代名詞。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe conference room was (   ) big enough for half of the attendees who showed up.", "hardly", ("much", "far", "even"), "hardly + 原級 enough で「ほとんど〜ほど十分ではない」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\n(   ) with the scorching heat and the sudden heavy rain, our outdoor survey took twice as long.", "What", ("Which", "That", "As"), "What with A and (what with) B で「AやらBやらで（いろいろな原因が重なって）」。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThis antique pocket watch is (   ) a family heirloom; it has been passed down for four generations.", "what is called", ("what is worse", "what is more", "what we say"), "what is called ~（または what we call ~）で「いわゆる〜」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nThe new solar panels are efficient, and (   ), they require almost no maintenance.", "what is more", ("what is worse", "what is called", "to say nothing of"), "what is more で「おまけに・その上さらに」（良い内容の追加）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nShe is not the cheerful, optimistic person (   ) she used to be ten years ago.", "that", ("who", "which", "whom"), "補語（be動詞の後ろの C）の位置に立つ先行詞 person の関係代名詞には、人であっても who ではなく that（または省略）を使う。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nHe ran much faster (   ) was safe along the wet cobblestone street.", "than", ("as", "which", "that"), "比較級 + than + (主語省略) + 動詞 の疑似関係代名詞 than（安全である限度を超えて速く走った）。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nI have never met a musician who is (   ) talented as she is at playing both cello and piano.", "half as", ("as half", "twice more", "so twice"), "half as + 原級 + as で「〜の半分の…」。倍数の位置（as の直前）に注意。"),
        mc(u, 3, "次の英文の空所に入る最も適切な関係詞を選べ。\nTake (   ) seat happens to be closest to the front screen during the presentation.", "whichever", ("however", "whoever", "whenever"), "後ろの名詞 seat を修飾し「どの席でも〜な方」を表す複合関係形容詞 whichever。"),
        mc(u, 3, "空所に入る最も適切な表現を選べ。\nThe instructions were (   ) clear; on the contrary, they left every participant confused.", "far from", ("not more than", "more or less", "at most"), "far from + 形容詞 で「〜からはほど遠い（決して〜ではない）」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な語を選べ。\nHe is (   ) a scholar than a businessman, always prioritizing quick profits over research.", "more", ("rather", "better", "sooner"), "more A than B で「BというよりはむしろAだ」（同一人物の性質の比較：学者というより実業家）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThe painting is (   ) less valuable because of the tiny scratch on the wooden frame.", "none the", ("all the", "much the", "even the"), "none the + 比較級 + because ~ で「〜のせいで少しも…（価値が下がる）ことはない」。"),
        mc(u, 3, "次の英文の空所に入る最も適切な表現を選べ。\nShe owns twice (   ) reference books on medieval history as our local library does.", "as many", ("so many", "as much", "more"), "「倍数 + as + many + 複数名詞 + as」の語順（twice as many ... as）。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nThis mountain path is steeper by (   ) than the route we took yesterday morning.", "far", ("much", "even", "lot"), "比較級の前後に置く強調語 by far（「はるかに・断然」；much/even は前置のみで by と組まない）。"),
        mc(u, 3, "次の英文の空所に入る最も適切な関係詞を選べ。\nThe village (   ) we stayed during our cycling tour had no traffic lights at all.", "in which", ("which", "that", "what"), "自動詞 stayed の後ろに前置詞がないため、関係副詞 where に相当する「前置詞 + 関係代名詞（in which）」が必要。"),
        mc(u, 3, "空所に入る最も適切な語を選べ。\nHe is a man of great integrity, (   ) all his colleagues deeply respect.", "whom", ("whose", "which", "what"), "カンマの後の非制限用法で先行詞が人（a man）、respect の目的語となるため目的格 whom（または who）を選ぶ。"),
        mc(u, 3, "関係代名詞の連鎖節・非制限用法：次の4つの英文のうち、文法的に正しいものを1つ選べ。", "The candidate who I believe will win the election has twenty years of experience.", ("The candidate whom I believe will win the election has twenty years of experience.", "The project failed, that disappointed all the team members.", "We visited a botanical garden, its greenhouse was built in 1890."), "I believe が挿入された連鎖関係詞節では後ろの will win の主語が必要なため主格 who が正しい（whom は不可）。また非制限用法に that や接続詞なしの its は使えない。"),
        mc(u, 3, "原級・比較級・最上級の表現ルールに照らし、次の4つの英文から誤文を1つ選べ。", "No other athlete in our high school can run as faster as Ken.", ("No other athlete in our high school can run as fast as Ken.", "Ken can run faster than any other athlete in our high school.", "Ken is the fastest runner of all the athletes in our high school."), "as ~ as の間には比較級ではなく原級（fast）を置かなければならない。"),

        # --- 記述 (18問) ---
        wr(u, 3, "「読書が心に対する関係は、運動が体に対する関係と同じだ」となるように、空所に関係代名詞1語を入れよ。\nReading is to the mind (   ) physical exercise is to the body.", "what", "A is to B what C is to D で「AのBに対する関係は、CのDに対する関係と同じだ」。"),
        wr(u, 3, "「彼は政治家というよりはむしろ学者だ」となるように、not so much A as B ではなく空所に4文字の英語1語を入れよ。\nHe is (   ) a scholar than a politician.", "more", "more A than B で「BというよりはむしろAだ」。"),
        wr(u, 3, "「馬が魚でないのと同様に、クジラも魚ではない」となるように、空所に英語2語を入れよ。\nA whale is (   ) a fish than a horse is.", "no more", "A is no more B than C is D（鯨の構文）で「CがDでないのと同様、AもBではない」。"),
        wr(u, 3, "「彼はそのような詐欺メールに引っかかるほど愚かではない（分別がある）」となるように、空所に英語2語を入れよ。\nHe knows (   ) to click on a suspicious link in an unknown email.", "better than", "know better than to V で「〜するほど愚かではない（〜しないだけの分別がある）」。"),
        wr(u, 3, "「困難を乗り越えて達成したからこそ、その成功はなおさら素晴らしい」となるように、空所に英語3語を入れよ。\nThe victory is (   ) wonderful because our team overcame so many hardships.", "all the more", "all the + 比較級 + because ~ で「〜なのでなおさら…だ」。"),
        wr(u, 3, "「彼は失敗したにもかかわらず、少しも落胆していない（相変わらず前向きだ）」となるように、空所に英語3語を入れよ。\nHe is (   ) cheerful despite missing the final cut for the team.", "none the less", "none the less + 形容詞 で「それでもやはり・〜にもかかわらず少しも減らず」。"),
        wr(u, 3, "「私が正直だと思うその少年が、財布を拾って警察に届けた」となるように、連鎖関係詞節の空所に主格の関係代名詞1語を入れよ。\nThe boy (   ) I think is completely honest found the wallet and turned it in.", "who", "I think が挿入されており、後ろの is の主語となるため目的格 whom ではなく主格 who を入れる（that も可だが標準は who）。", ["that"]),
        wr(u, 3, "「この町には50軒以上の書店があり、その大部分が古書店だ」となるように、前置詞 + 関係代名詞の空所に英語2語を入れよ。\nThis neighborhood has fifty bookstores, most (   ) specialize in secondhand books.", "of which", "先行詞が物（bookstores）で非制限用法のため most of which を使う。"),
        wr(u, 3, "「このクラスの生徒でその有名な詩を知らない者はほとんどいない」となるように、疑似関係代名詞 b で始まる1語を入れよ。\nThere are very few students in this school (   ) know that famous haiku.", "but", "否定語（few / no）を含む先行詞の後ろで「〜しない…はない」を表す疑似関係代名詞 but。"),
        wr(u, 3, "「極度の暑さやら高い湿度やらで、私たちの作業はなかなか進まなかった」となるように、空所に W で始まる英語1語を入れよ。\n(   ) with the extreme heat and the high humidity, we made slow progress.", "What", "What with A and (what with) B で「AやらBやらで」。"),
        wr(u, 3, "「この映画は単なる娯楽以上のものであり、深い歴史的教訓を含んでいる」となるように、空所に英語2語を入れよ。\nThis documentary film is (   ) mere entertainment; it carries a deep historical lesson.", "more than", "more than + 名詞 で「単なる〜以上のもの」。"),
        wr(u, 3, "「その古い屋敷は彼女の祖母が住んでいた場所だが、今や博物館になっている」となるように、前置詞 + 関係代名詞の2語を入れよ。\nThe historic mansion (   ) her grandmother lived has been turned into a museum.", "in which", "自動詞 lived の場所を表す「前置詞 + 関係代名詞」は in which（または at which / where だが「前置詞+関係代名詞の2語」と指定する）。", ["at which"]),
        wr(u, 3, "「彼女は以前のような無邪気な子どもではもはやない」となるように、補語の位置に立つ先行詞を受ける関係代名詞1語（who ではなく無生物にも使う語）を入れよ。\nShe is no longer the carefree child (   ) she used to be.", "that", "be動詞の補語となる先行詞（the carefree child）には人であっても関係代名詞 that を用いる。"),
        wr(u, 3, "「私たちの学校には、女子生徒の2倍の数の男子生徒がいる」となるように、空所に英語2語を入れよ。\nThere are twice (   ) male students as female students in this engineering program.", "as many", "可算名詞（male students）の倍数は「twice as many + 複数名詞 + as」で表す。"),
        wr(u, 3, "「この新しく建てられたホールは古い講堂よりもはるかに（断然）広い」となるように、比較級を後ろから強める英語2語を入れよ。\nThis newly built hall is larger (   ) than the old auditorium.", "by far", "比較級の前後に置く強調表現 by far（「はるかに・断然」）。"),
        wr(u, 3, "「そのビストロの料理はおいしいし、おまけに値段も手頃だ」となるように、空所に英語3語を入れよ。\nThe dishes at that bistro are delicious, and (   ), the prices are quite reasonable.", "what is more", "what is more で「その上さらに・おまけに」。"),
        wr(u, 3, "「彼の慌ただしい説明は新入社員にとって決して分かりやすいとは言えなかった」となるように、空所に英語2語を入れよ。\nHis rushed explanation was (   ) clear to the new trainees.", "far from", "far from + 形容詞 で「決して〜ではない（〜からはほど遠い）」。"),
        wr(u, 3, "「手術後の彼女の急速な回復はまさに奇跡にほかならなかった」となるように、空所に英語3語を入れよ。\nHer rapid recovery after the surgery was (   ) a miracle.", "nothing less than", "nothing less than ~ で「まさに〜（〜にほかならない）」。"),

        # --- ○× (18問) ---
        tf(u, 3, "「A whale is no more a fish than a horse is.」は「馬が魚でないのと同様に、クジラも魚ではない」という意味の正しい英文である。", True, "A is no more B than C is D（鯨の構文）は、両方とも否定（「CがDでないのと同様、AもBでない」）を表す正しい構文である。"),
        tf(u, 3, "「He is not so much a musician as a composer.」は「彼は作曲家というよりはむしろ音楽家だ」という意味である。", False, "not so much A as B は「AというよりはむしろB（＝ more B than A）」を意味するため、「音楽家というよりはむしろ作曲家だ」が正しい。"),
        tf(u, 3, "「The artist whom I thought lived in Kyoto actually moved to Kanazawa last year.」は連鎖関係詞節として正しい英文である。", False, "I thought は挿入節であり、関係代名詞は後ろの動詞 lived の主語を務めるため、whom ではなく主格の who を使わなければならない。"),
        tf(u, 3, "「I love this coastal town all the more because the local people are so welcoming.」は正しい英文である。", True, "all the + 比較級 + because ~ で「〜なのでなおさら…だ」を表す正しい構文である。"),
        tf(u, 3, "「She knows better than to argue with someone who refuses to listen to facts.」は「言い争うほど愚かではない」を意味する正しい文である。", True, "know better than to V で「〜するほど愚かではない（〜しないだけの分別がある）」を表す正しい慣用表現である。"),
        tf(u, 3, "「Thirty scholars attended the symposium, half of them came from European universities.」はカンマだけで2文をつないだ正しい英文である。", False, "等位接続詞 and がないため、非制限用法の関係代名詞を用いて「half of whom」としなければならない（of them なら and が必要）。"),
        tf(u, 3, "「There is no rule but has some exceptions.」は「例外のない規則はない」を意味する疑似関係代名詞 but の正しい文である。", True, "否定語を含む先行詞の後ろで「〜しない…はない（＝ that does not have ...）」を表す疑似関係代名詞 but の正しい用法である。"),
        tf(u, 3, "「Water is to fish what air is to human beings.」は「水と魚の関係は、空気と人間の関係と同じだ」を表す正しい文である。", True, "A is to B what C is to D の構文で、比喩的な類比関係を表す正しい英文である。"),
        tf(u, 3, "「He is no less a writer than his famous father.」は「彼は有名な父親に劣らず立派な作家だ」を意味する正しい英文である。", True, "no less A than B（〜に劣らず…だ）の正しい用法である。"),
        tf(u, 3, "「We visited an old castle, on the top which stood a tall stone watchtower.」は正しい前置詞 + 関係代名詞の語順である。", False, "「その頂上に」とするには名詞 the top と which の間に前置詞 of が必要であり、「on the top of which」としなければならない。"),
        tf(u, 3, "「No matter how fast technology advances, human empathy remains irreplaceable.」は「However fast technology advances, ...」と言い換えられる。", True, "譲歩を表す複合関係副詞 However + 形容詞/副詞 は「No matter how + 形容詞/副詞」と意味・用法が同じである。"),
        tf(u, 3, "「She is no longer the shy girl who she used to be five years ago.」は標準的な文法として正しい。", False, "関係代名詞が先行詞（the shy girl）を通じて be動詞の補語（C）になる場合は、人であっても who ではなく that（または省略）を使うのが標準である。"),
        tf(u, 3, "「What with the train delay and the heavy luggage, we arrived exhausted.」は「電車の遅れやら重い荷物やらで」を表す正しい表現である。", True, "What with A and (what with) B で「AやらBやらで」を表す正しい慣用表現である。"),
        tf(u, 3, "「This essay is far from satisfactory; you need to check your supporting evidence again.」は正しい英文である。", True, "far from + 形容詞/名詞 で「決して〜ではない（〜からはほど遠い）」を表す正しい表現である。"),
        tf(u, 3, "「He spent twice as many money on rare books as his older brother did.」は正しい比較構文である。", False, "money は不可算名詞であるため、many ではなく much を用いて「twice as much money as ...」としなければならない。"),
        tf(u, 3, "「The mountain climbers reached the ridge much earlier than was expected by the base camp.」は正しい疑似関係代名詞 than の文である。", True, "比較級 + than + 動詞 で「予想されていたよりも…」を表す疑似関係代名詞 than の正しい用法である。"),
        tf(u, 3, "「She gave the stray cat none the less care just because it looked scruffy.」は「みすぼらしいからといって世話を減らすことはしなかった」を表す。", True, "none the less + 名詞/形容詞 で「（悪い条件にもかかわらず）少しも減らない・変わらず」を表す正しい表現である。"),
        tf(u, 3, "「This small town is what is calling a hidden gem among seasoned travelers.」は正しい関係代名詞 what の文である。", False, "「いわゆる〜」は受動態の「what is called ~（または what we call ~）」としなければならない（calling は誤り）。"),
    ]
    return items


def build_all() -> list[dict]:
    """全単元の問題を統合し、IDを付与して返す。"""
    raw = _build_u1() + _build_u2() + _build_u3() + _build_u4()
    questions: list[dict] = []
    for idx, item in enumerate(raw, start=1):
        ordered = {
            "id": f"bk-{SUBJECT_ID}-{idx:04d}",
            "subjectId": item["subjectId"],
            "unitId": item["unitId"],
            "type": item["type"],
            "difficulty": item["difficulty"],
            "question": item["question"],
            "answer": item["answer"],
        }
        if "choices" in item:
            ordered["choices"] = item["choices"]
        if "alternativeAnswers" in item:
            ordered["alternativeAnswers"] = item["alternativeAnswers"]
        ordered["explanation"] = item["explanation"]
        questions.append(ordered)
    return questions


def validate(questions: list[dict], check_target_totals: bool = True) -> None:
    """subjects.json・既存4ファイル・Handwriting.normalizeAnswer() で厳格検証を行う。"""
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
                if re.search(rf"\b{re.escape(q['answer'].strip().lower())}\b", q["question"].lower()):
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
