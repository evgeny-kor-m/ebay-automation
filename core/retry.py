import functools
import logging
import random
import time
from collections.abc import Callable

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


def retry(              # 1. settings
    attempts: int = 3,  # total tries incl. the first call
    base_delay: float = 1.0,  # s, pause before the 1st retry
    factor: float = 2.0,  # pause multiplier per retry
    max_delay: float = 10.0,  # s, cap for one pause
    jitter: float = 0.3,  # s, random extra per pause
    on: tuple[type[BaseException], ...] = (PlaywrightTimeoutError,),  # retried types
    logger: logging.Logger | None = None,  # None -> module logger
    sleep: Callable[[float], None] = time.sleep,  # real wait; unit tests pass a fake
):
    """Retry the decorated call on environment errors with exponential backoff.

    Delay before retry n: min(base_delay * factor**(n-1), max_delay) + uniform(0, jitter).
    After the last attempt the ORIGINAL exception is re-raised unchanged.

    Args:
        attempts: total number of tries, including the first call
            (3 = 1 call + 2 retries). Must be >= 1.
        base_delay: pause in seconds before the first retry.
        factor: each next pause is `factor` times longer (1 s, 2 s, 4 s...).
        max_delay: upper cap for a single pause, so backoff never grows to minutes.
        jitter: random extra 0..jitter seconds added to each pause, so parallel
            workers (pytest -n 4) don't retry at the same instant (thundering herd).
        on: exception TYPES that are retried — environment errors only.
            Anything else (bugs, ElementNotFoundError, AssertionError) fails at once.
        logger: receives one WARNING per failed attempt and an ERROR after the last;
            None -> logging.getLogger(__name__).
        sleep: how to wait between attempts. Production: time.sleep (default,
            never passed). Unit tests only: pass a fake such as `delays.append`,
            so the test doesn't wait and can assert the exact delays, e.g. [1.0, 2.0].

    Raises:
        ValueError: if attempts < 1.
    """
    if attempts < 1:
        raise ValueError(f"attempts must be >= 1, got {attempts}.")
    log = logger or logging.getLogger(__name__)

    def decorator(func):                  # 2. the function being wrapped
        @functools.wraps(func)            #    preserves the name and docstring
        def wrapper(*args, **kwargs):     # 3. the code that runs upon invocation
            name = getattr(func, "__qualname__", repr(func))
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except on as e:
                    reason = f"{type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}"
                    if attempt == attempts:
                        log.error(f"[{name}] failed after {attempts} attempt(s): {reason}")
                        raise
                    delay = min(base_delay * factor ** (attempt - 1), max_delay)
                    delay += random.uniform(0, jitter)
                    log.warning(
                        f"[{name}] attempt {attempt}/{attempts} failed: {reason}; "
                        f"retry in {delay:.2f} s"
                    )
                    sleep(delay)

        return wrapper

    return decorator