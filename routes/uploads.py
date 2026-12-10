from flask import Blueprint, render_template, request, redirect, url_for, flash, Response, current_app, send_file
from flask_login import login_required
from database import db
from models import Student, AcademicRecord
from services.students import student_from_form
import csv, io, pandas as pd
uploads_bp=Blueprint("uploads",__name__,url_prefix="/uploads")
REQUIRED={"student_id","full_name","department","semester","admission_year"}
ACADEMIC_REQUIRED={"attendance_percentage","internal_marks","previous_gpa","current_gpa","backlogs","failed_subjects","assignment_completion"}
@uploads_bp.get("/template.csv")
@login_required
def template():
    data="student_id,full_name,email,phone,department,semester,admission_year,gender,academic_status\nS1001,Example Student,student@example.edu,,Engineering,1,2026,,Active\n"
    return Response(data,mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=student_template.csv"})
@uploads_bp.get("/sample-with-academics.csv")
@login_required
def sample_with_academics():
    path=current_app.root_path+"/sample_students_with_academics.csv"
    return send_file(path,mimetype="text/csv",as_attachment=True,download_name="sample_students_with_academics.csv")
@uploads_bp.route("/",methods=["GET","POST"])
@login_required
def upload():
    results=None
    if request.method=="POST":
        file=request.files.get("file")
        if not file or not file.filename or not file.filename.lower().endswith((".csv",".xlsx")):
            flash("Choose a .csv or .xlsx file.","danger")
        else:
            try:
                df=pd.read_csv(file) if file.filename.lower().endswith(".csv") else pd.read_excel(file)
                df.columns=[str(c).strip().lower() for c in df.columns]
                missing=REQUIRED-set(df.columns)
                if missing: raise ValueError("Missing required columns: "+", ".join(sorted(missing)))
                if len(df)>5000: raise ValueError("Upload is limited to 5,000 rows at a time.")
                seen=set(); good=[]; bad=[]
                for i,row in df.iterrows():
                    try:
                        row_data={k:"" if pd.isna(v) else str(v) for k,v in row.to_dict().items()}
                        data=student_from_form(row_data)
                        if data["student_id"] in seen or Student.query.filter_by(student_id=data["student_id"]).first(): raise ValueError("duplicate student ID")
                        obj=Student(**data)
                        if any(row_data.get(k,"").strip() for k in ACADEMIC_REQUIRED):
                            missing=ACADEMIC_REQUIRED-set(df.columns)
                            if missing: raise ValueError("missing academic columns: "+", ".join(sorted(missing)))
                            blank=[k for k in ACADEMIC_REQUIRED if not row_data.get(k,"").strip()]
                            if blank: raise ValueError("missing academic values: "+", ".join(sorted(blank)))
                            values={k:float(row_data[k]) for k in ACADEMIC_REQUIRED}
                            for key in ("attendance_percentage","internal_marks","assignment_completion"):
                                if not 0<=values[key]<=100: raise ValueError(f"{key.replace('_',' ')} must be 0–100")
                            for key in ("previous_gpa","current_gpa"):
                                if not 0<=values[key]<=10: raise ValueError("GPA values must be 0–10")
                            for key in ("backlogs","failed_subjects"):
                                if values[key]<0 or not values[key].is_integer(): raise ValueError("Backlogs and failed subjects must be nonnegative whole numbers")
                            obj.academics.append(AcademicRecord(semester=data["semester"], **{k:int(v) if k in ("backlogs","failed_subjects") else v for k,v in values.items()}, fee_status=row_data.get("fee_status","").strip() or None))
                        seen.add(data["student_id"]); good.append(obj)
                    except Exception as e: bad.append(f"Row {i+2}: {e}")
                if good:
                    try:
                        db.session.add_all(good); db.session.commit()
                    except Exception:
                        db.session.rollback(); bad.append("Database rejected the batch; no rows were imported."); good=[]
                results={"success":len(good),"errors":bad}
            except Exception as e:
                db.session.rollback(); results={"success":0,"errors":[str(e)]}
    return render_template("uploads/index.html",results=results)
