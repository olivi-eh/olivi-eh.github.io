import argparse
import sys

from builder import build, watch_and_serve
from builder.log import BuildError, error


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build or preview olivi-eh.dev.')
    parser.add_argument(
        '--serve',
        '--watch',
        dest='serve',
        action='store_true',
        help='Start the local dev server and rebuild on file changes.',
    )
    parser.add_argument(
        '--allow-missing-fa',
        action='store_true',
        help='Emit an empty icon stylesheet instead of failing when vendor/fa-pro/ is absent.',
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if args.serve:
        watch_and_serve()
    else:
        try:
            build(allow_missing_fa=args.allow_missing_fa)
        except BuildError as e:
            error(e)
            sys.exit(1)


if __name__ == '__main__':
    main()
