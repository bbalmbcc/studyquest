#!/usr/bin/env python3
"""
Manabits パフォーマンス最適化用バンドル生成・検証スクリプト

既存の 24 個の `data/questions*.json`、3 個の `data/vocab_*.json`、`data/references.json` を
一切変更せずに、以下の派生ファイルを生成・検証する（UTF-8 BOM なし）。
  - data/question_manifest.json
  - data/bundles/subject_<subjectId>.json (単語帳以外の 20 教科)
  - data/references_index.json
  - data/references_cat_{math,english,japanese,chemistry,biology,info,rekishi,sekaishi,koukyou}.json

Usage:
    python generators/build_perf_bundles.py          # 派生ファイルを生成し検証する
    python generators/build_perf_bundles.py --check  # 既存派生ファイルの整合性を検証のみ
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
BUNDLES_DIR = DATA_DIR / "bundles"
MANIFEST_PATH = DATA_DIR / "question_manifest.json"
REF_INDEX_PATH = DATA_DIR / "references_index.json"
REF_CAT_PREFIX = "references_cat_"

# script.js の既存ロード順序と一致させる（重複 ID は先着優先）
BASE_AND_EXTRA_QUESTION_FILES: list[str] = [
    "data/questions.json",
    "data/questions_common_test.json",
    "data/questions_science_past.json",
    "data/questions_highschool.json",
    "data/questions_bank_math1.json",
    "data/questions_bank_mathA.json",
    "data/questions_bank_math2.json",
    "data/questions_bank_mathB.json",
    "data/questions_bank_mathC.json",
    "data/questions_bank_gendai.json",
    "data/questions_bank_gengo.json",
    "data/questions_bank_ronri_kokugo.json",
    "data/questions_bank_bungaku.json",
    "data/questions_bank_koten.json",
    "data/questions_bank_kagaku.json",
    "data/questions_bank_seibutsu.json",
    "data/questions_bank_joho.json",
    "data/questions_bank_eigo_c1.json",
    "data/questions_bank_eigo_c2.json",
    "data/questions_bank_ronri_e1.json",
    "data/questions_bank_ronri_e2.json",
    "data/questions_bank_rekishi.json",
    "data/questions_bank_sekaishi.json",
    "data/questions_bank_koukyou.json",
]

VOCAB_BOOK_FILES: dict[str, str] = {
    "target1900": "data/vocab_target1900.json",
    "eiken_pre1_ex": "data/vocab_eiken_pre1_ex.json",
    "kobun330": "data/vocab_kobun330.json",
}

REF_CATEGORIES: tuple[str, ...] = (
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

# RefEnglishUI.renderPreview が 2〜3 行プレビューに formulas[1..2] を参照する項目数
ENGLISH_PREVIEW_NEEDED_FORMULAS: dict[str, int] = {
    "eng-relative": 3,
    "eng-subjunctive": 3,
    "eng-inversion": 3,
    "eng-tense-inf": 3,
    "eng-ext-subjunctive-present": 3,
    "eng-ext-verbals-nuance": 2,
    "eng-ext-relative-adv": 2,
    "exp2-eng-essay-template": 3,
    "exp2-eng-dialogue-listening": 3,
    "exp2-eng-tense-voice-compare": 3,
}


def read_json_no_bom(path: Path) -> Any:
    """UTF-8 BOM が無いことを検証しつつ JSON を読み込む。"""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"UTF-8 BOM detected in {path}")
    return json.loads(raw.decode("utf-8"))


def write_json_compact(path: Path, data: Any) -> None:
    """UTF-8 BOM なしのコンパクト JSON として書き出す。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path.write_bytes(text.encode("utf-8"))


def extract_id_prefix(qid: str) -> str:
    """問題 ID から教科特定用の接頭辞を抽出する。"""
    parts = qid.split("-")
    if parts[0] in ("bk", "ct", "hs", "sc") and len(parts) >= 2:
        return f"{parts[0]}-{parts[1]}"
    return parts[0]


