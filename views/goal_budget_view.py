"""CLI views for Personal Goals, Budgets, and Expenses (UC6, UC8)."""

from __future__ import annotations

from datetime import date
from typing import Optional

from controllers.budget_controller import BudgetController
from controllers.goal_controller import GoalController


def _parse_date(prompt: str, allow_empty: bool = False) -> Optional[date]:
    raw = input(prompt).strip()
    if not raw and allow_empty:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("Invalid date format. Please use YYYY-MM-DD.") from exc


class GoalBudgetView:
    """Presentation layer for Personal Goals, Budgets, and Expenses."""

    def __init__(
        self,
        goal_controller: GoalController,
        budget_controller: BudgetController,
    ) -> None:
        self._goals = goal_controller
        self._budgets = budget_controller

    # =========================================================================
    # Personal Goals (FR7, FR8)
    # =========================================================================
    def show_goals_menu(self, user_id: int) -> None:
        while True:
            print("\n--- Personal Goals Management ---")
            print("1. Add Goal")
            print("2. View Goals")
            print("3. Update Goal Progress (0-100%)")
            print("4. Edit Goal Details")
            print("5. Delete Goal")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._add_goal(user_id)
            elif choice == "2":
                self._view_goals(user_id)
            elif choice == "3":
                self._update_goal_progress(user_id)
            elif choice == "4":
                self._edit_goal(user_id)
            elif choice == "5":
                self._delete_goal(user_id)
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")

    def _add_goal(self, user_id: int) -> None:
        print("\n-- Add Personal Goal --")
        try:
            title = input("Goal Title: ").strip()
            category = input("Category (e.g., Education, Fitness, Project): ").strip()
            target = _parse_date("Target Date (YYYY-MM-DD): ")
            desc = input("Description (optional): ").strip()
            assert target
            goal = self._goals.add_goal(
                user_id=user_id,
                title=title,
                category=category,
                target_date=target,
                description=desc,
            )
            print(f"[Success] Goal created (ID {goal.goal_id}): {goal.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _view_goals(self, user_id: int) -> None:
        goals = self._goals.get_goals(user_id)
        if not goals:
            print("[Info] No personal goals found.")
            return
        for g in goals:
            print(f"  ID {g.goal_id}: {g.get_summary()}")

    def _update_goal_progress(self, user_id: int) -> None:
        self._view_goals(user_id)
        try:
            goal_id = int(input("\nEnter Goal ID: ").strip())
            pct = float(input("New Progress Percentage (0-100): ").strip())
            updated = self._goals.update_goal_progress(user_id, goal_id, pct)
            print(f"[Success] Updated: {updated.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _edit_goal(self, user_id: int) -> None:
        self._view_goals(user_id)
        try:
            goal_id = int(input("\nEnter Goal ID to edit: ").strip())
            title = input("New Title (blank to keep): ").strip() or None
            category = input("New Category (blank to keep): ").strip() or None
            target = _parse_date("New Target Date YYYY-MM-DD (blank to keep): ", allow_empty=True)
            desc = input("New Description (blank to keep): ").strip() or None
            updated = self._goals.edit_goal(
                user_id=user_id,
                goal_id=goal_id,
                title=title,
                category=category,
                target_date=target,
                description=desc,
            )
            print(f"[Success] Updated: {updated.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _delete_goal(self, user_id: int) -> None:
        self._view_goals(user_id)
        try:
            goal_id = int(input("\nEnter Goal ID to delete: ").strip())
            if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                if self._goals.delete_goal(user_id, goal_id):
                    print("[Success] Goal deleted.")
                else:
                    print("[Error] Goal not found.")
        except ValueError:
            print("[Error] Please enter a valid numeric ID.")

    # =========================================================================
    # Budgets & Expenses (FR11, FR12, FR13)
    # =========================================================================
    def show_finance_menu(self, user_id: int) -> None:
        while True:
            print("\n--- Budgets & Expenses Management ---")
            print("1. Define Budget")
            print("2. View Budgets")
            print("3. Edit Budget")
            print("4. Delete Budget")
            print("5. Record Expense")
            print("6. View Expenses")
            print("7. Edit Expense")
            print("8. Delete Expense")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._add_budget(user_id)
            elif choice == "2":
                self._view_budgets(user_id)
            elif choice == "3":
                self._edit_budget(user_id)
            elif choice == "4":
                self._delete_budget(user_id)
            elif choice == "5":
                self._add_expense(user_id)
            elif choice == "6":
                self._view_expenses(user_id)
            elif choice == "7":
                self._edit_expense(user_id)
            elif choice == "8":
                self._delete_expense(user_id)
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")

    def _add_budget(self, user_id: int) -> None:
        print("\n-- Define Budget --")
        try:
            category = input("Spending Category (e.g., Food, Transport): ").strip()
            p_start = _parse_date("Period Start Date (YYYY-MM-DD): ")
            p_end = _parse_date("Period End Date (YYYY-MM-DD): ")
            limit_amount = float(input("Spending Limit (> 0): ").strip())
            thresh_raw = input("Warning Threshold % (1-100, Enter for default 80%): ").strip()
            threshold = float(thresh_raw) if thresh_raw else None
            assert p_start and p_end

            budget = self._budgets.add_budget(
                user_id=user_id,
                category=category,
                period_start=p_start,
                period_end=p_end,
                limit_amount=limit_amount,
                threshold=threshold,
            )
            print(f"[Success] Budget created (ID {budget.budget_id}): {budget.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _view_budgets(self, user_id: int) -> None:
        budgets = self._budgets.get_budgets(user_id)
        if not budgets:
            print("[Info] No budgets defined yet.")
            return
        for b in budgets:
            print(f"  ID {b.budget_id}: {b.get_summary()}")

    def _edit_budget(self, user_id: int) -> None:
        self._view_budgets(user_id)
        try:
            budget_id = int(input("\nEnter Budget ID to edit: ").strip())
            category = input("New Category (blank to keep): ").strip() or None
            p_start = _parse_date("New Start Date YYYY-MM-DD (blank to keep): ", allow_empty=True)
            p_end = _parse_date("New End Date YYYY-MM-DD (blank to keep): ", allow_empty=True)
            lim_raw = input("New Limit Amount (blank to keep): ").strip()
            thresh_raw = input("New Threshold % (blank to keep): ").strip()

            updated = self._budgets.edit_budget(
                user_id=user_id,
                budget_id=budget_id,
                category=category,
                period_start=p_start,
                period_end=p_end,
                limit_amount=float(lim_raw) if lim_raw else None,
                threshold=float(thresh_raw) if thresh_raw else None,
            )
            print(f"[Success] Updated: {updated.get_summary()}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _delete_budget(self, user_id: int) -> None:
        self._view_budgets(user_id)
        try:
            budget_id = int(input("\nEnter Budget ID to delete: ").strip())
            if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                if self._budgets.delete_budget(user_id, budget_id):
                    print("[Success] Budget deleted.")
                else:
                    print("[Error] Budget not found.")
        except ValueError:
            print("[Error] Please enter a valid numeric ID.")

    def _add_expense(self, user_id: int) -> None:
        print("\n-- Record Expense --")
        try:
            amount = float(input("Amount (> 0): ").strip())
            exp_date = _parse_date("Date (YYYY-MM-DD): ")
            category = input("Category (e.g., Food, Transport): ").strip()
            desc = input("Description (optional): ").strip()
            assert exp_date

            result = self._budgets.add_expense(
                user_id=user_id,
                amount=amount,
                expense_date=exp_date,
                category=category,
                description=desc,
            )
            expense = result["expense"]
            print(
                f"[Success] Expense recorded (ID {expense.expense_id}): "
                f"{expense.amount:.2f} in {expense.category} on {expense.date.isoformat()}."
            )
            if not result["has_budget"]:
                print(f"[Info] No budget is currently set for category '{expense.category}' in this period.")
            for b in result["matched_budgets"]:
                print(f"  Updated Budget -> {b.get_summary()}")
            for alert in result["alerts"]:
                print(f"  [ALERT] {alert}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _view_expenses(self, user_id: int) -> None:
        expenses = self._budgets.get_expenses(user_id)
        if not expenses:
            print("[Info] No expenses recorded yet.")
            return
        for e in expenses:
            desc = f" — {e.description}" if e.description else ""
            print(f"  ID {e.expense_id}: {e.date.isoformat()} | {e.category} | {e.amount:.2f}{desc}")

    def _edit_expense(self, user_id: int) -> None:
        self._view_expenses(user_id)
        try:
            expense_id = int(input("\nEnter Expense ID to edit: ").strip())
            amt_raw = input("New Amount (blank to keep): ").strip()
            exp_date = _parse_date("New Date YYYY-MM-DD (blank to keep): ", allow_empty=True)
            category = input("New Category (blank to keep): ").strip() or None
            desc = input("New Description (blank to keep): ").strip()

            result = self._budgets.edit_expense(
                user_id=user_id,
                expense_id=expense_id,
                amount=float(amt_raw) if amt_raw else None,
                expense_date=exp_date,
                category=category,
                description=desc if desc else None,
            )
            print("[Success] Expense updated.")
            for b in result["matched_budgets"]:
                print(f"  Updated Budget -> {b.get_summary()}")
            for alert in result["alerts"]:
                print(f"  [ALERT] {alert}")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _delete_expense(self, user_id: int) -> None:
        self._view_expenses(user_id)
        try:
            expense_id = int(input("\nEnter Expense ID to delete: ").strip())
            if input("Confirm deletion? (y/n): ").strip().lower() == "y":
                if self._budgets.delete_expense(user_id, expense_id):
                    print("[Success] Expense deleted and budget totals recalculated.")
                else:
                    print("[Error] Expense not found.")
        except ValueError:
            print("[Error] Please enter a valid numeric ID.")
