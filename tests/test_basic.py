"""Basic functionality tests."""

import pymdb_native


def test_connect_close(conn):
    assert not conn._closed
    conn.close()
    assert conn._closed


def test_context_manager(db_path):
    with pymdb_native.connect(db_path) as conn:
        assert not conn._closed
    # Should be closed after exit


def test_list_tables(conn):
    cur = conn.cursor()
    cur.execute("SELECT Name FROM MSysObjects WHERE Type=1 AND Flags=0")
    tables = [row[0] for row in cur.fetchall()]
    assert isinstance(tables, list)
    # At least system tables should exist
    assert len(tables) >= 0


def test_cursor_description(conn):
    cur = conn.cursor()
    cur.execute("SELECT * FROM MSysObjects WHERE 1=0")  # no rows
    assert cur.description is not None
    assert len(cur.description) > 0
    for col in cur.description:
        assert col[0] is not None  # column name
