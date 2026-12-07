# Installation Guide

## Requirements

- **Windows 10/11** (64-bit)
- **Python 3.9 – 3.13** (64-bit, CPython)
- **Visual C++ Redistributable** (installed with Python)

## From PyPI (recommended)

```bash
pip install pymdb_native
```

Pre-compiled wheels are provided for:
- `cp39` – `cp313`
- `win_amd64`

## From Source (development)

```bash
git clone https://github.com/TU_USUARIO/pymdb-native.git
cd pymdb-native

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install in editable mode with dev dependencies
pip install -e .[dev]

# This compiles the C extension using MSVC (requires Visual Studio Build Tools)
```

### Build Prerequisites (Windows)

1. **Visual Studio 2022** (Community/Professional/Enterprise) **or**  
   **Visual Studio Build Tools 2022** – select *"Desktop development with C++"* workload
2. **Windows 10 SDK** (included in the workload above)

The build uses `/std:c11` and `/D_CRT_SECURE_NO_WARNINGS`.

## Verifying Installation

```python
import pymdb_native
print(pymdb_native.__version__)
# 0.1.0

conn = pymdb_native.connect(r"C:\test.accdb")
print("Connected!")
conn.close()
```

## Troubleshooting

| Error | Solution |
|-------|----------|
| `Microsoft Visual C++ 14.0 or greater is required` | Install VS Build Tools with C++ workload |
| `ImportError: DLL load failed` | Ensure VC++ Redistributable is installed; try `pip install --force-reinstall pymdb_native` |
| `ModuleNotFoundError: No module named '_pymdb_core'` | Run `python setup.py build_ext --inplace` in source tree |