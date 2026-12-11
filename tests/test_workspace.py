import unittest
import sympy as s
from workspace import Workspace

class WorkspaceTests(unittest.TestCase):
    def test_chain_and_intersection(self):
        w = Workspace()
        midpoint = w.construct('M', 'Midpoint of AB', ['0','0','4','0','0','3'])
        self.assertEqual(midpoint.expressions, (2, 0))
        w.construct('vertical', 'Perpendicular bisector of AB', ['0','0','4','0','0','3'])
        w.construct('horizontal', 'Line through A and B', ['0','0','4','0','0','3'])
        self.assertEqual(w.intersection('P', 'vertical', 'horizontal').expressions, (2, 0))
        chain = w.construct('N', 'Midpoint of AB', ['2','0','4','0','0','3'])
        self.assertEqual(chain.expressions, (3, 0))
        with self.assertRaises(ValueError): w.intersection('P', 'vertical', 'horizontal')
        with self.assertRaises(ValueError): w.intersection('bad', 'vertical', 'vertical')

    def test_parallel(self):
        w = Workspace()
        w.construct('a', 'Line through A and B', ['0','0','1','0','0','1'])
        w.construct('b', 'Line through A and B', ['0','1','1','1','0','0'])
        with self.assertRaises(ValueError): w.intersection('p', 'a', 'b')
