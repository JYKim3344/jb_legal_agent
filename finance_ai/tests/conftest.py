import os

# config/models.py now uses os.environ.get() with empty default — no longer raises RuntimeError.
# Dummy values kept for reference; no longer strictly required.
# os.environ.setdefault("ANTHROPIC_AUTH_TOKEN", "test-token")
# os.environ.setdefault("MODEL_CLARIFIER", "test-clarifier")
# os.environ.setdefault("MODEL_ATTORNEY", "test-attorney")
# os.environ.setdefault("MODEL_EDITOR", "test-editor")
