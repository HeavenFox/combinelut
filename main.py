"""Combine and invert .cube LUT files into a single output LUT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import colour


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments.

    Positional arguments are LUT file paths optionally followed by ``-1``
    to indicate inversion.  For example::

        python main.py lut1.cube lut2.cube -1 lut3.cube

    applies *lut1* forward, *lut2* inverted, then *lut3* forward.
    """

    parser = argparse.ArgumentParser(
        description="Combine and optionally invert .cube LUT files.",
        epilog=(
            "Example:\n"
            "  python main.py lut1.cube lut2.cube -1 lut3.cube "
            "--output result.cube --size 65\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help=(
            "LUT file paths, each optionally followed by -1 to invert. "
            "Example: lut1.cube lut2.cube -1 lut3.cube"
        ),
    )
    parser.add_argument(
        "--output",
        "-o",
        default="result.cube",
        help="Output .cube file path (default: result.cube)",
    )
    parser.add_argument(
        "--size",
        "-s",
        type=int,
        default=65,
        help="Output LUT grid size (default: 65)",
    )
    return parser.parse_args(argv)


def build_lut_sequence(
    tokens: list[str],
) -> list[tuple[Path, bool]]:
    """Turn the raw positional tokens into a list of ``(path, invert)`` pairs.

    A token of ``-1`` after a file path marks that LUT for inversion.
    """

    luts: list[tuple[Path, bool]] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token == "-1":
            print(f"Error: unexpected '-1' without a preceding LUT file.", file=sys.stderr)
            sys.exit(1)
        path = Path(token)
        if not path.is_file():
            print(f"Error: file not found: {path}", file=sys.stderr)
            sys.exit(1)
        # Check if the next token is the inversion flag.
        invert = (i + 1 < len(tokens)) and (tokens[i + 1] == "-1")
        luts.append((path, invert))
        i += 2 if invert else 1
    return luts


def extract_lut3d(lut: object, path: Path) -> colour.LUT3D:
    """Extract a ``LUT3D`` from whatever ``read_LUT`` returned.

    Handles ``LUT3D``, ``LUTSequence`` (takes the last ``LUT3D`` inside),
    ``LUT1D``, and ``LUT3x1D``.
    """

    if isinstance(lut, colour.LUT3D):
        return lut

    if isinstance(lut, colour.LUTSequence):
        for item in reversed(lut):
            if isinstance(item, colour.LUT3D):
                return item
        # Fall through – no LUT3D found in the sequence.

    if isinstance(lut, (colour.LUT1D, colour.LUT3x1D)):
        print(
            f"Warning: {path} is a 1-D LUT; converting to 3-D for combination.",
            file=sys.stderr,
        )
        return lut  # colour 1-D LUTs still support apply(); keep as-is.

    print(
        f"Error: {path} does not contain a usable 3-D LUT.",
        file=sys.stderr,
    )
    sys.exit(1)


def combine_luts(
    lut_specs: list[tuple[Path, bool]],
    size: int,
) -> colour.LUT3D:
    """Combine LUTs by sequentially applying them to a linear identity table."""

    # Start with an identity grid of shape (size, size, size, 3).
    table = colour.LUT3D.linear_table(size)

    for path, invert in lut_specs:
        lut = colour.read_LUT(str(path))
        lut = extract_lut3d(lut, path)

        if invert:
            lut = lut.invert(sigma=0, size=lut.size)

        # Flatten to (N, 3), apply, then reshape back.
        shape = table.shape
        flat = table.reshape(-1, 3)
        flat = lut.apply(flat)
        table = flat.reshape(shape)

    return colour.LUT3D(table=table, name="Combined LUT")


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    lut_specs = build_lut_sequence(args.inputs)

    if not lut_specs:
        print("Error: no LUT files specified.", file=sys.stderr)
        sys.exit(1)

    print(f"Combining {len(lut_specs)} LUT(s) → {args.output}  (grid size {args.size})")
    for path, invert in lut_specs:
        tag = " [inverted]" if invert else ""
        print(f"  • {path}{tag}")

    result = combine_luts(lut_specs, args.size)
    colour.write_LUT(result, args.output)
    print(f"Done. Wrote {args.output}")


if __name__ == "__main__":
    main()
