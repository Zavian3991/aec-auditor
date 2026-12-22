import io
import os
from pathlib import Path
import pymupdf
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from schemas import ConsultantInvoice

load_dotenv()

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL_ID = "gemini-3.5-flash-lite"

# Lightweight schema for Gemini (avoids unsupported JSON Schema rules like exclusiveMinimum)
class ExtractedLineItem(BaseModel):
    description: str
    amount: str


class ExtractedInvoice(BaseModel):
    vendor_name: str
    invoice_number: str
    project_code: str
    invoice_date: str
    line_items: list[ExtractedLineItem]
    total_amount: str


def load_document_images(file_path: str | Path) -> list[Image.Image]:
    """Convert a PDF (all pages) or an image file into a list of PIL Images."""
    path = Path(file_path)
    if path.suffix.lower() == ".pdf":
        images: list[Image.Image] = []
        with pymupdf.open(path) as doc:
            for page in doc:
                pix = page.get_pixmap(dpi=200)
                images.append(Image.open(io.BytesIO(pix.tobytes("png"))))
        return images
    return [Image.open(path)]


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def extract_invoice(file_path: str | Path) -> ConsultantInvoice:
    """Send document images to Gemini Vision and validate into strict ConsultantInvoice."""
    images = load_document_images(file_path)

    prompt = (
        "Extract all invoice fields from these document page(s). "
        "Use YYYY-MM-DD for invoice_date. Return plain numeric strings for all amounts "
        "(e.g. '4500.00' with no $ or commas) exactly as shown on the invoice, "
        "without recalculating the total."
    )

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=[prompt, *images],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedInvoice,
            temperature=0.0,
        ),
    )

    # Strict Pydantic v2 validation (enforces Decimal, gt=0, date, and uppercase codes)
    return ConsultantInvoice.model_validate_json(response.text)


if __name__ == "__main__":
    sample_path = Path("data/sample_packets/sample_invoice.pdf")
    if not sample_path.exists():
        print(f"Drop any sample invoice PDF or PNG at: {sample_path}")
    else:
        invoice = extract_invoice(sample_path)
        print("EXTRACTED INVOICE:")
        print(invoice.model_dump_json(indent=2))