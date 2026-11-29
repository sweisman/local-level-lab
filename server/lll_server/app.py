# SPDX-License-Identifier: AGPL-3.0-or-later
"""Upload server for Local Level Lab session zips. Raw uploads are kept byte-for-byte. A curator
releases each one before it joins the open (CC0) dataset."""
from __future__ import annotations

import asyncio
import hashlib
import gzip
import hmac
import json
import os
import secrets
import sqlite3
import struct
import time
import uuid
import zipfile
import zlib
from contextlib import asynccontextmanager, contextmanager
from starlette.concurrency import run_in_threadpool
from .admission import Admission
from .stream_validation import StreamValidator
from . import registry
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from lll.format import TooLarge, bounded_gunzip, validate_manifest

MAX_BYTES = int(os.environ.get("LLL_MAX_UPLOAD_MB", "200")) * 1024 * 1024
# Declared uncompressed size of all zip members, and of manifest.json alone. Guards against
# decompression bombs: the analysis step gunzips every stream into memory.
MAX_UNCOMPRESSED = int(os.environ.get("LLL_MAX_UNCOMPRESSED_MB", "2000")) * 1024 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
RATE_PER_HOUR = int(os.environ.get("LLL_UPLOADS_PER_HOUR", "20"))
# All stored uploads together. Unreleased uploads count, so held uploads cannot fill the disk.
MAX_STORE = int(os.environ.get("LLL_MAX_STORE_GB", "50")) * 2**30
MAX_MEMBERS = 32
# zipfile builds an object for every directory entry before any limit can apply, so the size of
# the directory is checked first. Thirty-two members need far less than this.
MAX_DIRECTORY_BYTES = 1024 * 1024
PRUNE_S = 600
# Reports are built from uploaded text. Nothing in them may run or load from elsewhere.
REPORT_HEADERS = {"Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
                                             "base-uri 'none'; form-action 'none'",
                  "X-Content-Type-Options": "nosniff"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, sha256 TEXT UNIQUE NOT NULL, received_at REAL NOT NULL, size INTEGER NOT NULL,
  session_id TEXT, install_id TEXT, airline TEXT, flight_number TEXT, flight_date TEXT,
  mount TEXT, seat TEXT, imu_variant TEXT, imu_unit TEXT, status TEXT NOT NULL DEFAULT 'received', manifest TEXT NOT NULL,
  result TEXT, released_at REAL, held TEXT
);
CREATE TABLE IF NOT EXISTS removed (sha256 TEXT PRIMARY KEY, removed_at REAL NOT NULL, session_id TEXT);
CREATE TABLE IF NOT EXISTS upload_leases (id TEXT PRIMARY KEY, expires REAL, ip TEXT);
CREATE TABLE IF NOT EXISTS upload_attempts (ip TEXT, at REAL);
CREATE TABLE IF NOT EXISTS upload_accepts (key TEXT, at REAL);
"""
PUBLIC_COLS = ("id", "sha256", "received_at", "size", "session_id", "airline", "flight_number",
               "flight_date", "mount", "seat", "imu_variant", "imu_unit", "status")


def _text(v, limit: int = 200) -> str | None:
    """Index column from a manifest field: strings only, truncated; anything else is dropped."""
    return v[:limit] if isinstance(v, str) else None


def _kind(manifest: dict) -> str:
    return _text(manifest.get("kind"), 32) or "flight"


def bounded_directory(f, size: int) -> None:
    """Read the member count from the end-of-archive record, before zipfile lists the members."""
    if size < 22:
        raise zipfile.BadZipFile("too short")
    f.seek(size - 22)
    end = f.read(22)
    # The record must be the last 22 bytes with no archive comment, which is where zipfile looks first.
    if end[:4] != b"PK\x05\x06" or end[20:] != b"\x00\x00":
        raise zipfile.BadZipFile("end record")
    if size >= 42:
        f.seek(size - 42)
        if f.read(4) == b"PK\x06\x07":  # a zip64 locator would replace the counts read here
            raise zipfile.BadZipFile("zip64")
    members, directory = struct.unpack("<HL", end[10:16])
    if members > MAX_MEMBERS or directory > MAX_DIRECTORY_BYTES:
        raise HTTPException(422, "too many archive members")
    f.seek(0)


class Store:
    def __init__(self, root: Path):
        self.root = Path(root)
        (self.root / "raw").mkdir(parents=True, exist_ok=True)
        (self.root / "reports").mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "lll.sqlite3"
        self._key = None
        with self.db() as c:
            c.executescript(SCHEMA)
        with self.db() as c:  # data directories made by earlier versions
            c.execute("BEGIN IMMEDIATE")
            columns = {r["name"] for r in c.execute("PRAGMA table_info(sessions)")}
            if "released_at" not in columns:
                # Sessions accepted before the release step existed were already public.
                c.execute("ALTER TABLE sessions ADD COLUMN released_at REAL")
                c.execute("UPDATE sessions SET released_at=received_at")
            if "held" not in columns:
                c.execute("ALTER TABLE sessions ADD COLUMN held TEXT")
            if "ip" not in {r["name"] for r in c.execute("PRAGMA table_info(upload_leases)")}:
                c.execute("ALTER TABLE upload_leases ADD COLUMN ip TEXT")

    def address_hash(self, address: str) -> str:
        """Keyed hash of a client address for rate limiting. The key stays in the data directory."""
        if self._key is None:
            path = self.root / "address-key"
            if not path.exists():
                temporary = self.root / f"address-key.{uuid.uuid4()}"
                with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
                    f.write(secrets.token_bytes(32))
                try:
                    os.link(temporary, path)  # atomic, and never replaces a key another worker made first
                except FileExistsError:
                    pass
                finally:
                    temporary.unlink()
            self._key = path.read_bytes()
        return hmac.new(self._key, address.encode(), hashlib.sha256).hexdigest()

    @staticmethod
    def prune_rows(c, now: float) -> None:
        c.execute("DELETE FROM upload_leases WHERE expires<?", (now,))
        c.execute("DELETE FROM upload_attempts WHERE at<?", (now - 3600,))
        c.execute("DELETE FROM upload_accepts WHERE at<?", (now - 3600,))

    def prune(self, now: float | None = None) -> None:
        """Delete expired rate-limit rows. Runs on every upload and on a timer."""
        with self.db() as c:
            self.prune_rows(c, time.time() if now is None else now)

    def released(self, limit: int = -1, offset: int = 0):
        with self.db() as c:
            return c.execute("SELECT * FROM sessions WHERE released_at IS NOT NULL ORDER BY received_at, id "
                             "LIMIT ? OFFSET ?", (limit, offset)).fetchall()

    def release(self, id_: str, released: bool = True) -> None:
        """A curator's own decision. A session held this way is never released automatically."""
        with self.db() as c:
            found = c.execute("UPDATE sessions SET released_at=?, held=? WHERE id=?",
                              (time.time() if released else None, None if released else "held by a curator", id_)).rowcount
        if not found:
            raise ValueError("unknown session")

    def release_if_clear(self, id_: str) -> str | None:
        """The automatic release after a successful analysis. Returns why a session stays held, or None.

        A session ID belongs to the first upload that carried it. A later upload with the same ID, or
        with the ID of a removed session, may be an altered copy, so it waits for a curator.
        """
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT session_id, received_at, released_at, held FROM sessions WHERE id=?", (id_,)).fetchone()
            if row is None:
                raise ValueError("unknown session")
            if row["released_at"] is not None or row["held"]:
                return row["held"]
            reason = None
            if c.execute("SELECT 1 FROM sessions WHERE session_id=? AND id<>? AND received_at<=?",
                         (row["session_id"], id_, row["received_at"])).fetchone():
                reason = "an earlier upload carries the same session ID"
            elif c.execute("SELECT 1 FROM removed WHERE session_id=?", (row["session_id"],)).fetchone():
                reason = "a removed session carried the same session ID"
            if reason:
                c.execute("UPDATE sessions SET held=? WHERE id=?", (reason, id_))
            else:
                c.execute("UPDATE sessions SET released_at=? WHERE id=?", (time.time(), id_))
        return reason

    def remove(self, id_: str) -> str:
        """Delete a session and its reports, and refuse the same bytes if they are uploaded again."""
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT sha256, session_id FROM sessions WHERE id=?", (id_,)).fetchone()
            if row is None:
                raise ValueError("unknown session")
            c.execute("INSERT OR IGNORE INTO removed VALUES (?,?,?)", (row["sha256"], time.time(), row["session_id"]))
            c.execute("DELETE FROM sessions WHERE id=?", (id_,))
        self.raw_path(id_).unlink(missing_ok=True)
        for path in (self.root / "reports").glob(f"{id_}.*"):
            path.unlink()
        return row["sha256"]

    @contextmanager
    def db(self):
        c = sqlite3.connect(self.db_path)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def raw_path(self, id_: str) -> Path:
        return self.root / "raw" / f"{id_}.zip"

    def report_path(self, id_: str) -> Path:
        return self.root / "reports" / f"{id_}.report.html"

    def get(self, id_: str):
        with self.db() as c:
            return c.execute("SELECT * FROM sessions WHERE id=?", (id_,)).fetchone()

    def all(self):
        with self.db() as c:
            return c.execute("SELECT * FROM sessions ORDER BY received_at").fetchall()


