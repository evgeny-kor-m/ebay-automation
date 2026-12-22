from playwright.sync_api import Browser, Playwright

from utils.config_reader import ConfigReader
from utils.profile_loader import BrowserProfile


class DriverFactory:
    @staticmethod
    def create_browser(playwright: Playwright, profile: BrowserProfile) -> Browser:
        """Launch the browser described by `profile` on the given Playwright instance.

        Only the launch: contexts/pages are created by fixtures, Playwright is
        owned (started/stopped) by the caller.
        A missing branded browser (channel chrome/msedge) raises Playwright's
        error as is: no silent fallback to bundled Chromium.
        """
        # Remote (Grid) is not wired yet: fail loudly instead of running locally
        if profile.remote:
            raise NotImplementedError(
                f"Profile '{profile.name}': remote={profile.remote!r} is not supported yet"
            )

        # engine is validated by load_profile: "chromium" or "firefox"
        browser_type = getattr(playwright, profile.engine)
        return browser_type.launch(
            headless=profile.headless,
            channel=profile.channel,
            # ms between actions, for watching a headed run; 0 = full speed
            slow_mo=ConfigReader.get_value("BrowserSettings.SlowMo", 0),
        )
