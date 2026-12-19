"""Shared pytest configuration ensuring isolated test SQLite database."""

import os
from pathlib import Path

TEST_DB_PATH = Path(__file__).resolve().parent / "test_suite.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SEED_ON_STARTUP"] = "true"
os.environ["SEED_MAX_JOBS"] = "5"
os.environ["LLM_PROVIDER"] = "disabled"

