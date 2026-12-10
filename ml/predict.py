import os, joblib
from flask import current_app
import pandas as pd
from database import db
from models import Student, AcademicRecord, RiskPrediction

def predict_all():
    path=current_app.config["MODEL_PATH"]
    if not os.path.exists(path): return 0,"No trained model is available. Train with labelled data or the clearly synthetic demo option first."
    artifact=joblib.load(path); model=artifact["model"]; features=artifact["features"]
    records=AcademicRecord.query.order_by(AcademicRecord.semester.desc()).all(); latest={}
    for r in records: latest.setdefault(r.student_id,r)
    created=0; skipped=0
    try:
        for student_id,r in latest.items():
            row=pd.DataFrame([{"attendance_percentage":r.attendance_percentage,"internal_marks":r.internal_marks,"previous_gpa":r.previous_gpa,"current_gpa":r.current_gpa,"backlogs":r.backlogs,"failed_subjects":r.failed_subjects,"assignment_completion":r.assignment_completion}])[features]
            proba=float(model.predict_proba(row)[0][1]); category="High" if proba>=.67 else "Medium" if proba>=.34 else "Low"
            model_version=f"{artifact['model_version']} ({artifact['data_source']})"
            indicators={k:float(row.iloc[0][k]) for k in features}
            previous=RiskPrediction.query.filter_by(student_id=student_id).order_by(RiskPrediction.created_at.desc(),RiskPrediction.id.desc()).first()
            if previous and previous.academic_record_id==r.id and previous.model_version==model_version and previous.indicators==indicators:
                skipped+=1
                continue
            db.session.add(RiskPrediction(student_id=student_id,academic_record_id=r.id,risk_category=category,estimated_probability=proba,model_version=model_version,indicators=indicators)); created+=1
        db.session.commit()
    except Exception:
        db.session.rollback(); raise
    note=" synthetic-demo estimates only" if artifact["data_source"]=="synthetic_demo" else ""
    if not latest: return 0,"No academic records found. Add academic records for students, then run predictions."
    return created,f"Saved {created} new prediction(s); skipped {skipped} unchanged student(s){note}. Estimates are decision support only."
