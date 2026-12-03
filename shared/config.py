"""
Shared Configuration for Chat System
"""

# Network Configuration
TCP_HOST = "127.0.0.1"  # default connect target for the client
BIND_HOST = "0.0.0.0"  # server listens on every interface so LAN clients can connect
TCP_PORT = 8888

# Server Configuration
MAX_CLIENTS = 1000
BUFFER_SIZE = 4096
MAX_MESSAGE_SIZE = 1024 * 1024  # hard cap for a single framed message (bytes)
MAX_OUT_BUFFER = 4 * 1024 * 1024  # hard cap, must exceed MAX_MESSAGE_SIZE; last-resort disconnect
OUT_PAUSE_BUFFER = 256 * 1024  # stop reading a sender once the recipient's buffer passes this
OUT_RESUME_BUFFER = 64 * 1024  # start reading again once it drains below this
HEARTBEAT_INTERVAL = 30  # seconds
CLIENT_TIMEOUT = 90  # seconds
USE_EPOLL = hasattr(__import__('select'), 'epoll')  # Linux: True, Windows: False
SELECT_MAX_CLIENTS = 500  # select() is capped at FD_SETSIZE (512) sockets

# File Transfer Configuration
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
FILE_CHUNK_SIZE = 8192  # 8 KB per chunk

# Client Configuration
RECONNECT_ATTEMPTS = 3
RECONNECT_DELAY = 5  # seconds
FILE_OFFER_TIMEOUT = 120  # seconds before an unanswered file offer is dropped
