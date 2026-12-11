"""Parse and evaluate an ordered list of named geometry constructions."""
import ast
from dataclasses import dataclass, replace
import sympy as s
from geometry import BASE, construct, evaluate, parse_coordinate, line, x, y
from workspace import Workspace, Object

# AngleBisector(P, Q, R) has its vertex at Q.
FUNCTIONS = {
    'Line': ('Line through A and B', 2),
    'Midpoint': ('Midpoint of AB', 2),
    'PerpendicularBisector': ('Perpendicular bisector of AB', 2),
    'Circumcircle': ('Circumcircle', 3),
    'Circle': ('Circumcircle', 3),
    'Circumcenter': ('Circumcenter', 3),
    'Centroid': ('Centroid', 3),
    'Orthocenter': ('Orthocenter', 3),
    'Incenter': ('Incenter', 3),
    'Excenter': ('Excenter', 3),
    'excenter': ('Excenter', 3),
    'InternalAngleBisector': ('Internal angle bisector at A', 3),
    'AngularBisector': ('Internal angle bisector at A', 3),
    'AngleBisector': ('Internal angle bisector at A', 3),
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


def _point_arg(arg, objects):
    if not isinstance(arg, ast.Name) or arg.id not in objects or objects[arg.id].kind != 'point':
        raise ValueError('Expected a previously defined point.')
    return objects[arg.id]


def _line_arg(arg, objects):
    if isinstance(arg, ast.Name) and arg.id in objects and objects[arg.id].kind == 'line':
        obj = objects[arg.id]
        # A named line may depend on earlier inputs; show its full equation in both views.
        return obj.expanded[0], obj.expanded[0]
    if (isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name)
            and arg.func.id in ('Line', 'line') and len(arg.args) == 2 and not arg.keywords):
        first, second = (_point_arg(a, objects) for a in arg.args)
        if all(s.simplify(a-b) == 0 for a, b in zip(first.expanded, second.expanded)):
            raise ValueError('A line requires distinct points.')
        compact_points = [tuple(s.Symbol(f'{axis}_{p.name}', real=True) for axis in ('x', 'y')) for p in (first, second)]
        return line(first.expanded, second.expanded), line(*compact_points)
    raise ValueError('Expected a named line or Line(B, C).')


def _coefficients(expr):
    expr = s.expand(expr)
    return expr.coeff(x), expr.coeff(y), expr.subs({x: 0, y: 0})


def _line_circle(line_expr, circle_expr):
    a, b, c = _coefficients(line_expr)
    norm = s.simplify(a*a+b*b)
    if norm == 0:
        raise ValueError('The line must be well-defined.')
    px, py = -a*c/norm, -b*c/norm
    parameter = s.Symbol('_t', real=True)
    poly = s.Poly(s.expand(circle_expr.subs({x:px-b*parameter, y:py+a*parameter})), parameter)
    if poly.degree() != 2:
        raise ValueError('The circle must be well-defined.')
    qa, qb, qc = poly.all_coeffs()
    disc = s.factor(qb*qb-4*qa*qc)
    if disc.is_negative:
        raise ValueError('The line and circle have no real intersection.')
    roots = [(-qb-s.sqrt(disc))/(2*qa), (-qb+s.sqrt(disc))/(2*qa)]
    return tuple((s.factor(px-b*r), s.factor(py+a*r)) for r in roots)


def _circle_data(expr):
    poly = s.Poly(s.expand(expr), x, y)
    coefficient = poly.coeff_monomial(x*x)
    if coefficient == 0 or s.simplify(poly.coeff_monomial(y*y)-coefficient) != 0 or poly.coeff_monomial(x*y) != 0:
        raise ValueError('Expected a well-defined circle.')
    f = s.expand(expr/coefficient)
    cx, cy = -f.coeff(x)/2, -f.coeff(y)/2
    radius_squared = s.simplify(cx*cx+cy*cy-f.subs({x:0,y:0}))
    if radius_squared.is_nonpositive:
        raise ValueError('Circle radius must be positive.')
    return cx, cy, radius_squared, f


def _radical_line(first, second):
    _, _, _, a = _circle_data(first)
    _, _, _, b = _circle_data(second)
    result = s.expand(a-b)
    u, v, _ = _coefficients(result)
    if s.simplify(u*u+v*v) == 0:
        raise ValueError('Concentric or coincident circles do not have a unique intersection pair.')
    return result


