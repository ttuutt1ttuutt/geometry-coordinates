"""Local browser interface for ordered symbolic geometry constructions."""
import base64
import html
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import sympy as s
from matplotlib.mathtext import math_to_image
from constructions import build, FUNCTIONS

EXAMPLE = '''A = (0, 0)
B = (4, 0)
C = (0, 3)
D = Incenter(A, B, C)
E = InternalAngleBisector(B, D, C)
F = Circumcircle(A, B, C)'''


def formula(obj, compact):
    expressions = obj.compact if compact else obj.expanded
    name = s.latex(s.Symbol(obj.name))
    if obj.kind == 'point':
        return name + r' = \left(' + ', '.join(s.latex(e) for e in expressions) + r'\right)'
    return name + r':\quad ' + s.latex(expressions[0]) + ' = 0'


def render_formula(latex):
    output = io.BytesIO()
    math_to_image('$' + latex + '$', output, format='png', dpi=150, color='#17243c')
    return base64.b64encode(output.getvalue()).decode('ascii')


def page(source, mode, results=None, error=''):
    escape = html.escape
    result_html = ''
    if error:
        result_html = f'<div class="error" role="alert">{escape(error)}</div>'
    elif results is not None:
        cards = []
        for obj in results:
            encoded = render_formula(formula(obj, mode == 'compact'))
            note = f'<p class="condition">Condition: {escape(obj.note)}</p>' if obj.note else ''
            cards.append(f'<article><div class="definition">{escape(obj.definition)}</div><div class="math"><img alt="{escape(s.sstr(obj.compact if mode == "compact" else obj.expanded), quote=True)}" src="data:image/png;base64,{encoded}"></div>{note}</article>')
        result_html = ''.join(cards) if cards else '<p>Add a definition to see its result.</p>'
        if mode == 'compact':
            result_html += '<p class="hint">Compact results use coordinates of their immediate input points, such as Aₓ and Aᵧ. Intersections are expanded in both views.</p>'
    reference = ', '.join(FUNCTIONS) + ', Intersection'
    compact = 'checked' if mode == 'compact' else ''
    expanded = 'checked' if mode == 'expanded' else ''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Symbolic Geometry</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:#f3f6fb;color:#17243c;font:16px system-ui,sans-serif}} main{{max-width:1050px;margin:auto;padding:36px 24px}} h1{{margin:0 0 8px;font-size:2rem}} .intro,.hint{{color:#526078}} .layout{{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:24px}} section{{background:white;border:1px solid #dce3ef;border-radius:12px;padding:22px;min-width:0}} h2{{font-size:1.1rem;margin:0 0 14px}} textarea{{width:100%;min-height:240px;resize:vertical;padding:12px;font:14px/1.6 ui-monospace,monospace;border:1px solid #aebdd1;border-radius:6px}} button{{background:#2255c5;color:white;border:0;border-radius:6px;padding:10px 20px;font-weight:600;cursor:pointer}} .controls{{display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin-top:14px}} .controls label{{white-space:nowrap}} article{{border-bottom:1px solid #e6ebf2;padding:12px 0}} .definition{{font:13px ui-monospace,monospace;color:#526078;overflow-wrap:anywhere}} .math{{overflow-x:auto;padding:10px 0}} .math img{{display:block;max-width:none}} .condition,.hint,details{{font-size:13px;line-height:1.5}} .condition{{color:#6a4a13}} .error{{background:#fff2f1;color:#a12822;padding:12px;border-radius:6px;white-space:pre-wrap}} details{{margin-top:16px}} @media(max-width:750px){{.layout{{grid-template-columns:1fr}}}}
</style></head><body><main><h1>Symbolic Geometry</h1><p class="intro">Define points and build constructions in order.</p><form method="post"><div class="layout"><section><h2>Constructions</h2><label for="source">One definition per line</label><textarea id="source" name="source" spellcheck="false">{escape(source)}</textarea><p class="hint">Angle bisectors use the middle point as their vertex. Use * for multiplication in inputs.</p><div class="controls"><button type="submit">Calculate</button><label><input type="radio" name="mode" value="compact" {compact}> Compact</label><label><input type="radio" name="mode" value="expanded" {expanded}> Expanded</label></div><details><summary>Construction reference</summary><p>{escape(reference)}</p><p>Line, Midpoint and PerpendicularBisector take two points. Triangle constructions take three. Intersection takes two lines. Coordinates support +, -, *, /, **, ^ and sqrt(...); x and y are reserved.</p></details></section><section aria-live="polite"><h2>Results</h2>{result_html}</section></div></form></main></body></html>'''


class Handler(BaseHTTPRequestHandler):
    def send_page(self, content, status=200):
        data = content.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_page(page(EXAMPLE, 'compact', build(EXAMPLE)))

    def do_POST(self):
        if self.path != '/':
            self.send_error(404)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 0 or length > 65536:
                self.send_error(413)
                return
            data = parse_qs(self.rfile.read(length).decode('utf-8'), keep_blank_values=True)
            source = data.get('source', [''])[0]
            mode = data.get('mode', ['compact'])[0]
            if mode not in ('compact', 'expanded'):
                raise ValueError('Choose compact or expanded.')
            self.send_page(page(source, mode, build(source)))
        except (ValueError, TypeError, UnicodeError) as exc:
            self.send_page(page(locals().get('source', ''), locals().get('mode', 'compact'), error=str(exc)), 400)


if __name__ == '__main__':
    server = HTTPServer(('127.0.0.1', 8000), Handler)
    print('Open http://127.0.0.1:8000 in your browser. Press Ctrl+C to stop.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')
    finally:
        server.server_close()
