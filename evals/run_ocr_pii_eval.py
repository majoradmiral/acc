"""Evaluate PII masking and amount preservation on synthetic OCR transcripts."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from typing import Any

from app.pipeline.pii import mask_pii

DEFAULT_DATASET = Path(__file__).parent / "data" / "synthetic_ocr_cases.json"


def evaluate_cases(cases: list[dict[str, Any]]) -> dict[str, Any]:
    case_results = []
    expected_entity_count = 0
    leaked_entity_count = 0
    missing_entity_count = 0
    unexpected_finding_count = 0
    preservation_checks = 0
    failed_preservation_checks = 0

    for case in cases:
        masked_text, findings = mask_pii(
            case["text"],
            names=tuple(case.get("names", ())),
        )
        expected = case.get("expected_pii", [])
        expected_types = Counter(entity["type"] for entity in expected)
        finding_types = Counter(finding.entity_type for finding in findings)
        leaked = [
            entity["type"]
            for entity in expected
            if entity["value"] in masked_text
        ]
        missing = expected_types - finding_types
        unexpected = finding_types - expected_types
        preserved = case.get("preserve", [])
        lost_amounts = [value for value in preserved if value not in masked_text]

        expected_entity_count += len(expected)
        leaked_entity_count += len(leaked)
        missing_entity_count += sum(missing.values())
        unexpected_finding_count += sum(unexpected.values())
        preservation_checks += len(preserved)
        failed_preservation_checks += len(lost_amounts)
        case_results.append(
            {
                "id": case["id"],
                "passed": not (
                    leaked or missing or unexpected or lost_amounts
                ),
                "expected_entities": len(expected),
                "leaked_entities": len(leaked),
                "missing_entity_types": sorted(missing),
                "missing_entities": sum(missing.values()),
                "unexpected_entity_types": sorted(unexpected),
                "unexpected_findings": sum(unexpected.values()),
                "amounts_preserved": len(preserved) - len(lost_amounts),
                "amounts_checked": len(preserved),
            }
        )

    return {
        "dataset_version": 1,
        "synthetic_only": True,
        "scope": "PII masking and amount preservation on OCR transcript text; not OCR accuracy",
        "cases": len(case_results),
        "passed": sum(result["passed"] for result in case_results),
        "failed": sum(not result["passed"] for result in case_results),
        "expected_entities": expected_entity_count,
        "leaked_entities": leaked_entity_count,
        "missing_entities": missing_entity_count,
        "unexpected_findings": unexpected_finding_count,
        "pii_mask_rate": (
            round(
                (expected_entity_count - leaked_entity_count)
                / expected_entity_count,
                4,
            )
            if expected_entity_count
            else 1.0
        ),
        "amounts_preserved": preservation_checks - failed_preservation_checks,
        "amounts_checked": preservation_checks,
        "amount_preservation_rate": (
            round(
                (preservation_checks - failed_preservation_checks)
                / preservation_checks,
                4,
            )
            if preservation_checks
            else 1.0
        ),
        "results": case_results,
    }


def load_dataset(path: Path = DEFAULT_DATASET) -> list[dict[str, Any]]:
    dataset = json.loads(path.read_text(encoding="utf-8"))
    if dataset.get("synthetic_only") is not True:
        raise ValueError("evaluation dataset must be explicitly marked synthetic_only")
    cases = dataset.get("cases")
    if not isinstance(cases, list):
        raise ValueError("evaluation dataset must contain a cases list")
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="JSON dataset of explicitly synthetic OCR transcript text",
    )
    args = parser.parse_args()
    report = evaluate_cases(load_dataset(args.dataset))
    print(json.dumps(report, indent=2))
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
