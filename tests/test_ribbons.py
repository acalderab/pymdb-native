"""Tests for USysRibbons extraction."""
import pymdb_native

def test_usys_ribbons_exists(conn):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM USysRibbons")
    count = cur.fetchone()[0]
    # May be 0 if no ribbons, but table should exist
    assert count >= 0

def test_extract_ribbons(conn):
    cur = conn.cursor()
    cur.execute("SELECT RibbonName, RibbonXML FROM USysRibbons")
    rows = cur.fetchall()
    for name, xml in rows:
        assert isinstance(name, (str, type(None)))
        assert isinstance(xml, (str, type(None)))
        if xml:
            assert xml.strip().startswith("<customUI")