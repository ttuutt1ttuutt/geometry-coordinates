# Symbolic Geometry

A local browser application for analytic geometry with numerical or symbolic coordinates. Python, SymPy and Matplotlib render LaTeX-style mathematics without a separate TeX installation.

## Run

Install Python 3.10 or newer, then:

```sh
python -m pip install -r requirements.txt
python web.py
```

Open http://127.0.0.1:8000 in your browser. Press Ctrl+C in the terminal to stop the server. The server listens only on your own machine.

## Define constructions

Enter one definition per line, in construction order. Each object name must be unique and references must appear earlier:

```text
A = (0, 0)
B = (4, 0)
C = (0, 3)
D = Incenter(A, B, C)
E = AngleBisector(B, D, C)
F = Circle(A, B, C)
```

The angle bisector's middle point is its vertex. `Excenter(A, B, C)` returns the excenter opposite A; the first argument determines which excenter is chosen. Available constructions are `Line`, `Midpoint`, `PerpendicularBisector` (two points), `Circle` (three points), `Circumcenter`, `Centroid`, `Orthocenter`, `Incenter`, `Excenter`, `AngleBisector` and `ExternalAngleBisector` (three points). `Intersect(L, M)` accepts two previously defined lines. `AngularBisector` is also accepted as an alias for `AngleBisector`. The earlier names `Circumcircle`, `InternalAngleBisector`, and `Intersection` remain supported as aliases. Other GeoGebra overloads and commands are not yet implemented. Inputs are recalculated in order when Calculate is pressed; there is no automatic saving between sessions.

Point coordinates accept names, numbers, `+`, `-`, `*`, `/`, `**` (or `^`) and `sqrt(...)`; multiplication must be explicit. `x` and `y` are reserved for the plane. Coordinate symbols are treated as real.

**Compact** expresses constructions using their immediate input point coordinates, such as `x_A` and `y_A`. **Expanded** substitutes the coordinates from earlier definitions and expands the algebra. Compact mode uses point coordinates (x_A, y_A), line coefficients (a_L, b_L, c_L), and circle centers and radii (x_K, y_K, r_K) for prior objects, without expanding earlier definitions. It assumes referenced objects satisfy the displayed conditions; use expanded mode to check known degeneracies. Use the horizontal scrollbar for long results. Degenerate configurations are rejected when detectable; otherwise displayed conditions are assumptions.

Run the checks with `python -m unittest discover -s tests`.

### More constructions

`Line(A, Line(B, C))` constructs a line through A parallel to BC; `PerpendicularLine(A, Line(B, C))` constructs the perpendicular line. Both accept a previously named line in place of `Line(B, C)`. The spelling `line` and `Perpendicularline` are also accepted. `Foot(A, B, C)` projects A onto BC.

`Intersect(L, K)` for a line L and circle K displays both intersections. Use `Intersect(L, K, 1)` or `Intersect(L, K, 2)` to name one point for later constructions. The ordering follows the line's equation and should not be assumed to represent a fixed geometric side. At tangency both results coincide; a known non-intersecting line and circle produce an error. Symbolic intersections assume real solutions.

### Circle intersections and tangents

`Intersect(K, J)` displays both intersections of two circles; append `, 1` or `, 2` to select a point. `SecondIntersect(K, J, P)` finds the other intersection given a point P on both circles. At tangency it returns P.

`Tangent(P, K)` gives the tangents from point P to circle K. `Tangent(K, J, "internal")` and `Tangent(K, J, "external")` give the common tangents of two circles. Append `, 1` or `, 2` to select an individual line for use in later constructions. Ordering is algebraic and can change with inputs; do not assume a fixed geometric side. A repeated pair represents one tangent. Known impossible or non-unique configurations produce an error; symbolic results assume the stated real and non-degenerate conditions. Compact intersections and tangents use the named input objects; expanded mode substitutes earlier definitions.

### Additional circle commands and predicates

`Circle(O, P)` defines the circle centered at O through P; `Circle(O, r)` uses a radius expression. `TangentAt(P, K)` defines the tangent at P on K. `SecondIntersect(L, K, P)` finds the other intersection of a line and circle through P.

Predicates are assigned names like constructions, for example `check = IsPerpendicular(L, M)`. Available predicates are `IsPerpendicular(L, M)`, `IsParallel(L, M)`, `IsCollinear(A, B, C)`, `IsConcyclic(A, B, C, D)`, `IsConcurrent(L, M, N)` and `IsTangent(L, K)`. Predicate names are case-insensitive. They display true, false, or an equation/condition for symbolic inputs, subject to the displayed non-degeneracy assumptions.

Segment membership, choosing intersections by geometric order, and maintaining assumptions across constructions are not yet implemented.
