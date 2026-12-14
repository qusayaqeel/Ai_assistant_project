"""Budget and expense management controller (FR11, FR12, FR13, FR15)."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from models.finance import Budget, Expense
from repositories.interfaces import IBudgetRepository


class BudgetController:
    """Manages budgets, manual expenses, real-time calculations, and budget alerts."""

    def __init__(self, budget_repo: IBudgetRepository) -> None:
        self._repo = budget_repo

    # =========================================================================
    # Budgets (FR11)
    # =========================================================================
    def add_budget(
        self,
        user_id: int,
        category: str,
        period_start: date,
        period_end: date,
        limit_amount: float,
        threshold: Optional[float] = None,
    ) -> Budget:
        """Define a budget for a period/category (default warning threshold = 80%)."""
        effective_threshold = (
            Budget.DEFAULT_THRESHOLD if threshold is None else threshold
        )
        budget = Budget(
            user_id=user_id,
            category=category,
            period_start=period_start,
            period_end=period_end,
            limit_amount=limit_amount,
            threshold=effective_threshold,
        )
        return self._repo.create_budget(budget)

    def get_budgets(self, user_id: int) -> List[Budget]:
        """Return all budgets for the user with recalculated spent totals."""
        return self._repo.list_budgets(user_id)

    def get_budget(self, user_id: int, budget_id: int) -> Optional[Budget]:
        return self._repo.get_budget(user_id, budget_id)

    def edit_budget(
        self,
        user_id: int,
        budget_id: int,
        category: Optional[str] = None,
        period_start: Optional[date] = None,
        period_end: Optional[date] = None,
        limit_amount: Optional[float] = None,
        threshold: Optional[float] = None,
    ) -> Budget:
        budget = self._repo.get_budget(user_id, budget_id)
        if budget is None:
            raise ValueError("Budget not found.")
        if category is not None:
            budget.category = category
        new_start = period_start if period_start is not None else budget.period_start
        new_end = period_end if period_end is not None else budget.period_end
        budget.set_period(new_start, new_end)
        if limit_amount is not None:
            budget.limit_amount = limit_amount
        if threshold is not None:
            budget.threshold = threshold
        self._repo.update_budget(budget)
        budget.spent = self._repo.calculate_spent_for_budget(budget)
        return budget

    def delete_budget(self, user_id: int, budget_id: int) -> bool:
        return self._repo.delete_budget(user_id, budget_id)

    # =========================================================================
    # Expenses & Automatic Recalculation / Alerts (FR12, FR13)
    # =========================================================================
    def _evaluate_matching_budgets(
        self, user_id: int, expense: Expense
    ) -> Dict[str, Any]:
        """Find all budgets matching an expense and evaluate status/alerts."""
        budgets = self._repo.list_budgets(user_id)
        matched = [b for b in budgets if b.matches_expense(expense)]
        alerts: List[str] = []
        for b in matched:
            msg = b.get_alert_message()
            if msg:
                alerts.append(msg)
        return {
            "matched_budgets": matched,
            "alerts": alerts,
            "has_budget": len(matched) > 0,
        }

    def add_expense(
        self,
        user_id: int,
        amount: float,
        expense_date: date,
        category: str,
        description: str = "",
    ) -> Dict[str, Any]:
        """Record an expense, recalculate matching budgets, and return any alerts (FR12/FR13).

        Per business rules: expenses exceeding 100% are ALWAYS saved while triggering
        an over-budget alert.
        """
        expense = Expense(
            user_id=user_id,
            amount=amount,
            expense_date=expense_date,
            category=category,
            description=description,
        )
        # Link to first matching budget if one exists
        for b in self._repo.list_budgets(user_id):
            if b.matches_expense(expense):
                expense.budget_id = b.budget_id
                break

        saved = self._repo.create_expense(expense)
        evaluation = self._evaluate_matching_budgets(user_id, saved)
        return {
            "expense": saved,
            "matched_budgets": evaluation["matched_budgets"],
            "alerts": evaluation["alerts"],
            "has_budget": evaluation["has_budget"],
        }

    def get_expenses(
        self,
        user_id: int,
        category: Optional[str] = None,
        period_start: Optional[date] = None,
        period_end: Optional[date] = None,
    ) -> List[Expense]:
        if period_start and period_end and period_start > period_end:
            raise ValueError("Filter start date cannot be after end date.")
        return self._repo.list_expenses(
            user_id=user_id,
            category=category,
            start_date=period_start,
            end_date=period_end,
        )

    def edit_expense(
        self,
        user_id: int,
        expense_id: int,
        amount: Optional[float] = None,
        expense_date: Optional[date] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Edit an expense and immediately recalculate matching budgets."""
        expense = self._repo.get_expense(user_id, expense_id)
        if expense is None:
            raise ValueError("Expense not found.")

        expense.edit(
            amount=amount if amount is not None else expense.amount,
            expense_date=expense_date if expense_date is not None else expense.date,
            category=category if category is not None else expense.category,
            description=description if description is not None else expense.description,
        )
        expense.budget_id = None
        for b in self._repo.list_budgets(user_id):
            if b.matches_expense(expense):
                expense.budget_id = b.budget_id
                break

        self._repo.update_expense(expense)
        evaluation = self._evaluate_matching_budgets(user_id, expense)
        return {
            "expense": expense,
            "matched_budgets": evaluation["matched_budgets"],
            "alerts": evaluation["alerts"],
            "has_budget": evaluation["has_budget"],
        }

    def delete_expense(self, user_id: int, expense_id: int) -> bool:
        """Delete an expense; subsequent budget reads immediately reflect updated totals."""
        return self._repo.delete_expense(user_id, expense_id)

    def get_active_budget_alerts(self, user_id: int) -> List[str]:
        """Return all active threshold/over-budget alerts for the user."""
        alerts: List[str] = []
        for budget in self._repo.list_budgets(user_id):
            msg = budget.get_alert_message()
            if msg:
                alerts.append(msg)
        return alerts

    def get_financial_summary(
        self,
        user_id: int,
        category: Optional[str] = None,
        period_start: Optional[date] = None,
        period_end: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Return filterable financial summary (FR15)."""
        expenses = self.get_expenses(
            user_id=user_id,
            category=category,
            period_start=period_start,
            period_end=period_end,
        )
        total_expenses = round(sum(e.amount for e in expenses), 2)

        budgets = self._repo.list_budgets(user_id)
        if category:
            budgets = [b for b in budgets if b.category.lower() == category.strip().lower()]
        if period_start:
            budgets = [b for b in budgets if b.period_end >= period_start]
        if period_end:
            budgets = [b for b in budgets if b.period_start <= period_end]

        return {
            "expenses": expenses,
            "total_expenses": total_expenses,
            "budgets": budgets,
        }
