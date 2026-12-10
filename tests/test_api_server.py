# -*- coding: utf-8 -*-
"""Naršyklės plėtinio API: tik šis kompiuteris, tik http(s) nuorodos."""
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("flask")

import api_server  # noqa: E402


@pytest.fixture
def api():
    server = api_server.FlaskServerThread(port=0, host="127.0.0.1")
    received = []
    server.designs_received.connect(received.append)
    return server.app.test_client(), received


def post(client, body, host="127.0.0.1:5000"):
    return client.post("/api/add_designs", json=body, headers={"Host": host})


def test_foreign_host_rejected(api):
    client, received = api
    assert client.get("/api/health", headers={"Host": "evil.com:5000"}).status_code == 403
    assert client.get("/api/health", headers={"Host": "localhost:5000"}).status_code == 200
    assert post(client, {"designs": []}, host="evil.com").status_code == 403
    assert received == []


def test_only_http_urls_pass(api):
    client, received = api
    r = post(client, {"designs": [
        {"name": "A", "url": r"\\evil\share\x.png"},
        {"name": "B", "url": "C:/Users/x.png"},
        {"name": "C", "url": "https://cdn.example.com/c.png"},
        "ne dict",
    ], "jobName": "BID-1"})
    assert r.status_code == 200 and r.json["count"] == 3
    urls = [d["url"] for d in received[0]["designs"]]
    assert urls == ["", "", "https://cdn.example.com/c.png"]
    assert received[0]["jobName"] == "BID-1"


def test_bad_json_rejected(api):
    client, received = api
    assert post(client, [1, 2]).status_code == 400
    assert received == []


@pytest.mark.parametrize(("size", "configured_name"), [
    (13, "Laptop Sleeve 13 HighGap"),
    (14, 'Laptop Sleeve 14" HighGap'),
    (16, "Sleeve 16 HighGap"),
])
def test_high_gap_import_selects_configured_sleeve(api, monkeypatch, size, configured_name):
    client, received = api
    monkeypatch.setattr(api_server, "load_models_data", lambda: [
        {"name": f"Sleeve {size}", "aliases": [f"Laptop Sleeve {size}"]},
        {"name": "Laptop Sleeve 17 HighGap"},
        {"name": configured_name},
    ])
    r = client.post("/api/add_designs/highgap", json={
        "designs": [{"name": "PID-1234"}],
        "model": f"Laptop Sleeve {size} HighGap",
        "jobName": "BID-1",
    })
    assert r.status_code == 200 and r.json["model"] == configured_name
    assert received == [{
        "designs": [{"name": "PID-1234", "url": ""}],
        "model": configured_name,
        "jobName": "BID-1",
        "exactModel": True,
    }]


def test_missing_high_gap_model_does_not_import_to_regular_sleeve(api, monkeypatch):
    client, received = api
    monkeypatch.setattr(api_server, "load_models_data", lambda: [
        {"name": "Sleeve 14", "aliases": ["Laptop Sleeve 14"]},
    ])
    r = client.post("/api/add_designs/highgap", json={
        "designs": [{"name": "PID-1234"}],
        "model": "Laptop Sleeve 14 HighGap",
    })
    assert r.status_code == 404 and "Laptop Sleeve 14 HighGap" in r.json["error"]
    assert received == []
