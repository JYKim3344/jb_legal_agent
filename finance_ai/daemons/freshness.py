from __future__ import annotations

import hashlib
import json
import logging
import os
import time

import httpx

from finance_ai.rag.ingest import ingest_law_json

logger = logging.getLogger(__name__)

LAW_API_BASE = "https://www.law.go.kr/DRF/lawService.do"
POLL_INTERVAL = int(os.environ.get("FRESHNESS_POLL_INTERVAL", "3600"))

_checksums: dict[str, str] = {}


def _fetch_law_text(law_id: str) -> str:
    params = {
        "OC": os.environ.get("LAW_API_KEY", ""),
        "target": "law",
        "ID": law_id,
        "type": "JSON",
    }
    response = httpx.get(LAW_API_BASE, params=params, timeout=30)
    response.raise_for_status()
    return response.text


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def check_and_update(law_id: str) -> bool:
    """Returns True if the law was updated and re-indexed."""
    try:
        text = _fetch_law_text(law_id)
    except Exception as exc:
        logger.warning("Failed to fetch law %s: %s", law_id, exc)
        return False

    new_checksum = _checksum(text)
    if _checksums.get(law_id) == new_checksum:
        return False

    logger.info("Law %s changed — re-indexing", law_id)
    _checksums[law_id] = new_checksum
    try:
        law_data = json.loads(text)
        ingest_law_json(law_data)
    except Exception as e:
        logger.error("Failed to parse and ingest law JSON for %s: %s", law_id, e)
        return False
    return True


def run_daemon(law_ids: list[str]) -> None:
    logger.info("Freshness daemon started. Watching %d laws.", len(law_ids))
    while True:
        for law_id in law_ids:
            if check_and_update(law_id):
                logger.info("Re-indexed: %s", law_id)
        time.sleep(POLL_INTERVAL)
