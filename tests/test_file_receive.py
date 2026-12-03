import base64

from client.main import ChatScreen
from shared.protocol import Message


def make_screen(tmp_path, remaining):
    screen = ChatScreen()
    part = tmp_path / "file.bin.part"
    screen.incoming["id1"] = {
        "file": open(part, "wb"),
        "path": tmp_path / "file.bin",
        "part": part,
        "remaining": remaining,
    }
    return screen


def chunk_msg(data, is_last=False):
    return Message(
        type="file_chunk",
        payload={
            "file_id": "id1",
            "data": base64.b64encode(data).decode(),
            "is_last": is_last,
        },
    )


def test_chunk_beyond_declared_size_aborts(tmp_path):
    screen = make_screen(tmp_path, 10)
    screen._on_file_chunk(chunk_msg(b"x" * 50))
    assert "id1" not in screen.incoming
    assert not (tmp_path / "file.bin.part").exists()
    assert not (tmp_path / "file.bin").exists()


def test_exact_size_completes(tmp_path):
    screen = make_screen(tmp_path, 4)
    screen._on_file_chunk(chunk_msg(b"data"))
    assert "id1" not in screen.incoming
    assert (tmp_path / "file.bin").read_bytes() == b"data"
    assert not (tmp_path / "file.bin.part").exists()
