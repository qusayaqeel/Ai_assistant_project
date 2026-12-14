"""Schedule routes for Appointments, Tasks, and Events (FR4-FR6, FR9-FR10)."""

from __future__ import annotations

from datetime import date, time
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

from models.task import Task
from routes import login_required

schedule_bp = Blueprint("schedule", __name__)


def _parse_date(raw: str) -> date:
    try:
        return date.fromisoformat((raw or "").strip())
    except ValueError as exc:
        raise ValueError("Please provide a valid date (YYYY-MM-DD).") from exc


def _parse_time(raw: str) -> time:
    try:
        return time.fromisoformat((raw or "").strip())
    except ValueError as exc:
        raise ValueError("Please provide a valid time (HH:MM).") from exc


# =============================================================================
# Appointments (FR4, FR5)
# =============================================================================
@schedule_bp.route("/appointments", methods=["GET", "POST"])
@login_required
def appointments():
    ctrl = current_app.config["SCHEDULE_CTRL"]
    user_id = session["user_id"]

    view_mode = request.args.get("view", "all").strip().lower()
    ref_raw = request.args.get("ref_date", "").strip()
    ref_date = date.today()
    if ref_raw:
        try:
            ref_date = _parse_date(ref_raw)
        except ValueError as exc:
            flash(str(exc), "danger")

    pending_conflict = None
    conflicts = []

    if request.method == "POST":
        action = request.form.get("action", "add")
        try:
            title = request.form.get("title", "")
            appt_date = _parse_date(request.form.get("date", ""))
            start_t = _parse_time(request.form.get("start_time", ""))
            end_t = _parse_time(request.form.get("end_time", ""))
            location = request.form.get("location", "")
            description = request.form.get("description", "")
            allow_conflict = request.form.get("confirm_conflict") == "1"

            if action == "edit":
                item_id = int(request.form.get("item_id", "0"))
                saved, conflicts = ctrl.edit_appointment(
                    user_id=user_id,
                    item_id=item_id,
                    title=title,
                    item_date=appt_date,
                    start_time=start_t,
                    end_time=end_t,
                    location=location,
                    description=description,
                    allow_conflict=allow_conflict,
                )
            else:
                item_id = None
                saved, conflicts = ctrl.add_appointment(
                    user_id=user_id,
                    title=title,
                    item_date=appt_date,
                    start_time=start_t,
                    end_time=end_t,
                    location=location,
                    description=description,
                    allow_conflict=allow_conflict,
                )

            if saved is None and conflicts:
                # Non-blocking conflict alert: render banner with Confirm / Reschedule options
                pending_conflict = {
                    "action": action,
                    "item_id": item_id,
                    "title": title,
                    "date": appt_date.isoformat(),
                    "start_time": start_t.strftime("%H:%M"),
                    "end_time": end_t.strftime("%H:%M"),
                    "location": location,
                    "description": description,
                }
            else:
                msg = (
                    "Appointment updated successfully."
                    if action == "edit"
                    else "Appointment added successfully."
                )
                flash(msg, "success")
                return redirect(url_for("schedule.appointments", view=view_mode))
        except ValueError as exc:
            flash(str(exc), "danger")

    try:
        items = ctrl.get_appointments(user_id, view_mode=view_mode, reference_date=ref_date)
    except ValueError:
        view_mode = "all"
        items = ctrl.get_appointments(user_id, view_mode="all")

    return render_template(
        "appointments.html",
        appointments=items,
        view_mode=view_mode,
        ref_date=ref_date.isoformat(),
        pending_conflict=pending_conflict,
        conflicts=conflicts,
    )


