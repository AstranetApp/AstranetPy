# pylint: disable=invalid-name
"""
Typing / Recording context managers.

``Typing`` really shows the "typing…" status: bots have no WebSocket, so while
the ``with`` block is open a daemon thread posts to
``/x{comId}/s/chat/thread/{chatId}/typing`` (the HTTP twin of the WS frames
``t=310``/``311``) every few seconds, and the block's exit sends the stop. A
server without that route answers 4xx/5xx — the first failure silences the
indicator and the block runs as before, so ported AminoLightPy code
(``with sub.typing(chatId): ...``) never breaks because of it.

``Recording`` stays a no-op: there is no HTTP route for the voice-recording
status.
"""

import logging
import threading

log = logging.getLogger(__name__)


class Typing:
    "\"Typing…\" status for the chat while the ``with`` block runs."

    INTERVAL = 3.0

    def __init__(self, context, chatId: str, comId: int = None) -> None:
        self.chatId = chatId
        self.context = context
        self.comId = 0 if not comId else comId
        self._stop = threading.Event()
        self._thread = None
        self._failed = False

    def _send(self, typing: bool) -> None:
        if self._failed or not self.comId:
            return
        try:
            self.context.session.post(f"/x{self.comId}/s/chat/thread/{self.chatId}/typing",
                                      json={"typing": typing})
        except Exception as exc:
            self._failed = True
            log.debug("Статус «печатает» недоступен (чат %s): %s", self.chatId, exc)

    def _keepalive(self) -> None:
        while not self._stop.wait(self.INTERVAL):
            self._send(True)

    def __enter__(self):
        self._send(True)
        if not self._failed:
            self._thread = threading.Thread(target=self._keepalive, name="typing", daemon=True)
            self._thread.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1)
        self._send(False)
        return False


class Recording:
    "No-op recording indicator (Amino parity)."

    def __init__(self, context, chatId: str, comId: int = None) -> None:
        self.chatId = chatId
        self.context = context
        self.comId = 0 if not comId else comId

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False
