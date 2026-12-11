# Symbolic Geometry

A small desktop application for analytic geometry with numerical or symbolic point coordinates. It uses Python, Tkinter and SymPy.

## Run

Install Python 3.10 or newer, including Tkinter (on Debian/Ubuntu this may be provided by `python3-tk`), then:

```sh
python -m pip install -r requirements.txt
python app.py
```

A graphical desktop is required. Enter the coordinates of A, B and C and choose a construction. Expressions support names, numbers, `+`, `-`, `*`, `/`, `**` (or `^`) and `sqrt(...)`; multiplication must be explicit. `x` and `y` are reserved for the plane. All coordinate symbols are treated as real.

**Compact** expresses results using point-coordinate names such as `A_x`, and lists their definitions. **Expanded** substitutes the entered expressions and expands the resulting algebra. The expressions are mathematically equivalent; expanded equations can be long. Angle bisectors distinguish internal and external lines. Degenerate configurations are rejected when they can be detected; otherwise the displayed conditions are assumptions.

Run the checks with `python -m unittest discover -s tests`.
