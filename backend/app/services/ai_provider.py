"""Configurable Gemini API adapter with transparent deterministic fallback."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

import requests

from backend.app.core.config import get_settings

logger = logging.getLogger("signal_stack.ai")


class AIProvider:
    """
    Adapter for Gemini REST API with deterministic rule-based fallback when no
    API key is configured or when an external call fails. Never exposes secrets.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.gemini_api_key
        self.model = settings.gemini_model or "gemini-2.0-flash"
        self.timeout = settings.request_timeout

    @property
    def is_llm_configured(self) -> bool:
        return bool(self.api_key)

    @property
    def active_mode(self) -> str:
        return f"Gemini API ({self.model})" if self.is_llm_configured else "Rule-Based Fallback (Offline-Safe)"

    def generate_json(self, system_prompt: str, user_prompt: str) -> Optional[Dict[str, Any]]:
        """Invoke Gemini REST API expecting JSON output. Returns None on fallback."""
        if not self.api_key:
            return None

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}"
            f":generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}],
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        try:
            resp = requests.post(endpoint, json=payload, timeout=self.timeout + 6)
            if resp.status_code != 200:
                logger.warning("Gemini API returned HTTP %s; using rule-based fallback.", resp.status_code)
                return None
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            text = candidates[0]["content"]["parts"][0]["text"]
            return self._parse_json_safe(text)
        except Exception as exc:
            logger.warning("Gemini API unavailable (%s); using rule-based fallback.", exc)
            return None

    def test_connection(self) -> Dict[str, Any]:
        """Verify live Gemini API connectivity without leaking the API key."""
        if not self.api_key:
            return {
                "connected": False,
                "mode": self.active_mode,
                "message": "No Gemini API key configured. Running in transparent deterministic fallback mode.",
            }
        res = self.generate_json(
            "Reply with JSON {\"status\": \"ok\"}.",
            "Health check.",
        )
        if res and res.get("status") == "ok":
            return {"connected": True, "mode": self.active_mode, "message": "Gemini API responded normally."}
        return {
            "connected": False,
            "mode": "Rule-Based Fallback (Gemini call failed)",
            "message": "Gemini API call failed or returned invalid output; fallback remains active.",
        }

    @staticmethod
    def _parse_json_safe(raw: str) -> Optional[Dict[str, Any]]:
        cleaned = (raw or "").strip()
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else {"items": parsed}
        except Exception:
            return None
