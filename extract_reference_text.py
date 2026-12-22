"""Extract page-separated text from the plugin's reference PDFs.

Usage: python scripts/extract_reference_text.py
Requires: pypdf (pip install pypdf)
"""

from pathlib import Path
import re
import sys

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
PDF_ROOT = ROOT / "references"
OUTPUT_ROOT = ROOT / "skills" / "instructions" / "reference_text"


def safe_text(value: str) -> str:
    # Normalize line endings and remove NULs while preserving table spacing.
    value = value.replace("\x00", "")
    value = re.sub(r"\r\n?", "\n", value)
    return value.strip()


def main() -> int:
    pdfs = sorted(PDF_ROOT.rglob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found under {PDF_ROOT}", file=sys.stderr)
        return 1

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    failures = []
    for pdf_path in pdfs:
        relative_pdf = pdf_path.relative_to(PDF_ROOT)
        output_path = OUTPUT_ROOT / relative_pdf.with_suffix(".txt")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            reader = PdfReader(str(pdf_path))
            parts = [
                f"SOURCE FILE: {pdf_path.name}",
                f"PDF PAGE COUNT: {len(reader.pages)}",
                "Page separators identify the 1-based PDF page index. The printed page label, when present, is part of the page text.",
                "",
            ]
            blank_pages = []
            for page_number, page in enumerate(reader.pages, start=1):
                text = safe_text(page.extract_text() or "")
                if not text:
                    blank_pages.append(page_number)
                    text = "[NO TEXT EXTRACTED: this page may be scanned or image-only.]"
                parts.extend((f"\n===== PDF PAGE {page_number} =====\n", text, ""))
            output_path.write_text("\n".join(parts), encoding="utf-8")
            status = f"{len(reader.pages)} pages"
            if blank_pages:
                status += f"; no extractable text on {len(blank_pages)} pages"
            print(f"{relative_pdf} -> {output_path.relative_to(ROOT)} ({status})")
        except Exception as exc:  # Keep processing other source PDFs.
            failures.append((relative_pdf, str(exc)))
            print(f"FAILED {relative_pdf}: {exc}", file=sys.stderr)

    if failures:
        print(f"\n{len(failures)} PDF(s) failed extraction.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
