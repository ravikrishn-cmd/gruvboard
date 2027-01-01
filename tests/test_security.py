import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from backend.security import RequestGuard, controls_allowed

HEADER = {"X-GruvBoard": "1"}


@pytest.fixture
def app() -> FastAPI:
    app = FastAPI()
    app.state.allowed_hosts = ["gruvboard.home"]
    app.add_middleware(RequestGuard)

    @app.get("/read")
    async def read(request: Request):
        return {"controls": controls_allowed(request.headers)}

    @app.post("/write")
    async def write():
        return {}

    return app


def client(app: FastAPI, host: str) -> TestClient:
    return TestClient(app, base_url=f"http://{host}")


@pytest.mark.parametrize("host", ["127.0.0.1:9500", "localhost", "[::1]:9500"])
def test_loopback_can_control(app, host):
    c = client(app, "localhost")
    assert c.get("/read", headers={"Host": host}).json() == {"controls": True}
    assert c.post("/write", headers=HEADER | {"Host": host}).status_code == 200


def test_post_without_header_is_rejected(app):
    """This is what a form or fetch on another website can send."""
    response = client(app, "127.0.0.1:9500").post("/write", headers={"Origin": "https://evil.test"})
    assert response.status_code == 403


def test_unknown_host_is_rejected(app):
    assert client(app, "evil.test").get("/read").status_code == 403


def test_proxied_domain_is_read_only(app):
    c = client(app, "gruvboard.home")
    assert c.get("/read").json() == {"controls": False}
    assert c.post("/write", headers=HEADER).status_code == 403


def test_forwarded_request_with_loopback_host_is_read_only(app):
    headers = HEADER | {"X-Forwarded-For": "192.168.1.5"}
    assert client(app, "127.0.0.1").post("/write", headers=headers).status_code == 403
