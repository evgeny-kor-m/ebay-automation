"""Browser run profiles from config/profiles/*.yaml (decision D1)."""

from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_PROFILE = "chrome"
PROFILES_DIR = Path(__file__).resolve().parent.parent / "config" / "profiles"
ENGINES = ("chromium", "firefox")


@dataclass(frozen=True)
class BrowserProfile:
    """One run profile: which browser to launch and how."""

    name: str
    engine: str  # Playwright browser type: "chromium" or "firefox"
    channel: str | None  # "chrome" / "msedge" for branded builds, None = bundled
    headless: bool
    viewport: dict  # {"width": ..., "height": ...}
    remote: str | None  # Grid address; None = local launch


def resolve_profile_name(option: str | None, env: str | None) -> str:
    """Pick the profile name: --profile option > PROFILE env var > DEFAULT_PROFILE.

    Empty strings count as "not set" (e.g. `PROFILE= pytest ...`).
    """
    return option or env or DEFAULT_PROFILE


def available_profiles(profiles_dir: Path = PROFILES_DIR) -> list[str]:
    """Names of all profiles (yaml file stems), sorted."""
    return sorted(p.stem for p in profiles_dir.glob("*.yaml"))


def load_profile(name: str, profiles_dir: Path = PROFILES_DIR) -> BrowserProfile:
    """Read config/profiles/<name>.yaml into a BrowserProfile.

    Raises:
        ValueError: unknown profile (message lists the available ones)
            or an unsupported engine.
    """
    path = profiles_dir / f"{name}.yaml"
    if not path.is_file():
        available = ", ".join(available_profiles(profiles_dir)) or "none"
        raise ValueError(f"Unknown profile '{name}'. Available: {available}")

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    # Fail fast on a typo before any browser is launched
    engine = data.get("engine")
    if engine not in ENGINES:
        raise ValueError(
            f"Profile '{name}': unsupported engine {engine!r}, expected one of {ENGINES}"
        )

    return BrowserProfile(
        name=name,
        engine=engine,
        channel=data.get("channel"),
        headless=bool(data.get("headless", True)),
        viewport=data["viewport"],
        remote=data.get("remote"),
    )
