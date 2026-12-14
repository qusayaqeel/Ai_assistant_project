"""Authentication and profile routes (/login, /register, /logout, /profile)."""

from __future__ import annotations

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from routes import login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        auth_ctrl = current_app.config["AUTH_CTRL"]
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        try:
            user = auth_ctrl.register(
                name=name,
                email=email,
                password=password,
                confirm_password=confirm,
            )
            flash(
                f"Account created for {user.name}! Please log in to continue.",
                "success",
            )
            return redirect(url_for("auth.login"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("register.html", name=name, email=email)

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        auth_ctrl = current_app.config["AUTH_CTRL"]
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        try:
            user = auth_ctrl.login(email=email, password=password)
            session.clear()
            session["user_id"] = user.user_id
            flash(f"Welcome back, {user.name}!", "success")
            return redirect(url_for("dashboard.dashboard"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("login.html", email=email)

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    current_app.config["AUTH_CTRL"].logout()
    session.clear()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    auth_ctrl = current_app.config["AUTH_CTRL"]
    user_id = session["user_id"]

    if request.method == "POST":
        action = request.form.get("action", "update_profile")
        try:
            if action == "change_password":
                auth_ctrl.change_password(
                    current_password=request.form.get("current_password", ""),
                    new_password=request.form.get("new_password", ""),
                    confirm_password=request.form.get("confirm_password", ""),
                    user_id=user_id,
                )
                flash("Password updated successfully.", "success")
            else:
                auth_ctrl.update_profile(
                    name=request.form.get("name", ""),
                    email=request.form.get("email", ""),
                    user_id=user_id,
                )
                flash("Profile details updated successfully.", "success")
            return redirect(url_for("auth.profile"))
        except ValueError as exc:
            flash(str(exc), "danger")

    user = auth_ctrl.get_profile(user_id=user_id)
    return render_template("profile.html", user=user)
