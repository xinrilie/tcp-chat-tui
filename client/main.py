"""
Chat Client TUI - Main Entry Point
Textual-based terminal UI for the chat system.
"""

import argparse
import asyncio
import base64
import logging
import os
import re
import socket
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from textual import work
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Footer, Header, Input, RichLog, Static

# Add parent directory to path for imports (same bootstrap as the server)
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.config import (
    BUFFER_SIZE,
    FILE_CHUNK_SIZE,
    FILE_OFFER_TIMEOUT,
    HEARTBEAT_INTERVAL,
    MAX_FILE_SIZE,
    RECONNECT_ATTEMPTS,
    RECONNECT_DELAY,
    TCP_HOST,
    TCP_PORT,
)
from shared.protocol import (
    FrameDecoder,
    Message,
    MessageType,
    create_file_accept,
    create_file_chunk,
    create_file_offer,
    create_heartbeat,
    create_join_room,
    create_login,
    create_public_msg,
    create_room_msg,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('chat_client')

DOWNLOAD_DIR = Path(os.environ.get("CHAT_DOWNLOAD_DIR") or Path.home() / "Downloads" / "Chatapp")
HISTORY_DIR = Path(os.environ.get("CHAT_HISTORY_DIR") or Path.home() / ".chatapp" / "history")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


class LoginScreen(Screen):
    """Login screen for entering username"""

    def compose(self) -> ComposeResult:
        with Container():
            yield Static("Chat Client", id="title")
            yield Input(placeholder="Enter username", id="username_input", password=False)
            yield Static("", id="login_error")

    def on_mount(self) -> None:
        self.query_one("#username_input").focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        username = event.value.strip()
        if not USERNAME_RE.fullmatch(username):
            self.query_one("#login_error", Static).update(
                "Username: 1-32 chars, letters, digits, '_' or '-'"
            )
            return
        self.app.username = username
        self.app.push_screen(ChatScreen())


class FileOfferScreen(ModalScreen[bool]):
    """Ask before writing an incoming file to disk."""

    def __init__(self, from_user: str, filename: str, filesize: int):
        super().__init__()
        self.from_user = from_user
        self.filename = filename
        self.filesize = filesize

    def compose(self) -> ComposeResult:
        with Container(id="offer_dialog"):
            yield Static(
                f"{self.from_user} wants to send {self.filename} ({self.filesize} bytes). Save it?",
                id="offer_text",
            )
            with Horizontal(id="offer_buttons"):
                yield Button("Save", variant="primary", id="accept")
                yield Button("Reject", variant="error", id="reject")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "accept")


