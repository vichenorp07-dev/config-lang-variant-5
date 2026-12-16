"""Command-line interface for the configuration translator."""
import argparse
import sys
from pathlib import Path

from src.translator import translate


def same_file(source, output):
    """Detect identical paths, including hard links to the source."""
    if source.resolve() == output.resolve():
        return True
    return source.exists() and output.exists() and source.samefile(output)


def main(argv=None):
    """Read an input file and write XML only after successful translation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-i', '--input', required=True, type=Path)
    parser.add_argument('-o', '--output', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if same_file(args.input, args.output):
            raise ValueError('Input and output must be different files')
        result = translate(args.input.read_text(encoding='utf-8'))
        args.output.write_bytes(result)
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
