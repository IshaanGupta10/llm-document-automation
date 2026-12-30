"""Text extraction from documents: plain text, PDF text layer, OCR images."""
from pathlib import Path

class ExtractionError(Exception):
    pass

def extract_text(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise ExtractionError("PDF support needs pypdf: pip install pypdf") from e
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if suffix in {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}:
        try:
            import pytesseract
            from PIL import Image
        except ImportError as e:
            raise ExtractionError("OCR needs pytesseract + Pillow and the tesseract binary") from e
        return pytesseract.image_to_string(Image.open(path))
    raise ExtractionError(f"Unsupported file type: {suffix or '(none)'}")