def _tangent_lines(first_center, first_radius, second_center, second_radius, internal=False):
    dx, dy = (second_center[0]-first_center[0], second_center[1]-first_center[1])
    distance_sq = s.simplify(dx*dx+dy*dy)
    if distance_sq == 0:
        raise ValueError('The centers must be distinct to define this pair of tangents.')
    offset = first_radius - (-second_radius if internal else second_radius)
    discriminant = s.simplify(distance_sq-offset*offset)
    if discriminant.is_negative:
        raise ValueError('No real tangents of this type exist.')
    result = []
    for sign in (-1, 1):
        nx = (offset*dx + sign*s.sqrt(discriminant)*(-dy))/distance_sq
        ny = (offset*dy + sign*s.sqrt(discriminant)*dx)/distance_sq
        result.append(s.factor(nx*(x-first_center[0])+ny*(y-first_center[1])-first_radius))
    return tuple(result)


def _selection(args, position):
    if len(args) == position:
        return None
    if len(args) != position+1 or not isinstance(args[position], ast.Constant) or type(args[position].value) is not int or args[position].value not in (1, 2):
        raise ValueError('The optional selection index must be 1 or 2.')
    return args[position].value-1


def _reference(obj):
    """Represent an earlier construction by named geometric components."""
    name = obj.name
    if obj.kind == 'point':
        values = tuple(s.Symbol(f'{axis}_{name}', real=True) for axis in ('x', 'y'))
    elif obj.kind == 'line':
        a, b, c = (s.Symbol(f'{axis}_{name}', real=True) for axis in ('a', 'b', 'c'))
        values = (a*x+b*y+c,)
    elif obj.kind == 'circle':
        cx, cy = (s.Symbol(f'{axis}_{name}', real=True) for axis in ('x', 'y'))
        radius = s.Symbol(f'r_{name}', positive=True)
        values = ((x-cx)**2+(y-cy)**2-radius**2,)
    else:
        return obj
    return Entry(name, obj.kind, values, obj.compact, obj.definition, obj.note)


