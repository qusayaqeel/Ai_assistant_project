"""User domain model with encapsulated credentials and validation."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from typing import Optional

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class User:
    """Represents a registered user of the Personal Assistant Application."""

    def __init__(
        self,
        name: str,
        email: str,
        password_hash: str,
        user_id: Optional[int] = None,
    ) -> None:
        self._user_id: Optional[int] = user_id
        self.name = name
        self.email = email
        self._password_hash: str = password_hash

    @property
    def user_id(self) -> Optional[int]:
        return self._user_id

    @user_id.setter
    def user_id(self, value: int) -> None:
        self._user_id = value

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Full name cannot be empty.")
        self._name = cleaned

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        cleaned = (value or "").strip().lower()
        if not cleaned or not _EMAIL_PATTERN.match(cleaned):
            raise ValueError("Invalid email address format.")
        self._email = cleaned

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @staticmethod
    def validate_password(password: str) -> None:
        """Enforce FR1 password policy (minimum 8 characters)."""
        if not password or len(password) < 8:
            raise ValueError("Password must be at least 8 characters long.")

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> str:
        """Hash a plaintext password with PBKDF2-HMAC-SHA256 and a random salt."""
        User.validate_password(password)
        salt_hex = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt_hex.encode("utf-8"),
            100_000,
        ).hex()
        return f"{salt_hex}${digest}"

    def verify_password(self, raw_password: str) -> bool:
        """Verify a plaintext password against the stored salted hash."""
        if not raw_password or "$" not in self._password_hash:
            return False
        salt_hex, stored_digest = self._password_hash.split("$", 1)
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            salt_hex.encode("utf-8"),
            100_000,
        ).hex()
        return hmac.compare_digest(stored_digest, candidate)

    def update_profile(self, name: str, email: str) -> None:
        """Update profile name and email with validation."""
        new_name = (name or "").strip()
        new_email = (email or "").strip().lower()
        if not new_name:
            raise ValueError("Full name cannot be empty.")
        if not new_email or not _EMAIL_PATTERN.match(new_email):
            raise ValueError("Invalid email address format.")
        self._name = new_name
        self._email = new_email

    def change_password(self, current_password: str, new_password: str) -> None:
        """Verify current password and update to a new hashed password (FR3)."""
        if not self.verify_password(current_password):
            raise ValueError("Current password is incorrect.")
        User.validate_password(new_password)
        if self.verify_password(new_password):
            raise ValueError("New password must be different from the current password.")
        self._password_hash = User.hash_password(new_password)

    def __repr__(self) -> str:
        return f"User(user_id={self._user_id!r}, name={self._name!r}, email={self._email!r})"
