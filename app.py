import click
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user, login_required
from flask_wtf.csrf import CSRFProtect
from config import Config
from database import db
from models import User, Student, AcademicRecord, RiskPrediction, CounselingSession, AuditLog
from routes.auth import auth_bp
from routes.students import students_bp
from routes.academics import academics_bp
from routes.uploads import uploads_bp
from routes.counseling import counseling_bp
from routes.reports import reports_bp
from services.audit import audit

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"
csrf = CSRFProtect()

def create_app(config_class=Config):
    config_class.validate()
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    for bp in (auth_bp, students_bp, academics_bp, uploads_bp, counseling_bp, reports_bp):
        app.register_blueprint(bp)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_globals():
        return {"csrf_token": lambda: __import__("flask_wtf.csrf", fromlist=["generate_csrf"]).generate_csrf()}

    @app.get("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        return redirect(url_for("auth.login"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        students = Student.query.all()
        latest = {}
        for p in RiskPrediction.query.order_by(RiskPrediction.created_at.desc()).all():
            latest.setdefault(p.student_id, p)
        counts = {risk: sum(1 for p in latest.values() if p.risk_category == risk) for risk in ("High", "Medium", "Low")}
        dept = {}
        for s in students:
            bucket = dept.setdefault(s.department, {"High": 0, "Medium": 0, "Low": 0})
            if s.id in latest:
                bucket[latest[s.id].risk_category] += 1
        followups = CounselingSession.query.filter(CounselingSession.follow_up_date.isnot(None), CounselingSession.follow_up_completed.is_(False)).order_by(CounselingSession.follow_up_date).limit(8).all()
        return render_template("dashboard.html", total=len(students), counts=counts, no_prediction=len(students)-len(latest), dept=dept, latest=list(latest.values())[:8], followups=followups)

    @app.get("/predictions")
    @login_required
    def predictions():
        history=request.args.get("history")=="1"
        rows=RiskPrediction.query.order_by(RiskPrediction.created_at.desc(),RiskPrediction.id.desc()).all()
        if not history:
            seen=set(); latest=[]
            for p in rows:
                if p.student_id not in seen:
                    latest.append(p); seen.add(p.student_id)
            rows=latest
        risk_filter=request.args.get("risk", "")
        if risk_filter in {"High", "Medium", "Low"}:
            rows=[p for p in rows if p.risk_category==risk_filter]
        priority={"High":0,"Medium":1,"Low":2}
        rows.sort(key=lambda p:(priority.get(p.risk_category,3),-p.estimated_probability,-p.id))
        return render_template("predictions/index.html", predictions=rows[:100], history=history, risk_filter=risk_filter, total_predictions=len(rows))

    @app.post("/predictions/run")
    @login_required
    def run_predictions():
        from ml.predict import predict_all
        made, message = predict_all()
        flash(message, "success" if made else "warning")
        return redirect(url_for("predictions"))

    @app.get("/profile")
    @login_required
    def profile():
        return render_template("profile.html")

    @app.post("/profile/password")
    @login_required
    def change_password():
        old, new, confirm = request.form.get("old_password", ""), request.form.get("new_password", ""), request.form.get("confirm_password", "")
        if not current_user.check_password(old):
            flash("Current password is incorrect.", "danger")
        elif len(new) < 12 or new != confirm:
            flash("New passwords must match and contain at least 12 characters.", "danger")
        else:
            current_user.set_password(new); db.session.commit(); audit("password_changed", "user", current_user.id)
            flash("Password updated.", "success")
        return redirect(url_for("profile"))

    @app.cli.command("init-db")
    def init_db():
        """Create database tables (use Flask-Migrate for production schema changes)."""
        db.create_all(); click.echo("Database tables created.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(email, password):
        if len(password) < 12:
            raise click.ClickException("Password must be at least 12 characters.")
        email = email.strip().lower()
        if User.query.filter_by(email=email).first():
            raise click.ClickException("An account with that email already exists.")
        user = User(email=email); user.set_password(password)
        db.session.add(user); db.session.commit(); click.echo("Administrator created.")

    @app.cli.command("reset-admin")
    @click.option("--email", prompt=True)
    @click.password_option()
    def reset_admin(email, password):
        """Reset an existing administrator password without displaying it."""
        if len(password) < 12:
            raise click.ClickException("Password must be at least 12 characters.")
        user = User.query.filter_by(email=email.strip().lower()).first()
        if user is None:
            raise click.ClickException("No administrator found with that email.")
        user.set_password(password)
        db.session.commit()
        click.echo("Administrator password reset.")

    @app.errorhandler(413)
    def too_large(_):
        flash("File is larger than the 10 MB limit.", "danger")
        return redirect(request.referrer or url_for("uploads.upload"))
    return app

app = create_app()
if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False))
