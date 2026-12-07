# Plan de Publicación: `pymdb_native` (PyPI & GitHub)

> **Objetivo**: Estructurar, empaquetar y publicar el paquete Python nativo **`pymdb_native`** (basado en C extension y `libmdb`) en una carpeta independiente en `D:\dev_opencode\pymdb`, listándolo para GitHub y PyPI bajo el nombre `pymdb_native`.

---

## 📁 1. Estructura de Directorios en `D:\dev_opencode\pymdb`

Crea la siguiente estructura de archivos dentro de la carpeta:

```
pymdb/                          # <-- Carpeta raíz del repositorio (D:\dev_opencode\pymdb)
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   └── pymdb_native/           # <-- Paquete Python importable (name = "pymdb_native")
│       ├── __init__.py
│       ├── connection.py
│       ├── cursor.py
│       ├── _exceptions.py
│       └── py.typed
├── c_src/                      # Fuentes C (MDB Tools + _pymdb_core.c)
│   ├── _pymdb_core.c
│   ├── include/
│   └── ... (resto de archivos .c/.h de libmdb)
├── tests/
│   ├── conftest.py
│   ├── test_basic.py
│   └── test_ribbons.py
├── examples/
│   ├── list_tables.py
│   ├── extract_ribbons.py
│   └── read_custom_query.py
├── docs/
│   ├── index.md
│   ├── installation.md
│   └── api.md
├── .gitignore
├── .gitattributes
├── LICENSE
├── README.md
├── CHANGELOG.md
├── pyproject.toml
├── setup.py
└── MANIFEST.in
```

---

## ⚙️ 2. Archivos de Configuración Esenciales

### `pyproject.toml`
```toml
[build-system]
requires = ["setuptools>=68", "wheel", "setuptools-scm>=8"]
build-backend = "setuptools.build_meta"

[project]
name = "pymdb_native"
version = "0.1.0"
description = "Native Microsoft Access (.mdb/.accdb) driver for Python on Windows via libmdb"
readme = "README.md"
license = {text = "MIT"}
requires-python = ">=3.9"
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: Microsoft :: Windows",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: C",
    "Topic :: Database",
]
keywords = ["access", "mdb", "accdb", "jet", "ace", "database", "mdbtools"]
authors = [
    {name = "Tu Nombre", email = "tu@email.com"}
]
urls = {
    "Homepage" = "https://github.com/TU_USUARIO/pymdb-native",
    "Repository" = "https://github.com/TU_USUARIO/pymdb-native",
    "Issues" = "https://github.com/TU_USUARIO/pymdb-native/issues",
}

[tool.setuptools.packages.find]
where = ["src"]
include = ["pymdb_native*"]

[tool.setuptools.package-dir]
"" = "src"

[tool.setuptools.ext_modules]
pymdb_native = "setup.py:get_ext_modules"
```

### `setup.py`
```python
from __future__ import annotations
import sys
from pathlib import Path
from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext

ROOT = Path(__file__).parent
SRC_DIR = ROOT / "c_src"

IS_MSVC = sys.platform == "win32" and not sys.mingw

extra_compile_args = [
    "/std:c11",
    "/D_CRT_SECURE_NO_WARNINGS",
    "/DHAVE_ICONV=0",
    "/O2",
] if IS_MSVC else ["-std=c11", "-DHAVE_ICONV=0", "-O2"]

c_sources = [
    str(p.relative_to(ROOT))
    for p in SRC_DIR.rglob("*.c")
    if not p.name.startswith("test")
]

ext_modules = [
    Extension(
        name="_pymdb_core",
        sources=c_sources,
        include_dirs=[str(SRC_DIR / "include"), str(SRC_DIR)],
        define_macros=[("HAVE_ICONV", "0"), ("_CRT_SECURE_NO_WARNINGS", "1")],
        extra_compile_args=extra_compile_args,
        language="c",
    ),
]

class BuildExtCopyDLL(build_ext):
    def run(self):
        super().run()
        for output in self.get_outputs():
            if output.endswith(".pyd") or output.endswith(".so"):
                dst = ROOT / "src" / "pymdb_native" / Path(output).name
                self.copy_file(output, str(dst))

def get_ext_modules():
    return ext_modules

if __name__ == "__main__":
    setup(
        ext_modules=ext_modules,
        cmdclass={"build_ext": BuildExtCopyDLL},
    )
```

---

## 🚀 3. Pasos para Publicación

1. **Copiar fuentes y código C actual** desde `py_ribbon_creator/pymdb_native` a `D:\dev_opencode\pymdb`.
2. **Inicializar Git**:
   ```bash
   cd D:\dev_opencode\pymdb
   git init
   git add .
   git commit -m "feat: initial commit for pymdb_native v0.1.0"
   git branch -M main
   ```
3. **Crear repositorio en GitHub** (nombre repo: `pymdb-native`):
   ```bash
   gh repo create pymdb-native --public --source=. --push
   ```
4. **Compilar y Probar localmente**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -e .[dev]
   pytest
   ```
5. **Publicar en PyPI** (vía GitHub Actions al crear un release tag `v0.1.0`):
   ```bash
   git tag v0.1.0
   git push origin v0.1.0
   ```
   *(Configura **Trusted Publishing** en PyPI asociado al repositorio `pymdb-native`)*.

---

## 📋 4. Checklist Rápido de Copia de Archivos (PowerShell)

```powershell
# Ejecutar desde D:\dev_opencode\pymdb

# 1. Código C (extensión nativa)
Copy-Item -Recurse "D:\dev_opencode\py_ribbon_creator\pymdb_native\src\" "D:\dev_opencode\pymdb\c_src\"

# 2. Wrapper Python (paquete pymdb_native)
Copy-Item -Recurse "D:\dev_opencode\py_ribbon_creator\pymdb_native\pymdb\" "D:\dev_opencode\pymdb\src\pymdb_native\"

# 3. Tests / Ejemplos / Docs (adaptar rutas según existan)
# Copy-Item "D:\dev_opencode\py_ribbon_creator\tests\*" "D:\dev_opencode\pymdb\tests\" -Recurse
# Copy-Item "D:\dev_opencode\py_ribbon_creator\examples\*" "D:\dev_opencode\pymdb\examples\" -Recurse

# 4. Verificar estructura
tree D:\dev_opencode\pymdb /F
```

Después de copiar, ya puedes ejecutar `git init`, `git add .`, `git commit ...` y seguir el plan.