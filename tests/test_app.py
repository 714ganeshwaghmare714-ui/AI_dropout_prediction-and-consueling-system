import unittest
from io import BytesIO
from datetime import datetime, timezone, timedelta
from config import Config
from app import create_app
from database import db
from models import User

class TestConfig(Config):
    SECRET_KEY="test-only-key"
    SQLALCHEMY_DATABASE_URI="sqlite://"
    WTF_CSRF_ENABLED=False
    TESTING=True
    @classmethod
    def validate(cls): pass

class AppTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app(TestConfig)
        self.context=self.app.app_context(); self.context.push()
        db.create_all()
        user=User(email="admin@example.edu"); user.set_password("a-long-test-password")
        db.session.add(user); db.session.commit()
        self.client=self.app.test_client()
    def tearDown(self):
        db.session.remove(); db.drop_all(); self.context.pop()
    def test_dashboard_requires_login(self):
        response=self.client.get("/dashboard")
        self.assertEqual(response.status_code,302)
        self.assertIn("/login",response.location)
    def test_login_and_dashboard(self):
        response=self.client.post("/login",data={"email":"admin@example.edu","password":"a-long-test-password"},follow_redirects=True)
        self.assertEqual(response.status_code,200)
        self.assertIn(b"Student support dashboard",response.data)
    def test_wrong_password_rejected(self):
        response=self.client.post("/login",data={"email":"admin@example.edu","password":"wrong-password"})
        self.assertIn(b"Email or password is incorrect",response.data)
    def test_admin_password_can_be_reset_from_cli(self):
        runner=self.app.test_cli_runner()
        result=runner.invoke(args=["reset-admin"],input="admin@example.edu\nnew-password-12345\nnew-password-12345\n")
        self.assertEqual(result.exit_code,0,result.output)
        self.assertTrue(User.query.filter_by(email="admin@example.edu").one().check_password("new-password-12345"))
    def test_primary_pages_render(self):
        self.client.post("/login",data={"email":"admin@example.edu","password":"a-long-test-password"})
        for path in ("/dashboard","/students/","/uploads/","/predictions","/counseling/","/reports/","/profile"):
            with self.subTest(path=path): self.assertEqual(self.client.get(path).status_code,200)
    def test_bulk_upload_can_include_academic_record(self):
        self.client.post("/login",data={"email":"admin@example.edu","password":"a-long-test-password"})
        csv_data=("student_id,full_name,department,semester,admission_year,attendance_percentage,internal_marks,previous_gpa,current_gpa,backlogs,failed_subjects,assignment_completion\n"
                  "D100,Demo Student,Engineering,1,2026,75,65,7,6.8,1,1,80\n")
        response=self.client.post("/uploads/",data={"file":(BytesIO(csv_data.encode()),"demo.csv")},content_type="multipart/form-data")
        self.assertEqual(response.status_code,200)
        self.assertIn(b"Successfully imported:",response.data)
        self.assertIn(b"<strong>1</strong>",response.data)
        from models import Student
        student=Student.query.filter_by(student_id="D100").one()
        self.assertEqual(len(student.academics),1)
        self.assertEqual(student.academics[0].current_gpa,6.8)
    def test_prediction_page_shows_latest_and_history_modes(self):
        from models import Student, RiskPrediction, AcademicRecord
        student=Student(student_id="P100",full_name="Predict Demo",department="Engineering",semester=1,admission_year=2026)
        db.session.add(student); db.session.flush()
        records=[]
        for sem in (1,2):
            rec=AcademicRecord(student_id=student.id,semester=sem,attendance_percentage=80,internal_marks=70,previous_gpa=7,current_gpa=7,backlogs=0,failed_subjects=0,assignment_completion=80)
            db.session.add(rec); records.append(rec)
        db.session.flush()
        for offset,prob in ((0,.2),(1,.4)):
            db.session.add(RiskPrediction(student_id=student.id,academic_record_id=records[offset].id,risk_category="Low",estimated_probability=prob,model_version="test",indicators={},created_at=datetime.now(timezone.utc)+timedelta(seconds=offset)))
        high=Student(student_id="P101",full_name="High Demo",department="Engineering",semester=1,admission_year=2026)
        medium=Student(student_id="P102",full_name="Medium Demo",department="Engineering",semester=1,admission_year=2026)
        db.session.add_all([high,medium]); db.session.flush()
        db.session.add_all([
            RiskPrediction(student_id=high.id,risk_category="High",estimated_probability=.8,model_version="test",indicators={}),
            RiskPrediction(student_id=medium.id,risk_category="Medium",estimated_probability=.5,model_version="test",indicators={}),
        ])
        db.session.commit()
        self.client.post("/login",data={"email":"admin@example.edu","password":"a-long-test-password"})
        latest=self.client.get("/predictions")
        history=self.client.get("/predictions?history=1")
        self.assertIn(b"Latest prediction for each student",latest.data)
        self.assertIn(b"Full prediction history",history.data)
        self.assertEqual(latest.data.count(b"Predict Demo"),1)
        self.assertEqual(history.data.count(b"Predict Demo"),2)
        self.assertLess(latest.data.index(b"High Demo"),latest.data.index(b"Medium Demo"))
        self.assertLess(latest.data.index(b"Medium Demo"),latest.data.index(b"Predict Demo"))
        self.assertEqual(self.client.get("/predictions?risk=High").data.count(b"High Demo"),1)
        report_latest=self.client.get("/reports/")
        report_history=self.client.get("/reports/?history=1")
        self.assertEqual(report_latest.status_code,200)
        self.assertEqual(report_history.status_code,200)
        self.assertEqual(report_latest.data.count(b"Predict Demo"),1)
        self.assertEqual(report_history.data.count(b"Predict Demo"),2)
        self.assertLess(report_latest.data.index(b"High Demo"),report_latest.data.index(b"Medium Demo"))
        self.assertLess(report_latest.data.index(b"Medium Demo"),report_latest.data.index(b"Predict Demo"))
        self.assertEqual(self.client.get("/reports/?risk=High").data.count(b"High Demo"),1)
        self.assertNotIn(b'type="date"',report_latest.data)
        semester_report=self.client.get("/reports/?semester=1")
        self.assertEqual(semester_report.data.count(b"Predict Demo"),1)
        self.assertIn(b"Semester 1",semester_report.data)
        export=self.client.get("/reports/export.csv")
        self.assertEqual(export.data.count(b"P100"),1)
        counseling=self.client.get("/counseling/")
        self.assertLess(counseling.data.index(b"High Demo"),counseling.data.index(b"Medium Demo"))
        self.assertIn(b"Students for counseling review",counseling.data)

if __name__=="__main__": unittest.main()
