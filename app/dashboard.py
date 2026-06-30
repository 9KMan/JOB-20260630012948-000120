"""Field-services dashboard - single-file Flask reference.

This is the public reference for the engagement (JOB-20260630012948-000120).
The production dashboards this engagement ships live in the same shape:
a single-file Flask app with embedded vanilla JS, Plotly charts, Leaflet maps,
and a `lib/api_clients/` package of typed third-party API wrappers.
"""
import os
import logging
from functools import wraps

import psycopg2
import psycopg2.extras
from flask import (
    Flask, request, session, redirect, url_for,
    render_template_string, jsonify, g,
)

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "fieldops_test")
DB_USER = os.environ.get("DB_USER", "fieldops")
DB_PASS = os.environ.get("DB_PASS", "test")
ROLES = {"admin", "manager", "employee"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET", "dev-only-secret")
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("fieldops")


def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(
            host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
            user=DB_USER, password=DB_PASS,
            cursor_factory=psycopg2.extras.RealDictCursor,
        )
    return g.db


@app.teardown_request
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            role = session.get("role")
            if role not in allowed_roles:
                log.warning("forbidden access by %s to %s", session.get("user_id"), view.__name__)
                return jsonify({"error": "forbidden"}), 403
            return view(*args, **kwargs)
        return wrapped
    return decorator


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        session["user_id"] = username
        session["role"] = request.form.get("role", "manager")
        return redirect(url_for("dashboard_home"))
    return render_template_string(LOGIN_HTML)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard_home():
    return redirect(url_for("productivity", client="acme"))


@app.route("/dash/<client>/productivity")
@login_required
@role_required(["admin", "manager"])
def productivity(client):
    rows = run_query(
        "SELECT worker_id, COUNT(*) AS tasks_done FROM timesheets "
        "WHERE client_id = %s AND (%s = 'admin' OR team_id = ANY(%s::int[])) "
        "GROUP BY worker_id ORDER BY tasks_done DESC",
        (client, session["role"], session.get("team_ids", [])),
    )
    return render_template_string(TAB_HTML, tab="productivity", client=client,
        title="Productivity", chart_data=rows, chart_type="bar")


@app.route("/dash/<client>/revenue")
@login_required
@role_required(["admin", "manager"])
def revenue(client):
    rows = run_query(
        "SELECT date_trunc('day', invoice_date) AS day, SUM(amount) AS revenue "
        "FROM invoices WHERE client_id = %s GROUP BY 1 ORDER BY 1", (client,))
    return render_template_string(TAB_HTML, tab="revenue", client=client,
        title="Revenue", chart_data=rows, chart_type="line")


@app.route("/dash/<client>/equipment")
@login_required
@role_required(["admin", "manager"])
def equipment(client):
    rows = run_query(
        "SELECT asset_id, status, last_seen_at FROM assets WHERE client_id = %s "
        "ORDER BY last_seen_at DESC NULLS LAST", (client,))
    return render_template_string(TAB_HTML, tab="equipment", client=client,
        title="Equipment", chart_data=rows, chart_type="table")


@app.route("/dash/<client>/map")
@login_required
@role_required(["admin", "manager"])
def mapping(client):
    rows = run_query(
        "SELECT asset_id, lat, lng, status FROM asset_locations "
        "WHERE client_id = %s AND last_seen_at > NOW() - INTERVAL '1 hour'", (client,))
    return render_template_string(MAP_HTML, tab="map", client=client,
        title="Live Mapping", markers=rows)


@app.route("/dash/<client>/live")
@login_required
def live(client):
    return render_template_string(LIVE_HTML, tab="live", client=client,
        title="Live Telemetry")


@app.route("/api/<client>/live/status")
@login_required
def live_status(client):
    rows = run_query(
        "SELECT asset_id, speed_mph, last_event_at FROM live_telemetry "
        "WHERE client_id = %s AND last_event_at > NOW() - INTERVAL '5 minutes'", (client,))
    return jsonify(rows)


def run_query(sql, params):
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]


LOGIN_HTML = "<h1>Login</h1><form method=\"POST\"><input name=\"username\"/><select name=\"role\"><option value=\"admin\">Admin</option><option value=\"manager\" selected>Manager</option><option value=\"employee\">Employee</option></select><button>Sign in</button></form>"

TAB_HTML = """<!doctype html><html><head><title>{{ title }} - {{ client }}</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<script src="https://unpkg.com/htmx.org@1.9.10"></script></head><body>
<nav><a href="/dash/{{client}}/productivity">Productivity</a> | <a href="/dash/{{client}}/revenue">Revenue</a> | <a href="/dash/{{client}}/equipment">Equipment</a> | <a href="/dash/{{client}}/map">Map</a> | <a href="/dash/{{client}}/live">Live</a> | <a href="/logout">Logout</a></nav>
<h1>{{ title }}</h1>
{% if chart_type == 'bar' or chart_type == 'line' %}
<div id="chart"></div>
<script>
Plotly.newPlot('chart', [{x: {{ chart_data | map(attribute=0) | list | tojson }}, y: {{ chart_data | map(attribute=1) | list | tojson }}, type: '{{ chart_type }}'}]);
</script>
{% else %}
<table><thead><tr>{% for k in chart_data[0].keys() %}<th>{{ k }}</th>{% endfor %}</tr></thead>
<tbody>{% for row in chart_data %}<tr>{% for v in row.values() %}<td>{{ v }}</td>{% endfor %}</tr>{% endfor %}</tbody></table>
{% endif %}
</body></html>"""

MAP_HTML = """<!doctype html><html><head><title>{{ title }} - {{ client }}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script></head><body>
<nav><a href="/dash/{{client}}/productivity">&larr; Back</a></nav>
<h1>{{ title }}</h1>
<div id="map" style="height: 600px;"></div>
<script>
const map = L.map('map').setView([39.5, -98.35], 4);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
const markers = {{ markers | tojson }};
markers.forEach(m => { if (m.lat && m.lng) L.marker([m.lat, m.lng]).addTo(map).bindPopup(m.asset_id + ' - ' + m.status); });
</script></body></html>"""

LIVE_HTML = """<!doctype html><html><head><title>{{ title }} - {{ client }}</title></head><body>
<nav><a href="/dash/{{client}}/productivity">&larr; Back</a></nav>
<h1>{{ title }}</h1>
<div id="live-grid" hx-get="/api/{{client}}/live/status" hx-trigger="every 5s" hx-swap="innerHTML">Loading...</div>
</body></html>"""

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
