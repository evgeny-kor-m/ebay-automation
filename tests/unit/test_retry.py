"""Unit tests for core.retry.retry. No network, no browser, no real waiting.

`sleep` is replaced by `delays.append`, so every test is instant and can
assert the exact backoff. jitter=0 everywhere except the jitter test itself.
"""

import logging

import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from core.exceptions import ElementNotFoundError
from core.retry import retry

LOGGER_NAME = "test.retry"


@pytest.fixture
def logger(caplog) -> logging.Logger:
    # Capture everything retry logs (WARNING per failed attempt, ERROR at the end).
    caplog.set_level(logging.DEBUG, logger=LOGGER_NAME)
    return logging.getLogger(LOGGER_NAME)


def _records(caplog, level: int) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelno == level]


def make_flaky(fail_times: int, exc: BaseException):
    """Return a function that raises `exc` on the first `fail_times` calls, then 'ok'.

    A real function, because retry decorates functions/methods in real use
    (a callable object is covered separately by CallableFlaky, test #9).
    The function counts its own calls in `.calls`, so a test can check how
    many attempts retry made. `exc` is the same object on every failing call,
    so a test can check retry re-raises the ORIGINAL exception.
    """

    def flaky() -> str:
        flaky.calls += 1
        if flaky.calls <= fail_times:
            raise exc
        return "ok"

    # Number of calls made so far.
    flaky.calls = 0
    return flaky


class CallableFlaky:
    """Callable OBJECT: raises `exc` on the first `fail_times` calls, then 'ok'.

    Unlike a function, an instance has no __qualname__ (only its class does),
    so it checks that retry doesn't rely on that attribute for the log name.
    """

    def __init__(self, fail_times: int, exc: BaseException) -> None:
        # How many leading calls fail.
        self.fail_times = fail_times
        # The exception instance raised on a failing call.
        self.exc = exc
        # Number of calls made so far.
        self.calls = 0

    def __call__(self) -> str:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise self.exc
        return "ok"


def _timeout() -> PlaywrightTimeoutError:
    # The default retried type: an environment error (slow page, network).
    return PlaywrightTimeoutError("Timeout 500ms exceeded.")


def test_success_first_attempt_no_pauses(logger, caplog):
    """#1 First call succeeds -> result returned, one call, no pauses, no logs."""
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    func = make_flaky(fail_times=0, exc=_timeout())
    wrapped = retry(jitter=0, sleep=delays.append, logger=logger)(func)

    # The function's own result is passed through.
    assert wrapped() == "ok"
    # Called exactly once: no retries on success.
    assert func.calls == 1
    # No pauses at all.
    assert delays == []
    # Happy path is silent: no WARNING ...
    assert _records(caplog, logging.WARNING) == []
    # ... and no ERROR.
    assert _records(caplog, logging.ERROR) == []


def test_success_third_attempt_pauses_1_2(logger, caplog):
    """#2 Two timeouts, then success -> 3 calls, pauses [1, 2], two WARNINGs."""
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    func = make_flaky(fail_times=2, exc=_timeout())
    wrapped = retry(attempts=3, jitter=0, sleep=delays.append, logger=logger)(func)

    # The third attempt succeeds and its result is returned.
    assert wrapped() == "ok"
    # 1 call + 2 retries.
    assert func.calls == 3
    # Exponential backoff: base_delay=1, factor=2 -> 1 s, then 2 s.
    assert delays == [1, 2]
    # One WARNING per failed attempt.
    assert len(_records(caplog, logging.WARNING)) == 2
    # Recovered in the end: no ERROR.
    assert _records(caplog, logging.ERROR) == []


def test_all_attempts_fail_reraises_original(logger, caplog):
    """#3 Every call times out -> original exception, pauses [1, 2], one ERROR."""
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    original = _timeout()
    func = make_flaky(fail_times=99, exc=original)
    wrapped = retry(attempts=3, jitter=0, sleep=delays.append, logger=logger)(func)

    # After the last attempt the error propagates as PlaywrightTimeoutError ...
    with pytest.raises(PlaywrightTimeoutError) as exc_info:
        wrapped()

    # ... and it is the ORIGINAL object, not a wrapper or a new exception.
    assert exc_info.value is original
    # Exactly `attempts` calls, no more.
    assert func.calls == 3
    # Pauses only BETWEEN attempts: 2 pauses for 3 attempts, none after the last.
    assert delays == [1, 2]
    errors = _records(caplog, logging.ERROR)
    # Exactly one final ERROR ...
    assert len(errors) == 1
    # ... saying how many attempts were made.
    assert "failed after 3 attempt(s)" in errors[0]


