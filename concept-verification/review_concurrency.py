"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE.
Process-wide external reviewer concurrency (order 051-a, R4).

One process-wide pool of at most ``review_max_concurrency`` (positive
integer, shipped default 1) simultaneous external reviewer request
slots, shared by ALL client requests and BOTH review routes (the
built-in Qwen route and the opt-in GaMS route) through the single
structural reviewer interface.  The default 1 keeps the historical
strictly-sequential behavior byte-for-byte; an operator setting 2
(for example for the Titan pool) permits at most two simultaneous
external reviewer requests process-wide, and a third may never start
while two are held.  A slot is acquired for the WHOLE owned exchange
(including its bounded transport timeout) and released in a ``finally``
- on success, on any error and on cancellation - so a failed or
cancelled exchange never leaks a slot.  The deterministic application
order of the decisions is a property of the engine (results are
committed in original batch order), never of the slot holder.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any


class ReviewerSlotPool:
    """The process-wide bounded pool of external reviewer slots."""

    def __init__(self, max_concurrency: int) -> None:
        if type(max_concurrency) is not int or max_concurrency <= 0:
            raise ValueError("max_concurrency must be a positive integer")
        self._limit = max_concurrency
        self._semaphore = threading.BoundedSemaphore(max_concurrency)
        self._lock = threading.Lock()
        self._in_flight = 0
        self._peak_in_flight = 0

    @property
    def limit(self) -> int:
        """The configured process-wide bound."""
        return self._limit

    @property
    def in_flight(self) -> int:
        """Slots currently held (test/diagnostic observation)."""
        with self._lock:
            return self._in_flight

    @property
    def peak_in_flight(self) -> int:
        """The maximum simultaneously held slots since construction
        (test/diagnostic observation: the 'never a third' proof)."""
        with self._lock:
            return self._peak_in_flight

    @contextmanager
    def slot(self) -> Iterator[None]:
        """Hold one slot for the with-block; ALWAYS released on exit,
        whatever the body raises (error, cancellation, success)."""
        self._semaphore.acquire()
        try:
            with self._lock:
                self._in_flight += 1
                if self._in_flight > self._peak_in_flight:
                    self._peak_in_flight = self._in_flight
            yield
        finally:
            with self._lock:
                self._in_flight -= 1
            self._semaphore.release()


class SlotLimitedReviewer:
    """The structural reviewer wrapper applying the process-wide slot
    bound to ONE owned exchange.

    It exposes exactly the historical structural interface
    (``review_batch(text, batch)``) and delegates everything else to
    the wrapped route reviewer; the engine, the budgets, the
    deterministic application order and the streaming semantics are
    untouched.  The slot is held for the whole owned exchange and
    released in the ``finally`` (order 051-a, R4: release on error and
    cancellation)."""

    def __init__(self, inner: Any, pool: ReviewerSlotPool) -> None:
        self._inner = inner
        self._pool = pool
        self._pre_dispatch = threading.local()

    @property
    def inner(self) -> Any:
        """The wrapped route reviewer (observation/tests)."""
        return self._inner

    @property
    def pool(self) -> ReviewerSlotPool:
        """The shared process-wide pool (observation/tests)."""
        return self._pool

    def set_pre_dispatch_check(
        self, check: Callable[[], None] | None
    ) -> None:
        """Bind (``None`` clears) the CURRENT thread's post-slot
        phase-boundary check (order 051-a, R4): called once the
        process-wide slot is gained and immediately before the
        wrapped transport dispatch, so a request cancelled between
        the engine's pre-dispatch check and the transport never
        starts a new owned exchange; a raised check releases the
        slot in the ``finally``.  Thread-local because the wrapped
        reviewer is shared while each dispatch runs on its own
        handler or worker thread."""
        if check is None:
            if hasattr(self._pre_dispatch, "check"):
                del self._pre_dispatch.check
        else:
            self._pre_dispatch.check = check

    def review_batch(self, text: str, batch: Any) -> Any:
        with self._pool.slot():
            check = getattr(self._pre_dispatch, "check", None)
            if check is not None:
                check()
            return self._inner.review_batch(text, batch)

    def __getattr__(self, name: str) -> Any:
        # Attribute pass-through to the wrapped reviewer (the engine
        # only calls review_batch; anything else keeps the historical
        # behavior of the concrete route reviewer).
        return getattr(self._inner, name)


def wrap_reviewer(
    reviewer: Any, max_concurrency: int
) -> SlotLimitedReviewer:
    """Wrap the selected reviewer with the process-wide slot bound.

    ``max_concurrency`` is the validated ``[review]
    review_max_concurrency`` value (positive int; the shipped default
    1).  One pool per proxy instance: the proxy serves all its
    client requests, so one instance pool is the process-wide bound
    for this process."""
    return SlotLimitedReviewer(reviewer, ReviewerSlotPool(max_concurrency))
