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
        self.assertIn('x_D', str(entries[4].compact))

    def test_geogebra_names_and_existing_aliases(self):
        prefix = 'A=(0,0)\nB=(4,0)\nC=(0,3)\n'
        for first, second in [('Circle(A,B,C)', 'Circumcircle(A,B,C)'),
                              ('AngularBisector(A,B,C)', 'InternalAngleBisector(A,B,C)'),
                              ('AngularBisector(A,B,C)', 'AngleBisector(A,B,C)')]:
            a = build(prefix + 'D=' + first)[-1]
            b = build(prefix + 'D=' + second)[-1]
            self.assertEqual(a.kind, b.kind)
            self.assertEqual(a.expanded, b.expanded)
        lines = prefix + 'L=Line(A,B)\nM=PerpendicularBisector(A,B)\n'
        self.assertEqual(build(lines+'P=Intersect(L,M)')[-1].expanded,
                         build(lines+'P=Intersection(L,M)')[-1].expanded)

    def test_invalid(self):
        for text in ['D=Incenter(A,B,C)', 'A=(0,0)\nA=(1,1)', 'A=(0,0)\nB=Line(A,A)', 'A=(0,0)\nB=Midpoint(A,missing)', 'A=(0,0)\nB=Unknown(A)']:
            with self.subTest(text=text), self.assertRaises(ValueError): build(text)

class ExtendedConstructionTests(unittest.TestCase):
    def test_nested_lines_and_foot(self):
        from geometry import x, y
        entries = build('A=(1,2)\nB=(0,0)\nC=(4,0)\nL=line(A,line(B,C))\nM=Perpendicularline(A,line(B,C))\nF=Foot(A,B,C)')
        self.assertEqual(s.simplify(entries[3].expanded[0].subs({x: 7, y: 2})), 0)
        self.assertEqual(s.simplify(entries[4].expanded[0].subs({x: 1, y: 8})), 0)
        self.assertEqual(entries[5].expanded, (1, 0))
        with self.assertRaises(ValueError): build('A=(1,2)\nB=(0,0)\nF=Foot(A,B,B)')

    def test_line_circle_intersections(self):
        prefix = 'A=(1,0)\nB=(0,1)\nC=(-1,0)\nO=(0,0)\nH=(2,0)\nK=Circle(A,B,C)\nL=Line(O,H)\n'
        entries = build(prefix+'P=Intersect(L,K)\nQ=Intersect(L,K,1)\nR=Midpoint(Q,O)')
        self.assertEqual(entries[-3].kind, 'points')
        self.assertEqual(set(entries[-3].expanded), {(-1, 0), (1, 0)})
        self.assertEqual(entries[-2].expanded, entries[-3].expanded[0])
        self.assertEqual(entries[-1].kind, 'point')
        tangent = build(prefix+'T=Line(B,Line(O,H))\nP=Intersect(T,K)')[-1]
        self.assertEqual(tangent.expanded[0], tangent.expanded[1])
        with self.assertRaises(ValueError):
            build(prefix+'X=(0,2)\nT=Line(X,Line(O,H))\nP=Intersect(T,K)')

class ExcenterTests(unittest.TestCase):
    def test_first_argument_selects_excenter(self):
        entries = build('A=(0,0)\nB=(4,0)\nC=(0,3)\nI=Excenter(A,B,C)\nJ=excenter(B,A,C)\nK=Excenter(A,C,B)')
        self.assertEqual(entries[3].expanded, (6, 6))
        self.assertEqual(entries[4].expanded, (-2, 2))
        self.assertEqual(entries[5].expanded, entries[3].expanded)
        with self.assertRaises(ValueError):
            build('A=(0,0)\nB=(1,0)\nC=(2,0)\nI=Excenter(A,B,C)')

