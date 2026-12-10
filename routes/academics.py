from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from database import db
from models import Student, AcademicRecord
from services.audit import audit
academics_bp=Blueprint("academics",__name__,url_prefix="/academics")
FIELDS=("attendance_percentage","internal_marks","previous_gpa","current_gpa","backlogs","failed_subjects","assignment_completion")
@academics_bp.route("/<int:student_id>",methods=["GET","POST"])
@login_required
def records(student_id):
    student=Student.query.get_or_404(student_id)
    if request.method=="POST":
        try:
            semester=int(request.form.get("semester","")); vals={k:float(request.form.get(k,"")) for k in FIELDS}
            if semester<1 or semester>20: raise ValueError("Semester must be between 1 and 20.")
            for k in ("attendance_percentage","internal_marks","assignment_completion"):
                if not 0<=vals[k]<=100: raise ValueError(f"{k.replace('_',' ').title()} must be 0–100.")
            for k in ("previous_gpa","current_gpa"):
                if not 0<=vals[k]<=10: raise ValueError("GPA must be 0–10.")
            for k in ("backlogs","failed_subjects"):
                if vals[k]<0 or not vals[k].is_integer(): raise ValueError("Backlogs and failed subjects must be nonnegative whole numbers.")
            rec=AcademicRecord.query.filter_by(student_id=student.id,semester=semester).first()
            if rec is None: rec=AcademicRecord(student_id=student.id,semester=semester); db.session.add(rec)
            for k,v in vals.items(): setattr(rec,k,int(v) if k in ("backlogs","failed_subjects") else v)
            rec.fee_status=request.form.get("fee_status","") or None
            db.session.commit(); audit("academic_record_saved","academic_record",rec.id); db.session.commit(); flash("Academic record saved.","success"); return redirect(url_for("academics.records",student_id=student.id))
        except (ValueError,TypeError) as e: db.session.rollback(); flash(str(e) or "Enter valid numeric values.","danger")
    return render_template("academics/records.html",student=student,records=AcademicRecord.query.filter_by(student_id=student.id).order_by(AcademicRecord.semester.desc()).all())
