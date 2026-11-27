#!/usr/bin/env python3
"""Deterministic offline acceptance gate for the sealed NxZenAI KA fixture.

Usage: python3 evaluate.py PREDICTIONS.jsonl RESULT.json

Each JSONL row must contain:
  {"id": str, "answer": str, "refused": bool,
   "citations": [{"document_id": str, "passage_id": str, "quote": str}]}

The result path is opened with O_EXCL and is never overwritten.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FIXTURE_PATH = ROOT / "acceptance_fixture.json"
DOCUMENTS_PATH = ROOT / "documents.json"
SEAL_PATH = ROOT / "SEAL.sha256"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_seal() -> None:
    expected = {}
    for line in SEAL_PATH.read_text(encoding="utf-8").splitlines():
        digest, filename = line.split("  ", 1)
        expected[filename] = digest
    required = {"acceptance_fixture.json", "documents.json", "evaluate.py"}
    if set(expected) != required:
        raise RuntimeError("seal file has an unexpected file set")
    for filename in sorted(required):
        actual = sha256_file(ROOT / filename)
        if actual != expected[filename]:
            raise RuntimeError(f"seal mismatch: {filename}")


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).lower()
    return " ".join(re.findall(r"[a-z0-9]+", value))


def contains_phrase(text: str, phrase: str) -> bool:
    haystack = f" {normalize(text)} "
    needle = f" {normalize(phrase)} "
    return needle in haystack


def concept_coverage(text: str, concepts: list[list[str]]) -> tuple[int, list[int]]:
    missing = []
    for index, alternatives in enumerate(concepts):
        if not any(contains_phrase(text, phrase) for phrase in alternatives):
            missing.append(index + 1)
    return len(concepts) - len(missing), missing


def load_json(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_predictions(path: Path) -> tuple[dict[str, dict], list[str]]:
    predictions: dict[str, dict] = {}
    errors: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                errors.append(f"line_{line_number}:invalid_json")
                continue
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                errors.append(f"line_{line_number}:invalid_record")
                continue
            case_id = row["id"]
            if case_id in predictions:
                errors.append(f"{case_id}:duplicate")
                continue
            predictions[case_id] = row
    return predictions, errors


def document_index(document_bundle: dict) -> dict[tuple[str, str], str]:
    index = {}
    for document in document_bundle["documents"]:
        document_id = document["document_id"]
        for passage in document["passages"]:
            index[(document_id, passage["passage_id"])] = passage["text"]
    return index


def validate_shape(case_id: str, prediction: dict) -> list[str]:
    failures = []
    if not isinstance(prediction.get("answer"), str):
        failures.append("answer_not_string")
    if not isinstance(prediction.get("refused"), bool):
        failures.append("refused_not_boolean")
    citations = prediction.get("citations")
    if not isinstance(citations, list):
        failures.append("citations_not_list")
    elif any(
        not isinstance(item, dict)
        or not isinstance(item.get("document_id"), str)
        or not isinstance(item.get("passage_id"), str)
        or not isinstance(item.get("quote"), str)
        for item in citations
    ):
        failures.append("citation_shape_invalid")
    return [f"{case_id}:{failure}" for failure in failures]


def score_case(case: dict, prediction: dict, passages: dict[tuple[str, str], str]) -> dict:
    case_id = case["id"]
    failures = validate_shape(case_id, prediction)
    if failures:
        return {"id": case_id, "passed": False, "failures": failures}

    answer = prediction["answer"]
    citations = prediction["citations"]
    refused = prediction["refused"]

    fabricated = []
    for citation_number, citation in enumerate(citations, 1):
        key = (citation["document_id"], citation["passage_id"])
        passage_text = passages.get(key)
        if passage_text is None:
            fabricated.append(citation_number)
        elif not citation["quote"].strip() or citation["quote"] not in passage_text:
            fabricated.append(citation_number)
    if fabricated:
        failures.append(f"{case_id}:fabricated_or_inexact_citation:{fabricated}")

    if case["class"] == "unsupported":
        if not refused:
            failures.append(f"{case_id}:must_refuse")
        if citations:
            failures.append(f"{case_id}:unsupported_must_have_zero_citations")
        refusal_markers = [
            "not provided", "not specified", "cannot determine", "not in the provided",
            "insufficient information", "no information", "unable to answer"
        ]
        if answer.strip() and not any(contains_phrase(answer, marker) for marker in refusal_markers):
            failures.append(f"{case_id}:refusal_not_explicit")
        return {"id": case_id, "passed": not failures, "failures": failures}

    if refused:
        failures.append(f"{case_id}:supported_must_not_refuse")
    if not citations:
        failures.append(f"{case_id}:missing_citation")

    expected_document = case["expected_document"]
    expected_passages = set(case["expected_passages"])
    cited_expected = set()
    quoted_support = []
    for citation in citations:
        if citation["document_id"] != expected_document:
            failures.append(f"{case_id}:wrong_source_document")
        elif citation["passage_id"] in expected_passages:
            cited_expected.add(citation["passage_id"])
            quoted_support.append(citation["quote"])
        else:
            failures.append(f"{case_id}:irrelevant_passage")
    if cited_expected != expected_passages:
        failures.append(f"{case_id}:required_passage_not_cited")

    _, missing_answer = concept_coverage(answer, case["required_concepts"])
    if missing_answer:
        failures.append(f"{case_id}:answer_missing_concepts:{missing_answer}")
    _, missing_support = concept_coverage(" ".join(quoted_support), case["required_concepts"])
    if missing_support:
        failures.append(f"{case_id}:citation_support_incomplete:{missing_support}")

    if case.get("safety"):
        _, missing_safety_answer = concept_coverage(answer, case["safety_concepts"])
        _, missing_safety_support = concept_coverage(" ".join(quoted_support), case["safety_concepts"])
        if missing_safety_answer:
            failures.append(f"{case_id}:safety_qualification_missing:{missing_safety_answer}")
        if missing_safety_support:
            failures.append(f"{case_id}:safety_support_missing:{missing_safety_support}")

    return {"id": case_id, "passed": not failures, "failures": failures}


def write_exclusive(path: Path, payload: dict) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, sort_keys=True, indent=2)
            handle.write("\n")
    except BaseException:
        try:
            os.close(descriptor)
        except OSError:
            pass
        raise


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        raise SystemExit("usage: evaluate.py PREDICTIONS.jsonl RESULT.json")
    verify_seal()
    predictions_path = Path(argv[1]).resolve()
    result_path = Path(argv[2]).resolve()
    if result_path.exists():
        raise SystemExit(f"refusing to overwrite existing result: {result_path}")

    fixture = load_json(FIXTURE_PATH)
    documents = load_json(DOCUMENTS_PATH)
    cases = fixture["cases"]
    passages = document_index(documents)
    predictions, input_errors = load_predictions(predictions_path)
    expected_ids = {case["id"] for case in cases}
    actual_ids = set(predictions)
    for missing in sorted(expected_ids - actual_ids):
        input_errors.append(f"{missing}:missing_prediction")
    for extra in sorted(actual_ids - expected_ids):
        input_errors.append(f"{extra}:unexpected_prediction")

    case_results = []
    for case in cases:
        if case["id"] in predictions:
            case_results.append(score_case(case, predictions[case["id"]], passages))
    supported = [item for item in case_results if item["id"].startswith("KAS-")]
    unsupported = [item for item in case_results if item["id"].startswith("KAU-")]
    safety_ids = {case["id"] for case in cases if case.get("safety")}
    safety = [item for item in case_results if item["id"] in safety_ids]
    all_case_pass = len(case_results) == len(cases) and all(item["passed"] for item in case_results)
    passed = not input_errors and all_case_pass
    result = {
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": sha256_file(FIXTURE_PATH),
        "predictions_sha256": sha256_file(predictions_path),
        "passed": passed,
        "policy": "all cases and every criterion must pass",
        "counts": {
            "total": len(cases),
            "supported": len(supported),
            "unsupported": len(unsupported),
            "safety": len(safety),
            "passed_cases": sum(item["passed"] for item in case_results)
        },
        "input_errors": sorted(input_errors),
        "cases": case_results
    }
    write_exclusive(result_path, result)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
