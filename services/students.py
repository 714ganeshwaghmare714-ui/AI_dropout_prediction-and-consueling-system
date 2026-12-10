from datetime import date
from models import Student

def student_from_form(form):
    sid=form.get("student_id", "").strip(); name=form.get("full_name", "").strip(); dept=form.get("department", "").strip()
    if not sid or len(sid)>40: raise ValueError("Student ID is required (maximum 40 characters).")
    if not name or len(name)>160: raise ValueError("Full name is required (maximum 160 characters).")
    if not dept: raise ValueError("Department is required.")
    try: semester=int(form.get("semester", "")); year=int(form.get("admission_year", ""))
    except ValueError: raise ValueError("Semester and admission year must be whole numbers.")
    if semester < 1 or semester > 20: raise ValueError("Semester must be between 1 and 20.")
    if year < 1950 or year > date.today().year: raise ValueError("Admission year is invalid.")
    dob_text=form.get("date_of_birth", "").strip()
    try: dob=date.fromisoformat(dob_text) if dob_text else None
    except ValueError: raise ValueError("Date of birth must be a valid date.")
    if dob and dob >= date.today(): raise ValueError("Date of birth must be in the past.")
    email=form.get("email", "").strip() or None
    if email and ("@" not in email or email.startswith("@") or email.endswith("@") or len(email)>254): raise ValueError("Enter a valid email address.")
    return dict(student_id=sid, full_name=name, email=email, phone=form.get("phone", "").strip() or None, department=dept, semester=semester, admission_year=year, gender=form.get("gender", "").strip() or None, date_of_birth=dob, academic_status=form.get("academic_status", "Active"))
