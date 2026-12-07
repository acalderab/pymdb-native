#!/usr/bin/env python
"""Extract all ribbons from USysRibbons to individual XML files."""

import sys
from pathlib import Path

import pymdb_native


def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <database.accdb> <output-dir>")
        sys.exit(1)

    db_path, out_dir = sys.argv[1], Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)

    with pymdb_native.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT RibbonName, RibbonXML FROM USysRibbons")
        for i, (name, xml) in enumerate(cur.fetchall()):
            if not xml:
                continue
            safe_name = (name or f"Ribbon_{i+1}").replace("/", "_").replace("\\", "_")
            out_path = out_dir / f"{safe_name}.xml"
            with out_path.open("w", encoding="utf-8") as f:
                f.write(xml.strip("\x00 \r\n\t"))
            print(f"Written: {out_path}")


if __name__ == "__main__":
    main()
