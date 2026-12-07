#!/usr/bin/env python
"""List all tables in an Access database."""

import sys

import pymdb_native


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path-to-.mdb-or-.accdb>")
        sys.exit(1)

    path = sys.argv[1]
    with pymdb_native.connect(path) as conn:
        cur = conn.cursor()
        # User tables (Type=1, Flags=0 in MSysObjects)
        cur.execute("SELECT Name FROM MSysObjects WHERE Type=1 AND Flags=0")
        for (name,) in cur.fetchall():
            print(name)


if __name__ == "__main__":
    main()
