import socket

from server.main import ChatServer
from server.models.client import Client
from shared.protocol import Message


def add_client(srv, username=""):
    sock, peer = socket.socketpair()
    sock.setblocking(False)
    client = Client(socket=sock, address=("test", 0))
    srv.clients[sock.fileno()] = client
    if username:
        client.username = username
        srv.clients_by_name[username] = client
    return client, peer


def drain(peer, timeout=1.0):
    peer.settimeout(timeout)
    chunks = []
    try:
        while True:
            data = peer.recv(65536)
            if not data:
                break
            chunks.append(data)
    except (socket.timeout, BlockingIOError):
        pass
    return b"".join(chunks)


def test_file_chunk_to_missing_recipient_gets_abort_not_error():
    srv = ChatServer()
    alice, peer = add_client(srv, "alice")
    srv._relay_to(alice, Message(
        type="file_chunk", from_user="alice", to_user="bob",
        payload={"file_id": "f1", "data": "x", "chunk_index": 0},
    ))
    data = drain(peer)
    assert b'"file_end"' in data
    assert b'"ok":false' in data
    assert b'"f1"' in data
    assert b'not found' not in data
    peer.close()


def test_plain_message_to_missing_recipient_still_errors():
    srv = ChatServer()
    alice, peer = add_client(srv, "alice")
    srv._deliver_private(alice, "bob", "hi")
    data = drain(peer)
    assert b'not found' in data
    peer.close()


def test_file_end_to_missing_recipient_stays_silent():
    srv = ChatServer()
    alice, peer = add_client(srv, "alice")
    srv._relay_to(alice, Message(
        type="file_end", from_user="alice", to_user="bob",
        payload={"file_id": "f1", "ok": False},
    ))
    assert drain(peer, timeout=0.2) == b""
    peer.close()
