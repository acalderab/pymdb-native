# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Documentación del código en español (`docs/codigo.md`) y evidencia del
  binario publicado obtenida con REA.
- Docstrings en español en la API Python y en la extensión C.

### Changed
- Autor del proyecto: Agustín Caldera.

## [0.1.0] - 2024-12-07

### Added
- Initial release
- DB-API 2.0 compliant interface (`connect`, `cursor`, `execute`, `fetchall`, `fetchone`)
- Support for `.mdb` (Jet) and `.accdb` (ACE) database files
- System table access: `USysRibbons`, `MSysObjects`, etc.
- Unicode/UTF-8 support for ACCDB files
- Memo / Long Text field handling (up to 1 MB per field)
- C extension (`_pymdb_core.pyd`) wrapping `libmdb` from MDB Tools
- Isolated worker process pattern for GUI applications (PySide6/Qt compatibility)

### Fixed
- Buffer overflow when reading large Memo fields (RibbonXML) - increased bind buffer to 1 MB
- C-runtime/locale conflicts with Qt by isolating MDB operations in separate subprocess
- JSON decode errors (`Expecting value: line 1 column 1`) during ribbon extraction

### Known Limitations
- Read-only support (no INSERT/UPDATE/DELETE)
- Windows only (MSVC compiled wheels)
- Simple SQL parser (SELECT with basic WHERE equality only)