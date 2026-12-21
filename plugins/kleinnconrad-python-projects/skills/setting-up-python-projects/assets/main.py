"""Entry point of {{title}}.

Usage:
    uv run python src/main.py [--verbose]
"""

import argparse
import logging

logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse the command line.

    Args:
        argv (list[str] | None): Arguments without the program name; None reads sys.argv.

    Returns:
        argparse.Namespace: The parsed arguments.
    """
    parser = argparse.ArgumentParser(description="{{description_escaped}}")
    parser.add_argument("--verbose", action="store_true", help="log debug messages")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the application.

    Args:
        argv (list[str] | None): Arguments without the program name; None reads sys.argv.

    Returns:
        int: Exit code, 0 on success.
    """
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger.info("Started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
