import asyncio
import contextlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    load_dotenv(Path(sys.executable).parent / ".env")
else:
    load_dotenv()

from mistralai import agents

from agent import rubika_api
from agent.main import ChatContext

IN_PROCESS = os.environ.get("AGENT_IN_PROCESS") == "1" or getattr(sys, "frozen", False)
STATE_FILE = Path(os.environ.get("RELAY_STATE_FILE", "sessions.json"))


def parse_message(update: dict) -> tuple[str, str] | None:
    """Extract (chat_id, text) from a Rubika update, or None if it is not an incoming user text."""
    if update.get("type") != "NewMessage":
        return None
    message = update.get("new_message") or {}
    if message.get("sender_type") != "User":
        return None
    text = (message.get("text") or "").strip()
    chat_id = update.get("chat_id")
    if not text or not chat_id:
        return None
    return chat_id, text


def load_sessions() -> dict[str, str]:
    if IN_PROCESS:
        return {}
    if STATE_FILE.is_file():
        return json.loads(STATE_FILE.read_text())
    return {}


def save_sessions(sessions: dict[str, str]) -> None:
    if IN_PROCESS:
        return
    STATE_FILE.write_text(json.dumps(sessions, ensure_ascii=False, indent=2))


def connect() -> agents.Agent:
    if IN_PROCESS:
        from agent.main import agent

        return agent
    return agents.Agent.load_from(agent_name=os.environ.get("AGENT_NAME", "rubika-data-agent"))


async def get_session(bot: agents.Agent, sessions: dict[str, str], chat_id: str):
    if chat_id not in sessions:
        session = await bot.start_session(
            session_inputs={ChatContext.input_id: ChatContext(chat_id=chat_id)}
        )
        sessions[chat_id] = session.id
        save_sessions(sessions)
    return bot.session(sessions[chat_id])


async def reset_session(bot: agents.Agent, sessions: dict[str, str], chat_id: str) -> None:
    session_id = sessions.pop(chat_id, None)
    if session_id:
        with contextlib.suppress(agents.SessionNotFoundError):
            await bot.session(session_id).cancel()
        save_sessions(sessions)


async def handle_update(bot: agents.Agent, sessions: dict[str, str], update: dict) -> None:
    parsed = parse_message(update)
    if parsed is None:
        return
    chat_id, text = parsed
    if text == "/new":
        await reset_session(bot, sessions, chat_id)
        await rubika_api.send_message(chat_id, "حافظه پاک شد؛ از نو شروع می‌کنیم.")
        return
    session = await get_session(bot, sessions, chat_id)
    idempotency_key = f"rubika:{update['uid']}" if update.get("uid") else None
    turn = await session.send_message(text, idempotency_key=idempotency_key)
    if not turn.started:
        return
    match await turn.result():
        case agents.Completed(text=reply) if reply:
            await rubika_api.send_message(chat_id, reply)
        case state:
            print(f"Turn did not complete with a reply: {state!r}")


async def main() -> None:
    bot = connect()
    sessions = load_sessions()
    try:
        _, offset = await rubika_api.get_updates(limit=1)
    except rubika_api.RubikaError as error:
        print(f"Initial sync failed: {error}")
        offset = None
    print("Rubika relay started.")
    while True:
        try:
            updates, next_offset = await rubika_api.get_updates(offset_id=offset)
        except rubika_api.RubikaError as error:
            print(f"getUpdates failed: {error}")
            await asyncio.sleep(5)
            continue
        if next_offset:
            offset = next_offset
        for update in updates:
            try:
                await handle_update(bot, sessions, update)
            except Exception as error:
                print(f"Failed to handle update: {error}")
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
