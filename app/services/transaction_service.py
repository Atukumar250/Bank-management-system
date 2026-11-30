"""Transaction service — deposit, withdraw, transfer (atomic)."""
import uuid
from decimal import Decimal
from typing import Tuple

from sqlalchemy import select, func
from datetime import date

from ..extensions import db
from ..models import Account, Transaction, AuditLog
from ..models import (
    AccountStatusEnum,
    TransactionTypeEnum,
    TransactionStatusEnum,
)

DAILY_TRANSFER_LIMIT = Decimal("50000.00")


class TransactionError(Exception):
    pass


def _get_account_locked(account_id: int) -> Account:
    """Fetch account with row-level lock."""
    account = db.session.execute(
        select(Account).where(Account.id == account_id).with_for_update()
    ).scalar_one_or_none()
    if account is None:
        raise TransactionError("Account not found.")
    return account


def _assert_active(account: Account) -> None:
    if account.status == AccountStatusEnum.FROZEN:
        raise TransactionError("Account is frozen and cannot be used for transactions.")
    if account.status == AccountStatusEnum.CLOSED:
        raise TransactionError("Account is closed.")


def _daily_transfer_total(account_id: int) -> Decimal:
    today = date.today()
    result = db.session.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.account_id == account_id,
            Transaction.type == TransactionTypeEnum.TRANSFER_OUT,
            Transaction.status == TransactionStatusEnum.SUCCESS,
            func.date(Transaction.created_at) == today,
        )
    ).scalar()
    return Decimal(str(result))


class TransactionService:

    @staticmethod
    def deposit(account_id: int, amount: Decimal, description: str = "Deposit") -> Transaction:
        if amount <= Decimal("0"):
            raise TransactionError("Amount must be positive.")

        account = _get_account_locked(account_id)
        _assert_active(account)

        new_balance = Decimal(str(account.balance)) + amount
        account.balance = new_balance

        txn = Transaction(
            reference_id=str(uuid.uuid4()),
            account_id=account.id,
            type=TransactionTypeEnum.DEPOSIT,
            amount=amount,
            balance_after=new_balance,
            status=TransactionStatusEnum.SUCCESS,
            description=description,
        )
        db.session.add(txn)
        db.session.commit()
        return txn

    @staticmethod
    def withdraw(account_id: int, amount: Decimal, description: str = "Withdrawal") -> Transaction:
        if amount <= Decimal("0"):
            raise TransactionError("Amount must be positive.")

        account = _get_account_locked(account_id)
        _assert_active(account)

        balance = Decimal(str(account.balance))
        min_bal = account.minimum_balance()
        if balance - amount < min_bal:
            raise TransactionError(
                f"Insufficient funds. Must maintain minimum balance of ₹{min_bal}."
            )

        new_balance = balance - amount
        account.balance = new_balance

        txn = Transaction(
            reference_id=str(uuid.uuid4()),
            account_id=account.id,
            type=TransactionTypeEnum.WITHDRAWAL,
            amount=amount,
            balance_after=new_balance,
            status=TransactionStatusEnum.SUCCESS,
            description=description,
        )
        db.session.add(txn)
        db.session.commit()
        return txn

    @staticmethod
    def transfer(
        from_account_id: int,
        to_account_number: str,
        amount: Decimal,
        description: str = "Transfer",
    ) -> Tuple[Transaction, Transaction]:
        """Atomic transfer between two accounts."""
        if amount <= Decimal("0"):
            raise TransactionError("Amount must be positive.")

        # Lock source first (lower id first to avoid deadlock)
        to_account = Account.query.filter_by(account_number=to_account_number).first()
        if to_account is None:
            raise TransactionError("Destination account not found.")
        if to_account.id == from_account_id:
            raise TransactionError("Cannot transfer to the same account.")

        ids = sorted([from_account_id, to_account.id])
        acc_map = {}
        for aid in ids:
            acc_map[aid] = _get_account_locked(aid)

        from_acc = acc_map[from_account_id]
        to_acc = acc_map[to_account.id]

        _assert_active(from_acc)
        _assert_active(to_acc)

        # Daily limit
        daily_total = _daily_transfer_total(from_account_id)
        if daily_total + amount > DAILY_TRANSFER_LIMIT:
            raise TransactionError(
                f"Daily transfer limit of ₹{DAILY_TRANSFER_LIMIT} exceeded."
            )

        from_balance = Decimal(str(from_acc.balance))
        min_bal = from_acc.minimum_balance()
        if from_balance - amount < min_bal:
            raise TransactionError(
                f"Insufficient funds. Must maintain minimum balance of ₹{min_bal}."
            )

        from_new = from_balance - amount
        to_new = Decimal(str(to_acc.balance)) + amount

        from_acc.balance = from_new
        to_acc.balance = to_new

        ref = str(uuid.uuid4())
        out_txn = Transaction(
            reference_id=ref,
            account_id=from_acc.id,
            type=TransactionTypeEnum.TRANSFER_OUT,
            amount=amount,
            balance_after=from_new,
            status=TransactionStatusEnum.SUCCESS,
            description=description,
            related_account_id=to_acc.id,
        )
        in_txn = Transaction(
            reference_id=str(uuid.uuid4()),
            account_id=to_acc.id,
            type=TransactionTypeEnum.TRANSFER_IN,
            amount=amount,
            balance_after=to_new,
            status=TransactionStatusEnum.SUCCESS,
            description=description,
            related_account_id=from_acc.id,
        )
        db.session.add_all([out_txn, in_txn])
        db.session.commit()
        return out_txn, in_txn
