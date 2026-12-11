"""Desktop interface for symbolic analytic geometry."""
import tkinter as tk
from tkinter import ttk, messagebox
import sympy as s
from geometry import BASE, evaluate

KINDS = ['Line through A and B', 'Midpoint of AB', 'Perpendicular bisector of AB',
         'Circumcircle', 'Circumcenter', 'Centroid', 'Orthocenter', 'Incenter',
         'Internal angle bisector at A', 'External angle bisector at A']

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
        ttk.Label(root, text='Use numbers, names, arithmetic and sqrt(...). Reserve x and y for the plane.').pack(anchor='w', pady=(8, 16))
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
        self.output = tk.Text(box, wrap='word', font=('TkFixedFont', 11), bg='white', fg='#17243c', relief='solid', borderwidth=1, padx=14, pady=14)
        scroll = ttk.Scrollbar(box, command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.output.pack(side='left', fill='both', expand=True)
        self.calculate()

    def calculate(self):
        try:
            result, values = evaluate(self.kind.get(), [e.get() for e in self.entries], self.mode.get() == 'expanded')
            if result.equation:
                answer = s.sstr(result.expressions[0]) + ' = 0'
            else:
                answer = '(' + ', '.join(s.sstr(v) for v in result.expressions) + ')'
            text = result.title + '\n\n' + answer
            if self.mode.get() == 'compact':
                text += '\n\nPoint definitions\n' + '\n'.join(f'{symbol} = {s.sstr(value)}' for symbol, value in zip(BASE, values))
            if result.note:
                text += '\n\nCondition: ' + result.note
            text += '\n\nSymbolic conditions are assumed when they cannot be determined from the inputs.'
            self.output.delete('1.0', 'end')
            self.output.insert('1.0', text)
        except (ValueError, TypeError) as exc:
            messagebox.showerror('Cannot calculate', str(exc), parent=self)

if __name__ == '__main__':
    App().mainloop()