@pytest.mark.parametrize(
    "exc",
    [
        KeyError("bug"),
        ElementNotFoundError("buy button", ("#buy", "//button[text()='Buy']")),
    ],
    ids=["KeyError", "ElementNotFoundError"],
)
def test_error_not_in_on_fails_at_once(logger, caplog, exc):
    """#4 Error type not in `on` -> one attempt, no pauses, error propagates."""
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    func = make_flaky(fail_times=99, exc=exc)
    wrapped = retry(attempts=3, jitter=0, sleep=delays.append, logger=logger)(func)

    # Not an environment error -> re-raised immediately, unchanged.
    with pytest.raises(type(exc)) as exc_info:
        wrapped()

    # The same exception object comes out.
    assert exc_info.value is exc
    # Only one attempt: a bug / missing element won't be fixed by repeating.
    assert func.calls == 1
    # No pauses.
    assert delays == []
    # retry doesn't log errors it doesn't handle.
    assert _records(caplog, logging.WARNING) == []
    assert _records(caplog, logging.ERROR) == []


def test_max_delay_caps_pause(logger):
    """#5 factor=10 would give 1, 10, 100 s; max_delay=5 caps them -> [1, 5, 5]."""
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    func = make_flaky(fail_times=99, exc=_timeout())
    wrapped = retry(
        attempts=4,
        base_delay=1,
        factor=10,
        max_delay=5,
        jitter=0,
        sleep=delays.append,
        logger=logger,
    )(func)

    with pytest.raises(PlaywrightTimeoutError):
        wrapped()

    # First pause is below the cap; the next ones (10, 100) are cut to 5.
    assert delays == [1, 5, 5]


def test_jitter_pause_within_range(logger):
    """#6 jitter=0.3 -> every pause in [base, base + jitter], and they vary."""
    base, jitter = 1.0, 0.3
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    # 50 independent runs: each fails once -> exactly one pause per run.
    for _ in range(50):
        func = make_flaky(fail_times=1, exc=_timeout())
        wrapped = retry(
            attempts=2,
            base_delay=base,
            jitter=jitter,
            sleep=delays.append,
            logger=logger,
        )(func)
        assert wrapped() == "ok"

    # One pause per run.
    assert len(delays) == 50
    # Every pause = base + uniform(0, jitter): never below base, never above base+jitter.
    assert all(base <= d <= base + jitter for d in delays), delays
    # Jitter really is random: the pauses are not all the same value.
    assert len(set(delays)) > 1


def test_wraps_preserves_name_and_docstring():
    """#7 functools.wraps: the decorated function keeps its name and docstring."""

    @retry(jitter=0)
    def open_cart():
        """Open the cart page."""

    # Name is kept (used in logs, tracebacks and reports) ...
    assert open_cart.__name__ == "open_cart"
    # ... and so is the docstring.
    assert open_cart.__doc__ == "Open the cart page."


def test_attempts_zero_raises_value_error():
    """#8 attempts=0 is a config error -> ValueError when the decorator is built."""
    # Fails fast at decoration time, not silently on the first call.
    with pytest.raises(ValueError, match="attempts must be >= 1"):
        retry(attempts=0)


def test_wraps_callable_object_without_qualname(logger, caplog):
    """#9 Callable object without __qualname__ -> retry works, log names its class."""
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []
    obj = CallableFlaky(fail_times=1, exc=_timeout())
    # Control: the instance really has no __qualname__ (the case under test).
    assert not hasattr(obj, "__qualname__")

    wrapped = retry(jitter=0, sleep=delays.append, logger=logger)(obj)

    # Works like for a function: no AttributeError, the result is passed through.
    assert wrapped() == "ok"
    # One failure + one successful retry.
    assert obj.calls == 2
    # One pause of base_delay before the retry.
    assert delays == [1]
    warnings = _records(caplog, logging.WARNING)
    # Exactly one WARNING for the failed first attempt ...
    assert len(warnings) == 1
    # ... and it still names what failed: repr(obj) contains the class name.
    assert "CallableFlaky" in warnings[0]
