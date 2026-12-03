import asyncio

from client.main import ChatScreen
from shared.protocol import Message


def make_screen(tmp_path):
    screen = ChatScreen()
    path = tmp_path / "doc.txt"
    path.write_text("hi")
    screen.outgoing["id1"] = {"path": path, "to": "bob", "size": 2}
    return screen


def offer_msg(msg_type, from_user):
    return Message(type=msg_type, from_user=from_user, payload={"file_id": "id1"})


def test_accept_from_wrong_user_keeps_offer(tmp_path):
    screen = make_screen(tmp_path)
    screen._on_file_accept(offer_msg("file_accept", "eve"))
    assert "id1" in screen.outgoing


def test_accept_from_recipient_starts_send(tmp_path):
    screen = make_screen(tmp_path)

    async def run():
        screen._on_file_accept(offer_msg("file_accept", "bob"))
        await asyncio.sleep(0.05)

    asyncio.run(run())
    assert "id1" not in screen.outgoing


def test_reject_from_wrong_user_keeps_offer(tmp_path):
    screen = make_screen(tmp_path)
    screen.process_server_message(offer_msg("file_reject", "eve"))
    assert "id1" in screen.outgoing


def test_reject_from_recipient_clears_offer(tmp_path):
    screen = make_screen(tmp_path)
    screen.process_server_message(offer_msg("file_reject", "bob"))
    assert "id1" not in screen.outgoing
