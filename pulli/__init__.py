"""pulli: a small rule-based language for kolam.

    from pulli import run
    svg = run(open("examples/anklets.pulli").read(), n=3)
"""

from .arrays import PulliError, show
from .lang import parse
from .draw import to_svg

__version__ = "0.1.0"
__all__ = ["parse", "run", "dots", "PulliError"]


def dots(source, n=None):
    """Evaluate a program and return its dot array as text."""
    return show(parse(source).result(n))


def run(source, n=None, **svg_options):
    """Evaluate a program and return the kolam as an SVG string."""
    prog = parse(source)
    return to_svg(prog.result(n), prog.draw, title=prog.title, **svg_options)
