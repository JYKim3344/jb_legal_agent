from __future__ import annotations

import os

import anthropic

_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("Missing required env var: ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY")
        _client = anthropic.Anthropic(api_key=api_key)
    return _client
