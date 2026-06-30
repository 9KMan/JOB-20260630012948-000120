"""RBAC tests - hit the auth layer without touching the DB."""
def test_employee_blocked_from_productivity(employee_client):
    resp = employee_client.get("/dash/acme/productivity")
    assert resp.status_code == 403


def test_employee_blocked_from_equipment(employee_client):
    resp = employee_client.get("/dash/acme/equipment")
    assert resp.status_code == 403


def test_unauthenticated_redirected(client):
    resp = client.get("/dash/acme/productivity")
    assert resp.status_code == 302
    assert "/login" in (resp.headers.get("Location", "") or "")


def test_employee_allowed_on_live(employee_client):
    """Per the design, the live tab is the one tab employees CAN see."""
    resp = employee_client.get("/dash/acme/live")
    assert resp.status_code != 403
