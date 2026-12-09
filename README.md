# pymdb_native

[![Versión PyPI](https://img.shields.io/pypi/v/pymdb_native.svg)](https://pypi.org/project/pymdb_native/)
[![Versiones Python](https://img.shields.io/pypi/pyversions/pymdb_native.svg)](https://pypi.org/project/pymdb_native/)
[![Licencia](https://img.shields.io/pypi/l/pymdb_native.svg)](LICENSE)
[![Build](https://github.com/acalderab/pymdb-native/actions/workflows/ci.yml/badge.svg)](https://github.com/acalderab/pymdb-native/actions)

**Controlador nativo de Microsoft Access (.mdb / .accdb) para Python en Windows.**

Envuelve **libmdb** de [MDB Tools](https://github.com/mdbtools/mdbtools) como una extensión C (`_pymdb_core.pyd`), proporcionando una interfaz compatible con **PEP 249 (DB-API 2.0)**. Diseñado para Windows (CPython 3.9+, 64-bit, MSVC).

---

## ✨ Características

- 🚀 **Rendimiento nativo** – Extensión C, no requiere drivers ODBC/Jet/ACE
- 📋 **Tablas del sistema** – Lee `USysRibbons`, `MSysObjects`, etc.
- 📝 **Memo / Texto largo** – Soporte completo para campos de texto grande (XML de ribbons, etc.)
- 🌐 **Unicode / UTF-8** – Manejo correcto de codificación para ACCDB
- 🔌 **DB-API 2.0** – `connect()`, `cursor()`, `execute()`, `fetchall()` estándar
- 🛡️ **Worker aislado** – Patrón de subproceso opcional para apps GUI (PySide6/Qt)

---

## 📦 Instalación

```bash
pip install pymdb_native
```

> **Solo Windows** (wheels precompilados para CPython 3.9–3.13, 64-bit).  
> Requiere **Visual C++ Redistributable** (se instala automáticamente con Python).

---

## 🚀 Inicio rápido

```python
import pymdb_native

# Abrir base de datos
conn = pymdb_native.connect(r"C:\ruta\a\basedatos.accdb")
cur = conn.cursor()

# Listar tablas de usuario
cur.execute("SELECT * FROM MSysObjects WHERE Type=1 AND Flags=0")
tablas = [row[1] for row in cur.fetchall()]
print("Tablas de usuario:", tablas)

# Leer ribbons (tabla del sistema)
cur.execute("SELECT RibbonName, RibbonXML FROM USysRibbons")
for nombre, xml in cur.fetchall():
    print(f"=== {nombre} ===")
    print(xml[:200], "...")

conn.close()
```

---

## 📖 Documentación

| Tema | Enlace |
|------|--------|
| Instalación | [docs/installation.md](docs/installation.md) |
| Referencia API | [docs/api.md](docs/api.md) |
| Documentación del código | [docs/codigo.md](docs/codigo.md) |
| Ejemplos | [examples/](examples/) |
| Cambios | [CHANGELOG.md](CHANGELOG.md) |

---

## 🧪 Pruebas

```bash
# Ejecutar pruebas (requiere una BD .accdb de prueba)
pytest tests/ -v
```

---

## ⚙️ Desarrollo

```bash
# Clonar y configurar
git clone https://github.com/acalderab/pymdb-native.git
cd pymdb-native
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]

# Compilar extensión C manualmente
python setup.py build_ext --inplace

# Construir un wheel para la versión actual de Python (requiere MSVC)
build_wheel.bat

# Ejecutar pruebas
pytest

# Lint / formato
ruff check .
black .
```

---

## 📄 Licencia

Licencia MIT – ver [LICENSE](LICENSE) para detalles.

---

## 🙏 Agradecimientos

- [MDB Tools](https://github.com/mdbtools/mdbtools) – la librería `libmdb` subyacente
- Especificaciones de Microsoft Access / Jet / ACE