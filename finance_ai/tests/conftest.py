import os

# Set dummy values before any agent modules are imported.
# Prevents config/models.py and config/client.py from raising RuntimeError.
os.environ.setdefault("ANTHROPIC_AUTH_TOKEN", "test-token")
os.environ.setdefault("MODEL_CLARIFIER", "test-clarifier")
os.environ.setdefault("MODEL_ATTORNEY", "test-attorney")
os.environ.setdefault("MODEL_EDITOR", "test-editor")
