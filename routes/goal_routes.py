"""Personal Goals routes (/goals + add/edit/delete/progress) (FR7, FR8)."""

from __future__ import annotations

from datetime import date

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

goal_bp = Blueprint("goals", __name__)


@goal_bp.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    ctrl = current_app.config["GOAL_CTRL"]
    user_id = session["user_id"]

    if request.method == "POST":
        action = request.form.get("action", "add")
        try:
            target_date = date.fromisoformat(request.form.get("target_date", "").strip())
            if action == "edit":
                goal_id = int(request.form.get("goal_id", "0"))
                ctrl.edit_goal(
                    user_id=user_id,
                    goal_id=goal_id,
                    title=request.form.get("title", ""),
                    category=request.form.get("category", ""),
                    target_date=target_date,
                    description=request.form.get("description", ""),
                )
                flash("Goal updated successfully.", "success")
            else:
                ctrl.add_goal(
                    user_id=user_id,
                    title=request.form.get("title", ""),
                    category=request.form.get("category", ""),
                    target_date=target_date,
                    description=request.form.get("description", ""),
                )
                flash("Personal goal created.", "success")
            return redirect(url_for("goals.goals"))
        except ValueError as exc:
            flash(str(exc), "danger")

    items = ctrl.get_goals(user_id)
    return render_template("goals.html", goals=items)


@goal_bp.route("/goals/<int:goal_id>/progress", methods=["POST"])
@login_required
def update_progress(goal_id: int):
    ctrl = current_app.config["GOAL_CTRL"]
    try:
        progress = float(request.form.get("progress", "0"))
        updated = ctrl.update_goal_progress(session["user_id"], goal_id, progress)
        if updated.get_status() == "Completed":
            flash(f"Goal '{updated.title}' reached 100% and is marked Completed!", "success")
        else:
            flash(
                f"Progress updated to {updated.progress:.0f}% ({updated.get_status()}).",
                "success",
            )
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("goals.goals"))


@goal_bp.route("/goals/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete_goal(goal_id: int):
    ctrl = current_app.config["GOAL_CTRL"]
    if ctrl.delete_goal(session["user_id"], goal_id):
        flash("Goal deleted.", "info")
    else:
        flash("Goal not found.", "warning")
    return redirect(url_for("goals.goals"))