def build_expected_artifacts() -> dict[Path, Any]:
    """ソース JSON から生成すべき全派生アーティファクトを構築する。"""
    subjects_json = read_json_no_bom(DATA_DIR / "subjects.json")
    subjects = subjects_json.get("subjects", [])
    subject_ids_ordered = [s["id"] for s in subjects]

    # 全 24 個の data/questions*.json がリストと一致することを確認する
    disk_q_files = {
        f"data/{Path(p).name}" for p in glob.glob(str(DATA_DIR / "questions*.json"))
    }
    listed_q_files = set(BASE_AND_EXTRA_QUESTION_FILES)
    if disk_q_files != listed_q_files:
        missing = sorted(disk_q_files - listed_q_files)
        extra = sorted(listed_q_files - disk_q_files)
        raise RuntimeError(
            f"Question file list mismatch: missing={missing}, extra={extra}"
        )

    seen_ids: set[str] = set()
    qid_to_subject: dict[str, str] = {}
    questions_by_subject: dict[str, list[dict[str, Any]]] = defaultdict(list)
    unit_totals: dict[str, int] = defaultdict(int)
    id_prefix_to_subject: dict[str, str] = {}

    for rel in BASE_AND_EXTRA_QUESTION_FILES:
        payload = read_json_no_bom(REPO_ROOT / rel)
        for q in payload.get("questions", []):
            qid = q.get("id")
            sid = q.get("subjectId")
            if not isinstance(qid, str) or not qid or not isinstance(sid, str) or not sid:
                continue
            if qid in seen_ids:
                continue
            seen_ids.add(qid)
            qid_to_subject[qid] = sid
            questions_by_subject[sid].append(q)
            uid = q.get("unitId")
            if isinstance(uid, str) and uid:
                unit_totals[uid] += 1
            pref = extract_id_prefix(qid)
            existing = id_prefix_to_subject.get(pref)
            if existing and existing != sid:
                raise RuntimeError(
                    f"Ambiguous ID prefix {pref!r}: {existing} vs {sid}"
                )
            id_prefix_to_subject[pref] = sid

    subject_counts: dict[str, int] = {}
    subject_bundles: dict[str, str] = {}
    outputs: dict[Path, Any] = {}

    # 通常 20 教科バンドル
    for sid in sorted(questions_by_subject.keys()):
        qs = questions_by_subject[sid]
        subject_counts[sid] = len(qs)
        rel_bundle = f"data/bundles/subject_{sid}.json"
        subject_bundles[sid] = rel_bundle
        outputs[REPO_ROOT / rel_bundle] = {
            "subjectId": sid,
            "count": len(qs),
            "questions": qs,
        }

    # 単語帳 3 教科は既存 JSON を参照し、重複ファイルを作らない
    for sid, vrel in VOCAB_BOOK_FILES.items():
        vdata = read_json_no_bom(REPO_ROOT / vrel)
        units = vdata.get("units") or {}
        total_words = sum(len(items) for items in units.values())
        # script.js の buildVocabBookQuestions と同等に 1 語あたり 6 問生成（4 語以上時）
        multiplier = 6 if total_words >= 4 else 0
        subject_counts[sid] = total_words * multiplier
        subject_bundles[sid] = vrel
        id_prefix_to_subject[sid] = sid
        for uid, items in units.items():
            unit_totals[uid] = len(items) * multiplier

    # 全教科がマニフェストに含まれていることを確認
    missing_subjects = [sid for sid in subject_ids_ordered if sid not in subject_counts]
    if missing_subjects:
        raise RuntimeError(f"Subjects missing from manifest: {missing_subjects}")

    manifest = {
        "version": 1,
        "totalQuestions": sum(subject_counts.values()),
        "subjectCounts": dict(sorted(subject_counts.items())),
        "unitTotals": dict(sorted(unit_totals.items())),
        "subjectBundles": dict(sorted(subject_bundles.items())),
        "idPrefixToSubject": dict(sorted(id_prefix_to_subject.items())),
    }
    outputs[MANIFEST_PATH] = manifest

    # references.json の軽量インデックスとカテゴリ別詳細データ
    refs_json = read_json_no_bom(DATA_DIR / "references.json")
    categories = refs_json.get("categories", [])
    ref_items = refs_json.get("items", [])
    version = refs_json.get("version", 1)

    index_items: list[dict[str, Any]] = []
    by_cat: dict[str, list[dict[str, Any]]] = {cat: [] for cat in REF_CATEGORIES}

    for item in ref_items:
        cat = item.get("category")
        if cat not in by_cat:
            raise RuntimeError(f"Unexpected reference category {cat!r} in {item.get('id')}")
        by_cat[cat].append(item)

        formulas = item.get("formulas") or []
        if cat == "english":
            need_k = ENGLISH_PREVIEW_NEEDED_FORMULAS.get(item.get("id", ""), 1)
            exprs = [
                f.get("expr", "")
                for f in formulas[:need_k]
                if isinstance(f, dict) and f.get("expr")
            ]
            if len(exprs) <= 1:
                preview: Any = exprs[0] if exprs else ""
            else:
                preview = exprs
        else:
            preview = (
                formulas[0].get("expr", "")
                if formulas and isinstance(formulas[0], dict)
                else ""
            )

        qids = item.get("questionIds") or []
        item_subject_ids: list[str] = []
        seen_sids: set[str] = set()
        for qid in qids:
            sid = qid_to_subject.get(qid)
            if not sid:
                pref = extract_id_prefix(str(qid))
                sid = id_prefix_to_subject.get(pref)
            if sid and sid not in seen_sids:
                seen_sids.add(sid)
                item_subject_ids.append(sid)

        index_items.append({
            "id": item["id"],
            "category": cat,
            "subjectName": item.get("subjectName", ""),
            "unitName": item.get("unitName", ""),
            "title": item.get("title", ""),
            "subtitle": item.get("subtitle", ""),
            "preview": preview,
            "keywords": item.get("keywords", []),
            "questionIds": qids,
            "subjectIds": item_subject_ids,
        })

    outputs[REF_INDEX_PATH] = {
        "version": version,
        "categories": categories,
        "items": index_items,
    }

    for cat in REF_CATEGORIES:
        outputs[DATA_DIR / f"{REF_CAT_PREFIX}{cat}.json"] = {
            "version": version,
            "category": cat,
            "count": len(by_cat[cat]),
            "items": by_cat[cat],
        }

    return outputs


