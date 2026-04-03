"""PdfplumberExtractionAdapter — extracts plain text from PDF bytes using pdfplumber."""

import io

import pdfplumber

from balerion.core.ports.extraction_port import ExtractionPort


class PdfplumberExtractionAdapter(ExtractionPort):
    def extract(self, data: bytes, mime_type: str) -> str | None:
        """Extract text from PDF bytes. Returns None on empty or corrupt input."""
        if not data:
            return None
        try:
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                pages_text = [page.extract_text() or "" for page in pdf.pages]
            text = "\n".join(pages_text).strip()
            return text if text else None
        except Exception:
            return None
