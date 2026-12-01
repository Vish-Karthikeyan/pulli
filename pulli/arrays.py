"""Dot arrays and the operations on them.

An array is a tuple of rows; each cell is "_" (blank), "." (an unlabelled dot)
or a label such as "a" (a labelled dot). The operations follow Siromoney,
Siromoney & Krithivasan, "Array Grammars and Kolam" (1974): column catenation,
row catenation and superimposition, plus the reflections the paper uses.
"""

BLANK = "_"
DOT = "."


class PulliError(Exception):
    """An error in a pulli program or in applying an operation."""


def make(rows):
    rows = tuple(tuple(r) for r in rows)
    if not rows or not rows[0]:
        raise PulliError("an array must have at least one row and one column")
    if any(len(r) != len(rows[0]) for r in rows):
        raise PulliError("every row of an array literal must have the same length")
    return rows


def width(a):
    return len(a[0])


def height(a):
    return len(a)


def column_cat(a, b):
    """a | b : place b to the right of a. Defined only when heights match."""
    if height(a) != height(b):
        raise PulliError(f"'|' needs equal heights, got {height(a)} and {height(b)}")
    return tuple(ra + rb for ra, rb in zip(a, b))


def row_cat(a, b):
    """a / b : place b below a. Defined only when widths match."""
    if width(a) != width(b):
        raise PulliError(f"'/' needs equal widths, got {width(a)} and {width(b)}")
    return a + b


def superimpose(a, b):
    """a + b : overlay two arrays of the same size; a dot wins over a blank."""
    if (width(a), height(a)) != (width(b), height(b)):
        raise PulliError(f"'+' needs equal sizes, got {width(a)}x{height(a)} and {width(b)}x{height(b)}")
    out = []
    for ra, rb in zip(a, b):
        row = []
        for x, y in zip(ra, rb):
            if x != BLANK and y != BLANK and x != y:
                raise PulliError(f"'+' would overlay two different dots ({x!r} and {y!r})")
            row.append(x if x != BLANK else y)
        out.append(tuple(row))
    return tuple(out)


def blank(w, h):
    return make([[BLANK] * w for _ in range(h)])


def dots(w, h, label=DOT):
    return make([[label] * w for _ in range(h)])


def hrep(a, k):
    """Repeat a k times side by side."""
    if k < 1:
        raise PulliError("hrep needs a count of at least 1")
    out = a
    for _ in range(k - 1):
        out = column_cat(out, a)
    return out


def vrep(a, k):
    """Repeat a k times, stacked."""
    if k < 1:
        raise PulliError("vrep needs a count of at least 1")
    out = a
    for _ in range(k - 1):
        out = row_cat(out, a)
    return out


def mirror(a):
    """Reflect left to right (about the vertical axis)."""
    return tuple(tuple(reversed(r)) for r in a)


def flip(a):
    """Reflect top to bottom (about the horizontal axis)."""
    return tuple(reversed(a))


def turn(a):
    """Half-turn (rotate 180 degrees)."""
    return flip(mirror(a))


def rotate(a):
    """Quarter-turn clockwise."""
    return tuple(tuple(a[height(a) - 1 - j][i] for j in range(height(a))) for i in range(width(a)))


def pad(a, w, h):
    """Centre a in a w x h field of blanks."""
    if w < width(a) or h < height(a):
        raise PulliError("pad cannot make an array smaller")
    left = (w - width(a)) // 2
    top = (h - height(a)) // 2
    out = [[BLANK] * w for _ in range(h)]
    for j, r in enumerate(a):
        for i, c in enumerate(r):
            out[top + j][left + i] = c
    return make(out)


def relabel(a, label):
    """Give every dot in a the same label."""
    return tuple(tuple(label if c != BLANK else BLANK for c in r) for r in a)


def cells(a):
    """{(col, row): label} for every dot."""
    return {(i, j): c for j, r in enumerate(a) for i, c in enumerate(r) if c != BLANK}


def show(a):
    return "\n".join(" ".join(r) for r in a)
