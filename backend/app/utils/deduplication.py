"""SHA-256 content hashing and duplicate/change detection."""

from __future__ import annotations

import hashlib
import re
from typing import Optional, Set, Tuple


def normalize_for_hash(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").strip().lower())
    return cleaned


def compute_content_hash(title: str, content: str) -> str:
    payload = f"{normalize_for_hash(title)}::{normalize_for_hash(content[:4000])}"
    return hashlib.sha256(payload.encode("utf-8", errors="ignore")).hexdigest()


def check_duplicate_or_changed(
    new_hash: str,
    existing_hashes: Set[str],
    previous_source_hash: Optional[str] = None,
) -> Tuple[bool, bool]:
    """Return (is_duplicate, is_changed_from_previous)."""
    if new_hash in existing_hashes:
        return True, False
    is_changed = bool(previous_source_hash and previous_source_hash != new_hash)
    return False, is_changed
