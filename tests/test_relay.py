from relay import parse_message


def test_user_text_message():
    update = {
        "type": "NewMessage",
        "chat_id": "g1",
        "new_message": {"sender_type": "User", "text": "  سلام  "},
    }
    assert parse_message(update) == ("g1", "سلام")


def test_ignores_non_message_updates():
    assert parse_message({"type": "ButtonPressed"}) is None


def test_ignores_bot_sender():
    update = {
        "type": "NewMessage",
        "chat_id": "g1",
        "new_message": {"sender_type": "Bot", "text": "hello"},
    }
    assert parse_message(update) is None


def test_ignores_empty_text():
    update = {
        "type": "NewMessage",
        "chat_id": "g1",
        "new_message": {"sender_type": "User", "text": "   "},
    }
    assert parse_message(update) is None


def test_ignores_missing_chat_id():
    update = {
        "type": "NewMessage",
        "new_message": {"sender_type": "User", "text": "hello"},
    }
    assert parse_message(update) is None
