import json
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from app.core.database import Base


class Institution(Base):
    __tablename__ = "institutions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    slug = Column(String(100), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False, index=True)
    domain = Column(String(255), nullable=True)
    plan = Column(String(50), default="free", nullable=False)  # free, standard, enterprise
    logo_url = Column(String(500), nullable=True)
    primary_color = Column(String(50), default="#8B5CF6", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    settings_json = Column(
        Text,
        default='{"feed":true,"clubs":true,"resources":true,"bookings":true,"helpdesk":true,"lost_found":true,"network":true,"planner":true,"marketplace":true,"polls":true}',
        nullable=False,
    )
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def get_settings(self) -> dict:
        try:
            return json.loads(self.settings_json)
        except Exception:
            return {}


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    institution_id = Column(Integer, nullable=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
