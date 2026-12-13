import hashlib
import json
import os
import re
import sqlite3
import threading
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

import httpx
import rfc8785
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints
from typing import Annotated

app = FastAPI(title="EvidenceVault")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "EvidenceVault"}
base = os.getenv("REGISTRY_URL", "http://127.0.0.1:8080/api/v1/TAR").rstrip("/")
db = os.getenv("VAULT_DB", "vault.sqlite")
limit = 10 * 1024 * 1024
lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def session():
    with lock, closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, body TEXT)")
        yield conn


def load(conn, key):
    row = conn.execute("SELECT body FROM records WHERE id=?", (key,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown evidence")
    return json.loads(row[0])


def save(conn, item, action, **details):
    item["audit"].insert(0, dict(time=now(), action=action, **details))
    conn.execute("INSERT OR REPLACE INTO records VALUES (?,?)",
                 (item["data"]["id"], json.dumps(item)))


def registry(method, data, version, tar="", historical=False):
    path = f"/version/{tar}:{version}" if historical else (f"/{tar}" if tar else "")
    body = rfc8785.dumps(data)
    try:
        res = httpx.request(method, base + path, timeout=35, trust_env=False,
                            headers={"Content-Type": "application/json"},
                            content=None if method == "GET" else body)
        res.raise_for_status()
        obj = res.json()
        if (res.status_code != (200 if method == "GET" else 201)
                or not re.fullmatch(r"urn:tar:eip155\.\d+:(?:0x)?[\da-fA-F]{40}", obj["id"])
                or (tar and tar != obj["id"])
                or type(obj["version"]) is not int or obj["version"] != version
                or rfc8785.dumps(obj["data"]) != body
                or obj["checksum"].lower() != "0x" + hashlib.sha256(body).hexdigest()):
            raise ValueError()
        return {k: obj[k] for k in ("id", "version", "checksum", "data")}
    except httpx.HTTPError:
        raise HTTPException(503, "Registry request failed. Check the service and reconcile writes before retrying.")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(502, "Invalid Registry response or metadata mismatch.")


async def digest(request: Request):
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Send binary evidence")
    h = hashlib.sha256()
    size = 0
    async for block in request.stream():
        size += len(block)
        if size > limit:
            raise HTTPException(413, "File exceeds 10 MiB")
        h.update(block)
    if not size:
        raise HTTPException(422, "Empty file")
    return h.hexdigest(), size


def clean(value):
    value = " ".join(value.split())
    if not value or len(value) > 140 or not value.isprintable():
        raise HTTPException(422, "Invalid text or length")
    return value


@app.get("/api/evidence")
def listing():
    with session() as conn:
        return [json.loads(r[0]) for r in conn.execute("SELECT body FROM records ORDER BY rowid DESC")]




@app.post("/api/evidence")
def register(filename: str, owner: str, upload=Depends(digest)):
    name = re.sub(r"[^\w .()-]", "_", clean(filename)).strip(" .")
    if not name:
        raise HTTPException(422, "Invalid filename")
    data = dict(id=str(uuid.uuid4()), filename=name, owner=clean(owner),
                created=now(), sha256=upload[0], size=upload[1], transfers=[])
    with session() as conn:
        item = registry("POST", data, 1)
        item["audit"] = []
        save(conn, item, "Registered")
        return item


Text = Annotated[str, StringConstraints(max_length=140)]


def check_latest(item):
    latest = registry("GET", item["data"], item["version"], item["id"])
    if latest["checksum"] != item.get("checksum"):
        raise HTTPException(502, "Stored checksum differs from the Registry.")


class Transfer(BaseModel):
    previous: Text
    target: Text
    reason: Text
    version: int


@app.post("/api/evidence/{key}/transfer")
def transfer(key: str, move: Transfer):
    with session() as conn:
        item = load(conn, key)
        data = item["data"]
        target = clean(move.target)
        if (move.version != item["version"] or data["owner"] != move.previous
                or target.casefold() == move.previous.casefold()):
            raise HTTPException(409, "Stale or invalid custody transition. Refresh the record.")
        check_latest(item)
        data["transfers"].append(dict(previous=move.previous, target=target,
                                      reason=clean(move.reason), time=now()))
        data["owner"] = target
        item.update(registry("PUT", data, item["version"] + 1, item["id"]))
        save(conn, item, "Transferred", version=item["version"])
        return item


@app.get("/api/evidence/{key}/history/{version}")
def history(key: str, version: int):
    with session() as conn:
        item = load(conn, key)
        data = item["data"]
        if not 1 <= version <= item["version"]:
            raise HTTPException(404, "Unknown version")
        while len(data["transfers"]) >= version:
            data["owner"] = data["transfers"].pop()["previous"]
        return registry("GET", data, version, item["id"], True)


@app.post("/api/evidence/{key}/verify")
def verify(key: str, upload=Depends(digest)):
    with session() as conn:
        item = load(conn, key)
        data = item["data"]
        try:
            check_latest(item)
            result = "Matched"
        except HTTPException as error:
            result = error.detail
        report = dict(evidence=key, timestamp=now(), tar=item["id"], version=item["version"],
                      checksum=item.get("checksum"), registered=data["sha256"], uploaded=upload[0],
                      file="Matched" if upload[0] == data["sha256"] else "Tampered",
                      registry=result, blockchain="Not independently checked")
        item["report"] = report
        save(conn, item, "Verification", **report)
        return item


@app.get("/api/evidence/{key}/report")
def download(key: str):
    with session() as conn:
        report = load(conn, key).get("report")
        if not report:
            raise HTTPException(404, "Verify a file first")
        return Response(json.dumps(report, indent=2), media_type="application/json",
                        headers={"Content-Disposition": "attachment; filename=verification.json"})


dist = Path(__file__).resolve().parents[1] / "frontend/dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
