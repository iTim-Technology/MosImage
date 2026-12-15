"""Unloads the image models once the engine has had no GPU work for a while.

An engine that keeps running, for example one that other machines use, otherwise
holds tens of gigabytes for as long as it runs. The next edit loads the models
again, which adds the load time to that edit.
"""

from __future__ import annotations

import logging
from threading import Event, Thread
from typing import Callable, Protocol

logger = logging.getLogger("uvicorn.error")

CHECK_INTERVAL = 30.0


class GpuLane(Protocol):
    def gpu_idle_seconds(self) -> float | None: ...

    def run_gpu(self, fn: Callable[[], object]) -> object: ...


class IdleUnloader:
    def __init__(self, lane: GpuLane, any_loaded: Callable[[], bool], unload: Callable[[], None],
                 idle_seconds: float, interval: float = CHECK_INTERVAL) -> None:
        self._lane = lane
        self._any_loaded = any_loaded
        self._unload = unload
        self._idle_seconds = idle_seconds
        self._interval = interval
        self._stopped = Event()
        self._pending = False

    def check(self) -> bool:
        """Queues an unload when the models have been idle long enough; True if it did."""
        if self._pending or not self._idle_long_enough() or not self._any_loaded():
            return False
        self._pending = True
        self._lane.run_gpu(self._unload_if_still_idle)
        return True

    def _idle_long_enough(self) -> bool:
        idle = self._lane.gpu_idle_seconds()
        return idle is not None and idle >= self._idle_seconds

    def _unload_if_still_idle(self) -> None:
        # Runs on the GPU lane, so no edit is using the models; one queued since the
        # check counts as work and keeps them.
        try:
            if self._idle_long_enough() and self._any_loaded():
                self._unload()
                logger.info("Unloaded the image models after %g minutes without work", self._idle_seconds / 60)
        finally:
            self._pending = False

    def start(self) -> None:
        Thread(target=self._watch, name="idle-unload", daemon=True).start()

    def stop(self) -> None:
        self._stopped.set()

    def _watch(self) -> None:
        while not self._stopped.wait(self._interval):
            try:
                self.check()
            except Exception:  # A failed check must not end the watch.
                logger.exception("Idle unload check failed")
