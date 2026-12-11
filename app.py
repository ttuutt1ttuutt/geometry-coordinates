"""Desktop interface for symbolic analytic geometry."""
import io
import tkinter as tk
from tkinter import ttk, messagebox
import sympy as s
from matplotlib.mathtext import math_to_image
from PIL import Image, ImageTk
from geometry import BASE, evaluate
from workspace import Workspace

KINDS = ['Line through A and B', 'Midpoint of AB', 'Perpendicular bisector of AB',
         'Circumcircle', 'Circumcenter', 'Centroid', 'Orthocenter', 'Incenter',
         'Internal angle bisector at A', 'External angle bisector at A']

def latex_lines(result, values, compact):
    """Return display rows as (text, is_math), using SymPy's LaTeX printer."""
    if result.equation:
        answer = s.latex(result.expressions[0]) + r' = 0'
    else:
        answer = r'\left(' + ', '.join(s.latex(v) for v in result.expressions) + r'\right)'
    rows = [(result.title, False), (answer, True)]
    if compact:
        rows.append(('Point definitions', False))
        rows.extend((s.latex(symbol) + ' = ' + s.latex(value), True)
                    for symbol, value in zip(BASE, values))
    if result.note:
        rows.append(('Condition: ' + result.note, False))
    rows.append(('Symbolic conditions are assumed when they cannot be determined from the inputs.', False))
    return rows


