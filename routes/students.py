from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required
from sqlalchemy import or_
from database import db
from models import Student, RiskPrediction
from services.students import student_from_form
from services.audit import audit
students_bp=Blueprint("students", __name__, url_prefix="/students")
@students_bp.get("/")
@login_required
def index():
    q=Student.query
    term=request.args.get("q", "").strip(); dept=request.args.get("department", ""); sem=request.args.get("semester", "")
    if term: q=q.filter(or_(Student.full_name.ilike(f"%{term}%"), Student.student_id.ilike(f"%{term}%")))
    if dept: q=q.filter_by(department=dept)
    if sem.isdigit(): q=q.filter_by(semester=int(sem))
    return render_template("students/index.html", students=q.order_by(Student.student_id).all(), departments=[x[0] for x in db.session.query(Student.department).distinct().order_by(Student.department).all()], term=term, department=dept, semester=sem)
@students_bp.route("/new", methods=["GET","POST"])
@login_required
def create():
    if request.method=="POST":
        try:
            data=student_from_form(request.form)
            if Student.query.filter_by(student_id=data["student_id"]).first(): raise ValueError("That student ID already exists.")
            obj=Student(**data); db.session.add(obj); db.session.commit(); audit("student_created","student",obj.id); db.session.commit(); flash("Student added.","success"); return redirect(url_for("students.profile", student_id=obj.id))
        except ValueError as e: db.session.rollback(); flash(str(e),"danger")
    return render_template("students/form.html", student=None)
@students_bp.route("/<int:student_id>/edit", methods=["GET","POST"])
@login_required
def edit(student_id):
    obj=Student.query.get_or_404(student_id)
    if request.method=="POST":
        try:
            data=student_from_form(request.form)
            dup=Student.query.filter(Student.student_id==data["student_id"],Student.id!=obj.id).first()
            if dup: raise ValueError("That student ID already exists.")
            for key,val in data.items(): setattr(obj,key,val)
            db.session.commit(); audit("student_updated","student",obj.id); db.session.commit(); flash("Student updated.","success"); return redirect(url_for("students.profile",student_id=obj.id))
        except ValueError as e: db.session.rollback(); flash(str(e),"danger")
    return render_template("students/form.html", student=obj)
@students_bp.post("/<int:student_id>/delete")
@login_required
def delete(student_id):
    obj=Student.query.get_or_404(student_id); db.session.delete(obj); db.session.commit(); audit("student_deleted","student",student_id); db.session.commit(); flash("Student deleted.","success"); return redirect(url_for("students.index"))
@students_bp.get("/<int:student_id>")
@login_required
def profile(student_id):
    obj=Student.query.get_or_404(student_id); return render_template("students/profile.html", student=obj, predictions=RiskPrediction.query.filter_by(student_id=obj.id).order_by(RiskPrediction.created_at.desc()).all())
