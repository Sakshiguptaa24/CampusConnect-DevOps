from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, Integer, String, DateTime, Text, ForeignKey
from app.core.database import Base


class AcademicSchedule(Base):
    __tablename__ = "academic_schedules"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False, default="class")  # class, exam, assignment, holiday
    day_of_week = Column(String(20), nullable=True)  # Monday, Tuesday...
    date = Column(String(20), nullable=True)  # YYYY-MM-DD
    start_time = Column(String(10), nullable=False)  # HH:MM
    end_time = Column(String(10), nullable=False)  # HH:MM
    location = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    is_completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