class ChatScreen(Screen):
    """Main chat screen"""

    def __init__(self):
        super().__init__()
        self.username = ""
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.logged_in = False
        self.users = set()
        self.current_room = "general"
        self.decoder = FrameDecoder()
        self.send_queue: asyncio.Queue = asyncio.Queue(maxsize=256)
        self.writer_task: Optional[asyncio.Task] = None
        self.last_heartbeat = 0.0
        self.reconnecting = False
        self.outgoing = {}
        self.incoming = {}
        self._history_handle = None
        self._history_room = ""

    def compose(self) -> ComposeResult:
        with Container():
            yield Header()
            with Horizontal():
                with Vertical(id="sidebar"):
                    yield Static("Connected users:", id="user_label")
                    yield RichLog(id="user_log", wrap=False, highlight=False)
                    yield Static("Rooms:", id="rooms_label")
                    yield RichLog(id="room_log", wrap=False, highlight=False)
                with Vertical(id="chat_area"):
                    yield Static(f"Current room: #{self.current_room}", id="room_label")
                    yield RichLog(id="chat_log", auto_scroll=True)
                    yield Input(placeholder="Type message... (Press Enter to send, /help for commands)")
            yield Footer()

    def on_mount(self) -> None:
        self.username = self.app.username
        self.last_heartbeat = time.monotonic()
        if not self.connect_to_server():
            self._schedule_reconnect()
        self.set_interval(0.1, self.check_socket)
        self.set_interval(FILE_OFFER_TIMEOUT / 2, self._sweep_offers)
        self.query_one("Input").focus()

    # ------------------------------------------------------------------ connection
    def connect_to_server(self) -> bool:
        """Open the socket, start the writer, and send the login frame"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((self.app.server_host, self.app.server_port))
            sock.setblocking(False)
        except OSError as e:
            self._log(f"[Connection failed: {e}]")
            return False

        self.socket = sock
        self.connected = True
        self.logged_in = False
        self.decoder = FrameDecoder()
        self._start_writer()
        self._queue(create_login(self.username))
        self._log(f"[Connected to {self.app.server_host}:{self.app.server_port}]")
        return True

    def _start_writer(self):
        if self.writer_task:
            self.writer_task.cancel()
        self.send_queue = asyncio.Queue(maxsize=256)
        self.writer_task = asyncio.create_task(self._writer())

    async def _writer(self):
        loop = asyncio.get_running_loop()
        while self.connected and self.socket:
            data = await self.send_queue.get()
            try:
                await loop.sock_sendall(self.socket, data)
            except (ConnectionResetError, BrokenPipeError, OSError):
                self._handle_disconnect()
                return

    def _queue(self, message: Message):
        """Serialize a control message onto the outbound queue"""
        if not self.connected:
            return
        try:
            self.send_queue.put_nowait(message.to_bytes())
        except asyncio.QueueFull:
            self._log("[Send queue full; message dropped]")

    def _handle_disconnect(self):
        if not self.connected:
            return
        self.connected = False
        self.logged_in = False
        if self.writer_task and self.writer_task is not asyncio.current_task():
            self.writer_task.cancel()
        self.writer_task = None
        try:
            if self.socket:
                self.socket.close()
        except Exception:
            pass
        self.socket = None
        self._close_transfers()
        self._log("[Disconnected from server]")
        self._schedule_reconnect()

    def _schedule_reconnect(self):
        if self.reconnecting:
            return
        self.reconnecting = True
        asyncio.create_task(self._reconnect())

    async def _reconnect(self):
        try:
            for attempt in range(1, RECONNECT_ATTEMPTS + 1):
                await asyncio.sleep(RECONNECT_DELAY)
                self._log(f"[Reconnecting {attempt}/{RECONNECT_ATTEMPTS}...]")
                if self.connect_to_server():
                    return
            self._log("[Reconnect failed]")
        finally:
            self.reconnecting = False

    # ------------------------------------------------------------------ inbound
    @work(exclusive=True)
    async def check_socket(self):
        """Drain everything the socket has; one recv per tick made large files crawl"""
        if not (self.socket and self.connected):
            return
        budget = 1 << 20  # cap per tick so the UI stays responsive
        try:
            while budget > 0:
                data = self.socket.recv(BUFFER_SIZE)
                if not data:
                    self._handle_disconnect()
                    return
                budget -= len(data)
                self._feed_server_data(data)
        except BlockingIOError:
            pass
        except (ConnectionResetError, OSError):
            self._handle_disconnect()
            return
        self._maybe_heartbeat()

    def _feed_server_data(self, data: bytes):
        try:
            frames = self.decoder.feed(data)
        except ValueError as e:
            self._log(f"[Protocol error: {e}]")
            self._handle_disconnect()
            return

        for payload in frames:
            try:
                message = Message.from_json(payload.decode('utf-8'))
            except Exception as e:
                self._log(f"[Parse error: {e}]")
                continue
            self.process_server_message(message)

    def _maybe_heartbeat(self):
        now = time.monotonic()
        if now - self.last_heartbeat >= HEARTBEAT_INTERVAL:
            self.last_heartbeat = now
            self._queue(create_heartbeat())

    def process_server_message(self, message: Message):
        """Handle one decoded message from the server"""
        mtype = message.type

        if mtype == MessageType.LOGIN_OK.value:
            self.logged_in = True
            self.last_heartbeat = time.monotonic()
            self._log(f"[Logged in as {self.username}]")
            if self.current_room:
                self._queue(create_join_room(self.username, self.current_room))
            else:
                self._request_rooms()
        elif mtype == MessageType.INFO.value:
            msg = message.payload.get("message", "")
            self._log(f"[Info: {msg}]")
            if msg.startswith("Online:"):
                users = [u.strip() for u in msg[7:].split(",") if u.strip()]
                self.update_users(users)
            elif msg.startswith("Rooms:"):
                self.update_rooms(msg[6:])
        elif mtype == MessageType.USER_JOINED.value:
            user = message.payload.get("username", "")
            self._update_user_list_cached(user, add=True)
            self._log(f"[User joined: {user}]")
        elif mtype == MessageType.USER_LEFT.value:
            user = message.payload.get("username", "")
            self._update_user_list_cached(user, add=False)
            self._log(f"[User left: {user}]")
        elif mtype == MessageType.PUBLIC_MSG.value:
            self._log_chat(f"{self._stamp(message)}<{message.from_user}> {message.payload.get('text', '')}")
        elif mtype == MessageType.ROOM_MSG.value:
            room = message.room or self.current_room
            self._log_chat(f"{self._stamp(message)}#{room} <{message.from_user}> {message.payload.get('text', '')}")
        elif mtype == MessageType.PRIVATE_MSG.value:
            self._log_chat(f"{self._stamp(message)}[DM from {message.from_user}] {message.payload.get('text', '')}")
        elif mtype == MessageType.ROOM_JOINED.value:
            self.current_room = message.room or message.payload.get("room", "")
            self._update_room_label()
            self._log(f"[Joined room #{self.current_room}]")
            self._request_rooms()
        elif mtype == MessageType.ROOM_LEFT.value:
            room = message.room or message.payload.get("room", "")
            if self.current_room == room:
                self.current_room = ""
            self._update_room_label()
            self._log(f"[Left room #{room}]")
        elif mtype == MessageType.FILE_OFFER.value:
            self._on_file_offer(message)
        elif mtype == MessageType.FILE_ACCEPT.value:
            self._on_file_accept(message)
        elif mtype == MessageType.FILE_REJECT.value:
            file_id = message.payload.get("file_id", "")
            transfer = self.outgoing.get(file_id)
            if transfer and message.from_user == transfer["to"]:
                self.outgoing.pop(file_id)
                self._log(f"[{message.from_user} rejected the file]")
        elif mtype == MessageType.FILE_CHUNK.value:
            self._on_file_chunk(message)
        elif mtype == MessageType.FILE_END.value:
            file_id = message.payload.get("file_id", "")
            if file_id in self.outgoing:
                # our send was stopped (recipient left / server abort)
                self.outgoing.pop(file_id, None)
                self._log(f"[File send aborted: {message.from_user} is gone]")
            elif message.payload.get("ok", True):
                self._finish_incoming(file_id)
            else:
                self._finish_incoming(file_id, error="sender aborted")
        elif mtype == MessageType.ERROR.value:
            self._log(f"[Error: {message.payload.get('message', '')}]")

    # ------------------------------------------------------------------ outbound input
    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if not text:
            return

        if text.startswith('/file '):
            self._start_file_send(text)
        elif text.startswith('/msg '):
            self._queue(create_public_msg(self.username, text))
            parts = text.split(maxsplit=2)
            if len(parts) == 3:
                to_user = parts[1].lstrip('@')
                self._log_chat(f"{self._now_stamp()}[DM to {to_user}] {parts[2]}")
        elif text == '/quit':
            self.app.exit()
        elif text == '/history':
            self._show_history()
        elif text.startswith('/'):
            self._queue(create_public_msg(self.username, text))
        else:
            if self.current_room:
                self._queue(create_room_msg(self.username, self.current_room, text))
                self._log_chat(f"{self._now_stamp()}#{self.current_room} <{self.username}> {text}")
            else:
                self._queue(create_public_msg(self.username, text))
                self._log_chat(f"{self._now_stamp()}<{self.username}> {text}")

        event.input.value = ""

    # ------------------------------------------------------------------ file transfer
    def _start_file_send(self, text: str):
        parts = text.split(maxsplit=2)
        if len(parts) < 3:
            self._log("[Usage: /file @user <path>]")
            return

        to_user = parts[1].lstrip('@')
        path = Path(parts[2]).expanduser()
        if not path.is_file():
            self._log(f"[File not found: {path}]")
            return

        size = path.stat().st_size
        if size > MAX_FILE_SIZE:
            self._log("[File exceeds the 50 MB limit]")
            return

        file_id = uuid.uuid4().hex[:8]
        self.outgoing[file_id] = {"path": path, "to": to_user, "size": size, "at": time.monotonic()}
        self._queue(create_file_offer(self.username, to_user, path.name, size, file_id))
        self._log(f"[Offering {path.name} ({size} bytes) to {to_user}]")

    def _on_file_accept(self, message: Message):
        file_id = message.payload.get("file_id", "")
        transfer = self.outgoing.get(file_id)
        if not transfer or message.from_user != transfer["to"]:
            return
        transfer["sending"] = True
        asyncio.create_task(self._send_file(transfer, file_id, message.from_user))

    async def _send_file(self, transfer, file_id: str, to_user: str):
        sent = 0
        index = 0
        error = None
        aborted = False
        try:
            with open(transfer["path"], "rb") as handle:
                while sent < transfer["size"]:
                    if file_id not in self.outgoing:
                        aborted = True  # server signalled recipient is gone
                        break
                    chunk = handle.read(FILE_CHUNK_SIZE)
                    if not chunk:
                        break
                    sent += len(chunk)
                    is_last = sent >= transfer["size"]
                    await self.send_queue.put(
                        create_file_chunk(
                            self.username, to_user, file_id, index, chunk, is_last
                        ).to_bytes()
                    )
                    index += 1
            if not aborted and sent < transfer["size"]:
                error = "file changed during transfer"
        except Exception as e:
            error = str(e)
        self.outgoing.pop(file_id, None)
        if aborted:
            return
        if error:
            self._queue(Message(
                type=MessageType.FILE_END.value,
                from_user=self.username,
                to_user=to_user,
                payload={"file_id": file_id, "ok": False},
            ))
            self._log(f"[File send failed: {error}]")
        else:
            if transfer["size"] == 0:
                self._queue(Message(
                    type=MessageType.FILE_END.value,
                    from_user=self.username,
                    to_user=to_user,
                    payload={"file_id": file_id, "ok": True},
                ))
            self._log(f"[Sent {transfer['path'].name} to {to_user}]")

    def _on_file_offer(self, message: Message):
        payload = message.payload
        file_id = str(payload.get("file_id", ""))
        filename = Path(str(payload.get("filename", ""))).name
        filesize = payload.get("filesize", 0)

        if not file_id or not filename or not isinstance(filesize, int) or filesize < 0 or filesize > MAX_FILE_SIZE:
            self._queue(create_file_accept(self.username, message.from_user, file_id, accept=False))
            self._log("[Rejected invalid file offer]")
            return

        self.app.push_screen(
            FileOfferScreen(message.from_user, filename, filesize),
            lambda save: self._resolve_file_offer(
                message.from_user, filename, filesize, file_id, save
            ),
        )

    def _resolve_file_offer(self, from_user: str, filename: str, filesize: int, file_id: str, save: bool):
        if not save:
            self._queue(create_file_accept(self.username, from_user, file_id, accept=False))
            self._log(f"[Rejected {filename} from {from_user}]")
            return

        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        dest = DOWNLOAD_DIR / filename
        if dest.exists():
            dest = DOWNLOAD_DIR / f"{dest.stem}-{file_id}{dest.suffix}"
        part = dest.with_name(dest.name + ".part")

        try:
            handle = open(part, "wb")
        except OSError as e:
            self._queue(create_file_accept(self.username, from_user, file_id, accept=False))
            self._log(f"[Cannot save file: {e}]")
            return

        self.incoming[file_id] = {"file": handle, "path": dest, "part": part, "remaining": filesize}
        self._queue(create_file_accept(self.username, from_user, file_id, accept=True))
        self._log(f"[Receiving {filename} ({filesize} bytes) from {from_user}]")

    def _on_file_chunk(self, message: Message):
        file_id = message.payload.get("file_id", "")
        transfer = self.incoming.get(file_id)
        if not transfer:
            return
        try:
            chunk = base64.b64decode(message.payload.get("data", ""), validate=True)
        except ValueError:
            self._finish_incoming(file_id, error="corrupt chunk")
            return

        if len(chunk) > transfer["remaining"]:
            self._finish_incoming(file_id, error="file larger than declared")
            return

        transfer["file"].write(chunk)
        transfer["remaining"] -= len(chunk)
        if transfer["remaining"] == 0:
            self._finish_incoming(file_id)
        elif message.payload.get("is_last"):
            self._finish_incoming(file_id, error="file smaller than declared")

    def _finish_incoming(self, file_id: str, error: Optional[str] = None):
        transfer = self.incoming.pop(file_id, None)
        if not transfer:
            return
        try:
            transfer["file"].close()
        except Exception:
            pass
        if error:
            self._log(f"[File receive failed: {error}]")
            try:
                transfer["part"].unlink()
            except OSError:
                pass
        else:
            try:
                transfer["part"].replace(transfer["path"])
            except OSError as e:
                self._log(f"[File receive failed: {e}]")
                return
            self._log(f"[Saved {transfer['path']}]")

    def _close_transfers(self):
        for file_id in list(self.incoming):
            self._finish_incoming(file_id, error="disconnected")
        self.outgoing.clear()

    def _sweep_offers(self):
        cutoff = time.monotonic() - FILE_OFFER_TIMEOUT
        for file_id in list(self.outgoing):
            info = self.outgoing[file_id]
            if info.get("sending"):
                continue  # active send, not a pending offer
            if info.get("at", time.monotonic()) < cutoff:
                self.outgoing.pop(file_id, None)

    # ------------------------------------------------------------------ ui helpers
    def update_users(self, users):
        """Update user list sidebar"""
        self.users = set(users)
        log = self.query_one("#user_log", RichLog)
        log.clear()
        for user in sorted(self.users):
            log.write(f"  {user}")

    def update_rooms(self, rooms_text: str):
        """Update the room list sidebar from the server's INFO reply"""
        rooms = [r.strip() for r in rooms_text.split(",") if r.strip() and r.strip() != "(none)"]
        log = self.query_one("#room_log", RichLog)
        log.clear()
        for room in sorted(rooms):
            marker = "> " if room == self.current_room else "  "
            log.write(f"{marker}#{room}")

    def _request_rooms(self):
        self._queue(create_public_msg(self.username, "/rooms"))

    def _update_user_list_cached(self, username: str, add: bool = True):
        if add:
            self.users.add(username)
        else:
            self.users.discard(username)
        self.update_users(self.users)

    def _update_room_label(self):
        label = f"Current room: #{self.current_room}" if self.current_room else "Current room: (none)"
        self.query_one("#room_label", Static).update(label)

    def _log(self, text: str):
        try:
            self.query_one("#chat_log", RichLog).write(text)
        except Exception:
            pass

    def _log_chat(self, text: str):
        """Show a chat line and append it to the history file for the active room."""
        self._log(text)
        room = self.current_room or "public"
        if not self._history_handle or self._history_room != room:
            self._close_history()
            try:
                HISTORY_DIR.mkdir(parents=True, exist_ok=True)
                self._history_handle = open(HISTORY_DIR / f"{room}.txt", "a", encoding="utf-8")
                self._history_room = room
            except OSError:
                return
        try:
            self._history_handle.write(text + "\n")
            self._history_handle.flush()
        except OSError:
            self._close_history()

    def _close_history(self):
        if self._history_handle:
            try:
                self._history_handle.close()
            except OSError:
                pass
        self._history_handle = None
        self._history_room = ""

    def _show_history(self):
        room = self.current_room or "public"
        try:
            with open(HISTORY_DIR / f"{room}.txt", "r", encoding="utf-8") as handle:
                lines = handle.readlines()[-20:]
        except OSError:
            self._log(f"[No history for #{room}]")
            return
        self._log(f"[History #{room}]")
        for line in lines:
            self._log(line.rstrip())

    def _stamp(self, message) -> str:
        """Local HH:MM from the frame timestamp (server stamps relays in UTC)."""
        try:
            local = datetime.fromisoformat(message.timestamp.replace("Z", "+00:00")).astimezone()
        except (AttributeError, ValueError):
            return ""
        return f"[{local:%H:%M}] "

    def _now_stamp(self) -> str:
        return f"[{datetime.now():%H:%M}] "

    def on_unmount(self) -> None:
        if self.writer_task:
            self.writer_task.cancel()
        self._close_transfers()
        self._close_history()
        if self.socket:
            try:
                self.socket.close()
            except Exception:
                pass


