"""CLI views for Personal Dashboard and Filterable Summaries (FR14, FR15)."""

from __future__ import annotations

from datetime import date
from typing import Optional

from controllers.dashboard_controller import DashboardController
from models.user import User


def _parse_optional_date(prompt: str) -> Optional[date]:
    raw = input(prompt).strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("Invalid date format. Please use YYYY-MM-DD.") from exc


class DashboardView:
    """Presentation layer for the Personal Dashboard and Filterable Summaries."""

    def __init__(self, dashboard_controller: DashboardController) -> None:
        self._dashboard = dashboard_controller

    def display_dashboard(self, user: User) -> None:
        """Render the FR14 Personal Dashboard upon login or selection."""
        assert user.user_id is not None
        data = self._dashboard.get_dashboard_data(user.user_id)

        print("\n" + "=" * 60)
        print(f"  PERSONAL DASHBOARD — {user.name} ({user.email})")
        print("=" * 60)

        # Active In-App Alerts & Notifications
        print("\n[Active Alerts & Notifications]")
        if data["alerts"]:
            for alert in data["alerts"]:
                print(f"  ! {alert}")
        else:
            print("  No active alerts or notifications.")

        # Upcoming Appointments & Events (Next 7 Days) — rendered polymorphically
        print("\n[Upcoming Appointments & Events (Next 7 Days)]")
        if data["upcoming_summaries"]:
            for summary in data["upcoming_summaries"]:
                print(f"  - {summary}")
        else:
            print("  No upcoming appointments or events in the next 7 days.")

        # Pending & Overdue Tasks
        print("\n[Pending, In Progress & Overdue Tasks]")
        if data["task_summaries"]:
            for summary in data["task_summaries"]:
                print(f"  - {summary}")
        else:
            print("  No pending or overdue tasks.")

        # Active Goals
        print("\n[Active Personal Goals]")
        if data["active_goals"]:
            for goal in data["active_goals"]:
                print(f"  - {goal.get_summary()}")
        else:
            print("  No active goals.")

        # Current Budget Status
        print("\n[Current Budget Status]")
        if data["budgets"]:
            for budget in data["budgets"]:
                print(f"  - {budget.get_summary()}")
        else:
            print("  No budgets defined yet.")
        print("=" * 60)

    def show_summaries_menu(self, user_id: int) -> None:
        """Render filterable Goal Progress and Financial Activity summaries (FR15)."""
        while True:
            print("\n--- Filterable Summaries ---")
            print("1. Goal Progress Summary (Filter by Status / Category / Period)")
            print("2. Financial Activity Summary (Filter by Period / Category)")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._goal_summary(user_id)
            elif choice == "2":
                self._financial_summary(user_id)
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")

    def _goal_summary(self, user_id: int) -> None:
        print("\n-- Filtered Goal Progress Summary --")
        try:
            status = input("Status (Not Started / In Progress / Completed, blank for all): ").strip() or None
            category = input("Category (blank for all): ").strip() or None
            p_start = _parse_optional_date("Target Date From YYYY-MM-DD (blank for all): ")
            p_end = _parse_optional_date("Target Date To YYYY-MM-DD (blank for all): ")

            goals = self._dashboard.get_goal_summary(
                user_id=user_id,
                status=status,
                category=category,
                period_start=p_start,
                period_end=p_end,
            )
            if not goals:
                print("[Info] No results found for the selected filters.")
                return
            for g in goals:
                print(f"  - {g.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _financial_summary(self, user_id: int) -> None:
        print("\n-- Filtered Financial Activity Summary --")
        try:
            category = input("Category (blank for all): ").strip() or None
            p_start = _parse_optional_date("From Date YYYY-MM-DD (blank for all): ")
            p_end = _parse_optional_date("To Date YYYY-MM-DD (blank for all): ")

            summary = self._dashboard.get_financial_summary(
                user_id=user_id,
                category=category,
                period_start=p_start,
                period_end=p_end,
            )
            expenses = summary["expenses"]
            budgets = summary["budgets"]
            if not expenses and not budgets:
                print("[Info] No results found for the selected filters.")
                return

            print(f"\nTotal Filtered Expenses: {summary['total_expenses']:.2f}")
            if expenses:
                print("Matching Expenses:")
                for e in expenses:
                    desc = f" — {e.description}" if e.description else ""
                    print(f"  - {e.date.isoformat()} | {e.category} | {e.amount:.2f}{desc}")
            if budgets:
                print("Matching Budgets:")
                for b in budgets:
                    print(f"  - {b.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")
