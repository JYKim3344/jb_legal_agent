from __future__ import annotations

import os

import anthropic

_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if not os.environ.get("ANTHROPIC_AUTH_TOKEN") and not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("Missing required env var: ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY")
        # SDK auto-reads ANTHROPIC_AUTH_TOKEN (Bearer header) and ANTHROPIC_API_KEY (x-api-key header)
        _client = anthropic.Anthropic()
    return _client
