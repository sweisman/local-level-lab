# SPDX-License-Identifier: AGPL-3.0-or-later
import hashlib
import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from lll.synth import synthesize
from lll_server.app import create_app
from lll_server.cli import export, process


@pytest.fixture(scope="module")
def synth_zip(tmp_path_factory):
    p = tmp_path_factory.mktemp("z") / "s.zip"
    synthesize(p, "sphere_rotating", seed=2, fs=20.0)
    return p.read_bytes()


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "data")
    return TestClient(app), app.state.store


def test_upload_process_and_publish(client, synth_zip, tmp_path):
    c, store = client
    r = c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip, "application/zip")})
    assert r.status_code == 201, r.text
    id_ = r.json()["id"]
    # same bytes again → deduplicated
    assert c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).json() == {"id": id_, "duplicate": True}
    # held until it is released: not listed, not downloadable, not exported
    assert c.get("/api/v1/sessions").json() == []
    assert c.get(f"/api/v1/sessions/{id_}/raw").status_code == 404
    assert c.get(f"/api/v1/sessions/{id_}").json()["released"] is False
    out = process(store, release=False)
    assert "processed" in out[0]
    assert c.get(f"/api/v1/sessions/{id_}/report").status_code == 404
    assert json.loads((export(store, tmp_path / "held") / "index.json").read_text()) == []
    store.release(id_)
    idx = c.get("/api/v1/sessions").json()
    assert len(idx) == 1 and idx[0]["sha256"] == hashlib.sha256(synth_zip).hexdigest()
    assert "install_id" not in idx[0]
    # raw download is byte-identical
    assert c.get(f"/api/v1/sessions/{id_}/raw").content == synth_zip
    st = c.get(f"/api/v1/sessions/{id_}").json()
    assert st["released"] and st["status"] == "processed" and st["result"]["fit"]["best_model"] == "sphere_rotating"
    report = c.get(f"/api/v1/sessions/{id_}/report")
    assert report.text.startswith("<!doctype html>")
    assert "default-src 'none'" in report.headers["content-security-policy"]
    ex = export(store, tmp_path / "export")
    assert (ex / "SHA256SUMS").read_text().startswith(hashlib.sha256(synth_zip).hexdigest())
    assert "install_id" not in (ex / "index.json").read_text()
    store.release(id_, released=False)
    assert c.get("/api/v1/sessions").json() == [] and c.get(f"/api/v1/sessions/{id_}/raw").status_code == 404
    assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404


def _variant(synth_zip, session_id=None, model=None):
    """The same recording under another session ID, or an altered copy that keeps its session ID."""
    m = json.loads(zipfile.ZipFile(io.BytesIO(synth_zip)).read("manifest.json"))
    if session_id is not None:
        m["session_id"] = session_id
    if model is not None:
        m["device"] = {**(m.get("device") or {}), "model": model}
    with zipfile.ZipFile(io.BytesIO(synth_zip)) as src:
        return _zip_with(m, {n: src.read(n) for n in src.namelist() if n != "manifest.json"})


def _listed(c):
    return [row["id"] for row in c.get("/api/v1/sessions").json()]


def test_analysis_releases_an_upload_unless_its_session_id_is_taken_or_a_curator_holds_it(client, synth_zip):
    c, store = client
    first = c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).json()
    copy = c.post("/api/v1/sessions", files={"file": ("a.zip", _variant(synth_zip, model="altered"))}).json()
    assert not first["duplicate"] and not copy["duplicate"] and _listed(c) == []
    out = process(store)
    assert "held" not in out[0] and "held: an earlier upload carries the same session ID" in out[1]
    assert _listed(c) == [first["id"]]
    # a curator's hold is kept when the session is analysed again, and the altered copy stays held
    store.release(first["id"], released=False)
    assert all("held" in line for line in process(store, reprocess=True)) and _listed(c) == []
    store.release(copy["id"])
    assert _listed(c) == [copy["id"]]


