"""Composition root and CLI entry point for the Personal Assistant Application."""

from __future__ import annotations

from controllers.auth_controller import AuthController
from controllers.budget_controller import BudgetController
from controllers.dashboard_controller import DashboardController
from controllers.goal_controller import GoalController
from controllers.schedule_controller import ScheduleController
from repositories.budget_repo import SQLiteBudgetRepository
from repositories.database import DatabaseManager
from repositories.goal_repo import SQLiteGoalRepository
from repositories.schedule_repo import SQLiteScheduleRepository
from repositories.user_repo import SQLiteUserRepository
from views.auth_view import AuthView
from views.dashboard_view import DashboardView
from views.goal_budget_view import GoalBudgetView
from views.schedule_view import ScheduleView


class PersonalAssistantApp:
    """Wires repositories, controllers, and views via Dependency Injection (DIP)."""

    def __init__(self, db_path: str = "personal_assistant.db") -> None:
        self._db = DatabaseManager(db_path=db_path)

        # Repositories (concrete SQLite implementations of segregated interfaces)
        user_repo = SQLiteUserRepository(self._db)
        schedule_repo = SQLiteScheduleRepository(self._db)
        goal_repo = SQLiteGoalRepository(self._db)
        budget_repo = SQLiteBudgetRepository(self._db)

        # Controllers (injected with repository interfaces)
        self._auth_ctrl = AuthController(user_repo)
        self._schedule_ctrl = ScheduleController(schedule_repo)
        self._goal_ctrl = GoalController(goal_repo)
        self._budget_ctrl = BudgetController(budget_repo)
        self._dashboard_ctrl = DashboardController(schedule_repo, goal_repo, budget_repo)

        # Views (CLI presentation layer)
        self._auth_view = AuthView(self._auth_ctrl)
        self._schedule_view = ScheduleView(self._schedule_ctrl)
        self._goal_budget_view = GoalBudgetView(self._goal_ctrl, self._budget_ctrl)
        self._dashboard_view = DashboardView(self._dashboard_ctrl)

    def run(self) -> None:
        """Start the interactive CLI loop."""
        try:
            while True:
                user = self._auth_view.show_guest_menu()
                if user is None:
                    print("\nGoodbye!")
                    break
                self._run_authenticated_session()
        except (KeyboardInterrupt, EOFError):
            print("\nSession ended. Goodbye!")
        finally:
            self._db.close()

    def _run_authenticated_session(self) -> None:
        """Run the main menu for an authenticated Registered User."""
        user = self._auth_ctrl.require_authenticated_user()
        self._dashboard_view.display_dashboard(user)

        while self._auth_ctrl.is_authenticated():
            user = self._auth_ctrl.require_authenticated_user()
            assert user.user_id is not None
            print("\n" + "-" * 54)
            print(f"MAIN MENU — Logged in as {user.name}")
            print("-" * 54)
            print("1. View Personal Dashboard")
            print("2. Manage Appointments")
            print("3. Manage Tasks")
            print("4. Manage Personal Goals")
            print("5. Manage Events & Notifications")
            print("6. Manage Budgets & Expenses")
            print("7. Filterable Summaries (Goals & Finances)")
            print("8. Personal Profile & Password")
            print("9. Log Out")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._dashboard_view.display_dashboard(user)
            elif choice == "2":
                self._schedule_view.show_appointments_menu(user.user_id)
            elif choice == "3":
                self._schedule_view.show_tasks_menu(user.user_id)
            elif choice == "4":
                self._goal_budget_view.show_goals_menu(user.user_id)
            elif choice == "5":
                self._schedule_view.show_events_menu(user.user_id)
            elif choice == "6":
                self._goal_budget_view.show_finance_menu(user.user_id)
            elif choice == "7":
                self._dashboard_view.show_summaries_menu(user.user_id)
            elif choice == "8":
                self._auth_view.show_profile_menu()
            elif choice == "9":
                self._auth_ctrl.logout()
                print("[Success] You have been logged out.")
            else:
                print("[Error] Invalid option. Please select 1-9.")


def main() -> None:
    app = PersonalAssistantApp()
    app.run()


if __name__ == "__main__":
    main()
