"""Symbolic constructions for three points in the Cartesian plane."""
import ast
from dataclasses import dataclass
import sympy as s

x, y = s.symbols('x y', real=True)
AX, AY, BX, BY, CX, CY = s.symbols('A_x A_y B_x B_y C_x C_y', real=True)
BASE = (AX, AY, BX, BY, CX, CY)


def parse_coordinate(text):
    """Parse arithmetic and square roots without evaluating arbitrary Python."""
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return s.Rational(str(node.value))
        if isinstance(node, ast.Name) and node.id not in ('x', 'y'):
            return s.Symbol(node.id, real=True)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
            left, right = visit(node.left), visit(node.right)
            return {ast.Add: lambda: left + right, ast.Sub: lambda: left - right,
                    ast.Mult: lambda: left * right, ast.Div: lambda: left / right,
                    ast.Pow: lambda: left ** right}[type(node.op)]()
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ('sqrt', 'Abs') and len(node.args) == 1 and not node.keywords):
            value = visit(node.args[0])
            return s.sqrt(value) if node.func.id == 'sqrt' else s.Abs(value)
        raise ValueError('Use numbers, variable names, +, -, *, /, ** and sqrt(...). x and y are reserved.')
    try:
        result = visit(ast.parse(text.strip().replace('^', '**'), mode='eval').body)
        if result.has(s.zoo, s.oo, -s.oo, s.nan) or result.is_real is False:
            raise ValueError('Coordinates must be finite real expressions.')
        return result
    except (SyntaxError, TypeError, ZeroDivisionError) as exc:
        raise ValueError('Invalid coordinate expression.') from exc


def line(p, q):
    return s.expand((p[1]-q[1])*x + (q[0]-p[0])*y + p[0]*q[1]-q[0]*p[1])


def distance(p, q):
    return s.sqrt((p[0]-q[0])**2 + (p[1]-q[1])**2)


def perpendicular_bisector(p, q):
    return s.expand(2*(q[0]-p[0])*x + 2*(q[1]-p[1])*y + p[0]**2+p[1]**2-q[0]**2-q[1]**2)


def circumcenter(a, b, c):
    d = 2*(a[0]*(b[1]-c[1])+b[0]*(c[1]-a[1])+c[0]*(a[1]-b[1]))
    aa, bb, cc = sum(t*t for t in a), sum(t*t for t in b), sum(t*t for t in c)
    return ((aa*(b[1]-c[1])+bb*(c[1]-a[1])+cc*(a[1]-b[1]))/d,
            (aa*(c[0]-b[0])+bb*(a[0]-c[0])+cc*(b[0]-a[0]))/d)


@dataclass
class Result:
    title: str
    expressions: list
    note: str
    equation: bool = False


def construct(kind):
    a, b, c = (AX, AY), (BX, BY), (CX, CY)
    if kind == 'Line through A and B':
        return Result('Line AB', [line(a,b)], 'Requires A and B to be distinct.', True)
    if kind == 'Perpendicular bisector of AB':
        return Result('Perpendicular bisector of AB', [perpendicular_bisector(a,b)], 'Requires A and B to be distinct.', True)
    if kind == 'Midpoint of AB':
        return Result('Midpoint of AB', [(AX+BX)/2, (AY+BY)/2], '')
    if kind == 'Centroid':
        return Result('Centroid', [(AX+BX+CX)/3, (AY+BY+CY)/3], '')
    if kind in ('Circumcenter', 'Circumcircle', 'Orthocenter'):
        u, v = circumcenter(a,b,c)
        note = 'Requires A, B and C to be non-collinear.'
        if kind == 'Circumcenter':
            return Result(kind, [u,v], note)
        if kind == 'Orthocenter':
            return Result(kind, [AX+BX+CX-2*u, AY+BY+CY-2*v], note)
        return Result(kind, [(x-u)**2+(y-v)**2-((AX-u)**2+(AY-v)**2)], note, True)
    if kind == 'Excenter':
        wa, wb, wc = distance(b,c), distance(a,c), distance(a,b)
        return Result(kind, [(wa*AX-wb*BX-wc*CX)/(wa-wb-wc), (wa*AY-wb*BY-wc*CY)/(wa-wb-wc)], 'Requires a non-degenerate triangle; the first point selects the opposite excircle.')
    if kind == 'Incenter':
        wa, wb, wc = distance(b,c), distance(a,c), distance(a,b)
        return Result(kind, [(wa*AX+wb*BX+wc*CX)/(wa+wb+wc), (wa*AY+wb*BY+wc*CY)/(wa+wb+wc)], 'Requires a non-degenerate triangle.')
    if kind in ('Internal angle bisector at A', 'External angle bisector at A'):
        # Equal signed distances from the lines AB and AC; the plus sign is internal.
        ab, ac = distance(a,b), distance(a,c)
        sign = 1 if kind.startswith('Internal') else -1
        expr = line(a,b)/ab + sign*line(a,c)/ac
        return Result(kind, [expr], 'Requires A, B and C to be non-collinear.', True)
    raise ValueError('Unknown construction')


def evaluate(kind, coordinates, expanded=False):
    values = [parse_coordinate(t) for t in coordinates]
    if len(values) != 6:
        raise ValueError('Enter all six coordinates.')
    subs = dict(zip(BASE, values))
    a, b, c = (values[0:2], values[2:4], values[4:6])
    same_ab = all(s.simplify(a[i]-b[i]) == 0 for i in (0,1))
    determinant = s.simplify((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    if kind in ('Line through A and B', 'Perpendicular bisector of AB') and same_ab:
        raise ValueError('A and B must be distinct for this construction.')
    if kind in ('Circumcenter', 'Circumcircle', 'Orthocenter', 'Incenter', 'Excenter', 'Internal angle bisector at A', 'External angle bisector at A') and determinant == 0:
        raise ValueError('A, B and C must be non-collinear for this construction.')
    result = construct(kind)
    if expanded:
        result.expressions = [s.expand(expr.subs(subs, simultaneous=True)) for expr in result.expressions]
    return result, values
