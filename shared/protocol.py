"""
Shared Protocol Definition for Chat System
Used by both server and client for message serialization/deserialization.
"""

import base64
import json
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from enum import Enum

from shared.config import MAX_MESSAGE_SIZE


class MessageType(Enum):
    # Authentication
    LOGIN = "login"
    LOGIN_OK = "login_ok"
    LOGIN_FAIL = "login_fail"
    LOGOUT = "logout"
    
    # Chat Messages
    PUBLIC_MSG = "public_msg"
    PRIVATE_MSG = "private_msg"
    ROOM_MSG = "room_msg"
    ACTION_MSG = "action_msg"
    
    # Room Management
    JOIN_ROOM = "join_room"
    LEAVE_ROOM = "leave_room"
    CREATE_ROOM = "create_room"
    ROOM_LIST = "room_list"
    ROOM_CREATED = "room_created"
    ROOM_JOINED = "room_joined"
    ROOM_LEFT = "room_left"
    
    # User Management
    USER_LIST = "user_list"
    USER_JOINED = "user_joined"
    USER_LEFT = "user_left"
    USER_STATUS = "user_status"
    
    # File Transfer
    FILE_OFFER = "file_offer"
    FILE_ACCEPT = "file_accept"
    FILE_REJECT = "file_reject"
    FILE_CHUNK = "file_chunk"
    FILE_END = "file_end"
    FILE_PROGRESS = "file_progress"
    
    # System
    HEARTBEAT = "heartbeat"
    ERROR = "error"
    INFO = "info"
    HISTORY = "history"


@dataclass
class Message:
    """Base message structure"""
    type: str
    from_user: str = ""
    to_user: str = ""
    room: str = ""
    payload: Dict[str, Any] = None
    timestamp: str = ""
    msg_id: str = ""
    
    def __post_init__(self):
        if isinstance(self.type, MessageType):
            self.type = self.type.value
        if self.payload is None:
            self.payload = {}
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        if not self.msg_id:
            self.msg_id = str(uuid.uuid4())[:8]

    def to_json(self) -> str:
        """Serialize to JSON string"""
        return json.dumps(asdict(self), separators=(',', ':'))

    @classmethod
    def from_json(cls, json_str: str) -> 'Message':
        """Deserialize and validate a JSON message"""
        data = json.loads(json_str)
        if not isinstance(data, dict):
            raise ValueError("message must be a JSON object")
        unknown = set(data) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown message fields: {sorted(unknown)}")
        if not isinstance(data.get("type"), str):
            raise ValueError("message type must be a string")
        payload = data.get("payload")
        if payload is None:
            payload = {}
        if not isinstance(payload, dict):
            raise ValueError("message payload must be an object")
        data["payload"] = payload
        return cls(**data)
    
    def to_bytes(self) -> bytes:
        """Serialize to bytes with length prefix (4 bytes big-endian)"""
        json_bytes = self.to_json().encode('utf-8')
        length = len(json_bytes)
        return length.to_bytes(4, 'big') + json_bytes


class FrameDecoder:
    """Incremental decoder for the 4-byte length-prefixed message stream.

    TCP delivers arbitrary byte boundaries, so callers must feed every
    ``recv()`` result here instead of assuming one read == one message.
    """

    def __init__(self, max_size: int = MAX_MESSAGE_SIZE):
        self._buffer = bytearray()
        self._max_size = max_size

    def feed(self, data: bytes) -> list[bytes]:
        """Append bytes and return every complete message payload."""
        self._buffer.extend(data)
        payloads = []
        while len(self._buffer) >= 4:
            length = int.from_bytes(self._buffer[:4], 'big')
            if length > self._max_size:
                self._buffer.clear()
                raise ValueError(f"frame exceeds {self._max_size} bytes")
            if len(self._buffer) < 4 + length:
                break
            payloads.append(bytes(self._buffer[4:4 + length]))
            del self._buffer[:4 + length]
        return payloads

    def reset(self):
        self._buffer.clear()


# Convenience factory functions
def create_login(username: str) -> Message:
    return Message(type=MessageType.LOGIN.value, from_user=username, payload={"username": username})


def create_public_msg(from_user: str, text: str) -> Message:
    return Message(type=MessageType.PUBLIC_MSG.value, from_user=from_user, payload={"text": text})


def create_private_msg(from_user: str, to_user: str, text: str) -> Message:
    return Message(type=MessageType.PRIVATE_MSG.value, from_user=from_user, to_user=to_user, payload={"text": text})


def create_room_msg(from_user: str, room: str, text: str) -> Message:
    return Message(type=MessageType.ROOM_MSG.value, from_user=from_user, room=room, payload={"text": text})


def create_action_msg(from_user: str, room: str, action: str) -> Message:
    return Message(type=MessageType.ACTION_MSG.value, from_user=from_user, room=room, payload={"action": action})


def create_join_room(username: str, room: str) -> Message:
    return Message(type=MessageType.JOIN_ROOM.value, from_user=username, room=room)


def create_leave_room(username: str, room: str) -> Message:
    return Message(type=MessageType.LEAVE_ROOM.value, from_user=username, room=room)


def create_file_offer(from_user: str, to_user: str, filename: str, filesize: int, file_id: str) -> Message:
    return Message(
        type=MessageType.FILE_OFFER.value,
        from_user=from_user,
        to_user=to_user,
        payload={"filename": filename, "filesize": filesize, "file_id": file_id}
    )


def create_file_accept(from_user: str, to_user: str, file_id: str, accept: bool = True) -> Message:
    msg_type = MessageType.FILE_ACCEPT.value if accept else MessageType.FILE_REJECT.value
    return Message(type=msg_type, from_user=from_user, to_user=to_user, payload={"file_id": file_id})


def create_file_chunk(from_user: str, to_user: str, file_id: str, chunk_index: int, data: bytes, is_last: bool = False) -> Message:
    return Message(
        type=MessageType.FILE_CHUNK.value,
        from_user=from_user,
        to_user=to_user,
        payload={
            "file_id": file_id,
            "chunk_index": chunk_index,
            "data": base64.b64encode(data).decode('ascii'),
            "is_last": is_last
        }
    )


def create_error(message: str, code: int = 0) -> Message:
    return Message(type=MessageType.ERROR.value, payload={"message": message, "code": code})


def create_info(message: str) -> Message:
    return Message(type=MessageType.INFO.value, payload={"message": message})


def create_heartbeat() -> Message:
    return Message(type=MessageType.HEARTBEAT.value)


# Message parsing utilities
def parse_command(text: str) -> tuple[str, list[str]]:
    """Parse command string like '/msg @user hello' -> ('msg', ['@user', 'hello'])"""
    if not text.startswith('/'):
        return '', []
    parts = text[1:].split()
    return parts[0].lower(), parts[1:]


COMMAND_HELP = """
Available Commands:
  /msg @user <message>     - Send private message
  /reply <message>         - Reply to last DM
  /join #room              - Join a room
  /leave                   - Leave current room
  /create #room            - Create a new room
  /users                   - List online users
  /rooms                   - List available rooms
  /file @user <path>       - Send file to user
  /history                 - Show recent history for current room
  /clear                   - Clear chat history
  /help                    - Show this help
  /quit                    - Disconnect and exit
"""