@schedule_bp.route("/appointments/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_appointment(item_id: int):
    ctrl = current_app.config["SCHEDULE_CTRL"]
    if ctrl.delete_appointment(session["user_id"], item_id):
        flash("Appointment deleted.", "info")
    else:
        flash("Appointment not found.", "warning")
    return redirect(url_for("schedule.appointments"))


# =============================================================================
# Tasks (FR6)
# =============================================================================
@schedule_bp.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    ctrl = current_app.config["SCHEDULE_CTRL"]
    user_id = session["user_id"]

    if request.method == "POST":
        action = request.form.get("action", "add")
        try:
            if action == "edit":
                item_id = int(request.form.get("item_id", "0"))
                ctrl.edit_task(
                    user_id=user_id,
                    item_id=item_id,
                    title=request.form.get("title", ""),
                    due_date=_parse_date(request.form.get("due_date", "")),
                    priority=request.form.get("priority", "Medium"),
                    description=request.form.get("description", ""),
                )
                flash("Task updated successfully.", "success")
            else:
                ctrl.add_task(
                    user_id=user_id,
                    title=request.form.get("title", ""),
                    due_date=_parse_date(request.form.get("due_date", "")),
                    priority=request.form.get("priority", "Medium"),
                    description=request.form.get("description", ""),
                )
                flash("Task created with status Pending.", "success")
            return redirect(url_for("schedule.tasks"))
        except ValueError as exc:
            flash(str(exc), "danger")

    status_filter = request.args.get("status", "").strip() or None
    priority_filter = request.args.get("priority", "").strip() or None
    items = ctrl.get_tasks(user_id, status=status_filter, priority=priority_filter)

    return render_template(
        "tasks.html",
        tasks=items,
        status_filter=status_filter or "",
        priority_filter=priority_filter or "",
        priorities=Task.VALID_PRIORITIES,
        statuses=Task.VALID_STATUSES,
        settable_statuses=Task.USER_SETTABLE_STATUSES,
    )


@schedule_bp.route("/tasks/<int:item_id>/status", methods=["POST"])
@login_required
def update_task_status(item_id: int):
    ctrl = current_app.config["SCHEDULE_CTRL"]
    new_status = request.form.get("status", "")
    try:
        ctrl.update_task_status(session["user_id"], item_id, new_status)
        flash(f"Task status updated to {new_status}.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("schedule.tasks"))


@schedule_bp.route("/tasks/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_task(item_id: int):
    ctrl = current_app.config["SCHEDULE_CTRL"]
    if ctrl.delete_task(session["user_id"], item_id):
        flash("Task deleted.", "info")
    else:
        flash("Task not found.", "warning")
    return redirect(url_for("schedule.tasks"))


# =============================================================================
# Events & In-App Notifications (FR9, FR10)
# =============================================================================
@schedule_bp.route("/events", methods=["GET", "POST"])
@login_required
def events():
    ctrl = current_app.config["SCHEDULE_CTRL"]
    user_id = session["user_id"]

    if request.method == "POST":
        action = request.form.get("action", "add")
        try:
            rem_raw = request.form.get("notify_before_minutes", "").strip()
            notify_mins: Optional[int] = int(rem_raw) if rem_raw else None

            if action == "edit":
                item_id = int(request.form.get("item_id", "0"))
                ctrl.edit_event(
                    user_id=user_id,
                    item_id=item_id,
                    title=request.form.get("title", ""),
                    event_date=_parse_date(request.form.get("date", "")),
                    event_time=_parse_time(request.form.get("event_time", "")),
                    event_type=request.form.get("event_type", "Personal"),
                    description=request.form.get("description", ""),
                    notify_before_minutes=notify_mins,
                    update_notification=True,
                )
                flash("Event updated successfully.", "success")
            else:
                ctrl.add_event(
                    user_id=user_id,
                    title=request.form.get("title", ""),
                    event_date=_parse_date(request.form.get("date", "")),
                    event_time=_parse_time(request.form.get("event_time", "")),
                    event_type=request.form.get("event_type", "Personal"),
                    description=request.form.get("description", ""),
                    notify_before_minutes=notify_mins,
                )
                flash("Event created successfully.", "success")
            return redirect(url_for("schedule.events"))
        except ValueError as exc:
            flash(str(exc), "danger")

    items = ctrl.get_events(user_id)
    notifications = [msg for _, msg in ctrl.get_due_notifications(user_id)]
    return render_template("events.html", events=items, notifications=notifications)


@schedule_bp.route("/events/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_event(item_id: int):
    ctrl = current_app.config["SCHEDULE_CTRL"]
    if ctrl.delete_event(session["user_id"], item_id):
        flash("Event deleted.", "info")
    else:
        flash("Event not found.", "warning")
    return redirect(url_for("schedule.events"))
