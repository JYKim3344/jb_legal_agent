import os

from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    val = os.environ.get(key)
    if not val:
        raise RuntimeError(f"Missing required env var: {key}")
    return val


# MODEL_* vars are kept for reference but no longer required —
# inference now routes through claude-code-sdk (Pro subscription auth).
# MODEL_CLARIFIER: str = _require("MODEL_CLARIFIER")
# MODEL_ATTORNEY: str = _require("MODEL_ATTORNEY")
# MODEL_EDITOR: str = _require("MODEL_EDITOR")
MODEL_CLARIFIER: str = os.environ.get("MODEL_CLARIFIER", "")
MODEL_ATTORNEY: str = os.environ.get("MODEL_ATTORNEY", "")
MODEL_EDITOR: str = os.environ.get("MODEL_EDITOR", "")
