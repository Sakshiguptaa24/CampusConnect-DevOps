from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from app.core.database import Base


class AcademicResource(Base):
    __tablename__ = "academic_resources"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    institution_id = Column(Integer, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    department = Column(String(100), nullable=False, index=True)
    semester = Column(String(50), nullable=False, index=True)
    subject = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(50), nullable=False, index=True, default="notes")  # notes, pyq, syllabus, reference
    file_url = Column(String(500), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size_kb = Column(Integer, default=0, nullable=False)
    download_count = Column(Integer, default=0, nullable=False)
    is_verified = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
