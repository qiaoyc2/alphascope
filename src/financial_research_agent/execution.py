"""Optional cooperative controls for an externally managed research run."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Event, Lock, Thread


class ResearchCancelled(Exception):
    """The run is no longer allowed to start provider work."""


class RunControl:
    def __init__(self) -> None:
        self.cancelled = Event()
        self._lock = Lock()
        self._workers: list[Thread] = []

    def check(self) -> None:
        if self.cancelled.is_set():
            raise ResearchCancelled

    def start(self, worker: Thread) -> None:
        with self._lock:
            self.check()
            worker.start()
            self._workers.append(worker)

    @property
    def operation_in_flight(self) -> bool:
        with self._lock:
            return any(worker.is_alive() for worker in self._workers)

    def drain(self) -> None:
        # The synchronous runner has stopped dispatching when its owner calls this.
        with self._lock:
            workers = list(self._workers)
        for worker in workers:
            worker.join()
        with self._lock:
            self._workers.clear()


_control: ContextVar[RunControl | None] = ContextVar("research_control", default=None)


@contextmanager
def provider_control(control: RunControl | None) -> Iterator[None]:
    token = _control.set(control)
    try:
        check_provider_cancellation()
        yield
    finally:
        _control.reset(token)


def check_provider_cancellation() -> None:
    control = _control.get()
    if control is not None:
        control.check()
