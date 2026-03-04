from flask import Blueprint, current_app, jsonify
from markupsafe import escape
from .db import get_all_decisions

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def render_table(rows):
    # Build a simple HTML table showing all columns
    headers = [
        'id', 'title', 'context', 'decision', 'consequences',
        'status', 'created_at', 'updated_at'
    ]
    thead = '<tr>' + ''.join(f'<th>{h}</th>' for h in headers) + '</tr>'
    trs = []
    for r in rows:
        tr = '<tr>' + ''.join(f'<td>{escape(str(r.get(h, "")))}</td>' for h in headers) + '</tr>'
        trs.append(tr)
    table = f'<table border="1" cellpadding="6">{thead}{"".join(trs)}</table>'
    return table


@admin_bp.route('/')
def admin_index():
    rows = get_all_decisions()
    table = render_table(rows)
    html = f"""
    <html>
      <head>
        <meta charset="utf-8" />
        <title>Decision Log — Admin</title>
        <style>body{{font-family:Arial,Helvetica,sans-serif;padding:20px}} table{{border-collapse:collapse}} th{{background:#eee}}</style>
      </head>
      <body>
        <h1>Decision Log — Admin</h1>
        <p>Total records: {len(rows)}</p>
        {table}
      </body>
    </html>
    """
    return html


@admin_bp.route('/json')
def admin_json():
    rows = get_all_decisions()
    return jsonify(rows)
