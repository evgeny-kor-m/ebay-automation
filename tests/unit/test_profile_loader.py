"""Unit tests for utils.profile_loader: loading profiles and choosing one (D1)."""

import pytest

from utils.profile_loader import (
    DEFAULT_PROFILE,
    BrowserProfile,
    available_profiles,
    load_profile,
    resolve_profile_name,
)

VIEWPORT = {"width": 1920, "height": 1080}


@pytest.mark.parametrize(
    ("name", "engine", "channel"),
    [
        ("chrome", "chromium", "chrome"),
        ("edge", "chromium", "msedge"),
        # Firefox has no branded channel: Playwright's bundled build.
        ("firefox", "firefox", None),
    ],
    ids=["chrome", "edge", "firefox"],
)
def test_load_real_profile(name, engine, channel):
    """Each real config/profiles/*.yaml loads into a BrowserProfile."""
    profile = load_profile(name)

    assert isinstance(profile, BrowserProfile)
    assert profile.name == name
    assert profile.engine == engine
    assert profile.channel == channel
    assert profile.headless is True
    assert profile.viewport == VIEWPORT
    # Local launch: no Grid configured yet.
    assert profile.remote is None


def test_available_profiles_lists_real_files():
    # The list shown in the "unknown profile" error.
    assert available_profiles() == ["chrome", "edge", "firefox"]


@pytest.mark.parametrize(
    ("option", "env", "expected"),
    [
        ("firefox", "edge", "firefox"),
        (None, "edge", "edge"),
        (None, None, DEFAULT_PROFILE),
        # `PROFILE= pytest ...` sets an empty env var: treated as not set.
        (None, "", DEFAULT_PROFILE),
    ],
    ids=["option-beats-env", "env-when-no-option", "default", "empty-env-is-unset"],
)
def test_resolve_profile_name_priority(option, env, expected):
    """Order: --profile option > PROFILE env var > default."""
    assert resolve_profile_name(option, env) == expected


def test_default_profile_is_chrome():
    # The default must itself be a real profile.
    assert DEFAULT_PROFILE == "chrome"
    assert load_profile(DEFAULT_PROFILE).name == "chrome"


def test_unknown_profile_lists_available():
    """Unknown name -> ValueError naming it and listing the real profiles."""
    with pytest.raises(ValueError) as exc_info:
        load_profile("safari")

    message = str(exc_info.value)
    assert "'safari'" in message
    assert "Available: chrome, edge, firefox" in message


def test_unsupported_engine_raises(tmp_path):
    """A typo in engine fails at load time, before any browser is launched."""
    (tmp_path / "bad.yaml").write_text(
        "engine: chromiun\nchannel: null\nheadless: true\n"
        "viewport: {width: 800, height: 600}\nremote: null\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unsupported engine 'chromiun'"):
        load_profile("bad", profiles_dir=tmp_path)


def test_load_from_custom_dir(tmp_path):
    """profiles_dir is honoured; values come from the file, not hardcoded."""
    (tmp_path / "mini.yaml").write_text(
        "engine: firefox\nchannel: null\nheadless: false\n"
        "viewport: {width: 800, height: 600}\nremote: null\n",
        encoding="utf-8",
    )

    profile = load_profile("mini", profiles_dir=tmp_path)

    assert profile.headless is False
    assert profile.viewport == {"width": 800, "height": 600}
