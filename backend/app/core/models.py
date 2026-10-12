from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    uid = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(Text, nullable=True)  # null for Google OAuth users
    name = Column(String, nullable=True)
    picture = Column(Text, nullable=True)
    provider = Column(String, default="password")  # "password" | "google"
    google_id = Column(String, unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Job(Base):
    __tablename__ = "jobs"

    job_id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=True) # For multi-user isolation
    status = Column(String, default="processing") # processing, completed, saved, discarded
    created_at = Column(DateTime, default=datetime.utcnow)

class SavedReport(Base):
    __tablename__ = "saved_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=True) # For multi-user isolation
    job_id = Column(String, unique=True, index=True)
    video_url = Column(Text, nullable=True)
    overall_score = Column(Float, nullable=False)
    module_scores = Column(JSON, nullable=False)
    module_explanations = Column(JSON, nullable=False)
    fusion_flags = Column(JSON, nullable=True)
    verdict = Column(String, nullable=True)
    user_readable_verdict = Column(String, nullable=True)
    confidence_level = Column(String, nullable=True)
    thumbnail_url = Column(Text, nullable=True)
    audio_analysis = Column(JSON, nullable=True)
    ai_explanation = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=True)
    email = Column(String, nullable=True)
    name = Column(String, nullable=True)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
