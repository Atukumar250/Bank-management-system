"""Browser-based banking simulation with no database connection."""
from types import SimpleNamespace

from flask import Flask, redirect, render_template, url_for

app = Flask(__name__, template_folder="app/templates", static_folder="app/static")


@app.get("/")
def index():
    return redirect(url_for("customer_dashboard"))


def dashboard(role):
    user = SimpleNamespace(
        is_authenticated=True,
        is_admin=role == "admin",
        role=SimpleNamespace(value=role.upper()),
    )
    return render_template(
        "preview/dashboard.html", current_user=user, dashboard_preview=True, preview_role=role
    )


@app.get("/customer/dashboard")
def customer_dashboard():
    return dashboard("customer")


@app.get("/admin/dashboard")
def admin_dashboard():
    return dashboard("admin")
