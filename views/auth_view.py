"""CLI views for authentication and personal profile management (UC1-UC3)."""

from __future__ import annotations

from typing import Optional

from controllers.auth_controller import AuthController
from models.user import User


class AuthView:
    """Presentation layer for Guest (Register/Login) and Profile menus."""

    def __init__(self, auth_controller: AuthController) -> None:
        self._auth = auth_controller

    def show_guest_menu(self) -> Optional[User]:
        """Display the Guest menu until the user logs in or chooses to exit."""
        while True:
            print("\n" + "=" * 54)
            print("       PERSONAL ASSISTANT APPLICATION (GUEST)")
            print("=" * 54)
            print("1. Register New Account")
            print("2. Log In")
            print("0. Exit")
            choice = input("Select an option: ").strip()

            if choice == "1":
                self._handle_register()
            elif choice == "2":
                user = self._handle_login()
                if user is not None:
                    return user
            elif choice == "0":
                return None
            else:
                print("[Error] Invalid option. Please choose 1, 2, or 0.")

    def _handle_register(self) -> None:
        print("\n--- Register New Account ---")
        name = input("Full Name: ").strip()
        email = input("Email Address: ").strip()
        password = input("Password (min 8 chars): ")
        confirm = input("Confirm Password: ")
        try:
            user = self._auth.register(
                name=name,
                email=email,
                password=password,
                confirm_password=confirm,
            )
            print(f"[Success] Account created for {user.name} ({user.email}). You can now log in.")
        except ValueError as exc:
            print(f"[Error] {exc}")

    def _handle_login(self) -> Optional[User]:
        print("\n--- Log In ---")
        email = input("Email Address: ").strip()
        password = input("Password: ")
        try:
            user = self._auth.login(email=email, password=password)
            print(f"\n[Success] Welcome back, {user.name}!")
            return user
        except ValueError as exc:
            print(f"[Error] {exc}")
            return None

    def show_profile_menu(self) -> None:
        """Display profile view/edit and password change menu (FR3 / UC3)."""
        while True:
            user = self._auth.get_profile()
            print("\n--- Personal Profile ---")
            print(f"Name : {user.name}")
            print(f"Email: {user.email}")
            print("1. Update Profile (Name / Email)")
            print("2. Change Password")
            print("0. Back to Main Menu")
            choice = input("Select an option: ").strip()

            if choice == "1":
                new_name = input(f"New Full Name [{user.name}]: ").strip() or user.name
                new_email = input(f"New Email [{user.email}]: ").strip() or user.email
                try:
                    updated = self._auth.update_profile(name=new_name, email=new_email)
                    print(f"[Success] Profile updated: {updated.name} ({updated.email}).")
                except ValueError as exc:
                    print(f"[Error] {exc}")
            elif choice == "2":
                current_pw = input("Current Password: ")
                new_pw = input("New Password (min 8 chars): ")
                confirm_pw = input("Confirm New Password: ")
                try:
                    self._auth.change_password(
                        current_password=current_pw,
                        new_password=new_pw,
                        confirm_password=confirm_pw,
                    )
                    print("[Success] Password updated successfully.")
                except ValueError as exc:
                    print(f"[Error] {exc}")
            elif choice == "0":
                return
            else:
                print("[Error] Invalid option.")
