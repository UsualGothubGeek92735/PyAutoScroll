# PyAutoScroll

PyAutoScroll is a Python script that opens Chrome or Microsoft Edge and scrolls
past a YouTube video when it finishes. It also advances to the next loaded
Short. The script checks the browser's HTML video state directly; it does not
need a YouTube API key or remote-debugging flags.

## Requirements

- Python 3.10 or newer
- Google Chrome or Microsoft Edge installed
- Internet access to install the Python Playwright package (Playwright does not
  need to download a browser when using an installed Chrome or Edge channel)

## Install

```powershell
python -m pip install -r requirements.txt
```

The script launches your installed Chrome or Edge directly; it does not
download a separate browser driver.

## Run

Launch Chrome and open YouTube:

```powershell
python main.py --browser chrome
```

Launch Edge instead:

```powershell
python main.py --browser edge
```

Open a specific video immediately:

```powershell
python main.py --browser chrome --url "https://www.youtube.com/watch?v=VIDEO_ID"
```

The script opens a separate, persistent PyAutoScroll browser profile so it
doesn't interfere with an already-running browser profile. Sign in to YouTube
in that window if needed. It monitors all web tabs opened in that window. Keep
the window open while the script runs; press Ctrl+C in the terminal to stop it.

Options:

- `--browser chrome|edge`: choose the browser (default: Chrome).
- `--url URL`: choose the starting page (default: YouTube).
- `--profile-dir PATH`: use a custom dedicated profile directory.
- `--interval SECONDS`: change the video check interval (default: 0.5).
- `--headless`: run without a visible browser window.

Validate the command-line options locally with:

```powershell
python -m unittest discover -s tests -v
```

## GitHub releases

The GitHub Actions workflow at `.github/workflows/release.yml` checks the
Python script and creates a uniquely numbered release whenever `main.py` is
updated on the repository's default branch. One workflow is reused for each
update; it is not necessary to create a new workflow file each time.
