import csv
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import openpyxl
from docx import Document as DocxDocument
from pypdf import PdfReader

from app.core.config import get_settings
from app.core.security import sanitize_untrusted_text
from app.services.ocr_service import OCRService

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
    ".tiff",
    ".bmp",
}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}


@dataclass
class ExtractedDocumentOutput:
    pages: list[dict[str, Any]]
    full_text: str
    tables: list[dict[str, Any]]
    classification: str
    metadata: dict[str, Any]
    ocr_used: bool
    ocr_provider: str | None


class DocumentProcessorService:
    """Reusable document intelligence pipeline separate from vector indexing."""

    def __init__(self, ocr_service: OCRService | None = None) -> None:
        self.ocr_service = ocr_service or OCRService()

    def validate_upload(self, filename: str, content: bytes) -> tuple[str, str]:
        settings = get_settings()
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )
        if not content:
            raise ValueError("Uploaded file is empty.")
        if len(content) > settings.max_upload_size_bytes:
            raise ValueError(f"File exceeds maximum size limit of {settings.max_upload_size_mb} MB.")
        sha256 = hashlib.sha256(content).hexdigest()
        return ext, sha256

    def normalize_text(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return sanitize_untrusted_text(text.strip())

    def classify_document(self, text: str, filename: str) -> str:
        sample = f"{filename} {text[:2500]}".lower()
        rules = [
            (
                "Maintenance Manual",
                ["compressor", "maintenance", "lubrication", "bearing", "torque", "pm order"],
            ),
            (
                "Standard Operating Procedure",
                ["sop", "procedure", "step 1", "checklist", "lockout", "tagout"],
            ),
            (
                "Inventory & Material Spec",
                ["inventory", "material", "stock", "sku", "purchase order", "warehouse"],
            ),
            ("Production Record", ["production", "shift", "oee", "throughput", "output", "assembly line"]),
            ("Safety & Compliance", ["safety", "ppe", "hazard", "msds", "osha", "iso"]),
        ]
        for label, keywords in rules:
            if any(kw in sample for kw in keywords):
                return label
        return "General Industrial Document"

    def process_file(self, file_path: Path, ocr_provider: str = "auto") -> ExtractedDocumentOutput:
        ext = file_path.suffix.lower()
        pages: list[dict[str, Any]] = []
        tables: list[dict[str, Any]] = []
        ocr_used = False
        used_provider: str | None = None
        warnings: list[str] = []

        if ext == ".pdf":
            reader = PdfReader(str(file_path))
            for idx, page in enumerate(reader.pages, start=1):
                raw_text = page.extract_text() or ""
                cleaned = self.normalize_text(raw_text)
                pages.append({"page_number": idx, "text": cleaned})
            if not any(p["text"] for p in pages):
                warnings.append("PDF contains no embedded text layer (scanned PDF detected).")
        elif ext == ".docx":
            doc = DocxDocument(str(file_path))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for t_idx, tbl in enumerate(doc.tables):
                rows = [[cell.text.strip() for cell in row.cells] for row in tbl.rows]
                if rows:
                    tables.append({"table_index": t_idx, "rows": rows[:100]})
                    paragraphs.append("\n".join(" | ".join(r) for r in rows))
            pages.append({"page_number": 1, "text": self.normalize_text("\n\n".join(paragraphs))})
        elif ext == ".txt":
            raw = file_path.read_text(encoding="utf-8", errors="replace")
            pages.append({"page_number": 1, "text": self.normalize_text(raw)})
        elif ext == ".csv":
            raw = file_path.read_text(encoding="utf-8", errors="replace")
            reader_csv = list(csv.reader(io.StringIO(raw)))
            if reader_csv:
                tables.append({"table_index": 0, "rows": reader_csv[:200]})
            text_lines = [" | ".join(row) for row in reader_csv]
            pages.append({"page_number": 1, "text": self.normalize_text("\n".join(text_lines))})
        elif ext == ".xlsx":
            wb = openpyxl.load_workbook(str(file_path), data_only=True)
            for sheet_idx, sheet_name in enumerate(wb.sheetnames, start=1):
                ws = wb[sheet_name]
                rows = [
                    [str(c) if c is not None else "" for c in row] for row in ws.iter_rows(values_only=True)
                ]
                non_empty = [r for r in rows if any(cell.strip() for cell in r)]
                if non_empty:
                    tables.append({"sheet": sheet_name, "rows": non_empty[:200]})
                text_block = f"Sheet: {sheet_name}\n" + "\n".join(" | ".join(r) for r in non_empty)
                pages.append({"page_number": sheet_idx, "text": self.normalize_text(text_block)})
        elif ext in IMAGE_EXTENSIONS:
            ocr_res = self.ocr_service.run_ocr(file_path, preferred=ocr_provider)
            ocr_used = True
            used_provider = ocr_res.provider_used
            warnings.extend(ocr_res.warnings)
            pages.append({"page_number": 1, "text": self.normalize_text(ocr_res.text)})

        full_text = "\n\n".join(p["text"] for p in pages if p["text"]).strip()
        classification = self.classify_document(full_text, file_path.name)
        metadata = {
            "page_count": len(pages),
            "table_count": len(tables),
            "character_count": len(full_text),
            "word_count": len(full_text.split()),
            "ocr_used": ocr_used,
            "ocr_provider": used_provider,
            "warnings": warnings,
            "tables_preview": tables[:3],
        }
        return ExtractedDocumentOutput(
            pages=pages,
            full_text=full_text,
            tables=tables,
            classification=classification,
            metadata=metadata,
            ocr_used=ocr_used,
            ocr_provider=used_provider,
        )
