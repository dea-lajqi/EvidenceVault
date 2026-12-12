import hashlib
import os
from pathlib import Path
import httpx
import pytest
from fastapi.testclient import TestClient
from backend import app as vault

api = TestClient(vault.app)
url = "/api/evidence"
original = Path("demo/original.txt").read_bytes()
modified = Path("demo/modified.txt").read_bytes()


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(vault, "db", str(tmp_path / "test.sqlite"))


def send(path=url+"?owner=Ana&filename=incident.txt", content=original):
    return api.post(path, content=content, headers={"Content-Type": "application/octet-stream"})


def test_limits():
    assert send(content=b"").status_code == 422
    assert send(content=b"x" * (vault.limit + 1)).status_code == 413


@pytest.mark.parametrize("bad", [None, {}, {"id": "invalid"}])
def test_failed_registration(monkeypatch, bad):
    def respond(*args, **kwargs):
        assert original not in kwargs["content"]
        if bad is None:
            raise httpx.ConnectError("offline")
        return httpx.Response(201, json=bad, request=httpx.Request("POST", vault.base))
    monkeypatch.setattr(httpx, "request", respond)
    assert send().status_code == (503 if bad is None else 502)
    assert api.get(url).json() == []


@pytest.mark.skipif(os.getenv("LIVE") != "1", reason="writes to local Compellio")
def test_live(monkeypatch):
    response = send()
    assert response.status_code == 200, response.text
    item = response.json()
    assert item["data"]["sha256"] == hashlib.sha256(original).hexdigest()
    path = url + "/" + item["data"]["id"]
    for file, verdict in [(original, "Matched"), (modified, "Tampered")]:
        report = send(path+"/verify", file).json()["report"]
        assert report["file"] == verdict and report["registry"] == "Matched"
        assert api.get(path+"/report").json() == report
    move = dict(previous="Ana", target="Ben", reason="Review", version=1)
    assert api.post(path+"/transfer", json={**move, "target":"Ana"}).status_code == 409
    assert api.post(path+"/transfer", json=move).json()["version"] == 2
    assert api.post(path+"/transfer", json=move).status_code == 409
    assert api.get(path+"/history/1").json()["data"] == item["data"]
    assert api.get(path+"/history/2").json()["data"]["owner"] == "Ben"
    assert send(path+"/verify").json()["report"]["registry"] == "Matched"
    with monkeypatch.context() as patch:
        patch.setattr(vault, "base", "http://127.0.0.1:1")
        failed = send(path+"/verify").json()
    assert failed["report"]["registry"] != "Matched"
    assert len(failed["audit"]) == 6

    # Damage only the local copy in the test database.
    with vault.session() as conn:
        conn.execute("UPDATE records SET body=json_set(body, '$.checksum', ?)",
                     ("0x" + "0" * 64,))
    assert send(path+"/verify").json()["report"]["registry"] != "Matched"
    next_move = dict(previous="Ben", target="Ana", reason="Return", version=2)
    assert api.post(path+"/transfer", json=next_move).status_code == 502
