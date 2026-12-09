"""Local synthetic rehearsal only. No network, wallet or actual settlement."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json, os, sqlite3, subprocess, sys, tempfile
from pathlib import Path

def open_db(path):
    return sqlite3.connect(path, timeout=5, isolation_level=None)

def deliver(path, order, identity, authorized, verified_fixture):
    if identity != "fictional-org" or not authorized or order not in ("A", "B"):
        return "DENIED"
    with closing(open_db(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        saved = db.execute("SELECT report FROM deliveries WHERE order_id=?", (order,)).fetchone()
        if saved:
            db.commit()
            return saved[0]
        # Internal synthetic verifier result only; never accept this from a buyer.
        if not verified_fixture or verified_fixture.get("status") != "FINAL":
            db.rollback()
            return "WAITING"
        if (verified_fixture.get("order"), verified_fixture.get("units"), verified_fixture.get("destination")) != (order, 5, "fictional-recipient"):
            db.rollback()
            return "DENIED"
        receipt = verified_fixture.get("id")
        if not isinstance(receipt, str) or not receipt:
            db.rollback()
            return "DENIED"
        try:
            report = "synthetic-report:" + order
            db.execute("INSERT INTO deliveries VALUES (?, ?, ?)", (order, receipt, report))
            db.commit()
            return report
        except sqlite3.IntegrityError:
            db.rollback()
            return "DENIED"

def worker(path, mode, order):
    if mode == "crash":
        db = open_db(path)
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO deliveries VALUES (?, ?, ?)", ("A", "uncommitted", "never-issued"))
        os._exit(23)
    e = {"order": order, "units": 5, "destination": "fictional-recipient", "id": "fixture-receipt", "status": "FINAL"}
    if mode == "pending":
        e["status"] = "PENDING"
    print(json.dumps(deliver(path, order, "fictional-org", mode != "unauthorized", e)))

def test():
    with tempfile.TemporaryDirectory() as d:
        dbfile = str(Path(d) / "fixture.sqlite")
        with closing(open_db(dbfile)) as db:
            db.execute("CREATE TABLE deliveries (order_id TEXT PRIMARY KEY, receipt_id TEXT NOT NULL UNIQUE, report TEXT NOT NULL)")
        def run(mode, order="A"):
            return subprocess.run([sys.executable, __file__, dbfile, mode, order], capture_output=True, text=True)
        def result(mode, order="A"):
            p = run(mode, order)
            assert p.returncode == 0, p.stderr
            return json.loads(p.stdout)
        assert result("pending") == "WAITING"
        assert run("crash").returncode == 23
        with closing(open_db(dbfile)) as db:
            assert db.execute("SELECT count(*) FROM deliveries").fetchone() == (0,)
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(lambda _: result("final"), range(2)))
        assert replies == ["synthetic-report:A"] * 2
        assert result("final") == "synthetic-report:A"
        assert result("final", "B") == "DENIED"
        assert result("unauthorized") == "DENIED"
        with closing(open_db(dbfile)) as db:
            assert db.execute("SELECT order_id,receipt_id FROM deliveries").fetchall() == [("A", "fixture-receipt")]
    print("8 local assertions passed: pending, crash, empty after crash, concurrent retry, restart, replay, auth, one durable record")

if __name__ == "__main__":
    worker(*sys.argv[1:]) if len(sys.argv) > 1 else test()
