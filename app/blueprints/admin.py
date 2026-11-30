"""Admin blueprint."""
from datetime import date, timedelta
from decimal import Decimal

from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func

from ..models import User, Account, Transaction, AuditLog
from ..models import RoleEnum, AccountStatusEnum, TransactionTypeEnum, TransactionStatusEnum
from ..services.account_service import AccountService, AccountError
from ..extensions import db

admin_bp = Blueprint("admin", __name__)


def _admin_only():
    if not current_user.is_authenticated or not current_user.is_admin:
        abort(403)


@admin_bp.route("/dashboard")
@login_required
def dashboard():
    _admin_only()

    total_customers = User.query.filter_by(role=RoleEnum.CUSTOMER).count()
    total_accounts = Account.query.count()
    frozen_accounts = Account.query.filter_by(status=AccountStatusEnum.FROZEN).count()

    today = date.today()
    txns_today = Transaction.query.filter(
        func.date(Transaction.created_at) == today
    ).count()

    total_deposits = db.session.query(
        func.coalesce(func.sum(Transaction.amount), 0)
    ).filter(
        Transaction.type == TransactionTypeEnum.DEPOSIT,
        Transaction.status == TransactionStatusEnum.SUCCESS,
    ).scalar()

    # Chart data: last 7 days transaction volumes
    chart_labels = []
    chart_deposits = []
    chart_withdrawals = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        chart_labels.append(d.strftime("%d %b"))
        dep = db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.type == TransactionTypeEnum.DEPOSIT,
            Transaction.status == TransactionStatusEnum.SUCCESS,
            func.date(Transaction.created_at) == d,
        ).scalar()
        wth = db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.type == TransactionTypeEnum.WITHDRAWAL,
            Transaction.status == TransactionStatusEnum.SUCCESS,
            func.date(Transaction.created_at) == d,
        ).scalar()
        chart_deposits.append(float(dep))
        chart_withdrawals.append(float(wth))

    recent_txns = Transaction.query.order_by(Transaction.created_at.desc()).limit(10).all()

    return render_template(
        "admin/dashboard.html",
        total_customers=total_customers,
        total_accounts=total_accounts,
        frozen_accounts=frozen_accounts,
        txns_today=txns_today,
        total_deposits=Decimal(str(total_deposits)),
        chart_labels=chart_labels,
        chart_deposits=chart_deposits,
        chart_withdrawals=chart_withdrawals,
        recent_txns=recent_txns,
    )


@admin_bp.route("/customers")
@login_required
def customers():
    _admin_only()
    q = request.args.get("q", "")
    query = User.query.filter_by(role=RoleEnum.CUSTOMER)
    if q:
        query = query.filter(
            (User.email.ilike(f"%{q}%")) | (User.full_name.ilike(f"%{q}%"))
        )
    users = query.order_by(User.created_at.desc()).all()
    return render_template("admin/customers.html", users=users, q=q)


@admin_bp.route("/customers/<int:user_id>")
@login_required
def customer_detail(user_id):
    _admin_only()
    user = User.query.get_or_404(user_id)
    accounts = Account.query.filter_by(user_id=user_id).all()
    return render_template("admin/customer_detail.html", user=user, accounts=accounts)


@admin_bp.route("/accounts")
@login_required
def accounts():
    _admin_only()
    q = request.args.get("q", "")
    page = request.args.get("page", 1, type=int)
    query = Account.query.join(User)
    if q:
        query = query.filter(
            Account.account_number.ilike(f"%{q}%") | User.email.ilike(f"%{q}%")
        )
    accs = query.order_by(Account.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template("admin/accounts.html", accounts=accs, q=q)


@admin_bp.route("/accounts/<int:account_id>/freeze", methods=["POST"])
@login_required
def freeze_account(account_id):
    _admin_only()
    account = Account.query.get_or_404(account_id)
    try:
        AccountService.freeze_account(account, current_user, request.remote_addr or "")
        flash(f"Account {account.account_number} has been frozen.", "warning")
    except AccountError as e:
        flash(str(e), "danger")
    return redirect(request.referrer or url_for("admin.accounts"))


@admin_bp.route("/accounts/<int:account_id>/unfreeze", methods=["POST"])
@login_required
def unfreeze_account(account_id):
    _admin_only()
    account = Account.query.get_or_404(account_id)
    try:
        AccountService.unfreeze_account(account, current_user, request.remote_addr or "")
        flash(f"Account {account.account_number} has been unfrozen.", "success")
    except AccountError as e:
        flash(str(e), "danger")
    return redirect(request.referrer or url_for("admin.accounts"))


@admin_bp.route("/accounts/<int:account_id>/close", methods=["POST"])
@login_required
def close_account(account_id):
    _admin_only()
    account = Account.query.get_or_404(account_id)
    try:
        AccountService.close_account(account, current_user, request.remote_addr or "")
        flash(f"Account {account.account_number} has been closed.", "info")
    except AccountError as e:
        flash(str(e), "danger")
    return redirect(request.referrer or url_for("admin.accounts"))


@admin_bp.route("/transactions")
@login_required
def transactions():
    _admin_only()
    page = request.args.get("page", 1, type=int)
    txns = Transaction.query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=25, error_out=False
    )
    return render_template("admin/transactions.html", txns=txns)


@admin_bp.route("/audit-log")
@login_required
def audit_log():
    _admin_only()
    page = request.args.get("page", 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).paginate(
        page=page, per_page=25, error_out=False
    )
    return render_template("admin/audit_log.html", logs=logs)
