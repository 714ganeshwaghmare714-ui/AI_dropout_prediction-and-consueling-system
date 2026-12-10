from database import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone

def now_utc(): return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(40), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(160), nullable=False, index=True)
    email = db.Column(db.String(254)); phone = db.Column(db.String(32))
    department = db.Column(db.String(120), nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False)
    admission_year = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(40)); date_of_birth = db.Column(db.Date)
    academic_status = db.Column(db.String(40), nullable=False, default="Active")
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    academics = db.relationship("AcademicRecord", back_populates="student", cascade="all, delete-orphan", order_by="AcademicRecord.semester.desc()")
    predictions = db.relationship("RiskPrediction", back_populates="student", cascade="all, delete-orphan")
    counseling = db.relationship("CounselingSession", back_populates="student", cascade="all, delete-orphan")

class AcademicRecord(db.Model):
    __tablename__ = "academic_records"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False)
    attendance_percentage = db.Column(db.Float, nullable=False)
    internal_marks = db.Column(db.Float, nullable=False)
    previous_gpa = db.Column(db.Float, nullable=False)
    current_gpa = db.Column(db.Float, nullable=False)
    backlogs = db.Column(db.Integer, nullable=False, default=0)
    failed_subjects = db.Column(db.Integer, nullable=False, default=0)
    assignment_completion = db.Column(db.Float, nullable=False)
    fee_status = db.Column(db.String(30))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    student = db.relationship("Student", back_populates="academics")
    __table_args__ = (db.UniqueConstraint("student_id", "semester", name="uq_academic_student_semester"),)

class RiskPrediction(db.Model):
    __tablename__ = "risk_predictions"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    academic_record_id = db.Column(db.Integer, db.ForeignKey("academic_records.id", ondelete="SET NULL"))
    risk_category = db.Column(db.String(12), nullable=False, index=True)
    estimated_probability = db.Column(db.Float, nullable=False)
    model_version = db.Column(db.String(80), nullable=False)
    indicators = db.Column(db.JSON)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False, index=True)
    student = db.relationship("Student", back_populates="predictions")
    academic_record = db.relationship("AcademicRecord")

class CounselingSession(db.Model):
    __tablename__ = "counseling_sessions"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    session_date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text, nullable=False)
    concerns = db.Column(db.Text); intervention = db.Column(db.Text)
    follow_up_date = db.Column(db.Date); follow_up_completed = db.Column(db.Boolean, nullable=False, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    student = db.relationship("Student", back_populates="counseling")

class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.Integer)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
