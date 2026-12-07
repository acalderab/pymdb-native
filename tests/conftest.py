"""Pytest configuration and fixtures."""
import pytest
import os

# Ruta a una BD de prueba (pequeña, ~100 KB)
# Poner en tests/data/sample.accdb o usar variable de entorno
SAMPLE_DB = os.getenv("PYMDB_TEST_DB", "tests/data/sample.accdb")

@pytest.fixture(scope="session")
def db_path():
    if not os.path.exists(SAMPLE_DB):
        pytest.skip(f"Test database not found at {SAMPLE_DB}")
    return SAMPLE_DB

@pytest.fixture
def conn(db_path):
    import pymdb_native
    conn = pymdb_native.connect(db_path)
    yield conn
    conn.close()