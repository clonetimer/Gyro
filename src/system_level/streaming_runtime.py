from __future__ import annotations

from enum import Enum
from typing import Dict, Iterator, Optional, Protocol, Any


class SessionState(str, Enum):
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class ChunkSession(Protocol):
    processed_samples: int

    def iter_chunks(self) -> Iterator[Dict[str, Any]]:
        ...

    def finalize(self) -> Dict[str, Any]:
        ...


class StreamingSessionRunner:
    """Cooperative chunk-boundary lifecycle controller.

    pause() takes effect between chunks; it does not interrupt a chunk already
    being processed. resume() continues the same generator and therefore
    preserves in-memory component states. cancel() closes the generator at the
    next caller boundary. This is an in-process checkpoint only, not a durable
    serialized checkpoint or a hard real-time scheduler.
    """

    def __init__(self, session: ChunkSession):
        self.session = session
        self.state = SessionState.READY
        self._iterator: Optional[Iterator[Dict[str, Any]]] = None
        self.last_chunk: Optional[Dict[str, Any]] = None
        self.result: Optional[Dict[str, Any]] = None
        self.error: Optional[str] = None
        self.chunks_emitted = 0

    def start(self) -> None:
        if self.state != SessionState.READY:
            raise RuntimeError(f"不能从 {self.state.value} 状态启动")
        self._iterator = iter(self.session.iter_chunks())
        self.state = SessionState.RUNNING

    def step(self) -> Optional[Dict[str, Any]]:
        if self.state == SessionState.READY:
            self.start()
        if self.state != SessionState.RUNNING:
            return None
        assert self._iterator is not None
        try:
            chunk = next(self._iterator)
            self.last_chunk = chunk
            self.chunks_emitted += 1
            return chunk
        except StopIteration:
            self.result = self.session.finalize()
            self.state = SessionState.COMPLETED
            self._iterator = None
            return None
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self.state = SessionState.FAILED
            self._close_iterator()
            raise

    def pause(self) -> bool:
        if self.state != SessionState.RUNNING:
            return False
        self.state = SessionState.PAUSED
        return True

    def resume(self) -> bool:
        if self.state != SessionState.PAUSED:
            return False
        self.state = SessionState.RUNNING
        return True

    def cancel(self) -> bool:
        if self.state not in {SessionState.READY, SessionState.RUNNING, SessionState.PAUSED}:
            return False
        self._close_iterator()
        self.state = SessionState.CANCELLED
        return True

    def _close_iterator(self) -> None:
        if self._iterator is not None:
            close = getattr(self._iterator, "close", None)
            if callable(close):
                close()
            self._iterator = None

    def snapshot(self) -> Dict[str, Any]:
        return {
            "state": self.state.value,
            "processed_samples": int(getattr(self.session, "processed_samples", 0)),
            "chunks_emitted": self.chunks_emitted,
            "error": self.error,
            "checkpoint_kind": "in_process_generator_state",
            "durable_checkpoint": False,
        }
