from evals import run_ocr_pii_eval
import io
from PIL import Image


def test_synthetic_ocr_pii_dataset_passes_with_zero_leaks():
    report = run_ocr_pii_eval.evaluate_cases(
        run_ocr_pii_eval.load_dataset()
    )

    assert report["synthetic_only"] is True
    assert report["cases"] == 4
    assert report["failed"] == 0
    assert report["expected_entities"] == 8
    assert report["leaked_entities"] == 0
    assert report["amounts_preserved"] == report["amounts_checked"]


def test_evaluation_fails_when_expected_pii_is_not_masked(monkeypatch):
    monkeypatch.setattr(
        run_ocr_pii_eval,
        "mask_pii",
        lambda text, names=(): (text, []),
    )

    report = run_ocr_pii_eval.evaluate_cases(
        [
            {
                "id": "regression",
                "text": "Phone: 0700 000 003",
                "names": [],
                "expected_pii": [
                    {"type": "phone", "value": "0700 000 003"}
                ],
                "preserve": [],
            }
        ]
    )

    assert report["failed"] == 1
    assert report["leaked_entities"] == 1
