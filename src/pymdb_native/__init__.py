"""
pymdb_native - Native Microsoft Access database driver for Python (Windows)
DB-API 2.0 compliant wrapper around libmdb (MDB Tools).
"""
from __future__ import annotations

# Importar versión desde _version.py (generado por setuptools-scm)
try:
    from ._version import __version__
except ImportError:
    __version__ = "0.0.0-dev"

# DB-API 2.0 module globals
apilevel = "2.0"
threadsafety = 1  # Threads may share the module, not connections
paramstyle = "format"  # ANSI C printf style (%s, %d, etc.)

# Exceptions (DB-API 2.0 hierarchy)
from _pymdb_core import Error as _CoreError
from _pymdb_core import DatabaseError as _CoreDatabaseError
from _pymdb_core import OperationalError as _CoreOperationalError


class Error(_CoreError):
    """Base class for all pymdb_native errors."""
    pass


class Warning(Error):
    """Raised for important warnings."""
    pass


class InterfaceError(Error):
    """Errors related to the database interface."""
    pass


class DatabaseError(_CoreDatabaseError):
    """Errors related to the database."""
    pass


class DataError(DatabaseError):
    """Errors due to problems with the processed data."""
    pass


class OperationalError(_CoreOperationalError):
    """Errors related to the database's operation."""
    pass


class IntegrityError(DatabaseError):
    """Relational integrity violations."""
    pass


class InternalError(DatabaseError):
    """Internal database errors."""
    pass


class ProgrammingError(DatabaseError):
    """Programming errors (SQL syntax, etc.)."""
    pass


class NotSupportedError(DatabaseError):
    """Method or API not supported by the database."""
    pass


# Core C extension (compilada como _pymdb_core.pyd)
try:
    import _pymdb_core
except ImportError as e:
    raise ImportError(
        "C extension _pymdb_core not found. "
        "Run `pip install -e .` or `python setup.py build_ext --inplace`"
    ) from e

import re


class Connection:
    def __init__(self, filepath):
        self._handle = _pymdb_core.open(filepath)
        self._closed = False

    def cursor(self):
        if self._closed:
            raise OperationalError("Connection is closed")
        return Cursor(self._handle)

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        if not self._closed:
            _pymdb_core.close(self._handle)
            self._handle = None
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class Cursor:
    def __init__(self, handle):
        self._handle = handle
        self._rows = []
        self._description = None
        self._rownumber = 0
        self._closed = False

    def execute(self, operation, parameters=None):
        if self._closed:
            raise OperationalError("Cursor is closed")

        # Simple SQL parser for SELECT queries
        # e.g., SELECT RibbonName, RibbonXML FROM USysRibbons WHERE ...
        op_clean = operation.strip()
        match = re.match(r"SELECT\s+(.*?)\s+FROM\s+([^\s;]+)(?:\s+WHERE\s+(.*))?", op_clean, re.IGNORECASE)
        if not match:
            raise OperationalError(f"Unsupported query or syntax: {operation}")

        cols_part, table_name, where_part = match.groups()
        table_name = table_name.strip("[]`\"'")

        # Get table columns
        all_cols = _pymdb_core.get_columns(self._handle, table_name)
        col_names = [c["name"] for c in all_cols]

        # Determine projected columns
        if cols_part.strip() == "*":
            proj_indices = list(range(len(col_names)))
            self._description = [(c["name"], c["type"], None, c["size"], c["size"], 0, True) for c in all_cols]
        else:
            requested = [c.strip("[]`\"' ") for c in cols_part.split(",")]
            proj_indices = []
            self._description = []
            for req in requested:
                if req not in col_names:
                    raise OperationalError(f"Column not found: {req}")
                idx = col_names.index(req)
                proj_indices.append(idx)
                c = all_cols[idx]
                self._description.append((c["name"], c["type"], None, c["size"], c["size"], 0, True))

        # Read raw rows
        raw_rows = _pymdb_core.read_table(self._handle, table_name)

        # Filter WHERE if simple equality
        filtered_rows = []
        for row in raw_rows:
            if where_part:
                # Simple WHERE parser e.g. RibbonName = 'menu_principal'
                w_match = re.match(r"([^\s=]+)\s*=\s*(['\"])(.*?)\2", where_part.strip())
                if w_match:
                    w_col, _, w_val = w_match.groups()
                    w_col = w_col.strip("[]`\"'")
                    if w_col in col_names:
                        c_idx = col_names.index(w_col)
                        if str(row[c_idx]) != w_val:
                            continue

            # Project columns
            proj_row = tuple(row[idx] for idx in proj_indices)
            filtered_rows.append(proj_row)

        self._rows = filtered_rows
        self._rownumber = 0

    def fetchone(self):
        if self._closed:
            raise OperationalError("Cursor is closed")
        if self._rownumber >= len(self._rows):
            return None
        row = self._rows[self._rownumber]
        self._rownumber += 1
        return row

    def fetchall(self):
        if self._closed:
            raise OperationalError("Cursor is closed")
        rows = self._rows[self._rownumber:]
        self._rownumber = len(self._rows)
        return rows

    def close(self):
        self._closed = True

    @property
    def description(self):
        return self._description

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Public API
def connect(filepath: str, **kwargs) -> Connection:
    """Open a connection to an Access database (.mdb or .accdb)."""
    return Connection(filepath, **kwargs)


__all__ = [
    # DB-API 2.0
    "apilevel",
    "threadsafety",
    "paramstyle",
    "connect",
    # Exceptions
    "Error",
    "Warning",
    "InterfaceError",
    "DatabaseError",
    "DataError",
    "OperationalError",
    "IntegrityError",
    "InternalError",
    "ProgrammingError",
    "NotSupportedError",
    # Types
    "Connection",
    "Cursor",
    # Version
    "__version__",
]