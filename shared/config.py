"""
Shared Configuration for Chat System
"""

import os
from pathlib import Path

# Network Configuration
TCP_HOST = "127.0.0.1"  # default connect target for the client
BIND_HOST = "0.0.0.0"  # server listens on every interface so LAN clients can connect
TCP_PORT = 8888
UDP_PORT = 8889
FILE_PORT = 8890

# Server Configuration
MAX_CLIENTS = 1000
BUFFER_SIZE = 4096
MAX_MESSAGE_SIZE = 1024 * 1024  # hard cap for a single framed message (bytes)
HEARTBEAT_INTERVAL = 30  # seconds
CLIENT_TIMEOUT = 90  # seconds
USE_EPOLL = hasattr(__import__('select'), 'epoll')  # Linux: True, Windows: False
SELECT_MAX_CLIENTS = 500  # select() is capped at FD_SETSIZE (512) sockets

# File Transfer Configuration
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
FILE_CHUNK_SIZE = 8192  # 8 KB per chunk
FILE_TRANSFER_TIMEOUT = 300  # 5 minutes

# Client Configuration
RECONNECT_ATTEMPTS = 3
RECONNECT_DELAY = 5  # seconds
MESSAGE_HISTORY_LIMIT = 1000  # per tab

# Paths
BASE_DIR = Path(__file__).parent.parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

SERVER_LOG_FILE = LOG_DIR / "server.log"
CLIENT_LOG_DIR = Path.home() / ".chatapp" / "logs"
CLIENT_LOG_DIR.mkdir(parents=True, exist_ok=True)

# UI Configuration (Textual/TUI)
THEME = "dark"  # "dark" or "light"
SHOW_TIMESTAMPS = True
SHOW_USER_COLORS = True
NOTIFICATION_SOUND = False

# Default Rooms
DEFAULT_ROOMS = ["general", "random", "help"]

# User Status
USER_STATUS_ONLINE = "online"
USER_STATUS_AWAY = "away"
USER_STATUS_BUSY = "busy"
USER_STATUS_OFFLINE = "offline"