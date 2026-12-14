"""CLI views for Appointments, Tasks, and Events (UC4, UC5, UC7)."""

from __future__ import annotations

from datetime import date, time
from typing import Optional

from controllers.schedule_controller import ScheduleController
from models.task import Task


def _parse_date(prompt: str, allow_empty: bool = False) -> Optional[date]:
    raw = input(prompt).strip()
    if not raw and allow_empty:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("Invalid date format. Please use YYYY-MM-DD.") from exc


def _parse_time(prompt: str, allow_empty: bool = False) -> Optional[time]:
    raw = input(prompt).strip()
    if not raw and allow_empty:
        return None
    try:
        return time.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("Invalid time format. Please use HH:MM (24-hour).") from exc


class ScheduleView:
    """Presentation layer for Appointments, Tasks, and Events."""

    def __init__(self, schedule_controller: ScheduleController) -> None:
        self._schedule = schedule_controller

    # =========================================================================
    # Appointments (FR4, FR5)
    # =========================================================================
    def show_appointments_menu(self, user_id: int) -> None:
        while True:
            print("\n--- Appointments Management ---")
            print("1. Add Appointment")
            print("2. View Appointments (Day / Week / Month / All)")
            print("3. Edit Appointment")
            print("4. Delete Appointment")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._add_appointment(user_id)
            elif choice == "2":
                self._view_appointments(user_id)
            elif choice == "3":
                self._edit_appointment(user_id)
            elif choice == "4":
                self._delete_appointment(user_id)
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")

    def _add_appointment(self, user_id: int) -> None:
        print("\n-- Add Appointment --")
        try:
            title = input("Title: ").strip()
            appt_date = _parse_date("Date (YYYY-MM-DD): ")
            start_t = _parse_time("Start Time (HH:MM): ")
            end_t = _parse_time("End Time (HH:MM): ")
            location = input("Location (optional): ").strip()
            notes = input("Notes (optional): ").strip()
            assert appt_date and start_t and end_t

            saved, conflicts = self._schedule.add_appointment(
                user_id=user_id,
                title=title,
                item_date=appt_date,
                start_time=start_t,
                end_time=end_t,
                location=location,
                description=notes,
                allow_conflict=False,
            )
            if saved is None and conflicts:
                print("\n[CONFLICT ALERT] This appointment overlaps with:")
                for c in conflicts:
                    print(f"  - ID {c.item_id}: {c.get_summary()}")
                confirm = input("Confirm booking anyway? (y = Confirm / n = Reschedule/Cancel): ").strip().lower()
                if confirm == "y":
                    saved, _ = self._schedule.add_appointment(
                        user_id=user_id,
                        title=title,
                        item_date=appt_date,
                        start_time=start_t,
                        end_time=end_t,
                        location=location,
                        description=notes,
                        allow_conflict=True,
                    )
                    print(f"[Success] Appointment saved (ID {saved.item_id}).")  # type: ignore[union-attr]
                else:
                    print("[Info] Booking cancelled so you can reschedule.")
            elif saved is not None:
                print(f"[Success] Appointment saved (ID {saved.item_id}).")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _view_appointments(self, user_id: int) -> None:
        print("\nView mode: 1=Day  2=Week  3=Month  4=All")
        mode_map = {"1": "day", "2": "week", "3": "month", "4": "all"}
        mode = mode_map.get(input("Select view [4]: ").strip() or "4", "all")
        try:
            ref_date = date.today()
            if mode != "all":
                parsed = _parse_date(f"Reference Date (YYYY-MM-DD) [{ref_date.isoformat()}]: ", allow_empty=True)
                if parsed is not None:
                    ref_date = parsed
            items = self._schedule.get_appointments(user_id, view_mode=mode, reference_date=ref_date)
            if not items:
                print("[Info] No appointments found for the selected view.")
                return
            for appt in items:
                print(f"  ID {appt.item_id}: {appt.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _edit_appointment(self, user_id: int) -> None:
        self._view_appointments(user_id)
        try:
            item_id = int(input("\nEnter Appointment ID to edit: ").strip())
            print("(Leave any field blank to keep its current value)")
            title = input("New Title: ").strip() or None
            appt_date = _parse_date("New Date (YYYY-MM-DD): ", allow_empty=True)
            start_t = _parse_time("New Start Time (HH:MM): ", allow_empty=True)
            end_t = _parse_time("New End Time (HH:MM): ", allow_empty=True)
            location = input("New Location: ").strip()
            notes = input("New Notes: ").strip()

            updated, conflicts = self._schedule.edit_appointment(
                user_id=user_id,
                item_id=item_id,
                title=title,
                item_date=appt_date,
                start_time=start_t,
                end_time=end_t,
                location=location if location else None,
                description=notes if notes else None,
                allow_conflict=False,
            )
            if updated is None and conflicts:
                print("\n[CONFLICT ALERT] Edited time overlaps with:")
                for c in conflicts:
                    print(f"  - ID {c.item_id}: {c.get_summary()}")
                if input("Confirm edit anyway? (y/n): ").strip().lower() == "y":
                    self._schedule.edit_appointment(
                        user_id=user_id,
                        item_id=item_id,
                        title=title,
                        item_date=appt_date,
                        start_time=start_t,
                        end_time=end_t,
                        location=location if location else None,
                        description=notes if notes else None,
                        allow_conflict=True,
                    )
                    print("[Success] Appointment updated.")
                else:
                    print("[Info] Edit cancelled.")
            else:
                print("[Success] Appointment updated.")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _delete_appointment(self, user_id: int) -> None:
        self._view_appointments(user_id)
        try:
            item_id = int(input("\nEnter Appointment ID to delete: ").strip())
            if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                if self._schedule.delete_appointment(user_id, item_id):
                    print("[Success] Appointment deleted.")
                else:
                    print("[Error] Appointment not found.")
        except ValueError:
            print("[Error] Please enter a valid numeric ID.")

    # =========================================================================
    # Tasks (FR6)
    # =========================================================================
    def show_tasks_menu(self, user_id: int) -> None:
        while True:
            print("\n--- Tasks Management ---")
            print("1. Add Task")
            print("2. View / Filter Tasks")
            print("3. Update Task Status")
            print("4. Edit Task")
            print("5. Delete Task")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._add_task(user_id)
            elif choice == "2":
                self._view_tasks(user_id)
            elif choice == "3":
                self._update_task_status(user_id)
            elif choice == "4":
                self._edit_task(user_id)
            elif choice == "5":
                self._delete_task(user_id)
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")

    def _add_task(self, user_id: int) -> None:
        print("\n-- Add Task --")
        try:
            title = input("Title: ").strip()
            due = _parse_date("Due Date (YYYY-MM-DD): ")
            priority = input("Priority (Low / Medium / High) [Medium]: ").strip() or "Medium"
            desc = input("Description (optional): ").strip()
            assert due
            task = self._schedule.add_task(
                user_id=user_id,
                title=title,
                due_date=due,
                priority=priority,
                description=desc,
            )
            print(f"[Success] Task created (ID {task.item_id}): {task.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _view_tasks(self, user_id: int) -> None:
        status = input("Filter by Status (Pending/In Progress/Completed/Overdue or Enter for all): ").strip() or None
        priority = input("Filter by Priority (Low/Medium/High or Enter for all): ").strip() or None
        tasks = self._schedule.get_tasks(user_id, status=status, priority=priority)
        if not tasks:
            print("[Info] No tasks found.")
            return
        for t in tasks:
            print(f"  ID {t.item_id}: {t.get_summary()}")

    def _update_task_status(self, user_id: int) -> None:
        tasks = self._schedule.get_tasks(user_id)
        if not tasks:
            print("[Info] No tasks available.")
            return
        for t in tasks:
            print(f"  ID {t.item_id}: {t.get_summary()}")
        try:
            item_id = int(input("\nEnter Task ID: ").strip())
            new_status = input(f"New Status ({' / '.join(Task.USER_SETTABLE_STATUSES)}): ").strip()
            updated = self._schedule.update_task_status(user_id, item_id, new_status)
            print(f"[Success] Updated: {updated.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _edit_task(self, user_id: int) -> None:
        tasks = self._schedule.get_tasks(user_id)
        for t in tasks:
            print(f"  ID {t.item_id}: {t.get_summary()}")
        try:
            item_id = int(input("\nEnter Task ID to edit: ").strip())
            title = input("New Title (blank to keep): ").strip() or None
            due = _parse_date("New Due Date YYYY-MM-DD (blank to keep): ", allow_empty=True)
            priority = input("New Priority Low/Medium/High (blank to keep): ").strip() or None
            desc = input("New Description (blank to keep): ").strip() or None
            updated = self._schedule.edit_task(
                user_id=user_id,
                item_id=item_id,
                title=title,
                due_date=due,
                priority=priority,
                description=desc,
            )
            print(f"[Success] Updated: {updated.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _delete_task(self, user_id: int) -> None:
        tasks = self._schedule.get_tasks(user_id)
        for t in tasks:
            print(f"  ID {t.item_id}: {t.get_summary()}")
        try:
            item_id = int(input("\nEnter Task ID to delete: ").strip())
            if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                if self._schedule.delete_task(user_id, item_id):
                    print("[Success] Task deleted.")
                else:
                    print("[Error] Task not found.")
        except ValueError:
            print("[Error] Please enter a valid numeric ID.")

    # =========================================================================
    # Events & Notifications (FR9, FR10)
    # =========================================================================
    def show_events_menu(self, user_id: int) -> None:
        while True:
            print("\n--- Events & Notifications ---")
            print("1. Add Event")
            print("2. View Events")
            print("3. Edit Event")
            print("4. Delete Event")
            print("5. Check Active Event Notifications")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._add_event(user_id)
            elif choice == "2":
                self._view_events(user_id)
            elif choice == "3":
                self._edit_event(user_id)
            elif choice == "4":
                self._delete_event(user_id)
            elif choice == "5":
                self._check_notifications(user_id)
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")

    def _add_event(self, user_id: int) -> None:
        print("\n-- Add Event --")
        try:
            title = input("Title: ").strip()
            ev_date = _parse_date("Date (YYYY-MM-DD): ")
            ev_time = _parse_time("Time (HH:MM): ")
            ev_type = input("Category/Type (e.g., Birthday, Meeting, Social): ").strip() or "Personal"
            desc = input("Description (optional): ").strip()
            rem_raw = input("Reminder minutes before (e.g. 60=1h, 1440=1d, 4320=3d, or blank for none): ").strip()
            notify_mins = int(rem_raw) if rem_raw else None
            assert ev_date and ev_time

            event = self._schedule.add_event(
                user_id=user_id,
                title=title,
                event_date=ev_date,
                event_time=ev_time,
                event_type=ev_type,
                description=desc,
                notify_before_minutes=notify_mins,
            )
            print(f"[Success] Event created (ID {event.item_id}): {event.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _view_events(self, user_id: int) -> None:
        events = self._schedule.get_events(user_id)
        if not events:
            print("[Info] No events found.")
            return
        for ev in events:
            print(f"  ID {ev.item_id}: {ev.get_summary()}")

    def _edit_event(self, user_id: int) -> None:
        self._view_events(user_id)
        try:
            item_id = int(input("\nEnter Event ID to edit: ").strip())
            title = input("New Title (blank to keep): ").strip() or None
            ev_date = _parse_date("New Date YYYY-MM-DD (blank to keep): ", allow_empty=True)
            ev_time = _parse_time("New Time HH:MM (blank to keep): ", allow_empty=True)
            ev_type = input("New Category (blank to keep): ").strip() or None
            desc = input("New Description (blank to keep): ").strip() or None
            rem_raw = input("New Reminder minutes ('none' to disable, blank to keep): ").strip()
            update_notif = bool(rem_raw)
            notify_mins: Optional[int] = None
            if rem_raw and rem_raw.lower() != "none":
                notify_mins = int(rem_raw)

            updated = self._schedule.edit_event(
                user_id=user_id,
                item_id=item_id,
                title=title,
                event_date=ev_date,
                event_time=ev_time,
                event_type=ev_type,
                description=desc,
                notify_before_minutes=notify_mins,
                update_notification=update_notif,
            )
            print(f"[Success] Updated: {updated.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _delete_event(self, user_id: int) -> None:
        self._view_events(user_id)
        try:
            item_id = int(input("\nEnter Event ID to delete: ").strip())
            if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                if self._schedule.delete_event(user_id, item_id):
                    print("[Success] Event deleted.")
                else:
                    print("[Error] Event not found.")
        except ValueError:
            print("[Error] Please enter a valid numeric ID.")

    def _check_notifications(self, user_id: int) -> None:
        due = self._schedule.get_due_notifications(user_id)
        if not due:
            print("[Info] No active event notifications right now.")
            return
        print("\n--- Active In-App Event Notifications ---")
        for _, message in due:
            print(f"  * {message}")
