import asyncio
import aiohttp

from .playlist import ChannelEntry
from .utils import extract_vlc_headers


class StreamChecker:
    def __init__(self, concurrency: int = 120, timeout: int = 10):
        self.concurrency = concurrency
        self.timeout = timeout

    async def _check_single_url(
        self,
        session: aiohttp.ClientSession,
        semaphore: asyncio.Semaphore,
        url: str,
        headers: dict[str, str],
    ) -> bool:
        if not url.startswith(("http://", "https://")):
            return False

        async with semaphore:
            try:
                async with session.get(
                    url,
                    headers=headers,
                    allow_redirects=True,
                ) as response:
                    if not (200 <= response.status < 400):
                        return False

                    content_type = response.headers.get("Content-Type", "").lower()
                    # Reject HTML error/parked pages that return 200 OK
                    if "text/html" in content_type:
                        return False

                    # Read a small chunk to verify the stream actually delivers data
                    chunk = await response.content.read(1024)
                    if not chunk:
                        return False

                    is_hls = (
                        ".m3u8" in url.lower()
                        or "mpegurl" in content_type
                        or "vnd.apple.mpegurl" in content_type
                    )
                    if is_hls:
                        text_sample = chunk.decode("utf-8", errors="ignore")
                        return "#EXTM3U" in text_sample

                    return True
            except (aiohttp.ClientError, asyncio.TimeoutError, UnicodeError):
                return False

    async def filter_working(self, entries: list[ChannelEntry]) -> list[ChannelEntry]:
        """Check all unique URLs concurrently and return only working entries."""
        # Deduplicate URLs so multi-language channels are only checked once
        unique_urls: dict[str, dict[str, str]] = {}
        for entry in entries:
            if entry.url not in unique_urls:
                unique_urls[entry.url] = extract_vlc_headers(entry.extra_tags)

        total = len(unique_urls)
        print(f"Checking {total} unique streams (concurrency={self.concurrency})...")

        connector = aiohttp.TCPConnector(
            limit=self.concurrency,
            ssl=False,
            ttl_dns_cache=300,
        )
        timeout = aiohttp.ClientTimeout(
            total=self.timeout,
            connect=min(5, self.timeout),
            sock_read=min(5, self.timeout),
        )
        semaphore = asyncio.Semaphore(self.concurrency)

        results: dict[str, bool] = {}
        completed = 0

        async def worker(url: str, hdrs: dict[str, str]):
            nonlocal completed
            ok = await self._check_single_url(session, semaphore, url, hdrs)
            results[url] = ok
            completed += 1
            if completed % 1000 == 0 or completed == total:
                working_so_far = sum(results.values())
                print(f"Progress: {completed}/{total} checked ({working_so_far} working)")

        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            tasks = [
                asyncio.create_task(worker(url, hdrs))
                for url, hdrs in unique_urls.items()
            ]
            await asyncio.gather(*tasks)

        return [entry for entry in entries if results.get(entry.url, False)]
