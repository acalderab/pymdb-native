#!/usr/bin/env python
# setup.py - Compilación de la extensión C con setuptools
from __future__ import annotations

import sys
from pathlib import Path
from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext

ROOT = Path(__file__).parent
SRC_DIR = ROOT / "c_src"

IS_MSVC = sys.platform == "win32" and not hasattr(sys, 'gettotalrefcount')

if IS_MSVC:
    extra_compile_args = [
        "/std:c11",
        "/utf-8",
        "/D_CRT_SECURE_NO_WARNINGS",
        "/DHAVE_ICONV=0",
        "/O2",
        "/Wall",
    ]
    extra_link_args = []
    libraries = []
else:
    extra_compile_args = [
        "-std=c11",
        "-DHAVE_ICONV=0",
        "-O2",
        "-Wall",
        "-Wextra",
        "-fvisibility=hidden",
    ]
    extra_link_args = []
    libraries = []

include_dirs = [
    str(SRC_DIR / "include"),
    str(SRC_DIR),
]

c_sources = [
    str(p.relative_to(ROOT))
    for p in SRC_DIR.rglob("*.c")
    if not p.name.startswith("test")
]

ext_modules = [
    Extension(
        name="_pymdb_core",
        sources=c_sources,
        include_dirs=include_dirs,
        define_macros=[
            ("HAVE_ICONV", "0"),
            ("_CRT_SECURE_NO_WARNINGS", "1"),
        ],
        extra_compile_args=extra_compile_args,
        extra_link_args=extra_link_args,
        libraries=libraries,
        language="c",
    ),
]

class BuildExtCopyDLL(build_ext):
    def run(self):
        super().run()
        for output in self.get_outputs():
            if output.endswith(".pyd") or output.endswith(".so"):
                # El módulo es de primer nivel (_pymdb_core), así que se copia a src/
                dst = ROOT / "src" / Path(output).name
                self.copy_file(output, str(dst))


if __name__ == "__main__":
    setup(
        ext_modules=ext_modules,
        cmdclass={"build_ext": BuildExtCopyDLL},
    )