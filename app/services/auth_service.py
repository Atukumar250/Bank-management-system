"""Authentication service — registration, login, lockout, password change."""
import re
from datetime import datetime, timedelta
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import User, AuditLog
from ..models import RoleEnum


class AuthError(Exception):
    pass


LOCKOUT_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def _strong_password(password: str) -> bool:
    """Return True when password meets the policy."""
    return bool(
        len(password) >= 8
        and re.search(r"[A-Z]", password)
        and re.search(r"[a-z]", password)
        and re.search(r"\d", password)
        and re.search(r"[!@#$%^&*(),.?\":{}|<>]", password)
    )


class AuthService:

    @staticmethod
    def register(
        email: str,
        full_name: str,
        phone: str,
        password: str,
        role: RoleEnum = RoleEnum.CUSTOMER,
    ) -> User:
        """Create a new user. Raises AuthError on validation failure."""
        email = email.strip().lower()
        if User.query.filter_by(email=email).first():
            raise AuthError("An account with that email already exists.")
        if not _strong_password(password):
            raise AuthError(
                "Password must be at least 8 characters and contain uppercase, "
                "lowercase, digit, and special character."
            )
        user = User(
            email=email,
            full_name=full_name.strip(),
            phone=phone.strip(),
            password_hash=generate_password_hash(password),
            role=role,
        )
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def login(email: str, password: str, ip: str) -> User:
        """Verify credentials and return the User. Raises AuthError otherwise."""
        email = email.strip().lower()
        user = User.query.filter_by(email=email).first()

        def _log(action: str) -> None:
            db.session.add(AuditLog(user_id=user.id if user else None, action=action, ip_address=ip))
            db.session.commit()

        if user is None:
            raise AuthError("Invalid email or password.")
        if user.is_locked():
            raise AuthError("Account is temporarily locked. Try again later.")
        if not check_password_hash(user.password_hash, password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= LOCKOUT_ATTEMPTS:
                user.locked_until = datetime.utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
            db.session.commit()
            _log("FAILED_LOGIN")
            raise AuthError("Invalid email or password.")

        # Successful login
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.utcnow()
        db.session.commit()
        _log("LOGIN")
        return user

    @staticmethod
    def change_password(user: User, current_pw: str, new_pw: str) -> None:
        if not check_password_hash(user.password_hash, current_pw):
            raise AuthError("Current password is incorrect.")
        if not _strong_password(new_pw):
            raise AuthError("New password does not meet the security policy.")
        user.password_hash = generate_password_hash(new_pw)
        db.session.commit()
