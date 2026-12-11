import unittest
import sympy as s
from constructions import build
from geometry import x,y

class ConstructionTests(unittest.TestCase):
    def test_order_and_chain(self):
        entries = build('A=(0,0)\nB=(4,0)\nC=(0,3)\nD=Incenter(A,B,C)\nE=InternalAngleBisector(B,D,C)\nF=Circumcircle(A,B,C)')
        self.assertEqual([o.name for o in entries], list('ABCDEF'))
        self.assertEqual(entries[3].expanded, (1,1))
        self.assertEqual(entries[4].kind, 'line')
        self.assertEqual(s.simplify(entries[4].expanded[0].subs({x:1,y:1})), 0)
        self.assertEqual(entries[5].kind, 'circle')
        self.assertEqual(s.expand(entries[5].expanded[0]), x*x+y*y-4*x-3*y)
        self.assertIn('D_x', str(entries[4].compact))

    def test_invalid(self):
        for text in ['D=Incenter(A,B,C)', 'A=(0,0)\nA=(1,1)', 'A=(0,0)\nB=Line(A,A)', 'A=(0,0)\nB=Midpoint(A,missing)', 'A=(0,0)\nB=Unknown(A)']:
            with self.subTest(text=text), self.assertRaises(ValueError): build(text)
