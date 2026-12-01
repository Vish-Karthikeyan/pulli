import unittest
from pulli import parse, run, PulliError
from pulli import arrays as A
from pulli.draw import sikku


class Arrays(unittest.TestCase):
    def test_catenation_rules(self):
        a = A.dots(2, 1)
        self.assertEqual(A.show(A.column_cat(a, a)), ". . . .")
        self.assertEqual(A.height(A.row_cat(a, a)), 2)
        with self.assertRaises(PulliError):
            A.column_cat(a, A.dots(1, 2))      # heights differ
        with self.assertRaises(PulliError):
            A.row_cat(a, A.dots(3, 1))         # widths differ

    def test_superimpose(self):
        x = A.make([[".", "_"]]); y = A.make([["_", "a"]])
        self.assertEqual(A.show(A.superimpose(x, y)), ". a")


class Language(unittest.TestCase):
    def test_recursive_cross(self):
        src = open("examples/anklets.pulli").read()
        prog = parse(src)
        self.assertEqual(A.show(prog.result(2)), "_ . _\n. . .\n_ . _")
        self.assertEqual(len(A.cells(prog.result(3))), 21)

    def test_diamond_rows(self):
        prog = parse(open("examples/scissors.pulli").read())
        rows = [sum(c != "_" for c in r) for r in prog.result(3)]
        self.assertEqual(rows, [1, 3, 5, 3, 1])

    def test_errors_are_reported(self):
        with self.assertRaises(PulliError):
            parse("let X = [ . ] | [ . ; . ]\nrender X").result()
        with self.assertRaises(PulliError):
            parse("render Y(2)").result()


class Sikku(unittest.TestCase):
    def test_single_closed_line_visits_every_crossing(self):
        cells = A.cells(A.dots(4, 3))
        path = sikku(cells.keys())
        self.assertEqual(len(path), 4 * len(cells))   # one line through all 4n segments

    def test_examples_render(self):
        for f in ["vine-creeper", "mountain-top", "scissors", "kooja", "anklets", "lotus"]:
            svg = run(open(f"examples/{f}.pulli").read())
            self.assertTrue(svg.startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
