import socket
import time

from server.main import ChatServer
from server.models.client import Client
from shared.config import CLIENT_TIMEOUT, MAX_OUT_BUFFER, OUT_PAUSE_BUFFER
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


def fill_kernel(sock):
    while True:
        try:
            sock.send(b"x" * 65536)
        except BlockingIOError:
            return


def test_slow_recipient_pauses_sender_then_resumes():
    srv = ChatServer()
    alice, _ = add_client(srv, "alice")
    bob, bob_peer = add_client(srv, "bob")
    fill_kernel(bob.socket)
    bob.out_buffer.extend(b"y" * (OUT_PAUSE_BUFFER + 1))

    srv._relay_to(alice, Message(type="file_chunk", from_user="alice", to_user="bob", payload={}))

    assert srv.paused.get(alice) is bob
    assert alice.socket.fileno() in srv.multiplexer._read_paused

    bob.out_buffer.clear()  # recipient caught up
    srv._flush_send(bob)
    assert alice not in srv.paused
    assert alice.socket.fileno() not in srv.multiplexer._read_paused
    bob_peer.close()


def test_recipient_disconnect_resumes_sender():
    srv = ChatServer()
    alice, _ = add_client(srv, "alice")
    bob, bob_peer = add_client(srv, "bob")
    srv.paused[alice] = bob
    srv.multiplexer.set_read(alice.socket, False)

    srv._disconnect_client(bob)

    assert alice not in srv.paused
    assert alice.socket.fileno() not in srv.multiplexer._read_paused
    bob_peer.close()


def test_paused_sender_not_reaped_as_idle():
    srv = ChatServer()
    alice, alice_peer = add_client(srv, "alice")
    bob, bob_peer = add_client(srv, "bob")
    alice.last_seen = time.monotonic() - CLIENT_TIMEOUT - 1
    srv.paused[alice] = bob

    srv._reap_idle_clients()
    assert not alice.disconnected

    srv.paused.clear()
    srv._reap_idle_clients()
    assert alice.disconnected
    alice_peer.close()
    bob_peer.close()


def test_large_message_within_cap_not_dropped():
    srv = ChatServer()
    alice, alice_peer = add_client(srv, "alice")
    srv._send(alice, Message(type="file_chunk", payload={"data": "x" * (100 * 1024)}))
    assert not alice.disconnected
    alice_peer.close()


def test_hard_cap_still_disconnects():
    srv = ChatServer()
    alice, alice_peer = add_client(srv, "alice")
    alice.out_buffer.extend(b"x" * MAX_OUT_BUFFER)
    srv._send(alice, Message(type="info", payload={"message": "hi"}))
    assert alice.disconnected
    alice_peer.close()


def test_self_relay_not_paused():
    srv = ChatServer()
    alice, alice_peer = add_client(srv, "alice")
    fill_kernel(alice.socket)
    alice.out_buffer.extend(b"y" * (OUT_PAUSE_BUFFER + 1))

    srv._throttle(alice, alice)
    assert alice not in srv.paused
    alice_peer.close()
