"""Dashboard and filterable summaries routes (/, /dashboard, /summaries)."""

from __future__ import annotations

from datetime import date
from typing import Optional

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

dashboard_bp = Blueprint("dashboard", __name__)


def _parse_opt_date(raw: str) -> Optional[date]:
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    return date.fromisoformat(cleaned)


@dashboard_bp.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard.dashboard"))
    return redirect(url_for("auth.login"))


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    dash_ctrl = current_app.config["DASHBOARD_CTRL"]
    user_id = session["user_id"]
    data = dash_ctrl.get_dashboard_data(user_id)
    return render_template("dashboard.html", data=data)


@dashboard_bp.route("/summaries")
@login_required
def summaries():
    dash_ctrl = current_app.config["DASHBOARD_CTRL"]
    user_id = session["user_id"]

    # Goal summary filters
    goal_status = request.args.get("goal_status", "").strip() or None
    goal_category = request.args.get("goal_category", "").strip() or None
    goal_start_raw = request.args.get("goal_start", "").strip()
    goal_end_raw = request.args.get("goal_end", "").strip()

    # Financial summary filters
    fin_category = request.args.get("fin_category", "").strip() or None
    fin_start_raw = request.args.get("fin_start", "").strip()
    fin_end_raw = request.args.get("fin_end", "").strip()

    goals = []
    financial = {"expenses": [], "total_expenses": 0.0, "budgets": []}

    try:
        goals = dash_ctrl.get_goal_summary(
            user_id=user_id,
            status=goal_status,
            category=goal_category,
            period_start=_parse_opt_date(goal_start_raw),
            period_end=_parse_opt_date(goal_end_raw),
        )
    except ValueError as exc:
        flash(f"Goal filter error: {exc}", "danger")

    try:
        financial = dash_ctrl.get_financial_summary(
            user_id=user_id,
            category=fin_category,
            period_start=_parse_opt_date(fin_start_raw),
            period_end=_parse_opt_date(fin_end_raw),
        )
    except ValueError as exc:
        flash(f"Financial filter error: {exc}", "danger")

    return render_template(
        "summaries.html",
        goals=goals,
        financial=financial,
        filters={
            "goal_status": goal_status or "",
            "goal_category": goal_category or "",
            "goal_start": goal_start_raw,
            "goal_end": goal_end_raw,
            "fin_category": fin_category or "",
            "fin_start": fin_start_raw,
            "fin_end": fin_end_raw,
        },
    )