def build(source, compact=False):
    objects = {}
    output = []
    previous = None
    for number, raw in enumerate(source.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        if previous is not None:
            obj = objects[previous]
            output.append(replace(obj, note=obj.note.replace('Intersection coordinates are expanded in both views.', '').replace('Intersection coordinates are expanded in both views', '').replace('Expanded in both views.', '').replace('tangent results are expanded in both views.', 'results use named input objects.')) if compact else obj)
            if compact:
                objects[previous] = _reference(obj)
            previous = None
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
            previous = name
            expr = assignment.value
            if isinstance(expr, ast.Tuple) and len(expr.elts) == 2:
                values = tuple(parse_coordinate(ast.unparse(e)) for e in expr.elts)
                obj = Entry(name, 'point', values, values, raw.strip())
            elif isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and not expr.keywords:
                function = expr.func.id
                if function in ('line', 'Line', 'PerpendicularLine', 'Perpendicularline') and len(expr.args) == 2 and (function in ('PerpendicularLine', 'Perpendicularline') or isinstance(expr.args[1], ast.Call) or (isinstance(expr.args[1], ast.Name) and expr.args[1].id in objects and objects[expr.args[1].id].kind == 'line')):
                    point = _point_arg(expr.args[0], objects)
                    expanded_line, compact_line = _line_arg(expr.args[1], objects)
                    def through(line_expr, xy):
                        a, b, _ = _coefficients(line_expr)
                        if s.simplify(a*a+b*b) == 0:
                            raise ValueError('The reference line must be well-defined.')
                        if function in ('PerpendicularLine', 'Perpendicularline'):
                            a, b = -b, a
                        return s.expand(a*(x-xy[0])+b*(y-xy[1]))
                    compact_point = tuple(s.Symbol(f'{axis}_{point.name}', real=True) for axis in ('x', 'y'))
                    obj = Entry(name, 'line', (through(expanded_line, point.expanded),), (through(compact_line, compact_point),), raw.strip(), 'Requires the reference line to be well-defined.')
                    objects[name] = obj
                    continue
                if function == 'Foot':
                    if len(expr.args) != 3:
                        raise ValueError('Foot requires three points.')
                    pts = [_point_arg(a, objects) for a in expr.args]
                    def foot(a, b, c):
                        dx, dy = c[0]-b[0], c[1]-b[1]
                        norm = s.simplify(dx*dx+dy*dy)
                        if norm == 0:
                            raise ValueError('B and C must be distinct.')
                        factor = ((a[0]-b[0])*dx+(a[1]-b[1])*dy)/norm
                        return (b[0]+factor*dx, b[1]+factor*dy)
                    compact_pts = [tuple(s.Symbol(f'{axis}_{p.name}', real=True) for axis in ('x','y')) for p in pts]
                    obj = Entry(name, 'point', foot(*(p.expanded for p in pts)), foot(*compact_pts), raw.strip(), 'Requires B and C to be distinct.')
                    objects[name] = obj
                    continue
                if function.lower() in ('isperpendicular', 'isparallel', 'iscollinear', 'iscollienar', 'isconcyclic', 'iscyclic', 'isconcurrent', 'istangent'):
                    predicate = function.lower()
                    args = expr.args
                    if predicate in ('iscollinear', 'iscollienar', 'isconcyclic', 'iscyclic'):
                        count = 3 if predicate in ('iscollinear', 'iscollienar') else 4
                        if len(args) != count:
                            raise ValueError(f'{function} requires {count} points.')
                        pts = [_point_arg(arg, objects).expanded for arg in args]
                        if count == 3:
                            matrix = s.Matrix([[px, py, 1] for px, py in pts])
                        else:
                            matrix = s.Matrix([[px*px+py*py, px, py, 1] for px, py in pts])
                        value = s.Eq(s.factor(matrix.det()), 0)
                        note = 'Assumes the relevant points define the intended non-degenerate configuration.'
                    elif predicate in ('isperpendicular', 'isparallel'):
                        if len(args) != 2: raise ValueError(f'{function} requires two lines.')
                        first, _ = _line_arg(args[0], objects)
                        second, _ = _line_arg(args[1], objects)
                        a,b,_ = _coefficients(first)
                        c,d,_ = _coefficients(second)
                        value = s.Eq(s.factor(a*c+b*d if predicate == 'isperpendicular' else a*d-b*c), 0)
                        note = 'Assumes both lines are well-defined.'
                    elif predicate == 'istangent':
                        if len(args) != 2: raise ValueError('IsTangent requires a line and a circle.')
                        first, _ = _line_arg(args[0], objects)
                        if not isinstance(args[1], ast.Name) or args[1].id not in objects or objects[args[1].id].kind != 'circle':
                            raise ValueError('IsTangent requires a line and a circle.')
                        cx,cy,r2,_ = _circle_data(objects[args[1].id].expanded[0])
                        a,b,c = _coefficients(first)
                        value = s.Eq(s.factor((a*cx+b*cy+c)**2-r2*(a*a+b*b)), 0)
                        note = 'Assumes a well-defined line and a real, positive-radius circle.'
                    else:
                        if len(args) != 3: raise ValueError('IsConcurrent requires three lines.')
                        lines = [_line_arg(arg, objects)[0] for arg in args]
                        coeffs = [_coefficients(v) for v in lines]
                        determinant = s.Matrix(coeffs).det()
                        a,b,_ = coeffs[0]; c,d,_ = coeffs[1]; e,f,_ = coeffs[2]
                        nonparallel = s.Or(s.Ne(a*d-b*c, 0), s.Ne(a*f-b*e, 0), s.Ne(c*f-d*e, 0))
                        value = s.And(s.Eq(s.factor(determinant),0), nonparallel)
                        note = 'Assumes all three lines are well-defined; concurrency requires a unique common point.'
                    objects[name] = Entry(name, 'predicate', (value,), (value,), raw.strip(), note)
                    continue
                if function == 'TangentAt':
                    if len(expr.args) != 2: raise ValueError('TangentAt requires a point and a circle.')
                    point = _point_arg(expr.args[0], objects)
                    arg = expr.args[1]
                    if not isinstance(arg, ast.Name) or arg.id not in objects or objects[arg.id].kind != 'circle':
                        raise ValueError('TangentAt requires a point and a circle.')
                    cx,cy,_,circle = _circle_data(objects[arg.id].expanded[0])
                    residual = s.simplify(circle.subs({x:point.expanded[0],y:point.expanded[1]}))
                    if residual.is_zero is False: raise ValueError('The point must lie on the circle.')
                    a,b = point.expanded[0]-cx, point.expanded[1]-cy
                    result = s.expand(a*(x-point.expanded[0])+b*(y-point.expanded[1]))
                    objects[name] = Entry(name, 'line', (result,), (result,), raw.strip(), 'Requires the point to lie on a positive-radius circle. Expanded in both views.')
                    continue
                if function == 'Circle' and len(expr.args) == 2:
                    center = _point_arg(expr.args[0], objects)
                    other = expr.args[1]
                    if isinstance(other, ast.Name) and other.id in objects:
                        point = _point_arg(other, objects)
                        radius_sq = sum((a-b)**2 for a,b in zip(center.expanded, point.expanded))
                    else:
                        radius = parse_coordinate(ast.unparse(other))
                        if radius.is_nonpositive: raise ValueError('The radius must be positive.')
                        radius_sq = radius**2
                    if s.simplify(radius_sq) == 0: raise ValueError('The radius must be positive.')
                    eq = (x-center.expanded[0])**2+(y-center.expanded[1])**2-radius_sq
                    objects[name] = Entry(name, 'circle', (s.expand(eq),), (s.expand(eq),), raw.strip(), 'Requires a positive radius. Expanded in both views.')
                    continue
                if function == 'Tangent':
                    if len(expr.args) < 2 or not all(isinstance(a, ast.Name) and a.id in objects for a in expr.args[:2]):
                        raise ValueError('Tangent requires a point and circle, or two circles.')
                    first, second = (objects[a.id] for a in expr.args[:2])
                    if first.kind == 'point' and second.kind == 'circle':
                        index = _selection(expr.args, 2)
                        cx, cy, radius_sq, _ = _circle_data(second.expanded[0])
                        lines = _tangent_lines(first.expanded, s.Integer(0), (cx, cy), s.sqrt(radius_sq))
                    elif first.kind == 'circle' and second.kind == 'circle':
                        if len(expr.args) < 3 or not isinstance(expr.args[2], ast.Constant) or expr.args[2].value not in ('internal', 'external'):
                            raise ValueError('For two circles specify "internal" or "external", then optionally 1 or 2.')
                        index = _selection(expr.args, 3)
                        cx, cy, r1, _ = _circle_data(first.expanded[0])
                        dx, dy, r2, _ = _circle_data(second.expanded[0])
                        lines = _tangent_lines((cx, cy), s.sqrt(r1), (dx, dy), s.sqrt(r2), expr.args[2].value == 'internal')
                    else:
                        raise ValueError('Tangent requires a point followed by a circle, or two circles.')
                    selected = (lines[index],) if index is not None else lines
                    objects[name] = Entry(name, 'line' if index is not None else 'lines', selected, selected, raw.strip(), 'Requires well-defined circles and real tangents. A repeated pair represents a single tangent; tangent results are expanded in both views.')
                    continue
                if function == 'SecondIntersect':
                    if len(expr.args) != 3 or not all(isinstance(a, ast.Name) and a.id in objects for a in expr.args):
                        raise ValueError('SecondIntersect requires two circles and a known common point.')
                    first, second, point = (objects[a.id] for a in expr.args)
                    if point.kind != 'point' or first.kind not in ('line', 'circle') or second.kind != 'circle':
                        raise ValueError('SecondIntersect requires a line or circle, a circle, and a known common point.')
                    for obj_check in (first, second):
                        residual = s.simplify(obj_check.expanded[0].subs({x:point.expanded[0], y:point.expanded[1]}))
                        if residual.is_zero is False:
                            raise ValueError('The supplied point must lie on both objects.')
                    chord = _radical_line(first.expanded[0], second.expanded[0]) if first.kind == 'circle' else first.expanded[0]
                    cx, cy, _, _ = _circle_data(second.expanded[0])
                    a, b, c = _coefficients(chord)
                    norm = s.simplify(a*a+b*b)
                    if norm == 0: raise ValueError('The intersection line must be well-defined.')
                    factor = (a*cx+b*cy+c)/norm
                    midpoint = (cx-a*factor, cy-b*factor)
                    result = tuple(s.factor(2*m-p) for m, p in zip(midpoint, point.expanded))
                    objects[name] = Entry(name, 'point', result, result, raw.strip(), 'Requires a well-defined line or non-concentric circles and the supplied point on both objects; at tangency the result coincides with it. Expanded in both views.')
                    continue
                if function in ('Intersection', 'Intersect'):
                    if len(expr.args) not in (2, 3) or not all(isinstance(a, ast.Name) for a in expr.args[:2]):
                        raise ValueError('Intersect requires two named objects and an optional intersection index.')
                    names = [a.id for a in expr.args[:2]]
                    if any(n not in objects for n in names):
                        raise ValueError('Intersect requires previously defined objects.')
                    pair = [objects[n] for n in names]
                    if all(o.kind == 'line' for o in pair):
                        if len(expr.args) != 2:
                            raise ValueError('Line–line intersection does not take an index.')
                        workspace = Workspace()
                        for n in set(names):
                            workspace.add(n, Object('line', objects[n].expanded, n))
                        point = workspace.intersection(name, *names)
                        objects[name] = Entry(name, 'point', point.expressions, point.expressions, raw.strip(), 'Requires the two lines to have a unique intersection. Intersection coordinates are expanded in both views.')
                    elif all(o.kind == 'circle' for o in pair):
                        index = _selection(expr.args, 2)
                        radical = _radical_line(pair[0].expanded[0], pair[1].expanded[0])
                        points = _line_circle(radical, pair[0].expanded[0])
                        result = points[index] if index is not None else points
                        objects[name] = Entry(name, 'point' if index is not None else 'points', result, result, raw.strip(), 'Requires non-concentric circles with real intersections. At tangency the two results coincide. Expanded in both views.')
                    elif sorted(o.kind for o in pair) == ['circle', 'line']:
                        line_obj = next(o for o in pair if o.kind == 'line')
                        circle = next(o for o in pair if o.kind == 'circle')
                        points = _line_circle(line_obj.expanded[0], circle.expanded[0])
                        if len(expr.args) == 3:
                            index = expr.args[2]
                            if not isinstance(index, ast.Constant) or type(index.value) is not int or index.value not in (1, 2):
                                raise ValueError('The intersection index must be 1 or 2.')
                            result = points[index.value-1]
                            result_kind = 'point'
                        else:
                            result = points
                            result_kind = 'points'
                        objects[name] = Entry(name, result_kind, result, result, raw.strip(), 'Requires a well-defined line and circle with real intersections. At tangency the two results coincide. Intersection coordinates are expanded in both views.')
                    else:
                        raise ValueError('Intersect supports two lines or a line and a circle.')
                    continue
                if function == 'line':
                    function = 'Line'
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
                if function in ('InternalAngleBisector', 'ExternalAngleBisector', 'AngularBisector', 'AngleBisector'):
                    names = [names[1], names[0], names[2]]
                coords = [value for n in names for value in objects[n].expanded]
                coords += [s.Integer(0)] * (6-len(coords))
                result, _ = evaluate(kind, [s.sstr(v) for v in coords], True)
                generic = construct(kind)
                symbols = [s.Symbol(f'{axis}_{n}', real=True) for n in names for axis in ('x','y')]
                compact_exprs = tuple(v.subs(dict(zip(BASE, symbols)), simultaneous=True) for v in generic.expressions)
                obj = Entry(name, 'line' if result.equation and function not in ('Circumcircle', 'Circle') else ('circle' if result.equation else 'point'), tuple(result.expressions), compact_exprs, raw.strip(), result.note)
            else:
                raise ValueError('Use a coordinate pair or a supported construction.')
            objects[name] = obj
        except (ValueError, SyntaxError, TypeError) as exc:
            raise ValueError(f'Line {number}: {exc}') from exc
    if previous is not None:
        obj = objects[previous]
        output.append(replace(obj, note=obj.note.replace('Intersection coordinates are expanded in both views.', '').replace('Expanded in both views.', '').replace('tangent results are expanded in both views.', 'results use named input objects.')) if compact else obj)
    return output
