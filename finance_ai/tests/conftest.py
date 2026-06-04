import os

# Set dummy model names before any agent modules are imported.
# Prevents config/models.py from raising RuntimeError during test collection.
os.environ.setdefault("MODEL_CLARIFIER", "test-clarifier")
os.environ.setdefault("MODEL_ATTORNEY", "test-attorney")
os.environ.setdefault("MODEL_EDITOR", "test-editor")
