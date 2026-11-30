"""Authentication blueprint."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user

from ..services.auth_service import AuthService, AuthError
from ..extensions import limiter

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    error = None
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        try:
            user = AuthService.login(email, password, request.remote_addr or "unknown")
            login_user(user, remember=False)
            session.permanent = False
            flash("Welcome back!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("main.index"))
        except AuthError as e:
            error = str(e)
    return render_template("auth/login.html", error=error)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    error = None
    if request.method == "POST":
        email = request.form.get("email", "")
        full_name = request.form.get("full_name", "")
        phone = request.form.get("phone", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if password != confirm:
            error = "Passwords do not match."
        else:
            try:
                AuthService.register(email, full_name, phone, password)
                flash("Registration successful! Please log in.", "success")
                return redirect(url_for("auth.login"))
            except AuthError as e:
                error = str(e)
    return render_template("auth/register.html", error=error)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    error = None
    if request.method == "POST":
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if new_pw != confirm:
            error = "New passwords do not match."
        else:
            try:
                AuthService.change_password(current_user, current_pw, new_pw)
                flash("Password changed successfully.", "success")
                return redirect(url_for("customer.dashboard"))
            except AuthError as e:
                error = str(e)
    return render_template("auth/change_password.html", error=error)
