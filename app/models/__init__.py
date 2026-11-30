import enum
from datetime import datetime
from decimal import Decimal

from flask_login import UserMixin
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Integer,
    Numeric,
    String,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import relationship

from ..extensions import db, login_manager


# ─── Enums ────────────────────────────────────────────────────────────────────

class RoleEnum(enum.Enum):
    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"


class AccountTypeEnum(enum.Enum):
    SAVINGS = "SAVINGS"
    CURRENT = "CURRENT"


class AccountStatusEnum(enum.Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    CLOSED = "CLOSED"


class TransactionTypeEnum(enum.Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRANSFER_IN = "TRANSFER_IN"
    TRANSFER_OUT = "TRANSFER_OUT"


class TransactionStatusEnum(enum.Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


# ─── Models ───────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=False)
    full_name = Column(String(150), nullable=False, default="")
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.CUSTOMER)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = Column(DateTime)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime)
    is_active = Column(Boolean, default=True, nullable=False)

    accounts = relationship("Account", back_populates="user", lazy="dynamic")
    audit_logs = relationship("AuditLog", back_populates="user", lazy="dynamic")

    def is_locked(self) -> bool:
        if self.locked_until is None:
            return False
        return datetime.utcnow() < self.locked_until

    @property
    def is_admin(self) -> bool:
        return self.role == RoleEnum.ADMIN


class Account(db.Model):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    account_number = Column(String(12), unique=True, nullable=False, index=True)
    type = Column(Enum(AccountTypeEnum), nullable=False)
    balance = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    status = Column(
        Enum(AccountStatusEnum), nullable=False, default=AccountStatusEnum.ACTIVE
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="accounts")
    transactions = relationship(
        "Transaction",
        foreign_keys="Transaction.account_id",
        back_populates="account",
        lazy="dynamic",
    )

    def minimum_balance(self) -> Decimal:
        return (
            Decimal("500.00")
            if self.type == AccountTypeEnum.SAVINGS
            else Decimal("1000.00")
        )


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    reference_id = Column(String(36), unique=True, nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False, index=True)
    type = Column(Enum(TransactionTypeEnum), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    balance_after = Column(Numeric(14, 2), nullable=False)
    status = Column(
        Enum(TransactionStatusEnum),
        nullable=False,
        default=TransactionStatusEnum.SUCCESS,
    )
    description = Column(String(255), default="")
    related_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    account = relationship("Account", foreign_keys=[account_id], back_populates="transactions")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False)
    ip_address = Column(String(45), nullable=True)
    payload = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="audit_logs")


# ─── Login manager ────────────────────────────────────────────────────────────

@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    return db.session.get(User, int(user_id))
