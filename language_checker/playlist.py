import os
from collections import defaultdict
from dataclasses import dataclass, field
import aiohttp

from .utils import DEFAULT_USER_AGENT, extract_channel_name, extract_languages

DEFAULT_SOURCE_URL = "https://iptv-org.github.io/iptv/index.language.m3u"


@dataclass
class ChannelEntry:
    extinf: str
    url: str
    languages: list[str]
    extra_tags: list[str] = field(default_factory=list)

    @property
    def sort_key(self) -> tuple[str, str]:
        return (extract_channel_name(self.extinf), self.url)

    def render(self) -> str:
        lines = [self.extinf, *self.extra_tags, self.url]
        return "\n".join(lines)


async def fetch_playlist(source_url: str = DEFAULT_SOURCE_URL) -> str:
    """Download the raw M3U playlist from the given URL."""
    timeout = aiohttp.ClientTimeout(total=60)
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(source_url) as response:
            response.raise_for_status()
            return await response.text(errors="ignore")


def parse_m3u(content: str) -> list[ChannelEntry]:
    """Parse M3U text into structured ChannelEntry objects."""
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    entries: list[ChannelEntry] = []

    i = 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF"):
            extinf = lines[i]
            extra_tags: list[str] = []
            i += 1

            while i < len(lines) and lines[i].startswith("#"):
                if not lines[i].startswith("#EXTINF"):
                    extra_tags.append(lines[i])
                i += 1

            if i < len(lines) and not lines[i].startswith("#"):
                url = lines[i]
                languages = extract_languages(extinf)
                entries.append(
                    ChannelEntry(
                        extinf=extinf,
                        url=url,
                        languages=languages,
                        extra_tags=extra_tags,
                    )
                )
        i += 1

    return entries


def save_language_playlists(
    working_entries: list[ChannelEntry],
    output_dir: str = "language",
) -> tuple[int, int]:
    """
    Write working channels into language/<language>.m3u files
    plus a combined language/index.m3u file.
    Returns (num_languages, total_unique_working_channels).
    """
    os.makedirs(output_dir, exist_ok=True)

    # Clear stale .m3u files from previous runs
    for filename in os.listdir(output_dir):
        if filename.endswith(".m3u"):
            os.remove(os.path.join(output_dir, filename))

    grouped: dict[str, list[ChannelEntry]] = defaultdict(list)
    seen_per_lang: dict[str, set[str]] = defaultdict(set)

    for entry in working_entries:
        for lang in entry.languages:
            if entry.url not in seen_per_lang[lang]:
                seen_per_lang[lang].add(entry.url)
                grouped[lang].append(entry)

    # Write one sorted playlist per language
    for lang, entries in sorted(grouped.items()):
        entries.sort(key=lambda e: e.sort_key)
        file_path = os.path.join(output_dir, f"{lang}.m3u")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for entry in entries:
                f.write(entry.render() + "\n")

    # Write combined working index playlist
    unique_entries: list[ChannelEntry] = []
    seen_urls: set[str] = set()
    for entry in sorted(working_entries, key=lambda e: (e.languages[0], e.sort_key)):
        if entry.url not in seen_urls:
            seen_urls.add(entry.url)
            unique_entries.append(entry)

    index_path = os.path.join(output_dir, "index.m3u")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for entry in unique_entries:
            f.write(entry.render() + "\n")

    return len(grouped), len(unique_entries)
