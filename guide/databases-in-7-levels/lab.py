#!/usr/bin/env python3
"""Databases in 7 levels: a hands-on lab you can run anywhere Python runs.

Uses SQLite from Python's standard library: nothing to install, no server, no network, free.
Each step prints what happened and checks it, so a wrong result stops the lab with an error.

  python3 lab.py            # all steps, 200,000 rows for the index timing
  python3 lab.py --quick    # 20,000 rows (what the tests use)
  python3 lab.py --step 4   # one level only

The ideas carry to every engine; README.md says what each step looks like in Postgres, MySQL,
Oracle, SQL Server, Snowflake and BigQuery.
"""
import argparse
import os
import sqlite3
import tempfile
import time


def plan(con, sql, args=()):
    """SQLite's EXPLAIN QUERY PLAN, flattened to one line."""
    return " | ".join(r[3] for r in con.execute("EXPLAIN QUERY PLAN " + sql, args))


def say(title):
    print(f"\n== {title}")


def level1(_):
    say("Level 1: tables, keys, joins, constraints")
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE users  (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                             amount NUMERIC NOT NULL CHECK (amount > 0));
        INSERT INTO users VALUES (1, 'Asha', 'asha@example.com'), (2, 'Ben', 'ben@example.com');
        INSERT INTO orders VALUES (10, 1, 25.00), (11, 1, 40.00);
    """)
    inner = con.execute("SELECT u.name, o.amount FROM orders o JOIN users u ON u.id = o.user_id").fetchall()
    left = con.execute("SELECT u.name, o.amount FROM users u LEFT JOIN orders o ON o.user_id = u.id ORDER BY u.id, o.id").fetchall()
    print(f"INNER JOIN: {inner}\nLEFT JOIN:  {left}  (Ben has no orders: NULL)")
    assert len(inner) == 2 and ("Ben", None) in left
    for bad, why in (("INSERT INTO orders VALUES (12, 1, -5)", "CHECK (amount > 0)"),
                     ("INSERT INTO users VALUES (3, 'Cy', 'asha@example.com')", "UNIQUE (email)"),
                     ("INSERT INTO users VALUES (4, NULL, 'x@example.com')", "NOT NULL")):
        try:
            con.execute(bad)
            raise AssertionError(f"{why} should have refused: {bad}")
        except sqlite3.IntegrityError as e:
            print(f"refused by {why}: {e}")
    # SQLite only enforces foreign keys when asked: an engine difference worth knowing
    con.execute("INSERT INTO orders VALUES (13, 99, 5)")
    print("foreign keys OFF (SQLite's default): an order for user 99, who doesn't exist, went in")
    con.execute("DELETE FROM orders WHERE id = 13")
    con.commit()  # the pragma is ignored inside an open transaction
    con.execute("PRAGMA foreign_keys = ON")
    try:
        con.execute("INSERT INTO orders VALUES (14, 99, 5)")
        raise AssertionError("the foreign key should have refused user 99")
    except sqlite3.IntegrityError as e:
        print(f"foreign keys ON: refused ({e}). Snowflake and BigQuery don't enforce foreign keys at all")


def level2(rows):
    say(f"Level 2: indexes ({rows:,} rows)")
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, user_id INTEGER, created_at TEXT)")
    con.executemany("INSERT INTO users VALUES (?, ?, ?, ?)",
                    ((i, f"User{i}@Example.com", i % 5000, f"2026-{1 + i % 12:02d}-{1 + i % 28:02d}") for i in range(rows)))
    target = f"User{rows - 7}@Example.com"
    q = "SELECT id FROM users WHERE email = ?"

    def timed():
        t = time.perf_counter()
        for _ in range(20):
            con.execute(q, (target,)).fetchall()
        return (time.perf_counter() - t) / 20 * 1000

    before_plan, before_ms = plan(con, q, (target,)), timed()
    con.execute("CREATE INDEX users_email ON users(email)")
    after_plan, after_ms = plan(con, q, (target,)), timed()
    print(f"no index:   {before_plan}  ~{before_ms:.2f} ms\nwith index: {after_plan}  ~{after_ms:.3f} ms")
    # "COVERING INDEX": the index alone answers the query (it holds email and the rowid id)
    assert before_plan.startswith("SCAN") and after_plan.startswith("SEARCH") and "users_email" in after_plan

    con.execute("CREATE INDEX users_uid_created ON users(user_id, created_at)")
    p1 = plan(con, "SELECT * FROM users WHERE user_id = 5 ORDER BY created_at")
    p2 = plan(con, "SELECT * FROM users WHERE created_at = '2026-03-03'")
    print(f"(user_id, created_at) for user_id = 5 ORDER BY created_at: {p1}")
    print(f"same index for created_at alone (leftmost rule):           {p2}")
    assert "users_uid_created" in p1 and "TEMP B-TREE" not in p1 and p2.startswith("SCAN")

    p3 = plan(con, "SELECT id FROM users WHERE lower(email) = ?", (target.lower(),))
    con.execute("CREATE INDEX users_email_lower ON users(lower(email))")
    p4 = plan(con, "SELECT id FROM users WHERE lower(email) = ?", (target.lower(),))
    print(f"lower(email) with a plain index:       {p3}\nlower(email) with an expression index: {p4}")
    assert p3.startswith("SCAN") and "users_email_lower" in p4


def level3(_):
    say("Level 3: transactions, all or nothing")
    con = sqlite3.connect(":memory:", isolation_level=None)  # we issue BEGIN/COMMIT ourselves
    con.executescript("""CREATE TABLE accounts (name TEXT PRIMARY KEY, balance INTEGER NOT NULL CHECK (balance >= 0));
                         INSERT INTO accounts VALUES ('A', 1000), ('B', 0);""")

    def transfer(amount, crash=False):
        con.execute("BEGIN")
        try:
            con.execute("UPDATE accounts SET balance = balance - ? WHERE name = 'A'", (amount,))
            if crash:
                raise RuntimeError("power cut between the two updates")
            con.execute("UPDATE accounts SET balance = balance + ? WHERE name = 'B'", (amount,))
            con.execute("COMMIT")
        except Exception as e:
            con.execute("ROLLBACK")
            print(f"rolled back: {e}")

    bal = lambda: dict(con.execute("SELECT name, balance FROM accounts"))
    transfer(500, crash=True)
    print(f"after the crash: {bal()}  (A wasn't charged)")
    assert bal() == {"A": 1000, "B": 0}
    transfer(500)
    print(f"after a clean transfer: {bal()}")
    assert bal() == {"A": 500, "B": 500}
    transfer(900)  # CHECK (balance >= 0) refuses, the whole transfer rolls back
    print(f"after a transfer A can't afford: {bal()}  (consistency: the CHECK held)")
    assert bal() == {"A": 500, "B": 500}


def level4(_):
    say("Level 4: two users, one row")
    path = os.path.join(tempfile.mkdtemp(), "shop.db")
    setup = sqlite3.connect(path)
    setup.executescript("CREATE TABLE items (id INTEGER PRIMARY KEY, stock INTEGER, version INTEGER); "
                        "CREATE TABLE orders (item_id INTEGER, who TEXT);")
    reset = lambda: (setup.execute("DELETE FROM orders"), setup.execute("DELETE FROM items"),
                     setup.execute("INSERT INTO items VALUES (7, 1, 3)"), setup.commit())
    r1, r2 = sqlite3.connect(path), sqlite3.connect(path)

    # the bug: read, decide in the app, write back
    reset()
    s1 = r1.execute("SELECT stock FROM items WHERE id = 7").fetchone()[0]
    s2 = r2.execute("SELECT stock FROM items WHERE id = 7").fetchone()[0]
    for con, seen, who in ((r1, s1, "request 1"), (r2, s2, "request 2")):
        if seen > 0:
            con.execute("UPDATE items SET stock = ? WHERE id = 7", (seen - 1,))
            con.execute("INSERT INTO orders VALUES (7, ?)", (who,))
            con.commit()
    sold = setup.execute("SELECT count(*) FROM orders").fetchone()[0]
    print(f"read-then-write: both saw stock = 1, {sold} orders for 1 item (a lost update)")
    assert sold == 2

    # fix 1: one atomic statement, then check rows affected
    reset()
    got = []
    for con, who in ((r1, "request 1"), (r2, "request 2")):
        n = con.execute("UPDATE items SET stock = stock - 1 WHERE id = 7 AND stock > 0").rowcount
        if n:
            con.execute("INSERT INTO orders VALUES (7, ?)", (who,))
        con.commit()
        got.append(n)
    print(f"atomic UPDATE ... WHERE stock > 0: rows affected {got}, second request told 'sold out'")
    assert got == [1, 0] and setup.execute("SELECT count(*) FROM orders").fetchone()[0] == 1

    # fix 2: optimistic, with a version column
    reset()
    v1 = r1.execute("SELECT version FROM items WHERE id = 7").fetchone()[0]
    v2 = r2.execute("SELECT version FROM items WHERE id = 7").fetchone()[0]
    got = []
    for con, v in ((r1, v1), (r2, v2)):
        got.append(con.execute("UPDATE items SET stock = stock - 1, version = version + 1 "
                               "WHERE id = 7 AND version = ? AND stock > 0", (v,)).rowcount)
        con.commit()
    print(f"optimistic WHERE version = 3: rows affected {got}, the second must re-read and retry")
    assert got == [1, 0]
    for c in (r1, r2, setup):
        c.close()


def level5(_):
    say("Level 5: pages and the write-ahead log")
    d = tempfile.mkdtemp()
    path = os.path.join(d, "wal.db")
    con = sqlite3.connect(path)
    mode = con.execute("PRAGMA journal_mode = WAL").fetchone()[0]
    page = con.execute("PRAGMA page_size").fetchone()[0]
    con.execute("PRAGMA wal_autocheckpoint = 0")  # checkpoint by hand so we can watch it
    con.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, payload TEXT)")
    con.commit()
    db0 = os.path.getsize(path)
    con.executemany("INSERT INTO t (payload) VALUES (?)", (("x" * 200,) for _ in range(2000)))
    con.commit()
    wal, db1 = os.path.getsize(path + "-wal"), os.path.getsize(path)
    print(f"journal_mode={mode}, page_size={page:,} bytes (Postgres 8 KB, MySQL InnoDB 16 KB)")
    print(f"after COMMIT: WAL file {wal:,} bytes, data file still {db1:,} bytes (was {db0:,})")
    assert mode == "wal" and wal > 100_000 and db1 == db0
    reader = sqlite3.connect(path)
    n = reader.execute("SELECT count(*) FROM t").fetchone()[0]
    print(f"another connection already sees {n:,} rows: committed means in the WAL, not yet in the data file")
    assert n == 2000
    reader.close()
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db2, wal2 = os.path.getsize(path), os.path.getsize(path + "-wal")
    print(f"after a checkpoint: data file {db2:,} bytes, WAL {wal2:,} bytes")
    assert db2 > db1 and wal2 == 0
    con.close()


LEVELS = {1: level1, 2: level2, 3: level3, 4: level4, 5: level5}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Databases in 7 levels: SQLite lab for levels 1-5")
    ap.add_argument("--quick", action="store_true", help="20,000 rows instead of 200,000")
    ap.add_argument("--step", type=int, choices=sorted(LEVELS))
    a = ap.parse_args(argv)
    rows = 20_000 if a.quick else 200_000
    print(f"SQLite {sqlite3.sqlite_version}, Python's built-in sqlite3: nothing installed, nothing sent anywhere.")
    for n, fn in LEVELS.items():
        if a.step in (None, n):
            fn(rows)
    print("\nAll steps passed. Levels 6 and 7 (scaling, picking an engine) are in README.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
