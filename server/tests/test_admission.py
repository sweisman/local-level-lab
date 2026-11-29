import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from lll_server.admission import Admission
from lll_server.app import Store, create_app
from lll_server import registry
from test_server import synth_zip, client


def test_chunked_body_stops_before_multipart_ingestion(tmp_path):
    store = Store(tmp_path)
    read = 0
    sent = []
    async def inner(scope, receive, send):
        while (await receive())["more_body"]:
            pass
    async def receive():
        nonlocal read
        read += 1
        return {"type": "http.request", "body": b"x" * 10000, "more_body": True}
    async def send(message):
        sent.append(message)
    app = Admission(inner, store, max_bytes=1000)
    asyncio.run(app({"type": "http", "method": "POST", "path": "/api/v1/sessions", "client": ("ip", 1)}, receive, send))
    assert sent[0]["status"] == 413 and read == 7
    with store.db() as c:
        assert c.execute("SELECT count(*) FROM upload_leases").fetchone()[0] == 0


def test_duplicate_race_is_idempotent_across_apps(tmp_path, synth_zip, monkeypatch):
    import lll_server.app as appmod
    monkeypatch.setattr(appmod, "RATE_PER_HOUR", 1)
    apps = [create_app(tmp_path), create_app(tmp_path)]
    # two addresses: one address holds only one upload slot at a time
    clients = [TestClient(a, client=(f"10.0.0.{i}", 50000)) for i, a in enumerate(apps)]
    def upload(c):
        return c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)})
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(upload, clients))
    assert [r.status_code for r in results] == [201, 201]
    assert len({r.json()["id"] for r in results}) == 1
    assert upload(clients[1]).json()["duplicate"]
    assert len(list((tmp_path / "raw").glob("*.zip"))) == 1


def test_shared_lease_blocks_before_reading(tmp_path):
    app = create_app(tmp_path)
    c = TestClient(app)
    c.get("/health")  # initialize middleware
    with app.state.store.db() as db:
        db.executemany("INSERT INTO upload_leases (id, expires, ip) VALUES (?,?,?)",
                       [(str(i), time.time() + 100, f"other{i}") for i in range(2)])
    other = TestClient(create_app(tmp_path))
    assert other.post("/api/v1/sessions", content=b"junk").status_code == 429


def test_one_address_holds_one_slot(tmp_path):
    app = create_app(tmp_path)
    store = app.state.store
    c = TestClient(app, client=("10.0.0.7", 50000))
    with store.db() as db:
        db.execute("INSERT INTO upload_leases (id, expires, ip) VALUES ('held', ?, ?)",
                   (time.time() + 100, store.address_hash("10.0.0.7")))
    assert c.post("/api/v1/sessions", content=b"junk").status_code == 429
    elsewhere = TestClient(app, client=("10.0.0.8", 50000))
    assert elsewhere.post("/api/v1/sessions", files={"file": ("x.zip", b"junk")}).status_code == 422


def test_a_body_that_stops_arriving_gives_its_slot_back(tmp_path):
    store = Store(tmp_path)
    sent = []
    async def inner(scope, receive, send):
        while (await receive())["more_body"]:
            pass
    first = True
    async def receive():
        nonlocal first
        if first:
            first = False
            return {"type": "http.request", "body": b"x", "more_body": True}
        await asyncio.sleep(30)
    async def send(message):
        sent.append(message)
    app = Admission(inner, store, max_bytes=1000, idle=.05)
    started = time.monotonic()
    asyncio.run(app({"type": "http", "method": "POST", "path": "/api/v1/sessions", "client": ("ip", 1)}, receive, send))
    assert sent[0]["status"] == 503 and time.monotonic() - started < 5
    with store.db() as c:
        assert c.execute("SELECT count(*) FROM upload_leases").fetchone()[0] == 0


def test_expired_rows_are_cleared_by_the_running_server_without_an_upload(tmp_path):
    app = create_app(tmp_path)
    store = app.state.store
    with store.db() as db:
        db.execute("INSERT INTO upload_attempts VALUES ('old', ?)", (time.time() - 4000,))

    def left():
        with store.db() as db:
            return db.execute("SELECT count(*) FROM upload_attempts").fetchone()[0]
    with TestClient(app) as c:  # runs the server's start and stop
        assert c.get("/health").json() == {"ok": True}
        deadline = time.monotonic() + 5
        while left() and time.monotonic() < deadline:
            time.sleep(.01)
    assert left() == 0


def test_address_hashes_are_keyed_and_expired_rows_are_pruned(tmp_path):
    import hashlib
    one, two = Store(tmp_path / "one"), Store(tmp_path / "two")
    assert one.address_hash("192.0.2.1") == Store(tmp_path / "one").address_hash("192.0.2.1")
    assert one.address_hash("192.0.2.1") != two.address_hash("192.0.2.1")
    assert one.address_hash("192.0.2.1") != hashlib.sha256(b"192.0.2.1").hexdigest()
    assert len((tmp_path / "one" / "address-key").read_bytes()) == 32
    assert sorted(path.name for path in (tmp_path / "one").glob("address-key*")) == ["address-key"]
    now = time.time()
    with one.db() as c:
        c.executemany("INSERT INTO upload_attempts VALUES (?,?)", [("old", now - 4000), ("new", now)])
        c.executemany("INSERT INTO upload_accepts VALUES (?,?)", [("old", now - 4000), ("new", now)])
        c.execute("INSERT INTO upload_leases (id, expires, ip) VALUES ('old', ?, 'x')", (now - 1,))
    one.prune()
    with one.db() as c:
        assert [row[0] for row in c.execute("SELECT ip FROM upload_attempts")] == ["new"]
        assert [row[0] for row in c.execute("SELECT key FROM upload_accepts")] == ["new"]
        assert c.execute("SELECT count(*) FROM upload_leases").fetchone()[0] == 0


def test_certificate_cannot_be_backdated(tmp_path):
    from lll.policy import BENCH_CHECKS
    store = Store(tmp_path)
    unit = registry.register(store, "private operator")
    evidence = {"approved_at": "2000-01-01T00:00:00Z", "tier": "usable", "checks": dict.fromkeys(BENCH_CHECKS, True),
                "config": {"rate_hz": 100, "gyro_range_dps": 2000, "accel_range_g": 16, "auto_zero": False}, "source_sha256": ["a" * 64]}
    cert = registry.certify(store, unit, evidence)
    with store.db() as c:
        saved = json.loads(c.execute("SELECT evidence FROM certificates WHERE id=?", (cert,)).fetchone()[0])
    assert saved["approved_at"] != evidence["approved_at"]
    evidence["checks"].pop("range")
    with pytest.raises(ValueError):
        registry.certify(store, unit, evidence)
