"""Automatically scroll past finished YouTube videos in Chrome or Edge."""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import (
    BrowserContext,
    Playwright,
    sync_playwright,
)
from playwright.sync_api import (
    Error as PlaywrightError,
)

YOUTUBE_HOME = "https://www.youtube.com/"
END_CHECK_SCRIPT = r"""() => {
  for (const video of document.querySelectorAll("video")) {
    const source = video.currentSrc || video.src;
    if (video.dataset.pyAutoScrollSource !== source) {
      video.dataset.pyAutoScrollSource = source;
      video.dataset.pyAutoScrollHandled = "false";
    }

    const duration = video.duration;
    const nearEnd =
      Number.isFinite(duration) &&
      duration > 0 &&
      video.currentTime >= duration - 0.3;

    if (!video.ended && !(video.paused && nearEnd)) {
      if (!video.paused && video.currentTime < duration - 0.5) {
        video.dataset.pyAutoScrollHandled = "false";
      }
      continue;
    }

    if (video.dataset.pyAutoScrollHandled === "true") {
      continue;
    }
    video.dataset.pyAutoScrollHandled = "true";

    if (location.pathname.startsWith("/shorts/")) {
      const currentShort = video.closest("ytd-reel-video-renderer");
      const shorts = [...document.querySelectorAll("ytd-reel-video-renderer")];
      const nextShort = currentShort && shorts[shorts.indexOf(currentShort) + 1];
      if (nextShort) {
        nextShort.scrollIntoView({ behavior: "smooth", block: "start" });
      } else {
        window.scrollBy({ top: window.innerHeight, behavior: "smooth" });
      }
      return { scrolled: true, kind: "Short" };
    }

    const player = video.closest("#movie_player, ytd-player") || video;
    const distance = player.getBoundingClientRect().bottom + 24;
    window.scrollBy({ top: Math.max(distance, 1), behavior: "smooth" });
    return { scrolled: true, kind: "video" };
  }
  return { scrolled: false };
}"""


def default_profile_dir(browser: str) -> Path:
    """Return a dedicated persistent profile path, separate from normal browser data."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    return base / "PyAutoScroll" / f"{browser.title()}Profile"


def launch_browser(
    playwright: Playwright, browser: str, profile_dir: Path, headless: bool
) -> BrowserContext:
    """Launch an installed Chrome or Edge using a dedicated persistent profile."""
    profile_dir.mkdir(parents=True, exist_ok=True)
    channel = "chrome" if browser == "chrome" else "msedge"
    return playwright.chromium.launch_persistent_context(
        user_data_dir=str(profile_dir),
        channel=channel,
        headless=headless,
        args=["--start-maximized"],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Open Chrome or Edge and automatically scroll past finished "
            "YouTube videos."
        )
    )
    parser.add_argument(
        "--browser",
        choices=("chrome", "edge"),
        default="chrome",
        help="browser to launch (default: chrome)",
    )
    parser.add_argument(
        "--url",
        default=YOUTUBE_HOME,
        help="page to open; defaults to YouTube",
    )
    parser.add_argument(
        "--profile-dir",
        type=Path,
        help="browser profile folder (default: a dedicated PyAutoScroll profile)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.5,
        help="seconds between video-end checks (default: 0.5)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="run the browser without a visible window",
    )
    args = parser.parse_args()
    if not math.isfinite(args.interval) or args.interval <= 0:
        parser.error("--interval must be a finite number greater than zero")
    return args


def monitor_pages(context: BrowserContext, interval: float) -> None:
    """Check every open web tab until interrupted or the browser closes."""
    while True:
        for page in context.pages:
            if page.is_closed() or not page.url.startswith(("http://", "https://")):
                continue

            try:
                result = page.evaluate(END_CHECK_SCRIPT)
            except PlaywrightError as error:
                if page.is_closed():
                    continue
                raise RuntimeError(f"Could not inspect browser page {page.url}: {error}") from error

            if result and result.get("scrolled"):
                print(f"Finished {result['kind']} on {page.url}; scrolling past it.")

        time.sleep(interval)


def main() -> int:
    args = parse_args()
    profile_dir = args.profile_dir or default_profile_dir(args.browser)

    try:
        with sync_playwright() as playwright:
            context = launch_browser(playwright, args.browser, profile_dir, args.headless)
            try:
                page = context.pages[0] if context.pages else context.new_page()
                page.goto(args.url, wait_until="domcontentloaded")
                print(
                    f"Opened {args.browser.title()} at {args.url}\n"
                    f"Using profile: {profile_dir}\n"
                    "Navigate to YouTube videos in this window. Press Ctrl+C to stop."
                )
                monitor_pages(context, args.interval)
            finally:
                context.close()
    except KeyboardInterrupt:
        print("\nStopping PyAutoScroll.")
        return 0
    except PlaywrightError as error:
        print(
            f"Could not run PyAutoScroll in {args.browser.title()}: {error}\n"
            "Check that the browser is installed, is not already using the "
            "PyAutoScroll profile, and that requirements were installed.",
            file=sys.stderr,
        )
        return 1
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
