import json
from pathlib import Path
import pymupdf
from PIL import Image, ImageFilter

OUT_DIR = Path("data/eval_dataset")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CASES = [
    # 1-5: Standard & varied date/currency formats
    {"id": "inv_01_clean", "vendor": "APEX STRUCTURAL ENGINEERING LLC", "inv_no": "INV-2026-001", "prj": "PRJ-101", "date_raw": "2026-11-05", "date_iso": "2026-11-05", "items": [("Foundation Design", "3200.00")], "total": "3200.00", "style": "clean"},
    {"id": "inv_02_us_date", "vendor": "Harbor MEP Consultants", "inv_no": "HMEP-884", "prj": "PRJ-204", "date_raw": "11/18/2026", "date_iso": "2026-11-18", "items": [("HVAC Load Calc", "1850.00"), ("Ductwork Review", "650.50")], "total": "2500.50", "style": "clean"},
    {"id": "inv_03_text_date", "vendor": "Vanguard Geotech Inc.", "inv_no": "VG-9021", "prj": "PRJ-309", "date_raw": "Dec 3, 2026", "date_iso": "2026-12-03", "items": [("Soil Boring Test", "4100.00"), ("Lab Analysis", "899.95")], "total": "4999.95", "style": "clean"},
    {"id": "inv_04_distractors", "vendor": "Summit Civil Partners", "inv_no": "SCP-442", "prj": "PRJ-115", "date_raw": "December 10, 2026", "date_iso": "2026-12-10", "items": [("Site Grading Plan", "6000.00")], "total": "6000.00", "style": "distractors"},
    {"id": "inv_05_lowercase_prj", "vendor": "Kestrel Acoustics Ltd", "inv_no": "KA-2026-19", "prj": "PRJ-502", "date_raw": "2026/12/01", "date_iso": "2026-12-01", "items": [("Sound Attenuation Study", "2750.00")], "total": "2750.00", "style": "lowercase_prj"},

    # 6-9: Vendor math errors (Gemini MUST extract the printed total, NOT recalculate it!)
    {"id": "inv_06_math_error_high", "vendor": "Ironclad Steel Detailing", "inv_no": "ISD-771", "prj": "PRJ-104", "date_raw": "2026-12-12", "date_iso": "2026-12-12", "items": [("Shop Drawings", "2000.00"), ("Revisions", "500.00")], "total": "2900.00", "style": "clean"},
    {"id": "inv_07_math_error_cents", "vendor": "Clearwater Environmental", "inv_no": "CE-310", "prj": "PRJ-208", "date_raw": "2026-12-14", "date_iso": "2026-12-14", "items": [("Wetland Delineation", "1250.25"), ("Permit Filing", "349.50")], "total": "1599.95", "style": "clean"},
    {"id": "inv_08_large_commas", "vendor": "Meridian Structural Group", "inv_no": "MSG-2026-99", "prj": "PRJ-880", "date_raw": "Nov 29, 2026", "date_iso": "2026-11-29", "items": [("Tower Core Engineering", "18500.00"), ("Wind Tunnel Peer Review", "12750.00")], "total": "31250.00", "style": "clean"},
    {"id": "inv_09_many_lines", "vendor": "Northstar Survey Co.", "inv_no": "NS-5501", "prj": "PRJ-412", "date_raw": "2026-12-08", "date_iso": "2026-12-08", "items": [("Boundary Survey", "1100.00"), ("Topo Mapping", "1400.00"), ("ALTA Certification", "950.00"), ("Monument Staking", "425.00")], "total": "3875.00", "style": "clean"},

    # 10-12: Messy scans (rotated / slightly blurry PNGs)
    {"id": "inv_10_skewed_scan", "vendor": "BluePeak Lighting Design", "inv_no": "BP-1042", "prj": "PRJ-610", "date_raw": "2026-12-02", "date_iso": "2026-12-02", "items": [("Daylight Modeling", "2200.00"), ("Fixture Schedule", "800.00")], "total": "3000.00", "style": "skewed"},
    {"id": "inv_11_blurry_scan", "vendor": "Redwood Fire Protection", "inv_no": "RFP-882", "prj": "PRJ-701", "date_raw": "12/05/2026", "date_iso": "2026-12-05", "items": [("Sprinkler Hydraulic Calc", "3150.00")], "total": "3150.00", "style": "blurry"},
    {"id": "inv_12_skew_and_blur", "vendor": "Cascade Landscape Arch", "inv_no": "CLA-209", "prj": "PRJ-333", "date_raw": "Dec 16, 2026", "date_iso": "2026-12-16", "items": [("Planting Plan", "1750.00"), ("Irrigation Spec", "950.00")], "total": "2700.00", "style": "skew_blur"},

    # 13-15: Multi-page PDFs (line items split across Page 1 and Page 2)
    {"id": "inv_13_multipage", "vendor": "Atlas Geotechnical LLP", "inv_no": "AG-2026-304", "prj": "PRJ-901", "date_raw": "2026-12-11", "date_iso": "2026-12-11", "items": [("Phase 1 Drilling", "5000.00"), ("Phase 2 Core Logging", "3400.00")], "total": "8400.00", "style": "multipage"},
    {"id": "inv_14_multipage_math_err", "vendor": "Pacific Facade Engineering", "inv_no": "PFE-618", "prj": "PRJ-902", "date_raw": "2026-12-18", "date_iso": "2026-12-18", "items": [("Curtain Wall Thermal", "4200.00"), ("Glazing Wind Load", "2800.00")], "total": "7500.00", "style": "multipage"},
    {"id": "inv_15_dense_notes", "vendor": "granite bridge partners", "inv_no": "GBP-0091", "prj": "PRJ-999", "date_raw": "2026-12-20", "date_iso": "2026-12-20", "items": [("Seismic Retrofit Review", "9250.00"), ("Peer Sign-off", "1500.00")], "total": "10750.00", "style": "distractors"},
]