def create_app(data_dir: str | Path | None = None) -> FastAPI:
    store = Store(Path(data_dir or os.environ.get("LLL_DATA", "data")))
    from lll import __version__

    @asynccontextmanager
    async def lifespan(_):
        async def sweep():
            while True:
                await run_in_threadpool(store.prune)
                await asyncio.sleep(PRUNE_S)
        task = asyncio.create_task(sweep())
        try:
            yield
        finally:
            task.cancel()

    # The automatic documentation pages are off: they add public routes nothing here needs.
    app = FastAPI(title="Local Level Lab", version=__version__, lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store
    registry.init(store)
    app.add_middleware(Admission, store=store, max_bytes=MAX_BYTES)

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.post("/api/v1/sessions", status_code=201)
    async def upload(request: Request):
        async with request.form(max_files=1, max_fields=0, max_part_size=65536) as form:
            file = form.get("file")
            if file is None or not hasattr(file, "file"):
                raise HTTPException(422, "one session file required")
            return await run_in_threadpool(accept_upload, file.file, request.state.upload_ip)

    def accept_upload(upload_file, ip):
        upload_file.seek(0, 2)
        size = upload_file.tell()
        upload_file.seek(0)
        if size > MAX_BYTES:
            raise HTTPException(413, "upload too large")
        try:
            bounded_directory(upload_file, size)
            zf = zipfile.ZipFile(upload_file)
            infos = zf.infolist()
            if len(infos) > MAX_MEMBERS:
                raise HTTPException(422, "too many archive members")
            if sum(i.file_size for i in infos) > MAX_UNCOMPRESSED:
                raise HTTPException(413, f"uncompressed contents exceed {MAX_UNCOMPRESSED // 2**20} MB")
            if zf.getinfo("manifest.json").file_size > MAX_MANIFEST_BYTES:
                raise HTTPException(413, "manifest.json too large")
            manifest = json.loads(zf.read("manifest.json"))
            names = [i.filename for i in infos]
            # the streams are gzips inside the zip: a tiny member can still expand enormously
            budget = MAX_UNCOMPRESSED
            for i in infos:
                if i.filename.endswith(".gz"):
                    validator = StreamValidator(i.filename)
                    with zf.open(i) as compressed, gzip.GzipFile(fileobj=compressed) as stream:
                        while chunk := stream.read(min(1024 * 1024, budget + 1)):
                            budget -= len(chunk)
                            if budget < 0:
                                raise TooLarge("expanded stream limit")
                            validator.feed(chunk)
                    validator.finish()
        except TooLarge:
            raise HTTPException(413, f"decompressed streams exceed {MAX_UNCOMPRESSED // 2**20} MB")
        except (zipfile.BadZipFile, KeyError, ValueError, UnicodeDecodeError, OSError, EOFError, zlib.error):
            raise HTTPException(422, "not a session zip (need a zip containing manifest.json)")
        errs = validate_manifest(manifest, names)
        zf.close()
        if errs:
            raise HTTPException(422, "; ".join(errs))
        upload_file.seek(0)
        digest = hashlib.sha256()
        while chunk := upload_file.read(1024 * 1024):
            digest.update(chunk)
        sha = digest.hexdigest()
        # The quota is per client address only. An install identifier is typed by the uploader, so a
        # quota keyed on it would let anyone use up another participant's allowance.
        ip_key = "ip:" + ip
        stored_path = None
        try:
            with store.db() as c:
                c.execute("BEGIN IMMEDIATE")
                row = c.execute("SELECT id FROM sessions WHERE sha256=?", (sha,)).fetchone()
                if row:  # idempotent re-upload: never counted against the quota
                    return {"id": row["id"], "duplicate": True}
                if c.execute("SELECT 1 FROM removed WHERE sha256=?", (sha,)).fetchone():
                    raise HTTPException(410, "this recording was removed on request and cannot be uploaded again")
                if c.execute("SELECT count(*) FROM upload_accepts WHERE key=? AND at>?", (ip_key, time.time() - 3600)).fetchone()[0] >= RATE_PER_HOUR:
                    raise HTTPException(429, "too many uploads; try again later")
                if c.execute("SELECT coalesce(sum(size),0) FROM sessions").fetchone()[0] + size > MAX_STORE:
                    raise HTTPException(507, "the server's storage is full; contact the operator")
                id_ = str(uuid.uuid4())
                stored_path = store.raw_path(id_)
                upload_file.seek(0)
                import shutil
                with store.raw_path(id_).open("wb") as dest:
                    shutil.copyfileobj(upload_file, dest, 1024 * 1024)
                fl, mt, imu = manifest.get("flight") or {}, manifest.get("mount") or {}, manifest["imu"]
                c.execute("INSERT INTO sessions (id, sha256, received_at, size, session_id, install_id, airline, "
                          "flight_number, flight_date, mount, seat, imu_variant, imu_unit, manifest) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (id_, sha, time.time(), size, manifest["session_id"], manifest["install_id"],
                           _text(fl.get("airline")), _text(fl.get("flight_number")), _text(fl.get("date")),
                           _text(mt.get("type")), _text(fl.get("seat")), _text(imu.get("variant")),
                           _text(imu.get("unit_id")), json.dumps(manifest)))
                c.execute("INSERT INTO upload_accepts VALUES (?,?)", (ip_key, time.time()))
        except BaseException:
            if stored_path is not None:
                stored_path.unlink(missing_ok=True)
            raise
        return {"id": id_, "duplicate": False}

    @app.get("/api/v1/sessions")
    def index(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
        """Released sessions only, oldest first, at most 500 a request."""
        trusted = registry.approvals(store)
        return [{**{k: r[k] for k in PUBLIC_COLS}, "kind": _kind(json.loads(r["manifest"])),
                 "provenance_status": "approved" if r["sha256"] in trusted else "unverified"}
                for r in store.released(limit, offset)]

    @app.get("/api/v1/sessions/{id_}")
    def status(id_: str):
        """Open to whoever holds the identifier the upload returned, released or not."""
        r = store.get(id_)
        if r is None:
            raise HTTPException(404)
        out = {k: r[k] for k in PUBLIC_COLS}
        out["released"] = r["released_at"] is not None
        manifest=json.loads(r['manifest'])
        out['kind']=_kind(manifest)
        if out['kind']=='stationary': out['stationary_metadata']=manifest.get('stationary',{})
        approval = registry.approvals(store).get(r["sha256"])
        out["provenance_status"] = "approved" if approval else "unverified"
        out["verified_unit_id"] = approval["unit_id"] if approval else None
        if r["result"]:
            res = json.loads(r["result"])
            out["result"] = {k: res.get(k) for k in ("flags", "cruise_minutes", "fit", "calibration", "unit_quality", "slip", "stationary")}
        return out

    @app.get("/api/v1/sessions/{id_}/raw")
    def raw(id_: str):
        r = store.get(id_)
        if r is None or r["released_at"] is None:
            raise HTTPException(404)
        return FileResponse(store.raw_path(id_), media_type="application/zip", filename=f"{id_}.zip")

    @app.get("/api/v1/sessions/{id_}/report", response_class=HTMLResponse)
    def report(id_: str):
        r, p = store.get(id_), store.report_path(id_)
        if r is None or r["released_at"] is None or not p.exists():
            raise HTTPException(404, "not released or not processed yet")
        return HTMLResponse(p.read_text(), headers=REPORT_HEADERS)

    @app.get("/report", response_class=HTMLResponse)
    def collated():
        p = store.root / "collated" / "collated.html"
        if not p.exists():
            raise HTTPException(404, "no collated report yet")
        return HTMLResponse(p.read_text(), headers=REPORT_HEADERS)

    return app
