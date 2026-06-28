"""Text extraction utility for different document formats.

Extracts plain text from PDF, DOCX, and TXT files for metadata
storage and RAG processing. Supports page-aware extraction for PDFs
to enable page-number source citations.
"""

from dataclasses import dataclass


@dataclass
class PageContent:
    """A page of extracted text with its page number."""
    page_number: int
    text: str


def extract_text(file_path: str, file_type: str) -> str:
    """Extract text content from a file. Returns plain text string.

    Args:
        file_path: Absolute path to the file on disk.
        file_type: File extension without dot (pdf, docx, txt).

    Returns:
        Extracted text as a string. Empty string if extraction fails.
    """
    pages = extract_text_with_pages(file_path, file_type)
    return "\n".join(p.text for p in pages)


def extract_text_with_pages(file_path: str, file_type: str) -> list[PageContent]:
    """Extract text from a file with page number tracking.

    For PDF: returns one PageContent per page.
    For DOCX/TXT: returns a single PageContent with page_number=1.

    Returns:
        List of PageContent objects. Empty list if extraction fails.
    """
    try:
        if file_type == "txt":
            return _extract_txt_with_pages(file_path)
        elif file_type == "pdf":
            return _extract_pdf_with_pages(file_path)
        elif file_type == "docx":
            return _extract_docx_with_pages(file_path)
        else:
            return []
    except Exception:
        return []


def _extract_txt_with_pages(file_path: str) -> list[PageContent]:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    return [PageContent(page_number=1, text=text)]


def _extract_pdf_with_pages(file_path: str) -> list[PageContent]:
    import fitz

    pages = []
    doc = fitz.open(file_path)
    for i, page in enumerate(doc):
        pages.append(PageContent(page_number=i + 1, text=page.get_text()))
    doc.close()
    return pages if pages else [PageContent(page_number=1, text="")]


def _extract_docx_with_pages(file_path: str) -> list[PageContent]:
    from docx import Document

    doc = Document(file_path)
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    text_parts.append(cell.text)
    return [PageContent(page_number=1, text="\n".join(text_parts))]
