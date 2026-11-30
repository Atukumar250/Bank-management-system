"""Audit service helper."""
from ..extensions import db
from ..models import AuditLog


class AuditService:

    @staticmethod
    def log(user_id: int | None, action: str, ip: str, payload: str = "") -> None:
        entry = AuditLog(user_id=user_id, action=action, ip_address=ip, payload=payload)
        db.session.add(entry)
        db.session.commit()
