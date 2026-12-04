import asyncio
import time

import client.main as cm
from client.main import ChatScreen
from shared.protocol import Message


def test_history_follows_active_room(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, "HISTORY_DIR", tmp_path)
    screen = ChatScreen()
    screen.current_room = "general"
    screen._log_chat("line1")
    screen._log_chat("line2")
    assert (tmp_path / "general.txt").read_text() == "line1\nline2\n"
    screen.current_room = "random"
    screen._log_chat("line3")
    assert (tmp_path / "random.txt").read_text() == "line3\n"
    assert (tmp_path / "general.txt").read_text() == "line1\nline2\n"
    screen._close_history()


def test_stale_offer_swept():
    screen = ChatScreen()
    screen.outgoing["old"] = {"to": "bob", "at": time.monotonic() - 300}
    screen.outgoing["new"] = {"to": "bob", "at": time.monotonic()}
    screen._sweep_offers()
    assert "old" not in screen.outgoing
    assert "new" in screen.outgoing


def test_sender_aborts_when_file_shrinks(tmp_path):
    screen = ChatScreen()
    screen.connected = True
    path = tmp_path / "big.bin"
    path.write_bytes(b"1234")
    transfer = {"path": path, "to": "bob", "size": 100}
    screen.outgoing["id1"] = transfer

    async def run():
        await screen._send_file(transfer, "id1", "bob")
        items = []
        while not screen.send_queue.empty():
            items.append(screen.send_queue.get_nowait())
        return items

    items = asyncio.run(run())
    msg = Message.from_json(items[-1][4:].decode())
    assert msg.type == "file_end"
    assert msg.payload["ok"] is False


def test_receiver_discards_partial_on_sender_abort(tmp_path):
    screen = ChatScreen()
    part = tmp_path / "file.bin.part"
    screen.incoming["id1"] = {
        "file": open(part, "wb"),
        "path": tmp_path / "file.bin",
        "part": part,
        "remaining": 50,
    }
    screen.process_server_message(Message(
        type="file_end",
        payload={"file_id": "id1", "ok": False},
    ))
    assert "id1" not in screen.incoming
    assert not part.exists()
    assert not (tmp_path / "file.bin").exists()