def test_a_removed_session_is_deleted_and_cannot_return(client, synth_zip):
    from lll_server.cli import main
    c, store = client
    id_ = c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).json()["id"]
    process(store)
    assert _listed(c) == [id_]
    kept = c.post("/api/v1/sessions", files={"file": ("o.zip", _variant(synth_zip, "other"))}).json()["id"]
    main(["--data", str(store.root), "remove-session", id_])
    assert c.get(f"/api/v1/sessions/{id_}").status_code == 404
    assert c.get(f"/api/v1/sessions/{id_}/raw").status_code == 404
    assert not store.raw_path(id_).exists() and not list((store.root / "reports").glob(f"{id_}.*"))
    assert store.raw_path(kept).exists()
    again = c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)})
    assert again.status_code == 410 and "removed" in again.text
    with pytest.raises(ValueError):
        store.remove(id_)
    # an altered copy that keeps the removed session's ID is stored but not published
    altered = c.post("/api/v1/sessions", files={"file": ("a.zip", _variant(synth_zip, model="altered"))}).json()["id"]
    out = process(store)
    assert any(altered in line and "held: a removed session carried the same session ID" in line for line in out)
    assert _listed(c) == [kept]


def test_the_archive_directory_is_bounded_before_it_is_parsed(client, synth_zip, monkeypatch):
    import lll_server.app as appmod
    c, _ = client
    crowded = _zip_with({}, {f"m{i}": b"" for i in range(40)})
    commented = synth_zip[:-2] + b"\x01\x00" + b"x"
    real = zipfile.ZipFile

    def never(*args, **kwargs):
        raise AssertionError("the member list was built before the directory was checked")
    monkeypatch.setattr(appmod.zipfile, "ZipFile", never)
    r = c.post("/api/v1/sessions", files={"file": ("x.zip", crowded)})
    assert r.status_code == 422 and "too many archive members" in r.text
    assert c.post("/api/v1/sessions", files={"file": ("x.zip", commented)}).status_code == 422
    monkeypatch.setattr(appmod.zipfile, "ZipFile", real)
    monkeypatch.setattr(appmod, "MAX_DIRECTORY_BYTES", 10)
    assert c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).status_code == 422


def test_the_index_is_paged_and_ignores_a_malformed_kind(client, synth_zip):
    c, store = client
    ids = [c.post("/api/v1/sessions", files={"file": ("s.zip", _variant(synth_zip, f"s{i}"))}).json()["id"]
           for i in range(3)]
    for id_ in ids:
        store.release(id_)
    with store.db() as db:
        manifest = json.loads(db.execute("SELECT manifest FROM sessions WHERE id=?", (ids[0],)).fetchone()[0])
        db.execute("UPDATE sessions SET manifest=? WHERE id=?", (json.dumps({**manifest, "kind": float("inf")}), ids[0]))
    assert [row["id"] for row in c.get("/api/v1/sessions?limit=2").json()] == ids[:2]
    assert [row["id"] for row in c.get("/api/v1/sessions?limit=2&offset=2").json()] == ids[2:]
    assert c.get("/api/v1/sessions").json()[0]["kind"] == "flight"
    assert c.get("/api/v1/sessions?limit=501").status_code == 422


def test_storage_limit_and_no_install_quota(client, synth_zip, monkeypatch):
    import lll_server.app as appmod
    c, store = client
    assert c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).status_code == 201
    # the install identifier is the uploader's own text, so it carries no quota
    with store.db() as db:
        assert [row["key"][:3] for row in db.execute("SELECT key FROM upload_accepts")] == ["ip:"]
    monkeypatch.setattr(appmod, "MAX_STORE", len(synth_zip) + 10)
    r = c.post("/api/v1/sessions", files={"file": ("o.zip", _variant(synth_zip, "other"))})
    assert r.status_code == 507
    assert len(list((store.root / "raw").glob("*.zip"))) == 1


def test_failed_sessions_are_not_analysed_again_unless_asked(client, synth_zip, monkeypatch):
    import lll.cli
    c, store = client
    id_ = c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).json()["id"]
    calls = []

    def broken(path, out):
        calls.append(path)
        raise RuntimeError("analysis failed")
    monkeypatch.setattr(lll.cli, "analyze_to", broken)
    assert "failed" in process(store)[0] and c.get("/api/v1/sessions").json() == []
    assert process(store) == [] and len(calls) == 1
    assert "failed" in process(store, retry_failed=True)[0] and len(calls) == 2
    with store.db() as db:  # an analysis that was killed is left marked and is skipped by default
        db.execute("UPDATE sessions SET status='processing' WHERE id=?", (id_,))
    assert process(store) == [] and len(process(store, [id_])) == 1


