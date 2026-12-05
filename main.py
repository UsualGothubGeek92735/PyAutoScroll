"""Scroll past finished YouTube videos in Chrome or Microsoft Edge."""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import (
    SessionNotCreatedException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions

YOUTUBE_HOME = "https://www.youtube.com/"
END_CHECK_SCRIPT = r"""
return (() => {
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
})();
"""


def default_profile_dir(browser: str) -> Path:
    """Return a dedicated persistent profile path, separate from normal browser data."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    return base / "PyAutoScroll" / f"{browser.title()}Profile"


def create_driver(browser: str, profile_dir: Path, headless: bool) -> webdriver.Remote:
    profile_dir.mkdir(parents=True, exist_ok=True)

    if browser == "chrome":
        options = ChromeOptions()
        options.add_argument(f"--user-data-dir={profile_dir}")
        options.add_argument("--start-maximized")
        if headless:
            options.add_argument("--headless=new")
        return webdriver.Chrome(options=options)

    options = EdgeOptions()
    options.add_argument(f"--user-data-dir={profile_dir}")
    options.add_argument("--start-maximized")
    if headless:
        options.add_argument("--headless=new")
    return webdriver.Edge(options=options)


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


def main() -> int:
    args = parse_args()
    profile_dir = args.profile_dir or default_profile_dir(args.browser)

    try:
        driver = create_driver(args.browser, profile_dir, args.headless)
    except SessionNotCreatedException as error:
        print(
            f"Could not start {args.browser.title()}. Make sure it is installed "
            "and that no other process is using the PyAutoScroll profile.\n"
            f"Details: {error}",
            file=sys.stderr,
        )
        return 1
    except WebDriverException as error:
        print(
            f"Could not start {args.browser.title()}. Check that the browser is "
            "installed and that Selenium Manager can download/find its driver.\n"
            f"Details: {error}",
            file=sys.stderr,
        )
        return 1

    try:
        driver.get(args.url)
        print(
            f"Opened {args.browser.title()} at {args.url}\n"
            f"Using profile: {profile_dir}\n"
            "Navigate to YouTube videos in this window. Press Ctrl+C to stop."
        )
        while True:
            try:
                result = driver.execute_script(END_CHECK_SCRIPT)
            except WebDriverException as error:
                print(f"Lost control of the browser: {error}", file=sys.stderr)
                return 1

            if result and result.get("scrolled"):
                print(f"Finished {result['kind']}; scrolling past it.")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopping PyAutoScroll.")
        return 0
    except WebDriverException as error:
        print(f"Browser navigation failed: {error}", file=sys.stderr)
        return 1
    finally:
        driver.quit()


if __name__ == "__main__":
    raise SystemExit(main())
