import httpx
import pytest

from agent import rubika_api


@pytest.fixture(autouse=True)
def token(monkeypatch):
    monkeypatch.setenv("RUBIKA_BOT_TOKEN", "test-token")


def mock_transport(monkeypatch, handler):
    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", factory)


async def test_get_me(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v3/test-token/getMe"
        return httpx.Response(200, json={"status": "OK", "data": {"bot_id": 1, "bot_title": "Test"}})

    mock_transport(monkeypatch, handler)
    data = await rubika_api.get_me()
    assert data["bot_title"] == "Test"


async def test_send_message_payload(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v3/test-token/sendMessage"
        assert request.read() and __import__("json").loads(request.content) == {"chat_id": "g1", "text": "سلام"}
        return httpx.Response(200, json={"status": "OK", "data": {"message_id": 10}})

    mock_transport(monkeypatch, handler)
    data = await rubika_api.send_message("g1", "سلام")
    assert data["message_id"] == 10


async def test_api_error_raises(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"status": "ERROR", "message": "Unauthorized"})

    mock_transport(monkeypatch, handler)
    with pytest.raises(rubika_api.RubikaError, match="Unauthorized"):
        await rubika_api.get_me()


async def test_missing_token_raises(monkeypatch):
    monkeypatch.delenv("RUBIKA_BOT_TOKEN")
    with pytest.raises(rubika_api.RubikaError, match="RUBIKA_BOT_TOKEN"):
        await rubika_api.get_me()


async def test_get_updates_cursor(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        import json

        payload = json.loads(request.content)
        assert payload == {"limit": 100, "offset_id": "old-1"}
        return httpx.Response(
            200,
            json={"status": "OK", "data": {"updates": [{"uid": "u1"}], "next_offset_id": "new-1"}},
        )

    mock_transport(monkeypatch, handler)
    updates, next_offset = await rubika_api.get_updates(offset_id="old-1")
    assert updates == [{"uid": "u1"}]
    assert next_offset == "new-1"


async def test_send_file_flow(monkeypatch, tmp_path):
    import json

    path = tmp_path / "teaser.txt"
    path.write_text("hello file")
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path.endswith("/requestSendFile"):
            return httpx.Response(
                200,
                json={"status": "OK", "data": {"upload_url": "https://upload.example/abc", "file_id": "file-1"}},
            )
        if request.url.host == "upload.example":
            assert b"hello file" in request.content
            return httpx.Response(200)
        if request.url.path.endswith("/sendFile"):
            assert json.loads(request.content) == {"chat_id": "g1", "file_id": "file-1", "caption": "cap"}
            return httpx.Response(200, json={"status": "OK", "data": {"message_id": 11}})
        return httpx.Response(404)

    mock_transport(monkeypatch, handler)
    data = await rubika_api.send_file("g1", str(path), "cap")
    assert data["message_id"] == 11
    assert calls == [
        "/v3/test-token/requestSendFile",
        "/abc",
        "/v3/test-token/sendFile",
    ]


async def test_send_file_missing_file():
    with pytest.raises(rubika_api.RubikaError, match="File not found"):
        await rubika_api.send_file("g1", "/nonexistent/file.txt")
