import argparse
from .check_iptv import main
from .playlist import DEFAULT_SOURCE_URL


def cli() -> None:
    parser = argparse.ArgumentParser(
        description="Extract working IPTV channels and sort them by language."
    )
    parser.add_argument(
        "--source",
        default=DEFAULT_SOURCE_URL,
        help="Source M3U URL (default: iptv-org index.language.m3u)",
    )
    parser.add_argument(
        "--output",
        default="language",
        help="Output folder for language playlists (default: language)",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=120,
        help="Number of concurrent stream checks (default: 120)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="Per-stream request timeout in seconds (default: 10)",
    )
    args = parser.parse_args()
    main(
        source_url=args.source,
        output_dir=args.output,
        concurrency=args.concurrency,
        timeout=args.timeout,
    )


if __name__ == "__main__":
    cli()
