import os

from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    val = os.environ.get(key)
    if not val:
        raise RuntimeError(f"Missing required env var: {key}")
    return val


MODEL_CLARIFIER: str = _require("MODEL_CLARIFIER")
MODEL_ATTORNEY: str = _require("MODEL_ATTORNEY")
MODEL_EDITOR: str = _require("MODEL_EDITOR")
