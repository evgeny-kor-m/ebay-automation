from playwright.sync_api import Page, Playwright, sync_playwright

from utils.profile_loader import BrowserProfile


class DriverFactory:
    @staticmethod
    def create_driver(profile: BrowserProfile) -> tuple[Page, Playwright]:
        """Launch the browser described by `profile` and open a page.

        Returns: (page, playwright) tuple for proper cleanup.
        A missing branded browser (channel chrome/msedge) raises Playwright's
        error as is: no silent fallback to bundled Chromium.
        """
        # Remote (Grid) is not wired yet: fail loudly instead of running locally
        if profile.remote:
            raise NotImplementedError(
                f"Profile '{profile.name}': remote={profile.remote!r} is not supported yet"
            )

        playwright = sync_playwright().start()
        try:
            # engine is validated by load_profile: "chromium" or "firefox"
            browser_type = getattr(playwright, profile.engine)
            browser = browser_type.launch(
                headless=profile.headless, channel=profile.channel
            )
        except BaseException:
            # Don't leak the Playwright driver process when launch fails
            playwright.stop()
            raise

        context = browser.new_context(viewport=profile.viewport)
        page = context.new_page()

        return page, playwright
