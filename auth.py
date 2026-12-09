from functools import wraps
from flask import session, redirect, url_for, flash


def login_required(view_function):

    @wraps(view_function)
    def wrapper(*args, **kwargs):

        if "role" not in session:
            flash("Please log in to continue.")
            return redirect(url_for("login"))

        return view_function(*args, **kwargs)

    return wrapper


def admin_required(view_function):

    @wraps(view_function)
    def wrapper(*args, **kwargs):

        if "role" not in session:
            flash("Please log in to continue.")
            return redirect(url_for("login"))

        if session.get("role") != "admin":
            flash("Access denied. Admin privileges required.")
            return redirect(url_for("login"))

        return view_function(*args, **kwargs)

    return wrapper


def student_required(view_function):

    @wraps(view_function)
    def wrapper(*args, **kwargs):

        if "role" not in session:
            flash("Please log in to continue.")
            return redirect(url_for("login"))

        if session.get("role") != "student":
            flash("Access denied. Student account required.")
            return redirect(url_for("login"))

        return view_function(*args, **kwargs)

    return wrapper