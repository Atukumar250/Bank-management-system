"""Customer blueprint."""
import csv
import io
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request, abort, make_response,
)
from flask_login import login_required, current_user

from ..models import Account, Transaction
from ..services.account_service import AccountService, AccountError
from ..services.transaction_service import TransactionService, TransactionError
from ..models import RoleEnum

customer_bp = Blueprint("customer", __name__)


def _customer_only():
    if current_user.role != RoleEnum.CUSTOMER:
        abort(403)


@customer_bp.route("/dashboard")
@login_required
def dashboard():
    _customer_only()
    accounts = AccountService.get_user_accounts(current_user)
    total_balance = sum(Decimal(str(a.balance)) for a in accounts if str(a.status.value) == "ACTIVE")
    recent_txns = (
        Transaction.query
        .join(Transaction.account)
        .filter(Account.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "customer/dashboard.html",
        accounts=accounts,
        total_balance=total_balance,
        recent_txns=recent_txns,
    )


@customer_bp.route("/accounts")
@login_required
def accounts():
    _customer_only()
    accs = AccountService.get_user_accounts(current_user)
    return render_template("customer/accounts.html", accounts=accs)


@customer_bp.route("/accounts/open", methods=["GET", "POST"])
@login_required
def open_account():
    _customer_only()
    error = None
    if request.method == "POST":
        acc_type = request.form.get("account_type", "")
        try:
            initial = Decimal(request.form.get("initial_deposit", "0"))
            account = AccountService.open_account(current_user, acc_type, initial)
            flash(f"Account {account.account_number} opened successfully!", "success")
            return redirect(url_for("customer.accounts"))
        except (AccountError, InvalidOperation) as e:
            error = str(e)
    return render_template("customer/open_account.html", error=error)


@customer_bp.route("/accounts/<int:account_id>")
@login_required
def account_detail(account_id):
    _customer_only()
    account = Account.query.get_or_404(account_id)
    if account.user_id != current_user.id:
        abort(403)
    page = request.args.get("page", 1, type=int)
    txns = (
        Transaction.query
        .filter_by(account_id=account_id)
        .order_by(Transaction.created_at.desc())
        .paginate(page=page, per_page=15, error_out=False)
    )
    return render_template("customer/account_detail.html", account=account, txns=txns)


@customer_bp.route("/deposit", methods=["GET", "POST"])
@login_required
def deposit():
    _customer_only()
    accounts = [a for a in AccountService.get_user_accounts(current_user) if a.status.value == "ACTIVE"]
    error = None
    if request.method == "POST":
        try:
            account_id = int(request.form.get("account_id", 0))
            amount = Decimal(request.form.get("amount", "0"))
            account = Account.query.get_or_404(account_id)
            if account.user_id != current_user.id:
                abort(403)
            txn = TransactionService.deposit(account_id, amount, "Customer deposit")
            flash(f"₹{amount:,.2f} deposited successfully! Ref: {txn.reference_id[:8]}…", "success")
            return redirect(url_for("customer.dashboard"))
        except (TransactionError, InvalidOperation) as e:
            error = str(e)
    return render_template("customer/deposit.html", accounts=accounts, error=error)


@customer_bp.route("/withdraw", methods=["GET", "POST"])
@login_required
def withdraw():
    _customer_only()
    accounts = [a for a in AccountService.get_user_accounts(current_user) if a.status.value == "ACTIVE"]
    error = None
    if request.method == "POST":
        try:
            account_id = int(request.form.get("account_id", 0))
            amount = Decimal(request.form.get("amount", "0"))
            account = Account.query.get_or_404(account_id)
            if account.user_id != current_user.id:
                abort(403)
            txn = TransactionService.withdraw(account_id, amount, "Customer withdrawal")
            flash(f"₹{amount:,.2f} withdrawn successfully! Ref: {txn.reference_id[:8]}…", "success")
            return redirect(url_for("customer.dashboard"))
        except (TransactionError, InvalidOperation) as e:
            error = str(e)
    return render_template("customer/withdraw.html", accounts=accounts, error=error)


@customer_bp.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():
    _customer_only()
    accounts = [a for a in AccountService.get_user_accounts(current_user) if a.status.value == "ACTIVE"]
    error = None
    if request.method == "POST":
        try:
            from_account_id = int(request.form.get("from_account_id", 0))
            to_account_number = request.form.get("to_account_number", "").strip()
            amount = Decimal(request.form.get("amount", "0"))
            account = Account.query.get_or_404(from_account_id)
            if account.user_id != current_user.id:
                abort(403)
            out_txn, _ = TransactionService.transfer(from_account_id, to_account_number, amount)
            flash(f"₹{amount:,.2f} transferred successfully! Ref: {out_txn.reference_id[:8]}…", "success")
            return redirect(url_for("customer.dashboard"))
        except (TransactionError, InvalidOperation, ValueError) as e:
            error = str(e)
    return render_template("customer/transfer.html", accounts=accounts, error=error)


@customer_bp.route("/transactions")
@login_required
def transactions():
    _customer_only()
    page = request.args.get("page", 1, type=int)
    txns = (
        Transaction.query
        .join(Transaction.account)
        .filter(Account.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .paginate(page=page, per_page=20, error_out=False)
    )
    return render_template("customer/transactions.html", txns=txns)


@customer_bp.route("/transactions/export")
@login_required
def export_transactions():
    _customer_only()
    rows = (
        Transaction.query
        .join(Transaction.account)
        .filter(Account.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .all()
    )
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(["Date", "Reference", "Type", "Amount", "Balance After", "Status", "Description"])
    for t in rows:
        writer.writerow([
            t.created_at.strftime("%Y-%m-%d %H:%M"),
            t.reference_id,
            t.type.value,
            str(t.amount),
            str(t.balance_after),
            t.status.value,
            t.description,
        ])
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=transactions.csv"
    output.headers["Content-type"] = "text/csv"
    return output
