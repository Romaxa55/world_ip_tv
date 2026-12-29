import asyncio
from .checker import StreamChecker
from .playlist import DEFAULT_SOURCE_URL, fetch_playlist, parse_m3u, save_language_playlists


async def run_checker(
    source_url: str = DEFAULT_SOURCE_URL,
    output_dir: str = "language",
    concurrency: int = 120,
    timeout: int = 10,
) -> None:
    print(f"Fetching language playlist from {source_url}...")
    raw_m3u = await fetch_playlist(source_url)

    entries = parse_m3u(raw_m3u)
    print(f"Parsed {len(entries)} channel entries.")

    checker = StreamChecker(concurrency=concurrency, timeout=timeout)
    working_entries = await checker.filter_working(entries)

    lang_count, unique_count = save_language_playlists(working_entries, output_dir)
    print(
        f"Done! Saved {unique_count} working channels across "
        f"{lang_count} languages into '{output_dir}/'."
    )


def main(
    source_url: str = DEFAULT_SOURCE_URL,
    output_dir: str = "language",
    concurrency: int = 120,
    timeout: int = 10,
) -> None:
    asyncio.run(
        run_checker(
            source_url=source_url,
            output_dir=output_dir,
            concurrency=concurrency,
            timeout=timeout,
        )
    )