def build_pdf(case: dict) -> Path:
    doc = pymupdf.open()
    page = doc.new_page()
    prj_display = case["prj"].lower() if case["style"] == "lowercase_prj" else case["prj"]

    header = [
        (case["vendor"], 16, True),
        ("INVOICE", 14, True),
        (f"Invoice #: {case['inv_no']}", 11, False),
        (f"Date: {case['date_raw']}", 11, False),
        (f"Project Ref: {prj_display}", 11, False),
    ]
    if case["style"] == "distractors":
        header.extend([
            ("PO Number: PO-99812 | Prior Balance: $14,200.00 | Retainer: $5,000.00", 9, False),
            ("Remit Payment to Acct #44810299 — Net 30 Terms", 9, False),
        ])

    y = 60
    for text, size, bold in header:
        page.insert_text((50, y), text, fontsize=size, fontname="hebo" if bold else "helv")
        y += size + 8

    y += 12
    page.insert_text((50, y), "DESCRIPTION                                         AMOUNT", fontsize=11, fontname="hebo")
    y += 18

    if case["style"] == "multipage":
        desc1, amt1 = case["items"][0]
        page.insert_text((50, y), f"{desc1:<45} ${float(amt1):,.2f}", fontsize=11, fontname="helv")
        page.insert_text((50, 740), "Continued on Page 2...", fontsize=10, fontname="helv")

        page2 = doc.new_page()
        y2 = 60
        for desc, amt in case["items"][1:]:
            page2.insert_text((50, y2), f"{desc:<45} ${float(amt):,.2f}", fontsize=11, fontname="helv")
            y2 += 20
        page2.insert_text((50, y2 + 15), f"TOTAL DUE: ${float(case['total']):,.2f}", fontsize=12, fontname="hebo")
    else:
        for desc, amt in case["items"]:
            page.insert_text((50, y), f"{desc:<45} ${float(amt):,.2f}", fontsize=11, fontname="helv")
            y += 20
        page.insert_text((50, y + 15), f"TOTAL DUE: ${float(case['total']):,.2f}", fontsize=12, fontname="hebo")

    pdf_path = OUT_DIR / f"{case['id']}.pdf"
    doc.save(pdf_path)

    # Convert to degraded PNG scan for skewed/blurry cases
    if case["style"] in {"skewed", "blurry", "skew_blur"}:
        pix = doc[0].get_pixmap(dpi=150)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        if "skew" in case["style"]:
            img = img.rotate(2.8, expand=True, fillcolor="white")
        if "blur" in case["style"]:
            img = img.filter(ImageFilter.GaussianBlur(radius=1.1))
        png_path = OUT_DIR / f"{case['id']}.png"
        img.save(png_path)
        doc.close()
        pdf_path.unlink()
        return png_path

    doc.close()
    return pdf_path


def main():
    gt_path = OUT_DIR / "ground_truth.jsonl"
    with gt_path.open("w", encoding="utf-8") as f:
        for case in CASES:
            file_path = build_pdf(case)
            record = {
                "id": case["id"],
                "file": str(file_path),
                "expected": {
                    "vendor_name": case["vendor"],
                    "invoice_number": case["inv_no"],
                    "project_code": case["prj"],
                    "invoice_date": case["date_iso"],
                    "total_amount": case["total"],
                    "line_item_amounts": [amt for _, amt in case["items"]],
                },
            }
            f.write(json.dumps(record) + "\n")
    print(f"Generated {len(CASES)} eval invoices and {gt_path}")


if __name__ == "__main__":
    main()