import json
import time
from datetime import date
from decimal import Decimal
from pathlib import Path
import pytest

from extractor import extract_invoice

GT_PATH = Path("data/eval_dataset/ground_truth.jsonl")
CASES = [json.loads(line) for line in GT_PATH.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_vision_extraction_accuracy(case):
    start = time.perf_counter()
    result = extract_invoice(case["file"])
    latency = time.perf_counter() - start

    exp = case["expected"]
    print(f"\n[{case['id']}] latency={latency:.2f}s | extracted_total={result.total_amount}")

    assert result.invoice_number.strip().upper() == exp["invoice_number"].upper()
    assert result.project_code == exp["project_code"]
    assert result.invoice_date == date.fromisoformat(exp["invoice_date"])
    assert result.total_amount == Decimal(exp["total_amount"])
    assert [item.amount for item in result.line_items] == [
        Decimal(a) for a in exp["line_item_amounts"]
    ]