"""Tests básicos del paquete que no necesitan una base de datos de ejemplo."""

import pytest

import pymdb_native


def test_dbapi_globals():
    assert pymdb_native.apilevel == "2.0"
    assert pymdb_native.threadsafety == 1
    assert pymdb_native.paramstyle == "format"


def test_version_is_available():
    assert isinstance(pymdb_native.__version__, str)
    assert pymdb_native.__version__


def test_exception_hierarchy():
    """PEP 249: Error > DatabaseError > {Data, Operational, Integrity, ...}."""
    assert issubclass(pymdb_native.Warning, Exception)
    assert issubclass(pymdb_native.InterfaceError, pymdb_native.Error)
    assert issubclass(pymdb_native.DatabaseError, pymdb_native.Error)

    for exc in (
        pymdb_native.DataError,
        pymdb_native.OperationalError,
        pymdb_native.IntegrityError,
        pymdb_native.InternalError,
        pymdb_native.ProgrammingError,
        pymdb_native.NotSupportedError,
    ):
        assert issubclass(exc, pymdb_native.DatabaseError)


def test_core_extension_is_loaded():
    import _pymdb_core

    for name in ("open", "close", "list_tables", "get_columns", "read_table"):
        assert hasattr(_pymdb_core, name)


def test_open_missing_file_raises_database_error(tmp_path):
    missing = tmp_path / "does-not-exist.accdb"
    with pytest.raises(pymdb_native.DatabaseError):
        pymdb_native.connect(str(missing))
