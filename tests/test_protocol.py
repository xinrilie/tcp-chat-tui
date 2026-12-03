import pytest

from shared.protocol import FrameDecoder, Message, create_info, parse_command


def test_split_frame_reassembled():
    data = create_info("hello").to_bytes()
    dec = FrameDecoder()
    assert dec.feed(data[:5]) == []
    assert dec.feed(data[5:10]) == []
    out = dec.feed(data[10:])
    assert len(out) == 1
    assert Message.from_json(out[0].decode()).payload["message"] == "hello"


def test_two_frames_in_one_feed():
    data = create_info("one").to_bytes() + create_info("two").to_bytes()
    out = FrameDecoder().feed(data)
    assert len(out) == 2
    msgs = [Message.from_json(p.decode()) for p in out]
    assert [m.payload["message"] for m in msgs] == ["one", "two"]


def test_oversized_frame_rejected_and_buffer_cleared():
    dec = FrameDecoder(max_size=4096)
    with pytest.raises(ValueError):
        dec.feed((4097).to_bytes(4, "big") + b"x" * 100)
    out = dec.feed(create_info("ok").to_bytes())
    assert len(out) == 1


def test_bare_slash_is_not_a_command():
    assert parse_command("/") == ("", [])


def test_parse_command():
    assert parse_command("/msg @bob hi there") == ("msg", ["@bob", "hi", "there"])
    assert parse_command("hello") == ("", [])
