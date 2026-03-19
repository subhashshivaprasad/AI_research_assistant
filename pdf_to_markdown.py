"""
pdf_to_markdown.py
──────────────────
Converts PDF files to Markdown and saves them to data/books/,
ready to be ingested by create_database.py.

Usage:
    # Convert a single PDF
    python pdf_to_markdown.py my_document.pdf

    # Convert all PDFs in a folder
    python pdf_to_markdown.py --folder path/to/pdfs/
"""

import argparse
from pathlib import Path

import pymupdf4llm

OUTPUT_DIR = Path("data/books")


def convert_pdf(pdf_path: Path, output_dir: Path) -> Path:
    """Convert a single PDF file to Markdown."""
    md_text = pymupdf4llm.to_markdown(str(pdf_path))
    out_file = output_dir / pdf_path.with_suffix(".md").name
    out_file.write_text(md_text, encoding="utf-8")
    print(f"✅ Converted: {pdf_path.name}  →  {out_file}")
    return out_file


def main():
    parser = argparse.ArgumentParser(description="Convert PDF(s) to Markdown for RAG ingestion.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("pdf", nargs="?", type=Path, help="Path to a single PDF file.")
    group.add_argument("--folder", type=Path, help="Path to a folder containing PDF files.")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.pdf:
        if not args.pdf.exists():
            print(f"❌ File not found: {args.pdf}")
            return
        convert_pdf(args.pdf, OUTPUT_DIR)

    elif args.folder:
        pdfs = list(args.folder.glob("*.pdf"))
        if not pdfs:
            print(f"❌ No PDF files found in: {args.folder}")
            return
        for pdf in pdfs:
            convert_pdf(pdf, OUTPUT_DIR)
        print(f"\n🎉 Done — {len(pdfs)} file(s) saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
