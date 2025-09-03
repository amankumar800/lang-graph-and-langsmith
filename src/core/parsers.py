from pathlib import Path

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
from docx2pdf import convert as docx2pdf_convert      # for DOC/DOCX → PDF

from typing import Optional, Tuple
import logging
import pypdf     # fallback extractor
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# 1)  Build one global Docling converter (fast & memory-safe singleton)
# --------------------------------------------------------------------------- #
pipeline_options = PdfPipelineOptions()
pipeline_options.do_ocr = True
pipeline_options.do_table_structure = True
pipeline_options.table_structure_options.do_cell_matching = True
ocr_options = TesseractCliOcrOptions(force_full_page_ocr=True)
pipeline_options.ocr_options = ocr_options

# Instantiate converter with PDF-specific options
_CONVERTER = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
    }
)

# --------------------------------------------------------------------------- #
# 2)  Low-level helpers
# --------------------------------------------------------------------------- #
def _try_docling(pdf_path: Path) -> Optional[str]:
    """Return Markdown text or None."""
    try:
        result = _CONVERTER.convert(pdf_path)
        if result and result.document:
            md = result.document.export_to_markdown()
            if md and md.strip():
                return md
    except Exception as err:
        logger.debug("Docling failed on %s : %s", pdf_path.name, err)
    return None


def _fallback_pdf_text(pdf_path: Path) -> Optional[str]:
    """Very light fallback extractor using PyPDF."""
    try:
        text = ""
        with open(pdf_path, "rb") as fh:
            reader = pypdf.PdfReader(fh)
            for page in reader.pages:
                txt = page.extract_text()
                text += (txt or "") + "\n"
        return text.strip() or None
    except Exception as err:
        logger.debug("Fallback extractor failed on %s : %s", pdf_path.name, err)
        return None


def _doc_to_pdf(doc_path: Path) -> Optional[Path]:
    """DOC / DOCX → temp PDF file (same directory)."""
    try:
        pdf_path = doc_path.with_suffix(".pdf")
        docx2pdf_convert(str(doc_path), str(pdf_path))
        return pdf_path if pdf_path.exists() else None
    except Exception as err:
        logger.debug("DOC→PDF conversion failed on %s : %s", doc_path.name, err)
        return None

# --------------------------------------------------------------------------- #
# 3)  Public API called by handlers.py
# --------------------------------------------------------------------------- #
def convert_document_to_text(file_path: str) -> Tuple[Optional[str], str]:
    """
    Main entry-point for handlers.py
    Returns: (text, method)   where method ∈ {"docling", "fallback", "failed"}
    """
    p = Path(file_path)
    if not p.exists():
        return None, "file_not_found"

    # --- Make sure we feed Docling a PDF ------------------
    if p.suffix.lower() in {".doc", ".docx"}:
        p = _doc_to_pdf(p) or Path()   # fake Path() to trigger failure if None

    if p.suffix.lower() == ".pdf":
        md = _try_docling(p)
        if md:
            return md, "docling"

        plain = _fallback_pdf_text(p)
        if plain:
            return plain, "fallback"

        return None, "failed"
    else:
        logger.debug("Unsupported type %s – skipping", p.suffix)
        return None, "unsupported"
