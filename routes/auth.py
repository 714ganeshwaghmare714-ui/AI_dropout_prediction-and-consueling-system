from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from models import User

auth_bp = Blueprint("auth", __name__)
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("dashboard"))
    if request.method == "POST":
        user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user, remember=False); return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")
@auth_bp.post("/logout")
def logout():
    logout_user(); return redirect(url_for("auth.login"))
