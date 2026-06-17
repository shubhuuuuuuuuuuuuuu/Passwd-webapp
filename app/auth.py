from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from urllib.parse import urlsplit
from app.logger import log_event
from pymongo.errors import PyMongoError

from app.models import User

auth = Blueprint("auth", __name__)


def is_safe_next_url(target):
    if not target:
        return False

    parts = urlsplit(target)
    return parts.netloc == "" and parts.scheme == ""


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("register.html")

        try:
            if User.find_by_email(email):
                log_event(
                    "register_failed",
                    username=username,
                    status="failed",
                    details={"reason": "email_exists"},
                )

                flash("An account with that email already exists.", "danger")
                return render_template("register.html")

            if User.find_by_username(username):
                log_event(
                    "register_failed",
                    username=username,
                    status="failed",
                    details={"reason": "username_taken"},
                )

                flash("Username already taken.", "danger")
                return render_template("register.html")

            created_id = User.create_user(username, email, password)

            if created_id:
                log_event(
                    "register",
                    username=username,
                    details={
                        "email": email,
                    },
                )

        except PyMongoError:
            flash("Database is unavailable. Please try again later.", "danger")
            return render_template("register.html")

        if not created_id:
            flash("That username or email was just taken. Please try another.", "danger")
            return render_template("register.html")

        flash("Account created! You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        try:
            user_doc = User.find_by_email(email)
        except PyMongoError:
            flash("Database is unavailable. Please try again later.", "danger")
            return render_template("login.html")

        if not user_doc:
            log_event(
                "login_failed",
                username=email,
                status="failed",
                details={"reason": "user_not_found"},
            )

            flash("No account found with that email.", "danger")
            return render_template("login.html")

        user = User(user_doc)

        if not user.check_password(password):
            log_event(
                "login_failed",
                username=user.username,
                status="failed",
                details={"reason": "wrong_password"},
            )

            flash("Incorrect password.", "danger")
            return render_template("login.html")

        login_user(user, remember=remember)

        log_event(
            "login",
            username=user.username,
        )

        flash(f"Welcome back, {user.username}!", "success")

        next_page = request.args.get("next")
        if is_safe_next_url(next_page):
            return redirect(next_page)

        return redirect(url_for("main.index"))

    return render_template("login.html")


@auth.route("/logout")
@login_required
def logout():
    username = current_user.username

    log_event(
        "logout",
        username=username,
    )

    logout_user()

    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))