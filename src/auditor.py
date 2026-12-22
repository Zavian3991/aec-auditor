from datetime import date
from decimal import Decimal
from schemas import AuditResult, COICertificate, ConsultantInvoice

MIN_GL_LIMIT = Decimal("1000000.00")  # $1M minimum General Liability


def audit_packet(
    invoice: ConsultantInvoice,
    coi: COICertificate | None,
    remaining_budget: Decimal,
    today: date | None = None,
) -> AuditResult:
    reasons: list[str] = []
    check_date = today or date.today()

    # 1. Exact line-item math check (no floating-point drift)
    calculated_total = sum((item.amount for item in invoice.line_items), Decimal("0.00"))
    if calculated_total != invoice.total_amount:
        reasons.append(
            f"MATH_MISMATCH: Line items sum to {calculated_total}, "
            f"but invoice total is {invoice.total_amount}"
        )

    # 2. Project budget cap check
    if invoice.total_amount > remaining_budget:
        reasons.append(
            f"OVER_BUDGET: Invoice {invoice.total_amount} exceeds "
            f"remaining budget {remaining_budget}"
        )

    # 3. COI presence, expiration, and coverage limit checks
    if coi is None:
        reasons.append("MISSING_COI: No Certificate of Insurance attached")
    else:
        if coi.expiration_date < check_date:
            reasons.append(
                f"EXPIRED_COI: Policy {coi.policy_number} expired on {coi.expiration_date}"
            )
        if coi.general_liability_limit < MIN_GL_LIMIT:
            reasons.append(
                f"LOW_COVERAGE: GL limit {coi.general_liability_limit} "
                f"is below minimum {MIN_GL_LIMIT}"
            )

    status = "APPROVED" if not reasons else "FLAGGED"
    return AuditResult(status=status, reasons=reasons)


if __name__ == "__main__":
    # Test 1: Clean packet -> should be APPROVED
    good_invoice = ConsultantInvoice(
        vendor_name="Apex Structural",
        invoice_number="INV-101",
        project_code="PRJ-104",
        invoice_date="2026-12-15",
        line_items=[
            {"description": "Phase 2 Review", "amount": "4500.00"},
            {"description": "Site Visit", "amount": "1250.50"},
        ],
        total_amount="5750.50",
    )
    good_coi = COICertificate(
        vendor_name="Apex Structural",
        policy_number="GL-998877",
        general_liability_limit="2000000.00",
        expiration_date="2027-06-30",
    )
    res1 = audit_packet(good_invoice, good_coi, remaining_budget=Decimal("10000.00"))
    print("Test 1 (Expect APPROVED):", res1.model_dump())

    # Test 2: Bad math + expired COI + over budget -> should be FLAGGED with 3 reasons
    bad_invoice = good_invoice.model_copy(update={"total_amount": Decimal("9999.99")})
    expired_coi = good_coi.model_copy(update={"expiration_date": date(2025, 1, 1)})
    res2 = audit_packet(bad_invoice, expired_coi, remaining_budget=Decimal("5000.00"))
    print("Test 2 (Expect FLAGGED):", res2.model_dump())