"""
I/O Multiplexing Wrapper - Materi 7: select.select & select.epoll
Cross-platform async I/O for handling multiple connections.

Read and write interests are tracked separately so callers can enable
write-readiness only while a socket has buffered output (non-blocking sends).
"""

import logging
import select
import socket
from typing import Callable, Dict, List

from shared.config import USE_EPOLL

logger = logging.getLogger(__name__)


class IOMultiplexer:
    """
    Wrapper for select.select (cross-platform) and select.epoll (Linux).
    Provides unified interface for monitoring multiple sockets.
    """

    def __init__(self):
        self.use_epoll = USE_EPOLL and hasattr(select, 'epoll')
        self._selector = select.epoll() if self.use_epoll else None
        self._read_fds: Dict[int, socket.socket] = {}
        self._write_fds: Dict[int, socket.socket] = {}
        self._read_paused: set = set()
        self._callbacks: Dict[int, Dict[str, Callable]] = {}

        logger.info("Using epoll (Linux)" if self.use_epoll else "Using select (cross-platform)")

    def _update_interest(self, fd: int):
        if not self.use_epoll:
            return
        events = select.EPOLLERR | select.EPOLLHUP
        events |= getattr(select, 'EPOLLRDHUP', 0)
        if fd not in self._read_paused:
            events |= select.EPOLLIN
        if fd in self._write_fds:
            events |= select.EPOLLOUT
        try:
            self._selector.modify(fd, events)
        except (OSError, KeyError):
            try:
                self._selector.register(fd, events)
            except (OSError, KeyError):
                pass

    def register(self, sock: socket.socket, read_callback: Callable = None,
                 write_callback: Callable = None, error_callback: Callable = None):
        """Register a socket for monitoring"""
        fd = sock.fileno()
        self._read_fds[fd] = sock

        callbacks = {}
        if read_callback:
            callbacks['read'] = read_callback
        if write_callback:
            self._write_fds[fd] = sock
            callbacks['write'] = write_callback
        if error_callback:
            callbacks['error'] = error_callback
        self._callbacks[fd] = callbacks

        self._update_interest(fd)

    def unregister(self, sock: socket.socket):
        """Unregister a socket"""
        try:
            fd = sock.fileno()
        except Exception:
            return
        self._read_fds.pop(fd, None)
        self._write_fds.pop(fd, None)
        self._read_paused.discard(fd)
        self._callbacks.pop(fd, None)

        if self.use_epoll:
            try:
                self._selector.unregister(fd)
            except (OSError, KeyError):
                pass

    def set_write(self, sock: socket.socket, interested: bool):
        """Enable or disable write-readiness notifications for a socket"""
        try:
            fd = sock.fileno()
        except Exception:
            return
        if interested:
            self._write_fds[fd] = sock
        else:
            self._write_fds.pop(fd, None)
        self._update_interest(fd)

    def set_read(self, sock: socket.socket, interested: bool):
        """Pause or resume read-readiness for a socket (backpressure on a slow peer)"""
        try:
            fd = sock.fileno()
        except Exception:
            return
        if interested:
            self._read_paused.discard(fd)
        else:
            self._read_paused.add(fd)
        self._update_interest(fd)

    def poll(self, timeout: float = 1.0) -> List[tuple]:
        """Poll for events. Returns list of (fd, event_type)"""
        events: List[tuple] = []

        if self.use_epoll:
            try:
                for fd, mask in self._selector.poll(timeout):
                    if mask & (select.EPOLLIN | select.EPOLLPRI):
                        events.append((fd, 'read'))
                    if mask & select.EPOLLOUT:
                        events.append((fd, 'write'))
                    if mask & (select.EPOLLERR | select.EPOLLHUP | getattr(select, 'EPOLLRDHUP', 0)):
                        events.append((fd, 'error'))
            except (OSError, ValueError) as e:
                logger.debug(f"Epoll error: {e}")
        else:
            read_list = [fd for fd in self._read_fds if fd not in self._read_paused]
            write_list = list(self._write_fds)
            try:
                readable, writable, exceptional = select.select(
                    read_list, write_list, list(self._read_fds), timeout
                )
                for fd in readable:
                    events.append((fd, 'read'))
                for fd in writable:
                    events.append((fd, 'write'))
                for fd in exceptional:
                    events.append((fd, 'error'))
            except (OSError, ValueError) as e:
                logger.debug(f"Select error: {e}")

        return events

    def handle_events(self, timeout: float = 1.0):
        """Poll and dispatch all ready events"""
        for fd, event_type in self.poll(timeout):
            sock = self._read_fds.get(fd) or self._write_fds.get(fd)
            if sock is None:
                continue

            callbacks = self._callbacks.get(fd, {})
            callback = callbacks.get(event_type)
            if callback is None:
                continue

            try:
                callback(sock)
            except Exception as e:
                logger.error(f"Callback error for fd {fd}: {e}")
                error_cb = callbacks.get('error')
                if error_cb:
                    try:
                        error_cb(sock)
                    except Exception:
                        pass

    def close(self):
        """Close the multiplexer"""
        if self.use_epoll and self._selector:
            try:
                self._selector.close()
            except Exception:
                pass
        self._selector = None
        self._read_fds.clear()
        self._write_fds.clear()
        self._read_paused.clear()
        self._callbacks.clear()

    @property
    def registered_count(self) -> int:
        return len(self._read_fds)
