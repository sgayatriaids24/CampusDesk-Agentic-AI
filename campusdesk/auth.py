"""CSRF-protected account registration and sign-in routes."""

from __future__ import annotations

import re

from flask import Blueprint, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import select

from campusdesk.extensions import db, limiter
from campusdesk.models import User


auth_bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


@auth_bp.after_request
def disable_private_response_caching(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


@auth_bp.route("/auth/register", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("web.home"))
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().casefold()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirm_password", "")
        if len(email) > 320 or not EMAIL_RE.fullmatch(email):
            error = "Enter a valid email address."
        elif len(password) < 12 or len(password) > 256:
            error = "Use a password between 12 and 256 characters."
        elif password != confirmation:
            error = "The passwords do not match."
        elif db.session.scalar(select(User.id).where(User.email == email)):
            error = "An account could not be created with those details. Try signing in instead."
        else:
            user = User(email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session.clear()
            login_user(user, remember=False, fresh=True)
            session.permanent = True
            return redirect(url_for("web.home"))
    return render_template("auth.html", page="register", error=error)


@auth_bp.route("/auth/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("web.home"))
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().casefold()
        password = request.form.get("password", "")
        user = db.session.scalar(select(User).where(User.email == email)) if len(email) <= 320 else None
        if not user or not user.check_password(password):
            error = "Email or password is incorrect."
        else:
            session.clear()
            login_user(user, remember=False, fresh=True)
            session.permanent = True
            return redirect(url_for("web.home"))
    return render_template("auth.html", page="login", error=error)


@auth_bp.post("/auth/logout")
def logout():
    if current_user.is_authenticated:
        from campusdesk.services.private_storage import clear_pending_image

        clear_pending_image()
    logout_user()
    session.clear()
    return redirect(url_for("auth.login"))