class ChatClient(App):
    """Main chat client app"""

    CSS = """
    Container {
        height: 100%;
        width: 100%;
    }

    #sidebar {
        width: 25%;
        height: 100%;
        border: solid green;
    }

    FileOfferScreen {
        align: center middle;
    }

    #offer_dialog {
        width: 60;
        height: auto;
        border: solid $accent;
        padding: 1 2;
        background: $surface;
    }

    #offer_text {
        height: auto;
    }

    #offer_buttons {
        height: auto;
    }

    #login_error {
        color: $error;
    }

    #chat_area {
        width: 75%;
        height: 100%;
        border: solid blue;
    }

    #user_label, #rooms_label {
        height: 1;
    }

    #user_log {
        height: 1fr;
        width: 100%;
    }

    #room_log {
        height: 1fr;
        width: 100%;
    }

    #chat_log {
        height: 80%;
        width: 100%;
    }

    Input {
        height: 10%;
        width: 100%;
    }
    """

    def __init__(self, host: str = TCP_HOST, port: int = TCP_PORT):
        super().__init__()
        self.username = ""
        self.server_host = host
        self.server_port = port

    def compose(self) -> ComposeResult:
        yield Header()
        yield Footer()

    def on_mount(self) -> None:
        self.push_screen(LoginScreen())


def main():
    parser = argparse.ArgumentParser(description="TCP chat client (Textual TUI)")
    parser.add_argument("--host", default=TCP_HOST, help=f"server address (default {TCP_HOST})")
    parser.add_argument("--port", type=int, default=TCP_PORT, help=f"server port (default {TCP_PORT})")
    args = parser.parse_args()
    ChatClient(host=args.host, port=args.port).run()


if __name__ == "__main__":
    main()
