# src/pymdb_native/_version.py
"""Resolución de la versión del paquete.

Intenta leer la versión instalada desde los metadatos (importlib.metadata),
que es la fuente autoritativa cuando se instala desde un wheel/sdist.
Si el paquete no está instalado (por ejemplo, ejecutando desde el árbol de
fuentes), cae a ``__version__`` de respaldo.
"""

from __future__ import annotations

try:
    from importlib.metadata import PackageNotFoundError
    from importlib.metadata import version as _dist_version

    try:
        __version__ = _dist_version("pymdb_native")
    except PackageNotFoundError:
        __version__ = "0.0.0-dev"
except Exception:  # pragma: no cover - entornos muy antiguos/sin metadata
    __version__ = "0.0.0-dev"
