# Personal Assistant Application — Software Engineering Course Project (Fall 2026)

A single-user-per-account **Personal Assistant Application** built in Python (standard library + SQLite) following **MVC architecture** and **SOLID design principles**, directly implementing our Phase 1 & Phase 2 Software Requirements Specification (SRS, Sections 1–14).

## Team Members
| Student Name | University ID |
| :--- | :--- |
| Hussein Khaled Fahim | 20230125 |
| Kareem Ahmed Abdel Fattah | 20230293 |
| Alaa El-Din Abdullah Hassan Ali | 20220930 |
| Qussay Mohamed Mohamoud Aqeel | 20230722 |
| Abdulla Mahrez Ali | 20230703 |

**Teaching Assistant:** Randa Ayman A. Elbahery

---

## Project Overview & Implemented Scope (`FR1–FR15`)
The application provides university students, faculty, and staff with one private workspace covering six core modules:
1. **User Account & Personal Profile (`FR1–FR3`)**: Account registration (unique email, ≥ 8-character password securely hashed via PBKDF2-HMAC-SHA256), private login/logout, profile editing, password change (with current-password verification), and strict 100% per-user data isolation (`user_id` scoping on every query/mutation).
2. **Appointment & Task Management (`FR4–FR6`)**: CRUD for appointments with day/week/month views, time validation (`end_time > start_time`), and non-blocking schedule conflict detection (`Start_A < End_B and Start_B < End_A`) offering **Confirm** or **Reschedule**; CRUD for tasks with due dates, priorities (`Low`/`Medium`/`High`), distinct status badges, and automatic **Overdue** marking for uncompleted past-due tasks.
3. **Personal Goal Management (`FR7–FR8`)**: CRUD for goals and progress tracking (`0–100%` with visual progress bars); `0%` = `Not Started`, `1–99%` = `In Progress`, and `100%` = automatically `Completed`.
4. **Event Management & In-App Notifications (`FR9–FR10`)**: CRUD for personal/social events with optional reminder lead times (e.g., 1 hour, 1 day, 3 days before) and in-app notification alerts when reminder times are reached.
5. **Budget & Expense Management (`FR11–FR13`)**: Define budgets with customizable warning thresholds (default `80%`), manually record/edit/delete expenses, immediately recalculate totals and remaining balances, and trigger in-app **Threshold Reached** (`>= threshold%`) and **Budget Exceeded** (`> 100%`, while still saving the expense) alerts.
6. **Personal Dashboard & Filterable Summaries (`FR14–FR15`)**: Dashboard displaying upcoming appointments/events (next 7 days), pending/overdue tasks, active goals, budget statuses, and active in-app alerts, plus filterable goal and financial summaries by period, category, and status.

> **Scope Boundaries Maintained:** No Administrator role (only `New User (Guest)` and `Registered User`), no automatic bank integration or online payments, no external SMS/email gateways or calendar sync, and no multi-user data sharing.

---

## Refined Design: OOP, MVC & SOLID Principles

### Modular Folder Structure
```text
.
├── app.py                      # Flask Web App factory & entry point (http://127.0.0.1:5000)
├── main.py                     # Console (CLI) composition root & entry point
├── requirements.txt            # Python dependencies (Flask, pytest)
├── models/                     # Domain Entities (Section 11 Class Diagram)
│   ├── user.py                 # User (salted password hashing & validation)
│   ├── scheduled_item.py       # ScheduledItem (Abstract Base Class)
│   ├── appointment.py          # Appointment(ScheduledItem)
│   ├── task.py                 # Task(ScheduledItem)
│   ├── event.py                # Event(ScheduledItem)
│   ├── goal.py                 # Goal
│   └── finance.py              # Budget & Expense
├── repositories/               # Data Access Layer (SQLite + Interfaces)
│   ├── database.py             # DatabaseManager (auto-initializes schema)
│   ├── interfaces.py           # IUserRepository, IScheduleRepository, IGoalRepository, IBudgetRepository
│   ├── user_repo.py            # SQLiteUserRepository
│   ├── schedule_repo.py        # SQLiteScheduleRepository
│   ├── goal_repo.py            # SQLiteGoalRepository
│   └── budget_repo.py          # SQLiteBudgetRepository
├── controllers/                # Business Logic Layer (MVC Controllers — shared by Web & CLI)
│   ├── auth_controller.py
│   ├── schedule_controller.py
│   ├── goal_controller.py
│   ├── budget_controller.py
│   └── dashboard_controller.py
├── routes/                     # Thin Flask HTTP Blueprints (Web Presentation Layer)
│   ├── auth_routes.py          # /login, /register, /logout, /profile
│   ├── dashboard_routes.py     # /, /dashboard, /summaries
│   ├── schedule_routes.py      # /appointments, /tasks, /events
│   ├── goal_routes.py          # /goals
│   └── budget_routes.py        # /budgets, /expenses
├── templates/                  # Modern Bootstrap 5 Jinja2 HTML templates
├── static/css/style.css        # Custom modern theme styling
├── views/                      # Console (CLI) Presentation Layer
│   ├── auth_view.py
│   ├── schedule_view.py
│   ├── goal_budget_view.py
│   └── dashboard_view.py
└── tests/
    ├── test_acceptance.py      # Automated Acceptance Tests (Section 10)
    └── test_web.py             # Flask Web UI Integration Tests
```

