# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bound bodies before multipart parsing; shared admission across worker processes."""
import asyncio
import time
import uuid

from starlette.responses import JSONResponse
from starlette.formparsers import MultiPartException


class Admission:
    def __init__(self, app, store, max_bytes, concurrency=2, attempts=60, idle=20.):
        self.app, self.store, self.limit = app, store, max_bytes
        self.concurrency, self.attempts, self.idle = concurrency, attempts, idle

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] != "/api/v1/sessions":
            return await self.app(scope, receive, send)
        ip = self.store.address_hash(str((scope.get("client") or ("?",))[0]))
        token, now = str(uuid.uuid4()), time.time()
        with self.store.db() as c:
            c.execute("BEGIN IMMEDIATE")
            self.store.prune_rows(c, now)
            busy = c.execute("SELECT count(*) FROM upload_leases").fetchone()[0] >= self.concurrency
            # One address holds one slot at a time, so a single client cannot occupy them all.
            holding = c.execute("SELECT count(*) FROM upload_leases WHERE ip=?", (ip,)).fetchone()[0] >= 1
            limited = c.execute("SELECT count(*) FROM upload_attempts WHERE ip=?", (ip,)).fetchone()[0] >= self.attempts
            if not busy and not holding and not limited:
                c.execute("INSERT INTO upload_leases (id, expires, ip) VALUES (?,?,?)", (token, now + 360, ip))
                c.execute("INSERT INTO upload_attempts VALUES (?,?)", (ip, now))
        if busy or holding or limited:
            return await JSONResponse({"detail": "upload admission limit; retry later"}, status_code=429)(scope, receive, send)
        state = scope.setdefault("state", {})
        state["upload_ip"] = ip
        total, complete = 0, False
        async def bounded_receive():
            nonlocal total, complete
            if complete:
                return await receive()
            try:
                # A body that stops arriving gives its slot back after a short wait.
                async with asyncio.timeout(self.idle):
                    message = await receive()
            except TimeoutError:
                state["rejected"] = 503
                raise BodyStalled("upload stalled; retry later") from None
            complete = message.get("type") != "http.request" or not message.get("more_body", False)
            total += len(message.get("body", b""))
            if total > self.limit + 65536:  # bounded multipart framing allowance
                state["rejected"] = 413
                raise BodyLimit("upload too large")
            return message
        async def bounded_send(message):
            if message["type"] == "http.response.start" and "rejected" in state:
                message = {**message, "status": state["rejected"]}
            await send(message)
        try:
            headers = dict(scope.get("headers", []))
            try:
                declared = int(headers.get(b"content-length", b"0"))
            except ValueError:
                return await JSONResponse({"detail": "invalid content length"}, status_code=400)(scope, receive, send)
            if declared > self.limit + 65536:
                raise BodyLimit("upload too large")
            async with asyncio.timeout(300):
                await self.app(scope, bounded_receive, bounded_send)
        except BodyLimit:
            await JSONResponse({"detail": "upload too large"}, status_code=413)(scope, receive, send)
        except BodyStalled:
            await JSONResponse({"detail": "upload stalled; retry later"}, status_code=503)(scope, receive, send)
        finally:
            with self.store.db() as c:
                c.execute("DELETE FROM upload_leases WHERE id=?", (token,))


class BodyLimit(MultiPartException):
    pass


class BodyStalled(MultiPartException):
    pass
