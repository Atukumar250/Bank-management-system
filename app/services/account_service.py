"""Account service — open, close, freeze, balance queries."""
import random
import string
from decimal import Decimal
from typing import List

from ..extensions import db
from ..models import Account, User, AuditLog
from ..models import AccountTypeEnum, AccountStatusEnum


class AccountError(Exception):
    pass


class AccountService:

    @staticmethod
    def _generate_account_number() -> str:
        """Generate a unique 12-digit account number."""
        for _ in range(10):
            number = "".join(random.choices(string.digits, k=12))
            if not Account.query.filter_by(account_number=number).first():
                return number
        raise AccountError("Could not generate a unique account number.")

    @staticmethod
    def open_account(user: User, account_type: str, initial_deposit: Decimal) -> Account:
        """Open a new bank account for the user."""
        try:
            acc_type = AccountTypeEnum[account_type.upper()]
        except KeyError:
            raise AccountError("Invalid account type. Choose SAVINGS or CURRENT.")

        min_bal = Decimal("500.00") if acc_type == AccountTypeEnum.SAVINGS else Decimal("1000.00")
        if initial_deposit < min_bal:
            raise AccountError(
                f"Initial deposit must be at least ₹{min_bal} for {acc_type.value} account."
            )

        account = Account(
            user_id=user.id,
            account_number=AccountService._generate_account_number(),
            type=acc_type,
            balance=initial_deposit,
        )
        db.session.add(account)
        db.session.commit()
        return account

    @staticmethod
    def freeze_account(account: Account, admin: User, ip: str) -> None:
        if account.status == AccountStatusEnum.CLOSED:
            raise AccountError("Cannot freeze a closed account.")
        account.status = AccountStatusEnum.FROZEN
        db.session.add(
            AuditLog(user_id=admin.id, action="FREEZE_ACCOUNT", ip_address=ip,
                     payload=f"account_id={account.id}")
        )
        db.session.commit()

    @staticmethod
    def unfreeze_account(account: Account, admin: User, ip: str) -> None:
        if account.status != AccountStatusEnum.FROZEN:
            raise AccountError("Account is not frozen.")
        account.status = AccountStatusEnum.ACTIVE
        db.session.add(
            AuditLog(user_id=admin.id, action="UNFREEZE_ACCOUNT", ip_address=ip,
                     payload=f"account_id={account.id}")
        )
        db.session.commit()

    @staticmethod
    def close_account(account: Account, admin: User, ip: str) -> None:
        if Decimal(str(account.balance)) != Decimal("0.00"):
            raise AccountError("Account must have zero balance before closing.")
        account.status = AccountStatusEnum.CLOSED
        db.session.add(
            AuditLog(user_id=admin.id, action="CLOSE_ACCOUNT", ip_address=ip,
                     payload=f"account_id={account.id}")
        )
        db.session.commit()

    @staticmethod
    def get_user_accounts(user: User) -> List[Account]:
        return Account.query.filter_by(user_id=user.id).order_by(Account.created_at.desc()).all()