class CircleOperationsTests(unittest.TestCase):
    def setUp(self):
        self.prefix = ('A=(1,0)\nB=(0,1)\nC=(-1,0)\n'
                       'D=(4,0)\nE=(3,1)\nF=(2,0)\n'
                       'K=Circle(A,B,C)\nJ=Circle(D,E,F)\nP=(3,0)\n')

    def test_point_tangents(self):
        from geometry import x, y
        result = build(self.prefix+'T=Tangent(P,K)\nL=Tangent(P,K,1)')
        self.assertEqual(result[-2].kind, 'lines')
        for equation in result[-2].expanded:
            self.assertEqual(s.simplify(equation.subs({x:3,y:0})), 0)
            a, b = s.expand(equation).coeff(x), s.expand(equation).coeff(y)
            c = equation.subs({x:0,y:0})
            self.assertEqual(s.simplify(c*c-a*a-b*b), 0)
        self.assertEqual(result[-1].expanded[0], result[-2].expanded[0])
        with self.assertRaises(ValueError):
            build(self.prefix+'O=(0,0)\nT=Tangent(O,K)')

    def test_common_tangents(self):
        from geometry import x, y
        entries = build(self.prefix+'T=Tangent(K,J,"internal")\nU=Tangent(K,J,"external",1)')
        for equation in (*entries[-2].expanded, *entries[-1].expanded):
            a, b = s.expand(equation).coeff(x), s.expand(equation).coeff(y)
            for cx in (0,3):
                value = equation.subs({x:cx,y:0})
                self.assertEqual(s.simplify(value*value-a*a-b*b), 0)
        with self.assertRaises(ValueError):
            build(self.prefix+'T=Tangent(K,K,"internal")')

    def test_circle_intersections_and_second(self):
        prefix = ('A=(1,0)\nB=(0,1)\nC=(-1,0)\nD=(2,0)\nE=(1,1)\nF=(0,0)\n'
                  'K=Circle(A,B,C)\nJ=Circle(D,E,F)\n')
        entries = build(prefix+'P=Intersect(K,J)\nQ=Intersect(K,J,1)\nR=SecondIntersect(K,J,Q)')
        self.assertEqual(s.simplify(entries[-1].expanded[0]-entries[-3].expanded[1][0]), 0)
        self.assertEqual(s.simplify(entries[-1].expanded[1]-entries[-3].expanded[1][1]), 0)
        with self.assertRaises(ValueError):
            build(prefix+'X=(4,4)\nR=SecondIntersect(K,J,X)')
        with self.assertRaises(ValueError):
            build(self.prefix+'X=Intersect(K,J)')

class PredicateAndCircleTests(unittest.TestCase):
    def test_predicates(self):
        source = ('A=(0,0)\nB=(1,0)\nC=(0,1)\nD=(1,1)\n'
                  'L=Line(A,B)\nM=Line(A,C)\nN=Line(A,D)\n'
                  'P=IsPerpendicular(L,M)\nQ=IsCollinear(A,B,C)\n'
                  'R=IsConcyclic(A,B,C,D)\nS=IsConcurrent(L,M,N)')
        result = build(source)
        self.assertEqual([p.expanded[0] for p in result[-4:]], [s.true,s.false,s.true,s.true])
        lines = build('A=(0,0)\nB=(1,0)\nC=(0,1)\nD=(1,1)\nL=Line(A,B)\nM=Line(C,D)\nN=Line(A,B)\nT=IsConcurrent(L,M,N)')
        self.assertEqual(lines[-1].expanded[0], s.false)
        symbolic = build('A=(0,0)\nB=(1,0)\nC=(u,v)\nT=IsCollinear(A,B,C)')[-1]
        self.assertIsInstance(symbolic.expanded[0], s.Equality)

    def test_circle_tangent_and_second(self):
        source = ('O=(0,0)\nA=(1,0)\nB=(-1,0)\nK=Circle(O,A)\n'
                  'L=Line(A,B)\nT=TangentAt(A,K)\nP=IsTangent(T,K)\nQ=SecondIntersect(L,K,A)')
        result = build(source)
        self.assertEqual(result[-2].expanded[0], s.true)
        self.assertEqual(result[-1].expanded, (-1,0))
        self.assertEqual(build('O=(0,0)\nK=Circle(O,2)')[-1].kind, 'circle')
        with self.assertRaises(ValueError): build('O=(0,0)\nK=Circle(O,-2)')

class CompactEvaluationTests(unittest.TestCase):
    def test_chained_compact_keeps_named_objects(self):
        entries = build('A=(0,0)\nB=(4,0)\nC=(0,3)\nD=Midpoint(A,B)\nL=Line(D,C)\nK=Circle(A,B,C)\nP=Intersect(L,K,1)', compact=True)
        self.assertEqual(entries[3].name, 'D')
        self.assertIn('x_D', str(entries[4].compact))
        intersection = str(entries[-1].compact)
        self.assertIn('a_L', intersection)
        self.assertIn('r_K', intersection)
        self.assertNotIn('x_D', intersection)
        self.assertEqual(build('A=(0,0)\nB=(4,0)\nD=Midpoint(A,B)')[-1].expanded, (2,0))