### How OOP Pillars Were Applied
- **Encapsulation**: Domain classes store protected/private attributes (`_password_hash`, `_start_time`, `_progress`, `_limit_amount`, etc.) behind validated `@property` accessors and domain methods.
- **Abstraction**: `ScheduledItem(ABC)` defines the abstract `@abstractmethod get_summary()`; `repositories/interfaces.py` defines abstract persistence contracts.
- **Inheritance**: `Appointment`, `Task`, and `Event` inherit shared fields (`item_id`, `user_id`, `title`, `date`, `description`) and `update()` from `ScheduledItem`.
- **Polymorphism**: `Appointment`, `Task`, and `Event` each override `get_summary()`. `DashboardController` and `DashboardView` iterate uniformly over `list[ScheduledItem]` without type-checking chains.

### How SOLID Principles Were Applied
- **Single Responsibility Principle (SRP)**: Separated domain entities (`models/`), SQLite persistence (`repositories/`), business rules (`controllers/`), and CLI I/O (`views/`).
- **Open/Closed Principle (OCP)**: Adding a new `ScheduledItem` subclass automatically integrates with the Dashboard summary pipeline by implementing `get_summary()`.
- **Liskov Substitution Principle (LSP)**: Any `ScheduledItem` subclass (`Appointment`, `Task`, `Event`) can be substituted wherever `ScheduledItem` is expected.
- **Interface Segregation Principle (ISP)**: Persistence interfaces are split into focused contracts (`IUserRepository`, `IScheduleRepository`, `IGoalRepository`, `IBudgetRepository`) so each controller only depends on the methods it needs.
- **Dependency Inversion Principle (DIP)**: High-level controllers depend on abstract repository interfaces injected through `__init__`. `main.py` injects file-backed SQLite repositories (`personal_assistant.db`), while `tests/test_acceptance.py` injects an in-memory SQLite database (`:memory:`).

---

## Setup & Running the Application
**Requirements:** Python 3.10+.

### Option 1: Modern Flask Web Application (Recommended)
Because the backend strictly follows **MVC & SOLID principles** (SRP, ISP, DIP), we added a full Flask Web UI (`routes/`, `templates/`, `static/`) directly on top of the existing `controllers/` and `repositories/` without duplicating or changing any core business logic.

```bash
pip install -r requirements.txt
python app.py
```
Then open your browser at **`http://127.0.0.1:5000`**.

### Option 2: Console (CLI) Application (Zero Dependencies)
The original menu-driven Python Console UI remains fully functional using only the Python standard library:

```bash
python main.py
```

The SQLite database (`personal_assistant.db`) is created and initialized automatically on first startup.

---

## Automated Testing (Section 10 Acceptance Tests)
Run the automated acceptance test suite using Python's built-in `unittest` (or `pytest` if installed):

```bash
python -m unittest discover -v tests
```

Included automated acceptance tests (`tests/test_acceptance.py`):
- **AT1 (`FR1`)**: Registration, duplicate-email rejection, weak password (< 8 chars) rejection.
- **AT2 (`FR2`, `NFR2`)**: Valid/invalid login, logout session guard, and 100% multi-user data isolation.
- **AT3 (`FR3`)**: Profile update persistence and password change with current-password verification.
- **AT5 (`FR4`, `FR5`)**: Appointment time validation, conflict detection (Confirm & Reschedule), non-overlapping boundary case (`10:00–11:00` vs `11:00–12:00`), and edit conflict detection.
- **AT6 (`FR6`)**: Task lifecycle transitions (`Pending` → `In Progress` → `Completed`) and automatic `Overdue` marking.
- **AT8 (`FR8`)**: Goal progress updates (`40%` → `In Progress`, `100%` → `Completed`) and out-of-range rejection (`120%`, `-5%`).
- **AT10 (`FR10`)**: In-app event reminder notification triggering vs. events without reminders.
- **AT13 (`FR11–FR13`)**: Budget limit/expense validation, `80%` threshold warning, `> 100%` over-budget alert (while saving the expense), and immediate recalculation upon expense deletion.
- **AT14 & AT15 (`FR14–FR15`)**: Dashboard 7-day horizon, empty account state, polymorphic summaries, and filterable goal & financial summaries.

---

## Manual Testing Checklist
- [ ] Register a new account and verify weak passwords (< 8 chars) and duplicate emails are rejected.
- [ ] Log in and verify the Personal Dashboard renders cleanly with empty-state messages.
- [ ] Add two overlapping appointments and verify the non-blocking Conflict Alert offers Confirm / Reschedule.
- [ ] Add a task, transition its status (`Pending` → `In Progress` → `Completed`), and verify distinct status badges.
- [ ] Add a goal and update progress to `40%`, `100%` (auto-completed), and test rejecting `120%`.
- [ ] Add an event with a reminder and check **Events → Check Active Event Notifications**.
- [ ] Define a budget, add expenses crossing `80%` and `100%`, then delete an expense and verify immediate recalculation.
- [ ] Test **Filterable Summaries** for goals (by status/category) and finances (by period/category).
- [ ] Log out, register a second user, and verify zero data visibility from the first user.
