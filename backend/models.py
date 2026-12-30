from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    email = Column(String, unique=True)
    password_hash = Column(String)
    token = Column(String, index=True)
    resumes = relationship("Resume", back_populates="user")

class Resume(Base):
    __tablename__ = "resumes"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"))
    filename = Column(String)
    text = Column(Text)
    created = Column(DateTime, default=datetime.now)
    user = relationship("User", back_populates="resumes")
    analysis = relationship("ResumeAnalysis", uselist=False, backref="resume")

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    company = Column(String)
    level = Column(String)
    skills = Column(JSON)

class ResumeAnalysis(Base):
    __tablename__ = "resume_analysis"
    id = Column(Integer, primary_key=True)
    resume_id = Column(ForeignKey("resumes.id"))
    score = Column(Integer)
    result = Column(JSON)

class JobMatch(Base):
    __tablename__ = "job_matches"
    id = Column(Integer, primary_key=True)
    resume_id = Column(ForeignKey("resumes.id"))
    job_title = Column(String)
    description = Column(Text)
    percent = Column(Float)
