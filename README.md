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
E = InternalAngleBisector(B, D, C)
F = Circumcircle(A, B, C)
```

The angle bisector's middle point is its vertex. Available constructions are `Line`, `Midpoint`, `PerpendicularBisector` (two points), `Circumcircle`, `Circumcenter`, `Centroid`, `Orthocenter`, `Incenter`, `InternalAngleBisector` and `ExternalAngleBisector` (three points). `Intersection(L, M)` accepts two previously defined lines. Inputs are recalculated in order when Calculate is pressed; there is no automatic saving between sessions.

Point coordinates accept names, numbers, `+`, `-`, `*`, `/`, `**` (or `^`) and `sqrt(...)`; multiplication must be explicit. `x` and `y` are reserved for the plane. Coordinate symbols are treated as real.

**Compact** expresses constructions using their immediate input point coordinates, such as `A_x` and `A_y`. **Expanded** substitutes the coordinates from earlier definitions and expands the algebra. Line intersections are shown expanded in both modes. Use the horizontal scrollbar for long results. Degenerate configurations are rejected when detectable; otherwise displayed conditions are assumptions.

Run the checks with `python -m unittest discover -s tests`.
