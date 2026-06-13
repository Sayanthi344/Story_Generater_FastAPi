from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from db.database import Base

class StoryJob(Base):
    __tablename__ = "story_jobs"
    id = Column(Integer, primary_key=True, index=True)  # added 'id' as primary key
    job_id = Column(String, index=True, unique=True)  # ✅ Fixed    story_id = Column(Integer, nullable=True)               # removed duplicate
    session_id = Column(String, index=True)
    status = Column(String, index=True)
    theme = Column(String, index=True)
    error = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)