def render_math(latex):
    """Render a LaTeX math expression without requiring a TeX installation."""
    buffer = io.BytesIO()
    math_to_image('$' + latex + '$', buffer, format='png', dpi=150, color='#17243c')
    buffer.seek(0)
    return Image.open(buffer).convert('RGBA')


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Symbolic Geometry')
        self.geometry('960x720')
        self.minsize(700, 540)
        self.configure(bg='#f4f6fb')
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TFrame', background='#f4f6fb')
        style.configure('TLabel', background='#f4f6fb', foreground='#17243c', font=('TkDefaultFont', 10))
        style.configure('Title.TLabel', font=('TkDefaultFont', 22, 'bold'))
        style.configure('Heading.TLabel', font=('TkDefaultFont', 12, 'bold'))
        style.configure('TButton', padding=8)
        root = ttk.Frame(self, padding=24)
        root.pack(fill='both', expand=True)
        ttk.Label(root, text='Symbolic Geometry', style='Title.TLabel').pack(anchor='w')
        ttk.Label(root, text='Construct with coordinates. Keep the definitions, or substitute them into the result.').pack(anchor='w', pady=(4, 18))
        inputs = ttk.Frame(root)
        inputs.pack(fill='x')
        self.workspace = Workspace()
        self.entries = []
        defaults = ['a', '0', 'b', '0', 'c', 'd']
        for row, name in enumerate('ABC'):
            ttk.Label(inputs, text=f'Point {name}', style='Heading.TLabel').grid(row=row, column=0, sticky='w', padx=(0, 16), pady=5)
            for col, label in enumerate(('x', 'y')):
                ttk.Label(inputs, text=label + ' =').grid(row=row, column=1+col*2, padx=(0, 5))
                entry = ttk.Entry(inputs, width=24)
                entry.insert(0, defaults[row*2+col])
                entry.grid(row=row, column=2+col*2, sticky='ew', padx=(0, 20))
                self.entries.append(entry)
        inputs.columnconfigure(2, weight=1)
        inputs.columnconfigure(4, weight=1)
        ttk.Button(root, text='Named objects and chained constructions…', command=self.open_workspace).pack(anchor='w', pady=(6, 0))
        ttk.Label(root, text='Use numbers, names, arithmetic and sqrt(...). Reserve x and y for the plane.').pack(anchor='w', pady=(4, 8))
        controls = ttk.Frame(root)
        controls.pack(fill='x')
        ttk.Label(controls, text='Construction', style='Heading.TLabel').grid(row=0, column=0, sticky='w', padx=(0, 12))
        self.kind = tk.StringVar(value='Circumcircle')
        ttk.Combobox(controls, textvariable=self.kind, values=KINDS, state='readonly', width=35).grid(row=0, column=1, sticky='ew')
        ttk.Button(controls, text='Calculate', command=self.calculate).grid(row=0, column=2, padx=(12,0))
        controls.columnconfigure(1, weight=1)
        modes = ttk.Frame(root)
        modes.pack(fill='x', pady=(16, 8))
        ttk.Label(modes, text='Result', style='Heading.TLabel').pack(side='left', padx=(0, 20))
        self.mode = tk.StringVar(value='compact')
        ttk.Radiobutton(modes, text='Compact (point definitions)', variable=self.mode, value='compact', command=self.calculate).pack(side='left', padx=(0, 12))
        ttk.Radiobutton(modes, text='Expanded (input variables)', variable=self.mode, value='expanded', command=self.calculate).pack(side='left')
        box = ttk.Frame(root)
        box.pack(fill='both', expand=True)
        self.output = tk.Text(box, wrap='none', font=('TkFixedFont', 11), bg='white', fg='#17243c', relief='solid', borderwidth=1, padx=14, pady=14)
        scroll = ttk.Scrollbar(box, command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        horizontal = ttk.Scrollbar(box, orient='horizontal', command=self.output.xview)
        self.output.configure(xscrollcommand=horizontal.set)
        horizontal.pack(side='bottom', fill='x')
        self.output.pack(side='left', fill='both', expand=True)
        self.images = []
        self.calculate()

    def open_workspace(self):
        window = tk.Toplevel(self)
        window.title('Named objects')
        window.geometry('640x510')
        frame = ttk.Frame(window, padding=16)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='Objects are snapshots of the current inputs.', style='Heading.TLabel').pack(anchor='w')
        listing = tk.Listbox(frame, height=7)
        listing.pack(fill='both', expand=True, pady=8)
        name = tk.StringVar()
        row = ttk.Frame(frame)
        row.pack(fill='x')
        ttk.Label(row, text='New object name').pack(side='left')
        ttk.Entry(row, textvariable=name, width=18).pack(side='left', padx=8)
        points = ttk.Combobox(frame, state='readonly')
        line_one = ttk.Combobox(frame, state='readonly', width=16)
        line_two = ttk.Combobox(frame, state='readonly', width=16)

        def refresh():
            listing.delete(0, 'end')
            for objname, obj in self.workspace.objects.items():
                listing.insert('end', f'{objname} — {obj.kind}: {obj.source}')
            points['values'] = [n for n, o in self.workspace.objects.items() if o.kind == 'point']
            lines = [n for n, o in self.workspace.objects.items() if o.kind == 'line']
            line_one['values'] = lines
            line_two['values'] = lines

        def save_current():
            try:
                self.workspace.construct(name.get().strip(), self.kind.get(), [e.get() for e in self.entries])
                refresh()
            except (ValueError, TypeError) as exc:
                messagebox.showerror('Cannot save object', str(exc), parent=window)

        ttk.Button(row, text='Save current construction', command=save_current).pack(side='left')
        ttk.Label(frame, text='Use a saved point as an input:', style='Heading.TLabel').pack(anchor='w', pady=(12, 4))
        pointrow = ttk.Frame(frame)
        pointrow.pack(fill='x')
        points.pack(in_=pointrow, side='left')
        def use_point(index):
            obj = self.workspace.objects.get(points.get())
            if obj is None or obj.kind != 'point':
                messagebox.showerror('Choose a point', 'Select a saved point first.', parent=window)
                return
            for entry, value in zip(self.entries[index*2:index*2+2], obj.expressions):
                entry.delete(0, 'end')
                entry.insert(0, s.sstr(value))
            self.calculate()
        for index, label in enumerate('ABC'):
            ttk.Button(pointrow, text='Use as ' + label, command=lambda i=index: use_point(i)).pack(side='left', padx=3)
        ttk.Label(frame, text='Intersect two saved lines:', style='Heading.TLabel').pack(anchor='w', pady=(12, 4))
        linerow = ttk.Frame(frame)
        linerow.pack(fill='x')
        line_one.pack(in_=linerow, side='left')
        line_two.pack(in_=linerow, side='left', padx=8)
        def intersect():
            try:
                self.workspace.intersection(name.get().strip(), line_one.get(), line_two.get())
                refresh()
            except (ValueError, TypeError) as exc:
                messagebox.showerror('Cannot intersect', str(exc), parent=window)
        ttk.Button(linerow, text='Save intersection', command=intersect).pack(side='left')
        refresh()

    def calculate(self):
        try:
            result, values = evaluate(self.kind.get(), [e.get() for e in self.entries], self.mode.get() == 'expanded')
            rows = latex_lines(result, values, self.mode.get() == 'compact')
            # Keep references alive for as long as Tk displays the images.
            rendered = [ImageTk.PhotoImage(render_math(text), master=self)
                        for text, is_math in rows if is_math]
            self.output.delete('1.0', 'end')
            self.images = rendered
            images = iter(rendered)
            for text, is_math in rows:
                if is_math:
                    self.output.image_create('end', image=next(images), pady=8)
                else:
                    self.output.insert('end', text)
                self.output.insert('end', '\n\n')
        except (ValueError, TypeError) as exc:
            messagebox.showerror('Cannot calculate', str(exc), parent=self)

if __name__ == '__main__':
    App().mainloop()
