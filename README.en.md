# pymdb_native

[![PyPI version](https://img.shields.io/pypi/v/pymdb_native.svg)](https://pypi.org/project/pymdb_native/)
[![Python versions](https://img.shields.io/pypi/pyversions/pymdb_native.svg)](https://pypi.org/project/pymdb_native/)
[![License](https://img.shields.io/pypi/l/pymdb_native.svg)](LICENSE)
[![Build](https://github.com/acalderab/pymdb-native/actions/workflows/ci.yml/badge.svg)](https://github.com/acalderab/pymdb-native/actions)

**Native Microsoft Access (.mdb / .accdb) database driver for Python on Windows.**

Wraps **libmdb** from [MDB Tools](https://github.com/mdbtools/mdbtools) as a C extension (`_pymdb_core.pyd`), providing a **PEP 249 (DB-API 2.0)** compliant interface. Designed for Windows (CPython 3.9+, 64-bit, MSVC).

---

## ✨ Features

- 🚀 **Native performance** – C extension, no ODBC/Jet/ACE drivers required
- 📋 **System tables** – Reads `USysRibbons`, `MSysObjects`, etc.
- 📝 **Memo / Long Text** – Full support for large text fields (ribbon XML, etc.)
- 🌐 **Unicode / UTF-8** – Proper encoding handling for ACCDB
- 🔌 **DB-API 2.0** – Standard `connect()`, `cursor()`, `execute()`, `fetchall()`
- 🛡️ **Isolated worker** – Optional subprocess isolation for GUI apps (PySide6/Qt)

---

## 📦 Installation

```bash
pip install pymdb_native
```

> **Windows only** (pre-compiled wheels for CPython 3.9–3.13, 64-bit).  
> Requires **Visual C++ Redistributable** (installed automatically with Python).

---

## 🚀 Quick Start

```python
import pymdb_native

# Open database
conn = pymdb_native.connect(r"C:\path\to\database.accdb")
cur = conn.cursor()

# List tables
cur.execute("SELECT * FROM MSysObjects WHERE Type=1 AND Flags=0")
tables = [row[1] for row in cur.fetchall()]
print("User tables:", tables)

# Read ribbons (system table)
cur.execute("SELECT RibbonName, RibbonXML FROM USysRibbons")
for name, xml in cur.fetchall():
    print(f"=== {name} ===")
    print(xml[:200], "...")

conn.close()
```

---

## 📖 Documentation

| Topic | Link |
|-------|------|
| Installation | [docs/installation.md](docs/installation.md) |
| API Reference | [docs/api.md](docs/api.md) |
| Code documentation (Spanish) | [docs/codigo.md](docs/codigo.md) |
| Examples | [examples/](examples/) |
| Changelog | [CHANGELOG.md](CHANGELOG.md) |

---

## 🧪 Testing

```bash
# Run tests (requires a sample .accdb)
pytest tests/ -v
```

---

## ⚙️ Development

```bash
# Clone & setup
git clone https://github.com/acalderab/pymdb-native.git
cd pymdb-native
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]

# Build C extension manually
python setup.py build_ext --inplace

# Build a wheel for the current Python version (requires MSVC)
build_wheel.bat

# Run tests
pytest

# Lint / format
ruff check .
black .
```

---

## 📄 License

MIT License – see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [MDB Tools](https://github.com/mdbtools/mdbtools) – the underlying `libmdb` library
- Microsoft Access / Jet / ACE engine specifications