"""Command-line interface for the configuration translator."""
import argparse
import sys
from pathlib import Path

from src.translator import translate


def main(argv=None):
    """Read an input file and write XML only after successful translation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-i', '--input', required=True, type=Path)
    parser.add_argument('-o', '--output', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError('Input and output must be different files')
        result = translate(args.input.read_text(encoding='utf-8'))
        args.output.write_bytes(result)
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
