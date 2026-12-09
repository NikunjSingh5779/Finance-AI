import os
import shutil
import tempfile
from pathlib import Path

import pytest

_TMP_DB_DIR = Path(tempfile.mkdtemp(prefix="financeai-tests-"))
_TMP_DB = _TMP_DB_DIR / "finance.db"


def pytest_configure(config):
    # Runs before test collection, so app.main's load_dotenv() (override=False)
    # will not clobber these.
    os.environ["DB_PATH"] = str(_TMP_DB)
    os.environ.pop("DATABASE_URL", None)


def pytest_unconfigure(config):
    shutil.rmtree(_TMP_DB_DIR, ignore_errors=True)
