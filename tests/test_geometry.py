import unittest
import sympy as s
from geometry import evaluate, parse_coordinate, x, y

class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.coords = ['0', '0', '4', '0', '0', '3']

    def result(self, kind):
        return evaluate(kind, self.coords, True)[0].expressions

    def test_centers_and_circle(self):
        self.assertEqual(self.result('Circumcenter'), [2, s.Rational(3,2)])
        self.assertEqual(self.result('Centroid'), [s.Rational(4,3), 1])
        self.assertEqual(self.result('Orthocenter'), [0, 0])
        self.assertEqual(self.result('Incenter'), [1, 1])
        self.assertEqual(s.expand(self.result('Circumcircle')[0]), x*x+y*y-4*x-3*y)

    def test_bisectors(self):
        internal = self.result('Internal angle bisector at A')[0]
        external = self.result('External angle bisector at A')[0]
        self.assertEqual(s.simplify(internal.subs({x:1,y:1})), 0)
        self.assertEqual(s.simplify(external.subs({x:1,y:-1})), 0)
        self.assertEqual(self.result('Perpendicular bisector of AB')[0].subs({x:2,y:7}), 0)

    def test_substitution_matches_compact(self):
        coords = ['a+1', '0', 'b', '0', '0', 'c']
        compact, values = evaluate('Centroid', coords)
        expanded, _ = evaluate('Centroid', coords, True)
        from geometry import BASE
        for a, b in zip(compact.expressions, expanded.expressions):
            self.assertEqual(s.expand(a.subs(dict(zip(BASE, values)), simultaneous=True)-b), 0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): parse_coordinate('__import__("os").system("true")')
        with self.assertRaises(ValueError): parse_coordinate('x')
        with self.assertRaises(ValueError): evaluate('Circumcircle', ['0','0','1','0','2','0'])
        with self.assertRaises(ValueError): evaluate('Line through A and B', ['0','0','0','0','2','0'])

if __name__ == '__main__': unittest.main()
