"""Internal document ingestion (CSV, Excel, PDF, TXT) with size, type, and theme classification."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from pypdf import PdfReader

from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.services.signal_analyzer import classify_internal_theme

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf", ".txt"}


def validate_upload(filename: str, raw_bytes: bytes) -> str:
    """Validate uploaded filename extension and byte size limit."""
    settings = get_settings()
    clean_name = Path(filename or "").name
    ext = Path(clean_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}.")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise ValueError(f"File exceeds {settings.max_upload_mb} MB size limit.")
    return clean_name


def parse_internal_document(filename: str, raw_bytes: bytes) -> Dict[str, Any]:
    """
    Extract structured intelligence items from CSV, Excel, PDF, or TXT uploads
    and compute theme breakdown across Customer Feedback, Sales Objections,
    Product Requests, and Lost-Deal Reasons.
    """
    clean_name = validate_upload(filename, raw_bytes)
    ext = Path(clean_name).suffix.lower()

    save_path = PROJECT_ROOT / "data" / "uploads" / clean_name
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path.write_bytes(raw_bytes)

    items: List[Dict[str, str]] = []
    full_text = ""

    if ext == ".csv":
        df = pd.read_csv(io.BytesIO(raw_bytes))
        full_text = df.to_string(index=False)
        for idx, row in df.head(30).iterrows():
            row_text = " | ".join(f"{col}: {row[col]}" for col in df.columns if pd.notna(row[col]))
            if row_text.strip():
                items.append({"title": f"{clean_name} — Record #{idx + 1}", "text": row_text})
    elif ext in {".xlsx", ".xls"}:
        df = pd.read_excel(io.BytesIO(raw_bytes))
        full_text = df.to_string(index=False)
        for idx, row in df.head(30).iterrows():
            row_text = " | ".join(f"{col}: {row[col]}" for col in df.columns if pd.notna(row[col]))
            if row_text.strip():
                items.append({"title": f"{clean_name} — Row #{idx + 1}", "text": row_text})
    elif ext == ".pdf":
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        full_text = "\n".join(pages).strip()
        chunks = [c.strip() for c in full_text.split("\n\n") if len(c.strip()) > 30][:20]
        if not chunks and full_text:
            chunks = [full_text[:1500]]
        for idx, chunk in enumerate(chunks, start=1):
            items.append({"title": f"{clean_name} — Section #{idx}", "text": chunk})
    else:
        full_text = raw_bytes.decode("utf-8", errors="replace").strip()
        lines = [ln.strip() for ln in full_text.splitlines() if len(ln.strip()) > 15][:25]
        if not lines and full_text:
            lines = [full_text[:1500]]
        for idx, line in enumerate(lines, start=1):
            items.append({"title": f"{clean_name} — Note #{idx}", "text": line})

    if not items and full_text:
        items.append({"title": f"{clean_name} — Summary", "text": full_text[:1500]})

    theme_breakdown: Dict[str, int] = {
        "Customer Feedback": 0,
        "Sales Objection": 0,
        "Product Request": 0,
        "Lost-Deal Reason": 0,
    }
    for it in items:
        theme = classify_internal_theme(it["text"])
        theme_breakdown[theme] = theme_breakdown.get(theme, 0) + 1

    return {
        "filename": clean_name,
        "file_type": ext.lstrip("."),
        "file_size_bytes": len(raw_bytes),
        "extracted_summary": (full_text[:450] + "...") if len(full_text) > 450 else full_text,
        "items": items,
        "theme_breakdown": theme_breakdown,
    }
