import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
import streamlit as st

from auditor import audit_packet
from extractor import extract_invoice
from schemas import COICertificate

st.set_page_config(page_title="AEC Invoice Auditor", layout="centered")
st.title("AEC Sub-Consultant Invoice Auditor")
st.caption("Vision Extraction (Gemini) + Deterministic Audit Engine (Python/Decimal)")

# Sidebar: Project & COI Controls (simulating your client's ERP/compliance records)
st.sidebar.header("Project & Compliance Rules")
remaining_budget = Decimal(
    str(st.sidebar.number_input("Remaining Project Budget ($)", value=10000.00, step=500.0))
)
has_coi = st.sidebar.checkbox("Valid COI on File?", value=True)
coi_expiry = st.sidebar.date_input("COI Expiration Date", value=date(2027, 6, 30))
gl_limit = Decimal(
    str(st.sidebar.number_input("General Liability Limit ($)", value=2000000.00, step=500000.0))
)

uploaded_file = st.file_uploader("Upload Consultant Invoice (PDF or PNG)", type=["pdf", "png", "jpg"])

if uploaded_file is not None:
    if st.button("Run Audit", type="primary"):
        suffix = Path(uploaded_file.name).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.read())
            tmp_path = Path(tmp.name)

        with st.spinner("Extracting invoice with Gemini Vision..."):
            invoice = extract_invoice(tmp_path)

        coi = (
            COICertificate(
                vendor_name=invoice.vendor_name,
                policy_number="GL-998877",
                general_liability_limit=gl_limit,
                expiration_date=coi_expiry,
            )
            if has_coi
            else None
        )

        result = audit_packet(invoice, coi, remaining_budget=remaining_budget)

        # Display Audit Verdict
        if result.status == "APPROVED":
            st.success("STATUS: APPROVED — Ready for ERP Export")
        else:
            st.error("STATUS: FLAGGED — Requires PM Review")
            for reason in result.reasons:
                st.warning(reason)

        # Display Extracted Data
        st.subheader("Extracted Invoice Data")
        st.json(invoice.model_dump(mode="json"))