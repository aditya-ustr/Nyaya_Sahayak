"""Text extraction from uploaded case files (PDF, DOCX, TXT, images).

PDF and DOCX text is extracted locally. Scanned pages and photos are read by
the vision-capable model (OCR). Extracted text is redacted for sensitive IDs
before it is returned or analysed.
"""

from __future__ import annotations

import base64
import io
import re
import zipfile
from typing import Any

from agentic.framework_func import DialogFunc
from knowledge.citations import extract_entities
from orchestration.logger.logger import logger
from orchestration.security.privacy import redact

MAX_BYTES = 15 * 1024 * 1024
IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}


class DocumentError(ValueError):
    pass


def _pdf_text(data: bytes) -> tuple[str, int]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(f"[Page {i}]\n{t.strip()}" for i, t in enumerate(pages, 1) if t.strip()), len(pages)


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", errors="ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _ocr_image(data: bytes, content_type: str) -> str:
    encoded = base64.b64encode(data).decode("ascii")
    prompt = {
        "template": "You are an OCR engine for Indian court documents. Transcribe all text exactly, preserving line breaks, "
                    "headings, dates, numbers and section references. Do not summarise or add commentary. "
                    "Replace any Aadhaar, PAN, passport, driving-licence or card numbers with [REDACTED].",
        "prompt": [{"role": "user", "content": [
            {"type": "text", "text": "Transcribe this document."},
            {"type": "image_url", "image_url": {"url": f"data:{content_type};base64,{encoded}"}},
        ]}],
    }
    result = DialogFunc.get_func6_luna(prompt, max_tokens=6000, api_token=DialogFunc.get_key(), reasoning_effort="low")
    if result.exception:
        raise DocumentError("Could not read the image (OCR model unavailable).")
    return (result.answer or "").strip()


def extract_document(filename: str, content_type: str, data: bytes) -> dict[str, Any]:
    if len(data) > MAX_BYTES:
        raise DocumentError("File is larger than 15 MB.")
    name = filename or "document"
    lower = name.lower()
    pages = None
    method = "text"
    try:
        if lower.endswith(".pdf") or content_type == "application/pdf":
            text, pages = _pdf_text(data)
            method = "pdf"
            if len(text.strip()) < 40:
                raise DocumentError("This PDF has no text layer (scanned). Upload page images (PNG/JPG) for OCR.")
        elif lower.endswith(".docx"):
            text, method = _docx_text(data), "docx"
        elif content_type in IMAGE_TYPES or lower.endswith((".png", ".jpg", ".jpeg", ".webp")):
            text, method = _ocr_image(data, content_type if content_type in IMAGE_TYPES else "image/png"), "ocr"
        elif lower.endswith((".txt", ".md")) or content_type.startswith("text/"):
            text = data.decode("utf-8", errors="replace")
        else:
            raise DocumentError("Unsupported file type. Use PDF, DOCX, TXT, PNG or JPG.")
    except DocumentError:
        raise
    except Exception as error:
        logger.warning("Document extraction failed for %s: %s", name, error)
        raise DocumentError("Could not read this file.") from error
    redacted = redact(text)
    return {
        "name": name,
        "method": method,
        "pages": pages,
        "chars": len(redacted.text),
        "text": redacted.text,
        "redactions": redacted.found,
        "entities": extract_entities(redacted.text),
    }
