import csv, io
from flask import Blueprint, render_template, request, Response
from flask_login import login_required
from models import Student, RiskPrediction, AcademicRecord
reports_bp=Blueprint("reports",__name__,url_prefix="/reports")
def report_rows(history=False):
    q=RiskPrediction.query.join(Student)
    dept=request.args.get("department","")
    if dept: q=q.filter(Student.department==dept)
    semester=request.args.get("semester","")
    if semester.isdigit(): q=q.join(AcademicRecord, RiskPrediction.academic_record_id==AcademicRecord.id).filter(AcademicRecord.semester==int(semester))
    rows=q.order_by(RiskPrediction.created_at.desc(),RiskPrediction.id.desc()).all()
    if history:
        selected=rows
    else:
        selected=[]; seen=set()
        for row in rows:
            if row.student_id not in seen:
                selected.append(row); seen.add(row.student_id)
    risk=request.args.get("risk", "")
    if risk in {"High", "Medium", "Low"}:
        selected=[row for row in selected if row.risk_category==risk]
    priority={"High":0,"Medium":1,"Low":2}
    return sorted(selected,key=lambda row:(priority.get(row.risk_category,3),-row.estimated_probability,-row.id))
@reports_bp.get("/")
@login_required
def index():
    history=request.args.get("history")=="1"
    rows=report_rows(history=history)
    return render_template("reports/index.html",predictions=rows,history=history,total_predictions=len(rows),departments=[x[0] for x in Student.query.with_entities(Student.department).distinct().order_by(Student.department)],semesters=[x[0] for x in AcademicRecord.query.with_entities(AcademicRecord.semester).distinct().order_by(AcademicRecord.semester)],department=request.args.get("department",""),semester=request.args.get("semester",""),risk_filter=request.args.get("risk",""))
@reports_bp.get("/export.csv")
@login_required
def export():
    output=io.StringIO(); w=csv.writer(output); w.writerow(["student_id","name","department","semester","risk","estimated_dropout_risk","model_version","created_at"])
    for p in report_rows(history=request.args.get("history")=="1"): w.writerow([p.student.student_id,p.student.full_name,p.student.department,p.academic_record.semester if p.academic_record else "",p.risk_category,p.estimated_probability,p.model_version,p.created_at.isoformat()])
    return Response(output.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=dropout_risk_report.csv"})
