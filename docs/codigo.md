# Documentación del código

Esta guía describe cómo está construido `pymdb_native` y cómo se relacionan sus
capas. Está pensada para quien vaya a mantener el proyecto, no para quien solo
quiera usarlo (para eso están [api.md](api.md) y [installation.md](installation.md)).

> **Alcance:** versión 0.1.0. La evidencia del binario corresponde al wheel
> publicado para CPython 3.13 en Windows x64.

---

## 1. Visión general

`pymdb_native` es un driver **de solo lectura** para archivos de Microsoft Access
(`.mdb` de Jet y `.accdb` de ACE). Se compone de dos capas:

1. **Capa Python** (`src/pymdb_native/`): implementa la interfaz DB-API 2.0
   (PEP 249) y traduce las consultas `SELECT` a llamadas de la extensión.
2. **Capa nativa** (`c_src/_pymdb_core.c`): envuelve [MDB Tools](https://github.com/mdbtools/mdbtools)
   (libmdb), que hace el trabajo real de abrir el archivo, leer el catálogo y
   decodificar las filas.

El paquete no usa ODBC, COM ni el motor ACE de Microsoft: lee el formato del
archivo directamente.

---

## 2. Estructura del repositorio

| Ruta | Rol |
|---|---|
| `src/pymdb_native/__init__.py` | API pública: `connect`, `Connection`, `Cursor`, excepciones, globals DB-API |
| `src/pymdb_native/_version.py` | Resuelve `__version__` desde los metadatos instalados |
| `src/_pymdb_core.pyi` | Stubs de tipos de la extensión C (solo para mypy) |
| `c_src/_pymdb_core.c` | **Único código C propio**: pegamento CPython ↔ libmdb |
| `c_src/*.c`, `c_src/include/*.h` | libmdb (MDB Tools) vendorizado; no es código del proyecto |
| `tests/` | Pruebas de paquete (sin BD) y de integración (con BD) |
| `examples/` | Scripts de ejemplo ejecutables |
| `docs/` | Documentación |
| `setup.py` | Define la extensión y compila con MSVC |
| `pyproject.toml` | Metadatos, dependencias y configuración de herramientas |
| `build_wheel.bat` | Compilación local del wheel con MSVC |
| `.github/workflows/ci.yml` | CI: lint, tests, wheels cp39–cp313, sdist y publicación |

---

## 3. Arquitectura por capas

```
Aplicación Python
   │  connect() / cursor() / execute() / fetchall()
   ▼
pymdb_native/__init__.py        (Python, DB-API 2.0)
   │  _pymdb_core.open / get_columns / read_table / close
   ▼
_pymdb_core.pyd                 (C, CPython C API)
   │  mdb_open / mdb_read_catalog / mdb_fetch_row / ...
   ▼
libmdb (MDB Tools, C)           (lectura del formato Jet/ACE)
   │
   ▼
archivo .mdb / .accdb           (solo lectura)
```

La frontera entre Python y C es mínima: cinco funciones y un tipo opaco
(`Handle`). Toda la lógica SQL (proyección, `WHERE`, `description`) vive en
Python; la capa C solo expone hechos de la base de datos.

---

## 4. Capa Python

### 4.1 Globals DB-API

| Global | Valor | Significado |
|---|---|---|
| `apilevel` | `"2.0"` | Nivel de la especificación soportado |
| `threadsafety` | `1` | El módulo puede compartirse entre hilos; las conexiones no |
| `paramstyle` | `"format"` | Estilo `%s` (aunque no hay parametrización real) |

### 4.2 Excepciones

`Error`, `DatabaseError` y `OperationalError` **son** las clases creadas por la
extensión C (`_pymdb_core`). Se exponen directamente para que los errores
nativos se puedan capturar con `except pymdb_native.Error`.

El resto de la jerarquía se define en Python y sigue PEP 249:

```
Exception
├── Warning
└── Error                (clase nativa)
    ├── InterfaceError
    └── DatabaseError    (clase nativa)
        ├── DataError
        ├── OperationalError   (clase nativa)
        ├── IntegrityError
        ├── InternalError
        ├── ProgrammingError
        └── NotSupportedError
```

En C, `OperationalError` deriva de `DatabaseError`, que a su vez deriva de
`Error`. Esto garantiza que `except pymdb_native.DatabaseError` capture también
los fallos de tabla/handle lanzados por el binario.

### 4.3 `Connection`

- `__init__(filepath)` llama a `_pymdb_core.open(filepath)`; si falla, la
  extensión lanza `DatabaseError`.
- `cursor()` crea un `Cursor` que comparte el mismo `Handle`.
- `close()` cierra el handle nativo y es idempotente.
- `commit()` y `rollback()` son no-ops: el driver no escribe.
- Implementa el protocolo de contexto (`with ... as conn`).

### 4.4 `Cursor` y flujo de `execute`

`execute()` es un parser deliberadamente simple:

1. Aplica la expresión regular
   `SELECT <columnas> FROM <tabla> [WHERE <condición>]`.
2. Pide a la capa C los metadatos de **todas** las columnas
   (`_pymdb_core.get_columns`).
3. Valida las columnas solicitadas y construye `description` con tuplas de
   7 elementos, como exige DB-API 2.0.
4. Lee la tabla completa con `_pymdb_core.read_table`.
5. Aplica el `WHERE` en Python: solo se admite **igualdad simple**
   (`col = 'valor'`); no hay `AND`, `OR`, `LIKE`, etc.
6. Proyecta las columnas y guarda las filas en `self._rows`.

Consecuencias:

- El resultado se materializa **entero en memoria** al ejecutar.
- `parameters` se acepta por compatibilidad, pero se ignora.
- `fetchone()` y `fetchall()` solo recorren `self._rows`.
- `execute()` no devuelve `self` (valor de retorno `None`).

### 4.5 `connect()`

Es un envoltorio de `Connection(filepath)`. Los `**kwargs` se reenvían, aunque
hoy `Connection` no usa ninguno.

---

## 5. Capa nativa (`_pymdb_core`)

### 5.1 Handle

`MdbHandleObject` es un tipo Python que guarda:

- `MdbHandle *mdb`: el handle de libmdb.
- `char *filepath`: copia de la ruta, para diagnóstico.

Es opaco para Python y se libera en `tp_dealloc` (cierra la BD y libera la
ruta).

### 5.2 Funciones exportadas

| Función | Entrada | Salida | Errores |
|---|---|---|---|
| `open(path)` | ruta `str` | `Handle` | `DatabaseError` si no abre o no lee el catálogo |
| `close(handle)` | `Handle` | `None` | — (idempotente) |
| `list_tables(handle, include_system=1)` | handle, flag | `list[str]` | `OperationalError` si el handle está cerrado |
| `get_columns(handle, table)` | handle, nombre | `list[dict]` con `name`, `type`, `size`, `is_fixed` | `OperationalError` si la tabla no existe |
| `read_table(handle, table)` | handle, nombre | `list[tuple]` | `OperationalError` si la tabla no existe |

`list_tables` recorre el catálogo y filtra `MDB_TABLE`; con
`include_system=False` excluye las tablas de sistema (`MSys*`, `USys*`).

### 5.3 Conversión de datos y Unicode

- **TEXT**: libmdb ya convierte UTF-16LE a UTF-8 en ACCDB; el pegamento usa
  `PyUnicode_Decode(..., "utf-8", "replace")`.
- **MEMO / Long Text**: se lee con `mdb_col_to_string` y también se decodifica
  como UTF-8 con `"replace"`.
- **OLE**: se lee completo con `mdb_ole_read_full` y se convierte con
  `mdb_unicode2ascii` antes de decodificar.
- **NULL / columnas vacías**: se devuelve `None`.
- **Numéricos**: se convierten a texto con `mdb_col_to_string` y luego a `str`.

Los buffers de columna se dimensionan con `col_size + 1024` (mínimo 8 KB) y los
campos MEMO reciben **1 MB**. El tamaño de bind global de libmdb también se
ajusta a 1 MB para evitar desbordes con XML de ribbons grandes.

### 5.4 Memoria y errores

- Los buffers se reservan con `PyMem_Malloc` y se liberan en un bloque
  `cleanup` común.
- Si falla una reserva, se libera lo ya asignado y se lanza `MemoryError`.
- Los errores nativos se crean una sola vez en `PyInit__pymdb_core` con
  `PyErr_NewException`.

---

## 6. Flujo completo de una consulta

Ejemplo: `SELECT RibbonName, RibbonXML FROM USysRibbons WHERE RibbonName = 'menu_principal'`

1. `Cursor.execute` valida la sintaxis con la regex.
2. `_pymdb_core.get_columns` abre la tabla (`mdb_read_table_by_name`), lee sus
   columnas y devuelve metadatos.
3. Python comprueba que `RibbonName` y `RibbonXML` existen y arma
   `description`.
4. `_pymdb_core.read_table` recorre la tabla con `mdb_fetch_row`, convierte
   cada celda y devuelve una lista de tuplas.
5. Python filtra por la igualdad y proyecta las dos columnas.
6. `fetchall()` devuelve las filas restantes.

---

## 7. `c_src/`: libmdb vendorizado

Solo `c_src/_pymdb_core.c` es código de este proyecto. El resto
(`catalog.c`, `data.c`, `table.c`, `file.c`, `iconv.c`, etc.) es libmdb de MDB
Tools, incluido para que el wheel no dependa de una instalación externa.

Consecuencias prácticas:

- No se deben aplicar cambios de estilo o refactors masivos a esos archivos.
- Si se actualiza libmdb, hay que reemplazar el árbol completo y recompilar.
- `iconv` está desactivado (`HAVE_ICONV=0`); la conversión se hace dentro de
  libmdb y del pegamento.

---

## 8. Pruebas

| Archivo | Necesita BD | Qué cubre |
|---|---|---|
| `tests/test_package.py` | No | Globals DB-API, versión, jerarquía de excepciones, carga del `.pyd`, error al abrir un archivo inexistente |
| `tests/test_basic.py` | Sí | Conexión, context manager, listado de tablas, `description` |
| `tests/test_ribbons.py` | Sí | `USysRibbons` y extracción de XML |

La BD de integración se indica con `PYMDB_TEST_DB` o se coloca en
`tests/data/sample.accdb`. Si no existe, las pruebas de integración se saltan
(`pytest.skip`), de modo que el CI puede ejecutarse sin datos propietarios.

---

## 9. Compilación y empaquetado

- `setup.py` define `Extension(name="_pymdb_core", ...)`: el módulo es de
  **primer nivel**, no un submódulo de `pymdb_native`.
- MSVC compila con `/std:c11`, `/utf-8`, `/O2`, `/D_CRT_SECURE_NO_WARNINGS` y
  `HAVE_ICONV=0`.
- `BuildExtCopyDLL` copia el `.pyd` a `src/` para que funcione la instalación
  editable.
- El wheel resultante es específico de plataforma y versión:
  `cp3XX-cp3XX-win_amd64`, con el `.pyd` en la raíz de `site-packages`.
- `cibuildwheel` genera cp39–cp313 en el CI; `python -m build --sdist` genera
  el `.tar.gz` con todo `c_src/`.
- Compilación local: `build_wheel.bat` (detecta MSVC con `vswhere`).

---

## 10. Evidencia REA del artefacto publicado

Los datos siguientes se obtuvieron con REA sobre el `.pyd` instalado desde PyPI
(`pymdb_native` 0.1.0, CPython 3.13). Son observaciones **estáticas** del
binario, no una ejecución.

### 10.1 Identidad

| Dato | Valor |
|---|---|
| Archivo | `_pymdb_core.cp313-win_amd64.pyd` |
| Formato | PE32+ (AMD64), 63 488 bytes |
| SHA-256 | `bac6189decc751e1cdc748cf398b87dcde1e186a1eb99a40a11b9b85dddb975f` |

### 10.2 Exportaciones

- Export table: 1 entrada, cobertura completa.
- `PyInit__pymdb_core` (ordinal 1): el único punto de entrada del módulo.

Evidencia: `ev_9a34c55be956838393289a2253e8ed528903dd36dddd86922bfc51fcf5c2bfbf`.

### 10.3 Importaciones

| DLL | Funciones | Ejemplos relevantes |
|---|---|---|
| `python313.dll` | 23 | `PyUnicode_Decode`, `PyMem_Malloc`, `PyMem_Free`, `PyErr_NewException`, `PyModule_Create2`, `PyList_New`, `PyDict_SetItemString` |
| `KERNEL32.dll` | 7 | `QueryPerformanceCounter`, `IsProcessorFeaturePresent` |
| `VCRUNTIME140.dll` | 5 | `memcpy`, `memset`, `__C_specific_handler` |
| `api-ms-win-crt-*` | 40 | `malloc`, `free`, `fopen`, `strlen`, `qsort`, `getenv` |

Evidencia: `ev_abe4b0b2617b3149128737e93c85d2a0f148ab051653c5dc6ef3234887a1d32b`.

La dependencia directa de `python313.dll` confirma que el wheel está atado a la
versión menor de CPython; de ahí un wheel por `cp3XX`.

### 10.4 Hardening (PE)

| Propiedad | Estado |
|---|---|
| `dynamic_base` (ASLR) | habilitado |
| `high_entropy_va` | habilitado |
| `nx_compat` (DEP) | habilitado |
| `cfg_instrumented` | habilitado (declaración del linker) |
| `force_integrity` | deshabilitado |
| `guard_cf` | deshabilitado |
| `authenticode_present` | deshabilitado (sin firma) |

Evidencia: `ev_4041813aaba9328a911f97f92545ee30bd919c1cef98d678fb15a4168b8068de`.

### 10.5 Límites de esta evidencia

- Los exports se copian de la tabla PE; no demuestran que la función sea
  invocable ni su comportamiento en ejecución.
- `cfg_instrumented` es una marca del linker, no una comprobación de que los
  chequeos de CFG se ejecuten.
- La ausencia de Authenticode indica que el `.pyd` no va firmado; Windows lo
  cargará igualmente desde `site-packages`.
- El análisis corresponde solo a cp313. Los demás wheels comparten código
  fuente, pero no se inspeccionaron binario por binario.

Para reproducirlo, con REA disponible:

```text
inspect_native_exports(path)
inspect_pe_imports(path)
inspect_binary_hardening(path)
```

---

## 11. Mantenimiento

- **Cambios de API Python:** `src/pymdb_native/__init__.py` (docstrings y
  `tests/test_package.py`).
- **Cambios de lectura/conversión:** `c_src/_pymdb_core.c`; recompilar y probar
  con una BD real que tenga Memo/ribbons.
- **Nueva versión:** subir `version` en `pyproject.toml`, actualizar
  `CHANGELOG.md`, crear el tag `vX.Y.Z` y publicar la GitHub Release.
- **No editar** los archivos vendorizados de libmdb salvo para actualizar el
  upstream.
