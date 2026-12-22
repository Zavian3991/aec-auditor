from datetime import date
from decimal import Decimal
import pytest

from auditor import audit_packet
from schemas import COICertificate, ConsultantInvoice


def make_invoice(total: str = "5750.50") -> ConsultantInvoice:
    return ConsultantInvoice(
        vendor_name="Apex Structural Engineering LLC",
        invoice_number="INV-2026-041",
        project_code="PRJ-104",
        invoice_date=date(2026, 12, 15),
        line_items=[
            {"description": "Structural Review - Phase 2", "amount": "4500.00"},
            {"description": "On-Site Steel Inspection", "amount": "1250.50"},
        ],
        total_amount=Decimal(total),
    )


def make_coi(expiry: date = date(2027, 6, 30), gl_limit: str = "2000000.00") -> COICertificate:
    return COICertificate(
        vendor_name="Apex Structural Engineering LLC",
        policy_number="GL-998877",
        general_liability_limit=Decimal(gl_limit),
        expiration_date=expiry,
    )


# Golden dataset: (case_name, invoice, coi, budget, expected_status, expected_reason_code)
GOLDEN_CASES = [
    ("happy_path", make_invoice(), make_coi(), Decimal("10000.00"), "APPROVED", None),
    ("math_mismatch", make_invoice(total="9999.99"), make_coi(), Decimal("20000.00"), "FLAGGED", "MATH_MISMATCH"),
    ("over_budget", make_invoice(), make_coi(), Decimal("4000.00"), "FLAGGED", "OVER_BUDGET"),
    ("missing_coi", make_invoice(), None, Decimal("10000.00"), "FLAGGED", "MISSING_COI"),
    ("expired_coi", make_invoice(), make_coi(expiry=date(2025, 1, 1)), Decimal("10000.00"), "FLAGGED", "EXPIRED_COI"),
    ("low_coverage", make_invoice(), make_coi(gl_limit="500000.00"), Decimal("10000.00"), "FLAGGED", "LOW_COVERAGE"),
]


@pytest.mark.parametrize(
    "case_name, invoice, coi, budget, expected_status, expected_code",
    GOLDEN_CASES,
    ids=[case[0] for case in GOLDEN_CASES],
)
def test_audit_golden_dataset(case_name, invoice, coi, budget, expected_status, expected_code):
    result = audit_packet(invoice, coi, remaining_budget=budget, today=date(2026, 12, 23))

    assert result.status == expected_status
    if expected_code is None:
        assert result.reasons == []
    else:
        assert any(expected_code in r for r in result.reasons)