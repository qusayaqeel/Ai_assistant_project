"""Flask Web Application factory wiring the existing MVC + SOLID backend."""

from __future__ import annotations

import os
from typing import Optional

from flask import Flask, g, session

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
from routes.auth_routes import auth_bp
from routes.budget_routes import budget_bp
from routes.dashboard_routes import dashboard_bp
from routes.goal_routes import goal_bp
from routes.schedule_routes import schedule_bp


def create_app(
    db_path: str = "personal_assistant.db",
    secret_key: Optional[str] = None,
) -> Flask:
    """Create and configure the Flask web app using Dependency Injection (DIP)."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = secret_key or os.environ.get(
        "FLASK_SECRET_KEY", "personal-assistant-fall26-dev-secret"
    )

    # Wire existing repositories & controllers (zero duplicated business logic)
    db = DatabaseManager(db_path=db_path)
    user_repo = SQLiteUserRepository(db)
    schedule_repo = SQLiteScheduleRepository(db)
    goal_repo = SQLiteGoalRepository(db)
    budget_repo = SQLiteBudgetRepository(db)

    app.config["DB_MANAGER"] = db
    app.config["AUTH_CTRL"] = AuthController(user_repo)
    app.config["SCHEDULE_CTRL"] = ScheduleController(schedule_repo)
    app.config["GOAL_CTRL"] = GoalController(goal_repo)
    app.config["BUDGET_CTRL"] = BudgetController(budget_repo)
    app.config["DASHBOARD_CTRL"] = DashboardController(
        schedule_repo, goal_repo, budget_repo
    )

    @app.before_request
    def load_logged_in_user() -> None:
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
            return
        user = app.config["AUTH_CTRL"].get_user_by_id(user_id)
        if user is None:
            session.clear()
        g.user = user

    @app.context_processor
    def inject_user() -> dict:
        return {"current_user": getattr(g, "user", None)}

    # Register thin HTTP Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(goal_bp)
    app.register_blueprint(budget_bp)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=True)
