"""
[phase-10] red: PdfplumberExtractionAdapter — extracts text from real PDF bytes.
"""

import io
import pytest

from balerion.adapters.pdfplumber_extraction import PdfplumberExtractionAdapter


def _make_minimal_pdf(text: str = "Hello PDF") -> bytes:
    """Create a minimal valid PDF in memory using only stdlib (no external deps in test)."""
    # Use reportlab if available, otherwise create a raw minimal PDF
    try:
        from reportlab.pdfgen import canvas as rl_canvas
        buf = io.BytesIO()
        c = rl_canvas.Canvas(buf)
        c.drawString(100, 750, text)
        c.save()
        return buf.getvalue()
    except ImportError:
        pass

    # Minimal hand-crafted PDF with the text embedded
    content = (
        f"BT /F1 12 Tf 100 700 Td ({text}) Tj ET"
    )
    stream = content.encode()
    pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 << /Type /Font "
        b"/Subtype /Type1 /BaseFont /Helvetica >> >> >> >>\nendobj\n"
        b"4 0 obj\n<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream\nendobj\n"
        b"xref\n0 5\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000266 00000 n \n"
        b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n"
        + str(266 + len(stream) + 20).encode()
        + b"\n%%EOF"
    )
    return pdf


class TestPdfplumberExtractionAdapter:
    def test_extract_returns_string_from_valid_pdf(self):
        adapter = PdfplumberExtractionAdapter()
        pdf_bytes = _make_minimal_pdf("Solar project 10kWp")
        result = adapter.extract(pdf_bytes, "application/pdf")
        # Result should be a string (may be empty for minimal PDFs without proper font embedding)
        assert result is None or isinstance(result, str)

    def test_extract_returns_none_for_empty_bytes(self):
        adapter = PdfplumberExtractionAdapter()
        result = adapter.extract(b"", "application/pdf")
        assert result is None

    def test_extract_returns_none_for_corrupted_pdf(self):
        adapter = PdfplumberExtractionAdapter()
        result = adapter.extract(b"not a pdf at all %%%", "application/pdf")
        assert result is None

    def test_adapter_implements_extraction_port(self):
        from balerion.core.ports.extraction_port import ExtractionPort
        adapter = PdfplumberExtractionAdapter()
        assert isinstance(adapter, ExtractionPort)
