"""Command line: python -m pulli FILE [--size N] [--dots] [-o OUT.svg]"""

import argparse
import sys
from . import run, dots, PulliError


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pulli", description="Draw a kolam from a .pulli program.")
    ap.add_argument("file", help="a .pulli program")
    ap.add_argument("-n", "--size", type=int, help="override the size in `render NAME(k)`")
    ap.add_argument("-o", "--output", help="write SVG here (default: print to the terminal)")
    ap.add_argument("--dots", action="store_true", help="print the dot array as text instead of drawing")
    ap.add_argument("--px", type=int, default=400, help="SVG size in pixels (default 400)")
    args = ap.parse_args(argv)
    try:
        src = open(args.file, encoding="utf-8").read()
        if args.dots:
            print(dots(src, args.size))
            return 0
        svg = run(src, args.size, px=args.px)
    except (PulliError, OSError) as e:
        print(f"pulli: {e}", file=sys.stderr)
        return 1
    if args.output:
        open(args.output, "w", encoding="utf-8").write(svg)
    else:
        print(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
