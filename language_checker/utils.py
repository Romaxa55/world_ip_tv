import re

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def sanitize_filename(name: str) -> str:
    """Convert a language name into a safe lowercase filename."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip().lower())
    return cleaned.strip("_") or "undefined"


def extract_languages(extinf_line: str) -> list[str]:
    """
    Extract one or more language labels from an #EXTINF line.
    iptv-org's index.language.m3u stores languages in group-title="...".
    """
    for attr in ("group-title", "tvg-language"):
        match = re.search(rf'{attr}="([^"]+)"', extinf_line, re.IGNORECASE)
        if match:
            raw_langs = [
                part.strip()
                for part in re.split(r"[;,/]", match.group(1))
                if part.strip()
            ]
            if raw_langs:
                return [sanitize_filename(lang) for lang in raw_langs]
    return ["undefined"]


def extract_channel_name(extinf_line: str) -> str:
    """Extract display channel name after the last comma in #EXTINF."""
    if "," in extinf_line:
        return extinf_line.rsplit(",", 1)[-1].strip().lower()
    return extinf_line.lower()


def extract_vlc_headers(extra_tags: list[str]) -> dict[str, str]:
    """Build request headers, honoring #EXTVLCOPT user-agent and referrer tags."""
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    for tag in extra_tags:
        lower = tag.lower()
        if lower.startswith("#extvlcopt:http-user-agent="):
            headers["User-Agent"] = tag.split("=", 1)[1].strip()
        elif lower.startswith("#extvlcopt:http-referrer="):
            headers["Referer"] = tag.split("=", 1)[1].strip()
    return headers