def validate_outputs(expected: dict[Path, Any]) -> list[str]:
    """ディスク上の生成済みファイルが期待データと厳密一致・BOM無しであることを検証する。"""
    errors: list[str] = []

    for path, exp_data in sorted(expected.items()):
        rel = path.relative_to(REPO_ROOT).as_posix()
        if not path.exists():
            errors.append(f"Missing generated file: {rel}")
            continue
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"UTF-8 BOM detected: {rel}")
            continue
        try:
            actual = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in {rel}: {exc}")
            continue
        if actual != exp_data:
            errors.append(f"Content mismatch (stale file): {rel}")

    # 余分な古いバンドルファイルが残っていないことも確認する
    if BUNDLES_DIR.exists():
        expected_bundle_names = {
            p.name for p in expected if p.parent == BUNDLES_DIR
        }
        for actual_file in sorted(BUNDLES_DIR.glob("*.json")):
            if actual_file.name not in expected_bundle_names:
                errors.append(f"Unexpected extra bundle file: data/bundles/{actual_file.name}")

    # マニフェストの整合性チェック
    manifest = expected[MANIFEST_PATH]
    if len(manifest["subjectBundles"]) != 23:
        errors.append(f"Expected 23 subjectBundles, got {len(manifest['subjectBundles'])}")
    non_vocab_total = sum(
        cnt for sid, cnt in manifest["subjectCounts"].items()
        if sid not in VOCAB_BOOK_FILES
    )
    if non_vocab_total != 20000:
        errors.append(f"Expected 20000 non-vocab questions, got {non_vocab_total}")

    # references_index に重い詳細フィールドが含まれていないことを確認
    ref_index = expected[REF_INDEX_PATH]
    forbidden_heavy_keys = {"formulas", "steps", "proofs", "example", "summary", "tips"}
    for it in ref_index["items"]:
        leaked = forbidden_heavy_keys.intersection(it.keys())
        if leaked:
            errors.append(f"Heavy fields {sorted(leaked)} leaked into references_index item {it.get('id')}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build and validate performance lazy-load bundles and manifests."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate existing generated files without modifying disk",
    )
    args = parser.parse_args()

    expected = build_expected_artifacts()
    if not args.check:
        for path, data in expected.items():
            write_json_compact(path, data)

    errors = validate_outputs(expected)
    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    manifest = expected[MANIFEST_PATH]
    ref_index = expected[REF_INDEX_PATH]
    manifest_kb = MANIFEST_PATH.stat().st_size / 1024
    ref_idx_kb = REF_INDEX_PATH.stat().st_size / 1024
    mode = "CHECK" if args.check else "BUILD"
    print(
        f"[PASS] [{mode}] manifest={manifest_kb:.2f}KB "
        f"({len(manifest['subjectBundles'])} subjects, {manifest['totalQuestions']} total Qs incl vocab), "
        f"references_index={ref_idx_kb:.2f}KB ({len(ref_index['items'])} items)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
