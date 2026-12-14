"""Shared helpers for Flask HTTP Blueprints."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import flash, g, redirect, session, url_for


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Enforce strict session authentication on protected routes (NFR2)."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if "user_id" not in session or getattr(g, "user", None) is None:
            flash("Please log in to access your personal workspace.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped
