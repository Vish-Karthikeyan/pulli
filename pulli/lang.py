"""The pulli language: lexer, parser and interpreter.

A program has three parts, in any order:

  name "Anklets of Krishna"                    # optional title

  let C = [ . ]                                # a named array
  def M(1) = [ . ]                             # a recursive dot grammar,
  def M(n) = pad(M(n-1), w(M(n-1)), 1) / ...   #   with base cases first

  draw sikku                                   # how to draw the line
  draw rules                                   #   or a list of rules:
    circle a                                   #   (indented lines)
    join a b

  render M(3)                                  # what to draw

Array expressions:
  [ . _ a ; _ . _ ]   literal: "." dot, "_" blank, a letter = labelled dot,
                      rows separated by ";"
  x | y               column catenation (side by side; equal heights)
  x / y               row catenation (stacked; equal widths)
  x + y               superimposition (equal sizes)
  blank(w, h)  dots(w, h)  hrep(x, k)  vrep(x, k)  mirror(x)  flip(x)
  turn(x)  rotate(x)  pad(x, w, h)  label(x, a)
Integer expressions (sizes and counts): numbers, n, w(x), h(x), + - *, ( ).
Precedence, lowest first: +, /, |.
"""

import re
from . import arrays as A
from .arrays import PulliError

TOKEN = re.compile(r"""
    (?P<ws>[ \t]+) | (?P<str>"[^"]*") | (?P<int>\d+) | (?P<name>[A-Za-z][A-Za-z0-9_]*)
  | (?P<sym>[()\[\],;=+\-*/|._])
""", re.X)


def tokenize(line, lineno):
    out, pos = [], 0
    while pos < len(line):
        m = TOKEN.match(line, pos)
        if not m:
            raise PulliError(f"line {lineno}: unexpected character {line[pos]!r}")
        pos = m.end()
        kind = m.lastgroup
        if kind != "ws":
            out.append((kind, m.group()))
    return out


class Parser:
    def __init__(self, toks, lineno):
        self.t, self.i, self.lineno = toks, 0, lineno

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else (None, None)

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, val):
        kind, v = self.next()
        if v != val:
            raise PulliError(f"line {self.lineno}: expected {val!r}, found {v!r}")

    def done(self):
        if self.i != len(self.t):
            raise PulliError(f"line {self.lineno}: unexpected {self.peek()[1]!r}")

    # ---- array expressions: AST nodes are tuples ----
    def array(self):
        node = self.rowcat()
        while self.peek()[1] == "+":
            self.next()
            node = ("+", node, self.rowcat())
        return node

    def rowcat(self):
        node = self.colcat()
        while self.peek()[1] == "/":
            self.next()
            node = ("/", node, self.colcat())
        return node

    def colcat(self):
        node = self.primary()
        while self.peek()[1] == "|":
            self.next()
            node = ("|", node, self.primary())
        return node

    INT_ARGS = {"blank": "ii", "dots": "ii", "hrep": "ai", "vrep": "ai", "mirror": "a",
                "flip": "a", "turn": "a", "rotate": "a", "pad": "aii", "label": "al"}

    def primary(self):
        kind, v = self.peek()
        if v == "(":
            self.next()
            node = self.array()
            self.expect(")")
            return node
        if v == "[":
            return self.literal()
        if kind == "name":
            self.next()
            if self.peek()[1] != "(":
                return ("var", v)
            self.next()
            if v in self.INT_ARGS:
                args = []
                for k, sig in enumerate(self.INT_ARGS[v]):
                    if k:
                        self.expect(",")
                    if sig == "a":
                        args.append(self.array())
                    elif sig == "i":
                        args.append(self.integer())
                    else:
                        lk, lv = self.next()
                        if lk != "name" and lv != ".":
                            raise PulliError(f"line {self.lineno}: label() needs a letter")
                        args.append(lv)
                self.expect(")")
                return ("fn", v, args)
            arg = self.integer()
            self.expect(")")
            return ("call", v, arg)
        raise PulliError(f"line {self.lineno}: expected an array, found {v!r}")

    def literal(self):
        self.expect("[")
        rows, row = [], []
        while True:
            kind, v = self.next()
            if v == "]":
                break
            if v == ";":
                rows.append(row)
                row = []
            elif v in (".", "_") or kind == "name":
                row.append(v)
            else:
                raise PulliError(f"line {self.lineno}: unexpected {v!r} in an array literal")
        rows.append(row)
        return ("lit", A.make(rows))

    # ---- integer expressions ----
    def integer(self):
        node = self.term()
        while self.peek()[1] in ("+", "-"):
            op = self.next()[1]
            node = (op, node, self.term())
        return node

    def term(self):
        node = self.factor()
        while self.peek()[1] == "*":
            self.next()
            node = ("*", node, self.factor())
        return node

    def factor(self):
        kind, v = self.next()
        if kind == "int":
            return ("int", int(v))
        if v == "(":
            node = self.integer()
            self.expect(")")
            return node
        if v in ("w", "h") and self.peek()[1] == "(":
            self.next()
            arr = self.array()
            self.expect(")")
            return (v, arr)
        if kind == "name":
            return ("ivar", v)
        raise PulliError(f"line {self.lineno}: expected a number, found {v!r}")


