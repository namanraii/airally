"""Skip the model after repeated failures so a bad minute does not add latency."""

import time
from collections.abc import Callable


class Breaker:
    """Why: a down model should stop being called until a cooldown has passed."""

    def __init__(self, threshold: int, cooldown_s: float, clock: Callable[[], float] | None = None) -> None:
        self._threshold = threshold
        self._cooldown_s = cooldown_s
        self._clock = clock or time.monotonic
        self._failures = 0
        self._open_until = 0.0

    def allow(self) -> bool:
        """Why: an open breaker returns rules immediately instead of waiting for a timeout."""
        if self._clock() >= self._open_until:
            self._open_until = 0.0
            return True
        return False

    def fail(self) -> None:
        """Why: consecutive failures are what open the breaker, not a single slow call."""
        self._failures += 1
        if self._failures >= self._threshold:
            self._open_until = self._clock() + self._cooldown_s

    def ok(self) -> None:
        """Why: one good response closes the breaker so the next plan can use the model."""
        self._failures = 0
        self._open_until = 0.0
