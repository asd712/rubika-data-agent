import os
from pathlib import Path

import httpx

BASE_URL = "https://botapi.rubika.ir/v3"


class RubikaError(Exception):
    pass


def _token() -> str:
    token = os.environ.get("RUBIKA_BOT_TOKEN")
    if not token:
        raise RubikaError("RUBIKA_BOT_TOKEN is not set; copy .env.example to .env and fill it in.")
    return token


async def call(method: str, payload: dict | None = None) -> dict:
    url = f"{BASE_URL}/{_token()}/{method}"
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(url, json=payload or {})
    try:
        body = response.json()
    except ValueError:
        raise RubikaError(f"{method} failed: HTTP {response.status_code} with a non-JSON response.")
    if response.status_code != 200 or body.get("status") != "OK":
        raise RubikaError(f"{method} failed: HTTP {response.status_code} status={body.get('status')} message={body.get('message', '')}")
    return body.get("data", {})


async def get_me() -> dict:
    return await call("getMe")


async def get_updates(limit: int = 100, offset_id: str | None = None) -> tuple[list[dict], str | None]:
    payload: dict = {"limit": limit}
    if offset_id:
        payload["offset_id"] = offset_id
    data = await call("getUpdates", payload)
    return data.get("updates", []), data.get("next_offset_id")


async def send_message(chat_id: str, text: str) -> dict:
    return await call("sendMessage", {"chat_id": chat_id, "text": text})


async def send_file(chat_id: str, file_path: str, caption: str = "") -> dict:
    path = Path(file_path)
    if not path.is_file():
        raise RubikaError(f"File not found: {file_path}")
    data = await call(
        "requestSendFile",
        {"chat_id": chat_id, "file_name": path.name, "file_size": path.stat().st_size},
    )
    upload_url = data["upload_url"]
    file_id = data["file_id"]
    async with httpx.AsyncClient(timeout=60) as client:
        with path.open("rb") as handle:
            upload = await client.post(upload_url, files={"file": (path.name, handle)})
        upload.raise_for_status()
    payload = {"chat_id": chat_id, "file_id": file_id}
    if caption:
        payload["caption"] = caption
    return await call("sendFile", payload)
