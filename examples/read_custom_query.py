#!/usr/bin/env python
"""Execute a custom SELECT query and print results as CSV."""
import sys
import csv
import pymdb_native

def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <database.accdb> \"SELECT ...\"")
        sys.exit(1)

    db_path, query = sys.argv[1], sys.argv[2]

    with pymdb_native.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query)
        
        # Write CSV to stdout
        writer = csv.writer(sys.stdout)
        writer.writerow([d[0] for d in cur.description])  # headers
        writer.writerows(cur.fetchall())

if __name__ == "__main__":
    main()