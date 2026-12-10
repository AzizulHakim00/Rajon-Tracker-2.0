"""Foreground window titles and browser tab labels exposed by Windows."""
import logging
import re
import sys

import psutil

if sys.platform == "win32":
    import pywintypes
    import win32gui
    import win32process
    _WINDOW_ERRORS = (OSError, pywintypes.error)
else:
    win32gui = win32process = None
    _WINDOW_ERRORS = (OSError,)

logger = logging.getLogger(__name__)

BROWSERS = {
    "chrome": ("Google Chrome", "Chromium"),
    "chromium": ("Chromium",),
    "msedge": ("Microsoft Edge",),
    "msedge_proxy": ("Microsoft Edge",),
    "firefox": ("Mozilla Firefox", "Firefox"),
    "brave": ("Brave",),
    "opera": ("Opera", "Opera GX"),
    "opera_gx": ("Opera GX", "Opera"),
    "vivaldi": ("Vivaldi",),
    "arc": ("Arc",),
    "zen": ("Zen Browser", "Zen"),
    "zen-browser": ("Zen Browser", "Zen"),
    "waterfox": ("Waterfox",),
    "librewolf": ("LibreWolf",),
    "comet": ("Perplexity Comet", "Comet"),
}
AI_APPS = {"chatgpt": "ChatGPT", "claude": "Claude", "copilot": "Microsoft Copilot",
           "perplexity": "Perplexity", "grok": "Grok", "deepseek": "DeepSeek"}
_BROWSER_SEPARATOR = re.compile(r"\s+(?:-|–|—|\||·)\s+")
_BROWSER_SUFFIXES = {suffix.casefold(): name for name, suffixes in BROWSERS.items() for suffix in suffixes}
_AI_NAME = re.compile(
    r"\b(?:chatgpt|openai|deepseek|perplexity|poe\.com|meta\.ai|notebooklm|mistral\.ai|"
    r"le chat|claude ai|claude code|claude\.ai|gemini\.google\.com|google gemini|"
    r"github copilot|microsoft copilot|copilot\.microsoft\.com|grok\.com)\b", re.IGNORECASE
)
_AI_LABELS = {"claude", "gemini", "copilot", "grok", "poe", "perplexity comet"}


def ai_match(label):
    """Identify AI-related title text without inferring how the page was used."""
    return bool(_AI_NAME.search(label) or any(
        part.strip().casefold() in _AI_LABELS for part in _BROWSER_SEPARATOR.split(label)
    ))


def describe_window(process_name, window_title):
    process = (process_name or "").strip()
    key = process.casefold().removesuffix(".exe")
    title = (window_title or "").strip()
    parts = _BROWSER_SEPARATOR.split(title)
    suffix = parts[-1].casefold()
    browser = BROWSERS.get(key)
    if not browser and not process and len(parts) > 1:
        browser = BROWSERS.get(_BROWSER_SUFFIXES.get(suffix))

    if browser:
        tab = title
        if len(parts) > 1 and suffix in {name.casefold() for name in browser}:
            # Preserve punctuation and meaningful separators inside the tab title.
            tab = title[:list(_BROWSER_SEPARATOR.finditer(title))[-1].start()].strip()
        name = browser[0]
        label = f"{tab} — {name}" if tab and tab.casefold() != name.casefold() else name
        return name, process or name, title, label
    if process:
        display_name = process[:-4] if process.casefold().endswith(".exe") else process
        return AI_APPS.get(key, display_name.title()), process, title, ""
    if title:
        return "Unknown app", "Unknown", title, title
    return None, None, None, None


def get_active_window_info():
    """Return the foreground app, process, window title, and optional tab label."""
    if win32gui is None:
        return None, None, None, None

    try:
        window = win32gui.GetForegroundWindow()
        if not window:
            return None, None, None, None
        title = win32gui.GetWindowText(window)
        _, pid = win32process.GetWindowThreadProcessId(window)
    except _WINDOW_ERRORS as exc:
        # The foreground window can close while Windows is reading it.
        logger.debug("Could not sample foreground window: %s", exc)
        return None, None, None, None

    try:
        process = psutil.Process(pid).name() if pid else ""
    except (psutil.Error, OSError):
        process = ""
    return describe_window(process, title)
