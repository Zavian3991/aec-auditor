from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, ValidationError, field_validator

def _clean_currency(v: object) -> object:
    if isinstance(v, str):
        return v.replace("$", "").replace(",", "").strip()
    return v


class LineItem(BaseModel):
    description: str
    amount: Decimal = Field(gt=0)

    @field_validator("amount", mode="before")
    @classmethod
    def sanitize_amount(cls, v: object) -> object:
        return _clean_currency(v)


class ConsultantInvoice(BaseModel):
    vendor_name: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)
    project_code: str = Field(min_length=3)
    invoice_date: date
    line_items: list[LineItem] = Field(min_length=1)
    total_amount: Decimal = Field(gt=0)

    @field_validator("project_code", "invoice_number")
    @classmethod
    def clean_code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("total_amount", mode="before")
    @classmethod
    def sanitize_total(cls, v: object) -> object:
        return _clean_currency(v)


class COICertificate(BaseModel):
    vendor_name: str = Field(min_length=1)
    policy_number: str = Field(min_length=1)
    general_liability_limit: Decimal = Field(ge=0)
    expiration_date: date


class AuditResult(BaseModel):
    status: Literal["APPROVED", "FLAGGED"]
    reasons: list[str] = Field(default_factory=list)


if __name__ == "__main__":
    # 1. Valid smoke test (checks parsing, Decimal math types, and whitespace cleanup)
    invoice = ConsultantInvoice(
        vendor_name="Apex Structural Engineering",
        invoice_number=" inv-2026-041 ",
        project_code=" prj-104 ",
        invoice_date="2026-12-15",
        line_items=[
            {"description": "Structural review - Phase 2", "amount": "4500.00"},
            {"description": "Site inspection", "amount": "1250.50"},
        ],
        total_amount="5750.50",
    )
    coi = COICertificate(
        vendor_name="Apex Structural Engineering",
        policy_number="GL-998877",
        general_liability_limit="2000000.00",
        expiration_date="2027-06-30",
    )
    print("PASS (Valid Invoice):", invoice.invoice_number, invoice.project_code, invoice.total_amount)
    print("PASS (Valid COI):", coi.policy_number, coi.expiration_date)

    # 2. Invalid smoke test (negative total should be blocked by Pydantic)
    try:
        ConsultantInvoice(
            vendor_name="Bad Vendor",
            invoice_number="INV-999",
            project_code="PRJ-104",
            invoice_date="2026-12-15",
            line_items=[{"description": "Test", "amount": "100.00"}],
            total_amount="-50.00",
        )
    except ValidationError as e:
        print("PASS (Caught invalid data):", e.errors()[0]["msg"])