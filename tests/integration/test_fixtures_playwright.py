"""Integration tests for the browser fixtures in tests/conftest.py.

Here `browser` is the headless Chromium from tests/integration/conftest.py;
`context` is the real per-test fixture from tests/conftest.py. No network:
cookies are added by domain, nothing is navigated.
"""

import pytest

COOKIE = {"name": "probe", "value": "1", "domain": "example.test", "path": "/"}


# Two runs of the same test: the second one sees an empty jar only if the
# first run's context was really closed and a new one was created.
@pytest.mark.parametrize("run", [1, 2], ids=["first-run", "second-run"])
def test_context_is_fresh_per_test(context, run):
    """#1 Each test gets a new context: no cookies left from the previous test."""
    # Nothing leaked from the previous run.
    assert context.cookies() == []

    context.add_cookies([COOKIE])

    # Control: the cookie really is stored in this context, so the empty
    # check above would catch a shared context.
    assert [c["name"] for c in context.cookies()] == ["probe"]
