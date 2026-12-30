from typing import Annotated

from pydantic import Field
from mistralai import agents

from agent import rubika_api


class ChatContext(agents.SessionInput):
    input_id = "rubika.chat"
    chat_id: str


@agents.tool
async def send_message(
    chat: Annotated[ChatContext, agents.Depends()],
    text: Annotated[str, Field(description="Text of the message to send.")],
    chat_id: Annotated[
        str | None,
        Field(description="Target chat or group id. Defaults to the current chat."),
    ] = None,
) -> str:
    """Send a text message to a Rubika chat or group through the bot."""
    target = chat_id or chat.chat_id
    await rubika_api.send_message(target, text)
    return f"Message sent to {target}."


@agents.tool
async def send_file(
    chat: Annotated[ChatContext, agents.Depends()],
    file_path: Annotated[
        str,
        Field(description="Path of the file on the bot server, e.g. /tmp/teaser.png."),
    ],
    caption: Annotated[str, Field(description="Optional caption for the file.")] = "",
    chat_id: Annotated[
        str | None,
        Field(description="Target chat or group id. Defaults to the current chat."),
    ] = None,
) -> str:
    """Send a file (image, document, ...) to a Rubika chat or group through the bot."""
    target = chat_id or chat.chat_id
    await rubika_api.send_file(target, file_path, caption)
    return f"File sent to {target}."


agent = agents.Agent(
    model="mistral-large-4",
    name="rubika-data-agent",
    instructions=(
        "You are the assistant of a Rubika bot that posts into groups and chats. "
        "Answer in Persian unless the user writes in another language. "
        "When the user asks to post, send or share something, call send_message or send_file. "
        "Use the current chat unless the user explicitly gives another chat_id. "
        "Never ask the user for the bot token; it is configured on the server."
    ),
    tools=[send_message, send_file],
)
