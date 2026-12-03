"""
Server-side Client state.
"""

import socket
import time
from dataclasses import dataclass, field
from typing import Set, Tuple

from shared.protocol import FrameDecoder


@dataclass(eq=False)  # identity semantics; Clients are used as dict keys (throttle map)
class Client:
    """Everything the server tracks for one connected socket."""

    socket: socket.socket
    address: Tuple[str, int]
    username: str = ""
    rooms: Set[str] = field(default_factory=set)
    current_room: str = ""
    decoder: FrameDecoder = field(default_factory=FrameDecoder)
    out_buffer: bytearray = field(default_factory=bytearray)
    last_seen: float = field(default_factory=time.monotonic)
    disconnected: bool = False
