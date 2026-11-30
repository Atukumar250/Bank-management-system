"""Seed demo data: 1 admin + 3 customers with accounts and transactions."""
from secrets import token_urlsafe
from decimal import Decimal

from wsgi import app
from app.extensions import db
from app.models import User, Account, Transaction, AuditLog
from app.models import RoleEnum, AccountTypeEnum
from app.services.auth_service import AuthService
from app.services.account_service import AccountService
from app.services.transaction_service import TransactionService


def seed():
    with app.app_context():
        db.create_all()
        if any(model.query.first() is not None for model in (User, Account, Transaction, AuditLog)):
            raise SystemExit("Demo seeding requires an empty database.")

        credentials = []

        # Admin
        admin_password = f"Aa1!{token_urlsafe(18)}"
        admin = AuthService.register(
            email="admin@example.com",
            full_name="System Admin",
            phone="+91 9000000000",
            password=admin_password,
            role=RoleEnum.ADMIN,
        )
        credentials.append((admin.email, admin_password))

        # Customers
        for name, email, phone in [
            ("Alice Johnson", "alice@example.com", "+91 9111111111"),
            ("Bob Smith",     "bob@example.com",   "+91 9222222222"),
            ("Carol Davis",   "carol@example.com", "+91 9333333333"),
        ]:
            password = f"Aa1!{token_urlsafe(18)}"
            user = AuthService.register(
                email=email, full_name=name, phone=phone, password=password
            )
            credentials.append((user.email, password))
            # Savings account
            sav = AccountService.open_account(user, "SAVINGS", Decimal("5000"))
            # Current account
            cur = AccountService.open_account(user, "CURRENT", Decimal("10000"))

            # Sample transactions
            TransactionService.deposit(sav.id, Decimal("2000"), "Initial top-up")
            TransactionService.deposit(cur.id, Decimal("5000"), "Business deposit")
            TransactionService.withdraw(sav.id, Decimal("500"), "ATM withdrawal")

            print(f"✓ Customer: {email} | Savings: {sav.account_number} | Current: {cur.account_number}")

        # Cross-customer transfer (alice -> bob)
        alice = User.query.filter_by(email="alice@example.com").first()
        bob   = User.query.filter_by(email="bob@example.com").first()
        alice_sav = Account.query.filter_by(user_id=alice.id, type=AccountTypeEnum.SAVINGS).first()
        bob_sav   = Account.query.filter_by(user_id=bob.id,   type=AccountTypeEnum.SAVINGS).first()
        TransactionService.transfer(alice_sav.id, bob_sav.account_number, Decimal("1000"), "Demo transfer")
        print(f"✓ Transfer: Alice → Bob ₹1,000")

        print("\n🎉 Seed complete!")
        for email, password in credentials:
            print(f"   {email} / {password}")


if __name__ == "__main__":
    seed()
