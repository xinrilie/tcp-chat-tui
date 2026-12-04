"""
Chat Server - Main Entry Point
Handles client connections, message routing, room management, and file relay.
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import re
import socket
import time

from shared.config import (
    BIND_HOST,
    BUFFER_SIZE,
    CLIENT_TIMEOUT,
    MAX_CLIENTS,
    MAX_FILE_SIZE,
    MAX_OUT_BUFFER,
    OUT_PAUSE_BUFFER,
    OUT_RESUME_BUFFER,
    SELECT_MAX_CLIENTS,
    TCP_PORT,
)
from shared.protocol import (
    COMMAND_HELP,
    Message,
    MessageType,
    create_error,
    create_info,
    parse_command,
)
from server.core.multiplexer import IOMultiplexer
from server.models.client import Client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('chat_server')

USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
ROOM_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
MAX_TEXT_LEN = 4096


class ChatServer:
    def __init__(self, host: str = BIND_HOST, port: int = TCP_PORT):
        self.host = host
        self.port = port
        self.server_socket = None
        self.multiplexer = IOMultiplexer()
        self.clients = {}
        self.clients_by_name = {}
        self.rooms = {}
        self.paused = {}  # sender Client -> recipient whose backlog paused it
        self.running = False

    # ------------------------------------------------------------------ lifecycle
    def start(self):
        """Start the server"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == 'win32' and hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(MAX_CLIENTS)
        self.server_socket.setblocking(False)

        self.multiplexer.register(
            self.server_socket,
            read_callback=self._accept_connection,
            error_callback=self._handle_server_error,
        )

        self.running = True
        logger.info(f"Server started on {self.host}:{self.port}")

        try:
            while self.running:
                self.multiplexer.handle_events(timeout=1.0)
                self._reap_idle_clients()
        except KeyboardInterrupt:
            logger.info("Server shutting down...")
        finally:
            self.stop()

    def stop(self):
        """Stop the server"""
        self.running = False
        for client in list(self.clients.values()):
            self._disconnect_client(client)
        if self.server_socket:
            self.server_socket.close()
        self.multiplexer.close()
        logger.info("Server stopped")

    # ------------------------------------------------------------------ connections
    def _accept_connection(self, sock: socket.socket):
        """Accept new client connection"""
        try:
            client_socket, address = sock.accept()
            client_socket.setblocking(False)
            capacity = MAX_CLIENTS if self.multiplexer.use_epoll else min(MAX_CLIENTS, SELECT_MAX_CLIENTS)
            if len(self.clients) >= capacity:
                try:
                    client_socket.sendall(create_error("Server is full").to_bytes())
                except OSError:
                    pass
                client_socket.close()
                return
            client = Client(socket=client_socket, address=address)
            self.clients[client_socket.fileno()] = client

            self.multiplexer.register(
                client_socket,
                read_callback=lambda s: self._handle_client_read(s, client),
                write_callback=lambda s: self._flush_send(client),
                error_callback=lambda s: self._handle_client_error(s, client),
            )

            logger.info(f"New connection from {address}")
            self._send(client, create_info("Welcome to the chat server!"))
        except Exception as e:
            logger.error(f"Error accepting connection: {e}")

    def _handle_client_read(self, sock: socket.socket, client: Client):
        """Read available bytes and feed them to the frame decoder"""
        try:
            data = sock.recv(BUFFER_SIZE)
        except BlockingIOError:
            return
        except Exception as e:
            logger.error(f"Error reading from client: {e}")
            self._disconnect_client(client)
            return

        if not data:
            self._disconnect_client(client)
            return

        client.last_seen = time.monotonic()
        self._feed_client_data(client, data)

    def _handle_client_error(self, sock, client: Client):
        logger.error(f"Error for {client.username or 'unknown'}")
        self._disconnect_client(client)

    def _handle_server_error(self, sock):
        logger.error("Listener socket error")

    def _feed_client_data(self, client: Client, data: bytes):
        try:
            frames = client.decoder.feed(data)
        except ValueError as e:
            self._send(client, create_error(str(e)))
            self._disconnect_client(client)
            return
        for payload in frames:
            self._process_message(client, payload)

    def _disconnect_client(self, client: Client):
        if client.disconnected:
            return
        client.disconnected = True
        logger.info(f"Disconnecting {client.username or 'unknown'}")
        self.paused.pop(client, None)
        self._resume_for(client)

        for room in list(client.rooms):
            members = self.rooms.get(room)
            if members is not None:
                members.discard(client.username)
                if not members:
                    del self.rooms[room]

        try:
            self.multiplexer.unregister(client.socket)
        except Exception:
            pass

        try:
            fd = client.socket.fileno()
        except Exception:
            fd = None
        if fd is not None:
            self.clients.pop(fd, None)
        else:
            for key, value in list(self.clients.items()):
                if value is client:
                    del self.clients[key]

        try:
            client.socket.close()
        except Exception:
            pass

        if client.username:
            if self.clients_by_name.get(client.username) is client:
                del self.clients_by_name[client.username]
            left = Message(
                type=MessageType.USER_LEFT.value,
                from_user=client.username,
                payload={"username": client.username},
            )
            for other in list(self.clients.values()):
                if other.username:
                    self._send(other, left)

    def _reap_idle_clients(self):
        """Drop clients that have not sent anything within CLIENT_TIMEOUT"""
        now = time.monotonic()
        for client in list(self.clients.values()):
            if client in self.paused:
                continue  # throttled, not idle: reads are paused on purpose
            if now - client.last_seen > CLIENT_TIMEOUT:
                logger.info(f"Timing out {client.username or client.address}")
                self._disconnect_client(client)

    # ------------------------------------------------------------------ outbound
    def _send(self, client: Client, message):
        """Queue a message and flush as much as the socket accepts"""
        if client.disconnected:
            return
        data = message.to_bytes() if isinstance(message, Message) else bytes(message)
        client.out_buffer.extend(data)
        if len(client.out_buffer) > MAX_OUT_BUFFER:
            self._disconnect_client(client)
            return
        self._flush_send(client)

    def _flush_send(self, client: Client):
        """Send buffered bytes; enable write-readiness if the socket is full"""
        if client.disconnected:
            return
        try:
            while client.out_buffer:
                sent = client.socket.send(client.out_buffer)
                if sent == 0:
                    self._disconnect_client(client)
                    return
                del client.out_buffer[:sent]
        except BlockingIOError:
            self.multiplexer.set_write(client.socket, True)
        except Exception as e:
            logger.error(f"Send error: {e}")
            self._disconnect_client(client)
        else:
            self.multiplexer.set_write(client.socket, False)
        if self.paused and len(client.out_buffer) <= OUT_RESUME_BUFFER:
            self._resume_for(client)

    def _throttle(self, sender: Client, recipient: Client):
        """Pause reading a sender once its recipient's buffer is backed up"""
        if sender is recipient or sender.disconnected:
            return
        if len(recipient.out_buffer) > OUT_PAUSE_BUFFER and sender not in self.paused:
            self.paused[sender] = recipient
            self.multiplexer.set_read(sender.socket, False)
            logger.debug(f"Throttling {sender.username or sender.address} for {recipient.username}")

    def _resume_for(self, recipient: Client):
        for sender, target in list(self.paused.items()):
            if target is recipient:
                del self.paused[sender]
                if not sender.disconnected:
                    self.multiplexer.set_read(sender.socket, True)

    # ------------------------------------------------------------------ dispatch
    def _process_message(self, client: Client, payload: bytes):
        try:
            message = Message.from_json(payload.decode('utf-8'))
        except Exception as e:
            logger.error(f"Invalid message: {e}")
            self._send(client, create_error(f"Invalid message: {e}"))
            return

        handler = {
            MessageType.LOGIN.value: self._handle_login,
            MessageType.PUBLIC_MSG.value: self._handle_public_message,
            MessageType.PRIVATE_MSG.value: self._handle_private_message,
            MessageType.ROOM_MSG.value: self._handle_room_message,
            MessageType.JOIN_ROOM.value: self._handle_join_room,
            MessageType.LEAVE_ROOM.value: self._handle_leave_room,
            MessageType.USER_LIST.value: lambda c, m: self._send_user_list(c),
            MessageType.HEARTBEAT.value: lambda c, m: None,
            MessageType.FILE_OFFER.value: self._handle_file_offer,
            MessageType.FILE_ACCEPT.value: self._handle_file_relay,
            MessageType.FILE_REJECT.value: self._handle_file_relay,
            MessageType.FILE_CHUNK.value: self._handle_file_relay,
            MessageType.FILE_END.value: self._handle_file_relay,
        }.get(message.type)

        if handler is None:
            self._send(client, create_error(f"Unsupported message type: {message.type}"))
            return

        try:
            handler(client, message)
        except Exception as e:
            logger.error(f"Error handling {message.type}: {e}")
            self._send(client, create_error(str(e)))

    # ------------------------------------------------------------------ auth
    def _handle_login(self, client: Client, message: Message):
        username = str(message.payload.get("username") or message.from_user or "").strip()
        if not USERNAME_RE.fullmatch(username):
            self._send(client, create_error("Username must be 1-32 chars: letters, digits, '_' or '-'"))
            return
        if client.username:
            self._send(client, create_error("Already logged in"))
            return
        if username in self.clients_by_name:
            self._send(client, create_error("Username already taken"))
            return

        client.username = username
        self.clients_by_name[username] = client
        logger.info(f"User logged in: {username}")

        self._send(client, Message(
            type=MessageType.LOGIN_OK.value,
            payload={"username": username},
        ))

        joined = Message(
            type=MessageType.USER_JOINED.value,
            from_user=username,
            payload={"username": username},
        )
        for other in list(self.clients.values()):
            if other.username and other is not client:
                self._send(other, joined)

        self._send(client, create_info(f"Welcome, {username}!"))
        self._send_user_list(client)

    def _require_login(self, client: Client) -> bool:
        if not client.username:
            self._send(client, create_error("Must login first"))
            return False
        return True

    def _valid_text(self, client: Client, text) -> bool:
        if not isinstance(text, str):
            self._send(client, create_error("Message text must be a string"))
            return False
        if len(text) > MAX_TEXT_LEN:
            self._send(client, create_error(f"Message too long (max {MAX_TEXT_LEN} characters)"))
            return False
        return True

    # ------------------------------------------------------------------ chat
    def _handle_public_message(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        text = message.payload.get("text", "")
        if not self._valid_text(client, text):
            return
        cmd, args = parse_command(text)
        if cmd:
            self._handle_command(client, cmd, args)
            return

        msg = Message(
            type=MessageType.PUBLIC_MSG.value,
            from_user=client.username,
            payload={"text": text},
        )
        for other in list(self.clients.values()):
            if other.username and other is not client:
                self._send(other, msg)

    def _handle_room_message(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        room = message.room or client.current_room
        if not room:
            self._send(client, create_error("Join a room first with /join #room"))
            return
        if client.username not in self.rooms.get(room, set()):
            self._send(client, create_error(f"Not a member of #{room}"))
            return
        text = message.payload.get("text", "")
        if not self._valid_text(client, text):
            return

        msg = Message(
            type=MessageType.ROOM_MSG.value,
            from_user=client.username,
            room=room,
            payload={"text": text},
        )
        self._broadcast_room(client, room, msg)

    def _broadcast_room(self, sender: Client, room: str, message: Message):
        members = self.rooms.get(room, set())
        for other in list(self.clients.values()):
            if other.username in members and other is not sender:
                self._send(other, message)

    def _handle_private_message(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        self._deliver_private(client, message.to_user, message.payload.get("text", ""))

    def _deliver_private(self, sender: Client, to_user: str, text: str):
        if not self._valid_text(sender, text):
            return
        recipient = self._find_client(to_user)
        if not recipient:
            self._send(sender, create_error(f"User {to_user} not found"))
            return
        self._send(recipient, Message(
            type=MessageType.PRIVATE_MSG.value,
            from_user=sender.username,
            to_user=to_user,
            payload={"text": text},
        ))
        self._throttle(sender, recipient)

    def _find_client(self, username):
        if not isinstance(username, str):
            return None
        return self.clients_by_name.get(username)

    # ------------------------------------------------------------------ rooms
    def _handle_join_room(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        self._join_room(client, message.room)

    def _handle_leave_room(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        self._leave_room(client, message.room)

    def _join_room(self, client: Client, room: str):
        room = (room or "").lstrip('#').strip()
        if not ROOM_RE.fullmatch(room):
            self._send(client, create_error("Room name must be 1-32 chars: letters, digits, '_' or '-'"))
            return
        if client.current_room and client.current_room != room:
            self._leave_room(client, client.current_room)
        self.rooms.setdefault(room, set()).add(client.username)
        client.rooms.add(room)
        client.current_room = room
        self._send(client, Message(
            type=MessageType.ROOM_JOINED.value,
            from_user=client.username,
            room=room,
            payload={"room": room},
        ))

    def _leave_room(self, client: Client, room: str):
        room = (room or client.current_room or "").lstrip('#').strip()
        if not room:
            return
        members = self.rooms.get(room)
        if members is not None:
            members.discard(client.username)
            if not members:
                del self.rooms[room]
        client.rooms.discard(room)
        if client.current_room == room:
            client.current_room = ""
        self._send(client, Message(
            type=MessageType.ROOM_LEFT.value,
            from_user=client.username,
            room=room,
            payload={"room": room},
        ))

    # ------------------------------------------------------------------ file relay
    def _handle_file_offer(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        filesize = message.payload.get("filesize", 0)
        if not isinstance(filesize, int) or filesize < 0 or filesize > MAX_FILE_SIZE:
            self._send(client, create_error("File exceeds server size limit"))
            return
        self._relay_to(client, message)

    def _handle_file_relay(self, client: Client, message: Message):
        if not self._require_login(client):
            return
        self._relay_to(client, message)

    def _relay_to(self, client: Client, message: Message):
        recipient = self._find_client(message.to_user)
        if not recipient:
            if message.type == MessageType.FILE_CHUNK.value:
                # recipient vanished mid-transfer: tell the sender to stop
                # instead of erroring once per remaining chunk
                self._send(client, Message(
                    type=MessageType.FILE_END.value,
                    from_user=message.to_user,
                    to_user=client.username,
                    payload={"file_id": message.payload.get("file_id", ""), "ok": False},
                ))
            elif message.type != MessageType.FILE_END.value:
                self._send(client, create_error(f"User {message.to_user} not found"))
            return
        self._send(recipient, Message(
            type=message.type,
            from_user=client.username,
            to_user=message.to_user,
            payload=message.payload,
        ))
        self._throttle(client, recipient)

    # ------------------------------------------------------------------ commands
    def _handle_command(self, client: Client, cmd: str, args: list):
        handler = {
            'msg': self._cmd_msg,
            'join': self._cmd_join,
            'leave': self._cmd_leave,
            'create': self._cmd_create,
            'users': self._cmd_users,
            'rooms': self._cmd_rooms,
            'help': self._cmd_help,
        }.get(cmd)
        if handler is None:
            self._send(client, create_error(f"Unknown command: {cmd}"))
            return
        handler(client, args)

    def _cmd_msg(self, client: Client, args: list):
        if len(args) < 2:
            self._send(client, create_error("Usage: /msg @user <message>"))
            return
        self._deliver_private(client, args[0].lstrip('@'), ' '.join(args[1:]))

    def _cmd_join(self, client: Client, args: list):
        if not args:
            self._send(client, create_error("Usage: /join #room"))
            return
        self._join_room(client, args[0])

    def _cmd_leave(self, client: Client, args: list):
        self._leave_room(client, args[0] if args else client.current_room)

    def _cmd_create(self, client: Client, args: list):
        if not args:
            self._send(client, create_error("Usage: /create #room"))
            return
        room = args[0].lstrip('#')
        self._join_room(client, room)

    def _cmd_users(self, client: Client, args: list):
        self._send_user_list(client)

    def _cmd_rooms(self, client: Client, args: list):
        rooms = ', '.join(sorted(self.rooms)) or '(none)'
        self._send(client, create_info(f"Rooms: {rooms}"))

    def _cmd_help(self, client: Client, args: list):
        self._send(client, create_info(COMMAND_HELP))

    def _send_user_list(self, client: Client):
        users = sorted(c.username for c in self.clients.values() if c.username)
        self._send(client, create_info(f"Online: {', '.join(users)}"))


def main():
    parser = argparse.ArgumentParser(description="TCP chat server")
    parser.add_argument("--host", default=BIND_HOST, help=f"bind address (default {BIND_HOST})")
    parser.add_argument("--port", type=int, default=TCP_PORT, help=f"port (default {TCP_PORT})")
    args = parser.parse_args()
    ChatServer(host=args.host, port=args.port).start()


if __name__ == "__main__":
    main()
