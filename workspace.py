"""Named, immutable construction results for building later constructions."""
from dataclasses import dataclass
import re
import sympy as s
from geometry import evaluate, x, y

LINE_KINDS = {'Line through A and B', 'Perpendicular bisector of AB',
              'Internal angle bisector at A', 'External angle bisector at A'}

@dataclass(frozen=True)
class Object:
    kind: str
    expressions: tuple
    source: str

class Workspace:
    def __init__(self):
        self.objects = {}

    def add(self, name, obj):
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', name):
            raise ValueError('Use a name starting with a letter, followed by letters, numbers or underscores.')
        if name in self.objects:
            raise ValueError('That object name already exists. Choose another name.')
        self.objects[name] = obj

    def construct(self, name, kind, coordinates):
        result, _ = evaluate(kind, coordinates, True)
        object_type = 'line' if kind in LINE_KINDS else ('circle' if result.equation else 'point')
        obj = Object(object_type, tuple(result.expressions), kind)
        self.add(name, obj)
        return obj

    def intersection(self, name, first, second):
        if first == second:
            raise ValueError('Choose two different lines.')
        try:
            one, two = self.objects[first], self.objects[second]
        except KeyError as exc:
            raise ValueError('Choose two saved lines.') from exc
        if one.kind != 'line' or two.kind != 'line':
            raise ValueError('Choose two saved lines.')
        f, g = one.expressions[0], two.expressions[0]
        a, b, c = f.coeff(x), f.coeff(y), f.subs({x: 0, y: 0})
        d, e, h = g.coeff(x), g.coeff(y), g.subs({x: 0, y: 0})
        determinant = s.simplify(a*e-b*d)
        if determinant == 0:
            raise ValueError('The lines do not have a unique intersection.')
        obj = Object('point', (s.cancel((b*h-c*e)/determinant),
                               s.cancel((c*d-a*h)/determinant)),
                     f'Intersection of {first} and {second} (assuming the lines are not parallel)')
        self.add(name, obj)
        return obj
