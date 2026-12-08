import os
import tempfile

# This runs first so the tests use a test database and not the real one
os.environ["LANGREP_DB"] = os.path.join(tempfile.gettempdir(), "langrep_test.db")