class Program:
    def __init__(self):
        self.title = None
        self.lets = {}
        self.defs = {}           # name -> list of (base_int_or_None, param, ast)
        self.draw = ("sikku", {})
        self.render = None
        self._memo = {}

    # ---- evaluation ----
    def ev(self, node, env):
        op = node[0]
        if op == "lit":
            return node[1]
        if op == "var":
            if node[1] not in self.lets:
                raise PulliError(f"unknown array {node[1]!r}")
            return self.ev(self.lets[node[1]], {})
        if op in ("|", "/", "+"):
            a, b = self.ev(node[1], env), self.ev(node[2], env)
            return {"|": A.column_cat, "/": A.row_cat, "+": A.superimpose}[op](a, b)
        if op == "fn":
            name, args = node[1], node[2]
            vals = []
            for sig, arg in zip(self.INT_SIG[name], args):
                vals.append(self.ev(arg, env) if sig == "a" else self.iv(arg, env) if sig == "i" else arg)
            fn = {"blank": A.blank, "dots": A.dots, "hrep": A.hrep, "vrep": A.vrep, "mirror": A.mirror,
                  "flip": A.flip, "turn": A.turn, "rotate": A.rotate, "pad": A.pad, "label": A.relabel}[name]
            return fn(*vals)
        if op == "call":
            return self.call(node[1], self.iv(node[2], env))
        raise PulliError(f"internal error: {op}")

    INT_SIG = Parser.INT_ARGS

    def iv(self, node, env):
        op = node[0]
        if op == "int":
            return node[1]
        if op == "ivar":
            if node[1] not in env:
                raise PulliError(f"unknown number {node[1]!r}")
            return env[node[1]]
        if op in ("w", "h"):
            a = self.ev(node[1], env)
            return A.width(a) if op == "w" else A.height(a)
        a, b = self.iv(node[1], env), self.iv(node[2], env)
        return {"+": a + b, "-": a - b, "*": a * b}[op]

    def call(self, name, n):
        if name not in self.defs:
            raise PulliError(f"unknown grammar {name!r}")
        if n < 1:
            raise PulliError(f"{name}({n}): sizes start at 1")
        key = (name, n)
        if key not in self._memo:
            rules = self.defs[name]
            for base, param, ast in rules:
                if base == n:
                    self._memo[key] = self.ev(ast, {})
                    break
            else:
                general = [r for r in rules if r[0] is None]
                if not general:
                    raise PulliError(f"{name}({n}) has no matching rule")
                _, param, ast = general[0]
                self._memo[key] = self.ev(ast, {param: n})
        return self._memo[key]

    def result(self, n=None):
        """The array to draw. n overrides the size in `render NAME(k)`."""
        if self.render is None:
            raise PulliError("the program has no `render` line")
        node = self.render
        if n is not None:
            if node[0] != "call":
                raise PulliError("--size works only with `render NAME(k)`")
            node = ("call", node[1], ("int", n))
        return self.ev(node, {})


DRAW_RULES = {"circle": 1, "diamond": 1, "join": 2}


def parse(source):
    prog = Program()
    lines = source.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i].split("#", 1)[0].rstrip()
        lineno = i + 1
        i += 1
        if not raw.strip():
            continue
        toks = tokenize(raw, lineno)
        head = toks[0][1]
        p = Parser(toks[1:], lineno)
        if head == "name":
            kind, v = p.next()
            if kind != "str":
                raise PulliError(f"line {lineno}: name needs a quoted title")
            prog.title = v.strip('"')
            p.done()
        elif head == "let":
            kind, v = p.next()
            p.expect("=")
            prog.lets[v] = p.array()
            p.done()
        elif head == "def":
            kind, name = p.next()
            p.expect("(")
            k, arg = p.next()
            p.expect(")")
            p.expect("=")
            ast = p.array()
            p.done()
            base, param = (int(arg), None) if k == "int" else (None, arg)
            prog.defs.setdefault(name, []).append((base, param, ast))
        elif head == "render":
            prog.render = p.array()
            p.done()
        elif head == "draw":
            kind, mode = p.next()
            if mode == "sikku":
                opts = {}
                while p.peek()[0]:
                    k2, key = p.next()
                    k3, val = p.next()
                    opts[key] = int(val)
                prog.draw = ("sikku", opts)
            elif mode == "rules":
                p.done()
                rules = []
                while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                    body = lines[i].split("#", 1)[0].strip()
                    i += 1
                    if not body:
                        continue
                    words = body.split()
                    verb = words[0]
                    if verb not in DRAW_RULES or len(words) - 1 != DRAW_RULES[verb]:
                        raise PulliError(f"line {i}: unknown draw rule {body!r} "
                                         "(use: circle L | diamond L | join L1 L2)")
                    rules.append((verb, words[1:]))
                prog.draw = ("rules", rules)
            else:
                raise PulliError(f"line {lineno}: draw must be `sikku` or `rules`")
        else:
            raise PulliError(f"line {lineno}: unknown statement {head!r}")
    return prog
