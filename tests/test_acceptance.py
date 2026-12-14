"""Automated Acceptance Tests directly traceable to SRS Section 10 (AT1-AT15).

Run with:
    python -m unittest discover -v tests
or:
    pytest -v
"""

from __future__ import annotations

import unittest
from datetime import date, datetime, time, timedelta

from controllers.auth_controller import AuthController
from controllers.budget_controller import BudgetController
from controllers.dashboard_controller import DashboardController
from controllers.goal_controller import GoalController
from controllers.schedule_controller import ScheduleController
from models.scheduled_item import ScheduledItem
from repositories.budget_repo import SQLiteBudgetRepository
from repositories.database import DatabaseManager
from repositories.goal_repo import SQLiteGoalRepository
from repositories.schedule_repo import SQLiteScheduleRepository
from repositories.user_repo import SQLiteUserRepository


class TestAcceptanceSuite(unittest.TestCase):
    """End-to-end acceptance tests using an isolated in-memory SQLite database."""

    def setUp(self) -> None:
        self.db = DatabaseManager(":memory:")
        self.user_repo = SQLiteUserRepository(self.db)
        self.schedule_repo = SQLiteScheduleRepository(self.db)
        self.goal_repo = SQLiteGoalRepository(self.db)
        self.budget_repo = SQLiteBudgetRepository(self.db)

        self.auth = AuthController(self.user_repo)
        self.schedule = ScheduleController(self.schedule_repo)
        self.goals = GoalController(self.goal_repo)
        self.budgets = BudgetController(self.budget_repo)
        self.dashboard = DashboardController(
            self.schedule_repo, self.goal_repo, self.budget_repo
        )

    def tearDown(self) -> None:
        self.db.close()

    def _register_and_login(
        self,
        name: str = "Sara Ali",
        email: str = "sara.ali@univ.edu",
        password: str = "Passw0rd1",
    ) -> int:
        self.auth.register(name=name, email=email, password=password, confirm_password=password)
        user = self.auth.login(email=email, password=password)
        assert user.user_id is not None
        return user.user_id

    # -------------------------------------------------------------------------
    # AT1 (FR1): Account Registration, Duplicate Email & Weak Password Rejection
    # -------------------------------------------------------------------------
    def test_at1_account_registration_and_validation(self) -> None:
        # Step 1: Valid registration
        user = self.auth.register("Sara Ali", "sara.ali@univ.edu", "Passw0rd1", "Passw0rd1")
        self.assertIsNotNone(user.user_id)
        self.assertEqual(user.email, "sara.ali@univ.edu")
        self.assertNotEqual(user.password_hash, "Passw0rd1")  # Must be hashed

        # Step 2: Duplicate email rejected
        with self.assertRaisesRegex(ValueError, "already registered"):
            self.auth.register("Sara Duplicate", "sara.ali@univ.edu", "Another123", "Another123")

        # Step 3: Weak password (< 8 characters) rejected
        with self.assertRaisesRegex(ValueError, "at least 8 characters"):
            self.auth.register("Omar Adel", "omar.adel@univ.edu", "Pass12", "Pass12")

    # -------------------------------------------------------------------------
    # AT2 (FR2 & NFR2): Login, Logout, Auth Guard & Strict Data Isolation
    # -------------------------------------------------------------------------
    def test_at2_authentication_logout_and_data_isolation(self) -> None:
        sara_id = self._register_and_login("Sara Ali", "sara.ali@univ.edu", "Passw0rd1")
        self.assertTrue(self.auth.is_authenticated())

        # Create private records for Sara
        future = date.today() + timedelta(days=2)
        sara_task = self.schedule.add_task(sara_id, "Sara Private Task", future, "High")
        self.goals.add_goal(sara_id, "Sara Private Goal", "Education", future)

        # Step 2: Logout blocks protected operations
        self.auth.logout()
        self.assertFalse(self.auth.is_authenticated())
        with self.assertRaises(PermissionError):
            self.auth.require_authenticated_user()

        # Step 3: Wrong password rejected
        with self.assertRaisesRegex(ValueError, "Invalid email or password"):
            self.auth.login("sara.ali@univ.edu", "WrongPass9")

        # Strict multi-user data isolation check (NFR2)
        omar_id = self._register_and_login("Omar Adel", "omar.adel@univ.edu", "OmarPass1")
        self.assertEqual(self.schedule.get_tasks(omar_id), [])
        self.assertEqual(self.goals.get_goals(omar_id), [])
        # Omar cannot delete or modify Sara's task
        self.assertFalse(self.schedule.delete_task(omar_id, sara_task.item_id))  # type: ignore[arg-type]
        self.assertEqual(len(self.schedule.get_tasks(sara_id)), 1)

    # -------------------------------------------------------------------------
    # AT3 (FR3): Profile Update and Password Change
    # -------------------------------------------------------------------------
    def test_at3_profile_update_and_password_change(self) -> None:
        self._register_and_login("Sara Ali", "sara.ali@univ.edu", "Passw0rd1")

        # Step 1: Update name and verify persistence across login
        self.auth.update_profile("Sara M. Ali", "sara.ali@univ.edu")
        self.auth.logout()
        relogged = self.auth.login("sara.ali@univ.edu", "Passw0rd1")
        self.assertEqual(relogged.name, "Sara M. Ali")

        # Step 2: Wrong current password rejected
        with self.assertRaisesRegex(ValueError, "Current password is incorrect"):
            self.auth.change_password("Incorrect1", "NewPass456", "NewPass456")

        # Step 3: Valid password change succeeds; old fails, new succeeds
        self.auth.change_password("Passw0rd1", "NewPass456", "NewPass456")
        self.auth.logout()
        with self.assertRaises(ValueError):
            self.auth.login("sara.ali@univ.edu", "Passw0rd1")
        self.assertIsNotNone(self.auth.login("sara.ali@univ.edu", "NewPass456"))

    # -------------------------------------------------------------------------
    # AT5 (FR5 & FR4): Appointment Conflict Detection & Boundary Case
    # -------------------------------------------------------------------------
    def test_at5_appointment_conflict_detection_and_boundary(self) -> None:
        user_id = self._register_and_login()
        d = date.today() + timedelta(days=3)

        # Invalid time window rejected (FR4)
        with self.assertRaisesRegex(ValueError, "End time must be after start time"):
            self.schedule.add_appointment(user_id, "Bad Time", d, time(10, 0), time(9, 0))

        # Precondition: existing appointment 10:00 - 11:00
        base, conflicts = self.schedule.add_appointment(
            user_id, "Team Standup", d, time(10, 0), time(11, 0), location="Room B2"
        )
        self.assertIsNotNone(base)
        self.assertEqual(conflicts, [])

        # Step 1a: Overlapping 10:30 - 11:30 without confirmation -> alert returned, not saved
        reschedule_attempt, conflicts = self.schedule.add_appointment(
            user_id, "Overlap Meeting", d, time(10, 30), time(11, 30), allow_conflict=False
        )
        self.assertIsNone(reschedule_attempt)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].title, "Team Standup")

        # Step 1b: Confirming despite conflict saves both
        confirmed, conflicts = self.schedule.add_appointment(
            user_id, "Overlap Meeting", d, time(10, 30), time(11, 30), allow_conflict=True
        )
        self.assertIsNotNone(confirmed)
        self.assertEqual(len(conflicts), 1)

        # Step 2: Boundary case (11:00 - 12:00 touching 10:00 - 11:00) -> no overlap with base
        # Delete the 10:30-11:30 appointment first to isolate the exact 10:00-11:00 vs 11:00-12:00 test
        self.schedule.delete_appointment(user_id, confirmed.item_id)  # type: ignore[union-attr,arg-type]
        touching, conflicts = self.schedule.add_appointment(
            user_id, "Back-to-Back", d, time(11, 0), time(12, 0), allow_conflict=False
        )
        self.assertIsNotNone(touching)
        self.assertEqual(conflicts, [])

        # Step 3: Editing a 13:00-14:00 appointment to 10:30-11:30 triggers conflict alert
        afternoon, _ = self.schedule.add_appointment(
            user_id, "Afternoon Sync", d, time(13, 0), time(14, 0)
        )
        assert afternoon and afternoon.item_id is not None
        edited, edit_conflicts = self.schedule.edit_appointment(
            user_id,
            afternoon.item_id,
            start_time=time(10, 30),
            end_time=time(11, 30),
            allow_conflict=False,
        )
        self.assertIsNone(edited)
        self.assertGreaterEqual(len(edit_conflicts), 1)

    # -------------------------------------------------------------------------
    # AT6 (FR6): Task Status Transitions & Automatic Overdue Marking
    # -------------------------------------------------------------------------
    def test_at6_task_status_and_automatic_overdue(self) -> None:
        user_id = self._register_and_login()
        future_due = date.today() + timedelta(days=5)

        # Step 1: Created as Pending
        task = self.schedule.add_task(user_id, "Submit Report", future_due, "High")
        self.assertEqual(task.status, "Pending")

        # Step 2: Update status Pending -> In Progress -> Completed
        assert task.item_id is not None
        task = self.schedule.update_task_status(user_id, task.item_id, "In Progress")
        self.assertEqual(task.status, "In Progress")
        self.assertIn("[IN PROGRESS]", task.get_summary())

        task = self.schedule.update_task_status(user_id, task.item_id, "Completed")
        self.assertEqual(task.status, "Completed")
        self.assertIn("[COMPLETED]", task.get_summary())

        # Step 3: Edit priority then delete
        task = self.schedule.edit_task(user_id, task.item_id, priority="Low")
        self.assertEqual(task.priority, "Low")
        self.assertTrue(self.schedule.delete_task(user_id, task.item_id))

        # Step 4: Past-due Pending task -> automatically Overdue; Completed stays Completed
        past_due = date.today() - timedelta(days=2)
        pending_past = self.schedule.add_task(
            user_id, "Overdue Homework", past_due, "High", allow_past_due=True
        )
        completed_past = self.schedule.add_task(
            user_id, "Finished Homework", past_due, "Medium", allow_past_due=True
        )
        assert completed_past.item_id is not None
        self.schedule.update_task_status(user_id, completed_past.item_id, "Completed")

        refreshed = {t.title: t for t in self.schedule.get_tasks(user_id)}
        self.assertEqual(refreshed["Overdue Homework"].status, "Overdue")
        self.assertEqual(refreshed["Finished Homework"].status, "Completed")
        self.assertIsNotNone(pending_past.item_id)

    # -------------------------------------------------------------------------
    # AT8 (FR8): Goal Progress Updates, Auto-Completion at 100%, Range Validation
    # -------------------------------------------------------------------------
    def test_at8_goal_progress_and_auto_completion(self) -> None:
        user_id = self._register_and_login()
        target = date.today() + timedelta(days=30)
        goal = self.goals.add_goal(user_id, "Learn Python", "Education", target, "Online course")
        assert goal.goal_id is not None
        self.assertEqual(goal.progress, 0.0)
        self.assertEqual(goal.get_status(), "Not Started")

        # Step 1: Update progress to 40% -> In Progress
        goal = self.goals.update_goal_progress(user_id, goal.goal_id, 40)
        self.assertEqual(goal.progress, 40.0)
        self.assertEqual(goal.get_status(), "In Progress")

        # Step 2: Update progress to 100% -> automatically Completed
        goal = self.goals.update_goal_progress(user_id, goal.goal_id, 100)
        self.assertEqual(goal.progress, 100.0)
        self.assertEqual(goal.get_status(), "Completed")

        # Step 3: Out-of-range progress (120% and -5%) rejected, previous value retained
        with self.assertRaisesRegex(ValueError, "between 0% and 100%"):
            self.goals.update_goal_progress(user_id, goal.goal_id, 120)
        with self.assertRaisesRegex(ValueError, "between 0% and 100%"):
            self.goals.update_goal_progress(user_id, goal.goal_id, -5)

        stored = self.goals.get_goals(user_id)[0]
        self.assertEqual(stored.progress, 100.0)
        self.assertEqual(stored.get_status(), "Completed")

    # -------------------------------------------------------------------------
    # AT10 (FR10): Event In-App Reminder Notifications
    # -------------------------------------------------------------------------
    def test_at10_event_in_app_notifications(self) -> None:
        user_id = self._register_and_login()
        event_date = date.today() + timedelta(days=5)

        # Event 1 with 1-day (1440 min) reminder; Event 2 with no reminder
        self.schedule.add_event(
            user_id,
            "Ahmed's Birthday",
            event_date,
            time(18, 0),
            "Social",
            "Dinner",
            notify_before_minutes=1440,
        )
        self.schedule.add_event(
            user_id,
            "Casual Meetup",
            event_date,
            time(18, 0),
            "Social",
            notify_before_minutes=None,
        )

        # At 18:00 the day before E -> Event 1 triggers, Event 2 does not
        trigger_time = datetime.combine(event_date - timedelta(days=1), time(18, 0))
        due = self.schedule.get_due_notifications(user_id, now=trigger_time)
        self.assertEqual(len(due), 1)
        self.assertEqual(due[0][0].title, "Ahmed's Birthday")
        self.assertIn("REMINDER", due[0][1])

    # -------------------------------------------------------------------------
    # AT13 (FR13 & FR11/FR12): Budget Calculations, Threshold, Exceeded, Deletion
    # -------------------------------------------------------------------------
    def test_at13_budget_calculations_alerts_and_deletion_recalculation(self) -> None:
        user_id = self._register_and_login()
        nov_start = date(2026, 11, 1)
        nov_end = date(2026, 11, 30)

        # Create Food budget (Limit=1000, default threshold=80%)
        budget = self.budgets.add_budget(user_id, "Food", nov_start, nov_end, 1000.0)
        assert budget.budget_id is not None
        self.assertEqual(budget.threshold, 80.0)
        self.assertEqual(budget.get_status(), "Within Budget")

        # Reject invalid budget/expense amounts (FR11/FR12)
        with self.assertRaises(ValueError):
            self.budgets.add_budget(user_id, "Food", nov_start, nov_end, 0)
        with self.assertRaises(ValueError):
            self.budgets.add_expense(user_id, -50, date(2026, 11, 2), "Food")

        # Step 1: Record expenses of 300 and 200 -> Total=500, Remaining=500, no alert
        res1 = self.budgets.add_expense(user_id, 300.0, date(2026, 11, 2), "Food", "Groceries")
        res2 = self.budgets.add_expense(user_id, 200.0, date(2026, 11, 5), "Food")
        b = self.budgets.get_budget(user_id, budget.budget_id)
        assert b is not None
        self.assertEqual(b.spent, 500.0)
        self.assertEqual(b.calculate_remaining(), 500.0)
        self.assertEqual(b.get_status(), "Within Budget")
        self.assertEqual(res2["alerts"], [])

        # Step 2: Add expense of 300 -> Total=800 (80%), Remaining=200, warning alert shown
        res3 = self.budgets.add_expense(user_id, 300.0, date(2026, 11, 10), "Food")
        b = self.budgets.get_budget(user_id, budget.budget_id)
        assert b is not None
        self.assertEqual(b.spent, 800.0)
        self.assertEqual(b.calculate_remaining(), 200.0)
        self.assertEqual(b.get_status(), "Threshold Reached")
        self.assertEqual(len(res3["alerts"]), 1)
        self.assertIn("THRESHOLD WARNING", res3["alerts"][0])

        # Step 3: Add expense of 250 -> Total=1050, Remaining=-50, over-budget alert (still saved!)
        res4 = self.budgets.add_expense(user_id, 250.0, date(2026, 11, 15), "Food")
        b = self.budgets.get_budget(user_id, budget.budget_id)
        assert b is not None
        self.assertEqual(b.spent, 1050.0)
        self.assertEqual(b.calculate_remaining(), -50.0)
        self.assertEqual(b.get_status(), "Exceeded")
        self.assertEqual(len(res4["alerts"]), 1)
        self.assertIn("BUDGET EXCEEDED", res4["alerts"][0])

        # Step 4: Delete one expense of 300 -> Total=750, Remaining=250, alert cleared
        exp1_id = res1["expense"].expense_id
        self.assertTrue(self.budgets.delete_expense(user_id, exp1_id))
        b = self.budgets.get_budget(user_id, budget.budget_id)
        assert b is not None
        self.assertEqual(b.spent, 750.0)
        self.assertEqual(b.calculate_remaining(), 250.0)
        self.assertEqual(b.get_status(), "Within Budget")
        self.assertIsNone(b.get_alert_message())

    # -------------------------------------------------------------------------
    # AT14 & AT15 (FR14 & FR15): Dashboard 7-Day Horizon, Polymorphism & Filters
    # -------------------------------------------------------------------------
    def test_at14_and_at15_dashboard_and_filterable_summaries(self) -> None:
        user_a = self._register_and_login("User A", "a@univ.edu", "PasswordA1")
        today = date.today()

        # Appointment within 7 days, Event within 7 days, Appointment 10 days ahead
        self.schedule.add_appointment(user_a, "Soon Appt", today + timedelta(days=2), time(9, 0), time(10, 0))
        self.schedule.add_appointment(user_a, "Far Appt", today + timedelta(days=10), time(9, 0), time(10, 0))
        self.schedule.add_event(user_a, "Soon Event", today + timedelta(days=3), time(17, 0), "Social")

        # Goals with different statuses
        g_done = self.goals.add_goal(user_a, "Goal Done", "Education", today + timedelta(days=20))
        g_prog = self.goals.add_goal(user_a, "Goal 40%", "Fitness", today + timedelta(days=20))
        self.goals.add_goal(user_a, "Goal 0%", "Project", today + timedelta(days=20))
        self.goals.update_goal_progress(user_a, g_done.goal_id, 100)  # type: ignore[arg-type]
        self.goals.update_goal_progress(user_a, g_prog.goal_id, 40)  # type: ignore[arg-type]

        # Expenses across October and November
        self.budgets.add_expense(user_a, 300.0, date(2026, 11, 5), "Food")
        self.budgets.add_expense(user_a, 100.0, date(2026, 11, 6), "Transport")
        self.budgets.add_expense(user_a, 200.0, date(2026, 10, 15), "Food")

        # AT14: Dashboard excludes 10-day appointment, uses ScheduledItem polymorphism
        dash_a = self.dashboard.get_dashboard_data(user_a, now=datetime.combine(today, time(8, 0)))
        upcoming_titles = [item.title for item in dash_a["upcoming_items"]]
        self.assertIn("Soon Appt", upcoming_titles)
        self.assertIn("Soon Event", upcoming_titles)
        self.assertNotIn("Far Appt", upcoming_titles)
        for item in dash_a["upcoming_items"]:
            self.assertIsInstance(item, ScheduledItem)
            self.assertIsInstance(item.get_summary(), str)

        # AT14: Empty account state for User B
        user_b = self._register_and_login("User B", "b@univ.edu", "PasswordB1")
        dash_b = self.dashboard.get_dashboard_data(user_b)
        self.assertEqual(dash_b["upcoming_items"], [])
        self.assertEqual(dash_b["open_tasks"], [])
        self.assertEqual(dash_b["active_goals"], [])
        self.assertEqual(dash_b["budgets"], [])

        # AT15: Filter goals by Status=Completed
        completed_goals = self.dashboard.get_goal_summary(user_a, status="Completed")
        self.assertEqual([g.title for g in completed_goals], ["Goal Done"])

        # AT15: Filter financial summary by Period=November & Category=Food
        fin_summary = self.dashboard.get_financial_summary(
            user_a,
            category="Food",
            period_start=date(2026, 11, 1),
            period_end=date(2026, 11, 30),
        )
        self.assertEqual(fin_summary["total_expenses"], 300.0)
        self.assertEqual(len(fin_summary["expenses"]), 1)


if __name__ == "__main__":
    unittest.main()
