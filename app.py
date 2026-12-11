"""Ordered symbolic geometry construction editor."""
import io
import tkinter as tk
from tkinter import ttk, messagebox
import sympy as s
from matplotlib.mathtext import math_to_image
from PIL import Image, ImageTk
from constructions import build, FUNCTIONS

EXAMPLE = '''A = (0, 0)
B = (4, 0)
C = (0, 3)
D = Incenter(A, B, C)
E = AngleBisector(B, D, C)
F = Circle(A, B, C)'''


def render_math(latex):
    buffer = io.BytesIO()
    math_to_image('$' + latex + '$', buffer, format='png', dpi=150, color='#17243c')
    buffer.seek(0)
    return Image.open(buffer).convert('RGBA')


def result_latex(obj, compact):
    exprs = obj.compact if compact else obj.expanded
    label = s.latex(s.Symbol(obj.name))
    if obj.kind == 'predicate':
        return label + r':\quad ' + s.latex(exprs[0])
    if obj.kind == 'lines':
        return label + r':\quad ' + r'\qquad '.join(s.latex(v) + ' = 0' for v in exprs)
    if obj.kind == 'points':
        return label + r' = \left\{' + ', '.join(r'\left(' + ', '.join(s.latex(v) for v in point) + r'\right)' for point in exprs) + r'\right\}'
    if obj.kind == 'point':
        return label + r' = \left(' + ', '.join(s.latex(e) for e in exprs) + r'\right)'
    return label + r':\quad ' + s.latex(exprs[0]) + ' = 0'


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Symbolic Geometry')
        self.geometry('1000x800')
        self.minsize(700, 550)
        root = ttk.Frame(self, padding=18)
        root.pack(fill='both', expand=True)
        ttk.Label(root, text='Symbolic Geometry', font=('TkDefaultFont', 20, 'bold')).pack(anchor='w')
        ttk.Label(root, text='Define one object per line. Refer to points defined on earlier lines.').pack(anchor='w', pady=(4, 8))
        self.input = tk.Text(root, height=9, font=('TkFixedFont', 11), undo=True, wrap='none')
        self.input.pack(fill='x')
        self.input.insert('1.0', EXAMPLE)
        ttk.Label(root, text='Angle bisectors: AngularBisector(P, Q, R) has vertex Q.').pack(anchor='w', pady=5)
        controls = ttk.Frame(root)
        controls.pack(fill='x', pady=4)
        ttk.Button(controls, text='Calculate', command=self.calculate).pack(side='left')
        self.mode = tk.StringVar(value='compact')
        ttk.Radiobutton(controls, text='Compact', variable=self.mode, value='compact', command=self.calculate).pack(side='left', padx=(18, 4))
        ttk.Radiobutton(controls, text='Expanded', variable=self.mode, value='expanded', command=self.calculate).pack(side='left')
        ttk.Button(controls, text='Construction reference', command=self.show_help).pack(side='right')
        box = ttk.Frame(root)
        box.pack(fill='both', expand=True, pady=(8, 0))
        self.output = tk.Text(box, wrap='none', font=('TkDefaultFont', 10), bg='white', padx=12, pady=12)
        vertical = ttk.Scrollbar(box, command=self.output.yview)
        horizontal = ttk.Scrollbar(box, orient='horizontal', command=self.output.xview)
        self.output.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side='right', fill='y')
        horizontal.pack(side='bottom', fill='x')
        self.output.pack(fill='both', expand=True)
        self.images = []
        self.calculate()

    def show_help(self):
        lines = ['Points: A = (expression, expression)', '', 'Constructions:']
        for name, (_, count) in FUNCTIONS.items():
            lines.append(name + '(' + ', '.join('PQR'[:count]) + ')')
        lines.append('Intersect(L, M)  (two lines)')
        lines.extend(['', 'Angle bisectors have their vertex at the middle point.', 'Coordinates support numbers, names, +, -, *, /, **, ^ and sqrt(...).', 'x and y are reserved. Objects must be defined before use.'])
        messagebox.showinfo('Construction reference', '\n'.join(lines), parent=self)

    def calculate(self):
        try:
            objects = build(self.input.get('1.0', 'end'), compact=self.mode.get() == 'compact')
            compact = self.mode.get() == 'compact'
            images = [ImageTk.PhotoImage(render_math(result_latex(obj, compact)), master=self) for obj in objects]
            self.output.delete('1.0', 'end')
            self.images = images
            for obj, image in zip(objects, images):
                self.output.insert('end', obj.definition + '\n')
                self.output.image_create('end', image=image, pady=6)
                self.output.insert('end', '\n')
                if obj.note:
                    self.output.insert('end', 'Condition: ' + obj.note + '\n')
                self.output.insert('end', '\n')
            if compact:
                self.output.insert('end', 'Compact results use x_A, y_A for point A; a_L x + b_L y + c_L = 0 for line L; and center (x_K, y_K), radius r_K for circle K. Conditions are assumed.\n')
        except (ValueError, TypeError) as exc:
            messagebox.showerror('Cannot calculate', str(exc), parent=self)

if __name__ == '__main__':
    App().mainloop()
