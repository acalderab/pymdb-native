# API Reference

## Module: `pymdb_native`

### `pymdb_native.connect(filepath: str, **kwargs) -> Connection`

Open a connection to an Access database.

```python
conn = pymdb_native.connect(r"C:\db.accdb")
# or
conn = pymdb_native.connect(r"C:\db.mdb")
```

**Parameters**

| Name | Type | Description |
|------|------|-------------|
| `filepath` | `str` | Path to `.mdb` (Jet) or `.accdb` (ACE) file |

**Returns**: `Connection` object

**Raises**: `DatabaseError` if file cannot be opened

---

### `pymdb_native.Connection`

#### `Connection.cursor() -> Cursor`
Create a new cursor.

#### `Connection.commit()`
No-op (Access is not transactional in this driver).

#### `Connection.rollback()`
No-op.

#### `Connection.close()`
Close the connection. Also called on context manager exit.

#### Context Manager Support
```python
with pymdb_native.connect(path) as conn:
    cur = conn.cursor()
    cur.execute(...)
```

---

### `pymdb_native.Cursor`

#### `Cursor.execute(operation: str, parameters: Sequence = None) -> Cursor`
Execute a SQL `SELECT` statement.

**Supported SQL**: Simple `SELECT` with optional `WHERE col = 'value'` equality filter.

```python
cur.execute("SELECT * FROM Table1")
cur.execute("SELECT Col1, Col2 FROM Table1 WHERE Col1 = 'value'")
```

#### `Cursor.fetchone() -> tuple | None`
Fetch next row.

#### `Cursor.fetchall() -> list[tuple]`
Fetch all remaining rows.

#### `Cursor.close()`
Close cursor.

#### `Cursor.description -> list[tuple]`
Read-only attribute describing columns (per DB-API 2.0).

---

## Low-Level C Extension: `_pymdb_core`

> **Internal use only** – exposed for advanced scenarios.

| Function | Description |
|----------|-------------|
| `_pymdb_core.open(path)` | Open DB, return opaque `Handle` |
| `_pymdb_core.close(handle)` | Close handle |
| `_pymdb_core.list_tables(handle, include_system=True)` | List table names |
| `_pymdb_core.get_columns(handle, table_name)` | Column metadata |
| `_pymdb_core.read_table(handle, table_name)` | Read all rows as list of tuples |

```python
import _pymdb_core

h = _pymdb_core.open(r"C:\db.accdb")
tables = _pymdb_core.list_tables(h, True)
cols = _pymdb_core.get_columns(h, "USysRibbons")
rows = _pymdb_core.read_table(h, "USysRibbons")
_pymdb_core.close(h)
```

---

## Exceptions

| Exception | Inherits | When Raised |
|-----------|----------|-------------|
| `pymdb_native.Warning` | `Exception` | Non-fatal warnings |
| `pymdb_native.Error` | `Exception` | Base class (native) |
| `pymdb_native.InterfaceError` | `Error` | Interface misuse |
| `pymdb_native.DatabaseError` | `Error` | Database-level errors (native) |
| `pymdb_native.DataError` | `DatabaseError` | Data processing errors |
| `pymdb_native.OperationalError` | `DatabaseError` | Connection/operation failures (native) |
| `pymdb_native.IntegrityError` | `DatabaseError` | Constraint violations |
| `pymdb_native.InternalError` | `DatabaseError` | Internal database errors |
| `pymdb_native.ProgrammingError` | `DatabaseError` | SQL syntax, wrong API usage |
| `pymdb_native.NotSupportedError` | `DatabaseError` | Unsupported feature |

`Error`, `DatabaseError` and `OperationalError` are the classes created by the
C extension; the remaining exceptions subclass them following DB-API 2.0.