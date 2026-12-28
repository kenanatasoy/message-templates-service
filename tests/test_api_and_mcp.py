import asyncio
import json
import os

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.mcp_server import build_server
from app.store import Base, TemplateStore

GOOD = {
    "name": "order_shipped",
    "language": "en",
    "category": "UTILITY",
    "body": "Hi {{1}}, your order {{2}} has shipped and arrives soon.",
    "buttons": ["Track order"],
}


@pytest.fixture
def store(tmp_path):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        return TemplateStore(f"sqlite:///{tmp_path}/t.db")
    s = TemplateStore(url)  # CI: a real PostgreSQL, emptied before each test
    Base.metadata.drop_all(s.engine)
    Base.metadata.create_all(s.engine)
    return s


@pytest.fixture
def client(store):
    return TestClient(create_app(store))


def test_create_get_render(client):
    assert client.post("/templates", json=GOOD).status_code == 201
    assert client.get("/templates/order_shipped").json()["body"] == GOOD["body"]
    r = client.post("/templates/order_shipped/render", json={"params": ["Ada", "A-17"]})
    assert r.json() == {"text": "Hi Ada, your order A-17 has shipped and arrives soon."}


def test_duplicate_and_invalid(client):
    client.post("/templates", json=GOOD)
    assert client.post("/templates", json=GOOD).status_code == 409
    bad = {**GOOD, "name": "Bad-Name"}
    r = client.post("/templates", json=bad)
    assert r.status_code == 422
    assert r.json()["detail"][0]["rule"] == "name_format"


def test_validate_endpoint_and_filters(client):
    r = client.post("/templates/validate", json={**GOOD, "body": "{{1}} {{2}}"})
    assert r.json()["valid"] is False
    client.post("/templates", json=GOOD)
    assert len(client.get("/templates", params={"category": "UTILITY"}).json()) == 1
    assert client.get("/templates", params={"category": "MARKETING"}).json() == []
    assert client.get("/templates/missing").status_code == 404


def call(server, tool, args):
    result = asyncio.run(server.call_tool(tool, args))
    return json.loads(result.content[0].text)


def test_mcp_tools(store):
    server = build_server(store)
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {"validate_template", "create_template", "list_templates", "render_template"}

    bad = call(server, "validate_template", {"name": "x", "category": "utility", "body": "{{1}}"})
    assert bad["valid"] is False

    created = call(server, "create_template", {k: GOOD[k] for k in ("name", "category", "body", "buttons")})
    assert created["created"] is True
    rendered = call(server, "render_template", {"name": "order_shipped", "params": ["Ada", "A-17"]})
    assert rendered["text"].startswith("Hi Ada")
