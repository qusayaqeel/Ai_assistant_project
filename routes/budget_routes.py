"""Budget and Expense routes (/budgets, /expenses + CRUD) (FR11-FR13)."""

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

budget_bp = Blueprint("budgets", __name__)


@budget_bp.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    ctrl = current_app.config["BUDGET_CTRL"]
    user_id = session["user_id"]

    if request.method == "POST":
        action = request.form.get("action", "add")
        try:
            period_start = date.fromisoformat(request.form.get("period_start", "").strip())
            period_end = date.fromisoformat(request.form.get("period_end", "").strip())
            limit_amount = float(request.form.get("limit_amount", "0"))
            thresh_raw = request.form.get("threshold", "").strip()
            threshold: Optional[float] = float(thresh_raw) if thresh_raw else None

            if action == "edit":
                budget_id = int(request.form.get("budget_id", "0"))
                ctrl.edit_budget(
                    user_id=user_id,
                    budget_id=budget_id,
                    category=request.form.get("category", ""),
                    period_start=period_start,
                    period_end=period_end,
                    limit_amount=limit_amount,
                    threshold=threshold,
                )
                flash("Budget updated successfully.", "success")
            else:
                ctrl.add_budget(
                    user_id=user_id,
                    category=request.form.get("category", ""),
                    period_start=period_start,
                    period_end=period_end,
                    limit_amount=limit_amount,
                    threshold=threshold,
                )
                flash("Budget created successfully.", "success")
            return redirect(url_for("budgets.budgets"))
        except ValueError as exc:
            flash(str(exc), "danger")

    budget_list = ctrl.get_budgets(user_id)
    expense_list = ctrl.get_expenses(user_id)
    active_alerts = ctrl.get_active_budget_alerts(user_id)
    return render_template(
        "budgets.html",
        budgets=budget_list,
        expenses=expense_list,
        active_alerts=active_alerts,
    )


@budget_bp.route("/budgets/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete_budget(budget_id: int):
    ctrl = current_app.config["BUDGET_CTRL"]
    if ctrl.delete_budget(session["user_id"], budget_id):
        flash("Budget deleted.", "info")
    else:
        flash("Budget not found.", "warning")
    return redirect(url_for("budgets.budgets"))


@budget_bp.route("/expenses", methods=["POST"])
@login_required
def expenses():
    ctrl = current_app.config["BUDGET_CTRL"]
    user_id = session["user_id"]
    action = request.form.get("action", "add")

    try:
        amount = float(request.form.get("amount", "0"))
        exp_date = date.fromisoformat(request.form.get("expense_date", "").strip())
        category = request.form.get("category", "")
        description = request.form.get("description", "")

        if action == "edit":
            expense_id = int(request.form.get("expense_id", "0"))
            result = ctrl.edit_expense(
                user_id=user_id,
                expense_id=expense_id,
                amount=amount,
                expense_date=exp_date,
                category=category,
                description=description,
            )
            flash("Expense updated and budget totals recalculated.", "success")
        else:
            result = ctrl.add_expense(
                user_id=user_id,
                amount=amount,
                expense_date=exp_date,
                category=category,
                description=description,
            )
            flash("Expense recorded.", "success")

        if not result["has_budget"]:
            flash(
                f"Note: No budget is currently defined for category '{category}' in this period.",
                "info",
            )
        for alert in result["alerts"]:
            level = "danger" if "EXCEEDED" in alert else "warning"
            flash(alert, level)
    except ValueError as exc:
        flash(str(exc), "danger")

    return redirect(url_for("budgets.budgets"))


@budget_bp.route("/expenses/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete_expense(expense_id: int):
    ctrl = current_app.config["BUDGET_CTRL"]
    if ctrl.delete_expense(session["user_id"], expense_id):
        flash("Expense deleted and remaining budget recalculated.", "info")
    else:
        flash("Expense not found.", "warning")
    return redirect(url_for("budgets.budgets"))
