"""Authentication and personal profile controller (FR1, FR2, FR3)."""

from __future__ import annotations

from typing import Optional

from models.user import User
from repositories.interfaces import IUserRepository


class AuthController:
    """Manages user registration, private session login/logout, and profile updates."""

    def __init__(self, user_repo: IUserRepository) -> None:
        self._user_repo = user_repo
        self._current_user: Optional[User] = None

    @property
    def current_user(self) -> Optional[User]:
        return self._current_user

    def is_authenticated(self) -> bool:
        return self._current_user is not None

    def require_authenticated_user(self) -> User:
        """Enforce NFR2: authentication required before accessing any personal data."""
        if self._current_user is None or self._current_user.user_id is None:
            raise PermissionError("Authentication required. Please log in first.")
        return self._current_user

    def register(
        self,
        name: str,
        email: str,
        password: str,
        confirm_password: Optional[str] = None,
    ) -> User:
        """Register a new user account (FR1 / UC1)."""
        if confirm_password is not None and password != confirm_password:
            raise ValueError("Password and confirmation password do not match.")

        # Validate password policy and hash securely before checking/creating
        password_hash = User.hash_password(password)
        candidate = User(name=name, email=email, password_hash=password_hash)

        if self._user_repo.get_by_email(candidate.email) is not None:
            raise ValueError("Email already registered. Please use another email.")

        return self._user_repo.create(candidate)

    def login(self, email: str, password: str) -> User:
        """Authenticate a registered user and start a private session (FR2 / UC2)."""
        cleaned_email = (email or "").strip().lower()
        if not cleaned_email or not password:
            raise ValueError("Email and password are required.")

        user = self._user_repo.get_by_email(cleaned_email)
        if user is None or not user.verify_password(password):
            raise ValueError("Invalid email or password.")

        self._current_user = user
        return user

    def logout(self) -> None:
        """End the active user session (FR2 / UC2)."""
        self._current_user = None

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Look up a user by ID (used by stateless web session handlers)."""
        return self._user_repo.get_by_id(user_id)

    def get_profile(self, user_id: Optional[int] = None) -> User:
        """Return the logged-in user's own profile (FR3 / UC3)."""
        target_id = user_id if user_id is not None else self.require_authenticated_user().user_id
        assert target_id is not None
        refreshed = self._user_repo.get_by_id(target_id)
        if refreshed is None:
            raise ValueError("User account not found.")
        if user_id is None:
            self._current_user = refreshed
        return refreshed

    def update_profile(
        self, name: str, email: str, user_id: Optional[int] = None
    ) -> User:
        """Update the logged-in user's name and/or email (FR3 / UC3)."""
        user = self.get_profile(user_id=user_id)
        new_email = (email or "").strip().lower()
        existing = self._user_repo.get_by_email(new_email)
        if existing is not None and existing.user_id != user.user_id:
            raise ValueError("Email already in use by another account.")

        user.update_profile(name=name, email=new_email)
        self._user_repo.update(user)
        if user_id is None:
            self._current_user = user
        return user

    def change_password(
        self,
        current_password: str,
        new_password: str,
        confirm_password: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> None:
        """Verify current password and update to a new hashed password (FR3 / UC3)."""
        user = self.get_profile(user_id=user_id)
        if confirm_password is not None and new_password != confirm_password:
            raise ValueError("New password and confirmation do not match.")

        user.change_password(current_password=current_password, new_password=new_password)
        self._user_repo.update(user)
        if user_id is None:
            self._current_user = user