def test_an_older_data_directory_keeps_its_sessions_public(tmp_path):
    import sqlite3
    from lll_server.app import Store
    (tmp_path / "raw").mkdir()
    db = sqlite3.connect(tmp_path / "lll.sqlite3")
    db.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY, sha256 TEXT UNIQUE NOT NULL, received_at REAL NOT NULL, "
               "size INTEGER NOT NULL, session_id TEXT, install_id TEXT, airline TEXT, flight_number TEXT, "
               "flight_date TEXT, mount TEXT, seat TEXT, imu_variant TEXT, imu_unit TEXT, "
               "status TEXT NOT NULL DEFAULT 'received', manifest TEXT NOT NULL, result TEXT)")
    db.execute("INSERT INTO sessions (id, sha256, received_at, size, manifest) VALUES ('a','b',5.0,1,'{}')")
    db.execute("CREATE TABLE upload_leases (id TEXT PRIMARY KEY, expires REAL)")
    db.commit()
    db.close()
    store = Store(tmp_path)
    assert [row["released_at"] for row in store.released()] == [5.0]
    assert [row["id"] for row in Store(tmp_path).released()] == ["a"]
    with store.db() as c:
        c.execute("INSERT INTO upload_leases (id, expires, ip) VALUES ('t', 1.0, 'x')")


def test_rejects_bad_uploads(client):
    c, _ = client
    assert c.post("/api/v1/sessions", files={"file": ("x.zip", b"not a zip")}).status_code == 422
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"schema_version": 99}))
    r = c.post("/api/v1/sessions", files={"file": ("x.zip", buf.getvalue())})
    assert r.status_code == 422 and "schema_version" in r.text


def test_size_cap(client, monkeypatch):
    import lll_server.app as appmod
    monkeypatch.setattr(appmod, "MAX_BYTES", 1000)
    c, _ = client
    assert c.post("/api/v1/sessions", files={"file": ("x.zip", b"0" * 2000)}).status_code == 413


def _zip_with(manifest_obj, extra=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest_obj))
        for name, data in (extra or {}).items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_rejects_malformed_manifest_types(client, synth_zip):
    c, _ = client
    m = json.loads(zipfile.ZipFile(io.BytesIO(synth_zip)).read("manifest.json"))
    streams = {"imu.bin.gz": b""}
    for bad in ({**m, "flight": "not an object"}, {**m, "session_id": {"x": 1}}, {**m, "phases": "nope"},
                {**m, "phases": [{"name": 3}]}, {**m, "imu": {"variant": "usb"}}, {**m, "imu": None}, [m]):
        r = c.post("/api/v1/sessions", files={"file": ("x.zip", _zip_with(bad, streams))})
        assert r.status_code == 422, r.text


def test_uncompressed_size_cap(client, synth_zip, monkeypatch):
    import lll_server.app as appmod
    monkeypatch.setattr(appmod, "MAX_UNCOMPRESSED", 1000)
    c, _ = client
    assert c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).status_code == 413


def test_rate_limit_counts_only_accepted(client, synth_zip, monkeypatch):
    import lll_server.app as appmod
    monkeypatch.setattr(appmod, "RATE_PER_HOUR", 1)
    c, _ = client
    # rejected uploads don't consume quota
    assert c.post("/api/v1/sessions", files={"file": ("x.zip", b"junk")}).status_code == 422
    assert c.post("/api/v1/sessions", files={"file": ("s.zip", synth_zip)}).status_code == 201
    # a second new session from the same client is limited
    other = _variant(synth_zip, "different")
    assert c.post("/api/v1/sessions", files={"file": ("o.zip", other)}).status_code == 429


def test_rejects_gzip_bomb_inside_the_zip(client, synth_zip, monkeypatch):
    """The zip's declared sizes are small, but a stream gzip expands far beyond the limit."""
    import gzip
    import lll_server.app as appmod
    monkeypatch.setattr(appmod, "MAX_UNCOMPRESSED", 50 * 2**20)
    c, _ = client
    m = json.loads(zipfile.ZipFile(io.BytesIO(synth_zip)).read("manifest.json"))
    with zipfile.ZipFile(io.BytesIO(synth_zip)) as src:
        streams = {n: src.read(n) for n in src.namelist() if n != "manifest.json"}
    streams["gyro.csv.gz"] = gzip.compress(b"0" * (60 * 2**20), 9)   # ~60 kB that expands to 60 MB
    r = c.post("/api/v1/sessions", files={"file": ("b.zip", _zip_with(m, streams))})
    assert r.status_code == 413


def test_read_session_bounds_decompression(synth_zip, tmp_path):
    from lll.format import TooLarge, read_session
    p = tmp_path / "s.zip"
    p.write_bytes(synth_zip)
    with pytest.raises(TooLarge):
        read_session(p, max_bytes=1000)
