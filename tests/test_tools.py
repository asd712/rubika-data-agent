import pytest

from agent import main as agent_main
from agent.main import ChatContext, send_file, send_message


@pytest.fixture(autouse=True)
def token(monkeypatch):
    monkeypatch.setenv("RUBIKA_BOT_TOKEN", "test-token")


async def test_send_message_uses_current_chat(monkeypatch):
    sent = {}

    async def fake_send(chat_id, text):
        sent["chat_id"] = chat_id
        sent["text"] = text

    monkeypatch.setattr(agent_main.rubika_api, "send_message", fake_send)
    result = await send_message(chat=ChatContext(chat_id="g1"), text="سلام")
    assert sent == {"chat_id": "g1", "text": "سلام"}
    assert "g1" in result


async def test_send_message_explicit_chat_id(monkeypatch):
    sent = {}

    async def fake_send(chat_id, text):
        sent["chat_id"] = chat_id

    monkeypatch.setattr(agent_main.rubika_api, "send_message", fake_send)
    await send_message(chat=ChatContext(chat_id="g1"), text="hi", chat_id="g2")
    assert sent["chat_id"] == "g2"


async def test_send_file_uses_current_chat(monkeypatch, tmp_path):
    sent = {}

    async def fake_send(chat_id, file_path, caption=""):
        sent["chat_id"] = chat_id
        sent["file_path"] = file_path
        sent["caption"] = caption

    monkeypatch.setattr(agent_main.rubika_api, "send_file", fake_send)
    path = tmp_path / "img.png"
    path.write_bytes(b"png")
    result = await send_file(chat=ChatContext(chat_id="g1"), file_path=str(path), caption="teaser")
    assert sent == {"chat_id": "g1", "file_path": str(path), "caption": "teaser"}
    assert "g1" in result


def test_agent_has_no_code_execution_builtins():
    values = agent_main.agent.builtins.model_dump()
    assert not values.get("code_interpreter", False)
    assert not values.get("bash", False)
