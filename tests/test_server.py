import socket

from server.main import ChatServer
from server.models.client import Client
from shared.protocol import create_login


def test_lookup_maintained_on_login_and_disconnect():
    srv = ChatServer()
    a, b = socket.socketpair()
    try:
        c = Client(socket=a, address=("test", 0))
        srv.clients[a.fileno()] = c
        srv._handle_login(c, create_login("alice"))
        assert srv._find_client("alice") is c
        assert srv._find_client(["alice"]) is None
        srv._disconnect_client(c)
        assert srv._find_client("alice") is None
    finally:
        a.close()
        b.close()
