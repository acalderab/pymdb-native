"""
pymdb_native - Driver nativo de Microsoft Access para Python (Windows).

Implementa la interfaz DB-API 2.0 (PEP 249) sobre la extensión C
``_pymdb_core``, que utiliza libmdb (MDB Tools) para leer archivos ``.mdb``
(Jet) y ``.accdb`` (ACE) en modo solo lectura.

La extensión C se importa como módulo de primer nivel; esta capa y
``_pymdb_core`` se distribuyen juntos en el mismo wheel.
"""

from __future__ import annotations

import re

# Core C extension (compilada como _pymdb_core.pyd)
try:
    import _pymdb_core
except ImportError as e:
    raise ImportError(
        "C extension _pymdb_core not found. "
        "Run `pip install -e .` or `python setup.py build_ext --inplace`"
    ) from e

# Importar versión desde _version.py
try:
    from ._version import __version__
except ImportError:
    __version__ = "0.0.0-dev"

# DB-API 2.0 module globals
apilevel = "2.0"
threadsafety = 1  # Threads may share the module, not connections
paramstyle = "format"  # ANSI C printf style (%s, %d, etc.)

# Exceptions (DB-API 2.0 hierarchy)
# Las excepciones que puede lanzar la extensión C se exponen tal cual para que
# los errores nativos sean capturables con `except pymdb_native.Error`.
Error = _pymdb_core.Error
DatabaseError = _pymdb_core.DatabaseError
OperationalError = _pymdb_core.OperationalError


class Warning(Exception):
    """Advertencia importante. No deriva de Error, según PEP 249."""

    pass


class InterfaceError(Error):
    """Error de uso de la interfaz (por ejemplo, operar sobre un cursor cerrado)."""

    pass


class DataError(DatabaseError):
    """Error al procesar los datos (valores o conversiones no válidas)."""

    pass


class IntegrityError(DatabaseError):
    """Violación de una restricción de integridad."""

    pass


class InternalError(DatabaseError):
    """Error interno del motor de base de datos."""

    pass


class ProgrammingError(DatabaseError):
    """Error de programación: SQL no soportado, columna inexistente, etc."""

    pass


class NotSupportedError(DatabaseError):
    """Operación no soportada por el driver."""

    pass


class Connection:
    """Conexión abierta a un archivo ``.mdb`` o ``.accdb``.

    Envuelve un ``Handle`` de la extensión C. El driver es de solo lectura:
    ``commit()`` y ``rollback()`` no tienen efecto.
    """

    def __init__(self, filepath):
        """Abre ``filepath`` y lee el catálogo de la base de datos.

        Raises:
            DatabaseError: si el archivo no existe, no es válido o su
                catálogo no se puede leer.
        """
        self._handle = _pymdb_core.open(filepath)
        self._closed = False

    def cursor(self):
        """Devuelve un cursor nuevo asociado a esta conexión.

        Raises:
            OperationalError: si la conexión ya está cerrada.
        """
        if self._closed:
            raise OperationalError("Connection is closed")
        return Cursor(self._handle)

    def commit(self):
        """No-op: el driver es de solo lectura."""

    def rollback(self):
        """No-op: el driver es de solo lectura."""

    def close(self):
        """Cierra la conexión y libera el handle nativo. Es idempotente."""
        if not self._closed:
            _pymdb_core.close(self._handle)
            self._handle = None
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class Cursor:
    """Cursor DB-API 2.0.

    ``execute`` materializa el resultado completo en memoria (``_rows``);
    ``fetchone`` y ``fetchall`` recorren después esa lista.
    """

    def __init__(self, handle):
        """Crea un cursor a partir de un ``Handle`` nativo (uso interno)."""
        self._handle = handle
        self._rows = []
        self._description = None
        self._rownumber = 0
        self._closed = False

    def execute(self, operation, parameters=None):
        """Ejecuta un ``SELECT`` y materializa todas las filas.

        Sintaxis soportada::

            SELECT col1, col2 | *
            FROM tabla
            [WHERE columna = 'valor']

        El ``WHERE`` solo admite igualdad simple (sin ``AND``/``OR``) y se
        evalúa en Python tras leer la tabla completa. ``parameters`` se acepta
        por compatibilidad con DB-API 2.0, pero no se utiliza.

        Args:
            operation: sentencia SQL.
            parameters: ignorado; no hay parametrización.

        Raises:
            OperationalError: cursor cerrado, SQL no soportado, tabla o
                columna inexistente.
        """
        if self._closed:
            raise OperationalError("Cursor is closed")

        # Parser SQL mínimo para SELECT:
        #   SELECT RibbonName, RibbonXML FROM USysRibbons WHERE ...
        op_clean = operation.strip()
        match = re.match(
            r"SELECT\s+(.*?)\s+FROM\s+([^\s;]+)(?:\s+WHERE\s+(.*))?", op_clean, re.IGNORECASE
        )
        if not match:
            raise OperationalError(f"Unsupported query or syntax: {operation}")

        cols_part, table_name, where_part = match.groups()
        table_name = table_name.strip("[]`\"'")

        # Metadatos de todas las columnas de la tabla
        all_cols = _pymdb_core.get_columns(self._handle, table_name)
        col_names = [c["name"] for c in all_cols]

        # Columnas proyectadas y descripción DB-API
        if cols_part.strip() == "*":
            proj_indices = list(range(len(col_names)))
            self._description = [
                (c["name"], c["type"], None, c["size"], c["size"], 0, True) for c in all_cols
            ]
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
                self._description.append(
                    (c["name"], c["type"], None, c["size"], c["size"], 0, True)
                )

        # Lectura completa de la tabla en la capa nativa
        raw_rows = _pymdb_core.read_table(self._handle, table_name)

        # Filtro WHERE de igualdad simple, aplicado en Python
        filtered_rows = []
        for row in raw_rows:
            if where_part:
                # Ejemplo: RibbonName = 'menu_principal'
                w_match = re.match(r"([^\s=]+)\s*=\s*(['\"])(.*?)\2", where_part.strip())
                if w_match:
                    w_col, _, w_val = w_match.groups()
                    w_col = w_col.strip("[]`\"'")
                    if w_col in col_names:
                        c_idx = col_names.index(w_col)
                        if str(row[c_idx]) != w_val:
                            continue

            # Proyección de columnas
            proj_row = tuple(row[idx] for idx in proj_indices)
            filtered_rows.append(proj_row)

        self._rows = filtered_rows
        self._rownumber = 0

    def fetchone(self):
        """Devuelve la siguiente fila o ``None`` si no quedan."""
        if self._closed:
            raise OperationalError("Cursor is closed")
        if self._rownumber >= len(self._rows):
            return None
        row = self._rows[self._rownumber]
        self._rownumber += 1
        return row

    def fetchall(self):
        """Devuelve todas las filas restantes y avanza hasta el final."""
        if self._closed:
            raise OperationalError("Cursor is closed")
        rows = self._rows[self._rownumber :]
        self._rownumber = len(self._rows)
        return rows

    def close(self):
        """Marca el cursor como cerrado. Es idempotente."""
        self._closed = True

    @property
    def description(self):
        """Secuencia de 7 elementos por columna (DB-API 2.0), o ``None``."""
        return self._description

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# API pública
def connect(filepath: str, **kwargs) -> Connection:
    """Abre una base de datos Access (``.mdb`` o ``.accdb``).

    Args:
        filepath: ruta al archivo de base de datos.
        **kwargs: reservado; se pasa a ``Connection``.

    Returns:
        Una conexión lista para crear cursores.

    Raises:
        DatabaseError: si el archivo no se puede abrir.
    """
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
