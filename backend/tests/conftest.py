"""
Shared test fixtures using only Python stdlib unittest + Flask test client.
Each test gets a fresh in-memory SQLite DB for full isolation.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import tempfile
import pytest

# pytest is not installed; we'll use unittest instead — see test files.
