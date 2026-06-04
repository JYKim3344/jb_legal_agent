from __future__ import annotations

import os

import chromadb

_client: chromadb.ClientAPI | None = None
COLLECTION_NAME = "finance_law"


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        db_path = os.environ.get("LOCAL_DB_PATH", "./data/chromadb")
        _client = chromadb.PersistentClient(path=db_path)
    return _client


def get_collection() -> chromadb.Collection:
    return _get_client().get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
