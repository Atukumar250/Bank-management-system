"""Read-only dashboard preview with sample data and no database connection."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace

from flask import Flask, redirect, render_template, url_for

from app.models import AccountStatusEnum, AccountTypeEnum, RoleEnum
from app.models import TransactionStatusEnum, TransactionTypeEnum

app = Flask(__name__, template_folder="app/templates", static_folder="app/static")


@app.context_processor
def preview_context():
    return {"dashboard_preview": True}


def sample_dashboard():
    today = date.today()
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    deposits = [3500, 0, 2600, 900, 0, 4300, 2000]
    withdrawals = [0, 800, 0, 400, 1500, 0, 500]
    balance = Decimal("8000")
    transactions = []
    for day, deposit, withdrawal in zip(days, deposits, withdrawals):
        for kind, amount, change in (
            (TransactionTypeEnum.DEPOSIT, deposit, deposit),
            (TransactionTypeEnum.WITHDRAWAL, withdrawal, -withdrawal),
        ):
            if amount:
                balance += change
                transactions.append(SimpleNamespace(
                    type=kind,
                    amount=Decimal(amount),
                    balance_after=balance,
                    status=TransactionStatusEnum.SUCCESS,
                    created_at=datetime.combine(day, time(10 if change > 0 else 14)),
                    reference_id=f"DEMO-{len(transactions) + 1:04}",
                ))
    return days, deposits, withdrawals, list(reversed(transactions)), balance


@app.get("/")
def index():
    return redirect(url_for("customer_dashboard"))


@app.get("/customer/dashboard")
def customer_dashboard():
    _, _, _, transactions, balance = sample_dashboard()
    user = SimpleNamespace(
        is_authenticated=True,
        is_admin=False,
        role=RoleEnum.CUSTOMER,
        created_at=date.today() - timedelta(days=180),
    )
    account = SimpleNamespace(
        account_number="000000000001",
        type=AccountTypeEnum.SAVINGS,
        status=AccountStatusEnum.ACTIVE,
        balance=balance,
    )
    return render_template(
        "customer/dashboard.html",
        current_user=user,
        accounts=[account],
        total_balance=balance,
        recent_txns=transactions[:10],
    )


@app.get("/admin/dashboard")
def admin_dashboard():
    days, deposits, withdrawals, transactions, _ = sample_dashboard()
    user = SimpleNamespace(is_authenticated=True, is_admin=True, role=RoleEnum.ADMIN)
    return render_template(
        "admin/dashboard.html",
        current_user=user,
        total_customers=2,
        total_accounts=2,
        frozen_accounts=1,
        txns_today=sum(txn.created_at.date() == days[-1] for txn in transactions),
        total_deposits=sum(deposits),
        chart_labels=[day.strftime("%d %b") for day in days],
        chart_deposits=deposits,
        chart_withdrawals=withdrawals,
        recent_txns=transactions[:10],
    )
