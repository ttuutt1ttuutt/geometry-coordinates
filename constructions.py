"""Parse and evaluate an ordered list of named geometry constructions."""
import ast
from dataclasses import dataclass
import sympy as s
from geometry import BASE, construct, evaluate, parse_coordinate, x, y
from workspace import Workspace, Object

# AngleBisector(P, Q, R) has its vertex at Q.
FUNCTIONS = {
    'Line': ('Line through A and B', 2),
    'Midpoint': ('Midpoint of AB', 2),
    'PerpendicularBisector': ('Perpendicular bisector of AB', 2),
    'Circumcircle': ('Circumcircle', 3),
    'Circumcenter': ('Circumcenter', 3),
    'Centroid': ('Centroid', 3),
    'Orthocenter': ('Orthocenter', 3),
    'Incenter': ('Incenter', 3),
    'InternalAngleBisector': ('Internal angle bisector at A', 3),
    'ExternalAngleBisector': ('External angle bisector at A', 3),
}

@dataclass
class Entry:
    name: str
    kind: str
    expanded: tuple
    compact: tuple
    definition: str
    note: str = ''


def build(source):
    objects = {}
    for number, raw in enumerate(source.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        try:
            statement = ast.parse(raw.strip(), mode='exec').body
            if len(statement) != 1 or not isinstance(statement[0], ast.Assign):
                raise ValueError('Use a definition such as A = (0, 0) or D = Incenter(A, B, C).')
            assignment = statement[0]
            if len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name):
                raise ValueError('The left side must be one object name.')
            name = assignment.targets[0].id
            if name in objects or name in ('x', 'y'):
                raise ValueError('Object names must be unique; x and y are reserved.')
            expr = assignment.value
            if isinstance(expr, ast.Tuple) and len(expr.elts) == 2:
                values = tuple(parse_coordinate(ast.unparse(e)) for e in expr.elts)
                obj = Entry(name, 'point', values, values, raw.strip())
            elif isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and not expr.keywords:
                function = expr.func.id
                if function == 'Intersection':
                    if len(expr.args) != 2 or not all(isinstance(a, ast.Name) for a in expr.args):
                        raise ValueError('Intersection requires two named lines.')
                    names = [a.id for a in expr.args]
                    if any(n not in objects or objects[n].kind != 'line' for n in names):
                        raise ValueError('Intersection requires two previously defined lines.')
                    workspace = Workspace()
                    for n in set(names):
                        workspace.add(n, Object('line', objects[n].expanded, n))
                    point = workspace.intersection(name, *names)
                    objects[name] = Entry(name, 'point', point.expressions, point.expressions, raw.strip(), 'Requires the two lines to have a unique intersection. Intersection coordinates are expanded in both views.')
                    continue
                if function not in FUNCTIONS:
                    raise ValueError(f'Unknown construction: {function}.')
                kind, count = FUNCTIONS[function]
                if len(expr.args) != count or not all(isinstance(a, ast.Name) for a in expr.args):
                    raise ValueError(f'{function} requires {count} named point arguments.')
                names = [a.id for a in expr.args]
                for n in names:
                    if n not in objects:
                        raise ValueError(f'{n} must be defined on an earlier line.')
                    if objects[n].kind != 'point':
                        raise ValueError(f'{n} must be a point.')
                if function in ('InternalAngleBisector', 'ExternalAngleBisector'):
                    names = [names[1], names[0], names[2]]
                coords = [value for n in names for value in objects[n].expanded]
                coords += [s.Integer(0)] * (6-len(coords))
                result, _ = evaluate(kind, [s.sstr(v) for v in coords], True)
                generic = construct(kind)
                symbols = [s.Symbol(f'{n}_{axis}', real=True) for n in names for axis in ('x','y')]
                compact = tuple(v.subs(dict(zip(BASE, symbols)), simultaneous=True) for v in generic.expressions)
                obj = Entry(name, 'line' if result.equation and function != 'Circumcircle' else ('circle' if result.equation else 'point'), tuple(result.expressions), compact, raw.strip(), result.note)
            else:
                raise ValueError('Use a coordinate pair or a supported construction.')
            objects[name] = obj
        except (ValueError, SyntaxError, TypeError) as exc:
            raise ValueError(f'Line {number}: {exc}') from exc
    return list(objects.values())
