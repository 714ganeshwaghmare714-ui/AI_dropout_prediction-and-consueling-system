from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database import db
from models import CounselingSession, Student, RiskPrediction
from services.audit import audit
counseling_bp=Blueprint("counseling",__name__,url_prefix="/counseling")
@counseling_bp.get("/")
@login_required
def index():
    sessions=CounselingSession.query.order_by(CounselingSession.follow_up_completed,CounselingSession.follow_up_date).all()
    latest={}
    for p in RiskPrediction.query.order_by(RiskPrediction.created_at.desc()).all(): latest.setdefault(p.student_id,p)
    at_risk=[p for p in latest.values() if p.risk_category in ("High","Medium")]
    priority={"High":0,"Medium":1}
    at_risk.sort(key=lambda p:(priority[p.risk_category],-p.estimated_probability))
    latest_counseling={}
    for session in CounselingSession.query.order_by(CounselingSession.session_date.desc(),CounselingSession.id.desc()).all():
        latest_counseling.setdefault(session.student_id,session)
    return render_template("counseling/index.html",sessions=sessions,at_risk=at_risk,latest_counseling=latest_counseling,today=date.today())
@counseling_bp.route("/student/<int:student_id>",methods=["GET","POST"])
@login_required
def student_sessions(student_id):
    student=Student.query.get_or_404(student_id)
    if request.method=="POST":
        try:
            d=date.fromisoformat(request.form.get("session_date","")); follow=request.form.get("follow_up_date",""); follow=date.fromisoformat(follow) if follow else None
            notes=request.form.get("notes","").strip()
            if not notes: raise ValueError("Session notes are required.")
            obj=CounselingSession(student_id=student.id,session_date=d,notes=notes,concerns=request.form.get("concerns","").strip(),intervention=request.form.get("intervention","").strip(),follow_up_date=follow,created_by=current_user.id)
            db.session.add(obj); db.session.commit(); audit("counseling_created","counseling_session",obj.id); db.session.commit(); flash("Counseling session recorded.","success"); return redirect(url_for("counseling.student_sessions",student_id=student.id))
        except ValueError as e: flash(str(e) or "Enter valid dates.","danger")
    return render_template("counseling/student.html",student=student,sessions=CounselingSession.query.filter_by(student_id=student.id).order_by(CounselingSession.session_date.desc()).all(),today=date.today())
@counseling_bp.post("/<int:session_id>/toggle")
@login_required
def toggle(session_id):
    obj=CounselingSession.query.get_or_404(session_id); obj.follow_up_completed=not obj.follow_up_completed; db.session.commit(); audit("followup_updated","counseling_session",obj.id); db.session.commit(); flash("Follow-up status updated.","success"); return redirect(request.referrer or url_for("counseling.index"))
